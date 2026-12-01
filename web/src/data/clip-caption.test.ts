import { expect, test } from 'vitest'
import { clipCaption } from './labels'

test('지도 결함 장면의 영상 설명에는 그 사실을 붙인다', () => {
  expect(clipCaption('첫 실선 침범·도로 이탈', { map_blocked: true })).toBe(
    '첫 실선 침범·도로 이탈 (지도 결함: 실선이 길을 가로막음)',
  )
  expect(clipCaption('대표 장면', { map_blocked: false })).toBe('대표 장면')
  expect(clipCaption('대표 장면', undefined)).toBe('대표 장면')
})
