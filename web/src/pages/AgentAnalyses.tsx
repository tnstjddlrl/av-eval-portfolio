import { Link } from 'react-router-dom'
import { evidenceHref, evidenceLabel, traceCounts } from '../data/analysis'
import { TOOL_LABEL } from '../data/labels'
import type { AnalysisClaim, AnalysisGroup, AnalysisSiteJson } from '../data/types'
import { NuScenesSourceLine } from '../ui/Attribution'

const SUITE = { pg: '합성 장면', real: '실제 도로 장면' } as const

function Edited() {
  return <span className="edited">본인 수정</span>
}

function Claim({ c, scenes, driver }: { c: AnalysisClaim; scenes: Set<string>; driver: string }) {
  const valid = c.evidence.filter((e) => e.ok)
  const dropped = c.evidence.length - valid.length
  return (
    <li className="claim">
      <p className="claim-head">
        <span className={`claim-kind kind-${c.kind === '관찰' ? 'obs' : c.kind === '원인 가설' ? 'cause' : 'fix'}`}>{c.kind}</span>
        <span className="note">확신 {c.confidence}</span>
        {c.edited && <Edited />}
      </p>
      <p className="claim-text">{c.text}</p>
      <ul className="evidence" aria-label="근거">
        {valid.map((e, i) => {
          const href = evidenceHref(e, scenes)
          const label = evidenceLabel(e, driver)
          return (
            <li key={`${e.call_id}${e.pointer}${i}`}>
              <span className="call-id">{e.call_id}</span>
              {href ? <Link to={href}>{label}</Link> : <span>{label}</span>}
              {e.note && <span className="note"> — {e.note}</span>}
            </li>
          )
        })}
        {dropped > 0 && <li className="note">가리킨 곳이 없어 무효가 된 근거 {dropped}개는 뺐습니다.</li>}
      </ul>
    </li>
  )
}

function Trace({ g }: { g: AnalysisGroup }) {
  const { run, refused } = traceCounts(g.trace)
  return (
    <details className="trace">
      <summary>
        도구 호출 기록 {run}회{refused > 0 && ` (한도를 넘어 거절 ${refused}회)`} · 추정 비용 ${g.usage.cost_usd_est.toFixed(2)}
      </summary>
      <ol>
        {g.trace.map((c) => (
          <li key={c.id}>
            <span className="call-id">{c.id}</span> {TOOL_LABEL[c.tool] ?? c.tool}
            {c.refused ? <span className="trace-error">거절(한도)</span> : c.is_error && <span className="trace-error">오류</span>} —{' '}
            {c.purpose}
            <details>
              <summary>입력·결과</summary>
              <pre>{JSON.stringify(c.input)}</pre>
              <pre>{JSON.stringify(c.output, null, 1)}</pre>
            </details>
          </li>
        ))}
      </ol>
    </details>
  )
}

function Group({ g, scenes, label }: { g: AnalysisGroup; scenes: Set<string>; label: string }) {
  return (
    <article className="analysis" aria-labelledby={`an-${g.id}`}>
      <h3 id={`an-${g.id}`}>
        {label} · {SUITE[g.suite]} · {g.kind} <span className="note">({g.n_scenes}장면)</span>
      </h3>
      <p className="verify-line">
        <span className="verified">AI 초안 → 본인 검증 {g.verified_at}</span>
        <span className="note">
          {g.model} · 코드 {g.code_commit}
        </span>
      </p>
      <p className="analysis-summary">
        {g.summary} {g.summary_edited && <Edited />}
      </p>
      <ol className="claims">
        {g.claims.map((c, i) => (
          <Claim key={i} c={c} scenes={scenes} driver={g.driver} />
        ))}
      </ol>
      {g.unknowns.length > 0 && (
        <>
          <h4>
            확인하지 못한 것 {g.unknowns_edited && <Edited />}
          </h4>
          <ul className="unknowns">
            {g.unknowns.map((u) => (
              <li key={u}>{u}</li>
            ))}
          </ul>
        </>
      )}
      <Trace g={g} />
      {g.suite === 'real' && <NuScenesSourceLine />}
    </article>
  )
}

/** 실패 분석 화면의 "AI 실패 분석 (본인 검증)" 절. 검증된 묶음이 없으면 아무것도 그리지 않는다. */
export function AgentAnalyses({
  analysis,
  scenes,
  labels,
}: {
  /** 'error' = 파일이 있지만 읽지 못함(깨짐·네트워크) — 화면의 나머지는 그대로 보여 준다 */
  analysis: AnalysisSiteJson | null | 'error'
  scenes: Set<string>
  labels: Record<string, string>
}) {
  if (analysis === 'error')
    return (
      <section className="agent-analyses">
        <h2>AI 실패 분석 (본인 검증)</h2>
        <p className="note">AI 분석 파일을 불러오지 못했습니다. 위 표와 아래 설명은 그대로 볼 수 있습니다.</p>
      </section>
    )
  if (!analysis || analysis.groups.length === 0) return null
  return (
    <section className="agent-analyses" aria-labelledby="agent-title">
      <h2 id="agent-title">AI 실패 분석 (본인 검증)</h2>
      <p className="note">
        Claude가 결과 파일을 도구로 조회해 쓴 초안 중, 본인이 근거를 확인하고 고친 것만 싣습니다. 근거 값은 모델이 쓴 숫자가
        아니라, 모델이 가리킨 호출 결과에서 코드가 꺼낸 값입니다. <Link to="/about#failure-agent">에이전트 설계 보기</Link>
      </p>
      {analysis.groups.map((g) => (
        <Group key={g.id} g={g} scenes={scenes} label={labels[g.driver] ?? g.driver} />
      ))}
    </section>
  )
}
