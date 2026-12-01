"""MetaDrive 없는 제어 순수 함수 테스트."""
import math

import numpy as np
import pytest

from avp.control import accel_to_throttle, find_lead, idm_accel, pure_pursuit, steer_to_action

STRAIGHT = np.array([[x, 0.0] for x in range(0, 60)], dtype=float)


def test_pp_straight_path_zero_steer():
    assert abs(pure_pursuit(0, 0, 0.0, 10.0, STRAIGHT)) < 1e-6


def test_pp_target_on_left_steers_left():
    path = np.array([[x, 0.05 * x * x] for x in np.linspace(0, 30, 60)])
    assert pure_pursuit(0, 0, 0.0, 10.0, path) > 0


def test_pp_heading_left_of_path_steers_right():
    assert pure_pursuit(0, 0, 0.1, 10.0, STRAIGHT) < 0


def test_pp_known_geometry():
    # Ld = max(5, 0.8*10) = 8. 목표점 (8, 2)를 지나는 경로 → α = atan2(2, 8), δ = atan(2·2.5·sin α / Ld')
    path = np.array([[8.0 * u, 2.0 * u] for u in np.linspace(0, 2, 41)])
    target = path[np.argmax(np.hypot(path[:, 0], path[:, 1]) >= 8.0)]
    ld = math.hypot(*target)
    expected = math.atan(2 * 2.5 * math.sin(math.atan2(target[1], target[0])) / ld)
    assert pure_pursuit(0, 0, 0.0, 10.0, path) == pytest.approx(expected, rel=1e-6)


def test_pp_empty_or_behind_path_returns_zero():
    assert pure_pursuit(0, 0, 0.0, 10.0, np.zeros((0, 2))) == 0.0
    assert pure_pursuit(100, 0, 0.0, 10.0, STRAIGHT) == 0.0


def test_pp_route_end_uses_last_point_ahead():
    short = np.array([[1.0, 0.0], [2.0, 1.0]])  # 모두 Ld(=8m)보다 가까움
    assert pure_pursuit(0, 0, 0.0, 10.0, short) > 0


def test_idm_free_road_from_rest_is_a_max():
    assert idm_accel(0.0, 14.0, None, None) == pytest.approx(1.5)


def test_idm_at_target_speed_free_road_is_zero():
    assert idm_accel(14.0, 14.0, None, None) == pytest.approx(0.0, abs=1e-9)


def test_idm_close_slow_lead_brakes_hard():
    assert idm_accel(14.0, 14.0, gap=3.0, lead_speed=0.0) <= -3.0


def test_idm_far_lead_same_speed_is_near_free_road():
    assert idm_accel(10.0, 14.0, gap=500.0, lead_speed=10.0) == pytest.approx(idm_accel(10.0, 14.0, None, None), abs=0.01)


def test_idm_overlapping_gap_is_finite():
    assert math.isfinite(idm_accel(5.0, 14.0, gap=-1.0, lead_speed=0.0))


def test_find_lead_none_when_no_others():
    assert find_lead(0.0, [], half_width=1.75) is None


def test_find_lead_picks_nearest_ahead_same_lane():
    others = [(30.0, 0.2, 8.0), (15.0, 3.5, 5.0), (-10.0, 0.0, 9.0), (20.0, -0.5, 7.0)]
    assert find_lead(0.0, others, half_width=1.75) == pytest.approx((15.5, 7.0))


def test_find_lead_ignores_beyond_range():
    assert find_lead(0.0, [(150.0, 0.0, 5.0)], half_width=1.75) is None


def test_accel_to_throttle_inverts_measured_pedal_map():
    # MetaDrive 0.4.3 측정표(페달 → 가속도)를 거꾸로: 표의 점은 그대로, 범위 밖은 ±1
    assert accel_to_throttle(1.38) == pytest.approx(0.5)
    assert accel_to_throttle(-3.25) == pytest.approx(-0.2)
    assert accel_to_throttle(-1.63) == pytest.approx(-0.1)
    assert accel_to_throttle(10.0) == 1.0 and accel_to_throttle(-20.0) == -1.0
    assert 0.0 < accel_to_throttle(0.0) < 0.05  # 페달 0이면 -0.36으로 미끄러지므로 아주 약간 밟아야 0


def test_action_mapping_clips():
    assert steer_to_action(1.0, max_steer_rad=0.5, sign=1) == 1.0
    assert steer_to_action(0.1, max_steer_rad=0.5, sign=-1) == pytest.approx(-0.2)


def test_project_to_path_straight():
    from avp.control import project_to_path

    sd = project_to_path(STRAIGHT, np.array([[10.0, 1.0], [5.0, -2.0], [-3.0, 0.5]]))
    assert sd[0] == pytest.approx([10.0, 1.0])  # 왼쪽 = d 양수
    assert sd[1] == pytest.approx([5.0, -2.0])
    assert sd[2][0] == pytest.approx(-3.0)  # 경로 시작보다 뒤 = s 음수


def test_project_to_path_follows_corner():
    from avp.control import project_to_path

    corner = np.array([[x, 0.0] for x in range(11)] + [[10.0, y] for y in range(1, 11)], dtype=float)
    # 꺾인 뒤 구간(+y 방향)에서 x=9는 진행 방향 기준 왼쪽 1m
    sd = project_to_path(corner, np.array([[9.0, 5.0], [11.0, 5.0]]))
    assert sd[0] == pytest.approx([15.0, 1.0])
    assert sd[1] == pytest.approx([15.0, -1.0])


def test_rear_axle_is_behind_center_along_heading():
    from avp.control import rear_axle

    assert rear_axle(10.0, 5.0, 0.0, 1.4) == pytest.approx((8.6, 5.0))
    assert rear_axle(0.0, 0.0, math.pi / 2, 2.0) == pytest.approx((0.0, -2.0), abs=1e-9)


def test_curve_speed_limit_straight_is_unbounded():
    from avp.control import curve_speed_limit

    assert curve_speed_limit(STRAIGHT, a_lat_max=2.0) == math.inf


def test_curve_speed_limit_on_circle():
    from avp.control import curve_speed_limit

    r = 20.0
    th = np.arange(0, 2.0, 1.0 / r)  # 1m 간격
    circle = np.stack([r * np.sin(th), r - r * np.cos(th)], axis=1)
    assert curve_speed_limit(circle, a_lat_max=2.0) == pytest.approx(math.sqrt(2.0 * r), rel=0.05)


def test_curve_speed_limit_too_short_path():
    from avp.control import curve_speed_limit

    assert curve_speed_limit(np.array([[0.0, 0.0], [1.0, 0.0]]), a_lat_max=2.0) == math.inf
