"""v2 새 판 확정 스크립트(sim/scripts/v2_pipeline.sh): 계산 전에 멈출 조건, 관문 미달이면 시험용을 돌리지 않음, 명령 순서.

가짜 python(-m 호출은 기록만, avp.gate는 FAKE_GATE_EXIT로 결과를 정함, 나머지는 진짜 python)으로 MetaDrive 없이 잰다.
"""
import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
SCRIPT = SIM / "scripts" / "v2_pipeline.sh"


def _repo(tmp_path, version="1.0.0", n_dev=3, n_test=2):
    root = tmp_path / "repo"
    (root / "sim" / "scripts").mkdir(parents=True)
    shutil.copy(SCRIPT, root / "sim" / "scripts" / "v2_pipeline.sh")
    py = root / "sim" / ".venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text('#!/bin/bash\nif [ "$1" = "-m" ]; then echo "$*" >> "$CALLS"; '
                  '[ "$2" = "avp.gate" ] && exit "${FAKE_GATE_EXIT:-0}"; exit 0; fi\n'
                  f'exec "{sys.executable}" "$@"\n')
    py.chmod(0o755)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    runs = root / "data" / "runs" / "v2"
    runs.mkdir(parents=True)
    for i in range(n_dev):
        _ep(runs / f"dev-low-{i:05d}.json.gz", version)
    for i in range(n_test):
        _ep(runs / f"test-low-{10000 + i:05d}.json.gz", version)
    return root


def _ep(path, version):
    with gzip.open(path, "wt") as f:
        json.dump({"meta": {"driver": "v2", "driver_version": version}}, f)


def _run(root, *args, gate=0):
    calls = root / "calls.txt"
    env = {"PATH": "/usr/bin:/bin", "CALLS": str(calls), "HOME": str(root), "PYTHONPATH": str(SIM),
           "FAKE_GATE_EXIT": str(gate)}
    p = subprocess.run(["bash", str(root / "sim" / "scripts" / "v2_pipeline.sh"), *args], capture_output=True, text=True,
                       env=env)
    return p, (calls.read_text().splitlines() if calls.exists() else [])


def test_refuses_a_version_the_code_does_not_have(tmp_path):  # 코드의 v2가 다른 판이면 기록이 거짓이 된다
    root = _repo(tmp_path)
    p, calls = _run(root, "9.9.9", "1.0.0")
    assert p.returncode != 0 and "9.9.9" in p.stdout + p.stderr and calls == []


def test_refuses_an_existing_archive(tmp_path):
    root = _repo(tmp_path)
    (root / "data" / "archive" / "v2-1.0.0").mkdir(parents=True)
    p, calls = _run(root, "1.1.0", "1.0.0")
    assert p.returncode != 0 and "보관 폴더" in p.stdout + p.stderr and calls == []


def test_refuses_runs_of_another_version(tmp_path):  # 이미 돌린 뒤 다시 돌리면 새 판을 '이전 판'으로 보관한다
    root = _repo(tmp_path, version="1.1.0")
    p, calls = _run(root, "1.1.0", "1.0.0")
    assert p.returncode != 0 and "1.0.0이 아님" in p.stdout + p.stderr and calls == []


def test_runs_dev_then_gate_then_test(tmp_path):
    root = _repo(tmp_path)
    p, calls = _run(root, "1.1.0", "1.0.0")
    assert p.returncode == 0, p.stdout + p.stderr
    kinds = [c.split()[1] if c.split()[1] == "avp.gate" else " ".join(c.split()[2:9]) for c in calls]
    assert [k for k in kinds] == [
        "run --driver v2 --split dev --density low,mid,high",
        "run --driver v2 --split dev --density real",
        "avp.gate",
        "run --driver v2 --split test --density low,mid,high",
        "run --driver v2 --split test --density real",
    ], calls
    assert all("--confirm-final" in c for c in calls if "--split test" in c)
    assert not any("--confirm-final" in c for c in calls if "--split dev" in c)
    assert "../data/archive/v2-1.0.0/runs/v2 ../data/runs/v2" in calls[2]
    archived = sorted(x.name for x in (root / "data" / "archive" / "v2-1.0.0" / "runs" / "v2").iterdir())
    assert len(archived) == 5 and archived[0] == "dev-low-00000.json.gz"


def test_gate_failure_keeps_the_old_dev_runs_and_skips_the_test_set(tmp_path):
    root = _repo(tmp_path)
    p, calls = _run(root, "1.1.0", "1.0.0", gate=3)
    assert p.returncode != 0 and "관문 미달" in p.stdout + p.stderr
    assert not any("--split test" in c for c in calls)
    failed = root / "data" / "v2-1.1.0-dev-gate-failed"
    assert len(list(failed.glob("dev-*.json.gz"))) == 3  # 새 판 개발용 결과는 옆으로
    assert len(list((root / "data" / "runs" / "v2").glob("dev-*.json.gz"))) == 3  # 이전 판으로 되돌림
