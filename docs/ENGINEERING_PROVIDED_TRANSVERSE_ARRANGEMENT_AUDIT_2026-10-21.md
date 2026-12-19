# BeamGenius — Provided Shear / Transverse Arrangement Contract: Audit and Correction

> **UPDATE 2026-10-21 (later session).** The open source-interpretation item in
> §6 of this document has been **resolved and the affected rules corrected**:
> the §6 quotation had dropped the disambiguating multiplier word «برابر» from
> Clause 9-21-6-2-1(الف), and the printed token «۱/۳۳» is the **Persian decimal
> 1.33**, not "one third". `BG-TRANS-TIE-SPACING-001` and
> `BG-TRANS-SPIRAL-SPACING-001` now implement `(4/3)·d_agg` instead of
> `d_agg/3`. Consequently the `d_agg/3` statements in §3, §6, §9 and §11 of
> this document are **historical and superseded**; they are left unchanged so
> the original record stays intact. See
> `docs/ENGINEERING_TRANSVERSE_CLEAR_SPACING_FACTOR_AUDIT_2026-10-21.md`.

**Date:** 2026-10-21
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD:** `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (unchanged — no commit made)
**Repository root:** `D:\BeamGenius\project`
**Baseline:** 1 599 tests passing, `mypy --strict src` clean (29 source files)
**After this work:** 1 616 tests passing, `mypy --strict src` clean (29 source files)
**Scope:** the production shear / transverse-reinforcement workflow for an
ordinary (non-seismic) beam with a **caller-provided** transverse arrangement.
No engineering formula, acceptance criterion, rule status, candidate-ranking
policy or search bound was changed. No rule was promoted. No source
verification was started.

---

## 1. Workspace integrity

| Item | Value |
| :-- | :-- |
| Branch | `arena/b9cd291a-beamgenius` (before and after) |
| HEAD | `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (before and after) |
| `origin/main` | `df8067a` — **untouched** |
| Working tree before | 93 status lines (37 modified tracked + 56 untracked paths) |
| Working tree after | 94 status lines (+1 new test file) |
| `pytest` (before) | **1599 passed** |
| `pytest` (after) | **1616 passed** (+17 new tests) |
| `mypy --strict src` (before/after) | **Success: no issues found in 29 source files** |
| `git diff --check` | **exit 0** |

No commit, push, reset, clean, stash, checkout, switch or rebase was performed.
All pre-existing modifications and untracked files were preserved; the
extensive uncommitted work of the earlier sessions is intact.

### 1.1 Files changed by this task

| File | Change |
| :-- | :-- |
| `src/beamgenius/engine/design_orchestration.py` | (a) the transverse finalization blocker now uses the existing `_kind_for()` mapping, so an **evaluated** failure is reported as `FAILURE` and only an unevaluated rule as `BLOCKED`; (b) the public docstring of `provided_clear_spacing_mm` now names the **tie** clear spacing (the quantity the verified rule it is forwarded to actually checks) and distinguishes it from the engine-derived longitudinal-bar clear spacing |
| `tests/test_provided_transverse_arrangement_contract.py` | **new** — 17 production-shaped orchestration tests covering the whole arrangement contract |
| `docs/ENGINEERING_PROVIDED_TRANSVERSE_ARRANGEMENT_AUDIT_2026-10-21.md` | **new** — this record |
| `docs/ENGINEERING_CHECKS_SUMMARY_COUNTING_AUDIT_2026-10-21.md` | §10 next-task pointer updated (the task proposed there is the one carried out here) |

---

## 2. The production call path

