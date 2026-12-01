import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { poseAt } from '../data/pose'
import type { EpisodeJson, MapJson } from '../data/types'
import { t as tr } from '../i18n'
import { Loading } from '../ui/Loading'
import { LineChart } from './LineChart'
import { Timeline } from './Timeline'
import { usePlayback } from './usePlayback'
import { WebGLBoundary, webglAvailable } from './WebGLBoundary'

// three.js는 무거우므로 재생기를 쓸 때만 내려받는다
const Scene3D = lazy(() => import('./Scene3D'))

interface Props {
  map: MapJson
  ep: EpisodeJson
  autoplay?: boolean
  loop?: boolean
  showCharts?: boolean
}

export function Player({ map, ep, autoplay = false, loop = false, showCharts = true }: Props) {
  const ts = ep.frames.t
  const duration = ts[ts.length - 1] ?? 0
  const pb = usePlayback(duration)
  const [follow, setFollow] = useState(true)
  const [gl] = useState(() => (import.meta.env.MODE === 'test' ? true : webglAvailable()))
  const { play } = pb

  useEffect(() => {
    if (autoplay && duration > 0) play()
  }, [autoplay, duration, play])
  useEffect(() => {
    if (loop && !pb.playing && pb.t >= duration && duration > 0) play()
  }, [loop, pb.playing, pb.t, duration, play])

  const pose = poseAt(ep, pb.t)
  const plan = ep.frames.plan[pose.frameIndex] ?? null
  const speed = useMemo(() => ep.frames.ego.map((e) => e[3] * 3.6), [ep])
  const steer = useMemo(() => ep.frames.ego.map((e) => e[4]), [ep])

  return (
    <div className="player">
      <div className="scene">
        {gl ? (
          <WebGLBoundary>
            <Suspense fallback={<Loading />}>
              <Scene3D map={map} ego={pose.ego} others={pose.others} plan={plan} follow={follow} onUserMove={() => setFollow(false)} />
            </Suspense>
          </WebGLBoundary>
        ) : (
          <div className="webgl-fallback" role="note">{tr('error.webgl')}</div>
        )}
        {!follow && (
          <button type="button" className="follow" onClick={() => setFollow(true)}>
            내 차 따라가기
          </button>
        )}
      </div>
      <Timeline
        duration={duration}
        t={pb.t}
        playing={pb.playing}
        rate={pb.rate}
        outcome={ep.outcome}
        onSeek={pb.seek}
        onPlay={pb.play}
        onPause={pb.pause}
        onRate={pb.setRate}
      />
      {showCharts && (
        <div className="charts">
          <LineChart title="속도" unit="km/h" xs={ts} ys={speed} cursorX={pb.t} digits={0} />
          <LineChart title="조향 (왼쪽 +)" unit="" xs={ts} ys={steer} cursorX={pb.t} digits={2} />
        </div>
      )}
    </div>
  )
}
