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


@pytest.mark.parametrize("version, limit", [("1.0.0", 0.2), ("1.1.0", 0.3)])
def test_v2_lane_change_is_smooth(md_env, version, limit):
    # 변경은 안전 검사를 통과한 3~5초 궤적 그대로 — 차선 방향과의 각도 차가 0.2rad(약 11°)를 넘지 않는다.
    # 1.1.0은 이 장면(빈 도로 램프)에 더 빨리 도착해 2.4 m/s까지 느려진 뒤 차선을 두 번 바꾸고, 느린 속도라 각도가
    # 0.29rad까지 커진다 — 알려진 한계(결정 기록 0016). 더 나빠지지 않게 0.3으로 묶어 둔다.
    from avp.drivers.v2_frenet import V2_1_0_0

    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=62)
    d = V2Frenet(V2_1_0_0) if version == "1.0.0" else V2Frenet()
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
    assert worst < limit, worst


def test_v2_starts_briskly_from_standstill(md_env):
    # 매 걸음 가속도 0에서 다시 계획하면 S자 곡선의 시작만 따라가 1초에 속도 차의 10%만 줄었다(v2 1.0.0: 3초 뒤 2.6 m/s,
    # 20초 뒤에도 43 km/h). 앞차가 출발할 때 한참 뒤처지던 원인.
    env = md_env("dev", "low", {"traffic_density": 0.0, "map": "SSSSSS"})
    env.reset(seed=0)
    d = V2Frenet()
    d.reset(env)
    speeds = []
    for _ in range(200):
        env.step(d.act(env)[0])
        speeds.append(env.agent.speed)
    assert speeds[29] > 4.5  # 3초 뒤
    assert speeds[199] > 13.0 and max(speeds) < 13.9 + 1.0  # 20초 안에 목표 속도, 넘치지 않음


def test_carried_accel_is_only_positive_and_capped():
    from avp.control import PEDAL_A
    from avp.drivers.v2_frenet import carried_accel

    # 제동은 이어받지 않는다: 멈추기 직전 음의 가속도로 시작하면 모든 후보가 뒤로 가 비상 제동에 갇히고,
    # 앞차 급정지 재현에서 이어받으면 추돌했다(간격 −0.2 m).
    assert carried_accel(-3.0, 1.5) == 0.0 and carried_accel(1.2, 1.5) == 1.2 and carried_accel(5.0, 1.5) == 1.5
    assert carried_accel(5.0, 9.0) == PEDAL_A[-1]  # 페달이 낼 수 있는 만큼만
    assert carried_accel(2.0, 0.0) == 0.0  # 상한 0 = 이어받지 않음(1.0.0)


def test_v2_drops_the_carried_accel_on_emergency(md_env):
    env = md_env("dev", "low", {"traffic_density": 0.0, "map": "SSSS"})
    env.reset(seed=0)
    d = V2Frenet()
    d.reset(env)
    d.act(env)
    d.a0 = 1.0
    with patch("avp.drivers.v2_frenet.select", return_value=None):
        d.act(env)
    assert d.a0 == 0.0
    d.reset(env)
    assert d.a0 == 0.0


def test_lead_speed_is_the_nearest_car_ahead_in_my_lane():
    import numpy as np

    from avp.drivers.v2_frenet import lead_speed

    path = np.array([[x, 0.0] for x in range(-10, 100)], dtype=float)
    others = [(10.0, 0.5, 0.0, 4.0),  # 내 차선, 가장 가까운 앞차
              (5.0, 3.5, 0.0, 9.0),  # 옆 차선
              (-5.0, 0.0, 0.0, 7.0),  # 뒤
              (20.0, 0.0, 0.0, 2.0)]  # 더 먼 앞차
    assert lead_speed(path, (0.0, 0.0), 0.0, others) == pytest.approx(4.0)
    assert lead_speed(path, (0.0, 0.0), 0.0, [(8.0, 0.0, math.pi, 5.0)]) == 0.0  # 마주 오는 차는 진행 방향 속도 0
    assert lead_speed(path, (0.0, 0.0), 0.0, [(5.0, 3.5, 0.0, 9.0)]) is None


def test_v2_versions():
    from avp.drivers.v2_frenet import V2_1_0_0, V2Params

    assert V2Frenet().version == "1.1.0"
    assert V2Frenet(V2_1_0_0).version == "1.0.0"
    assert V2_1_0_0 == V2Params(carry_max=0.0, headway=0.0, standstill=0.0, follow_lead=False)
    assert V2Frenet(V2Params(carry_max=0.0, headway=0.0, standstill=0.0, follow_lead=False,
                             lane_change=3.0)).version == "1.0.0+lane_change=3.0"
    assert V2Frenet(V2Params(lane_change=3.0)).version == "1.1.0+lane_change=3.0"
    p = V2Params()
    assert (p.carry_max, p.headway, p.standstill, p.follow_lead) == (1.5, 1.0, 1.0, True)  # 결정 기록 0016


def test_v2_reports_why_it_brakes(md_env):  # 비상 감속의 갈래와 막은 물체를 남긴다 (12-09 사전 점검)
    from avp.frames import MODE_BLOCKED, MODE_LINE, MODE_PLAN

    env = md_env("dev", "low", {"traffic_density": 0.0, "map": "SSSS"})
    env.reset(seed=0)
    d = V2Frenet()
    d.reset(env)
    d.act(env)
    assert d.last_mode == MODE_PLAN and d.last_blockers == ()
    named = [("car-a", (0.0, 0.0, 0.0, 0.0)), ("car-b", (1.0, 0.0, 0.0, 0.0))]
    with patch("avp.drivers.v2_frenet.others_named", return_value=named), \
            patch("avp.drivers.v2_frenet.select", return_value=None), \
            patch("avp.drivers.v2_frenet.blockers", return_value=[1]) as count:
        _, plan = d.act(env)
        assert count.call_count == 0  # 막은 물체는 기록할 때 센다 — 운전자의 계산 시간에 넣지 않음
        assert d.last_mode == MODE_BLOCKED and d.last_blockers == ("car-b",) and d.last_blockers == ("car-b",)
        assert count.call_count == 1
    assert plan is not None  # 비상 감속 때 '계획' 자리에는 기준 경로 앞 20점 — mode로 구분한다
    with patch("avp.drivers.v2_frenet.touches_lines", return_value=True):
        d.act(env)
    assert d.last_mode == MODE_LINE and d.last_blockers == ()
