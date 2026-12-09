"""실패 자동 분류: 유형(상대 위치·곡선 여부·멈춤)과 위치(MetaDrive 블록)."""
import math

from avp.failure import BLOCK_LABEL, EGO_SIZE, block_type, classify_failure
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


def test_offroad_on_or_right_before_a_blocked_segment_is_a_map_defect():
    from avp.failure import MAP_BLOCKED

    blocked = [("3R0_0_", "3R0_1_")]
    # 막힌 조각 안에서 이탈
    f = classify_failure("out_of_road", ego(), [], "3R0_1_", 0.0, end_segment=("3R0_0_", "3R0_1_"), blocked=blocked)
    assert f == {"kind": MAP_BLOCKED, "block": "R"}
    # 바로 앞 조각 끝에서 이탈(차 앞부분이 다음 조각의 실선에 먼저 닿음)
    f = classify_failure("out_of_road", ego(), [], "3R0_0_", 0.0, end_segment=("2S0_0_", "3R0_0_"), blocked=blocked)
    assert f["kind"] == MAP_BLOCKED and f["block"] == "R"
    # 막힌 조각과 상관없는 곳의 이탈·충돌은 원래 분류
    assert classify_failure("out_of_road", ego(), [], "1C0_1_", 0.0, end_segment=("1C0_0_", "1C0_1_"),
                            blocked=blocked)["kind"] == "직선에서 실선 침범·이탈"
    assert classify_failure("crash_vehicle", ego(), [agent(4.0, 0.0)], "3R0_1_", 0.0, end_segment=("3R0_0_", "3R0_1_"),
                            blocked=blocked)["kind"] == "앞차 추돌"


# --- 실제 장면(nuScenes 기록 재생) ---
EGO = Ego(x=0, y=0, heading=0, speed=0.0, steer=0, throttle=0)


def test_real_rear_end_is_marked_as_log_replay_artifact():  # Review Focus 3
    f = classify_failure("crash_vehicle", EGO, [Agent(1, -4.5, 0, 0, 4.5, 1.9, 6)], None, 0.0, real=True)
    assert f == {"kind": "뒤차 추돌(기록 재생 차량은 반응하지 않음)", "block": None}


def test_crash_partner_matches_outcome_kind():  # Review Focus 4
    ped = Agent(1, 1.5, 0, 0, 0.7, 0.7, 1, kind="pedestrian")
    car = Agent(2, 4.0, 0, 0, 4.5, 1.9, 5)
    assert classify_failure("crash_vehicle", EGO, [ped, car], None, 0.0, real=True)["kind"] == "앞차 추돌"
    assert classify_failure("crash_object", EGO, [ped, car], None, 0.0, real=True)["kind"] == "보행자 충돌"


def test_real_object_kinds():
    cyc = Agent(1, 2.0, 0, 0, 1.8, 0.7, 4, kind="cyclist")
    cone = Agent(2, 2.0, 0, 0, 0.8, 0.8, 0, kind="object")
    assert classify_failure("crash_object", EGO, [cyc], None, 0.0, real=True)["kind"] == "자전거 충돌"
    assert classify_failure("crash_object", EGO, [cone], None, 0.0, real=True)["kind"] == "정지 물체(콘·차단봉 등) 충돌"
    assert classify_failure("crash_object", EGO, [], None, 0.0, real=True)["kind"] == "물체 충돌"


def test_real_out_of_road_and_timeouts():
    assert classify_failure("out_of_road", EGO, [], None, 0.0, real=True)["kind"] == "기록 경로에서 4m 넘게 벗어남"
    assert classify_failure("timeout", EGO, [], None, 0.0, real=True)["kind"] == "기록이 끝날 때까지 도착 못 함(멈춤)"
    moving = Ego(x=0, y=0, heading=0, speed=3.0, steer=0, throttle=0)
    assert "진행 느림" in classify_failure("timeout", moving, [], None, 0.0, real=True)["kind"]


def test_generated_map_crash_ignores_non_vehicle_neighbours():
    ped = Agent(1, 1.0, 0, 0, 0.7, 0.7, 1, kind="pedestrian")
    car = Agent(2, -4.5, 0, 0, 4.5, 1.9, 6)
    assert classify_failure("crash_vehicle", EGO, [ped, car], "1S0_0_", 0.0)["kind"] == "후방 추돌"


def test_real_partner_is_the_touching_object_not_the_nearest_center():  # 최종 검토 Important 1
    # 멈춘 내 차(4.51×1.85m) 옆 차로 차의 중심이 더 가깝지만(3.4m), 실제로 닿은 것은 바로 뒤에서 들이받은 차
    beside = Agent(1, 0.5, 3.4, 0, 4.5, 1.85, 0.0)
    behind = Agent(2, -4.5, 0.3, 0, 4.5, 1.85, 6.0)
    f = classify_failure("crash_vehicle", EGO, [beside, behind], None, 0.0, real=True, ego_size=(4.51, 1.85))
    assert f["kind"] == "뒤차 추돌(기록 재생 차량은 반응하지 않음)"
    # 자체 생성 지도도 2026-12-09부터 닿은 물체(외곽 간격) 기준 — 실행기가 늘 차 크기를 준다(결정 기록 0017)
    assert classify_failure("crash_vehicle", EGO, [beside, behind], "1S0_0_", 0.0, ego_size=EGO_SIZE)["kind"] == "후방 추돌"
    # 크기를 주지 않으면 예전 규칙(중심 거리) — 재분류가 옛 결과와 비교할 때만 쓴다
    assert classify_failure("crash_vehicle", EGO, [beside, behind], "1S0_0_", 0.0)["kind"] == "측면 충돌"