```
run_design_orchestration(..., vu_n, stirrups, provided_tie_diameter_mm,
                         provided_spacing_s_mm, provided_clear_spacing_mm,
                         longitudinal_yield_strength_mpa, jurisdiction_mode)
 ├─ Step 1  evaluate_mabhas9_as_required        -> As,design (flexural)
 ├─ Step 3  enumerate_rebar_candidates          -> catalog proposals
 ├─ Step 4–5 per candidate: spacing / min-steel / cover / capacity /
 │           rect-tie / development length      -> is_compliant
 ├─ Step 6  _evaluate_shear_design_checks(...)
 │     BG-SHEAR-VC-001, BG-SHEAR-MIN-001, BG-SHEAR-PHI-001,
 │     BG-SHEAR-VS-001 (demand), BG-SHEAR-VS-001 (provided),
 │     BG-SHEAR-VS-MAX-001, BG-SHEAR-PHI-001 (full), BG-SHEAR-SPACING-001
 │     -> shear_compliant  (True / False / None)
 ├─ Step 7  _evaluate_continuous_shear_domain(...)
 │     BG-TRANS-TIE-DIA-001      (Clause 9-21-6-2-2)
 │     evaluate_tie_spacing_by_frame_type (dispatch)
 │        None / ORDINARY -> BG-TRANS-TIE-SPACING-001 (9-21-6-2-1)
 │        MEDIUM_DUCTILITY -> BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001 (blocked)
 │        HIGH_DUCTILITY   -> BG-TRANS-SEISMIC-TIE-SPACING-HIGH-001  (blocked)
 ├─ post-gate  transverse_definitive_failure -> withdraw the recommendation
 ├─ _finalization_blockers -> is_finalizable (fail closed)
 └─ build_design_report -> JSON / text projection
```

---

## 3. The minimum complete arrangement contract

Each row is a **required input of one specific verified rule**; nothing is
inferred from the existence of a field. "Absent" means the input was not
supplied; "malformed" means a value was supplied but rejected.

| Check | Rule (clause) | Required inputs | Who supplies them | Supported outcomes |
| :-- | :-- | :-- | :-- | :-- |
| Tie diameter | `BG-TRANS-TIE-DIA-001` (9-21-6-2-2) | `is_bundled` (bool) | `BeamGeometry.is_bundled` — **must be stated** (default `None` ⇒ blocked) | absent ⇒ `UNVERIFIED_RULE_BLOCKED`; malformed ⇒ `INVALID_INPUT`; below the branch minimum ⇒ `FAIL`; else `PASS` |
| | | `longitudinal_bar_diameter_mm` | derived: caller's bars in check mode, recommended candidate's bars in design mode | absent ⇒ blocked; else the 10 mm / 12 mm branch is selected (32 < d_b < 34 mm ⇒ blocked) |
| | | `provided_tie_diameter_mm` | **caller** | absent ⇒ blocked; malformed ⇒ `INVALID_INPUT`; < required ⇒ `FAIL` |
| Tie spacing | `BG-TRANS-TIE-SPACING-001` (9-21-6-2-1) | `provided_clear_spacing_mm` (**tie** clear spacing) | **caller** | absent ⇒ blocked; malformed ⇒ `INVALID_INPUT`; < d_agg/3 ⇒ `FAIL` |
| | | `provided_center_to_center_spacing_mm` | **caller** (`provided_spacing_s_mm`) | absent ⇒ blocked; malformed ⇒ `INVALID_INPUT`; > min(16·db_long, 48·db_trans, dim) ⇒ `FAIL` |
| | | `aggregate_size_mm` | **caller** (also gates the longitudinal spacing rule) | absent ⇒ blocked |
| | | `longitudinal_bar_diameter_mm` | derived (as above) | absent ⇒ blocked |
| | | `transverse_bar_diameter_mm` | derived from the tie-diameter result — **only when that rule PASSes** | absent ⇒ blocked (`MISSING_TRANSVERSE_BAR_DIAMETER`) |
| | | `smallest_member_dimension_mm` | derived: min(bw, h) | absent ⇒ blocked |
| Shear adequacy | `BG-SHEAR-*` (9-8-4) | `vu_n`, the section, the longitudinal steel | **caller** (`vu_n`) + section | `shear_compliant = True` only when every applicable shear rule passes; `False` on an evaluated failure; `None` (REVIEW_REQUIRED) when no arrangement exists to verify |
| Seismic tie spacing | `BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001` / `-HIGH-001` | — | — | **VERIFY_PENDING**: always `UNVERIFIED_RULE_BLOCKED`, never `PASS`/`FAIL` |

**Complete, valid non-seismic arrangement** = `stirrups` supplied **and**
`is_bundled` stated **and** `provided_tie_diameter_mm`,
`provided_spacing_s_mm` and `provided_clear_spacing_mm` supplied **and**
`aggregate_size_mm` supplied **and** a shear demand (`vu_n`) — that is the
minimum for the shear and transverse gates to reach a verdict.

