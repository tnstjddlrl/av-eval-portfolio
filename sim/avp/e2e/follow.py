"""예측 궤적 추종기: E2E가 낸 웨이포인트(내 차 좌표계)를 v1과 같은 뒷바퀴 축 Pure Pursuit로 따라간다.

설계 5.4: 출력은 궤적이고 제어기는 모듈형과 같다 → "계획 부분만" 비교하는 공정한 실험.
속도는 궤적이 말하는 속도(첫 두 점 사이 = 약 0.75초 무렵)를 1차 지연(tau)으로 따른다.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from avp.control import accel_to_throttle, pure_pursuit, steer_to_action
from avp.sim.extract import STEER_SIGN

DT_WP = 0.5  # 웨이포인트 간격(초)
MAX_WP_M = 200.0  # 3초 안의 점이 이보다 멀면 말이 안 되는 출력 — 촘촘히 잇기가 거리에 비례해 멈추지 않게


@dataclass(frozen=True)
class FollowParams:
    k_lookahead: float = 0.8  # v1과 같음
    min_lookahead: float = 5.0
    tau: float = 0.5  # 목표 속도로 가는 시간 상수(초)
    a_min: float = -6.0
    a_max: float = 2.0
    wheelbase: float = 2.47  # DefaultVehicle 앞 1.05 + 뒤 1.42
    rear_offset: float = 1.42
    # 판 2: 궤적이 멈추라고 하고(목표 속도 < stop_v) 차도 거의 섰으면 제동 유지. 판 1(1.0.0)은 이때 가속도 0 →
    # 페달 변환이 +0.036(굴림 저항 보상)이라 조금씩 굴러갔다(4단계 최종 검토 Minor 2).
    stop_hold: bool = False
    stop_v: float = 0.3
    hold_decel: float = -1.0


def follow_params(rules: int) -> FollowParams:
    """규칙 판별 추종기 설정 (avp.e2e.rules)."""
    return FollowParams(stop_hold=rules >= 2)


def _degenerate(wp: np.ndarray) -> bool:
    if not np.all(np.isfinite(wp)) or float(np.abs(wp).max()) > MAX_WP_M:
        return True
    if np.all(wp[:, 0] <= 0.5):  # 앞으로 가는 점이 없음
        return True
    return bool(np.all(np.hypot(wp[:, 0], wp[:, 1]) < 0.3))  # 제자리


def _densify(path: np.ndarray, step: float = 1.0) -> np.ndarray:
    out = [path[0]]
    for a, b in zip(path[:-1], path[1:]):
        n = max(1, int(np.ceil(np.hypot(*(b - a)) / step)))
        out.extend(a + (b - a) * (i / n) for i in range(1, n + 1))
    return np.asarray(out)


def follow_waypoints(wp_ego: np.ndarray, speed: float, max_steer_rad: float,
                     p: FollowParams = FollowParams()) -> tuple[float, float]:
    """(MetaDrive 조향 −1..1, 가속·제동 −1..1). 퇴화한 출력(NaN·200m 밖·뒤쪽·제자리)이면 조향 0 + 최대 제동."""
    wp = np.asarray(wp_ego, dtype=float).reshape(-1, 2)
    if _degenerate(wp):
        return 0.0, accel_to_throttle(p.a_min)
    path = _densify(np.vstack([[0.0, 0.0], wp]))
    delta = pure_pursuit(-p.rear_offset, 0.0, 0.0, max(0.0, speed), path, wheelbase=p.wheelbase,
                         k_lookahead=p.k_lookahead, min_lookahead=p.min_lookahead)
    v_target = float(np.hypot(*(wp[1] - wp[0]))) / DT_WP
    acc = float(np.clip((v_target - speed) / p.tau, p.a_min, p.a_max))
    if p.stop_hold and v_target < p.stop_v and speed < p.stop_v:
        acc = min(acc, p.hold_decel)
    return steer_to_action(delta, max_steer_rad, STEER_SIGN), accel_to_throttle(acc)
