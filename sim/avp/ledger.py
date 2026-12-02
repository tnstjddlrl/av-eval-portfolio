"""실행·데이터 원장: 평가 실행마다 장면 세트·데이터·운전자 버전·코드 커밋·결과 파일 지문을 SQLite에 기록한다.

서버 없이 관계형 질의를 하려고 SQLite를 쓴다(결정 기록 0010). 원장은 data/ledger.sqlite(git 밖)이고,
사이트에는 성적표 그룹별 계보 요약(lineage.json)만 싣는다.
원장 도입 전 결과는 결과 파일 meta로 실행을 재구성하고 origin='reconstructed'로 표시한다(시각은 파일 수정 시각).
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from avp.frames import read_gz_json

SCHEMA_VERSION = 1
SPLIT_LABEL = {"dev": "개발용", "test": "시험용"}
DENSITY_LABEL = {"low": "낮음", "mid": "중간", "high": "높음"}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS datasets(id TEXT PRIMARY KEY, kind TEXT NOT NULL, version TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scene_sets(id TEXT PRIMARY KEY, suite TEXT NOT NULL, split TEXT NOT NULL, n INTEGER NOT NULL,
                                      description TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  origin TEXT NOT NULL CHECK(origin IN ('recorded', 'reconstructed')),
  command TEXT, started_at TEXT NOT NULL, finished_at TEXT NOT NULL,
  driver TEXT NOT NULL, driver_version TEXT NOT NULL, code_commit TEXT NOT NULL, metadrive_version TEXT NOT NULL,
  scene_set_id TEXT NOT NULL REFERENCES scene_sets(id), dataset_id TEXT NOT NULL REFERENCES datasets(id));
-- 같은 입력이면 결과 파일도 같은 바이트라(계산 시간 지표가 없는 운전자) 지문은 여러 실행에 나올 수 있다 → UNIQUE 아님
CREATE TABLE IF NOT EXISTS episodes(
  run_id INTEGER NOT NULL REFERENCES runs(id), scene_id TEXT NOT NULL, file TEXT NOT NULL, file_sha256 TEXT NOT NULL,
  outcome TEXT NOT NULL, failure_kind TEXT, metrics TEXT NOT NULL, PRIMARY KEY (run_id, scene_id));
CREATE INDEX IF NOT EXISTS episodes_sha ON episodes(file_sha256);
"""


def connect(path: Path) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(_SCHEMA)
    conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
    conn.commit()
    return conn


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _suite(meta: dict) -> str:
    return "real" if meta["density"] == "real" else "pg"


def scene_set_for(scene_ids: Sequence[str], suite: str, split: str, description: str) -> dict:
    digest = hashlib.sha256("\n".join(sorted(scene_ids)).encode("utf-8")).hexdigest()
    return {"id": f"ss-{digest[:12]}", "suite": suite, "split": split, "n": len(scene_ids), "description": description}


def dataset_for(meta: dict, data_dir: Path) -> dict:
    if _suite(meta) == "pg":
        version = meta["metadrive_version"]
        return {"id": f"ds-pg-{version}", "kind": "metadrive-pg", "version": version,
                "detail": {"map_blocks": 3, "seeds": {"dev": "0–99", "test": "10000–10099"}}}
    split = meta["split"]
    base = Path(data_dir) / "nuscenes" / split
    scenes = base / "scenes.json"
    digest = _sha256(scenes) if scenes.exists() else "unknown"
    selection = base / "selection.json"
    rule = json.loads(selection.read_text("utf-8")).get("rule", "") if selection.exists() else ""
    return {"id": f"ds-nuscenes-{split}-{digest[:8]}", "kind": "nuscenes", "version": "v1.0-trainval",
            "detail": {"split": split, "rule": rule, "scenes_json_sha256": digest, "converter": "ScenarioNet d4acdb5"}}


def _description(suite: str, split: str, metas: Sequence[dict]) -> str:
    n = len(metas)
    if suite == "real":
        return f"nuScenes {SPLIT_LABEL.get(split, split)} 실제 장면 {n}개"
    present = {m["density"] for m in metas}
    densities = "·".join(DENSITY_LABEL[d] for d in ("low", "mid", "high") if d in present)
    return f"{SPLIT_LABEL.get(split, split)} 합성 장면 {n}개 (교통량 {densities})"


