import { expect, test, vi } from 'vitest'
import type { LiveAction } from './state'
import { RecordingPlayer, type RecordingJson } from './recording'

const rec: RecordingJson = {
  schema: 'avp.live-recording/1',
  code_commit: 'x',
  driver: { name: 'v2', version: '1.0.0' },
  entries: [
    { at_ms: 0, dir: 'in', msg: { type: 'pong', id: 1 } },
    { at_ms: 100, dir: 'out', msg: { type: 'command', id: 'r1', run: 0, name: 'stop' } },
    { at_ms: 250, dir: 'in', msg: { type: 'pong', id: 2 } },
  ],
}

test('at_ms에 맞춰 순서대로 보내고, 보낸 명령은 sent로', () => {
  vi.useFakeTimers()
  let now = 0
  const got: LiveAction[] = []
  const p = new RecordingPlayer(rec, (a) => got.push(a), { now: () => now, setTimeout, clearTimeout })
  p.start()
  expect(got.map((a) => a.type)).toEqual(['reset', 'conn', 'server'])
  now = 100
  vi.advanceTimersByTime(100)
  expect(got.at(-1)).toMatchObject({ type: 'sent', at: 100 })
  now = 250
  vi.advanceTimersByTime(150)
  expect(got.filter((a) => a.type === 'server')).toHaveLength(2)
  expect(p.done).toBe(true)
  p.restart()
  expect(got.filter((a) => a.type === 'reset')).toHaveLength(2)
  p.stop()
  vi.useRealTimers()
})
