"""프레임·지도·에피소드 형식과 gzip 직렬화 테스트."""
import math

from avp.frames import (
    Agent,
    Ego,
    Episode,
    EpisodeMeta,
    Frame,
    episode_to_json,
    read_gz_json,
    write_gz_json,
)


def make_episode(n_frames: int, n_others: int, plan_points: int | None = 10, smooth: bool = False) -> Episode:
    """테스트용 에피소드. smooth=True면 등속 직선 운동(실제 궤적처럼 압축이 잘 됨)."""
    frames = []
    for i in range(n_frames):
        t = i * 0.1
        if smooth:
            ego = Ego(x=10.0 * t, y=0.0, heading=0.0, speed=10.0, steer=0.0, throttle=0.1)
        else:
            ego = Ego(x=1.23456 + i, y=-7.891011, heading=0.123456, speed=3.14159, steer=0.4567, throttle=-0.2345)
        others = tuple(
            Agent(id=k, x=10.0 * t + 15.0 * k, y=3.5 * (k % 3), heading=0.0, length=4.5, width=1.85, speed=10.0)
            for k in range(n_others)
        )
        plan = None if plan_points is None else tuple((ego.x + j, ego.y) for j in range(plan_points))
        frames.append(Frame(t=t, ego=ego, others=others, plan=plan))
    meta = EpisodeMeta(
        scene_id="dev-low-00000", split="dev", density="low", seed=0, driver="v1",
        driver_version="1.0.0-dev", dt=0.1, metadrive_version="0.4.3", code_commit="abc1234",
    )
    return Episode(meta=meta, frames=tuple(frames), outcome="arrived", metrics={"route_completion": 1.0})


def test_roundtrip_keeps_values_rounded(tmp_path):
    ep = make_episode(n_frames=3, n_others=2)
    n = write_gz_json(episode_to_json(ep), tmp_path / "a" / "e.json.gz")
    d = read_gz_json(tmp_path / "a" / "e.json.gz")
    e0 = ep.frames[0].ego
    assert d["schema"] == "avp.episode/1" and n > 0 and len(d["frames"]["t"]) == 3
    assert d["frames"]["ego"][0] == [1.23, -7.89, 0.123, 3.14, 0.46, -0.23]
    assert d["frames"]["others"][0][1] == [1, 15.0, 3.5, 0.0, 4.5, 1.85, 10.0]
    assert d["meta"]["scene_id"] == "dev-low-00000" and d["outcome"] == "arrived"
    assert not math.isnan(e0.x)


def test_same_input_same_bytes(tmp_path):
    ep = make_episode(n_frames=5, n_others=3)
    write_gz_json(episode_to_json(ep), tmp_path / "1.gz")
    write_gz_json(episode_to_json(ep), tmp_path / "2.gz")
    assert (tmp_path / "1.gz").read_bytes() == (tmp_path / "2.gz").read_bytes()


def test_plan_is_capped_at_20_points_keeping_ends():
    plan = episode_to_json(make_episode(n_frames=1, n_others=0, plan_points=80))["frames"]["plan"][0]
    assert len(plan) == 20
    assert plan[0] == [1.23, -7.89] and plan[-1] == [80.23, -7.89]


def test_none_plan_and_empty_others_serialize():
    d = episode_to_json(make_episode(n_frames=2, n_others=0, plan_points=None))
    assert d["frames"]["plan"] == [None, None] and d["frames"]["others"] == [[], []]


def test_long_dense_episode_fits_1mb_budget(tmp_path):
    ep = make_episode(n_frames=1000, n_others=40, plan_points=20, smooth=True)  # 100초, 주변 차 40대
    assert write_gz_json(episode_to_json(ep), tmp_path / "big.json.gz") <= 1_000_000
