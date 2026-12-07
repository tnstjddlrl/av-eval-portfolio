"""DAgger: 학생이 운전하고(β로 선생님과 섞음) 선생님이 다시 라벨을 붙여 데이터를 모으고, 누적한 데이터로 다시 학습한다.

행동 복제만으로는 학생이 조금 벗어난 상태(선생님이 가 본 적 없는 상태)에서 어떻게 할지 배우지 못한다(분포 이동).
DAgger는 학생이 실제로 가는 상태를 모아 선생님 라벨을 붙인다. 라운드마다 개발용 검증 장면(학습에 안 쓴 시드)에서
폐루프로 재고, 완주율이 가장 높은 라운드를 확정한다 — 시험용은 보지 않는다.
"""
from __future__ import annotations

import json
import time
from collections.abc import Sequence
from pathlib import Path

from avp.e2e.collect import TEST_REFUSED
from avp.e2e.splits import REAL_TRAIN, REAL_VAL, TRAIN_SEEDS, VAL_SEEDS  # noqa: F401 — 다른 모듈이 여기서 가져다 씀
from avp.sim.env import SPLIT_SEEDS

BETAS = (0.5, 0.25, 0.0)  # 라운드 1~3: 선생님 행동을 섞는 비율
ROUND_SEEDS = (range(0, 40), range(40, 80), range(0, 40))  # 라운드마다 학습 시드 40개 × 교통량 3 = 120장면
DENSITIES = ("low", "mid", "high")


def episode_summary(eps: Sequence[dict]) -> dict:
    n = len(eps)
    if n == 0:
        return {"n": 0}
    out = {"n": n}
    for key, match in (("arrived", ("arrived",)), ("crash", ("crash_vehicle", "crash_object")),
                       ("out_of_road", ("out_of_road",)), ("timeout", ("timeout",))):
        out[key] = round(sum(e["outcome"] in match for e in eps) / n, 4)
    out["route_completion"] = round(sum(e["metrics"]["route_completion"] for e in eps) / n, 4)
    return out


def _teacher_summary(data_dir: Path, scene_ids: Sequence[str]) -> dict:
    from avp.frames import read_gz_json

    eps = [read_gz_json(p) for sid in scene_ids if (p := Path(data_dir) / "runs" / "v2" / f"{sid}.json.gz").exists()]
    return episode_summary(eps)


def validate(model: Path, out_dir: Path, *, seeds: Sequence[int] = VAL_SEEDS, densities: Sequence[str] = DENSITIES,
             real_dir: Path | None = None, real_slice: slice = REAL_VAL, data_dir: Path = Path("../data"),
             workers: int = 4) -> dict:
    """개발용 검증 장면(합성 시드 80~99 × 3, 실제 장면 뒤 26개)에서 폐루프로 잰다. 같은 장면의 선생님(v2) 결과와 함께."""
    seeds = list(seeds)
    if any(s not in SPLIT_SEEDS["dev"] for s in seeds):
        raise ValueError(TEST_REFUSED)
    if any(s in TRAIN_SEEDS for s in seeds):
        raise ValueError("학습에 쓴 시드는 검증에 쓰지 않습니다(검증은 80~99)")
    from avp.frames import read_gz_json
    from avp.runner import run_real_suite, run_suite

    out_dir = Path(out_dir)
    pg = [read_gz_json(p) for p in run_suite("e2e", "dev", list(densities), out_dir, workers=workers, model=model,
                                             seeds=seeds)]
    real = []
    if real_dir is not None:
        real = [read_gz_json(p) for p in run_real_suite("e2e", "dev", Path(real_dir), out_dir, workers=workers,
                                                        model=model, entry_slice=real_slice)]
    ids = [e["meta"]["scene_id"] for e in pg + real]
    return {"pg": episode_summary(pg), "real": episode_summary(real), "all": episode_summary(pg + real),
            "teacher": _teacher_summary(data_dir, ids)}


def pick_final(rounds: Sequence[dict]) -> dict:
    """검증 완주율 평균이 가장 높은 라운드, 같으면 충돌률이 낮은 쪽."""
    return max(rounds, key=lambda r: (r["val"]["all"]["route_completion"], -r["val"]["all"]["crash"]))


def run_dagger(start_model: Path, base_bundles: Sequence[Path], out: Path, *, rounds: int = 3, workers: int = 4,
               real_dir: Path | None = None, collect_fn=None, train_fn=None, export_fn=None, validate_fn=None,
               train_kw: dict | None = None, version: str) -> list[dict]:
    """version = 라운드 모델의 개발 버전 이름(예: 1.1.0-dev). 확정은 avp.e2e.finalize."""
    from avp.e2e.collect import collect
    from avp.e2e.export import export_onnx
    from avp.e2e.train import train

    collect_fn = collect_fn or collect
    train_fn = train_fn or train
    export_fn = export_fn or export_onnx
    validate_fn = validate_fn or validate
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "rounds.json"
    history: list[dict] = json.loads(log_path.read_text("utf-8")) if log_path.exists() else []
    history = [h for h in history if h.get("round", 0) == 0]  # 행동 복제(라운드 0) 기록은 남기고 DAgger는 새로
    bundles = [Path(b) for b in base_bundles]
    student = Path(start_model)
    for r in range(1, rounds + 1):
        t0 = time.perf_counter()
        beta = BETAS[min(r, len(BETAS)) - 1]
        data_dir = out / f"dagger-r{r}"
        collect_fn("dev", ROUND_SEEDS[(r - 1) % len(ROUND_SEEDS)], list(DENSITIES), data_dir, tag=f"dagger-r{r}",
                   beta=beta, student_model=student, workers=workers, seed=r)
        bundles.append(data_dir)
        info = train_fn(bundles, out / f"model-r{r}", seed=0, **(train_kw or {}))
        onnx = out / f"e2e-r{r}.onnx"
        meta = export_fn(out / f"model-r{r}" / "model.pt", onnx, version=version)
        val = validate_fn(onnx, out / f"val-r{r}", workers=workers, real_dir=real_dir)
        history.append({"round": r, "beta": beta, "model": onnx.name, "sha12": meta.get("sha12"),
                        "train_json": str(out / f"model-r{r}" / "train.json"),
                        "bundles": [b.name for b in bundles], "train_data": info.get("train_data"),
                        "samples": info.get("samples"), "train_val_ade": (info.get("val") or [{}])[-1].get("ade"),
                        "val": val, "seconds": round(time.perf_counter() - t0, 1)})
        log_path.write_text(json.dumps(history, ensure_ascii=False, indent=1), "utf-8")
        student = onnx
    return history
