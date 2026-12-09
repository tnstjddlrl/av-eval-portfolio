import { Link } from 'react-router-dom'
import failuresText from '../content/ko/failures.md?raw'
import { BLOCK_LABEL, DRIVER_ORDER } from '../data/labels'
import { loadAnalysis, loadIndex, loadScorecard } from '../data/load'
import type { IndexJson, ScorecardJson } from '../data/types'
import { useData } from '../data/useData'
import { t } from '../i18n'
import { Markdown } from '../ui/Markdown'
import { NuScenesSourceLine } from '../ui/Attribution'
import { Status } from '../ui/Status'
import { AgentAnalyses } from './AgentAnalyses'

function analyse(index: IndexJson) {
  const names = index.drivers.map((d) => d.name)
  const driver = DRIVER_ORDER.find((d) => names.includes(d) && d !== 'reference' && d !== 'human') ?? names[0]
  const label = index.drivers.find((d) => d.name === driver)?.label ?? driver
  // 유형 × 위치(MetaDrive 블록) 표는 자체 생성 지도만 — 실제 장면은 아래 따로
  const pg = index.scenes.filter((s) => s.density !== 'real')
  const dev = pg.filter((s) => s.split === 'dev' && s.results[driver]?.failure)
  const kinds = new Map<string, Map<string, number>>()
  const examples = new Map<string, string[]>()
  for (const s of [...dev].sort((a, b) => a.seed - b.seed || a.scene_id.localeCompare(b.scene_id))) {
    const f = s.results[driver]!.failure!
    const row = kinds.get(f.kind) ?? new Map<string, number>()
    const block = f.block ?? '?'
    row.set(block, (row.get(block) ?? 0) + 1)
    kinds.set(f.kind, row)
    const ex = examples.get(f.kind) ?? []
    if (ex.length < 3) ex.push(s.scene_id)
    examples.set(f.kind, ex)
  }
  const blocks = [...new Set([...kinds.values()].flatMap((r) => [...r.keys()]))].sort()
  const total = (r: Map<string, number>) => [...r.values()].reduce((a, b) => a + b, 0)
  const rows = [...kinds.entries()].sort((a, b) => total(b[1]) - total(a[1]))
  return { driver, label, n: pg.filter((s) => s.split === 'dev' && s.results[driver]).length, rows, blocks, examples, total }
}

function BlockedNote({ sc }: { sc: ScorecardJson }) {
  const dev = sc.map_blocked?.dev
  if (!dev) return null
  return (
    <p className="note map-blocked">
      개발용 지도 {dev.maps}개({dev.scenes}장면)는 램프의 실선이 경로의 한 도로 조각을 비스듬히 가로질러 차가 실선에
      닿지 않고 지날 틈이 없고, 이 장면들에서는 참고선·v1·v2 모두 한 번도 도착하지 못했습니다. 그 지점의 실선 침범은 아래 표에서
      &lsquo;지도 결함&rsquo;으로 따로 셉니다.
    </p>
  )
}

/** 실제 도로 장면(nuScenes) 개발용 실패 유형 수: 행 = 유형, 열 = 운전자 */
function RealFailures({ sc, labels }: { sc: ScorecardJson; labels: Record<string, string> }) {
  const fk = sc.real?.failure_kinds
  if (!fk || !Object.keys(fk).length) return null
  const drivers = DRIVER_ORDER.filter((d) => fk[d])
  const kinds = [...new Set(drivers.flatMap((d) => Object.keys(fk[d])))]
  const sum = (k: string) => drivers.reduce((a, d) => a + (fk[d][k] ?? 0), 0)
  kinds.sort((a, b) => sum(b) - sum(a) || a.localeCompare(b))
  return (
    <section>
      <h2>{t('failures.realTitle')}</h2>
      <p className="note">{t('failures.realNote')}</p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>실패 유형</th>
              {drivers.map((d) => (
                <th key={d}>{labels[d] ?? d}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {kinds.map((k) => (
              <tr key={k}>
                <th scope="row">{k}</th>
                {drivers.map((d) => (
                  <td key={d}>{fk[d][k] ?? ''}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <NuScenesSourceLine />
    </section>
  )
}

export default function Failures() {
  // AI 분석은 선택: 깨졌거나 못 받아도 화면 전체를 오류로 만들지 않는다
  const state = useData(() => Promise.all([loadIndex(), loadScorecard(), loadAnalysis().catch(() => 'error' as const)]), [])
  return (
    <Status state={state}>
      {([index, sc, analysis]) => {
        const { driver, label, n, rows, blocks, examples, total } = analyse(index)
        return (
          <>
            <h1>{t('failures.title')}</h1>
            <p className="note">{t('failures.devOnly')}</p>
            <BlockedNote sc={sc} />
            <h2>
              {label} · 개발용 {n}장면 중 실패 {rows.reduce((a, [, r]) => a + total(r), 0)}장면 — 유형 × 위치
            </h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>실패 유형</th>
                    <th>합계</th>
                    {blocks.map((b) => (
                      <th key={b}>{BLOCK_LABEL[b] ?? b}</th>
                    ))}
                    <th>대표 장면 (시드 순)</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map(([kind, r]) => (
                    <tr key={kind}>
                      <th scope="row">{kind}</th>
                      <td>{total(r)}</td>
                      {blocks.map((b) => (
                        <td key={b}>{r.get(b) ?? ''}</td>
                      ))}
                      <td>
                        {(examples.get(kind) ?? []).map((sid) => (
                          <Link key={sid} to={`/scenes/${sid}?driver=${driver}`} className="ex-link">
                            {sid}
                          </Link>
                        ))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <RealFailures sc={sc} labels={Object.fromEntries(index.drivers.map((d) => [d.name, d.label]))} />
            <AgentAnalyses
              analysis={analysis}
              scenes={new Set(index.scenes.map((x) => x.scene_id))}
              labels={Object.fromEntries(index.drivers.map((d) => [d.name, d.label]))}
            />
            <section className="about">
              <Markdown source={failuresText} />
            </section>
          </>
        )
      }}
    </Status>
  )
}
