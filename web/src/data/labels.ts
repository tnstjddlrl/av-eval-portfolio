import type { Density, Outcome, ScoreGroup, ScorecardJson, Split } from './types'

export const OUTCOME_LABEL: Record<Outcome, string> = {
  arrived: '도착',
  crash_vehicle: '차량 충돌',
  crash_object: '물체 충돌',
  out_of_road: '실선 침범·도로 이탈',
  timeout: '시간 초과',
}
export const SPLIT_LABEL: Record<Split, string> = { dev: '개발용', test: '시험용' }
export const DENSITY_LABEL: Record<Density | 'all', string> = { low: '낮음', mid: '중간', high: '높음', real: '실제 도로 장면', all: '전체' }
/** nuScenes 지도 이름 */
export const LOCATION_LABEL: Record<string, string> = {
  'boston-seaport': '보스턴 시포트',
  'singapore-onenorth': '싱가포르 원노스',
  'singapore-queenstown': '싱가포르 퀸스타운',
  'singapore-hollandvillage': '싱가포르 홀랜드빌리지',
}
/** 실제 장면의 이탈 기준: 기록 경로에서 옆으로 4m 넘게 벗어남 (MetaDrive 기본 규칙) */
export const REAL_OUT_OF_ROAD = '경로 이탈(기록 경로에서 4m)'
/** 실제 장면의 시간 한도는 기록 길이(약 20초) — 합성 장면의 '시간 초과(100초)'와 구분 */
export const REAL_TIMEOUT = '기록 종료'
export const TEST_BADGE = '시험용 — 튜닝·학습에 사용 안 함'

/** 표 행 머리에 쓰는 짧은 운전자 이름. 줄인 뜻(내 버전 아님·참고용)은 DRIVER_LEGEND로 같은 화면에 보여 준다. */
export const SHORT_DRIVER_LABEL: Record<string, string> = { reference: '참고선 IDM', human: '실제 운전자' }
export const shortLabel = (name: string, full?: string) => SHORT_DRIVER_LABEL[name] ?? full ?? name
export const DRIVER_LEGEND =
  '참고선 IDM = MetaDrive 내장 운전자(내 버전 아님) · 실제 운전자 = nuScenes 기록 재생(참고용) · ' +
  'E2E 카메라 (학생) = 카메라 + 경로 안내만 보는 작은 CNN, v2 1.0.0(선생님)을 따라 하도록 학습'

export const pct = (v: number, d = 1) => `${(v * 100).toFixed(d)}%`
export const isFailure = (o: Outcome) => o !== 'arrived'


/** 성적표 E2E 설명 끝에 붙일 ONNX 추론만의 지연 — 모델 기록(publish가 sha를 대조해 실은 값)이 없으면 빈 문자열 */
export function e2eOnnxNote(drivers: { name: string; onnx_p50_ms?: number }[]): string {
  const p50 = drivers.find((d) => d.name === E2E)?.onnx_p50_ms
  return p50 == null ? '' : `ONNX 추론만(CPU 스레드 1개)은 p50 ${p50.toFixed(2)}ms입니다.`
}

/** 대표 장면·첫 화면 숫자의 기준이 되는 최신 내 버전 (sim/avp/publish.py LATEST와 같음) */
export const LATEST = 'v2'
/** 카메라 E2E(학생)와 그 선생님 */
export const E2E = 'e2e'
export const TEACHER = 'v2'
/** 운전자 선택 기본 순서: 최신 내 버전 → E2E 학생 → 이전 버전 → 참고선 → 실제 운전자(실제 장면만) */
export const DRIVER_ORDER = ['v2', E2E, 'v1', 'reference', 'human']
/** 첫 화면 숫자의 후보: 모듈형 내 버전만 (E2E는 '모듈형 vs E2E' 줄에서 따로 비교) */
const HEADLINE = ['v2', 'v1']

/** MetaDrive 지도 블록 기호 (sim/avp/failure.py BLOCK_LABEL과 같음) */
export const BLOCK_LABEL: Record<string, string> = {
  S: '직선', C: '곡선', X: '교차로', T: 'T자 교차로', O: '로터리', r: '진입 램프', R: '진출 램프',
  f: '분기', F: '분기', y: '병목', Y: '병목', $: '톨게이트', I: '출발 구간', B: '양방향 도로',
  U: 'U턴 교차로', P: '주차장', '?': '알 수 없음',
}

export const pp = (v: number) => `${v > 0 ? '+' : ''}${(v * 100).toFixed(1)}%p`

function latestOf(sc: ScorecardJson, density: 'all' | 'real'): ScoreGroup | undefined {
  for (const d of HEADLINE) {
    const gs = sc.groups.filter((g) => g.driver === d && g.density === density)
    const g = gs.find((x) => x.split === 'test') ?? gs.find((x) => x.split === 'dev')
    if (g) return g
  }
  return undefined
}

/** 첫 화면 숫자용: 최신 버전 그룹(없으면 이전 버전), 시험용 우선 — 자체 생성 지도 전체 */
export const latestGroup = (sc: ScorecardJson) => latestOf(sc, 'all')
/** 같은 규칙으로 실제 도로 장면(nuScenes) 그룹 */
export const latestRealGroup = (sc: ScorecardJson) => latestOf(sc, 'real')

export interface ModularVsE2E {
  split: Split
  /** 경로 완주율 평균(0~1): 자체 생성 지도 전체 */
  pg: { v2: number; e2e: number }
  /** 실제 도로 장면 — 두 운전자 모두 있을 때만 */
  real?: { v2: number; e2e: number }
}

/** 첫 화면 '모듈형 vs E2E' 줄: 같은 분할(시험용 우선)에서 선생님 v2와 E2E 학생의 경로 완주율 */
export function modularVsE2E(sc: ScorecardJson): ModularVsE2E | null {
  const rcOf = (driver: string, split: Split, density: 'all' | 'real') =>
    sc.groups.find((x) => x.driver === driver && x.split === split && x.density === density)?.means.route_completion?.value
  for (const split of ['test', 'dev'] as Split[]) {
    const v2 = rcOf(TEACHER, split, 'all')
    const e2e = rcOf(E2E, split, 'all')
    if (v2 === undefined || e2e === undefined) continue
    const rv2 = rcOf(TEACHER, split, 'real')
    const re2e = rcOf(E2E, split, 'real')
    return { split, pg: { v2, e2e }, ...(rv2 !== undefined && re2e !== undefined ? { real: { v2: rv2, e2e: re2e } } : {}) }
  }
  return null
}

/** MetaDrive 영상 설명: 지도 결함 장면이면 그 사실을 붙인다(운전자 실패로 오해하지 않게) */
export function clipCaption(reason: string, scene: { map_blocked?: boolean } | undefined): string {
  return scene?.map_blocked ? `${reason} (지도 결함: 실선이 길을 가로막음)` : reason
}

/** 실패 분석 에이전트의 도구 이름 (sim/avp/agent/tools.py) */
export const TOOL_LABEL: Record<string, string> = {
  list_failures: '실패 목록',
  scene_summary: '장면 요약',
  timeseries: '시계열',
  surroundings: '주변 물체',
  plan_at: '계획 경로',
  compare_drivers: '운전자 비교',
}
