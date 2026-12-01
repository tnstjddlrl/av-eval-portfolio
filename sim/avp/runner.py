"""평가 러너: 운전자 × 평가 세트를 돌려 에피소드 파일과 지도 파일을 쓴다."""
from __future__ import annotations

import importlib.metadata
import math
import multiprocessing
import subprocess
import time
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path

from avp.drivers import DRIVERS
from avp.drivers.base import Driver
from avp.failure import classify_failure
from avp.sim.mapcheck import blocked_route
from avp.frames import Episode, EpisodeMeta, MapGeometry, episode_to_json, map_to_json, read_gz_json, write_gz_json
from avp.metrics import episode_metrics
from avp.sim.env import DT, HORIZON, SPLIT_SEEDS, make_env, scene_id
from avp.sim.extract import extract_frame, extract_map, outcome_from_info, route_completion

_REPO = Path(__file__).resolve().parents[2]


def code_version() -> str:
    """코드 버전(커밋에 커밋되지 않은 변경이 있으면 -dirty)."""
    try:
        r = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=_REPO, capture_output=True, text=True,
                           check=True)
        return r.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def run_episode(driver: Driver, env, split: str, density: str, seed: int) -> tuple[Episode, MapGeometry]:
    """이미 만든 env로 한 장면을 끝까지 돌린다(최대 HORIZON+1 스텝)."""
    env.reset(seed=seed)
    driver.reset(env)
    blocked = blocked_route(env)  # 실선이 모든 차선을 가로막은 경로 조각 (지도 결함)
    geometry = extract_map(env)
    id_map: dict[str, int] = {}
    frames = []
    act_ms: list[float] = []
    info: dict = {}
    truncated = False
    for k in range(HORIZON + 1):
        t0 = time.perf_counter()
        action, plan = driver.act(env)
        act_ms.append((time.perf_counter() - t0) * 1000.0)
        frames.append(extract_frame(env, round(k * DT, 6), plan, id_map))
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
    lane_index = env.agent.lane.index if getattr(env.agent, "lane", None) is not None else None
    end_node = lane_index[1] if lane_index else None
    failure = classify_failure(outcome, last.ego, last.others, end_node, yaw_rate,
                               end_segment=(lane_index[0], lane_index[1]) if lane_index else None, blocked=blocked)
    metrics = episode_metrics(frames, route_completion(env), act_ms if driver.measures_act_time else None, DT)
    meta = EpisodeMeta(
        scene_id=scene_id(split, density, seed), split=split, density=density, seed=seed, driver=driver.name,
        driver_version=driver.version, dt=DT, metadrive_version=importlib.metadata.version("metadrive-simulator"),
        code_commit=code_version(),
    )
    return Episode(meta=meta, frames=tuple(frames), outcome=outcome, metrics=metrics, failure=failure), geometry


def make_driver(name: str, params: Sequence[str] | None = None) -> Driver:
    """운전자 만들기. params는 v1 실험 설정(["k_lookahead=0.5", ...])."""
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
    driver_name, split, density, seeds, out, params = job
    out_dir = Path(out)
    driver = make_driver(driver_name, params)
    written = []
    for seed in seeds:
        env = make_env(split, density, driver.env_config())
        try:
            ep, geometry = run_episode(driver, env, split, density, seed)
        finally:
            env.close()
        path = out_dir / "runs" / driver_name / f"{ep.meta.scene_id}.json.gz"
        write_gz_json(episode_to_json(ep), path)
        map_path = out_dir / "maps" / f"{ep.meta.scene_id}.json.gz"
        if not map_path.exists():
            write_gz_json(map_to_json(geometry), map_path)
        written.append(str(path))
    return written


def run_suite(driver_name: str, split: str, densities: Sequence[str], out_dir: Path, workers: int = 6,
              limit: int | None = None, driver_params: Sequence[str] | None = None) -> list[Path]:
    """평가 세트를 병렬로 돌린다. limit은 (split, density) 조합마다 앞에서 N개 시드."""
    seeds_by_density = {d: list(SPLIT_SEEDS[split])[:limit] for d in densities}
    total = sum(len(s) for s in seeds_by_density.values())
    if total == 0:
        return []
    size = max(1, math.ceil(total / max(1, workers)))
    params = list(driver_params or [])
    jobs = [(driver_name, split, d, seeds[i:i + size], str(out_dir), params)
            for d, seeds in seeds_by_density.items() for i in range(0, len(seeds), size)]
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(min(workers, len(jobs)), maxtasksperchild=1) as pool:
        results = pool.map(_run_chunk, jobs, chunksize=1)
    return sorted(Path(p) for chunk in results for p in chunk)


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
