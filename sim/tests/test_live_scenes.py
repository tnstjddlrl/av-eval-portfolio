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


def _row(sid, outcome, duration, driver="v2", split="dev"):
    density, seed = sid.split("-")[1], int(sid.split("-")[2])
    return {"scene_id": sid, "driver": driver, "split": split, "density": density, "seed": seed,
            "outcome": outcome, "duration_s": duration}


def test_select_live_scenes_rule():
    from avp.live.scenes import select_live_scenes

    rows = [
        _row("dev-low-00001", "arrived", 30.0), _row("dev-low-00002", "arrived", 40.0),
        _row("dev-low-00003", "arrived", 50.0), _row("dev-low-00004", "arrived", 95.0),  # 90초 넘음 → 후보 아님
        _row("dev-mid-00005", "arrived", 45.0), _row("dev-mid-00007", "crash_vehicle", 12.0),
        _row("dev-mid-00004", "crash_vehicle", 20.0), _row("dev-mid-00008", "out_of_road", 9.0),
        _row("dev-high-00009", "arrived", 60.0),
        _row("dev-low-00010", "arrived", 41.0, driver="v1"), _row("test-low-10000", "arrived", 40.0, split="test"),
        _row("dev-real-00001", "arrived", 20.0),
    ]
    got = select_live_scenes(rows)
    assert [s.scene_id for s in got] == ["dev-low-00002", "dev-mid-00005", "dev-high-00009", "dev-mid-00004"]
    assert got[0] == LiveScene("dev-low-00002", "low", 2, "교통량 적음 · 도착 장면 중 소요 시간 중앙값")
    assert got[2].reason == "교통량 많음 · 도착 장면 중 소요 시간 중앙값"
    assert got[3].reason == "교통량 중간 · 시드 순서상 첫 차량 충돌"


def test_select_needs_every_density():
    from avp.live.scenes import select_live_scenes

    with pytest.raises(ValueError, match="high"):
        select_live_scenes([_row("dev-low-00001", "arrived", 30.0), _row("dev-mid-00002", "arrived", 30.0),
                            _row("dev-mid-00003", "crash_vehicle", 5.0)])
