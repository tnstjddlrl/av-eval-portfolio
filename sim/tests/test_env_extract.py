"""MetaDrive 환경과 추출 계층 테스트."""
import math

import numpy as np
import pytest

from avp.control import accel_to_throttle
from avp.sim.extract import (
    STEER_SIGN,
    extract_frame,
    extract_map,
    lead_in_lane,
    max_steer_rad,
    outcome_from_info,
    reference_path,
    route_completion,
)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


@pytest.mark.metadrive
def test_env_can_be_recreated_in_one_process(md_env):
    md_env("dev", "low").reset(seed=0)
    md_env.close_all()
    env = md_env("dev", "low")
    env.reset(seed=1)
    assert env.agent is not None


@pytest.mark.metadrive
def test_steer_sign_and_max_steer(md_env):
    env = md_env("dev", "low")
    env.reset(seed=0)
    h0 = env.agent.heading_theta
    for _ in range(30):
        env.step([0.5, 0.5])
    assert np.sign(wrap(env.agent.heading_theta - h0)) == STEER_SIGN
    assert max_steer_rad(env) == pytest.approx(np.deg2rad(40.0))


@pytest.mark.metadrive
def test_map_frame_and_path(md_env):
    env = md_env("dev", "mid")
    env.reset(seed=0)
    m = extract_map(env)
    assert len(m.lines) > 0 and {ln.kind for ln in m.lines} <= {"solid", "broken", "edge"}
    assert {"broken", "edge"} <= {ln.kind for ln in m.lines}
    assert all(np.isfinite(p).all() for ln in m.lines for p in ln.pts)
    path = reference_path(env)
    assert np.hypot(*(path[0] - np.array(env.agent.position))) < 2.0 and len(path) >= 40
    steps = np.hypot(*np.diff(path, axis=0).T)
    assert steps.max() < 1.5  # 차선 조각 경계에서 끊기지 않음
    f = extract_frame(env, 0.0, None, {})
    assert f.ego.speed >= 0 and len(f.others) > 0
    assert all(np.hypot(a.x - f.ego.x, a.y - f.ego.y) <= 80.0 for a in f.others)
    assert len({a.id for a in f.others}) == len(f.others)
    assert 0.0 <= route_completion(env) <= 1.0


@pytest.mark.metadrive
def test_frame_ids_are_stable_across_frames(md_env):
    env = md_env("dev", "mid")
    env.reset(seed=0)
    ids = {}
    f0 = extract_frame(env, 0.0, None, ids)
    env.step([0.0, 0.3])
    f1 = extract_frame(env, 0.1, None, ids)
    common = {a.id for a in f0.others} & {a.id for a in f1.others}
    assert common and all(i < len(ids) for i in common)


@pytest.mark.metadrive
def test_zero_traffic_scene_has_no_lead(md_env):  # Review Focus 4
    env = md_env("dev", "low", {"traffic_density": 0.0})
    env.reset(seed=0)
    assert lead_in_lane(env) is None and extract_frame(env, 0.0, None, {}).others == ()


@pytest.mark.parametrize("info,trunc,expected", [
    ({"crash_vehicle": True, "out_of_road": True}, False, "crash_vehicle"),
    ({"crash_building": True}, False, "crash_object"),
    ({"crash_human": True, "out_of_road": True}, False, "crash_object"),
    ({"crash_sidewalk": True}, False, "out_of_road"),
    ({"arrive_dest": True}, False, "arrived"),
    ({}, True, "timeout"),  # Review Focus 3
])
def test_outcome_priority(info, trunc, expected):
    assert outcome_from_info(info, trunc) == expected


@pytest.mark.metadrive
@pytest.mark.parametrize("target", [-1.5, -3.0, 1.0])
def test_commanded_accel_is_achieved(md_env, target):
    env = md_env("dev", "low", {"traffic_density": 0.0, "map": "SSSSSS"})
    env.reset(seed=0)
    while env.agent.speed < 10.0:
        env.step([0.0, 1.0])
    v0 = env.agent.speed
    for _ in range(5):
        env.step([0.0, accel_to_throttle(target)])
    assert (env.agent.speed - v0) / 0.5 == pytest.approx(target, abs=0.5)
