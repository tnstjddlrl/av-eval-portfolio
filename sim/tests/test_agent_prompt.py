"""실패 분석 에이전트에게 주는 글 — 2026-12-09 사전 점검에서 되풀이된 오독을 막는 사실들."""
from avp.agent.groups import Group
from avp.agent.prompt import SYSTEM, task_message


def _group(driver: str) -> Group:
    return Group(id=f"{driver}-pg-abcdef", driver=driver, driver_version="1.1.0", suite="pg", kind="멈춤",
                 scene_ids=("dev-mid-00001",))


def test_system_prompt_names_the_recurring_misreadings():
    assert "v1은 v2의 이전 판이 아닙니다" in SYSTEM
    assert "회귀" in SYSTEM and "earlier_versions" in SYSTEM
    assert "좌우 2m 띠" in SYSTEM and "같은 차로" in SYSTEM
    assert "0.1초 전" in SYSTEM  # throttle은 앞 걸음의 판단
    assert "실제로 닿은" in SYSTEM  # 충돌 유형의 상대 = 닿은 물체(결정 기록 0017)


def test_v2_task_carries_the_checks_of_the_code():
    text = task_message(_group("v2"), 300, "설계 글")
    for fact in ("−6 m/s²", "−0.37", "2.3m", "5.5m + 1m + 후보 속도 × 1초", "기준 경로 앞 20점", "직선 등속", "최소 5m"):
        assert fact in text, fact
    assert "−0.37" not in task_message(_group("v1"), 300, "설계 글")  # 운전자별 사실은 그 운전자에만
