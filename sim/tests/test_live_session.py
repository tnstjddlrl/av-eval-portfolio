"""다중 실행 세션: 0.1초 시계, 명령 대기열·응답, 상태 없는 이어받기, 역압, 프로세스 정리."""
import asyncio
import time

import pytest

from avp.live.fake import FakeRun
from avp.live.handle import LocalRunHandle, ProcessRunHandle
from avp.live.outbox import Outbox
from avp.live.protocol import MAX_COMMANDS, Command, ProtocolError, ResumeRequest
from avp.live.run import LiveScene
from avp.live.session import LiveSession

SCENES = [LiveScene("dev-low-00001", "low", 1, "가"), LiveScene("dev-mid-00002", "mid", 2, "나")]


def fake_factory(scene, run):
    return LocalRunHandle(FakeRun(scene, run))


def drain(box: Outbox) -> list:
    out = []
    while (m := box.get_nowait()) is not None:
        out.append(m)
    return out


def run_session(on_tick=None, collect_each_tick=True, start=True, resume=None):
    """세션을 tick_s=0으로 끝까지 돌리고 보낸 메시지를 모두 돌려준다."""
    async def go():
        box = Outbox()
        s = LiveSession(SCENES, fake_factory, box, tick_s=0)
        msgs: list = []

        def hook(t):
            if on_tick:
                on_tick(s, t, msgs, box)
            if collect_each_tick:
                msgs.extend(drain(box))

        if resume is not None:
            await s.resume(resume)
        else:
            await s.start()
        await s.run(on_tick=hook)
        msgs.extend(drain(box))
        await s.close()
        return s, msgs

    return asyncio.run(go())


def frames_of(msgs, run):
    return [m for m in msgs if m["type"] == "frame" and m["run"] == run]


def test_start_sends_ready_then_maps_then_frames():
    _, msgs = run_session()
    assert msgs[0]["type"] == "ready" and len(msgs[0]["runs"]) == 2
    assert msgs[0]["limits"]["run_s"] == 90 and msgs[0]["resumed_from"] is None
    assert [m["type"] for m in msgs[1:3]] == ["map", "map"]
    for run in (0, 1):
        ks = [f["k"] for f in frames_of(msgs, run)]
        assert ks == list(range(len(ks))) and len(ks) > 10
    assert msgs[-1]["type"] == "end" and msgs[-1]["stats"]["ticks"] > 0


def test_command_applies_at_next_tick_with_ack_before_frame():
    def on_tick(s, t, msgs, box):
        if t == 10:
            s.command(Command("c1", 0, "stop"))

    _, msgs = run_session(on_tick)
    ack = next(i for i, m in enumerate(msgs) if m["type"] == "ack")
    assert msgs[ack]["accepted"] and msgs[ack]["k"] == 10
    frame10 = next(i for i, m in enumerate(msgs) if m["type"] == "frame" and m["run"] == 0 and m["k"] == 10)
    assert ack < frame10 and msgs[frame10]["state"] == "stopping"


def test_rejects_before_ready_and_over_limit():
    async def go():
        box = Outbox()
        s = LiveSession(SCENES, fake_factory, box, tick_s=0)
        s.command(Command("early", 0, "stop"))
        early = drain(box)
        await s.start()
        drain(box)
        for i in range(MAX_COMMANDS + 1):
            s.command(Command(f"c{i}", 1, "set_speed", 30.0))
        s.command(Command("bad", 0, "set_speed", 99.0))
        s.command(Command("nope", 5, "stop"))
        late = drain(box)
        await s.close()
        return early, late

    early, late = asyncio.run(go())
    assert early == [{"type": "ack", "id": "early", "run": 0, "accepted": False, "reason": "준비 중입니다"}]
    reasons = {m["id"]: m.get("reason") for m in late}
    assert reasons[f"c{MAX_COMMANDS}"] == "명령 한도(50개)를 넘었습니다"
    assert "10~60km/h" in reasons["bad"] and reasons["nope"] == "없는 실행입니다"


def test_resume_continues_from_last_k_with_same_state():
    def on_tick(s, t, msgs, box):
        if t == 20:
            s.command(Command("a", 0, "stop"))
        if t == 40:
            s.command(Command("b", 0, "resume"))

    _, full = run_session(on_tick)
    acks = {m["id"]: m["k"] for m in full if m["type"] == "ack" and m["accepted"]}
    assert acks == {"a": 20, "b": 40}
    req = ResumeRequest("s1", tuple(s.scene_id for s in SCENES),
                        (Command("a", 0, "stop", k=20), Command("b", 0, "resume", k=40)), (50, 50))
    s2, resumed = run_session(resume=req)
    assert resumed[0]["type"] == "ready" and resumed[0]["resumed_from"] == [50, 50]
    assert resumed[0]["session"]["id"] == "s1"
    for run in (0, 1):
        first = frames_of(resumed, run)[0]
        assert first["k"] == 51
        assert first == next(f for f in frames_of(full, run) if f["k"] == 51)


