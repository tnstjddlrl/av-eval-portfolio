"""지도 검사: 실선이 길을 가로막은 곳 찾기.

MetaDrive는 차체가 실선 충돌 상자에 닿으면 장면을 끝낸다. 그런데 일부 지도(진출·진입 램프)에서는 램프의
실선이 본선 차선들을 비스듬히 가로지른다. 경로의 한 도로 조각에서 **모든 차선의 중심선**에 실선이
차 폭의 절반 남짓(TOL)까지 다가오면, 어떤 운전자도 실선을 밟지 않고는 그 조각을 지날 수 없다
→ '막힌 길'로 본다(결정 기록 0006).

실선 위치는 차선 정보(line_types)가 아니라 **물리 엔진의 실선 충돌 상자**에서 읽는다. 진입 램프의 장식용
차선처럼 차선 정보로는 위치가 맞지 않는 실선이 있기 때문이다(MetaDrive가 실제로 판정에 쓰는 것과 같은 것).
"""
from __future__ import annotations

import math

from collections import defaultdict

import numpy as np

SOLID_NAMES = ("ROAD_LINE_SOLID_SINGLE_WHITE", "ROAD_LINE_SOLID_SINGLE_YELLOW")  # MetaDrive가 '실선 접촉'으로 보는 이름

STEP = 0.5  # 선·중심선 표본 간격 m
TOL = 1.0  # 중심선 점과 실선 점이 이보다 가까우면 차선 중앙으로 달려도 차체(폭의 절반 0.93m)가 실선에 닿음


def physical_solid_points(env) -> np.ndarray:
    """물리 엔진의 실선 충돌 상자(길이 약 4m)를 축 방향으로 STEP 간격 점들로. (N, 2), MetaDrive 좌표."""
    from panda3d.core import NodePath

    world = env.engine.physics_world.static_world
    out = []
    for body in list(world.get_ghosts()) + list(world.get_rigid_bodies()):
        if body.get_name() not in SOLID_NAMES or body.get_num_shapes() == 0:
            continue
        shape = body.get_shape(0)
        if not hasattr(shape, "get_half_extents_without_margin"):
            continue
        half = float(shape.get_half_extents_without_margin()[0])
        mat = NodePath.any_path(body).get_net_transform()
        pos, h = mat.get_pos(), np.radians(float(mat.get_hpr()[0]))
        t = np.append(np.arange(-half, half, STEP), half)
        out.append(np.stack([pos[0] + t * np.cos(h), pos[1] + t * np.sin(h)], axis=1))
    return np.concatenate(out) if out else np.zeros((0, 2))


def _solid_grid(env) -> dict[tuple[int, int], list[np.ndarray]]:
    """물리 실선 점을 1m 격자로 묶는다(가까운 점만 빠르게 찾기 위해)."""
    cached = getattr(env, "_avp_solid_grid", None)
    if cached is not None and cached[0] is env.current_map:
        return cached[1]
    grid: dict[tuple[int, int], list[np.ndarray]] = defaultdict(list)
    for p in physical_solid_points(env):
        grid[(int(np.floor(p[0])), int(np.floor(p[1])))].append(p)
    env._avp_solid_grid = (env.current_map, grid)
    return grid


def _lane_crossed(lane, grid) -> bool:
    for s in np.arange(0.0, lane.length, STEP):
        p = np.asarray(lane.position(float(s), 0.0), dtype=float)
        cx, cy = int(np.floor(p[0])), int(np.floor(p[1]))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for q in grid.get((cx + dx, cy + dy), ()):
                    if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < TOL * TOL:
                        return True
    return False


def crossed_lanes(env, a: str, b: str) -> list[bool]:
    """도로 조각 a→b의 차선마다 중심선을 실선이 가로지르는지."""
    grid = _solid_grid(env)
    return [_lane_crossed(ln, grid) for ln in env.current_map.road_network.graph.get(a, {}).get(b, [])]


def blocked_route(env) -> list[tuple[str, str]]:
    """내비게이션 경로에서 모든 차선이 실선에 가로막힌 도로 조각들."""
    cps = list(env.agent.navigation.checkpoints)
    out = []
    for a, b in zip(cps, cps[1:]):
        crossed = crossed_lanes(env, a, b)
        if crossed and all(crossed):
            out.append((a, b))
    return out


def lane_covers(lane, x: float, y: float, heading: float, margin: float = 0.5,
                max_angle: float = math.pi / 4) -> bool:
    """차선이 점을 덮는지: 길이 방향 안(앞뒤 1m 여유), 가로로 반폭 + margin 안, 진행 방향 차이 max_angle 미만."""
    s, lat = lane.local_coordinates((x, y))
    if not -1.0 <= s <= lane.length + 1.0 or abs(lat) > lane.width / 2 + margin:
        return False
    d = lane.heading_theta_at(min(max(s, 0.0), lane.length)) - heading
    return abs((d + math.pi) % (2 * math.pi) - math.pi) < max_angle


def ends_on_route(env, x: float, y: float, heading: float) -> bool:
    """끝 위치가 내비게이션 경로 위인지('경로 안내와 다른 길' 판정, 작업 10).

    경로 차선(checkpoints의 연속 쌍) 하나라도 덮으면 경로 위다 — 교차로 입구처럼 갈래 차선이 겹치는 곳에서
    '가장 가까운 차선'만 보면 다른 갈래로 잘못 잡히기 때문이다(시험용 e2e 실패 270개에서 가장 가까운 차선 규칙은 24개,
    이 규칙은 2개를 경로 밖으로 판정. 두 규칙이 다른 장면 중 그림으로 본 4개는 모두 경로 갈래 위였다).
    아니면 진행 방향이 맞는(90° 안) 가까운 차선(가로 3m 여유)이 경로 밖일 때만 False. 그런 차선이 없으면 판정할 수
    없으므로 True(실패 유형을 함부로 바꾸지 않음).
    """
    cps = list(env.agent.navigation.checkpoints)
    pairs = set(zip(cps, cps[1:]))
    net = env.current_map.road_network
    if any(lane_covers(ln, x, y, heading) for a, b in pairs for ln in net.graph.get(a, {}).get(b, [])):
        return True
    for _, idx in net.get_closest_lane_index((x, y), return_all=True)[:8]:
        if lane_covers(net.get_lane(idx), x, y, heading, margin=3.0, max_angle=math.pi / 2):
            return tuple(idx[:2]) in pairs
    return True


def run_mapcheck(split: str, seeds=None) -> dict:
    """분할의 지도마다 막힌 경로 조각을 찾는다. 지도는 시드로만 정해지므로(교통량 무관) 교통 없이 한 번씩."""
    from avp.sim.env import SPLIT_SEEDS, make_env

    seeds = list(SPLIT_SEEDS[split] if seeds is None else seeds)
    blocked: dict[str, list[list[str]]] = {}
    for seed in seeds:
        env = make_env(split, "low", {"traffic_density": 0.0})
        try:
            env.reset(seed=seed)
            segs = blocked_route(env)
        finally:
            env.close()
        if segs:
            blocked[str(seed)] = [list(s) for s in segs]
    return {"split": split, "seeds_checked": len(seeds), "blocked": blocked}
