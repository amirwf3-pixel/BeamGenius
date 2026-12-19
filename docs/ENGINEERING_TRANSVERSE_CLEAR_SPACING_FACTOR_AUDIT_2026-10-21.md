# BeamGenius — Transverse Clear-Spacing Aggregate Factor «۱/۳۳»: Source Re-read and Correction

**Date:** 2026-10-21
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD:** `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (unchanged — no commit made)
**Repository root:** `D:\BeamGenius\project`
**Baseline:** 1 616 tests passing, `mypy --strict src` clean (29 source files)
**After this work:** 1 632 tests passing, `mypy --strict src` clean (29 source files)
**Scope:** the aggregate factor of the two transverse clear-spacing limits
`BG-TRANS-TIE-SPACING-001` (Clause 9-21-6-2-1(الف)) and
`BG-TRANS-SPIRAL-SPACING-001` (Clause 9-21-6-3-1(الف)).
No rule was promoted or demoted. No new source retrieval was started. The
retained official errata and the retained primary page images were the only
sources consulted.

---

## 1. Workspace integrity

| Item | Value |
| :-- | :-- |
| Branch | `arena/b9cd291a-beamgenius` (before and after) |
| HEAD | `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (before and after) |
| `origin/main` | `df8067a` — **untouched** |
| Working tree before | 38 modified tracked + 1 058 untracked paths |
| Working tree after | 39 modified tracked + 1 061 untracked paths (+1 new test file, +1 new audit document, +1 new blocker register) |
| `pytest` (before) | **1616 passed** |
| `pytest` (after) | **1632 passed** (+16 net new tests) |
| `mypy --strict src` (before/after) | **Success: no issues found in 29 source files** |
| `git diff --check` | **exit 0** |

No commit, push, reset, clean, stash, checkout, switch or rebase was performed.
All pre-existing modifications and untracked files were preserved.

### 1.1 Files changed by this task

| File | Change |
| :-- | :-- |
| `src/beamgenius/engine/transverse_reinforcement_mabhas9.py` | the aggregate factor of both transverse clear-spacing limits corrected from `d_agg/3` to `(4/3)*d_agg`; the two constants renamed `…_CLEAR_AGG_DIVISOR` → `…_CLEAR_AGG_FACTOR` (the old name encoded the superseded reading); source-reading comments, docstrings and the PASS/FAIL diagnostic messages updated |
| `src/beamgenius/registry/catalog.py` | `symbolic_formula` and `description` of `BG-TRANS-TIE-SPACING-001` and `BG-TRANS-SPIRAL-SPACING-001` updated to the source reading, with the evidence paths recorded. **Status, `execution_allowed`, clause, pages and jurisdiction unchanged** |
| `tests/test_transverse_clear_spacing_factor.py` | **new** — 15 focused regression tests (notation consistency, tie limit, spiral limit, production path, registry record) |
| `tests/test_mabhas9_transverse_reinforcement.py` | 2 tie fixtures and 2 spiral fixtures that encoded the superseded limit re-based on the corrected limit; 1 spiral test added for the 25 mm floor branch |
| `tests/test_design_orchestration.py` | 5 fixtures/assertions that encoded the superseded limit re-based on the corrected limit |
| `tests/test_provided_transverse_arrangement_contract.py` | stale explanatory comment corrected (the fixture itself still passes: 29 mm ≥ 26.67 mm) |
| `docs/VERIFIED_RULES.md` | the two rule entries corrected, with the source reading and the evidence recorded |
| `docs/PHASE2_SOURCE_VERIFICATION_MATRIX.md` | the two matrix rows corrected |
| `docs/ENGINEERING_TRANSVERSE_CLEAR_SPACING_FACTOR_AUDIT_2026-10-21.md` | **new** — this record |

---

## 2. The question that was open

`docs/ENGINEERING_PROVIDED_TRANSVERSE_ARRANGEMENT_AUDIT_2026-10-21.md` §6
recorded an open source-interpretation item and quoted the two clauses as:

