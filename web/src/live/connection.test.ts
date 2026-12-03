import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { LiveConnection, probeHealth } from './connection'
import type { ReadyMsg } from './protocol'
import { initialLiveState, liveReducer, type LiveAction, type LiveState } from './state'

class FakeWS {
  static all: FakeWS[] = []
  /** 실제 브라우저처럼 close() 뒤 onclose가 바로 오지 않는 소켓 (닫기 응답을 기다림) */
  static silentClose = false
  readyState = 0
  sent: unknown[] = []
  closeCalls = 0
  onopen: (() => void) | null = null
  onmessage: ((e: { data: string }) => void) | null = null
  onclose: ((e: { code: number }) => void) | null = null
  onerror: (() => void) | null = null
  url: string
  constructor(url: string) {
    this.url = url
    FakeWS.all.push(this)
  }
  send(d: string) {
    this.sent.push(JSON.parse(d))
  }
  close() {
    this.closeCalls++
    if (this.readyState === 3) return
    if (FakeWS.silentClose) {
      this.readyState = 2
      return
    }
    this.readyState = 3
    this.onclose?.({ code: 1000 })
  }
  open() {
    this.readyState = 1
    this.onopen?.()
  }
  recv(msg: object) {
    this.onmessage?.({ data: JSON.stringify(msg) })
  }
  drop() {
    this.readyState = 3
    this.onclose?.({ code: 1006 })
  }
}

const ready: ReadyMsg = {
  type: 'ready', schema: 'avp.live/1', session: { id: 's1', scenes: ['a'] }, driver: { name: 'v2', version: '1' },
  runs: [{ run: 0, scene_id: 'a', density: 'low', seed: 1, reason: 'r' }],
  limits: { run_s: 90, tick_ms: 100, speed_kmh: [10, 60], max_commands: 50 }, resumed_from: null,
}
const frame = (k: number) => ({
  type: 'frame', run: 0, k, t: k / 10, ego: [k, 0, 0, 5, 0, 0], others: [], plan: null, state: 'driving', v_target_kmh: 50, progress: 0,
})

let state: LiveState
let actions: LiveAction[]
const dispatch = (a: LiveAction) => {
  actions.push(a)
  state = liveReducer(state, a)
}
const last = () => FakeWS.all[FakeWS.all.length - 1]
const make = () =>
  new LiveConnection('ws://localhost:8765/live', dispatch, () => state, {
    WebSocket: FakeWS as unknown as typeof WebSocket,
    now: () => Date.now(),
  })

beforeEach(() => {
  vi.useFakeTimers()
  FakeWS.all = []
  FakeWS.silentClose = false
  state = initialLiveState('live')
  actions = []
})
afterEach(() => vi.useRealTimers())

test('열리면 start를 보낸다', () => {
  make().connect()
  last().open()
  expect(last().sent[0]).toEqual({ type: 'start' })
  expect(state.conn.status).toBe('connecting')
})

test('끊기면 backoff 뒤 resume — 수락된 명령과 마지막 k', () => {
  const c = make()
  c.connect()
  last().open()
  last().recv(ready)
  for (let k = 0; k < 10; k++) last().recv(frame(k))
  const id = c.send({ run: 0, name: 'stop' })
  last().recv({ type: 'ack', id, run: 0, accepted: true, k: 5 })
  last().drop()
  expect(state.conn.status).toBe('reconnecting')
  expect(FakeWS.all).toHaveLength(1)
  vi.advanceTimersByTime(499)
  expect(FakeWS.all).toHaveLength(1)
  vi.advanceTimersByTime(1)
  expect(FakeWS.all).toHaveLength(2)
  last().open()
  expect(last().sent[0]).toEqual({
    type: 'resume', session: { id: 's1', scenes: ['a'] }, commands: [{ id, run: 0, name: 'stop', k: 5 }], last_k: [9],
  })
  expect(state.conn.status).toBe('resuming')
  last().recv({ ...ready, resumed_from: [9] })
  expect(state.conn.status).toBe('live')
})

test('응답 전에 끊긴 명령은 lost, 끊긴 동안 보낸 명령은 not_sent', () => {
  const c = make()
  c.connect()
  last().open()
  last().recv(ready)
  const a = c.send({ run: 0, name: 'stop' })
  expect(last().sent.at(-1)).toEqual({ type: 'command', id: a, run: 0, name: 'stop' })
  last().drop()
  expect(state.commands[a].status).toBe('lost')
  const b = c.send({ run: 0, name: 'set_speed', value: 30 })
  expect(state.commands[b].status).toBe('not_sent')
  expect(a).not.toBe(b)
})

test('pong이 6초 동안 없으면 닫고 재연결', () => {
  make().connect()
  last().open()
  last().recv(ready)
  vi.advanceTimersByTime(2000)
  expect(last().sent.some((m) => (m as { type: string }).type === 'ping')).toBe(true)
  vi.advanceTimersByTime(4000)
  expect(last().closeCalls).toBe(1)
  expect(state.conn.status).toBe('reconnecting')
})

