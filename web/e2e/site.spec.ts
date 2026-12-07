import { readFile } from 'node:fs/promises'
import { expect, test, type Page } from '@playwright/test'

// 장면 id는 하드코딩하지 않고 index.json에서 읽는다 (배포본에서도 같은 테스트를 쓰기 위해)
async function heroId(page: Page): Promise<string> {
  const idx = await (await page.request.get('/data/index.json')).json()
  return idx.hero_scene_id
}

test('첫 화면: 소개, 재생 캔버스, 핵심 숫자 3개', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('시뮬레이터에서 자율주행 개발 흐름을')
  await expect(page.getByTestId('hero-player').locator('canvas')).toBeVisible({ timeout: 15_000 })
  await expect(page.getByTestId('key-number')).toHaveCount(3)
})

test('첫 화면에 MetaDrive 영상이 있다', async ({ page }) => {
  const idx = await (await page.request.get('/data/index.json')).json()
  test.skip(idx.clips.length === 0, '영상이 없는 데이터')
  await page.goto('/')
  const video = page.getByTestId('clip').first().locator('video')
  await expect(video).toBeVisible()
  // 표지(영상 끝 1초 전 프레임): 재생 전에도 검은 상자가 아니게
  if (idx.clips[0].poster) {
    await expect(video).toHaveAttribute('poster', /\.jpg$/)
    expect((await page.request.get(`/data/${idx.clips[0].poster}`)).ok()).toBe(true)
  }
})

test('장면을 열고 재생하면 시간이 흐른다', async ({ page }) => {
  await page.goto(`/scenes/${await heroId(page)}?driver=v1`)
  await page.getByRole('button', { name: '재생', exact: true }).click()
  await expect.poll(async () => Number(await page.getByTestId('time').getAttribute('data-t'))).toBeGreaterThan(0.2)
})

test('성적표에 참고선과 v1이 있다 — 짧은 이름과 범례', async ({ page }) => {
  await page.goto('/scorecard')
  await expect(page.getByRole('rowheader', { name: '참고선 IDM' }).first()).toBeVisible()
  await expect(page.getByText('v1 차선 유지').first()).toBeVisible()
  await expect(page.getByTestId('driver-legend')).toContainText('내 버전 아님')
})

test('데스크톱: 성적표·실행 기록·실패 분석 표가 오른쪽에서 잘리지 않는다', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  for (const path of ['/scorecard', '/runs', '/failures']) {
    await page.goto(path)
    await page.waitForLoadState('networkidle')
    const cut = await page.evaluate(() =>
      [...document.querySelectorAll('.table-wrap')].filter((w) => w.scrollWidth > w.clientWidth + 1).length)
    expect(cut, path).toBe(0)
  }
})

test('시험용 장면에는 시험용 표시', async ({ page }) => {
  await page.goto('/scenes?split=test')
  await expect(page.getByText('시험용 — 튜닝·학습에 사용 안 함').first()).toBeVisible()
})

test('장면 목록 필터는 장면을 열었다가 뒤로 와도 유지된다', async ({ page }) => {
  await page.goto('/scenes')
  await page.getByLabel('분할').selectOption('test')
  await expect(page).toHaveURL(/split=test/)
  await page.locator('.scene-list a').first().click()
  await expect(page).toHaveURL(/\/scenes\/[^?]*test-/)
  await page.goBack()
  await expect(page.getByLabel('분할')).toHaveValue('test')
})

test('없는 장면은 한국어 오류와 다시 시도', async ({ page }) => {
  await page.goto('/scenes/no-such-scene?driver=v1')
  await expect(page.getByText('장면 데이터를 불러오지 못했습니다')).toBeVisible()
  await expect(page.getByRole('button', { name: '다시 시도' })).toBeVisible()
})

