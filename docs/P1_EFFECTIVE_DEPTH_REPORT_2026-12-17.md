# BeamGenius P1 Post-Acceptance — Effective-Depth Consistency Investigation (Final Report)

- **Date:** 2026-12-17
- **Branch:** `arena/b9cd291a-beamgenius` @ `ec4d1c4`
- **Scope:** P1 post-acceptance task — investigate the reported effective-depth
  inconsistency on the automatic flexural design path (explicit
  `d_effective_mm = 435` vs the candidate-resolved `442 mm` in the recommended
  `5Φ16` case), build a regression test matrix, fix only confirmed defects, and
  deliver a verdict.
- **Companion document:** `docs/V1_FINAL_QA_REPORT_2026-12-17.md`

---

## 1. Verdict

| Item | Verdict |
|---|---|
| **Effective-depth "inconsistency" (435 vs 442 mm)** | **ACCEPTED** — not a defect. It is documented, intentional frozen behavior: the engine computes `As,design` at the *caller's* design-assumption depth (435) and evaluates each candidate at its *own* physically resolved depth (442 for `5Φ16`). The mismatch surfaces as a single non-blocking `WARNING` diagnostic (`CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY`) and one report limitation ("Effective-depth conflict: …") that never blocks the clean `PASS` (per `V1_FROZEN.md` §8 "WARNING-does-not-block-PASS" and §3's exact `5Φ16` case). Now fully pinned by the M1–M8 regression matrix. |
| **Raw non-finite JSON (`NaN`/`Infinity`/`-Infinity`) → HTTP 500** | **FIXED AND VERIFIED** — a confirmed, reproducible *web-layer* defect (previously recorded as **KI-1** in `V1_FINAL_QA_REPORT_2026-12-17.md` §4.2 and deferred post-V1) was re-surfaced and confirmed during the M4 API probe: Starlette's 422 renderer crashed on the echoed non-finite input and degraded the response to an unhandled `500`. Fixed with a minimal JSON-safe sanitizer in `webapp/main.py` (no engineering-calculation change). Regression test added. |
| **Engineering / buildability sign-off** | **NOT GRANTED** (as with V1 QA). This is a *software* investigation. `constructability_verified` is permanently `False`; the legacy development-length sentinel (bar cutoff, negative bar extension, skin reinforcement, compression wire-tie ψ_r) remains blocked per `AGENTS.md`. Finalizing or building any design to these outputs is a separate owner/engineer decision. |

**Overall P1 verdict: ACCEPTED (depth behavior) + FIXED AND VERIFIED (one web-layer defect).**
No `BLOCKED` items remain within this task's scope. No engine calculation was changed and no depth substitution was introduced.

---

## 2. Reproduction of the reported case (real API path)

Reproduced via the `webapp` `TestClient` → `POST /api/design` using the README
fixture payload: `bw=400`, `h=500`, `d_effective=435`, `fc'=35`, `fy=400`,
`Mu=150e6 N·mm`, `Vu=150e3 N`, clear cover `40`, aggregate `20`, tie `10/100`,
auto longitudinal + auto stirrup, `MABHAS_9_COMPLIANCE`.

Observed outputs (API layer, with `anchorage_length_mm=600` in the fixture):

| Field | Value |
|---|---|
| `overall_status` | `PASS` |
| `is_finalizable` | `True` |
| `recommendation_status` | `FINAL` |
| `recommended_candidate` | `5Φ16` |
| `as_design` (value) | `996.1972627437369 mm²` |
| `selection_rationale.selected_effective_depth` | `442.0 mm` |
| `selection_rationale.selected_capacity` | `153850029.41218084 N·mm` |
| `selection_rationale.selected_capacity_margin` | `3850029.41218084 N·mm` |
| Diagnostics | one `WARNING` `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` (message carries `435.000` / `442.000`, `EXPLICIT_D` / `ACTUAL_REBAR_GEOMETRY`) |
| Limitations | one entry beginning "Effective-depth conflict: …" |

> Layer note (deliberately not conflated): at the **engine** level
> (`run_design_orchestration` without an anchorage input) `is_finalizable=False`
> with `BLOCKED` dev-length/shear/transverse/anchorage blockers including the
> legacy dev-length sentinel; the **API** fixture (with `anchorage_length_mm=600`)
> reports `FINAL` / `is_finalizable=True`. Each layer's actual value is pinned
> separately in §4.

Evidence: `probe_p1_depth_repro.py` (kept).

---

## 3. Nine-step data flow (input-depth provenance → UI semantics)

