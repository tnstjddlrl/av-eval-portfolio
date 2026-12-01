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


def test_lane_offsets_never_cross_solid_lines(md_env):
    # 구현과 독립적으로: 옆 차선 후보마다 두 차선 중심의 중간점에서 가장 가까운 지도 선이 점선이어야 한다
    import numpy as np

    from avp.control import project_to_path
    from avp.drivers.v1_lane_keep import V1LaneKeep
    from avp.sim.extract import extract_map
    from avp.frenet import to_xy

    checked = 0
    for seed in range(8):
        env = md_env("dev", "mid", {"traffic_density": 0.0})
        env.reset(seed=seed)
        lines = [(ln.kind, np.asarray(ln.pts)) for ln in extract_map(env).lines]
        drv = V1LaneKeep()
        drv.reset(env)
        for k in range(400):
            if k % 10 == 0:
                path = reference_path(env, ahead_m=80.0)
                if len(path) >= 2:
                    d0 = project_to_path(path, np.asarray([env.agent.position], dtype=float))[0, 1]
                    for off in lane_offsets(env, path):
                        if abs(off - d0) < 1.0:
                            continue
                        mid = to_xy(path, np.array([0.0]), np.array([(off + d0) / 2]))[0]
                        kind = min(lines, key=lambda kl: np.min(np.hypot(*(kl[1] - mid).T)))[0]
                        assert kind == "broken", (seed, k, off)
                        checked += 1
            _, _, term, trunc, _ = env.step(drv.act(env)[0])
            if term or trunc:
                break
    assert checked > 0


def test_v2_lane_change_actually_completes(md_env):
    # dev 시드 62(교통 없음): 진출 램프의 실선이 오른쪽(2번) 차선을 먼저 가로지른다 → v2는 1번 차선으로 옮겨야 한다.
    # 고치기 전에는 매 순간 옆 속도 0에서 계획을 다시 세워, 변경을 고르고도 2번 차선에 머물렀다.
    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=62)
    d = V2Frenet()
    d.reset(env)
    lanes = []
    for _ in range(400):
        lanes.append(env.agent.lane.index)
        _, _, term, trunc, _ = env.step(d.act(env)[0])
        if term or trunc:
            break
    seg = [i for (a, b, i) in lanes if (a, b) == ("2S0_0_", "3R0_0_")]
    assert 2 in seg and 1 in seg[seg.index(2):]  # 같은 도로 조각 안에서 2번 → 1번


def test_v2_never_passes_candidates_touching_solid_lines(md_env):
    import numpy as np

    import avp.drivers.v2_frenet as m
    from avp.frenet import to_xy, touches_lines

    seen = []
    orig = m.select

    def spy(cands, pred, d_current, v_desired, **kw):
        seen.append(len(cands))
        path = reference_path(env, ahead_m=80.0)
        assert not any(touches_lines(to_xy(path, c.s, c.d), d.solid_pts, d.clearance) for c in cands)
        return orig(cands, pred, d_current=d_current, v_desired=v_desired, **kw)

    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=62)
    d = V2Frenet()
    d.reset(env)
    with patch.object(m, "select", spy):
        for _ in range(360):
            _, _, term, trunc, _ = env.step(d.act(env)[0])
            if term or trunc:
                break
    assert len(seen) > 100 and len(d.solid_pts) > 100 and np.isfinite(d.clearance)


def test_lane_options_pair_offsets_with_lane_numbers(md_env):
    import numpy as np

    from avp.control import project_to_path
    from avp.sim.extract import lane_options

    env = md_env("dev", "mid", {"traffic_density": 0.0})
    env.reset(seed=62)
    path = reference_path(env, ahead_m=80.0)
    opts = lane_options(env, path)
    cur = env.agent.lane.index[2]
    d0 = project_to_path(path, np.asarray([env.agent.position], dtype=float))[0, 1]
    assert [d for d, _ in opts] == lane_offsets(env, path)
    assert abs(dict((i, d) for d, i in opts)[cur] - d0) < 0.5  # 현재 차선 번호 ↔ 내 위치
    assert all(abs(i - cur) <= 1 for _, i in opts)


def test_v2_lane_change_is_smooth(md_env):
    # 변경은 안전 검사를 통과한 3~5초 궤적 그대로 — 차선 방향과의 각도 차가 0.2rad(약 11°)를 넘지 않는다
    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=62)
    d = V2Frenet()
    d.reset(env)
    worst = 0.0
    for _ in range(360):
        a = env.agent
        lon = a.lane.local_coordinates(a.position)[0]
        err = (a.heading_theta - a.lane.heading_theta_at(lon) + math.pi) % (2 * math.pi) - math.pi
        worst = max(worst, abs(err))
        _, _, term, trunc, _ = env.step(d.act(env)[0])
        if term or trunc:
            break
    assert worst < 0.2, worst
