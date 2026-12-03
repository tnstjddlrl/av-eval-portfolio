import { defineConfig, devices } from '@playwright/test'

// 배포본을 검사할 때: PLAYWRIGHT_BASE_URL=https://<도메인> pnpm exec playwright test
const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? 'http://localhost:4173'

export default defineConfig({
  testDir: 'e2e',
  timeout: 30_000,
  // 미리보기 서버 하나를 시험 파일 여러 개가 동시에 쓰면 가끔 ECONNRESET — 한 작업자로 차례로 돈다
  workers: 1,
  use: { baseURL, ...devices['Desktop Chrome'] },
  // 로컬 검사: 픽스처 데이터를 넣은 빌드를 미리보기로 띄운다 (public/data의 실제 데이터는 지우고 픽스처로 교체)
  webServer: process.env.PLAYWRIGHT_BASE_URL
    ? undefined
    : {
        command:
          'pnpm vite build --outDir dist-e2e && rm -rf dist-e2e/data && cp -R e2e/fixtures/data dist-e2e/data && pnpm vite preview --outDir dist-e2e --port 4173 --strictPort',
        url: 'http://localhost:4173',
        reuseExistingServer: false,
        timeout: 120_000,
      },
})
