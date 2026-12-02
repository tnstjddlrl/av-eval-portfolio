"""에피소드 지표와 신뢰구간 테스트."""
import math

import pytest

from avp.frames import Ego, Frame
from avp.metrics import aggregate, bootstrap_mean_ci, episode_metrics, wilson_interval


def _frame(t, x, y, h, v):
    return Frame(t=t, ego=Ego(x=x, y=y, heading=h, speed=v, steer=0.0, throttle=0.0), others=(), plan=None)


def straight_frames(n, v, dt):
    return [_frame(i * dt, v * i * dt, 0.0, 0.0, v) for i in range(n)]


def turn_frames(n, v, yaw_rate, dt):
    return [_frame(i * dt, 0.0, 0.0, yaw_rate * i * dt, v) for i in range(n)]


def frames_crossing_pi(v, dt):
    # heading이 π 근처에서 -π로 넘어가는 완만한 회전(실제 yaw rate 0.1 rad/s)
    hs = [math.pi - 0.05 + 0.01 * i for i in range(10)]
    hs = [h - 2 * math.pi if h > math.pi else h for h in hs]
    return [_frame(i * dt, 0.0, 0.0, h, v) for i, h in enumerate(hs)]


def test_constant_speed_straight_has_zero_jerk_and_lat():
    m = episode_metrics(straight_frames(n=50, v=10.0, dt=0.1), 1.0, [1.0] * 50, 0.1)
    assert m["max_abs_jerk"] == pytest.approx(0.0, abs=1e-6)
    assert m["max_abs_lat_acc"] == pytest.approx(0.0, abs=1e-6)
    assert m["avg_speed_kmh"] == pytest.approx(36.0)
    assert m["duration_s"] == pytest.approx(5.0)
    assert m["act_ms_mean"] == pytest.approx(1.0) and m["act_ms_p95"] == pytest.approx(1.0)


def test_constant_turn_lat_acc_is_v_times_yaw_rate():
    m = episode_metrics(turn_frames(n=50, v=10.0, yaw_rate=0.1, dt=0.1), 1.0, None, 0.1)
    assert m["max_abs_lat_acc"] == pytest.approx(1.0, rel=1e-3)


def test_jerk_from_speed_change():
    # 속도 0,0,0,1,2,3 (dt=1) → 가속 0,0,1,1,1 → 저크 0,1,0,0 → 최대 1
    fr = [_frame(float(i), 0.0, 0.0, 0.0, v) for i, v in enumerate([0, 0, 0, 1, 2, 3])]
    assert episode_metrics(fr, 0.5, None, 1.0)["max_abs_jerk"] == pytest.approx(1.0)


def test_heading_wraparound_is_not_a_spike():
    assert episode_metrics(frames_crossing_pi(v=10.0, dt=0.1), 1.0, None, 0.1)["max_abs_lat_acc"] < 5.0


@pytest.mark.parametrize("n", [1, 2])  # Review Focus 2
def test_tiny_episode_is_finite(n):
    m = episode_metrics(straight_frames(n=n, v=3.0, dt=0.1), 0.0, [0.5] * n, 0.1)
    assert all(math.isfinite(v) for v in m.values())


def test_stuck_car_has_near_zero_avg_speed():  # Review Focus 3
    m = episode_metrics(straight_frames(n=1000, v=0.0, dt=0.1), 0.02, [1.0] * 1000, 0.1)
    assert m["avg_speed_kmh"] == pytest.approx(0.0) and m["duration_s"] == pytest.approx(100.0)


def test_no_act_times_means_no_act_keys():
    m = episode_metrics(straight_frames(n=5, v=1.0, dt=0.1), 1.0, None, 0.1)
    assert "act_ms_mean" not in m and "act_ms_p95" not in m


def test_wilson_5_of_100():
    lo, hi = wilson_interval(5, 100)
    assert lo == pytest.approx(0.0215, abs=1e-3) and hi == pytest.approx(0.1118, abs=1e-3)


