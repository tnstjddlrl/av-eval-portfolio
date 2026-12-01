# 자율주행 평가 도구 포트폴리오

시뮬레이터(MetaDrive)에서 자율주행 개발 흐름을 끝까지 돌려 보고, 그것을 평가하는 도구를 만든 웹 개발자의 포트폴리오입니다.

- 사이트: https://av-eval-portfolio.vercel.app
- v1 차선 유지(Pure Pursuit + IDM + 곡선 앞 감속)와 v2 차선 변경·회피(Frenet 후보 궤적 + 비용 선택)를 MetaDrive 합성 장면 600개(개발용 300 / 시험용 300)에서 평가하고, 결과를 브라우저 3D 재생·버전 비교·성적표·실패 분석·MetaDrive 실제 렌더링 영상으로 보여줍니다.

## 시험용 세트 결과 (버전을 확정한 뒤 실행, 숫자로만 공개)

| | 도착 | 충돌률 (95% 구간) | 실선 침범·이탈 | 시간 초과 | 경로 완주율 | 평균 속도 |
|---|---|---|---|---|---|---|
| **v2 1.0.0** | 184 / 300 | **13.0% (10~17%)** | 41 | 36 | **84.2%** | 21.4 km/h |
| v1 1.0.0 | 148 / 300 | 29.3% (24~35%) | 41 | 23 | 74.6% | 24.3 km/h |
| 참고선 (MetaDrive 내장 IDM, 내 버전 아님) | 121 / 300 | 31.7% (27~37%) | 56 | 28 | 69.2% | 24.0 km/h |

- v1 → v2: 충돌률 −16.3%p(구간이 겹치지 않음). 대신 시간 초과가 23 → 36으로 늘고 평균 속도가 낮아졌습니다 — 교통이 많을 때 모든 후보가 막혔다고 보고 멈춥니다.
- **지도 결함**: 시험용 지도 100개 중 8개(24장면, 개발용은 12개·36장면)는 경로의 한 도로 조각에서 모든 차선 중심선 가까이(1.0m 안)를 MetaDrive 램프의 실선이 지나갑니다. 개발용의 이 36장면에서 세 운전자 모두 한 번도 도착하지 못했습니다. 점수에서 빼지 않고, 그 지점의 실선 침범을 실패 유형 "지도 결함"으로 따로 셉니다(`python -m avp mapcheck`, 결정 기록 0006).
- v2 1.0.0은 확정 뒤 시험용을 한 번 실행했습니다. 참고선·v1은 실패 분류 항목을 채우려고 같은 버전으로 다시 실행했고, 이전 결과와 1200장면 모두 같았습니다. 시험용 결과는 성적표 숫자로만 쓰고, 원인 분석·조정은 개발용으로만 합니다.
- 모든 운전자는 시뮬레이터의 정답 위치를 쓰므로(인식 없음), 이 숫자는 "인식이 완벽할 때"의 판단·제어 성능입니다.

## 구조

```
sim/   Python 3.11 · MetaDrive 0.4.3 — 운전자(참고선, v1, v2), 평가 러너, 실패 자동 분류·지도 결함 검사, 지표·신뢰구간, 사이트 데이터 묶음, MetaDrive 영상, 회귀 시험
web/   React · TypeScript · Vite · react-three-fiber — 정적 사이트(서버 없음)
docs/  설계 문서, 구현 계획, 결정 기록(decisions/), 원리 자료·예상 면접 질문(gates/)
```

## 실행

```bash
# 평가 (sim/)
cd sim && uv sync
uv run python -m avp run --driver v2 --split dev --out ../data          # 개발용 세트 (reference / v1 / v2)
uv run python -m avp run --driver v2 --split test --confirm-final ...   # 시험용: 버전 확정 때 한 번만
uv run python -m avp mapcheck --split dev --out ../data                 # 지도 결함 검사
uv run python -m avp summary --data ../data
uv run python -m avp clips --data ../data                               # MetaDrive 영상 (창이 열림, macOS 우회 포함)
uv run python -m avp publish --data ../data --out ../web/public/data
uv run python -m avp release-check --repo ..                            # 공개 전 검사
uv run python -m avp nrt                                                # 회귀 시험 (CI에서도 실행)
uv run pytest -q

# 사이트 (web/)
cd web && pnpm install
pnpm dev                    # 실제 데이터(public/data) / FIXTURES=1 pnpm dev 는 합성 픽스처
pnpm vitest run && pnpm exec playwright test
```

## 평가 규칙

- 튜닝·실패 분석·다음 버전 결정은 **개발용 세트만**. 시험용 세트는 버전 확정 후 한 번(`--confirm-final` 없이는 거부).
- 비율은 Wilson 95% 구간, 평균은 부트스트랩 95% 구간.
- 대표 장면과 영상 장면은 규칙으로 선택(도착 장면 중 소요 시간 중앙값, 시드 순서상 첫 충돌·첫 실선 침범). 영상은 매 프레임 위치·결과가 기록과 일치할 때만 싣습니다.
- 같은 버전 + 같은 시드 = 같은 결과(계산 시간 제외, 같은 플랫폼 기준). 결과 파일마다 코드 커밋·MetaDrive 버전·시드를 기록합니다. 공개 데이터 1800장면은 한 커밋(깨끗한 작업 트리)에서 만들었습니다.
- 회귀 시험: 커밋마다 GitHub Actions가 개발용 일부 장면을 v1·v2로 돌려 기준값과 비교합니다. 맥·리눅스 물리 계산 차이로 30장면 중 1장면 정도 달라 허용 오차를 둡니다(결정 기록 0007).

## AI 사용 공개

이 프로젝트는 AI 코딩 도구(Claude Code)와 함께 만들었습니다. 방향과 범위(무엇을 만들지, 어떤 직무를 겨냥할지, 디자인 방향, v1 확정 시점)는 본인이 정했고, 코드·실험·설명 글은 AI와 함께 작성했습니다. 주요 결정은 `docs/decisions/`에 남겼습니다.

## 데이터

장면은 모두 MetaDrive가 만든 합성 지도입니다(실제 주행 데이터 없음).
