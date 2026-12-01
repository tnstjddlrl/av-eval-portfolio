import type { Density, Outcome, ScoreGroup, ScorecardJson, Split } from './types'

export const OUTCOME_LABEL: Record<Outcome, string> = {
  arrived: '도착',
  crash_vehicle: '차량 충돌',
  crash_object: '물체 충돌',
  out_of_road: '실선 침범·도로 이탈',
  timeout: '시간 초과',
}
export const SPLIT_LABEL: Record<Split, string> = { dev: '개발용', test: '시험용' }
export const DENSITY_LABEL: Record<Density | 'all', string> = { low: '낮음', mid: '중간', high: '높음', all: '전체' }
export const TEST_BADGE = '시험용 — 튜닝·학습에 사용 안 함'

export const pct = (v: number, d = 1) => `${(v * 100).toFixed(d)}%`
export const isFailure = (o: Outcome) => o !== 'arrived'

/** 대표 숫자용 그룹: v1 · 시험용(없으면 개발용) · 전체 교통량 */
export function headlineGroup(sc: ScorecardJson): ScoreGroup | undefined {
  const v1 = sc.groups.filter((g) => g.driver === 'v1' && g.density === 'all')
  return v1.find((g) => g.split === 'test') ?? v1.find((g) => g.split === 'dev')
}
