"""MetaDrive 상태를 프레임·지도·기준 경로로 바꾸는 계층. MetaDrive 의존은 이 파일에 모은다."""
from __future__ import annotations

import math

import numpy as np

from avp.control import find_lead, project_to_path
from avp.frames import Agent, Ego, Frame, Line, MapGeometry, Outcome

# 측정(2026-12-01, MetaDrive 0.4.3): 조향 행동 +0.5를 30스텝 → heading 증가(왼쪽/반시계)
STEER_SIGN = 1

# 실제 장면(nuScenes → ScenarioEnv) 연결 — 결정 기록 0008.
# 경로는 기록 속 실제 운전자가 달린 길(navigation.reference_trajectory)이고, 운전자는 속도·차간·회피만 정한다.
REAL_HALF_WIDTH = 1.75  # 기록 경로 좌우로 이 안의 물체를 "같은 차로"로 본다 (env.agent.lane은 폭 2m 가상 차선이라 쓰지 않음)
REAL_MAP_MARGIN_M = 80.0  # 지도 선은 기록 경로에서 이 거리 안에 걸친 것만 싣는다 (용량)
REAL_KIND = {"VEHICLE": "vehicle", "PEDESTRIAN": "pedestrian", "CYCLIST": "cyclist", "TRAFFIC_CONE": "object",
             "TRAFFIC_BARRIER": "object", "TRAFFIC_OBJECT": "object"}


def is_real(env) -> bool:
    """실제 장면(ScenarioEnv)이면 True. 내비게이션이 기록 경로를 따라가는 TrajectoryNavigation이다."""
    return hasattr(env.agent.navigation, "reference_trajectory")


REAL_EXTEND_M = 10.0  # 정리한 기록 경로 끝을 마지막 진행 방향으로 곧게 늘리는 길이


def clean_route(pts: np.ndarray, extend_m: float = REAL_EXTEND_M, step_m: float = 1.0) -> np.ndarray:
    """기록 경로 점(step_m 간격)에서 진행 방향이 뒤로 꺾이는 곳부터 버리고, 끝을 마지막 방향으로 곧게 늘린다.

    nuScenes 기록 끝에서 차가 멈춘 채 위치가 흔들리면 경로가 180° 되돌아가는 꼬리가 생긴다(개발용 129장면 중 13장면,
    모두 경로의 92~98% 지점). 그대로 두면 곡선 감속이 이것을 급커브로 보고 차를 세운다(결정 기록 0008).
    """
    pts = np.asarray(pts, dtype=float).reshape(-1, 2)
    keep = list(pts[:2])
    for q in pts[2:]:
        if float(np.dot(keep[-1] - keep[-2], q - keep[-1])) <= 0.0:
            break
        keep.append(q)
    d = keep[-1] - keep[-2] if len(keep) >= 2 else np.array([1.0, 0.0])
    n = float(np.hypot(*d))
    d = d / n if n > 1e-9 else np.array([1.0, 0.0])
    ext = [keep[-1] + d * step_m * (i + 1) for i in range(int(round(extend_m / step_m)))]
    return np.array(keep + ext, dtype=float)


def nearest_route_index(route: np.ndarray, pos, last: int | None, back: int = 5, ahead: int = 15) -> int:
    """경로 점 중 pos에 가장 가까운 점 번호. last(직전 번호)가 있으면 [last−back, last+ahead] 안에서만 찾는다.

    경로가 제자리 근처로 되돌아오는 장면(U턴 등)에서 되돌아오는 구간으로 건너뛰지 않게 한다(0.1초에 15m 넘게 갈 수 없음).
    """
    lo, hi = (0, len(route)) if last is None else (max(0, last - back), min(len(route), last + ahead + 1))
    d = np.hypot(*(route[lo:hi] - np.asarray(pos, dtype=float)[:2]).T)
    return lo + int(np.argmin(d))


def real_route(env) -> np.ndarray:
    """실제 장면의 기준 경로 전체(1m 간격, clean_route로 정리). 장면마다 한 번 계산해 env에 둔다."""
    tr = env.agent.navigation.reference_trajectory
    cached = getattr(env, "_avp_real_route", None)
    if cached is not None and cached[0] is tr:
        return cached[1]
    s = np.append(np.arange(0.0, tr.length, 1.0), tr.length)
    route = clean_route(np.array([tr.position(x, 0.0) for x in s], dtype=float))
    env._avp_real_route = (tr, route)
    return route


def agent_kind(obj) -> str:
    """주변 물체 종류. 자체 생성 지도의 주변 물체는 모두 차량이다."""
    return REAL_KIND.get(str(getattr(obj, "metadrive_type", "")), "vehicle")


