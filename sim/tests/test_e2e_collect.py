"""선생님 운전 수집(카메라). 창을 여므로 render 마커."""
import numpy as np
import pytest

pytestmark = pytest.mark.render


def _run(steps, noise, seed=0):
    from avp.drivers import DRIVERS
    from avp.e2e.collect import collect_episode
    from avp.sim.camera import CameraRig, camera_env_config
    from avp.sim.env import make_env

    env = make_env("dev", "mid", camera_env_config())
    try:
        env.reset(seed=1)
        teacher = DRIVERS["v2"]()
        teacher.reset(env)
        rig = CameraRig(env)
        return collect_episode(env, rig, teacher, every=2, steer_noise=noise, rng=np.random.default_rng(seed),
                               max_steps=steps)
    finally:
        env.close()


def test_collect_episode_small():
    rows = _run(59, 0.0)
    assert len(rows["k"]) == 30 and list(rows["k"][:3]) == [0, 2, 4]
    assert rows["img"].shape == (30, 64, 160, 3) and rows["wp"].shape == (30, 6, 2)
    assert rows["img"].std() > 10 and set(np.unique(rows["cmd"])) <= {0, 1, 2, 3}


def test_dart_noise_changes_path_not_labels():
    a, b = _run(59, 0.0), _run(59, 0.3)
    assert np.allclose(a["wp"][0], b["wp"][0], atol=1e-4)  # 잡음은 실행한 행동에만 — 첫 라벨은 같다
    assert np.abs(a["img"][-1].astype(int) - b["img"][-1].astype(int)).mean() > 1.0  # 간 길이 달라 화면이 다르다
