import { expect, test } from 'vitest'
import { latestGroup, latestRealGroup } from './labels'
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
