"""실패 분석 에이전트의 도구 상자: 결과 파일 조회 도구 6개와 개발용 실패 묶음 (결정 기록 0011)."""
import math
from dataclasses import replace
from pathlib import Path

import pytest

from avp.agent.groups import list_groups
from avp.agent.tools import EGO_SIZE, MAX_ROWS, ToolBox, ToolError
from avp.failure import MAP_BLOCKED
from avp.fixtures import _episode
from avp.frames import Agent, Ego, Episode, EpisodeMeta, Frame, episode_to_json, write_gz_json


def _write_ep(data: Path, ep: Episode) -> None:
    write_gz_json(episode_to_json(ep), data / "runs" / ep.meta.driver / f"{ep.meta.scene_id}.json.gz")


def _failed(sid: str, split: str, seed: int, kind: str, driver: str = "v2", n: int = 30) -> Episode:
    ep = _episode(sid, split, "mid", seed, driver, n, 2, "crash_vehicle")
    return replace(ep, failure={"kind": kind, "block": "S"})


def _custom(data: Path, frames: list[Frame], sid: str = "dev-mid-00007", split: str = "dev") -> None:
    meta = EpisodeMeta(scene_id=sid, split=split, density="mid", seed=7, driver="v2", driver_version="1.0.0",
                       dt=0.1, metadrive_version="0.4.3", code_commit="abc1234")
    _write_ep(data, Episode(meta=meta, frames=tuple(frames), outcome="crash_vehicle",
                            metrics={"route_completion": 0.5, "duration_s": len(frames) * 0.1},
                            failure={"kind": "앞차 추돌", "block": "S"}))


def test_specs_are_strict_and_ordered(tmp_path):
    specs = ToolBox(tmp_path).specs()
    assert [s["name"] for s in specs] == ["list_failures", "scene_summary", "timeseries", "surroundings",
                                          "plan_at", "compare_drivers"]
    for s in specs:
        assert s["strict"] is True
        assert s["input_schema"]["additionalProperties"] is False
        assert "purpose" in s["input_schema"]["required"]
        assert set(s["input_schema"]["required"]) == set(s["input_schema"]["properties"])


def test_list_groups_dev_only_and_excludes_map_defect(tmp_path):
    data = tmp_path / "data"
    for i in range(3):
        _write_ep(data, _failed(f"dev-mid-0000{i}", "dev", i, "앞차 추돌"))
        _write_ep(data, _failed(f"dev-mid-0001{i}", "dev", 10 + i, MAP_BLOCKED))
        _write_ep(data, _failed(f"test-mid-1000{i}", "test", 10000 + i, "앞차 추돌"))
    groups = list_groups(data)
    assert [(g.driver, g.suite, g.kind, len(g.scene_ids)) for g in groups] == [("v2", "pg", "앞차 추돌", 3)]
    assert groups[0].id.startswith("v2-pg-") and groups[0].driver_version == "1.0.0-dev"


def test_test_split_scene_is_refused(tmp_path):  # Review Focus 3
    data = tmp_path / "data"
    _write_ep(data, _failed("test-mid-10000", "test", 10000, "앞차 추돌"))
    box = ToolBox(data)
    with pytest.raises(ToolError, match="시험용"):
        box.call("scene_summary", {"driver": "v2", "scene_id": "test-mid-10000", "purpose": "x"}, "c1")
    with pytest.raises(ToolError, match="시험용"):
        box.call("compare_drivers", {"scene_id": "test-mid-10000", "purpose": "x"}, "c2")


def test_unknown_scene_is_an_error(tmp_path):
    with pytest.raises(ToolError, match="없는 장면"):
        ToolBox(tmp_path).call("scene_summary", {"driver": "v2", "scene_id": "dev-mid-99999", "purpose": "x"}, "c1")


