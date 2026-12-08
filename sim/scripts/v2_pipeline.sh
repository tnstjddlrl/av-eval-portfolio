#!/bin/bash
# v2 새 판 확정: 이전 판 결과 보관 → 개발용 전체(합성 300 + 실제) → 관문(avp.gate) → 통과하면 시험용 한 번.
# 관문 기준은 결과를 보기 전에 정했다(결정 기록 0016): 합성·실제 묶음마다 완주율이 1%p 넘게 낮지 않고 충돌이 늘지 않음.
# 사용: sim/scripts/v2_pipeline.sh 1.1.0 1.0.0      (작업자 수는 W=4 기본)
# 미달이면 새 판 개발용 결과는 ../data/v2-<새 판>-dev-gate-failed/로 옮기고 이전 판 개발용 결과를 되돌린 뒤 멈춘다.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONUTF8=1
VER=${1:?새 판 버전 (예: 1.1.0)}
PREV=${2:?이전 판 버전 (예: 1.0.0)}
PY=.venv/bin/python   # uv run은 가상환경을 다시 맞추다 MetaDrive assets를 지운 적이 있어 직접 부른다
R=../data/runs/v2
A=../data/archive/v2-$PREV
F=../data/v2-$VER-dev-gate-failed
W=${W:-4}
log() { echo "[$(date '+%m-%d %T')] $*"; }
step() { local name=$1; shift; local t0; t0=$(date +%s); log "시작 $name"; "$@"; log "끝 $name $(( $(date +%s) - t0 ))초"; }
stop() { log "멈춤: $*"; exit 1; }

# 계산 전에 멈출 조건 — 다시 돌리거나 판을 잘못 주면 결과를 덮어쓴 뒤에야 알게 된다
code_ver=$($PY -c 'from avp.drivers.v2_frenet import V2Frenet; print(V2Frenet().version)')
[ "$code_ver" = "$VER" ] || stop "코드의 v2는 $code_ver — $VER가 아님"
[ ! -e "$A" ] || stop "보관 폴더 $A가 이미 있음"
[ ! -e "$F" ] || stop "$F가 이미 있음"
$PY - "$R" "$PREV" <<'PY' || stop "$R의 실행 기록이 모두 $PREV이 아님"
import gzip, json, sys
from pathlib import Path
other = {}
for p in Path(sys.argv[1]).glob("*.json.gz"):
    v = json.load(gzip.open(p))["meta"]["driver_version"]
    if v != sys.argv[2]:
        other[v] = other.get(v, 0) + 1
if other:
    print("다른 판:", other)
    sys.exit(1)
PY

log "시작 v2 $VER (이전 $PREV, 작업자 $W, 커밋 $(git rev-parse --short HEAD 2>/dev/null))"
step 보관 bash -c "mkdir -p '$A/runs' && cp -R '$R' '$A/runs/v2'"
step 개발용-합성 $PY -m avp run --driver v2 --split dev --density low,mid,high --out ../data --workers $W
step 개발용-실제 $PY -m avp run --driver v2 --split dev --density real --real-dir ../data/nuscenes --out ../data --workers $W
if ! $PY -m avp.gate "$A/runs/v2" "$R"; then
  mkdir -p "$F"
  mv "$R"/dev-*.json.gz "$F"/
  cp "$A"/runs/v2/dev-*.json.gz "$R"/
  stop "관문 미달 — 시험용은 돌리지 않음. 새 판 개발용 결과는 $F"
fi
step 시험용-합성 $PY -m avp run --driver v2 --split test --density low,mid,high --confirm-final --out ../data --workers $W
step 시험용-실제 $PY -m avp run --driver v2 --split test --density real --real-dir ../data/nuscenes --confirm-final --out ../data --workers $W
log "전부 끝 — v2 $VER 시험용까지"
