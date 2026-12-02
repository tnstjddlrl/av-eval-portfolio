import { useMemo } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { DENSITY_LABEL, DRIVER_ORDER, isFailure, LOCATION_LABEL, OUTCOME_LABEL, pct, SPLIT_LABEL, TEST_BADGE } from '../data/labels'
import { loadIndex } from '../data/load'
import type { Outcome } from '../data/types'
import { useData } from '../data/useData'
import { t } from '../i18n'
import { Status } from '../ui/Status'

/** 한 번에 그리는 장면 수 (전체 700여 개를 한 번에 그리면 휴대폰에서 화면이 수만 px로 길어진다) */
const PAGE = 60
const SPLITS = ['all', 'test', 'dev']
const DENSITIES = ['all', 'low', 'mid', 'high', 'real']

export default function Scenes() {
  const state = useData(loadIndex, [])
  // 필터는 주소(?split=&density=&outcome=)에 둔다: 장면을 열었다가 뒤로 와도 그대로이고, 링크로 공유할 수 있다
  const [params, setParams] = useSearchParams()
  const pick = (k: string, allowed: string[]) => {
    const v = params.get(k) ?? 'all'
    return allowed.includes(v) ? v : 'all'
  }
  const split = pick('split', SPLITS)
  const density = pick('density', DENSITIES)
  const outcome = params.get('outcome') ?? 'all'
  const setter = (k: string) => (v: string) =>
    setParams((p) => {
      const n = new URLSearchParams(p)
      if (v === 'all') n.delete(k)
      else n.set(k, v)
      return n
    }, { replace: true })
  return (
    <Status state={state}>
      {(index) => (
        // 필터가 바뀌면 key가 바뀌어 다시 60개부터 보여 준다
        <SceneList key={`${split}|${density}|${outcome}`} index={index} filters={{ split, density, outcome }}
          set={{ setSplit: setter('split'), setDensity: setter('density'), setOutcome: setter('outcome') }}
          // 보이는 개수는 방문 기록 항목(state)에 둔다: 주소는 그대로이고, 장면을 열었다가 뒤로 와도 늘린 만큼 보인다.
          // 필터를 바꾸면 state 없이 주소를 바꾸므로 다시 60개부터.
          showMore={(n) => setParams(params, { replace: true, state: { shown: n } })} />
      )}
    </Status>
  )
}

function SceneList({
  index,
  filters,
  set,
  showMore,
}: {
  index: Awaited<ReturnType<typeof loadIndex>>
  filters: { split: string; density: string; outcome: string }
  set: { setSplit: (v: string) => void; setDensity: (v: string) => void; setOutcome: (v: string) => void }
  showMore: (shown: number) => void
}) {
  const saved = (useLocation().state as { shown?: unknown } | null)?.shown
  const shown = typeof saved === 'number' && saved > PAGE ? saved : PAGE
  const names = index.drivers.map((d) => d.name)
  const driver = DRIVER_ORDER.find((d) => d !== 'reference' && d !== 'human' && names.includes(d)) ?? names[0]
  const hasReal = index.scenes.some((s) => s.density === 'real')
  // 실제 장면이 없는 데이터에서 주소가 교통량=실제 도로면(선택지에 없음) 빈 목록 대신 전체로 본다
  const densityValue = filters.density === 'real' && !hasReal ? 'all' : filters.density
  const kinds = [...new Set(index.scenes.map((s) => s.results[driver]?.failure?.kind).filter(Boolean) as string[])].sort()
  // 주소의 결과 필터가 선택지에 없으면(오래된 링크 등) 전체로 본다
  const outcomeValue = filters.outcome === 'all' || Object.hasOwn(OUTCOME_LABEL, filters.outcome) || kinds.includes(filters.outcome)
    ? filters.outcome : 'all'
  const rows = useMemo(
    () =>
      index.scenes.filter(
        (s) =>
          (filters.split === 'all' || s.split === filters.split) &&
          (densityValue === 'all' || s.density === densityValue) &&
          (outcomeValue === 'all' || s.results[driver]?.outcome === outcomeValue ||
            s.results[driver]?.failure?.kind === outcomeValue),
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [index, filters.split, densityValue, outcomeValue, driver],
  )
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
          <select value={densityValue} onChange={(e) => set.setDensity(e.target.value)}>
            <option value="all">전체</option>
            {(['low', 'mid', 'high'] as const).map((d) => (
              <option key={d} value={d}>{DENSITY_LABEL[d]}</option>
            ))}
            {hasReal && <option value="real">{DENSITY_LABEL.real}</option>}
          </select>
        </label>
        <label>
          {driver} 결과
          <select value={outcomeValue} onChange={(e) => set.setOutcome(e.target.value)}>
            <option value="all">전체</option>
            {(Object.keys(OUTCOME_LABEL) as Outcome[]).map((o) => (
              <option key={o} value={o}>{OUTCOME_LABEL[o]}</option>
            ))}
            {kinds.map((k) => (
              <option key={k} value={k}>실패 유형: {k}</option>
            ))}
          </select>
        </label>
        <span className="count">{rows.length}개 장면 · {Math.min(shown, rows.length)}개 표시</span>
      </div>
      <ul className="scene-list">
        {rows.slice(0, shown).map((s) => {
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
      {rows.length > shown && (
        <button type="button" className="more" onClick={() => showMore(shown + PAGE)}>
          더 보기 (남은 {rows.length - shown}개)
        </button>
      )}
    </>
  )
}