test.describe('휴대폰 세로 화면', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true })
  test('가로 스크롤 없음 (390px·320px)', async ({ page }) => {
    for (const width of [390, 320]) {
      await page.setViewportSize({ width, height: 844 })
      for (const path of ['/', '/scorecard', '/scenes', '/failures', '/about', '/runs', `/scenes/${await heroId(page)}?driver=v1`]) {
        await page.goto(path)
        await page.waitForLoadState('networkidle')
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `${width} ${path}`).toBe(true)
      }
    }
  })
  test('긴 실패 유형이 있어도 320px 장면 목록에 가로 스크롤 없음', async ({ page }) => {
    // 최종 검토: 실제 데이터의 가장 긴 유형(아래 문구)이 결과 필터 선택 상자를 늘려 문서가 330px가 됐다 — 픽스처 유형은 짧아 못 잡음
    await page.route('**/data/index.json', async (route) => {
      const idx = await (await route.fetch()).json()
      const s = idx.scenes.find((x: { results: Record<string, unknown> }) => x.results.v2)
      s.results.v2 = { ...s.results.v2, outcome: 'timeout', failure: { kind: '기록이 끝날 때까지 도착 못 함(진행 느림)', block: '?' } }
      await route.fulfill({ json: idx })
    })
    await page.setViewportSize({ width: 320, height: 800 })
    await page.goto('/scenes')
    await expect(page.locator('option', { hasText: '실패 유형: 기록이 끝날 때까지 도착 못 함(진행 느림)' })).toHaveCount(1)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320)
  })
  test('실행 기록 표를 옆으로 밀면 첫 열 머리와 본문이 함께 고정된다', async ({ page }) => {
    // 최종 검토: '#' 머리만 고정되고 그 열의 본문(td)은 밀려 어긋났다
    await page.goto('/runs')
    const wrap = page.locator('.table-wrap').first()
    await wrap.evaluate((w) => { w.scrollLeft = 150 })
    const head = await wrap.locator('thead th').first().boundingBox()
    const body = await wrap.locator('tbody tr').first().locator('th, td').first().boundingBox()
    expect(Math.abs((head?.x ?? 0) - (body?.x ?? 999))).toBeLessThanOrEqual(1)
  })
  test('성적표 첫 지표(충돌률) 열이 옆으로 밀지 않아도 보인다', async ({ page }) => {
    await page.goto('/scorecard')
    const th = page.locator('.table-wrap').first().getByRole('columnheader', { name: '충돌률' })
    const box = await th.boundingBox()
    expect(box && box.x + box.width).toBeLessThanOrEqual(390)
  })
  test('실패 분석의 도구 호출 기록을 펼쳐도 가로 스크롤 없음', async ({ page }) => {
    const res = await page.request.get('/data/analysis.json')
    test.skip(!res.ok(), '검증된 AI 분석이 없는 데이터')
    await page.goto('/failures')
    await page.evaluate(() => document.querySelectorAll('.agent-analyses details').forEach((d) => d.setAttribute('open', '')))
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  })
  test('장면 도구줄: 줄바꿈된 줄의 첫 항목이 들여써지지 않는다', async ({ page }) => {
    await page.goto(`/scenes/${await heroId(page)}?driver=v1`)
    await expect(page.locator('.mcap-button')).toBeVisible()
    const offsets = await page.locator('.toolbar').evaluate((bar) => {
      const left = bar.getBoundingClientRect().left
      const rows = new Map<number, number>()
      for (const el of bar.children) {
        const r = el.getBoundingClientRect()
        if (r.width === 0 || getComputedStyle(el).position === 'absolute') continue
        // 같은 줄의 항목은 세로 가운데 정렬이라 위쪽 좌표가 키만큼 다르다 → 가운데 높이로 줄을 가른다
        const row = Math.round(r.top + r.height / 2)
        rows.set(row, Math.min(rows.get(row) ?? Infinity, r.left - left))
      }
      return [...rows.values()]
    })
    expect(offsets.every((x) => x <= 1), JSON.stringify(offsets)).toBe(true)
  })
  test('재생 버튼을 누를 수 있다', async ({ page }) => {
    await page.goto(`/scenes/${await heroId(page)}?driver=v1`)
    await page.getByRole('button', { name: '재생', exact: true }).tap()
    await expect(page.getByRole('button', { name: '정지', exact: true })).toBeVisible()
  })
})

