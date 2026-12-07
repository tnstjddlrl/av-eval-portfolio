"""E2E 개발용 장면 나누기: 학습(수집·DAgger)과 검증(라운드 고르기)이 겹치지 않게. 시험용은 어디에도 쓰지 않는다."""
from __future__ import annotations

TRAIN_SEEDS = range(0, 80)  # 합성 개발용 시드 중 학습
VAL_SEEDS = range(80, 100)  # 합성 개발용 시드 중 검증
REAL_TRAIN = slice(0, 103)  # 실제 장면 개발용 목록(포함 장면) 중 학습
REAL_VAL = slice(103, None)  # 실제 장면 개발용 목록 중 검증
