# 자율주행 평가 도구 포트폴리오

시뮬레이터(MetaDrive)에서 자율주행 개발 흐름을 끝까지 돌려 보고, 그것을 평가하는 도구를 만든 웹 개발자의 포트폴리오입니다.

- 사이트: https://av-eval-portfolio.vercel.app
- v1 차선 유지(Pure Pursuit + IDM + 곡선 앞 감속)와 v2 차선 변경·회피(Frenet 후보 궤적 + 비용 선택)를 MetaDrive 합성 장면 600개(개발용 300 / 시험용 300)와 **nuScenes 실제 도로 장면 264개**(개발용 129 / 시험용 135, 기록 재생)에서 평가하고, 결과를 브라우저 3D 재생·버전 비교·성적표·실패 분석·MetaDrive 실제 렌더링 영상으로 보여줍니다. 장면마다 **MCAP 파일**(Foxglove 스키마)을 브라우저에서 만들어 내려받을 수 있고, 성적표의 숫자마다 **어느 실행·코드·데이터에서 나왔는지(계보)** 를 펼쳐 볼 수 있습니다(실행·데이터 원장, SQLite). 개발용 실패는 **실패 분석 AI 에이전트**(Claude API, 도구 6개)가 유형별로 조사해 근거가 붙은 원인 초안을 쓰고, 본인이 검증한 것만 사이트에 도구 호출 기록과 함께 싣습니다(결정 기록 0011). **다중 실행 관제**(관제 보기)는 장면 4개를 v2로 동시에 돌려 WebSocket으로 실시간 송출하고, 정지·재개·목표 속도 명령과 그 응답·상태 변화를 보여 줍니다. 재연결하면 서버가 결정론적 시뮬레이션을 빨리 감아 이어서 보냅니다. 서버는 호스팅하지 않으므로 사이트는 같은 메시지 형식의 녹화본을 재생합니다(결정 기록 0013). **카메라 E2E**는 앞 카메라 + 경로 안내 신호만 보고 3초 앞 궤적을 내는 작은 CNN(PyTorch → ONNX)입니다. v2를 선생님으로 행동 복제·DART·DAgger로 가르쳤고(teacher-student 증류: 규칙 기반 teacher → 카메라 student), 장면 화면에서 모델이 본 카메라 영상과 예측 궤적을 함께 재생합니다(결정 기록 0014·0015).

## 시험용 세트 결과 (버전을 확정한 뒤 실행, 숫자로만 공개)

| | 도착 | 충돌률 (95% 구간) | 실선 침범·이탈 | 시간 초과 | 경로 완주율 | 평균 속도 |
|---|---|---|---|---|---|---|
| **v2 1.1.0** | 190 / 300 | **10.7% (8~15%)** | 39 | 39 | **84.9%** | 24.3 km/h |
| v2 1.0.0 | 184 / 300 | 13.0% (10~17%) | 41 | 36 | 84.2% | 21.4 km/h |
| v1 1.0.0 | 148 / 300 | 29.3% (24~35%) | 41 | 23 | 74.6% | 24.3 km/h |
| 참고선 (MetaDrive 내장 IDM, 내 버전 아님) | 121 / 300 | 31.7% (27~37%) | 56 | 28 | 69.2% | 24.0 km/h |

