import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { CameraVideo } from './CameraVideo'

// jsdom에는 미디어 재생이 없다 — play/pause만 가짜로 두고 currentTime·playbackRate는 실제 속성을 본다
beforeEach(() => {
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue(undefined)
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
})
afterEach(() => vi.restoreAllMocks())

const video = () => screen.getByTestId('camera-video').querySelector('video')!

test('재생기 시각이 0.15초 넘게 어긋나면 영상 시각을 맞추고, 그 안이면 건드리지 않는다', () => {
  const { rerender } = render(<CameraVideo src="/v.mp4" t={0} playing={false} rate={1} />)
  rerender(<CameraVideo src="/v.mp4" t={3.2} playing={false} rate={1} />)
  expect(video().currentTime).toBeCloseTo(3.2)
  video().currentTime = 3.25 // 영상이 스스로 조금 앞서 있음
  rerender(<CameraVideo src="/v.mp4" t={3.3} playing={false} rate={1} />)
  expect(video().currentTime).toBeCloseTo(3.25)
})

test('재생·정지·배속을 영상에 전한다', () => {
  const { rerender } = render(<CameraVideo src="/v.mp4" t={0} playing={false} rate={1} />)
  rerender(<CameraVideo src="/v.mp4" t={0} playing rate={2} />)
  expect(HTMLMediaElement.prototype.play).toHaveBeenCalled()
  expect(video().playbackRate).toBe(2)
  rerender(<CameraVideo src="/v.mp4" t={0} playing={false} rate={2} />)
  expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled()
})

test('영상을 못 받으면 안내를 보이고 알린다', () => {
  const onError = vi.fn()
  render(<CameraVideo src="/missing.mp4" t={0} playing={false} rate={1} onError={onError} />)
  fireEvent.error(video())
  expect(screen.getByText('카메라 영상을 불러오지 못했습니다')).toBeInTheDocument()
  expect(onError).toHaveBeenCalledOnce()
})

test('모델 입력 크기 그대로 픽셀을 키워 보이고 그 사실을 캡션에 쓴다', () => {
  render(<CameraVideo src="/v.mp4" t={0} playing={false} rate={1} />)
  expect(video().style.imageRendering).toBe('pixelated')
  expect(video().muted).toBe(true)
  expect(screen.getByText('모델이 본 화면 그대로(160×96)')).toBeInTheDocument()
})
