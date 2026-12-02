// 3D 재생 화면의 계산 (three.js 없이 시험할 수 있게 분리)
import type { Pose } from '../data/pose'
import type { EpisodeJson } from '../data/types'

/**
 * 주변 물체 버퍼 크기: 재생 중 한 화면에 동시에 그려질 수 있는 물체 수의 최댓값(최소 1).
 * poseAt은 앞뒤 기록 프레임 사이를 보간하며 두 프레임의 물체를 합쳐 그리므로, 이웃한 기록 프레임 쌍의 id 합집합 크기로 잰다.
 * 처음에 이만큼 한 번 할당해 두면 물체 수가 바뀌어도 InstancedMesh를 새로 만들지 않는다(재생 중 멈춤 방지).
 */
export function maxOthers(ep: EpisodeJson): number {
  let best = 1
  let prev: Set<number> | null = null
  for (const rows of ep.frames.others) {
    if (rows === null) continue
    const ids = new Set(rows.map((r) => r[0]))
    let n = ids.size
    if (prev) for (const id of prev) if (!ids.has(id)) n++
    best = Math.max(best, n)
    prev = ids
  }
  return best
}

/** 따라가기 카메라가 진행 방향 앞을 더 보게 하는 비율 (보이는 폭 대비) */
export const LOOKAHEAD_FRAC = 0.2

/** 따라가기 카메라의 중심: 내 차에서 진행 방향으로 보이는 폭 × LOOKAHEAD_FRAC 만큼 앞 */
export function followTarget(pose: Pose, viewWidthM: number): { x: number; y: number } {
  const d = viewWidthM * LOOKAHEAD_FRAC
  return { x: pose.x + Math.cos(pose.heading) * d, y: pose.y + Math.sin(pose.heading) * d }
}
