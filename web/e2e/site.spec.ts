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
  await expect(page.getByTestId('clip').first().locator('video')).toBeVisible()
})

test('장면을 열고 재생하면 시간이 흐른다', async ({ page }) => {
  await page.goto(`/scenes/${await heroId(page)}?driver=v1`)
  await page.getByRole('button', { name: '재생', exact: true }).click()
  await expect.poll(async () => Number(await page.getByTestId('time').getAttribute('data-t'))).toBeGreaterThan(0.2)
})

test('성적표에 참고선과 v1이 있다', async ({ page }) => {
  await page.goto('/scorecard')
  await expect(page.getByText('참고선 (MetaDrive 내장 IDM, 내 버전 아님)').first()).toBeVisible()
  await expect(page.getByText('v1 차선 유지').first()).toBeVisible()
})

test('시험용 장면에는 시험용 표시', async ({ page }) => {
  await page.goto('/scenes')
  await expect(page.getByText('시험용 — 튜닝·학습에 사용 안 함').first()).toBeVisible()
})

test('없는 장면은 한국어 오류와 다시 시도', async ({ page }) => {
  await page.goto('/scenes/no-such-scene?driver=v1')
  await expect(page.getByText('장면 데이터를 불러오지 못했습니다')).toBeVisible()
  await expect(page.getByRole('button', { name: '다시 시도' })).toBeVisible()
})

test.describe('휴대폰 세로 화면', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true })
  test('가로 스크롤 없음', async ({ page }) => {
    for (const path of ['/', '/scorecard', '/scenes', `/scenes/${await heroId(page)}?driver=v1`]) {
      await page.goto(path)
      await page.waitForLoadState('networkidle')
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), path).toBe(true)
    }
  })
  test('재생 버튼을 누를 수 있다', async ({ page }) => {
    await page.goto(`/scenes/${await heroId(page)}?driver=v1`)
    await page.getByRole('button', { name: '재생', exact: true }).tap()
    await expect(page.getByRole('button', { name: '정지', exact: true })).toBeVisible()
  })
})
