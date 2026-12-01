import { render, screen } from '@testing-library/react'
import { createMemoryRouter, Outlet, RouterProvider } from 'react-router-dom'
import { expect, test, vi } from 'vitest'
import { RouteError } from './RouteError'

function Boom(): never {
  throw new TypeError('Failed to fetch dynamically imported module: /assets/Scorecard-x.js')
}

test('화면이 오류를 내도 영어 스택 대신 한국어 안내와 새로고침, 메뉴는 유지', () => {
  vi.spyOn(console, 'error').mockImplementation(() => {})
  const router = createMemoryRouter(
    [{ path: '/', element: <><nav>메뉴</nav><Outlet /></>, children: [{ index: true, element: <Boom />, errorElement: <RouteError /> }] }],
    { initialEntries: ['/'] },
  )
  render(<RouterProvider router={router} />)
  expect(screen.getByText('이 화면을 불러오지 못했습니다')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: '새로고침' })).toBeInTheDocument()
  expect(screen.queryByText(/Unexpected Application Error/)).not.toBeInTheDocument()
  expect(screen.getByText('메뉴')).toBeInTheDocument()
})
