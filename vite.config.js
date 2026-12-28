import { defineConfig } from 'vite'

// The fake engine is only compiled in for `vite dev`, or for a build made with MOCK=1.
export default defineConfig(({ command }) => ({
  base: './',
  define: { __MOCK__: JSON.stringify(command === 'serve' || process.env.MOCK === '1') },
  // `assets/` in the output belongs to public/assets (models, textures); code goes to `code/`.
  build: { target: 'es2022', outDir: 'dist', assetsDir: 'code', chunkSizeWarningLimit: 1200 },
  server: { host: true },
}))
