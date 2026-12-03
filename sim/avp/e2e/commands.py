"""경로 안내 신호(조건부 모방학습): 카메라만으로는 갈림길에서 갈 곳을 알 수 없어 경로에서 뽑은 신호를 함께 준다."""
from __future__ import annotations

import math
from enum import IntEnum

import numpy as np

LOOK_M = 30.0  # 이만큼 앞의 경로 방향을 본다
TURN_RAD = 0.5  # 방향 차이가 이보다 크면 좌·우회전 (약 29°)
JUNCTION_BLOCKS = frozenset("XT")  # 교차로·T자 교차로 (로터리 O는 방향 규칙만)


class Command(IntEnum):
    FOLLOW = 0  # 차선 따라가기
    LEFT = 1
    RIGHT = 2
    STRAIGHT = 3  # 교차로 직진


def _wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def route_command(path_xy: np.ndarray, heading: float, junction_ahead: bool) -> Command:
    """경로(내 위치부터, 1m 간격)를 따라 LOOK_M 앞의 진행 방향과 지금 방향의 차이로 신호를 정한다."""
    p = np.asarray(path_xy, dtype=float).reshape(-1, 2)
    if len(p) >= 2:
        seg = np.hypot(*np.diff(p, axis=0).T)
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        i = int(min(np.searchsorted(cum, LOOK_M), len(p) - 1))
        i = max(i, 1)
        d = p[i] - p[i - 1]
        delta = _wrap(math.atan2(d[1], d[0]) - heading)
    else:
        delta = 0.0
    if delta > TURN_RAD:
        return Command.LEFT
    if delta < -TURN_RAD:
        return Command.RIGHT
    return Command.STRAIGHT if junction_ahead else Command.FOLLOW


def junction_ahead(env, within: float = LOOK_M) -> bool:
    """경로를 따라 within 안에 교차로(X·T) 블록의 차선이 있는지 (자체 생성 지도만)."""
    from avp.failure import block_type
    from avp.sim.extract import _route_lanes

    lanes = _route_lanes(env)
    s0 = float(np.clip(lanes[0].local_coordinates(env.agent.position)[0], 0.0, lanes[0].length))
    dist = -s0
    for lane in lanes:
        if dist > within:
            break
        start, end, _ = lane.index
        if block_type(start) in JUNCTION_BLOCKS or block_type(end) in JUNCTION_BLOCKS:
            return True
        dist += lane.length
    return False


def command_at(env) -> Command:
    """지금 상태의 안내 신호. 실제 장면은 블록 정보가 없어 STRAIGHT를 쓰지 않는다."""
    from avp.sim.extract import is_real, reference_path

    path = reference_path(env, ahead_m=LOOK_M + 10.0)
    real = is_real(env)
    return route_command(path, float(env.agent.heading_theta), junction_ahead=False if real else junction_ahead(env))