**What is deliberately NOT derived.** `provided_clear_spacing_mm` is not
derived from `StirrupLayout`, cover or bar diameters: the tie clear spacing is
a property of the *finalized* arrangement, and deriving it from candidate
geometry would conflate a design proposal with a design selection. The
**longitudinal** bar clear spacing is a different quantity and is derived by
the engine from the bars actually present (candidate in design mode, caller's
layout in check mode) and checked by `BG-DETAIL-LONG-SPACING-001`
(Clause 9-21-2-1-1). No default is substituted for any absent input.

---

## 4. The four arrangement states and where each is reported

| State | Trigger | Transverse rule outcome | `shear_compliant` | Blocker kind (after this work) | Overall status | Recommendation |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| **absent** | no `stirrups` and none of the explicit transverse inputs | `UNVERIFIED_RULE_BLOCKED` (names the missing input) | `None` (REVIEW_REQUIRED) | `BLOCKED` | `UNVERIFIED_RULE_BLOCKED` | provisional, kept |
| **incomplete** | some explicit inputs missing | `UNVERIFIED_RULE_BLOCKED` (names the missing input) | per the shear rules | `BLOCKED` | `UNVERIFIED_RULE_BLOCKED` | provisional, kept |
| **malformed** | a supplied value is rejected | `INVALID_INPUT` (names the field) | per the shear rules | **`FAILURE`** | `FAIL` | withdrawn |
| **failing** | a limit is violated | `FAIL` (names the violated limit) | per the shear rules | **`FAILURE`** | `FAIL` | withdrawn |
| **passing** | every checked limit satisfied | `PASS` | `True` | no blocker | `UNVERIFIED_RULE_BLOCKED` (ld + anchorage) | kept |

`shear_compliant` deliberately reports the **shear** rules only. A
tie-diameter failure is a transverse-detailing failure; it does not make the
section's shear resistance inadequate. The two verdicts are reported
separately, and the arrangement is still rejected: the recommendation is
withdrawn and the transverse blocker is recorded.

---

## 5. Defects found and corrected

### 5.1 D1 (FIXED) — an evaluated transverse failure was reported as an unresolved blocker

**Root cause.** In `_finalization_blockers` the transverse branch hard-coded
`kind=FinalizationBlockerKind.BLOCKED` for every blocking transverse step,
while the per-candidate branch in the same function used the existing
`_kind_for()` helper (FAIL / INVALID_INPUT → `FAILURE`, otherwise `BLOCKED`).

**Consequence.** The report's documented vocabulary is "kind FAILURE = a
mandatory check was evaluated and failed; kind BLOCKED = the check could not be
evaluated to a verdict" (`report.py::finalization.note`, and the
`FinalizationBlockerKind` docstring). A provided arrangement that was
evaluated and **rejected** — a tie diameter below the Clause 9-21-6-2-2
minimum, a c-c spacing beyond the Clause 9-21-6-2-1-ب limit, or a malformed
value — was therefore reported as an *unresolved* condition. The same
information is contradicted elsewhere in the same report: the per-check status
of that very step is `FAIL` (the report reduces `INVALID_INPUT` to `FAIL`),
and the recommendation had already been withdrawn.

**Correction (smallest responsible surface).** Use the existing `_kind_for()`
mapping in the transverse branch — one line — so the blocker kind agrees with
the reported per-check status.

**Observable effect.** For a failing or malformed arrangement the design's
overall status is now `FAIL` (a known negative outcome) instead of
`UNVERIFIED_RULE_BLOCKED` (an unknown outcome). A genuinely unevaluated
transverse rule (missing input, or a `VERIFY_PENDING` seismic rule) still
reports `BLOCKED`, so nothing unresolved was promoted.

### 5.2 D2 (FIXED) — the public contract named the wrong physical quantity

**Root cause.** The `run_design_orchestration` docstring described
`provided_clear_spacing_mm` as "the clear distance between adjacent
**longitudinal bars**", but the input is forwarded unchanged to
`BG-TRANS-TIE-SPACING-001`, whose verified requirement (Clause 9-21-6-2-1-الف,
in the **ties** section §9-21-6-2) is the **tie** clear spacing, and whose own
required-input contract in `docs/VERIFIED_RULES.md` names it the tie clear
spacing.