def test_resume_rejects_invalid_logged_command():
    made: list[LocalRunHandle] = []

    def factory(scene, run):
        h = LocalRunHandle(FakeRun(scene, run))
        made.append(h)
        return h

    async def go():
        s = LiveSession(SCENES, factory, Outbox(), tick_s=0)
        req = ResumeRequest("s1", tuple(x.scene_id for x in SCENES), (Command("x", 0, "resume", k=5),), (10, 10))
        with pytest.raises(ProtocolError) as e:
            await s.resume(req)
        return e.value.code

    assert asyncio.run(go()) == "bad_resume"
    assert made and all(h.closed for h in made)


def test_slow_consumer_drops_frames_not_acks():
    seen: dict = {}

    def on_tick(s, t, msgs, box):
        if t in (5, 10):
            s.command(Command(f"c{t}", 1, "set_speed", 30.0))
        if t == 30:  # 클라이언트가 30틱 동안 못 읽다가 한 번에 읽음
            seen["msgs"] = drain(box)
            seen["dropped"] = box.dropped

    run_session(on_tick, collect_each_tick=False)
    got = seen["msgs"]
    for run in (0, 1):
        assert [f["k"] for f in frames_of(got, run)] == [29]
    assert seen["dropped"] == 2 * 29
    assert {m["id"] for m in got if m["type"] == "ack"} == {"c5", "c10"}


def test_last_frames_of_a_run_are_never_dropped():
    _, msgs = run_session(collect_each_tick=False)  # 끝까지 한 번도 안 읽음
    for run in (0, 1):
        ks = [f["k"] for f in frames_of(msgs, run)]
        assert len(ks) == 2 and ks[1] == ks[0] + 1 and frames_of(msgs, run)[-1]["state"] == "ended"


@pytest.mark.metadrive
def test_process_handle_close_kills_worker():
    scene = LiveScene("dev-mid-00001", "mid", 1, "시험")

    async def go():
        h = ProcessRunHandle(scene, 0)
        m = await h.start()
        assert m["schema"] == "avp.map/1" and h.driver_name == "v2"
        for _ in range(5):
            res = await h.step([])
        assert res["k"] == 4
        await h.close()
        assert not h.process.is_alive()

        h2 = ProcessRunHandle(scene, 0)
        await h2.start()
        task = asyncio.create_task(h2.replay([], 600))
        await asyncio.sleep(0.2)
        t0 = time.monotonic()
        await h2.close()
        assert not h2.process.is_alive() and time.monotonic() - t0 < 2.5
        with pytest.raises(Exception):
            await task

    asyncio.run(go())


def test_tick_lateness_is_measured_after_waking():
    """틱 지연 = 실제로 그 틱을 시작한 시각 − 목표 시각. 실행 한 번이 틱(0.05초)보다 오래 걸리면 지연으로 잡힌다."""

    class SlowShort(LocalRunHandle):
        n = 0

        async def step(self, cmds):
            await asyncio.sleep(0.08)
            res = await super().step(cmds)
            self.n += 1
            if self.n == 6:
                res = {**res, "ended": "arrived"}
            return res

    async def go():
        box = Outbox()
        s = LiveSession(SCENES[:1], lambda sc, r: SlowShort(FakeRun(sc, r)), box, tick_s=0.05)
        await s.start()
        await s.run()
        await s.close()
        return drain(box)[-1]

    end = asyncio.run(go())
    assert end["type"] == "end" and end["stats"]["ticks"] == 6
    assert end["stats"]["late_p95_ms"] >= 40


def test_resume_from_no_frame_starts_at_frame_zero():  # 사소 3
    req = ResumeRequest("s1", tuple(s.scene_id for s in SCENES), (), (-1, -1))
    _, msgs = run_session(resume=req)
    assert msgs[0]["resumed_from"] == [-1, -1]
    assert frames_of(msgs, 0)[0]["k"] == 0


def test_stopped_event_never_precedes_a_stopping_frame():  # 사소 4: 카드가 정지 → 정지 중 → 정지로 깜빡이지 않게
    def on_tick(s, t, msgs, box):
        if t == 30:
            s.command(Command("c1", 0, "stop"))

    _, msgs = run_session(on_tick)
    i = next(i for i, m in enumerate(msgs) if m["type"] == "event" and m.get("state") == "stopped" and m["run"] == 0)
    later = [m for m in msgs[i:] if m["type"] == "frame" and m["run"] == 0]
    assert later and all(m["state"] == "stopped" for m in later[:5])
    assert msgs[i]["k"] == later[0]["k"]


def test_partial_start_failure_closes_already_started_runs():  # 사소 5
    made: list = []

    def factory(scene, run):
        if run == 1:
            raise RuntimeError("두 번째 실행을 띄우지 못함")
        h = LocalRunHandle(FakeRun(scene, run))
        made.append(h)
        return h

    async def go():
        s = LiveSession(SCENES, factory, Outbox(), tick_s=0)
        with pytest.raises(RuntimeError):
            await s.start()

    asyncio.run(go())
    assert len(made) == 1 and made[0].closed