- v1 → v2 1.0.0: 충돌률 −16.3%p(구간이 겹치지 않음). 대신 시간 초과가 23 → 36으로 늘고 평균 속도가 낮아졌습니다 — 교통이 많을 때 모든 후보가 막혔다고 보고 멈춥니다.
- **v2 1.0.0 → 1.1.0: 앞차를 따라 섰다가 다시 출발할 때 굼뜨던 것을 고쳤습니다.** 매 0.1초 가속도 0에서 다시 계획해 빈 도로에서도 3초 뒤 2.6 m/s였던 것을, 지난 가속을 이어받고(상한 1.5 m/s²) 앞차와 속도 × 1초 + 1m 간격을 두고 앞차 속도를 목표 후보에 넣어 고쳤습니다(3초 뒤 5.6 m/s). 가속만 빠르게 하면 개발용에서 추돌이 3 → 10으로 늘어 셋을 함께 바꿨습니다. 결과를 보기 전에 정한 관문(개발용 완주율 −1%p 이내·충돌 수 늘지 않음)을 넘긴 뒤 시험용을 한 번 돌렸습니다. 완주율 차이 +0.6%p(−1.5 ~ +2.8)는 구간이 0을 포함하므로 '빨라졌고 나빠지지 않았다'로 읽습니다. 대가는 승차감입니다(p95 저크 중앙값 3.9 → 6.8, 결정 기록 0016, 측정 기록 `docs/measurements/2026-12-09-v2-1.1.0.md`).
- **지도 결함**: 시험용 지도 100개 중 15개(45장면, 개발용은 14개·42장면)는 MetaDrive 램프의 실선이 경로의 한 도로 조각을 비스듬히 가로질러, 차가 실선에 닿지 않고 지날 틈이 없습니다(차 반폭 0.93m 통로 검사). 이 장면들에서 모든 운전자가 한 번도 도착하지 못했습니다. 점수에서 빼지 않고, 그 지점의 실선 침범을 실패 유형 "지도 결함"으로 따로 셉니다(`python -m avp mapcheck`, 결정 기록 0006·0018).
- v2 1.0.0과 1.1.0은 각각 확정 뒤 시험용을 한 번 실행했습니다. 참고선·v1은 실패 분류 항목을 채우려고 같은 버전으로 다시 실행했고, 이전 결과와 1200장면 모두 같았습니다. 시험용 결과는 성적표 숫자로만 쓰고, 원인 분석·조정은 개발용으로만 합니다.
- 모든 운전자는 시뮬레이터의 정답 위치를 쓰므로(인식 없음), 이 숫자는 "인식이 완벽할 때"의 판단·제어 성능입니다.

## 실제 도로 장면 시험용 결과 (nuScenes val 135장면, 확정 뒤 한 번, 숫자로만 공개)

| | 도착 | 충돌률 (95% 구간) | 경로 이탈(4m) | 기록 종료 | 경로 진행률 | 평균 속도 |
|---|---|---|---|---|---|---|
| v2 1.1.0 | 68.9% | 17.0% (12~24%) | 0% | 14.1% | 81.3% | 24.6 km/h |
| v2 1.0.0 | 66.7% | 17.8% (12~25%) | 0% | 15.6% | 79.9% | 23.0 km/h |
| **v1 1.0.0** | **89.6%** | **6.7% (4~12%)** | 0% | 3.7% | 91.9% | 28.4 km/h |
| 참고선 (기록 경로를 따라가는 MetaDrive IDM) | 79.3% | 11.1% (7~18%) | 2.2% | 7.4% | 88.0% | 30.6 km/h |
| 실제 운전자 (기록 재생, 비교 기준) | 99.3% | 0.7% (0~4%) | 0% | 0% | 94.7% | 22.0 km/h |

- 주변 차·보행자·물체는 기록대로 움직이고 내 차에 반응하지 않습니다. 경로는 실제 운전자가 달린 길, 시간 한도는 기록 길이(약 20초)입니다.
- **v2는 실제 장면에서 v1보다 약합니다.** 개발용에서 찾은 원인은 두 가지입니다: 주변 차를 직진 등속으로 예측하고, 물체 크기와 상관없이 고정 폭으로 충돌을 판정합니다. 그래서 급제동하고, 반응하지 않는 기록 속 뒤차에 받힙니다(개발용 v2 1.1.0 충돌 20건 중 17건, 1.0.0은 25건 중 23건). 이 두 원인은 1.1.0에서도 고치지 않았습니다. v1·v2는 실제 장면용으로 다시 조정하지 않고 재서 공개했습니다(결정 기록 0008).
- 장면 선정: 개발용 = 공식 train에서 시드 20261202로 150, 시험용 = 공식 val 150 전부. 내 차 이동 20m 미만(정지 장면) 36개는 규칙으로 제외했습니다.
- 데이터: nuScenes (Motional AD Inc.), CC BY-NC-SA 4.0. 가공한 결과도 같은 라이선스를 따르며, Motional은 이 프로젝트를 후원하거나 승인하지 않았습니다. 시험용 135장면은 재생(궤적·지도)과 MCAP까지 공개하고, 개발용은 숫자만 싣습니다(`docs/gates/nuscenes-license.md`).

