#!/usr/bin/env bash
# Reproducible Cloudflare Workers validation for BeamGenius V1.
#
# Runs the official pywrangler workflow end to end:
#   1. `pywrangler sync`  — vendor Pyodide-compatible packages (python_modules)
#   2. `pywrangler dev`   — start the real workerd + Pyodide local runtime
#   3. HTTP checks        — /, /app, /static/*, /api/health, /docs
#   4. One deterministic /api/design request (README fixture) + timings
#   5. Strict HTTP 422 for invalid and raw NaN/Infinity/-Infinity bodies
#
# Prerequisites: uv, Node.js >= 20 (for npx wrangler), Python 3.14 on PATH,
# and network access to PyPI, GitHub releases, npm, index.pyodide.org and
# pyodide-capnp-bin.edgeworker.net (workerd downloads its Pyodide bundle on
# first run).
#
# NOTE: local `wrangler dev` does NOT enforce the Workers free-plan CPU
# limit (10 ms/request). The timings printed below are local wall-clock
# measurements only and are never proof of production CPU compliance.
set -euo pipefail

cd "$(dirname "$0")"
REPO_ROOT="$(cd ../.. && pwd)"
export REPO_ROOT
BASE_URL="http://127.0.0.1:8787"
FIXTURE='{
  "bw_mm": 400, "h_mm": 500, "d_effective_mm": 435, "clear_cover_mm": 40,
  "fc_prime_mpa": 35, "fy_mpa": 400, "mu_nmm": 150000000, "vu_n": 150000,
  "aggregate_size_mm": 20, "exposure": "NOT_EXPOSED", "member_class": "BEAM",
  "reinforcement_type": "LONGITUDINAL", "support_type": "SIMPLE",
  "anchorage_length_mm": 600, "tie_diameter_mm": 10, "tie_clear_spacing_mm": 100
}'
FAIL=0

say() { printf '\n=== %s ===\n' "$*"; }
anno() {
  # Emit a GitHub Actions error annotation (visible via the Checks API even
  # when raw job logs are not fetchable from a restricted environment).
  local msg
  msg=$(printf '%s' "$1" | sed -e 's/%/%25/g' -e 's/\r//g' | tr '\n' '|' | cut -c1-1400)
  echo "::error title=BeamGenius Cloudflare validation::$msg"
}
fail() { printf 'FAIL: %s\n' "$*"; anno "$*"; FAIL=1; }
pass() { printf 'ok:   %s\n' "$*"; }
note() {
  # Non-failure diagnostic (visible via the Checks API annotations).
  local msg
  msg=$(printf '%s' "$1" | sed -e 's/%/%25/g' -e 's/\r//g' | tr '\n' '|' | cut -c1-1400)
  echo "::notice title=BeamGenius Cloudflare metrics::$msg"
}

run_stage() {
  local name="$1"; shift
  local log="/tmp/beamgenius-stage.log"
  printf 'running: %s\n' "$name"
  if "$@" >"$log" 2>&1; then
    pass "$name"
    return 0
  fi
  local code=$?
  echo "----- $name (log tail) -----"
  tail -n 80 "$log" || true
  anno "$name failed (exit $code): $(tail -c 1200 "$log")"
  exit 1
}

say "1/5 pywrangler sync (vendor Pyodide packages)"
run_stage "pywrangler sync" uv run pywrangler sync
if [ -d python_modules ]; then
  echo "python_modules size: $(du -sh python_modules | cut -f1)"
  note "pywrangler sync ok; python_modules vendored size: $(du -sh python_modules | cut -f1)"
fi

say "1b/5 bundle dry-run (wrangler deploy --dry-run, no account needed)"
if run_stage "wrangler deploy --dry-run" npx --yes wrangler deploy --dry-run --outdir /tmp/cfbuild; then
  upload=$(grep -o "Total Upload:.*" /tmp/beamgenius-stage.log | head -n 1 || true)
  [ -z "$upload" ] || note "deploy bundle size (python_modules included): $upload"
fi

