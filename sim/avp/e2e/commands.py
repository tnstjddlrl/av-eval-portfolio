"""경로 안내 신호(조건부 모방학습): 카메라만으로는 갈림길에서 갈 곳을 알 수 없어 경로에서 뽑은 신호를 함께 준다.

규칙 판(avp.e2e.rules)에 따라 다르다.
- 판 1(1.0.0): '30m 앞 경로 방향 − 지금 방향'만 본다 → 회전 도중 남은 회전이 0.5rad 아래면 신호가 직진·따라가기로 바뀐다.
  교차로 직진은 경로 차선의 시작·끝 노드가 교차로면 → 교차로를 나온 길에도 남는다.
- 판 2(1.1.0): 회전 신호는 들어갈 때 0.5rad, 같은 방향으로 EXIT_RAD 아래가 될 때까지 유지(히스테리시스).
  교차로 직진은 30m 안에 교차로 연결로(교차로 안을 지나는 차선)가 있을 때만.
"""
from __future__ import annotations

import math
import re
from enum import IntEnum

import numpy as np

LOOK_M = 30.0  # 이만큼 앞의 경로 방향을 본다
TURN_RAD = 0.5  # 방향 차이가 이보다 크면 좌·우회전 (약 29°)
EXIT_RAD = 0.15  # 판 2: 회전 신호를 내려놓는 남은 회전 (약 9°)
JUNCTION_BLOCKS = frozenset("XT")  # 교차로·T자 교차로 (로터리 O는 방향 규칙만)
# MetaDrive 교차로 블록: 들어오는 소켓 노드 → '<블록 번호><X|T><출구>_0_'가 교차로 안 연결로, '…_0_' → '…_1_'은 나온 길
_CONNECTOR_END = re.compile(r"^\d+[XT]\d+_0_$")


class Command(IntEnum):
    FOLLOW = 0  # 차선 따라가기
    LEFT = 1
    RIGHT = 2
    STRAIGHT = 3  # 교차로 직진


def _wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def turn_delta(path_xy: np.ndarray, heading: float) -> float:
    """경로(내 위치부터, 1m 간격)를 따라 LOOK_M 앞의 진행 방향 − 지금 방향 (rad, 왼쪽 +)."""
    p = np.asarray(path_xy, dtype=float).reshape(-1, 2)
    if len(p) < 2:
        return 0.0
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    i = int(min(np.searchsorted(cum, LOOK_M), len(p) - 1))
    i = max(i, 1)
    d = p[i] - p[i - 1]
    return _wrap(math.atan2(d[1], d[0]) - heading)


def command_from_delta(delta: float, junction: bool, prev: Command | None = None) -> Command:
    """방향 차이 → 신호. prev(판 2의 직전 신호)가 회전이면 같은 방향으로 EXIT_RAD 아래가 될 때까지 유지한다."""
    if delta > TURN_RAD or (prev == Command.LEFT and delta > EXIT_RAD):
        return Command.LEFT
    if delta < -TURN_RAD or (prev == Command.RIGHT and delta < -EXIT_RAD):
        return Command.RIGHT
    return Command.STRAIGHT if junction else Command.FOLLOW


def route_command(path_xy: np.ndarray, heading: float, junction_ahead: bool, prev: Command | None = None) -> Command:
    """경로를 따라 LOOK_M 앞의 진행 방향과 지금 방향의 차이로 신호를 정한다."""
    return command_from_delta(turn_delta(path_xy, heading), junction_ahead, prev)


def is_connector(lane_index) -> bool:
    """교차로(X·T) 안을 지나는 연결로인가 — 끝 노드가 교차로 블록의 '…_0_'."""
    return bool(_CONNECTOR_END.match(str(lane_index[1])))


def junction_ahead(env, within: float = LOOK_M, rules: int = 1) -> bool:
    """경로를 따라 within 안에 교차로가 있는지 (자체 생성 지도만).
    판 1: 경로 차선의 시작·끝 노드가 X·T 블록 / 판 2: 교차로 연결로 차선만(나온 길은 아님)."""
    from avp.failure import block_type
    from avp.sim.extract import _route_lanes

    lanes = _route_lanes(env)
    s0 = float(np.clip(lanes[0].local_coordinates(env.agent.position)[0], 0.0, lanes[0].length))
    dist = -s0
    for lane in lanes:
        if dist > within:
            break
        start, end, _ = lane.index
        if rules >= 2:
            if is_connector(lane.index):
                return True
        elif block_type(start) in JUNCTION_BLOCKS or block_type(end) in JUNCTION_BLOCKS:
            return True
        dist += lane.length
    return False


def command_at(env, rules: int = 1, prev: Command | None = None) -> Command:
    """지금 상태의 안내 신호. 실제 장면은 블록 정보가 없어 STRAIGHT를 쓰지 않는다. prev는 판 2에서만 쓴다."""
    from avp.sim.extract import is_real, reference_path

    path = reference_path(env, ahead_m=LOOK_M + 10.0)
    real = is_real(env)
    return route_command(path, float(env.agent.heading_theta),
                         junction_ahead=False if real else junction_ahead(env, rules=rules),
                         prev=prev if rules >= 2 else None)


class CommandTracker:
    """장면 하나 동안의 안내 신호. 판 2는 직전 신호를 기억한다(회전 유지) — 장면마다 새로 만든다."""

    def __init__(self, rules: int):
        self.rules = rules
        self.prev: Command | None = None

    def __call__(self, env) -> Command:
        c = command_at(env, rules=self.rules, prev=self.prev if self.rules >= 2 else None)
        self.prev = c
        return c
