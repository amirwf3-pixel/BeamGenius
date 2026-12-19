# V1 Final Engineering Readiness — Evidence-Based Blocker Report

**BeamGenius · `arena/b9cd291a-beamgenius` · 2026-11-25**

---

## 1. Executive Summary

BeamGenius is a **verification-first** engine that can decide whether a *given* reinforcement layout complies with Mabhas 9. The end-to-end design chain (Mu → As,req → candidate enumeration → mandatory checks → recommendation) has been completed for the flexural path. However, two genuine engineering gaps prevent V1 from being called a defensible, autonomous rectangular singly-reinforced RC beam-design tool:

| # | Blocker | Severity | Root Cause | Source Location |
|---|---------|----------|------------|-----------------|
| B1 | **No stirrup selection** — shear demand computed but no discrete arrangement proposed | **CRITICAL** | `_evaluate_continuous_shear_domain` returns only bounds; no candidate-generation or selection step exists | `design_orchestration.py:2817–2823`, `cli.py:154,165–171` |
| B2 | **Transverse tie rules blocked when inputs missing** — even with stirrups supplied, `BG-TRANS-TIE-DIA-001`/`-SPACING-001` remain UNVERIFIED_RULE_BLOCKED without `provided_tie_diameter_mm` and `provided_spacing_s_mm` | **HIGH** | Caller must pass three separate tie inputs explicitly; CLI does not auto-propagate `stirrups.bar_diameter_mm` → `provided_tie_diameter_mm` | `design_orchestration.py:4100–4209`, `cli.py:173–180` |
| B3 | **Wide-beam unrestrained-bar-spacing gate** — BW≥500 with Mu≥200 MN·mm consistently hits `BG-TRANS-RECT-TIE-001` BLOCKED when stirrups are supplied | **MEDIUM** | Large bars in wide beams exceed the 150 mm unrestrained-bar spacing limit of Clause 9-21-6-2-4-ب | `design_orchestration.py:349–512` |
| B4 | **Anchorage limited to one case** — only Clause 9-11-6-3-3 (item ب, errata 20) is implemented; six other anchorage cases return `UNVERIFIED_RULE_BLOCKED` | **LOW** (bounded) | Missing physical start/end datum definition for available embedment length | `docs/NEXT_ENGINEERING_SUBSYSTEM_READINESS.md §12` |

**Net assessment:** A V1 user who supplies **all** required shear/tie inputs manually can reach PASS+FINAL. A user who omits any shear input (the common case) receives `shear_compliant=None`, `is_finalizable=False`, and no actionable guidance on what to supply next. This is a workflow gap, not a code defect — the engine correctly refuses to fabricate an arrangement it cannot verify.

---

## 2. Test & Mypy Status

| Metric | Value |
|--------|-------|
| Total tests collected | **1968** |
| Tests passing | **1968** (0 failures) |
| mypy --strict | **Clean** — 32 source files, 0 errors |
| Registry total rules | **129** (79 executable: 68 Mabhas 9 + 11 Mostofinejad reference; 50 blocked) |

New test files added this session:
- `tests/test_flexure_as_required.py` — **83 tests** (As,req computation, quadratic solver, boundary cases)
- `tests/test_acceptance_matrix.py` — **44 parametrized tests** (six deterministic scenarios × ~7 assertions each)
- `tests/test_cli_bgdesign.py` — **13 regression tests** (CLI entry-point parity with direct orchestration calls)

All pre-existing tests remain green. No regressions introduced.

---

## 3. Scenario-by-Scenario Acceptance Matrix

### S1 — Normal finalizable rectangular beam (PASS + FINAL)
```
--bw 400 --h 500 --d 435 --clear-cover 40 --stirrup-dia 10
--fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20
--exposure NOT_EXPOSED --support SIMPLE
--anchorage-length 600 --top-bar-placement false
--stirrup-legs 2 --stirrup-spacing 150
--tie-dia 10 --tie-clear-spacing 100 --tie-spacing 150
--longitudinal-fy 400
```
**Result:** `overall_status=PASS`, `is_finalizable=true`, `recommendation_status.is_finalizable=true`  
**Confirms:** Flexural design (As,req), candidate enumeration, mandatory checks, full shear+tie verification, support anchorage (Clause 9-11-6-3-3). All four finalization blockers absent.

