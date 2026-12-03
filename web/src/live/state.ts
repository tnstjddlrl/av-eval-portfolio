// 관제 화면 상태: 서버 메시지·보낸 명령·연결 변화를 한 reducer로 모은다. 실시간이든 녹화본이든 같은 처리기를 쓴다.
import { OUTCOME_LABEL } from '../data/labels'
import type { AgentRow, EgoRow, EpisodeJson, MapJson, Outcome } from '../data/types'
import { t } from '../i18n'
import type { MessageKey } from '../i18n/ko'
import {
  EVENTS_MAX,
  RENDER_DELAY_S,
  WINDOW_FRAMES,
  type CommandMsg,
  type Limits,
  type LiveOutcome,
  type ResumeMsg,
  type RunState,
  type ServerMsg,
} from './protocol'

/** 같은 요청을 다시 보내도 같은 답이 오는 거절 — 자동으로 다시 연결하지 않고 '새 세션 시작'을 기다린다 */
export const REFUSED_CODES = new Set(['busy', 'rate_limited', 'bad_resume', 'timeout', 'sim_error'])

export type ConnStatus = 'idle' | 'connecting' | 'live' | 'resuming' | 'reconnecting' | 'offline' | 'refused' | 'ended'

export interface RunView {
  run: number
  scene_id: string
  density: string
  seed: number
  reason: string
  map: MapJson | null
  frames: { t: number[]; ego: EgoRow[]; others: AgentRow[][]; plan: ([number, number][] | null)[] }
  /** 마지막으로 받은 프레임 번호 (아직 없으면 -1) */
  lastK: number
  /** 역압으로 서버가 건너뛴 프레임 수 (k가 띄엄띄엄 온 만큼) */
  skipped: number
  state: RunState
  vTargetKmh: number | null
  progress: number
  outcome: LiveOutcome | null
  /** 마지막 충돌 위험 이벤트의 충돌 예상 시간(초)과 그 시각(시뮬레이션 초) */
  risk: number | null
  riskT: number | null
  /** 마지막 프레임을 받은 시각 (실시간 = 이 컴퓨터 ms, 녹화본 = 녹화 ms) */
  receivedAt: number
}

export interface CommandView {
  cmd: CommandMsg
  status: 'sent' | 'accepted' | 'rejected' | 'lost' | 'not_sent'
  reason?: string
  k?: number
}

export type EventKind =
  | 'sent' | 'accepted' | 'rejected' | 'lost' | 'not_sent' | 'state' | 'risk' | 'end' | 'conn_lost' | 'resumed'
  | 'session_end' | 'error'

export interface EventView {
  id: number
  at: number
  run: number | null
  kind: EventKind
  text: string
}

export interface LiveState {
  mode: 'live' | 'recording'
  conn: { status: ConnStatus; attempt: number; rttMs: number | null; message: string | null }
  session: { id: string; scenes: string[] } | null
  driver: { name: string; version: string } | null
  limits: Limits | null
  runs: RunView[]
  commands: Record<string, CommandView>
  events: EventView[]
  selected: number
  nextEventId: number
}

export type LiveAction =
  | { type: 'server'; msg: ServerMsg; at: number }
  | { type: 'sent' | 'not_sent'; cmd: CommandMsg; at: number }
  | { type: 'conn'; status: ConnStatus; attempt?: number; message?: string; at: number }
  | { type: 'rtt'; ms: number }
  | { type: 'select'; run: number }
  | { type: 'reset'; mode: 'live' | 'recording' }

export function initialLiveState(mode: 'live' | 'recording'): LiveState {
  return {
    mode,
    conn: { status: 'idle', attempt: 0, rttMs: null, message: null },
    session: null,
    driver: null,
    limits: null,
    runs: [],
    commands: {},
    events: [],
    selected: 0,
    nextEventId: 1,
  }
}

/** ko.ts 문구의 {자리}를 채운다 */
export function fill(key: MessageKey, vars: Record<string, string | number> = {}): string {
  let s: string = t(key)
  for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v))
  return s
}

export function commandLabel(cmd: Pick<CommandMsg, 'name' | 'value'>): string {
  if (cmd.name === 'set_speed') return fill('live.cmd.set_speed', { v: cmd.value ?? '?' })
  return t(cmd.name === 'stop' ? 'live.cmd.stop' : 'live.cmd.resume')
}

export function outcomeLabel(o: LiveOutcome): string {
  return o === 'time_limit' ? t('live.timeLimit') : OUTCOME_LABEL[o as Outcome] ?? o
}

