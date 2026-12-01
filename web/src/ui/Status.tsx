import type { ReactNode } from 'react'
import type { Async } from '../data/useData'
import { ErrorState } from './ErrorState'
import { Loading } from './Loading'

/** 로딩·오류 상태는 공통 화면으로, 완료되면 children(data). */
export function Status<T>({ state, children }: { state: Async<T>; children: (data: T) => ReactNode }) {
  if (state.status === 'loading') return <Loading />
  if (state.status === 'error') return <ErrorState error={state.error} onRetry={state.retry} />
  return <>{children(state.data)}</>
}
