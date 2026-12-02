import { McapIndexedReader, TempBuffer } from '@mcap/core'
import { expect, test } from 'vitest'
import { crashEpisode, longEpisode, planEpisode, smallMap } from '../test-episodes'
import { episodeMessages } from './scene'
import { writeMcap } from './write'

const INFO = { sceneId: 't', driverLabel: 'v2', outcomeText: '도착' }
const MAGIC = [0x89, 0x4d, 0x43, 0x41, 0x50, 0x30, 0x0d, 0x0a]
const ascending = (xs: bigint[]) => [...xs].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0))

test('공식 리더로 다시 읽힌다: 토픽·스키마·개수·시각 순서', async () => {
  const msgs = episodeMessages(planEpisode(), smallMap(), INFO)
  const bytes = await writeMcap(msgs)
  expect([...bytes.slice(0, 8)]).toEqual(MAGIC)
  const r = await McapIndexedReader.Initialize({ readable: new TempBuffer(bytes) })
  expect(new Set([...r.channelsById.values()].map((c) => c.topic))).toEqual(new Set(['/map', '/tf', '/scene', '/plan', '/ego_state', '/result']))
  expect([...r.schemasById.values()].map((s) => s.name).sort()).toEqual(['avp.EgoState', 'foxglove.FrameTransform', 'foxglove.Log', 'foxglove.SceneUpdate'])
  expect([...r.channelsById.values()].every((c) => c.messageEncoding === 'json')).toBe(true)
  const times: bigint[] = []
  for await (const m of r.readMessages()) times.push(m.logTime)
  expect(times).toHaveLength(msgs.length)
  expect(times).toEqual(ascending(times))
})

test('한국어 결과 문구가 그대로 다시 읽힌다', async () => { // Review Focus 4
  const text = '차량 충돌 · 뒤차 추돌(기록 재생 차량은 반응하지 않음)'
  const bytes = await writeMcap(episodeMessages(crashEpisode(), smallMap(), { ...INFO, outcomeText: text, driverLabel: 'v2 차선 변경·회피' }))
  const r = await McapIndexedReader.Initialize({ readable: new TempBuffer(bytes) })
  let n = 0
  for await (const m of r.readMessages({ topics: ['/result'] })) {
    const d = JSON.parse(new TextDecoder().decode(m.data))
    expect(d.message).toBe(text)
    expect(d.name).toBe('t · v2 차선 변경·회피')
    n++
  }
  expect(n).toBe(1)
})

test('긴 에피소드도 빠르고 크지 않다', async () => { // Review Focus 2: 1000프레임 × 주변 차 30대
  const t0 = performance.now()
  const bytes = await writeMcap(episodeMessages(longEpisode(1000, 30), smallMap(), INFO))
  expect(performance.now() - t0).toBeLessThan(3000)
  expect(bytes.byteLength).toBeLessThan(15 * 1024 * 1024)
})

test('메타데이터 레코드가 다시 읽힌다', async () => {
  const bytes = await writeMcap(episodeMessages(planEpisode(), smallMap(), INFO), {
    metadata: [{ name: 'avp', entries: { code_commit: 'abc1234' } }, { name: 'nuscenes-license', entries: { license: 'CC BY-NC-SA 4.0' } }],
  })
  const r = await McapIndexedReader.Initialize({ readable: new TempBuffer(bytes) })
  const got: Record<string, Record<string, string>> = {}
  for await (const m of r.readMetadata()) got[m.name] = Object.fromEntries(m.metadata)
  expect(got).toEqual({ avp: { code_commit: 'abc1234' }, 'nuscenes-license': { license: 'CC BY-NC-SA 4.0' } })
})
