# BeamGenius — V1 handover: authorized post-freeze changes and known limitations (2026-12-16)

**Date:** 2026-12-16
**Branch:** `arena/b9cd291a-beamgenius` · **HEAD:** `ec4d1c4` (unchanged — no commit made)
**Source:** Final integrated V1 release-readiness audit, 2026-12-16 (strictly read-only)
**Verdict carried by this record:** **READY WITH DOCUMENTED LIMITATIONS**
**Document role:** the single handover register for known issues, authorized post-freeze
changes, and verification gaps. Engineering scope itself remains defined by
`docs/V1_FROZEN.md` and `docs/USER_MANUAL_FA.md`.

---

## 1. Handover statement

BeamGenius V1 is a bounded, software-rule-verified reinforced-concrete beam design tool
(Mabhas 9 rule engine + CLI + reporting + local web API). The final integrated audit found
**no remaining engineering-blocking defect within the documented V1 scope**, and confirmed
that all three previously identified blockers (finalization composition, CLI
`--top-bar-placement` parsing, bounded-search reporting correction) are resolved or
explicitly owner-authorized.

Handover is appropriate **provided every item in §3–§6 below is read as part of the delivered
state**. None of the items below has been fixed by this documentation pass, and nothing here
should be represented as fixed.

## 2. Authorized post-freeze changes (complete register)

The 2026-11-27 freeze record (`docs/V1_FROZEN.md` §10) originally named one post-freeze
exception. The full authorized set as of 2026-12-16 is:

| # | Change | Location | Authorization record | Effect class |
|---|---|---|---|---|
| P1 | Finalization composition (`is_finalizable` no longer gated by failed mandatory checks belonging to *rejected* enumerated candidates) | `src/beamgenius/engine/design_orchestration.py` | `docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md` | Policy/governance |
| P2 | Bounded-search `bounded_labels` reporting correction | `src/beamgenius/engine/design_orchestration.py` | `docs/ENGINEERING_BOUNDED_SEARCH_REPORTING_CORRECTION_2026-12-16.md` | Reporting only |
| P3 | `--top-bar-placement` explicit Boolean parsing | `src/beamgenius/cli.py` (lines 104–105, 187–191) | `docs/ENGINEERING_CLI_TOP_BAR_PLACEMENT_CORRECTION_2026-12-16.md` | CLI input parsing only |
| P4 | Report schema `1.11` → `1.12` and the associated dated explanatory text in `finalization.note`, `recommendation_status.note`, `recommendation_status.status_meaning`, `limitations[5]`; `finalization_scope` terminology `SOFTWARE_RULES` → `SOFTWARE_RULE_FINALIZABILITY` | `src/beamgenius/report.py` | consequence of P1 (2026-11-27 policy record); no numeric or structural effect | Reporting/schema text |

P1–P4 together account for every code difference between the 2026-11-27 freeze backup and the
handover working tree (verified by full leaf-level comparison of the frozen and live CLI JSON
under the identical frozen argument set: 4,536 shared leaves, exactly 5 changed — all of them
text, i.e. the four explanatory fields plus the schema-version string; zero numeric and zero
structural differences).

The local web subsystem (`webapp/`, `tests_web/`, `[web]` extra in `pyproject.toml`) was added
**after** the 2026-11-27 freeze as a new interface over the existing engine. It introduces no
separate calculation path. Its setup and scope documentation is `README.md` §Web Application
(Local) — see §6 item D1.

## 3. Known issue KI-1 — non-finite JSON literals can wedge the web API (DEFECT, NOT FIXED)

**Status: open. Deferred to post-V1. This is a real robustness/availability defect and must
not be described as fixed, mitigated in code, or resolved.**

**Finding.** A request body posted to `POST /api/design` that contains the **non-standard JSON
literals** `NaN`, `Infinity`, or `-Infinity` triggers a failure in the web API's response
serialization path. The field validators reject non-finite numbers
(`webapp/schemas.py` — `Field(..., allow_inf_nan=False)`), but the resulting
`RequestValidationError` detail carries the offending raw value back into the error response;
serializing that value raises `ValueError: Out of range float values are not JSON compliant`,
so the error response itself fails to serialize (observed as a `500` whose body is never
produced).

**Observed behavior in the reproduced configuration.** In the single-process Uvicorn
configuration used for the audit (`python -m uvicorn webapp.main:app --host 127.0.0.1
--port 8000`), after one such request **subsequent requests time out while the process stays
alive** — including `/api/health`. The server does not recover without a restart. The behavior
is specific to that reproduced single-process configuration; it is recorded as observed, not
as a guaranteed property of every deployment shape.

