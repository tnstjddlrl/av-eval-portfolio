// 계보(실행·데이터 원장 요약) 표시 도우미 — 결정 기록 0010
import type { LineageDataset, LineageJson, LineageRun, LineageSceneSet } from './types'

export const REPO_URL = 'https://github.com/tnstjddlrl/av-eval-portfolio'

/** 코드 커밋 → GitHub 링크. -dirty면 기준 커밋에 링크하고 표시, 커밋이 아닌 값(픽스처 등)은 링크 없음 */
export function commitLink(commit: string): { href: string | null; label: string; dirty: boolean } {
  const dirty = commit.endsWith('-dirty')
  const base = dirty ? commit.slice(0, -'-dirty'.length) : commit
  const href = /^[0-9a-f]{7,40}$/.test(base) ? `${REPO_URL}/commit/${base}` : null
  return { href, label: base, dirty }
}

export const originLabel = (origin: LineageRun['origin']) =>
  origin === 'recorded' ? '실행 기록' : '결과 파일 정보로 재구성(원장 도입 전)'

export function datasetLabel(ds: LineageDataset): string {
  if (ds.kind === 'metadrive-pg') return `MetaDrive ${ds.version} 합성 지도`
  const rule = typeof ds.detail.rule === 'string' && ds.detail.rule ? ` · ${ds.detail.rule}` : ''
  return `nuScenes ${ds.version}${rule}`
}

export interface LineageRow {
  run: LineageRun & { id: number }
  episodes: number
  sceneSet: LineageSceneSet | undefined
  dataset: LineageDataset | undefined
}

/** 성적표 그룹(운전자·분할·교통량)의 계보: 그 숫자에 쓰인 실행마다 한 줄 */
export function groupLineage(lin: LineageJson, driver: string, split: string, density: string): LineageRow[] {
  return (lin.groups[`${driver}|${split}|${density}`] ?? []).flatMap(({ run, episodes }) => {
    const r = lin.runs[String(run)]
    if (!r) return []
    return [{ run: { ...r, id: run }, episodes, sceneSet: lin.scene_sets[r.scene_set_id], dataset: lin.datasets[r.dataset_id] }]
  })
}

const KST_DATE = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit' })

/** 실행 날짜(한국 시각). 재구성한 실행은 실제 실행 시각을 모르므로 결과 파일 수정 시각임을 밝힌다 */
export function runDate(run: Pick<LineageRun, 'origin' | 'finished_at'>): string {
  const d = new Date(run.finished_at)
  const day = Number.isNaN(d.getTime()) ? run.finished_at.slice(0, 10) : KST_DATE.format(d)
  return run.origin === 'reconstructed' ? `${day} (파일 수정 시각)` : day
}

/** 학습 모델 운전자의 실행: 어떤 모델 파일·학습 데이터로 만든 숫자인지 (규칙 기반 운전자는 null) */
export function modelLabel(run: Pick<LineageRun, 'model' | 'train_data'>): string | null {
  if (!run.model) return null
  return run.train_data ? `모델 ${run.model} · 학습 데이터 ${run.train_data}` : `모델 ${run.model}`
}