say "2/5 start local Worker runtime (pywrangler dev)"
setsid uv run pywrangler dev --port 8787 > /tmp/beamgenius-wrangler-dev.log 2>&1 &
DEV_PID=$!
cleanup() {
  kill -- "-$DEV_PID" 2>/dev/null || true
  if [ -f /tmp/beamgenius-wrangler-dev.log ]; then
    upload=$(grep -o "Total Upload:.*" /tmp/beamgenius-wrangler-dev.log | head -n 1 || true)
    [ -z "$upload" ] || note "wrangler bundle: $upload"
    if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
      {
        echo "### pywrangler dev log (tail)"
        echo '```'
        tail -n 50 /tmp/beamgenius-wrangler-dev.log || true
        echo '```'
      } >> "$GITHUB_STEP_SUMMARY"
    fi
  fi
}
trap cleanup EXIT

for _ in $(seq 1 120); do
  if curl -sf "$BASE_URL/api/health" > /dev/null 2>&1; then
    break
  fi
  if ! kill -0 "$DEV_PID" 2>/dev/null; then
    echo "pywrangler dev exited early; log:"
    tail -n 120 /tmp/beamgenius-wrangler-dev.log || true
    anno "pywrangler dev exited early: $(tail -c 1200 /tmp/beamgenius-wrangler-dev.log)"
    exit 1
  fi
  sleep 1
done
curl -sf "$BASE_URL/api/health" > /dev/null || {
  echo "worker did not become healthy within 120s; log:"
  tail -n 120 /tmp/beamgenius-wrangler-dev.log || true
  anno "worker not healthy within 120s: $(tail -c 1200 /tmp/beamgenius-wrangler-dev.log)"
  exit 1
}
pass "worker runtime is up at $BASE_URL"

say "3/5 frontend + API route checks"
code=$(curl -s -o /tmp/cf_index.html -w '%{http_code}' "$BASE_URL/")
[ "$code" = "200" ] && grep -q '<link rel="icon" href="data:image/svg+xml' /tmp/cf_index.html \
  && pass "GET / -> 200 html + inline favicon" || fail "GET / (status=$code)"

code=$(curl -s -o /tmp/cf_app.html -w '%{http_code}' "$BASE_URL/app")
[ "$code" = "200" ] && grep -q '<link rel="icon" href="data:image/svg+xml' /tmp/cf_app.html \
  && pass "GET /app -> 200 html + inline favicon" || fail "GET /app (status=$code)"

code=$(curl -s -o /tmp/cf_styles.css -w '%{http_code}' -D /tmp/cf_styles.hdr "$BASE_URL/static/styles.css")
ct=$(grep -i '^content-type:' /tmp/cf_styles.hdr | tr -d '\r' || true)
[ "$code" = "200" ] && echo "$ct" | grep -qi 'text/css' && [ -s /tmp/cf_styles.css ] \
  && pass "GET /static/styles.css -> 200 text/css" || fail "GET /static/styles.css (status=$code ct=$ct)"

code=$(curl -s -o /tmp/cf_app.js -w '%{http_code}' "$BASE_URL/static/app.js")
[ "$code" = "200" ] && [ -s /tmp/cf_app.js ] && node --check /tmp/cf_app.js \
  && pass "GET /static/app.js -> 200, JS syntax ok" || fail "GET /static/app.js (status=$code)"

health=$(curl -s "$BASE_URL/api/health")
echo "$health" | grep -q '"status":"ok"' && echo "$health" | grep -q '"service":"beamgenius-web"' \
  && pass "GET /api/health -> $health" || fail "GET /api/health -> $health"

code=$(curl -s -o /tmp/cf_docs.html -w '%{http_code}' "$BASE_URL/docs")
[ "$code" = "200" ] && grep -qi swagger /tmp/cf_docs.html \
  && pass "GET /docs -> 200 (FastAPI docs)" || fail "GET /docs (status=$code)"

