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
# 끝날 때 내 차가 내비게이션 경로 밖 차선에 있음(교차로·로터리에서 안내와 다른 갈래로 감). 작업 10, E2E 실패 유형
OFF_ROUTE = "경로 안내와 다른 길"


# 실제 장면(nuScenes 기록 재생) 전용 유형. 주변 물체는 기록대로 움직이고 내 차에 반응하지 않는다.
REAL_REAR = "뒤차 추돌(기록 재생 차량은 반응하지 않음)"
REAL_OBJECT_KIND = {"pedestrian": "보행자 충돌", "cyclist": "자전거 충돌", "object": "정지 물체(콘·차단봉 등) 충돌"}
REAL_OFF_ROUTE = "기록 경로에서 4m 넘게 벗어남"
REAL_STOPPED = "기록이 끝날 때까지 도착 못 함(멈춤)"
REAL_SLOW = "기록이 끝날 때까지 도착 못 함(진행 느림)"


def _corners(x: float, y: float, h: float, length: float, width: float) -> list[tuple[float, float]]:
    c, s = math.cos(h), math.sin(h)
    return [(x + a * c - b * s, y + a * s + b * c)
            for a, b in ((length / 2, width / 2), (length / 2, -width / 2), (-length / 2, -width / 2), (-length / 2, width / 2))]


def _point_segment(p, a, b) -> float:
    ax, ay = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / (ax * ax + ay * ay or 1e-12)))
    return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)


def _overlap(p: list, q: list) -> bool:
    """두 볼록 사각형이 겹치는지(분리축 정리)."""
    for poly in (p, q):
        for i in range(4):
            ex, ey = poly[(i + 1) % 4][0] - poly[i][0], poly[(i + 1) % 4][1] - poly[i][1]
            nx, ny = -ey, ex
            pa = [nx * v[0] + ny * v[1] for v in p]
            qa = [nx * v[0] + ny * v[1] for v in q]
            if max(pa) < min(qa) or max(qa) < min(pa):
                return False
    return True


def box_gap(ego: Ego, ego_size: tuple[float, float], a: Agent) -> float:
    """내 차와 물체의 외곽(회전 사각형) 사이 거리 m. 겹치면 0."""
    p = _corners(ego.x, ego.y, ego.heading, *ego_size)
    q = _corners(a.x, a.y, a.heading, a.length, a.width)
    if _overlap(p, q):
        return 0.0
    return min(min(_point_segment(v, q[i], q[(i + 1) % 4]) for v in p for i in range(4)),
               min(_point_segment(v, p[i], p[(i + 1) % 4]) for v in q for i in range(4)))


EGO_SIZE = (4.515, 1.852)  # MetaDrive 0.4.3 DefaultVehicle 길이·폭 m — 실행기가 넘기는 내 차 크기와 같다(시험으로 확인)


def _nearest(ego: Ego, agents: Sequence[Agent], ego_size: tuple[float, float] | None = None) -> Agent | None:
    """충돌 상대: ego_size가 있으면 외곽 간격(실제로 닿은 물체), 없으면 중심 거리가 가장 작은 물체(2026-12-08까지의
    자체 생성 지도 규칙 — 지금은 실행기가 늘 크기를 준다, 결정 기록 0017)."""
    if not agents:
        return None
    if ego_size is not None:
        return min(agents, key=lambda a: box_gap(ego, ego_size, a))
    return min(agents, key=lambda a: math.hypot(a.x - ego.x, a.y - ego.y))


