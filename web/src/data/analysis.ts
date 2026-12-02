// AI 실패 분석 화면의 근거 표기·링크 (결정 기록 0011)
import type { AnalysisEvidence } from './types'

/** JSON Pointer에서 값 이름: 숫자가 아닌 마지막 조각(~1 → /, ~0 → ~) */
function valueName(pointer: string): string {
  const parts = pointer.split('/').slice(1).map((p) => p.replace(/~1/g, '/').replace(/~0/g, '~'))
  return [...parts].reverse().find((p) => !/^\d+$/.test(p)) ?? pointer
}

/** "<장면> · <시각>초 · <값 이름> = <값>" — 없는 부분은 뺀다 */
export function evidenceLabel(e: AnalysisEvidence): string {
  const where = [e.scene_id, e.t === null ? null : `${e.t}초`].filter((x): x is string => !!x)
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