## 카메라 E2E 시험용 결과 (버전마다 확정 뒤 한 번)

| 경로 완주율 | e2e 1.1.0 (카메라 학생) | e2e 1.0.0 | v2 1.0.0 (선생님) | MetaDrive IDM | 1.1.0 − 1.0.0 (95% 구간) | 1.1.0 − v2 (95% 구간) |
|---|---|---|---|---|---|---|
| 합성 300장면 | 42.8% | 52.0% | 84.2% | 69.2% | −9.3%p (−11.9 ~ −6.6) | −41.4%p (−44.4 ~ −38.5) |
| 실제 도로 135장면 | 48.9% | 55.2% | 79.9% | 88.0% | −6.3%p (−10.6 ~ −2.0) | −31.0%p (−37.6 ~ −24.3) |

- 지금 판은 1.1.0입니다. 1.0.0에서 찾은 학습 데이터 결함 두 가지(회전 도중 안내 신호가 일찍 바뀜, 라벨이 선생님의 실제 조향 경로와 다름)를 '규칙 판 2'로 고쳤는데, 시험용 완주율은 낮아졌습니다(결정 기록 0015).
- 개발용에서 원인을 나눠 보니 **하락은 1.1.0의 변경 탓이라고 할 수 없었습니다.** 세 설정(1.0.0의 설정, 분할만 바꾼 설정, 1.1.0의 설정)을 학습 시드 5개씩으로 학습하면 평균 완주율이 42.4% · 41.9% · 40.2%이고, 1.1.0 설정 − 1.0.0 설정은 −2.2%p(−7.2 ~ +2.0)로 구간이 0을 포함합니다. 1.0.0 모델은 그 설정의 다섯 시드 중 가장 높게 나온 시드였습니다(다시 학습 48.1%, 나머지 넷 평균 41.0%). 시드에 따른 흔들림(표준편차 2.4~3.7%p)이 설정 간 차이보다 커서, 다음 판부터는 시드 여러 개의 평균으로 비교합니다(측정 기록 `docs/measurements/2026-12-08-e2e-1.1.0.md` 5절).
- 모든 묶음에서 선생님과 규칙 기반 IDM보다 낮습니다. 교통이 적으면 곡선·교차로에서 이탈하고(교통량 적음 79/100장면), 많으면 앞차와 충돌합니다(많음 56/100장면). 안내 신호대로 갈래에는 대체로 들어갑니다(합성 실패 289장면 중 다른 갈래로 간 것 6장면).
- DAgger 3라운드는 두 판 모두 개발용 검증 완주율을 유의하게 올리지 못했습니다. 데이터를 4배로 늘리면 열린 고리 오차는 3.6배 줄지만 폐루프 완주율은 평평했습니다(1.0.0에서 잼).
- 성적표의 계산 시간(평균 약 25ms, 장면 3개 동시)에는 카메라 렌더링·캡처가 들어갑니다. ONNX 추론만은 p50 0.93ms(CPU 스레드 1)입니다.
- **e2e 결과는 실행마다 조금 다릅니다.** 카메라 렌더링이 결정론적이지 않아(v2 위치는 같아도 화면 위쪽 픽셀이 다름), 같은 장면을 다시 돌리면 위치가 최대 0.2~3.5m 달랐습니다. 수치는 한 번 실행한 값입니다.
- MetaDrive 그래픽에서만 학습·평가했으므로 실제 카메라 영상에서의 성능은 알 수 없습니다. 노트북 규모 학습입니다(M3 16GB, 표본 14만). 측정 전문: `docs/measurements/2026-12-03-e2e-experiment.md`(1.0.0), `docs/measurements/2026-12-08-e2e-1.1.0.md`(1.1.0).

