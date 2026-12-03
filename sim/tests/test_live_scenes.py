"""관제 장면 목록(scenes.json) 쓰기·읽기와 규칙 선정."""
import pytest

from avp.live.run import LiveScene
from avp.live.scenes import load_preset, write_preset


def test_preset_roundtrip(tmp_path):
    scenes = [LiveScene("dev-low-00007", "low", 7, "교통량 적음 · 도착 장면 중 소요 시간 중앙값")]
    write_preset(scenes, tmp_path / "s.json")
    assert load_preset(tmp_path / "s.json") == scenes


def test_missing_preset_explains_how_to_make_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="live scenes"):
        load_preset(tmp_path / "none.json")
