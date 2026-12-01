"""회귀 시험(NRT): 개발용 세트 일부를 돌려 커밋된 기준값과 비교한다.

코드를 바꿨는데 운전 실력이 몰래 나빠지는 것을 CI에서 잡기 위한 것이다.
플랫폼(맥·리눅스) 물리 계산 차이로 조금 다른 것은 허용 오차로 넘긴다.
"""
from __future__ import annotations

import json
import tempfile
from collections.abc import Sequence
from pathlib import Path

from avp.frames import read_gz_json
from avp.sim.env import DENSITY

BASELINE = Path(__file__).resolve().parent.parent / "nrt" / "baseline.json"


def run_nrt(drivers: Sequence[str] = ("v1", "v2"), limit: int = 10, workers: int = 4) -> dict:
    """개발용 세 교통량 × 앞에서 limit개 시드. 운전자별 결과 수와 완주율 평균."""
    from avp.runner import run_suite

    out: dict[str, dict] = {}
    with tempfile.TemporaryDirectory() as tmp:
        for drv in drivers:
            paths = run_suite(drv, "dev", list(DENSITY), Path(tmp), workers=workers, limit=limit)
            eps = [read_gz_json(p) for p in paths]
            oc = [e["outcome"] for e in eps]
            out[drv] = {
                "n": len(eps),
                "arrived": oc.count("arrived"),
                "crash": oc.count("crash_vehicle") + oc.count("crash_object"),
                "out_of_road": oc.count("out_of_road"),
                "timeout": oc.count("timeout"),
                "route_completion_mean": round(sum(e["metrics"]["route_completion"] for e in eps) / max(1, len(eps)), 4),
            }
    return out


def compare(current: dict, baseline: dict, count_tol: int = 2, rc_tol: float = 0.03) -> list[str]:
    """나빠진 것만 문제로 센다(좋아진 것은 통과). 문제가 없으면 빈 목록."""
    probs: list[str] = []
    for drv, b in baseline.items():
        c = current.get(drv)
        if c is None:
            probs.append(f"{drv} 결과 없음 (기준값에는 있음)")
            continue
        if c["n"] != b["n"]:
            probs.append(f"{drv} 장면 수 {b['n']} → {c['n']} (같아야 비교 가능)")
            continue
        if b["arrived"] - c["arrived"] > count_tol:
            probs.append(f"{drv} 도착 {b['arrived']} → {c['arrived']} (허용 ±{count_tol})")
        for key, name in (("crash", "충돌"), ("out_of_road", "실선 침범·이탈")):
            if c[key] - b[key] > count_tol:
                probs.append(f"{drv} {name} {b[key]} → {c[key]} (허용 ±{count_tol})")
        drop = b["route_completion_mean"] - c["route_completion_mean"]
        if drop > rc_tol + 1e-9:
            probs.append(f"{drv} 완주율 {b['route_completion_mean']:.1%} → {c['route_completion_mean']:.1%} "
                         f"(허용 ±{rc_tol * 100:.1f}%p)")
    return probs


def load_baseline(path: Path = BASELINE) -> dict:
    return json.loads(Path(path).read_text("utf-8"))


def write_baseline(data: dict, path: Path = BASELINE) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", "utf-8")
