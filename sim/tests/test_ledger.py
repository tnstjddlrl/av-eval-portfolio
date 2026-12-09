"""실행·데이터 원장(SQLite): 기록, 결과 파일로 재구성, 계보 (결정 기록 0010)."""
from dataclasses import replace
from pathlib import Path

import pytest

from avp.fixtures import _episode
from avp.frames import episode_to_json, read_gz_json, write_gz_json
from avp.ledger import connect, dataset_for, import_existing, lineage, list_runs, record_run


def _write(data: Path, driver: str, split: str, density: str, seed: int, commit: str) -> Path:
    real = density == "real"
    sid = f"{split}-real-{seed:05d}" if real else f"{split}-{density}-{seed:05d}"
    ep = _episode(sid, split, density, seed, "v2" if driver == "human" else driver, 20, 1, "arrived", real=real)
    meta = replace(ep.meta, driver=driver, code_commit=commit,
                   driver_version="nuscenes-log" if driver == "human" else ep.meta.driver_version)
    if driver == "v2":
        meta = replace(meta, driver_version="1.0.0")
    path = data / "runs" / driver / f"{sid}.json.gz"
    write_gz_json(episode_to_json(replace(ep, meta=meta)), path)
    return path


def _data(tmp_path: Path, rows) -> Path:
    """rows: (운전자, 분할, 교통량 또는 'real', 시드, 커밋) — 합성 결과 파일을 tmp_path/data/runs에 쓴다."""
    data = tmp_path / "data"
    for driver, split, density, seed, commit in rows:
        _write(data, driver, split, density, seed, commit)
    return data


def test_schema_and_recorded_run(tmp_path):
    data = _data(tmp_path, [("v2", "test", "mid", 10000, "abc1234"), ("v2", "test", "mid", 10001, "abc1234")])
    conn = connect(data / "ledger.sqlite")
    rid = record_run(conn, origin="recorded", command="run --driver v2 --split test",
                     started_at="2026-12-02T00:00:00+00:00", finished_at="2026-12-02T00:01:00+00:00",
                     episode_paths=sorted(data.glob("runs/v2/*.json.gz")), data_dir=data)
    run = list_runs(conn)[0]
    assert (run["id"], run["origin"], run["driver_version"], run["code_commit"], run["episodes"]) == \
        (rid, "recorded", "1.0.0", "abc1234", 2)
    assert run["scene_set"] == "시험용 합성 장면 2개 (교통량 중간)"
    assert conn.execute("select value from meta where key='schema_version'").fetchone()[0] == "2"


def test_mixed_files_are_not_one_run(tmp_path):
    data = _data(tmp_path, [("v2", "test", "mid", 10000, "abc1234"), ("v2", "test", "mid", 10001, "def5678")])
    with pytest.raises(ValueError, match="같아야 합니다"):
        record_run(connect(data / "ledger.sqlite"), origin="recorded", command=None, started_at="t", finished_at="t",
                   episode_paths=sorted(data.glob("runs/v2/*.json.gz")), data_dir=data)


def test_import_is_idempotent(tmp_path):  # Review Focus 2
    data = _data(tmp_path, [("v1", "dev", "low", 0, "abc1234"), ("v2", "dev", "low", 0, "abc1234"),
                            ("v2", "dev", "low", 1, "def5678")])
    conn = connect(data / "ledger.sqlite")
    assert len(import_existing(conn, data)) == 3  # (v1, abc) · (v2, abc) · (v2, def)
    assert import_existing(conn, data) == []
    assert {r["origin"] for r in list_runs(conn)} == {"reconstructed"}


def test_real_dataset_records_selection_and_list_hash(tmp_path):
    data = _data(tmp_path, [("v2", "test", "real", 103, "abc1234")])
    (data / "nuscenes/test").mkdir(parents=True)
    (data / "nuscenes/test/selection.json").write_text('{"rule": "nuScenes 공식 val 전부(이름순)"}', "utf-8")
    (data / "nuscenes/test/scenes.json").write_text('{"scenes": []}', "utf-8")
    ds = dataset_for(read_gz_json(next(data.glob("runs/v2/*.json.gz")))["meta"], data)
    assert ds["kind"] == "nuscenes" and ds["detail"]["rule"] == "nuScenes 공식 val 전부(이름순)"
    assert ds["id"].startswith("ds-nuscenes-test-") and len(ds["detail"]["scenes_json_sha256"]) == 64