test('실패 분석 페이지: 개발용 안내와 유형·위치 표', async ({ page }) => {
  await page.goto('/failures')
  await expect(page.getByText('실패 분석은 개발용 세트에서만 합니다')).toBeVisible()
  await expect(page.getByRole('table').first()).toBeVisible()
  await expect(page.getByRole('heading', { name: '실제 도로 장면 (개발용)' })).toBeVisible()
})

test('버전 비교: 범례에 두 운전자', async ({ page }) => {
  await page.goto(`/scenes/${await heroId(page)}?driver=v2&compare=v1`)
  await expect(page.getByTestId('chart-legend').first()).toContainText('v1')
  await expect(page.getByTestId('chart-legend').first()).toContainText('v2')
})

test('비교 대상 결과가 없으면 안내', async ({ page }) => {
  const idx = await (await page.request.get('/data/index.json')).json()
  const scene = idx.scenes.find((s: { results: Record<string, unknown> }) => !('v2' in s.results))
  test.skip(!scene, 'v2가 빠진 장면이 없는 데이터')
  await page.goto(`/scenes/${scene.scene_id}?driver=v1&compare=v2`)
  await expect(page.getByText('이 운전자의 결과가 없습니다')).toBeVisible()
})

test('지도 결함 장면에는 안내가 붙는다', async ({ page }) => {
  // 픽스처·실제 데이터 모두: index.json에서 막힌 개발용 장면을 찾는다
  const idx = await (await page.request.get('/data/index.json')).json()
  const scene = idx.scenes.find((s: { split: string; map_blocked?: boolean }) => s.split === 'dev' && s.map_blocked)
  test.skip(!scene, '지도 결함 검사 결과가 없는 데이터')
  await page.goto(`/scenes/${scene.scene_id}`)
  await expect(page.getByRole('note').filter({ hasText: '지도 결함' })).toBeVisible()
  await page.goto('/failures')
  await expect(page.getByText(/개발용 지도 \d+개\(\d+장면\)/)).toBeVisible()
})

test('성적표에 실제 도로 장면 표와 실제 운전자', async ({ page }) => {
  await page.goto('/scorecard')
  await expect(page.getByRole('heading', { name: /실제 도로 장면/ }).first()).toBeVisible()
  await expect(page.getByRole('rowheader', { name: '실제 운전자' }).first()).toBeVisible()
  await expect(page.getByTestId('driver-legend')).toContainText('nuScenes 기록 재생(참고용)')
})

test('실제 장면 재생: 위치·출처 표기와 물체 범례', async ({ page }) => {
  // 픽스처에는 합성 실제 장면이 있고, 운영 묶음은 숫자만 공개(재생 없음)라 건너뛴다
  const idx = await (await page.request.get('/data/index.json')).json()
  const scene = idx.scenes.find((s: { density: string }) => s.density === 'real')
  test.skip(!scene, '공개 묶음에 실제 장면 재생이 없음(nuScenes 숫자만 공개)')
  await page.goto(`/scenes/${scene.scene_id}`)
  await expect(page.getByText(/실제 도로 장면 · .+ · nuScenes /)).toBeVisible()
  await expect(page.getByText(/CC BY-NC-SA 4.0/)).toBeVisible()
  await expect(page.getByLabel('주변 물체 범례')).toBeVisible()
})

test('글 안 링크는 강조색(브라우저 기본 파란색이 아님)', async ({ page }) => {
  await page.goto('/about')
  const link = page.getByRole('link', { name: /github\.com\/tnstjddlrl/ })
  await expect(link).toHaveCSS('color', 'rgb(31, 95, 191)')
  await page.goto('/')
  await expect(page.getByRole('navigation').getByRole('link', { name: '성적표' })).toHaveCSS('color', 'rgb(94, 102, 107)')
})

/** 방문한 링크로 쳤을 때의 글자색 — 브라우저는 개인정보 보호로 :visited 색을 페이지 스크립트에 숨기므로 DevTools 프로토콜로 본다 */
async function visitedColor(page: Page, selector: string): Promise<string> {
  const s = await page.context().newCDPSession(page)
  await s.send('DOM.enable')
  await s.send('CSS.enable')
  const { root } = await s.send('DOM.getDocument')
  const { nodeId } = await s.send('DOM.querySelector', { nodeId: root.nodeId, selector })
  await s.send('CSS.forcePseudoState', { nodeId, forcedPseudoClasses: ['visited'] })
  const { computedStyle } = await s.send('CSS.getComputedStyleForNode', { nodeId })
  await s.detach()
  return computedStyle.find((c) => c.name === 'color')?.value ?? ''
}

