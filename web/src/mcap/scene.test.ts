import { FrameTransform, Log, SceneUpdate } from '@foxglove/schemas/jsonschema'
import Ajv from 'ajv'
import { expect, test } from 'vitest'
import { crashEpisode, headingEpisode, pedestrianEpisode, planEpisode, smallMap, thinnedEpisode, twoFrameEpisode } from '../test-episodes'
import { EGO_STATE_SCHEMA, episodeMessages, episodeMetadata } from './scene'

const INFO = { sceneId: 't', driverLabel: 'v2', outcomeText: '도착' }
type Entity = { id: string; cubes: { pose: { position: { x: number } }; color: { r: number; g: number; b: number } }[] }
const entity = (data: Record<string, unknown>, id: string) => (data.entities as Entity[]).find((e) => e.id === id)!

test('프레임마다 /tf·/scene·/ego_state, 지도는 처음 한 번', () => {
  const msgs = episodeMessages(twoFrameEpisode({ x0: 0, x1: 10, dt: 0.1 }), smallMap(), INFO)
  const count = (topic: string) => msgs.filter((m) => m.topic === topic).length
  expect([count('/tf'), count('/scene'), count('/ego_state'), count('/map'), count('/result')]).toEqual([2, 2, 2, 1, 1])
  expect(msgs.find((m) => m.topic === '/map')!.logTime).toBe(0n)
  expect(msgs.map((m) => m.logTime)).toEqual([...msgs.map((m) => m.logTime)].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)))
})

test('진행 방향 π/2면 회전은 z축 45° 쿼터니언', () => {
  const tf = episodeMessages(headingEpisode(Math.PI / 2), smallMap(), INFO).find((m) => m.topic === '/tf')!
  expect((tf.data.rotation as { z: number }).z).toBeCloseTo(Math.SQRT1_2)
  expect((tf.data.rotation as { w: number }).w).toBeCloseTo(Math.SQRT1_2)
  expect(tf.data.parent_frame_id).toBe('map')
  expect(tf.data.child_frame_id).toBe('ego')
})

test('솎인 프레임의 주변 차는 보간 위치로', () => { // Review Focus 1
  const scene = episodeMessages(thinnedEpisode(), smallMap(), INFO).filter((m) => m.topic === '/scene')[1]
  const others = entity(scene.data, 'others')
  expect(others.cubes).toHaveLength(1)
  expect(others.cubes[0].pose.position.x).toBeCloseTo(1)
})

test('보행자는 보행자 색, 차량은 회색', () => {
  const ped = entity(episodeMessages(pedestrianEpisode(), smallMap(), INFO).find((m) => m.topic === '/scene')!.data, 'others')
  expect(ped.cubes[0].color.r).toBeCloseTo(0x0b / 255)
  expect(ped.cubes[0].color.g).toBeCloseTo(0x4f / 255)
  const car = entity(episodeMessages(thinnedEpisode(), smallMap(), INFO).find((m) => m.topic === '/scene')!.data, 'others')
  expect(car.cubes[0].color.r).toBeCloseTo(0.55)
})

test('계획 경로가 없으면 /plan이 없다', () => { // Review Focus 3
  expect(episodeMessages(thinnedEpisode(), smallMap(), INFO).some((m) => m.topic === '/plan')).toBe(false)
})

test('계획이 끊긴 프레임에서는 빈 계획으로 바꾼다(직전 계획이 남지 않게)', () => { // 최종 검토 Important 1
  const plans = episodeMessages(planEpisode(), smallMap(), INFO).filter((m) => m.topic === '/plan')
  expect(plans).toHaveLength(3)
  const last = (plans[2].data.entities as { id: string; lines: unknown[] }[])[0]
  expect(last.id).toBe('plan')
  expect(last.lines).toEqual([])
  expect(plans[2].logTime).toBe(200_000_000n)
})

test('결과는 마지막 시각의 Log, 실패면 WARNING', () => {
  const msgs = episodeMessages(crashEpisode(), smallMap(), { ...INFO, outcomeText: '차량 충돌 · 앞차 추돌' })
  const r = msgs.find((m) => m.topic === '/result')!
  expect(r.data.level).toBe(3)
  expect(r.data.message).toBe('차량 충돌 · 앞차 추돌')
  expect(r.logTime).toBe(100_000_000n)
  expect(episodeMessages(twoFrameEpisode({ x0: 0, x1: 1, dt: 0.1 }), smallMap(), INFO).find((m) => m.topic === '/result')!.data.level).toBe(2)
})

test('모든 메시지가 Foxglove 스키마를 통과한다', () => {
  const ajv = new Ajv({ strict: false })
  const validators = {
    'foxglove.SceneUpdate': ajv.compile(SceneUpdate),
    'foxglove.FrameTransform': ajv.compile(FrameTransform),
    'foxglove.Log': ajv.compile(Log),
    'avp.EgoState': ajv.compile(EGO_STATE_SCHEMA),
  }
  for (const m of [...episodeMessages(planEpisode(), smallMap(), INFO), ...episodeMessages(pedestrianEpisode(), smallMap(), INFO)]) {
    const ok = validators[m.schema](m.data)
    expect(ok, `${m.topic}: ${JSON.stringify(validators[m.schema].errors)}`).toBe(true)
  }
})

test('메타데이터: 기록 출처(버전·커밋), 실제 장면이면 nuScenes 라이선스도', () => {
  const pg = episodeMetadata(planEpisode())
  expect(pg.map((m) => m.name)).toEqual(['avp'])
  expect(pg[0].entries).toMatchObject({ scene_id: 't', driver: 'v1', driver_version: 'x', code_commit: 'x', metadrive_version: '0.4.3' })
  const ep = planEpisode()
  const real = episodeMetadata({ ...ep, meta: { ...ep.meta, density: 'real', location: 'boston-seaport', source_scene: 'scene-0103' } })
  const lic = real.find((m) => m.name === 'nuscenes-license')!
  expect(lic.entries.license).toBe('CC BY-NC-SA 4.0')
  expect(lic.entries.license_url).toBe('https://creativecommons.org/licenses/by-nc-sa/4.0/')
  expect(lic.entries.source_scene).toBe('scene-0103')
  expect(lic.entries.notice).toMatch(/Motional은 이 파일을 후원하거나 승인하지 않았습니다/)
})