**Consequence.** A caller following the public documentation would have
supplied the longitudinal-bar clear spacing where the tie clear spacing is
required — silently evaluating a different quantity.

**Correction.** The public docstring now names the tie clear spacing, states
that the input is forwarded unchanged to `BG-TRANS-TIE-SPACING-001`, and
records that the longitudinal-bar clear spacing is a different quantity which
the engine derives from the bars actually present and checks with
`BG-DETAIL-LONG-SPACING-001`. The parameter name was **not** changed: it is a
public keyword argument recorded in the input snapshot and the report, and
renaming it would break every caller without changing the engineering.

### 5.3 Not changed, and why

| Item | Decision |
| :-- | :-- |
| `shear_compliant` semantics | unchanged — it reports the shear rules only. Forcing it to a Boolean in the absent-arrangement case would fabricate a verdict. |
| Deriving the tie clear spacing from `StirrupLayout` | not done — it would conflate candidate geometry with a finalized selection, and the explicit-input contract is deliberate and documented. |
| Seismic tie-spacing rules | untouched — both are `VERIFY_PENDING` and fail closed. |
| `constructability_verified` | untouched — permanently `False`; no independent evidence was produced that would justify removing it. |
| Report schema | **unchanged** — `SCHEMA_VERSION` stays 1.7. The four arrangement states are already distinguishable through `shear.provided_stirrups`, `shear.shear_compliant_status`, `shear.domain.steps[*].status` + diagnostics, and `finalization.blockers[*].kind`; no new field was needed. |

---

## 6. Open source-interpretation item (NOT resolved here — owner/source decision required)

> **RESOLVED 2026-10-21 — see `docs/ENGINEERING_TRANSVERSE_CLEAR_SPACING_FACTOR_AUDIT_2026-10-21.md`.**
> The item below was raised from the quotation «الف- فاصله‌ی آزاد حداقل **۱/۳۳**
> حداکثر قطر سنگدانه است.», which had **dropped the disambiguating multiplier
> word «برابر»**. Re-reading the retained primary page image
> (`phase2f-source-442-472/p466-full-14x.png`) restores it: the clause prints
> «فاصله‌ی آزاد حداقل **۱/۳۳** **برابر** حداکثر قطر اسمی سنگ دانه», so «۱/۳۳»
> is the **Persian decimal 1.33** — the identical token, with the identical
> multiplier word and the identical aggregate quantity, that Clause
> 9-21-2-1-1(پ) prints and that this repository already implements as
> `(4/3)·d_agg`. The "one third" reading was a transcription error, not a
> source ambiguity. `BG-TRANS-TIE-SPACING-001` and `BG-TRANS-SPIRAL-SPACING-001`
> now implement `(4/3)·d_agg`; the residual owner confirmation is recorded in
> §9 of the new audit. The text of §6 is left unchanged as the original record.

While reading the committed evidence for the contract table above, the
**tie** clear-spacing factor was checked against the committed scan of
Mabhas 9 PDF p. 466 / printed folio 446
(`phase2f-source-442-472/p466-clause-2-3-14x-cropped.png`, read at 14× with
a further magnification of the token).

Clause 9-21-6-2-1(الف) prints:

> «الف- فاصله‌ی آزاد حداقل **۱/۳۳** حداکثر قطر سنگدانه است.»

and Clause 9-21-6-3-1(الف) on PDF p. 468 / printed folio 448
(`phase2f-source-442-472/h12-p468-full-6x.png`) prints:

> «الف- حداقل **۱/۳۳** برابر اندازه‌ی بزرگ‌ترین سنگ‌دانه و ۲۵ میلی‌متر.»

**The token `۱/۳۳` is read two different ways inside this repository:**

