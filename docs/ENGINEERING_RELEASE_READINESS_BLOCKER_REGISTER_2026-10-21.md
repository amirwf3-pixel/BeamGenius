# BeamGenius — Release-Readiness Blocker Register and Critical Path

**Date:** 2026-10-21
**Branch:** `arena/b9cd291a-beamgenius` · **HEAD:** `ec4d1c42c64b711590d25c31494787e47d3a8d1a` (unchanged — no commit made)
**Repository root:** `D:\BeamGenius\project`
**Baseline:** 1 616 tests · `mypy --strict src` clean (29 source files) · `git diff --check` exit 0
**After this session:** 1 632 tests · `mypy --strict src` clean (29 source files) · `git diff --check` exit 0
**After the independent audit of 2026-10-21 (§1.2):** see the final report of that session; the tree collected **1 687** tests before the audit corrections and the corrections added 97 of them.

> **A note on the recorded test counts.** This register, `docs/OPTIMIZATION_SPEC.md` §8 and the other session records quote the full-suite count **as it stood at the time of that session**. The counts are therefore *historical*, not a running total: 1 616 / 1 632 here, **1 555** in `docs/OPTIMIZATION_SPEC.md` §8, and **1 687** in the tree as it stood immediately before the independent audit of 2026-10-21. An independent report that quotes two different numbers is therefore comparing two different tree states, not two different test configurations. The authoritative count is always the one produced by `python -m pytest --collect-only` in the tree under review.

This register consolidates the completion state of BeamGenius into a single
decision-ready record. It **references** the existing audit documents and test
artifacts rather than repeating them; the only audit repeated in this session
is the `۱/۳۳` transverse factor, whose resolution is recorded in
`docs/ENGINEERING_TRANSVERSE_CLEAR_SPACING_FACTOR_AUDIT_2026-10-21.md`.

---

## 1. Critical path

| # | Defect / limitation | Engineering or release impact | Evidence already available | Fixable now, without an external decision? | Smallest safe action | Acceptance test / evidence required |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| **C1** | The `۱/۳۳` aggregate factor of Clauses 9-21-6-2-1(الف) and 9-21-6-3-1(الف) was implemented as `d_agg/3` ("one third") instead of the Persian decimal **1.33**. The earlier audit's quotation had dropped the disambiguating multiplier word «برابر». | **The tie and spiral clear-spacing limits were 4× more permissive than the source.** A provided tie arrangement with 10 mm of clear spacing PASSed the engine while failing Clause 9-21-6-2-1(الف) (which requires 26.67 mm for `d_agg` = 20 mm). A real under-reinforcement exposure in the transverse detailing check. | Primary page images `phase2f-source-442-472/p466-full-14x.png`, `p466-clause-2-3-12x.png`, `p466-clause-2-3-14x-cropped.png`, `h12-p468-full-6x.png`; the repository's own already-VERIFIED reading of the identical token in Clause 9-21-2-1-1(پ) (`detailing_spacing_mabhas9.py:78`, `4.0/3.0`); the retained official errata (5 pages) does not touch these clauses | **YES — resolved by the retained evidence** | Implemented `(4/3)·d_agg` in both rules; renamed the constants to `…_CLEAR_AGG_FACTOR`; corrected the registry records, `docs/VERIFIED_RULES.md` and the verification matrix; added 15 focused regressions | `tests/test_transverse_clear_spacing_factor.py` (15 tests, verified by a negative control: mutating the factor back to 1/3 fails 9 of them). **DONE** |
| **C2** | The available-embedment datum `L_available` is not a defined quantity in the verified record. | `anchorage_verified` is `None` on every path, therefore `is_finalizable` is `False` for **every** run. No design can ever be certified final. This is the single largest gap between "engineering-ready" and "release-ready". | `engine/anchorage_mabhas9.py` (7 datum records, each with clause, pages, evidence, start/end points, missing definition, required input and required decision); `engine/anchorage_mabhas9.py:14-17`; `docs/ENGINEERING_PRODUCTION_PATH_AUDIT_2026-10-21.md` §4 | **PARTIALLY — RESOLVED 2026-10-23 for the one case the source defines (see §1.4, B1).** Clause 9-11-6-3-3 defines the datum for positive bars at a simple support, and the official errata item 20 fixes its printed direction; `BG-ANCH-SUPPORT-001` is implemented and can set `anchorage_verified = True`. The remaining six cases still need an owner/source decision. | **DONE for the 9-11-6-3-3 branch.** For the remaining cases: a `VERIFIED_RULES.md` entry naming the physical start and end points, then an opt-in rule following the `BG-FLEX-EXT-001` pattern. |
| **C3** | The development-length evaluator needs typed material classifications (`steel_grade`, `concrete_weight_class`, `coating_class`, `top_bar_placement`); without them `ld_check` is `UNVERIFIED_RULE_BLOCKED`. | `l_d` is not computed at all, so the minimum-reinforcement/development-length gate cannot reach a verdict. | `docs/ENGINEERING_PRODUCTION_PATH_AUDIT_2026-10-21.md` §7.2; `engine/design_orchestration.py` (development-length step) | **YES — but only by the caller supplying inputs** (not a code defect) | Document the four required inputs on the public entry point; they are already accepted by the model | A run with the four classifications supplied produces a `COMPUTED` `l_d` step (still **not** anchorage verification) |
| **C4** | The seismic tie-spacing rules (medium and high ductility) are `VERIFY_PENDING`: the source's «ارتفاع موثر مقطع» (effective section height) is undefined in Mabhas 9. | **A seismic frame can never finalize.** The dispatcher correctly routes to these rules and never falls back to the general ones. | `catalog.py:2814` and `:2875`; `docs/VERIFIED_RULES.md` (the two entries, with the verbatim clause text and the 9-2-2 symbols review); `docs/source_evidence/mabhas9/termination/EFFECTIVE_SECTION_HEIGHT_DEFINITION_CHECK_2026-10-18.md` | **NO — needs a source/authority decision** | Keep fail-closed. `execution_allowed=False` is correct while the term is undefined | An authority decision naming the quantity, **or** an owner ruling that the implemented `h/4` (the more permissive reading) is acceptable with the risk recorded |
| **C5** | Clause 9-11-6-3-3(ب) prints **opposite** comparison directions in items (الف) and (ب) for the same requirement, and the official errata (item 20, printed p. 205) corrects only item (ب)'s direction. | The support-face / point-of-inflection development-length adequacy rule cannot be executed at all. | `engine/anchorage_mabhas9.py` (module docstring, verbatim clause read); `docs/source_evidence/mabhas9/termination/` (errata PDF, `MANIFEST.json`, `RECONCILIATION_REPORT.md`) | **NO — needs an errata/authority decision** | Keep the case fail-closed | An authority reading of whether items (الف) and (ب) are alternatives or jointly required |
| **C6** | Doubly-reinforced and T/L flanged flexural capacity are unverified. | Those section types cannot be designed; the engine blocks rather than falling back to a rectangular approximation (correctly). | `catalog.py:1021`, `:1070`, `:1103`; `docs/source_evidence/doubly_reinforced/` (spec rev 1, evidence gate, governance reconciliation) | **NO — a source-verification workstream** (explicitly out of scope for this session) | None | Visual evidence from the source pages, then a rule |
| **C7** | CLOSED 2026-10-21: the layout-level development length computes a mixed-diameter arrangement's development length (the verified per-bar rule once per distinct diameter, combined as the largest per-diameter value), so mixed-diameter arrangements are no longer withheld from the recommendation. The mixed-diameter *search* stays an explicit opt-in (`allow_mixed_two_sizes=False` by default); enabling it by default is an owner decision recorded in `docs/OPTIMIZATION_SPEC.md` section 4.1. **Corrected 2026-10-21 (independent audit):** the evidence column named the **retired** diagnostic code `CANDIDATE_SELECTION_MIXED_DIAMETER_WITHHELD`; the live code is `CANDIDATE_SELECTION_LAYOUT_WITHHELD`, and it is not emitted for a mixed arrangement. The "withholding mechanism" it referred to (a diameter-specific capability gate) no longer exists; the model-capability gate is now implemented for the geometry the engine cannot model (a multi-layer layout). | Economically optimal layouts may use two diameters; the engine declines to recommend them. | `design_orchestration.py` (the live code `CANDIDATE_SELECTION_LAYOUT_WITHHELD`); `docs/ENGINEERING_CANDIDATE_SELECTION_AUDIT_2026-10-21.md`; `docs/ENGINEERING_MIXED_DIAMETER_DEVELOPMENT_LENGTH_2026-10-21.md` §2.3 | Out of V1 scope by deliberate decision | None — the withholding is disclosed in the report | `tests/test_candidate_eligibility_and_provisional_status.py` |

