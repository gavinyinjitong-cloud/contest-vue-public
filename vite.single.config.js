import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 单文件交互原型：mock 数据、hash 路由、所有 JS/CSS/图片内联
export default defineConfig({
  plugins: [vue()],
  base: './',
  build: {
    outDir: 'dist-single',
    sourcemap: false,
    cssCodeSplit: false,
    assetsInlineLimit: 100000000,
    chunkSizeWarningLimit: 2000,
    rollupOptions: {
      output: {
        inlineDynamicImports: true,
      },
    },
  },
})