def _rewrite(data: Path, driver: str, scene_id: str, commit: str) -> None:
    """그 결과 파일의 meta 커밋만 바꿔 다시 쓴다(한 장면만 새 커밋으로 다시 돌린 셈 — 지문도 바뀜)."""
    path = data / "runs" / driver / f"{scene_id}.json.gz"
    d = read_gz_json(path)
    d["meta"]["code_commit"] = commit
    write_gz_json(d, path)


def test_lineage_lists_every_contributing_run(tmp_path):  # Review Focus 1
    data = _data(tmp_path, [("v2", "test", "mid", 10000, "abc1234"), ("v2", "test", "mid", 10001, "abc1234")])
    conn = connect(data / "ledger.sqlite")
    import_existing(conn, data)
    _rewrite(data, "v2", "test-mid-10001", commit="def5678")
    import_existing(conn, data)
    lin = lineage(conn, data)
    g = lin["groups"]["v2|test|mid"]
    assert sorted(x["episodes"] for x in g) == [1, 1] and len({x["run"] for x in g}) == 2
    assert lin["groups"]["v2|test|all"] == g
    assert {lin["runs"][str(x["run"])]["code_commit"] for x in g} == {"abc1234", "def5678"}


def test_lineage_counts_unrecorded_files(tmp_path):  # Review Focus 2
    data = _data(tmp_path, [("v1", "dev", "low", 0, "abc1234")])
    conn = connect(data / "ledger.sqlite")
    lin = lineage(conn, data)
    assert lin["unrecorded"] == 1 and lin["groups"] == {}
    assert lin["schema"] == "avp.lineage/1"


def test_lineage_resolves_shared_fingerprint_to_newest_run(tmp_path):  # 같은 바이트 결과를 다시 기록한 경우
    data = _data(tmp_path, [("reference", "dev", "low", 0, "abc1234")])
    conn = connect(data / "ledger.sqlite")
    paths = sorted(data.glob("runs/reference/*.json.gz"))
    first = record_run(conn, origin="recorded", command="a", started_at="t1", finished_at="t1", episode_paths=paths, data_dir=data)
    second = record_run(conn, origin="recorded", command="b", started_at="t2", finished_at="t2", episode_paths=paths, data_dir=data)
    assert second > first
    assert lineage(conn, data)["groups"]["reference|dev|low"] == [{"run": second, "episodes": 1}]


def test_run_is_recorded_only_after_success(tmp_path, monkeypatch):  # Review Focus 5
    from avp import __main__ as cli

    def boom(*a, **k):
        raise RuntimeError("MetaDrive 예외")

    monkeypatch.setattr("avp.runner.run_suite", boom)
    with pytest.raises(RuntimeError):
        cli.main(["run", "--driver", "v1", "--split", "dev", "--density", "low", "--limit", "1", "--out", str(tmp_path)])
    assert not (tmp_path / "ledger.sqlite").exists() or list_runs(connect(tmp_path / "ledger.sqlite")) == []


def test_run_command_records_a_run(tmp_path, monkeypatch, capsys):
    from avp import __main__ as cli

    data = _data(tmp_path, [("v1", "dev", "low", 0, "abc1234")])
    paths = sorted(data.glob("runs/v1/*.json.gz"))
    monkeypatch.setattr("avp.runner.run_suite", lambda *a, **k: paths)  # 실제 실행 대신 이미 쓴 결과
    cli.main(["run", "--driver", "v1", "--split", "dev", "--density", "low", "--limit", "1", "--out", str(data)])
    assert "원장 기록: 실행 #1 (1개 장면)" in capsys.readouterr().out
    run = list_runs(connect(data / "ledger.sqlite"))[0]
    assert run["origin"] == "recorded" and "--driver v1" in run["command"] and run["started_at"] <= run["finished_at"]


