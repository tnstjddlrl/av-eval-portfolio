"""실패 자동 분류: 유형(상대 위치·곡선 여부·멈춤)과 위치(MetaDrive 블록)."""
import math

from avp.failure import BLOCK_LABEL, block_type, classify_failure
from avp.frames import Agent, Ego


def ego(x=0.0, y=0.0, h=0.0, v=5.0):
    return Ego(x=x, y=y, heading=h, speed=v, steer=0.0, throttle=0.0)


def agent(x, y, h=0.0):
    return Agent(id=1, x=x, y=y, heading=h, length=4.5, width=1.8, speed=3.0)


def test_block_type():
    assert block_type("2X0_0_") == "X" and block_type("1C0_1_") == "C" and block_type(">>") == "I"
    assert block_type("3O0_0_") == "O" and block_type("weird") == "?" and block_type("12$0_0_") == "$"
    assert set("SCXTOrR?I") <= set(BLOCK_LABEL)


def test_crash_kinds_by_relative_position():
    assert classify_failure("crash_vehicle", ego(), [agent(4.0, 0.2)], "2X0_0_", 0.0) == {"kind": "앞차 추돌", "block": "X"}
    assert classify_failure("crash_vehicle", ego(), [agent(-4.0, 0.0)], "1C0_1_", 0.0)["kind"] == "후방 추돌"
    assert classify_failure("crash_vehicle", ego(), [agent(0.3, 2.0)], None, 0.0) == {"kind": "측면 충돌", "block": "?"}


def test_nearest_other_decides():
    others = [agent(30.0, 0.0), agent(-3.0, 0.5)]
    assert classify_failure("crash_vehicle", ego(), others, "1S0_0_", 0.0)["kind"] == "후방 추돌"


def test_heading_is_respected():  # 북쪽(π/2)을 향할 때 같은 방향으로 가는 위쪽 차가 앞차
    assert classify_failure("crash_vehicle", ego(h=math.pi / 2), [agent(0.0, 4.0, math.pi / 2)], "1S0_0_", 0.0)["kind"] == "앞차 추돌"


def test_crossing_and_oncoming_vehicles_by_relative_heading():
    # 위치가 앞이어도 상대가 직각으로 달리면 교차·회전 차량, 거의 반대면 마주 오는 차
    assert classify_failure("crash_vehicle", ego(), [agent(3.0, -2.5, 1.7)], "2X0_0_", 0.0)["kind"] == "교차·회전 차량과 충돌"
    assert classify_failure("crash_vehicle", ego(), [agent(4.0, 0.5, 3.0)], "2X0_0_", 0.0)["kind"] == "마주 오는 차와 충돌"
    assert classify_failure("crash_vehicle", ego(), [agent(4.0, 0.5, -0.3)], "2X0_0_", 0.0)["kind"] == "앞차 추돌"


def test_crash_without_others_is_unknown_position():  # Review Focus 4
    assert classify_failure("crash_vehicle", ego(), [], "2X0_0_", 0.0)["kind"] == "차량 충돌(상대 위치 불명)"


def test_offroad_curve_vs_straight_object_and_timeout():
    assert classify_failure("out_of_road", ego(), [], "1C0_0_", 0.3)["kind"] == "곡선에서 실선 침범·이탈"
    assert classify_failure("out_of_road", ego(), [], "1S0_0_", -0.2)["kind"] == "곡선에서 실선 침범·이탈"
    assert classify_failure("out_of_road", ego(), [], "1S0_0_", 0.0)["kind"] == "직선에서 실선 침범·이탈"
    assert classify_failure("crash_object", ego(), [], "1S0_0_", 0.0)["kind"] == "물체 충돌"
    assert classify_failure("timeout", ego(v=0.1), [], "1S0_0_", 0.0)["kind"] == "멈춤"
    assert classify_failure("timeout", ego(v=3.0), [], "1S0_0_", 0.0)["kind"] == "시간 초과(진행 느림)"
    assert classify_failure("arrived", ego(), [], "1S0_0_", 0.0) is None
