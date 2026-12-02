// 링크 미리보기 카드(1200×630, public/og.png). 사이트를 열어 대표 장면 3D 화면을 캡처하고 첫 화면 핵심 숫자 두 개를 읽은 뒤,
// 같은 페이지(사이트 글꼴·색)에서 본문을 카드로 바꿔 찍는다. 숫자는 사이트에 보이는 값을 그대로 쓴다.
// 숫자가 그림에 박히므로 어떤 성적표로 만들었는지 og-image.json에 남기고, 공개 전 검사(avp release-check)가 지금 성적표와 대조한다.
// 사용: pnpm build && pnpm preview --port 4174 & node scripts/og-image.mjs http://localhost:4174
import { createHash } from 'node:crypto'
import { writeFile } from 'node:fs/promises'
import { chromium } from '@playwright/test'

const url = process.argv[2] ?? 'http://localhost:4174'
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 })
await page.goto(url, { waitUntil: 'networkidle' })
const canvas = page.getByTestId('hero-player').locator('canvas')
await canvas.waitFor({ timeout: 20_000 })
// 출발 직후는 도로만 보이므로 주변 차가 있는 중간 시각으로 옮겨 찍는다
await page.getByTestId('hero-player').getByRole('button', { name: '정지' }).click()
await page.getByTestId('hero-player').getByLabel('재생 위치').fill('20')
await page.waitForTimeout(1500)
const shot = (await canvas.screenshot()).toString('base64')
const numbers = await page.getByTestId('key-number').evaluateAll((els) =>
  els.slice(0, 2).map((el) => ({
    value: el.querySelector('b')?.textContent ?? '',
    label: el.querySelector('.k')?.textContent ?? '',
    basis: (el.querySelector('.d')?.textContent ?? '').split(' · ').slice(0, 2).join(' · '),
  })),
)
const title = await page.getByRole('heading', { level: 1 }).textContent()
const scorecard = await page.request.get(new URL('/data/scorecard.json', url).href)
const scorecardSha256 = createHash('sha256').update(await scorecard.body()).digest('hex')

await page.setViewportSize({ width: 1200, height: 630 })
await page.evaluate(({ shot, numbers, title }) => {
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
  document.body.innerHTML = `
  <div style="box-sizing:border-box;width:1200px;height:630px;padding:48px 56px;background:var(--paper);color:var(--ink);
    font-family:var(--font);word-break:keep-all;display:grid;grid-template-columns:1fr 540px;gap:36px;border-top:12px solid var(--yellow)">
    <div style="display:flex;flex-direction:column;justify-content:space-between">
      <div>
        <div style="font-size:22px;font-weight:700;color:var(--muted)">자율주행 평가 도구 포트폴리오</div>
        <div style="font-size:38px;font-weight:700;line-height:1.3;letter-spacing:-0.02em;margin-top:16px">${esc(title ?? '')}</div>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:24px;border-top:3px solid var(--ink);padding-top:16px">
        ${numbers.map((n) => `<div><div style="font-size:52px;font-weight:700;line-height:1.05">${esc(n.value)}</div>
          <div style="font-size:20px;font-weight:700;margin-top:6px">${esc(n.label)}</div>
          <div style="font-size:16px;color:var(--muted)">${esc(n.basis)}</div></div>`).join('')}
      </div>
    </div>
    <div style="display:flex;flex-direction:column;justify-content:space-between">
      <img src="data:image/png;base64,${shot}" style="width:540px;height:auto;border:3px solid var(--ink);display:block" />
      <div style="font-size:20px;font-weight:700;text-align:right">av-eval-portfolio.vercel.app</div>
    </div>
  </div>`
  document.body.style.margin = '0'
}, { shot, numbers, title })
await page.evaluate(() => document.fonts.ready)
await page.waitForTimeout(500)
await page.screenshot({ path: 'public/og.png', clip: { x: 0, y: 0, width: 1200, height: 630 } })
await writeFile('og-image.json', `${JSON.stringify({ scorecard_sha256: scorecardSha256, numbers }, null, 2)}\n`)
await browser.close()
console.log('public/og.png · og-image.json', numbers.map((n) => `${n.value} ${n.label}`).join(' / '))
