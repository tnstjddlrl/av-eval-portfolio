import { act, renderHook } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { usePlayback } from './usePlayback'

afterEach(() => vi.useRealTimers())

test('재생은 rAF 시각으로 흐르고 끝에서 멈춘다', () => {
  vi.useFakeTimers()
  const { result } = renderHook(() => usePlayback(1.0))
  act(() => {
    result.current.setRate(4)
    result.current.play()
  })
  act(() => {
    vi.advanceTimersByTime(300)
  })
  expect(result.current.t).toBe(1.0)
  expect(result.current.playing).toBe(false)
})

test('배속 1이면 약 0.2초 뒤 t≈0.2', () => {
  vi.useFakeTimers()
  const { result } = renderHook(() => usePlayback(10))
  act(() => result.current.play())
  act(() => {
    vi.advanceTimersByTime(216)
  })
  expect(result.current.t).toBeGreaterThan(0.15)
  expect(result.current.t).toBeLessThan(0.25)
})

test('끝에서 다시 재생하면 처음부터', () => {
  vi.useFakeTimers()
  const { result } = renderHook(() => usePlayback(1.0))
  act(() => result.current.seek(1.0))
  act(() => result.current.play())
  expect(result.current.t).toBe(0)
  expect(result.current.playing).toBe(true)
})

test('seek는 범위 안으로 자른다', () => {
  const { result } = renderHook(() => usePlayback(5))
  act(() => result.current.seek(9))
  expect(result.current.t).toBe(5)
  act(() => result.current.seek(-1))
  expect(result.current.t).toBe(0)
})

test('시작 시각을 받으면 그 시각에서 시작하고, 길이 밖이면 자른다', () => {
  expect(renderHook(() => usePlayback(5, 2.5)).result.current.t).toBe(2.5)
  expect(renderHook(() => usePlayback(5, 99)).result.current.t).toBe(5)
  expect(renderHook(() => usePlayback(5, -1)).result.current.t).toBe(0)
})
