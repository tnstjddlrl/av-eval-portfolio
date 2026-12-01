"""평가 세트 정의와 MetaDrive 환경 생성."""
from __future__ import annotations

DENSITY = {"low": 0.05, "mid": 0.15, "high": 0.30}
SPLIT_SEEDS = {"dev": range(0, 100), "test": range(10_000, 10_100)}
DT = 0.1  # MetaDrive 한 스텝 = 물리 0.02초 × 5회
HORIZON = 1000  # 100초


def scene_id(split: str, density: str, seed: int) -> str:
    return f"{split}-{density}-{seed:05d}"


def make_env(split: str, density: str, extra_config: dict | None = None):
    """평가 세트 한 조합(분할 × 교통량)의 MetaDrive 환경. 화면 없이 돈다."""
    from metadrive.envs import MetaDriveEnv  # 무거운 import는 필요할 때만

    seeds = SPLIT_SEEDS[split]
    config = dict(
        use_render=False,
        map=3,
        horizon=HORIZON,
        traffic_density=DENSITY[density],
        start_seed=seeds.start,
        num_scenarios=len(seeds),
        log_level=50,
    )
    config.update(extra_config or {})
    return MetaDriveEnv(config)
