"""E2E 규칙 판 2(e2e 1.1.0): 회전 신호 유지·교차로 연결로·실제 따라간 경로 라벨·정지 제동, 그리고 판이 데이터 → 학습 → 모델
기록 → 운전자로 이어지는지. 판 1(1.0.0)의 동작은 그대로여야 한다 (결정 기록 0014 '알려진 결함')."""
import json
import math

import numpy as np
import pytest

from avp.e2e.commands import Command, CommandTracker, command_from_delta, is_connector
from avp.e2e.rules import CURRENT, rules_of

L, R, F, S = Command.LEFT, Command.RIGHT, Command.FOLLOW, Command.STRAIGHT


def test_rules_of_defaults_to_one_and_rejects_unknown():
    assert CURRENT == 2
    assert rules_of({}) == 1 and rules_of({"rules": 2}) == 2
    with pytest.raises(ValueError, match="규칙 판"):
        rules_of({"rules": 7})


def test_turn_command_is_held_until_the_turn_is_done():  # 4단계 최종 검토 Important 1: 회전 도중 신호가 바뀜
    deltas = [0.0, 0.6, 0.45, 0.3, 0.16, 0.1, 0.0]  # 30m 앞 경로 방향 − 지금 방향 (rad): 좌회전에 들어가 빠져나옴
    held, old = [], []
    prev = None
    for d in deltas:
        prev = command_from_delta(d, junction=False, prev=prev)
        held.append(prev)
        old.append(command_from_delta(d, junction=False))  # 판 1: 이전 신호를 보지 않음
    assert held == [F, L, L, L, L, F, F]
    assert old == [F, L, F, F, F, F, F]


def test_held_turn_flips_only_past_the_entry_threshold_the_other_way():
    assert command_from_delta(-0.3, junction=False, prev=L) == F  # 왼쪽 유지 중 반대쪽으로 조금: 회전 끝
    assert command_from_delta(-0.6, junction=False, prev=L) == R  # S자: 반대 회전 시작
    assert command_from_delta(0.3, junction=True, prev=None) == S
    assert command_from_delta(0.3, junction=True, prev=L) == L  # 유지가 교차로 직진보다 먼저


def test_connector_lanes_are_inside_the_junction():  # 4단계 최종 검토 Important 1: 교차로를 나온 길에 직진이 남음
    assert is_connector((">>>", "1X1_0_", 0))  # 교차로 1 연결로(직진)
    assert not is_connector(("1X1_0_", "1X1_1_", 0))  # 교차로 1을 나온 길
    assert is_connector(("1X1_1_", "2X2_0_", 0))  # 교차로 2 연결로(좌회전)
    assert not is_connector(("2X2_1_", "3C0_0_", 0))  # 다음 블록(곡선)
    assert is_connector(("2C0_1_", "3T1_0_", 1))  # T자 교차로 연결로
    assert not is_connector(("3O0_0_", "3O0_1_", 0))  # 로터리는 방향 규칙만


def test_tracker_of_rules_one_ignores_previous_command(monkeypatch):
    import avp.e2e.commands as cmds

    calls = []
    monkeypatch.setattr(cmds, "command_at", lambda env, rules=1, prev=None: calls.append((rules, prev)) or L)
    t1, t2 = CommandTracker(1), CommandTracker(2)
    t1(None), t1(None), t2(None), t2(None)
    assert calls == [(1, None), (1, None), (2, None), (2, L)]


def test_follower_holds_brake_when_stopped_only_in_rules_two():  # 4단계 최종 검토 Minor 2
    from avp.e2e.follow import follow_params, follow_waypoints

    stop = np.tile([5.0, 0.0], (6, 1))  # 간격 0 = 멈춰 있으라는 궤적
    go = np.stack([np.arange(1, 7) * 2.5, np.zeros(6)], axis=1)  # 5m/s
    _, thr1 = follow_waypoints(stop, 0.0, math.radians(40), follow_params(1))
    _, thr2 = follow_waypoints(stop, 0.0, math.radians(40), follow_params(2))
    assert thr1 > 0 and thr2 < 0  # 판 1은 1.0.0 그대로(조금 굴러감), 판 2는 제동 유지
    assert follow_waypoints(go, 0.0, math.radians(40), follow_params(2))[1] > 0  # 출발은 그대로


def test_open_loop_split_keeps_a_map_on_one_side():  # 4단계 최종 검토 Minor 9: 같은 지도가 학습·검증에 함께
    from avp.e2e.train import scene_group, split_by_scene

    assert scene_group("dev-low-00047") == scene_group("dev-high-00047") == "dev-00047"
    assert scene_group("dev-real-00003") == "dev-real-00003"
    scene = np.array([f"dev-{d}-{s:05d}" for s in range(20) for d in ("low", "mid", "high") for _ in range(3)], dtype=object)
    tr, va = split_by_scene(scene, 0.2, seed=0)
    groups_tr = {scene_group(s) for s in scene[tr]}
    groups_va = {scene_group(s) for s in scene[va]}
    assert groups_va and not groups_tr & groups_va


