"""평가 러너·CLI 테스트."""
import subprocess
import sys
from pathlib import Path

import pytest

from avp.drivers.reference_idm import ReferenceIDM
from avp.drivers.v1_lane_keep import V1LaneKeep
from avp.frames import episode_to_json, read_gz_json
from avp.runner import run_episode, run_suite, summarize

SIM_DIR = Path(__file__).resolve().parents[1]


def comparable(ep):
    metrics = {k: v for k, v in ep.metrics.items() if not k.startswith("act_ms")}
    return ep.outcome, len(ep.frames), metrics, [f.ego for f in ep.frames]


@pytest.mark.metadrive
def test_episode_has_frames_meta_and_outcome(md_env):
    ep, m = run_episode(V1LaneKeep(), md_env("dev", "low"), "dev", "low", 0)
    assert ep.meta.scene_id == "dev-low-00000" and ep.meta.driver == "v1" and ep.meta.dt == 0.1
    assert ep.meta.metadrive_version == "0.4.3" and ep.meta.code_commit != ""
    assert len(ep.frames) >= 2 and ep.frames[0].t == 0.0 and ep.frames[1].t == pytest.approx(0.1)
    assert ep.frames[0].plan is not None and len(m.lines) > 0
    assert ep.outcome in {"arrived", "crash_vehicle", "crash_object", "out_of_road", "timeout"}
    assert "act_ms_mean" in ep.metrics and 0.0 <= ep.metrics["route_completion"] <= 1.0


@pytest.mark.metadrive
def test_reference_has_no_act_time_and_no_plan(md_env):
    d = ReferenceIDM()
    ep, _ = run_episode(d, md_env("dev", "low", d.env_config()), "dev", "low", 0)
    assert "act_ms_mean" not in ep.metrics and all(f.plan is None for f in ep.frames)


@pytest.mark.metadrive
def test_same_seed_same_result(md_env):
    a, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3)
    md_env.close_all()
    b, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3)
    assert comparable(a) == comparable(b)


@pytest.mark.metadrive
def test_suite_result_independent_of_chunking(md_env, tmp_path):
    # 한 워커가 시드 0~3을 차례로 돌린 결과의 시드 3 == 시드 3만 새로 돌린 결과 (워커 수와 무관)
    run_suite("v1", "dev", ["mid"], tmp_path, workers=1, limit=4)
    from_suite = read_gz_json(tmp_path / "runs" / "v1" / "dev-mid-00003.json.gz")
    fresh, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3)
    fresh_json = episode_to_json(fresh)
    assert from_suite["outcome"] == fresh_json["outcome"]
    assert from_suite["frames"]["ego"] == fresh_json["frames"]["ego"]
    no_time = lambda m: {k: v for k, v in m.items() if not k.startswith("act_ms")}  # noqa: E731
    assert no_time(from_suite["metrics"]) == no_time(fresh_json["metrics"])


@pytest.mark.metadrive
def test_suite_writes_episode_and_map_files_and_summary(tmp_path):
    paths = run_suite("v1", "dev", ["low"], tmp_path, workers=2, limit=2)
    assert sorted(p.name for p in paths) == ["dev-low-00000.json.gz", "dev-low-00001.json.gz"]
    assert (tmp_path / "maps" / "dev-low-00000.json.gz").exists()
    d = read_gz_json(paths[0])
    assert d["meta"]["driver"] == "v1" and d["meta"]["metadrive_version"] == "0.4.3"
    text = summarize(tmp_path)
    assert "v1" in text and "dev" in text and "low" in text and "2" in text


def test_cli_refuses_test_split_without_confirm():
    r = subprocess.run([sys.executable, "-m", "avp", "run", "--driver", "v1", "--split", "test"],
                       capture_output=True, text=True, cwd=SIM_DIR)
    assert r.returncode == 2 and "--confirm-final" in r.stderr


@pytest.mark.metadrive
def test_suite_passes_v1_params_and_tags_version(tmp_path):
    paths = run_suite("v1", "dev", ["low"], tmp_path, workers=1, limit=1, driver_params=["k_lookahead=0.5"])
    assert read_gz_json(paths[0])["meta"]["driver_version"].endswith("+k_lookahead=0.5")


def test_cli_rejects_unknown_v1_param():
    r = subprocess.run([sys.executable, "-m", "avp", "run", "--driver", "v1", "--split", "dev", "--v1", "nope=1"],
                       capture_output=True, text=True, cwd=SIM_DIR)
    assert r.returncode == 2 and "알 수 없는 v1 설정" in r.stderr


@pytest.mark.metadrive
def test_failed_episode_has_failure_and_arrived_has_none(md_env):
    from avp.failure import BLOCK_LABEL

    seen = set()
    for seed in range(6):
        ep, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", seed)
        md_env.close_all()
        d = episode_to_json(ep)
        if ep.outcome == "arrived":
            assert d["failure"] is None
        else:
            assert isinstance(d["failure"]["kind"], str) and d["failure"]["block"] in BLOCK_LABEL
        seen.add(ep.outcome == "arrived")
    assert seen == {True, False}  # 6장면 안에 도착·실패가 모두 있어야 의미 있는 테스트


