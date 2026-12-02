import { expect, test } from 'vitest'
import { evidenceHref, evidenceLabel } from './analysis'
import type { AnalysisEvidence } from './types'

const ev: AnalysisEvidence = {
  call_id: 'c1', pointer: '/rows/3/accel', note: '감속', ok: true, value: -6.1, scene_id: 'dev-mid-00001', t: 1.2,
  driver: 'v2', tool: 'timeseries', error: null,
}

test('근거 표기: 장면 · 시각 · 값 이름 = 값 (없는 부분은 뺀다)', () => {
  expect(evidenceLabel(ev)).toBe('dev-mid-00001 · 1.2초 · accel = -6.1')
  expect(evidenceLabel({ ...ev, scene_id: null, t: null, pointer: '/n_failures', value: 3 })).toBe('n_failures = 3')
  expect(evidenceLabel({ ...ev, pointer: '/by_kind/a~1b', t: null })).toBe('dev-mid-00001 · a/b = -6.1')
  expect(evidenceLabel({ ...ev, pointer: '/objects/0', value: '{"id":3}', t: null })).toBe('dev-mid-00001 · objects = {"id":3}')
})

test('근거 링크: 공개된 장면이면 그 시각의 재생 화면, 아니면 없음', () => {
  const pub = new Set(['dev-mid-00001'])
  expect(evidenceHref(ev, pub)).toBe('/scenes/dev-mid-00001?driver=v2&t=1.2')
  expect(evidenceHref({ ...ev, t: null }, pub)).toBe('/scenes/dev-mid-00001?driver=v2')
  expect(evidenceHref(ev, new Set())).toBeNull() // 개발용 실제 장면처럼 재생을 공개하지 않는 장면
  expect(evidenceHref({ ...ev, scene_id: null }, pub)).toBeNull()
})
