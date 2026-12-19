# BeamGenius V1 on Cloudflare Workers (deployment candidate)

Status: **candidate — not deployed.** No Cloudflare account is connected and no
public `workers.dev` URL exists yet. This document describes the architecture
that was built, how to validate it, and the exact manual dashboard steps that
remain.

## 1. Architecture

```
Browser
  │
  ▼
Cloudflare Worker "beamgenius"  (Python Workers runtime: workerd + Pyodide)
  ├── env.ASSETS  ──────────────► Workers Static Assets (webapp/static)
  │                                 /            → index.html
  │                                 /app         → app.html
  │                                 /static/*    → styles.css, app.js, …
  └── workers.asgi entrypoint ──► existing FastAPI app (webapp/main.py)
                                    /api/health
                                    /api/design  → webapp/adapter.py → frozen engine
                                    /docs, /openapi.json, /redoc
```

Components (all under `deploy/cloudflare-workers/`):

| File | Purpose |
|---|---|
| `src/worker.py` | The isolated adapter: wraps the **existing** FastAPI app with `workers.asgi.entrypoint`, and serves frontend paths from the `ASSETS` binding via a small ASGI middleware. Contains **no** engineering logic and modifies no existing code. |
| `wrangler.jsonc` | Worker name `beamgenius`, `main: src/worker.py`, `compatibility_flags: ["python_workers"]`, `assets.directory: ../../webapp/static` with `binding: ASSETS` and `run_worker_first: true`. |
| `pyproject.toml` | Worker-only project: `fastapi<0.142` (see §7), `beamgenius` as a path dependency on the repository root (provides `src/beamgenius` **and** `webapp` in one wheel), dev group `workers-py` + `workers-runtime-sdk`. |
| `ci_validate.sh` | Reproducible end-to-end validation: `pywrangler sync` → `pywrangler dev` → HTTP checks → deterministic design request with timings → strict 422 checks. Runs in CI (`.github/workflows/ci.yml`, job `Cloudflare Workers validation`) and on any normal developer machine. |
| `validate_adapter_local.py` | Adapter-logic harness that runs on plain CPython with a simulated `ASSETS` binding (no workerd). Used as a fast CI pre-check; it does not replace the real-runtime job. |
| `.gitignore` | Keeps `.venv/`, `.venv-workers/`, `python_modules/`, `uv.lock`, `pylock.toml`, `.wrangler/` out of git. |

Design constraints honoured:

- Routes are unchanged: `/`, `/app`, `/static/*`, `/api/health`, `/api/design`,
  `/docs` (verified locally), `/openapi.json`, `/redoc`.
- Static files are served from Workers Static Assets — the worker never reads
  the filesystem for frontend files (unlike local Uvicorn `FileResponse` /
  `StaticFiles`).
- No database, auth, telemetry, or paid services. `observability` is not
  enabled. No engineering calculation source, test, or evidence file changed.

## 2. Local prerequisites

- **uv** — `python -m pip install uv` (or the Astral installer)
- **Node.js ≥ 20** (wrangler runs via `npx`; validated with Node 22)
- **Python 3.14 on PATH as `python3.14`** — the wrangler `compatibility_date`
  `2026-12-01` selects Python 3.14 for Python Workers, and pywrangler creates
  its venvs with that exact version