say "4/5 deterministic /api/design request + timings"
# Wall-clock timings only; local dev does not enforce the 10 ms free-plan CPU cap.
design_http=0
TIMINGS=""
for i in 1 2 3 4 5; do
  out=$(curl -s -o /tmp/cf_design.json -w '%{http_code} %{time_total}' \
      -H 'content-type: application/json' -d "$FIXTURE" "$BASE_URL/api/design")
  http=${out%% *}
  t=${out##* }
  ms=$(awk "BEGIN {printf \"%.1f\", $t * 1000}")
  echo "design request $i: http=$http $ms ms wall"
  TIMINGS="${TIMINGS}req$i=${http}:${ms}ms "
  [ "$http" = "200" ] || design_http=$http
done
[ "$design_http" = "0" ] || fail "POST /api/design -> HTTP $design_http"
note "local workerd design wall-clock timings (NOT production CPU proof): $TIMINGS"
if python3 - > /tmp/cf_contract.txt 2>&1 <<'PY'
import json, os, sys
body = json.load(open("/tmp/cf_design.json"))
report = body.get("report", {})
checks = {
    "schema_version": str(report.get("schema_version")),
    "report_kind": report.get("report_kind"),
    "overall_status": report.get("overall_status"),
    "is_finalizable": report.get("is_finalizable"),
    "construction_readiness": report.get("recommendation_status", {}).get("construction_readiness"),
    "text_has_pass": "overall_status: PASS" in body.get("text_report", ""),
}
print("design report facts:", json.dumps(checks))
expected_kind = "beam_design_orchestration"
ok = (
    checks["report_kind"] == expected_kind
    and checks["overall_status"] == "PASS"
    and checks["is_finalizable"] is True
    and checks["construction_readiness"] == "NOT_ESTABLISHED"
    and checks["text_has_pass"]
)
# Schema version is compared against the engine's canonical constant.
sys.path.insert(0, os.path.join(os.environ["REPO_ROOT"], "src"))
from beamgenius.report import SCHEMA_VERSION
ok = ok and checks["schema_version"] == SCHEMA_VERSION
print(f"expected schema_version={SCHEMA_VERSION}")
sys.exit(0 if ok else 1)
PY
then
  cat /tmp/cf_contract.txt
  pass "design response matches frozen contract"
else
  cat /tmp/cf_contract.txt
  fail "design response contract: $(tail -c 900 /tmp/cf_contract.txt)"
fi

say "5/5 strict HTTP 422 for invalid and non-finite inputs"
code=$(curl -s -o /tmp/cf_422a.json -w '%{http_code}' \
  -H 'content-type: application/json' \
  -d '{"bw_mm": "not-a-number", "h_mm": 500, "clear_cover_mm": 40, "fc_prime_mpa": 35, "fy_mpa": 400, "mu_nmm": 1, "vu_n": 1, "aggregate_size_mm": 20}' \
  "$BASE_URL/api/design")
if [ "$code" = "422" ] && python3 -c 'import json; json.load(open("/tmp/cf_422a.json"))'; then
  pass "invalid type -> 422 strict JSON"
else
  fail "invalid type (status=$code)"
fi

for literal in NaN Infinity -Infinity; do
  code=$(curl -s -o /tmp/cf_422b.json -w '%{http_code}' \
    -H 'content-type: application/json' \
    -d "{\"bw_mm\": $literal, \"h_mm\": 500, \"clear_cover_mm\": 40, \"fc_prime_mpa\": 35, \"fy_mpa\": 400, \"mu_nmm\": 1, \"vu_n\": 1, \"aggregate_size_mm\": 20}" \
    "$BASE_URL/api/design")
  strict=0
  python3 - "$literal" <<'PY' || strict=$?
import json, sys
def reject(c):
    raise ValueError(c)
try:
    data = json.load(open("/tmp/cf_422b.json"), parse_constant=reject)
except (ValueError, OSError):
    sys.exit(1)
sys.exit(0 if data else 1)
PY
  if [ "$code" = "422" ] && [ "$strict" = "0" ]; then
    pass "raw $literal -> 422 strict JSON"
  else
    fail "raw $literal (status=$code strict_exit=$strict body=$(head -c 200 /tmp/cf_422b.json 2>/dev/null))"
  fi
done

say "result"
if [ "$FAIL" -ne 0 ]; then
  echo "VALIDATION FAILED"
  exit 1
fi
echo "ALL CLOUDFLARE WORKER CHECKS PASSED (local runtime; wall-clock timings only)"
