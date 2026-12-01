import { existsSync, readFileSync, statSync } from 'node:fs'
import { join, normalize } from 'node:path'
import react from '@vitejs/plugin-react'
import type { Plugin } from 'vite'
import { configDefaults, defineConfig } from 'vitest/config'

/** FIXTURES=1 pnpm dev — /data/* 요청을 e2e/fixtures/data의 합성 픽스처로 응답 (개발 확인용) */
function serveFixtures(): Plugin {
  const root = join(__dirname, 'e2e/fixtures/data')
  return {
    name: 'serve-fixtures',
    configureServer(server) {
      if (process.env.FIXTURES !== '1') return
      server.middlewares.use('/data', (req, res) => {
        const rel = normalize(decodeURIComponent((req.url ?? '/').split('?')[0])).replace(/^([/\\])+/, '')
        const file = join(root, rel)
        if (!file.startsWith(root) || !existsSync(file) || !statSync(file).isFile()) {
          res.statusCode = 404
          res.end('not found')
          return
        }
        res.setHeader('Content-Type', file.endsWith('.json') ? 'application/json' : 'application/octet-stream')
        res.end(readFileSync(file))
      })
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), serveFixtures()],
  test: {
    environment: 'jsdom',
    setupFiles: ['src/test-setup.ts'],
    exclude: [...configDefaults.exclude, 'e2e/**'],
  },
})
