"""실패 자동 분류: 무엇이 실패했는지(유형)와 어디서(MetaDrive 지도 블록)."""
from __future__ import annotations

import math
import re
from collections.abc import Sequence

from avp.frames import Agent, Ego, Outcome

# MetaDrive 0.4.3 metadrive/component/pgblock/*.py 의 ID 값
BLOCK_LABEL = {
    "S": "직선", "C": "곡선", "X": "교차로", "T": "T자 교차로", "O": "로터리", "r": "진입 램프", "R": "진출 램프",
    "f": "분기", "F": "분기", "y": "병목", "Y": "병목", "$": "톨게이트", "I": "출발 구간", "B": "양방향 도로",
    "U": "U턴 교차로", "P": "주차장", "?": "알 수 없음",
}
_NODE = re.compile(r"^\d+([A-Za-z$])\d")


def block_type(node: str | None) -> str:
    """노드 이름 '<블록 번호><기호><…>_<…>_'에서 블록 기호. 출발 노드('>', '>>', '>>>')는 'I'."""
    if not node:
        return "?"
    if set(node) == {">"}:
        return "I"
    m = _NODE.match(node)
    return m.group(1) if m and m.group(1) in BLOCK_LABEL else "?"


MAP_BLOCKED = "지도 결함: 실선이 길을 가로막음"


def classify_failure(outcome: Outcome, ego: Ego, others: Sequence[Agent], end_node: str | None,
                     yaw_rate: float, *, end_segment: tuple[str, str] | None = None,
                     blocked: Sequence[tuple[str, str]] = ()) -> dict | None:
    """실패 유형·위치. blocked = 경로에서 모든 차선이 실선에 가로막힌 도로 조각들(avp.sim.mapcheck).

    그 조각 안이나 바로 앞 조각에서의 실선 침범·이탈은 운전자 실패가 아니라 지도 결함으로 따로 센다.
    """
    if outcome == "arrived":
        return None
    if outcome == "out_of_road" and end_segment is not None:
        for seg in blocked:
            if end_segment == tuple(seg) or end_segment[1] == seg[0]:
                return {"kind": MAP_BLOCKED, "block": block_type(seg[1])}
    block = block_type(end_node)
    if outcome == "crash_vehicle":
        if not others:
            kind = "차량 충돌(상대 위치 불명)"
        else:
            o = min(others, key=lambda a: math.hypot(a.x - ego.x, a.y - ego.y))
            rel = abs((o.heading - ego.heading + math.pi) % (2 * math.pi) - math.pi)  # 진행 방향 차이 0~π
            # 내 차 좌표계로: x = 앞쪽 거리
            lx = math.cos(ego.heading) * (o.x - ego.x) + math.sin(ego.heading) * (o.y - ego.y)
            if rel > 2.6:  # 약 150° 이상
                kind = "마주 오는 차와 충돌"
            elif rel > 0.8:  # 약 45° 이상: 교차로에서 가로지르거나 회전하는 차
                kind = "교차·회전 차량과 충돌"
            else:
                kind = "앞차 추돌" if lx > 1.0 else "후방 추돌" if lx < -1.0 else "측면 충돌"
    elif outcome == "crash_object":
        kind = "물체 충돌"
    elif outcome == "out_of_road":
        kind = "곡선에서 실선 침범·이탈" if abs(yaw_rate) > 0.1 else "직선에서 실선 침범·이탈"
    else:  # timeout
        kind = "멈춤" if ego.speed < 0.5 else "시간 초과(진행 느림)"
    return {"kind": kind, "block": block}
