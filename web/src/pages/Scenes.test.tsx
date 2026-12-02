import { act, fireEvent, render, screen } from '@testing-library/react'
import { createMemoryRouter, MemoryRouter, RouterProvider } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import * as load from '../data/load'
import type { IndexJson } from '../data/types'
import Scenes from './Scenes'

/** 장면 130개: 앞 100개 개발용, 뒤 30개 시험용 */
function index(): IndexJson {
  return {
    generated_at: 'x',
    drivers: [{ name: 'v2', version: '1.0.0', label: 'v2 차선 변경·회피' }],
    hero_scene_id: null,
    clips: [],
    scenes: Array.from({ length: 130 }, (_, i) => ({
      scene_id: `${i < 100 ? 'dev' : 'test'}-mid-${String(i).padStart(5, '0')}`,
      split: i < 100 ? 'dev' : 'test',
      density: 'mid',
      seed: i,
      results: { v2: { outcome: 'arrived', route_completion: 1, duration_s: 10 } },
    })),
  } as IndexJson
}

beforeEach(() => vi.spyOn(load, 'loadIndex').mockResolvedValue(index()))
afterEach(() => vi.restoreAllMocks())

const items = () => screen.getAllByRole('listitem')
const renderAt = (url: string) => render(<MemoryRouter initialEntries={[url]}><Scenes /></MemoryRouter>)

test('처음엔 60개만 그리고, 더 보기로 60개씩 늘린다', async () => {
  renderAt('/scenes')
  expect(await screen.findByText('130개 장면 · 60개 표시')).toBeInTheDocument()
  expect(items()).toHaveLength(60)
  fireEvent.click(screen.getByRole('button', { name: '더 보기 (남은 70개)' }))
  expect(items()).toHaveLength(120)
  fireEvent.click(screen.getByRole('button', { name: '더 보기 (남은 10개)' }))
  expect(items()).toHaveLength(130)
  expect(screen.queryByRole('button', { name: /더 보기/ })).not.toBeInTheDocument()
})

test('필터는 주소에서 읽는다 (장면을 열었다가 돌아와도 유지)', async () => {
  renderAt('/scenes?split=test')
  expect(await screen.findByText('30개 장면 · 30개 표시')).toBeInTheDocument()
  expect(screen.getByLabelText('분할')).toHaveValue('test')
})

test('주소의 필터 값이 이상하면 전체로 본다', async () => {
  renderAt('/scenes?split=foo&density=bar&outcome=constructor')
  expect(await screen.findByText('130개 장면 · 60개 표시')).toBeInTheDocument()
  expect(screen.getByLabelText('분할')).toHaveValue('all')
})

test('필터를 바꾸면 다시 60개부터', async () => {
  renderAt('/scenes')
  fireEvent.click(await screen.findByRole('button', { name: '더 보기 (남은 70개)' }))
  expect(items()).toHaveLength(120)
  fireEvent.change(screen.getByLabelText('분할'), { target: { value: 'dev' } })
  expect(await screen.findByText('100개 장면 · 60개 표시')).toBeInTheDocument()
})

test('실제 장면이 없는 데이터에서 교통량=실제 도로 주소면 전체로 본다 (빈 목록 대신)', async () => {
  renderAt('/scenes?density=real')
  expect(await screen.findByText('130개 장면 · 60개 표시')).toBeInTheDocument()
  expect(screen.getByLabelText('교통량')).toHaveValue('all')
})

test('더 보기로 늘린 목록은 장면을 열었다가 뒤로 와도 유지된다', async () => {
  const router = createMemoryRouter(
    [
      { path: '/scenes', element: <Scenes /> },
      { path: '/scenes/:id', element: <p>장면 화면</p> },
    ],
    { initialEntries: ['/scenes?split=dev'] },
  )
  render(<RouterProvider router={router} />)
  fireEvent.click(await screen.findByRole('button', { name: '더 보기 (남은 40개)' }))
  expect(items()).toHaveLength(100)
  fireEvent.click(screen.getByRole('link', { name: 'dev-mid-00090' }))
  expect(await screen.findByText('장면 화면')).toBeInTheDocument()
  await act(() => router.navigate(-1))
  expect(await screen.findByText('100개 장면 · 100개 표시')).toBeInTheDocument()
  expect(screen.getByLabelText('분할')).toHaveValue('dev')
})
