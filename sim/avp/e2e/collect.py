"""E2E 데이터 수집: 선생님(v2)이 운전하며 라벨을 붙인다. 개발용만.

- 행동 복제(bc): 선생님이 그대로 운전.
- DART(dart): 실행하는 조향에만 OU 잡음을 더한다 → 선생님이 흔들린 상태에서 되돌아오는 라벨이 생긴다(라벨은 잡음 없음).
- DAgger(dagger-rN): 매 스텝 확률 β로 선생님, 아니면 학생이 운전하고, 라벨은 늘 선생님.
"""
from __future__ import annotations

import json
import math
import multiprocessing
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

from avp.e2e.commands import CommandTracker, command_at
from avp.e2e.follow import follow_params, follow_waypoints
from avp.e2e.labels import teacher_waypoints
from avp.e2e.rules import CURRENT as CURRENT_RULES
from avp.e2e.rules import rules_of
from avp.e2e.shards import read_shard, write_shard
from avp.e2e.splits import REAL_TRAIN, REAL_VAL, VAL_SEEDS
from avp.sim.env import HORIZON, SPLIT_SEEDS, scene_id
from avp.sim.extract import max_steer_rad

TEST_REFUSED = "시험용 세트는 E2E 수집·학습에 쓰지 않습니다(개발용만)"
VAL_REFUSED = "검증 장면(합성 시드 80~99, 실제 장면 개발용 목록 104번째부터)은 수집하지 않습니다 — 라운드 고르기에만 씁니다"
SETTING_KEYS = ("tag", "every", "noise", "beta", "student", "rules")  # 이어받을 때 같아야 하는 데이터 파일 meta
OU_TAU = 1.0  # 잡음 상관 시간(초)

Student = Callable[[np.ndarray, float, int], np.ndarray]  # (이미지, 속도, 안내 신호) → 웨이포인트(6,2)


def collect_episode(env, rig, teacher, *, every: int = 2, steer_noise: float = 0.0, student: Student | None = None,
                    beta: float = 1.0, rng: np.random.Generator | None = None, max_steps: int = HORIZON,
                    rules: int = CURRENT_RULES) -> dict:
    """reset·teacher.reset·CameraRig까지 된 env로 한 장면을 끝까지(또는 max_steps+1 스텝) 돈다.
    rules = 규칙 판(신호·라벨·추종기). 판 2의 신호는 직전 신호를 보므로 매 스텝 갱신한다."""
    rng = rng or np.random.default_rng(0)
    rows: dict[str, list] = {"img": [], "speed": [], "cmd": [], "wp": [], "k": []}
    noise = 0.0
    alpha = 0.1 / OU_TAU
    tracker = CommandTracker(rules)
    fparams = follow_params(rules)
    for k in range(max_steps + 1):
        t_action, _ = teacher.act(env)
        wp = teacher_waypoints(teacher, env, rules=rules)
        speed = float(env.agent.speed)
        use_student = student is not None and rng.random() >= beta
        need_img = k % every == 0 or use_student
        img = rig.capture() if need_img else None
        if rules >= 2:
            cmd_now = int(tracker(env))
            cmd = cmd_now if need_img else 0
        else:
            cmd = int(command_at(env)) if need_img else 0  # 1.0.0 그대로
        if k % every == 0:
            rows["img"].append(img)
            rows["speed"].append(speed)
            rows["cmd"].append(cmd)
            rows["wp"].append(wp)
            rows["k"].append(k)
        if use_student:
            action = list(follow_waypoints(student(img, speed, cmd), speed, max_steer_rad(env), fparams))
        else:
            action = list(t_action)
            if steer_noise > 0:
                noise += -alpha * noise + steer_noise * math.sqrt(2 * alpha) * float(rng.normal())
                action[0] = float(np.clip(action[0] + noise, -1.0, 1.0))
        _, _, terminated, truncated, _ = env.step(action)
        if terminated or truncated:
            break
    return {k: np.asarray(v) for k, v in rows.items()}


