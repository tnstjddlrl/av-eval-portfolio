"""평가 러너: 운전자 × 평가 세트를 돌려 에피소드 파일과 지도 파일을 쓴다."""
from __future__ import annotations

import importlib.metadata
import math
import multiprocessing
import subprocess
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path

from avp.drivers import DRIVERS
from avp.drivers.base import Driver
from avp.failure import classify_failure
from avp.sim.mapcheck import blocked_route, ends_on_route
from avp.frames import (MODE_BLOCKED, Episode, EpisodeMeta, MapGeometry, episode_to_json, map_to_json, read_gz_json,
                        write_gz_json)
from avp.metrics import episode_metrics
from avp.sim.env import DT, HORIZON, SPLIT_SEEDS, make_env, scene_id
from avp.sim.extract import extract_frame, extract_map, is_real, outcome_from_info, route_completion
from avp.sim.real import load_scene_list, make_real_env, real_scene_id

_REPO = Path(__file__).resolve().parents[2]


def code_version() -> str:
    """코드 버전(커밋에 커밋되지 않은 변경이 있으면 -dirty)."""
    try:
        r = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=_REPO, capture_output=True, text=True,
                           check=True)
        return r.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def run_episode(driver: Driver, env, split: str, density: str, seed: int, *, reset_seed: int | None = None,
                horizon: int = HORIZON, location: str | None = None,
                source_scene: str | None = None, code_commit: str | None = None) -> tuple[Episode, MapGeometry]:
    """이미 만든 env로 한 장면을 끝까지 돌린다(최대 horizon+1 스텝).

    실제 장면: seed = nuScenes 장면 번호, reset_seed = DB 안의 순번, horizon = 기록 길이 − 1(기록이 끝나면 timeout).
    """
    env.reset(seed=seed if reset_seed is None else reset_seed)
    driver.reset(env)
    real = is_real(env)
    blocked = () if real else blocked_route(env)  # 실선이 가로막아 지날 틈이 없는 경로 조각 (지도 결함, 자체 생성 지도만)
    geometry = extract_map(env)
    id_map: dict[str, int] = {}
    frames = []
    act_ms: list[float] = []
    info: dict = {}
    truncated = False
    for k in range(horizon + 1):
        t0 = time.perf_counter()
        action, plan = driver.act(env)
        act_ms.append((time.perf_counter() - t0) * 1000.0)
        mode = getattr(driver, "last_mode", None)  # 판단 갈래를 알려 주는 운전자(v2)만
        frames.append(extract_frame(env, round(k * DT, 6), plan, id_map, mode=mode,
                                    blockers=tuple(driver.last_blockers) if mode == MODE_BLOCKED else None))
        _, _, terminated, truncated, info = env.step(action)
        if terminated or truncated:
            frames.append(extract_frame(env, round((k + 1) * DT, 6), None, id_map))
            break
    else:
        truncated = True
    outcome = outcome_from_info(info, truncated)
    last = frames[-1]
    yaw_rate = 0.0
    if len(frames) >= 2:
        dh = (last.ego.heading - frames[-2].ego.heading + math.pi) % (2 * math.pi) - math.pi
        yaw_rate = dh / DT
    lane_index = None if real or getattr(env.agent, "lane", None) is None else env.agent.lane.index
    end_node = lane_index[1] if lane_index else None
    # 끝 위치가 경로 밖 차선이면 '경로 안내와 다른 길'(자체 생성 지도만, 실패 장면만, 안내 신호를 받아 길을 고르는 운전자만 —
    # v1·v2·참고선은 경로를 직접 따라가므로 갈래를 고르지 않는다)
    on_route = (real or outcome == "arrived" or not getattr(driver, "follows_route_commands", False)
                or ends_on_route(env, last.ego.x, last.ego.y, last.ego.heading))
    failure = classify_failure(outcome, last.ego, last.others, end_node, yaw_rate,
                               end_segment=(lane_index[0], lane_index[1]) if lane_index else None, blocked=blocked,
                               real=real,
                               ego_size=(float(env.agent.top_down_length), float(env.agent.top_down_width)),  # 결정 기록 0017
                               on_route=on_route)
    metrics = episode_metrics(frames, route_completion(env), act_ms if driver.measures_act_time else None, DT)
    meta = EpisodeMeta(
        scene_id=real_scene_id(split, seed) if real else scene_id(split, density, seed), split=split, density=density,
        seed=seed, driver=driver.name, driver_version=driver.version, dt=DT,
        metadrive_version=importlib.metadata.version("metadrive-simulator"), code_commit=code_commit or code_version(),
        location=location, source_scene=source_scene,
        **(driver.model_meta() if hasattr(driver, "model_meta") else {}),
    )
    return Episode(meta=meta, frames=tuple(frames), outcome=outcome, metrics=metrics, failure=failure), geometry


