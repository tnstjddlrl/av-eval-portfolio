import { expect, test } from 'vitest'
import { poseAt } from '../data/pose'
import type { CommandMsg, FrameMsg, ReadyMsg, ServerMsg } from './protocol'
import { EVENTS_MAX, WINDOW_FRAMES } from './protocol'
import { displayTime, initialLiveState, liveReducer, resumeMessage, runEpisode, type LiveState } from './state'

const ready = (resumed_from: number[] | null = null): ReadyMsg => ({
  type: 'ready',
  schema: 'avp.live/1',
  session: { id: 's1', scenes: ['dev-low-00001', 'dev-mid-00002'] },
  driver: { name: 'v2', version: '1.0.0' },
  runs: [
    { run: 0, scene_id: 'dev-low-00001', density: 'low', seed: 1, reason: '가' },
    { run: 1, scene_id: 'dev-mid-00002', density: 'mid', seed: 2, reason: '나' },
  ],
  limits: { run_s: 90, tick_ms: 100, speed_kmh: [10, 60], max_commands: 50 },
  resumed_from,
})
const frame = (run: number, k: number, x = k): FrameMsg => ({
  type: 'frame', run, k, t: k / 10, ego: [x, 0, 0, 10, 0, 0], others: [[1, x + 20, 0, 0, 4.5, 1.9, 8]], plan: null,
  state: 'driving', v_target_kmh: 50, progress: k / 100,
})
const stop = (id: string, run = 0): CommandMsg => ({ type: 'command', id, run, name: 'stop' })
const feed = (s: LiveState, msgs: ServerMsg[], at = 0) => msgs.reduce((acc, msg) => liveReducer(acc, { type: 'server', msg, at }), s)
const live = () => feed(initialLiveState('live'), [ready()])

test('ready → frame 들 → 마지막 k와 건너뛴 프레임 수', () => {
  let s = feed(live(), [0, 1, 2, 5].map((k) => frame(0, k)))
  expect(s.runs[0].lastK).toBe(5)
  expect(s.runs[0].skipped).toBe(2)
  s = feed(s, [frame(0, 4)])
  expect(s.runs[0].lastK).toBe(5)
  expect(s.runs[0].frames.t).toEqual([0, 0.1, 0.2, 0.5])
  expect(s.conn.status).toBe('live')
})

test('명령 보냄 → 수락 → 이벤트 순서', () => {
  let s = liveReducer(live(), { type: 'sent', cmd: stop('c1'), at: 1 })
  expect(s.commands.c1.status).toBe('sent')
  expect(s.events[0].kind).toBe('sent')
  s = feed(s, [{ type: 'ack', id: 'c1', run: 0, accepted: true, k: 12 }])
  expect(s.commands.c1).toMatchObject({ status: 'accepted', k: 12 })
  expect(s.events[0].text).toContain('수락 (프레임 12)')
  expect(s.events[0].text).toContain('#1')
})

test('거절 사유가 그대로 보인다', () => {
  let s = liveReducer(live(), { type: 'sent', cmd: { type: 'command', id: 'c9', run: 1, name: 'set_speed', value: 90 }, at: 1 })
  s = feed(s, [{ type: 'ack', id: 'c9', run: 1, accepted: false, reason: '목표 속도는 10~60km/h 사이여야 합니다' }])
  expect(s.commands.c9.status).toBe('rejected')
  expect(s.events[0].text).toContain('거절: 목표 속도는 10~60km/h 사이여야 합니다')
})

test('연결이 끊기면 응답 없는 명령은 lost, 받은 명령은 그대로', () => {
  let s = liveReducer(live(), { type: 'sent', cmd: stop('c1'), at: 1 })
  s = feed(s, [{ type: 'ack', id: 'c1', run: 0, accepted: true, k: 3 }])
  s = liveReducer(s, { type: 'sent', cmd: stop('c2', 1), at: 2 })
  s = liveReducer(s, { type: 'conn', status: 'reconnecting', attempt: 1, at: 3 })
  expect(s.commands.c1.status).toBe('accepted')
  expect(s.commands.c2.status).toBe('lost')
  expect(s.events.map((e) => e.kind)).toContain('lost')
  expect(s.events.find((e) => e.kind === 'lost')!.text).toContain('응답 전에 연결이 끊겨 적용되지 않았습니다')
  expect(s.events.map((e) => e.kind)).toContain('conn_lost')
  s = liveReducer(s, { type: 'not_sent', cmd: stop('c3'), at: 4 })
  expect(s.commands.c3.status).toBe('not_sent')
})

