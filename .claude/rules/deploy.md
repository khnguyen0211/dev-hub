---
paths:
  - "deploy/**"
  - "server/Dockerfile"
  - "web/Dockerfile"
  - "compose.yaml"
  - ".github/**"
---
# Deploy and containers

Security baseline: `docs/security.md`. Runbook: `deploy/CLAUDE.md` (from plan 001).

- Production is reached only by the owner, or with the owner's approval in the prompt; the guard asks for
  every remote command. Never put the VPS's IP address, an SSH login (`user@ip`), a key or a password in a committed file;
  the public domain (`dev-hub.cloud`, owner 2026-12-18) is not a secret.
- Only the reverse proxy publishes ports (443, and 80 for the redirect). Postgres and the app stay on the
  internal network.
- Images are pinned by version, run as a non-root user, with a health check and read-only root file system
  where the service allows.
- Configuration comes from the environment; `.env.example` lists every variable with a placeholder and a
  comment. A missing required setting stops the start with a clear message; a wrong optional one disables its
  feature and logs why.
- Data lives in named volumes; a change that could lose data (volume, migration that drops) needs the owner
  and a backup step first.
- Local and production use the same images; differences are only environment values and compose overrides.
