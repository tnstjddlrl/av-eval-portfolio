"""참고선: MetaDrive 내장 IDM 정책 (내 버전 아님). 시뮬레이터의 정답 차선 정보를 쓰는 강한 기준.

실제 장면에서는 같은 IDM 계열의 TrajectoryIDMPolicy가 기록 경로를 따라간다(MetaDrive가 경로를 넘겨줌).
"""
from __future__ import annotations


class ReferenceIDM:
    name = "reference"
    version = "metadrive-0.4.3-idm"
    measures_act_time = False

    def env_config(self, real: bool = False) -> dict:
        from metadrive.policy.idm_policy import IDMPolicy, TrajectoryIDMPolicy

        return {"agent_policy": TrajectoryIDMPolicy if real else IDMPolicy}

    def reset(self, env) -> None:
        pass

    def act(self, env):
        return [0.0, 0.0], None  # 행동은 무시되고 내장 정책이 운전한다