test('resumeMessage는 수락된 명령과 실행별 마지막 k', () => {
  let s = feed(live(), [frame(0, 0), frame(0, 1), frame(1, 0)])
  s = liveReducer(s, { type: 'sent', cmd: stop('c1'), at: 1 })
  s = feed(s, [{ type: 'ack', id: 'c1', run: 0, accepted: true, k: 1 }])
  s = liveReducer(s, { type: 'sent', cmd: { type: 'command', id: 'c2', run: 1, name: 'set_speed', value: 99 }, at: 1 })
  s = feed(s, [{ type: 'ack', id: 'c2', run: 1, accepted: false, reason: 'x' }])
  s = liveReducer(s, { type: 'sent', cmd: stop('c3', 1), at: 1 })
  s = liveReducer(s, { type: 'conn', status: 'reconnecting', at: 2 })
  expect(resumeMessage(s)).toEqual({
    type: 'resume',
    session: { id: 's1', scenes: ['dev-low-00001', 'dev-mid-00002'] },
    commands: [{ id: 'c1', run: 0, name: 'stop', k: 1 }],
    last_k: [1, 0],
  })
})

test('이어받은 ready는 기록을 지우지 않는다', () => {
  let s = feed(live(), [frame(0, 0), frame(0, 1), frame(0, 7)])
  s = liveReducer(s, { type: 'conn', status: 'resuming', at: 1 })
  s = feed(s, [ready([7, 7])])
  expect(s.runs[0].frames.t.length).toBe(3)
  expect(s.events.some((e) => e.kind === 'resumed' && e.text.includes('프레임 8부터 이어받음'))).toBe(true)
  expect(s.conn.status).toBe('live')
})

test('창과 이벤트 수는 한도를 넘지 않는다', () => {
  let s = live()
  for (let k = 0; k < 1000; k++) s = liveReducer(s, { type: 'server', msg: frame(0, k), at: k })
  for (let i = 0; i < 500; i++) s = liveReducer(s, { type: 'server', msg: { type: 'ack', id: `x${i}`, run: 0, accepted: false, reason: 'r' }, at: i })
  expect(s.runs[0].frames.t.length).toBe(WINDOW_FRAMES)
  expect(s.runs[0].frames.t[0]).toBe(90)
  expect(s.events.length).toBe(EVENTS_MAX)
})

test('상태·충돌 위험·끝 이벤트', () => {
  let s = feed(live(), [
    { type: 'event', run: 1, k: 3, t: 0.3, kind: 'state', state: 'stopped' },
    { type: 'event', run: 0, k: 4, t: 0.4, kind: 'risk', ttc_s: 1.6 },
    { type: 'event', run: 1, k: 9, t: 0.9, kind: 'end', outcome: 'time_limit' },
  ])
  expect(s.events[2].text).toContain('#2 정지함')
  expect(s.events[1].text).toContain('#1 충돌 위험 — 앞차까지 1.6초')
  expect(s.runs[0].risk).toBe(1.6)
  expect(s.events[0].text).toContain('시간 제한(90초)')
  expect(s.runs[1].outcome).toBe('time_limit')
  s = feed(s, [{ type: 'end', reason: 'done', stats: { ticks: 10, late_p95_ms: 0, dropped: 0 } }])
  expect(s.conn.status).toBe('ended')
})

test('busy 오류면 거부 상태와 이유', () => {
  const s = feed(initialLiveState('live'), [{ type: 'error', code: 'busy', message: '세션이 모두 쓰이는 중' }])
  expect(s.conn).toMatchObject({ status: 'refused', message: '세션이 모두 쓰이는 중' })
})

test('runEpisode와 poseAt — 받은 프레임 사이를 보간', () => {
  const s = feed(live(), [frame(0, 0, 0), frame(0, 1, 1), frame(0, 2, 2)])
  const ep = runEpisode(s.runs[0], 'v2')
  expect(poseAt(ep, 0.15).ego.x).toBeCloseTo(1.5)
})

test('displayTime은 받은 시각부터 흐르되 [prevT, lastT]로 자른다', () => {
  expect(displayTime(5, 4.9, 1000, 1050)).toBeCloseTo(4.95)
  expect(displayTime(5, 4.9, 1000, 2000)).toBe(5)
  expect(displayTime(5, 4.9, 1000, 1000)).toBeCloseTo(4.9)
  expect(displayTime(5, 4.9, 1000, 900)).toBeCloseTo(4.9)
})

test('ack는 받고 그 프레임은 아직 못 받았으면 last_k를 그 k까지 올린다 (최종 검토 I1)', () => {
  let s = feed(live(), [frame(0, 0), frame(0, 1), frame(1, 0)])
  s = liveReducer(s, { type: 'sent', cmd: stop('c1'), at: 1 })
  s = feed(s, [{ type: 'ack', id: 'c1', run: 0, accepted: true, k: 2 }])
  expect(resumeMessage(s).last_k).toEqual([2, 0])
})

test('프레임을 하나도 못 받았으면 last_k는 -1 (사소 3: 프레임 0을 건너뛰지 않게)', () => {
  const s = liveReducer(live(), { type: 'conn', status: 'reconnecting', at: 1 })
  expect(resumeMessage(s).last_k).toEqual([-1, -1])
})

test('시뮬레이터 오류는 거부 상태 — 같은 오류로 다시 연결하지 않는다 (사소 2)', () => {
  const s = feed(live(), [{ type: 'error', code: 'sim_error', message: '시뮬레이션 오류로 세션을 끝냅니다' }])
  expect(s.conn).toMatchObject({ status: 'refused', message: '시뮬레이션 오류로 세션을 끝냅니다' })
})
