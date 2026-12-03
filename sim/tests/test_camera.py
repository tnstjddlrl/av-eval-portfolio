"""빠른 앞 카메라(맥 우회 + 실시간 제한 끄기). 창을 여므로 render 마커 — 기본 실행·CI에서 빠진다."""
import time

import numpy as np
import pytest

pytestmark = pytest.mark.render


def _env():
    from avp.sim.camera import camera_env_config
    from avp.sim.env import make_env

    return make_env("dev", "mid", camera_env_config())


def _drive_and_capture(steps: int):
    from avp.drivers import DRIVERS
    from avp.sim.camera import CameraRig

    env = _env()
    try:
        env.reset(seed=1)
        drv = DRIVERS["v2"]()
        drv.reset(env)
        rig = CameraRig(env)
        for _ in range(steps):
            action, _ = drv.act(env)
            env.step(action)
        return rig.capture(), rig.full_frame()
    finally:
        env.close()


def test_capture_shape_and_not_blank():
    from avp.sim.camera import IMG_SHAPE

    img, full = _drive_and_capture(10)
    assert img.shape == IMG_SHAPE and img.dtype == np.uint8
    assert full.shape == (96, 160, 3)
    assert img.std() > 10 and 20 < img.mean() < 235


def test_capture_is_deterministic():  # Review Focus 1
    a, _ = _drive_and_capture(30)
    b, _ = _drive_and_capture(30)
    assert np.abs(a.astype(int) - b.astype(int)).mean() < 1.0


def test_step_with_camera_is_fast():
    from avp.drivers import DRIVERS
    from avp.sim.camera import CameraRig

    env = _env()
    try:
        env.reset(seed=1)
        drv = DRIVERS["v2"]()
        drv.reset(env)
        rig = CameraRig(env)
        t0 = time.perf_counter()
        for _ in range(100):
            action, _ = drv.act(env)
            env.step(action)
            rig.capture()
        per_step = (time.perf_counter() - t0) / 100 * 1000
    finally:
        env.close()
    print(f"카메라 포함 한 스텝 {per_step:.1f}ms")
    assert per_step < 80


def test_env_recreate_cost():
    from avp.sim.camera import CameraRig

    times = []
    for _ in range(3):
        t0 = time.perf_counter()
        env = _env()
        env.reset(seed=1)
        CameraRig(env).capture()
        env.close()
        times.append(time.perf_counter() - t0)
    print("env 생성·닫기(카메라 포함) 초:", [round(t, 2) for t in times])
    # 측정(M3): 첫 생성 약 11초, 이후 약 8초 — 장면마다 새 env(결정론)라 장면당 고정 비용으로 감수한다(진행 기록 Ruling)
    assert max(times[1:]) < 15.0
    assert times[2] < times[1] * 1.5 + 0.5  # 반복해도 늘지 않음(누수 없음)
