import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://localhost:8013",
      "/mcp": "http://localhost:8013",
      "/health": "http://localhost:8013",
    },
  },
});
