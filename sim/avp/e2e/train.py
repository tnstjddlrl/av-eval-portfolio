"""E2E 학습: 장면 단위로 학습·검증을 나누고(이웃 프레임 누수 방지), 웨이포인트 L1을 줄인다."""
from __future__ import annotations

import json
import math
import re
import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import torch

from avp.e2e.collect import TEST_REFUSED
from avp.e2e.model import N_CMD, E2ENet, param_count
from avp.e2e.rules import rules_of
from avp.e2e.shards import bundle_id, read_shard, shard_paths

_PG_SCENE = re.compile(r"^(dev|test)-(low|mid|high)-(\d+)$")

WP_WEIGHT = torch.tensor([1.5, 1.4, 1.3, 1.2, 1.1, 1.0])  # 가까운 점을 조금 더 — 추종기가 앞쪽 점을 주로 본다


def load_bundles(dirs: Sequence[Path]) -> dict:
    """데이터 묶음(폴더)들을 읽어 한 배열로. 시험용 파일이 섞이면 ValueError.

    파일별 배열을 다 읽은 뒤 미리 잡은 큰 배열에 옮기며 하나씩 놓는다 — concatenate처럼 순간 메모리가 2배가 되지 않게
    (DAgger 3라운드 뒤 이미지만 약 4.7GB, 16GB 맥).
    """
    chunks: list = []
    rules: set[int] = set()
    for p in shard_paths(dirs):
        rows, meta = read_shard(p)
        if meta.get("split") != "dev" or str(meta.get("scene_id", "")).startswith("test-"):
            raise ValueError(f"{TEST_REFUSED}: {p.name}")
        rules.add(rules_of(meta))
        chunks.append(({k: rows[k] for k in ("img", "speed", "cmd", "wp")}, meta["scene_id"]))
    if not chunks:
        raise ValueError("데이터 파일이 없습니다")
    if len(rules) > 1:  # 신호·라벨 규칙이 다른 데이터를 섞으면 모델이 무엇을 배웠는지 말할 수 없다
        raise ValueError(f"규칙 판이 다른 데이터 파일이 섞였습니다: {sorted(rules)}")
    n = sum(len(r["speed"]) for r, _ in chunks)
    out = {k: np.empty((n, *v.shape[1:]), dtype=v.dtype) for k, v in chunks[0][0].items()}
    scene = np.empty(n, dtype=object)
    i = 0
    for c in range(len(chunks)):
        rows, sid = chunks[c]
        chunks[c] = None
        m = len(rows["speed"])
        for k in out:
            out[k][i:i + m] = rows[k]
        scene[i:i + m] = sid
        i += m
    return {**out, "scene": scene, "rules": rules.pop()}


def scene_group(scene_id: str) -> str:
    """열린 고리 검증 분할의 단위: 같은 지도(합성 시드)는 교통량이 달라도 한 묶음 — dev-low-00047 → dev-00047.
    실제 장면은 장면 하나가 한 묶음. (4단계 최종 검토 Minor 9: 같은 지도가 학습·검증에 함께 들어가 오차가 낙관적)"""
    m = _PG_SCENE.match(str(scene_id))
    return f"{m.group(1)}-{m.group(3)}" if m else str(scene_id)


