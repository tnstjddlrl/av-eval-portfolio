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


def _one_frame_episode(others=()) -> Episode:
    ep = make_episode(n_frames=1, n_others=0)
    f = ep.frames[0]
    return Episode(meta=ep.meta, frames=(Frame(t=f.t, ego=f.ego, others=tuple(others), plan=None),),
                   outcome=ep.outcome, metrics=ep.metrics)


def test_vehicle_row_is_unchanged_and_others_carry_kind():
    ep = _one_frame_episode(others=(Agent(0, 1, 2, 0, 4.5, 1.9, 3), Agent(1, 5, 2, 0, 0.7, 0.7, 1.2, kind="pedestrian")))
    rows = episode_to_json(ep)["frames"]["others"][0]
    assert len(rows[0]) == 7 and rows[1][7] == 1


def test_optional_meta_is_omitted_when_none():
    meta = episode_to_json(_one_frame_episode())["meta"]
    assert "location" not in meta and "source_scene" not in meta


def test_real_meta_is_written():
    ep = _one_frame_episode()
    from dataclasses import replace
    real = Episode(meta=replace(ep.meta, density="real", location="boston-seaport", source_scene="scene-0103"),
                   frames=ep.frames, outcome=ep.outcome, metrics=ep.metrics)
    meta = episode_to_json(real)["meta"]
    assert meta["location"] == "boston-seaport" and meta["source_scene"] == "scene-0103" and meta["density"] == "real"


def test_live_rows_match_episode_rows():
    """실시간 frame 메시지와 결과 파일이 같은 행 함수를 쓴다 — 프레임 형식은 하나."""
    from avp.frames import agent_row, ego_row, plan_rows

    ep = make_episode(n_frames=2, n_others=3, plan_points=30)
    js = episode_to_json(ep)
    f = ep.frames[0]
    assert js["frames"]["ego"][0] == ego_row(f.ego)
    assert js["frames"]["others"][0] == [agent_row(a) for a in f.others]
    assert js["frames"]["plan"][0] == plan_rows(f.plan)
    assert plan_rows(None) is None


def test_mode_and_blockers_columns_only_when_a_driver_reports_them():  # 12-09: 비상 감속 갈래·막은 물체
    from avp.frames import MODE_BLOCKED, MODE_PLAN

    ep = make_episode(n_frames=3, n_others=1)
    plain = episode_to_json(ep)["frames"]
    assert "mode" not in plain and "blockers" not in plain  # 알려 주지 않는 운전자의 결과 파일은 예전과 같은 바이트
    fr = list(ep.frames)
    fr[0] = Frame(t=fr[0].t, ego=fr[0].ego, others=fr[0].others, plan=fr[0].plan, mode=MODE_PLAN)
    fr[1] = Frame(t=fr[1].t, ego=fr[1].ego, others=fr[1].others, plan=fr[1].plan, mode=MODE_BLOCKED, blockers=(0,))
    d = episode_to_json(Episode(meta=ep.meta, frames=tuple(fr), outcome=ep.outcome, metrics=ep.metrics))["frames"]
    assert d["mode"] == [MODE_PLAN, MODE_BLOCKED, None]  # 마지막 프레임(끝 상태)은 판단 없음
    assert d["blockers"] == [None, [0], None]
