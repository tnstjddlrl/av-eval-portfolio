"""버전 확정 관문: 새 판의 개발용 결과가 이전 판보다 나쁘지 않은지 (결정 기록 0016).

기준은 결과를 보기 전에 정했다: 합성·실제 장면 묶음마다 ① 같은 장면이 모두 있고 ② 경로 완주율 평균이
이전 판보다 1%p 넘게 낮지 않고 ③ 충돌(차·물체) 수가 늘지 않으면 통과. 통과하면 그 판을 확정해 시험용을 한 번 돌린다.

    python -m avp.gate <이전 판 runs 폴더> <새 판 runs 폴더>   # 통과 0, 미달 3
"""
from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

from avp.frames import read_gz_json

CRASH = ("crash_vehicle", "crash_object")


def load_runs(runs_dir: Path, split: str = "dev") -> dict[str, dict]:
    """장면 id → {묶음(합성/실제), 충돌 여부, 완주율, 운전자 버전}. 다른 분할(시험용)은 읽지 않는다."""
    out = {}
    for p in sorted(Path(runs_dir).glob(f"{split}-*.json.gz")):
        ep = read_gz_json(p)
        m = ep["meta"]
        out[m["scene_id"]] = {"suite": "실제" if m["density"] == "real" else "합성", "crash": ep["outcome"] in CRASH,
                              "rc": float(ep["metrics"]["route_completion"]), "version": m["driver_version"]}
    return out


def compare(old: dict[str, dict], new: dict[str, dict], rc_tol: float = 0.01) -> tuple[bool, list[str]]:
    lines, ok = [], True
    missing = sorted(set(old) - set(new))
    if missing:
        ok = False
        lines.append(f"미달: 새 판에 없는 장면 {len(missing)}개 — {', '.join(missing[:5])}{' …' if len(missing) > 5 else ''}")
    for suite in sorted({r["suite"] for r in old.values()}):
        ids = [s for s, r in old.items() if r["suite"] == suite and s in new]
        if not ids:
            continue
        rc_o = sum(old[s]["rc"] for s in ids) / len(ids)
        rc_n = sum(new[s]["rc"] for s in ids) / len(ids)
        cr_o = sum(old[s]["crash"] for s in ids)
        cr_n = sum(new[s]["crash"] for s in ids)
        why = [w for w, bad in (("완주율", rc_n < rc_o - rc_tol - 1e-12), ("충돌", cr_n > cr_o)) if bad]
        ok = ok and not why
        lines.append(f"{suite}: 장면 {len(ids)}, 완주율 {rc_o * 100:.1f}% → {rc_n * 100:.1f}%, 충돌 {cr_o} → {cr_n} — "
                     + (f"미달({'·'.join(why)})" if why else "통과"))
    return ok, lines


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        print(__doc__)
        return 2
    old, new = load_runs(Path(args[0])), load_runs(Path(args[1]))
    vo = sorted({r["version"] for r in old.values()})
    vn = sorted({r["version"] for r in new.values()})
    print(f"개발용 비교: 이전 {'/'.join(vo)} {len(old)}장면 → 새 {'/'.join(vn)} {len(new)}장면")
    ok, lines = compare(old, new)
    for x in lines:
        print("  " + x)
    print("관문 " + ("통과" if ok else "미달"))
    return 0 if ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
