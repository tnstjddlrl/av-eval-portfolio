"""E2E 학습 데이터: 장면 하나 = npz 파일 하나(압축). 한 행 = 표본 하나(이미지·속도·안내 신호·선생님 웨이포인트)."""
from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterable
from pathlib import Path

import numpy as np

SHAPES = {"img": (64, 160, 3), "speed": (), "cmd": (), "wp": (6, 2), "k": ()}
DTYPES = {"img": np.uint8, "speed": np.float32, "cmd": np.uint8, "wp": np.float32, "k": np.int32}


def write_shard(path: Path, rows: dict, meta: dict) -> None:
    n = len(rows["k"])
    for key, shape in SHAPES.items():
        arr = np.asarray(rows[key])
        if arr.shape != (n, *shape):
            raise ValueError(f"{key} 모양이 {arr.shape} — ({n}, {shape})이어야 합니다")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")  # 다 쓴 뒤 이름을 바꾼다 — 끊겨도 *.npz는 늘 완전한 파일
    try:
        with open(tmp, "wb") as f:
            np.savez_compressed(f, **{k: np.asarray(rows[k], dtype=DTYPES[k]) for k in SHAPES},
                                meta=np.array(json.dumps(meta, ensure_ascii=False)))
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def is_valid_shard(path: Path) -> bool:
    try:
        read_shard(path)
        return True
    except Exception:  # noqa: BLE001 — 없거나 깨진 파일
        return False


def read_shard(path: Path) -> tuple[dict, dict]:
    with np.load(Path(path), allow_pickle=False) as z:
        rows = {k: z[k] for k in SHAPES}
        meta = json.loads(str(z["meta"]))
    return rows, meta


def shard_paths(dirs: Iterable[Path]) -> list[Path]:
    out: list[Path] = []
    for d in dirs:
        d = Path(d)
        out.extend(sorted(d.glob("*.npz")) if d.is_dir() else [d])
    return out


def bundle_id(*dirs: Path) -> str:
    """데이터 묶음 id: 파일 이름·크기·sha256 목록의 sha256 앞 12자리 — 결과 meta의 train_data."""
    h = hashlib.sha256()
    for p in shard_paths(dirs):
        data = p.read_bytes()
        h.update(f"{p.name}\t{len(data)}\t{hashlib.sha256(data).hexdigest()}\n".encode())
    return h.hexdigest()[:12]
