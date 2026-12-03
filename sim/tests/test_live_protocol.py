"""실시간 관제 메시지 형식과 입력 검증."""
import pytest

from avp.frames import Agent, Ego, Frame, agent_row, ego_row, plan_rows
from avp.live.protocol import (MAX_COMMANDS, RUN_LIMIT_FRAMES, Command, ProtocolError, ResumeRequest,
                               check_command, frame_msg, parse_client, validate_resume)

PRESET = ["dev-low-00001", "dev-mid-00002", "dev-high-00003", "dev-mid-00004"]


def test_parse_command_ok():
    kind, cmd = parse_client('{"type":"command","id":"c1","run":2,"name":"set_speed","value":30}')
    assert kind == "command"
    assert cmd == Command("c1", 2, "set_speed", 30.0)
    assert parse_client('{"type":"command","id":"c2","run":0,"name":"stop"}') == ("command", Command("c2", 0, "stop"))
    assert parse_client('{"type":"start"}') == ("start", None)
    assert parse_client('{"type":"ping","id":7}') == ("ping", 7)


@pytest.mark.parametrize("raw", [
    "not json",
    b"x" * 70000,
    '{"type":"command","id":"c","run":"1","name":"stop"}',
    '{"type":"command","id":"c","run":true,"name":"stop"}',
    '{"type":"command","id":"c","run":0,"name":"fly"}',
    '{"type":"command","id":"c","run":0,"name":"set_speed","value":"abc"}',
    '{"type":"command","id":"c","run":0,"name":"set_speed","value":NaN}',
    '{"type":"command","id":"c","run":0,"name":"set_speed","value":Infinity}',
    '{"type":"command","id":"c","run":0,"name":"set_speed"}',
    '{"type":"command","run":0,"name":"stop"}',
    '{"type":"command","id":"' + "c" * 33 + '","run":0,"name":"stop"}',
    '{"type":"hello"}',
    "[]",
])
def test_parse_rejects_bad_inputs(raw):
    with pytest.raises(ProtocolError) as e:
        parse_client(raw)
    assert e.value.code == "bad_request"
    assert e.value.message


def test_check_command_values():
    assert "10~60km/h" in check_command(Command("c", 0, "set_speed", 9.9), 4)
    assert "10~60km/h" in check_command(Command("c", 0, "set_speed", 60.1), 4)
    assert check_command(Command("c", 0, "set_speed", 10.0), 4) is None
    assert check_command(Command("c", 0, "set_speed", 60.0), 4) is None
    assert check_command(Command("c", 4, "stop"), 4) == "없는 실행입니다"
    assert check_command(Command("c", 3, "stop"), 4) is None
    assert check_command(Command("c", 1, "resume"), 4) is None


def _resume(**kw) -> ResumeRequest:
    base = dict(session_id="s1", scenes=tuple(PRESET[:2]),
                commands=(Command("c1", 0, "stop", k=5), Command("c2", 1, "set_speed", 30.0, k=8)),
                last_k=(10, 12))
    base.update(kw)
    return ResumeRequest(**base)


def test_parse_resume_ok():
    raw = ('{"type":"resume","session":{"id":"s1","scenes":["dev-low-00001","dev-mid-00002"]},'
           '"commands":[{"id":"c1","run":0,"name":"stop","k":5},{"id":"c2","run":1,"name":"set_speed","value":30,"k":8}],'
           '"last_k":[10,12]}')
    kind, req = parse_client(raw)
    assert kind == "resume" and req == _resume()
    validate_resume(req, PRESET)


@pytest.mark.parametrize("req", [
    _resume(scenes=("dev-low-00001", "dev-mid-99999")),
    _resume(scenes=tuple(PRESET) + ("dev-low-00001",), last_k=(1, 1, 1, 1, 1)),
    _resume(last_k=(10,)),
    _resume(last_k=(10, RUN_LIMIT_FRAMES + 1)),
    _resume(commands=(Command("c1", 0, "stop", k=11),)),
    _resume(commands=(Command("c1", 2, "stop", k=1),)),
    _resume(commands=tuple(Command(f"c{i}", 0, "set_speed", 30.0, k=1) for i in range(MAX_COMMANDS + 1))),
    _resume(commands=(Command("c1", 0, "stop", k=1), Command("c1", 1, "stop", k=2))),
    _resume(commands=(Command("c1", 0, "set_speed", 99.0, k=1),)),
    _resume(commands=(Command("c1", 0, "stop", k=None),)),
])
def test_parse_resume_rejects_tampering(req):
    with pytest.raises(ProtocolError) as e:
        validate_resume(req, PRESET)
    assert e.value.code == "bad_resume"


def test_frame_msg_uses_episode_rows():
    f = Frame(t=0.5, ego=Ego(1.234, 2.345, 0.1234, 5.678, 0.12, -0.34),
              others=(Agent(3, 10.0, 1.0, 0.0, 4.5, 1.9, 7.0),), plan=((1.0, 2.0), (3.0, 4.0)))
    m = frame_msg(0, 5, f, "driving", 50.0, 0.1)
    assert m["type"] == "frame" and m["run"] == 0 and m["k"] == 5 and m["t"] == 0.5
    assert m["ego"] == ego_row(f.ego)
    assert m["others"] == [agent_row(a) for a in f.others]
    assert m["plan"] == plan_rows(f.plan)
    assert m["state"] == "driving" and m["v_target_kmh"] == 50.0 and m["progress"] == 0.1


@pytest.mark.parametrize("raw", ["[" * 3000, '{"type":"command","id":"c","run":0,"name":"set_speed","value":' + "9" * 400 + "}"])
def test_parse_rejects_pathological_inputs(raw):  # 최종 검토: RecursionError·OverflowError도 bad_request
    with pytest.raises(ProtocolError) as e:
        parse_client(raw)
    assert e.value.code == "bad_request"


def test_size_limit_counts_utf8_bytes():  # 사소 1: 한글 3만 자(약 90KB)는 글자 수로는 한도 안이지만 바이트로는 넘는다
    raw = '{"type":"command","id":"c","run":0,"name":"stop","x":"' + "가" * 30000 + '"}'
    assert len(raw) < 65536 < len(raw.encode("utf-8"))
    with pytest.raises(ProtocolError) as e:
        parse_client(raw)
    assert "너무 깁니다" in e.value.message


def test_resume_allows_no_frame_received():  # 사소 3: 프레임을 하나도 못 받았으면 last_k = -1 (프레임 0부터 이어받음)
    validate_resume(_resume(commands=(), last_k=(-1, -1)), PRESET)
    with pytest.raises(ProtocolError):
        validate_resume(_resume(commands=(), last_k=(-2, 0)), PRESET)
    with pytest.raises(ProtocolError):
        validate_resume(_resume(commands=(Command("c1", 0, "stop", k=0),), last_k=(-1, 0)), PRESET)
