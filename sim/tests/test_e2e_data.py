"""E2E 데이터 파일 형식과 시험용 거부 (MetaDrive 불필요)."""
import json

import numpy as np
import pytest

from avp.e2e.shards import bundle_id, read_shard, write_shard


def _rows(n=3, seed=0):
    rng = np.random.default_rng(seed)
    return {
        "img": rng.integers(0, 255, size=(n, 64, 160, 3), dtype=np.uint8),
        "speed": rng.random(n).astype(np.float32),
        "cmd": np.array([0, 1, 3][:n], dtype=np.uint8),
        "wp": rng.random((n, 6, 2)).astype(np.float32),
        "k": np.arange(n, dtype=np.int32),
    }


def test_shard_roundtrip_and_bundle_id(tmp_path):
    rows, meta = _rows(), {"scene_id": "dev-mid-00001", "split": "dev", "tag": "bc"}
    write_shard(tmp_path / "a.npz", rows, meta)
    got, gmeta = read_shard(tmp_path / "a.npz")
    assert gmeta == meta
    for k, v in rows.items():
        assert np.array_equal(got[k], v) and got[k].dtype == v.dtype
    write_shard(tmp_path / "b.npz", _rows(seed=1), {**meta, "scene_id": "dev-mid-00002"})
    first = bundle_id(tmp_path)
    assert len(first) == 12 and bundle_id(tmp_path) == first
    write_shard(tmp_path / "b.npz", _rows(seed=2), {**meta, "scene_id": "dev-mid-00002"})
    assert bundle_id(tmp_path) != first


def test_shard_rejects_bad_shapes(tmp_path):
    rows = _rows()
    rows["wp"] = rows["wp"][:, :5]
    with pytest.raises(ValueError):
        write_shard(tmp_path / "x.npz", rows, {"split": "dev"})


def test_collect_refuses_test_split(tmp_path):  # Review Focus 2
    from avp.e2e.collect import collect, collect_real

    with pytest.raises(ValueError, match="시험용"):
        collect("test", [10000], ["mid"], tmp_path, tag="bc")
    with pytest.raises(ValueError, match="시험용"):
        collect("dev", [10000], ["mid"], tmp_path, tag="bc")  # 시험용 시드
    with pytest.raises(ValueError, match="시험용"):
        collect_real("test", [{"number": 1, "index": 0, "steps": 10, "name": "x"}], tmp_path, tmp_path, tag="bc")


def test_cli_collect_refuses_test_and_parses_seeds(tmp_path, capsys):
    from avp.__main__ import _parse_seeds, main

    assert _parse_seeds("0-3,7") == [0, 1, 2, 3, 7]
    assert main(["e2e", "collect", "--split", "test", "--out", str(tmp_path)]) == 1
    assert main(["e2e", "collect", "--seeds", "10000", "--out", str(tmp_path)]) == 1
    assert "시험용" in capsys.readouterr().err


def test_write_shard_leaves_no_partial_file_on_failure(tmp_path, monkeypatch):  # 긴 수집이 끊겨도 깨진 파일 없음
    import avp.e2e.shards as shards

    def boom(f, **kw):
        f.write(b"partial")
        raise OSError("disk")

    monkeypatch.setattr(shards.np, "savez_compressed", boom)
    with pytest.raises(OSError):
        write_shard(tmp_path / "dev-low-00000-bc.npz", _rows(), {"scene_id": "dev-low-00000", "split": "dev"})
    assert list(tmp_path.iterdir()) == []


