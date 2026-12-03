// 녹화본: 서버가 보낸 메시지를 그대로 담은 파일(python -m avp live record)을 같은 reducer로 재생한다
import { DataLoadError, dataBase, fetchGzJson } from '../data/load'
import type { CommandMsg, ServerMsg } from './protocol'
import type { LiveAction } from './state'

export interface RecordingJson {
  schema: 'avp.live-recording/1'
  code_commit: string
  metadrive_version?: string
  driver: { name: string; version: string }
  /** at_ms = 녹화 시각(시뮬레이션 시간), in = 서버 → 화면, out = 녹화 때 보낸 명령 */
  entries: { at_ms: number; dir: 'in' | 'out'; msg: unknown }[]
}

export async function loadRecording(): Promise<RecordingJson> {
  const rec = await fetchGzJson<RecordingJson>(`${dataBase()}/live/recording.json.gz`)
  if (rec?.schema !== 'avp.live-recording/1' || !Array.isArray(rec.entries) || rec.entries.length === 0) {
    throw new DataLoadError('corrupt')
  }
  return rec
}

interface Clock {
  now: () => number
  setTimeout: (f: () => void, ms: number) => ReturnType<typeof setTimeout>
  clearTimeout: (h: ReturnType<typeof setTimeout>) => void
}

const realClock: Clock = {
  now: () => performance.now(),
  setTimeout: (f, ms) => setTimeout(f, ms),
  clearTimeout: (h) => clearTimeout(h),
}

export class RecordingPlayer {
  private i = 0
  private t0 = 0
  private timer: ReturnType<typeof setTimeout> | null = null
  done = false
  private readonly rec: RecordingJson
  private readonly dispatch: (a: LiveAction) => void
  private readonly clock: Clock

  constructor(rec: RecordingJson, dispatch: (a: LiveAction) => void, clock: Clock = realClock) {
    this.rec = rec
    this.dispatch = dispatch
    this.clock = clock
  }

  start(): void {
    this.stop()
    this.i = 0
    this.done = false
    this.t0 = this.clock.now()
    this.dispatch({ type: 'reset', mode: 'recording' })
    this.dispatch({ type: 'conn', status: 'live', at: 0 })
    this.tick()
  }

  restart(): void {
    this.start()
  }

  /** 녹화 시계(ms): 프레임의 at(at_ms)과 같은 기준 — 화면이 보간할 시각을 고를 때 쓴다 */
  elapsed(): number {
    return this.clock.now() - this.t0
  }

  stop(): void {
    if (this.timer !== null) this.clock.clearTimeout(this.timer)
    this.timer = null
  }

  private tick = (): void => {
    this.timer = null
    const elapsed = this.clock.now() - this.t0
    const es = this.rec.entries
    // 탭이 가려져 타이머가 늦게 와도 밀린 항목을 한 번에 보낸다(React가 한 번에 그림)
    while (this.i < es.length && es[this.i].at_ms <= elapsed) {
      const e = es[this.i++]
      if (e.dir === 'in') this.dispatch({ type: 'server', msg: e.msg as ServerMsg, at: e.at_ms })
      else this.dispatch({ type: 'sent', cmd: e.msg as CommandMsg, at: e.at_ms })
    }
    if (this.i >= es.length) {
      this.done = true
      return
    }
    this.timer = this.clock.setTimeout(this.tick, es[this.i].at_ms - elapsed)
  }
}
