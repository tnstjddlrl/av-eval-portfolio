// 로딩·재생 성능 측정 (설계 6 "로딩 성능 측정"). 네트워크·CPU를 조절한 Chromium으로 잰다.
//   node scripts/perf.mjs load <사이트 주소>   화면별 FCP·LCP·CLS·전송량·3D가 뜨는 시각 (조건마다 3번 재서 중앙값)
//   node scripts/perf.mjs fps  <사이트 주소>   재생 5초 동안 초당 프레임·프레임 간격 p95·긴 작업 합
// 예: pnpm build && pnpm preview --port 4174 & node scripts/perf.mjs load http://localhost:4174  (4173은 e2e가 씀)
// 결과는 측정한 컴퓨터·조건의 값이다(실제 기기·회선과 다를 수 있음).
import { chromium } from '@playwright/test'

const [mode = 'load', BASE = 'http://localhost:4174'] = process.argv.slice(2)
const DESKTOP = { viewport: { width: 1440, height: 900 } }
const MOBILE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true }
const PROFILES = [
  { name: '일반 회선 (10Mbps·40ms) · 데스크톱', ctx: DESKTOP, down: 10e6, up: 5e6, latency: 40, cpu: 1 },
  { name: '느린 4G (1.6Mbps·150ms) · 휴대폰 · CPU 4배 느리게', ctx: MOBILE, down: 1.6e6, up: 0.75e6, latency: 150, cpu: 4 },
]
const median = (xs) => [...xs].sort((a, b) => a - b)[Math.floor(xs.length / 2)]

async function scenes() {
  const idx = await (await fetch(`${BASE}/data/index.json`)).json()
  const real = idx.scenes.find((s) => s.split === 'test' && s.density === 'real')
  return { hero: idx.hero_scene_id, real: real?.scene_id }
}

async function throttled(browser, p) {
  const ctx = await browser.newContext(p.ctx)
  const page = await ctx.newPage()
  const cdp = await ctx.newCDPSession(page)
  await cdp.send('Network.enable')
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true })
  await cdp.send('Network.emulateNetworkConditions', {
    offline: false, downloadThroughput: p.down / 8, uploadThroughput: p.up / 8, latency: p.latency,
  })
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: p.cpu })
  return { ctx, page, cdp }
}

async function load(browser) {
  const { hero } = await scenes()
  const paths = ['/', '/scorecard', '/scenes', `/scenes/${hero}`, '/failures', '/about']
  for (const p of PROFILES) {
    console.log(`\n${p.name}\n| 화면 | FCP | LCP | CLS | 전송량 | 3D가 뜨는 시각 |\n|---|---|---|---|---|---|`)
    for (const path of paths) {
      const runs = []
      for (let i = 0; i < 3; i++) {
        const { ctx, page } = await throttled(browser, p)
        await page.addInitScript(() => {
          window.__lcp = 0
          window.__cls = 0
          window.__canvas = 0 // 재생기 3D 캔버스가 문서에 생긴 시각 (재생기가 있는 화면만)
          new MutationObserver(() => {
            if (!window.__canvas && document.querySelector('.scene canvas')) window.__canvas = performance.now()
          }).observe(document, { childList: true, subtree: true })
          new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__lcp = e.startTime })
            .observe({ type: 'largest-contentful-paint', buffered: true })
          new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value })
            .observe({ type: 'layout-shift', buffered: true })
        })
        await page.goto(BASE + path, { waitUntil: 'load', timeout: 120_000 })
        const hasPlayer = path === '/' || path.startsWith('/scenes/')
        if (hasPlayer) await page.waitForFunction(() => window.__canvas > 0, null, { timeout: 120_000 })
        await page.waitForTimeout(3000)
        runs.push(await page.evaluate(() => ({
          fcp: performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? NaN,
          lcp: window.__lcp,
          cls: window.__cls,
          canvas: window.__canvas,
          kb: performance.getEntriesByType('resource').reduce((a, r) => a + r.transferSize, 0) / 1024
            + (performance.getEntriesByType('navigation')[0]?.transferSize ?? 0) / 1024,
        })))
        await ctx.close()
      }
      const m = (k) => median(runs.map((r) => r[k]))
      const shown = path.startsWith('/scenes/') ? '/scenes/<대표 장면>' : path
      const canvas = m('canvas') > 0 ? `${(m('canvas') / 1000).toFixed(2)}초` : '–'
      console.log(`| ${shown} | ${(m('fcp') / 1000).toFixed(2)}초 | ${(m('lcp') / 1000).toFixed(2)}초 | ${m('cls').toFixed(3)} | ${m('kb').toFixed(0)}KB | ${canvas} |`)
    }
  }
}

async function fps(browser) {
  const { hero, real } = await scenes()
  console.log('| 조건 | 장면 | 초당 프레임 | 프레임 간격 p95 | 긴 작업(50ms 넘는 것) 합 |\n|---|---|---|---|---|')
  for (const [name, ctxOpt, cpu] of [['데스크톱', DESKTOP, 1], ['휴대폰 · CPU 4배 느리게', MOBILE, 4]]) {
    for (const [label, id] of [['합성(대표 장면)', hero], ['실제 도로', real]]) {
      if (!id) continue
      const ctx = await browser.newContext(ctxOpt)
      const page = await ctx.newPage()
      const cdp = await ctx.newCDPSession(page)
      await page.goto(`${BASE}/scenes/${id}`, { waitUntil: 'networkidle' })
      await page.waitForFunction(() => document.querySelector('.scene canvas'), null, { timeout: 60_000 })
      await page.waitForTimeout(1000)
      await cdp.send('Emulation.setCPUThrottlingRate', { rate: cpu })
      await page.getByRole('button', { name: '재생', exact: true }).click()
      const r = await page.evaluate(() => new Promise((res) => {
        const ts = []
        let long = 0
        new PerformanceObserver((l) => { for (const e of l.getEntries()) long += e.duration }).observe({ type: 'longtask' })
        const t0 = performance.now()
        const tick = (t) => {
          ts.push(t)
          if (t - t0 < 5000) return requestAnimationFrame(tick)
          const d = ts.slice(1).map((x, i) => x - ts[i]).sort((a, b) => a - b)
          res({ fps: ts.length / 5, p95: d[Math.floor(d.length * 0.95)], long })
        }
        requestAnimationFrame(tick)
      }))
      console.log(`| ${name} | ${label} | ${r.fps.toFixed(1)} | ${r.p95.toFixed(1)}ms | ${Math.round(r.long)}ms |`)
      await ctx.close()
    }
  }
}

const browser = await chromium.launch()
try {
  await (mode === 'fps' ? fps(browser) : load(browser))
} finally {
  await browser.close()
}
