// 脚本路径: frontend/vite.config.ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src')
    }
  },
  // Core Build Config
  build: {
    // 1. Auto clean output directory
    emptyOutDir: true,
    // 2. Output build artifacts to backend static directory
    // Running `npm run build` will make FastAPI ready to serve it
    outDir: '../backend/static',
  },
  // Dev Server Config
  server: {
    // Port
    port: 5173,
    // 3. API Proxy (Key for Dev)
    // Solves CORS when Frontend(5173) calls Backend(3364)
    proxy: {
      '/api': {
        target: 'http://localhost:3364',
        changeOrigin: true,
        // If backend path also starts with /api, no rewrite needed
        // rewrite: (path) => path.replace(/^\/api/, '')
      }
    }
  }
})