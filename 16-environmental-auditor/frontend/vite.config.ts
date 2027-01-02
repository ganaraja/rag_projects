import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://localhost:8015",
      "/mcp": "http://localhost:8015",
      "/health": "http://localhost:8015",
    },
  },
});
