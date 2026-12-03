"""실행 하나(LiveRun = MetaDrive, FakeRun = 시험용 장난감): 명령 적용, 이벤트, 결정론적 빨리 감기."""
import pytest

from avp.live.fake import FakeRun
from avp.live.protocol import RUN_LIMIT_FRAMES, STOPPED_SPEED, Command, ProtocolError
from avp.live.run import LiveRun, LiveScene

SCENE = LiveScene("dev-mid-00001", "mid", 1, "시험")  # v2 개발용 결과: 52초에 도착
CLASSES = [FakeRun, pytest.param(LiveRun, marks=pytest.mark.metadrive)]


def last_speed(res: dict) -> float:
    return res["frames"][-1]["ego"][3]


def step_until(r, pred, limit: int):
    for _ in range(limit):
        res = r.step([])
        if pred(res):
            return res
    return None


@pytest.mark.parametrize("cls", CLASSES)
def test_stop_then_resume_changes_speed(cls):
    r = cls(SCENE, 0)
    r.start()
    try:
        for _ in range(40):
            res = r.step([])
        assert last_speed(res) > 3.0
        res = r.step([Command("c1", 0, "stop")])
        assert res["acks"] == [{"type": "ack", "id": "c1", "run": 0, "accepted": True, "k": 40}]
        assert any(e["kind"] == "state" and e["state"] == "stopping" for e in res["events"])
        assert res["frames"][0]["state"] == "stopping"
        res = step_until(r, lambda x: any(e.get("state") == "stopped" for e in x["events"]), limit=100)
        assert res is not None
        assert r.state == "stopped"
        assert last_speed(r.step([])) < STOPPED_SPEED
        assert r.step([Command("c2", 0, "stop")])["acks"][0]["reason"] == "이미 정지 중입니다"
        res = r.step([Command("c3", 0, "resume")])
        assert res["acks"][0]["accepted"] and any(e.get("state") == "driving" for e in res["events"])
        for _ in range(30):
            res = r.step([])
        assert last_speed(res) > 1.0
        assert r.step([Command("c4", 0, "resume")])["acks"][0]["reason"] == "이미 주행 중입니다"
    finally:
        r.close()


@pytest.mark.parametrize("cls", CLASSES)
def test_set_speed_caps_speed(cls):
    r = cls(SCENE, 0)
    r.start()
    try:
        for _ in range(60):
            r.step([])
        res = r.step([Command("s1", 0, "set_speed", 20.0)])
        assert res["acks"][0]["accepted"]
        speeds = []
        for _ in range(80):
            res = r.step([])
            speeds.append(last_speed(res))
            assert res["frames"][0]["v_target_kmh"] == 20.0
        assert max(speeds[-20:]) <= 20 / 3.6 + 0.8
    finally:
        r.close()


def _run_with_commands(cls, n: int, script: dict[int, list[Command]]):
    r = cls(SCENE, 0)
    r.start()
    accepted, frames = [], []
    try:
        for _ in range(n):
            k = r.k
            res = r.step(script.get(k, []))
            for a in res["acks"]:
                if a["accepted"]:
                    c = next(c for c in script[k] if c.id == a["id"])
                    accepted.append(Command(c.id, c.run, c.name, c.value, a["k"]))
            frames += res["frames"]
        nxt = r.step([])["frames"]
    finally:
        r.close()
    return accepted, frames, nxt


@pytest.mark.parametrize("cls", CLASSES)
def test_replay_reproduces_state(cls):
    script = {20: [Command("a", 0, "set_speed", 30.0)], 35: [Command("b", 0, "stop")]}
    accepted, frames, nxt_a = _run_with_commands(cls, 60, script)
    assert [c.k for c in accepted] == [20, 35]
    b = cls(SCENE, 0)  # MetaDrive는 프로세스당 하나 → A를 닫은 뒤 만든다
    b.start()
    try:
        b.replay(accepted, until_k=59)
        assert b.k == 60
        nxt_b = b.step([])["frames"]
    finally:
        b.close()
    assert nxt_a == nxt_b


def test_resume_rejects_invalid_logged_command():
    r = FakeRun(SCENE, 0)
    r.start()
    with pytest.raises(ProtocolError) as e:
        r.replay([Command("c1", 0, "resume", k=5)], until_k=10)
    assert e.value.code == "bad_resume"


def test_ended_run_rejects_commands_and_emits_no_frames():
    r = FakeRun(SCENE, 0)
    r.start()
    res = step_until(r, lambda x: x["ended"] is not None, limit=RUN_LIMIT_FRAMES)
    assert res["ended"] == "arrived"
    assert [f["k"] for f in res["frames"]] == [res["k"], res["k"] + 1]
    assert res["frames"][-1]["state"] == "ended"
    assert [e for e in res["events"] if e["kind"] == "end"][0]["outcome"] == "arrived"
    after = r.step([Command("x", 0, "stop")])
    assert after["acks"][0]["reason"] == "이미 끝난 실행입니다"
    assert after["frames"] == [] and after["events"] == []


def test_time_limit_outcome():
    r = FakeRun(SCENE, 0)
    r.start()
    r.step([Command("s", 0, "stop")])
    res = step_until(r, lambda x: x["ended"] is not None, limit=RUN_LIMIT_FRAMES)
    assert res["ended"] == "time_limit"
    assert res["frames"][-1]["k"] == RUN_LIMIT_FRAMES


def test_risk_event_fires_once_then_rearms():
    r = FakeRun(SCENE, 0, lead_speed=2.0)
    r.start()
    risks: list[int] = []

    def collect(res):
        risks.extend(e["k"] for e in res["events"] if e["kind"] == "risk")

    for _ in range(200):
        res = r.step([])
        collect(res)
        if risks:
            break
    assert len(risks) == 1 and res["events"][-1]["ttc_s"] < 2.0
    collect(r.step([Command("s", 0, "stop")]))
    for _ in range(60):  # 멈춰 있는 동안 앞차가 멀어짐 → 재무장, 다시 나지 않음
        collect(r.step([]))
    assert len(risks) == 1
    collect(r.step([Command("g", 0, "resume")]))
    for _ in range(200):
        res = r.step([])
        collect(res)
        if len(risks) == 2 or res["ended"]:
            break
    assert len(risks) == 2
