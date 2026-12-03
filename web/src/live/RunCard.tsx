// 실행 카드: 미니 지도, 속도·진행률·상태·목표 속도, 건너뛴 프레임, 명령 버튼
import { useState } from 'react'
import { t } from '../i18n'
import { SPEED_MAX_KMH, SPEED_MIN_KMH, type CommandMsg } from './protocol'
import { MiniMap } from './MiniMap'
import { runStateLabel } from './labels'
import { fill, type RunView } from './state'

interface Props {
  run: RunView
  selected: boolean
  canSend: boolean
  onSelect: () => void
  send?: (c: Omit<CommandMsg, 'type' | 'id'>) => string
}

export function RunCard({ run, selected, canSend, onSelect, send }: Props) {
  const [speed, setSpeed] = useState('30')
  const n = run.run + 1
  const ego = run.frames.ego[run.frames.ego.length - 1]
  const st = runStateLabel(run)
  const enabled = canSend && !run.outcome && !!send
  const sendSpeed = () => {
    const v = Number(speed)
    if (speed.trim() === '' || !Number.isFinite(v)) return
    send?.({ run: run.run, name: 'set_speed', value: v })
  }
  return (
    <article className={selected ? 'run-card selected' : 'run-card'} aria-label={`실행 #${n} ${run.scene_id}`}>
      <button type="button" className="run-pick" aria-pressed={selected} onClick={onSelect} title={t('live.selected')}>
        <MiniMap run={run} />
        <span className="run-title">
          <b>#{n}</b> {run.scene_id}
        </span>
      </button>
      <p className="run-reason">{run.reason}</p>
      {ego ? (
        <dl className="run-stats">
          <div>
            <dt className="visually-hidden">속도</dt>
            <dd className="run-speed">{fill('live.speed', { v: Math.round(ego[3] * 3.6) })}</dd>
          </div>
          <div>
            <dt className="visually-hidden">진행률</dt>
            <dd>{fill('live.progress', { p: Math.round(run.progress * 100) })}</dd>
          </div>
          <div>
            <dt className="visually-hidden">상태</dt>
            <dd className={`run-state ${st.tone}`}>{st.text}</dd>
          </div>
          {run.vTargetKmh !== null && (
            <div>
              <dt className="visually-hidden">목표 속도</dt>
              <dd>{fill('live.target', { v: Math.round(run.vTargetKmh) })}</dd>
            </div>
          )}
        </dl>
      ) : (
        <p className="run-waiting">{t('live.waiting')}</p>
      )}
      {run.skipped > 0 && <p className="run-skipped">{fill('live.skipped', { n: run.skipped })}</p>}
      <div className="run-cmds">
        <button type="button" disabled={!enabled} onClick={() => send?.({ run: run.run, name: 'stop' })}>
          {t('live.stop')}
        </button>
        <button type="button" disabled={!enabled} onClick={() => send?.({ run: run.run, name: 'resume' })}>
          {t('live.resume')}
        </button>
        <label className="run-speed-input">
          {t('live.speedLabel')}
          <input
            type="number"
            inputMode="numeric"
            min={SPEED_MIN_KMH}
            max={SPEED_MAX_KMH}
            step={1}
            value={speed}
            disabled={!enabled}
            onChange={(e) => setSpeed(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendSpeed()}
          />
        </label>
        <button type="button" disabled={!enabled} onClick={sendSpeed}>
          {t('live.setSpeed')}
        </button>
      </div>
    </article>
  )
}