## 구조

```
sim/   Python 3.11 · MetaDrive 0.4.3 — 운전자(참고선, v1, v2), 평가 러너, 실패 자동 분류·지도 결함 검사, 지표·신뢰구간, 사이트 데이터 묶음, MetaDrive 영상, 회귀 시험, 관제 서버(FastAPI WebSocket, sim/avp/live), 카메라 E2E(sim/avp/e2e — 수집·학습(PyTorch MPS)·ONNX 내보내기·DAgger, 확정 모델 sim/models/)
web/   React · TypeScript · Vite · react-three-fiber — 정적 사이트(서버 없음), MCAP 내보내기(@mcap/core, Foxglove 스키마)
docs/  설계 문서, 구현 계획, 결정 기록(decisions/), 원리 자료·예상 면접 질문(gates/)
```

## 실행

```bash
# 평가 (sim/)
cd sim && uv sync                                                      # E2E 학습(torch, 수 GB)이 필요 없으면 --no-group train
uv run python -m metadrive.pull_asset                                  # MetaDrive 그래픽 assets (uv가 가상환경을 새로 만들면 다시)
uv run python -m avp run --driver v2 --split dev --out ../data          # 개발용 세트 (reference / v1 / v2)
uv run python -m avp run --driver v2 --split test --confirm-final ...   # 시험용: 버전 확정 때 한 번만
# 실제 장면: sim/tools/nuscenes 에서 uv run python convert.py --split dev (nuScenes 원본 필요, 등록·약관 동의)
uv run python -m avp real-scenes --split dev                            # 정지 장면 제외 목록
uv run python -m avp run --driver v1 --split dev --density real         # reference / human / v1 / v2
uv run python -m avp mapcheck --split dev --out ../data                 # 지도 결함 검사
uv run python -m avp ledger runs                                        # 실행·데이터 원장 (run이 성공하면 자동 기록)
uv run python -m avp relabel                                            # 저장된 결과를 지금 규칙으로 다시 분류 미리 보기 (--apply로 적용·원장 기록, 결정 기록 0017·0018)
uv run python -m avp analyze --dry-run                                  # 실패 분석 묶음과 최대 비용 미리 보기 (키 불필요)
uv run python -m avp analyze --driver v2 --budget-usd 6                 # 실패 분석 AI 에이전트 (키: 저장소 루트 claudekey, git 제외)
uv run python -m avp analysis accept                                    # data/analysis/*.review.md 에서 '검증: 예'인 것만 공개 대상으로
uv run python -m avp summary --data ../data
uv run python -m avp live scenes --data ../data                          # 관제 장면 규칙 선정 → sim/avp/live/scenes.json
uv run python -m avp live record                                        # 관제 녹화본 → ../data/live/recording.json.gz (publish가 사이트로 복사)
uv run python -m avp live serve                                         # 로컬 관제 서버 ws://127.0.0.1:8765/live → 사이트 /live?server=ws://localhost:8765
uv run python -m avp clips --data ../data                               # MetaDrive 영상 (창이 열림, macOS 우회 포함)
uv run python -m avp publish --data ../data --out ../web/public/data
uv run python -m avp release-check --repo ..                            # 공개 전 검사
uv run python -m avp nrt                                                # 회귀 시험 (CI에서도 실행)
# 카메라 E2E (개발용만 — 수집 명령은 시험용·검증 장면을 거부, 카메라 창이 뜸). 전체 순서는 sim/scripts/e2e_pipeline.sh
uv run python -m avp e2e collect --seeds 0-79 --tag bc --workers 3        # 선생님(v2) 운전 수집 (--noise 0.1 = DART, --real = 실제 장면, --rules 1 = 1.0.0 규칙)
uv run python -m avp e2e train ../data/e2e/bc ../data/e2e/bc-real --out ../data/e2e/r0   # 학습 (MPS)
uv run python -m avp e2e export ../data/e2e/r0/model.pt --out ../data/e2e/dagger/e2e-r0.onnx --version 1.1.0-dev  # ONNX + 일치 검사 + 추론 지연
uv run python -m avp e2e dagger --start ../data/e2e/dagger/e2e-r0.onnx --bundles ../data/e2e/bc ../data/e2e/bc-real \
  --out ../data/e2e/dagger --real-dir ../data/nuscenes --version 1.1.0-dev --start-train-json ../data/e2e/r0/train.json  # 시작 모델 = 라운드 0
uv run python -m avp e2e finalize --dagger-dir ../data/e2e/dagger --version 1.1.0   # 확정 규칙으로 고른 라운드 → models/
uv run python -m avp run --driver e2e --model models/e2e-1.1.0.onnx --split dev --out ../data
uv run pytest -q

# 사이트 (web/)
cd web && pnpm install
pnpm dev                    # 실제 데이터(public/data) / FIXTURES=1 pnpm dev 는 합성 픽스처
pnpm vitest run && pnpm exec playwright test
pnpm build && pnpm budget   # 첫 화면 JS·CSS, 가장 큰 지연 청크 크기 예산 (CI에서도 실행)
pnpm preview --port 4174 &  # 성능 측정: 네트워크·CPU를 조절한 로딩(FCP·LCP)·재생(fps) — 설명 글 '웹 평가 도구는 어떻게 만들었나'
node scripts/perf.mjs load http://localhost:4174 && node scripts/perf.mjs fps http://localhost:4174
node scripts/og-image.mjs http://localhost:4174   # 링크 미리보기 카드(public/og.png) — 성적표가 바뀌면 다시 (공개 전 검사가 og-image.json으로 대조)
```

