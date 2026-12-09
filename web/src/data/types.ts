// sim/avp/frames.py · publish.py · metrics.py가 만드는 JSON과 필드 이름 1:1 (fixture-shape.test.ts가 확인)

export type Outcome = 'arrived' | 'crash_vehicle' | 'crash_object' | 'out_of_road' | 'timeout'
export type Split = 'dev' | 'test'
/** real = nuScenes 실제 도로 장면 묶음 (seed = nuScenes 장면 번호) */
export type Density = 'low' | 'mid' | 'high' | 'real'

/** [x, y, heading, speed(m/s), steer(-1..1), throttle(-1..1)] */
export type EgoRow = [number, number, number, number, number, number]
/** [id, x, y, heading, length, width, speed] — 차량이 아니면 8번째에 종류 코드 (1 보행자, 2 자전거, 3 정지 물체) */
export type AgentRow =
  | [number, number, number, number, number, number, number]
  | [number, number, number, number, number, number, number, number]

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
  /** 실제 장면: nuScenes 지도 이름 (boston-seaport 등) */
  location?: string
  /** 실제 장면: nuScenes 장면 이름 (scene-0103 등) */
  source_scene?: string
  /** 학습 모델 운전자(e2e): "<파일>@<sha256 앞 12자리>" */
  model?: string
  /** 학습 데이터 묶음 id */
  train_data?: string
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
  /** MetaDrive 블록 기호 (X 교차로, O 로터리, C 곡선 …). 실제 장면은 null */
  block: string | null
}

export interface SceneResult {
  outcome: Outcome
  route_completion: number
  duration_s: number
  failure?: FailureInfo | null
}

export interface IndexJson {
  generated_at: string
  /** model·onnx_p50_ms는 모델로 도는 운전자(e2e)만 — 지연은 모델 기록과 sha가 맞을 때만 */
  drivers: { name: string; version: string; label: string; model?: string; onnx_p50_ms?: number }[]
  hero_scene_id: string | null
  scenes: {
    scene_id: string
    split: Split
    density: Density
    seed: number
    results: Record<string, SceneResult>
    /** 지도 결함: 실선이 경로를 가로막아 차가 지날 틈이 없음 (python -m avp mapcheck를 돌린 분할만 있음, 결정 기록 0018) */
    map_blocked?: boolean
    /** 실제 장면만 */
    location?: string
    source_scene?: string
  }[]
  /** MetaDrive가 직접 렌더링한 영상 (규칙으로 고른 장면, 기록과 일치 검사 통과한 것만) */
  /** poster = 영상 끝 1초 전 프레임(JPEG). 공개 묶음을 만든 곳에 ffmpeg가 없으면 없음 */
  clips: { driver: string; scene_id: string; reason: string; path: string; poster?: string }[]
  /** 모델이 본 카메라 영상(160×96, 10fps, 프레임 i = 재생 시각 i×0.1초): 운전자 → 장면 → 경로. 시험용 E2E 장면만 */
  camera?: Record<string, Record<string, string>>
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
  /** 장면 묶음: 자체 생성 지도(pg) / 실제 장면(real) */
  suite?: 'pg' | 'real'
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
  /** 실제 장면(nuScenes) 요약 — 실제 장면 결과가 있을 때만 */
  real?: RealSummary
}

export interface RealSummary {
  /** numbers = 성적표 숫자만, test = 시험용 장면만 재생 공개, full = 전부 재생 공개 */
  mode: 'numbers' | 'test' | 'full'
  splits: Partial<Record<Split, { included: number; excluded: number; human_not_arrived: number }>>
  /** 개발용 실패 유형 수: 운전자 → 유형 → 수 */
  failure_kinds: Record<string, Record<string, number>>
}

/** lineage.json — 성적표 그룹별 계보(어느 실행·코드·데이터에서 나온 숫자인지). sim/avp/ledger.py lineage()와 1:1 */
export interface LineageRun {
  origin: 'recorded' | 'reconstructed'
  started_at: string
  finished_at: string
  driver: string
  driver_version: string
  code_commit: string
  metadrive_version: string
  scene_set_id: string
  dataset_id: string
  /** 학습 모델 운전자(e2e)만: "<파일>@<sha256 앞 12자리>" */
  model?: string
  /** 학습 모델 운전자(e2e)만: 학습 데이터 묶음 id */
  train_data?: string
}
export interface LineageSceneSet {
  suite: 'pg' | 'real'
  split: Split
  n: number
  description: string
}
export interface LineageDataset {
  kind: 'metadrive-pg' | 'nuscenes'
  version: string
  detail: Record<string, unknown>
}
export interface LineageJson {
  schema: 'avp.lineage/1'
  /** 키: "<운전자>|<분할>|<교통량>" (low·mid·high·real, 합성 전체 all) */
  groups: Record<string, { run: number; episodes: number }[]>
  runs: Record<string, LineageRun>
  scene_sets: Record<string, LineageSceneSet>
  datasets: Record<string, LineageDataset>
  /** 원장에 없는 현재 결과 파일 수 */
  unrecorded: number
}

/** analysis.json — 본인이 검증한 AI 실패 분석만. sim/avp/publish.py analysis_site()와 1:1 (결정 기록 0011) */
export interface AnalysisEvidence {
  call_id: string
  /** 그 호출 결과 안의 위치(JSON Pointer) */
  pointer: string
  note: string
  /** 코드가 호출 기록에서 그 위치의 값을 찾았는지 */
  ok: boolean
  /** 코드가 호출 기록에서 꺼낸 값(모델이 쓴 값이 아님). 객체·배열은 짧은 JSON 문자열 */
  value: string | number | boolean | null
  scene_id: string | null
  t: number | null
  driver: string | null
  tool: string | null
  error: string | null
}
export interface AnalysisClaim {
  kind: '관찰' | '원인 가설' | '개선 제안'
  text: string
  confidence: '높음' | '중간' | '낮음'
  evidence: AnalysisEvidence[]
  supported: boolean
  number_warnings: string[]
  /** 본인이 본문을 고쳤는지 */
  edited: boolean
}
export interface TraceCall {
  id: string
  tool: string
  purpose: string
  input: Record<string, unknown>
  output: unknown
  is_error: boolean
  /** 한도를 넘어 실행하지 않은 호출 */
  refused?: boolean
}
export interface AnalysisGroup {
  id: string
  driver: string
  driver_version: string
  suite: 'pg' | 'real'
  kind: string
  n_scenes: number
  model: string
  created_at: string
  code_commit: string
  verified_at: string
  summary: string
  summary_edited: boolean
  claims: AnalysisClaim[]
  unknowns: string[]
  /** 본인이 '확인하지 못한 것'을 고치거나 지웠는지 */
  unknowns_edited?: boolean
  trace: TraceCall[]
  usage: { input_tokens?: number; output_tokens?: number; cost_usd_est: number }
}
export interface AnalysisSiteJson {
  schema: 'avp.analysis-site/1'
  groups: AnalysisGroup[]
}