def split_by_scene(scene: np.ndarray, val_frac: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    groups = np.array([scene_group(s) for s in scene], dtype=object)
    names = np.array(sorted(set(groups)))
    rng = np.random.default_rng(seed)
    names = names[rng.permutation(len(names))]
    n_val = max(1, math.ceil(len(names) * val_frac)) if len(names) > 1 else 0
    val = set(names[:n_val])
    is_val = np.array([g in val for g in groups])
    return np.flatnonzero(~is_val), np.flatnonzero(is_val)


def take_scene_fraction(scene: np.ndarray, idx: np.ndarray, frac: float, seed: int) -> np.ndarray:
    """idx 중 장면 단위로 frac만큼(올림)만 남긴다 — 데이터 양 곡선용. 같은 seed면 작은 비율이 큰 비율의 부분집합."""
    if not 0.0 < frac <= 1.0:
        raise ValueError(f"scene_frac은 0보다 크고 1 이하여야 합니다: {frac}")
    if frac == 1.0:
        return idx
    names = np.array(sorted(set(scene[idx])))
    names = names[np.random.default_rng(seed).permutation(len(names))]
    keep = set(names[:max(1, math.ceil(len(names) * frac))])
    return np.sort(idx[np.array([s in keep for s in scene[idx]], dtype=bool)])


def _batch(data: dict, idx: np.ndarray, device: str, augment: bool, gen: torch.Generator):
    img = torch.from_numpy(data["img"][idx]).to(device).permute(0, 3, 1, 2).float() / 255.0
    if augment:  # 밝기·대비·색 조금 — 좌우 반전은 안내 신호와 어긋나서 하지 않는다
        b = img.shape[0]
        bright = (torch.rand(b, 1, 1, 1, generator=gen) * 0.4 + 0.8).to(device)
        contrast = (torch.rand(b, 1, 1, 1, generator=gen) * 0.4 + 0.8).to(device)
        gain = (torch.rand(b, 3, 1, 1, generator=gen) * 0.1 + 0.95).to(device)
        mean = img.mean(dim=(1, 2, 3), keepdim=True)
        img = ((img - mean) * contrast + mean) * bright * gain
        img = img.clamp(0.0, 1.0)
    speed = torch.from_numpy(data["speed"][idx]).to(device).float().view(-1, 1)
    cmd = torch.from_numpy(data["cmd"][idx].astype(np.int64)).to(device)
    wp = torch.from_numpy(data["wp"][idx]).to(device).float()
    return img, speed, cmd, wp


@torch.no_grad()
def evaluate(net: E2ENet, data: dict, idx: np.ndarray, device: str, batch: int = 256) -> dict:
    net.eval()
    err_all, fde_all, cmds = [], [], []
    loss_sum = 0.0
    w = WP_WEIGHT.to(device)
    gen = torch.Generator().manual_seed(0)
    for i in range(0, len(idx), batch):
        img, speed, cmd, wp = _batch(data, idx[i:i + batch], device, False, gen)
        pred = net(img, speed, cmd)
        loss_sum += float(((pred - wp).abs().sum(-1) * w).mean()) * len(cmd)
        d = torch.linalg.norm(pred - wp, dim=-1)
        err_all.append(d.mean(-1).cpu())
        fde_all.append(d[:, -1].cpu())
        cmds.append(cmd.cpu())
    ade = torch.cat(err_all)
    cmd_all = torch.cat(cmds)
    by_cmd = {int(c): round(float(ade[cmd_all == c].mean()), 4) for c in range(N_CMD) if (cmd_all == c).any()}
    return {"ade": round(float(ade.mean()), 4), "fde": round(float(torch.cat(fde_all).mean()), 4),
            "ade_by_cmd": by_cmd, "loss": round(loss_sum / max(1, len(idx)), 4)}


def default_device() -> str:
    return "mps" if torch.backends.mps.is_available() else "cpu"


def train(bundles: Sequence[Path], out: Path, *, epochs: int = 20, batch: int = 128, lr: float = 1e-3, seed: int = 0,
          val_frac: float = 0.1, device: str | None = None, scene_frac: float = 1.0, log=print) -> dict:
    device = device or default_device()
    torch.manual_seed(seed)
    np.random.seed(seed)
    data = load_bundles(bundles)
    tr, va = split_by_scene(data["scene"], val_frac, seed)
    tr = take_scene_fraction(data["scene"], tr, scene_frac, seed)  # 검증 장면은 그대로 — 곡선의 점끼리 비교되게
    net = E2ENet().to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    steps = max(1, epochs * math.ceil(len(tr) / batch))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps)
    w = WP_WEIGHT.to(device)
    gen = torch.Generator().manual_seed(seed)
    rng = np.random.default_rng(seed)
    history = []
    t0 = time.perf_counter()
    for ep in range(1, epochs + 1):
        net.train()
        order = tr[rng.permutation(len(tr))]
        for i in range(0, len(order), batch):
            img, speed, cmd, wp = _batch(data, order[i:i + batch], device, True, gen)
            loss = ((net(img, speed, cmd) - wp).abs().sum(-1) * w).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
        m = {"epoch": ep, **evaluate(net, data, va, device)} if len(va) else {"epoch": ep}
        history.append(m)
        log(f"에폭 {ep}/{epochs}: 검증 ADE {m.get('ade')}m · FDE {m.get('fde')}m")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": net.cpu().state_dict(), "arch": "E2ENet"}, out / "model.pt")
    info = {
        "bundles": [str(Path(b)) for b in bundles], "train_data": bundle_id(*bundles), "rules": data["rules"],
        "split": "map", "scene_frac": scene_frac, "seed": seed,
        "epochs": epochs,
        "batch": batch, "lr": lr, "device": device, "params": param_count(net),
        "samples": {"train": int(len(tr)), "val": int(len(va))},
        "scenes": {"train": len(set(data["scene"][tr])), "val": len(set(data["scene"][va]))},
        "seconds": round(time.perf_counter() - t0, 1), "val": history,
    }
    (out / "train.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), "utf-8")
    return info


def load_model(path: Path) -> E2ENet:
    ck = torch.load(Path(path), map_location="cpu", weights_only=True)
    net = E2ENet()
    net.load_state_dict(ck["state_dict"])
    return net.eval()
