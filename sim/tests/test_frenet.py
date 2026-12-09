"""Frenet 후보 궤적·충돌 검사·비용 선택 (MetaDrive 없음)."""
import numpy as np
import pytest

from avp.frenet import generate, poly, predict, quartic, quintic, select, to_xy


def test_quintic_meets_boundary_conditions():
    c = quintic(0.0, 0.5, 0.0, 3.5, 0.0, 0.0, 4.0)
    t = np.array([0.0, 4.0])
    assert poly(c, t) == pytest.approx([0.0, 3.5])
    assert poly(c, t, 1) == pytest.approx([0.5, 0.0], abs=1e-9)
    assert poly(c, t, 2) == pytest.approx([0.0, 0.0], abs=1e-9)


def test_quartic_meets_boundary_conditions():
    c = quartic(0.0, 10.0, 0.0, 14.0, 0.0, 3.0)
    assert poly(c, np.array([0.0]), 1)[0] == pytest.approx(10.0)
    assert poly(c, np.array([3.0]), 1)[0] == pytest.approx(14.0)
    assert poly(c, np.array([3.0]), 2)[0] == pytest.approx(0.0, abs=1e-9)


def test_to_xy_straight_path_left_is_positive_y():
    path = np.array([[x, 0.0] for x in range(50)], dtype=float)
    assert to_xy(path, np.array([10.0]), np.array([3.5]))[0] == pytest.approx([10.0, 3.5])


def test_candidates_hold_target_after_horizon():
    cands = generate(0, 10, 0, 0, 0, 0, d_targets=[3.5], v_targets=[14], horizons=[2.0], total=4.0)
    c = cands[0]
    assert c.t[-1] == pytest.approx(4.0) and c.d[-1] == pytest.approx(3.5) and c.v[-1] == pytest.approx(14.0)
    assert np.all(np.diff(c.s) >= 0)


def test_free_road_keeps_lane_and_speed():
    cands = generate(0, 10, 0, 0, 0, 0, d_targets=[0.0, 3.5], v_targets=[10, 14], horizons=[3, 4])
    best = select(cands, predict([], cands[0].t), d_current=0.0, v_desired=14.0)
    assert best.d_target == 0.0 and best.v_target == 14


def test_slow_lead_in_lane_with_free_left_lane_changes_lane():
    cands = generate(0, 12, 0, 0, 0, 0, d_targets=[0.0, 3.5], v_targets=[6, 9, 12], horizons=[3, 4])
    pred = predict([(25.0, 0.0, 3.0)], cands[0].t)  # 25m 앞, 같은 차선, 3m/s
    assert select(cands, pred, d_current=0.0, v_desired=14.0).d_target == 3.5


def test_all_lanes_blocked_returns_none():  # Review Focus 2 (상위에서 비상 감속)
    cands = generate(0, 12, 0, 0, 0, 0, d_targets=[0.0, 3.5], v_targets=[12], horizons=[3])
    pred = predict([(8.0, 0.0, 0.0), (8.0, 3.5, 0.0)], cands[0].t)
    assert select(cands, pred, d_current=0.0, v_desired=14.0) is None


def test_stopping_candidate_survives_when_blocked_ahead_far():
    cands = generate(0, 8, 0, 0, 0, 0, d_targets=[0.0], v_targets=[0.0, 8.0], horizons=[3, 4])
    pred = predict([(30.0, 0.0, 0.0)], cands[0].t)  # 30m 앞 정지 차량, 옆 차선 없음 (4초 안에 닿는 거리)
    best = select(cands, pred, d_current=0.0, v_desired=8.0)
    assert best is not None and best.v_target == 0.0


def test_offset_from_lane_center_prefers_quick_return():
    # 차선 중심에서 0.5m 벗어나 있고 앞이 비었으면, 천천히(5초) 돌아오는 후보보다 빨리(3초) 돌아오는 후보
    cands = generate(0, 10, 0, 0.5, 0.4, 0, d_targets=[0.0], v_targets=[10], horizons=[3, 5])
    assert select(cands, predict([], cands[0].t), d_current=0.0, v_desired=10.0).T == 3


def test_predict_xy_crossing_vehicle_enters_path():
    from avp.frenet import predict_xy

    path = np.array([[x, 0.0] for x in range(80)], dtype=float)
    t = np.arange(0.0, 4.05, 0.1)
    # 30m 앞, 경로 오른쪽 10m에서 북쪽(+y)으로 5m/s → 2초 뒤 경로(d≈0)를 가로지름
    pred = predict_xy([(30.0, -10.0, np.pi / 2, 5.0)], t, path)
    assert pred.shape == (1, len(t), 2)
    assert pred[0, 0] == pytest.approx([30.0, -10.0], abs=0.1)
    assert pred[0, 20] == pytest.approx([30.0, 0.0], abs=0.1)


def test_crossing_vehicle_makes_full_speed_collide_and_slowing_survive():
    from avp.frenet import predict_xy

    path = np.array([[x, 0.0] for x in range(120)], dtype=float)
    cands = generate(0, 12, 0, 0, 0, 0, d_targets=[0.0], v_targets=[0.0, 12.0], horizons=[3, 4])
    pred = predict_xy([(30.0, -10.0, np.pi / 2, 5.0)], cands[0].t, path)
    best = select(cands, pred, d_current=0.0, v_desired=12.0)
    assert best is not None and best.v_target == 0.0


