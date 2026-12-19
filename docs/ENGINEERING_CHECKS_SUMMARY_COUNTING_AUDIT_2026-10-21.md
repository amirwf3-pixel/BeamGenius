# BeamGenius — `checks_summary` Counting-Unit Correction

**Date:** 2026-10-21
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD:** `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (unchanged — no commit made)
**Repository root:** `D:\BeamGenius\project`
**Baseline:** 1 594 tests passing, `mypy --strict src` clean (29 source files)
**After this work:** 1 599 tests passing, `mypy --strict src` clean (29 source files)
**Scope:** the `checks_summary` projection of the design report. No engineering
formula, acceptance criterion, candidate ranking, search bound or compliance
gate was touched. No rule status was changed; no rule was promoted.

---

## 1. Workspace integrity

| Item | Value |
| :-- | :-- |
| Branch | `arena/b9cd291a-beamgenius` (before and after) |
| HEAD | `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (before and after) |
| `origin/main` | `df8067a` — **untouched** |
| Working tree before | 92 status lines (37 modified tracked + 55 untracked paths) |
| Working tree after | 92 status lines (37 modified tracked + 55 untracked paths) |
| `pytest` (before) | **1594 passed** |
| `pytest` (after) | **1599 passed** (+5 new tests) |
| `mypy --strict src` (before/after) | **Success: no issues found in 29 source files** |
| `git diff --check` | **exit 0** — no whitespace errors (only the pre-existing LF→CRLF notices on `docs/DESIGN_RULES.md` and `tests/test_dispatcher_tie_spacing_by_frame_type.py`, which are unrelated to this task) |

No commit, push, reset, clean, stash, checkout, switch or rebase was performed.
All pre-existing modifications and untracked files were preserved.

### 1.1 Files changed by this task

| File | Change |
| :-- | :-- |
| `src/beamgenius/report.py` | `_iter_outcomes` replaced by `_iter_evaluated_steps` (distinct evaluated steps); `_checks_summary` tallies those; module docstring states the counting unit |
| `tests/test_design_report.py` | `test_checks_summary_counts_agree_with_reported_steps` updated; new class `TestChecksSummaryCounting` (5 tests); two module-level helpers |
| `tests/test_design_input_snapshot.py` | `_GOLDEN_CHECKS_SUMMARY` corrected (the tally, not the engineering values) + explanatory comment |
| `docs/ENGINEERING_CHECKS_SUMMARY_COUNTING_AUDIT_2026-10-21.md` | **new** — this record |
| `docs/ENGINEERING_CHECK_MODE_INTEGRATION_AUDIT_2026-10-21.md` | §10/§12 updated: the gap recorded there as "the next recommended task" is now closed |

Everything else in the working tree retains its pre-task content.

---

## 2. Root cause

### 2.1 The duplicate-counting path

`report.py::_checks_summary` tallied **references to** trace steps, not
**distinct evaluated steps**. The old `_iter_outcomes` yielded one outcome per
reference:

```
results[*].spacing_check, .cover_check, .capacity_check,
          .min_reinforcement_check, .rect_tie_unrestrained_check, .ld_check
shear_steps[*]
shear_domain.steps[*]
ld_steps[*]                       <-- the SAME objects as results[*].ld_check
flexural_extension_step
```

In the production orchestration the candidate's development-length step is
**one** immutable `CalculationTraceStep` object stored in **two** places:

* `CandidateComplianceResult.ld_check` (the per-candidate check), and
* `DesignOrchestrationResult.ld_steps` (the beam-level sequence),

and the report projects **both**: `per_candidate_checks[].checks[]` (entry
`"development_length"`) and the top-level `development_length_steps`. The old
tally therefore counted every development-length evaluation **twice**.

### 2.2 The matching omission

The same collector omitted the per-candidate
`flexural_extension_at_candidate_development_length` check
(`CandidateComplianceResult.flexural_extension_check`), which the report *does*
project inside `per_candidate_checks`. A step that was evaluated and reported
was missing from the tally.

### 2.3 Measured evidence

