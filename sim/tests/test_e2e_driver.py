"""E2E 운전자가 실제로 장면을 운전하고 카메라 영상을 남기는지 (render)."""
import json
import shutil
import subprocess

import numpy as np
import pytest

torch = pytest.importorskip("torch")  # 학습 의존성 그룹(train) — `uv sync --no-group train`이면 건너뜀

pytestmark = pytest.mark.render


def test_e2e_driver_drives_a_scene_and_writes_video(tmp_path):
    from avp.e2e.export import export_onnx
    from avp.e2e.model import E2ENet
    from avp.runner import make_driver, run_episode, write_camera_video
    from avp.sim.env import make_env

    torch.manual_seed(0)
    (tmp_path / "m").mkdir()
    torch.save({"state_dict": E2ENet().state_dict(), "arch": "E2ENet"}, tmp_path / "m" / "model.pt")
    (tmp_path / "m" / "train.json").write_text(json.dumps({"train_data": "c" * 12}))
    onnx = tmp_path / "e2e-t.onnx"
    export_onnx(tmp_path / "m" / "model.pt", onnx, version="1.0.0-dev", latency_runs=5)
    drv = make_driver("e2e", model=onnx)
    env = make_env("dev", "mid", drv.env_config())
    try:
        ep, _ = run_episode(drv, env, "dev", "mid", 1, horizon=79)
    finally:
        env.close()
    assert ep.meta.driver == "e2e" and ep.meta.model.startswith("e2e-t.onnx@") and ep.meta.train_data == "c" * 12
    assert all(f.plan is not None and len(f.plan) == 6 for f in ep.frames[:-1])
    assert ep.metrics["act_ms_mean"] > 0
    assert len(drv.frames) in (len(ep.frames), len(ep.frames) - 1)  # 끝 프레임은 act 없이 기록
    assert all(np.isfinite(f.ego.steer) for f in ep.frames)
    video = tmp_path / "v.mp4"
    write_camera_video(drv.frames, video)
    if shutil.which("ffprobe"):
        n = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                            "stream=nb_read_frames", "-of", "csv=p=0", str(video)], capture_output=True, text=True)
        assert int(n.stdout.strip()) == len(drv.frames)
