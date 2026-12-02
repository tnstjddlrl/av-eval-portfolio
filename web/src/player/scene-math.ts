// 3D 재생 화면의 계산 (three.js 없이 시험할 수 있게 분리)
import type { Pose } from '../data/pose'
import type { AgentRow, EpisodeJson } from '../data/types'

/**
 * 주변 물체 버퍼 크기: 재생 중 한 화면에 동시에 그려질 수 있는 물체 수의 최댓값(최소 1).
 * poseAt은 앞뒤 기록 프레임 사이에서 앞 프레임의 행을 모두 그리고 뒤 프레임에서 새로 나타난 id를 더하므로 그 수로 잰다
 * (같은 프레임에 같은 id가 두 번 나와도 두 번 센다). 기록 프레임 하나만 쓰는 순간(처음·끝)은 그 프레임의 행 수.
 * 처음에 이만큼 한 번 할당해 두면 물체 수가 바뀌어도 InstancedMesh를 새로 만들지 않는다(재생 중 멈춤 방지).
 */
export function maxOthers(ep: EpisodeJson): number {
  let best = 1
  let prev: AgentRow[] | null = null
  for (const rows of ep.frames.others) {
    if (rows === null) continue
    best = Math.max(best, rows.length)
    if (prev) {
      const before = new Set(prev.map((r) => r[0]))
      const appearing = new Set(rows.map((r) => r[0]).filter((id) => !before.has(id)))
      best = Math.max(best, prev.length + appearing.size)
    }
    prev = rows
  }
  return best
}

/** 상자 하나: 위치·크기 [x(앞), y(위), z(옆)] m, 차 기준 좌표 */
export interface Box {
  position: [number, number, number]
  size: [number, number, number]
}

/**
 * 내 차·비교 운전자 차의 모양: 몸체 + 앞쪽 1/4의 앞머리(진행 방향 표시).
 * 위에서 내려다보므로 앞머리를 몸체보다 조금 높게 해 윗면이 보이게 한다. height = 몸체 높이(겹칠 때 위에 그릴 차를 높게).
 */
export function carBoxes(height: number): [body: Box, nose: Box] {
  return [
    { position: [0, 0, 0], size: [4.6, height, 1.9] },
    { position: [1.75, 0.05, 0], size: [1.1, height + 0.05, 1.6] },
  ]
}

/** 따라가기 카메라가 진행 방향 앞을 더 보게 하는 비율 (진행 방향으로 보이는 길이 대비) */
export const LOOKAHEAD_FRAC = 0.2

/**
 * 따라가기 카메라의 중심: 내 차에서 진행 방향으로 (그 방향으로 보이는 길이 × LOOKAHEAD_FRAC)만큼 앞.
 * 보이는 길이는 화면 사각형을 진행 방향에 투영한 값(|cos|·폭 + |sin|·높이) — 폭 기준만 쓰면 위아래로 달릴 때
 * 16:9 화면에서 차가 뒤쪽 가장자리에 붙는다. 어느 방향이든 차는 뒤쪽 가장자리에서 보이는 길이의 30% 위치에 온다.
 */
export function followTarget(pose: Pose, viewWidthM: number, viewHeightM: number): { x: number; y: number } {
  const c = Math.cos(pose.heading)
  const s = Math.sin(pose.heading)
  const d = (Math.abs(c) * viewWidthM + Math.abs(s) * viewHeightM) * LOOKAHEAD_FRAC
  return { x: pose.x + c * d, y: pose.y + s * d }
}
