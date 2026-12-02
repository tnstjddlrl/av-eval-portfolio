import { act, fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { McapButton } from './McapButton'

test('만들기 실패를 알린다', async () => { // Review Focus 5
  render(<McapButton onBuild={() => Promise.reject(new Error('메모리 부족'))} />)
  fireEvent.click(screen.getByRole('button', { name: 'MCAP 받기' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('MCAP 파일을 만들지 못했습니다')
  expect(screen.getByRole('button', { name: 'MCAP 받기' })).toBeEnabled()
})

test('만드는 중에는 누를 수 없다', async () => {
  let done!: () => void
  render(<McapButton onBuild={() => new Promise<void>((r) => (done = r))} />)
  fireEvent.click(screen.getByRole('button', { name: 'MCAP 받기' }))
  expect(await screen.findByRole('button', { name: 'MCAP 만드는 중…' })).toBeDisabled()
  await act(async () => done())
  expect(await screen.findByRole('button', { name: 'MCAP 받기' })).toBeEnabled()
})
