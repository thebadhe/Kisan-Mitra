import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  const { BACKEND_TARGET } = loadEnv(mode, process.cwd(), 'BACKEND_')
  const proxy = { '/api': BACKEND_TARGET ?? 'http://127.0.0.1:8000' }
  return {
    plugins: [react(), tailwind()],
    server: { host: true, port: 3000, strictPort: true, allowedHosts: true, proxy },
    preview: { host: true, port: 3000, strictPort: true, allowedHosts: true, proxy },
  }
})
