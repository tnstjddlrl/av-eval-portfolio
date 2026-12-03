"""FastAPI 관제 서버: 상태 확인·CORS, 세션 흐름, 깨진 입력, 횟수·동시 세션 제한, Origin, 끊김 정리."""
import asyncio
import json
import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from avp.live.fake import FakeRun
from avp.live.handle import LocalRunHandle
from avp.live.run import LiveScene
from avp.live.server import LiveConfig, RateLimiter, create_app

SCENES = [LiveScene("dev-low-00001", "low", 1, "가"), LiveScene("dev-mid-00002", "mid", 2, "나")]


class Tracked(LocalRunHandle):
    made: list = []

    def __init__(self, run_obj):
        super().__init__(run_obj)
        Tracked.made.append(self)


class Blocking(LocalRunHandle):
    """step이 끝나지 않는 실행 — 세션을 열어 둔 채로 다른 연결을 시험할 때."""

    async def step(self, cmds):
        await asyncio.Event().wait()


def fake_factory(scene, run):
    return Tracked(FakeRun(scene, run))


def make_client(**kw) -> TestClient:
    cfg = dict(scenes=SCENES, factory=fake_factory, tick_s=0.002)
    cfg.update(kw)
    return TestClient(create_app(LiveConfig(**cfg)))


def recv_until(ws, pred, limit=5000) -> list:
    got = []
    for _ in range(limit):
        m = ws.receive_json()
        got.append(m)
        if pred(m):
            return got
    raise AssertionError("기다린 메시지가 오지 않음")


def test_health_and_cors():
    c = make_client()
    r = c.get("/health", headers={"Origin": "http://localhost:5173"})
    assert r.status_code == 200 and r.json()["ok"] is True and r.json()["schema"] == "avp.live/1"
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"
    r = c.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers


def test_start_streams_until_end():
    with make_client() as c, c.websocket_connect("/live") as ws:
        ws.send_json({"type": "start"})
        msgs = recv_until(ws, lambda m: m["type"] == "end")
        assert msgs[0]["type"] == "ready" and [m["type"] for m in msgs[1:3]] == ["map", "map"]
        assert any(m["type"] == "frame" for m in msgs)
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()


def test_command_roundtrip():
    with make_client(tick_s=0.01) as c, c.websocket_connect("/live") as ws:
        ws.send_json({"type": "start"})
        recv_until(ws, lambda m: m["type"] == "frame")
        ws.send_json({"type": "command", "id": "c1", "run": 0, "name": "stop"})
        ws.send_json({"type": "ping", "id": 3})
        msgs = recv_until(ws, lambda m: m["type"] == "event" and m.get("state") == "stopping")
        acks = [m for m in msgs if m["type"] == "ack"]
        assert acks and acks[0]["accepted"] and acks[0]["id"] == "c1"
        assert {"type": "pong", "id": 3} in msgs


def test_bad_message_keeps_session():
    with make_client(tick_s=0.01) as c, c.websocket_connect("/live") as ws:
        ws.send_json({"type": "start"})
        recv_until(ws, lambda m: m["type"] == "frame")
        ws.send_text("not json")
        ws.send_json({"type": "command", "id": "x", "run": 0, "name": "set_speed", "value": 99})
        msgs = recv_until(ws, lambda m: m["type"] == "ack")
        errors = [m for m in msgs if m["type"] == "error"]
        assert errors and errors[0]["code"] == "bad_request"
        assert msgs[-1]["accepted"] is False and "10~60km/h" in msgs[-1]["reason"]
        rest = recv_until(ws, lambda m: m["type"] == "end")
        assert any(m["type"] == "frame" for m in rest)


def test_rate_limit_and_busy():
    with make_client(rate=(2, 60.0)) as c:
        for _ in range(2):
            with c.websocket_connect("/live") as ws:
                ws.send_json({"type": "start"})
                assert ws.receive_json()["type"] == "ready"
        with c.websocket_connect("/live") as ws:
            ws.send_json({"type": "start"})
            assert ws.receive_json()["code"] == "rate_limited"

    with make_client(max_sessions=1, factory=lambda s, r: Blocking(FakeRun(s, r))) as c:
        with c.websocket_connect("/live") as first:
            first.send_json({"type": "start"})
            assert first.receive_json()["type"] == "ready"
            assert c.get("/health").json()["busy"] is True
            with c.websocket_connect("/live") as second:
                second.send_json({"type": "start"})
                m = second.receive_json()
                assert m["code"] == "busy" and "1개" in m["message"]


def test_origin_rejected():
    with make_client() as c:
        with pytest.raises(WebSocketDisconnect) as e:
            with c.websocket_connect("/live", headers={"origin": "https://evil.example"}) as ws:
                ws.receive_json()
        assert e.value.code == 1008


def test_first_message_timeout():
    with make_client(first_msg_timeout_s=0.05) as c, c.websocket_connect("/live") as ws:
        assert ws.receive_json()["code"] == "timeout"


def test_disconnect_closes_handles():
    Tracked.made.clear()
    with make_client(tick_s=0.05) as c:
        with c.websocket_connect("/live") as ws:
            ws.send_json({"type": "start"})
            recv_until(ws, lambda m: m["type"] == "frame")
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and not all(h.closed for h in Tracked.made):
            time.sleep(0.02)
    assert len(Tracked.made) == 2 and all(h.closed for h in Tracked.made)


def test_resume_unknown_scene():
    with make_client() as c, c.websocket_connect("/live") as ws:
        ws.send_text(json.dumps({"type": "resume", "session": {"id": "s", "scenes": ["dev-low-99999"]},
                                 "commands": [], "last_k": [3]}))
        assert ws.receive_json()["code"] == "bad_resume"