def classify_failure(outcome: Outcome, ego: Ego, others: Sequence[Agent], end_node: str | None,
                     yaw_rate: float, *, end_segment: tuple[str, str] | None = None,
                     blocked: Sequence[tuple[str, str]] = (), real: bool = False,
                     ego_size: tuple[float, float] | None = None, on_route: bool = True) -> dict | None:
    """실패 유형·위치. blocked = 경로에서 실선에 가로막혀 차가 지날 틈이 없는 도로 조각들(avp.sim.mapcheck, 결정 기록 0006·0018).

    그 조각 안이나 바로 앞 조각에서의 실선 침범·이탈은 운전자 실패가 아니라 지도 결함으로 따로 센다.
    real=True(실제 장면)면 위치(block)는 None이고 실제 장면 전용 유형을 쓴다(결정 기록 0008).
    충돌 상대는 결과 종류에 맞는 물체 중 가장 가까운 것(차량 충돌 → 차량, 물체 충돌 → 차량이 아닌 것).
    ego_size(내 차 길이, 폭)를 주면 "가장 가까운"을 외곽 간격으로 잰다 — 옆 차로의 차 중심이 더 가까워도
    실제로 닿은 것은 뒤차인 경우를 구분하려고(최종 검토 Important 1). 실행기는 실제 장면과 자체 생성 지도 모두에
    준다(자체 생성 지도는 2026-12-09부터, 결정 기록 0017 — 그 전 결과는 relabel_crash로 다시 분류).
    on_route=False(자체 생성 지도, 끝 위치가 경로 밖 차선 — avp.sim.mapcheck.ends_on_route)면 충돌이 아닌 실패는
    '경로 안내와 다른 길'이다. 충돌은 충돌 유형 그대로(무엇과 부딪혔는지가 실패의 내용). 실제 장면은 기록 경로 규칙
    (REAL_OFF_ROUTE)을 쓰므로 보지 않는다. 실행기는 안내 신호를 받는 운전자(e2e)만 on_route를 판정한다.
    """
    if outcome == "arrived":
        return None
    if not real and outcome == "out_of_road" and end_segment is not None:
        for seg in blocked:
            if end_segment == tuple(seg) or end_segment[1] == seg[0]:
                return {"kind": MAP_BLOCKED, "block": block_type(seg[1])}
    if not real and not on_route and outcome not in ("crash_vehicle", "crash_object"):
        return {"kind": OFF_ROUTE, "block": block_type(end_node)}
    block = None if real else block_type(end_node)
    if outcome == "crash_vehicle":
        o = _nearest(ego, [a for a in others if a.kind == "vehicle"], ego_size)
        if o is None:
            kind = "차량 충돌(상대 위치 불명)"
        else:
            rel = abs((o.heading - ego.heading + math.pi) % (2 * math.pi) - math.pi)  # 진행 방향 차이 0~π
            # 내 차 좌표계로: x = 앞쪽 거리
            lx = math.cos(ego.heading) * (o.x - ego.x) + math.sin(ego.heading) * (o.y - ego.y)
            if rel > 2.6:  # 약 150° 이상
                kind = "마주 오는 차와 충돌"
            elif rel > 0.8:  # 약 45° 이상: 교차로에서 가로지르거나 회전하는 차
                kind = "교차·회전 차량과 충돌"
            elif lx > 1.0:
                kind = "앞차 추돌"
            elif lx < -1.0:
                kind = REAL_REAR if real else "후방 추돌"
            else:
                kind = "측면 충돌"
    elif outcome == "crash_object":
        o = _nearest(ego, [a for a in others if a.kind != "vehicle"], ego_size)
        kind = REAL_OBJECT_KIND.get(o.kind, "물체 충돌") if (real and o is not None) else "물체 충돌"
    elif outcome == "out_of_road":
        if real:
            kind = REAL_OFF_ROUTE
        else:
            kind = "곡선에서 실선 침범·이탈" if abs(yaw_rate) > 0.1 else "직선에서 실선 침범·이탈"
    else:  # timeout
        if real:
            kind = REAL_STOPPED if ego.speed < 0.5 else REAL_SLOW
        else:
            kind = "멈춤" if ego.speed < 0.5 else "시간 초과(진행 느림)"
    return {"kind": kind, "block": block}


def relabel_crash(ep: dict, ego_size: tuple[float, float] = EGO_SIZE) -> dict | None:
    """저장된 자체 생성 지도 차량 충돌 결과를 닿은 차 기준으로 다시 분류한 실패 dict — 바뀌지 않으면 None.

    충돌 유형은 마지막 프레임(내 차·주변 물체)만으로 정해지고 위치 기호(block)는 그대로라, 다시 돌리지 않고
    결과 파일만으로 다시 분류할 수 있다(결정 기록 0017). 실제 장면은 처음부터 이 기준이라 대상이 아니다.
    """
    from avp.frames import agent_from_row, ego_from_row

    fail = ep.get("failure")
    if ep["outcome"] != "crash_vehicle" or not fail or ep["meta"]["density"] == "real":
        return None
    fr = ep["frames"]
    others = [agent_from_row(r) for r in fr["others"][-1]]
    new = classify_failure("crash_vehicle", ego_from_row(fr["ego"][-1]), others, None, 0.0, ego_size=ego_size)
    if new["kind"] == fail["kind"]:
        return None
    return {**fail, "kind": new["kind"]}


def relabel_map_blocked(ep: dict, end_segment: tuple[str, str] | None,
                        blocked: Sequence[Sequence[str]]) -> dict | None:
    """저장된 결과 하나를 지도 결함 규칙(결정 기록 0018)으로 다시 본다. end_segment = 마지막 위치가 놓인 경로 조각
    (avp.sim.mapcheck.end_segment_at), blocked = 그 지도의 막힌 조각들(data/mapcheck/<분할>.json).
    classify_failure와 같은 규칙: 자체 생성 지도의 도로 이탈이 막힌 조각 안이나 바로 앞 조각에서 끝났으면 지도 결함.
    바뀌면 새 failure, 아니면 None."""
    fail = ep.get("failure")
    if ep["outcome"] != "out_of_road" or not fail or fail["kind"] == MAP_BLOCKED or ep["meta"]["density"] == "real":
        return None
    if end_segment is None:
        return None
    for seg in blocked:
        if tuple(end_segment) == tuple(seg) or end_segment[1] == seg[0]:
            return {"kind": MAP_BLOCKED, "block": block_type(seg[1])}
    return None

