#!/bin/bash
# 카메라 E2E 1.1.0 하락의 원인 분리 실험 — 개발용 검증 장면만(시험용은 쓰지 않음). 측정 기록 2026-12-08 5·7절.
# 사용: sim/scripts/e2e_ablate.sh X1 X2   (원하는 실험만, 적은 순서대로)
#   F   1.1.0 라운드 0, 정지 제동 유지를 끔(평가만)                    → val-r0-nohold
#   A   라벨만 판 1(신호·제동은 판 2)로 다시 수집·학습(약 1시간 45분)   → val-l1-r0
#   N1  1.1.0 데이터, 학습 시드 1                                        → val-seed1-r0
#   N0  1.0.0 데이터, 학습 시드 1(지금 코드 = 지도 단위 분할)            → val-v10-seed1-r0
#   R   1.0.0·1.1.0 라운드 0 모델을 다시 검증(평가 자체의 흔들림)        → reval-v10-r0, reval-v11-r0
#   X1  1.0.0 데이터, 시드 0, 지도 단위 분할                             → val-v10-map-s0
#   X2  1.0.0 데이터, 시드 0, 장면 단위 분할(1.0.0 라운드 0 재현)        → val-v10-scene-s0
#   v10-scene-s1 같은 이름: <데이터 v10·v11>-<분할 scene·map>-s<시드 0~9> 한 번씩(여러 시드 비교, 7절) → val-<이름>
# 학습 하나는 M3에서 약 30분, 검증 하나는 7~8분(작업자 3개). 패치(scripts/ablations/*/sitecustomize.py)는 PYTHONPATH로
# 그 명령에만 넣고, 저장소 코드는 바꾸지 않는다. 결과 폴더가 이미 있으면 덮어쓰지 않고 시작 전에 멈춘다.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONUTF8=1
PY=.venv/bin/python   # uv run은 가상환경을 다시 맞추다 MetaDrive assets를 지운 적이 있어 직접 부른다
P=$PWD/scripts/ablations
V=../data/e2e/v1.1    # 1.1.0 데이터(폴더 이름 규칙을 바꾸기 전)
O=../data/e2e         # 1.0.0 데이터
A=../data/e2e/v1.1-abl
W=${W:-3}
log() { echo "[$(date '+%m-%d %T')] $*"; }
step() { local name=$1; shift; local t0; t0=$(date +%s); log "시작 $name"; "$@"; log "끝 $name $(( $(date +%s) - t0 ))초"; }
val() { $PY -m avp e2e validate "$1" --out "$2" --real-dir ../data/nuscenes --workers $W; }

