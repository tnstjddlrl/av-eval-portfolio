// 관제 보기: 장면 여러 개를 동시에 돌리는 실행 카드 + 선택한 실행의 3D + 이벤트 목록 (실시간 또는 녹화본)
import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { poseAt } from '../data/pose'
import { t } from '../i18n'
import { EventList } from '../live/EventList'
import { MiniMap } from '../live/MiniMap'
import { LIVE_CAPACITY } from '../live/protocol'
import { runStateLabel } from '../live/labels'
import { RunCard } from '../live/RunCard'
import { displayTime, fill, runEpisode, type LiveState, type RunView } from '../live/state'
import { useLive, type UseLive } from '../live/useLive'
import { WebGLBoundary, webglAvailable } from '../player/WebGLBoundary'
import { ErrorState } from '../ui/ErrorState'
import { Loading } from '../ui/Loading'

const Scene3D = lazy(() => import('../player/Scene3D'))

/** 선택한 실행을 3D로: 받은 마지막 두 프레임 사이를 화면 주기마다 보간해 그린다(한 프레임 늦게) */
function LiveFocus({ run, driver, nowMs }: { run: RunView; driver: string; nowMs: () => number }) {
  const [gl] = useState(() => (import.meta.env.MODE === 'test' ? false : webglAvailable()))
  const [follow, setFollow] = useState(true)
  const [now, setNow] = useState(0)
  useEffect(() => {
    let id = 0
    const loop = () => {
      setNow(nowMs())
      id = requestAnimationFrame(loop)
    }
    id = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(id)
  }, [nowMs])
  const ep = useMemo(() => runEpisode(run, driver), [run, driver])
  const ts = run.frames.t
  if (!run.map || ts.length === 0) {
    return (
      <div className="scene live-scene">
        <p className="webgl-fallback">{t('live.waiting')}</p>
      </div>
    )
  }
  const lastT = ts[ts.length - 1]
  const prevT = ts[ts.length - 2] ?? lastT
  const pose = poseAt(ep, displayTime(lastT, prevT, run.receivedAt, now))
  const plan = ep.frames.plan[pose.frameIndex] ?? null
  return (
    <div className="scene live-scene">
      {gl ? (
        <WebGLBoundary>
          <Suspense fallback={<Loading />}>
            <Scene3D
              map={run.map}
              ego={pose.ego}
              others={pose.others.slice(0, LIVE_CAPACITY)}
              capacity={LIVE_CAPACITY}
              plan={plan}
              follow={follow}
              onUserMove={() => setFollow(false)}
            />
          </Suspense>
        </WebGLBoundary>
      ) : (
        <MiniMap run={run} big />
      )}
      {!follow && (
        <button type="button" className="follow" onClick={() => setFollow(true)}>
          내 차 따라가기
        </button>
      )}
    </div>
  )
}

function ConnStatus({ live }: { live: UseLive }) {
  const { state, mode } = live
  if (mode === 'recording') return <span className="live-badge">{t('live.modeRecording')}</span>
  if (mode === 'probing') return <span className="live-conn">{t('live.connecting')}</span>
  const c = state.conn
  let text: string = t('live.connecting')
  let tone = ''
  if (c.status === 'live') {
    text = c.rttMs === null ? t('live.connOkNoRtt') : fill('live.connOk', { rtt: Math.round(c.rttMs) })
    tone = 'ok'
  } else if (c.status === 'reconnecting') {
    text = fill('live.reconnecting', { n: c.attempt })
    tone = 'warn'
  } else if (c.status === 'resuming') {
    text = t('live.resuming')
    tone = 'warn'
  } else if (c.status === 'offline') {
    text = t('live.offline')
    tone = 'bad'
  } else if (c.status === 'refused') {
    text = `${t('live.refused')}: ${c.message ?? ''}`
    tone = 'bad'
  } else if (c.status === 'ended') {
    text = t('live.ended')
  }
  return (
    <span className={`live-conn ${tone}`} role="status">
      {text}
    </span>
  )
}

