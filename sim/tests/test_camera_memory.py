"""카메라 env의 메모리: 지형 의미 지도 해상도를 11픽셀/m로 (작업 8에서 찾은 작업자당 약 4.6GB → 2.9GB)."""
import pytest


def test_camera_config_lowers_semantic_map_resolution(monkeypatch):
    """기본 시험이 pytest 프로세스 전체에 전역 패치를 남기지 않게 되돌린다(최종 검토 Minor 6)."""
    from metadrive.constants import TerrainProperty

    import avp.sim.mac_render as mac_render
    from avp.sim.camera import SEMANTIC_PPM, camera_env_config

    original = TerrainProperty.__dict__["get_semantic_map_pixel_per_meter"]
    with monkeypatch.context() as m:
        m.setattr(mac_render, "apply_mac_render_patch", lambda: None)  # 맥 렌더 우회는 화면을 여는 시험에서만
        m.setattr(TerrainProperty, "get_semantic_map_pixel_per_meter", original)  # 끝나면 원래대로
        camera_env_config()
        assert SEMANTIC_PPM == 11
        assert TerrainProperty.get_semantic_map_pixel_per_meter() == SEMANTIC_PPM
        assert int(SEMANTIC_PPM / 11) >= 1  # MetaDrive 차선 굵기 = int(ppm/11) 픽셀 — 0이면 차선이 사라진다
    assert TerrainProperty.__dict__["get_semantic_map_pixel_per_meter"] is original
    assert TerrainProperty.get_semantic_map_pixel_per_meter() != SEMANTIC_PPM


def test_missing_assets_message(monkeypatch, capsys):  # 4단계 작업 9: 자산이 없으면 셰이더 FileNotFoundError만 남던 것
    from metadrive.engine.asset_loader import AssetLoader

    from avp.__main__ import main
    from avp.sim.camera import AssetsMissing, camera_env_config

    monkeypatch.setattr(AssetLoader, "should_update_asset", classmethod(lambda cls: True))
    with pytest.raises(AssetsMissing, match="metadrive.pull_asset"):
        camera_env_config()
    assert main(["e2e", "collect", "--seeds", "0", "--density", "low", "--out", "/nonexistent"]) == 1
    assert "metadrive.pull_asset" in capsys.readouterr().err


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