def test_ending_off_route_is_a_guidance_failure():  # 작업 10: E2E가 안내와 다른 갈래로 간 실패
    from avp.failure import OFF_ROUTE, REAL_OFF_ROUTE

    assert OFF_ROUTE == "경로 안내와 다른 길"
    assert classify_failure("out_of_road", ego(), [], "3X1_0_", 0.3, on_route=False) == {"kind": OFF_ROUTE, "block": "X"}
    # 충돌로 끝난 장면은 충돌 유형 그대로(최종 검토 Minor 4) — 어디서 부딪혔는지보다 무엇과 부딪혔는지가 실패의 내용
    assert classify_failure("crash_vehicle", ego(), [agent(3, 0)], "3X1_0_", 0.0, on_route=False)["kind"] == "앞차 추돌"
    assert classify_failure("timeout", ego(v=0.0), [], "3X1_0_", 0.0, on_route=False)["kind"] == OFF_ROUTE
    # 경로 위(기본값)면 기존 유형, 도착은 실패가 아님, 실제 장면은 기록 경로 규칙을 그대로 쓴다
    assert classify_failure("out_of_road", ego(), [], "3X1_0_", 0.3)["kind"] == "곡선에서 실선 침범·이탈"
    assert classify_failure("arrived", ego(), [], "3X1_0_", 0.0, on_route=False) is None
    assert classify_failure("out_of_road", ego(), [], None, 0.0, real=True, on_route=False)["kind"] == REAL_OFF_ROUTE


def _crash_episode(outcome="crash_vehicle", density="mid", failure=None):
    from avp.frames import Episode, EpisodeMeta, Frame, episode_to_json

    me = Ego(x=0.0, y=0.0, heading=0.0, speed=0.0, steer=0.0, throttle=-0.37)
    beside = Agent(1, 0.5, 3.4, 0, 4.5, 1.85, 0.0)  # 중심은 더 가깝지만 닿지 않은 옆 차로 차
    behind = Agent(2, -4.5, 0.3, 0, 4.5, 1.85, 6.0)  # 실제로 들이받은 뒤차
    fr = (Frame(t=0.0, ego=me, others=(beside, behind), plan=None), Frame(t=0.1, ego=me, others=(beside, behind), plan=None))
    meta = EpisodeMeta(scene_id=f"test-{density}-10000", split="test", density=density, seed=10000, driver="v2",
                       driver_version="1.1.0", dt=0.1, metadrive_version="0.4.3", code_commit="abc1234")
    return episode_to_json(Episode(meta=meta, frames=fr, outcome=outcome, metrics={"route_completion": 0.5},
                                   failure=failure or {"kind": "측면 충돌", "block": "S"}))


def test_relabel_names_the_touching_car_and_keeps_the_block():  # 저장된 결과를 다시 분류 (결정 기록 0017)
    from avp.failure import relabel_crash

    assert relabel_crash(_crash_episode()) == {"kind": "후방 추돌", "block": "S"}
    assert relabel_crash(_crash_episode(failure={"kind": "후방 추돌", "block": "S"})) is None  # 이미 맞으면 바꿀 것 없음
    assert relabel_crash(_crash_episode(outcome="timeout", failure={"kind": "멈춤", "block": "S"})) is None
    assert relabel_crash(_crash_episode(density="real")) is None  # 실제 장면은 처음부터 닿은 물체 기준


def test_relabel_map_blocked_uses_where_the_car_ended():  # 결정 기록 0018: 차가 지날 틈이 없는 조각
    from avp.failure import MAP_BLOCKED, relabel_map_blocked

    ep = _crash_episode(outcome="out_of_road", failure={"kind": "직선에서 실선 침범·이탈", "block": "r"})
    blocked = [["3r0_0_", "3r0_1_"]]
    assert relabel_map_blocked(ep, ("3r0_0_", "3r0_1_"), blocked) == {"kind": MAP_BLOCKED, "block": "r"}
    assert relabel_map_blocked(ep, ("2C0_1_", "3r0_0_"), blocked) == {"kind": MAP_BLOCKED, "block": "r"}  # 바로 앞 조각
    assert relabel_map_blocked(ep, ("1O0_0_", "1O0_1_"), blocked) is None
    assert relabel_map_blocked(ep, None, blocked) is None
    already = _crash_episode(outcome="out_of_road", failure={"kind": MAP_BLOCKED, "block": "r"})
    assert relabel_map_blocked(already, ("3r0_0_", "3r0_1_"), blocked) is None
    assert relabel_map_blocked(_crash_episode(), ("3r0_0_", "3r0_1_"), blocked) is None  # 충돌은 그대로
    real = _crash_episode(outcome="out_of_road", density="real", failure={"kind": "x", "block": None})
    assert relabel_map_blocked(real, ("3r0_0_", "3r0_1_"), blocked) is None
