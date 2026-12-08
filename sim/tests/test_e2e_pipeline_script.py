"""한 버전 전체 순서 스크립트(sim/scripts/e2e_pipeline.sh): 계산 전에 멈춰야 할 조건과 명령 순서.

가짜 python(-m 호출은 기록만, 나머지는 진짜 python)으로 돌려 MetaDrive·학습 없이 잰다 (4단계 b 최종 검토 Important 2·3).
"""
import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "e2e_pipeline.sh"


def _repo(tmp_path):
    root = tmp_path / "repo"
    (root / "sim" / "scripts").mkdir(parents=True)
    shutil.copy(SCRIPT, root / "sim" / "scripts" / "e2e_pipeline.sh")
    py = root / "sim" / ".venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text(f'#!/bin/bash\nif [ "$1" = "-m" ]; then echo "$*" >> "$CALLS"; exit 0; fi\nexec "{sys.executable}" "$@"\n')
    py.chmod(0o755)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    return root


def _run(root, *args):
    calls = root / "calls.txt"
    p = subprocess.run(["bash", str(root / "sim" / "scripts" / "e2e_pipeline.sh"), *args], capture_output=True,
                       text=True, env={"PATH": "/usr/bin:/bin", "CALLS": str(calls), "HOME": str(root)})
    return p, (calls.read_text().splitlines() if calls.exists() else [])


def _prev_results(root, version, n=435):
    runs, cam = root / "data" / "runs" / "e2e", root / "data" / "camera" / "e2e"
    runs.mkdir(parents=True)
    cam.mkdir(parents=True)
    for i in range(n):
        with gzip.open(runs / f"test-low-{i:05d}.json.gz", "wt") as f:
            json.dump({"meta": {"driver": "e2e", "driver_version": version}}, f)
        (cam / f"test-low-{i:05d}.mp4").write_bytes(b"")


def test_refuses_an_already_finalized_version(tmp_path):  # 다시 돌리면 6시간 덮어쓴 뒤에야 finalize에서 멈췄다
    root = _repo(tmp_path)
    (root / "sim" / "models").mkdir()
    (root / "sim" / "models" / "e2e-9.9.9.onnx").write_bytes(b"x")
    p, calls = _run(root, "9.9.9", "9.9.8")
    assert p.returncode != 0 and "이미 확정" in p.stdout + p.stderr and calls == []


def test_refuses_an_existing_dagger_record_of_the_same_version(tmp_path):
    root = _repo(tmp_path)
    d = root / "data" / "e2e" / "v9.9.9" / "dagger"  # 폴더는 전체 버전 — 9.9.10이 같은 폴더를 쓰지 않게
    d.mkdir(parents=True)
    (d / "rounds.json").write_text("[]")
    p, calls = _run(root, "9.9.9", "9.9.8")
    assert p.returncode != 0 and "DAgger 기록" in p.stdout + p.stderr and calls == []


def test_refuses_an_existing_archive(tmp_path):  # cp -n이 맥에서 종료 코드 1 → 계산이 다 끝난 뒤 멈췄다
    root = _repo(tmp_path)
    _prev_results(root, "9.9.8", n=3)
    (root / "data" / "archive" / "e2e-9.9.8").mkdir(parents=True)
    p, calls = _run(root, "9.9.9", "9.9.8")
    assert p.returncode != 0 and "보관 폴더" in p.stdout + p.stderr and calls == []


def test_refuses_test_results_of_another_version(tmp_path):  # 보관할 결과가 정말 이전 판인지
    root = _repo(tmp_path)
    _prev_results(root, "9.9.7", n=3)
    p, calls = _run(root, "9.9.9", "9.9.8")
    assert p.returncode != 0 and "9.9.7" in p.stdout + p.stderr and calls == []


def test_runs_every_step_in_order(tmp_path):
    root = _repo(tmp_path)
    _prev_results(root, "9.9.8")
    p, calls = _run(root, "9.9.9", "9.9.8")
    assert p.returncode == 0, p.stdout + p.stderr
    steps = [" ".join(c.split()[2:4]) for c in calls]
    assert steps == ["e2e collect"] * 4 + ["e2e train", "e2e export", "e2e dagger", "e2e finalize", "run --driver",
                                          "run --driver"]
    dagger = next(c for c in calls if c.startswith("-m avp e2e dagger"))
    assert "--start-train-json ../data/e2e/v9.9.9/bc-model/train.json" in dagger and "--rounds 3" in dagger
    assert all("--confirm-final" in c and "models/e2e-9.9.9.onnx" in c for c in calls[-2:])
    assert len(list((root / "data" / "archive" / "e2e-9.9.8" / "runs").iterdir())) == 435
