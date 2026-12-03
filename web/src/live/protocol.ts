// 관제 서버(sim/avp/live/protocol.py)와 주고받는 메시지 — 필드 이름 1:1 (fixture-shape.test.ts가 녹화본 픽스처로 확인)
import type { AgentRow, EgoRow, MapJson } from '../data/types'

export const PING_MS = 2000
export const PONG_TIMEOUT_MS = 6000
export const HEALTH_TIMEOUT_MS = 3000
/** 재연결 간격: 실패할수록 늘린다 (마지막 값에서 멈춤) */
export const BACKOFF_MS = [500, 1000, 2000, 4000, 8000]
/** ready를 못 받고 연속으로 이만큼 실패하면 '연결 끊김'으로 멈춘다 */
export const MAX_FAILS = 5
/** 실행마다 화면에 남기는 최근 프레임 수 (10초) */
export const WINDOW_FRAMES = 100
export const EVENTS_MAX = 200
/** 보간을 위해 한 프레임(0.1초) 늦게 그린다 */
export const RENDER_DELAY_S = 0.1
/** 3D 주변 물체 버퍼 — 실시간은 장면 전체 최대 수를 미리 모르므로 넉넉히 고정 */
export const LIVE_CAPACITY = 128
export const SPEED_MIN_KMH = 10
export const SPEED_MAX_KMH = 60
export const DEFAULT_PORT = 8765

export type RunState = 'driving' | 'stopping' | 'stopped' | 'ended'
export type CommandName = 'stop' | 'resume' | 'set_speed'
export type LiveOutcome = 'arrived' | 'crash_vehicle' | 'crash_object' | 'out_of_road' | 'time_limit' | 'timeout'

export interface RunInfo {
  run: number
  scene_id: string
  density: string
  seed: number
  reason: string
}
export interface Limits {
  run_s: number
  tick_ms: number
  speed_kmh: [number, number]
  max_commands: number
}
export interface ReadyMsg {
  type: 'ready'
  schema: 'avp.live/1'
  session: { id: string; scenes: string[] }
  driver: { name: string; version: string }
  runs: RunInfo[]
  limits: Limits
  /** 이어받기면 실행별 마지막 k (다음 프레임은 k+1부터) */
  resumed_from: number[] | null
}
export interface MapMsg {
  type: 'map'
  run: number
  map: MapJson
}
export interface FrameMsg {
  type: 'frame'
  run: number
  k: number
  t: number
  ego: EgoRow
  others: AgentRow[]
  plan: [number, number][] | null
  state: RunState
  v_target_kmh: number
  progress: number
}
export type AckMsg =
  | { type: 'ack'; id: string; run: number; accepted: true; k: number }
  | { type: 'ack'; id: string; run: number; accepted: false; reason: string }
export type EventMsg =
  | { type: 'event'; run: number; k: number; t: number; kind: 'state'; state: RunState }
  | { type: 'event'; run: number; k: number; t: number; kind: 'risk'; ttc_s: number }
  | { type: 'event'; run: number; k: number; t: number; kind: 'end'; outcome: LiveOutcome }
export interface PongMsg {
  type: 'pong'
  id: number
}
export interface ErrorMsg {
  type: 'error'
  code: string
  message: string
}
export interface EndMsg {
  type: 'end'
  reason: 'done'
  stats: { ticks: number; late_p95_ms: number; dropped: number }
}
export type ServerMsg = ReadyMsg | MapMsg | FrameMsg | AckMsg | EventMsg | PongMsg | ErrorMsg | EndMsg

export interface CommandMsg {
  type: 'command'
  id: string
  run: number
  name: CommandName
  /** set_speed만: km/h */
  value?: number
}
export interface ResumeMsg {
  type: 'resume'
  session: { id: string; scenes: string[] }
  commands: { id: string; run: number; name: CommandName; value?: number; k: number }[]
  last_k: number[]
}

const SERVER_TYPES = new Set(['ready', 'map', 'frame', 'ack', 'event', 'pong', 'error', 'end'])

export function parseServerMsg(raw: string): ServerMsg | null {
  let d: unknown
  try {
    d = JSON.parse(raw)
  } catch {
    return null
  }
  if (typeof d !== 'object' || d === null || Array.isArray(d)) return null
  const type = (d as { type?: unknown }).type
  return typeof type === 'string' && SERVER_TYPES.has(type) ? (d as ServerMsg) : null
}

const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1'])

/**
 * 주소의 ?server= → 관제 서버 WebSocket 주소. 로컬 서버(ws://localhost·127.0.0.1)만 받는다 —
 * 링크 하나로 방문자의 화면이 남의 서버에 붙지 않게(사용자 결정: 호스팅 없음, 로컬 실행).
 */
export function serverUrlFromQuery(search: string): { url: string | null; rejected: boolean } {
  const raw = new URLSearchParams(search).get('server')
  if (!raw) return { url: null, rejected: false }
  let u: URL
  try {
    u = new URL(raw)
  } catch {
    return { url: null, rejected: true }
  }
  if (u.protocol !== 'ws:' || !LOCAL_HOSTS.has(u.hostname)) return { url: null, rejected: true }
  const path = u.pathname === '/' || u.pathname === '' ? '/live' : u.pathname
  return { url: `ws://${u.host}${path}`, rejected: false }
}
