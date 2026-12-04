import { commitLink, datasetLabel, groupLineage, modelLabel, originLabel, runDate } from '../data/lineage'
import type { LineageJson } from '../data/types'

/** 성적표 한 줄(운전자·분할·교통량)의 출처: 그 숫자에 쓰인 실행마다 한 줄 (결정 기록 0010) */
export function LineagePanel({ lineage, driver, split, density }: {
  lineage: LineageJson | null
  driver: string
  split: string
  density: string
}) {
  const rows = lineage ? groupLineage(lineage, driver, split, density) : []
  if (!rows.length) {
    return <p className="note">{lineage ? '이 줄의 계보 정보 없음' : '계보 정보 없음(원장 없이 만든 공개 묶음)'}</p>
  }
  return (
    <div className="lineage">
      <p><strong>이 숫자의 출처</strong></p>
      <ul>
        {rows.map(({ run, episodes, sceneSet, dataset }) => {
          const c = commitLink(run.code_commit)
          return (
            <li key={run.id}>
              실행 #{run.id} · {episodes}개 장면 · {run.driver} {run.driver_version} · 코드{' '}
              {c.href ? <a href={c.href}>{c.label}</a> : c.label}
              {c.dirty && ' (작업 중 변경 포함)'} · MetaDrive {run.metadrive_version}
              {modelLabel(run) && ` · ${modelLabel(run)}`}
              {sceneSet && ` · ${sceneSet.description}`}
              {dataset && ` · 데이터 ${datasetLabel(dataset)}`} · {runDate(run)} · {originLabel(run.origin)}
            </li>
          )
        })}
      </ul>
    </div>
  )
}