## 평가 규칙

- 튜닝·실패 분석·다음 버전 결정은 **개발용 세트만**. 시험용 세트는 버전 확정 후 한 번(`--confirm-final` 없이는 거부).
- 비율은 Wilson 95% 구간, 평균은 부트스트랩 95% 구간.
- 대표 장면과 영상 장면은 규칙으로 선택(도착 장면 중 소요 시간 중앙값, 시드 순서상 첫 충돌·첫 실선 침범). 영상은 매 프레임 위치·결과가 기록과 일치할 때만 싣습니다.
- 같은 버전 + 같은 시드 = 같은 결과(계산 시간 제외, 같은 플랫폼 기준). 결과 파일마다 코드 커밋·MetaDrive 버전·시드를 기록합니다. 공개 데이터 1800장면은 한 커밋(깨끗한 작업 트리)에서 만들었습니다.
  - 예외: 카메라 E2E는 렌더링이 결정론적이지 않아 같은 시드에서도 장면 단위로 달라질 수 있습니다. e2e 시험용 435장면은 버전마다 확정 커밋에서 한 번 만들었고(1.0.0은 9078130, 1.1.0은 8ca9267), 모델 sha256과 학습 데이터 id를 결과 파일에 기록합니다. 같은 모델을 개발용 86장면에서 다시 돌리면 집계 완주율은 0.5%p 안에서 움직였습니다.
- 회귀 시험: 커밋마다 GitHub Actions가 개발용 일부 장면을 v1·v2로 돌려 기준값과 비교합니다. 맥·리눅스 물리 계산 차이로 30장면 중 1장면 정도 달라 허용 오차를 둡니다(결정 기록 0007).

## AI 사용 공개

이 프로젝트는 AI 코딩 도구(Claude Code)와 함께 만들었습니다. 방향과 범위(무엇을 만들지, 어떤 직무를 겨냥할지, 디자인 방향, v1 확정 시점)는 본인이 정했고, 코드·실험·설명 글은 AI와 함께 작성했습니다. 주요 결정은 `docs/decisions/`에 남겼습니다.

## 데이터

합성 장면은 MetaDrive가 시드마다 만든 지도입니다. 실제 도로 장면은 nuScenes(Motional AD Inc., CC BY-NC-SA 4.0)를 ScenarioNet으로 변환한 것이며, 원본·변환물·결과 궤적은 저장소에 넣지 않습니다.