def test_ledger_import_and_runs_commands(tmp_path, capsys):
    from avp import __main__ as cli

    data = _data(tmp_path, [("v1", "dev", "low", 0, "abc1234"), ("v2", "dev", "low", 0, "abc1234")])
    cli.main(["ledger", "import", "--data", str(data)])
    assert "재구성한 실행 2개 (원장 도입 전 결과)" in capsys.readouterr().out
    cli.main(["ledger", "runs", "--data", str(data)])
    out = capsys.readouterr().out
    assert "v1@1.0.0" in out and "재구성" in out and "abc1234" in out


@pytest.mark.metadrive
def test_suite_stamps_one_commit_for_the_whole_run(tmp_path, monkeypatch):  # 최종 검토 Important 1
    import avp.runner as runner

    seq = iter(["aaa1111", "bbb2222", "ccc3333", "ddd4444"])
    monkeypatch.setattr(runner, "code_version", lambda: next(seq))
    paths = runner.run_suite("v1", "dev", ["low"], tmp_path, workers=1, limit=2)
    assert {read_gz_json(p)["meta"]["code_commit"] for p in paths} == {"aaa1111"}


def test_real_run_dataset_comes_from_real_dir(tmp_path):  # 최종 검토 Important 2
    import json

    data = _data(tmp_path, [("v2", "dev", "real", 61, "abc1234")])
    real_dir = tmp_path / "elsewhere"
    (real_dir / "dev").mkdir(parents=True)
    (real_dir / "dev/selection.json").write_text('{"rule": "규칙 X"}', "utf-8")
    (real_dir / "dev/scenes.json").write_text('{"scenes": [1]}', "utf-8")
    conn = connect(data / "ledger.sqlite")
    record_run(conn, origin="recorded", command=None, started_at="t", finished_at="t",
               episode_paths=sorted(data.glob("runs/v2/*.json.gz")), data_dir=data, real_dir=real_dir)
    ds = conn.execute("SELECT * FROM datasets").fetchone()
    assert json.loads(ds["detail"])["rule"] == "규칙 X" and not ds["id"].endswith("unknown")


def test_lineage_export_has_no_command_line(tmp_path):  # 최종 검토: 로컬 경로·계정명이 공개 묶음에 실리지 않게
    data = _data(tmp_path, [("v1", "dev", "low", 0, "abc1234")])
    conn = connect(data / "ledger.sqlite")
    record_run(conn, origin="recorded", command="python -m avp run --out /Users/someone/data", started_at="t",
               finished_at="t", episode_paths=sorted(data.glob("runs/v1/*.json.gz")), data_dir=data)
    lin = lineage(conn, data)
    assert all("command" not in r for r in lin["runs"].values()) and "/Users/" not in str(lin)


def _write_model(data: Path, seed: int, model: str, train_data: str = "td-1") -> Path:
    """학습 모델 운전자(e2e) 결과 파일 — meta에 모델 id와 학습 데이터 id가 있다."""
    sid = f"dev-low-{seed:05d}"
    ep = _episode(sid, "dev", "low", seed, "v2", 20, 1, "arrived")
    meta = replace(ep.meta, driver="e2e", driver_version="1.0.0-dev", code_commit="abc1234", model=model,
                   train_data=train_data)
    path = data / "runs" / "e2e" / f"{sid}.json.gz"
    write_gz_json(episode_to_json(replace(ep, meta=meta)), path)
    return path