def write_camera_video(frames: Sequence, path: Path, fps: int = 10) -> int:
    """카메라 프레임(RGB uint8, 같은 크기)을 H.264 mp4로. 프레임 i = 재생 시각 i × 0.1초. 바이트 수를 돌려준다."""
    if not frames:
        return 0
    h, w = frames[0].shape[:2]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "28", "-movflags", "+faststart", str(path)]
    data = b"".join(bytes(memoryview(f)) for f in frames)
    subprocess.run(cmd, input=data, check=True, timeout=120)
    return path.stat().st_size


def _save_camera(out_dir: Path, driver: Driver, ep: Episode) -> None:
    frames = getattr(driver, "frames", None)
    if frames:
        write_camera_video(frames, Path(out_dir) / "camera" / driver.name / f"{ep.meta.scene_id}.mp4")


def _warn_if_code_changed(start: str) -> None:
    end = code_version()
    if end != start:
        print(f"경고: 실행 도중 코드가 바뀌었습니다(시작 {start} → 끝 {end}). 결과에는 시작 커밋을 기록했습니다.",
              file=sys.stderr)


def make_driver(name: str, params: Sequence[str] | None = None, model: Path | str | None = None) -> Driver:
    """운전자 만들기. params는 v1 실험 설정(["k_lookahead=0.5", ...]), model은 e2e의 ONNX 파일."""
    if name == "e2e":
        if not model:
            raise ValueError("e2e 운전자는 --model(ONNX 파일)이 필요합니다")
        from avp.drivers.e2e import E2EDriver

        return E2EDriver(Path(model))
    if params:
        if name != "v1":
            raise ValueError("실험 설정(--v1)은 v1에만 쓸 수 있습니다")
        from avp.drivers.v1_lane_keep import V1LaneKeep, parse_v1_params

        return V1LaneKeep(parse_v1_params(list(params)))
    return DRIVERS[name]()


def _run_chunk(job: tuple) -> list[str]:
    """워커 하나가 맡은 시드들을 차례로 돌린다.

    장면마다 env를 새로 만든다: MetaDrive(Bullet 물리)는 reset 뒤에도 이전 장면의 상태가 조금 남아,
    env를 재사용하면 결과가 앞서 돌린 장면(= 워커 수)에 따라 미세하게 달라진다. 생성 비용은 약 0.1초.
    """
    driver_name, split, density, seeds, out, params, commit, model = job
    out_dir = Path(out)
    driver = make_driver(driver_name, params, model)
    written = []
    for seed in seeds:
        env = make_env(split, density, driver.env_config())
        try:
            ep, geometry = run_episode(driver, env, split, density, seed, code_commit=commit)
        finally:
            env.close()
        _save_camera(out_dir, driver, ep)
        written.append(_write_result(out_dir, driver_name, ep, geometry))
    return written


