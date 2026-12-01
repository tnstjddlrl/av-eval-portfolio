import type { Outcome } from '../data/types'
import type { Rate } from './usePlayback'

const fmt = (s: number) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`
const RATES: Rate[] = [0.5, 1, 2, 4]

interface Props {
  duration: number
  t: number
  playing: boolean
  rate: Rate
  outcome: Outcome
  onSeek: (t: number) => void
  onPlay: () => void
  onPause: () => void
  onRate: (r: Rate) => void
}

export function Timeline({ duration, t, playing, rate, outcome, onSeek, onPlay, onPause, onRate }: Props) {
  const crashed = outcome !== 'arrived' && outcome !== 'timeout'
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
        {crashed && <span className="end-marker" title="이 시점에 장면이 끝남(충돌·이탈)">✕</span>}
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
