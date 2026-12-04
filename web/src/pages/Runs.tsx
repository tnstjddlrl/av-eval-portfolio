import { Link } from 'react-router-dom'
import runLedger from '../content/ko/run-ledger.md?raw'
import { commitLink, datasetLabel, modelLabel, originLabel, runDate } from '../data/lineage'
import { loadLineage } from '../data/load'
import { SPLIT_LABEL } from '../data/labels'
import { useData } from '../data/useData'
import { t } from '../i18n'
import { Markdown } from '../ui/Markdown'
import { Status } from '../ui/Status'

/** 실행 기록: 공개된 숫자에 쓰인 실행들 (원장 전체 이력은 로컬에서 `python -m avp ledger runs`) */
export default function Runs() {
  const state = useData(() => loadLineage(), [])
  return (
    <Status state={state}>
      {(lin) => (
        <>
          <h1>{t('runs.title')}</h1>
          <Markdown source={runLedger.split('\n\n')[0]} />
          {!lin ? (
            <p className="note">{t('runs.none')}</p>
          ) : (
            <>
              {lin.unrecorded > 0 && <p className="note map-blocked" role="note">원장에 기록되지 않은 결과 파일 {lin.unrecorded}개</p>}
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>#</th><th>날짜</th><th>운전자·버전</th><th>분할</th><th>장면 세트</th><th>코드</th><th>데이터</th><th>출처</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(lin.runs).sort(([a], [b]) => Number(a) - Number(b)).map(([id, r]) => {
                      const c = commitLink(r.code_commit)
                      const ss = lin.scene_sets[r.scene_set_id]
                      const ds = lin.datasets[r.dataset_id]
                      return (
                        <tr key={id}>
                          <th scope="row">{id}</th>
                          <td className="wrap">{runDate(r)}</td>
                          <td className="wrap">
                            {r.driver} {r.driver_version}
                            {modelLabel(r) && <small className="run-model"><br />{modelLabel(r)}</small>}
                          </td>
                          <td>{SPLIT_LABEL[ss?.split ?? 'dev'] ?? ss?.split}</td>
                          <td className="wrap">{ss?.description}</td>
                          <td>{c.href ? <a href={c.href}>{c.label}</a> : c.label}{c.dirty && ' (작업 중 변경 포함)'}</td>
                          <td className="wrap">{ds ? datasetLabel(ds) : ''}</td>
                          <td className="wrap">{originLabel(r.origin)}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}
          <p className="note"><Link to="/scorecard">성적표로</Link></p>
        </>
      )}
    </Status>
  )
}
