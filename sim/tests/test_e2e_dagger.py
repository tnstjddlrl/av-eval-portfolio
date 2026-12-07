"""DAgger 라운드 일정·기록·확정 규칙, 검증의 시험용 거부 (수집·학습·검증은 가짜로 — MetaDrive 불필요)."""
import json
from pathlib import Path

import pytest

from avp.e2e.dagger import BETAS, ROUND_SEEDS, episode_summary, pick_final, run_dagger


def test_beta_schedule_and_round_record(tmp_path):
    calls = {"collect": [], "train": [], "export": [], "validate": []}

    def collect(split, seeds, densities, out_dir, **kw):
        calls["collect"].append((split, list(seeds), list(densities), Path(out_dir).name, kw["beta"], kw["student_model"]))
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        return []

    def train(bundles, out, **kw):
        calls["train"].append([Path(b).name for b in bundles])
        Path(out).mkdir(parents=True, exist_ok=True)
        return {"val": [{"ade": 1.0}], "samples": {"train": 10, "val": 2}, "train_data": "x" * 12}

    def export(model_pt, out, **kw):
        calls["export"].append((Path(model_pt).parent.name, Path(out).name, kw["version"]))
        return {"sha12": "y" * 12, "latency_ms": {"p50": 1.0}}

    def validate(model, out, **kw):
        calls["validate"].append(Path(model).name)
        r = len(calls["validate"])
        return {"all": {"n": 86, "route_completion": 0.5 + 0.1 * (r % 2), "crash": 0.2, "arrived": 0.4}}

    rounds = run_dagger(tmp_path / "e2e-r0.onnx", [tmp_path / "bc", tmp_path / "dart"], tmp_path, rounds=3,
                        collect_fn=collect, train_fn=train, export_fn=export, validate_fn=validate, version="1.1.0-dev")
    assert [c[4] for c in calls["collect"]] == list(BETAS)
    assert [c[5].name for c in calls["collect"]] == ["e2e-r0.onnx", "e2e-r1.onnx", "e2e-r2.onnx"]
    assert all(c[0] == "dev" and c[2] == ["low", "mid", "high"] for c in calls["collect"])
    assert [c[1] for c in calls["collect"]] == [list(s) for s in ROUND_SEEDS]
    assert calls["train"] == [["bc", "dart", "dagger-r1"], ["bc", "dart", "dagger-r1", "dagger-r2"],
                              ["bc", "dart", "dagger-r1", "dagger-r2", "dagger-r3"]]
    assert all(v == "1.1.0-dev" for *_, v in calls["export"])
    assert [Path(r["train_json"]).parent.name for r in rounds] == ["model-r1", "model-r2", "model-r3"]
    saved = json.loads((tmp_path / "rounds.json").read_text())
    assert [r["round"] for r in saved] == [1, 2, 3] and saved[0]["beta"] == 0.5
    assert {"samples", "val", "model", "seconds"} <= set(saved[0])
    assert rounds == saved


def test_round_seeds_are_training_dev_seeds_only():
    assert all(0 <= s < 80 for seeds in ROUND_SEEDS for s in seeds)
    assert all(len(s) == 40 for s in ROUND_SEEDS)


def test_pick_final_by_val_completion():
    rounds = [
        {"round": 0, "model": "a", "val": {"all": {"route_completion": 0.61, "crash": 0.30}}},
        {"round": 1, "model": "b", "val": {"all": {"route_completion": 0.70, "crash": 0.25}}},
        {"round": 2, "model": "c", "val": {"all": {"route_completion": 0.70, "crash": 0.20}}},
        {"round": 3, "model": "d", "val": {"all": {"route_completion": 0.66, "crash": 0.10}}},
    ]
    assert pick_final(rounds)["model"] == "c"


def test_episode_summary():
    eps = [{"outcome": "arrived", "metrics": {"route_completion": 1.0}},
           {"outcome": "crash_vehicle", "metrics": {"route_completion": 0.5}},
           {"outcome": "timeout", "metrics": {"route_completion": 0.2}},
           {"outcome": "out_of_road", "metrics": {"route_completion": 0.3}}]
    s = episode_summary(eps)
    assert s == {"n": 4, "arrived": 0.25, "crash": 0.25, "out_of_road": 0.25, "timeout": 0.25,
                 "route_completion": 0.5}


def test_validate_refuses_test(tmp_path):  # Review Focus 2
    from avp.e2e.dagger import validate

    with pytest.raises(ValueError, match="시험용"):
        validate(tmp_path / "m.onnx", tmp_path, seeds=[10000])
    with pytest.raises(ValueError, match="검증"):
        validate(tmp_path / "m.onnx", tmp_path, seeds=[5])  # 학습 시드는 검증에 쓰지 않는다
