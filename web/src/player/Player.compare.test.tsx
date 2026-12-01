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

test('비교할 때 운전자마다 끝 시점에 결과 표식이 붙는다 (짧게 끝난 쪽이 왼쪽)', () => {
  const own = { ...twoFrameEpisode({ x0: 0, x1: 10, dt: 4 }), outcome: 'arrived' as const }
  const other = { ...twoFrameEpisode({ x0: 0, x1: 3, dt: 1 }), outcome: 'crash_vehicle' as const }
  render(<Player map={smallMap()} ep={own} label="v2" compare={{ ep: other, label: 'v1' }} />)
  const marks = screen.getAllByTestId('end-marker')
  expect(marks).toHaveLength(2)
  const byLabel = Object.fromEntries(marks.map((m) => [m.getAttribute('data-label'), m]))
  expect(byLabel.v1.textContent).toBe('✕')
  expect(byLabel.v2.textContent).toBe('✓')
  expect(byLabel.v1.style.left).toBe('25%') // 1초 / 4초
  expect(byLabel.v2.style.left).toBe('100%')
})
