"""E2E 버전 확정: DAgger 기록(rounds.json)에서 확정 규칙(pick_final)으로 고른 라운드의 ONNX를 models/로 옮기고,
기록(json)의 selected·act_ms까지 코드가 채운다 — 1.0.0 때 손으로 넣던 칸을 없앤다(4단계 최종 검토 Minor 12).

확정은 버전당 한 번이다. 같은 이름의 모델이 이미 있으면 거부한다(덮어쓰면 원장·결과의 모델 id가 가리키는 파일이 바뀜).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections.abc import Callable
from pathlib import Path

from avp.e2e.dagger import pick_final

PICK_RULE = "개발용 검증 장면(합성 80~99×3, 실제 뒤 26) 완주율 최고, 같으면 충돌률 낮은 쪽"
ACT_SEEDS = (0, 1, 2)  # 계산 시간 측정 장면(dev-mid) — 작업자 1개, 다른 계산과 겹치지 않게
ACT_DENSITY = "mid"


def measure_act_ms(onnx: Path, seeds=ACT_SEEDS, density: str = ACT_DENSITY) -> dict:
    """작업자 1개로 개발용 장면 몇 개를 돌려 act 시간(캡처·전처리·신호·추론·추종)을 잰다."""
    from avp.runner import make_driver, run_episode
    from avp.sim.env import make_env

    drv = make_driver("e2e", model=onnx)
    means, p95s = [], []
    for s in seeds:
        env = make_env("dev", density, drv.env_config())
        try:
            ep, _ = run_episode(drv, env, "dev", density, s)
        finally:
            env.close()
        means.append(ep.metrics["act_ms_mean"])
        p95s.append(ep.metrics["act_ms_p95"])
    return {"mean": round(sum(means) / len(means), 1), "p95_max": round(max(p95s), 1), "episodes": len(seeds),
            "note": f"작업자 1개, dev-{density} 시드 {seeds[0]}~{seeds[-1]}, 캡처·전처리·신호·추론·추종 포함"}


def _check_rounds_complete(rounds: list[dict]) -> None:
    """확정 규칙은 '라운드 0~N 중 최고'다. 기록이 빠지면 고르는 범위가 말없이 줄어드므로 거부한다(4단계 b 최종 검토 Important 2)."""
    nums = sorted(r["round"] for r in rounds)
    if not nums or nums[0] != 0:
        raise ValueError("라운드 0(행동 복제) 기록이 없습니다 — avp e2e dagger가 시작 모델을 라운드 0으로 검증·기록합니다")
    if nums != list(range(nums[-1] + 1)):
        raise ValueError(f"라운드 번호가 비었습니다: {nums}")
    planned = {r["rounds_planned"] for r in rounds if r.get("rounds_planned") is not None}
    if planned and nums[-1] != max(planned):
        raise ValueError(f"DAgger가 끝나지 않았습니다: 라운드 {nums[-1]}까지 기록, 계획 {max(planned)}라운드")


def finalize(dagger_dir: Path, version: str, models_dir: Path, *,
             act_fn: Callable[[Path], dict] = measure_act_ms) -> dict:
    dagger_dir, models_dir = Path(dagger_dir), Path(models_dir)
    dst = models_dir / f"e2e-{version}.onnx"
    # 기록(json)이 확정의 표시다 — 맨 마지막에 원자적으로 쓴다. 기록 없는 ONNX(끊긴 확정의 잔여)는 운전자가 쓰지 않으므로 덮어쓴다.
    if dst.with_suffix(".json").exists():
        raise ValueError(f"이미 확정된 버전입니다: {dst.name} — 확정은 버전당 한 번")
    rounds = json.loads((dagger_dir / "rounds.json").read_text("utf-8"))
    _check_rounds_complete(rounds)
    best = pick_final(rounds)
    src = dagger_dir / best["model"]
    src_meta = json.loads(src.with_suffix(".json").read_text("utf-8"))
    sha = hashlib.sha256(src.read_bytes()).hexdigest()[:12]
    if sha != best.get("sha12") or sha != src_meta.get("sha12"):
        raise ValueError(f"라운드 {best['round']}의 모델 파일 sha({sha})가 기록({best.get('sha12')})과 다릅니다 — "
                         "기록 뒤 다시 만든 파일은 확정하지 않습니다")
    train_json = Path(best["train_json"]) if best.get("train_json") else None
    if train_json is not None and not train_json.exists():  # 상대 경로 — DAgger를 돌린 폴더(sim) 기준
        raise ValueError(f"라운드 {best['round']}의 학습 기록이 없습니다: {train_json} — DAgger를 돌린 폴더(sim)에서 확정하세요")
    # 계산 시간은 옮기기 전에 라운드 모델(기록이 짝으로 있음)로 잰다 — 같은 파일이고, 측정이 실패해도 models/에 반쯤
    # 확정된 파일이 남지 않는다(남으면 다시 돌릴 때 '이미 확정'에 막힘)
    act = act_fn(src)
    meta = {**src_meta, "version": version, "from": f"model-r{best['round']}",
            "selected": {"round": best["round"], "beta": best.get("beta"), "rule": PICK_RULE, "val": best["val"],
                         "dev_model_sha12": sha}, "act_ms": act}
    models_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    shutil.copyfile(dagger_dir / "rounds.json", models_dir / f"e2e-{version}-rounds.json")
    if train_json is not None:
        shutil.copyfile(train_json, models_dir / f"e2e-{version}-train.json")
    tmp = dst.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", "utf-8")
    try:
        os.replace(tmp, dst.with_suffix(".json"))
    finally:
        tmp.unlink(missing_ok=True)
    return meta