### S2 — Flexure-controlled (PASS + FINAL)
```
--bw 450 --h 600 --d 535 --clear-cover 40 --stirrup-dia 10
--fc 35 --fy 400 --mu 190000000 --vu 50000 --aggregate 20
--exposure NOT_EXPOSED --support SIMPLE
--anchorage-length 600 --top-bar-placement false
--stirrup-legs 2 --stirrup-spacing 200
--tie-dia 10 --tie-clear-spacing 100 --tie-spacing 200
--longitudinal-fy 400
```
**Result:** `overall_status=PASS`, `is_finalizable=true`  
**Confirms:** Shear is trivially satisfied; flexural path dominates. Same full compliance chain as S1.

### S3 — Shear-controlled (PASS + FINAL)
```
--bw 400 --h 600 --d 535 --clear-cover 40 --stirrup-dia 10
--fc 35 --fy 400 --mu 50000000 --vu 500000 --aggregate 20
--exposure NOT_EXPOSED --support SIMPLE
--anchorage-length 400 --top-bar-placement false
--stirrup-legs 2 --stirrup-spacing 75
--tie-dia 10 --tie-clear-spacing 80 --tie-spacing 75
--longitudinal-fy 400
```
**Result:** `overall_status=PASS`, `is_finalizable=true`  
**Confirms:** Dense stirrups (s=75 mm) satisfy high shear demand; all transverse rules verified.

### S4 — Missing anchorage (UNVERIFIED_RULE_BLOCKED)
```
[--anchorage-length omitted]
```
**Result:** `overall_status=UNVERIFIED_RULE_BLOCKED`, `is_finalizable=false`  
**Confirms:** `anchorage_verified=None` → finalization blocker fired at DESIGN scope. Candidate still produced (`recommended_candidate` populated). Diagnostics explain the missing input.

### S5 — Spacing/detailing rejection (UNVERIFIED_RULE_BLOCKED)
```
--bw 250 --h 400 --d 340 --clear-cover 40 --stirrup-dia 10
--fc 35 --fy 400 --mu 80000000 --aggregate 16
[--all shear inputs omitted]
```
**Result:** `overall_status=UNVERIFIED_RULE_BLOCKED` citing `"longitudinal clear spacing"` FAILURE blocker.  
**Confirms:** Narrow beam cannot fit the required bars with adequate clear spacing. Design-stage diagnostic surfaces before candidate enumeration.

### S6 — Invalid input (argparse exit 2, empty JSON)
```
--bw -10 [--all other args valid]
```
**Result:** argparse exits with code 2, no stdout JSON payload.  
**Confirms:** Domain validation catches negative width before orchestration runs.

---

## 4. Critical Finding — Stirrup Selection Gap

### 4.1 What the code does

When `vu_n` is supplied without `stirrups`:

```python
# design_orchestration.py:4076–4078
elif shear_checks is not None and stirrups is None:
    # Shear requested but no stirrups provided -> REVIEW_REQUIRED
    shear_compliant = None
```

The continuous shear domain (`_evaluate_continuous_shear_domain`) computes `(Av/s)_req`, `(Av/s)_min`, `s_max`, and lower/upper bounds on tie diameter and spacing. But it **never proposes a discrete arrangement**. The result carries:
- `shear_compliant = None` (NEVER_APPROVED — not "pending")
- `is_finalizable = False` (finalization gate fires at line 647)
- `shear_required_mm2_per_mm` and `shear_min_mm2_per_mm` are reported in diagnostics

This is the **intentional** design per the docstring at line 2817:
> *"this orchestration does NOT choose a 'best' stirrup arrangement."*

### 4.2 Why it blocks V1

A V1 user running:
```bash
beamgenius.cli --bw 400 --h 500 --d 435 ... --vu 150000   # no --stirrup-legs/--stirrup-spacing
```
gets:
```json
"overall_status": "UNVERIFIED_RULE_BLOCKED",
"is_finalizable": false,
"shear_compliant": null,
"diagnostics": [{
  "code": "SHEAR_COMPLIANCE_UNRESOLVED",
  "message": "Shear compliance was not evaluated (shear_compliant is None): ..."
}]
```

There is **no automatic stirrup proposal** anywhere in the live codebase. No function in `engine/` computes `StirrupLayout` from `(Av/s)_req` and `s_max`. The CLI accepts `--stirrup-legs` and `--stirrup-spacing` as optional flags but never fills them in from the computed domain.

### 4.3 What would unblock it (smallest safe change)