**Trigger surface.** Standard JSON has no `NaN`/`Infinity` token, so a spec-compliant client
cannot produce this input. The payload must be hand-crafted (for example Python's default
`json.dumps`, which emits these literals unless `allow_nan=False` is set). **The ordinary
browser UI does not generate these values:** `webapp/static/app.js` reads inputs through
`Number()` and serializes the request exclusively with `JSON.stringify`, which normalizes
non-finite JavaScript numbers to `null` and therefore yields a clean `422`. Reproduced during
the audit; no automated test covers the defect.

**Classification.** Availability / robustness defect in the interface layer. It is **not** an
engineering-calculation defect: it cannot produce a wrong number, a wrong PASS, or a wrong
recommendation, because the request never yields a design report. Its practical impact on the
documented V1 use case (a local, single-user, engineer-operated tool with no authentication
and no public deployment) is limited to needing a server restart after such a hand-crafted
request. For that reason the final audit classified it as a documented known issue rather than
a handover blocker.

**Deliberately not claimed.** The 2026-12-16 audit exercised 14 classes of invalid payload and
each returned `422` without leaking a traceback — but **this does not establish that
malformed-input handling in the web API is universally safe**. Input-handling robustness beyond
those tested classes is unverified, and KI-1 demonstrates at least one path where error
handling itself fails. Treat unlisted malformed input as untested.

**Post-V1 direction (recorded, not implemented).** Reject non-finite literals before
validation-response serialization (e.g. parse the raw body with a `parse_constant` that raises,
and/or emit error details through a serializer that cannot receive non-JSON-representable
values), plus a regression test for each of `NaN`, `Infinity`, `-Infinity`. **No source change
was made for this task.**

## 4. Verification limitations (not independently verified)

The following were **not** verified and must not be presented as verified:

1. **Clean-environment installation.** `pip install -e .` and `pip install -e ".[web]"` were
   exercised only in the existing development environment. A fresh virtual-environment install
   (unresolved dependency versions, no pre-installed package, non-`D:\BeamGenius\project`
   location) has not been independently verified.
2. **Deployment, security and load.** No production deployment, no authentication or
   authorization review (none is in V1 scope — the web app is a local interface), no transport
   security review, no penetration review, and no load/concurrency testing. The web layer is
   documented and tested only as a local, single-instance service.
3. **Browser-level behavior.** The web application was verified at the HTTP level (routes,
   status codes, response semantics) and by source inspection. **No browser-level automation or
   manual cross-browser testing was performed.** FAIL-state UI rendering (a run whose checks
   fail or block) and cross-browser behavior remain untested.
4. **Windows shutdown exit codes.** Uvicorn on Windows was observed to exit `3`
   (`CTRL_BREAK_EVENT`) / `1` (`terminate()`) after clean `Application shutdown complete`
   logging. Recorded as a platform signal artifact of the test harness, not an application
   error — but not investigated further.
5. **Mobile viewport verification gap (2026-12-17).** The post-fix Chromium browser
   acceptance test verified desktop layout at approximately 912×626 CSS pixels with DPR 1.25.
   The connected browser tool did not provide working viewport/device emulation.
   `window.resizeTo(390, 844)` did not change the actual viewport; `innerWidth` remained
   `912`, `innerHeight` `626`, DPR `1.25`. Therefore, the 390×844 mobile viewport acceptance
   test remains NOT TESTED. This is a verification gap due to tool limitations, not a
   demonstrated defect. Earlier mobile checks must not be presented as verification of the
   latest post-fix UI unless their exact evidence supports that claim.
6. **Native print verification gap (2026-12-17).** The application has a print action
   invoking `window.print()` and existing print CSS. The available browser automation could
   not operate or inspect the native print dialog/preview. Actual printed output, page breaks,
   RTL layout in print, clipping, and completeness remain NOT TESTED. Do not claim print
   output passed based only on source inspection.

## 5. Standing engineering scope limitations (unchanged, still disclosed)

These remain exactly as stated in `docs/V1_FROZEN.md`; the handover does not extend them:

* **Construction readiness is outside V1 scope.** `constructability_verified` is permanently
  `False` (every candidate is a mathematical area match) and `construction_readiness` is
  always `NOT_ESTABLISHED`. `PASS` / `is_finalizable=True` / `FINAL` means software-rule
  finalizability only (`finalization_scope = SOFTWARE_RULE_FINALIZABILITY`) — not
  construction-readiness, not execution-drawing approval, not an engineering certification.
* **Candidate search is bounded, not globally exhaustive** (2–8 bars, maximum excess ratio
  0.5, `allow_mixed_two_sizes=False` by default). A recommendation is the best of the
  arrangements searched; the bounds are search limits, not engineering constraints, and are
  reported with every recommendation.
