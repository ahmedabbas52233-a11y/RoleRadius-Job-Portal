import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Proxy all /api requests to Django — cookies work because it's same-origin
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        secure: false,
      },
    },
  },
  build: {
    target: 'es2020',
    cssCodeSplit: true,
    // Split vendor libraries into their own chunk so the browser can cache
    // React/Router/etc. across deploys — only the app-code chunk changes
    // (and needs re-downloading) when you ship a feature update.
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            { name: 'vendor-react', test: /node_modules[\\/](react|react-dom|scheduler|react-router|react-router-dom)[\\/]/ },
            { name: 'vendor-ui', test: /node_modules[\\/](lucide-react|react-hot-toast|goober)[\\/]/ },
          ],
        },
      },
    },
    // Surface a warning if any chunk balloons unexpectedly instead of
    // silently shipping a huge bundle
    chunkSizeWarningLimit: 600,
  },
})
