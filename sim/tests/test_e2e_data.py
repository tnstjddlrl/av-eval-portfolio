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
