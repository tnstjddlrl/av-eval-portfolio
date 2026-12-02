import { expect, test } from 'vitest'
import type { AgentRow, EpisodeJson } from '../data/types'
import { poseAt } from '../data/pose'
import { appearingAgentEpisode, oneFrameNoOthersEpisode } from '../test-episodes'
import { carBoxes, followTarget, LOOKAHEAD_FRAC, maxOthers } from './scene-math'

const car = (id: number): AgentRow => [id, 0, 0, 0, 4.5, 1.8, 5]
function withOthers(others: (AgentRow[] | null)[]): EpisodeJson {
  const ep = oneFrameNoOthersEpisode()
  const t = others.map((_, i) => i / 10)
  return { ...ep, frames: { t, ego: t.map(() => ep.frames.ego[0]), others, plan: t.map(() => null) } }
}

test('주변 물체가 없는 장면도 버퍼는 1칸 이상', () => {
  expect(maxOthers(oneFrameNoOthersEpisode())).toBe(1)
})

test('프레임별 물체 수의 최댓값', () => {
  expect(maxOthers(withOthers([[car(1), car(2)], [1, 2, 3, 4, 5].map(car), [1, 2, 3].map(car)]))).toBe(5)
})

test('앞뒤 프레임 사이에선 사라지는 물체와 새로 나타난 물체가 함께 그려지므로 합집합 크기', () => {
  // 보간 중에는 앞 프레임의 1·2와 뒤 프레임의 3·4가 모두 보인다
  expect(maxOthers(withOthers([[car(1), car(2)], [car(3), car(4)]]))).toBe(4)
  // 솎인(null) 프레임은 건너뛰고 앞뒤 기록 프레임끼리 묶는다
  expect(maxOthers(withOthers([[car(1)], null, [car(2)]]))).toBe(2)
  expect(maxOthers(appearingAgentEpisode())).toBe(1)
})

test('같은 프레임에 같은 id가 두 번 나와도 버퍼가 그려지는 수보다 작지 않다', () => {
  // 보간은 앞 프레임의 행을 모두 그리고(같은 id 두 번이면 두 번) 뒤 프레임에서 새로 나타난 id를 더한다
  const ep = withOthers([[car(1), car(1)], [car(2)], null, [car(2), car(3), car(3)]])
  const cap = maxOthers(ep)
  expect(cap).toBe(3)
  for (let i = 0; i <= 30; i++) expect(poseAt(ep, i / 100).others.length).toBeLessThanOrEqual(cap)
})

test('카메라는 진행 방향으로 보이는 범위의 일정 비율만큼 앞을 본다', () => {
  expect(LOOKAHEAD_FRAC).toBe(0.2)
  // 16:9 화면, 보이는 폭 100m × 높이 56.25m
  const east = followTarget({ x: 10, y: 5, heading: 0 }, 100, 56.25)
  expect(east.x).toBeCloseTo(30)
  expect(east.y).toBeCloseTo(5)
})

test('위아래로 달릴 때는 높이 기준이라 차가 화면 가장자리에 붙지 않는다', () => {
  // 최종 검토: 폭 기준(20m)이면 높이 56.25m 화면에서 차가 가장자리에서 약 8m(14%)로 붙는다
  const north = followTarget({ x: 10, y: 5, heading: Math.PI / 2 }, 100, 56.25)
  expect(north.x).toBeCloseTo(10)
  expect(north.y).toBeCloseTo(5 + 0.2 * 56.25)
  const diag = followTarget({ x: 0, y: 0, heading: Math.PI / 4 }, 100, 56.25)
  const d = Math.hypot(diag.x, diag.y)
  expect(d).toBeCloseTo(0.2 * (Math.SQRT1_2 * 100 + Math.SQRT1_2 * 56.25))
})

test('차 모양: 몸체 + 진행 방향(+x) 앞쪽 1/4의 앞머리 — 내 차와 비교 운전자 차가 같은 모양', () => {
  for (const h of [1.2, 1.1]) {
    const [body, nose] = carBoxes(h)
    expect(body.size).toEqual([4.6, h, 1.9])
    // 앞머리 앞 끝 = 몸체 앞 끝, 길이는 몸체의 약 1/4
    expect(nose.position[0] + nose.size[0] / 2).toBeCloseTo(body.size[0] / 2)
    expect(nose.size[0] / body.size[0]).toBeCloseTo(0.24, 1)
    // 위에서 내려다보므로 앞머리 윗면이 몸체 윗면보다 높아야 보인다, 폭은 몸체 안쪽
    expect(nose.position[1] + nose.size[1] / 2).toBeGreaterThan(body.position[1] + body.size[1] / 2)
    expect(nose.size[2]).toBeLessThan(body.size[2])
  }
})
