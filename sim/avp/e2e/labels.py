"""선생님 라벨: v2의 미래 궤적을 0.5초 간격 6점으로, 내 차 좌표계(앞 +x, 왼쪽 +y)에서.

규칙 판 1(1.0.0) = 고른 후보 궤적(5차 다항식). 판 2(1.1.0) = v2가 실제로 따라간 경로 — 차선 유지 중에는 목표 차선
중심선(같은 진행 거리), 차선 변경 중에는 후보 궤적. 차선 유지 중 v2는 후보가 아니라 중심선을 따라 조향하므로, 판 1
라벨로 배운 학생은 옆 오차를 약하게 교정했을 수 있다(4단계 최종 검토 Important 2)."""
from __future__ import annotations

import math

import numpy as np

WAYPOINT_T = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)
EMERGENCY_DECEL = 6.0  # v2의 비상 감속과 같음


def to_ego(xy, ego_xy, heading: float) -> np.ndarray:
    p = np.asarray(xy, dtype=float).reshape(-1, 2) - np.asarray(ego_xy, dtype=float)
    c, s = math.cos(heading), math.sin(heading)
    return np.stack([c * p[:, 0] + s * p[:, 1], -s * p[:, 0] + c * p[:, 1]], axis=1)


def to_world(xy_ego, ego_xy, heading: float) -> np.ndarray:
    p = np.asarray(xy_ego, dtype=float).reshape(-1, 2)
    c, s = math.cos(heading), math.sin(heading)
    return np.stack([c * p[:, 0] - s * p[:, 1], s * p[:, 0] + c * p[:, 1]], axis=1) + np.asarray(ego_xy, dtype=float)


def teacher_waypoints(teacher, env, rules: int = 1) -> np.ndarray:
    """teacher.act(env) 바로 뒤(같은 상태)에 부른다. 모든 후보가 막혀 비상 감속이면 기준 경로를 따라 멈추는 궤적."""
    from avp.frenet import to_xy
    from avp.sim.extract import reference_path

    a = env.agent
    ego, heading = (float(a.position[0]), float(a.position[1])), float(a.heading_theta)
    t = np.asarray(WAYPOINT_T)
    choice = getattr(teacher, "last_label" if rules >= 2 else "last_choice", None)
    if choice is not None:
        ts, xy = choice
        world = np.stack([np.interp(t, ts, xy[:, 0]), np.interp(t, ts, xy[:, 1])], axis=1)
    else:
        path = reference_path(env, ahead_m=80.0)
        v = max(0.0, float(a.speed))
        s = np.minimum(v * t - 0.5 * EMERGENCY_DECEL * t ** 2, v * v / (2 * EMERGENCY_DECEL))
        world = to_xy(path, np.maximum(s, 0.0), np.zeros_like(s)) if len(path) >= 2 else np.tile(ego, (len(t), 1))
    return to_ego(world, ego, heading).astype(np.float32)