test('pong을 받으면 지연(rtt)을 남기고 연결을 유지한다', () => {
  make().connect()
  const ws = last()
  ws.open()
  ws.recv(ready)
  vi.advanceTimersByTime(2000)
  const ping = ws.sent.find((m) => (m as { type: string }).type === 'ping') as { id: number }
  vi.advanceTimersByTime(40)
  ws.recv({ type: 'pong', id: ping.id })
  expect(state.conn.rttMs).toBe(40)
  for (let i = 0; i < 5; i++) {
    // 서버가 핑마다 답하는 동안은 끊지 않는다
    vi.advanceTimersByTime(2000)
    const p = ws.sent.filter((m) => (m as { type: string }).type === 'ping').at(-1) as { id: number }
    ws.recv({ type: 'pong', id: p.id })
  }
  expect(ws.closeCalls).toBe(0)
})

test('ready 없이 5번 실패하면 offline — 간격은 500·1000·2000·4000ms', () => {
  make().connect()
  const delays = [500, 1000, 2000, 4000]
  for (const d of delays) {
    const n = FakeWS.all.length
    last().drop()
    vi.advanceTimersByTime(d - 1)
    expect(FakeWS.all).toHaveLength(n)
    vi.advanceTimersByTime(1)
    expect(FakeWS.all).toHaveLength(n + 1)
  }
  last().drop()
  expect(state.conn.status).toBe('offline')
  vi.advanceTimersByTime(60000)
  expect(FakeWS.all).toHaveLength(5)
})

test('busy 오류면 다시 연결하지 않는다', () => {
  make().connect()
  last().open()
  last().recv({ type: 'error', code: 'busy', message: '모두 쓰이는 중' })
  last().drop()
  vi.advanceTimersByTime(60000)
  expect(FakeWS.all).toHaveLength(1)
  expect(state.conn.status).toBe('refused')
})

test('사용자가 닫으면 다시 연결하지 않는다', () => {
  const c = make()
  c.connect()
  last().open()
  c.close()
  vi.advanceTimersByTime(60000)
  expect(FakeWS.all).toHaveLength(1)
})

test('probeHealth: 로컬 서버 /health 확인', async () => {
  vi.useRealTimers()
  const seen: string[] = []
  const ok = vi.fn(async (u: string) => {
    seen.push(u)
    return new Response(JSON.stringify({ ok: true }), { status: 200 })
  })
  expect(await probeHealth('ws://localhost:8765/live', 1000, ok as unknown as typeof fetch)).toBe(true)
  expect(seen[0]).toBe('http://localhost:8765/health')
  const down = vi.fn(async () => {
    throw new TypeError('fail')
  })
  expect(await probeHealth('ws://localhost:8765/live', 1000, down as unknown as typeof fetch)).toBe(false)
  const hang = vi.fn((_u: string, init?: RequestInit) => new Promise<Response>((_, rej) => init?.signal?.addEventListener('abort', () => rej(new Error('abort')))))
  expect(await probeHealth('ws://localhost:8765/live', 30, hang as unknown as typeof fetch)).toBe(false)
})

test('ping 감시는 onclose를 기다리지 않고 바로 재연결 절차로 (최종 검토)', () => {
  FakeWS.silentClose = true
  make().connect()
  last().open()
  last().recv(ready)
  vi.advanceTimersByTime(6000)
  expect(last().closeCalls).toBe(1)
  expect(state.conn.status).toBe('reconnecting')
  vi.advanceTimersByTime(500)
  expect(FakeWS.all).toHaveLength(2)
})

test('bad_resume로 거절된 뒤 새 세션 시작은 start를 보낸다 (최종 검토 I2)', () => {
  const c = make()
  c.connect()
  last().open()
  last().recv(ready)
  last().recv(frame(0))
  last().drop()
  vi.advanceTimersByTime(500)
  last().open()
  expect((last().sent[0] as { type: string }).type).toBe('resume')
  last().recv({ type: 'error', code: 'bad_resume', message: '거절' })
  last().drop()
  expect(state.conn.status).toBe('refused')
  c.restart()
  last().open()
  expect(last().sent[0]).toEqual({ type: 'start' })
})

test('offline 뒤 다시 연결은 실패 횟수를 0부터 센다 (최종 검토 I2)', () => {
  const c = make()
  c.connect()
  for (const d of [500, 1000, 2000, 4000]) {
    last().drop()
    vi.advanceTimersByTime(d)
  }
  last().drop()
  expect(state.conn.status).toBe('offline')
  c.connect()
  last().drop()
  expect(state.conn.status).toBe('reconnecting')
})

test('sim_error면 다시 연결하지 않는다 (사소 2)', () => {
  make().connect()
  last().open()
  last().recv(ready)
  last().recv({ type: 'error', code: 'sim_error', message: '시뮬레이션 오류' })
  last().drop()
  vi.advanceTimersByTime(60000)
  expect(FakeWS.all).toHaveLength(1)
})