def test_touches_lines_finds_a_line_across_the_path():
    from avp.frenet import touches_lines

    xy = np.stack([np.linspace(0, 40, 41), np.zeros(41)], axis=1)  # x축을 따라 가는 궤적
    across = np.array([[20.0, -2.0], [20.0, 0.0], [20.0, 2.0]])  # 궤적을 가로지르는 선
    beside = np.array([[x, 1.75] for x in range(0, 41)], dtype=float)  # 차선 경계(1.75m 옆)
    assert touches_lines(xy, across, clearance=1.05)
    assert not touches_lines(xy, beside, clearance=1.05)
    assert not touches_lines(xy, np.zeros((0, 2)), clearance=1.05)


def test_lane_change_needs_a_bigger_gap_than_lane_keeping():
    # 왼쪽 차선 8m 뒤에 같은 속도로 오는 차: 차선 유지 기준(5.5m)이면 끼어들 수 있지만, 변경 기준(10m)이면 안 됨
    cands = generate(0, 12, 0, 0, 0, 0, d_targets=[0.0, 3.5], v_targets=[3, 12], horizons=[3])
    pred = predict([(25.0, 0.0, 3.0), (-8.0, 3.5, 12.0)], cands[0].t)
    assert select(cands, pred, d_current=0.0, v_desired=14.0, change_length=5.5).d_target == 3.5
    assert select(cands, pred, d_current=0.0, v_desired=14.0, change_length=10.0).d_target == 0.0


def _steady(v):
    return generate(0, v, 0, 0, 0, 0, d_targets=[0.0], v_targets=[v], horizons=[3.0])[0]


def test_collides_keeps_a_time_gap_to_the_car_ahead():  # v2 1.1.0: 앞차와 1m만 띄우던 것(결정 기록 0016)
    from avp.frenet import collides

    c = _steady(10.0)
    ahead = np.stack([6.0 + 10.0 * c.t, np.zeros_like(c.t)], -1)[None]  # 같은 속도, 중심 6m 앞(범퍼 약 1.4m)
    behind = np.stack([-6.0 + 10.0 * c.t, np.zeros_like(c.t)], -1)[None]
    assert not collides(c, ahead) and not collides(c, ahead, headway=0.0, standstill=0.0)  # 1.0.0 그대로
    assert collides(c, ahead, headway=1.0)  # 10 m/s × 1초 = 10m를 더 띄워야 함
    assert not collides(c, behind, headway=1.0, standstill=1.0)  # 뒤차에는 간격을 더하지 않는다


def test_collides_keeps_a_margin_when_stopped():
    from avp.frenet import collides

    c = _steady(0.0)
    stopped = np.stack([6.0 + 0.0 * c.t, np.zeros_like(c.t)], -1)[None]
    assert not collides(c, stopped) and collides(c, stopped, standstill=1.0)


def test_select_passes_the_time_gap():
    # 같은 속도 앞차가 중심 16m 앞: 그대로(10 m/s)는 1초 간격(5.5 + 10m)을 지키지만, 14 m/s로 빨라지면 못 지킨다
    cands = generate(0, 10, 0, 0, 0, 0, d_targets=[0.0], v_targets=[10.0, 14.0], horizons=[3.0])
    pred = np.stack([16.0 + 10.0 * cands[0].t, np.zeros_like(cands[0].t)], -1)[None]
    assert select(cands, pred, d_current=0.0, v_desired=14.0).v_target == 14.0
    assert select(cands, pred, d_current=0.0, v_desired=14.0, headway=1.0).v_target == 10.0


def test_select_has_nothing_when_already_inside_the_time_gap():  # 이미 간격 안이면 상위(v2)가 비상 감속 — 끼어들기 대응
    cands = generate(0, 10, 0, 0, 0, 0, d_targets=[0.0], v_targets=[0.0, 10.0], horizons=[3.0])
    pred = np.stack([12.0 + 10.0 * cands[0].t, np.zeros_like(cands[0].t)], -1)[None]
    assert select(cands, pred, d_current=0.0, v_desired=10.0) is not None
    assert select(cands, pred, d_current=0.0, v_desired=10.0, headway=1.0) is None


def test_blockers_names_the_objects_that_rule_out_candidates():  # 비상 감속 때 '무엇이 막았나'를 기록 (12-09 사전 점검)
    from avp.frenet import blockers

    cands = generate(0, 10, 0, 0, 0, 0, d_targets=[0.0], v_targets=[0.0, 10.0], horizons=[3.0])
    t = cands[0].t
    inside_gap = np.stack([12.0 + 10.0 * t, np.zeros_like(t)], -1)  # 같은 줄 앞차, 1초 간격 안 → 모든 후보를 막음
    far_behind = np.stack([-40.0 + 10.0 * t, np.zeros_like(t)], -1)  # 한참 뒤 → 아무것도 막지 않음
    next_lane = np.stack([0.0 + 10.0 * t, 3.5 + 0.0 * t], -1)  # 옆 차로 → 유지 후보를 막지 않음
    pred = np.stack([far_behind, inside_gap, next_lane])
    assert select(cands, pred, d_current=0.0, v_desired=10.0, headway=1.0) is None
    assert blockers(cands, pred, d_current=0.0, headway=1.0) == [1]
    assert blockers(cands, pred[[0, 2]], d_current=0.0, headway=1.0) == []


def test_blockers_skip_candidates_outside_the_accel_limits():  # select가 검사 전에 버리는 후보는 '막힘'의 근거가 아님
    from avp.frenet import blockers

    cands = generate(0, 10, 0, 0, 0, 0, d_targets=[0.0], v_targets=[0.0], horizons=[1.0])  # 1초에 10 m/s → 0: 한계 밖
    t = cands[0].t
    pred = np.stack([12.0 + 0.0 * t, np.zeros_like(t)], -1)[None]
    assert blockers(cands, pred, d_current=0.0) == []
