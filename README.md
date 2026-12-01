# 자율주행 평가 도구 포트폴리오

시뮬레이터(MetaDrive)에서 자율주행 개발 흐름을 끝까지 돌려 보고, 그것을 평가하는 도구를 만든 웹 개발자의 포트폴리오입니다.

- 사이트: https://av-eval-portfolio.vercel.app
- v1 차선 유지(Pure Pursuit + IDM + 곡선 앞 감속)를 MetaDrive 합성 장면 600개(개발용 300 / 시험용 300)에서 평가하고, 결과를 브라우저 3D 재생·성적표·실패 장면·MetaDrive 실제 렌더링 영상으로 보여줍니다.

## 시험용 세트 결과 (v1 1.0.0, 단 한 번 실행)

| | 도착 | 충돌률 (95% 구간) | 실선 침범·이탈 | 시간 초과 | 경로 완주율 |
|---|---|---|---|---|---|
| v1 1.0.0 | 148 / 300 | 29.3% (24~35%) | 41 | 23 | 74.6% |
| 참고선 (MetaDrive 내장 IDM, 내 버전 아님) | 121 / 300 | 31.7% | 56 | 28 | 69.2% |

가장 큰 한계는 교차로에서 가로지르거나 회전하는 차와의 충돌입니다(시험용 v1 차량 충돌 88장면 중 50장면; 같은 방향 앞차 추돌은 25장면). v1은 같은 차선의 앞차만 보고 다른 방향의 차를 예측하지 않습니다. 모든 운전자는 시뮬레이터의 정답 위치를 쓰므로(인식 없음), 이 숫자는 "인식이 완벽할 때"의 판단·제어 성능입니다.

## 구조

```
sim/   Python 3.11 · MetaDrive 0.4.3 — 운전자(참고선, v1), 평가 러너, 지표·신뢰구간, 사이트 데이터 묶음, MetaDrive 영상
web/   React · TypeScript · Vite · react-three-fiber — 정적 사이트(서버 없음)
docs/  설계 문서, 구현 계획, 결정 기록(decisions/), 원리 자료·예상 면접 질문(gates/)
```

## 실행

```bash
# 평가 (sim/)
cd sim && uv sync
uv run python -m avp run --driver v1 --split dev --out ../data          # 개발용 세트
uv run python -m avp run --driver v1 --split test --confirm-final ...   # 시험용: 버전 확정 때 한 번만
uv run python -m avp summary --data ../data
uv run python -m avp clips --data ../data                               # MetaDrive 영상 (창이 열림, macOS 우회 포함)
uv run python -m avp publish --data ../data --out ../web/public/data
uv run python -m avp release-check --repo ..                            # 공개 전 검사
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
- 같은 버전 + 같은 시드 = 같은 결과(계산 시간 제외). 결과 파일마다 코드 커밋·MetaDrive 버전·시드를 기록합니다.

## AI 사용 공개

이 프로젝트는 AI 코딩 도구(Claude Code)와 함께 만들었습니다. 방향과 범위(무엇을 만들지, 어떤 직무를 겨냥할지, 디자인 방향, v1 확정 시점)는 본인이 정했고, 코드·실험·설명 글은 AI와 함께 작성했습니다. 주요 결정은 `docs/decisions/`에 남겼습니다.

## 데이터

장면은 모두 MetaDrive가 만든 합성 지도입니다(실제 주행 데이터 없음).
