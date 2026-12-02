# 3A-1단계: MCAP 내보내기 + Foxglove 연동 — 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 장면 화면의 "MCAP 받기" 버튼이 지금 보고 있는 에피소드를 Foxglove에서 바로 열리는 MCAP 파일로 만들어 내려받게 하고, 그 파일이 공식 라이브러리로 다시 읽히며 모든 메시지가 Foxglove 스키마를 통과함을 테스트로 고정한다.

**Architecture:**
- MCAP은 **브라우저에서 만든다.** 사이트가 이미 받은 에피소드 JSON과 지도 JSON을 공식 `@mcap/core`로 변환하므로, 서버와 추가 저장 공간이 필요 없다(설계 5.1 "프레임 형식 하나"를 업계 형식으로 옮긴 것).
- 변환은 두 단계로 나눈다. 순수 함수 `episodeMessages`(에피소드 → 토픽별 메시지 목록)와 `writeMcap`(메시지 목록 → MCAP 바이트)이다.
- 변환 코드는 버튼을 누를 때만 불러와서(동적 import) 첫 화면 용량에 영향을 주지 않는다.

**Tech Stack:** `@mcap/core` 2.4.0(공식 MCAP TypeScript 라이브러리), `@foxglove/schemas` 2.4.0(Foxglove JSON 스키마), `ajv`(테스트에서 스키마 검증, devDependency), 기존 React·Vite·vitest·Playwright. 확인 보조: Python `mcap`(공식 Python 리더, `uv run --with`로 일회성).

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md`. 이 계획이 구현하는 부분은 다음과 같다.
- 5.1: 프레임 형식 하나, MCAP 내보내기 → Foxglove 등 공개 도구
- 5.6: 장면마다 MCAP 다운로드 버튼, 기술 설명의 "MCAP·Foxglove 연동(자체 뷰어와의 비교 글)"
- 5.7: 공식 MCAP 라이브러리로 파일 형식만 맞추고, 메시지 스키마는 Foxglove에서 바로 보이는 형식을 우선
- 6장: 다시 읽어 검증, Foxglove 수동 확인 기록

3단계의 다중 실행 관제·명령 채널과 2C(실시간 서버)는 사용자 결정으로 보류한다.

사전 시험(2026-12-02): Node에서 `McapWriter` + `TempBuffer`로 `foxglove.SceneUpdate` JSON 메시지 3개를 쓰고 `McapIndexedReader`로 다시 읽었다(45KB, 대부분 스키마). `@foxglove/schemas`에는 export map이 없어 Node에서는 `.../jsonschema.js`로 불러야 하지만, Vite에서는 `@foxglove/schemas/jsonschema`로 된다. ajv가 SceneUpdate·FrameTransform·Log 스키마를 모두 컴파일한다.

## Global Constraints

- 사이트의 모든 화면은 서버 없이 동작한다(설계 4.1). MCAP도 브라우저에서 만든다.
- 에피소드·지도 JSON 형식(`avp.episode/1`, `avp.map/1`)과 시뮬레이터 코드는 바꾸지 않는다.
- 숫자만 공개 중인 실제 장면(nuScenes)은 재생 파일이 없으므로 MCAP 버튼도 없다(새 데이터를 공개하지 않는다).
- 코드 식별자 영어, 주석·문서·커밋·화면 문구 한국어. 커밋 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. 작업 브랜치 `stage3a-mcap`(main에서).
- 첫 화면 JS 묶음은 이 작업으로 5KB(gzip) 넘게 늘지 않는다 — MCAP 코드는 별도 조각(chunk).
- 배포는 지금까지와 같다(`web/`에서 `vercel build --prod` → `vercel deploy --prebuilt --prod`), 배포 전 `python -m avp release-check --repo ..` 통과.

## Review Focus

1. **솎인 주변 차 기록(null 프레임)이 있는 공개용 에피소드** → MCAP의 주변 차는 재생 화면과 같은 보간 위치로 매 프레임 나온다(빈 프레임·예외 없음). (Task 1: `test('솎인 프레임의 주변 차는 보간 위치로')`)
2. **긴 에피소드(1000프레임 × 주변 차 30대)** → 3초 안에 만들어지고 15MB를 넘지 않는다. (Task 2: `test('긴 에피소드도 빠르고 크지 않다')`)
3. **계획 경로가 없는 운전자(참고선)** → `/plan` 메시지가 없을 뿐 파일은 정상이다. (Task 1: `test('계획 경로가 없으면 /plan이 없다')`)
4. **한국어 실패 유형·운전자 이름** → 결과 메시지에 깨지지 않고 들어가고 다시 읽어도 같다. (Task 2: `test('한국어 결과 문구가 그대로 다시 읽힌다')`)
5. **MCAP을 만드는 중 실패(예: 메모리)** → 버튼이 다시 눌리는 상태로 돌아오고 한국어 오류 문구가 보인다. (Task 3: `test('만들기 실패를 알린다')`)

---

## File Structure

```
web/src/mcap/scene.ts        # 에피소드+지도 → 토픽별 메시지 목록 (순수 함수, Foxglove 스키마 모양)
web/src/mcap/write.ts        # 메시지 목록 → MCAP 바이트 (@mcap/core), 스키마·채널 등록
web/src/mcap/download.ts     # 파일 이름·Blob 내려받기 (SceneView가 동적 import)
web/src/mcap/McapButton.tsx  # 버튼·만드는 중·오류 표시
web/src/mcap/scene.test.ts, write.test.ts
web/src/pages/SceneView.tsx  # "MCAP 받기" 버튼
web/src/content/ko/mcap-foxglove.md (새), web/src/pages/About.tsx, web/src/i18n/ko.ts
web/e2e/site.spec.ts
docs/decisions/0009-mcap-foxglove.md, docs/gates/stage3a-mcap.md
```

---

### Task 1: 에피소드 → Foxglove 메시지

**Files:**
- Create: `web/src/mcap/scene.ts`, `web/src/mcap/scene.test.ts`
- Modify: `web/package.json`(dependencies `@mcap/core@^2.4.0`, `@foxglove/schemas@^2.4.0`; devDependencies `ajv`) — `pnpm add`로

**Interfaces:**
- Consumes: `poseAt(ep, t)`(`web/src/data/pose.ts`, 주변 차 보간·종류 코드), `EpisodeJson`, `MapJson`(`web/src/data/types.ts`)
- Produces:
  - `type SchemaName = 'foxglove.FrameTransform' | 'foxglove.SceneUpdate' | 'foxglove.Log' | 'avp.EgoState'`
  - `interface McapMessage { topic: string; schema: SchemaName; logTime: bigint; data: Record<string, unknown> }`
  - `episodeMessages(ep: EpisodeJson, map: MapJson, info: { sceneId: string; driverLabel: string; outcomeText: string }): McapMessage[]` — logTime 오름차순, 같은 시각이면 아래 토픽 순서
  - `EGO_STATE_SCHEMA`(JSON Schema 객체, title `avp.EgoState`)
  - 토픽과 내용(값 그대로):
    - `/map` (SceneUpdate, logTime 0n 한 번): 엔티티 `map`, frame `map`. 지도 선마다 `LinePrimitive`(type 0 = LINE_STRIP, thickness 0.15, scale_invariant false). 색: solid·edge 흰색(1,1,1,1), broken (0.85,0.85,0.83,1).
    - `/tf` (FrameTransform, 매 프레임): parent `map`, child `ego`, translation (x, y, 0), rotation = z축 회전 (0, 0, sin(h/2), cos(h/2)).
    - `/scene` (SceneUpdate, 매 프레임): 엔티티 `ego`(cube 4.6×1.9×1.5, 위치 z 0.75, 색 #1f5fbf), 엔티티 `others`(주변 물체마다 cube).
      - 크기: 길이×폭×높이(차량 1.5, 보행자·자전거 1.7, 물체 0.8)
      - 색: 종류 0 (0.55,0.55,0.53), 1·2 #0b4f4a, 3 #3f3f3a
      - 위치는 `poseAt(ep, t).others`
    - `/plan` (SceneUpdate, 계획이 있는 프레임만): 엔티티 `plan`, 점들을 잇는 LINE_STRIP(색 #1f5fbf, z 0.1).
    - `/ego_state` (avp.EgoState, 매 프레임): `{ t, speed_kmh, steer, throttle }`.
    - `/result` (Log, 마지막 프레임 시각 한 번): level = 도착이면 2(INFO), 아니면 3(WARNING). message = `info.outcomeText`, name = `${info.sceneId} · ${info.driverLabel}`, file `""`, line 0.
  - 시각: `logTime = BigInt(Math.round(t * 1e9))`, 메시지 안 timestamp = `{ sec, nsec }`(같은 값).

- [ ] **Step 1: 실패하는 테스트 작성** (`scene.test.ts`; 에피소드는 `web/src/test-episodes.ts`의 기존 도우미 + 새 도우미)

```ts
test('프레임마다 /tf·/scene·/ego_state, 지도는 처음 한 번', () => {
  const msgs = episodeMessages(twoFrameEpisode({ x0: 0, x1: 10, dt: 0.1 }), smallMap(), INFO)
  const count = (topic: string) => msgs.filter((m) => m.topic === topic).length
  expect([count('/tf'), count('/scene'), count('/ego_state'), count('/map'), count('/result')]).toEqual([2, 2, 2, 1, 1])
  expect(msgs.find((m) => m.topic === '/map')!.logTime).toBe(0n)
  expect(msgs.map((m) => m.logTime)).toEqual([...msgs.map((m) => m.logTime)].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)))
})
test('진행 방향 π/2면 회전은 z축 45° 쿼터니언', () => {
  const tf = episodeMessages(headingEpisode(Math.PI / 2), smallMap(), INFO).find((m) => m.topic === '/tf')!
  expect((tf.data.rotation as { z: number }).z).toBeCloseTo(Math.SQRT1_2)
  expect((tf.data.rotation as { w: number }).w).toBeCloseTo(Math.SQRT1_2)
})
test('솎인 프레임의 주변 차는 보간 위치로', () => {  // Review Focus 1
  const scene = episodeMessages(thinnedEpisode(), smallMap(), INFO).filter((m) => m.topic === '/scene')[1]
  const others = (scene.data.entities as { id: string; cubes: { pose: { position: { x: number } } }[] }[]).find((e) => e.id === 'others')!
  expect(others.cubes).toHaveLength(1)
  expect(others.cubes[0].pose.position.x).toBeCloseTo(1)
})
test('보행자는 보행자 색, 차량은 회색', () => { /* pedestrianEpisode: cubes[0].color = #0b4f4a */ })
test('계획 경로가 없으면 /plan이 없다', () => {  // Review Focus 3
  expect(episodeMessages(thinnedEpisode(), smallMap(), INFO).some((m) => m.topic === '/plan')).toBe(false)
})
test('결과는 마지막 시각의 Log, 실패면 WARNING', () => {
  const r = episodeMessages(crashEpisode(), smallMap(), { ...INFO, outcomeText: '차량 충돌 · 앞차 추돌' }).find((m) => m.topic === '/result')!
  expect(r.data.level).toBe(3)
  expect(r.data.message).toBe('차량 충돌 · 앞차 추돌')
})
test('모든 메시지가 Foxglove 스키마를 통과한다', () => {
  const ajv = new Ajv({ strict: false })
  const validators = { 'foxglove.SceneUpdate': ajv.compile(SceneUpdate), 'foxglove.FrameTransform': ajv.compile(FrameTransform),
    'foxglove.Log': ajv.compile(Log), 'avp.EgoState': ajv.compile(EGO_STATE_SCHEMA) }
  for (const m of episodeMessages(planEpisode(), smallMap(), INFO)) expect(validators[m.schema](m.data), m.topic).toBe(true)
})
```

(`INFO = { sceneId: 't', driverLabel: 'v2', outcomeText: '도착' }`. `headingEpisode`, `crashEpisode`, `planEpisode`는 `test-episodes.ts`에 추가하는 작은 도우미: 진행 방향 고정 / outcome `crash_vehicle` / 프레임마다 계획 점 3개.)

- [ ] **Step 2:** `cd web && pnpm vitest run src/mcap` → Expected: FAIL (`Failed to resolve import "./scene"`)
- [ ] **Step 3: `scene.ts` 구현.** 시각 t를 받는 `poseAt`을 프레임 시각마다 불러 주변 물체를 얻는다(재생 화면과 같은 보간). 메시지 객체에는 Foxglove 스키마의 필수 필드를 빠짐없이 넣는다(엔티티의 빈 배열 필드 포함, 사전 시험의 모양).
- [ ] **Step 4:** `pnpm vitest run src/mcap` → Expected: PASS
- [ ] **Step 5: Commit** — `feat(web): 에피소드를 Foxglove 메시지(지도·내 차 변환·장면·계획·상태·결과)로`

### Task 2: MCAP 쓰기와 다시 읽기

**Files:**
- Create: `web/src/mcap/write.ts`, `web/src/mcap/write.test.ts`

**Interfaces:**
- Consumes: `McapMessage`, `EGO_STATE_SCHEMA`(Task 1)
- Produces: `writeMcap(messages: McapMessage[], library?: string): Promise<Uint8Array>`
  - 스키마 이름별로 한 번만 등록한다. Foxglove 세 개는 `@foxglove/schemas/jsonschema`의 `SceneUpdate`·`FrameTransform`·`Log`를, `avp.EgoState`는 `EGO_STATE_SCHEMA`를 `encoding: 'jsonschema'`로 등록한다.
  - 토픽별로 채널 하나(`messageEncoding: 'json'`)를 둔다.
  - 메시지는 `sequence` = 토픽 안 순번, `publishTime = logTime`으로 쓴다.
  - writer 설정은 `library` 기본값 `'av-eval-portfolio'`, 압축 없음(브라우저에 압축기를 싣지 않음 — 0009에 기록).

- [ ] **Step 1: 실패하는 테스트 작성** (`write.test.ts`; 다시 읽기는 `McapIndexedReader.Initialize({ readable: new TempBuffer(bytes) })`)

```ts
test('공식 리더로 다시 읽힌다: 토픽·스키마·개수·시각 순서', async () => {
  const msgs = episodeMessages(planEpisode(), smallMap(), INFO)
  const bytes = await writeMcap(msgs)
  expect([...bytes.slice(0, 8)]).toEqual([0x89, 0x4d, 0x43, 0x41, 0x50, 0x30, 0x0d, 0x0a])  // MCAP 표식
  const r = await McapIndexedReader.Initialize({ readable: new TempBuffer(bytes) })
  expect(new Set([...r.channelsById.values()].map((c) => c.topic))).toEqual(new Set(['/map', '/tf', '/scene', '/plan', '/ego_state', '/result']))
  expect([...r.schemasById.values()].map((s) => s.name).sort()).toEqual(['avp.EgoState', 'foxglove.FrameTransform', 'foxglove.Log', 'foxglove.SceneUpdate'])
  const times: bigint[] = []
  for await (const m of r.readMessages()) times.push(m.logTime)
  expect(times).toHaveLength(msgs.length)
  expect(times).toEqual([...times].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)))
})
test('한국어 결과 문구가 그대로 다시 읽힌다', async () => {  // Review Focus 4
  const bytes = await writeMcap(episodeMessages(crashEpisode(), smallMap(), { ...INFO, outcomeText: '차량 충돌 · 뒤차 추돌(기록 재생 차량은 반응하지 않음)' }))
  const r = await McapIndexedReader.Initialize({ readable: new TempBuffer(bytes) })
  const result = [...r.channelsById.values()].find((c) => c.topic === '/result')!
  for await (const m of r.readMessages({ topics: ['/result'] }))
    expect(JSON.parse(new TextDecoder().decode(m.data)).message).toBe('차량 충돌 · 뒤차 추돌(기록 재생 차량은 반응하지 않음)')
  expect(result.messageEncoding).toBe('json')
})
test('긴 에피소드도 빠르고 크지 않다', async () => {  // Review Focus 2: 1000프레임 × 주변 차 30대
  const t0 = performance.now()
  const bytes = await writeMcap(episodeMessages(longEpisode(1000, 30), smallMap(), INFO))
  expect(performance.now() - t0).toBeLessThan(3000)
  expect(bytes.byteLength).toBeLessThan(15 * 1024 * 1024)
})
```

(`longEpisode(n, others)`는 `test-episodes.ts`에 추가.)

- [ ] **Step 2:** `pnpm vitest run src/mcap/write.test.ts` → Expected: FAIL (`Failed to resolve import "./write"`)
- [ ] **Step 3: `write.ts` 구현.**
- [ ] **Step 4:** `pnpm vitest run` → Expected: 전체 통과
- [ ] **Step 5: Commit** — `feat(web): 공식 MCAP 라이브러리로 쓰기, 다시 읽어 검증`

### Task 3: 장면 화면의 "MCAP 받기"

**Files:**
- Create: `web/src/mcap/download.ts`, `web/src/mcap/McapButton.tsx`
- Modify: `web/src/pages/SceneView.tsx`, `web/src/i18n/ko.ts`, `web/e2e/site.spec.ts`
- Test: `web/src/mcap/McapButton.test.tsx`(실패 처리), `web/e2e/site.spec.ts`

**Interfaces:**
- Consumes: `episodeMessages`, `writeMcap`
- Produces:
  - `mcapFileName(sceneId: string, driver: string): string` → `${sceneId}-${driver}.mcap`
  - `downloadEpisodeMcap(ep, map, info: { sceneId; driver; driverLabel; outcomeText }): Promise<void>` — Blob(`application/octet-stream`)을 임시 링크로 내려받고 URL을 해제한다.
  - `McapButton({ onBuild }: { onBuild: () => Promise<void> })` — 버튼·상태·오류 문구만 맡는 작은 컴포넌트. SceneView는 `onBuild`로 `import('../mcap/download')`를 불러 `downloadEpisodeMcap`을 실행하는 함수를 넘긴다.
  - 버튼 동작(SceneView 도구 막대 끝):
    - 평소 문구 `t('scene.mcap')` = `MCAP 받기`, 만드는 중에는 `MCAP 만드는 중…`이고 누를 수 없다.
    - `title` = `Foxglove 같은 공개 도구에서 열 수 있는 파일(이 운전자의 기록)`.
    - 실패하면 `t('scene.mcapError')` = `MCAP 파일을 만들지 못했습니다. 다시 눌러 주세요.`(role="alert")를 보이고 버튼을 다시 누를 수 있게 한다.
    - `outcomeText`는 화면의 결과 줄과 같은 문구(결과 라벨 + 실패 유형)로 한다.
  - 다운로드 모듈은 `import('../mcap/download')`로 버튼을 누를 때만 불러온다.

- [ ] **Step 1: 실패하는 테스트 작성**

```ts
// e2e/site.spec.ts
test('장면에서 MCAP 받기: 이름과 MCAP 표식', async ({ page }) => {
  await page.goto(`/scenes/${await heroId(page)}?driver=v1`)
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'MCAP 받기' }).click()])
  expect(download.suggestedFilename()).toMatch(/-v1\.mcap$/)
  const head = (await readFile((await download.path())!)).subarray(0, 8)
  expect([...head]).toEqual([0x89, 0x4d, 0x43, 0x41, 0x50, 0x30, 0x0d, 0x0a])
})
// src/mcap/McapButton.test.tsx — Review Focus 5
test('만들기 실패를 알린다', async () => {
  render(<McapButton onBuild={() => Promise.reject(new Error('메모리 부족'))} />)
  fireEvent.click(screen.getByRole('button', { name: 'MCAP 받기' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('MCAP 파일을 만들지 못했습니다')
  expect(screen.getByRole('button', { name: 'MCAP 받기' })).toBeEnabled()
})
test('만드는 중에는 누를 수 없다', async () => {
  let done!: () => void
  render(<McapButton onBuild={() => new Promise<void>((r) => (done = r))} />)
  fireEvent.click(screen.getByRole('button', { name: 'MCAP 받기' }))
  expect(await screen.findByRole('button', { name: 'MCAP 만드는 중…' })).toBeDisabled()
  act(() => done())
  expect(await screen.findByRole('button', { name: 'MCAP 받기' })).toBeEnabled()
})
```

- [ ] **Step 2:** `pnpm vitest run src/mcap/McapButton.test.tsx` 와 `pnpm build && pnpm exec playwright test -g MCAP` → Expected: 둘 다 FAIL(버튼 없음)
- [ ] **Step 3: 구현.**
- [ ] **Step 4:** `pnpm vitest run && pnpm build && pnpm exec playwright test` → Expected: 전체 통과. 빌드 출력에서 MCAP 코드가 별도 조각이고 첫 화면 조각(`index-*.js`)의 gzip 크기가 이전보다 5KB 넘게 늘지 않았음을 확인(이전 크기는 작업 전 빌드에서 기록).
- [ ] **Step 5: Commit** — `feat(web): 장면 화면에 MCAP 받기(Foxglove에서 열 수 있는 파일)`

### Task 4: 확인 기록·설명 글·배포

**Files:**
- Create: `web/src/content/ko/mcap-foxglove.md`, `docs/decisions/0009-mcap-foxglove.md`, `docs/gates/stage3a-mcap.md`
- Modify: `web/src/pages/About.tsx`(섹션 `MCAP·Foxglove로 보기`), `web/src/i18n/ko.ts`(결정 기록 목록에 0009), `README.md`

- [ ] **Step 1: 다른 언어의 공식 리더로 교차 확인.**
  - 대상: 배포 전 로컬 빌드에서 받은 MCAP 두 개
    - 합성 장면 시험용 `test-mid-10048`의 v2(긴 장면)
    - 충돌 장면 하나
  - 실행: `uv run --with mcap python -c "from mcap.reader import make_reader; ..."`로 채널·스키마·메시지 수·처음/끝 시각을 출력한다.
  - Expected: 브라우저 쪽 테스트와 같은 토픽 6개(계획이 있는 운전자), 메시지 수 = 프레임 수 × 3 + 계획 있는 프레임 수 + 2(지도·결과).
  - 기록: 결과를 `docs/gates/stage3a-mcap.md`에 붙인다.
- [ ] **Step 2: Foxglove 수동 확인 기록.** `stage3a-mcap.md`에 다음을 적는다.
  - 열어 보는 방법: Foxglove 앱 → Open local file
  - 3D 패널 설정: 고정 프레임 `map`, 따라가기 `ego`
  - Plot 패널: `/ego_state.speed_kmh`
  - Foxglove는 로그인이 필요해 Claude가 직접 열어 볼 수 없다. 그래서 이 항목은 "사용자 확인 대기"로 남긴다. 숨기지 않고 설명 글에도 적는다.
- [ ] **Step 3: 글 쓰기.** `mcap-foxglove.md`에 다음을 쓴다.
  - 무엇을 내보내나(토픽 6개와 스키마)
  - 왜 브라우저에서 만드나
  - 자체 뷰어와 비교
    - 자체 뷰어: 링크 하나로 바로 보고, 버전 비교·실패 표시·성적표 연결
    - Foxglove: 패널 배치가 자유롭고, 업계 표준 도구로 다른 로그와 같이 볼 수 있음
  - 한계
    - 압축 없음
    - 주변 차는 공개용 사본(2.5Hz)을 보간한 것
    - 실제 장면은 숫자만 공개라 MCAP 없음
- [ ] **Step 4: 0009 결정 기록.** 다음을 적는다.
  - 무엇을: 브라우저에서 만들고, JSON 인코딩과 Foxglove 스키마를 쓴다.
  - 대안과 버린 이유
    - 시뮬레이터에서 미리 만들어 올리기: 1800장면 × 수 MB를 정적 호스팅에 올려야 한다.
    - protobuf 인코딩: 브라우저에 protobuf 런타임을 싣거나 미리 컴파일해야 한다.
    - zstd 압축: 압축기를 실어야 한다.
  - 비용: 파일이 커지고(장면당 수 MB), 실제 장면은 대상이 아니다.
- [ ] **Step 5: 검사와 배포.**
  - 검사: `cd sim && uv run python -m avp release-check --repo ..`, `cd web && pnpm vitest run && pnpm build && pnpm exec playwright test` → Expected: 전체 통과.
  - 배포: 지금까지와 같은 방식.
  - 배포 뒤: 운영 주소에서 브라우저 테스트(`PLAYWRIGHT_BASE_URL`)를 돌리고, MCAP 받기 테스트가 통과하는지 확인한다.
- [ ] **Step 6: Commit·push** — `docs: MCAP·Foxglove 설명 글, 결정 기록 0009, 확인 기록`, `git push -u origin stage3a-mcap`
