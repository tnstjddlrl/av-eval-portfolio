import { afterEach, expect, test, vi } from 'vitest'

// 미리 받기는 Player 모듈을 새로 불러와 WebGL 여부와 three.js 청크(Scene3D)를 바꿔 끼워 시험한다
afterEach(() => {
  vi.doUnmock('./Scene3D')
  vi.doUnmock('./WebGLBoundary')
  vi.resetModules()
})

async function preloadWith(gl: boolean, scene: () => unknown) {
  vi.resetModules()
  vi.doMock('./WebGLBoundary', async (orig) => ({ ...(await orig<typeof import('./WebGLBoundary')>()), webglAvailable: () => gl }))
  vi.doMock('./Scene3D', scene)
  return (await import('./Player')).preloadScene3D
}

test('WebGL이 없으면 three.js 청크를 미리 받지 않는다 (3D 대신 안내가 나오므로)', async () => {
  const loaded = vi.fn(() => ({ default: () => null }))
  const preload = await preloadWith(false, loaded)
  await preload()
  expect(loaded).not.toHaveBeenCalled()
})

test('WebGL이 있으면 미리 받는다', async () => {
  const loaded = vi.fn(() => ({ default: () => null }))
  const preload = await preloadWith(true, loaded)
  await preload()
  expect(loaded).toHaveBeenCalled()
})

test('미리 받기가 실패해도 처리되지 않은 오류를 남기지 않는다 (재생기가 그릴 때 다시 받는다)', async () => {
  const preload = await preloadWith(true, () => {
    throw new Error('청크 받기 실패')
  })
  await expect(preload()).resolves.toBeUndefined()
})
