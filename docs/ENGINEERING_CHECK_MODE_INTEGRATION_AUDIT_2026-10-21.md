# BeamGenius — Check-Mode Integration Audit and Correction

**Date:** 2026-10-21
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD:** `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (unchanged — no commit made)
**Repository root:** `D:\BeamGenius\project`
**Baseline:** 1 587 tests passing, `mypy --strict src` clean (29 source files)
**After this work:** 1 594 tests passing, `mypy --strict src` clean (29 source files)
**Scope:** the production **check-mode** workflow (`run_design_orchestration` in
check mode) and its report projection. No rule status was changed; no rule was
promoted; no gate was weakened.

---

## 1. Repository state and integrity

| Item | Value |
| :-- | :-- |
| Branch | `arena/b9cd291a-beamgenius` |
| HEAD | `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (before and after) |
| `origin/main` | `df8067a` — **untouched** |
| Working tree before | 90 status lines (37 modified tracked + 53 untracked paths) |
| Working tree after | 92 status lines (37 modified tracked + 55 untracked paths) |
| `pytest` (before) | **1587 passed** |
| `pytest` (after) | **1594 passed** |
| `mypy --strict src` (before/after) | **Success: no issues found in 29 source files** |

No commit, push, reset, clean, stash, checkout, switch, rebase or broad
formatting was performed. All pre-existing modifications and untracked files
were preserved. The three files listed in §6 are the only ones touched.

---

## 2. End-to-end coverage audit (performed before any change)

The production design workflow was traced by reading the code and by
**executing** it, not by inferring behaviour from names:

```
run_design_orchestration
  -> evaluate_mabhas9_as_required            (BG-FLEX-RECT-REQ-AS-001)  -> As,design
  -> enumerate_rebar_candidates              (catalog: area math only)
  -> per candidate:
       evaluate_longitudinal_bar_clear_spacing (BG-DETAIL-LONG-SPACING-001)
       evaluate_minimum_flexural_reinforcement (BG-FLEX-MIN-001, candidate's own d)
       evaluate_beam_cover                    (BG-DETAIL-COVER-001)
       evaluate_mabhas9_flexural_capacity     (BG-FLEX-RECT-SINGLY-001, candidate's own d & As)
       _evaluate_rect_tie_unrestrained_bar_spacing (BG-TRANS-RECT-TIE-001)
       evaluate_dev_length_tension            (BG-DEV-LENGTH-TENSION-001)
  -> ranking by BG-PROJ-SEL-001 -> recommendation + selection rationale
  -> shear / continuous transverse domain     (BG-SHEAR-*, BG-TRANS-*)
  -> _finalization_blockers -> is_finalizable (fail closed)
  -> build_design_report / design_report_json / design_report_text
```

### 2.1 Which verified Mostofinejad examples already exercise the complete path

| Example | Source verification | End-to-end coverage | Verdict |
| :-- | :-- | :-- | :-- |
| **5-1** (printed 192–194) | **visually verified 2026-10-21** (`docs/MOSTOFINEJAD_EXAMPLE_5_1_SOURCE_VERIFICATION.md`) | **capacity path only** — it is a *forward capacity* example (given layout → design resistance), not a design example | complete for its method |
| **5-2** (printed 194) | visually verified (H.24.2 audit) | capacity path only | complete for its method |
| **5-5** (printed 201–202) | visually verified (`docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md`) | **end-to-end design path** — `tests/test_design_orchestration.py::TestExample5_5EndToEndForwardCapacity`: As,req → 7Φ18 → forward capacity at the candidate's own d = 441 mm | complete |
| **5-6 main** (printed 202–205) | **visually verified 2026-10-21** (`docs/MOSTOFINEJAD_EXAMPLE_5_6_SOURCE_VERIFICATION.md`) | **end-to-end design path** — `tests/test_mostofinejad_production_path.py`: As,design = 2661.1051 mm², the production path reproduces the book's selection **4Φ30 = 2827 mm²** | complete |
| **5-6 alternative** (printed 205) | visually verified | end-to-end: **no compliant candidate, no recommendation**; 4Φ32 rejected on clear spacing, 3Φ36 below the required area, 3Φ40 rejected on the ductility limit | complete |

