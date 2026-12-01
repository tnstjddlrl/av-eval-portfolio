import { gzipSync } from 'node:zlib'
import { afterEach, expect, test, vi } from 'vitest'
import { fetchGzJson, fetchJson } from './load'

const enc = (s: string) => new TextEncoder().encode(s)

function mockFetch(bytes: Uint8Array, headers: Record<string, string> = {}, status = 200) {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(bytes as BodyInit, { status, headers })))
}
function mockFetchHang() {
  vi.stubGlobal(
    'fetch',
    vi.fn(
      (_url: string, init?: RequestInit) =>
        new Promise<Response>((_res, rej) =>
          init?.signal?.addEventListener('abort', () => rej(new DOMException('aborted', 'AbortError'))),
        ),
    ),
  )
}
afterEach(() => vi.unstubAllGlobals())

test('gzip 응답을 풀어 JSON으로 읽는다', async () => {
  mockFetch(new Uint8Array(gzipSync(JSON.stringify({ a: 1 }))))
  expect(await fetchGzJson('/x.json.gz')).toEqual({ a: 1 })
})

test('호스팅이 이미 풀어 보낸 JSON도 읽는다', async () => {
  mockFetch(enc(JSON.stringify({ a: 1 })))
  expect(await fetchGzJson('/x.json.gz')).toEqual({ a: 1 })
})

test('404면 not_found', async () => {
  mockFetch(enc('nope'), {}, 404)
  await expect(fetchGzJson('/x.json.gz')).rejects.toMatchObject({ kind: 'not_found' })
})

test('HTML이 200으로 오면 not_found (정적 호스팅의 index.html 대체 응답)', async () => {
  mockFetch(enc('<!doctype html><html></html>'), { 'content-type': 'text/html' })
  await expect(fetchGzJson('/x.json.gz')).rejects.toMatchObject({ kind: 'not_found' })
  mockFetch(enc('  <!doctype html>'))
  await expect(fetchJson('/index.json')).rejects.toMatchObject({ kind: 'not_found' })
})

test('깨진 gzip이면 corrupt', async () => {
  mockFetch(new Uint8Array([0x1f, 0x8b, 1, 2, 3]))
  await expect(fetchGzJson('/x.json.gz')).rejects.toMatchObject({ kind: 'corrupt' })
})

test('JSON이 아니면 corrupt', async () => {
  mockFetch(enc('{"a": '))
  await expect(fetchJson('/index.json')).rejects.toMatchObject({ kind: 'corrupt' })
})

test('응답이 멈추면 시간 제한 후 network', async () => {
  mockFetchHang()
  await expect(fetchGzJson('/x.json.gz', 50)).rejects.toMatchObject({ kind: 'network' })
})

test('네트워크 실패면 network', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('Failed to fetch') }))
  await expect(fetchJson('/index.json')).rejects.toMatchObject({ kind: 'network' })
})