def max_steer_rad(env) -> float:
    return float(np.deg2rad(env.agent.max_steering))


def _line_kind(line_type) -> str | None:
    t = str(line_type).upper()
    if "SOLID" in t:
        return "solid"
    if "BROKEN" in t:
        return "broken"
    if "EDGE" in t or "BOUNDARY" in t or "SIDE" in t:
        return "edge"
    return None


def _sample_s(length: float, step: float = 1.0) -> np.ndarray:
    s = np.arange(0.0, length, step)
    return np.append(s, length)


def _real_line_kind(feature_type) -> str | None:
    t = str(feature_type).upper()
    if t.startswith("ROAD_LINE_SOLID"):
        return "solid"
    if t.startswith("ROAD_LINE_BROKEN"):
        return "broken"
    if t.startswith("ROAD_EDGE"):
        return "edge"
    return None


def _extract_real_map(env) -> MapGeometry:
    """실제 장면 지도: nuScenes 선(실선·점선·도로 가장자리) 중 기록 경로 근처에 걸친 것만."""
    tr = env.agent.navigation.reference_trajectory
    route = np.array([tr.position(s, 0.0) for s in np.append(np.arange(0.0, tr.length, 5.0), tr.length)], dtype=float)
    lo, hi = route.min(axis=0) - REAL_MAP_MARGIN_M, route.max(axis=0) + REAL_MAP_MARGIN_M
    lines: list[Line] = []
    for f in env.engine.data_manager.current_scenario["map_features"].values():
        kind = _real_line_kind(f.get("type"))
        if kind is None or "polyline" not in f:
            continue
        pts = np.asarray(f["polyline"], dtype=float)[:, :2]
        if len(pts) < 2 or not np.any(np.all((pts >= lo) & (pts <= hi), axis=1)):
            continue
        d2 = ((pts[:, None, :] - route[None, :, :]) ** 2).sum(axis=-1)
        if d2.min() > REAL_MAP_MARGIN_M ** 2:
            continue
        lines.append(Line(kind=kind, pts=tuple((float(x), float(y)) for x, y in pts)))
    return MapGeometry(lines=tuple(lines))


def extract_map(env) -> MapGeometry:
    """모든 차선의 양쪽 경계선을 1m 간격으로 샘플. 이웃 차선과 겹치는 경계는 한 번만. 실제 장면은 nuScenes 선.

    차선 정보(line_types)로 그린 실선은 진입 램프에서 위치가 틀리다(결정 기록 0006). 그래서 MetaDrive가 실선 접촉
    판정에 쓰는 물리 실선을 기준으로 맞춘다: 물리 실선이 아래에 없는 차선 정보의 실선은 빼고, 그림의 실선·가장자리
    선에 대부분 덮이지 않는 물리 실선 조각은 실선으로 더한다 — 차가 닿아 장면이 끝난 실선이 재생 화면에 보이게
    (결정 기록 0018)."""
    if is_real(env):
        return _extract_real_map(env)
    lines = _without_phantom_solids(env, _lane_lines(env))
    return MapGeometry(lines=lines + _missing_physical_lines(env, lines))


def _without_phantom_solids(env, lines: tuple, near: float = 0.5) -> tuple:
    """차선 정보로는 실선인데 물리 실선이 아래에 없는 선(점의 절반 넘게 near보다 멂)을 뺀다."""
    from scipy.spatial import cKDTree

    from avp.sim.mapcheck import physical_solid_points

    phys = physical_solid_points(env)
    if len(phys) == 0:
        return lines
    tree = cKDTree(phys)
    return tuple(ln for ln in lines
                 if ln.kind != "solid" or np.mean(tree.query(np.asarray(ln.pts, float))[0] < near) >= 0.5)


def _missing_physical_lines(env, lines: tuple, near: float = 0.5) -> tuple:
    from scipy.spatial import cKDTree

    from avp.sim.mapcheck import physical_solid_segments

    drawn = [np.asarray(ln.pts, float) for ln in lines if ln.kind != "broken"]
    if not drawn:
        return ()
    tree = cKDTree(np.concatenate(drawn))
    out = []
    for seg in physical_solid_segments(env):
        if np.mean(tree.query(seg)[0] < near) < 0.5:
            pts = np.vstack([seg[::2], seg[-1:]])  # 다른 선처럼 약 1m 간격
            out.append(Line(kind="solid", pts=tuple((float(x), float(y)) for x, y in pts)))
    return tuple(out)


