"""예측 궤적 추종기: v1과 같은 Pure Pursuit + 궤적이 말하는 속도. 퇴화한 출력은 제동."""
import math

import numpy as np
import pytest

from avp.e2e.follow import FollowParams, follow_waypoints

MAX_STEER = math.radians(40.0)


def _line(v: float, dy_per_s: float = 0.0) -> np.ndarray:
    t = np.arange(1, 7) * 0.5
    return np.stack([v * t, dy_per_s * t ** 2], axis=1)


def test_straight_waypoints_hold_speed_and_zero_steer():
    steer, thr = follow_waypoints(_line(10.0), 10.0, MAX_STEER)
    assert abs(steer) < 1e-6 and abs(thr) < 0.05


def test_left_curve_steers_left_right_curve_right():
    left, _ = follow_waypoints(_line(10.0, 2.0), 10.0, MAX_STEER)
    right, _ = follow_waypoints(_line(10.0, -2.0), 10.0, MAX_STEER)
    assert left > 0.01 and right < -0.01


def test_slowing_waypoints_brake_and_faster_accelerate():
    _, brake = follow_waypoints(_line(4.0), 10.0, MAX_STEER)
    _, gas = follow_waypoints(_line(12.0), 6.0, MAX_STEER)
    assert brake < 0 < gas


@pytest.mark.parametrize("wp", [
    np.full((6, 2), np.nan),
    np.array([[np.inf, 0.0]] * 6),
    -_line(5.0),  # 모두 내 차 뒤
    np.zeros((6, 2)),  # 모두 제자리
    np.array([[0.4, 0.0]] * 6),  # 모두 0.5m 안쪽 앞
])
@pytest.mark.parametrize("speed", [0.0, 8.0])
def test_follow_degenerate_waypoints_brakes(wp, speed):  # Review Focus 3
    steer, thr = follow_waypoints(wp, speed, MAX_STEER)
    assert math.isfinite(steer) and math.isfinite(thr)
    assert steer == 0.0 and thr < 0


def test_params_default_match_v1_lookahead():
    p = FollowParams()
    assert (p.k_lookahead, p.min_lookahead) == (0.8, 5.0)


def test_huge_outputs_brake_without_hanging():  # 최종 검토 Minor 1: 촘촘히 잇기가 거리에 비례해 멈춤
    import time

    wp = _line(5.0) * 1e5  # 끝점 약 1,500km — 유한하지만 말이 안 되는 출력
    t0 = time.perf_counter()
    steer, thr = follow_waypoints(wp, 5.0, MAX_STEER)
    assert time.perf_counter() - t0 < 0.2
    assert steer == 0.0 and thr < 0