**Conclusion of the audit.** The *design* workflow was already validated
end-to-end for Examples 5-5 and 5-6. The **check-mode** workflow — the second
production entry point, in which the caller supplies an as-installed layout to
be **verified** — was covered only by synthetic fixtures
(`tests/test_design_orchestration.py::TestCheckModeIsIndependentOfTheDesignStage`,
`tests/test_design_report.py::TestOverallStatus`), and **never against a
Mostofinejad worked example**, because Example 5-6 is the only Chapter 5
example that supplies a complete, source-verified as-built arrangement.

---

## 3. The gap selected

**Selected gap:** *in check mode, the production result and its report attach
**catalog design proposals** to the per-candidate check results, while every
check inside those results evaluates the **caller's own layout**. A blocked,
failed or unevaluated arrangement is therefore represented as a successful
design outcome, and a material intermediate value (the provided steel area, the
effective depth, the verified resistance) is reported under the wrong
arrangement.*

### 3.1 Root cause

`run_design_orchestration` used the enumerated catalog candidates as the
**subjects** of the per-candidate evaluation loop in check mode. The
caller-layout carrier (`_caller_layout_carrier`) was used **only** in the
fallback case where the enumeration produced nothing — the code comment says so
explicitly ("only for the case where the candidate enumeration produced
nothing").

The individual checks were already correct: the detailing checks used the
caller's groups (`groups_for_spacing`), the rect-tie check used the caller's
groups, and the capacity check received `as_provided_mm2=None` so that it
resolved the caller's own area from the caller's own geometry. What was wrong
was the **object attached to the result**: `CandidateComplianceResult.candidate`
— and therefore the report's `candidate_label`, `candidate.groups` and
`is_compliant` — still named the catalog proposal.

### 3.2 Measured evidence (Example 5-6 main case, 4Φ30 layout supplied by the caller)

Input: `b = 350 mm`, `h = 600 mm`, `d = 535 mm`, `f'c = 28 MPa`, `f_y = 350 MPa`,
`M_u = 401.6 kN·m` (printed pp. 202–205), caller layout 4Φ30 = 2827.4334 mm².

**Before the correction** — `len(candidates) = 11`, `len(results) = 11`:

| `result.candidate.label` | candidate's own area | capacity `as_provided_mm2` | capacity `d` | `is_compliant` |
| :-- | --: | --: | --: | :-- |
| 4Φ30 | 2827.43 | 2827.43 | 535.0 | True |
| 6Φ25 | 2945.24 | **2827.43** | 535.0 | True |
| 8Φ22 | 3041.06 | **2827.43** | 535.0 | True |
| 3Φ36 | 3053.63 | **2827.43** | 535.0 | True |
| 5Φ28 | 3078.76 | **2827.43** | 535.0 | True |
| 4Φ32 | 3216.99 | **2827.43** | 535.0 | True |
| 7Φ25 | 3436.12 | **2827.43** | 535.0 | True |
| 5Φ30 | 3534.29 | **2827.43** | 535.0 | True |
| 6Φ28 | 3694.51 | **2827.43** | 535.0 | True |
| 3Φ40 | 3769.91 | **2827.43** | 535.0 | True |
| 8Φ25 | 3926.99 | **2827.43** | 535.0 | True |

Ten of the eleven labels name a bar arrangement that was **never built and
never checked**, yet each carried `is_compliant = True` and a capacity PASS at
the caller's area and depth. The report projects exactly this
(`per_candidate_checks[].candidate_label`, `.candidate.groups`,
`.is_compliant`), so a consumer of a CHECK report would conclude that eleven
arrangements — including 3Φ40 and 4Φ32 — had been verified against the
Mabhas 9 mandatory checks. The `checks_summary` also tallied the same single
layout once per proposal.

**After the correction** — `len(candidates) = 1`, `len(results) = 1`: the one
result names `4Φ30`, the caller's own groups, the caller's own area
(2827.4334 mm²) and the caller's own depth (535 mm).

### 3.3 Why this is an integration gap, not a cosmetic one

* The **lower-level calculations were correct** — the spacing, cover, capacity,
  minimum-steel, rect-tie and development-length checks all evaluated the
  caller's layout correctly. The defect is entirely in what the production
  workflow *says it did*.
* It is **not reproducible by calling the lower-level solvers**: only the
  orchestration's assembly of the results produces it.
* It **survives every per-check audit**: each trace step is individually
  truthful; only the arrangement each step is attributed to is wrong.

---

## 4. Source evidence used

| Item | Status |
| :-- | :-- |
| Mostofinejad Vol. 1, Example 5-6, printed pp. 202–205 | **Visually verified 2026-10-21** — `docs/MOSTOFINEJAD_EXAMPLE_5_6_SOURCE_VERIFICATION.md`; printed folios ۲۰۳ / ۲۰۴ / ۲۰۵ read from the page images (`phase2h-source-flexure-rendered/Mostofinegad/page-209.jpg` … `page-211.jpg`, `docs/source_evidence/mostofinejad/example_5_6/`) |
| Book inputs used | `b = 350 mm`, `h = 600 mm`, `d = 535 mm`, `f'c = 28 MPa`, `f_y = 350 MPa`, `M_max = 401.6 kN·m` |
| Book selection used | `USE 4Φ30 = 2827 mm²` — the arrangement the engine must be able to verify in check mode |
| Book sequence (not re-derived here) | `R_n = 4.454 MPa`, `m = 14.71`, `ρ = 0.0142`, `A_s = 2659 mm²` — already validated by the 5-6 audit against the engine's own trace |
| Mabhas 9 | **No new retrieval, OCR or page verification was started.** The governing coefficients (α₀, β₁, φ, the strain limit, the minimum-steel floor) remain the ones already VERIFIED in `docs/VERIFIED_RULES.md` |

The example is used **only** as a physically meaningful, source-verified
arrangement. No engineering assumption was invented: the test drives the real
production entry point with the book's own numbers.

---

## 5. The production call path exercised

Every assertion in the new test file comes from the real production path:

```
run_design_orchestration(geometry, concrete, rebar, mu_nmm=…, aggregate_size_mm=…,
                         jurisdiction_mode=MABHAS_9_COMPLIANCE,
                         coverage_exposure=NOT_EXPOSED)
   -> result.results[*].capacity_check.intermediate_values   (the engine's own trace)
   -> result.results[*].candidate                            (the engine's own result object)
   -> build_design_report(result)                            (the engine's own report projection)
```

No calculation is re-implemented in the test: the only independently
reproduced quantity is the **bar arrangement area** `4 · π · 30²/4`, which is
pure geometry and is exactly the book's printed `2827 mm²`. The expected
depth, provided area, ε_t and φM_n are all read from the engine's trace.

The test is therefore a real integration test: it fails when the production
workflow mis-assembles its own results, and it cannot pass by re-deriving the
right answer in test code.

---

## 6. The correction

### 6.1 Production change — `src/beamgenius/engine/design_orchestration.py`

One branch, in the candidate-enumeration stage:

```python
    if is_check_mode:
        # Check mode: the subject of every mandatory check is the caller's own
        # as-installed layout, and nothing else.
        candidates = (
            _caller_layout_carrier(caller_groups, target_area_mm2=as_design),
        )
    elif not candidates:
        ...  # design-mode early return, unchanged
```

plus the two docstrings that described the old behaviour
(`run_design_orchestration` and `_caller_layout_carrier`).

**Nothing else changed.** No rule, no formula, no gate, no ranking, no
threshold. The per-candidate checks keep evaluating exactly what they
evaluated before (the caller's groups, cover, area and depth); only the
*arrangement each result is attributed to* — and the number of times the same
layout is evaluated — is corrected.

### 6.2 Design-mode behaviour is provably unchanged

The design-mode report payload was hashed with and without the correction:

| Case | `as_design_mm2` | recommendation | compliant | `is_finalizable` | report SHA-256 (first 32) |
| :-- | --: | :-- | --: | :-- | :-- |
| Example 5-5 | 1635.973139355086 | **7Φ18** | 10 | False | `287ca4fd811c57fbe37bc8ef1e6e207f` |
| Example 5-6 main | 2661.1051049081234 | **4Φ30** | 4 | False | `f4f7473ae4c99afe645507114510c41f` |

The hashes are **identical** with and without the correction, so the change is
provably confined to check mode.

### 6.3 Files changed

| File | Change |
| :-- | :-- |
| `src/beamgenius/engine/design_orchestration.py` | check-mode evaluation subject is the caller's layout carrier (1 branch + 2 docstrings) |
| `tests/test_mostofinejad_check_mode_production_path.py` | **new** — 7 tests (§7) |
| `docs/ENGINEERING_CHECK_MODE_INTEGRATION_AUDIT_2026-10-21.md` | **new** — this record |

---

## 7. Focused regression cases

`tests/test_mostofinejad_check_mode_production_path.py`:

| Test | What it pins |
| :-- | :-- |
| `test_check_mode_evaluates_only_the_callers_layout` | exactly one arrangement is evaluated; it is the caller's 4Φ30 with the caller's groups and area; the book's printed 2827 mm² equals 4·π·15²; no compliant candidate and no recommendation are advertised |
| `test_check_mode_report_labels_only_the_checked_arrangement` | the report's `candidates.count == 1`, `per_candidate_checks` has one entry labelled `4Φ30` with the caller's groups, and exactly **one** forward-capacity step — the arrangement was checked once |
| `test_check_mode_and_design_mode_agree_on_the_same_arrangement` | **cross-workflow integration**: the same 4Φ30 arrangement yields the same d, provided area, ε_t and φM_n whether it is reached by design mode (enumeration → per-candidate check at its own depth) or by check mode (verification of the as-installed layout) |
| `test_check_mode_capacity_failure_is_reported_as_a_failure` | a 2Φ30 layout that cannot carry the book's M_max: capacity FAIL with `INSUFFICIENT_FLEXURAL_CAPACITY`, `is_compliant False`, `block_reason` names capacity, the report status is FAIL and nothing is advertised as compliant |
| `test_check_mode_blocked_mandatory_check_is_not_reported_as_a_pass` | the unresolved development-length check stays `UNVERIFIED_RULE_BLOCKED`, blocks the check verdict, and is never projected as PASS |
| `test_check_mode_never_makes_a_design_finalizable` | `is_finalizable False`, `anchorage_verified None`, and the anchorage limitation is still stated in the report |
| `test_design_mode_enumeration_and_recommendation_are_unchanged` | design mode still enumerates the catalog, checks every arrangement at its own area, keeps `recommended ∈ compliant_candidates`, and still carries the `BG-PROJ-SEL-001` rationale |

### Mutation check

The pre-fix behaviour was restored temporarily (the check-mode branch reduced
to "use the catalog proposals when the enumeration produced any") and the new
suite was re-run:

```
FAILED test_check_mode_evaluates_only_the_callers_layout          (assert 11 == 1)
FAILED test_check_mode_report_labels_only_the_checked_arrangement  (assert 11 == 1)
FAILED test_check_mode_capacity_failure_is_reported_as_a_failure   (assert 11 == 1)
3 failed, 4 passed
```

The three tests that pin the corrected behaviour fail against the defective
implementation; the four that pin unchanged behaviour (design mode, cross-mode
agreement, blocked state, finalization) still pass, as they must. The engine
was restored immediately afterwards and the whole suite re-run.

---

## 8. Verification results

| Check | Command | Result |
| :-- | :-- | :-- |
| Focused: new check-mode suite | `python -m pytest tests/test_mostofinejad_check_mode_production_path.py` | **7 passed** |
| Focused: orchestration / report / snapshot / selection | `python -m pytest tests/test_design_orchestration.py tests/test_design_report.py tests/test_design_input_snapshot.py tests/test_candidate_selection_policy.py tests/test_candidate_selection_approved_policy.py` | **336 passed** |
| Focused: Mostofinejad regressions (5-1, 5-2, 5-5, 5-6) | `python -m pytest tests/test_reference_mostofinejad_examples.py tests/test_mostofinejad_production_path.py tests/test_mabhas9_as_required_source_validation.py tests/test_mostofinejad_example_5_1_source_validation.py tests/test_flexure_as_required.py` | **142 passed** |
| Full suite | `python -m pytest` | **1594 passed** in 3.92 s (baseline before this work: 1587) |
| Strict typing | `python -m mypy --strict src` | **Success: no issues found in 29 source files** |

**These green checks do not by themselves validate the engineering.**
`is_finalizable` is still `False` for every run, and anchorage remains
unverified by construction.

---

## 9. What is preserved

| Item | Status |
| :-- | :-- |
| Per-candidate minimum-reinforcement gate (BG-FLEX-MIN-001 at the candidate's own depth, with the Clause 9-11-5-1-3 waiver) | **unchanged** |
| Selection policy `BG-PROJ-SEL-001` and its lexicographic ranking | **unchanged** — the policy id, objective, runner-up, withheld list and bounds sensitivity are all still reported |
| Documented search bounds (`min_bars`, `max_bars`, `max_excess_ratio`, `allow_mixed_two_sizes`) and the bounded-search disclosure | **unchanged** |
| `BG-PROJ-SEL-001` remains a *project-level software-design preference*, never presented as a Mabhas 9 requirement | unchanged |
| `is_finalizable` / `anchorage_verified` | **unchanged** — `anchorage_verified` is `None` on every path and `is_finalizable` is `False` for every run |
| Mixed-diameter withholding from the recommendation | unchanged |
| Rule statuses, registry, gatekeeper | **unchanged** — no rule promoted, demoted or re-registered |
| Examples 5-1, 5-2, 5-5, 5-6 regressions | **all still pass** (142 focused tests; full suite green) |
| Design-mode results and report payload | **byte-identical** (SHA-256, §6.2) |

---

## 10. Remaining limitations

1. **The anchorage blocker is unchanged.** `anchorage_verified` is `None` on
   every return path of `run_design_orchestration`, so `is_finalizable` is
   `False` for every run, in both modes. A computed `l_d` is **not** anchorage
   verification and is never treated as such.
2. **Shear and transverse reinforcement remain unresolved** unless the caller
   supplies an explicit stirrup arrangement and the explicit tie inputs; in
   design mode without them `shear_compliant` is `None` (REVIEW_REQUIRED) and
   the design is blocked.
3. **The development-length evaluator is single-diameter only** and requires
   typed material classifications; without them `ld_check` is
   `UNVERIFIED_RULE_BLOCKED` and the check verdict stays `False`.
4. **`constructability_verified` is permanently `False`** — the catalog is area
   mathematics only.
5. **The candidate search is bounded**, so "no compliant candidate" is never
   an exhaustive result; the bound disclosure is reported with numbers.
6. **`checks_summary` counted the development-length check twice.** This was
   recorded here as the next candidate gap; it was **closed later the same
   day** — see §12.
7. One worked example is not a proof of general engineering correctness.

---

## 11. Verdict

**COMPLETE** for the selected gap: a material integration defect between the
verified lower-level calculations and the production check-mode workflow was
found, reproduced against a source-verified Mostofinejad arrangement, corrected
in the smallest responsible surface, and pinned by mutation-verified regression
tests. The design-mode workflow is provably unchanged, and every mandatory
gate, the selection policy, the search bounds and the fail-closed finalization
behaviour are intact.

---

## 12. Next recommended engineering task

**Correct the `checks_summary` tally so that each evaluated trace step is
counted exactly once** (the development-length step is currently counted twice
— once through `results[*].ld_check` and once through `ld_steps`), and extend
`tests/test_design_report.py::test_checks_summary_counts_agree_with_reported_steps`
so that it tallies each *distinct* step rather than re-talling the same step.

It is the next candidate because it is the same class of defect that was closed
here — a **machine-readable report that does not faithfully state what the run
evaluated** — it is small, it is testable against the existing report
projection, and it needs no engineering assumption. It was not closed in this
session because only one gap was in scope and this one is a reporting inaccuracy
of a tally, not of a compliance outcome or a design result.

### Update — closed on 2026-10-21 (later session)

The task above was **executed and closed later the same day**. The tally now
counts each **distinct evaluated step** once, keyed on the identity of the step
object; the matching omission (the per-candidate
`flexural_extension_at_candidate_development_length` check was evaluated and
reported but never tallied) was closed with it. Five new focused tests, an
updated existing test and two negative controls (the duplicate-counting
behaviour restored) were added. `checks_summary` is the **only** payload key
whose value changed; every individual check outcome and every verdict is
byte-identical.

See `docs/ENGINEERING_CHECKS_SUMMARY_COUNTING_AUDIT_2026-10-21.md` for the
full record.

**Update — carried out on 2026-10-21 (later session).** The next task proposed
above was executed: the provided shear / transverse arrangement contract was
audited end to end and two defects were corrected — the transverse
finalization blocker kind (an evaluated failure was reported as an unresolved
`BLOCKED` condition) and the public contract documentation of
`provided_clear_spacing_mm` (it names the **tie** clear spacing, the quantity
the verified rule it is forwarded to actually checks, not the longitudinal-bar
clear spacing). See
`docs/ENGINEERING_PROVIDED_TRANSVERSE_ARRANGEMENT_AUDIT_2026-10-21.md`. The
task that follows it is the owner/source decision on the printed
clear-spacing factor `۱/۳۳` of Clauses 9-21-6-2-1(الف) and 9-21-6-3-1(الف).

The standing engineering blocker remains the **available-development-length
(anchorage) dependency**: it needs an owner/source decision on the physical
start and end points of the available embedment, recorded in
`docs/VERIFIED_RULES.md`, before any `l_d ≤ L_available` comparison can be
implemented. It cannot be closed by inventing a length, and it was not
weakened here.

---

*All measurements in this document were produced by the commands shown; no
result is stated as expected rather than observed.*
