"""지도 검사: 실선이 길을 가로막은 곳 찾기.

MetaDrive는 차체가 실선 충돌 상자에 닿으면 장면을 끝낸다. 그런데 일부 지도(진출·진입 램프)에서는 램프의
실선이 본선 차선들을 비스듬히 가로지른다. 경로의 한 도로 조각에서 **모든 차선의 중심선**에 실선이
차 폭의 절반 남짓(TOL)까지 다가오면, 어떤 운전자도 실선을 밟지 않고는 그 조각을 지날 수 없다
→ '막힌 길'로 본다(결정 기록 0006). 일부 차선만 가로질러도, 차 반폭(HALF_WIDTH)만큼 실선에서 떨어진 통로로
다음 조각까지 갈 수 없으면 막힌 길이다 — 중심선이 비어 있는 합류 차선이 실선이 시작되기 전에 끝나는 진입 램프(결정 기록 0018).

실선 위치는 차선 정보(line_types)가 아니라 **물리 엔진의 실선 충돌 상자**에서 읽는다. 진입 램프의 장식용
차선처럼 차선 정보로는 위치가 맞지 않는 실선이 있기 때문이다(MetaDrive가 실제로 판정에 쓰는 것과 같은 것).
"""
from __future__ import annotations

import math

from collections import defaultdict, deque

import numpy as np

SOLID_NAMES = ("ROAD_LINE_SOLID_SINGLE_WHITE", "ROAD_LINE_SOLID_SINGLE_YELLOW")  # MetaDrive가 '실선 접촉'으로 보는 이름

STEP = 0.5  # 선·중심선 표본 간격 m
TOL = 1.0  # 중심선 점과 실선 점이 이보다 가까우면 차선 중앙으로 달려도 차체(폭의 절반 0.93m)가 실선에 닿음
HALF_WIDTH = 0.93  # 통로 검사: 실선에서 이만큼 넘게 떨어진 곳만 지날 수 있다(차 폭 1.85m의 절반)
CELL = 0.25  # 통로 검사 격자 m


def physical_solid_points(env) -> np.ndarray:
    """물리 엔진의 실선 충돌 상자(길이 약 4m)를 축 방향으로 STEP 간격 점들로. (N, 2), MetaDrive 좌표."""
    segs = physical_solid_segments(env)
    return np.concatenate(segs) if segs else np.zeros((0, 2))


def physical_solid_segments(env) -> list[np.ndarray]:
    """물리 실선 충돌 상자마다 축 방향 STEP 간격 점들 (상자 하나 = 배열 하나)."""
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
    return out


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


def _on_lane(lane, x: float, y: float) -> tuple[bool, float]:
    s, lat = lane.local_coordinates((x, y))
    return 0.0 <= s <= lane.length and abs(lat) <= lane.width_at(min(max(s, 0.0), lane.length)) / 2, s


def passable(env, a: str, b: str, clearance: float = HALF_WIDTH, cell: float = CELL) -> bool:
    """도로 조각 a→b를 차가 실선에 닿지 않고 지날 수 있는지: 조각(과 다음 조각)의 차선 위이면서 물리 실선에서
    clearance보다 먼 격자 칸만 밟아, 조각 시작(차선 s < 1m)에서 다음 조각(s > 3m, 다음 조각이 없으면 이 조각의 끝)까지
    이어지는 길이 있는지 너비 우선 탐색으로 찾는다. 차 길이·방향은 보지 않는다(원판) — 낙관적이라 '없음'이면 확실히 없다."""
    net = env.current_map.road_network.graph
    lanes = list(net.get(a, {}).get(b, []))
    if not lanes:
        return True
    c = next(iter(net.get(b, {})), None)
    nxt = list(net[b][c]) if c else []
    full = max(ln.length for ln in lanes)
    edge = np.array([ln.position(float(t), d) for ln in lanes + nxt for t in np.linspace(0.0, ln.length, 30)
                     for d in (-2.5, 2.5)])
    lo, hi = edge.min(0) - 1.0, edge.max(0) + 1.0
    xs, ys = np.arange(lo[0], hi[0], cell), np.arange(lo[1], hi[1], cell)
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    solid = physical_solid_points(env)
    solid = solid[(solid[:, 0] > lo[0] - 2) & (solid[:, 0] < hi[0] + 2) & (solid[:, 1] > lo[1] - 2) & (solid[:, 1] < hi[1] + 2)]
    dmin = np.full(gx.shape, np.inf)
    for q in solid:
        dmin = np.minimum(dmin, np.hypot(gx - q[0], gy - q[1]))
    free = np.zeros(gx.shape, bool)
    start = np.zeros_like(free)
    goal = np.zeros_like(free)
    for i, j in zip(*np.nonzero(dmin > clearance)):
        x, y = xs[i], ys[j]
        for ln in lanes:
            on, s = _on_lane(ln, x, y)
            if on:
                free[i, j] = True
                start[i, j] |= s < 1.0
                goal[i, j] |= not nxt and s > ln.length - 1.0 and ln.length > 0.9 * full
        for ln in nxt:
            on, s = _on_lane(ln, x, y)
            if on:
                free[i, j] = True
                goal[i, j] |= s > 3.0
    seen = start & free
    queue = deque(zip(*np.nonzero(seen)))
    while queue:
        i, j = queue.popleft()
        if goal[i, j]:
            return True
        for k in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= k[0] < free.shape[0] and 0 <= k[1] < free.shape[1] and free[k] and not seen[k]:
                seen[k] = True
                queue.append(k)
    return False


def blocked_route(env) -> list[tuple[str, str]]:
    """내비게이션 경로에서 실선에 가로막힌 도로 조각들: 모든 차선의 중심선을 실선이 가로지르거나(결정 기록 0006),
    일부만 가로질러도 차가 지날 통로가 없는 조각(결정 기록 0018)."""
    cps = list(env.agent.navigation.checkpoints)
    out = []
    for a, b in zip(cps, cps[1:]):
        crossed = crossed_lanes(env, a, b)
        if crossed and (all(crossed) or (any(crossed) and not passable(env, a, b))):
            out.append((a, b))
    return out


def end_segment_at(env, x: float, y: float, heading: float) -> tuple[str, str] | None:
    """점(마지막 위치)이 놓인 경로 조각 — 저장된 결과를 다시 분류할 때 실행기의 '끝 차선' 대신(결정 기록 0018).
    경로 차선 중 점을 덮는 것(lane_covers), 여럿이면 차선 중심선에 가장 가까운 것."""
    cps = list(env.agent.navigation.checkpoints)
    net = env.current_map.road_network.graph
    best, best_lat = None, math.inf
    for a, b in zip(cps, cps[1:]):
        for ln in net.get(a, {}).get(b, []):
            if lane_covers(ln, x, y, heading):
                lat = abs(ln.local_coordinates((x, y))[1])
                if lat < best_lat:
                    best, best_lat = (a, b), lat
    return best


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
