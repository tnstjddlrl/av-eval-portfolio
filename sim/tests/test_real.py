"""실제 장면(nuScenes → ScenarioNet) 목록·제외 규칙·환경. MetaDrive 내장 nuScenes 예제 장면으로 시험한다."""
import pytest

from avp.sim.real import (build_scene_list, list_scenes, make_real_env, real_scene_id, sample_db, sample_scene_list,
                          scene_number)


def test_scene_number_and_id():
    assert scene_number("scene-0103") == 103 and real_scene_id("dev", 103) == "dev-real-00103"


@pytest.mark.metadrive
def test_static_scenes_are_excluded():  # Review Focus 1
    sc = {s["name"]: s for s in sample_scene_list()["scenes"]}
    assert not sc["scene-0553"]["included"] and "정지 장면" in sc["scene-0553"]["reason"]
    assert not sc["scene-1100"]["included"]
    assert not sc["scene-0103"]["included"] and "시험용" in sc["scene-0103"]["reason"]
    assert sc["scene-0061"]["included"] and abs(sc["scene-0061"]["path_m"] - 91) < 3
    assert sc["scene-0061"]["location"] == "singapore-onenorth"
    assert sum(s["included"] for s in sc.values()) == 6


@pytest.mark.metadrive
def test_scene_list_records_absolute_db_and_ids():
    data = build_scene_list("dev", sample_db())
    assert data["db"] == str(sample_db().resolve()) and data["min_path_m"] == 20.0
    first = data["scenes"][0]
    assert first["scene_id"] == real_scene_id("dev", first["number"])


@pytest.mark.metadrive
def test_list_scenes_follows_env_order():
    entries = list_scenes(sample_db())
    for e in (entries[0], entries[5]):
        env = make_real_env(sample_db())
        try:
            env.reset(seed=e["index"])
            assert env.engine.data_manager.current_scenario["id"] == e["name"]
        finally:
            env.close()


@pytest.mark.metadrive
def test_real_env_ends_on_any_crash():
    env = make_real_env(sample_db())
    try:
        c = env.config
        assert c["crash_vehicle_done"] and c["crash_object_done"] and c["crash_human_done"]
        assert c["relax_out_of_road_done"] and c["max_lateral_dist"] == 4
    finally:
        env.close()
