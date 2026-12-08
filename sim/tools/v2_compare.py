"""v2 두 판을 같은 장면끼리 비교한다: 완주율 짝차이(부트스트랩 1만 번), 결과 수, 평균 속도, p95 저크, 재출발 사건.

기본은 1.1.0(data/runs/v2) vs 1.0.0(data/archive/v2-1.0.0/runs/v2). sim 폴더에서 `.venv/bin/python tools/v2_compare.py`.
측정 기록 docs/measurements/2026-12-09-v2-1.1.0.md의 표가 이 출력이다.
"""
import math
from collections import Counter
from pathlib import Path

import numpy as np

from avp.frames import read_gz_json

D = Path("../data")
SRC = {"1.0.0": D / "archive/v2-1.0.0/runs/v2", "1.1.0": D / "runs/v2"}
rng = np.random.default_rng(0)


def load(d, prefix):
    return {(ep := read_gz_json(p))["meta"]["scene_id"]: ep for p in sorted(Path(d).glob(f"{prefix}-*.json.gz"))}


def ci(x, n=10000):
    x = np.asarray(x); idx = rng.integers(0, len(x), (n, len(x)))
    return np.percentile(x[idx].mean(1), [2.5, 97.5])


def lead_of(e, others):
    x, y, h = e[0], e[1], e[2]; c, s = math.cos(h), math.sin(h); best = None
    for o in others:
        dx, dy = o[1] - x, o[2] - y; lon, lat = dx * c + dy * s, -dx * s + dy * c
        dh = abs((o[3] - h + math.pi) % (2 * math.pi) - math.pi)
        if 0 < lon < 30 and abs(lat) < 1.8 and dh < 0.5 and (best is None or lon < best[1]):
            best = (o[0], lon, o[6], o[4])
    return best


def gap(e, o):  # 앞뒤 범퍼 사이(내 차 길이 4.5m 가정)
    h = e[2]; lon = (o[1] - e[0]) * math.cos(h) + (o[2] - e[1]) * math.sin(h)
    return lon - (o[4] + 4.5) / 2


def restarts(ep):
    """내 차와 바로 앞차가 함께 서 있다가(<0.3m/s) 앞차가 출발(≥0.5m/s)한 사건마다:
    출발 지연(앞차 출발 → 내 차 0.5m/s), 5초 뒤 간격 증가, 5초 뒤 속도 비(내 차/앞차)."""
    E, O = ep["frames"]["ego"], ep["frames"]["others"]; n = len(E); out = []; i = 0
    while i < n - 1:
        ld = lead_of(E[i], O[i]) if E[i][3] < 0.3 else None
        if not (ld and ld[2] < 0.3):
            i += 1; continue
        lid = ld[0]; j = i
        while j < n:
            o = next((o for o in O[j] if o[0] == lid), None)
            if o is None or E[j][3] >= 0.5 or o[6] >= 0.5: break
            j += 1
        if j >= n: break
        o = next((o for o in O[j] if o[0] == lid), None)
        if o is None or o[6] < 0.5 or E[j][3] >= 0.5:
            i = j + 1; continue
        k = j
        while k < n and E[k][3] < 0.5: k += 1
        j5 = j + 50
        o5 = next((o for o in O[j5] if o[0] == lid), None) if j5 < n else None
        ev = {"delay": (k - j) / 10 if k < n else None}
        if o5 is not None:
            ev["grow5"] = gap(E[j5], o5) - gap(E[j], o)
            ev["ratio5"] = E[j5][3] / max(o5[6], 0.1)
        out.append(ev); i = max(k, j + 1)
    return out


for split in ("dev", "test"):
    A, B = load(SRC["1.0.0"], split), load(SRC["1.1.0"], split)
    assert set(A) == set(B), split
    for suite, pred in (("합성", lambda s: "-real-" not in s), ("실제", lambda s: "-real-" in s),
                        ("low", lambda s: "-low-" in s), ("mid", lambda s: "-mid-" in s), ("high", lambda s: "-high-" in s)):
        ids = sorted(s for s in A if pred(s))
        ra = np.array([A[i]["metrics"]["route_completion"] for i in ids]); rb = np.array([B[i]["metrics"]["route_completion"] for i in ids])
        lo, hi = ci(rb - ra) * 100
        line = f"{split} {suite} n={len(ids)}: 완주율 {ra.mean()*100:.1f} → {rb.mean()*100:.1f} ({(rb-ra).mean()*100:+.1f}%p [{lo:+.1f}, {hi:+.1f}]) 나은/못한 {(rb>ra+1e-9).sum()}/{(rb<ra-1e-9).sum()}"
        if suite in ("합성", "실제"):
            for v, X in (("1.0.0", A), ("1.1.0", B)):
                oc = Counter(X[i]["outcome"] for i in ids)
                sp = np.mean([X[i]["metrics"]["avg_speed_kmh"] for i in ids])
                jk = [X[i]["metrics"]["p95_abs_jerk"] for i in ids]
                am = np.mean([X[i]["metrics"]["act_ms_mean"] for i in ids])
                line += (f"\n   {v}: 도착 {oc['arrived']} 충돌 {oc['crash_vehicle']+oc['crash_object']}(차 {oc['crash_vehicle']}) "
                         f"이탈 {oc['out_of_road']} 시간초과 {oc['timeout']} 기타 {dict((k,c) for k,c in oc.items() if k not in ('arrived','crash_vehicle','crash_object','out_of_road','timeout'))} "
                         f"| 평균속도 {sp:.1f} km/h | p95저크 평균 {np.mean(jk):.2f} 중앙 {np.median(jk):.2f} | act_ms {am:.1f}")
            for v, X in (("1.0.0", A), ("1.1.0", B)):
                ev = [e for i in ids for e in restarts(X[i])]
                dl = [e["delay"] for e in ev if e["delay"] is not None]; g = [e["grow5"] for e in ev if "grow5" in e]; r = [e["ratio5"] for e in ev if "ratio5" in e]
                line += (f"\n   재출발 {v}: 사건 {len(ev)} (5초 뒤까지 {len(g)}) 출발지연 중앙 {np.median(dl):.1f}s "
                         f"간격증가5s 중앙 {np.median(g):.1f}m 속도비5s 중앙 {np.median(r):.2f}")
        print(line)