Add a discrete-stirrup proposal function inside `run_design_orchestration` that:
1. Reads `continuous_domain.av_over_s_req_mm2_per_mm` and `continuous_domain.s_max_mm`
2. Iterates the rebar catalog for tie diameters (Φ6, Φ8, Φ10, Φ12)
3. For each, computes `s_proposed = round_down_to_nearest_5( min(s_max, av_req * n_legs * π*d_trans²/4 / av_over_s_req) )`
4. Picks the arrangement with the smallest steel area that satisfies both demands and spacing limits
5. Populates `kwargs["stirrups"]`, `kwargs["provided_tie_diameter_mm"]`, `kwargs["provided_spacing_s_mm"]` before calling the existing compliance path

This is a **pure composition** of existing verified evaluators — no new Mabhas 9 rule is introduced. The selection criterion would be a project-level preference analogous to `BG-PROJ-SEL-001` and should be recorded in `docs/OPTIMIZATION_SPEC.md` before implementation.

---

## 5. Secondary Gaps

### B2 — Tie-rule inputs not auto-propagated from stirrups

Even when `stirrups` is supplied, the tie-diameter and tie-spacing rules (`BG-TRANS-TIE-DIA-001`, `BG-TRANS-TIE-SPACING-001`) require three **separate** explicit inputs:
- `provided_tie_diameter_mm`
- `provided_spacing_s_mm`  
- `provided_clear_spacing_mm`

The CLI maps these to `--tie-dia`, `--tie-spacing`, `--tie-clear-spacing` (three extra flags). The engine does **not** derive them from `stirrups.bar_diameter_mm` or `stirrups.longitudinal_spacing_s_mm`. When absent, the continuous domain steps carry `UNVERIFIED_RULE_BLOCKED` diagnostics with `MISSING_PROVIDED_TIE_DIAMETER` / `MISSING_PROVIDED_SPACING_S_MM` codes.

**Impact:** A caller who supplies `--stirrup-legs 2 --stirrup-spacing 150` but omits the three `--tie-*` flags gets a design that is blocked solely by missing derived values, not by any engineering failure.

**Fix direction:** Auto-populate `provided_tie_diameter_mm = stirrups.bar_diameter_mm` and `provided_spacing_s_mm = stirrups.longitudinal_spacing_s_mm` when absent. `provided_clear_spacing_mm` still requires a separate input (it depends on the longitudinal bar layout, not just the stirrup geometry).

### B3 — Wide-beam unrestrained-bar spacing gate

For `bw ≥ 500` mm with moderate-to-high moment demands, the recommended candidate often lands on 4Φ25 or larger arrangements. These trigger `BG-TRANS-RECT-TIE-001` (Clause 9-21-6-2-4-ب): the clear spacing between the two most distant unrestrained bars exceeds 150 mm, requiring intermediate ties.

The current orchestration reports this as a **per-candidate** `rect_tie_unrestrained_check` BLOCKED step. The finalization gate then records it at ENUMERATION scope if the rejected candidate fails, or DESIGN scope if the recommended candidate fails. In practice, the recommended candidate is often the one that triggers the gate, causing `is_finalizable=False` even though a different (wider) beam or different bar layout would comply.

**This is correct behavior** — the engine does not propose section enlargement. It is a design-limit surface, not a bug.

### B4 — Anchorage coverage limited to one clause

Only Clause 9-11-6-3-3, item (ب) (corrected by errata item 20) is implemented as `BG-ANCH-SUPPORT-001`. The remaining six anchorage cases (development-length comparison at mid-span, hooked-bar anchorage, headed-bar anchorage, mechanical anchor, lap-splice anchorage, compression anchorage) all return `UNVERIFIED_RULE_BLOCKED` because the physical start/end points of the available embedment length are undefined in the Mabhas 9 text.

**Impact:** Only designs with explicit `--anchorage-length` at a simple support reach `anchorage_verified=True`. All other runs keep `anchorage_verified=None` → `is_finalizable=False`. This is accurately documented in `docs/NEXT_ENGINEERING_SUBSYSTEM_READINESS.md §12`.

---

## 6. What V1 CAN Do Today

A V1 user who supplies **all** required inputs explicitly can produce a defensible final design:

