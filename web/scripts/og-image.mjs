// 링크 미리보기 이미지(1200×630): 배포된 첫 화면을 캡처한다.  사용: node scripts/og-image.mjs <사이트 주소>
import { chromium } from '@playwright/test'

const url = process.argv[2] ?? 'https://av-eval-portfolio.vercel.app/'
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 })
await page.goto(url, { waitUntil: 'networkidle' })
await page.getByTestId('hero-player').locator('canvas').waitFor({ timeout: 20_000 })
await page.waitForTimeout(6000) // 대표 장면이 몇 초 재생된 모습
await page.screenshot({ path: 'public/og.png' })
await browser.close()
console.log('public/og.png')
