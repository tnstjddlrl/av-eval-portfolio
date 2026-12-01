import { Component, type ReactNode } from 'react'
import { t } from '../i18n'

export function webglAvailable(): boolean {
  try {
    const c = document.createElement('canvas')
    return !!(c.getContext('webgl2') ?? c.getContext('webgl'))
  } catch {
    return false
  }
}

/** 3D 화면이 실패해도(WebGL 없음 등) 나머지 화면은 살리고 한국어 안내를 보여준다. */
export class WebGLBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (this.state.failed) return <div className="webgl-fallback" role="note">{t('error.webgl')}</div>
    return this.props.children
  }
}
