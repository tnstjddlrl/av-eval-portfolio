"""운전자 규격. 모듈형이든 E2E든 같은 규격으로 평가 러너에 꽂힌다."""
from __future__ import annotations

from typing import Protocol


class Driver(Protocol):
    name: str
    version: str
    measures_act_time: bool  # act() 시간이 실제 계획·제어 시간인지 (정책이 env.step 안에서 돌면 False)

    def env_config(self, real: bool = False) -> dict:
        """이 운전자에게 필요한 MetaDrive 설정 (예: 내장 정책). real = 실제 장면(ScenarioEnv)."""
        ...

    def reset(self, env) -> None: ...

    def act(self, env) -> tuple[list[float], tuple[tuple[float, float], ...] | None]:
        """(MetaDrive 행동 [조향, 가속], 표시용 계획 경로 또는 None)."""
        ...
