import { useEffect, useRef, useState } from 'react'
import { t as tr } from '../i18n'

/** 재생기 시계와 영상 시각이 이만큼(초) 넘게 어긋나면 영상을 맞춘다 — 재생 중 매 프레임 맞추면 영상이 끊긴다 */
export const SYNC_TOLERANCE_S = 0.15

interface Props {
  /** 모델이 본 카메라 영상(10fps, 프레임 i = 재생 시각 i × 0.1초) */
  src: string
  /** 재생기 시계(초) */
  t: number
  playing: boolean
  rate: number
  onError?: () => void
}

/**
 * 재생기 시계에 맞춰 도는 카메라 영상. 영상 시각을 재생기 시각 t에 맞추고, 재생·정지·배속을 따라간다.
 * 영상을 못 받으면 안내만 보이고 재생기는 그대로 돈다(영상은 곁가지 — Review Focus 5).
 */
export function CameraVideo({ src, t, playing, rate, onError }: Props) {
  const ref = useRef<HTMLVideoElement>(null)
  // 실패는 그 영상 주소에만 — 다른 장면(src)으로 바뀌면 다시 받아 본다
  const [failedSrc, setFailedSrc] = useState<string | null>(null)
  const failed = failedSrc === src
  const clock = useRef({ t, playing, rate })
  useEffect(() => {
    clock.current = { t, playing, rate } // 아래 효과들보다 먼저 돈다(선언 순서)
  })

  /** 재생기 시각이 영상 끝을 넘었나 — 끝난 영상에 play()를 부르면 브라우저가 0초로 되감아 첫 프레임이 깜박인다 */
  const pastEnd = (v: HTMLVideoElement) => {
    const end = Number.isFinite(v.duration) ? v.duration : Infinity
    return clock.current.t >= end - SYNC_TOLERANCE_S
  }

  /** 영상 끝을 넘는 시각(비교 운전자가 더 오래 달린 경우)은 끝에 둔다 — 매 프레임 되감지 않게 */
  const sync = (v: HTMLVideoElement) => {
    const end = Number.isFinite(v.duration) ? v.duration : Infinity
    const target = Math.min(clock.current.t, end)
    if (Math.abs(v.currentTime - target) > SYNC_TOLERANCE_S) v.currentTime = target
    // 영상이 끝나 멈춘 뒤 재생기가 되감으면 다시 재생
    if (clock.current.playing && v.paused && !pastEnd(v)) play(v)
  }

  useEffect(() => {
    if (ref.current && !failed) sync(ref.current)
  }, [t, failed])

  useEffect(() => {
    const v = ref.current
    if (!v || failed) return
    v.playbackRate = rate
    if (playing && !pastEnd(v)) play(v)
    else v.pause()
  }, [playing, rate, failed])

  if (failed) {
    return (
      <figure className="camera-video failed" data-testid="camera-video">
        <div className="camera-error" role="note">{tr('camera.error')}</div>
      </figure>
    )
  }
  return (
    <figure className="camera-video" data-testid="camera-video">
      <video
        ref={ref}
        src={src}
        muted
        playsInline
        preload="auto"
        style={{ imageRendering: 'pixelated' }}
        onLoadedMetadata={(e) => {
          // 메타데이터 전에는 시각을 옮길 수 없다 — 받은 뒤 지금 시계로 맞춘다
          const v = e.currentTarget
          v.playbackRate = clock.current.rate
          sync(v)
          if (clock.current.playing && !pastEnd(v)) play(v)
        }}
        onError={() => {
          setFailedSrc(src)
          onError?.()
        }}
      />
      <figcaption>{tr('camera.caption')}</figcaption>
    </figure>
  )
}

/** 자동 재생이 막혀도(브라우저 정책) 시간 맞춤(멈춘 화면)은 계속되므로 실패는 삼킨다 */
function play(v: HTMLVideoElement) {
  void v.play()?.catch(() => undefined)
}