test('방문한 링크도 제 색: 실패 분석 대표 장면 링크는 글자색, 글 안 링크는 강조색', async ({ page }) => {
  await page.goto('/failures')
  await expect(page.locator('.ex-link').first()).toBeVisible()
  expect(await visitedColor(page, '.ex-link')).toBe('rgb(34, 39, 43)')
  await page.goto('/about')
  await expect(page.locator('#repo a')).toBeVisible()
  expect(await visitedColor(page, '#repo a')).toBe('rgb(31, 95, 191)')
})

test('설명 화면 섹션 주소로 바로 열어도 그 섹션으로 간다', async ({ page }) => {
  await page.goto('/about#web-tool')
  await expect(page.getByRole('heading', { level: 2, name: '웹 평가 도구는 어떻게 만들었나' })).toBeInViewport()
})

test('표 첫 열(고정 열) 오른쪽에 경계선 — 옆으로 밀 때 고정 열과 나머지가 구분된다', async ({ page }) => {
  await page.goto('/scorecard')
  await expect(page.locator('tbody th[scope="row"]').first()).toHaveCSS('box-shadow', /inset/)
  await expect(page.locator('thead th:first-child').first()).toHaveCSS('box-shadow', /inset/)
})

test('첫 화면 데이터를 못 받으면 안내 문구와 다시 시도 버튼이 붙어서 가운데에 나온다', async ({ page }) => {
  await page.route('**/data/index.json', (r) => r.abort())
  await page.goto('/')
  const alert = page.getByTestId('hero-player').getByRole('alert')
  await expect(alert.getByRole('button', { name: '다시 시도' })).toBeVisible()
  const msg = (await alert.locator('p').boundingBox())!
  const btn = (await alert.getByRole('button').boundingBox())!
  expect(btn.y - (msg.y + msg.height)).toBeLessThan(32)
})

test('설명 목차에서 웹 도구 글로 이동', async ({ page }) => {
  await page.goto('/about')
  await page.getByRole('navigation', { name: '목차' }).getByRole('link', { name: '웹 평가 도구는 어떻게 만들었나' }).click()
  await expect(page).toHaveURL(/#web-tool$/)
  await expect(page.getByRole('heading', { level: 2, name: '웹 평가 도구는 어떻게 만들었나' })).toBeInViewport()
})

test('소개에 nuScenes 출처와 비승인 문구', async ({ page }) => {
  await page.goto('/about')
  await expect(page.getByText(/Motional은 이 사이트를 후원하거나 승인하지 않았습니다/)).toBeVisible()
})

test('실제 장면 숫자 옆에 라이선스 링크가 있는 출처 표기', async ({ page }) => {
  // 최종 검토 Important 2: CC BY-NC-SA는 라이선스 주소를 요구한다
  const license = 'a[href="https://creativecommons.org/licenses/by-nc-sa/4.0/"]'
  await page.goto('/scorecard')
  await expect(page.locator(`section:has(h3:has-text("실제 도로 장면")) ${license}`).first()).toBeVisible()
  await expect(page.locator('section:has(h3:has-text("실제 도로 장면")) th', { hasText: '기록 종료' }).first()).toBeVisible()
  await page.goto('/failures')
  await expect(page.locator(`section:has(h2:has-text("실제 도로 장면")) ${license}`)).toBeVisible()
  await page.goto('/')
  await expect(page.getByTestId('key-number').filter({ hasText: '실제 도로 장면' }).getByRole('link', { name: /출처/ })).toBeVisible()
  await page.goto('/about')
  await expect(page.locator(license).first()).toBeVisible()
  await expect(page.locator('a[href="https://www.nuscenes.org/terms-of-use"]').first()).toBeVisible()
})

test('합성 장면 화면에는 그 장면 결과가 있는 운전자만', async ({ page }) => {
  await page.goto(`/scenes/${await heroId(page)}?driver=v1`)
  await expect(page.getByRole('button', { name: /v1 차선 유지/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /실제 운전자/ })).toHaveCount(0)
  await expect(page.locator('.compare-select option', { hasText: '실제 운전자' })).toHaveCount(0)
})

test('장면에서 MCAP 받기: 이름과 MCAP 표식', async ({ page }) => {
  await page.goto(`/scenes/${await heroId(page)}?driver=v1`)
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'MCAP 받기' }).click()])
  expect(download.suggestedFilename()).toMatch(/-v1\.mcap$/)
  const head = (await readFile((await download.path())!)).subarray(0, 8)
  expect([...head]).toEqual([0x89, 0x4d, 0x43, 0x41, 0x50, 0x30, 0x0d, 0x0a])
})