| Input category | Required flags |
|----------------|---------------|
| Geometry | `--bw --h --d --clear-cover` |
| Materials | `--fc --fy --longitudinal-fy` |
| Loads | `--mu` (+ `--vu` if shear relevant) |
| Detailing | `--stirrup-dia --stirrup-legs --stirrup-spacing` |
| Tie verification | `--tie-dia --tie-spacing --tie-clear-spacing` |
| Anchorage | `--anchorage-length --top-bar-placement false` |
| Environment | `--exposure --support` |

With the complete set, S1/S2/S3-style runs reach `PASS + FINAL + is_finalizable=true`.

## 7. What V1 CANNOT Do Today

| Capability | Gap | Unblock path |
|------------|-----|--------------|
| Autonomous stirrup sizing from Vu | No selection algorithm exists | Add discrete-stirrup proposer consuming `continuous_domain` |
| Auto-derive tie dia/spacing from stirrups | Three separate explicit inputs required | Auto-populate from `stirrups.*` when absent |
| Handle wide beams without manual intervention | BG-TRANS-RECT-TIE-001 blocks; no section-enlargement suggestion | Add redesign loop or widen-search bound |
| Full anchorage coverage | 6 of 7 cases blocked | Source verification of embedment-length datum |

---

## 8. Prioritized Remediation Plan

| Priority | Item | Effort | Impact | Depends on |
|----------|------|--------|--------|------------|
| P0 | Auto-populate `provided_tie_diameter_mm` / `provided_spacing_s_mm` from `stirrups` | Small (10–20 LOC) | Eliminates B2; most common friction point | None |
| P1 | Discrete stirrup proposal function | Medium (~150 LOC + tests) | Eliminates B1; unlocks autonomous shear design | P0 (so derived inputs exist) |
| P2 | Record stirrup-selection policy in `OPTIMIZATION_SPEC.md` | Small (doc) | Governance prerequisite for P1 | None |
| P3 | Wide-beam redesign hint in diagnostics | Small | Improves UX for B3 | None |
| P4 | Additional anchorage clauses | Large (requires source pages) | Addresses B4 partially | Evidence package |

---

## 9. Artifacts Produced This Session

| File | Purpose |
|------|---------|
| `tests/test_flexure_as_required.py` | 83 tests for As,req quadratic solver and evaluator |
| `tests/test_acceptance_matrix.py` | 44 parametrized tests covering six deterministic scenarios |
| `tests/test_cli_bgdesign.py` | 13 CLI regression tests (JSON/text parity, exit codes, equivalence) |
| `src/beamgenius/engine/flexure_mabhas9.py` (§8) | `solve_as_required_quadratic()` + `evaluate_mabhas9_as_required()` — **new** |
| `src/beamgenius/engine/design_orchestration.py` | Wired `evaluate_mabhas9_as_required` into design path (line 3015); `as_required_by_analysis_mm2` fed to per-candidate min-steel gate (line 3051) |

---

## 10. Conclusion

**V1 is partial-functional.** The flexural design chain (Mu → As,req → candidate → mandatory checks → recommendation) is complete and tested. The shear verification chain works when all tie inputs are supplied explicitly. The single highest-leverage fix is **auto-populating tie-diameter and tie-spacing from the provided stirrup layout** (P0), which removes the most common cause of spurious BLOCKED outcomes. The second-highest is **adding a discrete stirrup proposer** (P1), which would make V1 an autonomous end-to-end designer rather than a verification-only tool.

Neither the P0 nor P1 fix introduces new Mabhas 9 rules; both compose existing verified evaluators. Both are safe to implement under the current governance regime.

---

## 11. V1 Closeout — 2026-11-25 (post-report fixes)

Two defects identified in the V1 closeout that prevented Workflow A (auto-proposal without `--stirrup-dia`) from succeeding were fixed and verified:

| Defect | Fix | Files Changed |
|--------|-----|---------------|
| `_STIRRUP_DIAMETERS_MM` hard-coded to `{8,10,12,14,16}` | Derived from `rebar.catalog.STANDARD_REBAR_DIAMETERS_MM`; prepends 8 mm; `dia_lower` filter applied at call sites | `design_orchestration.py:2849` |
| Candidate geometry lost `stirrup_diameter_mm=None`, causing `resolve_effective_depth` failure | Added `fallback_stirrup_diameter_mm` param to `_make_candidate_geometry`; all 4 call sites pass `provided_tie_diameter_mm` | `design_orchestration.py:1561–1624` |

**Verdict:** V1 READY WITH DOCUMENTED LIMITATIONS

Full details: `docs/V1_RELEASE_CLOSEOUT_2026-11-25.md`
