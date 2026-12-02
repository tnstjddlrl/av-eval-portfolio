import { expect, test } from 'vitest'
import { DRIVER_LEGEND, latestGroup, latestRealGroup, shortLabel } from './labels'
import type { ScoreGroup, ScorecardJson } from './types'

const g = (driver: string, split: 'dev' | 'test', density: ScoreGroup['density']): ScoreGroup =>
  ({ driver, split, density, n: 10, rates: {} as ScoreGroup['rates'], means: {} }) as ScoreGroup

test('latestRealGroup은 최신 내 버전의 시험용 실제 장면 그룹을 고른다', () => {
  const sc: ScorecardJson = {
    groups: [g('v2', 'dev', 'real'), g('v2', 'test', 'real'), g('human', 'test', 'real'), g('v2', 'test', 'all')],
    improvements: [],
  }
  expect(latestRealGroup(sc)).toMatchObject({ driver: 'v2', split: 'test', density: 'real' })
  expect(latestGroup(sc)).toMatchObject({ density: 'all' })
})

test('실제 장면 그룹이 없으면 undefined, 실제 운전자는 고르지 않는다', () => {
  expect(latestRealGroup({ groups: [g('v2', 'test', 'all')], improvements: [] })).toBeUndefined()
  expect(latestRealGroup({ groups: [g('human', 'test', 'real')], improvements: [] })).toBeUndefined()
})

test('표에서는 긴 운전자 이름을 줄이고, 줄인 뜻은 범례로 같은 화면에 둔다', () => {
  expect(shortLabel('reference', '참고선 (MetaDrive 내장 IDM · 내 버전 아님)')).toBe('참고선 IDM')
  expect(shortLabel('human', '실제 운전자 (nuScenes 기록 재생 · 참고용)')).toBe('실제 운전자')
  expect(shortLabel('v2', 'v2 차선 변경·회피')).toBe('v2 차선 변경·회피')
  expect(shortLabel('v9', undefined)).toBe('v9')
  expect(DRIVER_LEGEND).toContain('참고선 IDM')
  expect(DRIVER_LEGEND).toContain('내 버전 아님')
  expect(DRIVER_LEGEND).toContain('참고용')
})