outs() {
  case $1 in
    F) echo val-r0-nohold ;; A) echo val-l1-r0 ;; N1) echo val-seed1-r0 ;; N0) echo val-v10-seed1-r0 ;;
    R) echo reval-v10-r0 reval-v11-r0 ;; X1) echo val-v10-map-s0 ;; X2) echo val-v10-scene-s0 ;;
    v1[01]-scene-s[0-9]|v1[01]-map-s[0-9]) echo "val-$1" ;;
    *) return 1 ;;
  esac
}
[ $# -gt 0 ] || { echo "실험 이름을 주세요: F A N1 N0 R X1 X2 v10-scene-s1 …"; exit 1; }
for x in "$@"; do
  o=$(outs "$x") || { echo "모르는 실험: $x (F A N1 N0 R X1 X2 v10-scene-s1 …)"; exit 1; }
  for d in $o; do [ ! -e "$A/$d" ] || { echo "$A/$d가 이미 있음 — 덮어쓰지 않음(옮기고 다시)"; exit 1; }; done
done

run_F() {
  export PYTHONPATH=$P/nohold
  step F-val val $V/dagger/e2e-r0.onnx $A/val-r0-nohold
  unset PYTHONPATH
}
run_A() {
  local dart; dart=$(seq -s, 0 3 79 | sed "s/,$//")
  export PYTHONPATH=$P/label1
  step A-bc        $PY -m avp e2e collect --split dev --seeds 0-79 --tag bc --every 2 --workers $W --resume --out $A/bc
  step A-bc-real   $PY -m avp e2e collect --split dev --real --real-slice 0:103 --tag bc-real --every 2 --workers $W --resume --out $A/bc-real
  step A-dart      $PY -m avp e2e collect --split dev --seeds "$dart" --tag dart --every 2 --noise 0.1 --workers $W --resume --out $A/dart
  step A-dart-real $PY -m avp e2e collect --split dev --real --real-slice 0:34 --tag dart-real --every 2 --noise 0.1 --workers $W --resume --out $A/dart-real
  unset PYTHONPATH
  step A-train  $PY -m avp e2e train $A/bc $A/bc-real $A/dart $A/dart-real --out $A/l1-model --epochs 20 --seed 0
  step A-export $PY -m avp e2e export $A/l1-model/model.pt --out $A/e2e-l1-r0.onnx --version 1.1.0-abl-l1
  step A-val    val $A/e2e-l1-r0.onnx $A/val-l1-r0
}
run_N1() {
  step N1-train  $PY -m avp e2e train $V/bc $V/bc-real $V/dart $V/dart-real --out $A/seed1-model --epochs 20 --seed 1
  step N1-export $PY -m avp e2e export $A/seed1-model/model.pt --out $A/e2e-seed1-r0.onnx --version 1.1.0-abl-seed1
  step N1-val    val $A/e2e-seed1-r0.onnx $A/val-seed1-r0
}
run_N0() {
  step N0-train  $PY -m avp e2e train $O/bc $O/bc-real $O/dart $O/dart-real --out $A/v10-seed1-model --epochs 20 --seed 1
  step N0-export $PY -m avp e2e export $A/v10-seed1-model/model.pt --out $A/e2e-v10-seed1-r0.onnx --version 1.0.0-abl-seed1
  step N0-val    val $A/e2e-v10-seed1-r0.onnx $A/val-v10-seed1-r0
}
run_R() {
  step R-v10 val $O/dagger/e2e-r0.onnx $A/reval-v10-r0
  step R-v11 val $V/dagger/e2e-r0.onnx $A/reval-v11-r0
}
run_X1() {
  step X1-train  $PY -m avp e2e train $O/bc $O/bc-real $O/dart $O/dart-real --out $A/v10-map-s0-model --epochs 20 --seed 0
  step X1-export $PY -m avp e2e export $A/v10-map-s0-model/model.pt --out $A/e2e-v10-map-s0.onnx --version 1.0.0-abl-map-s0
  step X1-val    val $A/e2e-v10-map-s0.onnx $A/val-v10-map-s0
}
run_X2() {
  export PYTHONPATH=$P/scenesplit
  step X2-train  $PY -m avp e2e train $O/bc $O/bc-real $O/dart $O/dart-real --out $A/v10-scene-s0-model --epochs 20 --seed 0
  unset PYTHONPATH
  step X2-export $PY -m avp e2e export $A/v10-scene-s0-model/model.pt --out $A/e2e-v10-scene-s0.onnx --version 1.0.0-abl-scene-s0
  step X2-val    val $A/e2e-v10-scene-s0.onnx $A/val-v10-scene-s0
}

run_seed() {  # v10-scene-s1 = 1.0.0 데이터 · 장면 단위 분할(학습 때만 패치) · 학습 시드 1
  local name=$1 data=$O ver=1.0.0 split seed
  if [[ $name == v11-* ]]; then data=$V; ver=1.1.0; fi
  split=$(echo "$name" | cut -d- -f2)
  seed=${name##*-s}
  if [ "$split" = scene ]; then export PYTHONPATH=$P/scenesplit; fi
  step $name-train  $PY -m avp e2e train $data/bc $data/bc-real $data/dart $data/dart-real --out $A/$name-model --epochs 20 --seed $seed
  unset PYTHONPATH
  step $name-export $PY -m avp e2e export $A/$name-model/model.pt --out $A/e2e-$name.onnx --version $ver-abl-$split-s$seed
  step $name-val    val $A/e2e-$name.onnx $A/val-$name
}

log "시작 $* (작업자 $W, 커밋 $(git rev-parse --short HEAD 2>/dev/null))"
for x in "$@"; do
  case $x in v1*) run_seed "$x" ;; *) "run_$x" ;; esac
done
log "전부 끝"
