import { DENSITY_LABEL, DRIVER_ORDER, OUTCOME_LABEL, pct, REAL_OUT_OF_ROAD, REAL_TIMEOUT, SPLIT_LABEL } from '../data/labels'
import { loadIndex, loadScorecard } from '../data/load'
import type { Interval, RealSummary, ScoreGroup, Split } from '../data/types'
import { useData } from '../data/useData'
import { t } from '../i18n'
import { NuScenesSourceLine } from '../ui/Attribution'
import { Status } from '../ui/Status'

const iv = (x: Interval | undefined, f: (v: number) => string) =>
  x ? (
    <>
      {f(x.value)} <small>({f(x.lo)}~{f(x.hi)})</small>
    </>
  ) : (
    <span className="na">해당 없음</span>
  )
const num = (d: number) => (v: number) => v.toFixed(d)

function Table({ groups, labels, outOfRoad = OUTCOME_LABEL.out_of_road, timeout = OUTCOME_LABEL.timeout }: {
  groups: ScoreGroup[]
  labels: Record<string, string>
  outOfRoad?: string
  timeout?: string
}) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>운전자</th><th>교통량</th><th>n</th><th>충돌률</th><th>{outOfRoad}</th>
            <th>{OUTCOME_LABEL.arrived}</th><th>{timeout}</th><th>경로 완주율</th><th>평균 속도 km/h</th>
            <th>저크(95%) m/s³</th><th>계산 시간 ms</th>
          </tr>
        </thead>
        <tbody>
          {groups.map((g) => (
            <tr key={`${g.driver}-${g.density}`} className={g.density === 'all' ? 'total' : ''}>
              <th scope="row">{labels[g.driver] ?? g.driver}</th>
              <td>{DENSITY_LABEL[g.density]}</td>
              <td>{g.n}</td>
              <td>{iv(g.rates.crash, (v) => pct(v))}</td>
              <td>{iv(g.rates.out_of_road, (v) => pct(v))}</td>
              <td>{iv(g.rates.arrived, (v) => pct(v))}</td>
              <td>{iv(g.rates.timeout, (v) => pct(v))}</td>
              <td>{iv(g.means.route_completion, (v) => pct(v))}</td>
              <td>{iv(g.means.avg_speed_kmh, num(1))}</td>
              <td>{iv(g.means.p95_abs_jerk, num(1))}</td>
              <td>{iv(g.means.act_ms_mean, num(2))}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const order = (d: string) => (DRIVER_ORDER.indexOf(d) + 99) % 99

function RealSection({ split, groups, labels, real }: {
  split: Split
  groups: ScoreGroup[]
  labels: Record<string, string>
  real?: RealSummary
}) {
  if (!groups.length) return null
  const c = real?.splits[split]
  return (
    <section className="real-section">
      <h3>실제 도로 장면 (nuScenes · 기록 재생)</h3>
      <p className="note">{t('scorecard.realNote')}</p>
      {real && real.mode !== 'numbers' && (
        <p className="note">
          {real.mode === 'test' ? '시험용 실제 장면은 ' : '실제 장면은 '}
          <a href="/scenes">장면 목록</a>에서 재생하고 MCAP으로 받을 수 있습니다{real.mode === 'test' ? '(개발용은 숫자만).' : '.'}
        </p>
      )}
      {c && (
        <p className="note">
          포함 {c.included}장면 · 정지 장면 {c.excluded}개 제외 · 실제 운전자 기록 재생이 도착하지 못한 장면{' '}
          {c.human_not_arrived}개
        </p>
      )}
      <Table groups={[...groups].sort((a, b) => order(a.driver) - order(b.driver))} labels={labels}
        outOfRoad={REAL_OUT_OF_ROAD} timeout={REAL_TIMEOUT} />
      <NuScenesSourceLine />
    </section>
  )
}

export default function Scorecard() {
  const state = useData(() => Promise.all([loadScorecard(), loadIndex()]), [])
  return (
    <Status state={state}>
      {([sc, index]) => {
        const labels = Object.fromEntries(index.drivers.map((d) => [d.name, d.label]))
        const splits: Split[] = ['test', 'dev']
        return (
          <>
            <h1>{t('scorecard.title')}</h1>
            <p className="note">{t('scorecard.note')}</p>
            {splits.map((s) => {
              const groups = sc.groups.filter((g) => g.split === s && g.density !== 'real')
              const realGroups = sc.groups.filter((g) => g.split === s && g.density === 'real')
              if (!groups.length && !realGroups.length) return null
              return (
                <section key={s}>
                  <h2>
                    {SPLIT_LABEL[s]} 세트{s === 'test' ? ' — 튜닝·학습에 사용 안 함' : ' — 튜닝·실패 분석에 사용'}
                  </h2>
                  {groups.length > 0 && <Table groups={groups} labels={labels} />}
                  <RealSection split={s} groups={realGroups} labels={labels} real={sc.real} />
                </section>
              )
            })}
          </>
        )
      }}
    </Status>
  )
}
