import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev server chạy ở :5173, proxy /api sang FastAPI ở :8000
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
});