- Network egress to: `pypi.org`, `files.pythonhosted.org`,
  `registry.npmjs.org`, `github.com` **release assets** (uv's CPython builds),
  `index.pyodide.org` (dependency resolution), and
  `pyodide-capnp-bin.edgeworker.net` (workerd downloads its Pyodide runtime
  bundle on first run, ~14 MB, cached afterwards)

> Note: sandboxed/restricted egress environments that block any of the hosts
> above cannot run the real-runtime validation. The adapter can still be
> validated with `validate_adapter_local.py` in such environments.

## 3. Local validation commands

From the repository root:

```bash
# Fast adapter-logic check (no workerd, simulated ASSETS):
python deploy/cloudflare-workers/validate_adapter_local.py

# Full real-runtime validation (sync + workerd + endpoint/timing checks):
deploy/cloudflare-workers/ci_validate.sh
```

`ci_validate.sh` performs, in order:

1. `uv run pywrangler sync` — resolves `fastapi<0.142` + `beamgenius` for the
   Pyodide platform into `python_modules/` (prints the vendored size).
1b. `npx wrangler deploy --dry-run` — builds the exact deploy bundle with
   `python_modules` included and records the `Total Upload` size (no
   Cloudflare account required).
2. `uv run pywrangler dev --port 8787` — starts the real workerd + Pyodide
   local runtime in the background.
3. GET checks: `/`, `/app` (HTML + inline favicon), `/static/styles.css`
   (text/css), `/static/app.js` (syntax-checked with `node --check`),
   `/api/health`, `/docs`.
4. Five POSTs of the deterministic README fixture to `/api/design`, each with
   a printed wall-clock timing, then a contract check: schema version equals
   `beamgenius.report.SCHEMA_VERSION`, `report_kind`, `overall_status: PASS`,
   `is_finalizable: true`, `construction_readiness: NOT_ESTABLISHED`.
5. Strict HTTP 422 checks: invalid field type and raw `NaN`, `Infinity`,
   `-Infinity` bodies — every 422 body must parse as strict JSON.

Measurements (vendored size, bundle size, request timings) are emitted as
`::notice` annotations so they are readable through the Checks API even when
raw job logs are not accessible.

The same script runs as the `Cloudflare Workers validation` job in GitHub
Actions (`.github/workflows/ci.yml`) on every push/PR, alongside — not
instead of — the Python 3.11/3.14 engine/web/typing/packaging jobs.

## 4. Cloudflare dashboard setup (manual, required)

These steps need a Cloudflare account and have **not** been performed:

1. Log in to the Cloudflare dashboard → **Workers & Pages** → **Create** →
   **Import** (or **Create Worker** for a blank upload).
2. Connect it to GitHub and select the repository `amirwf3-pixel/BeamGenius`.
3. Give the Worker the fixed name **`beamgenius`** (this yields the stable
   URL `beamgenius.<account>.workers.dev`).
4. Ensure the Python Workers runtime is enabled for the account (Python
   Workers are generally available; no paid plan is required to create the
   Worker).
5. Deploy once from the dashboard to provision the `workers.dev` subdomain.
   (Deployment itself is covered by §5.)

## 5. GitHub integration and production branch configuration

In **Workers & Pages → your Worker → Settings → Builds & Deployments →
Connect to Git** (Cloudflare Workers Builds):

1. Select repository `amirwf3-pixel/BeamGenius`.
2. **Production branch:** `main` (only `main` deploys to production; the
   `deploy/cloudflare-workers-v1` PR branch is for review/validation only).
3. **Root directory:** repository root (default).
4. **Build command:**

   ```bash
   pip install uv && cd deploy/cloudflare-workers && uv run pywrangler sync
   ```

5. **Deploy command:**

   ```bash
   cd deploy/cloudflare-workers && npx wrangler deploy
   ```

6. Leave preview/staging deploys pointed at the same configuration if desired;
   never point production at a non-`main` branch.
7. Verify the first build log shows: pyodide package resolution, the
   `python_modules/` vendoring step, and `wrangler deploy` uploading the
   Worker named `beamgenius` with the `ASSETS` binding.

If the Workers Builds image does not already provide a suitable Python, adjust
the build command to install one first (e.g. via `uv python install 3.14`);
check the current Workers Builds documentation for the image's toolchain.

## 6. Deployment and rollback

- **Deploy:** every push to `main` triggers Workers Builds (production
  branch), which runs the build command then `wrangler deploy`.
- **Manual deploy from a workstation:**

  ```bash
  cd deploy/cloudflare-workers
  uv run pywrangler sync
  uv run pywrangler deploy        # requires `wrangler login` or CLOUDFLARE_API_TOKEN
  ```

- **Rollback:**
  - Dashboard: **Deployments** → select the last good deployment →
    **Rollback** (instant, does not require git).
  - Git: revert the offending merge commit on `main` and let the integration
    redeploy (audit-friendly; preferred for engineering releases).
- **Static assets** redeploy together with the Worker (they are versioned with
  each deployment).

## 7. Free-plan limits (and what they mean here)

Per the official limits page (<https://developers.cloudflare.com/workers/platform/limits/>),
Workers **Free** currently documents:

- **10 ms CPU time per request** — the critical one for `/api/design`.
  Local `wrangler dev` does **not** enforce this cap; timings printed by
  `ci_validate.sh` are wall-clock only.
- 100,000 requests/day, 128 MB memory per isolate.
- **Bundle size:** the measured deploy bundle (with `python_modules`) is
  **11,086 KiB uncompressed / 2,675 KiB gzipped** (`Total Upload` from
  `wrangler deploy --dry-run`, CI notice), from a 13 MB vendored
  `python_modules/`. That fits within the historically documented 3 MiB
  gzipped free-plan script limit — with only ~10 % headroom — so verify the
  live limits page before launch. Static assets (4 files, ~225 KB) upload
  separately.

**CPU feasibility verdict:** *not established.* Measured on this repository's
local CPython 3.11 environment, one `/api/design` request costs ≈ **4.0 ms**
(engine + report) + ≈ 1.7 ms (JSON serialization of the ~250 KB report) ≈
**5.8 ms** median server-side. In the real workerd + Pyodide local runtime
(CI), five consecutive fixture requests measured **25.6–54.6 ms wall-clock**
(cold ~55 ms, warm ~26 ms) — wall-clock, not CPU time, and local dev does not
enforce the 10 ms free-plan CPU cap. Pyodide execution is typically several
times slower than CPython and the free plan allows 10 ms of CPU per request —
so free-plan execution of design requests is **plausible but unproven, and
likely marginal**. Do not treat any local or CI timing as proof of production
CPU compliance; verify on the deployed Worker (e.g. Workers
observability/`wrangler tail` duration + CPU metrics) before relying on the
free plan. A paid Workers plan with a higher CPU limit is the safe fallback.

## 8. Known limitations and engineering disclaimers

Deployment-specific:

- **Not deployed:** no Cloudflare account, no `workers.dev` URL, no production
  verification. All claims here come from repository-side validation only.
- **`fastapi<0.142` pin:** fastapi ≥ 0.142 imports OpenTelemetry code that
  does not import on the Pyodide runtime (upstream Cloudflare example pins the
  same bound). The local Uvicorn deployment is unaffected — it keeps using the
  root project's `[web]` extra with current FastAPI.
- **Environment egress:** real-runtime validation requires the hosts listed in
  §2; restricted sandboxes can only run the simulated-ASSETS harness.
- **`/docs` UI:** FastAPI's docs page itself is served by the Worker, but the
  Swagger UI assets load from a CDN in the browser.
- **No CI weakening:** the existing Python 3.11/3.14 jobs were extended by a
  separate `cloudflare` job only.

Engineering release boundaries (unchanged from the V1 documentation):

- `is_finalizable=True` means modeled mandatory **software** checks passed; it
  does not establish construction readiness or drawing approval.
  `construction_readiness` remains `NOT_ESTABLISHED` in every report.
- No claim of global or economic optimality; the candidate search is bounded
  and reported as such.
- Known validation limits of the V1 closure (browser end-to-end,
  deployment/security/load testing) still apply; this deployment candidate
  adds no new engineering validation.

## 9. Measured numbers (for the record)

| Measurement | Environment | Result |
|---|---|---|
| Engine + report build, one `/api/design` | CPython 3.11, local | median **4.03 ms** (min 3.84, max 11.35) |
| Pydantic request validation | CPython 3.11, local | median 0.01 ms |
| Response JSON serialization (~250 KB) | CPython 3.11, local | median 1.74 ms |
| Full request path via adapter harness (simulated ASSETS) | CPython 3.11, local | median **~10.3 ms** wall |
| `/api/design` ×5 (all HTTP 200) | **workerd + Pyodide**, CI (`ci_validate.sh`) | **25.6–54.6 ms wall** (cold 54.6/52.8, warm 26.7/25.6) — wall-clock only, CPU share unknown |
| Vendored runtime (`python_modules`) | CI sync | **13 MB** |
| Deploy bundle (`wrangler deploy --dry-run`) | CI | **11,086 KiB / gzip 2,675 KiB** |
| Deployed Worker CPU | — | **not measured** (no deployment) |
