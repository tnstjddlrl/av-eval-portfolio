import { expect, test } from 'vitest'
import { appearingAgentEpisode, oneFrameEpisode, pedestrianEpisode, thinnedEpisode, twoFrameEpisode } from '../test-episodes'
import { lerpAngle, poseAt } from './pose'

test('lerpAngle은 π를 건너는 최단 방향', () => {
  expect(Math.cos(lerpAngle(3.0, -3.0, 0.5))).toBeCloseTo(-1, 2)
  expect(Math.abs(lerpAngle(3.0, -3.0, 0.25) - 3.07)).toBeLessThan(0.01)
  expect(lerpAngle(0.2, 0.4, 0.5)).toBeCloseTo(0.3)
})

test('두 프레임 사이 중간 시각은 중간 위치', () => {
  const p = poseAt(twoFrameEpisode({ x0: 0, x1: 10, dt: 0.1 }), 0.05)
  expect(p.ego.x).toBeCloseTo(5)
  expect(p.frameIndex).toBe(0)
})

test('범위 밖 시각은 처음·끝으로 자른다', () => {
  const ep = twoFrameEpisode({ x0: 0, x1: 10, dt: 0.1 })
  expect(poseAt(ep, -1).ego.x).toBeCloseTo(0)
  expect(poseAt(ep, 99).ego.x).toBeCloseTo(10)
  expect(poseAt(ep, 99).frameIndex).toBe(1)
})

test('솎인(null) 프레임의 주변 차는 앞뒤 프레임으로 보간', () => {
  const p = poseAt(thinnedEpisode(), 0.1)
  expect(p.others.find((o) => o.id === 1)?.x).toBeCloseTo(1)
})

test('한쪽 프레임에만 있는 주변 차는 그 값을 쓴다', () => {
  const p = poseAt(appearingAgentEpisode(), 0.05)
  expect(p.others.find((o) => o.id === 7)?.x).toBeCloseTo(5)
})

test('프레임 1개 에피소드도 위치를 준다', () => {
  const p = poseAt(oneFrameEpisode(), 3.0)
  expect(p.frameIndex).toBe(0)
  expect(p.ego.x).toBeCloseTo(3)
  expect(p.others).toHaveLength(1)
})

test('주변 물체 종류 코드를 보간 뒤에도 유지한다 (차량은 0)', () => {
  expect(poseAt(pedestrianEpisode(), 0.1).others[0].kind).toBe(1)
  expect(poseAt(pedestrianEpisode(), 0.0).others[0].kind).toBe(1)
  expect(poseAt(thinnedEpisode(), 0.1).others[0].kind).toBe(0)
})
