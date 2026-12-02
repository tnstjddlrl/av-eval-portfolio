import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import * as load from '../data/load'
import Home from './Home'

vi.mock('../player/Scene3D', () => ({ default: () => null }))

afterEach(() => vi.restoreAllMocks())

const never = () => new Promise<never>(() => {})

test('데이터를 기다리는 동안에도 첫 화면 제목과 소개가 보인다', () => {
  vi.spyOn(load, 'loadIndex').mockImplementation(never)
  vi.spyOn(load, 'loadScorecard').mockImplementation(never)
  render(<MemoryRouter><Home /></MemoryRouter>)
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('시뮬레이터에서 자율주행 개발 흐름을')
})

test('목록 파일을 못 받아도 제목은 남고 데이터 자리에 다시 시도가 나온다', async () => {
  vi.spyOn(load, 'loadIndex').mockRejectedValue(new load.DataLoadError('network'))
  vi.spyOn(load, 'loadScorecard').mockImplementation(never)
  render(<MemoryRouter><Home /></MemoryRouter>)
  expect(await screen.findByRole('button', { name: '다시 시도' })).toBeInTheDocument()
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('시뮬레이터에서 자율주행 개발 흐름을')
})
