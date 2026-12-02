import type { AgentRow, EpisodeJson } from './types'

export interface Pose {
  x: number
  y: number
  heading: number
}
export interface AgentPose extends Pose {
  id: number
  length: number
  width: number
  /** 0 차량, 1 보행자, 2 자전거, 3 정지 물체 */
  kind: number
}

const TWO_PI = Math.PI * 2

/** 각도를 최단 방향으로 보간 (π 경계를 건널 때 반대로 돌지 않게). */
export function lerpAngle(a: number, b: number, u: number): number {
  let d = (b - a + Math.PI) % TWO_PI
  if (d < 0) d += TWO_PI
  return a + (d - Math.PI) * u
}

const lerp = (a: number, b: number, u: number) => a + (b - a) * u

/** 시각 t 이하인 마지막 프레임 번호 (이진 탐색). */
function frameBefore(ts: number[], t: number): number {
  let lo = 0
  let hi = ts.length - 1
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1
    if (ts[mid] <= t) lo = mid
    else hi = mid - 1
  }
  return lo
}

function agentPose(r: AgentRow): AgentPose {
  return { id: r[0], x: r[1], y: r[2], heading: r[3], length: r[4], width: r[5], kind: r[7] ?? 0 }
}

function interpolateOthers(ep: EpisodeJson, i: number, t: number): AgentPose[] {
  const { t: ts, others } = ep.frames
  // 솎인(null) 프레임은 건너뛰고 앞뒤의 가장 가까운 기록 프레임을 쓴다
  let a = i
  while (a >= 0 && others[a] === null) a--
  let b = Math.min(i + 1, ts.length - 1)
  while (b < ts.length && others[b] === null) b++
  const A = a >= 0 ? others[a]! : null
  const B = b < ts.length ? others[b]! : null
  if (!A && !B) return []
  if (!A) return B!.map(agentPose)
  if (!B || a === b) return A.map(agentPose)
  const span = ts[b] - ts[a]
  const u = span > 0 ? Math.min(1, Math.max(0, (t - ts[a]) / span)) : 0
  const byId = new Map(B.map((r) => [r[0], r]))
  const out: AgentPose[] = []
  for (const ra of A) {
    const rb = byId.get(ra[0])
    byId.delete(ra[0])
    if (!rb) {
      out.push(agentPose(ra))
      continue
    }
    out.push({
      id: ra[0], x: lerp(ra[1], rb[1], u), y: lerp(ra[2], rb[2], u), heading: lerpAngle(ra[3], rb[3], u),
      length: ra[4], width: ra[5], kind: ra[7] ?? 0,
    })
  }
  for (const rb of byId.values()) out.push(agentPose(rb))
  return out
}

/** 시각 t의 내 차·주변 차 위치 (10Hz 기록을 화면 프레임마다 보간). */
export function poseAt(ep: EpisodeJson, t: number) {
  const { t: ts, ego } = ep.frames
  const last = ts.length - 1
  const tc = Math.min(Math.max(t, ts[0]), ts[last])
  const i = frameBefore(ts, tc)
  const j = Math.min(i + 1, last)
  const span = ts[j] - ts[i]
  const u = span > 0 ? (tc - ts[i]) / span : 0
  const e0 = ego[i]
  const e1 = ego[j]
  return {
    ego: { x: lerp(e0[0], e1[0], u), y: lerp(e0[1], e1[1], u), heading: lerpAngle(e0[2], e1[2], u), speed: lerp(e0[3], e1[3], u) },
    others: interpolateOthers(ep, i, tc),
    frameIndex: u >= 1 ? j : i,
  }
}