def test_timeseries_clips_range_and_caps_rows(tmp_path):  # Review Focus 2
    data = tmp_path / "data"
    _write_ep(data, _failed("dev-mid-00001", "dev", 1, "앞차 추돌", n=100))
    box = ToolBox(data)
    out = box.call("timeseries", {"driver": "v2", "scene_id": "dev-mid-00001", "t_from": -5, "t_to": 1e6,
                                  "step": 0.01, "purpose": "x"}, "c1")
    rows = out["rows"]
    assert out["call_id"] == "c1" and out["scene_id"] == "dev-mid-00001" and out["driver"] == "v2"
    assert len(rows) <= MAX_ROWS and rows[0]["t"] >= 0 and rows[-1]["t"] <= 9.9 and out["truncated"] is True
    swapped = box.call("timeseries", {"driver": "v2", "scene_id": "dev-mid-00001", "t_from": 5.0, "t_to": 4.0,
                                      "step": 0.5, "purpose": "x"}, "c2")
    assert [r["t"] for r in swapped["rows"]] == [4.0, 4.5, 5.0] and swapped["truncated"] is False


def test_surroundings_in_ego_frame(tmp_path):
    data = tmp_path / "data"
    ego = Ego(x=0.0, y=0.0, heading=math.pi / 2, speed=5.0, steer=0.0, throttle=0.0)
    others = (Agent(id=1, x=0.0, y=10.0, heading=math.pi / 2, length=4.5, width=1.85, speed=3.0),
              Agent(id=2, x=-3.0, y=0.0, heading=math.pi / 2, length=4.5, width=1.85, speed=5.0))
    _custom(data, [Frame(t=i * 0.1, ego=ego, others=others, plan=None) for i in range(5)])
    out = ToolBox(data).call("surroundings", {"driver": "v2", "scene_id": "dev-mid-00007", "t": 0.2,
                                              "purpose": "x"}, "c1")
    by_id = {o["id"]: o for o in out["objects"]}
    assert by_id[1]["ahead_m"] == pytest.approx(10.0, abs=0.01) and by_id[1]["left_m"] == pytest.approx(0.0, abs=0.01)
    assert by_id[2]["ahead_m"] == pytest.approx(0.0, abs=0.01) and by_id[2]["left_m"] == pytest.approx(3.0, abs=0.01)
    assert by_id[1]["closing_mps"] == pytest.approx(2.0, abs=0.01)  # 내가 5, 앞차가 3 → 2 m/s로 가까워짐
    assert out["objects"][0]["id"] == 2  # 외곽 간격순: 옆 차(간격 ≈ 1.15m)가 앞 차(≈ 5.5m)보다 가깝다


def test_accel_from_speed(tmp_path):
    data = tmp_path / "data"
    frames = [Frame(t=i * 0.1, ego=Ego(x=float(i), y=0.0, heading=0.0, speed=20.0 - i, steer=0.0, throttle=-1.0),
                    others=(), plan=None) for i in range(10)]
    _custom(data, frames)
    out = ToolBox(data).call("timeseries", {"driver": "v2", "scene_id": "dev-mid-00007", "t_from": 0.3, "t_to": 0.5,
                                            "step": 0.1, "purpose": "x"}, "c1")
    assert [r["accel"] for r in out["rows"]] == [-10.0, -10.0, -10.0]
    summary = ToolBox(data).call("scene_summary", {"driver": "v2", "scene_id": "dev-mid-00007", "purpose": "x"}, "c2")
    assert summary["hardest_brake"]["accel"] == -10.0 and summary["end"]["speed"] == 11.0


def test_plan_at_and_compare_drivers(tmp_path):
    data = tmp_path / "data"
    for drv in ("v1", "v2"):
        _write_ep(data, _failed("dev-mid-00001", "dev", 1, "앞차 추돌", driver=drv))
    box = ToolBox(data)
    plan = box.call("plan_at", {"driver": "v2", "scene_id": "dev-mid-00001", "t": 1.0, "purpose": "x"}, "c1")
    assert plan["has_plan"] is True and len(plan["points"]) <= 20 and plan["points"][-1][0] > 15.0
    cmp = box.call("compare_drivers", {"scene_id": "dev-mid-00001", "purpose": "x"}, "c2")
    assert set(cmp["results"]) == {"v1", "v2"} and cmp["results"]["v1"]["failure_kind"] == "앞차 추돌"


