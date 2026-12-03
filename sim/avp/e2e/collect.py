"""E2E 데이터 수집: 선생님(v2)이 운전하며 라벨을 붙인다. 개발용만.

- 행동 복제(bc): 선생님이 그대로 운전.
- DART(dart): 실행하는 조향에만 OU 잡음을 더한다 → 선생님이 흔들린 상태에서 되돌아오는 라벨이 생긴다(라벨은 잡음 없음).
- DAgger(dagger-rN): 매 스텝 확률 β로 선생님, 아니면 학생이 운전하고, 라벨은 늘 선생님.
"""
from __future__ import annotations

import math
import multiprocessing
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

from avp.e2e.commands import command_at
from avp.e2e.follow import follow_waypoints
from avp.e2e.labels import teacher_waypoints
from avp.e2e.shards import is_valid_shard, write_shard
from avp.sim.env import HORIZON, SPLIT_SEEDS, scene_id
from avp.sim.extract import max_steer_rad

TEST_REFUSED = "시험용 세트는 E2E 수집·학습에 쓰지 않습니다(개발용만)"
OU_TAU = 1.0  # 잡음 상관 시간(초)

Student = Callable[[np.ndarray, float, int], np.ndarray]  # (이미지, 속도, 안내 신호) → 웨이포인트(6,2)


def collect_episode(env, rig, teacher, *, every: int = 2, steer_noise: float = 0.0, student: Student | None = None,
                    beta: float = 1.0, rng: np.random.Generator | None = None, max_steps: int = HORIZON) -> dict:
    """reset·teacher.reset·CameraRig까지 된 env로 한 장면을 끝까지(또는 max_steps+1 스텝) 돈다."""
    rng = rng or np.random.default_rng(0)
    rows: dict[str, list] = {"img": [], "speed": [], "cmd": [], "wp": [], "k": []}
    noise = 0.0
    alpha = 0.1 / OU_TAU
    for k in range(max_steps + 1):
        t_action, _ = teacher.act(env)
        wp = teacher_waypoints(teacher, env)
        speed = float(env.agent.speed)
        use_student = student is not None and rng.random() >= beta
        need_img = k % every == 0 or use_student
        img = rig.capture() if need_img else None
        cmd = int(command_at(env)) if need_img else 0
        if k % every == 0:
            rows["img"].append(img)
            rows["speed"].append(speed)
            rows["cmd"].append(cmd)
            rows["wp"].append(wp)
            rows["k"].append(k)
        if use_student:
            action = list(follow_waypoints(student(img, speed, cmd), speed, max_steer_rad(env)))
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


def _job(job: tuple) -> str:
    """작업자 하나: 장면마다 새 env(결정론) → 수집 → 파일."""
    from avp.drivers import DRIVERS
    from avp.runner import code_version
    from avp.sim.camera import CameraRig, camera_env_config

    kind, spec, out_dir, tag, every, noise, beta, student_path, seed = job
    teacher = DRIVERS["v2"]()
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
                               rng=np.random.default_rng(seed), max_steps=max_steps)
    finally:
        env.close()
    path = Path(out_dir) / f"{sid}-{tag}.npz"
    write_shard(path, rows, {"scene_id": sid, "split": "dev", "tag": tag, "teacher": f"{teacher.name} {teacher.version}",
                             "every": every, "noise": noise, "beta": beta,
                             "student": Path(student_path).name if student_path else None,
                             "code_commit": code_version()})
    return str(path)


def _pool_map(jobs: list[tuple], workers: int) -> list[str]:
    if not jobs:
        return []
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(min(workers, len(jobs)), maxtasksperchild=1) as pool:
        return sorted(pool.map(_job, jobs, chunksize=1))


def _run_jobs(jobs: list[tuple], sids: list[str], out_dir: Path, tag: str, workers: int, resume: bool) -> list[str]:
    """resume이면 이미 온전한 파일이 있는 장면은 건너뛴다(긴 수집을 끊긴 데서 이어서)."""
    done = [str(Path(out_dir) / f"{sid}-{tag}.npz") for sid in sids]
    todo = [j for j, p in zip(jobs, done) if not (resume and is_valid_shard(Path(p)))]
    kept = [p for p in done if resume and is_valid_shard(Path(p))]
    return sorted(kept + _pool_map(todo, workers))


def collect(split: str, seeds: Sequence[int], densities: Sequence[str], out_dir: Path, *, tag: str, every: int = 2,
            noise: float = 0.0, beta: float = 1.0, student_model: Path | None = None, workers: int = 4,
            seed: int = 0, resume: bool = False) -> list[str]:
    """합성 개발용 장면들(시드 × 교통량)을 모은다."""
    _check_dev(split, seeds)
    jobs = [("pg", (d, s), str(out_dir), tag, every, noise, beta, str(student_model) if student_model else None,
             seed * 100_003 + i) for i, (d, s) in enumerate((d, s) for d in densities for s in seeds)]
    sids = [scene_id("dev", d, s) for d in densities for s in seeds]
    return _run_jobs(jobs, sids, out_dir, tag, workers, resume)


def collect_real(split: str, entries: Sequence[dict], db: Path, out_dir: Path, *, tag: str, every: int = 2,
                 noise: float = 0.0, beta: float = 1.0, student_model: Path | None = None, workers: int = 4,
                 seed: int = 0, resume: bool = False) -> list[str]:
    """실제 장면(nuScenes 변환 DB) 개발용 entries를 모은다."""
    _check_dev(split)
    jobs = [("real", (str(db), e), str(out_dir), tag, every, noise, beta, str(student_model) if student_model else None,
             seed * 100_003 + i) for i, e in enumerate(entries)]
    from avp.sim.real import real_scene_id

    return _run_jobs(jobs, [real_scene_id("dev", e["number"]) for e in entries], out_dir, tag, workers, resume)
