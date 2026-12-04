import { lazy, type ReactNode, Suspense, useEffect, useMemo, useState } from 'react'
import { poseAt } from '../data/pose'
import type { EpisodeJson, MapJson } from '../data/types'
import { t as tr } from '../i18n'
import { Loading } from '../ui/Loading'
import { LineChart } from './LineChart'
import { maxOthers } from './scene-math'
import { Timeline } from './Timeline'
import { type Rate, usePlayback } from './usePlayback'
import { WebGLBoundary, webglAvailable } from './WebGLBoundary'

// three.js는 무거우므로 재생기를 쓸 때만 내려받는다. 재생기가 있는 화면은 데이터와 동시에 미리 받기 시작한다.
const loadScene3D = () => import('./Scene3D')
const Scene3D = lazy(loadScene3D)

/**
 * 재생기 화면이 데이터와 동시에 three.js 청크를 받기 시작한다. WebGL이 없으면 3D 대신 안내가 나오므로 받지 않는다.
 * 실패는 여기서 삼킨다 — 재생기가 실제로 그릴 때 다시 받고, 그래도 안 되면 그쪽에서 오류를 보여 준다.
 */
export async function preloadScene3D(): Promise<void> {
  if (!webglAvailable()) return
  await loadScene3D().catch(() => undefined)
}

interface Props {
  map: MapJson
  ep: EpisodeJson
  /** 내 버전 이름 (비교할 때 범례에 씀) */
  label?: string
  /** 같은 장면의 다른 운전자 — 비교 색으로 겹쳐 그림 */
  compare?: { ep: EpisodeJson; label: string }
  autoplay?: boolean
  loop?: boolean
  showCharts?: boolean
  /** 처음 열 때의 재생 시각(초) — 실패 분석의 근거 링크가 ?t=로 넘긴다 */
  startT?: number
  /** 3D 화면 옆 칸(예: E2E 카메라 영상) — 재생기 시계를 받아 함께 움직인다 */
  side?: (clock: { t: number; playing: boolean; rate: Rate }) => ReactNode
}

const COMPARE_COLOR = 'var(--compare)'

export function Player({ map, ep, label = ep.meta.driver, compare, autoplay = false, loop = false, showCharts = true, startT = 0, side }: Props) {
  const ts = ep.frames.t
  const cts = compare?.ep.frames.t
  const duration = Math.max(ts[ts.length - 1] ?? 0, cts ? (cts[cts.length - 1] ?? 0) : 0)
  const pb = usePlayback(duration, startT)
  const [follow, setFollow] = useState(true)
  const [gl] = useState(() => (import.meta.env.MODE === 'test' ? true : webglAvailable()))
  const { play } = pb

  useEffect(() => {
    if (autoplay && duration > 0) play()
  }, [autoplay, duration, play])
  useEffect(() => {
    if (loop && !pb.playing && pb.t >= duration && duration > 0) play()
  }, [loop, pb.playing, pb.t, duration, play])

  const capacity = useMemo(() => maxOthers(ep), [ep])
  const pose = poseAt(ep, pb.t)
  const plan = ep.frames.plan[pose.frameIndex] ?? null
  const cpose = compare ? poseAt(compare.ep, pb.t) : null
  const ghost = compare && cpose ? { pose: cpose.ego, plan: compare.ep.frames.plan[cpose.frameIndex] ?? null } : undefined
  const speed = useMemo(() => {
    const own = { label, xs: ts, ys: ep.frames.ego.map((e) => e[3] * 3.6) }
    return compare ? [own, { label: compare.label, xs: compare.ep.frames.t, ys: compare.ep.frames.ego.map((e) => e[3] * 3.6), color: COMPARE_COLOR }] : [own]
  }, [ep, compare, label, ts])
  const steer = useMemo(() => {
    const own = { label, xs: ts, ys: ep.frames.ego.map((e) => e[4]) }
    return compare ? [own, { label: compare.label, xs: compare.ep.frames.t, ys: compare.ep.frames.ego.map((e) => e[4]), color: COMPARE_COLOR }] : [own]
  }, [ep, compare, label, ts])

  const scene = (
    <div className="scene">
      {gl ? (
        <WebGLBoundary>
          <Suspense fallback={<Loading />}>
            <Scene3D map={map} ego={pose.ego} others={pose.others} capacity={capacity} plan={plan} ghost={ghost} follow={follow} onUserMove={() => setFollow(false)} />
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
  )
  return (
    <div className="player">
      {side ? (
        <div className="scene-row">
          {scene}
          <div className="scene-side">{side({ t: pb.t, playing: pb.playing, rate: pb.rate })}</div>
        </div>
      ) : (
        scene
      )}
      <Timeline
        duration={duration}
        t={pb.t}
        playing={pb.playing}
        rate={pb.rate}
        ends={[
          { label, t: ts[ts.length - 1] ?? 0, outcome: ep.outcome },
          ...(compare && cts ? [{ label: compare.label, t: cts[cts.length - 1] ?? 0, outcome: compare.ep.outcome, compare: true }] : []),
        ]}
        onSeek={pb.seek}
        onPlay={pb.play}
        onPause={pb.pause}
        onRate={pb.setRate}
      />
      {showCharts && (
        <div className="charts">
          <LineChart title="속도" unit="km/h" series={speed} cursorX={pb.t} digits={0} />
          <LineChart title="조향 (왼쪽 +)" unit="" series={steer} cursorX={pb.t} digits={2} />
        </div>
      )}
    </div>
  )
}
