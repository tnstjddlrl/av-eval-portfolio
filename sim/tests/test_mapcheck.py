"""지도 검사: 경로의 어떤 도로 조각에서 모든 차선 중심선을 실선이 가로지르면(=실선을 밟지 않고는 못 지나감) 찾아낸다."""
import pytest

from avp.sim.mapcheck import blocked_route, crossed_lanes

pytestmark = pytest.mark.metadrive


def test_off_ramp_lines_block_the_main_road_in_seed_62(md_env):
    # dev 시드 62: 진출 램프의 실선이 본선 세 차선을 모두 비스듬히 가로지른다(그림으로 확인)
    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=62)
    assert ("3R0_0_", "3R0_1_") in blocked_route(env)
    assert crossed_lanes(env, "3R0_0_", "3R0_1_") == [True, True, True]
    # 바로 앞 조각의 중심선은 실선과 떨어져 있다(차 앞부분이 다음 조각의 실선에 먼저 닿을 뿐) → 막힌 길 아님
    assert ("2S0_0_", "3R0_0_") not in blocked_route(env)


def test_normal_map_has_no_blocked_route(md_env):
    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=0)  # 참고선·v1 모두 도착한 지도
    assert blocked_route(env) == []


def test_physical_solid_lines_include_ramp_line_missing_from_lane_types(md_env):
    # dev 시드 34(진입 램프): 차가 0번 차선 한가운데에서 (310.4, 39.2)의 실선에 닿아 장면이 끝났다.
    # 그 실선은 차선 정보(line_types)로는 나오지 않는다 → 물리 엔진의 실선 충돌 상자에서 읽어야 한다.
    import numpy as np

    from avp.sim.mapcheck import physical_solid_points

    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=34)
    pts = physical_solid_points(env)
    assert np.hypot(*(pts - np.array([310.4, 39.2])).T).min() < 0.6


def test_physical_solid_lines_match_lane_boundaries_on_normal_map(md_env):
    import numpy as np

    from avp.sim.extract import extract_map
    from avp.sim.mapcheck import physical_solid_points

    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=0)
    phys = physical_solid_points(env)
    drawn = np.concatenate([np.asarray(ln.pts) for ln in extract_map(env).lines if ln.kind == "solid"])
    near = [np.hypot(*(phys - p).T).min() < 0.5 for p in drawn[::5]]
    assert np.mean(near) > 0.9  # 지도에 그린 실선 대부분이 물리 실선과 겹침


def test_run_mapcheck_lists_blocked_seeds_with_segments():
    from avp.sim.mapcheck import run_mapcheck

    r = run_mapcheck("dev", seeds=[0, 62])
    assert r["split"] == "dev" and r["seeds_checked"] == 2
    assert r["blocked"] == {"62": [["3R0_0_", "3R0_1_"]]}


def test_ends_on_route_tells_route_lanes_from_other_branches(md_env):  # 작업 10: '경로 안내와 다른 길' 판정
    import math

    from avp.sim.mapcheck import ends_on_route, lane_covers

    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=0)
    lane = env.agent.lane
    x, y = lane.position(5.0, 0.0)
    assert ends_on_route(env, x, y, lane.heading_theta_at(5.0))
    cps = list(env.agent.navigation.checkpoints)
    pairs = set(zip(cps, cps[1:]))
    net = env.current_map.road_network
    route = [ln for a, b in pairs for ln in net.graph[a][b]]
    # 경로 차선 어느 것도 덮지 않는(교차로 입구처럼 겹치지 않는) 다른 갈래 차선의 한가운데
    other = next(ln for ln in net.get_all_lanes() if tuple(ln.index[:2]) not in pairs and ln.length > 10
                 and not any(lane_covers(r, *ln.position(ln.length / 2, 0.0), ln.heading_theta_at(ln.length / 2))
                             for r in route))
    s = other.length / 2
    assert not ends_on_route(env, *other.position(s, 0.0), other.heading_theta_at(s))
    # 경로 차선 위에서 거꾸로 서 있으면(마주 오는 방향) 경로 위로 치지 않는다
    assert lane_covers(lane, x, y, lane.heading_theta_at(5.0)) and not lane_covers(lane, x, y, lane.heading_theta_at(5.0) + math.pi)
    # 어느 차선과도 멀면 판정할 수 없으므로 경로 위로 둔다(실패 유형을 함부로 바꾸지 않음)
    assert ends_on_route(env, 1e4, 1e4, 0.0)