def _check_dev(split: str, seeds: Sequence[int] = ()) -> None:
    if split != "dev" or any(s not in SPLIT_SEEDS["dev"] for s in seeds):
        raise ValueError(TEST_REFUSED)
    if any(s in VAL_SEEDS for s in seeds):
        raise ValueError(VAL_REFUSED)


def _check_real_entries(entries: Sequence[dict], db: Path) -> None:
    """실제 장면은 db 옆 장면 목록(scenes.json)이 개발용이고, 장면이 그 목록의 학습 범위에 있을 때만 모은다."""
    listing_path = Path(db).parent / "scenes.json"
    if not listing_path.exists():
        raise ValueError(f"실제 장면 목록({listing_path.name})이 db 옆에 없어 개발용인지 확인할 수 없습니다")
    listing = json.loads(listing_path.read_text("utf-8"))
    if listing.get("split") != "dev":
        raise ValueError(TEST_REFUSED)
    included = [e for e in listing.get("scenes", []) if e.get("included")]
    train = {(e["number"], e["name"]) for e in included[REAL_TRAIN]}
    val = {(e["number"], e["name"]) for e in included[REAL_VAL]}
    for e in entries:
        key = (e["number"], e["name"])
        if key in val:
            raise ValueError(VAL_REFUSED)
        if key not in train:
            raise ValueError(f"개발용 목록의 학습 범위에 없는 장면입니다: {e['number']}")


def _check_student_rules(student_model: Path | None, rules: int) -> None:
    """DAgger: 학생은 같은 규칙 판의 신호·추종기로 운전해야 한다 — 다른 판 학생의 상태 분포는 이 판의 데이터가 아니다."""
    if student_model is None:
        return
    rec = Path(student_model).with_suffix(".json")
    student_rules = rules_of(json.loads(rec.read_text("utf-8"))) if rec.exists() else 1
    if student_rules != rules:
        raise ValueError(f"학생 모델의 규칙 판({student_rules})이 수집 규칙 판({rules})과 다릅니다")


def _settings(tag: str, every: int, noise: float, beta: float, student_path: str | None, rules: int) -> dict:
    return {"tag": tag, "every": every, "noise": noise, "beta": beta,
            "student": Path(student_path).name if student_path else None, "rules": rules}


def _code_commit() -> str:
    from avp.runner import code_version

    return code_version()


def teacher_for(rules: int):
    """규칙 판의 선생님. 판 1·2(e2e 1.0.0·1.1.0)는 v2 1.0.0 — v2를 고쳐도 그 데이터를 다시 모을 수 있게."""
    from avp.drivers.v2_frenet import V2_1_0_0, V2Frenet

    if rules not in (1, 2):
        raise ValueError(f"규칙 판 {rules}의 선생님이 정해지지 않았습니다")
    return V2Frenet(V2_1_0_0)


def _job(job: tuple) -> str:
    """작업자 하나: 장면마다 새 env(결정론) → 수집 → 파일."""
    from avp.runner import code_version
    from avp.sim.camera import CameraRig, camera_env_config

    kind, spec, out_dir, tag, every, noise, beta, student_path, seed, rules = job
    teacher = teacher_for(rules)
    student = None
    if student_path:
        from avp.drivers.e2e import OnnxStudent

        student = OnnxStudent(Path(student_path))
    if kind == "pg":
        from avp.sim.env import make_env

        density, s = spec
        env = make_env("dev", density, camera_env_config())
        reset_seed, sid, max_steps = s, scene_id("dev", density, s), HORIZON
    else:
        from avp.sim.real import make_real_env, real_scene_id

        db, entry = spec
        env = make_real_env(Path(db), camera_env_config())
        reset_seed, sid, max_steps = entry["index"], real_scene_id("dev", entry["number"]), entry["steps"] - 1
    try:
        env.reset(seed=reset_seed)
        teacher.reset(env)
        rig = CameraRig(env)
        rows = collect_episode(env, rig, teacher, every=every, steer_noise=noise, student=student, beta=beta,
                               rng=np.random.default_rng(seed), max_steps=max_steps, rules=rules)
    finally:
        env.close()
    path = Path(out_dir) / f"{sid}-{tag}.npz"
    write_shard(path, rows, {"scene_id": sid, "split": "dev", "teacher": f"{teacher.name} {teacher.version}",
                             **_settings(tag, every, noise, beta, student_path, rules), "code_commit": code_version()})
    return str(path)


