// 관제 화면 표시용 문구 함수 (부품 파일과 나눠 둔다 — 빠른 새로고침은 부품만 내보내는 파일에서 동작)
import { t } from '../i18n'
import { outcomeLabel, type RunView } from './state'

/** 충돌 위험 표시는 이벤트 뒤 3초 동안 */
const RISK_SHOW_S = 3

export function runStateLabel(r: RunView): { text: string; tone: 'ok' | 'bad' | 'warn' | '' } {
  if (r.outcome) return { text: outcomeLabel(r.outcome), tone: r.outcome === 'arrived' ? 'ok' : 'bad' }
  const lastT = r.frames.t[r.frames.t.length - 1] ?? 0
  if (r.riskT !== null && lastT - r.riskT < RISK_SHOW_S && r.state === 'driving') return { text: t('live.risk'), tone: 'warn' }
  const key = r.state === 'stopping' ? 'live.state.stopping' : r.state === 'stopped' ? 'live.state.stopped' : r.state === 'ended' ? 'live.state.ended' : 'live.state.driving'
  return { text: t(key), tone: r.state === 'driving' ? '' : 'warn' }
}

const two = (n: number) => String(n).padStart(2, '0')

export function eventTime(at: number, mode: 'live' | 'recording'): string {
  if (mode === 'recording') return `${(at / 1000).toFixed(1)}초`
  const d = new Date(at)
  return `${two(d.getHours())}:${two(d.getMinutes())}:${two(d.getSeconds())}`
}

