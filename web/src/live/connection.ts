// 관제 서버 연결: 시작·이어받기, ping으로 끊김 감지, 늘어나는 간격의 자동 재연결, 명령 보내기
import {
  BACKOFF_MS,
  HEALTH_TIMEOUT_MS,
  MAX_FAILS,
  PING_MS,
  PONG_TIMEOUT_MS,
  parseServerMsg,
  type CommandMsg,
} from './protocol'
import { resumeMessage, type LiveAction, type LiveState } from './state'

const OPEN = 1
/** 같은 요청을 다시 보내도 같은 답이 오는 거절 — 자동으로 다시 연결하지 않는다 */
const REFUSED = new Set(['busy', 'rate_limited', 'bad_resume', 'timeout'])

interface Deps {
  WebSocket: typeof WebSocket
  now: () => number
}

export class LiveConnection {
  private ws: WebSocket | null = null
  private fails = 0
  private hadReady = false
  private readyOnThisSocket = false
  private stopped = false // 사용자가 닫음·세션 끝·거절
  private retryTimer: ReturnType<typeof setTimeout> | null = null
  private pingTimer: ReturnType<typeof setInterval> | null = null
  private lastRecv = 0
  private pingSeq = 0
  private pingSent = new Map<number, number>()
  private cmdSeq = 0
  private readonly url: string
  private readonly dispatch: (a: LiveAction) => void
  private readonly getState: () => LiveState
  private readonly deps: Deps

  constructor(url: string, dispatch: (a: LiveAction) => void, getState: () => LiveState, deps?: Partial<Deps>) {
    this.url = url
    this.dispatch = dispatch
    this.getState = getState
    this.deps = { WebSocket: globalThis.WebSocket, now: () => Date.now(), ...deps }
  }

  /** 연결(또는 끊긴 세션 이어받기). 사람이 누른 재시도이므로 실패 수는 0부터 센다. */
  connect(): void {
    this.stopped = false
    this.fails = 0
    this.clearTimers()
    this.detach()
    this.open()
  }

  /** 이어받지 않고 새 세션을 시작한다 — 거절(bad_resume 등)·세션 끝 뒤에 쓴다 */
  restart(): void {
    this.hadReady = false
    this.connect()
  }

  close(): void {
    this.stopped = true
    this.clearTimers()
    this.detach()
  }

  /** 지금 소켓을 떼어 내고 닫는다 — 이후 그 소켓의 이벤트는 무시된다(ws !== this.ws) */
  private detach(): void {
    const ws = this.ws
    this.ws = null
    if (ws && ws.readyState <= OPEN) ws.close()
  }

  /** 명령을 보낸다. 연결이 살아 있지 않으면 보내지 않고 '보내지 않음'으로 남긴다. 명령 id를 돌려준다. */
  send(c: Omit<CommandMsg, 'type' | 'id'>): string {
    const cmd: CommandMsg = { type: 'command', id: `c${++this.cmdSeq}`, ...c }
    const now = this.deps.now()
    if (this.ws && this.ws.readyState === OPEN && this.readyOnThisSocket) {
      this.ws.send(JSON.stringify(cmd))
      this.dispatch({ type: 'sent', cmd, at: now })
    } else {
      this.dispatch({ type: 'not_sent', cmd, at: now })
    }
    return cmd.id
  }

  private open(): void {
    this.readyOnThisSocket = false
    this.dispatch({ type: 'conn', status: 'connecting', attempt: this.fails, at: this.deps.now() })
    let ws: WebSocket
    try {
      ws = new this.deps.WebSocket(this.url)
    } catch {
      this.onClosed()
      return
    }
    this.ws = ws
    ws.onopen = () => {
      if (ws !== this.ws) return
      this.lastRecv = this.deps.now()
      if (this.hadReady) {
        ws.send(JSON.stringify(resumeMessage(this.getState())))
        this.dispatch({ type: 'conn', status: 'resuming', at: this.deps.now() })
      } else {
        ws.send(JSON.stringify({ type: 'start' }))
      }
      this.pingTimer = setInterval(() => this.heartbeat(ws), PING_MS)
    }
    ws.onmessage = (e: MessageEvent | { data: string }) => {
      if (ws !== this.ws) return
      const now = this.deps.now()
      this.lastRecv = now
      const msg = parseServerMsg(String(e.data))
      if (!msg) return
      if (msg.type === 'pong') {
        const sentAt = this.pingSent.get(msg.id)
        if (sentAt !== undefined) {
          this.pingSent.delete(msg.id)
          this.dispatch({ type: 'rtt', ms: now - sentAt })
        }
        return
      }
      if (msg.type === 'ready') {
        this.hadReady = true
        this.readyOnThisSocket = true
        this.fails = 0
      }
      if (msg.type === 'end' || (msg.type === 'error' && REFUSED.has(msg.code))) this.stopped = true
      this.dispatch({ type: 'server', msg, at: now })
    }
    ws.onclose = () => {
      if (ws !== this.ws) return
      this.onClosed()
    }
    ws.onerror = () => undefined // 뒤이어 onclose가 온다
  }

  private heartbeat(ws: WebSocket): void {
    if (ws !== this.ws || ws.readyState !== OPEN) return
    const now = this.deps.now()
    if (now - this.lastRecv >= PONG_TIMEOUT_MS) {
      // 조용히 죽은 연결: 브라우저의 onclose는 닫기 응답을 기다리느라 한참 늦을 수 있어 기다리지 않는다
      this.detach()
      this.onClosed()
      return
    }
    const id = ++this.pingSeq
    this.pingSent.set(id, now)
    ws.send(JSON.stringify({ type: 'ping', id }))
  }

  private onClosed(): void {
    this.clearTimers()
    this.ws = null
    this.pingSent.clear()
    if (this.stopped) return
    if (this.readyOnThisSocket) this.fails = 0
    this.fails += 1
    const at = this.deps.now()
    if (this.fails >= MAX_FAILS) {
      this.dispatch({ type: 'conn', status: 'offline', attempt: this.fails, at })
      return
    }
    this.dispatch({ type: 'conn', status: 'reconnecting', attempt: this.fails, at })
    this.retryTimer = setTimeout(() => this.open(), BACKOFF_MS[Math.min(this.fails - 1, BACKOFF_MS.length - 1)])
  }

  private clearTimers(): void {
    if (this.retryTimer !== null) clearTimeout(this.retryTimer)
    if (this.pingTimer !== null) clearInterval(this.pingTimer)
    this.retryTimer = null
    this.pingTimer = null
  }
}

/** 로컬 서버가 떠 있는지: ws://호스트:포트/live → http://호스트:포트/health */
export async function probeHealth(wsUrl: string, timeoutMs = HEALTH_TIMEOUT_MS, fetchImpl: typeof fetch = fetch): Promise<boolean> {
  let url: string
  try {
    url = `http://${new URL(wsUrl).host}/health`
  } catch {
    return false
  }
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), timeoutMs)
  try {
    const res = await fetchImpl(url, { signal: ctrl.signal })
    if (!res.ok) return false
    const body = (await res.json()) as { ok?: unknown }
    return body.ok === true
  } catch {
    return false
  } finally {
    clearTimeout(timer)
  }
}
