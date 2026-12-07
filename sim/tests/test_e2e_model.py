"""E2E 모델과 학습 (CPU, 작은 합성 데이터 — MetaDrive 불필요)."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")  # 학습 의존성 그룹(train) — `uv sync --no-group train`이면 건너뜀

from avp.e2e.model import E2ENet, param_count
from avp.e2e.shards import write_shard


def _scene(path, sid, n, seed, split="dev"):
    rng = np.random.default_rng(seed)
    cmd = rng.integers(0, 4, size=n).astype(np.uint8)
    speed = rng.uniform(0, 14, size=n).astype(np.float32)
    # 라벨은 속도와 신호로 정해지는 간단한 함수 — 학습이 배울 수 있게
    t = np.arange(1, 7) * 0.5
    wp = np.stack([speed[:, None] * t, (cmd[:, None].astype(np.float32) - 1.5) * t * 0.5], axis=-1).astype(np.float32)
    img = rng.integers(0, 255, size=(n, 64, 160, 3), dtype=np.uint8)
    write_shard(path / f"{sid}-bc.npz", {"img": img, "speed": speed, "cmd": cmd, "wp": wp, "k": np.arange(n, dtype=np.int32)},
                {"scene_id": sid, "split": split, "tag": "bc"})


def test_net_shapes_and_param_count():
    net = E2ENet().eval()
    img, speed = torch.rand(3, 3, 64, 160), torch.rand(3, 1)
    out = net(img, speed, torch.tensor([0, 1, 2]))
    assert out.shape == (3, 6, 2)
    assert 800_000 <= param_count(net) <= 2_000_000
    a = net(img[:1], speed[:1], torch.tensor([0]))
    b = net(img[:1], speed[:1], torch.tensor([3]))
    assert not torch.allclose(a, b)  # 안내 신호마다 다른 갈래


def test_overfits_tiny_dataset():
    torch.manual_seed(0)
    net = E2ENet()
    img = torch.rand(64, 3, 64, 160)
    speed = torch.rand(64, 1) * 10
    cmd = torch.randint(0, 4, (64,))
    target = torch.randn(64, 6, 2)
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    for _ in range(200):
        opt.zero_grad()
        loss = (net(img, speed, cmd) - target).abs().mean()
        loss.backward()
        opt.step()
    assert loss.item() < 0.1


def test_split_is_by_scene_and_refuses_test(tmp_path):  # Review Focus 2
    from avp.e2e.train import load_bundles, split_by_scene

    for i in range(10):
        _scene(tmp_path, f"dev-mid-{i:05d}", 5, i)
    data = load_bundles([tmp_path])
    tr, va = split_by_scene(data["scene"], val_frac=0.2, seed=0)
    assert set(data["scene"][tr]).isdisjoint(set(data["scene"][va]))
    assert len(set(data["scene"][va])) == 2 and len(tr) + len(va) == 50
    _scene(tmp_path, "test-mid-10000", 3, 99, split="test")
    with pytest.raises(ValueError, match="시험용"):
        load_bundles([tmp_path])


def test_train_runs_and_is_reproducible_on_cpu(tmp_path):
    from avp.e2e.train import train

    data = tmp_path / "bc"
    data.mkdir()
    for i in range(6):
        _scene(data, f"dev-low-{i:05d}", 16, i)
    a = train([data], tmp_path / "a", epochs=2, batch=16, seed=0, val_frac=0.34, device="cpu")
    b = train([data], tmp_path / "b", epochs=2, batch=16, seed=0, val_frac=0.34, device="cpu")
    assert a["val"][-1]["ade"] == b["val"][-1]["ade"]
    assert (tmp_path / "a" / "model.pt").exists() and (tmp_path / "a" / "train.json").exists()
    assert a["samples"]["train"] + a["samples"]["val"] == 96 and a["params"] == param_count(E2ENet())
    assert set(a["val"][-1]) >= {"epoch", "ade", "fde", "ade_by_cmd", "loss"}


def test_scene_fraction_keeps_whole_scenes_nested_and_deterministic():  # 데이터 양 곡선(작업 8)
    from avp.e2e.train import take_scene_fraction

    scene = np.repeat(np.array([f"dev-mid-{i:05d}" for i in range(8)], dtype=object), 3)
    idx = np.arange(len(scene))
    assert np.array_equal(take_scene_fraction(scene, idx, 1.0, seed=0), idx)
    half = take_scene_fraction(scene, idx, 0.5, seed=0)
    quarter = take_scene_fraction(scene, idx, 0.25, seed=0)
    assert len(set(scene[half])) == 4 and len(half) == 12  # 고른 장면은 행 전부
    assert len(set(scene[quarter])) == 2 and set(scene[quarter]) <= set(scene[half])  # 25%는 50%의 일부
    assert np.array_equal(half, take_scene_fraction(scene, idx, 0.5, seed=0))
    assert np.array_equal(half, np.sort(half))
    for bad in (0.0, -0.1, 1.5):
        with pytest.raises(ValueError):
            take_scene_fraction(scene, idx, bad, seed=0)


def test_train_scene_frac_uses_fewer_train_scenes_same_val(tmp_path):
    from avp.e2e.train import train

    data = tmp_path / "bc"
    data.mkdir()
    for i in range(9):
        _scene(data, f"dev-low-{i:05d}", 4, i)
    full = train([data], tmp_path / "f", epochs=1, batch=8, seed=0, val_frac=0.33, device="cpu")
    part = train([data], tmp_path / "p", epochs=1, batch=8, seed=0, val_frac=0.33, device="cpu", scene_frac=0.5)
    assert full["scenes"] == {"train": 6, "val": 3} and part["scenes"] == {"train": 3, "val": 3}
    assert part["scene_frac"] == 0.5 and full["scene_frac"] == 1.0


def test_load_bundles_equals_plain_concatenation(tmp_path):  # 메모리 절약 읽기가 값·순서를 바꾸지 않음
    from avp.e2e.shards import read_shard, shard_paths
    from avp.e2e.train import load_bundles

    for i, n in enumerate((3, 1, 4)):
        _scene(tmp_path, f"dev-high-{i:05d}", n, i)
    data = load_bundles([tmp_path])
    parts = [read_shard(p) for p in shard_paths([tmp_path])]
    for k in ("img", "speed", "cmd", "wp"):
        ref = np.concatenate([r[k] for r, _ in parts])
        assert data[k].dtype == ref.dtype and np.array_equal(data[k], ref)
    assert list(data["scene"]) == [m["scene_id"] for r, m in parts for _ in range(len(r["k"]))]