def _run_key(meta: dict) -> tuple:
    return (meta["driver"], meta["driver_version"], meta["split"], _suite(meta), meta["code_commit"],
            meta["metadrive_version"])


def record_run(conn: sqlite3.Connection, *, origin: str, command: str | None, started_at: str, finished_at: str,
               episode_paths: Sequence[Path], data_dir: Path) -> int:
    """실행 하나와 그 결과 파일들을 한 트랜잭션으로 기록하고 실행 id를 돌려준다."""
    data_dir = Path(data_dir)
    episodes = [(Path(p), read_gz_json(p)) for p in episode_paths]
    if not episodes:
        raise ValueError("기록할 결과 파일이 없습니다")
    keys = {_run_key(ep["meta"]) for _, ep in episodes}
    if len(keys) != 1:
        raise ValueError("한 실행의 결과는 운전자·버전·분할·장면 묶음·커밋이 같아야 합니다")
    metas = [ep["meta"] for _, ep in episodes]
    first = metas[0]
    suite, split = _suite(first), first["split"]
    ss = scene_set_for([m["scene_id"] for m in metas], suite, split, _description(suite, split, metas))
    ds = dataset_for(first, data_dir)
    with conn:
        conn.execute("INSERT OR IGNORE INTO scene_sets(id, suite, split, n, description) VALUES (?, ?, ?, ?, ?)",
                     (ss["id"], ss["suite"], ss["split"], ss["n"], ss["description"]))
        conn.execute("INSERT OR IGNORE INTO datasets(id, kind, version, detail) VALUES (?, ?, ?, ?)",
                     (ds["id"], ds["kind"], ds["version"], json.dumps(ds["detail"], ensure_ascii=False)))
        cur = conn.execute(
            "INSERT INTO runs(origin, command, started_at, finished_at, driver, driver_version, code_commit, "
            "metadrive_version, scene_set_id, dataset_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (origin, command, started_at, finished_at, first["driver"], first["driver_version"], first["code_commit"],
             first["metadrive_version"], ss["id"], ds["id"]))
        run_id = int(cur.lastrowid)
        for path, ep in episodes:
            try:
                rel = str(path.resolve().relative_to(data_dir.resolve()))
            except ValueError:
                rel = str(path)
            conn.execute(
                "INSERT INTO episodes(run_id, scene_id, file, file_sha256, outcome, failure_kind, metrics) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (run_id, ep["meta"]["scene_id"], rel, _sha256(path), ep["outcome"],
                 (ep.get("failure") or {}).get("kind"), json.dumps(ep["metrics"])))
    return run_id


def _iso_mtime(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="seconds")


def import_existing(conn: sqlite3.Connection, data_dir: Path) -> list[int]:
    """원장에 없는 결과 파일을 (운전자, 버전, 분할, 장면 묶음, 커밋, MetaDrive 버전)으로 묶어 실행으로 재구성한다."""
    data_dir = Path(data_dir)
    known = {r[0] for r in conn.execute("SELECT DISTINCT file_sha256 FROM episodes")}
    groups: dict[tuple, list[Path]] = defaultdict(list)
    for path in sorted(data_dir.glob("runs/*/*.json.gz")):
        if _sha256(path) in known:
            continue
        groups[_run_key(read_gz_json(path)["meta"])].append(path)
    new_ids = []
    for _, paths in sorted(groups.items()):
        mtimes = [p.stat().st_mtime for p in paths]
        new_ids.append(record_run(conn, origin="reconstructed", command=None, started_at=_iso_mtime(min(mtimes)),
                                  finished_at=_iso_mtime(max(mtimes)), episode_paths=paths, data_dir=data_dir))
    return new_ids


def list_runs(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT r.*, s.description AS scene_set, s.suite AS suite, s.split AS split, d.kind AS dataset_kind, "
        "(SELECT COUNT(*) FROM episodes e WHERE e.run_id = r.id) AS episodes "
        "FROM runs r JOIN scene_sets s ON s.id = r.scene_set_id JOIN datasets d ON d.id = r.dataset_id ORDER BY r.id")
    return [dict(r) for r in rows]
