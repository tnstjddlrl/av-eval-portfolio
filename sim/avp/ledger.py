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

from avp.frames import read_gz_json, write_gz_json

SCHEMA_VERSION = 2  # 2: runs.model·train_data (학습 모델 운전자의 모델 id·학습 데이터 id)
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
  scene_set_id TEXT NOT NULL REFERENCES scene_sets(id), dataset_id TEXT NOT NULL REFERENCES datasets(id),
  model TEXT, train_data TEXT);
-- 같은 입력이면 결과 파일도 같은 바이트라(계산 시간 지표가 없는 운전자) 지문은 여러 실행에 나올 수 있다 → UNIQUE 아님
CREATE TABLE IF NOT EXISTS episodes(
  run_id INTEGER NOT NULL REFERENCES runs(id), scene_id TEXT NOT NULL, file TEXT NOT NULL, file_sha256 TEXT NOT NULL,
  outcome TEXT NOT NULL, failure_kind TEXT, metrics TEXT NOT NULL, PRIMARY KEY (run_id, scene_id));
CREATE INDEX IF NOT EXISTS episodes_sha ON episodes(file_sha256);
-- 결과 파일의 실패 유형만 나중 규칙으로 다시 쓴 기록(결정 기록 0017). 실행은 그대로이고 계보는 옛 지문의 실행으로 잇는다.
CREATE TABLE IF NOT EXISTS relabels(
  file TEXT NOT NULL, old_sha256 TEXT NOT NULL, new_sha256 TEXT NOT NULL, old_kind TEXT, new_kind TEXT,
  rule TEXT NOT NULL, at TEXT NOT NULL, command TEXT, PRIMARY KEY (file, new_sha256));
