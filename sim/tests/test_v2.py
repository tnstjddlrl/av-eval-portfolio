"""v2 Frenet 운전자 (MetaDrive)."""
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


def test_v2_drives_dev_scenes(tmp_path):
    paths = run_suite("v2", "dev", ["mid"], tmp_path, workers=4, limit=20)
    eps = [read_gz_json(p) for p in paths]
    assert sum(e["outcome"] == "arrived" for e in eps) >= 10


def test_v2_chooses_lane_changes_in_traffic(md_env):
    # 계획 경로 모양이 아니라 플래너가 실제로 '옆 차선' 후보를 고른 횟수를 센다 (커브에서도 정확)
    import avp.drivers.v2_frenet as m

    picks = []
    orig = m.select

    def spy(cands, pred, d_current, v_desired, **kw):
        b = orig(cands, pred, d_current=d_current, v_desired=v_desired, **kw)
        picks.append(b is not None and abs(b.d_target - d_current) > 0.5)
        return b

    with patch.object(m, "select", spy):
        for seed in range(5):
            env = md_env("dev", "mid")
            env.reset(seed=seed)
            d = V2Frenet()
            d.reset(env)
            for _ in range(300):
                _, _, term, trunc, _ = env.step(d.act(env)[0])
                if term or trunc:
                    break
    assert sum(picks) > 0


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