def test_resume_over_websocket_continues():
    with make_client() as c, c.websocket_connect("/live") as ws:
        ws.send_text(json.dumps({"type": "resume", "session": {"id": "s9", "scenes": [s.scene_id for s in SCENES]},
                                 "commands": [{"id": "a", "run": 0, "name": "stop", "k": 2}], "last_k": [5, 5]}))
        msgs = recv_until(ws, lambda m: m["type"] == "frame")
        assert msgs[0]["resumed_from"] == [5, 5] and msgs[-1]["k"] == 6


def test_rate_limiter_window():
    now = [0.0]
    rl = RateLimiter(2, 60.0, lambda: now[0])
    assert rl.allow("a") and rl.allow("a") and not rl.allow("a") and rl.allow("b")
    now[0] = 60.1
    assert rl.allow("a")


class SlowReplay(LocalRunHandle):
    """빨리 감기가 오래 걸리는 실행(잘게 잠들어 취소될 수 있다). 만든 것은 made에 모은다."""
    made: list = []
    seconds = 1.0

    def __init__(self, run_obj):
        super().__init__(run_obj)
        SlowReplay.made.append(self)

    async def replay(self, cmds, until_k):
        for _ in range(int(self.seconds / 0.02)):
            await asyncio.sleep(0.02)
        return await super().replay(cmds, until_k)


def _resume_text(last_k=(5, 5)):
    return json.dumps({"type": "resume", "session": {"id": "s9", "scenes": [s.scene_id for s in SCENES]},
                       "commands": [], "last_k": list(last_k)})


def test_ping_answered_during_resume_fast_forward():  # 최종 검토 C1: 빨리 감는 동안에도 pong이 나가야 화면이 끊지 않는다
    SlowReplay.made.clear()
    SlowReplay.seconds = 1.0
    with make_client(factory=lambda s, r: SlowReplay(FakeRun(s, r))) as c, c.websocket_connect("/live") as ws:
        ws.send_text(_resume_text())
        ws.send_json({"type": "ping", "id": 1})
        assert ws.receive_json() == {"type": "pong", "id": 1}
        msgs = recv_until(ws, lambda m: m["type"] == "ready")
        assert msgs[-1]["resumed_from"] == [5, 5]


def test_disconnect_during_fast_forward_closes_handles_promptly():  # 최종 검토 C1: 끊기면 빨리 감기를 멈추고 바로 닫는다
    SlowReplay.made.clear()
    SlowReplay.seconds = 5.0
    with make_client(factory=lambda s, r: SlowReplay(FakeRun(s, r))) as c, c.websocket_connect("/live") as ws:
        ws.send_text(_resume_text())
        time.sleep(0.3)
        ws.close()
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline and not (SlowReplay.made and all(h.closed for h in SlowReplay.made)):
            time.sleep(0.02)
        closed = bool(SlowReplay.made) and all(h.closed for h in SlowReplay.made)
    assert closed


@pytest.mark.parametrize("raw", ["[" * 3000, '{"type":"command","id":"c","run":0,"name":"set_speed","value":' + "9" * 400 + "}"])
def test_pathological_message_keeps_session(raw):  # 최종 검토: 깊은 중첩·거대한 정수도 그 메시지만 거절
    with make_client(tick_s=0.01) as c, c.websocket_connect("/live") as ws:
        ws.send_json({"type": "start"})
        recv_until(ws, lambda m: m["type"] == "frame")
        ws.send_text(raw)
        msgs = recv_until(ws, lambda m: m["type"] == "error")
        assert msgs[-1]["code"] == "bad_request"
        rest = recv_until(ws, lambda m: m["type"] == "end")
        assert any(m["type"] == "frame" for m in rest)


def test_start_failure_is_reported_not_hung():  # 최종 검토 후속: 실행을 못 띄우면 이유를 보내고 닫는다
    def broken(scene, run):
        raise RuntimeError("프로세스를 만들 수 없음")

    with make_client(factory=broken) as c, c.websocket_connect("/live") as ws:
        ws.send_json({"type": "start"})
        m = ws.receive_json()
        assert m["code"] == "sim_error" and "준비하지 못했습니다" in m["message"]


def test_busy_refusal_does_not_use_rate_limit():  # 사소 6
    with make_client(max_sessions=1, rate=(2, 60.0), factory=lambda s, r: Blocking(FakeRun(s, r))) as c:
        with c.websocket_connect("/live") as first:
            first.send_json({"type": "start"})
            assert first.receive_json()["type"] == "ready"
            with c.websocket_connect("/live") as second:
                second.send_json({"type": "start"})
                assert second.receive_json()["code"] == "busy"
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline and c.get("/health").json()["busy"]:
            time.sleep(0.02)
        with c.websocket_connect("/live") as third:
            third.send_json({"type": "start"})
            assert third.receive_json()["type"] == "ready"


def test_serve_limits_websocket_message_size(monkeypatch):  # 사소 1: 서버가 거대한 메시지를 메모리에 다 받기 전에 끊는다
    import uvicorn

    from avp.live import server as srv

    seen = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, **kw: seen.update(kw))
    srv.serve(SCENES, "127.0.0.1", 8765, factory=fake_factory)
    assert seen["ws_max_size"] == srv.WS_MAX_BYTES and srv.WS_MAX_BYTES <= 1 << 20
    assert seen["host"] == "127.0.0.1" and seen["port"] == 8765