| # | Step | Where (verified this session) |
|---|---|---|
| 1 | **Input-depth provenance** — `d_effective_mm` request field is a finite positive number and must be `< h`. It is the *explicit design assumption*, not the candidate's physical depth. | `webapp/schemas.py` `d_effective_mm` (51–54), `FinitePositiveNumber` (≈30), `d < h` validator (185–188) → `BeamGeometry.d_effective_mm` |
| 2 | **As,req** — required steel area solved at the caller's design-assumption depth. On any resolve failure the design stage aborts fail-closed. | `flexure_mabhas9.py::evaluate_mabhas9_as_required` (≈2044–2059); orchestration call `design_orchestration.py:3669`; abort/`AS_DESIGN_FAILED` `:3682` (code) / `:3719` (blocker) |
| 3 | **Bar centroid** — a single-layer, unbundled candidate's resolved physical depth is `d = h − clear_cover − stirrup_diameter_full − bar_d/2` (e.g. `442 = 500 − 40 − 10 − 8` for `5Φ16`). | candidate geometry derivation inside the orchestration candidate loop |
| 4 | **Candidate depth resolution** — every candidate is resolved at its *own* physical depth (not the caller's). | `validation.py::resolve_effective_depth` (156–542): `INVALID_EFFECTIVE_DEPTH` (202), `IMPOSSIBLE_EFFECTIVE_DEPTH_GE_HEIGHT` (217), `CONFLICTING_EXPLICIT_AND_GEOMETRIC_D` (492), `MISSING_EFFECTIVE_DEPTH` (527) |
| 5 | **Capacity** — flexural capacity at the candidate's own depth. | `flexure_mabhas9.py::evaluate_mabhas9_flexural_capacity` (≈1232+; φMn ≈1587/1615, tolerance ≈1646); orchestration call `design_orchestration.py:4025` |
| 6 | **Minimum reinforcement** — evaluated at the candidate's own depth; waiver path still records intermediates. | `flexure_mabhas9.py::evaluate_minimum_flexural_reinforcement` (≈250+; intermediates ≈434–441, waiver ≈489+); orchestration call `design_orchestration.py:3998` |
| 7 | **Ranking** — lexicographic `BG-PROJ-SEL-001` (excess steel area → bar count → candidate capacity margin → single diameter → layout complexity → deterministic tie-break), applied only to candidates passing every mandatory check. | `design_orchestration.py` rationale build `:2101–2164` (`CandidateSelectionRationale` 171–266) |
| 8 | **Finalization / diagnostics** — blockers are typed by kind/scope; the explicit-vs-resolved mismatch is emitted as a `WARNING` diagnostic plus a report limitation. | `FinalizationBlockerKind` (421) / `FinalizationScope` (438); `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` `design_orchestration.py:4633`; limitation builder `report.py` "Effective-depth conflict" (≈1743–1780, `{:g}` → "435"/"442") |
| 9 | **UI semantics** — the app renders warnings / diagnostics / limitations in *separate* sections; a `WARNING` never converts a `PASS` into a failure. | `webapp/static/app.js` diagnostics/limitations rendering (≈2190–2234); `docs/USER_MANUAL_FA.md` (231–237, 406–420) |

The "435 vs 442" number is therefore *expected*: step 1/2 work at the caller's
`435`, steps 3–6 and 7 work at the candidate-resolved `442`, and step 8/9
disclose the gap as a non-blocking warning rather than hiding or forcing it.

---

## 4. Regression test matrix (M1–M8, engine + API)

### 4.1 Engine matrix — `tests/test_design_orchestration.py::TestP1EffectiveDepthMatrix` (12 tests)

Case setup: `bw=400, h=500, cover=40, stirrup=10, fc'=35, fy=400, es=200000,
NOT_EXPOSED, aggregate=20, vu=150e3, MABHAS_9_COMPLIANCE`; `Mu` varies per case.

| Test | Pin / assertion |
|---|---|
| **M1** `test_m1_reproduced_case_pins` | `as_design ≈ 996.1972627437369`; recommended `5Φ16`; rationale `sel_d 442.0`, `sel_cap ≈ 153850029.41218084`, `sel_margin ≈ 3850029.412180841`, runner-up `4Φ18` (`d 441.0`, `margin ≈ 5329328.444157511`), `excess ≈ 9.112386404996869`; exactly one `WARNING` conflict diagnostic containing `435.000 / 442.000 / EXPLICIT_D / ACTUAL_REBAR_GEOMETRY`; `build_design_report` limitation "Effective-depth conflict". |
| **M2** `test_m2_d_equal_to_candidate_resolved_depth_has_no_conflict` | `d=442`: `as_design ≈ 979.1391350406816`, still `5Φ16`, **no** conflict diagnostic. |
| **M3** `test_m3_missing_depth_aborts_the_design_stage` | `d=None` (no rebar geometry): `as_design=None`, no candidates/recommendation, single blocker `(FAILURE, DESIGN, "required tension steel area")`, `AS_DESIGN_FAILED` diagnostic message contains "not determinable". |
| **M4a** `test_m4_invalid_explicit_depth_aborts_at_orchestration` | `d ∈ {0, −5, NaN}` (orchestration): `as_design=None`, no recommendation, `AS_DESIGN_FAILED` diagnostic. |
| **M4b** `test_m4_depth_equal_to_height_aborts_with_impossible_depth` | `d=500` (== h): `as_design=None`; `AS_DESIGN_FAILED` message contains "strictly less than total section height". |
| **M4c** `test_m4_domain_depth_validation_codes` | `resolve_effective_depth` codes: `0 / −50 / NaN → INVALID_EFFECTIVE_DEPTH`; `500 / 600 → IMPOSSIBLE_EFFECTIVE_DEPTH_GE_HEIGHT`. |
| **M5** `test_m5_candidates_resolved_at_their_own_depths` | per-candidate `d_effective_mm`: `5Φ16→442, 4Φ18→441, 7Φ14→443, 3Φ22→439, 6Φ16→442, 2Φ28→436`. |
| **M6** `test_m6_candidate_specific_margins_with_excess_area_first` | `4Φ18` margin > `5Φ16` margin > 0 yet `5Φ16` is recommended (excess-area criterion dominates; capacity margin is a later tie-breaker). |
| **M7a** `test_m7_candidate_set_shifts_with_the_caller_depth` | `d 435→442`: `As,design 996.2 → 979.1`; `2Φ25` (981.7) **enters** and FAILs capacity at its own depth; `3Φ25` drops out of the 50% excess window; a `(FAILURE, ENUMERATION, "flexural capacity")` blocker is present. |
| **M7b** `test_m7_capacity_boundary_at_candidate_depth` | engine-level `evaluate_mabhas9_flexural_capacity` at the `5Φ16` geometry: `μ=φMn−0.5 → PASS`, `μ=φMn+0.5 → FAIL` + `INSUFFICIENT_FLEXURAL_CAPACITY`. |
| **M8** `test_m8_min_reinforcement_at_candidate_depths` | `μ=20e6`: `as_design` is min-governed at the **caller's** depth (`0.25·√35·bw·435/fy ≈ 643.3736764120832`); each candidate's `min_reinforcement_check.final_result` equals `0.25·√35·bw·d_own/fy` at its own depth; `3Φ20` has `d_own=440.0`. |
| **M8b** `test_m8_min_governed_as_design_follows_the_caller_depth` | same small moment at `d=442`: `as_design ≈ 653.727` (min at 442, equal to `5Φ16`'s own min value), and ≠ the min at 435. |

### 4.2 Web API pins — `tests_web/test_web_api.py`

| Test | Pin / assertion |
|---|---|
| `test_p1_effective_depth_conflict_pinned` | README fixture: `overall_status PASS`, `is_finalizable True`, `recommendation_status FINAL`, recommended `5Φ16`, `as_design ≈ 996.1972627437369`, rationale `sel_d 442.0` / `sel_cap ≈ 153850029.41218084` / `sel_margin ≈ 3850029.412180841`, exactly one `WARNING` conflict diagnostic (with the `435.000 / 442.000 / EXPLICIT_D / ACTUAL_REBAR_GEOMETRY` needles) + one "Effective-depth conflict" limitation. |
| `test_invalid_request_fields_rejected` (+2 params) | new entries `("d_effective_mm", 0)` and `("d_effective_mm", -5)` → `422`, no traceback. (existing `500`/`600` entries retained) |
| `test_non_finite_d_effective_mm_rejected_cleanly` | raw `NaN` / `Infinity` / `-Infinity` literals in `d_effective_mm` → clean `422`, no traceback, no `500`. Regression for defect §5.2. |

All 12 engine-matrix tests pass; the focused API run (matrix + the three web
tests above) passed **29** in one invocation.

---

## 5. Defects: found / fixed / remaining

### 5.1 P1 effective-depth inconsistency — **ACCEPTED** (not a defect)

The `435`-vs-`442` gap is intentional frozen behavior (`V1_FROZEN.md` §3 exact
`5Φ16` case; §8 WARNING-does-not-block-PASS). Probes M1–M8 confirm the path is
fail-closed and internally consistent: caller-depth drives `As,design`;
candidate-own-depth drives capacity/minimum-reinforcement; the gap is disclosed,
never suppressed or force-equalized. **No engine fix was made; no depth
substitution was introduced.** The behavior is now regression-pinned.

### 5.2 Raw non-finite JSON input → HTTP 500 — **FIXED AND VERIFIED** (was KI-1, deferred post-V1)

- **Defect.** A raw `NaN` / `Infinity` / `-Infinity` JSON literal in a numeric
  request field (e.g. `d_effective_mm`) is accepted by Python's server-side JSON
  parser and reaches the Pydantic schema as a non-finite float. Pydantic rejects
  it correctly, but FastAPI's default 422 handler *echoes* the rejected `input`
  value, and Starlette renders the payload with `json.dumps(allow_nan=False)` —
  which raises `ValueError: Out of range float values are not JSON compliant`.
  The exception is unhandled and the request degrades to a `500` "Internal
  server error" instead of the intended `422`. This is the same root cause
  recorded as **KI-1** in `V1_FINAL_QA_REPORT_2026-12-17.md` §4.2
  ("DEFECT, NOT FIXED … Deferred to post-V1"), re-surfaced and confirmed by the
  M4 API probe in this cycle.
- **Fix (minimal, web layer only).** `webapp/main.py`: added a recursive
  `_json_safe` sanitizer (replaces non-finite floats with their literal names)
  and a `RequestValidationError` handler returning
  `JSONResponse(422, {"detail": jsonable_encoder(_json_safe(exc.errors()))})`.
  **No** engineering calculation, schema semantic, or engine-code change.
- **Verification.** `probe_p1_nonfinite.py`: all three literals now return
  `422` with an informative message (`"Input should be greater than 0"` for
  `NaN`/`-Infinity`, `"Input should be a finite number"` for `+Infinity`), no
  traceback, no `500`. Regression: `tests_web/test_web_api.py::test_non_finite_d_effective_mm_rejected_cleanly`.
- **Note.** Previously carried as open/deferred; now **closed** in this P1
  post-acceptance cycle, consistent with the task mandate to fix confirmed
  defects. It is a *web-layer* defect and does not affect any frozen engineering
  result.

### 5.3 Remaining open items

- **No `BLOCKED` items** within this task's scope.
- Standing scope (unchanged, per `AGENTS.md` / handover): buildability remains
  `NOT_ESTABLISHED` (`constructability_verified` permanently `False`); the legacy
  development-length sentinel (bar cutoff, negative bar extension, skin
  reinforcement, compression wire-tie ψ_r) stays blocked; the mixed-diameter
  *search* (`allow_mixed_two_sizes`) remains an explicit opt-in, off by default.

---

## 6. Verification ladder (all executed this cycle)

Commands run from `D:\BeamGenius\project` (git root), Windows / PowerShell.

| Step | Command | Result |
|---|---|---|
| Focused engine matrix | `python -m pytest tests/test_design_orchestration.py::TestP1EffectiveDepthMatrix` | **12 passed** |
| Focused API pins | `python -m pytest` (matrix + `p1 pin` + `non_finite` + `invalid_fields`) | **29 passed** |
| Full engine suite | `python -m pytest` (`testpaths=["tests"]`) | **exit 0, 2079 collected** |
| Web suite | `python -m pytest tests_web` | **exit 0, 41 collected** |
| Type check | `python -m mypy --strict src` | **Success: no issues found in 32 source files** |
| JS syntax | `node --check webapp/static/app.js` | **exit 0** |

> Under a non-TTY, pytest 9.1.1 suppresses the "N passed" banner; pass status is
> confirmed by subprocess `returncode == 0` and the collect counts above. The
> `mypy`/`node` steps are confirmatory — the only code change this cycle is in
> `webapp/main.py` (web layer), not `src/`, so the strict engine type-check is
> unchanged from V1.
>
> **Real-browser regression: not run** (optional this cycle; would require a
> uvicorn restart on `127.0.0.1:8123`). The API path is fully covered by the
> `TestClient` suites above; UI semantics (`app.js` ≈2190–2234) were confirmed
> by source read + syntax check, not a live browser.

---

## 7. Changed files in this P1 cycle

| File | Change | Tracked? |
|---|---|---|
| `tests/test_design_orchestration.py` | +12 tests (`TestP1EffectiveDepthMatrix`); import `FinalizationBlockerKind` / `FinalizationScope` | Tracked (`M`) |
| `tests_web/test_web_api.py` | +`test_p1_effective_depth_conflict_pinned`, +`test_non_finite_d_effective_mm_rejected_cleanly`, +2 invalid-field params (`d 0`, `d −5`) | Untracked dir (`?? tests_web/`) |
| `webapp/main.py` | +`_json_safe` sanitizer + `RequestValidationError` 422 handler (defect §5.2) | Untracked dir (`?? webapp/`) |
| `probe_p1_depth_repro.py`, `probe_p1_matrix.py`, `probe_p1_labels.py`, `probe_p1_nonfinite.py`, `probe_p1_count.py` | disposable evidence probes | Untracked (kept) |
| `docs/P1_EFFECTIVE_DEPTH_REPORT_2026-12-17.md` | this report | — |

**No engine (`src/`) calculation, design rule, orchestration logic, or
report-schema change.** The single code fix is `webapp/main.py` (422 rendering),
which changes no engineering result.

---

## 8. Git / working-tree state

- Branch `arena/b9cd291a-beamgenius`, HEAD `ec4d1c4`; `origin/main` (`df8067a`)
  **untouched**.
- `git status --porcelain`: **218 entries** measured *before* writing this
  report (this report file adds one more untracked `docs/` entry → 219). The
  ~213 dirty baseline recorded at V1 QA survived unchanged; the delta is the five
  new `probe_p1_*` files created this session.
- `webapp/` and `tests_web/` are untracked directories (single `??` entries
  each), so the `main.py` / `test_web_api.py` edits live inside them.
- **No git-mutating operations** performed (no reset/clean/stash/checkout/
  switch/rebase/commit/push).
- Probe scripts kept in the project root: `probe_p1_depth_repro.py`,
  `probe_p1_matrix.py`, `probe_p1_labels.py`, `probe_p1_nonfinite.py`,
  `probe_p1_count.py`.

---

## 9. Sign-off

- **P1 software investigation:** **ACCEPTED** — the reported depth
  "inconsistency" is documented intentional frozen behavior, now pinned by 12
  engine-matrix + 3 web-API regression tests (M1–M8). One confirmed web-layer
  defect (raw non-finite JSON → 500, ex-KI-1) is **FIXED AND VERIFIED** with a
  minimal `webapp/main.py` sanitizer and a regression test. No engine change, no
  depth substitution.
- **Engineering / buildability sign-off:** explicitly **not** part of this
  report. The engine continues to report `constructability_verified = False` /
  `NOT_ESTABLISHED` and per-rule blocked outcomes. This report certifies the
  *honesty and consistency* of the depth-disclosure diagnostics and
  limitations; it does not endorse the engineering content.

---

## 10. Dated addendum — 2026-12-17 (post-gate real-browser verification)

The §6 note "Real-browser regression: not run" is accurate **for the P1 cycle**. After
P1 close, the P1 final verification gate performed the real-browser verification against
an **isolated single-process uvicorn on `127.0.0.1:8123`** (the user's port-8000
instance was detected first and left untouched), in a real Chromium tab — not TestClient:

| Check | Result |
|---|---|
| Valid design request | UI sample-load + "محاسبه و طراحی تیر" → HTTP 200; 5Φ16 / PASS report rendered (≈51.6k-char result, diagnostics section visible); 0 console errors |
| Raw `NaN` / `Infinity` / `−Infinity` in `d_effective_mm` (browser `fetch`, raw-string body — the only path that can reach the live server with non-strict JSON literals) | all three → **HTTP 422**; response bodies are strict JSON (sanitizer echoes the offending input as the strings `"nan"` / `"inf"` / `"-inf"`; `JSON.parse` succeeds on every body) |
| Valid request after each 422 | **200** each time (×3) — no wedge, no restart |
| 500s / unhandled exceptions / JS runtime errors | **zero** in the full session server log (status sequence: 200, 200, 200, 422, 200, 422, 200, 422, 200, 200); console held only the 3 expected network 422 entries from the deliberate probes |
| Persian field-level validation + form-state recovery | `bw_mm = −400` → field error `عرض مقطع باید بزرگ‌تر از ۰ باشد.` rendered, all other inputs retained; after correction the error clears and 5Φ16 / PASS re-renders, final submit 200 |

**Effect:** the §6 residual-risk item "real-browser verification not performed" is
**closed**; §5.2's "FIXED AND VERIFIED" (TestClient level) is extended to real-browser
level. The isolated server was stopped at gate close; port 8000 was confirmed still up.
The accepted 435/442 mm behavior (caller-depth `As,design` at 435, candidate-resolved
capacity at 442, single non-blocking WARNING) was observed intact in the live UI render.