> Clause 9-21-6-2-1(الف): «الف- فاصله‌ی آزاد حداقل **۱/۳۳** حداکثر قطر سنگدانه است.»
> Clause 9-21-6-3-1(الف): «الف- حداقل **۱/۳۳** برابر اندازه‌ی بزرگ‌ترین سنگ‌دانه و ۲۵ میلی‌متر.»

and noted that the three-glyph token «۱/۳۳» was read **1.33** in the longitudinal
clause (already VERIFIED and implemented as `(4/3)·d_agg`) and **one third**
in the two transverse clauses (implemented as `d_agg/3`), and that if the
multiplier reading were correct the implemented tie limit would be **4× less
restrictive** than the source.

The audit listed the missing dependency as "an owner/source decision on the
printed factor … taken against the primary page images (PDF pp. 466 and 468)".

**That dependency was met by re-reading the retained primary page images.**
The result is that the ambiguity was an artefact of the audit's own
transcription, not a genuine source ambiguity.

---

## 3. The source evidence

### 3.1 What the printed page actually says

The retained page image `phase2f-source-442-472/p466-full-14x.png`
(PDF p. 466 / printed folio 446) was read directly. Its section
**9-21-6-2 «تنگ‌ها»** (ties) contains clause **9-21-6-2-1**, whose items read:

> «۹-۲۱-۶-۲-۱ تنگ‌ها باید از حلقه‌های بسته‌ی میلگردهای آجدار تشکیل شده، و فواصل آن‌ها از یک دیگر شرایط زیر را تأمین کنند.
> **الف-** فاصله‌ی آزاد حداقل **۱/۳۳** **برابر** حداکثر قطر اسمی سنگ دانه.
> **ب-** فاصله‌ی مرکز به مرکز تنگ‌ها نباید از هیچ یک از مقادیر زیر بیشتر باشد؛
> ۱۶ **برابر** قطر میلگرد طولی؛
> ۴۸ **برابر** قطر میلگرد عرضی؛
> کوچک‌ترین بعد عضو.»

The retained page image `phase2f-source-442-472/h12-p468-full-6x.png`
(PDF p. 468 / printed folio 448) contains section **9-21-6-3 «دورپیچ‌ها»**
(spirals) and clause **9-21-6-3-1**:

> **الف-** حداقل **۱/۳۳** **برابر** اندازه‌ی بزرگ‌ترین سنگ‌دانه و ۲۵ میلی‌متر.
> **ب-** حداکثر ۷۵ میلی متر.

**The decisive detail: the word «برابر» ("times") is present in both
transverse clauses.** The quotation in the previous audit dropped it from
Clause 9-21-6-2-1(الف) — and «برابر» is exactly the word that makes the
token's reading determinate. The same page renders «۱۶ **برابر**» and
«۴۸ **برابر**» in item (ب), so «برابر» is used as the multiplier word
"times" *within the very same item list*.

The 9-21-6-3 section also cross-references the longitudinal clear-spacing
clauses («الزامات بندهای ۹-۲۱-۱-۳-الف با یا به ۹-۲۱-۶-۲-۱-۴ تأمین گردد»),
which is the family of clauses that print the same token.

Independent renditions of the same text were read to rule out an imaging
artefact:

| Image | Content | Reading |
| :-- | :-- | :-- |
| `p466-full-14x.png` | whole page, PDF p. 466 / folio 446 | 9-21-6-2-1(الف) with «برابر» |
| `p466-clause-2-3-14x-cropped.png` | 14× crop of the same clause | identical |
| `p466-clause-2-3-12x.png` | 12× crop of the same clause | identical |
| `h12-p468-full-6x.png` | whole page, PDF p. 468 / folio 448 | 9-21-6-3-1(الف) with «برابر» |

### 3.2 Why «۱/۳۳» is 1.33 and not "one third"

