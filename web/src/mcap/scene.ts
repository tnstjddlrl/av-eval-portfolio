// 에피소드(재생 기록)와 지도를 Foxglove 스키마 모양의 MCAP 메시지로 바꾼다 (결정 기록 0009).
// 결과 파일의 프레임 형식을 업계 형식으로 옮긴 것일 뿐, 새 데이터를 만들지 않는다(설계 5.1 "프레임 형식 하나").
import { poseAt } from '../data/pose'
import type { EpisodeJson, MapJson } from '../data/types'

export type SchemaName = 'foxglove.FrameTransform' | 'foxglove.SceneUpdate' | 'foxglove.Log' | 'avp.EgoState'

export interface McapMessage {
  topic: string
  schema: SchemaName
  /** 기록 시작부터의 나노초 */
  logTime: bigint
  data: Record<string, unknown>
}

/** /ego_state 메시지(Foxglove Plot 패널용) — Foxglove 표준 스키마에 없는 우리 형식 */
export const EGO_STATE_SCHEMA = {
  title: 'avp.EgoState',
  description: '내 차 상태: 시각(초), 속도(km/h), 실제 적용된 조향·가속/제동(-1..1)',
  type: 'object',
  properties: {
    t: { type: 'number' },
    speed_kmh: { type: 'number' },
    steer: { type: 'number' },
    throttle: { type: 'number' },
  },
  required: ['t', 'speed_kmh', 'steer', 'throttle'],
}

/** 같은 시각이면 이 순서로 */
const TOPIC_ORDER = ['/map', '/tf', '/scene', '/plan', '/ego_state', '/result']

type Color = { r: number; g: number; b: number; a: number }
const hex = (h: string): Color => ({
  r: parseInt(h.slice(1, 3), 16) / 255,
  g: parseInt(h.slice(3, 5), 16) / 255,
  b: parseInt(h.slice(5, 7), 16) / 255,
  a: 1,
})
const EGO_COLOR = hex('#1f5fbf')
// 종류 코드: 0 차량, 1 보행자, 2 자전거, 3 정지 물체. 보행자·물체는 사이트 재생 화면(--person, --object)과 같은 색,
// 차량은 Foxglove의 흰 차선 위에서 보이도록 회색(사이트의 --vehicle은 거의 흰색)
const KIND_COLOR: Color[] = [{ r: 0.55, g: 0.55, b: 0.53, a: 1 }, hex('#0b4f4a'), hex('#0b4f4a'), hex('#3f3f3a')]
const KIND_HEIGHT = [1.5, 1.7, 1.7, 0.8]
const LINE_COLOR: Record<string, Color> = {
  solid: { r: 1, g: 1, b: 1, a: 1 },
  edge: { r: 1, g: 1, b: 1, a: 1 },
  broken: { r: 0.85, g: 0.85, b: 0.83, a: 1 },
}

const nanos = (t: number) => BigInt(Math.round(t * 1e9))
const stamp = (t: number) => {
  const n = nanos(t)
  return { sec: Number(n / 1_000_000_000n), nsec: Number(n % 1_000_000_000n) }
}
const ZERO = { sec: 0, nsec: 0 }
const IDENTITY = { position: { x: 0, y: 0, z: 0 }, orientation: { x: 0, y: 0, z: 0, w: 1 } }
/** 평면 진행 방향(라디안) → z축 회전 쿼터니언 */
const yaw = (h: number) => ({ x: 0, y: 0, z: Math.sin(h / 2), w: Math.cos(h / 2) })

function entity(id: string, t: number, parts: Record<string, unknown[]>) {
  return {
    timestamp: stamp(t), frame_id: 'map', id, lifetime: ZERO, frame_locked: false, metadata: [],
    arrows: [], cubes: [], spheres: [], cylinders: [], lines: [], triangles: [], texts: [], models: [],
    ...parts,
  }
}

function cube(x: number, y: number, h: number, length: number, width: number, height: number, color: Color) {
  return {
    pose: { position: { x, y, z: height / 2 }, orientation: yaw(h) },
    size: { x: length, y: width, z: height },
    color,
  }
}

function lineStrip(pts: [number, number][], color: Color, z: number) {
  return {
    type: 0, // LINE_STRIP
    pose: IDENTITY, thickness: 0.15, scale_invariant: false,
    points: pts.map(([x, y]) => ({ x, y, z })),
    color, colors: [], indices: [],
  }
}