def test_list_failures_counts_and_lists(tmp_path):
    data = tmp_path / "data"
    for i in range(3):
        _write_ep(data, _failed(f"dev-mid-0000{i}", "dev", i, "앞차 추돌"))
    _write_ep(data, _failed("dev-mid-00009", "dev", 9, "측면 충돌"))
    box = ToolBox(data)
    out = box.call("list_failures", {"driver": "v2", "suite": "pg", "kind": "앞차 추돌", "purpose": "x"}, "c1")
    assert out["n_dev_scenes"] == 4 and out["n_failures"] == 3 and len(out["scenes"]) == 3
    assert out["by_block"] == {"S": 3} and out["truncated"] is False
    allk = box.call("list_failures", {"driver": "v2", "suite": "pg", "kind": "", "purpose": "x"}, "c2")
    assert allk["by_kind"] == {"앞차 추돌": 3, "측면 충돌": 1}


@pytest.mark.metadrive
def test_ego_size_matches_metadrive():
    from metadrive.component.vehicle.vehicle_type import DefaultVehicle

    assert EGO_SIZE == (DefaultVehicle.DEFAULT_LENGTH, DefaultVehicle.DEFAULT_WIDTH)


def test_internal_type_error_is_not_an_input_error(tmp_path, monkeypatch):  # 사소 항목
    import avp.agent.tools as tools

    data = tmp_path / "data"
    _write_ep(data, _failed("dev-mid-00001", "dev", 1, "앞차 추돌"))
    box = ToolBox(data)
    with pytest.raises(ToolError, match="입력이 맞지 않음"):
        box.call("scene_summary", {"driver": "v2", "scene_id": "dev-mid-00001", "extra": 1, "purpose": "x"}, "c1")

    def bug(path):
        raise TypeError("도구 내부 버그")

    monkeypatch.setattr(tools, "_full", bug)
    with pytest.raises(TypeError):
        box.call("scene_summary", {"driver": "v2", "scene_id": "dev-mid-00001", "purpose": "x"}, "c2")


def test_clipped_time_is_flagged(tmp_path):  # 사소 항목: 시각을 장면 길이로 자른 것도 표시
    data = tmp_path / "data"
    _write_ep(data, _failed("dev-mid-00001", "dev", 1, "앞차 추돌", n=100))
    box = ToolBox(data)
    ts = box.call("timeseries", {"driver": "v2", "scene_id": "dev-mid-00001", "t_from": -5, "t_to": 1e6, "step": 0.5,
                                 "purpose": "x"}, "c1")
    assert ts["truncated"] is False and ts["clipped"] is True
    ok = box.call("timeseries", {"driver": "v2", "scene_id": "dev-mid-00001", "t_from": 1, "t_to": 2, "step": 0.5,
                                 "purpose": "x"}, "c2")
    assert ok["clipped"] is False
    sur = box.call("surroundings", {"driver": "v2", "scene_id": "dev-mid-00001", "t": 99, "purpose": "x"}, "c3")
    assert sur["clipped"] is True and sur["t"] == 9.9
    plan = box.call("plan_at", {"driver": "v2", "scene_id": "dev-mid-00001", "t": 1.0, "purpose": "x"}, "c4")
    assert plan["clipped"] is False


def _braking_scene(data: Path, sid: str = "dev-mid-00007") -> None:
    """0.0·0.1초는 계획, 0.2초부터 앞의 물체 5번에 막혀 비상 감속, 마지막 프레임(끝 상태)은 판단 없음."""
    from avp.frames import MODE_BLOCKED, MODE_PLAN

    frames = []
    for i in range(5):
        me = Ego(x=float(i), y=0.0, heading=0.0, speed=1.0, steer=0.0, throttle=-0.37 if i >= 3 else 0.1)
        block = Agent(5, 8.0, 0.5, 0.0, 4.5, 1.85, 0.0)
        mode = None if i == 4 else (MODE_PLAN if i < 2 else MODE_BLOCKED)
        frames.append(Frame(t=round(i * 0.1, 1), ego=me, others=(block,), plan=tuple((i + j, 0.0) for j in range(20)),
                            mode=mode, blockers=(5,) if mode == MODE_BLOCKED else None))
    _custom(data, frames, sid=sid)