def _pool_map(jobs: list[tuple], workers: int) -> list[str]:
    if not jobs:
        return []
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(min(workers, len(jobs)), maxtasksperchild=1) as pool:
        return sorted(pool.map(_job, jobs, chunksize=1))


def _valid_meta(path: Path) -> dict | None:
    try:
        return read_shard(path)[1]
    except Exception:  # noqa: BLE001 — 없거나 깨진 파일
        return None


def _run_jobs(jobs: list[tuple], sids: list[str], out_dir: Path, tag: str, workers: int, resume: bool) -> list[str]:
    """resume이면 이미 온전한 파일이 있는 장면은 건너뛴다(긴 수집을 끊긴 데서 이어서).

    이어받는 파일은 수집 설정(SETTING_KEYS)이 같아야 한다 — 다르면 한 묶음에 다른 데이터가 조용히 섞이므로 거부.
    코드 커밋만 다르면 경고하고 이어받는다(수집 도중 고친 코드가 데이터에 영향을 주는지는 사람이 판단)."""
    done = [str(Path(out_dir) / f"{sid}-{tag}.npz") for sid in sids]
    todo, kept, other_commits = [], [], set()
    commit = _code_commit() if resume else None
    for j, p in zip(jobs, done):
        meta = _valid_meta(Path(p)) if resume else None
        if meta is None:
            todo.append(j)
            continue
        want = _settings(*j[3:8], j[9])
        diff = [f"{k}={meta.get(k)!r}(지금 {want[k]!r})" for k in SETTING_KEYS if meta.get(k) != want[k]]
        if diff:
            raise ValueError(f"이어받기 불가: {Path(p).name}의 수집 설정이 다릅니다 — {', '.join(diff)}. "
                             "다른 폴더에 모으거나 그 파일을 지우세요")
        if meta.get("code_commit") != commit:
            other_commits.add(str(meta.get("code_commit")))
        kept.append(p)
    if other_commits:
        print(f"경고: 이어받는 파일 중 다른 커밋({', '.join(sorted(other_commits))})에서 만든 것이 있습니다(지금 {commit})",
              file=sys.stderr)
    return sorted(kept + _pool_map(todo, workers))


def collect(split: str, seeds: Sequence[int], densities: Sequence[str], out_dir: Path, *, tag: str, every: int = 2,
            noise: float = 0.0, beta: float = 1.0, student_model: Path | None = None, workers: int = 4,
            seed: int = 0, resume: bool = False, rules: int = CURRENT_RULES) -> list[str]:
    """합성 개발용 장면들(시드 × 교통량)을 모은다."""
    _check_dev(split, seeds)
    _check_student_rules(student_model, rules)
    jobs = [("pg", (d, s), str(out_dir), tag, every, noise, beta, str(student_model) if student_model else None,
             seed * 100_003 + i, rules) for i, (d, s) in enumerate((d, s) for d in densities for s in seeds)]
    sids = [scene_id("dev", d, s) for d in densities for s in seeds]
    return _run_jobs(jobs, sids, out_dir, tag, workers, resume)


def collect_real(split: str, entries: Sequence[dict], db: Path, out_dir: Path, *, tag: str, every: int = 2,
                 noise: float = 0.0, beta: float = 1.0, student_model: Path | None = None, workers: int = 4,
                 seed: int = 0, resume: bool = False, rules: int = CURRENT_RULES) -> list[str]:
    """실제 장면(nuScenes 변환 DB) 개발용 entries를 모은다 — db 옆 목록이 개발용이고 학습 범위의 장면만."""
    _check_dev(split)
    _check_real_entries(entries, db)
    _check_student_rules(student_model, rules)
    jobs = [("real", (str(db), e), str(out_dir), tag, every, noise, beta, str(student_model) if student_model else None,
             seed * 100_003 + i, rules) for i, e in enumerate(entries)]
    from avp.sim.real import real_scene_id

    return _run_jobs(jobs, [real_scene_id("dev", e["number"]) for e in entries], out_dir, tag, workers, resume)