| **C8** | `constructability_verified` is permanently `False` on every candidate. | Constructibility and economy are not established by the product. | `rebar/catalog.py:51`, `:55` (`field(init=False)` on a frozen dataclass — structurally impossible to set `True`) | Out of V1 scope by deliberate decision | None | n/a |
| **C9** | The candidate search is bounded (`max_bars`, `max_excess_ratio`). | "No compliant candidate" is never an exhaustive result. | `docs/OPTIMIZATION_SPEC.md`; the report's bounded-search limitations entry (`report.py:989`, `:1012`, `:1022`) | Already disclosed in every report | None — keep the disclosure | The report limitation text is asserted by `tests/test_search_bound_governance_and_finalization.py` |
| **C10** | Legacy sentinel rules (`BG-MABHAS9-FLEX-CAP-BLOCKED`, `BG-SHEAR-CAP-BLOCKED`, `BG-SHEAR-VC-BLOCKED`, `BG-SHEAR-VS-DEMAND-BLOCKED`, `BG-SHEAR-VS-MAX-BLOCKED`, `BG-DETAIL-SPACING-BLOCKED`, `BG-DETAIL-LAYER-SPACING-BLOCKED`, `BG-DETAIL-COVER-BLOCKED`, `BG-FLEX-STRESS-BLOCK-PENDING`, `BG-FLEX-PHI-FACTOR-PENDING`, `BG-FLEX-STRAIN-LIMIT-PENDING`, `BG-FLEX-DOUBLY-REINF-PENDING`, `BG-FLEX-FLANGE-WIDTH-PENDING`) carry `blocked_reason` text that still says "Pending … verification" although the corresponding capability is now VERIFIED and executable. | **Record-accuracy only — no behaviour impact.** These sentinels are still reachable from the legacy `run_mabhas9_beam_check` path (`beam_checker.py:150`, `:701`, `:906`) and are deliberately blocked, so the block is correct; only the *reason text* is stale. An auditor reading the registry could conclude that the flexural/shear/cover capacity is unverified when it is not. | `catalog.py` (the 13 sentinel entries); `src/beamgenius.egg-info/PKG-INFO:72-74` already states the supersession explicitly | **YES, but low value and non-critical** | Reword the `blocked_reason` of each sentinel to name the superseded VERIFIED rule and to keep it a *legacy* blocked sentinel. Text only; no status, no behaviour | A registry test asserting each sentinel's `blocked_reason` names its superseding rule |
| **C11** | The physical identification of the tie "clear spacing" of Clause 9-21-6-2-1(الف) is not stated in the source beyond «فاصله‌ی آزاد». | The engine treats it as a **caller-supplied** quantity and never derives it, which keeps the contract honest, but the caller must know which gap to measure. | `docs/ENGINEERING_PROVIDED_TRANSVERSE_ARRANGEMENT_AUDIT_2026-10-21.md` §3 ("What is deliberately NOT derived") | Partly — the contract is already explicit | Keep it caller-supplied; state the measurement in the public docstring | The public docstring names the quantity (already asserted by `tests/test_provided_transverse_arrangement_contract.py`) |

### 1.1 Corrections executed 2026-10-21 (later session)

