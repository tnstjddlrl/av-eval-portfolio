import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

// vitest globals를 쓰지 않으므로 Testing Library 자동 정리가 없다 → 테스트마다 화면을 비운다
afterEach(() => cleanup())

// jsdom에는 캔버스(WebGL)가 없다. 기본 구현은 호출마다 '구현 안 됨' 경고를 찍으므로 실제 기기의 'WebGL 없음'처럼 null로 답한다
HTMLCanvasElement.prototype.getContext = (() => null) as typeof HTMLCanvasElement.prototype.getContext
