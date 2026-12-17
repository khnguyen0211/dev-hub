# dev-hub proxy image: the web app built with Node, served by Caddy, which also proxies /api and /mcp to the
# server. The Caddyfile is mounted from deploy/ by compose. Build: docker compose build proxy (context: web/).
FROM node:24-alpine AS build
WORKDIR /web
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

FROM caddy:2.11.9-alpine
COPY --from=build /web/dist /srv
# Non-root: the caddy binary carries cap_net_bind_service for ports 80/443. Empty named volumes mounted at
# /data and /config take this ownership on first use.
RUN mkdir -p /data/caddy /config/caddy && chown -R 1000:1000 /data /config
USER 1000