def test_collect_resume_skips_scenes_with_valid_files(tmp_path, monkeypatch):
    import avp.e2e.collect as col

    seen = []
    monkeypatch.setattr(col, "_pool_map", lambda jobs, workers: seen.extend(jobs) or
                        [str(tmp_path / f"dev-low-{j[1][1]:05d}-bc.npz") for j in jobs])
    monkeypatch.setattr(col, "_code_commit", lambda: "abc1234")
    write_shard(tmp_path / "dev-low-00001-bc.npz", _rows(), _meta("dev-low-00001"))
    (tmp_path / "dev-low-00002-bc.npz").write_bytes(b"broken")  # 깨진 파일은 다시 모은다
    paths = col.collect("dev", [0, 1, 2], ["low"], tmp_path, tag="bc", resume=True)
    assert [j[1] for j in seen] == [("low", 0), ("low", 2)]
    assert sorted(paths) == sorted(str(tmp_path / f"dev-low-{s:05d}-bc.npz") for s in (0, 1, 2))
    seen.clear()
    col.collect("dev", [0, 1, 2], ["low"], tmp_path, tag="bc")
    assert len(seen) == 3  # resume 없이는 전부


def _meta(sid, **kw):
    base = {"scene_id": sid, "split": "dev", "tag": "bc", "every": 2, "noise": 0.0, "beta": 1.0, "student": None,
            "rules": 2, "code_commit": "abc1234"}
    return {**base, **kw}


def test_collect_refuses_validation_seeds(tmp_path):  # 최종 검토 Minor 3: 검증 장면이 학습 데이터에 섞이지 않게
    from avp.e2e.collect import collect

    with pytest.raises(ValueError, match="검증"):
        collect("dev", [79, 85], ["low"], tmp_path, tag="bc")


def _listing(root, split, n=130):
    d = root / split
    (d / "db").mkdir(parents=True)
    scenes = [{"number": i + 1, "index": i, "steps": 10, "name": f"s{i}", "included": True} for i in range(n)]
    (d / "scenes.json").write_text(json.dumps({"split": split, "db": str(d / "db"), "scenes": scenes}), "utf-8")
    return d / "db", scenes


def test_collect_real_refuses_non_dev_or_validation_entries(tmp_path, monkeypatch):  # 최종 검토 Minor 3
    import avp.e2e.collect as col

    monkeypatch.setattr(col, "_pool_map", lambda jobs, workers: [f"{j[1][1]['number']}" for j in jobs])
    db, scenes = _listing(tmp_path, "dev")
    with pytest.raises(ValueError, match="검증"):
        col.collect_real("dev", [scenes[103]], db, tmp_path / "o", tag="bc")  # 개발용 목록의 검증 범위(포함 103:)
    with pytest.raises(ValueError, match="개발용 목록"):
        col.collect_real("dev", [{**scenes[0], "number": 999}], db, tmp_path / "o", tag="bc")
    test_db, test_scenes = _listing(tmp_path, "test")
    with pytest.raises(ValueError, match="시험용"):
        col.collect_real("dev", [test_scenes[0]], test_db, tmp_path / "o", tag="bc")
    assert col.collect_real("dev", scenes[:2], db, tmp_path / "o", tag="bc") == ["1", "2"]


def test_resume_refuses_shards_made_with_other_settings(tmp_path, monkeypatch, capsys):  # 최종 검토 Minor 11
    import avp.e2e.collect as col

    monkeypatch.setattr(col, "_pool_map", lambda jobs, workers: [str(tmp_path / f"dev-low-{j[1][1]:05d}-bc.npz")
                                                                 for j in jobs])
    monkeypatch.setattr(col, "_code_commit", lambda: "abc1234")
    write_shard(tmp_path / "dev-low-00001-bc.npz", _rows(), _meta("dev-low-00001", every=4))
    with pytest.raises(ValueError, match="every"):
        col.collect("dev", [0, 1], ["low"], tmp_path, tag="bc", resume=True)
    write_shard(tmp_path / "dev-low-00001-bc.npz", _rows(), _meta("dev-low-00001", rules=1))
    with pytest.raises(ValueError, match="rules"):
        col.collect("dev", [0, 1], ["low"], tmp_path, tag="bc", resume=True)
    write_shard(tmp_path / "dev-low-00001-bc.npz", _rows(), _meta("dev-low-00001", code_commit="0000000"))
    assert len(col.collect("dev", [0, 1], ["low"], tmp_path, tag="bc", resume=True)) == 2
    assert "다른 커밋" in capsys.readouterr().err  # 코드 커밋만 다르면 경고하고 이어받는다
