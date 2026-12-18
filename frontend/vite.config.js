import path from "node:path";
import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const root = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(root, "./src") } },
  // Without VITE_API_URL the app calls /api, which reaches `python backend/run_local.py`
  build: {
    rollupOptions: {
      output: {
        // Separate, cacheable vendor files that download in parallel
        manualChunks(id) {
          if (/node_modules\/(react|react-dom|scheduler)\//.test(id)) return "react";
          if (/node_modules\/(motion|motion-dom|motion-utils|framer-motion)\//.test(id)) return "motion";
        },
      },
    },
  },
  server: { proxy: { "/api": "http://localhost:8000" } },
});
