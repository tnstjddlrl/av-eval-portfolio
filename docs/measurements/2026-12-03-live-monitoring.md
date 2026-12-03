# 다중 실행 관제 측정 (2026-12-03)

- 기계: Apple M3 맥북 16GB, 로컬(서버·브라우저 같은 컴퓨터)
- 장면: `sim/avp/live/scenes.json` 4개 (dev-low-00018, dev-mid-00047, dev-high-00087, dev-mid-00002), 운전자 v2 1.0.0
- 실행마다 MetaDrive 프로세스 하나(spawn)

## 1. 세션 시작·이어받기·틱 지연

측정 스크립트는 `sim/tools/live_measure.py`(`LiveSession` + `ProcessRunHandle`)입니다. 세션 시작과 이어받기는 3번 쟀습니다. 실시간 세션은 0.1초 시계로 30초 동안 돌렸습니다.

```text
환경: arm64 · macOS 26.5.2 · Python 3.11.15
시도 1: 세션 시작(프로세스 4개 + MetaDrive 준비) 2.23초 · 이어받기(last_k=300, 4실행) 4.79초
시도 2: 세션 시작(프로세스 4개 + MetaDrive 준비) 1.64초 · 이어받기(last_k=300, 4실행) 4.94초
시도 3: 세션 시작(프로세스 4개 + MetaDrive 준비) 2.72초 · 이어받기(last_k=300, 4실행) 6.75초
실시간 세션 30초(300틱, 4실행): 틱 지연 중앙값 1.1ms · p95 4.0ms · 최대 66.7ms · 버린 프레임 1196(읽는 쪽 없음 → 실행마다 최신 1개만 남김)
```

- "버린 프레임"은 이 측정에서 아무도 읽지 않았기 때문입니다(실행마다 최신 1개만 남김 = 역압 규칙 그대로).
- 틱 지연 = 그 틱을 실제로 시작한 시각 − 목표 시각입니다. 처음에는 잠들기 전에만 계산해서 늘 0이 나왔습니다. 잠에서 깬 뒤 재도록 고쳤습니다.

## 2. 녹화본

```text
메시지 2324개 (프레임 2300), gzip 370KB, 끝 75.0초
  #1 끝: arrived (45.0초)
  #4 끝: crash_vehicle (45.2초)
  #2 끝: arrived (64.4초)
  #3 끝: arrived (75.0초)
```

명령을 보내지 않은 실행(#1은 거절된 명령만 받음, #4는 명령 없음)은 일괄 평가 결과(`data/runs/v2`)와 같게 끝났습니다. 일괄 평가에서 dev-low-00018은 45.0초 도착, dev-mid-00002는 45.2초 차량 충돌입니다.

## 3. 실제 서버 + 브라우저 (`web/scripts/live-verify.mjs`, Playwright + `pnpm dev` + `python -m avp live serve`)

```text
ready ms 4104 first frame ms 4106 workers 4
before kill: #3 state 정지 workers 4
after SIGKILL 3s: workers left 0
resumed after kill ms 9384 #3 state 정지 #1 target 목표 20km/h
end stats {"ticks":784,"late_p95_ms":0,"dropped":0}
workers after end 0
workers after server stop 0
```

- 순서: 연결 → #3 정지 → #1 목표 속도 20(수락)·75(거절) → 서버 SIGKILL → 3초 뒤 재시작 → 이어받음 → 끝까지
- #3은 이어받은 뒤에도 정지 상태였고, 90초 시간 제한으로 끝났습니다. 이어받은 서버에서 784틱이 돌았습니다.
- workers = `multiprocessing.spawn` 자식 프로세스 수입니다.
- 이 검증 때의 `late_p95_ms`는 위 1의 측정 방식 수정 전 값입니다(늘 0).

## 4. 최종 검토 뒤: 세션 후반에 서버 강제 종료 (같은 스크립트, `KILL_AFTER_MS=40000`)

최종 검토에서 문제가 나왔습니다. 처음 판은 빨리 감기가 끝난 뒤에야 보내기·받기를 시작했고, 그동안 pong이 나가지 않아 화면이 6초 만에 끊었습니다. 위 3의 시험은 프레임 약 115에서 죽여 이 문제가 드러나지 않았습니다. 고친 뒤 후반에서 다시 쟀습니다.

```text
ready ms 3088 first frame ms 3089 workers 4
before kill: #3 state 정지 workers 4 #1 속도28km/h진행률진행 74%상태주행목표 속도목표 20km/h
after SIGKILL 3s: workers left 0
resumed after kill ms 28846 #3 state 정지 #1 target 목표 20km/h
end stats {"ticks":437,"late_p95_ms":2,"dropped":0}
workers after end 0
workers after server stop 0
```

- 화면은 "프레임 463부터 이어받음"을 남겼습니다(#1~#3). #4는 그 전에 충돌로 끝나 이어받지 않았습니다.
- 빨리 감기만 따로 쟀습니다(`LiveSession.resume`, 실행 4개, 시작 포함):

```text
last_k=300: 7.7초
last_k=460: 9.7초
last_k=600: 11.6초
```

## 5. 사소 항목 수정 뒤 다시 잰 값 (한 프레임 시간 추가)

설명 글의 "한 프레임 시간"의 근거입니다. 실행 하나를 같은 프로세스에서 돌려 장면마다 처음 300프레임의 `LiveRun.step` 시간을 쟀습니다(`sim/tools/live_measure.py`).

```text
환경: arm64 · macOS 26.5.2 · Python 3.11.15
한 프레임 dev-low-00018: 평균 7.3ms · p95 9.5ms (300프레임)
한 프레임 dev-mid-00047: 평균 5.0ms · p95 6.2ms (300프레임)
한 프레임 dev-high-00087: 평균 11.1ms · p95 14.1ms (300프레임)
한 프레임 dev-mid-00002: 평균 7.3ms · p95 9.8ms (300프레임)
시도 1: 세션 시작(프로세스 4개 + MetaDrive 준비) 2.17초 · 이어받기(last_k=300, 4실행) 6.01초
시도 2: 세션 시작(프로세스 4개 + MetaDrive 준비) 2.22초 · 이어받기(last_k=300, 4실행) 6.42초
시도 3: 세션 시작(프로세스 4개 + MetaDrive 준비) 2.70초 · 이어받기(last_k=300, 4실행) 6.77초
실시간 세션 30초(300틱, 4실행): 틱 지연 중앙값 1.1ms · p95 1.3ms · 최대 23.0ms · 버린 프레임 1196(읽는 쪽 없음 → 실행마다 최신 1개만 남김)
```
