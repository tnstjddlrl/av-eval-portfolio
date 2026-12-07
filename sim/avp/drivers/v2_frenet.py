"""v2 차선 변경·회피: Frenet 후보 궤적 + 비용 선택, 추종은 v1과 같은 뒷바퀴 축 Pure Pursuit (결정 기록 0005)."""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from avp.control import accel_to_throttle, curve_speed_limit, project_to_path, pure_pursuit, rear_axle, steer_to_action
from avp.frenet import Weights, generate, predict_xy, select, to_xy, touches_lines
from avp.sim.extract import (STEER_SIGN, current_lane_no, lane_options, max_steer_rad, others_state,
                             planning_solid_points, reference_path)


def path_length(path: np.ndarray) -> float:
    return float(np.sum(np.hypot(*np.diff(path, axis=0).T))) if len(path) > 1 else 0.0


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
    change_length: float = 10.0  # 차선 변경 후보의 앞뒤 충돌 검사 길이 m (유지 후보는 5.5m)


class V2Frenet:
    name = "v2"
    version = "1.0.0"
    measures_act_time = True

    def __init__(self, params: V2Params = V2Params()):
        self.p = params
        changed = {k: v for k, v in asdict(params).items() if v != getattr(V2Params(), k)}
        if changed:
            self.version = f"{type(self).version}+" + ",".join(f"{k}={v}" for k, v in sorted(changed.items()))
        self.wheelbase = 2.5
        self.rear_offset = 0.0
        self.weights = Weights(lane_change=params.lane_change, speed=params.speed)

    def env_config(self, real: bool = False) -> dict:
        return {}

    def reset(self, env) -> None:
        a = env.agent
        self.rear_offset = float(a.REAR_WHEELBASE)
        self.wheelbase = float(a.FRONT_WHEELBASE + a.REAR_WHEELBASE)
        # 실선 점(0.5m 간격, 물리 엔진의 실선 충돌 상자). MetaDrive는 차체가 실선에 닿으면 장면을 끝낸다.
        # 램프 근처처럼 실선이 차선을 가로지르는 곳이 있어, 그 선을 밟는 후보를 미리 버린다(결정 기록 0006).
        self.solid_pts = planning_solid_points(env)  # 실제 장면은 빈 배열(종료 규칙이 4m 경로 이탈, 결정 기록 0008)
        self.clearance = float(a.top_down_width) / 2.0 + 0.1
        self.commit: int | None = None  # 진행 중인 차선 변경의 목표 차선 번호
        self.last_choice = None  # 마지막으로 고른 후보 (t, 세계 좌표 xy) — E2E 학습 라벨(규칙 판 1)용, 비상 감속이면 None
        self.last_label = None  # 실제로 따라간 경로를 같은 시각표로 (t, xy) — E2E 학습 라벨(규칙 판 2)용, 비상 감속이면 None

    def _steer(self, env, path_xy: np.ndarray) -> float:
        a, p = env.agent, self.p
        rx, ry = rear_axle(a.position[0], a.position[1], a.heading_theta, self.rear_offset)
        delta = pure_pursuit(rx, ry, a.heading_theta, a.speed, path_xy, wheelbase=self.wheelbase,
                             k_lookahead=p.k_lookahead, min_lookahead=p.min_lookahead)
        return steer_to_action(delta, max_steer_rad(env), STEER_SIGN)

    def act(self, env):
        a, p = env.agent, self.p
        self.last_choice = None
        self.last_label = None
        path = reference_path(env, ahead_m=80.0)
        if len(path) < 2:
            return [0.0, accel_to_throttle(-p.emergency_decel)], None
        v = float(a.speed)
        ego_sd = project_to_path(path, np.asarray([a.position], dtype=float))[0]
        d0 = float(ego_sd[1])
        opts = lane_options(env, path)
        offsets = [d for d, _ in opts]
        lane_d = {k: d for d, k in opts}
        cur = current_lane_no(env)
        if self.commit is not None and (self.commit == cur or self.commit not in lane_d):
            self.commit = None  # 목표 차선에 들어섰거나(완료) 도로 조각이 바뀌어 목표가 사라짐
        # 비용의 '차선 변경' 기준: 변경 중이면 목표 차선 → 도중에 원래 차선으로 되돌아가지 않게(히스테리시스)
        d_current = lane_d.get(self.commit, lane_d.get(cur, min(offsets, key=lambda o: abs(o - d0))))
        v_desired = min(p.v0, curve_speed_limit(path, p.a_lat_max))
        # 옆 속도(dd0): 차선 유지 중에는 0으로 둔다(넣으면 목표점이 지금의 쏠림을 따라가 커브에서 교정이 약해짐).
        # 차선 변경 중에는 실제 옆 속도를 넣어, 이미 시작한 변경을 이어서 계획한다(매번 0에서 다시 세우면 끝나지 않음).
        dd0 = 0.0
        if self.commit is not None:
            k = min(1, len(path) - 1)
            psi = float(np.arctan2(path[k, 1] - path[0, 1], path[k, 0] - path[0, 0]))
            dd0 = v * float(np.sin(a.heading_theta - psi))
        cands = generate(0.0, v, 0.0, d0, dd0, 0.0, offsets, [v_desired * k for k in p.v_steps], p.horizons)
        cands = [c for c in cands if not touches_lines(to_xy(path, c.s, c.d), self.solid_pts, self.clearance)]
        if not cands:  # 모든 후보가 실선을 밟음 → 비상 감속
            return [self._steer(env, path), accel_to_throttle(-p.emergency_decel)], tuple(map(tuple, path[:20]))
        pred = predict_xy(others_state(env), cands[0].t, path)  # 실제 진행 방향대로 예측
        best = select(cands, pred, d_current=d_current, v_desired=v_desired, w=self.weights,
                      change_length=p.change_length)
        if best is None:  # 모든 후보가 막힘 → 현재 차선을 따라 비상 감속 (Review Focus 2)
            return [self._steer(env, path), accel_to_throttle(-p.emergency_decel)], tuple(map(tuple, path[:20]))
        xy = to_xy(path, best.s, best.d)
        self.last_choice = (best.t, xy)
        target = min(opts, key=lambda o: abs(o[0] - best.d_target))[1]
        self.commit = target if target != cur else None
        if self.commit is not None:
            # 차선 변경: 안전 검사(충돌·실선)를 통과한 그 궤적을 그대로 따라간다(실행 = 검사한 것)
            steer_path = xy
            self.last_label = (best.t, xy)
        else:
            # 차선 유지: 목표 차선 중심선. 옆 속도 0에서 세운 5차 다항식은 처음 1~2초가 거의 평평해 커브에서 교정이 약하다.
            s_grid = np.arange(0.0, path_length(path), 1.0)
            steer_path = to_xy(path, s_grid, np.full(len(s_grid), best.d_target))
            self.last_label = (best.t, to_xy(path, best.s, np.full(len(best.s), best.d_target)))  # 같은 s, 중심선 위
        # 후보는 가속도 0에서 시작하므로 0.3초 뒤 속도로는 가속이 굼뜨다 → 1초 동안의 평균 가속도를 따른다
        acc = float(np.interp(1.0, best.t, best.v)) - v
        plan = tuple((float(x), float(y)) for x, y in xy[::2][:20])
        return [self._steer(env, steer_path), accel_to_throttle(acc)], plan
