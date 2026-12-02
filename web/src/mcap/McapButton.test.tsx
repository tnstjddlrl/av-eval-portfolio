import { act, fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { McapButton } from './McapButton'

test('만들기 실패를 알린다', async () => { // Review Focus 5
  render(<McapButton onBuild={() => Promise.reject(new Error('메모리 부족'))} />)
  fireEvent.click(screen.getByRole('button', { name: 'MCAP 받기' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('MCAP 파일을 만들지 못했습니다')
  expect(screen.getByRole('button', { name: 'MCAP 받기' })).toBeEnabled()
})

test('만드는 중에는 다시 만들지 않고, 포커스를 잃지 않으며, 상태를 알린다', async () => { // 최종 검토(접근성)
  let done!: () => void
  let calls = 0
  render(<McapButton onBuild={() => { calls++; return new Promise<void>((r) => (done = r)) }} />)
  const button = screen.getByRole('button', { name: 'MCAP 받기' })
  button.focus()
  fireEvent.click(button)
  const busy = await screen.findByRole('button', { name: 'MCAP 만드는 중…' })
  expect(busy).toHaveAttribute('aria-disabled', 'true')
  expect(busy).not.toBeDisabled() // disabled면 크롬이 포커스를 body로 옮긴다
  expect(document.activeElement).toBe(busy)
  fireEvent.click(busy)
  expect(calls).toBe(1)
  expect(screen.getByRole('status')).toHaveTextContent('MCAP 만드는 중…')
  await act(async () => done())
  expect(await screen.findByRole('button', { name: 'MCAP 받기' })).toHaveAttribute('aria-disabled', 'false')
})

test('무엇을 받는지 버튼 설명으로 알린다', () => {
  render(<McapButton onBuild={() => Promise.resolve()} />)
  expect(screen.getByRole('button', { name: 'MCAP 받기' })).toHaveAccessibleDescription(/지금 선택한 운전자의 기록/)
})