test('성적표 숫자에서 출처 펼치기', async ({ page }) => {
  await page.goto('/scorecard')
  const btn = page.getByRole('button', { name: /이 숫자의 출처 보기/ }).first()
  await btn.click()
  await expect(btn).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByText(/실행 #\d+ · \d+개 장면/).first()).toBeVisible()
})

test('실행 기록 화면', async ({ page }) => {
  await page.goto('/runs')
  await expect(page.getByRole('heading', { name: '실행 기록' })).toBeVisible()
  await expect(page.getByText('결과 파일 정보로 재구성(원장 도입 전)').first()).toBeVisible()
})

test('계보 파일이 없어도 성적표와 실행 기록이 깨지지 않는다', async ({ page }) => { // Review Focus 4
  await page.route('**/data/lineage.json', (r) => r.fulfill({ status: 404, body: 'not found' }))
  await page.goto('/scorecard')
  await page.getByRole('button', { name: /이 숫자의 출처 보기/ }).first().click()
  await expect(page.getByText('계보 정보 없음(원장 없이 만든 공개 묶음)').first()).toBeVisible()
  await page.goto('/runs')
  await expect(page.getByText('계보 정보 없음(원장 없이 만든 공개 묶음)')).toBeVisible()
})

test('실패 분석 화면: 본인 검증된 AI 분석, 근거 링크, 도구 호출 기록', async ({ page }) => {
  const res = await page.request.get('/data/analysis.json')
  test.skip(!res.ok(), '검증된 AI 분석이 없는 데이터')
  const an = await res.json()
  const idx = await (await page.request.get('/data/index.json')).json()
  const sids = new Set(idx.scenes.map((s: { scene_id: string }) => s.scene_id))
  const g = an.groups[0]
  await page.goto('/failures')
  await expect(page.getByRole('heading', { name: 'AI 실패 분석 (본인 검증)' })).toBeVisible()
  await expect(page.getByText(`AI 초안 → 본인 검증 ${g.verified_at}`).first()).toBeVisible()
  await expect(page.getByText(g.claims[0].text).first()).toBeVisible()
  await page.getByText(/도구 호출 기록 \d+회/).first().click()
  await expect(page.getByText(g.trace[0].purpose).first()).toBeVisible()
  const linked = an.groups.flatMap((x: { claims: { evidence: { ok: boolean; scene_id: string | null }[] }[] }) =>
    x.claims.flatMap((c) => c.evidence)).find((e: { ok: boolean; scene_id: string | null }) => e.ok && e.scene_id && sids.has(e.scene_id))
  if (linked) {
    await page.getByRole('link', { name: new RegExp(`^${linked.scene_id} ·`) }).first().click()
    await expect(page).toHaveURL(new RegExp(`/scenes/${linked.scene_id}\\?driver=`))
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  }
})

test('분석 파일이 없어도 실패 분석 화면이 깨지지 않는다', async ({ page }) => {
  await page.route('**/data/analysis.json', (r) => r.fulfill({ status: 404, body: 'not found' }))
  await page.goto('/failures')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'AI 실패 분석 (본인 검증)' })).toHaveCount(0)
})