def test_model_and_training_data_are_part_of_the_run(tmp_path):  # 최종 검토(작업 11) Important 3
    data = tmp_path / "data"
    _write_model(data, 0, "r1.onnx@aaaaaaaaaaaa")
    _write_model(data, 1, "r2.onnx@bbbbbbbbbbbb", "td-2")
    _write(data, "v2", "dev", "low", 0, "abc1234")
    conn = connect(data / "ledger.sqlite")
    assert len(import_existing(conn, data)) == 3  # 같은 버전·커밋이라도 모델이 다르면 다른 실행
    runs = {(r["driver"], r["model"]): r for r in list_runs(conn)}
    assert runs[("e2e", "r1.onnx@aaaaaaaaaaaa")]["train_data"] == "td-1"
    assert runs[("v2", None)]["train_data"] is None
    lin = lineage(conn, data)["runs"]
    e2e = sorted((r["model"], r["train_data"]) for r in lin.values() if r["driver"] == "e2e")
    assert e2e == [("r1.onnx@aaaaaaaaaaaa", "td-1"), ("r2.onnx@bbbbbbbbbbbb", "td-2")]
    assert all("model" not in r and "train_data" not in r for r in lin.values() if r["driver"] == "v2")


def test_old_ledger_gains_model_columns_and_import_fills_them(tmp_path):
    """스키마 1 원장(모델 칸 없음)에 이미 기록된 e2e 실행 → connect가 칸을 더하고, import가 결과 파일 meta로 채운다."""
    import sqlite3

    data = tmp_path / "data"
    path = _write_model(data, 0, "e2e-1.0.0.onnx@4afd9ce0c2cb", "4159a1be2298")
    conn = connect(data / "ledger.sqlite")
    rid = record_run(conn, origin="recorded", command=None, started_at="t", finished_at="t", episode_paths=[path],
                     data_dir=data)
    conn.execute("UPDATE runs SET model = NULL, train_data = NULL")  # 스키마 1 시절 기록처럼
    conn.commit()
    conn.close()
    old = sqlite3.connect(data / "ledger.sqlite")  # 칸 자체가 없는 옛 원장으로 되돌린다
    old.executescript("ALTER TABLE runs DROP COLUMN model; ALTER TABLE runs DROP COLUMN train_data;"
                      "UPDATE meta SET value = '1' WHERE key = 'schema_version';")
    old.close()
    conn = connect(data / "ledger.sqlite")
    assert conn.execute("select value from meta where key='schema_version'").fetchone()[0] == "2"
    assert import_existing(conn, data) == []  # 새 실행은 만들지 않고
    run = {r["id"]: r for r in list_runs(conn)}[rid]
    assert (run["model"], run["train_data"]) == ("e2e-1.0.0.onnx@4afd9ce0c2cb", "4159a1be2298")  # 빈 칸만 채운다


def _write_side_crash(data: Path) -> Path:
    """중심은 옆 차로 차가 더 가깝지만 실제로 닿은 것은 뒤차인, 옛 규칙으로 '측면 충돌'이라 적힌 결과 파일."""
    from avp.frames import Agent, Ego, Episode, Frame

    ep = _episode("test-mid-10000", "test", "mid", 10000, "v2", 3, 0, "crash_vehicle")
    me = Ego(x=0.0, y=0.0, heading=0.0, speed=0.0, steer=0.0, throttle=-0.37)
    others = (Agent(1, 0.5, 3.4, 0, 4.5, 1.85, 0.0), Agent(2, -4.5, 0.3, 0, 4.5, 1.85, 6.0))
    frames = ep.frames[:-1] + (Frame(t=ep.frames[-1].t, ego=me, others=others, plan=None),)
    ep = Episode(meta=replace(ep.meta, driver_version="1.1.0"), frames=frames, outcome="crash_vehicle",
                 metrics=ep.metrics, failure={"kind": "측면 충돌", "block": "S"})
    path = data / "runs" / "v2" / "test-mid-10000.json.gz"
    write_gz_json(episode_to_json(ep), path)
    return path


