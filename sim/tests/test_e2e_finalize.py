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

    def act_fn(onnx):  # 진짜 측정은 E2EDriver를 만든다 → 옆에 sha가 맞는 기록(json)이 있어야 한다(연기 시험에서 찾음)
        rec = json.loads(onnx.with_suffix(".json").read_text())
        assert rec["sha12"] == hashlib.sha256(onnx.read_bytes()).hexdigest()[:12]
        return act

    meta = finalize(d, "1.1.0", models, act_fn=act_fn)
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


def test_finalize_leaves_nothing_when_measurement_fails(tmp_path):  # 실패 뒤 다시 돌릴 때 '이미 확정'에 막히지 않게
    d = _dagger_dir(tmp_path)

    def boom(onnx):
        raise RuntimeError("측정 실패")

    with pytest.raises(RuntimeError):
        finalize(d, "1.1.0", tmp_path / "models", act_fn=boom)
    assert not list((tmp_path / "models").glob("e2e-1.1.0*")) if (tmp_path / "models").exists() else True


def _drop_rounds(d, keep):
    rounds = [r for r in json.loads((d / "rounds.json").read_text()) if r["round"] in keep]
    (d / "rounds.json").write_text(json.dumps(rounds))


def test_finalize_refuses_without_round_0(tmp_path):  # 최종 검토 Important 2: README 순서면 라운드 0 기록이 빠졌다
    d = _dagger_dir(tmp_path, rc=(0.48, 0.52, 0.50))
    _drop_rounds(d, {1, 2})
    with pytest.raises(ValueError, match="라운드 0"):
        finalize(d, "1.1.0", tmp_path / "models", act_fn=lambda onnx: {})


def test_finalize_refuses_a_gap_in_round_numbers(tmp_path):
    d = _dagger_dir(tmp_path, rc=(0.48, 0.52, 0.50))
    _drop_rounds(d, {0, 2})
    with pytest.raises(ValueError, match="비었"):
        finalize(d, "1.1.0", tmp_path / "models", act_fn=lambda onnx: {})


def test_finalize_refuses_an_unfinished_dagger(tmp_path):  # 중간에 끊긴 DAgger(3라운드 계획 중 2까지)
    d = _dagger_dir(tmp_path, rc=(0.48, 0.52, 0.50))
    rounds = json.loads((d / "rounds.json").read_text())
    (d / "rounds.json").write_text(json.dumps([{**r, "rounds_planned": 3} for r in rounds]))
    with pytest.raises(ValueError, match="끝나지"):
        finalize(d, "1.1.0", tmp_path / "models", act_fn=lambda onnx: {})
    assert not (tmp_path / "models").exists()


def test_finalize_refuses_a_recorded_train_json_it_cannot_find(tmp_path):  # 다른 폴더에서 확정하면 말없이 건너뛰던 것
    d = _dagger_dir(tmp_path)
    (tmp_path / "model-r1" / "train.json").unlink()
    called = []
    with pytest.raises(ValueError, match="학습 기록"):
        finalize(d, "1.1.0", tmp_path / "models", act_fn=lambda onnx: called.append(onnx) or {})
    assert called == [] and not (tmp_path / "models").exists()


def test_finalize_redoes_a_half_finished_finalize(tmp_path, monkeypatch):  # 기록(json)이 확정의 표시 — 끊긴 뒤 다시 돌릴 수 있게
    import avp.e2e.finalize as fin

    d = _dagger_dir(tmp_path)
    models = tmp_path / "models"
    real_replace = fin.os.replace

    def boom(src, dst):
        if str(dst).endswith("e2e-1.1.0.json"):
            raise OSError("끊김")
        return real_replace(src, dst)

    monkeypatch.setattr(fin.os, "replace", boom)
    with pytest.raises(OSError):
        finalize(d, "1.1.0", models, act_fn=lambda onnx: {"mean": 1.0})
    assert not (models / "e2e-1.1.0.json").exists()
    monkeypatch.setattr(fin.os, "replace", real_replace)
    meta = finalize(d, "1.1.0", models, act_fn=lambda onnx: {"mean": 1.0})
    assert (models / "e2e-1.1.0.onnx").read_bytes() == b"model 1" and meta["selected"]["round"] == 1
    assert not list(models.glob("*.tmp"))