| # | Defect found | Impact | Status |
| :-- | :-- | :-- | :-- |
| **C12** | A run whose **design stage was evaluated and failed** (the section cannot develop the demand) was reported as `overall_status = NOT_EVALUATED` — "nothing was evaluated" — with `is_finalizable = False` and an **empty** finalization blocker list. | The report contradicted itself and gave the user no reason. Measured over an 840-design sweep: **152 designs (18 %)** were affected. A user could not tell "your section is too small" from "nothing happened". | **FIXED** — a DESIGN-scope `FAILURE` blocker (`label = "required tension steel area"`, `rule_id = BG-FLEX-RECT-REQ-AS-001`) now accompanies the early return, and the report's status derivation consults the DESIGN-scope blockers before the "no candidate to check" shortcut. The sweep now reports **0 violations**. |
| **C13** | A factored moment beyond the section's developable capacity was reported as `INVALID_INPUT` with a diagnostic that wrongly attributed the outcome to the *tension-controlled* capacity (a limit 1.87× lower than the real one) and described a valid demand as malformed. | The same engineering condition (section too small) produced `FAIL` just below the limit and `INVALID_INPUT` just above it — a discontinuity in the status vocabulary, and a false statement about the caller's input. | **FIXED** — the outcome is now `FAIL` with the diagnostic `REQUIRED_STEEL_AREA_UNREACHABLE`, naming the real limit `phi*alpha_0*f'c*bw*d^2/2`. `INVALID_INPUT` is reserved for a genuinely malformed `Mu`. |
| **C14** | `jurisdiction_mode` was not forwarded to `BG-DETAIL-LONG-SPACING-001`, `BG-DETAIL-COVER-001`, `BG-FLEX-RECT-SINGLY-001` and `BG-TRANS-RECT-TIE-001` (the last hard-coded `MABHAS_9_COMPLIANCE`), so the gatekeeper's jurisdiction check was bypassed for four of the six per-candidate checks. | Under the reference jurisdiction the Mabhas 9 code rules silently ran and reported `PASS`. | **FIXED** — the active jurisdiction is forwarded at every call site; the reference jurisdiction now returns `JURISDICTION_BLOCKED` for those checks. |

Regression evidence: `tests/test_design_failure_status_semantics.py` (13 tests), verified by a negative control in which all four corrections were reverted and **9 of the 13 tests failed**.

### 1.2 Corrections executed 2026-10-21 (independent audit of the mixed-diameter work)

| # | Defect found | Impact | Status |
| :-- | :-- | :-- | :-- |
| **C15** | The mixed-diameter development-length composition derived a **per-bar** confinement distance (`clear_equivalent(d) = gap + (d_min − d)/2`), which is conservative under a per-bar reading of the code's definition of `c_b` but **not** under the clause's **group** wording ("half the centre-to-centre distance of the bars or wires being developed"). The reported development length was therefore up to **~21 % smaller** than the conservative group bound allows (measured: 2374.7 mm against 2781.8 mm in the `2Φ16 + 1Φ40` small-cover case). | A mixed layout could be reported with a development length below the conservative group bound — a non-conservative anchorage quantity. | **FIXED** — the conservative, order-independent group bound `g/2 + d_min/2` is now used, reproduced through the verified evaluator with the synthetic equivalent spacing `g + d_min − d`. The uniform path is untouched. The bound is a **project composition**, documented as such in `docs/VERIFIED_RULES.md` and `docs/ENGINEERING_MIXED_DIAMETER_DEVELOPMENT_LENGTH_2026-10-21.md` §1.3. |
| **C16** | The layout development length applied its **multi-layer** guard only on the mixed-diameter path, **after** the uniform delegation, and it had **no** guard for a **bundled** layout at all. | A **uniform** two-layer layout was evaluated through the verified single-bar rule and returned a `COMPUTED` development length built on a **fictitious single-layer clear gap**; a **bundled** layout returned a `COMPUTED` single-bar development length that no verified rule supports. | **FIXED** — the multi-layer guard now runs **before** the uniform delegation, and a bundle is blocked with the new stable code `LAYOUT_BUNDLED_UNSUPPORTED`. The arrangement metadata (`is_bundled`) is passed into the evaluator by the orchestration. Bundle development-length design and multilayer development-length design remain **out of scope** and are **not** implemented. |
| **C17** | The model-capability gate returned `None` **unconditionally** while its docstring claimed it still withheld unverifiable arrangements, and the per-candidate label `eligible_for_recommendation` was a function of that gate alone — so a candidate that **failed** a mandatory design check was still labelled eligible. | The report could label a non-compliant arrangement as eligible for the recommendation, and the gate's contract did not match its behaviour. | **FIXED** — the gate is now **implemented** (it withholds the geometry the engine cannot model: a multi-layer layout) and it deliberately does **not** withhold an arrangement for an unverified development length, which would suppress every ordinary flexural recommendation. `eligible_for_recommendation` now requires compliance **and** verifiability, and `recommendation_ineligibility_reason` names whichever fact fails. `withheld_candidate_count` counts only what is actually withheld. |
| **C18** | The recommendation carried **no status**: neither the JSON nor the text report said whether the recommended arrangement was a finalized design or a provisional flexural proposal. | A reader could mistake a provisional recommendation for a buildable design. The report's `limitations` carried the information, but not next to the recommendation. | **FIXED** — the report carries a machine-readable `recommendation_status` record next to `recommended_candidate` (`FINAL` / `PROVISIONAL` / `NONE`, schema **1.8**, additive), derived from the run's own finalization blockers, and the text report states the provisional status in words next to the candidate. The record never implies that a development length was compared with an available embedment: no such comparison exists unless the run made one. `is_finalizable` and the detailed diagnostics are unchanged. |
| **C19** | Traceability defects: the public `run_design_orchestration` docstring stated that `allow_mixed_two_sizes` defaults to `True` (it defaults to `False`); the mixed-layout trace reported the number of **groups** instead of the number of **bars** (`1x25mm + 1x30mm`); the compression lap-splice clause was cited as `9-21-5-2` (the **bundle** clause) instead of `9-21-4-5-2`; the "all multilayer arrangements are blocked" claim was only true for the mixed path; the Example 5-6 "ranked 4th" statement matched neither candidate population; and this register's C7 cited the retired diagnostic code. | A reader could not reconcile the documentation with the code, and one clause reference pointed at an unrelated rule. | **PARTIALLY FIXED — completed 2026-10-23 (C23).** The *source* references were corrected in place and the legitimate `9-21-5-2` bundle references were left untouched, but the "FIXED — all corrected in place" claim made here was **overstated**: four stale `9-21-5-2` references survived in `tests/test_development_length_integration.py` and `tests/test_mixed_diameter_design.py`. They are corrected now; see C23. The Example 5-6 rank is stated precisely: **19th of the 67 compliant candidates**, and **77th of the 470 enumerated candidates** (0-based index 76) — two different denominators, explicitly distinguished. |