* **Blocked engineering checks remain explicitly disclosed** — `NOT_EVALUATED` is never a
  PASS, and the following still return blocked outcomes rather than a guess: doubly-reinforced
  and flanged (T/L) flexural capacity; torsion; bar cutoff, negative-bar extension, skin
  reinforcement and the compression wire-tie ψr branch; bundled-bar equivalent diameter
  integrated into the detailing spacing/cover rules; corrosive/unusual-environment cover
  (Appendix 9-پ1); the non-executable Mostofinejad reference equations. Anchorage coverage is
  limited to Clause 9-21-3 development length and the Clause 9-11-6-3-3 simple-support
  comparison — it does not establish complete anchorage compliance.
* **Mixed-layout support is bounded** to a single horizontal layer of unbundled bars;
  multi-layer (`LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED`) and bundled
  (`LAYOUT_BUNDLED_UNSUPPORTED`) layouts are withheld.
* **Effective-depth diagnostic.** An explicit `--d` that differs from the depth resolved from
  the recommended candidate's geometry produces
  `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` (WARNING) and must be resolved before
  the result is treated as final.
* **No PDF export.** Reports are JSON/text download and browser print only; no PDF file is
  produced or claimed.

## 6. Governance and documentation notes recorded at handover

* **D1 — web subsystem documentation of record.** The web layer is described in `README.md`
  (§Web Application (Local)) and has no dedicated `docs/*.md` specification; `README.md` is
  the authoritative web setup and usage document, and this file is the authoritative web
  known-issue register. Installation and startup instructions are **not** duplicated here.
* **D2 — freeze record is a dated historical record.** `docs/V1_FROZEN.md` records the
  2026-11-27 snapshot; some of its statements describe that snapshot rather than the current
  tree. A dated clarification has been appended there (§12) instead of editing the historical
  text. The current authoritative implementation description is this document plus
  `README.md` and the referenced authorization records.
* **D3 — working-tree hygiene (owner decision, not performed).** The repository root still
  contains the freeze-era and post-freeze scratch/evidence files (roughly 60 `*.txt` / `*.json`
  probes and outputs, plus a stray 3,317-byte file named `project`) and the entire V1 body of
  work remains **uncommitted** (`git status --porcelain` = 207 entries — 41 modified tracked /
  166 untracked — at audit time; 209 entries after this documentation closeout, which added the
  two 2026-12-16 records and touched no other file; `origin/main` untouched at `df8067a`).
  Nothing was deleted, renamed, cleaned or committed by this handover pass; `.gitignore`
  coverage for the scratch files is an open owner decision before any commit.

## 7. Where to read next

| Need | Document |
|---|---|
| Frozen V1 scope, evidence and rules | `docs/V1_FROZEN.md` (read with §12 clarification) |
| User-facing behavior, Persian manual | `docs/USER_MANUAL_FA.md` |
| Web install / startup / usage | `README.md` §Web Application (Local) |
| Finalization policy change (P1) | `docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md` |
| Bounded-search reporting correction (P2) | `docs/ENGINEERING_BOUNDED_SEARCH_REPORTING_CORRECTION_2026-12-16.md` |
| CLI top-bar parsing correction (P3) | `docs/ENGINEERING_CLI_TOP_BAR_PLACEMENT_CORRECTION_2026-12-16.md` |
| Rule-level provenance | `docs/VERIFIED_RULES.md`, `docs/MOSTOFINEJAD_FORMULA_REGISTRY.md` |
| Phase 2 scope and blockers | `docs/NEXT_ENGINEERING_SUBSYSTEM_READINESS.md` |

---

*This document records limitations and authorizations only. It does not establish construction
readiness, does not certify any design, and does not assert that any item in §3–§4 has been
fixed.*

---

## 8. Dated addendum — 2026-12-17: KI-1 remediated post-V1 (status: CLOSED)

The §3 entry records KI-1 as **"DEFECT, NOT FIXED … Deferred to post-V1"** *as of the
2026-12-16 handover*. That text is preserved as the dated record and has not been
rewritten. Subsequent events:

- **Remediated 2026-12-17** by the P1 post-acceptance cycle: a minimal web-layer fix in
  `webapp/main.py` — a recursive `_json_safe` sanitizer plus a `RequestValidationError`
  handler that returns a clean strict-JSON **422** for raw `NaN` / `Infinity` /
  `−Infinity` literals (no 500, no traceback, no connection wedge). No engineering
  calculation, schema semantic, or engine code changed. Full record:
  `docs/P1_EFFECTIVE_DEPTH_REPORT_2026-12-17.md` §5.2.
