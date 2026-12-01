// sim/avp/frames.py · publish.py · metrics.py가 만드는 JSON과 필드 이름 1:1 (fixture-shape.test.ts가 확인)

export type Outcome = 'arrived' | 'crash_vehicle' | 'crash_object' | 'out_of_road' | 'timeout'
export type Split = 'dev' | 'test'
export type Density = 'low' | 'mid' | 'high'

/** [x, y, heading, speed(m/s), steer(-1..1), throttle(-1..1)] */
export type EgoRow = [number, number, number, number, number, number]
/** [id, x, y, heading, length, width, speed] */
export type AgentRow = [number, number, number, number, number, number, number]

export interface EpisodeMetaJson {
  scene_id: string
  split: Split
  density: Density
  seed: number
  driver: string
  driver_version: string
  dt: number
  metadrive_version: string
  code_commit: string
}

export interface EpisodeJson {
  schema: 'avp.episode/1'
  meta: EpisodeMetaJson
  outcome: Outcome
  metrics: Record<string, number>
  failure?: FailureInfo | null
  frames: {
    t: number[]
    ego: EgoRow[]
    /** null = 공개용 사본에서 솎인 프레임(앞뒤 프레임으로 보간) */
    others: (AgentRow[] | null)[]
    plan: ([number, number][] | null)[]
  }
}

export interface MapJson {
  schema: 'avp.map/1'
  lines: { kind: 'solid' | 'broken' | 'edge'; pts: [number, number][] }[]
}

export interface FailureInfo {
  kind: string
  /** MetaDrive 블록 기호 (X 교차로, O 로터리, C 곡선 …) */
  block: string
}

export interface SceneResult {
  outcome: Outcome
  route_completion: number
  duration_s: number
  failure?: FailureInfo | null
}

export interface IndexJson {
  generated_at: string
  drivers: { name: string; version: string; label: string }[]
  hero_scene_id: string | null
  scenes: {
    scene_id: string
    split: Split
    density: Density
    seed: number
    results: Record<string, SceneResult>
    /** 지도 결함: 실선이 경로의 모든 차선을 가로막음 (python -m avp mapcheck를 돌린 분할만 있음) */
    map_blocked?: boolean
  }[]
  /** MetaDrive가 직접 렌더링한 영상 (규칙으로 고른 장면, 기록과 일치 검사 통과한 것만) */
  clips: { driver: string; scene_id: string; reason: string; path: string }[]
}

export interface Interval {
  value: number
  lo: number
  hi: number
}

export interface ScoreGroup {
  driver: string
  split: Split
  density: Density | 'all'
  n: number
  rates: Record<Outcome | 'crash', Interval>
  means: Partial<
    Record<'route_completion' | 'avg_speed_kmh' | 'duration_s' | 'max_abs_jerk' | 'p95_abs_jerk' | 'max_abs_lat_acc' | 'act_ms_mean', Interval>
  >
}

export interface Improvement {
  driver: string
  previous: string
  split: Split
  crash: { value: number }
  arrived: { value: number }
  route_completion: { value: number }
}

export interface ScorecardJson {
  groups: ScoreGroup[]
  /** 개선 폭 = 새 버전 − 직전 버전 (비율은 0~1 차이) */
  improvements: Improvement[]
  /** 분할별 지도 결함 수 (검사한 분할만) */
  map_blocked?: Partial<Record<Split, { maps: number; scenes: number; checked: boolean }>>
}
