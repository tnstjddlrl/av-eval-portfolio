"""E2E 버전 확정: 개발용 검증으로 고른 라운드의 ONNX와 기록을 models/로 — 손으로 넣는 칸 없이 (4단계 최종 검토 Minor 12)."""
import hashlib
import json

import pytest

from avp.e2e.finalize import finalize


def _dagger_dir(tmp_path, rc=(0.48, 0.52, 0.50)):
    d = tmp_path / "dagger"
    d.mkdir()
    rounds = []
    for r, c in enumerate(rc):
        onnx = d / f"e2e-r{r}.onnx"
        onnx.write_bytes(f"model {r}".encode())
        sha = hashlib.sha256(onnx.read_bytes()).hexdigest()[:12]
        onnx.with_suffix(".json").write_text(json.dumps({"name": "e2e", "version": "1.1.0-dev", "sha12": sha,
                                                         "train_data": f"td{r}", "rules": 2,
                                                         "latency_ms": {"p50": 0.9}}))
        tj = tmp_path / f"model-r{r}" / "train.json"
        tj.parent.mkdir()
        tj.write_text(json.dumps({"train_data": f"td{r}", "rules": 2}))
        rounds.append({"round": r, "beta": [1.0, 0.5, 0.25][r], "model": onnx.name, "sha12": sha, "train_json": str(tj),
                       "val": {"all": {"n": 86, "route_completion": c, "crash": 0.3}}})
    (d / "rounds.json").write_text(json.dumps(rounds))
    return d


def test_finalize_copies_the_picked_round_and_records_selection(tmp_path):
    d = _dagger_dir(tmp_path)
    models = tmp_path / "models"
    act = {"mean": 9.0, "p95_max": 20.0, "episodes": 3, "note": "가짜"}
    meta = finalize(d, "1.1.0", models, act_fn=lambda onnx: act)
    assert meta["version"] == "1.1.0" and meta["selected"]["round"] == 1 and meta["act_ms"] == act
    assert meta["selected"]["val"]["all"]["route_completion"] == 0.52 and "완주율" in meta["selected"]["rule"]
    assert (models / "e2e-1.1.0.onnx").read_bytes() == b"model 1"
    assert json.loads((models / "e2e-1.1.0.json").read_text())["sha12"] == meta["sha12"] == meta["selected"]["dev_model_sha12"]
    assert json.loads((models / "e2e-1.1.0-train.json").read_text())["train_data"] == "td1"
    assert len(json.loads((models / "e2e-1.1.0-rounds.json").read_text())) == 3
    with pytest.raises(ValueError, match="이미"):  # 확정은 버전당 한 번
        finalize(d, "1.1.0", models, act_fn=lambda onnx: act)


def test_finalize_refuses_a_round_whose_file_changed(tmp_path):
    d = _dagger_dir(tmp_path)
    (d / "e2e-r1.onnx").write_bytes(b"retrained")  # 기록 뒤 다시 만든 파일
    with pytest.raises(ValueError, match="sha"):
        finalize(d, "1.1.0", tmp_path / "models", act_fn=lambda onnx: {})
