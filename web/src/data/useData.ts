import { useCallback, useEffect, useState } from 'react'
import { DataLoadError } from './load'

export type Async<T> =
  | { status: 'loading' }
  | { status: 'error'; error: DataLoadError; retry: () => void }
  | { status: 'ok'; data: T }

/** 데이터 로드 상태(로딩·오류·완료)와 다시 시도. */
export function useData<T>(load: () => Promise<T>, deps: unknown[]): Async<T> {
  const [state, setState] = useState<Async<T>>({ status: 'loading' })
  const [nonce, setNonce] = useState(0)
  const retry = useCallback(() => setNonce((n) => n + 1), [])
  useEffect(() => {
    let alive = true
    setState({ status: 'loading' })
    load().then(
      (data) => alive && setState({ status: 'ok', data }),
      (e) => alive && setState({ status: 'error', error: e instanceof DataLoadError ? e : new DataLoadError('network'), retry }),
    )
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, nonce])
  return state
}
