"""E2E 경로 안내 신호 규칙과 선생님(v2) 미래 궤적 라벨."""
import math

import numpy as np
import pytest

from avp.e2e.commands import Command, route_command
from avp.e2e.labels import WAYPOINT_T, to_ego, to_world


def _path(turn_rad: float, at_m: float = 20.0, length: float = 50.0) -> np.ndarray:
    """동쪽으로 at_m 간 뒤 turn_rad만큼 꺾는 1m 간격 경로."""
    pts = [(float(s), 0.0) for s in range(int(at_m) + 1)]
    x0, y0 = pts[-1]
    for i in range(1, int(length - at_m) + 1):
        pts.append((x0 + i * math.cos(turn_rad), y0 + i * math.sin(turn_rad)))
    return np.array(pts)


def test_command_rule_on_synthetic_paths():  # Review Focus 4
    assert route_command(_path(0.0), 0.0, junction_ahead=False) == Command.FOLLOW
    assert route_command(_path(0.0), 0.0, junction_ahead=True) == Command.STRAIGHT
    assert route_command(_path(math.pi / 2), 0.0, junction_ahead=True) == Command.LEFT
    assert route_command(_path(-math.pi / 2), 0.0, junction_ahead=False) == Command.RIGHT
    assert route_command(_path(0.4), 0.0, junction_ahead=False) == Command.FOLLOW
    assert route_command(_path(0.5), 0.0, junction_ahead=False) == Command.FOLLOW  # 초과일 때만 LEFT
    assert route_command(_path(0.52), 0.0, junction_ahead=False) == Command.LEFT
    # 꺾는 곳이 30m 너머면 아직 따라가기
    assert route_command(_path(math.pi / 2, at_m=35.0, length=60.0), 0.0, junction_ahead=False) == Command.FOLLOW
    # 방향 차이는 [-π, π]로 감아서 — 북쪽을 보고 서쪽으로 꺾으면 LEFT
    north_then_west = np.array([(0.0, float(i)) for i in range(21)] + [(-float(i), 20.0) for i in range(1, 31)])
    assert route_command(north_then_west, math.pi / 2, junction_ahead=False) == Command.LEFT
    # 경로가 30m보다 짧으면 마지막 방향으로 판단(여기서는 직진 + 교차로 → STRAIGHT)
    assert route_command(np.array([[0.0, 0.0], [1.0, 0.0]]), 0.0, junction_ahead=True) == Command.STRAIGHT


def test_to_ego_world_roundtrip():
    rng = np.random.default_rng(0)
    for _ in range(20):
        ego, h = rng.normal(size=2) * 50, rng.uniform(-math.pi, math.pi)
        pts = rng.normal(size=(6, 2)) * 20
        assert np.abs(to_world(to_ego(pts, ego, h), ego, h) - pts).max() < 1e-9
    # 북쪽을 보는 차: 북쪽 5m는 앞(+x), 서쪽 3m는 왼쪽(+y)
    got = to_ego(np.array([[0.0, 5.0], [-3.0, 0.0]]), (0.0, 0.0), math.pi / 2)
    assert np.allclose(got, [[5.0, 0.0], [0.0, 3.0]])


def test_waypoint_times():
    assert WAYPOINT_T == (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)


@pytest.fixture()
def v2_env():
    from avp.drivers import DRIVERS
    from avp.sim.env import make_env

    env = make_env("dev", "mid", {})
    env.reset(seed=1)
    drv = DRIVERS["v2"]()
    drv.reset(env)
    yield env, drv
    env.close()


@pytest.mark.metadrive
def test_teacher_waypoints_follow_selected_trajectory(v2_env):
    from avp.e2e.labels import teacher_waypoints

    env, drv = v2_env
    for _ in range(30):
        action, _ = drv.act(env)
        wp = teacher_waypoints(drv, env)
        env.step(action)
    action, _ = drv.act(env)
    wp = teacher_waypoints(drv, env)
    assert drv.last_choice is not None
    assert wp.shape == (6, 2) and np.all(np.diff(wp[:, 0]) > 0)
    v = float(env.agent.speed)
    assert abs(float(np.hypot(*wp[0])) - v * 0.5) < 1.5


@pytest.mark.metadrive
def test_teacher_waypoints_emergency_is_a_stop(v2_env):
    from avp.e2e.labels import teacher_waypoints

    env, drv = v2_env
    for _ in range(30):
        action, _ = drv.act(env)
        env.step(action)
    drv.last_choice = None  # 비상 감속(모든 후보가 막힘)일 때와 같게
    wp = teacher_waypoints(drv, env)
    assert wp.shape == (6, 2)
    assert float(np.hypot(*(wp[-1] - wp[-2]))) < 0.1


@pytest.mark.metadrive
def test_command_at_changes_along_a_route_with_a_junction():
    from avp.drivers import DRIVERS
    from avp.e2e.commands import command_at
    from avp.sim.env import make_env

    env = make_env("dev", "mid", {})
    try:
        env.reset(seed=47)  # 관제 장면에서 교차로를 지나는 것을 본 장면
        drv = DRIVERS["v2"]()
        drv.reset(env)
        seen = []
        for _ in range(500):
            seen.append(command_at(env))
            action, _ = drv.act(env)
            _, _, term, trunc, _ = env.step(action)
            if term or trunc:
                break
    finally:
        env.close()
    assert set(seen) <= set(Command)
    assert Command.FOLLOW in seen and len(set(seen)) >= 2
