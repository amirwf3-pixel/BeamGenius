#!/usr/bin/env python3
"""Local validation of the Cloudflare Workers adapter on plain CPython.

This harness exercises the adapter in ``src/worker.py`` — the asset-routing
middleware, the preserved routes, the API contract, and the strict-JSON 422
behaviour — without the workerd runtime. It stubs the ``workers`` runtime
module and backs the ``ASSETS`` binding with the real ``webapp/static``
directory from this repository.

This does NOT replace ``pywrangler dev`` validation (which runs the real
workerd + Pyodide runtime and is executed by the CI job defined in
``.github/workflows/ci.yml``). It exists so the adapter's own logic can be
re-checked on any machine with the project's Python dependencies installed.

Usage (from the repository root or this directory):

    python deploy/cloudflare-workers/validate_adapter_local.py
"""

from __future__ import annotations

import json
import mimetypes
import statistics
import sys
import time
import types
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
STATIC_DIR = REPO_ROOT / "webapp" / "static"

for _path in (str(REPO_ROOT), str(REPO_ROOT / "src"), str(HERE / "src")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from fastapi.testclient import TestClient  # noqa: E402

from beamgenius.report import SCHEMA_VERSION  # noqa: E402

# --------------------------------------------------------------------------
# Stub the `workers` runtime module before importing the worker under test.
# --------------------------------------------------------------------------


class _FakeAssetResponse:
    """Mimics the runtime SDK Response returned by env.ASSETS.fetch()."""

    def __init__(self, path: Path) -> None:
        self.status = 200
        self._body = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        # Include content-length so the adapter's header handling is exercised.
        self.headers: dict[str, str] = {
            "content-type": content_type,
            "content-length": str(len(self._body)),
        }

    async def bytes(self) -> bytes:
        return self._body


class _FakeAssets:
    async def fetch(self, url: str) -> _FakeAssetResponse:
        marker = "https://assets.local"
        assert url.startswith(marker), f"unexpected asset URL: {url}"
        rel = url[len(marker) :].lstrip("/")
        target = (STATIC_DIR / rel).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            raise FileNotFoundError(url)
        return _FakeAssetResponse(target)


class _FakeEnv:
    ASSETS = _FakeAssets()


def _entrypoint(app: Any) -> Any:
    """Stand-in for workers.asgi.entrypoint: return the ASGI app directly."""
    return app


_workers_mod = types.ModuleType("workers")
_asgi_mod = types.ModuleType("workers.asgi")
_asgi_mod.entrypoint = _entrypoint
_workers_mod.asgi = _asgi_mod
sys.modules["workers"] = _workers_mod
sys.modules["workers.asgi"] = _asgi_mod

import worker  # noqa: E402  (the adapter under test)

asgi_app = worker.Default


async def _app_with_env(scope: dict, receive: Any, send: Any) -> None:
    # request_to_scope() in the real runtime injects `env`; mirror that here.
    scope["env"] = _FakeEnv()
    await asgi_app(scope, receive, send)


client = TestClient(_app_with_env)

# The exact fixture used by tests_web (README "Verified sample run").
FIXTURE_REQUEST: dict[str, Any] = {
    "bw_mm": 400,
    "h_mm": 500,
    "d_effective_mm": 435,
    "clear_cover_mm": 40,
    "fc_prime_mpa": 35,
    "fy_mpa": 400,
    "mu_nmm": 150000000,
    "vu_n": 150000,
    "aggregate_size_mm": 20,
    "exposure": "NOT_EXPOSED",
    "member_class": "BEAM",
    "reinforcement_type": "LONGITUDINAL",
    "support_type": "SIMPLE",
    "anchorage_length_mm": 600,
    "tie_diameter_mm": 10,
    "tie_clear_spacing_mm": 100,
}

FAVICON_MARKER = '<link rel="icon" href="data:image/svg+xml'

_failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "ok" if condition else "FAIL"
    line = f"  [{status}] {name}"
    if detail and not condition:
        line += f" — {detail}"
    print(line)
    if not condition:
        _failures.append(name)


def strict_json_loads(text: str) -> Any:
    def _reject(constant: str) -> Any:
        raise ValueError(f"non-strict JSON constant: {constant}")

    return json.loads(text, parse_constant=_reject)


def main() -> int:
    print("BeamGenius Cloudflare adapter — local validation (simulated ASSETS)")
    print(f"static store: {STATIC_DIR}")
    print(f"report schema version: {SCHEMA_VERSION}")
    print()

    # --- Frontend routes served from the ASSETS binding -------------------
    print("Frontend routes:")
    for path in ("/", "/app"):
        response = client.get(path)
        check(
            f"GET {path} -> 200 text/html with inline favicon",
            response.status_code == 200
            and "text/html" in response.headers.get("content-type", "")
            and FAVICON_MARKER in response.text,
            f"status={response.status_code}",
        )

    css = client.get("/static/styles.css")
    check(
        "GET /static/styles.css -> 200 text/css",
        css.status_code == 200
        and css.headers.get("content-type", "").startswith("text/css")
        and len(css.content) > 1000,
        f"status={css.status_code} ct={css.headers.get('content-type')}",
    )
    encoding_ok = "content-encoding" not in css.headers
    length_header = css.headers.get("content-length")
    length_ok = length_header is None or int(length_header) == len(css.content)
    check(
        "css response has no stale content-encoding/content-length mismatch",
        encoding_ok and length_ok,
        str(dict(css.headers)),
    )

    js = client.get("/static/app.js")
    check(
        "GET /static/app.js -> 200 javascript, non-empty",
        js.status_code == 200
        and "javascript" in js.headers.get("content-type", "")
        and len(js.content) > 1000,
        f"status={js.status_code}",
    )

    # --- API routes reach the existing FastAPI application ----------------
    print("API routes:")
    health = client.get("/api/health")
    health_payload = health.json() if health.status_code == 200 else {}
    check(
        "GET /api/health -> 200 with schema version",
        health.status_code == 200
        and health_payload.get("status") == "ok"
        and health_payload.get("service") == "beamgenius-web"
        and health_payload.get("report_schema_version") == SCHEMA_VERSION,
        f"status={health.status_code} payload={health_payload}",
    )

    docs = client.get("/docs")
    check(
        "GET /docs -> 200 (FastAPI interactive docs)",
        docs.status_code == 200 and b"swagger" in docs.content.lower(),
        f"status={docs.status_code}",
    )

    openapi = client.get("/openapi.json")
    check(
        "GET /openapi.json -> 200",
        openapi.status_code == 200 and "paths" in openapi.json(),
        f"status={openapi.status_code}",
    )

    # --- Deterministic design request -------------------------------------
    print("Design request (README fixture, deterministic result):")
    timings_ms: list[float] = []
    design = None
    for _ in range(5):
        start = time.perf_counter()
        design = client.post("/api/design", json=FIXTURE_REQUEST)
        timings_ms.append((time.perf_counter() - start) * 1000)
    assert design is not None
    check(
        "POST /api/design -> 200",
        design.status_code == 200,
        f"status={design.status_code} body={design.text[:300]}",
    )
    body = design.json()
    report = body.get("report", {})
    check(
        "report matches frozen contract "
        "(schema/overall_status/is_finalizable/construction_readiness)",
        report.get("report_kind") == "beam_design_orchestration"
        and str(report.get("schema_version")) == SCHEMA_VERSION
        and report.get("overall_status") == "PASS"
        and report.get("is_finalizable") is True
        and report.get("recommendation_status", {}).get("is_finalizable") is True
        and report.get("recommendation_status", {}).get("construction_readiness")
        == "NOT_ESTABLISHED"
        and "overall_status: PASS" in body.get("text_report", ""),
        json.dumps(
            {
                "schema_version": report.get("schema_version"),
                "overall_status": report.get("overall_status"),
                "is_finalizable": report.get("is_finalizable"),
            }
        ),
    )
    print(
        "  timing (wall, simulated ASSETS, CPython): "
        f"median={statistics.median(timings_ms):.2f} ms "
        f"min={min(timings_ms):.2f} max={max(timings_ms):.2f}"
    )

    # --- Strict HTTP 422 for invalid and non-finite inputs ----------------
    print("Strict validation (422):")
    invalid = client.post(
        "/api/design", json={**FIXTURE_REQUEST, "bw_mm": "not-a-number"}
    )
    check(
        "invalid type -> 422 strict JSON",
        invalid.status_code == 422
        and strict_json_loads(invalid.text) is not None,
        f"status={invalid.status_code} body={invalid.text[:200]}",
    )

    for literal, expected_marker in (
        ("NaN", "nan"),
        ("Infinity", "inf"),
        ("-Infinity", "inf"),
    ):
        # Build the body with a raw (non-strict) JSON literal for bw_mm.
        rest = json.dumps(
            {k: v for k, v in FIXTURE_REQUEST.items() if k != "bw_mm"}
        )
        raw = '{"bw_mm": ' + literal + ", " + rest[1:]
        response = client.post(
            "/api/design", content=raw, headers={"content-type": "application/json"}
        )
        check(
            f"raw {literal} body -> 422 strict JSON with '{expected_marker}'",
            response.status_code == 422
            and expected_marker in response.text
            and strict_json_loads(response.text) is not None,
            f"status={response.status_code} body={response.text[:200]}",
        )

    print()
    if _failures:
        print(f"RESULT: FAIL ({len(_failures)} check(s) failed)")
        for name in _failures:
            print(f"  - {name}")
        return 1
    print("RESULT: all adapter checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
