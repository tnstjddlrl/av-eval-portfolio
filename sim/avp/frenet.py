"""Frenet 좌표계 후보 궤적 생성·충돌 검사·비용 선택 (v2, MetaDrive 의존 없음).

s: 기준 경로를 따라 간 거리, d: 왼쪽 양수 횡거리 (control.project_to_path와 같은 규약).
가로(d)는 5차, 세로(s)는 4차 다항식으로 목표 차선·목표 속도에 T초 동안 부드럽게 도달하고, 그 뒤는 그대로 유지한다.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
from numpy.polynomial import polynomial as P


def quintic(d0: float, dd0: float, ddd0: float, d1: float, dd1: float, ddd1: float, T: float) -> np.ndarray:
    """d(0)=d0, d'(0)=dd0, d''(0)=ddd0, d(T)=d1, d'(T)=dd1, d''(T)=ddd1 를 만족하는 5차 다항식 계수 (낮은 차수부터)."""
    A = np.array([[T**3, T**4, T**5], [3 * T**2, 4 * T**3, 5 * T**4], [6 * T, 12 * T**2, 20 * T**3]])
    b = np.array([d1 - (d0 + dd0 * T + ddd0 / 2 * T**2), dd1 - (dd0 + ddd0 * T), ddd1 - ddd0])
    return np.concatenate([[d0, dd0, ddd0 / 2], np.linalg.solve(A, b)])


def quartic(s0: float, v0: float, a0: float, v1: float, a1: float, T: float) -> np.ndarray:
    """s(0)=s0, s'(0)=v0, s''(0)=a0, s'(T)=v1, s''(T)=a1 를 만족하는 4차 다항식 계수."""
    A = np.array([[3 * T**2, 4 * T**3], [6 * T, 12 * T**2]])
    b = np.array([v1 - (v0 + a0 * T), a1 - a0])
    return np.concatenate([[s0, v0, a0 / 2], np.linalg.solve(A, b)])


def poly(c: np.ndarray, t: np.ndarray, deriv: int = 0) -> np.ndarray:
    return P.polyval(np.asarray(t, dtype=float), P.polyder(c, deriv) if deriv else c)


@dataclass
class Candidate:
    d_target: float
    v_target: float
    T: float
    t: np.ndarray
    s: np.ndarray
    d: np.ndarray
    v: np.ndarray
    a: np.ndarray
    cost: float = math.inf
    jerk_lat: float = 0.0  # Σ(d''')²·dt (T 동안)
    jerk_lon: float = 0.0  # Σ(s''')²·dt


def generate(s0: float, v0: float, a0: float, d0: float, dd0: float, ddd0: float, d_targets: Sequence[float],
             v_targets: Sequence[float], horizons: Sequence[float], dt: float = 0.1, total: float = 4.0) -> list[Candidate]:
    t = np.arange(0.0, total + dt / 2, dt)
    out = []
    for T in horizons:
        inside = t <= T + 1e-9
        ti = t[inside]
        for vt in v_targets:
            cs = quartic(s0, v0, a0, vt, 0.0, T)
            s_T = float(poly(cs, np.array([T]))[0])
            s = np.where(inside, poly(cs, t), s_T + vt * (t - T))
            v = np.where(inside, poly(cs, t, 1), vt)
            a = np.where(inside, poly(cs, t, 2), 0.0)
            js = float(np.sum(poly(cs, ti, 3) ** 2) * dt)
            for dtar in d_targets:
                cd = quintic(d0, dd0, ddd0, dtar, 0.0, 0.0, T)
                d = np.where(inside, poly(cd, t), dtar)
                jl = float(np.sum(poly(cd, ti, 3) ** 2) * dt)
                out.append(Candidate(float(dtar), float(vt), float(T), t, s, d, v, a, jerk_lat=jl, jerk_lon=js))
    return out


def predict(others: Sequence[tuple[float, float, float]], t: np.ndarray) -> np.ndarray:
    """주변 차 (s, d, 경로 방향 속도)를 등속으로 예측 → 모양 (N, len(t), 2)."""
    t = np.asarray(t, dtype=float)
    if not others:
        return np.zeros((0, len(t), 2))
    o = np.asarray(others, dtype=float)
    s = o[:, 0:1] + o[:, 2:3] * t[None, :]
    d = np.repeat(o[:, 1:2], len(t), axis=1)
    return np.stack([s, d], axis=-1)


def collides(c: Candidate, pred: np.ndarray, length: float = 5.5, width: float = 2.3, headway: float = 0.0,
             standstill: float = 0.0) -> bool:
    """후보가 예측된 차와 겹치면 True. 중심 간 세로 거리 length·가로 width 안이면 겹침.

    앞차 쪽만 standstill + 내 속도 × headway(초)를 더 띄운다(v2 1.1.0, 결정 기록 0016). 둘 다 0이면 1.0.0과 같다.
    """
    if len(pred) == 0:
        return False
    ds = pred[:, :, 0] - c.s[None, :]  # 앞이 양수
    dd = np.abs(pred[:, :, 1] - c.d[None, :])
    ahead = length + standstill + headway * np.maximum(c.v, 0.0)[None, :]
    return bool(np.any((ds > -length) & (ds < ahead) & (dd < width)))


@dataclass(frozen=True)
class Weights:
    lat_jerk: float = 0.1
    lon_jerk: float = 0.05
    speed: float = 1.0
    lane_change: float = 2.0
    horizon: float = 0.5
    lat_offset: float = 1.0  # Σ(d − d_target)²·dt — 목표 차선 중심으로 빨리 돌아오게


def _feasible(c: Candidate, a_limits: tuple[float, float]) -> bool:
    """가속도 한계 안이고 뒤로 가지 않는 후보 — select가 충돌 검사 전에 거르는 조건."""
    return not (c.a.min() < a_limits[0] - 1e-9 or c.a.max() > a_limits[1] + 1e-9 or c.v.min() < -0.1)


def _check_length(c: Candidate, d_current: float, change_length: float) -> float:
    """충돌 검사 앞뒤 길이: 차선을 바꾸는 후보는 change_length, 유지 후보는 5.5m."""
    return change_length if abs(c.d_target - d_current) > 0.5 else 5.5


def blockers(cands: list[Candidate], pred: np.ndarray, d_current: float, a_limits: tuple[float, float] = (-6.0, 3.0),
             change_length: float = 5.5, headway: float = 0.0, standstill: float = 0.0) -> list[int]:
    """select와 같은 규칙으로, 한계 안 후보를 하나라도 막는 물체(pred의 행 번호) — 막은 후보가 많은 순.

    select가 None일 때(모든 후보가 막혀 비상 감속) 무엇이 막았는지 기록하려고 쓴다. 결과 파일에 남겨
    실패 분석이 '왜 섰나'를 추측하지 않게 한다(2026-12-09 사전 점검: 막은 물체를 다시 계산해야 했음).
    """
    count: dict[int, int] = {}
    for c in cands:
        if not _feasible(c, a_limits):
            continue
        length = _check_length(c, d_current, change_length)
        for i in range(len(pred)):
            if collides(c, pred[i:i + 1], length=length, headway=headway, standstill=standstill):
                count[i] = count.get(i, 0) + 1
    return sorted(count, key=lambda i: (-count[i], i))


def select(cands: list[Candidate], pred: np.ndarray, d_current: float, v_desired: float,
           a_limits: tuple[float, float] = (-6.0, 3.0), w: Weights = Weights(),
           change_length: float = 5.5, headway: float = 0.0, standstill: float = 0.0) -> Candidate | None:
    """가속도 한계 밖·뒤로 가는·충돌하는 후보를 빼고 비용이 가장 낮은 후보. 없으면 None (상위에서 비상 감속).

    change_length: 차선을 바꾸는 후보의 앞뒤 충돌 검사 길이(유지 후보는 5.5m). 옆 차선 차 바로 앞뒤로 끼어들지 않게.
    headway·standstill: 앞차와 더 띄울 시간 간격(초)·정지 여유(m) — collides 참고.
    """
    best: Candidate | None = None
    for c in cands:
        if not _feasible(c, a_limits):
            continue
        if collides(c, pred, length=_check_length(c, d_current, change_length), headway=headway,
                    standstill=standstill):
            continue
        dt = float(c.t[1] - c.t[0]) if len(c.t) > 1 else 0.1
        c.cost = (w.lat_jerk * c.jerk_lat + w.lon_jerk * c.jerk_lon + w.speed * (v_desired - c.v_target) ** 2
                  + w.lane_change * abs(c.d_target - d_current) + w.horizon / c.T
                  + w.lat_offset * float(np.sum((c.d - c.d_target) ** 2) * dt))
        if best is None or c.cost < best.cost:
            best = c
    return best


def to_xy(path: np.ndarray, s: np.ndarray, d: np.ndarray) -> np.ndarray:
    """기준 경로를 따라 s 위치를 보간하고 왼쪽 법선 방향으로 d만큼 옮긴 좌표."""
    path = np.asarray(path, dtype=float).reshape(-1, 2)
    seg = np.diff(path, axis=0)
    seg_len = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seg_len)])
    s = np.clip(np.asarray(s, dtype=float), 0.0, cum[-1])
    i = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seg) - 1)
    u = (s - cum[i]) / np.where(seg_len[i] > 1e-9, seg_len[i], 1.0)
    base = path[i] + seg[i] * u[:, None]
    tan = seg[i] / np.where(seg_len[i] > 1e-9, seg_len[i], 1.0)[:, None]
    normal = np.stack([-tan[:, 1], tan[:, 0]], axis=1)  # 왼쪽
    return base + normal * np.asarray(d, dtype=float)[:, None]


def predict_xy(others: Sequence[tuple[float, float, float, float]], t: np.ndarray, path: np.ndarray) -> np.ndarray:
    """주변 차 (x, y, 진행 방향, 속도)를 실제 방향 그대로 등속 예측한 뒤 기준 경로에 투영 → (N, len(t), 2) = (s, d).

    경로 방향 속도만 쓰면 교차로에서 가로지르는 차가 '멈춘 차'로 보인다(2A 단계 발견) — 그래서 평면에서 예측한다.
    """
    from avp.control import project_to_path

    t = np.asarray(t, dtype=float)
    if not others:
        return np.zeros((0, len(t), 2))
    o = np.asarray(others, dtype=float)
    x = o[:, 0:1] + o[:, 3:4] * np.cos(o[:, 2:3]) * t[None, :]
    y = o[:, 1:2] + o[:, 3:4] * np.sin(o[:, 2:3]) * t[None, :]
    sd = project_to_path(path, np.stack([x.ravel(), y.ravel()], axis=1))
    return sd.reshape(len(o), len(t), 2)


def touches_lines(xy: np.ndarray, line_pts: np.ndarray, clearance: float) -> bool:
    """궤적(차 중심) 점 중 하나라도 선 점에서 clearance 안에 들어가면 True.

    실선·도로 가장자리를 밟는 후보를 버리는 데 쓴다. 선 점은 촘촘해야 한다(0.5m 간격 권장).
    """
    if len(xy) == 0 or len(line_pts) == 0:
        return False
    lo, hi = xy.min(axis=0) - clearance, xy.max(axis=0) + clearance
    pts = line_pts[np.all((line_pts >= lo) & (line_pts <= hi), axis=1)]
    if len(pts) == 0:
        return False
    d2 = ((xy[:, None, :] - pts[None, :, :]) ** 2).sum(axis=-1)
    return bool(d2.min() < clearance * clearance)


def densify(pts: np.ndarray, step: float = 0.5) -> np.ndarray:
    """꺾은선을 step 간격 이하의 점들로 촘촘하게."""
    pts = np.asarray(pts, dtype=float).reshape(-1, 2)
    if len(pts) < 2:
        return pts
    out = [pts[:1]]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(np.ceil(np.hypot(*(b - a)) / step)))
        out.append(a + (b - a) * (np.arange(1, n + 1)[:, None] / n))
    return np.concatenate(out)
