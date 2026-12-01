"""v2 차선 변경·회피: Frenet 후보 궤적 + 비용 선택, 추종은 v1과 같은 뒷바퀴 축 Pure Pursuit (결정 기록 0005)."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np

from avp.control import accel_to_throttle, curve_speed_limit, project_to_path, pure_pursuit, rear_axle, steer_to_action
from avp.frenet import Weights, generate, predict_xy, select, to_xy


def path_length(path: np.ndarray) -> float:
    return float(np.sum(np.hypot(*np.diff(path, axis=0).T))) if len(path) > 1 else 0.0
from avp.sim.extract import STEER_SIGN, lane_offsets, max_steer_rad, others_state, reference_path


@dataclass(frozen=True)
class V2Params:
    v0: float = 13.9  # 목표 속도 m/s (50km/h)
    a_lat_max: float = 2.0  # 곡선 앞 감속 (v1과 같음)
    v_steps: tuple = (0.0, 0.5, 0.75, 1.0)  # 목표 속도 후보 = 원하는 속도 × 이 값들
    horizons: tuple = (3.0, 4.0, 5.0)
    emergency_decel: float = 6.0
    k_lookahead: float = 0.8
    min_lookahead: float = 5.0
    lane_change: float = 2.0  # 비용 가중치: 차선 변경
    speed: float = 1.0  # 비용 가중치: 원하는 속도와의 차이


class V2Frenet:
    name = "v2"
    version = "1.0.0-dev"
    measures_act_time = True

    def __init__(self, params: V2Params = V2Params()):
        self.p = params
        changed = {k: v for k, v in asdict(params).items() if v != getattr(V2Params(), k)}
        if changed:
            self.version = f"{type(self).version}+" + ",".join(f"{k}={v}" for k, v in sorted(changed.items()))
        self.wheelbase = 2.5
        self.rear_offset = 0.0
        self.weights = Weights(lane_change=params.lane_change, speed=params.speed)

    def env_config(self) -> dict:
        return {}

    def reset(self, env) -> None:
        a = env.agent
        self.rear_offset = float(a.REAR_WHEELBASE)
        self.wheelbase = float(a.FRONT_WHEELBASE + a.REAR_WHEELBASE)

    def _steer(self, env, path_xy: np.ndarray) -> float:
        a, p = env.agent, self.p
        rx, ry = rear_axle(a.position[0], a.position[1], a.heading_theta, self.rear_offset)
        delta = pure_pursuit(rx, ry, a.heading_theta, a.speed, path_xy, wheelbase=self.wheelbase,
                             k_lookahead=p.k_lookahead, min_lookahead=p.min_lookahead)
        return steer_to_action(delta, max_steer_rad(env), STEER_SIGN)

    def act(self, env):
        a, p = env.agent, self.p
        path = reference_path(env, ahead_m=80.0)
        if len(path) < 2:
            return [0.0, accel_to_throttle(-p.emergency_decel)], None
        v = float(a.speed)
        ego_sd = project_to_path(path, np.asarray([a.position], dtype=float))[0]
        d0 = float(ego_sd[1])
        offsets = lane_offsets(env, path)
        d_current = min(offsets, key=lambda o: abs(o - d0))
        v_desired = min(p.v0, curve_speed_limit(path, p.a_lat_max))
        # 옆 속도(dd0)를 계획에 넣으면 목표점이 지금의 쏠림을 따라가 교정이 약해진다(커브에서 이탈) →
        # 계획은 위치 오차(d0)만으로 세우고, 방향 오차는 Pure Pursuit의 기하 계산이 바로잡게 한다.
        cands = generate(0.0, v, 0.0, d0, 0.0, 0.0, offsets, [v_desired * k for k in p.v_steps], p.horizons)
        pred = predict_xy(others_state(env), cands[0].t, path)  # 실제 진행 방향대로 예측
        best = select(cands, pred, d_current=d_current, v_desired=v_desired, w=self.weights)
        if best is None:  # 모든 후보가 막힘 → 현재 차선을 따라 비상 감속 (Review Focus 2)
            return [self._steer(env, path), accel_to_throttle(-p.emergency_decel)], tuple(map(tuple, path[:20]))
        xy = to_xy(path, best.s, best.d)
        if abs(best.d_target - d_current) < 0.5:
            # 차선 유지: 5차 다항식은 처음 1~2초 동안 지금의 쏠림을 거의 그대로 두므로 교정이 약하다 →
            # v1처럼 목표 차선 중심선을 직접 따라간다. 차선 변경일 때만 후보 궤적을 따라간다.
            s_grid = np.arange(0.0, path_length(path), 1.0)
            steer_path = to_xy(path, s_grid, np.full(len(s_grid), best.d_target))
        else:
            steer_path = xy
        # 후보는 가속도 0에서 시작하므로 0.3초 뒤 속도로는 가속이 굼뜨다 → 1초 동안의 평균 가속도를 따른다
        acc = float(np.interp(1.0, best.t, best.v)) - v
        plan = tuple((float(x), float(y)) for x, y in xy[::2][:20])
        return [self._steer(env, steer_path), accel_to_throttle(acc)], plan
