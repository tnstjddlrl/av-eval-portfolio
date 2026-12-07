"""사이트 데이터 묶음과 합성 픽스처 테스트 (MetaDrive 불필요)."""
import hashlib
import json
import shutil
import subprocess

import pytest

from avp.fixtures import write_fixture_dataset
from avp.frames import read_gz_json
from avp.publish import build_site_data, improvements, pick_hero


def hero_row(scene_id, duration, driver="v2"):
    return {"scene_id": scene_id, "driver": driver, "split": "test", "density": "mid", "outcome": "arrived",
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
    # 합성 실제 장면 1개(fixture-dev-real-00001, 전체 공개 모드)가 함께 들어 있다
    assert idx["hero_scene_id"] == "fixture-test-mid-00002" and len(idx["scenes"]) == 4
    assert {s["split"] for s in idx["scenes"]} == {"dev", "test"}
    assert {d["name"] for d in idx["drivers"]} == {"reference", "v1", "v2", "human", "e2e"}
    labels = {d["name"]: d["label"] for d in idx["drivers"]}
    assert labels["reference"] == "참고선 (MetaDrive 내장 IDM · 내 버전 아님)"
    assert labels["v1"] == "v1 차선 유지"
    assert labels["e2e"] == "E2E 카메라 (학생)"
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


def _row(driver, outcome, split="dev", rc=1.0):
    return {"scene_id": f"s-{driver}-{outcome}", "driver": driver, "split": split, "density": "mid", "outcome": outcome,
            "route_completion": rc, "duration_s": 10.0}


def test_improvements_are_new_minus_previous():
    rows = [_row("v1", "crash_vehicle", rc=0.2), _row("v1", "crash_object", rc=0.4), _row("v1", "arrived"),
            _row("v2", "crash_vehicle", rc=0.5), _row("v2", "arrived"), _row("v2", "arrived")]
    imp = improvements(rows)
    assert len(imp) == 1 and imp[0]["driver"] == "v2" and imp[0]["previous"] == "v1" and imp[0]["split"] == "dev"
    assert imp[0]["crash"]["value"] == pytest.approx(1 / 3 - 2 / 3)
    assert imp[0]["arrived"]["value"] == pytest.approx(2 / 3 - 1 / 3)
    assert imp[0]["route_completion"]["value"] == pytest.approx((0.5 + 2) / 3 - (0.2 + 0.4 + 1) / 3)


def test_hero_uses_latest_driver():
    rows = [hero_row("a", 30, driver="v1"), hero_row("b", 50, driver="v2")]
    assert pick_hero(rows) == "b"
    assert pick_hero(rows, driver="v1") == "a"


def test_fixture_has_v2_and_a_scene_missing_v2(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    idx = json.loads((tmp_path / "site/index.json").read_text())
    labels = {d["name"]: d["label"] for d in idx["drivers"]}
    assert labels["v2"] == "v2 차선 변경·회피"
    assert any("v2" not in s["results"] for s in idx["scenes"])  # Review Focus 3
    hero = next(s for s in idx["scenes"] if s["scene_id"] == idx["hero_scene_id"])
    assert hero["results"]["v2"]["outcome"] == "arrived" and hero["results"]["v1"]["outcome"] == "crash_vehicle"
    sc = json.loads((tmp_path / "site/scorecard.json").read_text())
    assert any(i["driver"] == "v2" and i["previous"] == "v1" for i in sc["improvements"])


def test_scenes_on_blocked_maps_are_flagged_and_counted(tmp_path):
    write_fixture_dataset(tmp_path / "site")  # 픽스처: 개발용 시드 1 지도가 막힘(mapcheck/dev.json)
    idx = json.loads((tmp_path / "site/index.json").read_text())
    flags = {s["scene_id"]: s.get("map_blocked") for s in idx["scenes"]}
    # 실제 장면은 nuScenes 번호가 막힌 시드(1)와 같아도 표시하지 않는다
    assert flags == {"fixture-dev-low-00000": False, "fixture-dev-mid-00001": True, "fixture-test-mid-00002": False,
                     "fixture-dev-real-00001": None}
    sc = json.loads((tmp_path / "site/scorecard.json").read_text())
    assert sc["map_blocked"] == {"dev": {"maps": 1, "scenes": 1, "checked": True}, "test": {"maps": 0, "scenes": 0, "checked": True}}


def test_thinning_keeps_first_and_last_frame():
    # 충돌 순간(마지막 프레임)의 상대 차 위치가 빠지면 재생에서 두 차가 닿지 않아 보인다 (최종 리뷰 Important 1)
    from avp.publish import _thin_others

    for n in (2, 5, 7, 10, 11):
        ep = {"meta": {"dt": 0.1}, "frames": {"others": [[[i]] for i in range(n)]}}
        out = _thin_others(ep, 2.5)["frames"]["others"]
        assert out[0] == [[0]] and out[-1] == [[n - 1]], n


# --- 실제 장면(nuScenes): 숫자만/전체 공개 ---
def _real_episode(driver, outcome, scene="scene-0061", number=61, split="dev"):
    from dataclasses import replace

    from avp.fixtures import _episode

    ep = _episode(f"{split}-real-{number:05d}", split, "real", number, "v2", 30, 2, outcome)
    meta = replace(ep.meta, driver=driver, driver_version="nuscenes-log" if driver == "human" else ep.meta.driver_version,
                   location="singapore-onenorth", source_scene=scene)
    return replace(ep, meta=meta)


def _data_with_real(tmp_path):
    """자체 생성 지도 픽스처 + 합성 실제 장면 1개(human 도착, v2 충돌) + 개발용 장면 목록(포함 1, 제외 2)."""
    from avp.fixtures import write_fixture_dataset
    from avp.frames import episode_to_json, map_to_json, write_gz_json
    from avp.fixtures import _road_map

    write_fixture_dataset(tmp_path / "pg-site")
    data = as_data_dir(tmp_path / "pg-site", tmp_path / "data")
    for f in data.glob("**/fixture-dev-real-*"):  # 픽스처의 합성 실제 장면은 빼고 이 테스트의 장면만
        f.unlink()
    for drv, oc in (("human", "arrived"), ("v2", "crash_vehicle")):
        ep = _real_episode(drv, oc)
        write_gz_json(episode_to_json(ep), data / "runs" / drv / f"{ep.meta.scene_id}.json.gz")
    write_gz_json(map_to_json(_road_map(40.0)), data / "maps" / "dev-real-00061.json.gz")
    listing = {"split": "dev", "db": "/x", "min_path_m": 20.0, "scenes": [
        {"name": "scene-0061", "included": True}, {"name": "scene-0553", "included": False},
        {"name": "scene-1100", "included": False}]}
    (data / "nuscenes" / "dev").mkdir(parents=True)
    (data / "nuscenes" / "dev" / "scenes.json").write_text(json.dumps(listing))
    return data


def test_numbers_mode_keeps_real_trajectories_out(tmp_path):  # Review Focus 5
    data = _data_with_real(tmp_path)
    build_site_data(data, tmp_path / "site")
    site = tmp_path / "site"
    assert not list(site.glob("episodes/*/*-real-*")) and not list(site.glob("maps/*-real-*"))
    idx = json.loads((site / "index.json").read_text())
    assert all(s["density"] != "real" for s in idx["scenes"])
    sc = json.loads((site / "scorecard.json").read_text())
    assert any(g["density"] == "real" for g in sc["groups"])
    assert sc["real"]["mode"] == "numbers"
    assert sc["real"]["splits"]["dev"] == {"included": 1, "excluded": 2, "human_not_arrived": 0}
    assert sum(sc["real"]["failure_kinds"]["v2"].values()) == 1 and "human" not in sc["real"]["failure_kinds"]


def test_full_mode_publishes_real_scenes_with_location(tmp_path):
    data = _data_with_real(tmp_path)
    build_site_data(data, tmp_path / "site", real_mode="full")
    idx = json.loads((tmp_path / "site" / "index.json").read_text())
    real = [s for s in idx["scenes"] if s["density"] == "real"]
    assert real and real[0]["location"] == "singapore-onenorth" and real[0]["source_scene"] == "scene-0061"
    assert (tmp_path / "site/episodes/v2/dev-real-00061.json.gz").exists()
    assert (tmp_path / "site/maps/dev-real-00061.json.gz").exists()


def test_no_real_results_means_no_real_block(tmp_path):
    write_fixture_dataset(tmp_path / "pg-site")
    data = as_data_dir(tmp_path / "pg-site", tmp_path / "data")
    for f in data.glob("**/fixture-dev-real-*"):
        f.unlink()
    build_site_data(data, tmp_path / "site")
    sc = json.loads((tmp_path / "site/scorecard.json").read_text())
    assert "real" not in sc and all(g["density"] != "real" for g in sc["groups"])


def test_improvements_are_per_suite():
    rows = [{"driver": d, "split": "dev", "density": dens, "outcome": oc, "route_completion": 1.0}
            for d, dens, oc in (("v2", "mid", "arrived"), ("v1", "mid", "crash_vehicle"),
                                ("v2", "real", "crash_vehicle"), ("v1", "real", "arrived"))]
    imp = {i["suite"]: i for i in improvements(rows)}
    assert imp["pg"]["crash"]["value"] == -1.0 and imp["real"]["crash"]["value"] == 1.0


def test_real_scene_never_gets_generated_map_defect_flag(tmp_path):
    from avp.frames import episode_to_json, write_gz_json

    data = _data_with_real(tmp_path)
    ep = _real_episode("v2", "arrived", scene="scene-0001", number=1)  # 픽스처 지도 결함은 개발용 시드 1
    write_gz_json(episode_to_json(ep), data / "runs" / "v2" / f"{ep.meta.scene_id}.json.gz")
    (data / "mapcheck").mkdir()
    (data / "mapcheck" / "dev.json").write_text(json.dumps({"split": "dev", "seeds_checked": 100,
                                                            "blocked": {"1": [["2X0_0_", "2X0_1_"]]}}))
    build_site_data(data, tmp_path / "site", real_mode="full")
    idx = json.loads((tmp_path / "site" / "index.json").read_text())
    real = next(s for s in idx["scenes"] if s["scene_id"] == "dev-real-00001")
    assert "map_blocked" not in real


def test_test_mode_publishes_only_test_real_scenes(tmp_path):  # 사용자 결정(2026-12-02): 시험용만 재생 공개
    from avp.frames import episode_to_json, map_to_json, write_gz_json
    from avp.fixtures import _road_map

    data = _data_with_real(tmp_path)  # 개발용 실제 장면 dev-real-00061
    ep = _real_episode("v2", "arrived", scene="scene-0103", number=103, split="test")
    write_gz_json(episode_to_json(ep), data / "runs" / "v2" / f"{ep.meta.scene_id}.json.gz")
    write_gz_json(map_to_json(_road_map(40.0)), data / "maps" / f"{ep.meta.scene_id}.json.gz")
    build_site_data(data, tmp_path / "site", real_mode="test")
    site = tmp_path / "site"
    assert (site / "episodes/v2/test-real-00103.json.gz").exists() and (site / "maps/test-real-00103.json.gz").exists()
    assert not list(site.glob("episodes/*/dev-real-*")) and not list(site.glob("maps/dev-real-*"))
    idx = json.loads((site / "index.json").read_text())
    assert [s["scene_id"] for s in idx["scenes"] if s["density"] == "real"] == ["test-real-00103"]
    sc = json.loads((site / "scorecard.json").read_text())
    assert sc["real"]["mode"] == "test" and any(g["density"] == "real" and g["split"] == "dev" for g in sc["groups"])


def test_publish_writes_lineage_and_without_ledger_has_none(tmp_path):  # Review Focus 4
    from avp.ledger import connect, import_existing

    data = _data_with_real(tmp_path)
    build_site_data(data, tmp_path / "a")
    assert not (tmp_path / "a/lineage.json").exists()
    import_existing(connect(data / "ledger.sqlite"), data)
    build_site_data(data, tmp_path / "b")
    lin = json.loads((tmp_path / "b/lineage.json").read_text())
    assert lin["schema"] == "avp.lineage/1" and lin["unrecorded"] == 0 and "v2|dev|real" in lin["groups"]
    assert "scene_ids" not in json.dumps(lin) and "dev-real-00061" not in json.dumps(lin)  # 장면 목록은 싣지 않는다


def _analysis_files(data, status, sid="dev-mid-00001"):
    """검증 상태가 다른 분석 파일 하나(근거 있는 주장 1 + 근거 없는 주장 1)."""
    ev_ok = {"call_id": "c1", "pointer": "/n_failures", "note": "", "ok": True, "value": 3, "scene_id": sid, "t": None,
             "driver": "v2", "tool": "list_failures", "error": None}
    ev_bad = {**ev_ok, "ok": False, "value": None, "error": "위치 없음"}
    claims = [{"kind": "관찰", "text": "3장면", "confidence": "중간", "evidence": [ev_ok], "supported": True,
               "number_warnings": [], "edited": False},
              {"kind": "원인 가설", "text": "추측", "confidence": "낮음", "evidence": [ev_bad], "supported": False,
               "number_warnings": [], "edited": False}]
    gid = f"v2-pg-{status}"
    a = {"schema": "avp.analysis/1", "id": gid, "driver": "v2", "driver_version": "1.0.0", "suite": "pg", "split": "dev",
         "kind": "앞차 추돌", "n_scenes": 3, "status": status, "model": "claude-opus-5-5", "created_at": "2026-12-02T00:00:00+00:00",
         "code_commit": "abc1234", "report": {"summary": "요약", "claims": claims, "unknowns": []},
         "ai_report": {"secret": "원본"}, "trace": [{"id": "c1", "tool": "list_failures", "purpose": "분포", "input": {},
                                                    "output": {"call_id": "c1", "n_failures": 3}, "is_error": False}],
         "usage": {"cost_usd_est": 0.4}, "review": {"verified_at": "2026-12-03" if status == "검증됨" else None}}
    if status == "검증됨":
        a["published"] = {"summary": "요약(본인)", "summary_edited": True, "claims": claims, "unknowns": ["판단 이유"]}
    (data / "analysis").mkdir(parents=True, exist_ok=True)
    (data / "analysis" / f"{gid}.json").write_text(json.dumps(a, ensure_ascii=False), "utf-8")


def test_publish_includes_only_verified_analyses(tmp_path):
    from avp.fixtures import _episode
    from avp.frames import episode_to_json, write_gz_json

    data = tmp_path / "data"
    write_gz_json(episode_to_json(_episode("dev-mid-00001", "dev", "mid", 1, "v2", 10, 1, "crash_vehicle")),
                  data / "runs" / "v2" / "dev-mid-00001.json.gz")
    out = tmp_path / "site"
    build_site_data(data, out)
    assert not (out / "analysis.json").exists()  # 분석이 없으면 파일도 없다
    _analysis_files(data, "초안")
    _analysis_files(data, "검증됨")
    build_site_data(data, out)
    site = json.loads((out / "analysis.json").read_text("utf-8"))
    assert site["schema"] == "avp.analysis-site/1" and [g["id"] for g in site["groups"]] == ["v2-pg-검증됨"]
    g = site["groups"][0]
    assert g["summary"] == "요약(본인)" and g["summary_edited"] is True and g["verified_at"] == "2026-12-03"
    assert [c["text"] for c in g["claims"]] == ["3장면"] and "ai_report" not in g and "report" not in g
    assert g["trace"][0]["id"] == "c1" and g["unknowns"] == ["판단 이유"] and g["usage"]["cost_usd_est"] == 0.4


def test_fixture_bundle_has_analysis(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    site = json.loads((tmp_path / "site" / "analysis.json").read_text("utf-8"))
    g = site["groups"][0]
    index = json.loads((tmp_path / "site" / "index.json").read_text("utf-8"))
    sids = {s["scene_id"] for s in index["scenes"]}
    assert g["verified_at"] and all(c["supported"] for c in g["claims"])
    assert any(e["scene_id"] in sids and e["t"] is not None for c in g["claims"] for e in c["evidence"])


def _clip_setup(tmp_path, make_video: bool):
    write_fixture_dataset(tmp_path / "site")
    data = as_data_dir(tmp_path / "site", tmp_path / "data")
    mp4 = data / "clips" / "v1" / "fixture-dev-mid-00001.mp4"
    mp4.parent.mkdir(parents=True)
    if make_video:  # 앞 1.5초 빨강, 끝 1초 파랑 — 표지가 끝 쪽 프레임인지 색으로 가린다
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                        "-f", "lavfi", "-i", "color=c=red:s=320x180:r=10:d=1.5",
                        "-f", "lavfi", "-i", "color=c=blue:s=320x180:r=10:d=1",
                        "-filter_complex", "[0][1]concat=n=2:v=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(mp4)],
                       check=True)
    else:
        mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42")
    sha = hashlib.sha256((data / "runs" / "v1" / "fixture-dev-mid-00001.json.gz").read_bytes()).hexdigest()
    (data / "clips" / "clips.json").write_text(json.dumps([
        {"driver": "v1", "scene_id": "fixture-dev-mid-00001", "reason": "첫 차량 충돌", "episode_sha256": sha}],
        ensure_ascii=False))
    return data


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg 없음")
def test_clip_poster_is_a_frame_near_the_end(tmp_path):  # 영상 표지: 첫 화면 영상이 검은 상자로 보이지 않게
    build_site_data(_clip_setup(tmp_path, make_video=True), tmp_path / "out")
    clip = json.loads((tmp_path / "out/index.json").read_text())["clips"][0]
    assert clip["poster"] == "clips/v1/fixture-dev-mid-00001.jpg"
    jpg = tmp_path / "out" / clip["poster"]
    assert jpg.read_bytes()[:2] == b"\xff\xd8"  # JPEG
    r, g, b = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(jpg), "-vf", "format=rgb24,crop=2:2:iw/2:ih/2",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout[:3]
    assert b > 150 and r < 100, (r, g, b)  # 첫 프레임(빨강)이 아니라 끝 쪽(파랑)


def test_poster_gives_up_when_ffmpeg_hangs(tmp_path, monkeypatch):  # 공개 묶음 만들기가 ffmpeg에 붙잡히지 않게
    import avp.publish as publish

    calls = []

    def hung(cmd, **kw):
        calls.append(kw)
        (tmp_path / "p.jpg").write_bytes(b"partial")
        raise subprocess.TimeoutExpired(cmd, kw.get("timeout"))

    monkeypatch.setattr(publish.shutil, "which", lambda name: "/usr/bin/ffmpeg")
    monkeypatch.setattr(publish.subprocess, "run", hung)
    assert publish._poster(tmp_path / "a.mp4", tmp_path / "p.jpg") is False
    assert not (tmp_path / "p.jpg").exists()
    # 입력을 기다리며 멈추지 않게 표준 입력을 닫고, 시간 제한을 둔다
    assert calls and all(kw.get("stdin") is subprocess.DEVNULL and kw.get("timeout") for kw in calls)


def test_no_ffmpeg_means_clip_without_poster(tmp_path, monkeypatch):  # Review Focus 4
    import avp.publish as publish

    monkeypatch.setattr(publish.shutil, "which", lambda name: None)
    build_site_data(_clip_setup(tmp_path, make_video=False), tmp_path / "out")
    clip = json.loads((tmp_path / "out/index.json").read_text())["clips"][0]
    assert "poster" not in clip and (tmp_path / "out" / clip["path"]).exists()
    assert not list((tmp_path / "out/clips/v1").glob("*.jpg"))


def test_publish_copies_live_recording(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    rec = read_gz_json(tmp_path / "site/live/recording.json.gz")
    assert rec["schema"] == "avp.live-recording/1"
    assert rec["entries"][0]["msg"]["type"] == "ready"


def _testsrc(path, frames):
    """웹·공개 묶음 시험용 영상(실제 카메라 아님): 160×96, 10fps, frames장."""
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=160x96:rate=10",
                    "-frames:v", str(frames), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def _add_e2e(data, sid, split, density, seed, n, video_frames):
    from avp.fixtures import _episode, _road_map
    from avp.frames import episode_to_json, map_to_json, write_gz_json

    ep = _episode(sid, split, density, seed, "e2e", n, 1, "out_of_road", real=density == "real")
    write_gz_json(episode_to_json(ep), data / "runs" / "e2e" / f"{sid}.json.gz")
    if not (data / "maps" / f"{sid}.json.gz").exists():
        write_gz_json(map_to_json(_road_map(40.0)), data / "maps" / f"{sid}.json.gz")
    if video_frames:
        _testsrc(data / "camera" / "e2e" / f"{sid}.mp4", video_frames)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg 없음")
def test_camera_videos_only_for_public_test_e2e_scenes(tmp_path):  # 작업 10: 시험용 E2E 장면의 카메라 영상만
    data = _data_with_real(tmp_path)
    _add_e2e(data, "fixture-test-mid-00002", "test", "mid", 2, 30, 29)  # 실음: 시험용 합성, 영상 = 행동 수(끝 프레임 제외)
    _add_e2e(data, "fixture-dev-mid-00001", "dev", "mid", 1, 30, 29)  # 개발용 → 싣지 않음
    _add_e2e(data, "test-real-00103", "test", "real", 103, 30, 29)  # 실제 시험용: 장면 재생을 공개할 때만
    _add_e2e(data, "test-low-10007", "test", "low", 10007, 30, 12)  # 기록과 길이가 다른 영상(다른 실행) → 싣지 않음
    site = tmp_path / "site"
    build_site_data(data, site)
    idx = json.loads((site / "index.json").read_text())
    assert idx["camera"] == {"e2e": {"fixture-test-mid-00002": "camera/e2e/fixture-test-mid-00002.mp4"}}
    assert [p.name for p in site.glob("camera/**/*.mp4")] == ["fixture-test-mid-00002.mp4"]
    build_site_data(data, site, real_mode="test")
    idx = json.loads((site / "index.json").read_text())
    assert set(idx["camera"]["e2e"]) == {"fixture-test-mid-00002", "test-real-00103"}


def test_no_camera_videos_means_empty_camera_map(tmp_path):
    write_fixture_dataset(tmp_path / "fx")
    data = as_data_dir(tmp_path / "fx", tmp_path / "data")
    build_site_data(data, tmp_path / "site")
    assert json.loads((tmp_path / "site/index.json").read_text())["camera"] == {}


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg 없음")
def test_no_ffprobe_means_no_camera_videos(tmp_path, monkeypatch):  # 길이를 확인할 수 없으면 싣지 않는다(시간 맞춤이 핵심)
    import avp.publish

    write_fixture_dataset(tmp_path / "fx")
    data = as_data_dir(tmp_path / "fx", tmp_path / "data")
    _add_e2e(data, "fixture-test-mid-00002", "test", "mid", 2, 30, 29)
    real_which = shutil.which
    monkeypatch.setattr(avp.publish.shutil, "which", lambda name: None if name == "ffprobe" else real_which(name))
    build_site_data(data, tmp_path / "site")
    assert json.loads((tmp_path / "site/index.json").read_text())["camera"] == {}
    assert not list((tmp_path / "site").glob("camera/**/*.mp4"))


def test_publish_adds_onnx_latency_only_for_matching_model_record(tmp_path):  # 최종 검토 Minor 7: 성적표에 ONNX 추론 지연
    write_fixture_dataset(tmp_path / "site")
    e2e = {d["name"]: d for d in json.loads((tmp_path / "site/index.json").read_text())["drivers"]}["e2e"]
    assert e2e["model"] == "fixture-e2e.onnx@000000000000" and e2e["onnx_p50_ms"] == 0.9
    data = as_data_dir(tmp_path / "site", tmp_path / "data")
    models = tmp_path / "models"
    models.mkdir()
    (models / "fixture-e2e.json").write_text(json.dumps({"sha12": "111111111111", "latency_ms": {"p50": 5.0}}))
    build_site_data(data, tmp_path / "out", models_dir=models)  # 기록의 sha가 결과의 모델과 다르면 싣지 않는다
    e2e = {d["name"]: d for d in json.loads((tmp_path / "out/index.json").read_text())["drivers"]}["e2e"]
    assert "onnx_p50_ms" not in e2e
