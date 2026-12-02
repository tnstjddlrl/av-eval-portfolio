import { expect, test } from 'vitest'
import { evidenceHref, evidenceLabel, traceCounts } from './analysis'
import type { AnalysisEvidence } from './types'

const ev: AnalysisEvidence = {
  call_id: 'c1', pointer: '/rows/3/accel', note: '감속', ok: true, value: -6.1, scene_id: 'dev-mid-00001', t: 1.2,
  driver: 'v2', tool: 'timeseries', error: null,
}

test('근거 표기: 장면 · 시각 · 값 이름 = 값 (없는 부분은 뺀다)', () => {
  expect(evidenceLabel(ev, 'v2')).toBe('dev-mid-00001 · 1.2초 · rows.accel = -6.1')
  expect(evidenceLabel({ ...ev, scene_id: null, t: null, pointer: '/n_failures', value: 3 }, 'v2')).toBe('n_failures = 3')
  expect(evidenceLabel({ ...ev, pointer: '/by_kind/a~1b', t: null }, 'v2')).toBe('dev-mid-00001 · by_kind.a/b = -6.1')
  expect(evidenceLabel({ ...ev, pointer: '/objects/0', value: '{"id":3}', t: null }, 'v2')).toBe('dev-mid-00001 · objects = {"id":3}')
  expect(evidenceLabel({ ...ev, pointer: '/rows/7/front/gap_m', value: 4.2 }, 'v2')).toBe('dev-mid-00001 · 1.2초 · front.gap_m = 4.2')
})

test('근거 링크: 공개된 장면이면 그 시각의 재생 화면, 아니면 없음', () => {
  const pub = new Set(['dev-mid-00001'])
  expect(evidenceHref(ev, pub)).toBe('/scenes/dev-mid-00001?driver=v2&t=1.2')
  expect(evidenceHref({ ...ev, t: null }, pub)).toBe('/scenes/dev-mid-00001?driver=v2')
  expect(evidenceHref(ev, new Set())).toBeNull() // 개발용 실제 장면처럼 재생을 공개하지 않는 장면
  expect(evidenceHref({ ...ev, scene_id: null }, pub)).toBeNull()
})

test('근거가 분석 대상과 다른 운전자의 값이면 그 운전자를 밝힌다 (최종 검토 I1)', () => {
  const v1 = { ...ev, pointer: '/results/v1/outcome', value: 'arrived', t: null, driver: 'v1', tool: 'compare_drivers' }
  expect(evidenceLabel(v1, 'v2')).toBe('dev-mid-00001 · v1 · v1.outcome = arrived')
  expect(evidenceLabel({ ...ev, driver: 'reference', pointer: '/by_kind/x', scene_id: null, t: null, value: 3 }, 'v2')).toBe(
    'reference · by_kind.x = 3',
  )
  expect(evidenceHref(v1, new Set(['dev-mid-00001']))).toBe('/scenes/dev-mid-00001?driver=v1')
})

test('도구 호출 수: 한도 초과로 거절한 호출은 따로 센다', () => {
  const call = (id: string, refused?: boolean) => ({ id, tool: 'timeseries', purpose: '', input: {}, output: {}, is_error: !!refused, refused })
  expect(traceCounts([call('c1'), call('c2'), call('c3', true)])).toEqual({ run: 2, refused: 1 })
  expect(traceCounts([call('c1')])).toEqual({ run: 1, refused: 0 }) // refused가 없는 예전 기록
})
