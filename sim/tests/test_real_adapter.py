"""실제 장면 환경 연결: 기록 경로를 기준선으로, 모든 주변 물체를 장애물로 (결정 기록 0008).

MetaDrive 내장 nuScenes 예제 중 mini_train 장면만 쓴다(scene-0103·0916은 시험용이라 쓰지 않음).
"""
import numpy as np
import pytest

from avp.drivers.v1_lane_keep import V1LaneKeep
from avp.drivers.v2_frenet import V2Frenet
from avp.sim.extract import (_others, agent_kind, current_lane_no, extract_map, is_real, lane_options,
                             planning_solid_points, reference_path)
from avp.sim.real import make_real_env, sample_db, sample_scene_list

pytestmark = pytest.mark.metadrive


@pytest.fixture
def open_scene():
    envs = []

    def _open(name: str, extra: dict | None = None):
        entry = next(s for s in sample_scene_list()["scenes"] if s["name"] == name and s["included"])
        while envs:
            envs.pop().close()  # 엔진 싱글턴: 새 env 전에 이전 env를 닫는다
        env = make_real_env(sample_db(), extra)
        envs.append(env)
        env.reset(seed=entry["index"])
        return env

    try:
        yield _open
    finally:
        while envs:
            envs.pop().close()


def test_real_reference_path_follows_logged_route(open_scene):  # scene-0061, 기록 경로 약 91m
    env = open_scene("scene-0061")
    p = reference_path(env)
    assert is_real(env) and len(p) >= 50
    assert np.hypot(*(p[0] - np.asarray(env.agent.position))) < 1.0
    assert np.allclose(np.hypot(*np.diff(p, axis=0).T)[:-1], 1.0, atol=0.05)


def test_real_others_have_kinds_and_exclude_ego(open_scene):
    env = open_scene("scene-0061")
    others = _others(env)
    kinds = {agent_kind(o) for o in others}
    assert "vehicle" in kinds and kinds <= {"vehicle", "pedestrian", "cyclist", "object"}
    assert all(o is not env.agent for o in others)


def test_real_planning_is_route_only(open_scene):
    env = open_scene("scene-0061")
    assert lane_options(env, reference_path(env)) == [(0.0, 0)] and current_lane_no(env) == 0
    assert planning_solid_points(env).shape == (0, 2)


def test_real_map_lines_are_near_route(open_scene):
    env = open_scene("scene-0061")
    lines = extract_map(env).lines
    assert lines and {ln.kind for ln in lines} <= {"solid", "broken", "edge"}
    tr = env.agent.navigation.reference_trajectory
    route = np.array([tr.position(s, 0.0) for s in np.arange(0.0, tr.length, 5.0)])
    for ln in lines:
        pts = np.asarray(ln.pts)
        d = np.hypot(pts[:, None, 0] - route[None, :, 0], pts[:, None, 1] - route[None, :, 1]).min()
        assert d <= 80.0 + 5.0


def test_v1_follows_route_on_left_hand_traffic_scene(open_scene):  # Review Focus 2: scene-0796 싱가포르
    env = open_scene("scene-0796")
    drv = V1LaneKeep()
    drv.reset(env)
    for _ in range(100):
        action, _ = drv.act(env)
        *_, term, trunc, info = env.step(action)
        assert abs(env.agent.navigation.current_lateral) < 1.0 and not info.get("out_of_road")
        if term or trunc:
            break


def test_v2_drives_real_scene_without_error(open_scene):
    env = open_scene("scene-0655")
    drv = V2Frenet()
    drv.reset(env)
    for _ in range(50):
        action, plan = drv.act(env)
        assert plan is not None
        *_, term, trunc, _ = env.step(action)
        if term or trunc:
            break
