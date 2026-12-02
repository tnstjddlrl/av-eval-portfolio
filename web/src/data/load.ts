import type { AnalysisSiteJson, EpisodeJson, IndexJson, LineageJson, MapJson, ScorecardJson } from './types'

export type LoadErrorKind = 'not_found' | 'corrupt' | 'network'

export class DataLoadError extends Error {
  kind: LoadErrorKind
  constructor(kind: LoadErrorKind, message?: string) {
    super(message ?? kind)
    this.name = 'DataLoadError'
    this.kind = kind
  }
}

const GZIP_MAGIC = [0x1f, 0x8b]

function looksLikeHtml(bytes: Uint8Array): boolean {
  for (const b of bytes) {
    if (b === 0x20 || b === 0x0a || b === 0x0d || b === 0x09) continue
    return b === 0x3c // '<'
  }
  return false
}

async function fetchBytes(url: string, timeoutMs: number): Promise<Uint8Array> {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), timeoutMs)
  try {
    let res: Response
    try {
      res = await fetch(url, { signal: ctrl.signal })
    } catch {
      throw new DataLoadError('network')
    }
    if (res.status === 404) throw new DataLoadError('not_found')
    if (!res.ok) throw new DataLoadError('network', `HTTP ${res.status}`)
    let bytes: Uint8Array
    try {
      bytes = new Uint8Array(await res.arrayBuffer())
    } catch {
      throw new DataLoadError('network')
    }
    // 정적 호스팅·vite preview는 없는 파일에 index.html을 200으로 돌려준다
    if ((res.headers.get('content-type') ?? '').includes('text/html') || looksLikeHtml(bytes)) {
      throw new DataLoadError('not_found')
    }
    return bytes
  } finally {
    clearTimeout(timer)
  }
}

function parseJson<T>(bytes: Uint8Array): T {
  try {
    return JSON.parse(new TextDecoder().decode(bytes)) as T
  } catch {
    throw new DataLoadError('corrupt')
  }
}

export async function fetchJson<T>(url: string, timeoutMs = 15000): Promise<T> {
  return parseJson<T>(await fetchBytes(url, timeoutMs))
}

/** gzip이면 브라우저에서 풀고, 호스팅이 이미 풀어 보냈으면 그대로 읽는다. */
export async function fetchGzJson<T>(url: string, timeoutMs = 15000): Promise<T> {
  const bytes = await fetchBytes(url, timeoutMs)
  if (bytes[0] !== GZIP_MAGIC[0] || bytes[1] !== GZIP_MAGIC[1]) return parseJson<T>(bytes)
  let plain: Uint8Array
  try {
    const stream = new Response(bytes as BodyInit).body!.pipeThrough(new DecompressionStream('gzip'))
    plain = new Uint8Array(await new Response(stream).arrayBuffer())
  } catch {
    throw new DataLoadError('corrupt')
  }
  return parseJson<T>(plain)
}

export const dataBase = (): string => '/data'

export const loadIndex = () => fetchJson<IndexJson>(`${dataBase()}/index.json`)
export const loadScorecard = () => fetchJson<ScorecardJson>(`${dataBase()}/scorecard.json`)
export const loadEpisode = (driver: string, sceneId: string) =>
  fetchGzJson<EpisodeJson>(`${dataBase()}/episodes/${encodeURIComponent(driver)}/${encodeURIComponent(sceneId)}.json.gz`)
/** 계보는 없어도 된다(원장 없이 만든 묶음): 404면 null, 그 밖의 오류는 그대로 */
export async function loadLineage(): Promise<LineageJson | null> {
  try {
    return await fetchJson<LineageJson>(`${dataBase()}/lineage.json`)
  } catch (e) {
    if (e instanceof DataLoadError && e.kind === 'not_found') return null
    throw e
  }
}
/** AI 실패 분석은 본인이 검증한 것이 있을 때만 있다: 404면 null, 그 밖의 오류는 그대로 */
export async function loadAnalysis(): Promise<AnalysisSiteJson | null> {
  try {
    return await fetchJson<AnalysisSiteJson>(`${dataBase()}/analysis.json`)
  } catch (e) {
    if (e instanceof DataLoadError && e.kind === 'not_found') return null
    throw e
  }
}
export const loadMap = (sceneId: string) =>
  fetchGzJson<MapJson>(`${dataBase()}/maps/${encodeURIComponent(sceneId)}.json.gz`)