| Where | Printed token | Read as | Implemented as |
| :-- | :-- | :-- | :-- |
| Clause 9-21-2-1-1(پ), longitudinal bar clear spacing | «۱/۳۳ **برابر** قطر اسمی بزرگ‌ترین سنگ‌دانه» | **1.33** (Persian decimal notation) — `docs/VERIFIED_RULES.md` (the `(4/3) × d_agg = 1.33 × …` note) | `(4/3) × d_agg` |
| Clause 9-21-6-2-1(الف), **tie** clear spacing | «حداقل ۱/۳۳ حداکثر قطر سنگدانه» | **d_agg / 3** — `docs/VERIFIED_RULES.md` BG-TRANS-TIE-SPACING-001, `docs/PHASE2_SOURCE_VERIFICATION_MATRIX.md` §4G | `d_agg / 3` (`BG_TRANS_TIE_CLEAR_AGG_DIVISOR = 3.0`) |
| Clause 9-21-6-3-1(الف), **spiral** clear spacing | «حداقل ۱/۳۳ **برابر** اندازه‌ی بزرگ‌ترین سنگ‌دانه و ۲۵ میلی‌متر» | **d_agg / 3** — `docs/VERIFIED_RULES.md` BG-TRANS-SPIRAL-SPACING-001 | `max(d_agg / 3, 25 mm)` (`BG_TRANS_SPIRAL_CLEAR_AGG_DIVISOR = 3.0`) |
| Clause 9-21-6-2-4-1(الف) (quoted in `docs/PHASE2F_STAGE_H19_WIRE_TIE_AUDIT.md`) | «حداقل ۱/۳۳ **برابر** اندازهی بزرگترین سنگدانه و ۲۵ میلیمتر» | quoted verbatim, with the multiplier word «برابر» | (not implemented) |

The same three-glyph token, with the explicit multiplier word «برابر»
("times"), is read as **1.33** in the longitudinal clause and as **one third**
in the two §9-21-6 clauses that the engine implements.

**Why nothing was changed here.** The task forbids changing acceptance
criteria and rule statuses and forbids starting a new Mabhas 9 clause
verification. Re-deciding a VERIFIED rule's constant is a source-owner
decision, not an implementation change, and it must not be made silently.

**Exposure, stated plainly.** If the multiplier reading (1.33 × the largest
aggregate size) is the correct one for Clause 9-21-6-2-1(الف), the implemented
tie clear-spacing limit is **4× less restrictive** than the source would
require (6.67 mm instead of 26.67 mm for d_agg = 20 mm), and a provided
arrangement with, say, 10 mm of tie clear spacing would PASS the engine's
tie-spacing check while failing the source. For the spiral rule the
difference is smaller (the 25 mm floor governs for d_agg ≤ 75 mm), but the
printed factor is the same token. The affected checks are exactly the two
`(الف)` clear-spacing terms of `BG-TRANS-TIE-SPACING-001` and
`BG-TRANS-SPIRAL-SPACING-001`; the tie-diameter rule, the c-c spacing term,
the shear rules and every flexural rule are unaffected.

**The exact missing dependency.** An owner/source decision on the printed
factor of Clause 9-21-6-2-1(الف) and 9-21-6-3-1(الف), taken against the
primary page images (PDF pp. 466 and 468 / printed folios 446 and 448), with
the notation reading of `۱/۳۳` settled once for the whole book. It is a
**source decision**, and it is the highest-priority open item in this audit.

---

## 7. Regression evidence

`tests/test_provided_transverse_arrangement_contract.py` — 17 tests, all
driven through `run_design_orchestration` and `build_design_report` (the real
production entry points), never through helper internals:

| Class | Tests | Establishes |
| :-- | --: | :-- |
| `TestAbsentArrangement` | 2 | no arrangement ⇒ `shear_compliant is None` (never forced Boolean), both transverse rules blocked naming the missing input, blocker kind `BLOCKED`, the provisional recommendation survives, and the report states that no arrangement was supplied |
| `TestCompleteValidArrangement` | 2 | a complete valid arrangement ⇒ both transverse rules `PASS`, `shear_compliant is True`, **no** transverse blocker, the recommendation survives, and finalization is still blocked only by the unresolved development-length / anchorage gates |
| `TestIncompleteArrangement` | 3 | a missing explicit field blocks only the affected rule and names the specific missing input (`MISSING_PROVIDED_CLEAR_SPACING`, `MISSING_PROVIDED_TIE_DIAMETER`, `MISSING_PROVIDED_CC_SPACING`); a blocked check keeps kind `BLOCKED` and does not withdraw the recommendation |
| `TestMalformedArrangement` | 1 | a negative tie diameter ⇒ `INVALID_INPUT` with `INVALID_PROVIDED_TIE_DIAMETER_MM`, never reclassified as `FAIL`; the blocker kind is **`FAILURE`**; the recommendation is withdrawn |
| `TestFailingArrangement` | 3 | a tie diameter below the Clause 9-21-6-2-2 minimum ⇒ `FAIL` + `TIE_DIAMETER_BELOW_MINIMUM` + blocker kind **`FAILURE`**; a c-c spacing beyond the Clause 9-21-6-2-1-ب limit ⇒ `FAIL` + `TIE_SPACING_LIMIT_VIOLATED` + kind **`FAILURE`**; and `shear_compliant` is shown to be independent of the transverse detailing rules |
| `TestUnresolvedRuleStaysUnresolved` | 1 | the `VERIFY_PENDING` seismic rule stays `UNVERIFIED_RULE_BLOCKED` and is never reported as `PASS`; the design is blocked |
| `TestFrameTypeDispatch` | 2 | `None` (migration) and `ORDINARY` route to the general tie rules; `MEDIUM_DUCTILITY` and `HIGH_DUCTILITY` route to their own rules and never fall back to the general one |
| `TestReportProjection` | 2 | the report carries the arrangement presence, the per-rule check status and the blocker kinds, and never advertises a withdrawn recommendation |
| `TestPublicContractDocumentation` | 1 | the public entry point documents `provided_clear_spacing_mm` as the **tie** clear spacing and distinguishes it from the longitudinal-bar quantity |

