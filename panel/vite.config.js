import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// `npm run dev` proxies /api to a running MacDeck server; `npm run build` writes the panel
// into the Python package so the server can serve it.
export default defineConfig({
  plugins: [react({ jsxRuntime: 'automatic' })],
  base: './',
  build: { outDir: '../server/macdeck/static', emptyOutDir: true },
  server: { proxy: { '/api': 'http://127.0.0.1:8765' } },
})
