"""E2E 데이터 파일 형식과 시험용 거부 (MetaDrive 불필요)."""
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
    write_shard(tmp_path / "dev-low-00001-bc.npz", _rows(), {"scene_id": "dev-low-00001", "split": "dev"})
    (tmp_path / "dev-low-00002-bc.npz").write_bytes(b"broken")  # 깨진 파일은 다시 모은다
    paths = col.collect("dev", [0, 1, 2], ["low"], tmp_path, tag="bc", resume=True)
    assert [j[1] for j in seen] == [("low", 0), ("low", 2)]
    assert sorted(paths) == sorted(str(tmp_path / f"dev-low-{s:05d}-bc.npz") for s in (0, 1, 2))
    seen.clear()
    col.collect("dev", [0, 1, 2], ["low"], tmp_path, tag="bc")
    assert len(seen) == 3  # resume 없이는 전부