Regression evidence: `tests/test_layout_development_length_c_b_bound.py` (55 tests), `tests/test_layout_development_length_unsupported_geometry.py` (19 tests) and `tests/test_candidate_eligibility_and_provisional_status.py` (22 tests), plus the updated assertions in `tests/test_mixed_diameter_design.py`, `tests/test_candidate_selection_approved_policy.py` and `tests/test_anchorage_evidence_and_candidate_extension.py`.

### 1.3 Corrections executed 2026-10-23 (V1 completion pass)

The independent audits of the mixed-diameter and finalization work left eight
confirmed defects. All eight are closed. Every one is covered by
`tests/test_release_readiness_corrections.py` (62 tests), and each guard was
verified by a **mutation negative control**: reverting the guard makes the
corresponding tests fail (measured: 5, 3, 4, 9, 1, 2 failures for C20, C21,
C22, C23-spacing, C24 and C25 respectively).

| # | Defect | Impact | Status |
| :-- | :-- | :-- | :-- |
| **C20** | The layout development length treated an **unknown bundling state** (`is_bundled=None`, the default) as unbundled and returned a numeric `COMPUTED` result, directly and through both orchestration modes. | A layout the engine had not established to be unbundled was reported with a single-bar development length, while the bundle provisions of Clauses 9-21-5-6 / 9-21-5-7 are not implemented. The default call path was affected, so *most* runs produced the number. | **FIXED** — only an explicit `is_bundled=False` unlocks the unbundled evaluation. `is_bundled=True` keeps `LAYOUT_BUNDLED_UNSUPPORTED`; `is_bundled=None` returns `UNVERIFIED_RULE_BLOCKED` with the new stable code `LAYOUT_BUNDLING_STATE_UNKNOWN` and `final_result=None`; a non-boolean flag is `INVALID_INPUT` (`LAYOUT_INVALID_BUNDLING_STATE`). The guard runs before the uniform delegation **and** before the mixed path, in both orchestration modes. A wrongly-typed or non-finite spacing is unaffected. **This is a caller-contract change:** a run that does not declare `is_bundled` no longer receives a computed `l_d` (it stays a provisional recommendation; the recommendation itself is not suppressed). |
| **C21** | A reinforcement group with `bar_count=0` was accepted, introduced a **phantom diameter**, and changed the reported layout, the governing diameter and the development length through the public orchestration path. | A non-physical group could alter a reported engineering quantity. | **FIXED** — groups are validated with the existing domain validator (`domain.validation.validate_rebar_group`) **before** any diameter reaches the layout description or the evaluation. An invalid group returns `INVALID_INPUT` with `LAYOUT_INVALID_REBAR_GROUP` (plus the domain code, e.g. `INVALID_REBAR_COUNT`), and no per-diameter value or governing diameter is produced. Direct and public-orchestration regressions added. |
| **C22** | `apply_k_tr=True` was accepted by the layout interface, which cannot express the per-diameter developed-bar count Eq. (9-21-2) needs, so the request surfaced as unrelated missing-input diagnostics. | A capability limitation was reported as a caller input error, which is misleading and unactionable. | **FIXED** — `apply_k_tr=True` returns `UNVERIFIED_RULE_BLOCKED` with the capability-specific code `LAYOUT_K_TR_NOT_SUPPORTED` and a diagnostic that names the limitation and points at the supported `K_tr = 0` path. No `MISSING_*` code is emitted for this request. No K_tr subsystem was added. |
| **C23** | (a) Non-finite, zero or negative physical clear spacing reached the uniform delegation and the mixed path with different, or no, rejection. (b) Four stale references to clause `9-21-5-2` survived in two test modules after C19 claimed the defect was fully fixed. | (a) Malformed input could be confused with a valid-but-unsupported geometry. (b) A reader following the tests was pointed at the **bundle** clause instead of the different-diameter compression lap clause. | **FIXED** — (a) malformed spacing is rejected as `INVALID_INPUT` with `LAYOUT_INVALID_CLEAR_SPACING` before the uniform/mixed delegation, identically in both paths; a missing spacing (`None`) remains a missing input (`MISSING_CLEAR_SPACING_MM`), and valid spacing arithmetic is unchanged. (b) `tests/test_development_length_integration.py` and `tests/test_mixed_diameter_design.py` now cite `9-21-4-5-2`; the legitimate `9-21-5-2` bundle references (detailing, catalog, `DESIGN_RULES.md`, the Phase 2 matrix) were left untouched. |
| **C24** | `recommendation_status.unresolved_checks` carried only `DESIGN`-scope blockers, so a run could report `is_finalizable=False` with `PROVISIONAL` while the `ENUMERATION`-scope blockers that also kept it non-finalizable were omitted. | A reader could be told that no unresolved condition remained while the design was not finalizable. | **FIXED** — both scopes are reported and never merged: `run_unresolved_checks_by_scope` (always complete), `enumeration_blocker_count`, and `enumeration_blockers` (kind, label, rule id, count, reason). The `reason` text names the enumeration contribution. Schema **1.9** (additive). A regression asserts the reported scopes equal the scopes in the authoritative `finalization.blockers` record. |
| **C25** | When no recommendation existed (`status = NONE`) the field documented as the unresolved conditions **of the recommendation** was populated with run-level conditions of a recommendation that did not exist. | A `NONE` record attributed conditions to a non-existent arrangement. | **FIXED** — `unresolved_checks` is empty for `NONE` by definition; the run-level conditions stay visible in `run_unresolved_checks_by_scope` and `finalization.blockers`, and `reason` is unchanged (`None` in check mode, "this run made no recommendation" in design mode). |
| **C26** | The text report printed `is_finalizable` twice. Two finalization early-returns (missing aggregate size, empty candidate enumeration) produced `is_finalizable=False` with an **empty** blocker list. | A duplicated line; and a run could report "not finalizable" with no stated reason. | **FIXED** — the duplicate line is removed (one `is_finalizable` line remains). Both early returns now carry a `DESIGN`-scope blocker (the missing-aggregate one names `BG-DETAIL-LONG-SPACING-001`; the empty-enumeration one goes through the single `_finalization_blockers` expression). **Consequence, deliberate:** the missing-aggregate run's `overall_status` moves from `NOT_EVALUATED` to `UNVERIFIED_RULE_BLOCKED`, which is what the documented vocabulary already said ("the design cannot be judged because a mandatory check … is not supplied"); `NOT_EVALUATED` had contradicted that docstring *and* reported no reason. |
| **C27** | Disclosure defects: M9 in `OPTIMIZATION_SPEC.md` still claimed every mixed-diameter layout is withheld; the multi-layer gate was described as an active withholding mechanism although the enumerator emits single-layer candidates only; the mixed-layout development-length assumptions were documented only in a module docstring. | A reader could not reconcile the policy, the implementation and the report. | **FIXED** — M9 corrected (mixed layouts are **not** withheld; the gate withholds the geometry the model cannot model; the mixed **search** stays opt-in); new `OPTIMIZATION_SPEC.md` §4.3 states the present multi-layer boundary without asserting an architectural limit; the human-facing report now states the conservative group bound, the possible longer required length, the single-layer equal-gap assumption, and that the value is a required length rather than proof of sufficient embedment. **No change to `BG-PROJ-SEL-001`, the ranking order, the search bounds or `allow_mixed_two_sizes=False`.** |