def run_suite(driver_name: str, split: str, densities: Sequence[str], out_dir: Path, workers: int = 6,
              limit: int | None = None, driver_params: Sequence[str] | None = None,
              model: Path | None = None, seeds: Sequence[int] | None = None) -> list[Path]:
    """평가 세트를 병렬로 돌린다. limit은 (split, density) 조합마다 앞에서 N개 시드."""
    base = list(seeds) if seeds is not None else list(SPLIT_SEEDS[split])
    if any(x not in SPLIT_SEEDS[split] for x in base):
        raise ValueError(f"{split} 세트에 없는 시드입니다")
    seeds_by_density = {d: base[:limit] for d in densities}
    total = sum(len(s) for s in seeds_by_density.values())
    if total == 0:
        return []
    size = max(1, math.ceil(total / max(1, workers)))
    params = list(driver_params or [])
    commit = code_version()  # 실행 전체에 커밋 하나 (도중에 문서를 고치거나 커밋해도 한 실행으로 기록되게)
    m = str(model) if model else None
    jobs = [(driver_name, split, d, ss[i:i + size], str(out_dir), params, commit, m)
            for d, ss in seeds_by_density.items() for i in range(0, len(ss), size)]
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(min(workers, len(jobs)), maxtasksperchild=1) as pool:
        results = pool.map(_run_chunk, jobs, chunksize=1)
    _warn_if_code_changed(commit)
    return sorted(Path(p) for chunk in results for p in chunk)


def _write_result(out_dir: Path, driver_name: str, ep: Episode, geometry: MapGeometry) -> str:
    path = out_dir / "runs" / driver_name / f"{ep.meta.scene_id}.json.gz"
    write_gz_json(episode_to_json(ep), path)
    map_path = out_dir / "maps" / f"{ep.meta.scene_id}.json.gz"
    if not map_path.exists():
        write_gz_json(map_to_json(geometry), map_path)
    return str(path)


def _run_real_chunk(job: tuple) -> list[str]:
    """워커 하나가 맡은 실제 장면들. 자체 생성 지도와 같은 이유로 장면마다 env를 새로 만든다."""
    driver_name, split, entries, db, out, params, commit, model = job
    driver = make_driver(driver_name, params, model)
    written = []
    for e in entries:
        env = make_real_env(Path(db), driver.env_config(real=True))
        try:
            ep, geometry = run_episode(driver, env, split, "real", e["number"], reset_seed=e["index"],
                                       horizon=e["steps"] - 1, location=e["location"], source_scene=e["name"],
                                       code_commit=commit)
        finally:
            env.close()
        _save_camera(Path(out), driver, ep)
        written.append(_write_result(Path(out), driver_name, ep, geometry))
    return written


def run_real_suite(driver_name: str, split: str, real_dir: Path, out_dir: Path, workers: int = 6,
                   limit: int | None = None, driver_params: Sequence[str] | None = None,
                   model: Path | None = None, entry_slice: slice | None = None) -> list[Path]:
    """실제 장면 세트(real_dir/<분할>/scenes.json의 포함 장면, 앞에서 limit개)를 병렬로 돌린다."""
    listing = load_scene_list(Path(real_dir), split)
    db = listing.get("db") or str(Path(real_dir) / split / "db")
    entries = [s for s in listing["scenes"] if s["included"]][entry_slice or slice(None)][:limit]
    if not entries:
        return []
    size = max(1, math.ceil(len(entries) / max(1, workers)))
    params = list(driver_params or [])
    commit = code_version()  # 실행 전체에 커밋 하나
    jobs = [(driver_name, split, entries[i:i + size], db, str(out_dir), params, commit, str(model) if model else None)
            for i in range(0, len(entries), size)]
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(min(workers, len(jobs)), maxtasksperchild=1) as pool:
        results = pool.map(_run_real_chunk, jobs, chunksize=1)
    _warn_if_code_changed(commit)
    return [Path(p) for chunk in results for p in chunk]


def summarize(data_dir: Path) -> str:
    """운전자·분할·교통량별 결과 개수와 평균 경로 완주율 표."""
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for path in sorted(Path(data_dir).glob("runs/*/*.json.gz")):
        d = read_gz_json(path)
        m = d["meta"]
        groups[(m["driver"], m["driver_version"], m["split"], m["density"])].append(d)
    lines = [f"{'운전자':<10}{'버전':<22}{'분할':<6}{'교통량':<7}{'n':>4}  {'완주율':>6}  결과"]
    for (driver, version, split, density), eps in sorted(groups.items()):
        counts = Counter(e["outcome"] for e in eps)
        rc = sum(e["metrics"]["route_completion"] for e in eps) / len(eps)
        outcome_text = ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
        lines.append(f"{driver:<10}{version:<22}{split:<6}{density:<7}{len(eps):>4}  {rc:>6.1%}  {outcome_text}")
    return "\n".join(lines)