function pushEvent(s: LiveState, at: number, run: number | null, kind: EventKind, text: string): LiveState {
  const ev: EventView = { id: s.nextEventId, at, run, kind, text }
  return { ...s, events: [ev, ...s.events].slice(0, EVENTS_MAX), nextEventId: s.nextEventId + 1 }
}

function updateRun(s: LiveState, run: number, f: (r: RunView) => RunView): LiveState {
  if (!s.runs[run]) return s
  const runs = s.runs.slice()
  runs[run] = f(runs[run])
  return { ...s, runs }
}

const tail = <T,>(xs: T[], x: T): T[] => {
  const out = xs.length >= WINDOW_FRAMES ? xs.slice(xs.length - WINDOW_FRAMES + 1) : xs.slice()
  out.push(x)
  return out
}

function newRun(info: { run: number; scene_id: string; density: string; seed: number; reason: string }): RunView {
  return {
    ...info,
    map: null,
    frames: { t: [], ego: [], others: [], plan: [] },
    lastK: -1,
    skipped: 0,
    state: 'driving',
    vTargetKmh: null,
    progress: 0,
    outcome: null,
    risk: null,
    riskT: null,
    receivedAt: 0,
  }
}

function onServer(s: LiveState, msg: ServerMsg, at: number): LiveState {
  switch (msg.type) {
    case 'ready': {
      const resumed = msg.resumed_from !== null && s.runs.length === msg.runs.length
      let next: LiveState = {
        ...s,
        session: msg.session,
        driver: msg.driver,
        limits: msg.limits,
        runs: resumed ? s.runs : msg.runs.map(newRun),
        conn: { ...s.conn, status: 'live', attempt: 0, message: null },
      }
      if (resumed) {
        msg.resumed_from!.forEach((k, i) => {
          if (!next.runs[i]?.outcome) next = pushEvent(next, at, i, 'resumed', fill('live.ev.resumed', { n: i + 1, k: k + 1 }))
        })
      }
      return next
    }
    case 'map':
      return updateRun(s, msg.run, (r) => ({ ...r, map: msg.map }))
    case 'frame':
      return updateRun(s, msg.run, (r) => {
        if (msg.k <= r.lastK) return r
        return {
          ...r,
          frames: {
            t: tail(r.frames.t, msg.t),
            ego: tail(r.frames.ego, msg.ego),
            others: tail(r.frames.others, msg.others),
            plan: tail(r.frames.plan, msg.plan),
          },
          skipped: r.skipped + Math.max(0, msg.k - r.lastK - 1),
          lastK: msg.k,
          state: msg.state,
          vTargetKmh: msg.v_target_kmh,
          progress: msg.progress,
          receivedAt: at,
        }
      })
    case 'ack': {
      const prev = s.commands[msg.id]
      const cmd = prev?.cmd ?? { type: 'command' as const, id: msg.id, run: msg.run, name: 'stop' as const }
      const label = prev ? commandLabel(cmd) : msg.id
      const view: CommandView = msg.accepted
        ? { cmd, status: 'accepted', k: msg.k }
        : { cmd, status: 'rejected', reason: msg.reason }
      const next = { ...s, commands: { ...s.commands, [msg.id]: view } }
      return msg.accepted
        ? pushEvent(next, at, msg.run, 'accepted', fill('live.ev.accepted', { n: msg.run + 1, cmd: label, k: msg.k }))
        : pushEvent(next, at, msg.run, 'rejected', fill('live.ev.rejected', { n: msg.run + 1, cmd: label, reason: msg.reason }))
    }
    case 'event': {
      const n = msg.run + 1
      if (msg.kind === 'state') {
        const key: MessageKey = msg.state === 'stopping' ? 'live.ev.stopping' : msg.state === 'stopped' ? 'live.ev.stopped' : 'live.ev.driving'
        return pushEvent(updateRun(s, msg.run, (r) => ({ ...r, state: msg.state })), at, msg.run, 'state', fill(key, { n }))
      }
      if (msg.kind === 'risk') {
        return pushEvent(updateRun(s, msg.run, (r) => ({ ...r, risk: msg.ttc_s, riskT: msg.t })), at, msg.run, 'risk', fill('live.ev.risk', { n, ttc: msg.ttc_s }))
      }
      return pushEvent(
        updateRun(s, msg.run, (r) => ({ ...r, outcome: msg.outcome, state: 'ended' })),
        at,
        msg.run,
        'end',
        fill('live.ev.end', { n, outcome: outcomeLabel(msg.outcome) }),
      )
    }
    case 'pong':
      return s
    case 'error':
      if (REFUSED_CODES.has(msg.code)) {
        return pushEvent({ ...s, conn: { ...s.conn, status: 'refused', message: msg.message } }, at, null, 'error', fill('live.ev.error', { message: msg.message }))
      }
      return pushEvent(s, at, null, 'error', fill('live.ev.error', { message: msg.message }))
    case 'end':
      return pushEvent({ ...s, conn: { ...s.conn, status: 'ended' } }, at, null, 'session_end', t('live.ev.sessionEnd'))
  }
}

