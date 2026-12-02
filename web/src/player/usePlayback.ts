import { useCallback, useEffect, useRef, useState } from 'react'

export type Rate = 0.5 | 1 | 2 | 4

/** 재생 시각 하나로 3D·시간 막대·그래프를 함께 움직인다. rAF 타임스탬프로 경과 시간을 잰다. */
export function usePlayback(duration: number, initialT = 0) {
  const [t, setT] = useState(() => Math.min(Math.max(initialT, 0), duration))
  const [playing, setPlaying] = useState(false)
  const [rate, setRate] = useState<Rate>(1)
  const tRef = useRef(t)
  tRef.current = t

  useEffect(() => {
    if (!playing) return
    let last: number | null = null
    let id = 0
    const tick = (ts: number) => {
      if (last !== null) {
        const next = tRef.current + ((ts - last) / 1000) * rate
        if (next >= duration) {
          tRef.current = duration
          setT(duration)
          setPlaying(false)
          return
        }
        tRef.current = next
        setT(next)
      }
      last = ts
      id = requestAnimationFrame(tick)
    }
    id = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(id)
  }, [playing, rate, duration])

  const play = useCallback(() => {
    if (tRef.current >= duration) {
      tRef.current = 0
      setT(0)
    }
    setPlaying(true)
  }, [duration])
  const pause = useCallback(() => setPlaying(false), [])
  const seek = useCallback(
    (x: number) => {
      const c = Math.min(Math.max(x, 0), duration)
      tRef.current = c
      setT(c)
    },
    [duration],
  )
  return { t, playing, rate, play, pause, seek, setRate }
}
