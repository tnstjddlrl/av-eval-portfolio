"""카메라 env의 메모리: 지형 의미 지도 해상도를 11픽셀/m로 (작업 8에서 찾은 작업자당 약 4.6GB → 2.9GB)."""
import pytest


def test_camera_config_lowers_semantic_map_resolution():
    from metadrive.constants import TerrainProperty

    from avp.sim.camera import SEMANTIC_PPM, camera_env_config

    camera_env_config()
    assert SEMANTIC_PPM == 11
    assert TerrainProperty.get_semantic_map_pixel_per_meter() == SEMANTIC_PPM
    assert int(SEMANTIC_PPM / 11) >= 1  # MetaDrive 차선 굵기 = int(ppm/11) 픽셀 — 0이면 차선이 사라진다


@pytest.mark.render
def test_camera_env_semantic_texture_is_small():
    from avp.sim.camera import SEMANTIC_PPM, camera_env_config
    from avp.sim.env import make_env

    env = make_env("dev", "mid", camera_env_config())
    try:
        env.reset(seed=0)
        tex = env.engine.terrain.semantic_tex
        assert tex.getXSize() == tex.getYSize() == 1024 * SEMANTIC_PPM
    finally:
        env.close()
