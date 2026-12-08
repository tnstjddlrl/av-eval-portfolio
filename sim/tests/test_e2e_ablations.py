"""원인 분리 실험(측정 기록 2026-12-08 5절)의 패치와 실행 스크립트 — 공개한 숫자를 저장소만으로 다시 만들 수 있게.

패치는 PYTHONPATH에 그 폴더를 둘 때만 적용되는 sitecustomize다(저장소 코드는 그대로). 스크립트는 가짜 python으로 잰다.
"""
import shutil
import subprocess
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
PATCHES = SIM / "scripts" / "ablations"


def _py(code, patch=None):
    env = {"PATH": "/usr/bin:/bin", "PYTHONUTF8": "1", **({"PYTHONPATH": str(PATCHES / patch)} if patch else {})}
    p = subprocess.run([sys.executable, "-c", code], cwd=SIM, env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


def test_nohold_turns_off_the_stop_hold_only_with_the_patch():
    code = "from avp.e2e.follow import follow_params; print(follow_params(2).stop_hold)"
    assert (_py(code), _py(code, "nohold")) == ("True", "False")


def test_label1_forces_rule_set_1_labels():
    code = ("import sitecustomize as s, avp.e2e.labels as l; got = []\n"
            "s._orig = lambda t, e, rules=1: got.append(rules)\n"
            "l.teacher_waypoints(None, None, rules=2); print(got)")
    assert _py(code, "label1") == "[1]"


def test_scenesplit_splits_by_scene_and_says_so_in_the_record(tmp_path):
    code = ("import json, sys, sitecustomize as s, avp.e2e.train as t\n"
            "print(t.scene_group('dev-low-00047'))\n"
            "def fake(bundles, out, **kw):\n"
            "    (out / 'train.json').write_text(json.dumps({'split': 'map'})); return {'split': 'map'}\n"
            "s._orig_train = fake\n"
            f"from pathlib import Path; info = t.train([], Path(r'{tmp_path}'))\n"
            f"print(info['split'], json.loads(Path(r'{tmp_path}', 'train.json').read_text())['split'])")
    assert _py(code, "scenesplit").splitlines() == ["dev-low-00047", "scene scene"]
    assert _py("import avp.e2e.train as t; print(t.scene_group('dev-low-00047'))") == "dev-00047"


def _repo(tmp_path):
    root = tmp_path / "repo"
    (root / "sim" / "scripts").mkdir(parents=True)
    shutil.copy(SIM / "scripts" / "e2e_ablate.sh", root / "sim" / "scripts")
    shutil.copytree(PATCHES, root / "sim" / "scripts" / "ablations")
    py = root / "sim" / ".venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text('#!/bin/bash\necho "${PYTHONPATH:-}|$*" >> "$CALLS"\n')
    py.chmod(0o755)
    return root


def _run(root, *args):
    calls = root / "calls.txt"
    p = subprocess.run(["bash", str(root / "sim" / "scripts" / "e2e_ablate.sh"), *args], capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin", "CALLS": str(calls)})
    return p, (calls.read_text().splitlines() if calls.exists() else [])


def test_script_refuses_unknown_experiments_and_existing_results(tmp_path):
    root = _repo(tmp_path)
    p, calls = _run(root, "X1", "Z9")
    assert p.returncode != 0 and "Z9" in p.stdout + p.stderr and calls == []
    (root / "data" / "e2e" / "v1.1-abl" / "val-v10-map-s0").mkdir(parents=True)  # 이전 결과를 덮어쓰지 않는다
    p, calls = _run(root, "X1")
    assert p.returncode != 0 and "val-v10-map-s0" in p.stdout + p.stderr and calls == []


def test_script_runs_the_split_experiments(tmp_path):
    root = _repo(tmp_path)
    p, calls = _run(root, "X1", "X2")
    assert p.returncode == 0, p.stdout + p.stderr
    pp = [c.split("|", 1) for c in calls]
    assert [c.split()[2:4] for _, c in pp] == [["e2e", "train"], ["e2e", "export"], ["e2e", "validate"]] * 2
    assert all("--seed 0" in c and "../data/e2e/bc " in c for path, c in pp if "e2e train" in c)
    assert [path.endswith("ablations/scenesplit") for path, _ in pp] == [False, False, False, True, False, False]
    assert "val-v10-scene-s0" in pp[5][1] and "../data/nuscenes" in pp[5][1]


def test_script_runs_seed_experiments_named_by_data_split_and_seed(tmp_path):  # 여러 시드 비교(측정 기록 7절)
    root = _repo(tmp_path)
    p, calls = _run(root, "v10-scene-s1", "v10-map-s2", "v11-map-s3")
    assert p.returncode == 0, p.stdout + p.stderr
    pp = [c.split("|", 1) for c in calls]
    assert [c.split()[2:4] for _, c in pp] == [["e2e", "train"], ["e2e", "export"], ["e2e", "validate"]] * 3
    trains = [c for _, c in pp if "e2e train" in c]
    assert [t.split("--seed ")[1].split()[0] for t in trains] == ["1", "2", "3"]
    assert [t.split()[4] for t in trains] == ["../data/e2e/bc", "../data/e2e/bc", "../data/e2e/v1.1/bc"]
    assert [path.endswith("ablations/scenesplit") for path, _ in pp] == [True] + [False] * 8  # 장면 단위는 학습만
    exports = [c.split("--version ")[1].split()[0] for _, c in pp if "e2e export" in c]
    assert exports == ["1.0.0-abl-scene-s1", "1.0.0-abl-map-s2", "1.1.0-abl-map-s3"]
    vals = [c.split("--out ")[1].split()[0] for _, c in pp if "e2e validate" in c]
    assert vals == [f"../data/e2e/v1.1-abl/val-{n}" for n in ("v10-scene-s1", "v10-map-s2", "v11-map-s3")]


def test_script_refuses_malformed_seed_experiments(tmp_path):
    root = _repo(tmp_path)
    for name in ("v12-map-s2", "v10-scene-sx", "v10-tile-s1", "v10-map-s12"):
        p, calls = _run(root, name)
        assert p.returncode != 0 and calls == [], name
