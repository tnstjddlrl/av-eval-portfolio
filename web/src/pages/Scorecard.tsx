import { DENSITY_LABEL, OUTCOME_LABEL, pct, SPLIT_LABEL } from '../data/labels'
import { loadIndex, loadScorecard } from '../data/load'
import type { Interval, ScoreGroup, Split } from '../data/types'
import { useData } from '../data/useData'
import { t } from '../i18n'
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

function Table({ groups, labels }: { groups: ScoreGroup[]; labels: Record<string, string> }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>운전자</th><th>교통량</th><th>n</th><th>충돌률</th><th>{OUTCOME_LABEL.out_of_road}</th>
            <th>{OUTCOME_LABEL.arrived}</th><th>{OUTCOME_LABEL.timeout}</th><th>경로 완주율</th><th>평균 속도 km/h</th>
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
              const groups = sc.groups.filter((g) => g.split === s)
              if (!groups.length) return null
              return (
                <section key={s}>
                  <h2>
                    {SPLIT_LABEL[s]} 세트{s === 'test' ? ' — 튜닝·학습에 사용 안 함' : ' — 튜닝·실패 분석에 사용'}
                  </h2>
                  <Table groups={groups} labels={labels} />
                </section>
              )
            })}
          </>
        )
      }}
    </Status>
  )
}