def test_wilson_empty():
    assert wilson_interval(0, 0) == (0.0, 1.0)


def test_bootstrap_is_seeded_and_brackets_mean():
    vals = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert bootstrap_mean_ci(vals) == bootstrap_mean_ci(vals)
    lo, hi = bootstrap_mean_ci(vals)
    assert lo <= 3.0 <= hi and lo < hi


def test_bootstrap_edge_sizes():
    assert bootstrap_mean_ci([]) == (0.0, 0.0)
    assert bootstrap_mean_ci([7.0]) == (7.0, 7.0)


def _row(scene_id, density, outcome, rc, act=None):
    r = {"scene_id": scene_id, "driver": "v1", "split": "dev", "density": density, "outcome": outcome,
         "route_completion": rc, "avg_speed_kmh": 40.0, "duration_s": 30.0, "max_abs_jerk": 1.0,
         "max_abs_lat_acc": 0.5}
    if act is not None:
        r["act_ms_mean"] = act
    return r


def sample_rows():
    return [_row("dev-low-00000", "low", "arrived", 1.0, 1.0),
            _row("dev-low-00001", "low", "crash_object", 0.4, 1.2),
            _row("dev-mid-00000", "mid", "crash_vehicle", 0.2, 0.8)]


def test_aggregate_groups_and_crash_rate():
    out = aggregate(sample_rows())
    g = {(x["driver"], x["split"], x["density"]): x for x in out["groups"]}
    assert {("v1", "dev", "low"), ("v1", "dev", "mid"), ("v1", "dev", "all")} <= set(g)
    allg = g[("v1", "dev", "all")]
    assert allg["n"] == 3
    assert allg["rates"]["crash"]["value"] == pytest.approx(2 / 3)
    assert allg["rates"]["arrived"]["value"] == pytest.approx(1 / 3)
    assert allg["rates"]["timeout"]["value"] == pytest.approx(0.0)
    assert allg["means"]["route_completion"]["value"] == pytest.approx((1.0 + 0.4 + 0.2) / 3)
    assert "duration_s" in allg["means"] and "act_ms_mean" in allg["means"]
    lo, hi = allg["rates"]["crash"]["lo"], allg["rates"]["crash"]["hi"]
    assert lo < 2 / 3 < hi


def test_aggregate_omits_missing_act_time():
    rows = [{k: v for k, v in r.items() if k != "act_ms_mean"} | {"driver": "reference"} for r in sample_rows()]
    allg = next(x for x in aggregate(rows)["groups"] if x["density"] == "all")
    assert "act_ms_mean" not in allg["means"]


def test_p95_jerk_ignores_single_pedal_step():
    # 100프레임 등속 중 한 번만 속도가 0.5 튐 → 최대 저크는 크지만 95% 값은 0
    speeds = [10.0] * 100
    speeds[50] = 10.5
    fr = [_frame(i * 0.1, 0.0, 0.0, 0.0, v) for i, v in enumerate(speeds)]
    m = episode_metrics(fr, 1.0, None, 0.1)
    assert m["max_abs_jerk"] == pytest.approx(100.0)
    assert m["p95_abs_jerk"] == pytest.approx(0.0, abs=1e-9)


def test_aggregate_includes_p95_jerk():
    rows = [r | {"p95_abs_jerk": 2.0} for r in sample_rows()]
    allg = next(x for x in aggregate(rows)["groups"] if x["density"] == "all")
    assert allg["means"]["p95_abs_jerk"]["value"] == pytest.approx(2.0)


def test_all_group_excludes_real_scenes():
    from avp.metrics import aggregate

    def _row(driver, split, density, outcome):
        return {"driver": driver, "split": split, "density": density, "outcome": outcome, "route_completion": 1.0}

    rows = [_row("v2", "dev", "mid", "arrived"), _row("v2", "dev", "real", "crash_vehicle")]
    g = {x["density"]: x for x in aggregate(rows)["groups"]}
    assert g["all"]["n"] == 1 and g["real"]["n"] == 1