CREATE INDEX IF NOT EXISTS relabels_new ON relabels(new_sha256);
"""


def connect(path: Path) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(_SCHEMA)
    # 스키마 1 원장: 모델 칸을 더한다(값은 import_existing이 결과 파일 meta로 채움)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(runs)")}
    for col in ("model", "train_data"):
        if col not in cols:
            conn.execute(f"ALTER TABLE runs ADD COLUMN {col} TEXT")
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
    conn.commit()
    return conn


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _suite(meta: dict) -> str:
    return "real" if meta["density"] == "real" else "pg"


def scene_set_for(scene_ids: Sequence[str], suite: str, split: str, description: str) -> dict:
    digest = hashlib.sha256("\n".join(sorted(scene_ids)).encode("utf-8")).hexdigest()
    return {"id": f"ss-{digest[:12]}", "suite": suite, "split": split, "n": len(scene_ids), "description": description}


def dataset_for(meta: dict, data_dir: Path, real_dir: Path | None = None) -> dict:
    """real_dir: 실제 장면 목록 폴더(run --real-dir). 없으면 data_dir/nuscenes (재구성할 때)."""
    if _suite(meta) == "pg":
        version = meta["metadrive_version"]
        return {"id": f"ds-pg-{version}", "kind": "metadrive-pg", "version": version,
                "detail": {"map_blocks": 3, "seeds": {"dev": "0–99", "test": "10000–10099"}}}
    split = meta["split"]
    base = (Path(real_dir) if real_dir is not None else Path(data_dir) / "nuscenes") / split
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
    """같은 실행으로 묶는 기준. 학습 모델 운전자는 버전이 같아도(1.0.0-dev 라운드들) 모델이 다르면 다른 실행이다."""
    return (meta["driver"], meta["driver_version"], meta["split"], _suite(meta), meta["code_commit"],
            meta["metadrive_version"], meta.get("model") or "")


def record_run(conn: sqlite3.Connection, *, origin: str, command: str | None, started_at: str, finished_at: str,
               episode_paths: Sequence[Path], data_dir: Path, real_dir: Path | None = None) -> int:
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
    ds = dataset_for(first, data_dir, real_dir)
    with conn:
        conn.execute("INSERT OR IGNORE INTO scene_sets(id, suite, split, n, description) VALUES (?, ?, ?, ?, ?)",
                     (ss["id"], ss["suite"], ss["split"], ss["n"], ss["description"]))
        conn.execute("INSERT OR IGNORE INTO datasets(id, kind, version, detail) VALUES (?, ?, ?, ?)",
                     (ds["id"], ds["kind"], ds["version"], json.dumps(ds["detail"], ensure_ascii=False)))
        cur = conn.execute(
            "INSERT INTO runs(origin, command, started_at, finished_at, driver, driver_version, code_commit, "
            "metadrive_version, scene_set_id, dataset_id, model, train_data) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (origin, command, started_at, finished_at, first["driver"], first["driver_version"], first["code_commit"],
             first["metadrive_version"], ss["id"], ds["id"], first.get("model"), first.get("train_data")))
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
    _fill_models(conn, data_dir)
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


def _fill_models(conn: sqlite3.Connection, data_dir: Path) -> None:
    """스키마 1 시절 기록된 실행의 빈 모델 칸을 그 실행 결과 파일의 meta로 채운다(지문이 같은 파일만 — 기록은 바꾸지 않음)."""
    rows = conn.execute("SELECT e.run_id, e.file, e.file_sha256 FROM episodes e JOIN runs r ON r.id = e.run_id "
                        "WHERE r.model IS NULL ORDER BY e.run_id").fetchall()
    done: set[int] = set()
    with conn:
        for run_id, file, sha in rows:
            path = Path(data_dir) / file
            if run_id in done or not path.exists() or _sha256(path) != sha:
                continue
            done.add(run_id)
            meta = read_gz_json(path)["meta"]
            if meta.get("model"):
                conn.execute("UPDATE runs SET model = ?, train_data = ? WHERE id = ?",
                             (meta["model"], meta.get("train_data"), run_id))


RELABEL_RULE = "결정 기록 0017: 자체 생성 지도 차량 충돌의 상대 = 실제로 닿은 차(외곽 간격)"
RELABEL_MAP_RULE = "결정 기록 0018: 지도 결함 = 차가 실선에 닿지 않고 지날 통로가 없는 경로 조각(data/mapcheck)"


def _metadrive_end_segment():
    """(분할, 시드, x, y, 방향) → 마지막 위치가 놓인 경로 조각. 지도는 시드로만 정해지므로 교통 없이 시드마다 한 번 만든다."""
    from avp.sim.env import make_env
    from avp.sim.mapcheck import end_segment_at

    envs: dict = {}

    def lookup(split: str, seed: int, x: float, y: float, heading: float):
        key = (split, seed)
        if key not in envs:
            for e in envs.values():
                e.close()
            envs.clear()
            env = make_env(split, "low", {"traffic_density": 0.0})
            env.reset(seed=seed)
            envs[key] = env
        return end_segment_at(envs[key], x, y, heading)

    lookup.close = lambda: [e.close() for e in envs.values()]
    return lookup


def relabel(conn: sqlite3.Connection, data_dir: Path, *, at: str, command: str | None, apply: bool,
            end_segment=None) -> list[dict]:
    """결과 파일(runs와 archive/*/runs)을 지금 규칙으로 다시 분류한다(다시 돌리지 않고 마지막 프레임으로).

    - 자체 생성 지도 차량 충돌의 상대 = 실제로 닿은 차(결정 기록 0017)
    - 자체 생성 지도 도로 이탈이 막힌 조각(data/mapcheck/<분할>.json) 안이나 바로 앞에서 끝났으면 지도 결함(결정 기록 0018).
      마지막 위치가 놓인 조각은 end_segment(분할, 시드, x, y, 방향)로 찾는다(기본: 그 시드의 MetaDrive 지도).
    바뀌는 파일만 실패 유형을 고쳐 다시 쓰고(나머지 바이트는 그대로), 옛 지문 → 새 지문을 relabels에 남겨
    계보가 원래 실행으로 이어지게 한다. apply=False면 바뀔 목록만 돌려준다. 다시 돌려도 바뀔 것이 없으면 빈 목록.
    """
    from avp.failure import relabel_crash, relabel_map_blocked

    data_dir = Path(data_dir)
    blocked = {}
    for split in ("dev", "test"):
        f = data_dir / "mapcheck" / f"{split}.json"
        if f.exists():
            blocked[split] = json.loads(f.read_text("utf-8")).get("blocked", {})
    own_lookup = end_segment is None and bool(blocked)
    if own_lookup:
        end_segment = _metadrive_end_segment()
    changes = []
    paths = sorted(data_dir.glob("runs/*/*.json.gz")) + sorted(data_dir.glob("archive/*/runs/*/*.json.gz"))
    # 같은 지도를 이어서 보도록 시드 순서로(지도 만들기가 느림)
    paths.sort(key=lambda p: (p.name.split("-")[0], p.name.rsplit("-", 1)[-1], str(p)))
    try:
        for path in paths:
            changes += _relabel_one(conn, data_dir, path, blocked, end_segment, at, command, apply,
                                    relabel_crash, relabel_map_blocked)
    finally:
        if own_lookup:
            end_segment.close()
    return changes


def _relabel_one(conn, data_dir, path, blocked, end_segment, at, command, apply, relabel_crash, relabel_map_blocked):
    """결과 파일 하나: 충돌 상대 규칙, 아니면 지도 결함 규칙. 바뀌면 [변경], 아니면 []."""
    raw = path.read_bytes()
    ep = read_gz_json(path)
    new, rule = relabel_crash(ep), RELABEL_RULE
    if new is None:
        m = ep["meta"]
        segs = blocked.get(m["split"], {}).get(str(m["seed"]))
        if segs and ep["outcome"] == "out_of_road" and m["density"] != "real":
            e = ep["frames"]["ego"][-1]
            new, rule = relabel_map_blocked(ep, end_segment(m["split"], m["seed"], e[0], e[1], e[2]), segs), RELABEL_MAP_RULE
    if new is None:
        return []
    rel = str(path.resolve().relative_to(data_dir.resolve()))
    change = {"file": rel, "driver": ep["meta"]["driver"], "split": ep["meta"]["split"],
              "old_kind": ep["failure"]["kind"], "new_kind": new["kind"]}
    if not apply:
        return [change]
    old_sha = hashlib.sha256(raw).hexdigest()
    probe = path.with_suffix(".probe")
    write_gz_json(ep, probe)  # 읽은 그대로 다시 쓰면 같은 바이트여야 한다 — 아니면 형식이 달라 지문을 믿을 수 없음
    same = probe.read_bytes() == raw
    probe.unlink()
    if not same:
        raise ValueError(f"{rel}: 다시 쓰면 바이트가 달라짐 — 재분류하지 않음")
    write_gz_json({**ep, "failure": new}, path)
    with conn:
        conn.execute("INSERT OR REPLACE INTO relabels(file, old_sha256, new_sha256, old_kind, new_kind, rule, at, "
                     "command) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                     (rel, old_sha, _sha256(path), ep["failure"]["kind"], new["kind"], rule, at, command))
    return [change]


def list_runs(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT r.*, s.description AS scene_set, s.suite AS suite, s.split AS split, d.kind AS dataset_kind, "
        "(SELECT COUNT(*) FROM episodes e WHERE e.run_id = r.id) AS episodes "
        "FROM runs r JOIN scene_sets s ON s.id = r.scene_set_id JOIN datasets d ON d.id = r.dataset_id ORDER BY r.id")
    return [dict(r) for r in rows]


def lineage(conn: sqlite3.Connection, data_dir: Path) -> dict:
    """현재 결과 파일(data_dir/runs)을 지문으로 원장의 실행에 이어, 성적표 그룹별 계보를 만든다.

    그룹 키는 성적표(avp.metrics.aggregate)와 같다: "<운전자>|<분할>|<교통량>" (low·mid·high·real, 합성 전체 all).
    같은 지문이 여러 실행에 있으면(같은 바이트 결과를 다시 기록) 가장 최근 실행으로 잇는다.
    장면 목록은 싣지 않는다(장면 수·선정 규칙·목록 지문만).
    """
    newest: dict[str, int] = {r[0]: int(r[1]) for r in
                              conn.execute("SELECT file_sha256, MAX(run_id) FROM episodes GROUP BY file_sha256")}
    relabeled_sha: set[str] = set()
    for old, new in conn.execute("SELECT old_sha256, new_sha256 FROM relabels ORDER BY rowid"):  # 재분류한 파일 → 원래 실행
        if new not in newest and old in newest:
            newest[new] = newest[old]
            relabeled_sha.add(new)
    counts: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    unrecorded = relabeled = 0
    for path in sorted(Path(data_dir).glob("runs/*/*.json.gz")):
        sha = _sha256(path)
        run_id = newest.get(sha)
        if run_id is None:
            unrecorded += 1
            continue
        relabeled += sha in relabeled_sha
        m = read_gz_json(path)["meta"]
        keys = [f"{m['driver']}|{m['split']}|{m['density']}"]
        if m["density"] != "real":
            keys.append(f"{m['driver']}|{m['split']}|all")
        for key in keys:
            counts[key][run_id] += 1
    groups = {k: [{"run": rid, "episodes": n} for rid, n in sorted(v.items())] for k, v in sorted(counts.items())}
    used = sorted({x["run"] for g in groups.values() for x in g})
    runs, scene_sets, datasets = {}, {}, {}
    for rid in used:
        r = dict(conn.execute("SELECT * FROM runs WHERE id = ?", (rid,)).fetchone())
        # 명령 원문(command)은 싣지 않는다: 절대 경로에 로컬 계정명이 들어갈 수 있다(원장에는 남음)
        runs[str(rid)] = {k: r[k] for k in ("origin", "started_at", "finished_at", "driver", "driver_version",
                                            "code_commit", "metadrive_version", "scene_set_id", "dataset_id")}
        runs[str(rid)].update({k: r[k] for k in ("model", "train_data") if r[k]})  # 학습 모델 운전자만
        s = conn.execute("SELECT * FROM scene_sets WHERE id = ?", (r["scene_set_id"],)).fetchone()
        scene_sets[s["id"]] = {"suite": s["suite"], "split": s["split"], "n": s["n"], "description": s["description"]}
        d = conn.execute("SELECT * FROM datasets WHERE id = ?", (r["dataset_id"],)).fetchone()
        datasets[d["id"]] = {"kind": d["kind"], "version": d["version"], "detail": json.loads(d["detail"])}
    return {"schema": "avp.lineage/1", "groups": groups, "runs": runs, "scene_sets": scene_sets, "datasets": datasets,
            "unrecorded": unrecorded, "relabeled": relabeled}
