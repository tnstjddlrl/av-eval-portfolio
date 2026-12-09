"""지도 검사: 경로의 어떤 도로 조각에서 모든 차선 중심선을 실선이 가로지르면(=실선을 밟지 않고는 못 지나감) 찾아낸다."""
import pytest

from avp.sim.mapcheck import blocked_route, crossed_lanes, end_segment_at, passable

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

    r = run_mapcheck("dev", seeds=[0, 28, 62])
    assert r["split"] == "dev" and r["seeds_checked"] == 3
    assert r["blocked"] == {"28": [["3r0_0_", "3r0_1_"]], "62": [["3R0_0_", "3R0_1_"]]}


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


def test_merge_lane_that_ends_before_the_crossing_leaves_no_way_through(md_env):  # 결정 기록 0018
    # dev 시드 28(진입 램프): 실선이 본선 세 차선의 중심선을 비스듬히 가로지르고, 중심선이 비어 있는 합류 차선은
    # 실선이 시작되기 전에 끝난다(길이 28m, 본선 56m) → 차 폭(반폭 0.93m)이 실선에 닿지 않고 지날 틈이 없다
    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=28)
    assert crossed_lanes(env, "3r0_0_", "3r0_1_") == [True, True, True, False]
    assert not passable(env, "3r0_0_", "3r0_1_")
    assert ("3r0_0_", "3r0_1_") in blocked_route(env)


def test_passage_check_agrees_with_maps_cars_get_through(md_env):
    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=9)  # 참고선·v2가 도착한 진입 램프 지도
    assert passable(env, "1r0_0_", "1r0_1_")
    assert blocked_route(env) == []
    env.reset(seed=62)  # 알려진 지도 결함(진출 램프)
    assert not passable(env, "3R0_0_", "3R0_1_")


def test_end_segment_at_finds_the_route_segment_under_a_point(md_env):  # 저장된 결과 재분류용
    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=28)
    lane = env.current_map.road_network.graph["3r0_0_"]["3r0_1_"][1]
    x, y = lane.position(40.0, 0.0)
    assert end_segment_at(env, x, y, lane.heading_theta_at(40.0)) == ("3r0_0_", "3r0_1_")
    assert end_segment_at(env, x + 500.0, y + 500.0, 0.0) is None


def test_map_drawing_shows_the_physical_line_that_crosses_lanes(md_env):  # 결정 기록 0018: 진입 램프 실선
    # dev 시드 28: 차선 정보로 그린 실선은 진입 램프에서 위치가 틀려, 차선을 가로지르는 물리 실선이 그림에 없었다(0%).
    # 그림에 없는 물리 실선 조각을 더해, 차가 닿는 실선이 재생 화면에 보이게 한다.
    import numpy as np

    from avp.sim.extract import extract_map
    from avp.sim.mapcheck import physical_solid_points

    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=28)
    lanes = env.current_map.road_network.graph["3r0_0_"]["3r0_1_"][:3]
    inside = [q for q in physical_solid_points(env) for ln in lanes
              if 0.5 <= ln.local_coordinates(tuple(q))[0] <= ln.length - 0.5
              and abs(ln.local_coordinates(tuple(q))[1]) < ln.width / 2 - 0.4]
    drawn = np.concatenate([np.asarray(ln.pts) for ln in extract_map(env).lines if ln.kind != "broken"])
    shown = [np.hypot(*(drawn - q).T).min() < 0.5 for q in inside]
    assert len(inside) > 20 and np.mean(shown) > 0.9


def test_map_drawing_adds_nothing_where_lane_lines_already_match(md_env):
    from avp.sim.extract import _lane_lines, _missing_physical_lines, _without_phantom_solids

    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=0)  # 차선 정보의 실선·가장자리 선이 물리 실선과 맞는 지도
    lines = _lane_lines(env)
    assert _without_phantom_solids(env, lines) == lines and _missing_physical_lines(env, lines) == ()


def test_map_drawing_matches_physical_solid_lines_on_an_entry_ramp(md_env):  # 결정 기록 0018
    # dev 시드 9(지날 수 있는 진입 램프): 합류 차선이 좁아지는 곳의 실선을 차선 정보는 수평으로 그리지만(틀림),
    # 물리 실선은 비스듬히 간다. 그림의 실선과 물리 실선이 양쪽으로 맞아야 한다.
    import numpy as np
    from scipy.spatial import cKDTree

    from avp.sim.extract import extract_map
    from avp.sim.mapcheck import physical_solid_points

    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=9)
    phys = physical_solid_points(env)
    lines = extract_map(env).lines
    solid = np.concatenate([np.asarray(ln.pts) for ln in lines if ln.kind == "solid"])
    drawn = np.concatenate([np.asarray(ln.pts) for ln in lines if ln.kind != "broken"])
    assert np.mean(cKDTree(phys).query(solid)[0] < 0.5) > 0.97  # 그린 실선은 물리 실선 위에
    assert np.mean(cKDTree(drawn).query(phys)[0] < 0.6) > 0.97  # 물리 실선은 그림에
