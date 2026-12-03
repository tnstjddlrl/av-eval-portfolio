// 브라우저 시험용 모의 관제 서버: page.route(/health) + page.routeWebSocket(/live). 실제 서버(sim/avp/live)와 같은 메시지 형식.
import type { Page } from '@playwright/test'

export const SERVER = 'ws://localhost:8765'
type Msg = Record<string, unknown>

export interface MockState {
  connections: number
  /** 연결마다 받은 첫 메시지(start 또는 resume) */
  firstMessages: Msg[]
  /** 실행별로 마지막으로 보낸 프레임 k */
  lastK: number[]
  dropped: boolean
}

const map = {
  schema: 'avp.map/1',
  lines: [
    { kind: 'edge', pts: [[-10, -3.5], [600, -3.5]] },
    { kind: 'broken', pts: [[-10, 0], [600, 0]] },
    { kind: 'edge', pts: [[-10, 3.5], [600, 3.5]] },
  ],
}

function ready(resumedFrom: number[] | null): Msg {
  return {
    type: 'ready',
    schema: 'avp.live/1',
    session: { id: 'mock1', scenes: ['dev-low-00001', 'dev-mid-00002'] },
    driver: { name: 'v2', version: '1.0.0' },
    runs: [
      { run: 0, scene_id: 'dev-low-00001', density: 'low', seed: 1, reason: '모의 실행 1' },
      { run: 1, scene_id: 'dev-mid-00002', density: 'mid', seed: 2, reason: '모의 실행 2' },
    ],
    limits: { run_s: 90, tick_ms: 100, speed_kmh: [10, 60], max_commands: 50 },
    resumed_from: resumedFrom,
  }
}

export async function mockLiveServer(page: Page, opts: { dropAfterFrames?: number; refuseFirst?: boolean } = {}): Promise<MockState> {
  const st: MockState = { connections: 0, firstMessages: [], lastK: [-1, -1], dropped: false }
  await page.route(`http://localhost:8765/health`, (r) =>
    r.fulfill({ json: { ok: true, schema: 'avp.live/1', busy: false, driver: 'v2' }, headers: { 'access-control-allow-origin': '*' } }),
  )
  await page.routeWebSocket(`${SERVER}/live`, (ws) => {
    st.connections += 1
    const conn = st.connections
    const k = [0, 0]
    const runState = ['driving', 'driving']
    let timer: ReturnType<typeof setInterval> | null = null
    let started = false
    const send = (m: Msg) => ws.send(JSON.stringify(m))
    ws.onClose(() => timer && clearInterval(timer))
    ws.onMessage((raw) => {
      const m = JSON.parse(String(raw)) as Msg
      if (!started && (m.type === 'start' || m.type === 'resume')) {
        started = true
        st.firstMessages.push(m)
        if (conn === 1 && opts.refuseFirst) {
          send({ type: 'error', code: 'busy', message: '동시에 돌릴 수 있는 관제 세션(2개)이 모두 쓰이는 중입니다' })
          ws.close()
          return
        }
        const from = m.type === 'resume' ? (m.last_k as number[]) : null
        if (from) from.forEach((v, i) => (k[i] = v + 1))
        send(ready(from))
        send({ type: 'map', run: 0, map })
        send({ type: 'map', run: 1, map })
        timer = setInterval(() => {
          for (const run of [0, 1]) {
            const kk = k[run]++
            const x = kk * (run === 0 ? 1.2 : 0.8)
            send({
              type: 'frame', run, k: kk, t: Math.round(kk) / 10, ego: [x, run === 0 ? -1.75 : 1.75, 0, runState[run] === 'driving' ? 12 : 0, 0, 0],
              others: [[1, x + 25, 1.75, 0, 4.5, 1.9, 8]], plan: [[x, 0], [x + 20, 0]], state: runState[run], v_target_kmh: 50, progress: kk / 900,
            })
            st.lastK[run] = kk
          }
          if (conn === 1 && opts.dropAfterFrames && k[0] >= opts.dropAfterFrames) {
            if (timer) clearInterval(timer)
            st.dropped = true
            ws.close()
          }
        }, 100)
        return
      }
      if (m.type === 'ping') return send({ type: 'pong', id: m.id })
      if (m.type === 'command') {
        const run = m.run as number
        if (m.name === 'set_speed' && ((m.value as number) < 10 || (m.value as number) > 60)) {
          return send({ type: 'ack', id: m.id, run, accepted: false, reason: '목표 속도는 10~60km/h 사이여야 합니다' })
        }
        send({ type: 'ack', id: m.id, run, accepted: true, k: k[run] })
        if (m.name === 'stop') {
          runState[run] = 'stopping'
          send({ type: 'event', run, k: k[run], t: k[run] / 10, kind: 'state', state: 'stopping' })
        }
      }
    })
  })
  return st
}
