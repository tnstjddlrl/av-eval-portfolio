"""DAgger 라운드 일정·기록·확정 규칙, 검증의 시험용 거부 (수집·학습·검증은 가짜로 — MetaDrive 불필요)."""
import hashlib
import json
from pathlib import Path

import pytest

from avp.e2e.dagger import BETAS, ROUND_SEEDS, episode_summary, pick_final, run_dagger


def _fakes(calls):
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

    return {"collect_fn": collect, "train_fn": train, "export_fn": export, "validate_fn": validate}


def _start_model(path, body=b"bc model"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    sha = hashlib.sha256(body).hexdigest()[:12]
    path.with_suffix(".json").write_text(json.dumps({"name": "e2e", "version": "1.1.0-dev", "sha12": sha, "rules": 2}))
    return sha


def test_beta_schedule_and_round_record(tmp_path):
    calls = {"collect": [], "train": [], "export": [], "validate": []}
    _start_model(tmp_path / "e2e-r0.onnx")
    rounds = run_dagger(tmp_path / "e2e-r0.onnx", [tmp_path / "bc", tmp_path / "dart"], tmp_path, rounds=3,
                        version="1.1.0-dev", **_fakes(calls))
    assert [c[4] for c in calls["collect"]] == list(BETAS)
    assert [c[5].name for c in calls["collect"]] == ["e2e-r0.onnx", "e2e-r1.onnx", "e2e-r2.onnx"]
    assert all(c[0] == "dev" and c[2] == ["low", "mid", "high"] for c in calls["collect"])
    assert [c[1] for c in calls["collect"]] == [list(s) for s in ROUND_SEEDS]
    assert calls["train"] == [["bc", "dart", "dagger-r1"], ["bc", "dart", "dagger-r1", "dagger-r2"],
                              ["bc", "dart", "dagger-r1", "dagger-r2", "dagger-r3"]]
    assert all(v == "1.1.0-dev" for *_, v in calls["export"])
    assert [Path(r["train_json"]).parent.name for r in rounds[1:]] == ["model-r1", "model-r2", "model-r3"]
    saved = json.loads((tmp_path / "rounds.json").read_text())
    assert [r["round"] for r in saved] == [0, 1, 2, 3] and saved[1]["beta"] == 0.5
    assert {"samples", "val", "model", "seconds"} <= set(saved[1])
    assert all(r["rounds_planned"] == 3 for r in saved)
    assert rounds == saved


def test_run_dagger_records_the_start_model_as_round_0(tmp_path):  # 최종 검토 Important 2: README 순서에서 라운드 0이 빠졌다
    calls = {"collect": [], "train": [], "export": [], "validate": []}
    sha = _start_model(tmp_path / "bc-model" / "start.onnx")
    tj = tmp_path / "bc-model" / "train.json"
    tj.write_text(json.dumps({"bundles": ["../data/e2e/bc", "../data/e2e/dart"], "train_data": "t" * 12,
                              "samples": {"train": 8, "val": 1}, "val": [{"ade": 0.9}]}))
    out = tmp_path / "dagger"
    rounds = run_dagger(tmp_path / "bc-model" / "start.onnx", [tmp_path / "bc"], out, rounds=1, version="1.1.0-dev",
                        start_train_json=tj, **_fakes(calls))
    assert calls["validate"] == ["e2e-r0.onnx", "e2e-r1.onnx"]
    assert (out / "e2e-r0.onnx").read_bytes() == b"bc model" and (out / "e2e-r0.json").exists()
    r0 = rounds[0]
    assert (r0["round"], r0["beta"], r0["model"], r0["sha12"]) == (0, 1.0, "e2e-r0.onnx", sha)
    assert r0["train_json"] == str(tj) and r0["train_data"] == "t" * 12 and r0["samples"] == {"train": 8, "val": 1}
    assert r0["bundles"] == ["bc", "dart"] and r0["val"]["all"]["n"] == 86


def test_run_dagger_keeps_a_matching_round_0_and_redoes_a_stale_one(tmp_path):
    calls = {"collect": [], "train": [], "export": [], "validate": []}
    sha = _start_model(tmp_path / "e2e-r0.onnx")
    kept = {"round": 0, "beta": 1.0, "model": "e2e-r0.onnx", "sha12": sha, "val": {"all": {"route_completion": 0.42}}}
    (tmp_path / "rounds.json").write_text(json.dumps([kept]))
    rounds = run_dagger(tmp_path / "e2e-r0.onnx", [tmp_path / "bc"], tmp_path, rounds=1, version="1.1.0-dev",
                        **_fakes(calls))
    assert calls["validate"] == ["e2e-r1.onnx"] and rounds[0]["val"] == kept["val"]  # 같은 모델이면 다시 재지 않는다

    calls = {"collect": [], "train": [], "export": [], "validate": []}
    (tmp_path / "rounds.json").write_text(json.dumps([{**kept, "sha12": "old" * 4}]))  # 다른 시작 모델의 기록
    rounds = run_dagger(tmp_path / "e2e-r0.onnx", [tmp_path / "bc"], tmp_path, rounds=1, version="1.1.0-dev",
                        **_fakes(calls))
    assert calls["validate"] == ["e2e-r0.onnx", "e2e-r1.onnx"] and rounds[0]["sha12"] == sha


def test_run_dagger_refuses_to_replace_another_round_0_model(tmp_path):
    _start_model(tmp_path / "dagger" / "e2e-r0.onnx", b"other model")
    _start_model(tmp_path / "bc-model" / "start.onnx")
    with pytest.raises(ValueError, match="라운드 0"):
        run_dagger(tmp_path / "bc-model" / "start.onnx", [tmp_path / "bc"], tmp_path / "dagger", rounds=1,
                   version="1.1.0-dev", **_fakes({"collect": [], "train": [], "export": [], "validate": []}))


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


def test_teacher_summary_uses_the_teacher_version_even_after_v2_moves_on(tmp_path):
    # v2가 1.1.0으로 바뀌어도 e2e 선생님은 1.0.0 — 검증의 '선생님 결과'는 보관 폴더의 1.0.0을 읽어야 한다(결정 기록 0016)
    from avp.e2e.dagger import _teacher_summary
    from avp.frames import write_gz_json

    def ep(root, sid, version, outcome):
        root.mkdir(parents=True, exist_ok=True)
        write_gz_json({"meta": {"scene_id": sid, "driver_version": version}, "outcome": outcome,
                       "metrics": {"route_completion": 1.0 if outcome == "arrived" else 0.5}}, root / f"{sid}.json.gz")

    ep(tmp_path / "runs" / "v2", "dev-low-00080", "1.1.0", "arrived")
    ep(tmp_path / "archive" / "v2-1.0.0" / "runs" / "v2", "dev-low-00080", "1.0.0", "crash_vehicle")
    ep(tmp_path / "runs" / "v2", "dev-low-00081", "1.1.0", "arrived")  # 1.0.0 결과가 없으면 세지 않는다
    s = _teacher_summary(tmp_path, ["dev-low-00080", "dev-low-00081"])
    assert s["n"] == 1 and s["crash"] == 1.0 and s["version"] == "1.0.0"
