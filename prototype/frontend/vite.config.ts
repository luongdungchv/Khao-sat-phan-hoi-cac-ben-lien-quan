import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Bản build được backend FastAPI phục vụ tại "/"; khi phát triển, /api chuyển sang backend ở cổng 8765.
export default defineConfig({
  plugins: [react()],
  build: { outDir: "../ung_dung/static", emptyOutDir: true, chunkSizeWarningLimit: 2500 },
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8765" } },
});