### Negative controls (defective behaviour restored, then reverted immediately)

| Injected defect | Result |
| :-- | :-- |
| transverse blocker kind hard-coded back to `BLOCKED` | **5 failed, 11 passed** — `test_negative_tie_diameter_is_invalid_input_not_a_failure`, `test_tie_diameter_below_the_minimum_is_reported_as_a_failure`, `test_tie_spacing_beyond_the_limit_is_reported_as_a_failure`, `test_shear_verdict_is_independent_of_the_transverse_detailing_rules`, `test_report_carries_presence_status_and_blockers` |
| public docstring reverted to "adjacent longitudinal bars" | **1 failed, 16 passed** — `test_provided_clear_spacing_is_documented_as_the_tie_clear_spacing` |

Both mutations were reverted before the final validation run.

---

## 8. Validation

| Check | Command | Result |
| :-- | :-- | :-- |
| Focused: arrangement contract | `python -m pytest tests/test_provided_transverse_arrangement_contract.py` | **17 passed** |
| Focused: shear / transverse (existing) | `python -m pytest tests/test_design_orchestration.py -k "shear or transverse or tie"` | see §8 note |
| Orchestration / report / snapshot | `python -m pytest tests/test_design_orchestration.py tests/test_design_report.py tests/test_design_input_snapshot.py tests/test_candidate_selection_policy.py tests/test_candidate_selection_approved_policy.py tests/test_candidate_min_reinforcement_and_search_bounds.py tests/test_search_bound_governance_and_finalization.py` | **passed** |
| Mostofinejad regressions 5-1/5-2/5-5/5-6 | `python -m pytest tests/test_reference_mostofinejad_examples.py tests/test_mostofinejad_production_path.py tests/test_mabhas9_as_required_source_validation.py tests/test_mostofinejad_example_5_1_source_validation.py tests/test_flexure_as_required.py` | **142 passed** |
| Full suite | `python -m pytest` | **1616 passed** in 4.24 s (baseline 1599) |
| Strict typing | `python -m mypy --strict src` | **Success: no issues found in 29 source files** |
| Whitespace | `git diff --check` | **exit 0** |

---

## 9. Safety confirmation

| Item | Status |
| :-- | :-- |
| Engineering formulas | unchanged — no limit, factor or equation was touched |
| Acceptance criteria | unchanged — `BG_TRANS_TIE_CLEAR_AGG_DIVISOR`, the 16·/48· factors, the tie-diameter branches and every shear rule are as committed |
| Rule statuses / registry / gatekeeper | unchanged — nothing promoted or demoted; the two seismic rules stay `VERIFY_PENDING` and fail closed |
| Candidate ranking (`BG-PROJ-SEL-001`) and search bounds | unchanged |
| Per-candidate minimum-reinforcement gate | unchanged |
| `constructability_verified` | still permanently `False` |
| `anchorage_verified` | still `None` on every path; no available-embedment geometry was invented and no `l_d ≤ L_available` comparison was implemented |
| `is_finalizable` | still `False` for every run, in every case below |
| Check-mode and design-mode behaviour | unchanged (the corrected check-mode workflow and the Examples 5-1/5-2/5-5/5-6 regressions all still pass) |
| Pre-existing uncommitted work | intact — no file outside the four listed in §1.1 was modified |

