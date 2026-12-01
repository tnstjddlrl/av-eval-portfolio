import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { DataLoadError } from '../data/load'
import { ErrorState } from './ErrorState'

test('오류 화면은 한국어 안내와 다시 시도 버튼', () => {
  const onRetry = vi.fn()
  render(<ErrorState error={new DataLoadError('not_found')} onRetry={onRetry} />)
  expect(screen.getByText('장면 데이터를 불러오지 못했습니다')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: '다시 시도' }))
  expect(onRetry).toHaveBeenCalledTimes(1)
})

test('오류 종류마다 다른 안내', () => {
  const { rerender } = render(<ErrorState error={new DataLoadError('corrupt')} onRetry={() => {}} />)
  expect(screen.getByText('데이터 파일이 손상되어 열 수 없습니다')).toBeInTheDocument()
  rerender(<ErrorState error={new DataLoadError('network')} onRetry={() => {}} />)
  expect(screen.getByText('네트워크 오류로 데이터를 받지 못했습니다')).toBeInTheDocument()
})
