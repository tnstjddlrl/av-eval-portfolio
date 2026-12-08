"""버전 확정 관문(avp.gate): 새 판의 개발용 결과가 이전 판보다 나쁘지 않은지 — 결과를 보기 전에 정한 기준(결정 기록 0016)."""
import pytest

from avp.frames import write_gz_json
from avp.gate import compare, load_runs, main


def _write(d, sid, density, outcome, rc, version="1.0.0"):
    write_gz_json({"meta": {"scene_id": sid, "split": "dev", "density": density, "driver": "v2", "driver_version": version},
                   "outcome": outcome, "metrics": {"route_completion": rc}}, d / f"{sid}.json.gz")


def _runs(tmp_path, name, rows, version):
    d = tmp_path / name
    d.mkdir()
    for sid, density, outcome, rc in rows:
        _write(d, sid, density, outcome, rc, version)
    write_gz_json({"meta": {"scene_id": "test-low-10000", "split": "test", "density": "low", "driver": "v2",
                            "driver_version": version}, "outcome": "crash_vehicle",
                   "metrics": {"route_completion": 0.0}}, d / "test-low-10000.json.gz")  # 시험용은 보지 않는다
    return d


OLD = [("dev-low-00000", "low", "arrived", 1.0), ("dev-low-00001", "low", "crash_vehicle", 0.5),
       ("dev-real-00001", "real", "arrived", 0.9), ("dev-real-00002", "real", "timeout", 0.6)]


def test_load_runs_reads_dev_only_and_splits_synthetic_and_real(tmp_path):
    runs = load_runs(_runs(tmp_path, "old", OLD, "1.0.0"))
    assert set(runs) == {r[0] for r in OLD}
    assert runs["dev-low-00001"] == {"suite": "합성", "crash": True, "rc": 0.5, "version": "1.0.0"}
    assert runs["dev-real-00002"]["suite"] == "실제" and runs["dev-real-00002"]["crash"] is False


def test_passes_when_not_worse(tmp_path):
    old = load_runs(_runs(tmp_path, "old", OLD, "1.0.0"))
    new = load_runs(_runs(tmp_path, "new", [("dev-low-00000", "low", "arrived", 1.0), ("dev-low-00001", "low", "arrived", 0.99),
                                           ("dev-real-00001", "real", "arrived", 0.9), ("dev-real-00002", "real", "timeout", 0.595)],
                          "1.1.0"))
    ok, lines = compare(old, new)
    assert ok, lines  # 실제 완주율 −0.25%p는 허용 오차(1%p) 안
    assert any("합성" in x and "통과" in x for x in lines) and any("실제" in x and "통과" in x for x in lines)


@pytest.mark.parametrize("change, why", [
    (("dev-low-00000", "low", "crash_object", 1.0), "충돌"),  # 충돌이 하나라도 늘면
    (("dev-real-00001", "real", "timeout", 0.85), "완주율"),  # 실제 완주율 −2.5%p
])
def test_fails_when_crashes_grow_or_completion_drops(tmp_path, change, why):
    rows = [change if r[0] == change[0] else r for r in OLD]
    ok, lines = compare(load_runs(_runs(tmp_path, "old", OLD, "1.0.0")), load_runs(_runs(tmp_path, "new", rows, "1.1.0")))
    assert not ok and any("미달" in x and why in x for x in lines), lines


def test_fails_when_scenes_are_missing(tmp_path):  # 장면이 빠지면 평균이 말없이 달라진다
    ok, lines = compare(load_runs(_runs(tmp_path, "old", OLD, "1.0.0")), load_runs(_runs(tmp_path, "new", OLD[:3], "1.1.0")))
    assert not ok and any("dev-real-00002" in x for x in lines)


def test_main_exit_codes(tmp_path, capsys):
    old = _runs(tmp_path, "old", OLD, "1.0.0")
    assert main([str(old), str(_runs(tmp_path, "same", OLD, "1.1.0"))]) == 0
    assert main([str(old), str(_runs(tmp_path, "short", OLD[:1], "1.1.0"))]) == 3
    assert "미달" in capsys.readouterr().out
