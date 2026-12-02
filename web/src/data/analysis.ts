// AI 실패 분석 화면의 근거 표기·링크 (결정 기록 0011)
import type { AnalysisEvidence, TraceCall } from './types'

/** JSON Pointer에서 값 이름: 숫자가 아닌 마지막 두 조각(front.gap_m, v1.outcome — ~1 → /, ~0 → ~) */
function valueName(pointer: string): string {
  const parts = pointer.split('/').slice(1).map((p) => p.replace(/~1/g, '/').replace(/~0/g, '~'))
  const named = parts.filter((p) => !/^\d+$/.test(p))
  return named.length ? named.slice(-2).join('.') : pointer
}

/** "<장면> · <다른 운전자> · <시각>초 · <값 이름> = <값>" — 없는 부분은 뺀다.
 *  근거가 분석 대상(groupDriver)과 다른 운전자의 값이면 그 운전자를 밝힌다(최종 검토 I1). */
export function evidenceLabel(e: AnalysisEvidence, groupDriver: string): string {
  const other = e.driver && e.driver !== groupDriver ? e.driver : null
  const where = [e.scene_id, other, e.t === null ? null : `${e.t}초`].filter((x): x is string => !!x)
  return [...where, `${valueName(e.pointer)} = ${e.value}`].join(' · ')
}

/** 공개된 장면이면 그 시각의 재생 화면 링크, 아니면 null(개발용 실제 장면은 재생을 공개하지 않음) */
export function evidenceHref(e: AnalysisEvidence, publicScenes: Set<string>): string | null {
  if (!e.scene_id || !publicScenes.has(e.scene_id)) return null
  const q = new URLSearchParams()
  if (e.driver) q.set('driver', e.driver)
  if (e.t !== null) q.set('t', String(e.t))
  const qs = q.toString()
  return `/scenes/${encodeURIComponent(e.scene_id)}${qs ? `?${qs}` : ''}`
}

/** 실행한 호출과, 한도를 넘어 실행하지 않고 거절한 호출 수 */
export function traceCounts(trace: TraceCall[]): { run: number; refused: number } {
  const refused = trace.filter((c) => c.refused).length
  return { run: trace.length - refused, refused }
}
