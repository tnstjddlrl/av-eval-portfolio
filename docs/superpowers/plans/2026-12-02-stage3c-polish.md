# 3C 완성도 다듬기 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 설계 5.6 "준상용" 완성도 기준(첫 화면 2초, 60fps 재생, 모바일 핵심 화면, 링크 미리보기)을 측정으로 확인하고, 점검에서 찾은 결함(표 잘림, 데이터 대기 중 빈 첫 화면, 긴 장면 목록, 표지 없는 영상, 낡은 미리보기)을 고치고, 웹 도구 설명 글을 더한다.

**Architecture:** 정적 사이트 원칙 유지. 첫 화면 문구는 데이터 없이 바로 그리고, three.js 청크는 데이터와 동시에 받는다. 표는 짧은 운전자 이름 + 범례, 구간은 값 아래 줄, 첫 열 고정. 장면 목록 필터는 주소(쿼리)에 두고 60개씩 보여 준다. 영상 표지는 공개 묶음을 만들 때 ffmpeg로 뽑는다. 측정은 `web/scripts/perf.mjs`(네트워크·CPU 조절)와 CI의 크기 예산(`web/scripts/size-budget.mjs`)으로 한다.

**Tech Stack:** React 19 + Vite 8 + react-three-fiber, Vitest, Playwright, Python(avp publish) + ffmpeg.

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md` — 5.6 "완성도 기준", 6 "웹: 주요 흐름 브라우저 자동 테스트, 로딩 성능 측정", 2.1(웹 코드도 설명할 수 있어야 함), 7단계 표 3단계 "완성도 다듬기(성능·모바일·기술 설명 글·디자인)".

## 점검 결과 (2026-12-02, 배포본, 이 계획의 출발점)

- 일반 회선(10Mbps·40ms): 모든 화면 LCP 0.65~1.15초 → 기준 충족.
- 느린 4G + 모바일(1.6Mbps·150ms·CPU 4배): 첫 화면 FCP 1.42초, LCP 2.78초. 첫 화면 제목이 index.json·scorecard.json을 기다린 뒤에야 그려진다.
- 재생: 데스크톱·CPU 4배 모바일 모두 60fps. 실제 장면만 재생 중 한 번 약 200ms 멈춤(물체 수가 바뀔 때 InstancedMesh를 새로 만듦).
- 초기 CSS 243KB(gzip 107KB) — 대부분 IBM Plex Sans KR 3굵기 × 약 120 부분집합의 @font-face.
- 성적표: 데스크톱 1440px에서도 실제 장면 표 오른쪽 열이 잘림. 모바일에선 지표 열이 화면 밖. 운전자 이름 "참고선 (MetaDrive 내장 IDM · 내 버전 아님)"이 첫 열 폭을 차지.
- 실행 기록 표: 데이터 열 잘림.
- 장면 목록: 735개를 한 번에 그림(모바일 높이 약 55,000px). 장면을 열고 돌아오면 필터가 초기화됨.
- 첫 화면 MetaDrive 영상 3개: 표지가 없어 검은 상자.
- 링크 미리보기 이미지(og.png)와 설명 문구가 v1 시절 그대로("v1 차선 유지를 600장면").
- 글 안 링크가 브라우저 기본 파란색(#0000EE).
- 설명 페이지: 글 10편이 목차 없이 이어짐(모바일 높이 약 24,000px). 웹 도구 자체(파일 형식·재생·3D·성능)를 설명하는 글이 없음.

## Global Constraints

- 정적 사이트(서버 없음). 새 런타임 의존성 추가 금지.
- 사이트 문구는 한국어. 로컬 계정 경로를 공개 글에 쓰지 않는다.
- 참고선이 "내 버전 아님", 실제 운전자가 "기록 재생·참고용"이라는 표시는 표를 줄여도 같은 화면에 보여야 한다.
- nuScenes 출처·비승인 문구 유지. 개발용 실제 장면은 재생 공개하지 않는다(숫자만).
- 설명 글의 숫자는 이 계획의 측정 스크립트로 잰 값만 쓴다(측정 조건 함께 표기).
- AI 사용 공개는 사실대로(코드·글 모두 Claude 작성).
- 커밋 메시지 끝: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. index.json을 못 받아도 첫 화면 제목·소개 문구는 보이고, 데이터 자리에는 한국어 오류와 다시 시도가 나온다(Task 1 테스트).
2. 장면 목록 주소에 이상한 필터 값(`?split=foo`)이 와도 빈 목록이 아니라 "전체"로 취급한다(Task 4 테스트).
3. 물체가 0개인 장면, 물체 수가 장면 중간에 늘어나는 장면에서도 3D가 깨지지 않는다(Task 2 테스트: `maxOthers`가 1 이상).
4. ffmpeg가 없는 환경에서 공개 묶음을 만들면 표지 없이 영상만 싣는다(필드 생략, Task 5 테스트).
5. 320px 폭 휴대폰에서도 모든 화면에 페이지 가로 스크롤이 없다(Task 3에서 모바일 e2e에 320px 추가).

---

### Task 1: 첫 화면을 데이터보다 먼저 그리기 + 3D 청크 미리 받기 + 글꼴 줄이기 + 크기 예산

**Files:**
- Modify: `web/src/pages/Home.tsx` — 제목·소개(`hero-copy`)는 `Status` 밖에서 바로 그림. 데이터 자리(재생기·핵심 숫자·영상)만 `Status`.
- Modify: `web/src/player/Player.tsx` — `export const preloadScene3D = () => import('./Scene3D')`, `lazy(preloadScene3D)`.
- Modify: `web/src/pages/Home.tsx`, `web/src/pages/SceneView.tsx` — 처음 그릴 때 `preloadScene3D()` 호출(데이터 기다리지 않음).
- Modify: `web/src/main.tsx` — 쓰지 않는 굵기 글꼴 import 제거(쓰는 굵기는 코드에서 grep으로 확인: CSS의 600은 700으로 그려짐).
- Create: `web/scripts/size-budget.mjs`, Modify: `web/package.json`(`"budget": "node scripts/size-budget.mjs"`), `.github/workflows/ci.yml`(빌드 뒤 `pnpm budget`).
- Test: `web/src/pages/Home.test.tsx`

**Interfaces:**
- Produces: `preloadScene3D(): Promise<unknown>` (Player.tsx). `pnpm budget` — `dist/index.html`이 처음 불러오는 JS·CSS gzip 합계와 가장 큰 지연 청크를 표로 출력, 예산 초과 시 exit 1.

- [ ] **Step 1: 실패 테스트** — `Home.test.tsx`: `../data/load`를 모킹해 `loadIndex`·`loadScorecard`가 끝나지 않는 Promise를 돌려줄 때 `getByRole('heading', { level: 1 })`에 `'시뮬레이터에서 자율주행 개발 흐름을'`이 있다. 둘째 테스트: `loadIndex`가 reject하면 제목은 그대로 있고 `'다시 시도'` 버튼이 보인다.
- [ ] **Step 2:** `pnpm vitest run src/pages/Home.test.tsx` → FAIL(제목 없음, 불러오는 중만 보임).
- [ ] **Step 3: 구현** — Home 구조를 `hero-copy`(정적) + `HeroData`(Status)로 나눈다. 불러오는 동안 재생기 자리는 기존 `.hero-player > .loading` 크기 예약을 그대로 쓴다(CLS 0 유지).
- [ ] **Step 4:** 같은 명령 → PASS. 전체 `pnpm vitest run` PASS.
- [ ] **Step 5: preload·글꼴** — `preloadScene3D` 추가, Home·SceneView에서 `useEffect(() => { preloadScene3D() }, [])`. main.tsx에서 안 쓰는 굵기 제거.
- [ ] **Step 6: 크기 예산** — `size-budget.mjs`: index.html의 `<script type=module src>`, `<link rel=stylesheet|modulepreload href>`를 모아 gzip(zlib, level 9) 크기 합산. 예산은 Step 5 뒤 실측값 + 약 10% 여유로 정해 스크립트 상단 상수에 적는다(초기 JS, 초기 CSS, 가장 큰 지연 청크 세 가지). `BUDGET_SCALE` 환경 변수(기본 1)를 곱한다.
- [ ] **Step 7:** `pnpm build && pnpm budget` → 통과 표 출력, exit 0. `BUDGET_SCALE=0.5 pnpm budget` → exit 1.
- [ ] **Step 8:** `pnpm build && pnpm exec playwright test` → 전부 PASS.
- [ ] **Step 9: 커밋** `perf(web): 첫 화면 문구를 데이터보다 먼저, 3D 청크 미리 받기, 글꼴 굵기 줄이기, 크기 예산`

### Task 2: 3D 재생 — 물체 수 고정 할당, 앞을 더 보는 카메라, 내 차 앞머리

**Files:**
- Create: `web/src/player/scene-math.ts`, Test: `web/src/player/scene-math.test.ts`
- Modify: `web/src/player/Scene3D.tsx`, `web/src/player/Player.tsx`

**Interfaces:**
- Produces: `maxOthers(ep: EpisodeJson): number` — 모든 프레임의 주변 물체 수 최댓값, 최소 1. `followTarget(pose: Pose, viewWidthM: number): { x: number; y: number }` — 내 차 위치에서 진행 방향으로 `LOOKAHEAD_FRAC * viewWidthM`만큼 앞. `LOOKAHEAD_FRAC = 0.2`.
- Scene3D props에 `capacity: number` 추가(Player가 `useMemo(() => maxOthers(ep, compare?.ep))` 아님 — 내 에피소드 기준으로만; 비교 운전자는 내 차만 그림).

- [ ] **Step 1: 실패 테스트** — `maxOthers`: 물체 0개 에피소드 → 1; 프레임별 2·5·3개 → 5. `followTarget`: heading 0, viewWidth 100 → (x+20, y); heading π/2 → (x, y+20).
- [ ] **Step 2:** `pnpm vitest run src/player/scene-math.test.ts` → FAIL(모듈 없음).
- [ ] **Step 3: 구현** — scene-math.ts. Scene3D: `Others`는 `capacity`로 한 번만 할당(`key` 제거, `count`만 바꿈). `Follow`는 `size.width / camera.zoom`로 보이는 폭(m)을 구해 `followTarget` 사용. 내 차 앞쪽 1/4에 진한 색(`--ink`) 앞머리 상자를 더해 방향을 보이게.
- [ ] **Step 4:** 같은 명령 PASS, 전체 vitest PASS.
- [ ] **Step 5: 측정** — `pnpm build && pnpm preview`를 띄우고 `node scripts/perf.mjs fps <주소>`(Task 8에서 정식화하는 스크립트를 이 태스크에서 먼저 만든다: Create `web/scripts/perf.mjs`)로 실제 장면 재생 longtask 합이 50ms 미만인지 확인.
- [ ] **Step 6: 커밋** `perf(web): 3D 물체 버퍼를 한 번만 할당, 진행 방향 앞을 더 보는 카메라, 내 차 앞머리 표시`

### Task 3: 표 — 짧은 운전자 이름 + 범례, 구간은 값 아래, 첫 열 고정, 잘림 없애기

**Files:**
- Modify: `web/src/data/labels.ts` — `SHORT_DRIVER_LABEL: Record<string, string> = { reference: '참고선 IDM', human: '실제 운전자' }`, `shortLabel(name, full)`, `DRIVER_LEGEND = '참고선 IDM = MetaDrive 내장 운전자(내 버전 아님) · 실제 운전자 = nuScenes 기록 재생(참고용)'`.
- Modify: `web/src/pages/Scorecard.tsx` — 행 머리에 짧은 이름, 표 위에 범례, 실제 장면 표에서는 모든 행이 같은 "교통량" 열을 뺌.
- Modify: `web/src/pages/Failures.tsx`(실제 장면 표 열 머리), `web/src/pages/Runs.tsx`(긴 글 열 `className="wrap"`).
- Modify: `web/src/index.css` — 표 안 `small` 블록 표시(값 아래 줄), `thead th` 줄바꿈 허용, 첫 열 `position: sticky; left: 0; background: var(--paper)`, `.table-wrap` 오른쪽 스크롤 그림자(`background-attachment: local` 기법), `td.wrap { white-space: normal; min-width: 16ch }`.
- Test: `web/src/data/labels.test.ts`, `web/e2e/site.spec.ts`

- [ ] **Step 1: 실패 테스트** — labels: `shortLabel('reference', '참고선 (MetaDrive 내장 IDM · 내 버전 아님)') === '참고선 IDM'`, `shortLabel('v2', 'v2 차선 변경·회피') === 'v2 차선 변경·회피'`. e2e:
  - `데스크톱: 성적표·실행 기록 표가 잘리지 않는다` — 1440×900에서 `/scorecard`, `/runs`의 모든 `.table-wrap`이 `scrollWidth <= clientWidth + 1`.
  - `휴대폰: 성적표 첫 지표 열이 화면 안에 보인다` — 390px에서 첫 표의 `th`'충돌률' 오른쪽 끝 ≤ 390.
  - 기존 `성적표에 참고선과 v1이 있다` → 범례에 `'내 버전 아님'`, 행에 `'참고선 IDM'`과 `'v1 차선 유지'`.
  - 모바일 가로 스크롤 테스트를 390px과 320px 두 폭으로.
- [ ] **Step 2:** `pnpm vitest run src/data/labels.test.ts` FAIL, `pnpm build && pnpm exec playwright test -g "잘리지|첫 지표|참고선과"` FAIL.
- [ ] **Step 3: 구현.**
- [ ] **Step 4:** 위 명령 PASS, 전체 vitest·e2e PASS. 1440·390 스크린샷을 눈으로 확인.
- [ ] **Step 5: 커밋** `fix(web): 성적표·실행 기록 표가 잘리지 않게 — 짧은 운전자 이름과 범례, 구간은 값 아래, 첫 열 고정`

### Task 4: 장면 목록 — 필터를 주소에, 60개씩 보기

**Files:**
- Modify: `web/src/pages/Scenes.tsx` — `useSearchParams`로 `split`·`density`·`outcome`(기본 `all`, 허용 값 밖이면 `all`), `PAGE = 60`, "더 보기 (남은 N개)" 버튼, 개수 문구 `"{전체}개 장면 · {보이는}개 표시"`. 필터가 바뀌면 다시 60개부터.
- Test: Create `web/src/pages/Scenes.test.tsx`, Modify `web/e2e/site.spec.ts`

- [ ] **Step 1: 실패 테스트** — vitest(loadIndex 모킹, 장면 130개): 처음 60개 `li`; 더 보기 → 120; 다시 → 130, 버튼 사라짐. `MemoryRouter initialEntries={['/scenes?split=test']}` → 시험용만. `?split=foo` → 130개 기준(전체). e2e: 필터 시험용 → 장면 열기 → 뒤로 → 필터 값 시험용 유지.
- [ ] **Step 2:** `pnpm vitest run src/pages/Scenes.test.tsx` FAIL.
- [ ] **Step 3: 구현.**
- [ ] **Step 4:** vitest·e2e PASS.
- [ ] **Step 5: 커밋** `feat(web): 장면 목록 필터를 주소에 남기고 60개씩 보여 주기`

### Task 5: 영상 표지 이미지

**Files:**
- Modify: `sim/avp/publish.py` — 영상을 복사할 때 `_poster(mp4, jpg) -> bool`(ffmpeg 있으면 `-sseof -1 -i <mp4> -frames:v 1 -q:v 4`로 끝 1초 전 프레임, 실패·없음이면 False). 성공하면 clip 항목에 `"poster": "clips/<driver>/<id>.jpg"`.
- Modify: `sim/tests/test_publish.py` — ffmpeg 있을 때 표지 파일·필드, `shutil.which`를 None으로 바꾸면 필드 없음.
- Modify: `web/src/data/types.ts`(`poster?: string`), `web/src/pages/Home.tsx`·`SceneView.tsx`(`poster` 속성), 픽스처 재생성(`cd sim && uv run python -m avp fixtures` 기본 출력).
- Test: `web/e2e/site.spec.ts` — 픽스처 영상에 `poster`가 있으면 `video[poster]`.

- [ ] **Step 1: 실패 테스트(sim)** → `uv run pytest tests/test_publish.py -q -k poster` FAIL.
- [ ] **Step 2: 구현(sim)** → PASS, `uv run pytest -q` 전체 PASS.
- [ ] **Step 3: 웹** — 타입·속성, 픽스처 재생성, e2e 추가 → PASS.
- [ ] **Step 4: 커밋** `feat: MetaDrive 영상 표지 이미지(끝 1초 전 프레임) — 공개 묶음에서 ffmpeg로 생성`

### Task 6: 링크 미리보기 카드 + 설명 문구

**Files:**
- Modify: `web/scripts/og-image.mjs` — 주어진 사이트에서 대표 장면 캔버스를 몇 초 재생 뒤 캡처하고, 첫 화면의 핵심 숫자 두 개(`[data-testid=key-number] b`와 `.k`)를 읽어, `page.setContent`로 1200×630 카드(제목·숫자 2개·3D 캡처·사이트 주소)를 그려 `public/og.png`로 저장.
- Modify: `web/index.html` — description·og:description을 지금 내용(v1·v2, 합성 600 + nuScenes 실제 장면, 재생·성적표·실패 분석·MCAP)으로.

- [ ] **Step 1:** 생성 이미지·문구는 TDD 예외(생성물·설정) — 원장에 Ruling으로 남긴다.
- [ ] **Step 2:** 로컬 미리보기(`pnpm preview`)를 대상으로 스크립트 실행 → og.png를 열어 눈으로 확인(1200×630, 숫자가 사이트와 같음).
- [ ] **Step 3: 커밋** `feat(web): 링크 미리보기 카드 이미지와 설명 문구를 지금 내용으로`

### Task 7: 디자인 일관성 — 링크 색, 장면 화면 도구줄

**Files:**
- Modify: `web/src/index.css` — 본문 링크 `color: var(--accent)`, 방문 후도 같은 색, `text-underline-offset: 2px`. 머리글 내비게이션 규칙은 그대로.
- Modify: `web/src/pages/SceneView.tsx`·`index.css` — 휴대폰에서 MCAP 버튼이 들여쓰기 없이 도구줄에 정렬(원인은 구현 때 DOM으로 확인).
- Test: `web/e2e/site.spec.ts` — `/about`의 저장소 링크 계산 색이 `rgb(31, 95, 191)`; 390px 장면 화면에서 MCAP 버튼 왼쪽 끝이 운전자 버튼 왼쪽 끝과 같음(±1px).

- [ ] **Step 1: 실패 테스트** → `pnpm build && pnpm exec playwright test -g "링크 색|MCAP 버튼 정렬"` FAIL.
- [ ] **Step 2: 구현** → PASS, 전체 e2e PASS.
- [ ] **Step 3: 커밋** `style(web): 링크 색을 강조색으로 통일, 휴대폰 장면 도구줄 정렬`

### Task 8: 설명 글 — 목차, 웹 도구 글, 측정 기록, 결정 기록·README

**Files:**
- Modify: `web/scripts/perf.mjs`(Task 2에서 만든 것 정리: `load <주소>` 모드 — 일반 회선/느린 4G+모바일 두 조건에서 화면별 FCP·LCP·CLS·전송량, `fps <주소>` 모드 — 재생 5초 fps·프레임 간격 p95·longtask 합).
- Modify: `web/src/pages/About.tsx` — 섹션마다 ASCII id(`v1`, `v2`, `evaluation`, `real-scenes`, `mcap`, `ledger`, `failure-agent`, `web-tool`, `limitations`, `ai-disclosure`, `decisions`, `data-source`, `repo`), 맨 위 `<nav aria-label="목차">` 목록.
- Create: `web/src/content/ko/web-tool.md` — 웹 평가 도구 구조: 결과 파일(gz JSON, 장면별 지도·기록 분리)과 불러오기, 재생 시계(usePlayback)와 위치 보간(poseAt), 3D(정사영 카메라·선 묶음·InstancedMesh·따라가기), 그래프(SVG), 코드 나누기, 측정한 성능(perf.mjs 결과와 조건), 테스트(vitest·Playwright·크기 예산), 배포. 코드 위치를 함께 적는다.
- Create: `docs/decisions/0012-polish.md`, Modify: `web/src/i18n/ko.ts`(결정 목록에 "0012 완성도 다듬기"), `README.md`(웹 도구 글·측정 명령 한 줄).
- Test: `web/e2e/site.spec.ts` — `설명 목차에서 웹 도구 글로 이동`: 목차 링크 클릭 → 주소 `#web-tool`, 제목 "웹 평가 도구는 어떻게 만들었나"가 화면 안.

- [ ] **Step 1: 실패 e2e** → FAIL.
- [ ] **Step 2: 측정** — 이 브랜치 빌드를 `pnpm preview`로 띄워 `perf.mjs load`·`fps` 실행. main 빌드도 같은 방식으로 재서 전·후 표를 만든다.
- [ ] **Step 3: 글·목차·결정 기록·README 작성**(숫자는 Step 2 값만).
- [ ] **Step 4:** vitest·build·budget·e2e 전부 PASS.
- [ ] **Step 5: 커밋** `docs: 웹 평가 도구 설명 글과 측정 기록, 설명 목차, 결정 기록 0012`
