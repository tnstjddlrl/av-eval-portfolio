import { gunzipSync } from 'node:zlib'
import { expect, test } from '@playwright/test'
import { mockLiveServer, SERVER } from './live-mock'

const events = (page: import('@playwright/test').Page) => page.getByRole('list', { name: '이벤트' })

test('메뉴에서 관제 보기 — 녹화본 재생, 명령 버튼은 꺼짐', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('navigation', { name: '주 메뉴' }).getByRole('link', { name: '관제 보기' }).click()
  await expect(page).toHaveURL(/\/live$/)
  await expect(page.getByRole('heading', { level: 1 })).toContainText('녹화본')
  await expect(page.locator('.live-badge')).toHaveText('녹화본')
  // 실행 수는 녹화본의 ready에서 읽는다(픽스처 2개, 배포본 4개 — 같은 시험을 배포본에도 돌린다)
  const raw = await (await page.request.get('/data/live/recording.json.gz')).body()
  const rec = JSON.parse((raw[0] === 0x1f ? gunzipSync(raw) : raw).toString()) as { entries: { msg: { type: string; runs?: unknown[] } }[] }
  const runs = rec.entries.find((e) => e.msg.type === 'ready')!.msg.runs!.length
  expect(runs).toBeGreaterThanOrEqual(2)
  await expect(page.getByRole('article')).toHaveCount(runs)
  await expect(events(page)).toContainText('10~60km/h', { timeout: 15_000 })
  await expect(events(page)).toContainText('거절')
  await expect(page.getByRole('article').first().getByRole('button', { name: '정지' })).toBeDisabled()
  await expect(page.getByText('녹화본에서는 명령을 보낼 수 없습니다')).toBeVisible()
})

test('실시간(모의 서버): 정지 명령 → 수락 → 정지 중', async ({ page }) => {
  await mockLiveServer(page)
  await page.goto(`/live?server=${SERVER}`)
  await expect(page.locator('.live-conn')).toContainText('● 정상')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('실시간')
  const card = page.getByRole('article', { name: /#1/ })
  await card.getByRole('button', { name: '정지' }).click()
  await expect(events(page)).toContainText('수락 (프레임')
  await expect(card.locator('.run-state')).toHaveText('정지 중')
  await expect(page.locator('.live-conn')).toContainText('지연', { timeout: 5000 })
})

test('실시간: 범위 밖 목표 속도는 서버가 거절하고 사유가 보인다', async ({ page }) => {
  await mockLiveServer(page)
  await page.goto(`/live?server=${SERVER}`)
  await expect(page.locator('.live-conn')).toContainText('● 정상')
  const card = page.getByRole('article', { name: /#2/ })
  await card.getByLabel('목표 속도(km/h)').fill('90')
  await card.getByRole('button', { name: '목표 속도 보내기' }).click()
  await expect(events(page)).toContainText('#2 목표 속도 90km/h 거절: 목표 속도는 10~60km/h 사이여야 합니다')
})

test('연결이 끊기면 다시 연결해 마지막 프레임부터 이어받는다', async ({ page }) => {
  const st = await mockLiveServer(page, { dropAfterFrames: 30 })
  await page.goto(`/live?server=${SERVER}`)
  await expect(page.locator('.live-conn')).toContainText('● 정상')
  await page.getByRole('article', { name: /#1/ }).getByRole('button', { name: '정지' }).click()
  await expect(events(page)).toContainText('수락 (프레임')
  await expect.poll(() => st.connections, { timeout: 10_000 }).toBe(2)
  await expect(events(page)).toContainText('이어받음')
  const resume = st.firstMessages[1] as { type: string; last_k: number[]; commands: { name: string; k: number }[]; session: { id: string } }
  expect(resume.type).toBe('resume')
  expect(resume.session.id).toBe('mock1')
  expect(resume.last_k[0]).toBe(29)
  expect(resume.commands).toHaveLength(1)
  expect(resume.commands[0].name).toBe('stop')
  // 첫 프레임 전에 눌렀으면 k=0도 맞다 — 받은 범위(0..last_k) 안이어야 한다
  expect(resume.commands[0].k).toBeGreaterThanOrEqual(0)
  expect(resume.commands[0].k).toBeLessThanOrEqual(resume.last_k[0])
  await expect(page.locator('.live-conn')).toContainText('● 정상')
})

test('실시간 화면에서 메뉴의 관제 보기를 누르면 녹화본으로 바뀐다(멈추지 않음)', async ({ page }) => {
  await mockLiveServer(page)
  await page.goto(`/live?server=${SERVER}`)
  await expect(page.locator('.live-conn')).toContainText('● 정상')
  await page.getByRole('navigation', { name: '주 메뉴' }).getByRole('link', { name: '관제 보기' }).click()
  await expect(page).toHaveURL(/\/live$/)
  await expect(page.locator('.live-badge')).toHaveText('녹화본')
  await expect(page.getByRole('article').first().getByRole('button', { name: '정지' })).toBeDisabled()
})

test('거절되면 새 세션 시작으로 다시 연결한다', async ({ page }) => {
  const st = await mockLiveServer(page, { refuseFirst: true })
  await page.goto(`/live?server=${SERVER}`)
  await expect(page.locator('.live-conn')).toContainText('연결 거부')
  await page.getByRole('button', { name: '새 세션 시작' }).click()
  await expect(page.locator('.live-conn')).toContainText('● 정상')
  expect(st.connections).toBe(2)
  expect((st.firstMessages[1] as { type: string }).type).toBe('start')
})

test('서버가 없으면 안내와 함께 녹화본', async ({ page }) => {
  await page.route('http://localhost:8765/health', (r) => r.abort())
  await page.goto(`/live?server=${SERVER}`)
  await expect(page.getByText('서버에 연결하지 못해 녹화본을 재생합니다')).toBeVisible()
  await expect(page.locator('.live-badge')).toHaveText('녹화본')
})

test('원격 주소는 연결하지 않는다', async ({ page }) => {
  let called = false
  await page.routeWebSocket(/.*/, (ws) => {
    called = true
    ws.close()
  })
  await page.goto('/live?server=ws://example.com:8765')
  await expect(page.getByText('로컬 주소(localhost·127.0.0.1)만 연결합니다')).toBeVisible()
  await expect(page.locator('.live-badge')).toHaveText('녹화본')
  expect(called).toBe(false)
})

test('녹화본을 못 받으면 오류 안내와 다시 시도', async ({ page }) => {
  await page.route('**/data/live/recording.json.gz', (r) => r.abort())
  await page.goto('/live')
  await expect(page.getByRole('alert')).toContainText('네트워크 오류')
  await expect(page.getByRole('button', { name: '다시 시도' })).toBeVisible()
  await expect(page.getByRole('navigation', { name: '주 메뉴' })).toBeVisible()
})

test.describe('휴대폰', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true })
  test('390·320px에서 /live 가로 스크롤 없음', async ({ page }) => {
    for (const width of [390, 320]) {
      await page.setViewportSize({ width, height: 844 })
      await page.goto('/live')
      await expect(page.getByRole('article').first()).toBeVisible()
      await page.waitForTimeout(500)
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `${width}`).toBe(true)
    }
  })
})