def test_v1_offroad_at_blocked_off_ramp_is_classified_as_map_defect(md_env):
    from avp.failure import MAP_BLOCKED

    # dev 시드 62: 진출 램프 실선이 본선 세 차선을 모두 가로막은 지도(test_mapcheck) → v1은 차선을 못 바꿔 이탈
    ep, _ = run_episode(V1LaneKeep(), md_env("dev", "low"), "dev", "low", 62)
    assert ep.outcome == "out_of_road"
    assert ep.failure == {"kind": MAP_BLOCKED, "block": "R"}


# --- 실제 장면(nuScenes 기록 재생) ---
def _sample_entry(name):
    from avp.sim.real import sample_scene_list

    return next(s for s in sample_scene_list()["scenes"] if s["name"] == name and s["included"])


@pytest.mark.metadrive
def test_real_episode_meta_and_horizon():
    from avp.sim.real import make_real_env, sample_db

    e = _sample_entry("scene-0061")
    env = make_real_env(sample_db(), V1LaneKeep().env_config(real=True))
    try:
        ep, geo = run_episode(V1LaneKeep(), env, "dev", "real", e["number"], reset_seed=e["index"],
                              horizon=e["steps"] - 1, location=e["location"], source_scene=e["name"])
    finally:
        env.close()
    m = ep.meta
    assert (m.scene_id, m.density, m.seed, m.location, m.source_scene) == \
        ("dev-real-00061", "real", 61, "singapore-onenorth", "scene-0061")
    assert len(ep.frames) <= e["steps"] + 1 and geo.lines
    assert ep.failure is None or ep.failure["block"] is None


@pytest.mark.metadrive
def test_human_replay_arrives_and_suite_writes_only_included(tmp_path):
    from avp.runner import run_real_suite
    from avp.sim.real import sample_db, sample_scene_list, write_scene_list

    write_scene_list(tmp_path / "nuscenes", {**sample_scene_list(), "db": str(sample_db())})
    paths = run_real_suite("human", "dev", tmp_path / "nuscenes", tmp_path, workers=2, limit=2)
    assert [p.name for p in paths] == ["dev-real-00061.json.gz", "dev-real-00655.json.gz"]
    assert all(read_gz_json(p)["outcome"] == "arrived" for p in paths)
    assert (tmp_path / "maps" / "dev-real-00061.json.gz").exists()


def test_cli_rejects_real_mixed_with_densities():
    r = subprocess.run([sys.executable, "-m", "avp", "run", "--driver", "v1", "--split", "dev", "--density", "low,real"],
                       capture_output=True, text=True, cwd=SIM_DIR)
    assert r.returncode == 2 and "real은 다른 교통량과 함께 쓸 수 없습니다" in r.stderr


@pytest.mark.metadrive
def test_run_episode_marks_ending_off_route(md_env, monkeypatch):  # 작업 10: 끝 위치가 경로 밖이면 '경로 안내와 다른 길'
    import avp.runner
    from avp.failure import OFF_ROUTE

    class CommandDriver(V1LaneKeep):
        follows_route_commands = True  # 경로 안내 신호를 받아 길을 고르는 운전자(e2e)처럼

    seen = []
    monkeypatch.setattr(avp.runner, "ends_on_route", lambda env, x, y, h: seen.append((x, y, h)) or False)
    ep, _ = run_episode(CommandDriver(), md_env("dev", "mid"), "dev", "mid", 3, horizon=5)
    assert ep.outcome == "timeout" and ep.failure["kind"] == OFF_ROUTE
    last = ep.frames[-1].ego
    assert seen == [(last.x, last.y, last.heading)]


@pytest.mark.metadrive
def test_off_route_only_for_command_drivers(md_env, monkeypatch):  # 최종 검토 Minor 4: 경로를 직접 따라가는 운전자는 판정 안 함
    import avp.runner
    from avp.failure import OFF_ROUTE

    seen = []
    monkeypatch.setattr(avp.runner, "ends_on_route", lambda env, x, y, h: seen.append((x, y, h)) or False)
    ep, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3, horizon=5)
    assert ep.outcome == "timeout" and ep.failure["kind"] != OFF_ROUTE and seen == []


@pytest.mark.metadrive
def test_v2_episode_records_its_decision_mode(md_env):  # 12-09: 비상 감속인지, 무엇이 막았는지 결과 파일에
    from avp.drivers.v2_frenet import V2Frenet
    from avp.frames import MODE_NAMES, episode_to_json

    ep, _ = run_episode(V2Frenet(), md_env("dev", "mid"), "dev", "mid", 3)
    modes = [f.mode for f in ep.frames]
    assert modes[-1] is None and all(m in MODE_NAMES for m in modes[:-1])
    assert all((f.blockers is not None) == (f.mode == 2) for f in ep.frames)
    assert "mode" in episode_to_json(ep)["frames"]
    v1, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3)
    assert all(f.mode is None for f in v1.frames) and "mode" not in episode_to_json(v1)["frames"]


@pytest.mark.metadrive
def test_generated_map_crashes_are_judged_by_the_touching_car(md_env, monkeypatch):  # 결정 기록 0017
    import avp.runner
    from avp.failure import EGO_SIZE

    seen = {}
    real_classify = avp.runner.classify_failure
    monkeypatch.setattr(avp.runner, "classify_failure", lambda *a, **kw: seen.update(kw) or real_classify(*a, **kw))
    run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3, horizon=5)
    assert seen["ego_size"] == pytest.approx(EGO_SIZE)  # 재분류(relabel_crash)가 쓰는 크기와 같은 차
