import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { oneFrameNoOthersEpisode, smallMap, twoFrameEpisode } from '../test-episodes'
import { Player } from './Player'
import { WebGLBoundary } from './WebGLBoundary'

// jsdom에는 WebGL이 없으므로 3D 장면만 가짜로 바꾼다 (재생기의 나머지는 실제 코드)
vi.mock('./Scene3D', () => ({ default: () => null }))

test('주변 차 0대·1프레임 에피소드도 재생기가 그려진다', () => {
  render(<Player map={smallMap()} ep={oneFrameNoOthersEpisode()} />)
  expect(screen.getByRole('button', { name: '재생' })).toBeInTheDocument()
  expect(screen.getByText('속도')).toBeInTheDocument()
})

test('재생 버튼을 누르면 정지 버튼으로 바뀐다', () => {
  render(<Player map={smallMap()} ep={twoFrameEpisode({ x0: 0, x1: 10, dt: 0.1 })} />)
  fireEvent.click(screen.getByRole('button', { name: '재생' }))
  expect(screen.getByRole('button', { name: '정지' })).toBeInTheDocument()
})

function Throws(): never {
  throw new Error('WebGL context could not be created')
}

test('3D가 실패해도 한국어 안내를 보여준다', () => {
  vi.spyOn(console, 'error').mockImplementation(() => {})
  render(
    <WebGLBoundary>
      <Throws />
    </WebGLBoundary>,
  )
  expect(screen.getByText('이 기기에서는 3D 화면을 표시할 수 없습니다')).toBeInTheDocument()
})
