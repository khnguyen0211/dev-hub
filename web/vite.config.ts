// Vite build and dev server. In dev, /api and /mcp go to a local server (DEVHUB_DEV_API, default :8765).
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const api = process.env.DEVHUB_DEV_API ?? "http://127.0.0.1:8765";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 5173, proxy: { "/api": api, "/mcp": api } },
  build: {
    sourcemap: false,
    chunkSizeWarningLimit: 900,
    // Fonts are never inlined as data: URLs: the proxy's CSP allows fonts from 'self' only (deploy/Caddyfile).
    assetsInlineLimit: (file) => (/\.(woff2?|ttf|otf)$/.test(file) ? false : undefined),
  },
  test: { environment: "jsdom", include: ["src/**/*.test.{ts,tsx}"] },
});