Two production-shaped runs (Example 5-6 main case: `b = 350 mm`, `h = 600 mm`,
`d = 535 mm`, `f'c = 28 MPa`, `f_y = 350 MPa`, `M_u = 401.6 kN·m`, caller
layout 4Φ30 — the book's own selection):

| Run | References to steps | Distinct step objects | `sum(checks_summary)` before |
| :-- | --: | --: | --: |
| design mode, no shear, ld blocked | 89 | **67** | **78** (11 too many) |
| design mode + shear + flexural extension + computed ld | 100 | **89** | **89** (same total, wrong composition) |

The second row is the more instructive one: the totals coincided **by
accident** — the 11 duplicated development-length steps exactly compensated
the 11 omitted per-candidate flexural-extension steps — while the composition
was wrong in both directions.

Verified identity relationships in the production run:

```
BG-DEV-LENGTH-TENSION-001   x11 objects, each referenced TWICE
                             (results[i].ld_check  and  ld_steps[i])
BG-SHEAR-VS-001              x2 DISTINCT objects  (required demand / provided arrangement)
BG-SHEAR-PHI-001             x2 DISTINCT objects
BG-FLEX-EXT-001              x12 DISTINCT objects (11 per-candidate + 1 beam-level)
```

So the rule id is **not** a safe identity: two distinct evaluations of
BG-SHEAR-VS-001 exist in one run, and collapsing by rule id or display name
would merge genuinely separate evaluations.

---

## 3. The correction

### 3.1 Implemented behaviour

`report.py::_iter_evaluated_steps` yields every **distinct evaluated step**
of the result exactly once, keyed on the **identity of the step object**:

```python
    seen: Dict[int, CalculationTraceStep] = {}

    def _emit(step):
        if step is None:
            return
        key = id(step)
        if key in seen:
            return
        seen[key] = step
        yield step
```

* the two references to a candidate's development-length step are the **same
  immutable object**, so that evaluation is counted **once**;
* two genuinely separate evaluations are **separate objects** and stay
  separately counted — the required and the provided BG-SHEAR-VS-001 checks,
  the two BG-SHEAR-PHI-001 checks, the two shear-domain steps, and the eleven
  per-candidate plus one beam-level BG-FLEX-EXT-001 checks;
* the omitted per-candidate flexural-extension check is now included, because
  it is an evaluated step that the report represents;
* `seen` keeps the step alive for the duration of the iteration, so an
  identity key cannot be recycled while the iteration runs.

Identity — not the rule id, not the display name, not the content — is the
key, precisely so that two distinct evaluations of the same rule are never
collapsed.

### 3.2 Why the schema is unchanged

`SCHEMA_VERSION` stays **1.7**. Nothing was added to or removed from the
payload: `checks_summary` keeps the same four keys
(`PASS` / `FAIL` / `NOT_EVALUATED` / `UNVERIFIED_RULE_BLOCKED`), the same
semantics and the same position. Only the **numbers** change, because the
previous numbers counted references. The schema of the report is therefore
compatible; no version bump is warranted, and none was made.

### 3.3 The tally is the only thing that moved

The full report payload was captured with and without the correction on the
same production run and compared key by key:

```
payload keys that differ: ['checks_summary']
  checks_summary : {'FAIL': 7,  'NOT_EVALUATED': 0, 'PASS': 80, 'UNVERIFIED_RULE_BLOCKED': 2}
                -> {'FAIL': 18, 'NOT_EVALUATED': 0, 'PASS': 69, 'UNVERIFIED_RULE_BLOCKED': 2}
```

* `PASS` 80 → 69: the eleven development-length steps (`COMPUTED`) are no
  longer counted twice;
* `FAIL` 7 → 18: the eleven per-candidate flexural-extension evaluations
  (`FAIL`) are no longer omitted;
* the total is 89 = the number of **distinct evaluated steps** in that run.

Every individual check step, outcome, intermediate value, diagnostic,
`overall_status`, `is_finalizable`, selection rationale, finalization blocker
and limitation is **byte-identical**.

---

## 4. Regression evidence

### 4.1 Tests added / updated

| Test | What it establishes |
| :-- | :-- |
| `test_checks_summary_counts_agree_with_reported_steps` (updated, `tests/test_design_report.py`) | the summary equals a tally of the **distinct** steps the report represents; the correspondence between the per-candidate `development_length` projection and the top-level `development_length_steps` is *matched and asserted*, not assumed; the shear-domain steps are now included in the tally (the old tally omitted them) |
| `TestChecksSummaryCounting::test_development_length_step_referenced_twice_is_counted_once` | the two references are the same object (`results[i].ld_check is ld_steps[i]`); the blocked bucket equals the number of distinct development-length evaluations, not twice; the summary total equals the number of distinct steps and is strictly smaller than the number of references |
| `TestChecksSummaryCounting::test_distinct_evaluations_of_the_same_rule_stay_separate` | the shear path's two BG-SHEAR-VS-001 evaluations are separate objects with different results and are both counted and both reported |
| `TestChecksSummaryCounting::test_summary_keeps_every_status_meaning` | nothing is dropped (`sum == number of distinct steps`), nothing is invented, and no blocked / invalid / jurisdiction-blocked / failed step lands in the PASS bucket |
| `TestChecksSummaryCounting::test_check_mode_summary_matches_its_distinct_steps` | the corrected check-mode workflow (one arrangement, one set of per-candidate checks) reports a faithful summary |
| `TestChecksSummaryCounting::test_summary_of_a_run_whose_design_stage_was_blocked_is_not_a_pass` | a run whose design stage was blocked reports `PASS == 0`; the overall status is `UNVERIFIED_RULE_BLOCKED` (the rule was evaluated and blocked, so the outcome is unknown), renamed from `..._without_any_evaluation_...` on 2026-10-21 when that classification was corrected |
| `tests/test_design_input_snapshot.py::_GOLDEN_CHECKS_SUMMARY` (corrected) | the golden tally is now `{PASS 40, FAIL 8, NOT_EVALUATED 2, UNVERIFIED_RULE_BLOCKED 10}` (was `20` blocked) with a comment recording why; the golden As,design, candidate labels, compliant count, recommended label and per-check outcomes are untouched |

### 4.2 Negative controls (the duplicate-counting behaviour restored)

The implementation was temporarily broken in two ways and the suite re-run; the
correct implementation was restored immediately afterwards.

| Injected defect | Result |
| :-- | :-- |
| **M1** — `_emit` always yields (references counted, no identity de-duplication) | **6 failed, 80 passed**: `test_checks_summary_counts_agree_with_reported_steps`, `test_golden_report_summary_is_unchanged`, and 4 of the 5 new focused tests (`…referenced_twice_is_counted_once`, `…same_rule_stay_separate`, `…keeps_every_status_meaning`, `…check_mode_summary_matches…`) |
| **M2** — M1 **plus** omitting the per-candidate flexural-extension check (the exact pre-fix behaviour) | **5 failed, 51 passed** — the same set, confirming that the *omission* is caught independently of the *duplicate* |

Both mutations were reverted before the final validation run; the restored
implementation is the one committed to the working tree.

---

## 5. Validation

| Check | Command | Result |
| :-- | :-- | :-- |
| Focused: summary tests | `python -m pytest tests/test_design_report.py -k "ChecksSummary or checks_summary" -v` | **6 passed**, 50 deselected |
| Orchestration / report / snapshot / serialization | `python -m pytest tests/test_design_report.py tests/test_design_input_snapshot.py tests/test_design_orchestration.py tests/test_flexural_extension_orchestration.py tests/test_anchorage_evidence_and_candidate_extension.py tests/test_mostofinejad_check_mode_production_path.py tests/test_mostofinejad_production_path.py` | **367 passed** |
| Full suite | `python -m pytest` | **1599 passed** in 4.14 s (baseline 1594) |
| Strict typing | `python -m mypy --strict src` | **Success: no issues found in 29 source files** |
| Whitespace | `git diff --check` | **exit 0** |

---

## 6. Report semantics — evidence

1. **The summary now matches the distinct evaluated steps.** The focused
   tests assert the summary against two independent reconstructions: a
   result-level walk that de-duplicates by object identity, and a payload-level
   walk that matches the candidate development-length projection to its
   top-level counterpart and then counts each evaluation once.
2. **Outcomes are unchanged.** The payload diff against the pre-fix
   implementation shows `checks_summary` as the only differing key (§3.3).
   Every per-check status, outcome name, intermediate value and diagnostic is
   identical.
3. **Nothing is upgraded.** A blocked, invalid, jurisdiction-blocked or
   failed step still maps to `UNVERIFIED_RULE_BLOCKED` / `FAIL`, never to
   `PASS`; a not-applicable rule still maps to `NOT_EVALUATED`; the mapping
   itself (`_OUTCOME_TO_STATUS`) was not touched.
4. **Nothing is dropped.** The summary total equals the number of distinct
   evaluated steps in every fixture, and the previously omitted per-candidate
   flexural-extension evaluation is now counted.

---

## 7. Engineering safety

| Item | Status |
| :-- | :-- |
| Engineering formulas, acceptance criteria, candidate ranking (`BG-PROJ-SEL-001`), search bounds (`min_bars` / `max_bars` / `max_excess_ratio` / `allow_mixed_two_sizes`), per-candidate minimum-steel gate | **untouched** — the change is confined to the report projection |
| Rule statuses, registry, gatekeeper | **untouched** — nothing promoted or demoted |
| `overall_status`, `check_verdict`, `is_finalizable`, the finalization blockers | **untouched** — the payload diff confirms they are byte-identical |
| `anchorage_verified` | still `None` on every path |
| `is_finalizable` | still `False` for every run, in both modes |
| The corrected check-mode workflow (one checked arrangement) | **unchanged** — `tests/test_mostofinejad_check_mode_production_path.py` still passes |
| Examples 5-1, 5-2, 5-5, 5-6 regressions | **unchanged** — all still pass |

---

## 8. Remaining limitations

1. **The anchorage blocker is unchanged.** `anchorage_verified` is `None` on
   every return path of `run_design_orchestration`, so `is_finalizable` is
   `False` for every run, in both modes. A computed `l_d` is **not** anchorage
   verification: no verified Mabhas 9 clause defines the physical start and
   end points of the available embedment, so no `l_d ≤ L_available` comparison
   can be formed. **No available-embedment geometry was invented.**
2. Shear and transverse reinforcement remain unresolved unless the caller
   supplies an explicit stirrup arrangement and the explicit tie inputs;
   `shear_compliant` is `None` (REVIEW_REQUIRED) without them.
3. The development-length evaluator remains single-diameter only and needs
   typed material classifications.
4. `constructability_verified` remains permanently `False`; the candidate
   search remains bounded, so "no compliant candidate" is never exhaustive.
5. **The payload cannot express identity.** The JSON projection of a step is a
   mapping, so a consumer of the JSON cannot tell by itself which two
   projections are the same evaluation; the report's schema expresses the
   correspondence positionally (`per_candidate_checks[i]` ↔
   `development_length_steps[i]`). The production guarantee is enforced in the
   engine, where identity is available.
6. Green tests do not establish engineering readiness.

---

## 9. Verdict

**COMPLETE** for the assigned scope: the duplicate-counting path and the
matching omission were diagnosed with production-shaped measurements, corrected
in the smallest responsible surface (the report projection only), pinned by
five new focused tests plus an updated existing test, and verified by two
negative controls that each make the suite fail. The payload evidence shows
that no individual check outcome, engineering value, gate or verdict changed.

---

## 10. Next recommended engineering task

**Give the shear and transverse-reinforcement domain a decidable
"provided arrangement" contract, so that `shear_compliant` is a computed
`True`/`False` instead of `None` (REVIEW_REQUIRED) for an ordinary
non-seismic design.**

> **Update — carried out on 2026-10-21 (later session).** This task was
> executed. The contract was audited end to end and the four arrangement
> states (absent / incomplete / malformed / failing / passing) are now
> distinguished explicitly and machine-readably: an evaluated transverse
> failure is reported as a `FAILURE` blocker instead of an unresolved
> `BLOCKED` condition, and the public contract documentation of
> `provided_clear_spacing_mm` was corrected to name the **tie** clear spacing.
> See `docs/ENGINEERING_PROVIDED_TRANSVERSE_ARRANGEMENT_AUDIT_2026-10-21.md`.
> The task that follows is the owner/source decision on the printed
> clear-spacing factor of Clauses 9-21-6-2-1(الف) and 9-21-6-3-1(الف).

It is the next highest-value task on the evidence of this audit and of the
repository as a whole:

* the current design path resolves `shear_compliant = None` whenever a shear
  demand is supplied without a caller-provided stirrup arrangement, and the
  continuous transverse domain then leaves BG-TRANS-TIE-DIA-001 and
  BG-TRANS-TIE-SPACING-001 `UNVERIFIED_RULE_BLOCKED` — so **every** design
  that asks for shear is blocked on the transverse rules even when the caller
  supplied everything those rules need;
* the inputs those rules need (`provided_tie_diameter_mm`,
  `provided_spacing_s_mm`, `provided_clear_spacing_mm`,
  `longitudinal_yield_strength_mpa`) are already explicit, opt-in and
  never defaulted, so the contract exists — what is missing is a documented
  statement of *when* a provided arrangement is considered to exist, and a
  report field that says so instead of leaving the reader to infer it from a
  `None`;
* it is bounded, testable against the existing rules and requires **no new
  Mabhas 9 source verification**: the rules are already VERIFIED, and the
  work is in the orchestration's contract and its disclosure, exactly as the
  present correction was;
* it is the last mandatory beam-level gate between a complete run and
  finalization, and it does **not** touch the anchorage dependency, which
  remains a separate owner/source decision.

---

*All measurements in this document were produced by the commands shown; no
result is stated as expected rather than observed.*
