"""v1 차선 유지에 쓰는 제어 순수 함수 (MetaDrive 의존 없음).

- Pure Pursuit: 앞쪽 경로 위의 목표점을 향해 원호로 가도록 앞바퀴 조향각을 정한다.
- IDM(Intelligent Driver Model): 목표 속도와 앞차와의 거리로 가속도를 정한다.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np


def rear_axle(x: float, y: float, heading: float, rear_offset: float) -> tuple[float, float]:
    """차체 중심 (x, y)에서 진행 방향 반대로 rear_offset만큼 뒤 = 뒷바퀴 축 (Pure Pursuit 기준점)."""
    return x - rear_offset * math.cos(heading), y - rear_offset * math.sin(heading)


def curve_speed_limit(path: np.ndarray, a_lat_max: float, preview_m: float = 40.0, span: int = 3) -> float:
    """앞쪽 경로(1m 간격 점)의 최대 곡률 κ로 횡가속도 한계를 넘지 않는 속도 √(a_lat_max / κ). 곡선이 없으면 inf.

    곡률은 span 간격의 세 점으로 만든 삼각형의 외접원(Menger 곡률)으로 구한다.
    """
    pts = np.asarray(path, dtype=float).reshape(-1, 2)[: int(preview_m) + 1]
    if len(pts) < 2 * span + 1:
        return math.inf
    a, b, c = pts[: -2 * span], pts[span:-span], pts[2 * span:]
    ab = np.hypot(*(b - a).T)
    bc = np.hypot(*(c - b).T)
    ca = np.hypot(*(a - c).T)
    cross = np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0])  # = 2 × 삼각형 넓이
    denom = ab * bc * ca
    kappa = np.where(denom > 1e-9, 2.0 * cross / np.where(denom > 1e-9, denom, 1.0), 0.0)
    k = float(kappa.max())
    return math.inf if k < 1e-6 else math.sqrt(a_lat_max / k)


def pure_pursuit(
    x: float,
    y: float,
    heading: float,
    speed: float,
    path: np.ndarray,
    wheelbase: float = 2.5,
    k_lookahead: float = 0.8,
    min_lookahead: float = 5.0,
) -> float:
    """앞바퀴 조향각(rad)을 돌려준다. 양수 = 왼쪽(반시계).

    목표점: 차 앞쪽(차 좌표계 x>0)에 있으면서 차와의 거리가 처음으로 Ld 이상인 경로 점.
    그런 점이 없으면(경로 끝) 가장 먼 앞쪽 점. 앞쪽 점이 아예 없으면 0.
    """
    pts = np.asarray(path, dtype=float).reshape(-1, 2)
    if len(pts) == 0:
        return 0.0
    # 세계 좌표 → 차 좌표 (x: 앞, y: 왼쪽)
    dx, dy = pts[:, 0] - x, pts[:, 1] - y
    c, s = math.cos(heading), math.sin(heading)
    xl = c * dx + s * dy
    yl = -s * dx + c * dy
    ahead = xl > 0
    if not ahead.any():
        return 0.0
    dist = np.hypot(xl, yl)
    ld = max(min_lookahead, k_lookahead * speed)
    far_enough = ahead & (dist >= ld)
    if far_enough.any():
        i = int(np.argmax(far_enough))  # 경로 순서상 첫 번째
    else:
        i = int(np.flatnonzero(ahead)[np.argmax(dist[ahead])])
    alpha = math.atan2(yl[i], xl[i])
    return math.atan(2.0 * wheelbase * math.sin(alpha) / dist[i])


def idm_accel(
    v: float,
    v0: float,
    gap: float | None,
    lead_speed: float | None,
    a_max: float = 1.5,
    b: float = 3.0,
    s0: float = 2.0,
    T: float = 1.5,
    delta: float = 4.0,
) -> float:
    """IDM 가속도(m/s²). gap이 None이면 앞차가 없는 자유 주행."""
    free = 1.0 - (v / v0) ** delta
    if gap is None or lead_speed is None:
        return a_max * free
    gap = max(gap, 0.1)  # 겹침·0 거리에서 0으로 나누기 방지
    s_star = max(0.0, s0 + v * T + v * (v - lead_speed) / (2.0 * math.sqrt(a_max * b)))
    return a_max * (free - (s_star / gap) ** 2)


def find_lead(
    ego_s: float,
    others: Sequence[tuple[float, float, float]],
    half_width: float,
    ego_length: float = 4.5,
    max_range: float = 100.0,
) -> tuple[float, float] | None:
    """같은 차선의 가장 가까운 앞차 (범퍼 간 거리, 속도). others는 내 차선 기준 (s, d, speed)."""
    best: tuple[float, float] | None = None
    for s, d, v in others:
        ds = s - ego_s
        if abs(d) < half_width and 0.0 < ds <= max_range and (best is None or ds < best[0]):
            best = (ds, v)
    if best is None:
        return None
    return best[0] - ego_length, best[1]


def project_to_path(path: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """점들을 경로(폴리라인)에 투영해 (s: 경로를 따라 간 거리, d: 왼쪽 양수 횡거리)를 돌려준다.

    가장 가까운 선분 위에 투영하며, 첫 선분 앞(뒤쪽 점)은 s가 음수가 되도록 연장한다.
    """
    path = np.asarray(path, dtype=float).reshape(-1, 2)
    pts = np.asarray(pts, dtype=float).reshape(-1, 2)
    if len(pts) == 0 or len(path) < 2:
        return np.zeros((len(pts), 2))
    a, b = path[:-1], path[1:]
    seg = b - a
    seg_len = np.hypot(seg[:, 0], seg[:, 1])
    seg_len = np.where(seg_len < 1e-9, 1e-9, seg_len)
    tan = seg / seg_len[:, None]
    cum = np.concatenate([[0.0], np.cumsum(seg_len)[:-1]])
    rel = pts[:, None, :] - a[None, :, :]  # (N, M, 2)
    along = (rel * tan[None]).sum(-1)  # (N, M)
    t = np.clip(along, 0.0, seg_len[None])
    t[:, 0] = np.minimum(along[:, 0], seg_len[0])  # 첫 선분은 뒤로 연장
    proj = a[None] + tan[None] * t[..., None]
    dist = np.hypot(*(pts[:, None, :] - proj).transpose(2, 0, 1))
    j = np.argmin(dist, axis=1)
    n = np.arange(len(pts))
    s = cum[j] + t[n, j]
    r = rel[n, j]
    d = tan[j, 0] * r[:, 1] - tan[j, 1] * r[:, 0]
    return np.stack([s, d], axis=1)


# MetaDrive 0.4.3 DefaultVehicle 페달(행동) → 실제 가속도(m/s²) 측정표 (2026-12-01, 직선 도로·주변 차 없음,
# 5·10·14 m/s에서 같은 값 → 속도 무관). 제동은 -0.3까지 거의 직선(약 16 m/s² 당 1)이고 그 뒤로 포화.
PEDAL_U = np.array([-1.0, -0.5, -0.3, -0.2, -0.1, -0.05, 0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0])
PEDAL_A = np.array([-11.25, -7.9, -4.88, -3.25, -1.63, -0.81, -0.36, 0.14, 0.28, 0.55, 0.83, 1.38, 2.76])


def accel_to_throttle(a: float) -> float:
    """원하는 가속도(m/s²)가 실제로 나오도록 측정표를 거꾸로 써서 MetaDrive 가속/제동 행동(-1..1)을 정한다."""
    return float(np.clip(np.interp(a, PEDAL_A, PEDAL_U), -1.0, 1.0))


def steer_to_action(delta: float, max_steer_rad: float, sign: int) -> float:
    """앞바퀴 조향각을 MetaDrive 조향 행동(-1..1)으로 바꾼다."""
    return float(np.clip(sign * delta / max_steer_rad, -1.0, 1.0))
