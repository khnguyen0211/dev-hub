// Vite build and dev server. Two pages: the app (index.html) and the landing page (landing.html, plan 011), which share styles and fonts. In dev, the backend paths go to a local server (DEVHUB_DEV_API, default :8765).
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const api = process.env.DEVHUB_DEV_API ?? "http://127.0.0.1:8765";

// The same paths as `@backend` in deploy/Caddyfile: REST, MCP and the OAuth endpoints at the root of the origin.
const BACKEND = ["/api", "/mcp", "/.well-known", "/register", "/authorize", "/token", "/revoke"];

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 5173, proxy: Object.fromEntries(BACKEND.map((path) => [`^${path.replace(".", "\\.")}(/|\\?|$)`, api])) },
  build: {
    sourcemap: false,
    rollupOptions: { input: { app: "index.html", landing: "landing.html" } },
    chunkSizeWarningLimit: 900,
    // Fonts are never inlined as data: URLs: the proxy's CSP allows fonts from 'self' only (deploy/Caddyfile).
    assetsInlineLimit: (file) => (/\.(woff2?|ttf|otf)$/.test(file) ? false : undefined),
  },
  test: { environment: "jsdom", include: ["src/**/*.test.{ts,tsx}"] },
});