- **Regression-pinned** by
  `tests_web/test_web_api.py::test_non_finite_d_effective_mm_rejected_cleanly` (all three
  literals).
- **Independently re-verified in a real browser** at the P1 final verification gate
  (isolated single-process uvicorn on `127.0.0.1:8123`, user's port-8000 instance
  untouched): each literal → clean 422 with a strict JSON body; valid requests succeed
  before and after every 422; zero 500s for the whole session; Persian field-level
  validation and form-state recovery confirmed. Record:
  `docs/P1_EFFECTIVE_DEPTH_REPORT_2026-12-17.md` §10.

**Current status: CLOSED** (post-V1 remediation, 2026-12-17). This addendum supersedes
the §3 status line for KI-1 only. All other §3 content — classification, trigger
surface, and the deliberate-uncertainty statement that malformed-input handling is not
claimed universally safe — remains in force.

---

## 9. Dated addendum — 2026-12-19: final release-candidate closure record

This addendum preserves §3 (the 2026-12-16 snapshot recording KI-1 as open) and §8 (the
2026-12-17 closure) unchanged. It records the final closure facts and release-candidate
limits as of 2026-12-19.

- **KI-1 status: CLOSED (confirmed).** Implementation: `webapp/main.py` — recursive
  `_json_safe` sanitizer and `_request_validation_exception_handler` (lines 43–72) return
  clean strict-JSON `422` for raw `NaN` / `Infinity` / `-Infinity` literals. Regression:
  `tests_web/test_web_api.py::test_non_finite_d_effective_mm_rejected_cleanly` (line 300;
  asserts 422 and no traceback for all three literals). Full record: §8,
  `docs/P1_EFFECTIVE_DEPTH_REPORT_2026-12-17.md` §5.2/§10, `docs/V1_FROZEN.md` §12.4/§12.5.
- **Historical vs final baseline:** historical freeze/test snapshot (2026-11-27) remains
  HEAD `ec4d1c4` with 2019 passed tests; final release-candidate working tree (2026-12-19)
  is HEAD `4a617d75b69aa443b2ddcbb3a74eadeca909fb63` with **2079 engine tests + 41 web tests
  = 2120 tests passed**, `mypy --strict src` clean (32 source files). `origin/main` remains
  `df8067a750ffc7984c9dc5d80220ad9013503aa6`, untouched; no stage/commit/push was performed
  in the closure pass.
- **Final candidate scope / limitations:** V1 remains a bounded, software-rule-verified
  design tool. `constructability_verified` is permanently `False`;
  `construction_readiness` is always `NOT_ESTABLISHED`; `is_finalizable` means
  software-rule finalization only, not construction approval, execution drawings, or
  economic/constructability certification. `BG-MOST-CSA-RHO-001` is isolated Mostofinejad
  reference methodology (not a Mabhas 9 requirement; `JURISDICTION_BLOCKED` under
  `MABHAS_9_COMPLIANCE`); mixed-diameter search remains opt-in
  (`allow_mixed_two_sizes=False` default); blocked engineering workflows remain blocked.
- **Deterministic stirrup tie-break role:** `_stirrup_rank_key` in
  `src/beamgenius/engine/design_orchestration.py:2934` (with
  `_STIRRUP_SELECTION_RANKING_RULE` at 2880–2892) is an explicit deterministic
  project-level software preference applied only to candidates that pass every mandatory
  check: Av/s ascending → bar diameter ascending → number of legs ascending → longitudinal
  spacing s descending → transverse leg spacing ascending (None last) → stable input order.
  It is not a Mabhas 9 requirement or a universal Mostofinejad rule; regression-pinned in
  `tests/test_stirrup_selection.py::TestDeterministicRanking` and recorded in
  `docs/V1_FROZEN.md` §12.5 and `docs/OPTIMIZATION_SPEC.md` §9.
- **Documentation/packaging closure:** `BG-MOST-CSA-RHO-001` is recorded in
  `docs/VERIFIED_RULES.md` and `docs/MOSTOFINEJAD_FORMULA_REGISTRY.md`; shear errata item
  18 is corrected in `docs/VERIFIED_RULES.md` (`Vu > 0.083 φ λ √f'c bw d`, superseding the
  original `0.08 φ λ √f'c bw d_c` print) with the unused
  `BG_SHEAR_VC_001_MIN_TRANSVERSE_COEFF = 0.08` constant recorded as deferred cleanup;
  `MANIFEST.in` adds only the exact docs/evidence required by included sdist tests. No
  engineering calculation source file changed.
