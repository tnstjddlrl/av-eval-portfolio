// 빌드 크기 예산: 첫 화면이 처음 받는 JS·CSS(gzip)와 가장 큰 지연 청크가 예산을 넘으면 실패한다.
// 사용: pnpm build && pnpm budget   (BUDGET_SCALE=0.5 처럼 예산을 줄여 실패하는지 확인할 수 있다)
// 예산 = 2026-12-02 실측값 + 약 10% 여유. 늘려야 하면 이유를 결정 기록에 남긴다.
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { gzipSync } from 'node:zlib'

const BUDGET_KB = {
  initialJs: 120, // 실측 108.8 (React·라우터·첫 화면)
  initialCss: 76, // 실측 68.6 (글꼴 @font-face가 대부분)
  largestLazy: 268, // 실측 243.8 (three.js 재생기)
}
const scale = Number(process.env.BUDGET_SCALE ?? '1')
const dist = fileURLToPath(new URL('../dist/', import.meta.url))
const html = readFileSync(join(dist, 'index.html'), 'utf8')
const gz = (rel) => gzipSync(readFileSync(join(dist, rel.replace(/^\//, ''))), { level: 9 }).length / 1000

const refs = [...html.matchAll(/<(?:script[^>]*\bsrc|link[^>]*\bhref)="([^"]+\.(?:js|css))"/g)].map((m) => m[1])
const initial = new Set(refs)
const sum = (ext) => [...initial].filter((r) => r.endsWith(ext)).reduce((a, r) => a + gz(r), 0)
const lazy = readdirSync(join(dist, 'assets'))
  .filter((f) => f.endsWith('.js') && !initial.has(`/assets/${f}`))
  .map((f) => ({ f, kb: gz(`assets/${f}`) }))
  .sort((a, b) => b.kb - a.kb)[0]

const rows = [
  ['첫 화면 JS', sum('.js'), BUDGET_KB.initialJs],
  ['첫 화면 CSS', sum('.css'), BUDGET_KB.initialCss],
  [`가장 큰 지연 청크 (${lazy?.f ?? '없음'})`, lazy?.kb ?? 0, BUDGET_KB.largestLazy],
]
let over = false
for (const [name, kb, budget] of rows) {
  const limit = budget * scale
  const ok = kb <= limit
  over ||= !ok
  console.log(`${ok ? '통과' : '초과'}  ${name}: ${kb.toFixed(1)} kB gzip / 예산 ${limit.toFixed(1)} kB`)
}
process.exit(over ? 1 : 0)