def _shard(path, rules):
    from avp.e2e.shards import write_shard

    n = 2
    rows = {"img": np.zeros((n, 64, 160, 3), np.uint8), "speed": np.zeros(n, np.float32), "cmd": np.zeros(n, np.uint8),
            "wp": np.zeros((n, 6, 2), np.float32), "k": np.arange(n, dtype=np.int32)}
    meta = {"scene_id": path.stem.rsplit("-", 1)[0], "split": "dev", **({"rules": rules} if rules else {})}
    write_shard(path, rows, meta)


def test_training_refuses_mixed_rules_and_records_them(tmp_path):
    from avp.e2e.train import load_bundles

    (tmp_path / "a").mkdir()
    _shard(tmp_path / "a" / "dev-low-00001-bc.npz", 2)
    _shard(tmp_path / "a" / "dev-low-00002-bc.npz", 2)
    assert load_bundles([tmp_path / "a"])["rules"] == 2
    (tmp_path / "old").mkdir()
    _shard(tmp_path / "old" / "dev-low-00003-bc.npz", None)  # 1.0.0 데이터(칸 없음 = 판 1)
    assert load_bundles([tmp_path / "old"])["rules"] == 1
    with pytest.raises(ValueError, match="규칙 판"):
        load_bundles([tmp_path / "a", tmp_path / "old"])


def test_export_and_driver_carry_rules(tmp_path):
    torch = pytest.importorskip("torch")
    from avp.drivers.e2e import E2EDriver
    from avp.e2e.export import export_onnx
    from avp.e2e.model import E2ENet

    for rules, train_json in ((2, {"train_data": "a" * 12, "rules": 2}), (1, {"train_data": "b" * 12})):
        d = tmp_path / f"m{rules}"
        d.mkdir()
        torch.save({"state_dict": E2ENet().state_dict(), "arch": "E2ENet"}, d / "model.pt")
        (d / "train.json").write_text(json.dumps(train_json))
        onnx = tmp_path / f"e2e-{rules}.onnx"
        meta = export_onnx(d / "model.pt", onnx, version="1.1.0-dev", latency_runs=5)
        assert meta["rules"] == rules
        drv = E2EDriver(onnx)
        assert drv.rules == rules and drv.follow.stop_hold == (rules == 2)


def test_collect_refuses_student_of_other_rules(tmp_path, monkeypatch):
    import avp.e2e.collect as col

    monkeypatch.setattr(col, "_pool_map", lambda jobs, workers: [])
    student = tmp_path / "s.onnx"
    student.write_bytes(b"x")
    student.with_suffix(".json").write_text(json.dumps({"version": "1.0.0"}))  # 판 1 학생
    with pytest.raises(ValueError, match="규칙 판"):
        col.collect("dev", [0], ["low"], tmp_path / "o", tag="dagger-r1", beta=0.5, student_model=student)
    col.collect("dev", [0], ["low"], tmp_path / "o", tag="dagger-r1", beta=0.5, student_model=student, rules=1)


@pytest.fixture(scope="module")
def dev_low_47_trace():
    """dev-low-47(교차로 2개 + 곡선): v2가 운전하는 동안 스텝마다 (차선, 판 1 신호, 판 2 신호, 30m 앞 방향 차)."""
    from avp.drivers import DRIVERS
    from avp.e2e.commands import LOOK_M, command_at, turn_delta
    from avp.sim.env import make_env
    from avp.sim.extract import reference_path

    env = make_env("dev", "low")
    drv = DRIVERS["v2"]()
    tracker = CommandTracker(2)
    rows = []
    try:
        env.reset(seed=47)
        drv.reset(env)
        for _ in range(600):
            idx = env.agent.lane.index
            delta = turn_delta(reference_path(env, ahead_m=LOOK_M + 10.0), float(env.agent.heading_theta))
            rows.append((idx, command_at(env), tracker(env), delta))
            action, _ = drv.act(env)
            _, _, term, trunc, _ = env.step(action)
            if term or trunc:
                break
    finally:
        env.close()
    return rows


@pytest.mark.metadrive
def test_rules_two_fixes_the_reproduced_command_defects(dev_low_47_trace):
    rows = dev_low_47_trace
    # 판 1이 회전 도중(20° 넘게 남기고) 회전 신호를 놓친 스텝에서 판 2는 회전 신호를 유지한다
    dropped = [i for i in range(1, len(rows)) if rows[i - 1][1] in (L, R) and rows[i][1] not in (L, R)
               and abs(rows[i][3]) > math.radians(20)]
    assert dropped and all(rows[i][2] == rows[i - 1][1] for i in dropped)
    # 교차로를 나온 길·그 뒤 곡선에서 판 2는 교차로 직진을 내지 않는다(판 1은 냈음)
    after = [r for r in rows if r[0][:2] in (("2X2_0_", "2X2_1_"), ("2X2_1_", "3C0_0_"))]
    assert after and any(r[1] == S for r in after) and not any(r[2] == S for r in after)
    # 판 2도 교차로 연결로를 지날 때는 교차로 직진(또는 회전)이다
    assert all(r[2] in (S, L, R) for r in rows if r[0][:2] == (">>>", "1X1_0_"))
    # 판 2의 회전 신호는 판 1이 회전이라고 한 곳을 모두 덮는다(들어가는 기준은 같음)
    assert all(r[2] == r[1] for r in rows if r[1] in (L, R))


