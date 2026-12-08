import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Montana ride: built into /montana/ of the GitHub Pages site (kidgonemad.github.io/cylartaylor/montana/)
export default defineConfig({
  plugins: [react()],
  base: '/cylartaylor/montana/',
  build: { outDir: '../montana', emptyOutDir: true },
})