test('분석 파일이 깨져도 실패 분석 화면의 나머지는 보인다', async ({ page }) => {
  await page.route('**/data/analysis.json', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{깨짐' }))
  await page.goto('/failures')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page.getByText('AI 분석 파일을 불러오지 못했습니다')).toBeVisible()
})

test('장면 주소의 ?t=로 그 시각에서 재생을 시작한다', async ({ page }) => {
  await page.goto(`/scenes/${await heroId(page)}?driver=v1&t=1.5`)
  await expect(page.getByTestId('time')).toHaveAttribute('data-t', '1.500')
})

// 작업 10: E2E 카메라 영상 — 장면 id는 index.json의 camera에서 읽는다(배포본에서도 같은 테스트)
async function e2eCameraScene(page: Page): Promise<string | undefined> {
  const idx = await (await page.request.get('/data/index.json')).json()
  return Object.keys(idx.camera?.e2e ?? {})[0]
}

test('E2E 장면: 모델이 본 카메라 영상이 시간 막대를 따라가고, 비교 기본값은 선생님 v2', async ({ page }) => {
  const sid = await e2eCameraScene(page)
  test.skip(!sid, '카메라 영상이 없는 데이터')
  await page.goto(`/scenes/${sid}?driver=e2e`)
  const video = page.getByTestId('camera-video').locator('video')
  await expect(video).toBeVisible()
  await expect(page.getByText('모델이 본 화면 그대로(160×96)')).toBeVisible()
  await expect(page.getByTestId('chart-legend').first()).toContainText('v2')
  await expect.poll(() => video.evaluate((v: HTMLVideoElement) => v.readyState)).toBeGreaterThanOrEqual(1)
  await page.getByRole('slider', { name: '재생 위치' }).fill('2.5')
  await expect.poll(() => video.evaluate((v: HTMLVideoElement) => Math.abs(v.currentTime - 2.5))).toBeLessThanOrEqual(0.2)
  await page.getByRole('slider', { name: '재생 위치' }).fill('0.7')
  await expect.poll(() => video.evaluate((v: HTMLVideoElement) => Math.abs(v.currentTime - 0.7))).toBeLessThanOrEqual(0.2)
})

test('카메라 영상을 못 받아도 안내가 나오고 재생은 된다', async ({ page }) => { // Review Focus 5
  const sid = await e2eCameraScene(page)
  test.skip(!sid, '카메라 영상이 없는 데이터')
  await page.route('**/camera/**', (r) => r.abort())
  await page.goto(`/scenes/${sid}?driver=e2e`)
  await expect(page.getByText('카메라 영상을 불러오지 못했습니다')).toBeVisible()
  await page.getByRole('button', { name: '재생', exact: true }).click()
  await expect.poll(async () => Number(await page.getByTestId('time').getAttribute('data-t'))).toBeGreaterThan(0.2)
})

test('성적표에 E2E 행과 계산 시간, 계산 시간 설명', async ({ page }) => {
  const sc = await (await page.request.get('/data/scorecard.json')).json()
  test.skip(!sc.groups.some((g: { driver: string }) => g.driver === 'e2e'), 'E2E 결과가 없는 데이터')
  await page.goto('/scorecard')
  const row = page.getByRole('row').filter({ has: page.getByRole('rowheader', { name: 'E2E 카메라 (학생)' }) }).first()
  await expect(row).toBeVisible()
  await expect(row.locator('td').last()).toHaveText(/^\d+\.\d{2} /)
  await expect(page.getByTestId('e2e-latency-note')).toContainText('렌더링')
  const index = await (await page.request.get('/data/index.json')).json()
  const p50 = index.drivers.find((d: { name: string }) => d.name === 'e2e')?.onnx_p50_ms
  if (p50 != null) await expect(page.getByTestId('e2e-latency-note')).toContainText(`ONNX 추론만(CPU 스레드 1개)은 p50 ${p50.toFixed(2)}ms`)
})

test('첫 화면: 모듈형 vs E2E 한 줄', async ({ page }) => {
  const sc = await (await page.request.get('/data/scorecard.json')).json()
  test.skip(!sc.groups.some((g: { driver: string }) => g.driver === 'e2e'), 'E2E 결과가 없는 데이터')
  await page.goto('/')
  const line = page.getByTestId('modular-vs-e2e')
  await expect(line).toContainText('E2E')
  await expect(line).toContainText('teacher-student')
  await expect(line).toContainText(/\d+\.\d% vs \d+\.\d%/)
})