**Measured state after this pass** (tree under review):
**1 845 tests collected, 1 845 passed** · `mypy --strict src` clean ·
`git diff --check` exit 0. The validated example results are unchanged:
Example 5-5 recommends **7Φ18** (default search) with `l_d = 671.17 mm` when
`is_bundled=False` is declared, and Example 5-6 recommends **4Φ30** — the
source's own selection — with `l_d = 1461.18 mm`. No engineering formula was
changed.

### 1.4 B1 closure — Clause 9-11-6-3-3 support anchorage (2026-10-23)

**The question B1 asked.** What physical datum defines the beginning and the
end of the available embedment, which existing field supplies the distance, and
can `l_d ≤ L_available` be evaluated without assuming unprovided geometry?

**The answer, from two visually verified documents.**

1. Clause 9-11-6-3-3 (PDF p. 225 / printed p. 205) with its notation (PDF p.
   226 / printed p. 206) defines both ends:

   * **start** — the section of maximum bar stress. `M_n/V_u` is the length
     over which the bar force falls from the yield force to zero at the
     ultimate shear; it is the clause's own length term.
   * **end** — the **bar end**, at `l_a` beyond the **support axis** (printed
     p. 206: "at the support, `l_a` is the placement length from the support
     axis to its end").

2. The printed comparison was self-contradictory — item (الف)
   `l_d ≤ 1.3 M_n/V_u + l_a`, item (ب) `l_d ≥ M_n/V_u + l_a`. The **official
   errata of the fifth edition** (غلط نامه, item 20, printed p. 205) prints
   «متن اصلی» = `≥` and «اصلاحیه» = `≤` for item (ب). With both items as upper
   bounds they are alternatives selected by the confinement condition each item
   states; a two-sided reading is impossible.

**What was implemented.** `BG-ANCH-SUPPORT-001` (VERIFIED, executable),
`src/beamgenius/engine/anchorage_support_mabhas9.py`:
`L_available = k·M_n/V_u + l_a`, `k = 1.3` (confined, item الف) or `1.0` (not
confined, item ب). Explicit inputs `support_anchorage_placement_length_mm`
(`l_a`) and `support_anchorage_bar_ends_confined`; `M_n` from the arrangement's
own verified flexural evaluation and `l_d` from the verified layout
development length. Nothing is derived from `bw`, `h`, `d` or cover. Report
schema **1.10** adds the top-level `anchorage_verified` field and the
per-candidate `support_anchorage` step.

**`anchorage_verified` is now reachable.** It is `True` only when the
recommended arrangement's own comparison PASSES, `False` when it FAILS (a
`FAILURE`-kind DESIGN blocker), and `None` when the comparison was not formed.
Measured: a design with every mandatory check passing and the two new inputs
declared now reaches `is_finalizable = True` and `recommendation_status =
FINAL` (Example: b = 400, h = 500, M_u = 150 kN·m, V_u = 150 kN, `l_a` = 600 mm,
unconfined → 5Φ16, `l_d` = 351.05 mm, `L_available` = 1739.63 mm).

**What this does NOT close.**

| Still open | Why | Smallest action |
| :-- | :-- | :-- |
| Support-face anchorage for the *primary lateral-load-resisting* branch (Clause 9-11-6-3-2) | The clause requires `f_y` anchorage but defines neither the bar-end position nor a length; the required side still depends on the unverified `BG-DEV-LENGTH-PENDING` / `BG-BENT-ANCHOR-PENDING` | An owner/source decision on the datum, then the same opt-in pattern |
| Point-of-inflection branch of 9-11-6-3-3 | The formula is the same and `l_a = max(d, 12 d_b)` is source-defined, but the model has **no input that locates the point of inflection** | Add an explicit "point-of-inflection location" input, then reuse `BG-ANCH-SUPPORT-001` |
| Hooked anchorage (`l_dh` vs available length) | The hook escape of 9-11-6-3-3 states no embedment length for the hooked bar | Decide exemption vs length check, record it, then implement |
| Mechanical anchorage | Device qualification, not a length; no geometric comparison exists | Out of scope or an approved-device registry |
| Cutoff in a tension zone (9-11-6-2-5) | Cutoff *conditions*, no embedment datum; inputs (`V_u`, `phi V_n`, areas, `beta_b`) not all modelled | Its own rule; independent of B1 |
| Seismic tie spacing (B3) | «ارتفاع موثر مقطع» undefined by Mabhas 9 | Authority decision |

**`is_finalizable = True` is therefore reachable but narrow and explicitly
declared.** It requires: every enumerated arrangement passing every mandatory
check (the conservative ENUMERATION gate), shear verified, transverse
reinforcement verified, the arrangement's `l_d` computed, and the
Clause 9-11-6-3-3 comparison formed and passing. The report states the exact
scope next to the recommendation, and `limitations` states what the flag does
**not** certify.

---

## 2. Blocker register — classified

