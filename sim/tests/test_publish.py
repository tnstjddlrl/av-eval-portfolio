"""사이트 데이터 묶음과 합성 픽스처 테스트 (MetaDrive 불필요)."""
import hashlib
import json
import shutil

import pytest

from avp.fixtures import write_fixture_dataset
from avp.frames import read_gz_json
from avp.publish import build_site_data, pick_hero


def hero_row(scene_id, duration):
    return {"scene_id": scene_id, "driver": "v1", "split": "test", "density": "mid", "outcome": "arrived",
            "duration_s": duration, "route_completion": 1.0}


def as_data_dir(site, dest):
    """사이트 묶음(episodes/, maps/)을 러너 출력 구조(runs/, maps/)로 되돌린다."""
    shutil.copytree(site / "episodes", dest / "runs")
    shutil.copytree(site / "maps", dest / "maps")
    return dest


def test_pick_hero_is_median_not_best():
    rows = [hero_row("a", 30), hero_row("b", 50), hero_row("c", 90)]
    assert pick_hero(rows) == "b"


def test_pick_hero_even_count_takes_lower_median():
    rows = [hero_row("a", 30), hero_row("b", 50), hero_row("c", 70), hero_row("d", 90)]
    assert pick_hero(rows) == "b"


def test_pick_hero_ignores_other_drivers_and_densities():
    rows = [hero_row("a", 30), {**hero_row("x", 50), "driver": "reference"}, {**hero_row("y", 40), "density": "low"}]
    assert pick_hero(rows) == "a"


def test_pick_hero_falls_back_to_dev_when_no_test():
    rows = [{**hero_row("a", 30), "split": "dev"}]
    assert pick_hero(rows) == "a"


def test_pick_hero_none_when_no_arrivals():
    assert pick_hero([{**hero_row("a", 30), "outcome": "timeout"}]) is None


def test_build_site_data_layout(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    idx = json.loads((tmp_path / "site/index.json").read_text())
    assert idx["hero_scene_id"] == "fixture-test-mid-00002" and len(idx["scenes"]) == 3
    assert {s["split"] for s in idx["scenes"]} == {"dev", "test"}
    assert {d["name"] for d in idx["drivers"]} == {"reference", "v1"}
    labels = {d["name"]: d["label"] for d in idx["drivers"]}
    assert labels["reference"] == "참고선 (MetaDrive 내장 IDM, 내 버전 아님)" and labels["v1"] == "v1 차선 유지"
    crash = next(s for s in idx["scenes"] if s["scene_id"] == "fixture-dev-mid-00001")
    assert crash["results"]["v1"]["outcome"] == "crash_vehicle"
    assert (tmp_path / "site/episodes/v1/fixture-dev-mid-00001.json.gz").exists()
    assert (tmp_path / "site/maps/fixture-dev-mid-00001.json.gz").exists()
    sc = json.loads((tmp_path / "site/scorecard.json").read_text())
    assert any(g["density"] == "all" for g in sc["groups"])


def test_others_hz_thins_published_copy(tmp_path):
    write_fixture_dataset(tmp_path / "raw")  # 10Hz
    build_site_data(as_data_dir(tmp_path / "raw", tmp_path / "data"), tmp_path / "thin", others_hz=5)
    raw = read_gz_json(tmp_path / "raw/episodes/v1/fixture-test-mid-00002.json.gz")["frames"]["others"]
    thin = read_gz_json(tmp_path / "thin/episodes/v1/fixture-test-mid-00002.json.gz")["frames"]["others"]
    assert len(thin) == len(raw)
    assert sum(1 for o in thin if o is not None) <= len(raw) // 2 + 1
    assert thin[0] == raw[0] and thin[1] is None


def test_refuses_to_overwrite_unrelated_folder(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "important.txt").write_text("x")
    write_fixture_dataset(tmp_path / "site")
    with pytest.raises(ValueError):
        build_site_data(as_data_dir(tmp_path / "site", tmp_path / "data"), tmp_path / "out")
    assert (tmp_path / "out" / "important.txt").exists()


def test_clips_are_copied_and_listed(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    data = as_data_dir(tmp_path / "site", tmp_path / "data")
    (data / "clips" / "v1").mkdir(parents=True)
    (data / "clips" / "v1" / "fixture-dev-mid-00001.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42")
    sha = hashlib.sha256((data / "runs" / "v1" / "fixture-dev-mid-00001.json.gz").read_bytes()).hexdigest()
    (data / "clips" / "clips.json").write_text(json.dumps([
        {"driver": "v1", "scene_id": "fixture-dev-mid-00001", "reason": "첫 차량 충돌", "episode_sha256": sha},
        {"driver": "v1", "scene_id": "missing-scene", "reason": "대표 장면", "episode_sha256": sha},
    ], ensure_ascii=False))
    build_site_data(data, tmp_path / "out")
    idx = json.loads((tmp_path / "out/index.json").read_text())
    assert idx["clips"] == [{"driver": "v1", "scene_id": "fixture-dev-mid-00001", "reason": "첫 차량 충돌",
                             "path": "clips/v1/fixture-dev-mid-00001.mp4"}]
    assert (tmp_path / "out/clips/v1/fixture-dev-mid-00001.mp4").exists()


def test_no_clips_means_empty_list(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    build_site_data(as_data_dir(tmp_path / "site", tmp_path / "data"), tmp_path / "out")
    assert json.loads((tmp_path / "out/index.json").read_text())["clips"] == []


def test_stale_clip_whose_episode_changed_is_dropped(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    data = as_data_dir(tmp_path / "site", tmp_path / "data")
    (data / "clips" / "v1").mkdir(parents=True)
    (data / "clips" / "v1" / "fixture-dev-mid-00001.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42")
    (data / "clips" / "clips.json").write_text(json.dumps([
        {"driver": "v1", "scene_id": "fixture-dev-mid-00001", "reason": "첫 차량 충돌", "episode_sha256": "0" * 64},
    ], ensure_ascii=False))
    build_site_data(data, tmp_path / "out")
    assert json.loads((tmp_path / "out/index.json").read_text())["clips"] == []
    assert not (tmp_path / "out/clips").exists()


def test_index_results_carry_failure(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    idx = json.loads((tmp_path / "site/index.json").read_text())
    crash = next(s for s in idx["scenes"] if s["scene_id"] == "fixture-dev-mid-00001")
    assert crash["results"]["v1"]["failure"]["kind"] == "앞차 추돌"
    ok = next(s for s in idx["scenes"] if s["scene_id"] == "fixture-dev-low-00000")
    assert ok["results"]["v1"]["failure"] is None
