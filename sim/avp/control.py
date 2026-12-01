"""v1 차선 유지에 쓰는 제어 순수 함수 (MetaDrive 의존 없음).

- Pure Pursuit: 앞쪽 경로 위의 목표점을 향해 원호로 가도록 앞바퀴 조향각을 정한다.
- IDM(Intelligent Driver Model): 목표 속도와 앞차와의 거리로 가속도를 정한다.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np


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


def accel_to_throttle(a: float, a_max: float = 1.5, b: float = 3.0) -> float:
    """가속도를 MetaDrive 가속/제동 행동(-1..1)으로 바꾼다."""
    u = a / a_max if a >= 0 else a / b
    return float(np.clip(u, -1.0, 1.0))


def steer_to_action(delta: float, max_steer_rad: float, sign: int) -> float:
    """앞바퀴 조향각을 MetaDrive 조향 행동(-1..1)으로 바꾼다."""
    return float(np.clip(sign * delta / max_steer_rad, -1.0, 1.0))