def _lane_lines(env) -> tuple:
    lines: list[Line] = []
    seen: set[tuple] = set()
    for lane in env.current_map.road_network.get_all_lanes():
        for side in (0, 1):
            kind = _line_kind(lane.line_types[side])
            if kind is None:
                continue
            lateral = (side - 0.5) * lane.width
            pts = tuple((float(p[0]), float(p[1])) for p in (lane.position(s, lateral) for s in _sample_s(lane.length)))
            key = tuple(sorted([tuple(np.round(pts[0], 1)), tuple(np.round(pts[-1], 1))]))
            if key in seen:
                continue
            seen.add(key)
            lines.append(Line(kind=kind, pts=pts))
    return tuple(lines)


def _others(env):
    """주변 물체. 자체 생성 지도는 교통 차량, 실제 장면은 기록 속 차량·보행자·자전거·정지 물체 전부."""
    if is_real(env):
        return [o for o in env.engine.get_objects().values()
                if o is not env.agent and str(getattr(o, "metadrive_type", "")) in REAL_KIND]
    return [v for v in env.engine.traffic_manager.vehicles if v is not env.agent]


def extract_frame(env, t: float, plan, id_map: dict[str, int], radius: float = 80.0, *, mode: int | None = None,
                  blockers: tuple[str, ...] | None = None) -> Frame:
    """blockers는 운전자가 준 물체 이름 — 이 프레임의 물체 번호로 바꾼다(반경 밖이라 번호가 없는 물체는 뺀다)."""
    a = env.agent
    ex, ey = float(a.position[0]), float(a.position[1])
    ego = Ego(x=ex, y=ey, heading=float(a.heading_theta), speed=float(a.speed),
              steer=float(a.steering), throttle=float(a.throttle_brake))
    others = []
    for v in _others(env):
        x, y = float(v.position[0]), float(v.position[1])
        if np.hypot(x - ex, y - ey) > radius:
            continue
        vid = id_map.setdefault(v.name, len(id_map))
        others.append(Agent(id=vid, x=x, y=y, heading=float(v.heading_theta), length=float(v.top_down_length),
                            width=float(v.top_down_width), speed=float(v.speed), kind=agent_kind(v)))
    ids = None if blockers is None else tuple(id_map[n] for n in blockers if n in id_map)
    return Frame(t=t, ego=ego, others=tuple(others), plan=None if plan is None else tuple(plan), mode=mode,
                 blockers=ids)


def _route_lanes(env) -> list:
    """현재 차선 + 내비게이션 경로(checkpoints)를 따라 이어지는 차선들(같은 차선 번호 우선)."""
    lane = env.agent.lane
    _, end, idx = lane.index
    cps = list(env.agent.navigation.checkpoints)
    graph = env.current_map.road_network.graph
    lanes = [lane]
    if end not in cps:
        return lanes
    i = cps.index(end)
    for a, b in zip(cps[i:], cps[i + 1:]):
        cand = graph.get(a, {}).get(b)
        if not cand:
            break
        lanes.append(cand[min(idx, len(cand) - 1)])
    return lanes


def reference_path(env, ahead_m: float = 60.0, step_m: float = 1.0) -> np.ndarray:
    """내 위치부터 앞쪽 ahead_m까지 차선 중심선 점들(1m 간격). 실제 장면은 기록 경로 위의 점들."""
    if is_real(env):  # 정리한 기록 경로(1m 간격)에서 내 위치에 가장 가까운 점부터
        route = real_route(env)
        last = getattr(env, "_avp_route_i", None)
        if last is not None and last[0] is not route:
            last = None  # 새 장면
        i0 = nearest_route_index(route, env.agent.position, None if last is None else last[1])
        env._avp_route_i = (route, i0)
        stride = max(1, int(round(step_m)))
        out = route[i0:i0 + int(ahead_m) + 1:stride]
        return out if len(out) >= 2 else route[-2:]
    lanes = _route_lanes(env)
    s0 = float(np.clip(lanes[0].local_coordinates(env.agent.position)[0], 0.0, lanes[0].length))
    pts: list = []
    total = 0.0
    s = s0
    for k, lane in enumerate(lanes):
        while s <= lane.length and total <= ahead_m:
            pts.append(lane.position(s, 0.0))
            s += step_m
            total += step_m
        if total > ahead_m:
            break
        s -= lane.length  # 남은 거리를 다음 차선 시작에서 이어감
    return np.array(pts, dtype=float).reshape(-1, 2)


