"""v1 차선 유지: Pure Pursuit 조향(뒷바퀴 축 기준) + IDM 차간 유지 (결정 기록 0002)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields

from avp.control import (accel_to_throttle, curve_speed_limit, idm_accel, pure_pursuit, rear_axle,
                         steer_to_action)
from avp.sim.extract import STEER_SIGN, lead_in_lane, max_steer_rad, reference_path


@dataclass(frozen=True)
class V1Params:
    v0: float = 13.9  # 목표 속도 m/s (50km/h)
    k_lookahead: float = 0.8
    min_lookahead: float = 5.0
    a_max: float = 1.5
    b: float = 3.0
    s0: float = 2.0
    T: float = 1.5
    a_lat_max: float | None = 2.0  # 곡선 앞 감속(횡가속도 한계 m/s²). None이면 끔 — 결정 기록 0002


def parse_v1_params(items: list[str]) -> V1Params:
    """실험용: ["k_lookahead=0.5", "a_lat_max=2.0"] → V1Params."""
    names = {f.name for f in fields(V1Params)}
    kw = {}
    for item in items:
        key, _, val = item.partition("=")
        if key not in names:
            raise ValueError(f"알 수 없는 v1 설정: {key} (가능: {', '.join(sorted(names))})")
        kw[key] = None if val.lower() == "none" else float(val)
    return V1Params(**kw)


class V1LaneKeep:
    name = "v1"
    version = "1.0.0"
    measures_act_time = True

    def __init__(self, params: V1Params = V1Params()):
        self.p = params
        changed = {k: v for k, v in asdict(params).items() if v != getattr(V1Params(), k)}
        if changed:  # 실험 설정이면 버전에 표시해 기본 v1 결과와 섞이지 않게
            self.version = f"{type(self).version}+" + ",".join(f"{k}={v}" for k, v in sorted(changed.items()))
        self.wheelbase = 2.5
        self.rear_offset = 0.0

    def env_config(self, real: bool = False) -> dict:
        return {}

    def reset(self, env) -> None:
        # 차량 치수에서 휠베이스와 뒷바퀴 축 위치를 읽는다 (DefaultVehicle: 앞 1.05m + 뒤 1.42m)
        a = env.agent
        self.rear_offset = float(a.REAR_WHEELBASE)
        self.wheelbase = float(a.FRONT_WHEELBASE + a.REAR_WHEELBASE)

    def act(self, env):
        p, a = self.p, env.agent
        path = reference_path(env)
        rx, ry = rear_axle(a.position[0], a.position[1], a.heading_theta, self.rear_offset)
        delta = pure_pursuit(rx, ry, a.heading_theta, a.speed, path,
                             wheelbase=self.wheelbase, k_lookahead=p.k_lookahead, min_lookahead=p.min_lookahead)
        v_target = p.v0
        if p.a_lat_max is not None:
            v_target = min(v_target, curve_speed_limit(path, p.a_lat_max))
        lead = lead_in_lane(env)
        gap, lead_speed = lead if lead is not None else (None, None)
        acc = idm_accel(a.speed, max(v_target, 0.1), gap, lead_speed, a_max=p.a_max, b=p.b, s0=p.s0, T=p.T)
        action = [steer_to_action(delta, max_steer_rad(env), STEER_SIGN), accel_to_throttle(acc)]
        plan = tuple((float(x), float(y)) for x, y in path[:20]) if len(path) >= 2 else None
        return action, plan
