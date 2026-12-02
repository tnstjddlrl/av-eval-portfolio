import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { DENSITY_LABEL, DRIVER_ORDER, isFailure, LOCATION_LABEL, OUTCOME_LABEL, pct, SPLIT_LABEL, TEST_BADGE } from '../data/labels'
import { loadIndex } from '../data/load'
import type { Outcome } from '../data/types'
import { useData } from '../data/useData'
import { t } from '../i18n'
import { Status } from '../ui/Status'

export default function Scenes() {
  const state = useData(loadIndex, [])
  const [split, setSplit] = useState('all')
  const [density, setDensity] = useState('all')
  const [outcome, setOutcome] = useState('all')
  return (
    <Status state={state}>
      {(index) => (
        <SceneList index={index} filters={{ split, density, outcome }} set={{ setSplit, setDensity, setOutcome }} />
      )}
    </Status>
  )
}

function SceneList({
  index,
  filters,
  set,
}: {
  index: Awaited<ReturnType<typeof loadIndex>>
  filters: { split: string; density: string; outcome: string }
  set: { setSplit: (v: string) => void; setDensity: (v: string) => void; setOutcome: (v: string) => void }
}) {
  const names = index.drivers.map((d) => d.name)
  const driver = DRIVER_ORDER.find((d) => d !== 'reference' && d !== 'human' && names.includes(d)) ?? names[0]
  const hasReal = index.scenes.some((s) => s.density === 'real')
  const rows = useMemo(
    () =>
      index.scenes.filter(
        (s) =>
          (filters.split === 'all' || s.split === filters.split) &&
          (filters.density === 'all' || s.density === filters.density) &&
          (filters.outcome === 'all' || s.results[driver]?.outcome === filters.outcome ||
            s.results[driver]?.failure?.kind === filters.outcome),
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [index, filters.split, filters.density, filters.outcome, driver],
  )
  const kinds = [...new Set(index.scenes.map((s) => s.results[driver]?.failure?.kind).filter(Boolean) as string[])].sort()
  const clipSet = new Set(index.clips.map((c) => `${c.driver}/${c.scene_id}`))
  return (
    <>
      <h1>{t('scenes.title')}</h1>
      <div className="filters">
        <label>
          분할
          <select value={filters.split} onChange={(e) => set.setSplit(e.target.value)}>
            <option value="all">전체</option>
            <option value="test">{SPLIT_LABEL.test}</option>
            <option value="dev">{SPLIT_LABEL.dev}</option>
          </select>
        </label>
        <label>
          교통량
          <select value={filters.density} onChange={(e) => set.setDensity(e.target.value)}>
            <option value="all">전체</option>
            {(['low', 'mid', 'high'] as const).map((d) => (
              <option key={d} value={d}>{DENSITY_LABEL[d]}</option>
            ))}
            {hasReal && <option value="real">{DENSITY_LABEL.real}</option>}
          </select>
        </label>
        <label>
          {driver} 결과
          <select value={filters.outcome} onChange={(e) => set.setOutcome(e.target.value)}>
            <option value="all">전체</option>
            {(Object.keys(OUTCOME_LABEL) as Outcome[]).map((o) => (
              <option key={o} value={o}>{OUTCOME_LABEL[o]}</option>
            ))}
            {kinds.map((k) => (
              <option key={k} value={k}>실패 유형: {k}</option>
            ))}
          </select>
        </label>
        <span className="count">{rows.length}개 장면</span>
      </div>
      <ul className="scene-list">
        {rows.map((s) => {
          const d = s.results[driver] ? driver : (DRIVER_ORDER.find((x) => s.results[x]) ?? driver)
          const r = s.results[d]
          return (
            <li key={s.scene_id}>
              <Link to={`/scenes/${s.scene_id}?driver=${d}`}>{s.scene_id}</Link>
              <span>
                {SPLIT_LABEL[s.split]} ·{' '}
                {s.density === 'real'
                  ? `${DENSITY_LABEL.real} · ${LOCATION_LABEL[s.location ?? ''] ?? s.location ?? ''}`
                  : `교통량 ${DENSITY_LABEL[s.density]}`}
              </span>
              {r && (
                <span className={isFailure(r.outcome) ? 'bad' : 'ok'}>
                  {isFailure(r.outcome) ? '✕' : '✓'} {d} {r.failure?.kind ?? OUTCOME_LABEL[r.outcome]} · 완주 {pct(r.route_completion, 0)}
                </span>
              )}
              {clipSet.has(`${d}/${s.scene_id}`) && <span className="has-clip">MetaDrive 영상</span>}
              {s.split === 'test' && <span className="test-badge">{TEST_BADGE}</span>}
            </li>
          )
        })}
      </ul>
    </>
  )
}