def lead_in_lane(env, max_range: float = 100.0) -> tuple[float, float] | None:
    """기준 경로에 투영해 같은 차선의 앞차 (범퍼 간 거리, 속도)를 찾는다. 차선 조각 경계를 넘어서도 동작."""
    others = _others(env)
    if not others:
        return None
    path = reference_path(env, ahead_m=max_range)
    pts = np.array([[v.position[0], v.position[1]] for v in others], dtype=float)
    sd = project_to_path(path, pts)
    half_width = REAL_HALF_WIDTH if is_real(env) else env.agent.lane.width / 2.0
    cand = [(float(s), float(d), float(v.speed)) for (s, d), v in zip(sd, others)]
    return find_lead(0.0, cand, half_width, ego_length=float(env.agent.top_down_length), max_range=max_range)


def route_completion(env) -> float:
    return float(env.agent.navigation.route_completion)


def outcome_from_info(info: dict, truncated: bool) -> Outcome:
    if info.get("crash_vehicle"):
        return "crash_vehicle"
    if info.get("crash_object") or info.get("crash_building") or info.get("crash_human"):
        return "crash_object"
    if info.get("out_of_road") or info.get("crash_sidewalk"):
        return "out_of_road"
    if info.get("arrive_dest"):
        return "arrived"
    return "timeout"


def lane_offsets(env, path: np.ndarray) -> list[float]:
    """현재·바로 옆 차선 중심의 d 값(왼쪽 +, 작은 것부터). lane_options에서 차선 번호를 뺀 것."""
    return [d for d, _ in lane_options(env, path)]


def lane_options(env, path: np.ndarray) -> list[tuple[float, int]]:
    """현재 도로에 실제로 있는 차선 중 현재·바로 옆(번호 ±1) 차선의 (중심 d 값, 차선 번호), d 작은 것부터.

    d는 기준 경로 투영(왼쪽 +). 차선 번호의 좌우 방향을 가정하지 않고 실제 차선 중심점을 투영해 구한다(Review Focus 1).
    옆 차선은 사이 경계선이 점선일 때만 넣는다(실선·가장자리 너머 금지).
    실제 장면은 기록 경로 하나뿐([(0.0, 0)]): 기록 경로에서 4m 넘게 벗어나면 이탈로 끝나므로 차선을 바꾸지 않는다.
    """
    if is_real(env):
        return [(0.0, 0)]
    a, b, idx = env.agent.lane.index
    lanes = env.current_map.road_network.graph[a][b]
    pos = np.asarray(env.agent.position, dtype=float)
    cur = lanes[idx] if 0 <= idx < len(lanes) else env.agent.lane
    pts, nums = [], []
    for k in (idx - 1, idx, idx + 1):
        if 0 <= k < len(lanes):
            lane = lanes[k]
            s_lane = float(np.clip(lane.local_coordinates(pos)[0], 0.0, lane.length))
            center = lane.position(s_lane, 0.0)
            if k != idx:
                # 실선·가장자리 너머로는 차선을 바꾸지 않는다: 현재 차선의 그쪽 경계선이 점선일 때만 후보
                side = 0 if cur.local_coordinates(np.asarray(center, dtype=float))[1] < 0 else 1
                if "BROKEN" not in str(cur.line_types[side]).upper():
                    continue
            pts.append(center)
            nums.append(k)
    sd = project_to_path(path, np.asarray(pts, dtype=float))
    return sorted((float(d), k) for d, k in zip(sd[:, 1], nums))


def others_named(env, radius: float = 100.0) -> list[tuple[str, tuple[float, float, float, float]]]:
    """주변 차의 (이름, (x, y, 진행 방향, 속도)) — 내 차 반경 radius m 안. 이름은 결과 파일의 물체 번호와 잇는 데 쓴다."""
    ex, ey = float(env.agent.position[0]), float(env.agent.position[1])
    out = []
    for v in _others(env):
        x, y = float(v.position[0]), float(v.position[1])
        if math.hypot(x - ex, y - ey) <= radius:
            out.append((v.name, (x, y, float(v.heading_theta), float(v.speed))))
    return out


def others_state(env, radius: float = 100.0) -> list[tuple[float, float, float, float]]:
    """주변 차의 (x, y, 진행 방향, 속도) — 내 차 반경 radius m 안."""
    return [s for _, s in others_named(env, radius)]


def current_lane_no(env) -> int:
    """지금 차선 번호(lane_options의 번호와 같은 체계). 실제 장면은 기록 경로 하나라 0."""
    return 0 if is_real(env) else int(env.agent.lane.index[2])


def planning_solid_points(env) -> np.ndarray:
    """계획에서 밟지 않을 실선 점(N×2). 실제 장면은 종료 규칙이 실선이 아니라(4m 경로 이탈) 빈 배열."""
    if is_real(env):
        return np.empty((0, 2))
    from avp.sim.mapcheck import physical_solid_points

    return physical_solid_points(env)
