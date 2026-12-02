"""실제 운전자: nuScenes 기록을 그대로 재생 (내 버전 아님, 실제 장면 전용 참고용 — 결정 기록 0008)."""
from __future__ import annotations


class HumanReplay:
    name = "human"
    version = "nuscenes-log"
    measures_act_time = False

    def env_config(self, real: bool = False) -> dict:
        if not real:
            raise ValueError("human(실제 운전자)은 실제 장면에서만 돌릴 수 있습니다")
        from metadrive.policy.replay_policy import ReplayEgoCarPolicy

        return {"agent_policy": ReplayEgoCarPolicy}

    def reset(self, env) -> None:
        pass

    def act(self, env):
        return [0.0, 0.0], None  # 행동은 무시되고 기록이 재생된다
