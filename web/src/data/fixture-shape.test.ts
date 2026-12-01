import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { expect, test } from 'vitest'
import type { EpisodeJson, IndexJson, MapJson, ScorecardJson } from './types'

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
  expect(idx.drivers.every((d) => Object.keys(d).sort().join() === 'label,name,version')).toBe(true)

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

  const map = gz<MapJson>(`maps/${idx.hero_scene_id}.json.gz`)
  expect(map.schema).toBe('avp.map/1')
  expect(['solid', 'broken', 'edge']).toContain(map.lines[0].kind)
})
