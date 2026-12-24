# 0034. Two environments, no staging on the PC; image layers by how often they change

- Status: Accepted (amends ADR 0012: "stg on the PC" is gone)
- Date: 2026-12-25
- Decided by: owner for the two environments and for removing what is not used ("chỉ có 2 môi trường, 1 dev/local và 1 production", "ko
  dùng thì xóa đi"); the image layers, the clean-up and the cache limit proposed by the agent, ordered by the owner

## Context
The disk of the owner's PC was full. Docker held 27.6 GB, 16.1 GB of it build cache made in seven days, nearly all by this repository:

| Step of a build | Layers | GB |
|---|---|---|
| server: `COPY --from=build /app /app`, libraries and code together | 37 | 8.0 |
| web: `npm ci` | 11 | 4.1 |
| server: `uv sync` | 45 | 2.5 |

Development builds no image (`scripts/dev`: only Postgres runs in Docker). `e2e.py` and `upgrade_rehearsal.py` do, from the production
Dockerfiles. Measured on a copy: one changed line of server code stored 228 MB, because the 1 MB of code shared a layer with 160 MB of
libraries; a new version number stored 915 MB, because it stands in `package.json`, `pyproject.toml` and the lock files, which the steps that
install the libraries read. Old image tags were never removed on the PC, only on the VPS (`update.sh`).

The PC also ran a third environment, `devhub-stg` (`scripts/stg`, 2026-12-17). Nobody had used it since the five seconds of its sample data. Its proxy could not
start since the folder was renamed, and its server and database started with Docker every time.

## Decision
1. **Two environments:** development on the PC (`scripts/dev`), production on the VPS. `scripts/stg` is removed. The production images are
   tried on the PC by `e2e.py` and `upgrade_rehearsal.py`, whose stacks are removed after the run, or by hand with `docker compose up`.
2. **A layer holds what changes together.** In the server image the libraries are copied alone, the code after them. The project is no longer
   installed in the virtualenv; `PYTHONPATH=/app` lets `alembic` import it.
3. **Our version number is taken out of the manifests** in a small first stage of both Dockerfiles, so only a changed dependency installs
   the libraries again.
4. **`e2e.py` and `upgrade_rehearsal.py` remove the images of older versions** at their end (`scripts/e2e_support/old_images.py`).
5. **The build cache is limited by Docker, not by our scripts:** it is shared by all projects of the PC. 5 GB instead of 20 GB, a setting
   of Docker Desktop (`deploy/CLAUDE.md`, "What runs in Docker on the PC").

## Consequences
- One changed line of server code stores 1 MB and builds in 3 s (was 228 MB, 12 s); a new version number 10 MB and 16 s (was 915 MB, 90 s).
  The VPS builds the same files, so its deploys gain the same.
- A code change sends 1 MB of new layers, which helps when images come from a registry one day (plan 006 I8).
- Nobody can look at the production images with sample data by one click any more; `docker compose up -d --build --wait` does it without the data.
- `DEVHUB_ENVIRONMENT=stg` still works as a name for a key prefix; nothing sets it. Objects under `devhub/stg/` in the bucket, if any, were not looked at.
- Undo: `git revert`; the images hold no state.

## Alternatives considered
- Prune the build cache at the end of each test: it would delete the cache of other projects, and every run would download all libraries again.
- Only split the server's layer: a release would still store 915 MB, and there were five in a week.
- Keep `scripts/stg` and repair it: `e2e.py` tests the same images on every push, with more scenarios than anybody clicks through.