Four independent lines of evidence, all inside the same book and the same
repository:

1. **The token is a decimal, not a fraction.** Persian writes the decimal
   separator as "/", so «۱/۳۳» is **1.33** and «۱/۵» is **1.5**. Read as a
   fraction the printed token would be **1/33**, not 1/3 — the "one third"
   reading requires *deleting a printed digit* and is not a reading of the
   token at all. One third is written «یک‌سوم» in Persian technical prose.

2. **The multiplier word is present.** «۱/۳۳ **برابر** حداکثر قطر اسمی سنگ
   دانه» = "1/33 times the maximum nominal aggregate diameter". A "one third
   times X" formulation is not well-formed Persian; the word «برابر»
   requires a multiplier.

3. **The repository has already settled this notation for the identical
   token.** Clause 9-21-2-1-1(پ) prints «۱/۳۳ **برابر** قطر اسمی بزرگ‌ترین
   سنگ‌دانه» — the same three-glyph token, the same multiplier word, the
   same aggregate quantity — and it is already **VERIFIED** and implemented
   as `(4/3)·d_agg` in `detailing_spacing_mabhas9.py`
   (`BG_DETAIL_LONG_SPACING_001_AGGREGATE_FACTOR = 4.0/3.0`, with the
   in-code note "`1/33` in the Persian text is Persian decimal notation for
   1.33 = 4/3"). `docs/VERIFIED_RULES.md` records the same convention for
   Clause 9-21-2-1-3(ب) («۱/۵» = 1.5).

4. **The engineering requirement only makes sense as a multiplier.** A
   clear-spacing limit of `d_agg/3` (6.67 mm for d_agg = 20 mm) is not a
   recognised requirement anywhere and would be satisfied by any practical
   arrangement; `(4/3)·d_agg` (26.67 mm) is the standard aggregate-passage
   clear-spacing requirement, and the 25 mm companion term in Clause
   9-21-6-3-1(الف) is the very term that Clause 9-21-2-1-1(الف) pairs with
   the `(4/3)·d_agg` aggregate term.

**Conclusion: the retained evidence supports a unique interpretation. There
is no residual ambiguity in the notation.**

### 3.3 The retained official errata does not touch these clauses

`docs/source_evidence/mabhas9/termination/errata_2026-10-19/` holds the
official errata of the fifth edition (1399) of Mabhas 9 — 5 pages,
`Mabhas9-v5-1399-GHALATNAME-inbr.ir.pdf`, retrieved from the official
inbr.ir URL (archived copy, SHA-256 recorded in `MANIFEST.json`). It
corrects exactly one item: **item 20**, printed p. 205 / PDF p. 225,
Clause 9-11-6-3-3(ب), the comparison direction `l_d >=` → `l_d <=`. It does
not mention Clause 9-21-6-2-1, Clause 9-21-6-3-1, or the aggregate factor.
**No known official correction exists for the printed «۱/۳۳» in these
clauses.**

---

## 4. What was wrong, and the consequence

| Rule | Clause | Was implemented | Source requires | Consequence of the error |
| :-- | :-- | :-- | :-- | :-- |
| `BG-TRANS-TIE-SPACING-001` (الف) | 9-21-6-2-1 | `d_agg / 3` (6.67 mm @ d_agg = 20) | `(4/3)·d_agg` (26.67 mm) | **4× too permissive** — a provided tie arrangement with, say, 10 mm of tie clear spacing PASSed the engine while failing the source |
| `BG-TRANS-SPIRAL-SPACING-001` (الف) | 9-21-6-3-1 | `max(d_agg/3, 25 mm)` (25 mm @ d_agg = 20) | `max((4/3)·d_agg, 25 mm)` (26.67 mm) | **4× too permissive** wherever `d_agg > 18.8 mm`; for `d_agg ≤ 18.8 mm` the 25 mm floor governed and the rule was accidentally correct |

The error was a **transcription** error: the audit's quotation dropped «برابر»
and the reader then read a Persian decimal as a fraction. It was never a
question of the printed page.

Affected and **unaffected** items, explicitly:

* **Unaffected** — the tie-diameter rule (9-21-6-2-2), the c-c spacing terms
  of 9-21-6-2-1(ب) (16·d_b, 48·d_b, smallest member dimension), the spiral
  pitch term (75 mm), every shear rule, every flexural rule, the candidate
  ranking, the search bounds, the development-length and anchorage gates.

---

## 5. The correction

### 5.1 Engine

`src/beamgenius/engine/transverse_reinforcement_mabhas9.py`:

```python
BG_TRANS_TIE_CLEAR_AGG_FACTOR: float = 4.0 / 3.0      # was ..._DIVISOR = 3.0
BG_TRANS_SPIRAL_CLEAR_AGG_FACTOR: float = 4.0 / 3.0    # was ..._DIVISOR = 3.0
```

The constants were **renamed** because the old name (`…_CLEAR_AGG_DIVISOR =
3.0`) encodes the superseded reading and would be actively misleading to a
later auditor. The new name and value match the already-correct sibling rule
`BG_DETAIL_LONG_SPACING_001_AGGREGATE_FACTOR = 4.0/3.0`, so the two
occurrences of the same printed token can no longer drift apart.

### 5.2 Why 4/3 and not literally 1.33

The printed token is 1.33; the implemented factor is 4/3 = 1.33333… .
**4/3 ≥ 1.33**, so the implemented limit is never *less* restrictive than the
printed value, and it is *identical* to the factor this repository already
VERIFIED and implemented for the same printed token in Clause 9-21-2-1-1(پ).
Choosing 1.33 literally would have introduced a third, different number for
the same printed token in the same book. A regression test asserts that the
tie factor, the spiral factor and the longitudinal factor are equal, and that
the factor is ≥ 1.33.

### 5.3 Direction of the change

The correction **tightens** the acceptance criterion of two rules and
**loosens nothing**. The failure mode of the superseded reading was
under-reinforcement (an arrangement accepted that the source rejects); the
failure mode of the corrected reading can only be a conservative rejection.

### 5.4 Rule status — unchanged

Both rules remain `status=VERIFIED`, `execution_allowed=True`,
`jurisdiction=MABHAS_9_COMPLIANCE`, with the same clause identifier, PDF
page and printed page. **Nothing was promoted, demoted or blocked.** The
change corrects the numeric constant of an already-verified rule to match
the source it was verified against; it does not create or promote a rule.

---

## 6. Regression evidence

`tests/test_transverse_clear_spacing_factor.py` — **15 new tests**, all
driven through the production entry points or the verified evaluators:

| Class | Tests | Establishes |
| :-- | --: | :-- |
| `TestNotationConsistency` | 3 | the tie and spiral factors are 4/3 and are **not** 1/3; they are **equal** to the longitudinal clear-spacing rule's factor for the identical printed token; the implemented factor is ≥ the printed 1.33 |
| `TestTieClearSpacingLimit` | 4 | the required tie clear spacing is `(4/3)·d_agg` and explicitly **not** `d_agg/3`; a 10 mm clear spacing — which PASSed under the superseded reading — now FAILs with `TIE_SPACING_LIMIT_VIOLATED`; the boundary is inclusive; the requirement scales with `d_agg` |
| `TestSpiralClearSpacingLimit` | 3 | the required spiral clear spacing is `max((4/3)·d_agg, 25 mm)`; the 25 mm floor still governs for `d_agg = 18 mm`; a 10 mm clear spacing now FAILs |
| `TestProductionPath` | 3 | through `run_design_orchestration`: 29 mm clear spacing PASSes and the domain reports `tie_clear_spacing_min_mm = 26.67`; 10 mm FAILs, the recommendation is withdrawn and the blocker kind is **`FAILURE`**; the shear verdict is independent of the transverse detailing rules |
| `TestRegistryRecord` | 2 | both rule records carry the corrected `symbolic_formula` and the source reading, and remain `VERIFIED` / `execution_allowed=True` |

### Negative control

Both factors were temporarily mutated back to `1.0/3.0` and the new file was
re-run:

| Mutation | Result |
| :-- | :-- |
| `BG_TRANS_TIE_CLEAR_AGG_FACTOR` and `BG_TRANS_SPIRAL_CLEAR_AGG_FACTOR` → `1.0/3.0` | **9 failed, 6 passed** — `test_tie_and_spiral_factors_are_the_persian_decimal_1_33`, `test_factor_matches_the_longitudinal_clear_spacing_rule`, `test_required_clear_spacing_is_four_thirds_of_the_aggregate`, `test_clear_spacing_that_only_satisfied_one_third_now_fails` (tie), `test_boundary_is_inclusive_at_the_required_clear_spacing`, `test_requirement_scales_with_the_aggregate_size`, `test_aggregate_factor_governs_above_the_25mm_floor`, `test_arrangement_satisfying_the_corrected_limit_passes`, `test_arrangement_satisfying_only_one_third_is_withdrawn` |

The mutation was reverted before the final validation run.

### Pre-existing tests re-based on the corrected limit

Nine pre-existing tests encoded the superseded limit in their **fixtures or
expected values** and were re-based. In each case the *intent* of the test
was preserved: the tie-spacing tests still exercise the c-c limit, the
spiral tests still exercise the max() structure, and the orchestration tests
still exercise the trace projection and the FAIL path.

| Test | Change |
| :-- | :-- |
| `test_design_orchestration.py::TestContinuousShearDomain_F_TieSpacing::test_spacing_with_all_inputs_produces_result` | clear spacing 20 → 30 mm; expected `min_clear_required_mm` → `(4/3)·20` |
| `…::TestContinuousShearDomain_I_TieCcSpacingTrace::test_general_evaluator_populates_cc_max` | clear spacing 25 → 30 mm |
| `…::TestContinuousShearDomain_K_ClearSpacing::test_provided_clear_spacing_reaches_general_evaluator` | clear spacing 25 → 30 mm; expected limit → `(4/3)·20` |
| `…::TestContinuousShearDomain_K_ClearSpacing::test_clear_spacing_fail_when_too_small` | comment corrected; expected limit → `(4/3)·20` (the 3 mm input still FAILs, as intended) |
| `…::TestContinuousShearDomain_L_CandidateGeometryInDesignMode::test_design_mode_all_three_tie_inputs_provide_candidate_diameter` | clear spacing 25 → 30 mm; expected limit → `(4/3)·20` |
| `test_mabhas9_transverse_reinforcement.py::test_tie_spacing_limits_are_min_of_16db_48db_and_member_dim` | clear spacing 10 → 30 mm (the c-c limit is the subject of the test) |
| `…::test_tie_spacing_clear_below_aggregate_third_fails` | renamed `…_below_aggregate_factor_fails`; comment corrected; the 5 mm input still FAILs, as intended |
| `…::test_tie_spacing_governed_by_16db` | clear spacing 10 → 30 mm |
| `…::test_spiral_spacing_clear_is_max_of_third_agg_and_25` | renamed `…_is_max_of_aggregate_factor_and_25`; d_agg = 75 → required 100 mm |
| `…::test_spiral_spacing_clear_governed_by_third_aggregate_above_25` | renamed `…_governed_by_aggregate_factor_above_25`; d_agg = 90 → required 120 mm |

One test was **added**:
`test_spiral_spacing_clear_governed_by_25mm_floor_for_small_aggregate`
(d_agg = 18 mm → the 25 mm floor governs), which covers the branch that the
superseded reading had accidentally made unreachable.

No test was deleted, weakened or skipped.

---

## 7. Validation

| Check | Command | Result |
| :-- | :-- | :-- |
| Focused: new factor regressions | `python -m pytest tests/test_transverse_clear_spacing_factor.py` | **15 passed** |
| Focused: transverse unit tests | `python -m pytest tests/test_mabhas9_transverse_reinforcement.py` | **passed** |
| Focused: arrangement contract | `python -m pytest tests/test_provided_transverse_arrangement_contract.py` | **17 passed** |
| Focused: orchestration | `python -m pytest tests/test_design_orchestration.py` | **passed** |
| Full suite | `python -m pytest` | **1632 passed** (baseline 1616) |
| Strict typing | `python -m mypy --strict src` | **Success: no issues found in 29 source files** |
| Whitespace | `git diff --check` | **exit 0** |

---

## 8. Safety confirmation

| Item | Status |
| :-- | :-- |
| Rule statuses | unchanged — both rules remain `VERIFIED` / `execution_allowed=True` |
| Rule registry / gatekeeper | unchanged in status, jurisdiction, dependencies and pages; only the numeric constant and the descriptive text were corrected |
| Other clauses of 9-21-6-2-1 and 9-21-6-3-1 | untouched (tie diameter, c-c spacing terms, smallest member dimension, spiral pitch) |
| Every other rule | untouched |
| Candidate ranking (`BG-PROJ-SEL-001`) and search bounds | unchanged |
| Per-candidate minimum-reinforcement gate | unchanged |
| `constructability_verified` | still permanently `False` |
| `anchorage_verified` | still `None` on every path; no available-embedment geometry was invented and no `l_d ≤ L_available` comparison was implemented |
| `is_finalizable` | still `False` for every run |
| Seismic tie-spacing rules | untouched — both remain `VERIFY_PENDING` and fail closed |
| Direction of the change | tightens two acceptance criteria; loosens nothing |
| Pre-existing uncommitted work | intact — no file outside the table of §1.1 was modified |

---

## 9. What remains for the engineering owner

The notation question is resolved by the printed text and by the repository's
own verified convention. One formal confirmation remains available and is
**not** a prerequisite for the correction:

> **Question (for the engineering owner).** Does your physical copy of Mabhas 9
> (1399, 5th ed.) print «۱/۳۳» — not «۱/۳» — in Clause 9-21-6-2-1(الف) on
> printed p. 446 and in Clause 9-21-6-3-1(الف) on printed p. 448?

* If **yes** (the expected answer, and what the retained page images show),
  the implemented `(4/3)·d_agg` is confirmed and nothing changes.
* If the owner's copy prints «۱/۳» — i.e. the book itself contains a
  typesetting slip — the two constants
  `BG_TRANS_TIE_CLEAR_AGG_FACTOR` and `BG_TRANS_SPIRAL_CLEAR_AGG_FACTOR` in
  `src/beamgenius/engine/transverse_reinforcement_mabhas9.py` are the single
  point of change (and `docs/VERIFIED_RULES.md` lines for the two rules must
  be amended with the owner's authority). Note that a printed «۱/۳ برابر» would
  still be a malformed Persian formulation for "one third", which is written
  «یک‌سوم».

---

## 10. Verdict

The recorded `۱/۳۳` ambiguity is **resolved by the retained primary evidence**:
the audit's quotation of Clause 9-21-6-2-1(الف) had dropped the disambiguating
multiplier word «برابر», and with the word restored — and with the notation
convention this repository has already VERIFIED for the identical printed token
in Clause 9-21-2-1-1(پ) — the token «۱/۳۳» has exactly one reading: the
Persian decimal 1.33. The implemented `(4/3)·d_agg` factor is ≥ the printed
value, so the correction can only ever reject a design the source would also
reject. Two VERIFIED rules were corrected, 16 net new regression tests were
added and verified by a negative control, and no rule status, ranking policy,
search bound or fail-closed gate was touched.

---

*All measurements in this document were produced by the commands shown; no
result is stated as expected rather than observed.*
