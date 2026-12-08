#!/bin/bash
# 카메라 E2E 한 버전 전체: 수집 → 행동 복제 → DAgger(라운드 0 검증·기록 + 3라운드) → 확정(finalize) → 이전 판 시험용 결과 보관
# → 시험용 한 번(합성 300 + 실제 135). M3 16GB에서 작업자 3개로 약 8시간. 사용: sim/scripts/e2e_pipeline.sh 1.1.0 1.0.0
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONUTF8=1
PY=.venv/bin/python   # uv run은 가상환경을 다시 맞추다 MetaDrive assets를 지운 적이 있어 직접 부른다
VER=${1:?확정할 버전(예: 1.1.0)}
PREV=${2:?시험용 결과를 보관할 이전 버전(예: 1.0.0)}
E=../data/e2e/v$VER   # 전체 버전 — 1.1.1이 1.1.0의 데이터를 덮어쓰지 않게 (1.1.0은 이 규칙 전이라 v1.1에 있음)
A=../data/archive/e2e-$PREV
W=${W:-3}
log() { echo "[$(date '+%m-%d %T')] $*"; }
step() { local name=$1; shift; local t0; t0=$(date +%s); log "시작 $name"; "$@"; log "끝 $name $(( $(date +%s) - t0 ))초"; }
stop() { log "$* — 멈춤(아무것도 하지 않음)"; exit 1; }

# 몇 시간 계산한 뒤에야 막히지 않게, 끝까지 갈 수 없는 조건은 처음에 본다 (4단계 b 최종 검토 Important 3)
[ ! -e models/e2e-$VER.onnx ] && [ ! -e models/e2e-$VER.json ] || stop "e2e $VER는 이미 확정된 버전"
[ ! -e $E/dagger/rounds.json ] || stop "$E/dagger에 DAgger 기록이 있음 — 다시 하려면 그 폴더를 옮기고 실행"
[ ! -e $A ] || stop "보관 폴더 $A가 이미 있음"
$PY - "$PREV" <<'PY' || stop "data/runs/e2e의 시험용 결과가 $PREV가 아님"
import gzip, json, sys
from pathlib import Path
seen = {json.loads(gzip.open(p, "rt").read())["meta"].get("driver_version")
        for p in Path("../data/runs/e2e").glob("test-*.json.gz")}
if seen - {sys.argv[1]}:
    print("시험용 결과의 운전자 버전:", sorted(map(str, seen)))
    sys.exit(1)
PY

log "시작 (작업자 $W, 커밋 $(git rev-parse --short HEAD 2>/dev/null))"
test -z "$(git status --porcelain -- avp)" || { log "avp에 커밋 안 된 변경이 있음 — 멈춤"; exit 1; }

DART_SEEDS=$(seq -s, 0 3 79 | sed "s/,$//")
step bc        $PY -m avp e2e collect --split dev --seeds 0-79 --tag bc --every 2 --workers $W --resume --out $E/bc
step bc-real   $PY -m avp e2e collect --split dev --real --real-slice 0:103 --tag bc-real --every 2 --workers $W --resume --out $E/bc-real
step dart      $PY -m avp e2e collect --split dev --seeds "$DART_SEEDS" --tag dart --every 2 --noise 0.1 --workers $W --resume --out $E/dart
step dart-real $PY -m avp e2e collect --split dev --real --real-slice 0:34 --tag dart-real --every 2 --noise 0.1 --workers $W --resume --out $E/dart-real
B="$E/bc $E/bc-real $E/dart $E/dart-real"
mkdir -p $E/dagger
step train-r0  $PY -m avp e2e train $B --out $E/bc-model --epochs 20
step export-r0 $PY -m avp e2e export $E/bc-model/model.pt --out $E/dagger/e2e-r0.onnx --version $VER-dev
step dagger    $PY -m avp e2e dagger --start $E/dagger/e2e-r0.onnx --bundles $B --out $E/dagger --rounds 3 \
                 --real-dir ../data/nuscenes --workers $W --version $VER-dev --start-train-json $E/bc-model/train.json
step finalize  $PY -m avp e2e finalize --dagger-dir $E/dagger --version $VER

# 새 판의 시험용은 이전 판과 같은 경로(data/runs/e2e/test-*, data/camera/e2e/test-*)에 쓴다 → 먼저 보관
mkdir -p $A/runs $A/camera
cp ../data/runs/e2e/test-*.json.gz $A/runs/
cp ../data/camera/e2e/test-*.mp4 $A/camera/
n_runs=$(ls $A/runs | wc -l | tr -d ' '); n_cam=$(ls $A/camera | wc -l | tr -d ' ')
log "$PREV 보관: 결과 $n_runs, 영상 $n_cam"
[ "$n_runs" -eq 435 ] && [ "$n_cam" -eq 435 ] || { log "보관 개수가 435가 아님 — 시험용 실행 안 함"; exit 1; }

step test-pg   $PY -m avp run --driver e2e --model models/e2e-$VER.onnx --split test --confirm-final --workers $W
step test-real $PY -m avp run --driver e2e --model models/e2e-$VER.onnx --split test --density real --confirm-final --workers $W
log "전부 끝"
