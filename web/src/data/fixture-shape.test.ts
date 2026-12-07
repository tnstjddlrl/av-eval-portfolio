import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { expect, test } from 'vitest'
import type { EpisodeJson, IndexJson, LineageJson, MapJson, ScorecardJson } from './types'

// Python(sim/avp)이 만든 커밋된 픽스처가 types.ts 모양과 맞는지 — 두 언어 사이 형식 어긋남 방지
const base = 'e2e/fixtures/data'
const gz = <T,>(p: string): T => JSON.parse(gunzipSync(readFileSync(`${base}/${p}`)).toString()) as T

test('index·scorecard·episode·map이 types.ts 모양과 맞는다', () => {
  const idx = JSON.parse(readFileSync(`${base}/index.json`, 'utf8')) as IndexJson
  expect(idx.hero_scene_id).toBe('fixture-test-mid-00002')
  const s = idx.scenes[0]
  expect(Object.keys(s).sort()).toEqual(['density', 'map_blocked', 'results', 'scene_id', 'seed', 'split'])
  expect(Object.keys(s.results.v1).sort()).toEqual(['duration_s', 'failure', 'outcome', 'route_completion'])
  expect(idx.drivers.length).toBeGreaterThanOrEqual(2)
  // 모델로 도는 운전자(e2e)만 model·onnx_p50_ms가 더 있다(성적표 ONNX 추론 지연)
  for (const d of idx.drivers) {
    expect(Object.keys(d).sort().join()).toBe(d.name === 'e2e' ? 'label,model,name,onnx_p50_ms,version' : 'label,name,version')
  }

  const sc = JSON.parse(readFileSync(`${base}/scorecard.json`, 'utf8')) as ScorecardJson
  const g = sc.groups.find((x) => x.density === 'all')!
  expect(g.rates.crash).toHaveProperty('lo')
  expect(g.means.route_completion).toHaveProperty('hi')
  expect(sc.improvements[0]).toMatchObject({ driver: 'v2', previous: 'v1' })
  expect(sc.map_blocked?.dev).toEqual({ maps: 1, scenes: 1, checked: true })
  expect(sc.improvements[0].crash).toHaveProperty('value')

  const ep = gz<EpisodeJson>(`episodes/v1/${idx.hero_scene_id}.json.gz`)
  expect(ep.schema).toBe('avp.episode/1')
  expect(ep.frames.ego[0]).toHaveLength(6)
  expect(ep.frames.others[0]![0]).toHaveLength(7)
  expect(ep.frames.t.length).toBe(ep.frames.ego.length)
  expect(ep.meta.split).toBe('test')

  // E2E 카메라 영상: {운전자: {장면: 경로}} — 시험용 장면만, 결과 파일과 같은 이름
  expect(idx.camera).toEqual({ e2e: { [idx.hero_scene_id!]: `camera/e2e/${idx.hero_scene_id}.mp4` } })
  expect(readFileSync(`${base}/${idx.camera!.e2e[idx.hero_scene_id!]}`).subarray(4, 8).toString()).toBe('ftyp')
  const e2e = gz<EpisodeJson>(`episodes/e2e/${idx.hero_scene_id}.json.gz`)
  expect(e2e.meta.model).toMatch(/@/)
  // 계보: e2e 실행에는 모델 id·학습 데이터 id가 붙고, 규칙 기반 운전자에는 없다 (최종 검토 Important 3)
  const lin = JSON.parse(readFileSync(`${base}/lineage.json`, 'utf8')) as LineageJson
  const runs = Object.values(lin.runs)
  expect(runs.filter((r) => r.driver === 'e2e').map((r) => [r.model, r.train_data])).toEqual([[e2e.meta.model, 'fixture']])
  expect(runs.filter((r) => r.driver !== 'e2e').every((r) => r.model === undefined)).toBe(true)

  const map = gz<MapJson>(`maps/${idx.hero_scene_id}.json.gz`)
  expect(map.schema).toBe('avp.map/1')
  expect(['solid', 'broken', 'edge']).toContain(map.lines[0].kind)
})

test('관제 녹화본 픽스처가 live/protocol.ts 메시지 모양과 맞는다', async () => {
  const { parseServerMsg } = await import('../live/protocol')
  const rec = gz<{ schema: string; entries: { at_ms: number; dir: 'in' | 'out'; msg: unknown }[] }>('live/recording.json.gz')
  expect(rec.schema).toBe('avp.live-recording/1')
  expect(rec.entries.length).toBeGreaterThan(10)
  const ins = rec.entries.filter((e) => e.dir === 'in')
  expect((ins[0].msg as { type: string }).type).toBe('ready')
  for (const e of ins) expect(parseServerMsg(JSON.stringify(e.msg))).not.toBeNull()
  const frame = ins.map((e) => e.msg as { type: string; ego?: number[]; others?: number[][] }).find((m) => m.type === 'frame')!
  expect(frame.ego).toHaveLength(6)
  expect(frame.others![0]).toHaveLength(7)
})