### 2.1 Real missing engineering criteria or authority decisions

| ID | Blocker | Owner action required | Blocks |
| :-- | :-- | :-- | :-- |
| **B1** | The available-embedment datum `L_available` has no defined start/end points. | Record the physical start and end points that define the available embedment at a support face, in `docs/VERIFIED_RULES.md`. **PARTIALLY CLOSED 2026-10-23:** done for Clause 9-11-6-3-3 (see §1.4); the remaining cases still need it. | `anchorage_verified` (now reachable for one case), `is_finalizable`, the whole finalization chain |
| **B2** | Clause 9-11-6-3-3 items (الف)/(ب) print opposite comparisons. | **CLOSED 2026-10-23.** The official errata of the fifth edition (item 20, printed p. 205) corrects item (ب) to `l_d ≤ (M_n/V_u + l_a)`. Both items are then upper bounds and are alternatives selected by the confinement condition each states, so no authority reading of "alternatives vs jointly required" is outstanding. | Nothing — the support branch is implemented as `BG-ANCH-SUPPORT-001` |
| **B3** | Mabhas 9 defines no «ارتفاع موثر مقطع». | Either an authority statement of the quantity, or an owner ruling that `h/4` is acceptable with the conservatism risk recorded. | The seismic (medium and high ductility) tie-spacing rules; every seismic frame |
| **B4** | The physical meaning of the tie «فاصله‌ی آزاد» in 9-21-6-2-1(الف). | State which gap the caller must measure (or confirm the caller-supplied contract). | Nothing today (the contract is already caller-supplied and disclosed); relevant to usability |

### 2.2 Missing or insufficient user inputs (not code defects)

| ID | Missing input | Who supplies it | Effect if absent |
| :-- | :-- | :-- | :-- |
| **U1** | `steel_grade`, `concrete_weight_class`, `coating_class`, `top_bar_placement` | the caller (directly or on the material models) | `ld_check` → `UNVERIFIED_RULE_BLOCKED`; `l_d` never computed |
| **U2** | `provided_tie_diameter_mm`, `provided_spacing_s_mm`, `provided_clear_spacing_mm`, `aggregate_size_mm`, `is_bundled` | the caller (the transverse arrangement contract) | the transverse rules block, naming the specific missing field |
| **U3** | `vu_n` and a stirrup arrangement | the caller | `shear_compliant` stays `None` (REVIEW_REQUIRED) — never forced to a Boolean |

### 2.3 Implementation defects fixable from existing verified rules

| ID | Defect | Status |
| :-- | :-- | :-- |
| **C1** | The `۱/۳۳` transverse aggregate factor | **FIXED in this session** (see §1 C1) |
| — | *(none other identified)* | The check-mode production-path correction, the `checks_summary` counting unit, the arrangement contract, the candidate-specific checks, the selection policy and the report projection are each covered by an existing audit and a passing regression set; none was re-audited here |

### 2.4 Deliberately unsupported features outside V1

Doubly-reinforced and flanged flexural capacity (C6) · torsion · development-length
bundled/equivalent-diameter integration (the layout development length blocks a
bundled layout outright — C16) · multi-layer development length (the layout
development length blocks a multi-layer layout outright, for any diameter mix
— C16) · corrosive-environment cover (Appendix 9-پ1) · constructibility
verification (C8) · shear–torsion interaction · seismic shear φ · Vc/Vs
special-condition branches · the Mostofinejad `BG-MOST-*` reference equations
in production jurisdiction.

The **mixed-diameter** development length is **no longer** in this list: it
is supported for a single horizontal layer of unbundled bars (C7, closed),
with the conservative group confinement bound of C15.

**Support anchorage is no longer wholly in this list either (2026-10-23):**
Clause 9-11-6-3-3 support anchorage is implemented (`BG-ANCH-SUPPORT-001`).
Still unsupported: the point-of-inflection branch of the same clause, hooked
and mechanical anchorage, the primary lateral-load-resisting branch of
Clause 9-11-6-3-2, and cutoff in a tension zone (Clause 9-11-6-2-5). See §1.4.

---

## 3. Measured state of the four headline values

Measured through the production entry point `run_design_orchestration`
(Example 5-5 geometry: b = 400, h = 500, d = 435, f′c = 35 MPa, f_y = 400 MPa,
M_u = 240 kN·m, `d_agg` = 20 mm, 2-leg ⌀10 tie at 200 mm c-c):

| Case | `shear_compliant` | `constructability_verified` | `anchorage_verified` | `is_finalizable` | overall status | recommendation |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| Design mode, no shear requested | `None` (NOT_EVALUATED) | `False` | `None` | `False` | `UNVERIFIED_RULE_BLOCKED` | 7Φ18 (provisional) |
| Design mode, shear requested, no arrangement | `None` (NOT_EVALUATED) | `False` | `None` | `False` | `UNVERIFIED_RULE_BLOCKED` | 7Φ18 (provisional) |
| Complete valid arrangement (clear spacing 29 mm) | `True` (PASS) | `False` | `None` | `False` | `UNVERIFIED_RULE_BLOCKED` | 7Φ18 |
| Arrangement with 10 mm clear spacing (satisfied only the superseded `d_agg/3`) | `True` (PASS) | — (no recommendation) | `None` | `False` | **`FAIL`** | none |

The tie clear-spacing minimum reported by the domain in the last two cases is
**26.667 mm** = `(4/3) × 20 mm`.

`anchorage_verified` is `None` and `is_finalizable` is `False` on **every**
path, by construction, not by accident.

> **Superseded in part on 2026-10-23 (§1.4).** The table above was measured
> before `BG-ANCH-SUPPORT-001` existed and remains the historical measurement.
> `anchorage_verified` is no longer `None` on every path: it is `True` for a
> recommended arrangement whose Clause 9-11-6-3-3 support-anchorage comparison
> passes under declared `l_a` and confinement inputs, `False` when that
> comparison fails, and `None` when it was not formed. With the comparison
> formed and passing, and every other gate satisfied, `is_finalizable` can now
> be `True`.

### 3.1 The anchorage question, answered (2026-10-21)

The standing question is whether `anchorage_verified ≡ None` is a real
release blocker for the V1 scope or the correct behaviour. The evidence
answers it as follows, and **no engineering dependency was invented**.