def test_relabel_keeps_the_run_lineage(tmp_path):  # 결정 기록 0017: 다시 분류해도 계보는 원래 실행으로
    from avp.ledger import relabel

    data = tmp_path / "data"
    path = _write_side_crash(data)
    conn = connect(data / "ledger.sqlite")
    run = record_run(conn, origin="recorded", command="run", started_at="t1", finished_at="t1", episode_paths=[path],
                     data_dir=data)
    before = path.read_bytes()
    plan = relabel(conn, data, at="2026-12-09", command="relabel", apply=False)
    assert [(c["file"], c["old_kind"], c["new_kind"]) for c in plan] == [("runs/v2/test-mid-10000.json.gz", "측면 충돌", "후방 추돌")]
    assert path.read_bytes() == before  # 미리 보기는 파일을 건드리지 않음
    done = relabel(conn, data, at="2026-12-09", command="relabel", apply=True)
    ep = read_gz_json(path)
    assert ep["failure"] == {"kind": "후방 추돌", "block": "S"} and len(done) == 1
    lin = lineage(conn, data)
    assert lin["unrecorded"] == 0 and lin["groups"]["v2|test|mid"] == [{"run": run, "episodes": 1}]
    assert lin["relabeled"] == 1
    row = conn.execute("SELECT old_kind, new_kind, rule FROM relabels").fetchone()
    assert (row[0], row[1]) == ("측면 충돌", "후방 추돌") and "0017" in row[2]
    assert relabel(conn, data, at="2026-12-10", command="relabel", apply=True) == []  # 다시 돌려도 그대로


def test_relabel_command_previews_then_applies(tmp_path, capsys):
    from avp import __main__ as cli

    data = tmp_path / "data"
    path = _write_side_crash(data)
    cli.main(["ledger", "import", "--data", str(data)])
    capsys.readouterr()
    cli.main(["relabel", "--data", str(data)])
    out = capsys.readouterr().out
    assert "v2 시험용: 측면 충돌 → 후방 추돌 1" in out and "미리 보기" in out
    assert read_gz_json(path)["failure"]["kind"] == "측면 충돌"
    cli.main(["relabel", "--data", str(data), "--apply"])
    assert "다시 쓴 결과 파일 1개" in capsys.readouterr().out
    assert read_gz_json(path)["failure"]["kind"] == "후방 추돌"


def test_relabel_map_blocked_from_the_map_check(tmp_path):  # 결정 기록 0018: 지도 검사 결과로 이탈을 지도 결함으로
    import json

    from avp.failure import MAP_BLOCKED
    from avp.ledger import relabel

    data = tmp_path / "data"
    ep = _episode("dev-mid-00028", "dev", "mid", 28, "v1", 3, 0, "out_of_road")
    ep = replace(ep, failure={"kind": "직선에서 실선 침범·이탈", "block": "r"})
    path = data / "runs" / "v1" / "dev-mid-00028.json.gz"
    write_gz_json(episode_to_json(ep), path)
    conn = connect(data / "ledger.sqlite")
    run = record_run(conn, origin="recorded", command="run", started_at="t1", finished_at="t1", episode_paths=[path],
                     data_dir=data)
    calls = []

    def end_segment(split, seed, x, y, heading):
        calls.append((split, seed))
        return ("3r0_0_", "3r0_1_")

    assert relabel(conn, data, at="t2", command="relabel", apply=True, end_segment=end_segment) == []  # 지도 검사 없음
    assert calls == []
    (data / "mapcheck").mkdir()
    (data / "mapcheck" / "dev.json").write_text(json.dumps({"split": "dev", "blocked": {"28": [["3r0_0_", "3r0_1_"]]}}))
    done = relabel(conn, data, at="t2", command="relabel", apply=True, end_segment=end_segment)
    assert [(c["old_kind"], c["new_kind"]) for c in done] == [("직선에서 실선 침범·이탈", MAP_BLOCKED)]
    assert read_gz_json(path)["failure"] == {"kind": MAP_BLOCKED, "block": "r"} and calls == [("dev", 28)]
    assert "0018" in conn.execute("SELECT rule FROM relabels").fetchone()[0]
    assert lineage(conn, data)["groups"]["v1|dev|mid"] == [{"run": run, "episodes": 1}]
    assert relabel(conn, data, at="t3", command="relabel", apply=True, end_segment=end_segment) == []
