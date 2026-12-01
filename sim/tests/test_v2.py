"""v2 Frenet 운전자 (MetaDrive)."""
import math
from unittest.mock import patch

import pytest

from avp.drivers.v2_frenet import V2Frenet
from avp.frames import read_gz_json
from avp.runner import run_suite
from avp.sim.extract import lane_offsets, reference_path

pytestmark = pytest.mark.metadrive


def test_lane_offsets_only_real_lanes(md_env):  # Review Focus 1
    env = md_env("dev", "low")
    env.reset(seed=0)
    path = reference_path(env, ahead_m=80.0)
    offs = lane_offsets(env, path)
    a, b, _ = env.agent.lane.index
    n = len(env.current_map.road_network.graph[a][b])
    assert 1 <= len(offs) <= min(3, n)
    assert min(abs(o) for o in offs) < 0.5
    assert all(abs(abs(o) - 3.5) < 0.6 for o in offs if abs(o) >= 0.5)


def plans_lane_change(ep: dict) -> bool:
    """어느 프레임이든 계획 경로 끝점이 내 차 기준 옆으로 2.5m 넘게 벗어나면 차선 변경을 계획한 것."""
    for (x, y, h, *_), plan in zip(ep["frames"]["ego"], ep["frames"]["plan"]):
        if plan:
            px, py = plan[-1]
            lateral = -math.sin(h) * (px - x) + math.cos(h) * (py - y)
            if abs(lateral) > 2.5:
                return True
    return False


def test_v2_drives_and_changes_lanes_in_some_dev_scenes(tmp_path):
    paths = run_suite("v2", "dev", ["mid"], tmp_path, workers=4, limit=20)
    eps = [read_gz_json(p) for p in paths]
    assert sum(e["outcome"] == "arrived" for e in eps) >= 5
    assert any(plans_lane_change(e) for e in eps)


def test_v2_brakes_when_blocked(md_env):  # Review Focus 2
    env = md_env("dev", "low", {"traffic_density": 0.0, "map": "SSSS"})
    env.reset(seed=0)
    for _ in range(40):
        env.step([0.0, 0.6])
    d = V2Frenet()
    d.reset(env)
    with patch("avp.drivers.v2_frenet.select", return_value=None):
        action, _ = d.act(env)
    assert action[1] < 0
