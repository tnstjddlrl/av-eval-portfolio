"""v1 차선 유지: Pure Pursuit 조향 + IDM 차간 유지 (결정 기록 0002)."""
from __future__ import annotations

from dataclasses import dataclass

from avp.control import accel_to_throttle, idm_accel, pure_pursuit, steer_to_action
from avp.sim.extract import STEER_SIGN, lead_in_lane, max_steer_rad, reference_path


@dataclass(frozen=True)
class V1Params:
    v0: float = 13.9  # 목표 속도 m/s (50km/h)
    k_lookahead: float = 0.8
    min_lookahead: float = 5.0
    wheelbase: float = 2.5
    a_max: float = 1.5
    b: float = 3.0
    s0: float = 2.0
    T: float = 1.5


class V1LaneKeep:
    name = "v1"
    version = "1.0.0-dev"
    measures_act_time = True

    def __init__(self, params: V1Params = V1Params()):
        self.p = params

    def env_config(self) -> dict:
        return {}

    def reset(self, env) -> None:
        pass

    def act(self, env):
        p, a = self.p, env.agent
        path = reference_path(env)
        delta = pure_pursuit(a.position[0], a.position[1], a.heading_theta, a.speed, path,
                             wheelbase=p.wheelbase, k_lookahead=p.k_lookahead, min_lookahead=p.min_lookahead)
        lead = lead_in_lane(env)
        gap, lead_speed = lead if lead is not None else (None, None)
        acc = idm_accel(a.speed, p.v0, gap, lead_speed, a_max=p.a_max, b=p.b, s0=p.s0, T=p.T)
        action = [steer_to_action(delta, max_steer_rad(env), STEER_SIGN), accel_to_throttle(acc, p.a_max, p.b)]
        plan = tuple((float(x), float(y)) for x, y in path[:20]) if len(path) >= 2 else None
        return action, plan
