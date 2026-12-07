import { expect, test } from 'vitest'
import { DRIVER_LEGEND, DRIVER_ORDER, latestGroup, latestRealGroup, modularVsE2E, shortLabel, e2eOnnxNote } from './labels'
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

const rc = (driver: string, split: 'dev' | 'test', density: ScoreGroup['density'], v: number): ScoreGroup =>
  ({ ...g(driver, split, density), means: { route_completion: { value: v, lo: v, hi: v } } }) as ScoreGroup

test('모듈형 vs E2E: 같은 분할(시험용 우선)의 v2와 e2e 완주율, 실제 장면이 있으면 함께', () => {
  const sc: ScorecardJson = {
    groups: [rc('v2', 'dev', 'all', 0.9), rc('e2e', 'dev', 'all', 0.5), rc('v2', 'test', 'all', 0.842),
      rc('e2e', 'test', 'all', 0.52), rc('v2', 'test', 'real', 0.799), rc('e2e', 'test', 'real', 0.552)],
    improvements: [],
  }
  expect(modularVsE2E(sc)).toEqual({ split: 'test', pg: { v2: 0.842, e2e: 0.52 }, real: { v2: 0.799, e2e: 0.552 } })
  // 시험용에 e2e가 없으면 개발용끼리, 둘 다 없으면 없음
  expect(modularVsE2E({ groups: [rc('v2', 'dev', 'all', 0.9), rc('e2e', 'dev', 'all', 0.5), rc('v2', 'test', 'all', 0.8)], improvements: [] }))
    .toEqual({ split: 'dev', pg: { v2: 0.9, e2e: 0.5 } })
  expect(modularVsE2E({ groups: [rc('v2', 'test', 'all', 0.8)], improvements: [] })).toBeNull()
})

test('E2E는 첫 화면 숫자(최신 모듈형 버전)를 대신하지 않고, 운전자 순서는 v2 바로 뒤', () => {
  expect(latestGroup({ groups: [g('e2e', 'test', 'all')], improvements: [] })).toBeUndefined()
  expect(DRIVER_ORDER.slice(0, 2)).toEqual(['v2', 'e2e'])
  expect(DRIVER_LEGEND).toContain('E2E 카메라')
})

test('성적표 E2E 설명에 ONNX 추론만의 지연(모델 기록 p50)을 붙인다 — 기록이 없으면 붙이지 않는다', () => {
  const base = [{ name: 'v2', version: '1.0.0', label: 'v2' }]
  expect(e2eOnnxNote([...base, { name: 'e2e', version: '1.1.0', label: 'E2E', onnx_p50_ms: 0.919 }]))
    .toBe('ONNX 추론만(CPU 스레드 1개)은 p50 0.92ms입니다.')
  expect(e2eOnnxNote([...base, { name: 'e2e', version: '1.1.0', label: 'E2E' }])).toBe('')
  expect(e2eOnnxNote(base)).toBe('')
})
