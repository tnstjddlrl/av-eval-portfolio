// 글꼴 굵기는 400·700 두 가지만 쓴다(CSS의 600은 700으로 그려짐) — 굵기마다 @font-face 약 120개가 첫 CSS에 들어간다
import '@fontsource/ibm-plex-sans-kr/400.css'
import '@fontsource/ibm-plex-sans-kr/700.css'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