export function episodeMessages(
  ep: EpisodeJson,
  map: MapJson,
  info: { sceneId: string; driverLabel: string; outcomeText: string },
): McapMessage[] {
  const out: McapMessage[] = []
  const { t: ts, ego, plan } = ep.frames
  let planShown = false // 계획을 한 번이라도 보냈으면, 계획이 없는 프레임에 빈 계획을 보내 직전 계획을 지운다
  out.push({
    topic: '/map', schema: 'foxglove.SceneUpdate', logTime: 0n,
    data: {
      deletions: [],
      entities: [entity('map', 0, { lines: map.lines.map((l) => lineStrip(l.pts, LINE_COLOR[l.kind] ?? LINE_COLOR.edge, 0.02)) })],
    },
  })
  ts.forEach((t, i) => {
    const [x, y, h, v, steer, throttle] = ego[i]
    const logTime = nanos(t)
    out.push({
      topic: '/tf', schema: 'foxglove.FrameTransform', logTime,
      data: { timestamp: stamp(t), parent_frame_id: 'map', child_frame_id: 'ego', translation: { x, y, z: 0 }, rotation: yaw(h) },
    })
    // 주변 물체는 재생 화면과 같은 보간(공개용 사본은 2.5Hz로 솎여 있음)
    const others = poseAt(ep, t).others
    out.push({
      topic: '/scene', schema: 'foxglove.SceneUpdate', logTime,
      data: {
        deletions: [],
        entities: [
          entity('ego', t, { cubes: [cube(x, y, h, 4.6, 1.9, 1.5, EGO_COLOR)] }),
          entity('others', t, {
            cubes: others.map((o) => cube(o.x, o.y, o.heading, o.length, o.width, KIND_HEIGHT[o.kind] ?? 1.5, KIND_COLOR[o.kind] ?? KIND_COLOR[0])),
          }),
        ],
      },
    })
    const p = plan[i]
    const hasPlan = !!p && p.length >= 2
    // Foxglove 엔티티는 lifetime 0이면 바뀔 때까지 남는다 → 계획이 끊긴 프레임(마지막 프레임 등)은 빈 계획으로 교체
    // (재생 화면은 그 프레임에 계획을 그리지 않는다). 계획이 아예 없는 운전자(참고선)는 /plan 자체가 없다.
    if (hasPlan || planShown) {
      out.push({
        topic: '/plan', schema: 'foxglove.SceneUpdate', logTime,
        data: { deletions: [], entities: [entity('plan', t, { lines: hasPlan ? [lineStrip(p!, EGO_COLOR, 0.1)] : [] })] },
      })
      planShown = true
    }
    out.push({ topic: '/ego_state', schema: 'avp.EgoState', logTime, data: { t, speed_kmh: v * 3.6, steer, throttle } })
  })
  const tEnd = ts[ts.length - 1] ?? 0
  out.push({
    topic: '/result', schema: 'foxglove.Log', logTime: nanos(tEnd),
    data: {
      timestamp: stamp(tEnd), level: ep.outcome === 'arrived' ? 2 : 3, message: info.outcomeText,
      name: `${info.sceneId} · ${info.driverLabel}`, file: '', line: 0,
    },
  })
  const order = (m: McapMessage) => TOPIC_ORDER.indexOf(m.topic)
  return out.sort((a, b) => (a.logTime < b.logTime ? -1 : a.logTime > b.logTime ? 1 : order(a) - order(b)))
}

export interface McapMetadata {
  name: string
  entries: Record<string, string>
}

/** MCAP 메타데이터: 어느 기록(버전·커밋)에서 나왔는지, 실제 장면이면 nuScenes 출처·라이선스(CC BY-NC-SA는 표기를 요구). */
export function episodeMetadata(ep: EpisodeJson): McapMetadata[] {
  const m = ep.meta
  const out: McapMetadata[] = [{
    name: 'avp',
    entries: {
      scene_id: m.scene_id, split: m.split, driver: m.driver, driver_version: m.driver_version,
      code_commit: m.code_commit, metadrive_version: m.metadrive_version, outcome: ep.outcome,
      site: 'https://av-eval-portfolio.vercel.app',
    },
  }]
  if (m.density === 'real') {
    out.push({
      name: 'nuscenes-license',
      entries: {
        source: 'nuScenes (Motional AD Inc.)',
        source_scene: m.source_scene ?? '',
        location: m.location ?? '',
        license: 'CC BY-NC-SA 4.0',
        license_url: 'https://creativecommons.org/licenses/by-nc-sa/4.0/',
        terms_url: 'https://www.nuscenes.org/terms-of-use',
        notice: '이 파일은 nuScenes를 가공한 것이며 같은 라이선스를 따릅니다. Motional은 이 파일을 후원하거나 승인하지 않았습니다.',
      },
    })
  }
  return out
}
