"""MetaDrive 실제 렌더링 영상: 장면 선택 규칙과 기록 일치 검사."""
import subprocess
from pathlib import Path

import pytest

from avp.clips import ClipMismatch, pick_clip_scenes, render_clip


def row(seed, outcome, duration=30.0, split="test", density="mid", driver="v2"):
    sid = f"{split}-{density}-{seed:05d}"
    return {"scene_id": sid, "driver": driver, "split": split, "density": density, "seed": seed,
            "outcome": outcome, "duration_s": duration}


def test_pick_hero_first_crash_first_offroad():
    rows = [row(10000, "arrived", 30), row(10001, "crash_vehicle"), row(10002, "out_of_road"),
            row(10003, "crash_vehicle"), row(10004, "arrived", 50), row(10005, "arrived", 40)]
    picks = pick_clip_scenes(rows)
    assert [(p["scene_id"], p["reason"]) for p in picks] == [
        ("test-mid-10005", "대표 장면"), ("test-mid-10001", "첫 차량 충돌"), ("test-mid-10002", "첫 실선 침범·도로 이탈")]
    assert picks[0]["seed"] == 10005 and picks[0]["driver"] == "v2"


def test_pick_skips_missing_kinds_and_prefers_test_split():
    rows = [row(1, "crash_vehicle", split="dev"), row(10000, "arrived", 30)]
    assert [p["reason"] for p in pick_clip_scenes(rows)] == ["대표 장면"]


def test_pick_ignores_other_drivers_and_densities():
    rows = [row(10001, "crash_vehicle", driver="reference"), row(10002, "out_of_road", density="low")]
    assert pick_clip_scenes(rows) == []


@pytest.mark.render
def test_render_matches_recorded_or_refuses(tmp_path, md_env):
    from avp.drivers.v1_lane_keep import V1LaneKeep
    from avp.frames import episode_to_json
    from avp.runner import run_episode

    pick = {"driver": "v1", "scene_id": "dev-mid-00037", "split": "dev", "density": "mid", "seed": 37,
            "reason": "테스트"}
    ep, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 37)
    md_env.close_all()
    recorded = episode_to_json(ep)
    out = tmp_path / "clip.mp4"
    info = render_clip(pick, recorded, out, max_seconds=3.0)
    assert out.exists() and out.stat().st_size > 10_000 and info["frames"] == len(recorded["frames"]["t"])
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(out)], capture_output=True, text=True).stdout)
    assert 2.5 <= dur <= 3.5
    bad = {**recorded, "frames": {**recorded["frames"], "t": recorded["frames"]["t"][:5]}}
    with pytest.raises(ClipMismatch):
        render_clip(pick, bad, tmp_path / "bad.mp4")
    assert not (tmp_path / "bad.mp4").exists()
    # 같은 길이·결과라도 도중 위치가 기록과 다르면 거부
    moved = [list(e) for e in recorded["frames"]["ego"]]
    moved[20][0] += 0.5
    shifted = {**recorded, "frames": {**recorded["frames"], "ego": moved}}
    with pytest.raises(ClipMismatch):
        render_clip(pick, shifted, tmp_path / "shifted.mp4")
    assert not (tmp_path / "shifted.mp4").exists()