---

## 10. Final values for representative cases

Example 5-5 geometry (b = 400, h = 500, d = 435, f′c = 35 MPa, f_y = 400 MPa,
M_u = 240 kN·m), `is_bundled=False`, `aggregate_size_mm=20`, tie arrangement
2 legs ⌀10 at 200 mm c-c:

| Case | `shear_compliant` | `constructability_verified` | `anchorage_verified` | `is_finalizable` | overall status | recommendation |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| no shear requested | `None` | `False` | `None` | `False` | UNVERIFIED_RULE_BLOCKED | 7Φ18 (provisional) |
| shear requested, **no** arrangement | `None` | `False` | `None` | `False` | UNVERIFIED_RULE_BLOCKED | 7Φ18 (provisional) |
| **complete valid** arrangement | `True` | `False` | `None` | `False` | UNVERIFIED_RULE_BLOCKED | 7Φ18 |
| arrangement with a **failing** tie diameter (8 mm) | `True` | — (no recommendation) | `None` | `False` | **FAIL** | none |
| **malformed** arrangement (tie diameter −5 mm) | `True` | — (no recommendation) | `None` | `False` | **FAIL** | none |
| seismic MEDIUM_DUCTILITY | `False` | — (no recommendation) | `None` | `False` | FAIL | none |

**Not all gates are resolved.** The development-length rule is blocked
without typed material classifications, the anchorage dependency is open, and
the transverse clear-spacing factor of §6 is open. No case above is a
finalizable design.

---

## 11. Remaining limitations

1. **Anchorage** — `anchorage_verified` is `None` on every path, so
   `is_finalizable` is `False` for every run. A computed `l_d` is not
   anchorage verification and no available-embedment geometry was invented.
2. **The transverse clear-spacing factor (§6)** is an open source-owner
   decision that may affect two verified rules.
3. The development-length evaluator is single-diameter only and needs typed
   material classifications (`steel_grade`, `concrete_weight_class`,
   `coating_class`, `top_bar_placement`).
4. `seismic_frame_type is None` is a migration path: the general tie rules are
   used without asserting that the frame is ordinary. A warning is emitted
   when the transverse steps are blocked on that path.
5. `constructability_verified` is permanently `False`; the catalog is area
   mathematics only.
6. The candidate search remains bounded, so "no compliant candidate" is never
   an exhaustive result.
7. Passing tests do not establish engineering readiness.

---

## 12. Verdict

**COMPLETE** for the assigned scope: the production shear / transverse
arrangement contract was traced end to end, the four arrangement states were
measured and documented, two genuine defects were corrected in the smallest
responsible surfaces (the transverse blocker kind and the public contract
documentation of `provided_clear_spacing_mm`), 17 production-shaped
regression tests were added and both corrections were verified by
negative controls. The open source-interpretation item of §6 is documented
precisely with its exact missing dependency and was deliberately **not**
resolved by an implementation change.

---

## 13. Next recommended engineering task

**Obtain the owner/source decision on the printed factor `۱/۳۳` in Clauses
9-21-6-2-1(الف) and 9-21-6-3-1(الف) (PDF pp. 466 / 468, printed folios 446 /
448), settled once for the whole book, and correct the two affected verified
rules (or confirm the current reading) accordingly.**

It is the next task on the evidence of this audit because it is the only open
item in this workflow that could change an engineering outcome: if the
multiplier reading is correct, `BG-TRANS-TIE-SPACING-001` currently accepts a
provided tie arrangement that the source would reject, and the same token
sits in `BG-TRANS-SPIRAL-SPACING-001`. It requires the primary page images
and an owner decision — it is not an implementation task and must not be
resolved by changing a constant silently.

The standing engineering blocker remains the **available-development-length
(anchorage) dependency**: it needs an owner/source decision on the physical
start and end points of the available embedment, recorded in
`docs/VERIFIED_RULES.md`, before any `l_d ≤ L_available` comparison can be
implemented. It cannot be closed by inventing a length, and it was not
weakened here.

---

*All measurements in this document were produced by the commands shown; no
result is stated as expected rather than observed.*
