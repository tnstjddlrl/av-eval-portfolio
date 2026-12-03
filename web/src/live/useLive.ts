// 관제 화면의 모드 고르기: ?server=가 있고 로컬 서버가 답하면 실시간, 아니면 녹화본
import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react'
import { useData, type Async } from '../data/useData'
import { LiveConnection, probeHealth } from './connection'
import { serverUrlFromQuery, type CommandMsg } from './protocol'
import { loadRecording, RecordingPlayer, type RecordingJson } from './recording'
import { initialLiveState, liveReducer, type LiveState } from './state'

export type LiveMode = 'probing' | 'live' | 'recording'
export type LiveNotice = 'none' | 'rejected_url' | 'server_unreachable'

export interface UseLive {
  state: LiveState
  mode: LiveMode
  notice: LiveNotice
  serverUrl: string | null
  recording: Async<RecordingJson | null>
  send?: (c: Omit<CommandMsg, 'type' | 'id'>) => string
  select: (run: number) => void
  replay: () => void
  reconnect: () => void
  watchRecording: () => void
  /** 프레임 at과 같은 기준의 지금 시각(ms): 실시간 = Date.now, 녹화본 = 녹화 시계 */
  nowMs: () => number
}

export function useLive(search: string): UseLive {
  const { url, rejected } = useMemo(() => serverUrlFromQuery(search), [search])
  const [mode, setMode] = useState<LiveMode>(url ? 'probing' : 'recording')
  const [notice, setNotice] = useState<LiveNotice>(rejected ? 'rejected_url' : 'none')
  const [state, dispatch] = useReducer(liveReducer, url ? 'live' : 'recording', initialLiveState)
  const stateRef = useRef(state)
  const connRef = useRef<LiveConnection | null>(null)
  const playerRef = useRef<RecordingPlayer | null>(null)

  useEffect(() => {
    stateRef.current = state
  })

  useEffect(() => {
    if (!url) return
    let alive = true
    probeHealth(url).then((ok) => {
      if (!alive) return
      if (ok) {
        setMode('live')
      } else {
        setMode('recording')
        setNotice('server_unreachable')
      }
    })
    return () => {
      alive = false
    }
  }, [url])

  useEffect(() => {
    if (mode !== 'live' || !url) return
    dispatch({ type: 'reset', mode: 'live' })
    const c = new LiveConnection(url, dispatch, () => stateRef.current)
    connRef.current = c
    c.connect()
    return () => {
      c.close()
      connRef.current = null
    }
  }, [mode, url])

  const recording = useData<RecordingJson | null>(() => (mode === 'recording' ? loadRecording() : Promise.resolve(null)), [mode])

  useEffect(() => {
    if (mode !== 'recording' || recording.status !== 'ok' || !recording.data) return
    const p = new RecordingPlayer(recording.data, dispatch)
    playerRef.current = p
    p.start()
    return () => {
      p.stop()
      playerRef.current = null
    }
  }, [mode, recording])

  const send = useCallback((c: Omit<CommandMsg, 'type' | 'id'>) => connRef.current?.send(c) ?? '', [])
  const select = useCallback((run: number) => dispatch({ type: 'select', run }), [])
  const replay = useCallback(() => playerRef.current?.restart(), [])
  // 끊겨서 멈춘 경우(offline)는 같은 세션을 이어받고, 거절·세션 끝 뒤에는 새 세션을 시작한다(최종 검토 I2)
  const reconnect = useCallback(() => {
    const c = connRef.current
    if (!c) return
    if (stateRef.current.conn.status === 'refused' || stateRef.current.conn.status === 'ended') {
      dispatch({ type: 'reset', mode: 'live' })
      c.restart()
    } else {
      c.connect()
    }
  }, [])
  const watchRecording = useCallback(() => setMode('recording'), [])
  const nowMs = useCallback(() => (mode === 'live' ? Date.now() : (playerRef.current?.elapsed() ?? 0)), [mode])

  return { state, mode, notice, serverUrl: url, recording, send: mode === 'live' ? send : undefined, select, replay, reconnect, watchRecording, nowMs }
}
