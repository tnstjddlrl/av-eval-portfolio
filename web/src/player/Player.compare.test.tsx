import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { oneFrameEpisode, smallMap, twoFrameEpisode } from '../test-episodes'
import { Player } from './Player'

vi.mock('./Scene3D', () => ({ default: () => null }))

test('비교 운전자가 있으면 그래프 범례에 두 이름이 나온다', () => {
  render(
    <Player
      map={smallMap()}
      ep={twoFrameEpisode({ x0: 0, x1: 10, dt: 0.1 })}
      label="v2"
      compare={{ ep: oneFrameEpisode(), label: 'v1' }}
    />,
  )
  expect(screen.getAllByText('v1').length).toBeGreaterThan(0)
  expect(screen.getAllByText('v2').length).toBeGreaterThan(0)
})

test('비교가 없으면 범례가 없다 (시리즈 1개)', () => {
  render(<Player map={smallMap()} ep={twoFrameEpisode({ x0: 0, x1: 10, dt: 0.1 })} label="v2" />)
  expect(screen.queryByTestId('chart-legend')).not.toBeInTheDocument()
})
