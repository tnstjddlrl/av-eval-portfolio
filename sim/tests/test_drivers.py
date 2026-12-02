"""운전자(참고선 IDM, v1 차선 유지) 테스트."""
import numpy as np
import pytest

from avp.drivers import DRIVERS
from avp.drivers.reference_idm import ReferenceIDM
from avp.drivers.v1_lane_keep import V1LaneKeep

pytestmark = pytest.mark.metadrive


def drive(md_env, driver, steps, extra=None, seed=0):
    env = md_env("dev", "low", {**driver.env_config(), **(extra or {})})
    env.reset(seed=seed)
    driver.reset(env)
    p0 = np.array(env.agent.position)
    info = {}
    for _ in range(steps):
        action, _ = driver.act(env)
        _, _, term, trunc, info = env.step(action)
        if term or trunc:
            break
    return env, float(np.hypot(*(np.array(env.agent.position) - p0))), info


def test_registry_has_both_drivers():
    assert DRIVERS["reference"]().name == "reference" and DRIVERS["v1"]().name == "v1"
    assert DRIVERS["reference"]().measures_act_time is False and DRIVERS["v1"]().measures_act_time is True


def test_reference_idm_moves_forward(md_env):
    _, dist, _ = drive(md_env, ReferenceIDM(), 100)
    assert dist > 20.0


def test_v1_drives_without_leaving_road(md_env):
    _, dist, info = drive(md_env, V1LaneKeep(), 300)
    assert dist > 50.0 and not info.get("out_of_road", False) and not info.get("crash_vehicle", False)


def test_v1_reaches_target_speed_with_no_traffic(md_env):  # Review Focus 4
    # 곡선 앞 감속이 끼지 않도록 직선 지도에서 (앞차 없음 → 목표 속도)
    env, _, _ = drive(md_env, V1LaneKeep(), 150, extra={"traffic_density": 0.0, "map": "SSSSSS"})
    assert abs(env.agent.speed_km_h - 50.0) < 8.0


def test_v1_returns_plan_points(md_env):
    env = md_env("dev", "low")
    env.reset(seed=0)
    d = V1LaneKeep()
    d.reset(env)
    _, plan = d.act(env)
    assert plan is not None and 2 <= len(plan) <= 20


def test_v1_params_from_strings_and_version_tag():
    from avp.drivers.v1_lane_keep import V1Params, parse_v1_params

    p = parse_v1_params(["k_lookahead=0.5", "a_lat_max=3.0"])
    assert p == V1Params(k_lookahead=0.5, a_lat_max=3.0)
    assert V1LaneKeep(p).version.endswith("+a_lat_max=3.0,k_lookahead=0.5")
    assert parse_v1_params(["a_lat_max=none"]).a_lat_max is None
    assert V1LaneKeep().version == V1LaneKeep.version


def test_v1_uses_vehicle_rear_axle_and_wheelbase(md_env):
    env = md_env("dev", "low")
    env.reset(seed=0)
    d = V1LaneKeep()
    d.reset(env)
    assert d.wheelbase == pytest.approx(1.05234 + 1.4166)
    assert d.rear_offset == pytest.approx(1.4166)


def test_v1_default_slows_for_curves():
    from avp.drivers.v1_lane_keep import V1Params

    assert V1Params().a_lat_max == 2.0  # 결정 기록 0002: 개발용 세트 비교로 곡선 앞 감속을 기본으로


def test_reference_uses_trajectory_idm_on_real_scenes():
    from metadrive.policy.idm_policy import IDMPolicy, TrajectoryIDMPolicy

    assert ReferenceIDM().env_config(real=True)["agent_policy"] is TrajectoryIDMPolicy
    assert ReferenceIDM().env_config()["agent_policy"] is IDMPolicy


def test_human_is_rejected_on_generated_maps():
    from avp.drivers.human_replay import HumanReplay

    with pytest.raises(ValueError, match="실제 장면에서만"):
        HumanReplay().env_config()
    assert DRIVERS["human"]().name == "human" and DRIVERS["human"]().measures_act_time is False


def test_every_driver_accepts_real_flag():
    for name in ("v1", "v2"):
        assert DRIVERS[name]().env_config(real=True) == {}
