"""E2E 규칙 판(rules): 안내 신호·학습 라벨·추종기 규칙의 묶음. 데이터 파일 → 학습 기록 → 모델 기록(json)으로 이어지고,
운전자는 모델이 배운 판으로 돈다 — 확정·공개한 1.0.0의 동작을 새 규칙이 바꾸지 않게 (결정 기록 0014 '알려진 결함').

1 = e2e 1.0.0: 신호는 '30m 앞 경로 방향 − 지금 방향'만 보고, 교차로 직진은 경로 차선의 시작·끝 노드로,
    라벨은 고른 후보 궤적, 추종기는 정지 중 제동 유지 없음.
2 = e2e 1.1.0: 회전 신호를 회전이 끝날 때까지 유지, 교차로 직진은 연결로가 앞에 있을 때만,
    라벨은 선생님이 실제로 따라간 경로(차선 유지 = 목표 차선 중심선), 추종기는 정지 중 제동 유지.
"""
from __future__ import annotations

import numbers

CURRENT = 2
KNOWN = (1, 2)


def rules_of(meta: dict) -> int:
    """기록(데이터 파일 meta·학습 기록·모델 기록)의 규칙 판. 칸이 없으면 1(규칙 판 도입 전 = 1.0.0)."""
    r = meta.get("rules", 1)
    # 정수만 — null·2.9·true를 int()로 바꾸면 TypeError가 나거나 다른 판(2·1)이 된다
    if isinstance(r, bool) or not isinstance(r, numbers.Integral) or int(r) not in KNOWN:
        raise ValueError(f"알 수 없는 규칙 판: {r!r} (알려진 판 {KNOWN})")
    return int(r)
