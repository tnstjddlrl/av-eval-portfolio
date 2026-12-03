import { expect, test } from 'vitest'
import { parseServerMsg, serverUrlFromQuery } from './protocol'

test('?server=는 로컬 ws 주소만 받는다', () => {
  expect(serverUrlFromQuery('?server=ws://localhost:8765')).toEqual({ url: 'ws://localhost:8765/live', rejected: false })
  expect(serverUrlFromQuery('?server=ws://127.0.0.1:9000/live')).toEqual({ url: 'ws://127.0.0.1:9000/live', rejected: false })
  expect(serverUrlFromQuery('?server=wss://evil.example')).toEqual({ url: null, rejected: true })
  expect(serverUrlFromQuery('?server=ws://evil.example:8765')).toEqual({ url: null, rejected: true })
  expect(serverUrlFromQuery('?server=http://localhost:8765')).toEqual({ url: null, rejected: true })
  expect(serverUrlFromQuery('?server=%%%')).toEqual({ url: null, rejected: true })
  expect(serverUrlFromQuery('')).toEqual({ url: null, rejected: false })
})

test('모르는 메시지나 JSON이 아니면 null', () => {
  expect(parseServerMsg('{"type":"nope"}')).toBeNull()
  expect(parseServerMsg('x')).toBeNull()
  expect(parseServerMsg('[]')).toBeNull()
  expect(parseServerMsg('{"type":"pong","id":1}')).toEqual({ type: 'pong', id: 1 })
})
