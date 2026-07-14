import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// base: './' - נתיבים יחסיים, כדי שהאתר יעבוד גם תחת תת-נתיב ב-GitHub Pages
export default defineConfig({
  plugins: [react()],
  base: './',
})
