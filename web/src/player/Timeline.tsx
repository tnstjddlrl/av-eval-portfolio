import type { Outcome } from '../data/types'
import type { Rate } from './usePlayback'

const fmt = (s: number) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`
const RATES: Rate[] = [0.5, 1, 2, 4]

/** 운전자마다 장면이 끝난 시각과 결과 */
export interface EndMark {
  label: string
  t: number
  outcome: Outcome
  compare?: boolean
}

interface Props {
  duration: number
  t: number
  playing: boolean
  rate: Rate
  /** 끝 표식: 혼자 볼 때는 실패만(✕), 비교할 때는 운전자마다(도착 ✓·시간 초과 ⏱·실패 ✕) */
  ends: EndMark[]
  onSeek: (t: number) => void
  onPlay: () => void
  onPause: () => void
  onRate: (r: Rate) => void
}

const SYMBOL: Record<Outcome, string> = { arrived: '✓', timeout: '⏱', crash_vehicle: '✕', crash_object: '✕', out_of_road: '✕' }
const MEANING: Record<Outcome, string> = {
  arrived: '도착',
  timeout: '시간 초과',
  crash_vehicle: '충돌·이탈로 끝남',
  crash_object: '충돌·이탈로 끝남',
  out_of_road: '충돌·이탈로 끝남',
}

export function Timeline({ duration, t, playing, rate, ends, onSeek, onPlay, onPause, onRate }: Props) {
  const shown = ends.length > 1 ? ends : ends.filter((e) => e.outcome !== 'arrived' && e.outcome !== 'timeout')
  return (
    <div className="timeline">
      <button type="button" className="play" onClick={playing ? onPause : onPlay}>
        {playing ? '정지' : '재생'}
      </button>
      <div className="track">
        <input
          type="range"
          aria-label="재생 위치"
          min={0}
          max={duration}
          step={0.01}
          value={t}
          onChange={(e) => onSeek(Number(e.target.value))}
        />
        {shown.map((e) => (
          <span
            key={e.label}
            className={`end-marker${e.compare ? ' compare' : ''} ${e.outcome}`}
            data-testid="end-marker"
            data-label={e.label}
            style={{ left: `${duration > 0 ? Math.min(100, (e.t / duration) * 100) : 100}%` }}
            title={`${e.label}: ${e.t.toFixed(1)}초에 ${MEANING[e.outcome]}`}
          >
            {SYMBOL[e.outcome]}
          </span>
        ))}
      </div>
      <span className="time" data-testid="time" data-t={t.toFixed(3)}>
        {fmt(t)} / {fmt(duration)}
      </span>
      <select aria-label="재생 속도" value={rate} onChange={(e) => onRate(Number(e.target.value) as Rate)}>
        {RATES.map((r) => (
          <option key={r} value={r}>
            {r}배
          </option>
        ))}
      </select>
    </div>
  )
}
