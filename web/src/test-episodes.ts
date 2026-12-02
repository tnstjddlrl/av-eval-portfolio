// 테스트 전용 작은 에피소드·지도 (프로덕션 코드에서 import하지 않음)
import type { AgentRow, EgoRow, EpisodeJson, MapJson } from './data/types'

function episode(t: number[], ego: EgoRow[], others: (AgentRow[] | null)[]): EpisodeJson {
  return {
    schema: 'avp.episode/1',
    meta: { scene_id: 't', split: 'dev', density: 'low', seed: 0, driver: 'v1', driver_version: 'x', dt: 0.1, metadrive_version: '0.4.3', code_commit: 'x' },
    outcome: 'arrived',
    metrics: { route_completion: 1 },
    frames: { t, ego, others, plan: t.map(() => null) },
  }
}
const ego = (x: number, h = 0, v = 10): EgoRow => [x, 0, h, v, 0, 0]

export const twoFrameEpisode = ({ x0, x1, dt }: { x0: number; x1: number; dt: number }) =>
  episode([0, dt], [ego(x0), ego(x1)], [[], []])
export const thinnedEpisode = () =>
  episode([0, 0.1, 0.2], [ego(0), ego(1), ego(2)], [[[1, 0, 0, 0, 4.5, 1.8, 5]], null, [[1, 2, 0, 0, 4.5, 1.8, 5]]])
export const appearingAgentEpisode = () => episode([0, 0.1], [ego(0), ego(1)], [[], [[7, 5, 0, 0, 4.5, 1.8, 5]]])
/** 실제 장면: 보행자(종류 코드 1)가 솎인 프레임을 사이에 두고 움직임 */
export const pedestrianEpisode = () =>
  episode([0, 0.1, 0.2], [ego(0), ego(1), ego(2)], [[[1, 0, 0, 0, 0.7, 0.7, 1, 1]], null, [[1, 2, 0, 0, 0.7, 0.7, 1, 1]]])
export const oneFrameEpisode = () => episode([0], [ego(3)], [[[2, 9, 0, 0, 4.5, 1.8, 5]]])
export const oneFrameNoOthersEpisode = () => episode([0], [ego(3)], [[]])
export const smallMap = (): MapJson => ({ schema: 'avp.map/1', lines: [{ kind: 'edge', pts: [[0, -1.75], [30, -1.75]] }] })

/** MCAP 테스트용 */
export const headingEpisode = (h: number) => episode([0, 0.1], [ego(0, h), ego(1, h)], [[], []])
export const crashEpisode = (): EpisodeJson => ({
  ...episode([0, 0.1], [ego(0), ego(1)], [[[1, 6, 0, 0, 4.5, 1.8, 0]], [[1, 6, 0, 0, 4.5, 1.8, 0]]]),
  outcome: 'crash_vehicle',
  failure: { kind: '앞차 추돌', block: 'S' },
})
export const planEpisode = (): EpisodeJson => {
  const ep = episode([0, 0.1, 0.2], [ego(0), ego(1), ego(2)], [[[1, 9, 3.5, 0, 4.5, 1.8, 5]], [[1, 9.5, 3.5, 0, 4.5, 1.8, 5]], []])
  return { ...ep, frames: { ...ep.frames, plan: [[[0, 0], [5, 0], [10, 0]], [[1, 0], [6, 0], [11, 0]], null] } }
}
/** 긴 에피소드: n프레임 × 주변 차 others대 (성능 시험) */
export function longEpisode(n: number, others: number): EpisodeJson {
  const t = Array.from({ length: n }, (_, i) => Math.round(i) / 10)
  const rows = (i: number): AgentRow[] => Array.from({ length: others }, (_, k) => [k, i + 10 * k, 3.5 * (k % 3), 0, 4.5, 1.85, 8])
  const ep = episode(t, t.map((_, i) => ego(i)), t.map((_, i) => rows(i)))
  return { ...ep, frames: { ...ep.frames, plan: t.map((_, i) => Array.from({ length: 20 }, (_, j) => [i + j, 0] as [number, number])) } }
}