@pytest.mark.metadrive
def test_rules_two_label_is_the_path_v2_steers_along(md_env):
    """차선 유지 중 판 2 라벨 = 목표 차선 중심선(옆 오프셋 = 목표 차선), 판 1 라벨 = 고른 후보 궤적."""
    from avp.control import project_to_path
    from avp.drivers import DRIVERS
    from avp.e2e.labels import teacher_waypoints, to_world
    from avp.sim.extract import reference_path

    env = md_env("dev", "low")
    env.reset(seed=3)
    drv = DRIVERS["v2"]()
    drv.reset(env)
    checked, gaps = 0, []
    for k in range(160):
        path = reference_path(env, ahead_m=80.0)
        action, _ = drv.act(env)
        if drv.last_choice is not None and drv.commit is None and k > 5:
            a = env.agent
            ego, h = (float(a.position[0]), float(a.position[1])), float(a.heading_theta)
            w2 = to_world(teacher_waypoints(drv, env, rules=2), ego, h)
            d2 = project_to_path(path, w2)[:, 1]
            t, xy = drv.last_choice
            w1 = to_world(teacher_waypoints(drv, env, rules=1), ego, h)
            want1 = np.stack([np.interp([0.5, 1.0, 1.5, 2.0, 2.5, 3.0], t, xy[:, i]) for i in (0, 1)], axis=1)
            assert np.allclose(w1, want1, atol=1e-3)
            # 차선 유지(commit 없음) = 목표가 지금 차선 → 기준 경로(지금 차선 중심선) 위, 옆 오프셋 0
            assert np.allclose(d2, 0.0, atol=0.05), d2
            off = abs(float(project_to_path(path, np.asarray([ego]))[0, 1]))
            if off > 0.3:  # 중심에서 벗어났을 때 판 1 라벨(후보)은 벗어난 자리에서 출발한다 — 두 판이 실제로 다름
                gaps.append(abs(float(project_to_path(path, w1[:1])[0, 1])))
            checked += 1
        if 80 <= k < 88:  # 속도가 붙은 뒤 조향을 잠깐 흔들어 차선 중심에서 벗어나게 한다(DART처럼)
            action = [min(1.0, action[0] + 0.3), action[1]]
        env.step(action)
    assert checked > 50 and gaps and max(gaps) > 0.2


@pytest.mark.parametrize("bad", [None, 2.9, True, "2", 3, 0])
def test_rules_of_refuses_values_that_are_not_a_known_rule_set(bad):  # 4단계 b 최종 검토 Minor: null은 TypeError, 2.9는 2, true는 1이 됐다
    from avp.e2e.rules import rules_of

    with pytest.raises(ValueError, match="규칙 판"):
        rules_of({"rules": bad})


def test_rules_of_reads_missing_as_1_and_accepts_numpy_ints():
    import numpy as np

    from avp.e2e.rules import rules_of

    assert rules_of({}) == 1 and rules_of({"rules": 2}) == 2 and rules_of({"rules": np.int64(1)}) == 1


def test_collect_cli_passes_the_rule_set(tmp_path, monkeypatch):  # 판 1 데이터를 지금 명령으로 다시 모을 수 있게
    import avp.e2e.collect as collect_mod
    import avp.sim.camera as camera
    from avp.__main__ import main

    seen = []
    monkeypatch.setattr(camera, "check_assets", lambda: None)
    monkeypatch.setattr(collect_mod, "collect", lambda *a, **kw: seen.append(kw["rules"]) or [])
    assert main(["e2e", "collect", "--seeds", "0", "--out", str(tmp_path), "--rules", "1"]) == 0
    assert main(["e2e", "collect", "--seeds", "0", "--out", str(tmp_path)]) == 0
    assert seen == [1, 2]


def test_rule_sets_1_and_2_keep_the_v2_1_0_0_teacher():  # 1.0.0·1.1.0 데이터를 다시 모을 수 있게
    from avp.drivers.v2_frenet import V2_1_0_0
    from avp.e2e.collect import teacher_for

    for r in (1, 2):
        t = teacher_for(r)
        assert t.name == "v2" and t.version == "1.0.0" and t.p == V2_1_0_0
    with pytest.raises(ValueError, match="규칙 판"):
        teacher_for(3)
