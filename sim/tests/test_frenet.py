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