| Question | Answer | Evidence |
| :-- | :-- | :-- |
| What do the book's Chapter 5 flexural worked examples actually calculate? | Required steel, the bar selection, and the longitudinal clear spacing — and nothing else. Examples 5-1 and 5-2 are capacity checks; 5-5 and 5-6 compute As,req, select the bars and check the clear spacing. | `docs/source_evidence/mostofinejad/example_5_6/5-6.txt` (the full transcription: stages 1–10 and the option table — no development length, no anchorage, no bar cutoff, no support embedment); `docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md`; `docs/MOSTOFINEJAD_EXAMPLE_5_6_SOURCE_VERIFICATION.md` |
| Is anchorage / bar-extension checking required for the V1 output being claimed? | **No.** The V1 deliverable is a *flexural design* of the kind the book demonstrates. Support-face anchorage and bar termination are separate functionality that the source does not define and that the model cannot infer. | `engine/anchorage_mabhas9.py` module docstring, which already records the primary-methodology check: *"The Mostofinejad material already in the project's record contains no development-length, anchorage or cutoff treatment, so the primary methodology cannot supply the missing available-embedment datum from it."* |
| Does the code already contain a source-supported input or calculation for it? | **Partly, and it is already implemented.** The one case whose datum the source *does* define — Clause 9-11-6-2-4, the continued bars beyond a flexural cutoff — is `BG-FLEX-EXT-001` (VERIFIED, implemented, `flexural_extension_provided_mm` compared with the arrangement's own verified `l_d`). It is reported per candidate and is deliberately **not** a compliance gate, because whether the continued bars *are* this arrangement's bars is an applicability condition the model has no input for. | `engine/flexural_extension_mabhas9.py`; `design_orchestration.py` (the candidate-specific step and its documented rationale) |
| Can the blocker be resolved without inventing geometry? | **No.** Of the seven anchorage cases, four are blocked because the source defines no start/end point for the available embedment (`CONTINUED_AT_SUPPORT_FACE`, `PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE`, `STANDARD_HOOK`, `MECHANICAL_ANCHORAGE`), one because its governing rule is unverified (`CUTOFF_IN_TENSION_ZONE`), and one because the printed clause is self-contradictory (`AT_POINT_OF_INFLECTION`, items (الف)/(ب) print opposite comparisons). Only the flexural-cutoff case is source-defined, and it needs a placement input, not a datum. | `engine/anchorage_mabhas9.py` (`ANCHORAGE_DATUM_RECORDS`, one record per case, each with `datum_status`, `blocker_kind`, `required_input` and `required_decision`) |
| Does the gate prevent unsupported claims? | **Yes.** `is_finalizable` requires `anchorage_verified is True`, which cannot happen, so no report can ever claim to be a complete design certificate. The report states, for every run, that the computed `l_d` is *not* proof of anchorage and names the per-case evidence gap. | `design_orchestration.py:706-715` (the gate) and `report.py` (the anchorage limitations) |

**Conclusion.** The anchorage gate is correct and must stay closed. It is
*not* a blocker on the V1 flexural-design workflow; it blocks the stronger
claim — "this report is a complete structural design certificate" — which the
product does not make. The product therefore stays honest and usable: it
delivers a flexural design (required steel, a selected arrangement, every
evaluated check and its result, and the full list of what remains open) and
it does not claim more.

The remaining decision (B1 in §2.1) is an **owner/source** decision, not a
code change: it needs the physical start and end points of the available
embedment at a support face recorded in `docs/VERIFIED_RULES.md`, after which
an opt-in `l_d ≤ L_available` comparison can be implemented exactly as
`BG-FLEX-EXT-001` already implements the Clause 9-11-6-2-4 case.

---

## 4. Existing audit artifacts (referenced, not repeated)

| Area | Record |
| :-- | :-- |
| Check-mode production path (the generalisation of the carrier rule) | `docs/ENGINEERING_CHECK_MODE_INTEGRATION_AUDIT_2026-10-21.md`; `tests/test_mostofinejad_check_mode_production_path.py` |
| `checks_summary` counting unit (distinct evaluated steps) | `docs/ENGINEERING_CHECKS_SUMMARY_COUNTING_AUDIT_2026-10-21.md`; `tests/test_design_input_snapshot.py::_GOLDEN_CHECKS_SUMMARY` |
| Shear / transverse arrangement contract and blocker semantics | `docs/ENGINEERING_PROVIDED_TRANSVERSE_ARRANGEMENT_AUDIT_2026-10-21.md`; `tests/test_provided_transverse_arrangement_contract.py` (17 tests) |
| Production path, Examples 5-1 / 5-2 / 5-5 / 5-6, check-mode defects D1/D2 | `docs/ENGINEERING_PRODUCTION_PATH_AUDIT_2026-10-21.md`; `tests/test_mostofinejad_production_path.py`, `tests/test_mostofinejad_example_5_1_source_validation.py`, `tests/test_reference_mostofinejad_examples.py` |
| Candidate selection and search bounds | `docs/ENGINEERING_CANDIDATE_SELECTION_AUDIT_2026-10-21.md`; `docs/OPTIMIZATION_SPEC.md`; `tests/test_candidate_selection_approved_policy.py` |
| Anchorage / finalization blockers | `docs/ENGINEERING_FINALIZATION_BLOCKER_AUDIT_2026-10-16.md`; `src/beamgenius/engine/anchorage_mabhas9.py` |
| Seismic / non-seismic dispatch | `tests/test_dispatcher_tie_spacing_by_frame_type.py`, `tests/test_mabhas9_seismic_tie_spacing_high.py`, `tests/test_mabhas9_seismic_tie_spacing_medium.py` |
| Report projection and schema | `src/beamgenius/report.py` (`SCHEMA_VERSION = "1.9"` as of 2026-10-23; `"1.8"` when this register was written — see §1.3); `tests/test_design_report.py` (51 tests) |

---

## 5. External engineering-owner decisions required

Short, answerable questions.

1. **Available embedment at a support face.** *Which physical points define the
   length available for development of a bottom bar at a support: the support
   **face**, the support **axis**, or the section of maximum bar stress — and
   to what physical point is the bar's end measured?* **ANSWERED 2026-10-23 for
   Clause 9-11-6-3-3 (see §1.4):** the source answers it itself — the start is
   the section of maximum bar stress (`M_n/V_u` is the length over which the
   bar force falls to zero at the ultimate shear) and the end is the bar end,
   `l_a` beyond the **support axis** (printed p. 206). Still open for the
   primary lateral-load-resisting branch of Clause 9-11-6-3-2.

2. **Clause 9-11-6-3-3 direction.** *Are items (الف) and (ب) of Clause
   9-11-6-3-3 alternatives, or must both be satisfied?* **CLOSED 2026-10-23:**
   the official errata item 20 corrects item (ب) to `l_d ≤ (M_n/V_u + l_a)`;
   both items are then upper bounds and are alternatives selected by the
   confinement condition each states. No owner decision is outstanding.

3. **«ارتفاع موثر مقطع».** *Which quantity does Mabhas 9 intend by "effective
   section height" in Clauses 9-20-5-2-3-2(ب) and 9-20-6-2-3-2(ب) — `h`, `d`,
   or another measure?* Until this is answered, **no seismic frame can
   finalize** and both seismic rules stay `VERIFY_PENDING`.

4. **«۱/۳۳» typography — formal confirmation.** *Does your physical copy of
   Mabhas 9 (1399, 5th ed.) print «۱/۳۳» — not «۱/۳» — in Clause 9-21-6-2-1(الف)
   (printed p. 446) and Clause 9-21-6-3-1(الف) (printed p. 448)?* The retained
   page images show «۱/۳۳ **برابر**», and the correction to `(4/3)·d_agg` is
   already implemented; this is a formality that closes the last doubt about a
   typesetting slip in the printed book.

5. **Tie clear spacing.** *Which gap does «فاصله‌ی آزاد» in Clause 9-21-6-2-1(الف)
   designate — the gap between adjacent ties, or the gap between the tie and
   the enclosed longitudinal bars?* The engine currently requires the caller to
   supply it and never derives it, so the answer changes the user-facing
   contract, not the arithmetic.

6. **Candidate search bounds.** *Are the documented `max_bars` /
   `max_excess_ratio` limits acceptable for production use, or should they be
   widened?* They are search limits, not code constraints, and the report
   discloses them on every run.

---

## 6. Single next highest-value action

**Decide the datum for the support-face anchorage of the *primary
lateral-load-resisting* branch (Clause 9-11-6-3-2), or record that it is out of
V1 scope.**

Decision 1 (the available-embedment datum) has been answered for the one case
the source defines: Clause 9-11-6-3-3 now has a verified datum and an
implemented comparison (`BG-ANCH-SUPPORT-001`, §1.4), and a design can reach
`is_finalizable = True` within that declared scope. The remaining datum gap is
the lateral-system branch, whose required side still depends on the unverified
`BG-DEV-LENGTH-PENDING` / `BG-BENT-ANCHOR-PENDING`. Everything else on the
critical path is either fixed (C1), a caller-input gap (U1–U3), or blocked
behind an authority decision that cannot be substituted by an implementation
change (B3–B4).

---

## 7. Dated addendum — 2026-11-27 owner-authorized finalization policy change

*Appended 2026-11-27 (post-V1-freeze). The historical text above is unchanged;
this addendum records one policy correction to the finalization gate authorized
by the owner. Full record: `docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md`
(schema **1.12** changelog entry in `report.py`).*

The narrowness statement at the end of §1.4 ("every enumerated arrangement
passing every mandatory check — the conservative ENUMERATION gate") described
the gate as it stood when §1.4 was written. Since the 2026-11-27
authorization, that gate is **relaxed in exactly one place**:

* a **known ENUMERATION-scope FAILURE** — a rejected candidate whose own
  mandatory check was evaluated and FAILED (e.g. insufficient flexural
  capacity at that candidate's own effective depth) — is **reported in full**
  (blocker kind, scope, rule, count and reason; `per_candidate_checks`;
  `enumeration_blockers`) but **does not, by itself, gate**
  `is_finalizable`. Consequence: such a run now reports
  `is_finalizable = True`, `overall_status = PASS` and
  `recommendation_status = FINAL` (with `construction_readiness =
  NOT_ESTABLISHED` and `finalization_scope = SOFTWARE_RULE_FINALIZABILITY`,
  as always).
* **Everything else still gates, unchanged:** every DESIGN-scope blocker
  (a failure or blocked condition on the recommended arrangement or the
  beam-level checks), and every BLOCKED / NOT_EVALUATED condition in either
  scope (an unknown outcome fails closed). No rejected candidate can be
  recommended; the complete blocker list is never truncated; no formula,
  compliance check, ranking rule or anchorage calculation was modified.
* No git operation was performed; the V1 freeze record and its complete
  backup (`D:\BeamGenius\Backup_V1_2026-11-27_full\project`) remain
  untouched.

---

## 8. Dated addendum — 2026-12-16: bounded-search reporting-correction provenance resolved

*Appended 2026-12-16. The historical text above, including §7, is unchanged.*

A read-only provenance investigation found that the existing `bounded_labels`
reporting-correctness change in `_bounded_search_sensitivity` and its call site in
`src/beamgenius/engine/design_orchestration.py` post-dated the verified V1 freeze
backup and was not covered by the 2026-11-27 finalization-policy authorization.
The project owner has now authorized retaining this exact correction as a narrowly
scoped post-freeze V1 correction (decision recorded 2026-12-16). The correction
prevents already-enumerated and evaluated candidates from being falsely reported as
hidden bounded-search arrangements; it changes only bounded-search sensitivity
disclosure fields and derived report text. Engineering calculations, enumeration,
ranking, selection, finalization and engineering diagnostics are unchanged.

Focused tests recorded: **43 passed** with:

```text
python -B -m pytest tests/test_search_bound_governance_and_finalization.py tests/test_candidate_min_reinforcement_and_search_bounds.py -q -p no:cacheprovider
```

Full record: `docs/ENGINEERING_BOUNDED_SEARCH_REPORTING_CORRECTION_2026-12-16.md`.
The freeze record `docs/V1_FROZEN.md` now identifies this authorized exception.
No source, test, configuration or application file was changed by this
documentation-only reconciliation; no production-readiness or construction
verification is claimed.

