"""ONNX 내보내기·일치 검사·지연, E2E 운전자 meta (MetaDrive 불필요한 부분)."""
import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")  # 학습 의존성 그룹(train) — `uv sync --no-group train`이면 건너뜀

from avp.e2e.model import E2ENet


def _model_pt(tmp_path, train_data="abc123def456"):
    torch.manual_seed(0)
    d = tmp_path / "m"
    d.mkdir()
    torch.save({"state_dict": E2ENet().state_dict(), "arch": "E2ENet"}, d / "model.pt")
    (d / "train.json").write_text(json.dumps({"train_data": train_data, "params": 1}))
    return d / "model.pt"


def test_onnx_matches_torch_and_records_latency(tmp_path):
    import onnxruntime as ort

    from avp.e2e.export import export_onnx
    from avp.e2e.train import load_model

    out = tmp_path / "e2e-test.onnx"
    info = export_onnx(_model_pt(tmp_path), out, version="1.0.0-dev", latency_runs=50)
    meta = json.loads(out.with_suffix(".json").read_text())
    assert meta["version"] == "1.0.0-dev" and meta["train_data"] == "abc123def456" and len(meta["sha12"]) == 12
    assert meta["latency_ms"]["p50"] > 0 and meta["latency_ms"]["p95"] >= meta["latency_ms"]["p50"]
    assert info["max_abs_diff"] < 1e-4
    net = load_model(tmp_path / "m" / "model.pt")
    sess = ort.InferenceSession(str(out), providers=["CPUExecutionProvider"])
    rng = np.random.default_rng(1)
    for _ in range(8):
        img = rng.random((1, 3, 64, 160), dtype=np.float32)
        speed = rng.random((1, 1), dtype=np.float32) * 14
        cmd = rng.integers(0, 4, size=(1,)).astype(np.int64)
        got = sess.run(["wp"], {"img": img, "speed": speed, "cmd": cmd})[0]
        want = net(torch.from_numpy(img), torch.from_numpy(speed), torch.from_numpy(cmd)).detach().numpy()
        assert got.shape == (1, 6, 2) and np.abs(got - want).max() < 1e-4


def test_meta_optional_fields_roundtrip():
    from avp.frames import Episode, EpisodeMeta, episode_to_json

    base = dict(scene_id="dev-mid-00001", split="dev", density="mid", seed=1, driver="e2e", driver_version="1.0.0",
                dt=0.1, metadrive_version="0.4.3", code_commit="x")
    with_model = episode_to_json(Episode(EpisodeMeta(**base, model="e2e-1.0.0.onnx@aaaaaaaaaaaa", train_data="b" * 12),
                                         (), "arrived", {}))
    assert with_model["meta"]["model"] == "e2e-1.0.0.onnx@aaaaaaaaaaaa" and with_model["meta"]["train_data"] == "b" * 12
    without = episode_to_json(Episode(EpisodeMeta(**base), (), "arrived", {}))
    assert "model" not in without["meta"] and "train_data" not in without["meta"]


def test_refuses_model_without_meta(tmp_path):
    from avp.drivers.e2e import E2EDriver
    from avp.e2e.export import export_onnx

    out = tmp_path / "x.onnx"
    export_onnx(_model_pt(tmp_path), out, version="1.0.0-dev", latency_runs=5)
    out.with_suffix(".json").unlink()
    with pytest.raises(ValueError, match="기록"):
        E2EDriver(out)


def test_student_preprocess_matches_training(tmp_path):
    """운전자 전처리(uint8 HWC → float CHW /255)가 학습의 _batch와 같다."""
    from avp.drivers.e2e import OnnxStudent
    from avp.e2e.export import export_onnx
    from avp.e2e.train import _batch, load_model

    out = tmp_path / "s.onnx"
    export_onnx(_model_pt(tmp_path), out, version="1.0.0-dev", latency_runs=5)
    student = OnnxStudent(out)
    rng = np.random.default_rng(2)
    img = rng.integers(0, 255, size=(64, 160, 3), dtype=np.uint8)
    data = {"img": img[None], "speed": np.array([7.0], np.float32), "cmd": np.array([2], np.uint8),
            "wp": np.zeros((1, 6, 2), np.float32)}
    bi, bs, bc, _ = _batch(data, np.array([0]), "cpu", False, torch.Generator())
    want = load_model(tmp_path / "m" / "model.pt")(bi, bs, bc).detach().numpy()[0]
    assert np.abs(student(img, 7.0, 2) - want).max() < 1e-4


def test_onnx_has_no_local_paths_or_debug_metadata(tmp_path):  # 모델 파일을 저장소에 커밋하므로 계정 경로가 들어가면 안 됨
    from pathlib import Path

    import onnx

    from avp.e2e.export import export_onnx

    out = tmp_path / "m.onnx"
    export_onnx(_model_pt(tmp_path), out, version="1.0.0-dev", latency_runs=5)
    raw = out.read_bytes()
    assert str(Path.home()).encode() not in raw and b"/Users/" not in raw and b"stack_trace" not in raw
    m = onnx.load(str(out))
    assert all(len(n.metadata_props) == 0 for n in m.graph.node)
    assert len(m.graph.metadata_props) == 0


def test_driver_refuses_mismatched_model_record(tmp_path):  # 최종 검토 Minor 5: 다른 모델의 기록이 결과에 찍히지 않게
    from avp.drivers.e2e import E2EDriver
    from avp.e2e.export import export_onnx

    onnx = tmp_path / "e2e-t.onnx"
    export_onnx(_model_pt(tmp_path), onnx, version="1.0.0-dev", latency_runs=5)
    assert E2EDriver(onnx).model_id.startswith("e2e-t.onnx@")
    meta = json.loads(onnx.with_suffix(".json").read_text("utf-8"))
    onnx.with_suffix(".json").write_text(json.dumps({**meta, "sha12": "000000000000"}), "utf-8")
    with pytest.raises(ValueError, match="짝"):
        E2EDriver(onnx)
    onnx.with_suffix(".json").write_text(json.dumps({k: v for k, v in meta.items() if k != "sha12"}), "utf-8")
    with pytest.raises(ValueError, match="짝"):
        E2EDriver(onnx)


def test_export_refuses_a_model_without_its_train_json(tmp_path):  # 옮긴 model.pt가 말없이 판 1로 기록되던 것
    from avp.e2e.export import export_onnx

    pt = _model_pt(tmp_path)
    (pt.parent / "train.json").unlink()
    with pytest.raises(ValueError, match="train.json"):
        export_onnx(pt, tmp_path / "e.onnx", version="1.1.0-dev", latency_runs=5)
    assert not (tmp_path / "e.onnx").exists()


def test_export_cli_needs_a_version(tmp_path):
    from avp.__main__ import main

    with pytest.raises(SystemExit):
        main(["e2e", "export", str(tmp_path / "model.pt"), "--out", str(tmp_path / "e.onnx")])
