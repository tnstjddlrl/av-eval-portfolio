"""회귀 시험(NRT): 개발용 일부 장면 결과를 커밋된 기준값과 비교."""
from avp.nrt import compare, load_baseline

BASE = {"v2": {"n": 30, "arrived": 20, "crash": 5, "out_of_road": 3, "timeout": 2, "route_completion_mean": 0.85}}


def test_same_numbers_pass():
    assert compare(BASE, BASE) == []


def test_within_tolerance_passes():  # Review Focus 5: 플랫폼 차이로 조금 다른 것은 통과
    cur = {"v2": {**BASE["v2"], "arrived": 18, "crash": 7, "route_completion_mean": 0.83}}
    assert compare(cur, BASE) == []


def test_arrival_drop_beyond_tolerance_fails_with_korean_message():
    cur = {"v2": {**BASE["v2"], "arrived": 17}}
    probs = compare(cur, BASE)
    assert probs == ["v2 도착 20 → 17 (허용 ±2)"]


def test_crash_or_offroad_rise_and_completion_drop_fail():
    cur = {"v2": {**BASE["v2"], "crash": 8, "out_of_road": 6, "route_completion_mean": 0.80}}
    probs = compare(cur, BASE)
    assert len(probs) == 3 and any("충돌" in p for p in probs) and any("완주율" in p for p in probs)


def test_missing_driver_fails():
    assert compare({}, BASE) == ["v2 결과 없음 (기준값에는 있음)"]


def test_improvement_is_not_a_failure():
    cur = {"v2": {**BASE["v2"], "arrived": 26, "crash": 1}}
    assert compare(cur, BASE) == []


def test_different_scene_count_is_a_problem():
    cur = {"v2": {**BASE["v2"], "n": 20}}
    assert compare(cur, BASE) == ["v2 장면 수 30 → 20 (같아야 비교 가능)"]


def test_cli_exit_code_and_update(tmp_path, capsys):
    import json
    from unittest.mock import patch

    from avp.__main__ import main

    base = tmp_path / "baseline.json"
    base.write_text(json.dumps(BASE), "utf-8")
    worse = {"v2": {**BASE["v2"], "arrived": 10}}
    with patch("avp.nrt.run_nrt", return_value=worse):
        assert main(["nrt", "--baseline", str(base)]) == 1
        assert "v2 도착 20 → 10" in capsys.readouterr().out
        assert main(["nrt", "--baseline", str(base), "--update"]) == 0
    assert json.loads(base.read_text("utf-8")) == worse
    with patch("avp.nrt.run_nrt", return_value=worse):
        assert main(["nrt", "--baseline", str(base)]) == 0


def test_baseline_has_real_sample_for_each_driver():
    b = load_baseline()
    assert b["v1-real"]["n"] == 6 and b["v2-real"]["n"] == 6


def test_run_nrt_adds_real_keys(monkeypatch):
    import avp.nrt as nrt

    monkeypatch.setattr("avp.runner.run_suite", lambda *a, **k: [])
    monkeypatch.setattr("avp.runner.run_real_suite", lambda *a, **k: [])
    out = nrt.run_nrt(drivers=("v1",), real=True)
    assert set(out) == {"v1", "v1-real"}