function Header({ live }: { live: UseLive }) {
  const { state, mode } = live
  const modeText = mode === 'live' ? t('live.modeLive') : mode === 'recording' ? t('live.modeRecording') : null
  const driver = state.driver ? fill('live.driver', { driver: state.driver.name, version: state.driver.version }) : null
  return (
    <header className="live-head">
      <h1>
        {t('live.title')}
        {modeText && ` — ${modeText}`}
        {driver && <span className="live-driver"> ({driver})</span>}
      </h1>
      <ConnStatus live={live} />
    </header>
  )
}

function Body({ live, state }: { live: UseLive; state: LiveState }) {
  const canSend = live.mode === 'live' && state.conn.status === 'live'
  const sel = state.runs[state.selected] ?? state.runs[0]
  return (
    <>
      <div className="run-cards">
        {state.runs.map((r) => (
          <RunCard key={r.run} run={r} selected={sel?.run === r.run} canSend={canSend} send={live.send} onSelect={() => live.select(r.run)} />
        ))}
      </div>
      <div className="live-body">
        {sel && (
          <figure className="live-focus">
            <LiveFocus run={sel} driver={state.driver?.name ?? ''} nowMs={live.nowMs} />
            <figcaption>
              <b>#{sel.run + 1}</b> {sel.scene_id} · {runStateLabel(sel).text}
            </figcaption>
          </figure>
        )}
        <EventList events={state.events} mode={live.mode === 'live' ? 'live' : 'recording'} />
      </div>
    </>
  )
}

/** 주소의 ?server=가 바뀌면(메뉴에서 같은 화면을 다시 누름 등) 연결·재생 상태를 처음부터 다시 만든다 */
export default function Live() {
  const { search } = useLocation()
  return <LiveScreen key={search} search={search} />
}

function LiveScreen({ search }: { search: string }) {
  const live = useLive(search)
  const { state, mode, notice, recording } = live
  const ended = state.conn.status === 'ended'
  return (
    <section className="live">
      <Header live={live} />
      {notice !== 'none' && (
        <p className="live-notice" role="status">
          {t(notice === 'rejected_url' ? 'live.noticeRejected' : 'live.noticeUnreachable')}
        </p>
      )}
      {mode === 'recording' && (
        <div className="live-recording-note">
          <p className="note">{t('live.recordingNote')}</p>
          <p className="live-nocmd">{t('live.recordingNoCmd')}</p>
        </div>
      )}
      {mode === 'live' && ['offline', 'refused', 'ended'].includes(state.conn.status) && (
        <p className="live-actions">
          <button type="button" onClick={live.reconnect}>
            {t(state.conn.status === 'offline' ? 'live.reconnectNow' : 'live.newSession')}
          </button>
          <button type="button" onClick={live.watchRecording}>
            {t('live.watchRecording')}
          </button>
        </p>
      )}
      {mode === 'probing' ? (
        <Loading />
      ) : mode === 'recording' && recording.status === 'error' ? (
        <ErrorState error={recording.error} onRetry={recording.retry} />
      ) : mode === 'recording' && recording.status === 'loading' ? (
        <Loading />
      ) : (
        <Body live={live} state={state} />
      )}
      {mode === 'recording' && ended && (
        <p className="live-actions">
          <button type="button" onClick={live.replay}>
            {t('live.replay')}
          </button>
        </p>
      )}
      <section className="live-howto">
        <h2>{t('live.howtoTitle')}</h2>
        <p className="prose">{t('live.howto')}</p>
        <pre>
          <code>{`cd sim && uv run python -m avp live serve\ncd web && pnpm dev\nhttp://localhost:5173/live?server=ws://localhost:8765`}</code>
        </pre>
        <p>
          <Link to="/about#live-monitoring">{t('live.about')}</Link>
        </p>
      </section>
    </section>
  )
}
