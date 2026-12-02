"""에피소드 지표, 신뢰구간(Wilson·부트스트랩), 그룹 집계."""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import get_args

import numpy as np

from avp.frames import Frame, Outcome

CRASH_OUTCOMES = ("crash_vehicle", "crash_object")
MEAN_KEYS = ("route_completion", "avg_speed_kmh", "duration_s", "max_abs_jerk", "p95_abs_jerk", "max_abs_lat_acc",
             "act_ms_mean")


def _wrap(a: np.ndarray) -> np.ndarray:
    """각도 차이를 [-π, π)로 감는다."""
    return (a + np.pi) % (2 * np.pi) - np.pi


def episode_metrics(
    frames: Sequence[Frame], route_completion: float, act_ms: Sequence[float] | None, dt: float
) -> dict[str, float]:
    """한 에피소드의 지표. 프레임이 적어 미분할 수 없는 지표는 0.0. 모든 값은 유한수."""
    v = np.array([f.ego.speed for f in frames], dtype=float)
    h = np.array([f.ego.heading for f in frames], dtype=float)
    m: dict[str, float] = {
        "route_completion": float(route_completion),
        "avg_speed_kmh": float(v.mean() * 3.6) if len(v) else 0.0,
        "duration_s": float(len(frames) * dt),
        "max_abs_lat_acc": 0.0,
        "max_abs_jerk": 0.0,
        "p95_abs_jerk": 0.0,  # 승차감: 한 번 튄 값(페달 한 번)에 휘둘리지 않는 대표값
    }
    if len(frames) >= 2:
        yaw_rate = _wrap(np.diff(h)) / dt
        m["max_abs_lat_acc"] = float(np.max(np.abs(v[1:] * yaw_rate)))
    if len(frames) >= 3:
        jerk = np.abs(np.diff(v, n=2)) / (dt * dt)
        m["max_abs_jerk"] = float(jerk.max())
        m["p95_abs_jerk"] = float(np.percentile(jerk, 95))
    if act_ms is not None and len(act_ms) > 0:
        a = np.asarray(act_ms, dtype=float)
        m["act_ms_mean"] = float(a.mean())
        m["act_ms_p95"] = float(np.percentile(a, 95))
    return m


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """비율 k/n의 Wilson 95% 구간. 장면 수가 적을수록 넓어진다."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def bootstrap_mean_ci(values: Sequence[float], n_boot: int = 2000, seed: int = 0) -> tuple[float, float]:
    """평균의 부트스트랩 95% 구간(시드 고정 → 같은 입력이면 같은 결과)."""
    x = np.asarray(values, dtype=float)
    if len(x) == 0:
        return (0.0, 0.0)
    if len(x) == 1:
        return (float(x[0]), float(x[0]))
    rng = np.random.default_rng(seed)
    means = rng.choice(x, size=(n_boot, len(x)), replace=True).mean(axis=1)
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))


def _group(rows: Sequence[dict], driver: str, split: str, density: str) -> dict:
    n = len(rows)
    rates = {}
    for o in get_args(Outcome):
        k = sum(1 for r in rows if r["outcome"] == o)
        lo, hi = wilson_interval(k, n)
        rates[o] = {"value": k / n if n else 0.0, "lo": lo, "hi": hi}
    k = sum(1 for r in rows if r["outcome"] in CRASH_OUTCOMES)
    lo, hi = wilson_interval(k, n)
    rates["crash"] = {"value": k / n if n else 0.0, "lo": lo, "hi": hi}
    means = {}
    for key in MEAN_KEYS:
        vals = [r[key] for r in rows if key in r]
        if vals:
            lo, hi = bootstrap_mean_ci(vals)
            means[key] = {"value": float(np.mean(vals)), "lo": lo, "hi": hi}
    return {"driver": driver, "split": split, "density": density, "n": n, "rates": rates, "means": means}


def aggregate(rows: Sequence[dict]) -> dict:
    """(운전자, 분할, 교통량)별 + 교통량 전체("all") 그룹의 비율·평균과 구간.

    실제 장면("real")은 따로 한 그룹이고 "all"(자체 생성 지도 전체)에 섞지 않는다.
    """
    groups = []
    keys = sorted({(r["driver"], r["split"]) for r in rows})
    for driver, split in keys:
        sub = [r for r in rows if r["driver"] == driver and r["split"] == split]
        for density in sorted({r["density"] for r in sub}):
            groups.append(_group([r for r in sub if r["density"] == density], driver, split, density))
        pg = [r for r in sub if r["density"] != "real"]
        if pg:
            groups.append(_group(pg, driver, split, "all"))
    return {"groups": groups}
