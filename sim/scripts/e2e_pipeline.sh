#!/bin/bash
# 카메라 E2E 한 버전 전체: 수집 → 행동 복제(라운드 0) → DAgger 3라운드 → 확정(finalize) → 이전 판 시험용 결과 보관
# → 시험용 한 번(합성 300 + 실제 135). M3 16GB에서 작업자 3개로 약 8시간. 사용: sim/scripts/e2e_pipeline.sh 1.1.0 1.0.0
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONUTF8=1
PY=.venv/bin/python   # uv run은 가상환경을 다시 맞추다 MetaDrive assets를 지운 적이 있어 직접 부른다
VER=${1:?확정할 버전(예: 1.1.0)}
PREV=${2:?시험용 결과를 보관할 이전 버전(예: 1.0.0)}
E=../data/e2e/v${VER%.*}
W=${W:-3}
log() { echo "[$(date '+%m-%d %T')] $*"; }
step() { local name=$1; shift; local t0; t0=$(date +%s); log "시작 $name"; "$@"; log "끝 $name $(( $(date +%s) - t0 ))초"; }

log "시작 (작업자 $W, 커밋 $(git rev-parse --short HEAD))"
test -z "$(git status --porcelain -- avp)" || { log "avp에 커밋 안 된 변경이 있음 — 멈춤"; exit 1; }

DART_SEEDS=$(seq -s, 0 3 79 | sed "s/,$//")
step bc        $PY -m avp e2e collect --split dev --seeds 0-79 --tag bc --every 2 --workers $W --resume --out $E/bc
step bc-real   $PY -m avp e2e collect --split dev --real --real-slice 0:103 --tag bc-real --every 2 --workers $W --resume --out $E/bc-real
step dart      $PY -m avp e2e collect --split dev --seeds "$DART_SEEDS" --tag dart --every 2 --noise 0.1 --workers $W --resume --out $E/dart
step dart-real $PY -m avp e2e collect --split dev --real --real-slice 0:34 --tag dart-real --every 2 --noise 0.1 --workers $W --resume --out $E/dart-real
B="$E/bc $E/bc-real $E/dart $E/dart-real"
mkdir -p $E/dagger
T0=$(date +%s)
step train-r0  $PY -m avp e2e train $B --out $E/bc-model --epochs 20
step export-r0 $PY -m avp e2e export $E/bc-model/model.pt --out $E/dagger/e2e-r0.onnx --version $VER-dev
step val-r0    $PY -m avp e2e validate $E/dagger/e2e-r0.onnx --out $E/val-r0 --real-dir ../data/nuscenes --workers $W
$PY - "$E" "$T0" <<'PY'
import json, sys, time
from pathlib import Path
E, t0 = Path(sys.argv[1]), int(sys.argv[2])
info = json.loads((E / "bc-model/train.json").read_text("utf-8"))
meta = json.loads((E / "dagger/e2e-r0.json").read_text("utf-8"))
val = json.loads((E / "val-r0/validate.json").read_text("utf-8"))
log = E / "dagger/rounds.json"
hist = [h for h in (json.loads(log.read_text("utf-8")) if log.exists() else []) if h.get("round") != 0]
hist.insert(0, {"round": 0, "beta": 1.0, "model": "e2e-r0.onnx", "sha12": meta.get("sha12"),
                "train_json": str(E / "bc-model/train.json"),
                "bundles": [Path(b).name for b in info["bundles"]], "train_data": info.get("train_data"),
                "samples": info.get("samples"), "train_val_ade": (info.get("val") or [{}])[-1].get("ade"),
                "val": val, "seconds": round(time.time() - t0, 1)})
log.write_text(json.dumps(hist, ensure_ascii=False, indent=1), "utf-8")
print("라운드 0 기록 →", log, json.dumps(val["all"], ensure_ascii=False))
PY
step dagger    $PY -m avp e2e dagger --start $E/dagger/e2e-r0.onnx --bundles $B --out $E/dagger --rounds 3 \
                 --real-dir ../data/nuscenes --workers $W --version $VER-dev
step finalize  $PY -m avp e2e finalize --dagger-dir $E/dagger --version $VER

# 새 판의 시험용은 이전 판과 같은 경로(data/runs/e2e/test-*, data/camera/e2e/test-*)에 쓴다 → 먼저 보관
A=../data/archive/e2e-$PREV
mkdir -p $A/runs $A/camera
cp -n ../data/runs/e2e/test-*.json.gz $A/runs/
cp -n ../data/camera/e2e/test-*.mp4 $A/camera/
n_runs=$(ls $A/runs | wc -l | tr -d ' '); n_cam=$(ls $A/camera | wc -l | tr -d ' ')
log "$PREV 보관: 결과 $n_runs, 영상 $n_cam"
[ "$n_runs" -eq 435 ] && [ "$n_cam" -eq 435 ] || { log "보관 개수가 435가 아님 — 시험용 실행 안 함"; exit 1; }

step test-pg   $PY -m avp run --driver e2e --model models/e2e-$VER.onnx --split test --confirm-final --workers $W
step test-real $PY -m avp run --driver e2e --model models/e2e-$VER.onnx --split test --density real --confirm-final --workers $W
log "전부 끝"