export function liveReducer(s: LiveState, a: LiveAction): LiveState {
  switch (a.type) {
    case 'server':
      return onServer(s, a.msg, a.at)
    case 'sent': {
      const next = { ...s, commands: { ...s.commands, [a.cmd.id]: { cmd: a.cmd, status: 'sent' as const } } }
      return pushEvent(next, a.at, a.cmd.run, 'sent', fill('live.ev.sent', { n: a.cmd.run + 1, cmd: commandLabel(a.cmd) }))
    }
    case 'not_sent': {
      const next = { ...s, commands: { ...s.commands, [a.cmd.id]: { cmd: a.cmd, status: 'not_sent' as const } } }
      return pushEvent(next, a.at, a.cmd.run, 'not_sent', fill('live.ev.notSent', { n: a.cmd.run + 1, cmd: commandLabel(a.cmd) }))
    }
    case 'conn': {
      const was = s.conn.status
      let next: LiveState = { ...s, conn: { ...s.conn, status: a.status, attempt: a.attempt ?? s.conn.attempt, message: a.message ?? s.conn.message } }
      if (a.status === 'reconnecting' || a.status === 'offline') {
        // 응답(ack)을 받기 전에 끊긴 명령: 서버가 이어받을 때 다시 적용하지 않으므로 '적용되지 않음'으로 확정한다
        const commands = { ...next.commands }
        for (const [id, c] of Object.entries(commands)) {
          if (c.status !== 'sent') continue
          commands[id] = { ...c, status: 'lost' }
          next = pushEvent({ ...next, commands }, a.at, c.cmd.run, 'lost', fill('live.ev.lost', { n: c.cmd.run + 1, cmd: commandLabel(c.cmd) }))
        }
        next = { ...next, commands }
        if (was === 'live' || was === 'resuming') next = pushEvent(next, a.at, null, 'conn_lost', t('live.ev.connLost'))
      }
      return next
    }
    case 'rtt':
      return { ...s, conn: { ...s.conn, rttMs: a.ms } }
    case 'select':
      return { ...s, selected: a.run }
    case 'reset':
      return initialLiveState(a.mode)
  }
}

/** 재연결 때 보낼 이어받기 요청: 수락된 명령(적용 프레임 k 포함)과 실행별 마지막 프레임 번호 */
export function resumeMessage(s: LiveState): ResumeMsg {
  const commands = Object.values(s.commands)
    .filter((c) => c.status === 'accepted' && c.k !== undefined)
    .map((c) => ({ id: c.cmd.id, run: c.cmd.run, name: c.cmd.name, ...(c.cmd.value !== undefined ? { value: c.cmd.value } : {}), k: c.k! }))
  return {
    type: 'resume',
    session: s.session ?? { id: '', scenes: [] },
    commands,
    // ack k는 frame k보다 먼저 온다 — ack만 받고 끊겼으면 그 k까지는 서버가 계산만 하게(화면엔 '건너뛴 프레임'으로 남음, 최종 검토 I1)
    // 프레임을 하나도 못 받았으면 -1(서버가 프레임 0부터 보냄)
    last_k: s.runs.map((r) => Math.max(r.lastK, ...commands.filter((c) => c.run === r.run).map((c) => c.k))),
  }
}

/** 받은 프레임 창을 재생기의 에피소드 모양으로 — poseAt 보간과 Scene3D를 그대로 쓴다 */
export function runEpisode(r: RunView, driver: string): EpisodeJson {
  return {
    schema: 'avp.episode/1',
    meta: {
      scene_id: r.scene_id,
      split: 'dev',
      density: r.density as EpisodeJson['meta']['density'],
      seed: r.seed,
      driver,
      driver_version: '',
      dt: 0.1,
      metadrive_version: '',
      code_commit: '',
    },
    outcome: (r.outcome ?? 'timeout') as Outcome,
    metrics: {},
    frames: { t: r.frames.t, ego: r.frames.ego, others: r.frames.others, plan: r.frames.plan },
  }
}

/** 그릴 시각: 마지막 프레임을 받은 뒤 흐른 시간만큼 앞으로, 단 [바로 앞 프레임, 마지막 프레임] 안에서 */
export function displayTime(lastT: number, prevT: number, receivedAt: number, now: number, delay = RENDER_DELAY_S): number {
  const v = lastT - delay + (now - receivedAt) / 1000
  return Math.min(lastT, Math.max(prevT, v))
}