def test_tools_tell_why_the_driver_braked(tmp_path):  # 12-09 사전 점검: 비상 감속의 '계획'을 고른 계획으로 오독
    data = tmp_path / "data"
    _braking_scene(data)
    box = ToolBox(data)
    rows = box.call("timeseries", {"driver": "v2", "scene_id": "dev-mid-00007", "t_from": 0, "t_to": 0.4, "step": 0.1,
                                   "purpose": "x"}, "c1")["rows"]
    assert [r["decision"] for r in rows] == ["계획", "계획", "비상 감속: 막힘", "비상 감속: 막힘", None]
    assert rows[2]["blocked_by"] == [5] and "blocked_by" not in rows[0]
    plan = box.call("plan_at", {"driver": "v2", "scene_id": "dev-mid-00007", "t": 0.3, "purpose": "x"}, "c2")
    assert plan["decision"] == "비상 감속: 모든 후보가 다른 물체에 막힘"
    assert "기준 경로" in plan["plan_kind"] and "고른 후보가 아님" in plan["plan_kind"]
    assert plan["blocked_by"][0]["id"] == 5 and plan["blocked_by"][0]["ahead_m"] == pytest.approx(5.0)
    ok = box.call("plan_at", {"driver": "v2", "scene_id": "dev-mid-00007", "t": 0.1, "purpose": "x"}, "c3")
    assert ok["plan_kind"] == "고른 후보 궤적" and "blocked_by" not in ok
    s = box.call("scene_summary", {"driver": "v2", "scene_id": "dev-mid-00007", "purpose": "x"}, "c4")
    assert s["decisions"] == {"계획": 2, "비상 감속: 막힘": 2} and s["first_emergency_t"] == 0.2


def test_tools_without_decision_records_stay_as_before(tmp_path):  # 판단을 기록하지 않는 운전자·옛 결과 파일
    data = tmp_path / "data"
    _write_ep(data, _failed("dev-mid-00001", "dev", 1, "앞차 추돌", driver="v1"))
    box = ToolBox(data)
    row = box.call("timeseries", {"driver": "v1", "scene_id": "dev-mid-00001", "t_from": 0, "t_to": 0.2, "step": 0.1,
                                  "purpose": "x"}, "c1")["rows"][0]
    assert "decision" not in row
    plan = box.call("plan_at", {"driver": "v1", "scene_id": "dev-mid-00001", "t": 0.1, "purpose": "x"}, "c2")
    assert "decision" not in plan and "plan_kind" not in plan
    assert "decisions" not in box.call("scene_summary", {"driver": "v1", "scene_id": "dev-mid-00001", "purpose": "x"}, "c3")


def test_compare_drivers_shows_earlier_versions_of_the_same_driver(tmp_path):  # 'v1 = 이전 판' 착각·근거 없는 '회귀'
    data = tmp_path / "data"
    _write_ep(data, _failed("dev-mid-00001", "dev", 1, "앞차 추돌"))
    old = _episode("dev-mid-00001", "dev", "mid", 1, "v2", 30, 2, "arrived")
    write_gz_json(episode_to_json(replace(old, meta=replace(old.meta, driver_version="1.0.0"))),
                  data / "archive" / "v2-1.0.0" / "runs" / "v2" / "dev-mid-00001.json.gz")
    out = ToolBox(data).call("compare_drivers", {"scene_id": "dev-mid-00001", "purpose": "x"}, "c1")
    assert out["earlier_versions"]["v2 1.0.0"]["outcome"] == "arrived"
    assert set(out["results"]) == {"v2"}
