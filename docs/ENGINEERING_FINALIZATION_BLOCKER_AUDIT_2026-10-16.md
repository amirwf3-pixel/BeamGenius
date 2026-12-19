# BeamGenius — Finalization Blocker Audit and End-to-End Design Path

**Date:** 2026-10-16
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD:** `ec4d1c4` (unchanged — no commits made)
**Repository root:** `D:\BeamGenius\project`
**Author:** resumed session (audit + focused fix)

---

## 1. Actual End-to-End Design / Finalization Flow

Traced with a live production call, not inferred from names:

```
run_design_orchestration(geometry, concrete, rebar, mu_nmm, aggregate_size_mm, ...)
│
├─ Step 1  evaluate_mabhas9_as_required()            → As,design_mm2
│            rule:  BG-FLEX-RECT-REQ-AS-001 (VERIFIED)
│            gate:  evaluate_rule_gate() enforced in flexure_mabhas9.py:1912
│
├─ Step 2  validate aggregate_size_mm                 → BLOCKED if absent
│
├─ Step 3  enumerate_rebar_candidates(target=As,design)
│            rebar/catalog.py — purely mathematical; constructability_verified
│            is permanently False
│
├─ Step 4  per candidate, four mandatory checks:
│            BG-DETAIL-LONG-SPACING-001   (Clause 9-21-2-1-1)
│            BG-DETAIL-COVER-001          (Clause 9-20-3)
│            BG-FLEX-RECT-SINGLY-001      (capacity, candidate-specific d)
│            BG-TRANS-RECT-TIE-001        (Clause 9-21-6-2-4-ب)   ← see §3
│            + BG-DEV-LENGTH-TENSION-001  (ld_check, Phase B)
│
├─ Step 5  compliant = all of the above PASS (or NOT_APPLICABLE)
│            recommended = min-excess single-diameter compliant candidate
│
├─ Step 6  shear checks (only when vu_n supplied)
│            BG-SHEAR-{PHI,VC,VS,VS-MAX,MIN,SPACING}-001
│            shear_compliant = True only if every required step passed
│
├─ Step 7  continuous shear domain + tie diameter / tie spacing
│            BG-TRANS-TIE-DIA-001, BG-TRANS-TIE-SPACING-001
│
└─ Step 8  _is_finalizable(results, shear_compliant, shear_domain,
                           is_check_mode, anchorage_verified)
             requires: every candidate's spacing/cover/capacity/rect_tie/ld
             successful; shear_compliant is True; shear_domain present with
             no blocked tie rule; anchorage_verified is True; not check mode
```

### Observed production trace (Example 5-5 inputs: bw=400, h=500, d=435, Mu=240 kN·m, f'c=35, fy=400)

| Quantity | Value |
| :-- | :-- |
| `as_design_mm2` | 1635.973139355086 |
| candidates enumerated | 11 |
| compliant candidates | 10 |
| `recommended_candidate` | **7Φ18** (1781.28 mm², excess 145.31 mm²) |
| recommended spacing / cover / capacity / rect_tie | PASS / PASS / PASS / PASS |
| recommended `ld_check` | **UNVERIFIED_RULE_BLOCKED** (missing typed input `steel_grade`) |
| `shear_compliant` | None (no `vu_n` supplied) |
| `anchorage_verified` | None |
| `is_finalizable` | **False** |

`is_finalizable` is correctly False. The design is **not** presented as complete.

---

## 2. Ranked Blockers

Ranked by whether they can cause an *incorrect* result, not merely an incomplete one.

### B1 — CONFIRMED DEFECT (FIXED): recommended candidate could fail a mandatory code check

| Field | Detail |
| :-- | :-- |
| **Required input** | Rectangular-tie unrestrained-bar clear spacing ≤ 150 mm |
| **Governing rule** | `BG-TRANS-RECT-TIE-001`, Clause 9-21-6-2-4-ب, printed p. 447 / PDF p. 467, `Status=VERIFIED`, `execution_allowed=True` |
| **Current implementation** | `design_orchestration.py` `_evaluate_rect_tie_unrestrained_bar_spacing()` computes the gap and delegates to the verified evaluator |
| **Observed behaviour** | The evaluator correctly returned `FAIL`. But `is_compliant` was computed from **spacing + cover + capacity only**, ignoring the rect_tie verdict — so the failing candidate stayed in `compliant_candidates` and could be selected as `recommended_candidate`. |
| **Prevents finalization?** | Not directly (`is_finalizable` already checked rect_tie). It **did** mis-present a non-constructible arrangement as "recommended". |
| **Evidence (pre-fix)** | bw=600, h=800, d=740, Mu=240 kN·m → recommended **5Φ20**, rect_tie `FAIL` ("provided 200.0 mm" > 150 mm), `is_compliant=True`, present in `compliant_candidates`. A compliant alternative 4Φ25 (excess 54.5 vs 16.8) existed. |
| **File / function** | `src/beamgenius/engine/design_orchestration.py`, `run_design_orchestration`, the `is_compliant = (...)` expression (was ~line 1696) |
| **Test evidence** | New: `TestRecommendedCandidate::test_rect_tie_gate_lowest_excess_candidate_not_recommended_when_rect_tie_fails`; `::test_rect_tie_blocked_prevents_compliant` |

**Fix applied:** the rect_tie verdict is now a **gating** term in `is_compliant`. A candidate whose rect_tie outcome is `FAIL`, `INVALID_INPUT`, `UNVERIFIED_RULE_BLOCKED`, or `JURISDICTION_BLOCKED` is not compliant. `NOT_APPLICABLE` (n ≤ 2 bars — every bar is corner-restrained, sub-clause (ب) has no subject) and `EXEMPT`/`COMPUTED` count as satisfied, consistent with `check_verdict` and `_is_finalizable`.

No rule status was changed. No check was weakened — the change makes the verdict **stricter**.

### B2 — Development length / anchorage blocked (Phase B input gap)

| Field | Detail |
| :-- | :-- |
| **Required input** | `steel_grade` (typed `SteelGradeClass`), plus available embedment length for the anchorage comparison |
| **Governing rule** | `BG-DEV-LENGTH-TENSION-001` (Eq. 9-21-1), `Status=VERIFIED` |
| **Current implementation** | `evaluate_dev_length_tension()` returns `UNVERIFIED_RULE_BLOCKED` with diagnostic "The typed engineering input 'steel_grade' is required" |
| **Behaviour** | BLOCKED for every candidate until a caller supplies `RebarMaterial.steel_grade` |
| **Prevents finalization?** | **Yes** — `_is_finalizable` requires `ld_check` successful and `anchorage_verified is True`. `anchorage_verified` is hard-coded `None` in both return paths (`design_orchestration.py`), so **the design path can never finalize today, by construction**. |
| **Evidence** | `res.ld_steps` length 11, all `UNVERIFIED_RULE_BLOCKED`; `res.anchorage_verified is None`; `res.is_finalizable is False` |
| **Required to unblock** | (a) caller supplies `steel_grade`; (b) an available-embedment model is defined and its source verified before `anchorage_verified` can become True. This is an **owner/source-verification decision**, not a coding gap. |

This is the correct conservative behaviour, not a defect. It must not be "fixed" by skipping the check.

### B3 — Mixed-diameter candidates generated but development length unsupported

| Field | Detail |
| :-- | :-- |
| **Governing rule** | `BG-DEV-LENGTH-TENSION-001` (Phase B: single-diameter scope) |
| **Current implementation** | `ld_is_mixed = len(ld_groups) > 1` → explicit blocked step, diagnostic `SINGLE_DIAMETER_REQUIRED_PHASE_B` |
| **Behaviour** | Mixed-diameter candidates are enumerated only when `allow_mixed_two_sizes=True`; the **default is False**, so the production path never generates them. When a caller opts in, their `ld_check` is explicitly BLOCKED — never silently skipped or assumed. |
| **Prevents finalization?** | Yes, for mixed layouts (`is_finalizable` requires a successful ld step). Correct. |
| **Evidence** | `enumerate_rebar_candidates(..., allow_mixed_two_sizes=False)` default in `run_design_orchestration` signature; blocked branch at `design_orchestration.py` ~line 1744 |

### B4 — Tie diameter / spacing and seismic-frame data can be absent

| Field | Detail |
| :-- | :-- |
| **Governing rules** | `BG-TRANS-TIE-DIA-001` (Clause 9-21-6-2-2), `BG-TRANS-TIE-SPACING-001` (Clause 9-21-6-2-1) |
| **Current implementation** | These require explicit `provided_tie_diameter_mm` / `provided_spacing_s_mm`; they are deliberately **not** derived from `stirrups`. Absent → `UNVERIFIED_RULE_BLOCKED` with `MISSING_PROVIDED_TIE_DIAMETER` / `MISSING_PROVIDED_CC_SPACING`. |
| **Can it be bypassed?** | **No.** `_is_finalizable` step 3 iterates `shear_domain.steps` and returns False if either tie rule has a blocking outcome. A non-seismic design may reach `shear_compliant is True` with both tie rules blocked, but such a design is explicitly non-finalizable (§ ambiguity note in `_is_finalizable`). |
| **Evidence** | `TestFinalizationSignal` / transverse-governance tests; diagnostic `TRANVERSE_RULES_NOT_EVALUATED_NONE_FRAME` emitted as WARNING only, never as approval |

### B5 — No TEMP/UNVERIFIED outcome can be read as compliant

| Field | Detail |
| :-- | :-- |
| **Check** | `_SUCCESSFUL_OUTCOMES = (PASS, EXEMPT, COMPUTED)`; `NOT_APPLICABLE` handled explicitly as satisfied; everything else blocks. |
| **Verified** | `check_verdict` (check mode) and `_is_finalizable` (design mode) both use this same hierarchy. No path treats `UNVERIFIED_RULE_BLOCKED` as approval. |
| **Evidence** | `design_orchestration.py` `_SUCCESSFUL_OUTCOMES`, `_BLOCKING_OUTCOMES`, `_is_finalizable` step 1, `check_verdict` loop |

### B6 — Effective depth consistency for the selected arrangement

| Field | Detail |
| :-- | :-- |
| **Finding** | `_make_candidate_geometry()` forces `d_effective_mm=None` in design mode so the capacity evaluator derives d from the **candidate's own** bar geometry. The shear path reuses the same candidate geometry (`shear_geometry`), so capacity and shear share one depth. |
| **Residual risk** | A `WARNING` diagnostic `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` is emitted when the caller's explicit d differs from the candidate's resolved d (observed: explicit 435 mm vs resolved 441 mm for 7Φ18). The warning does not alter the verdict. |
| **Is this a defect?** | No — the capacity path uses the candidate's physical depth, which is the conservative/correct choice. The caller's `d` is only an input to `As,req` (Step 1), which is the documented behaviour of `BG-FLEX-RECT-REQ-AS-001`. |
| **Evidence** | Live trace: capacity `d_effective_mm = 441.0`; `TestEffectiveDepthConsistency`, `TestDepthConflictDiagnostic` |

### B7 — Public result model cannot imply a finalized design when `is_finalizable` is False

| Field | Detail |
| :-- | :-- |
| **Finding** | `compliant_candidates` is named for a **partial** verdict (flexural detailing + capacity + rect_tie). Its docstring states it is not a beam-level compliance verdict; shear, ld, and anchorage are reported separately. `is_finalizable` is the sole completion signal and is False whenever any required check is blocked. |
| **Residual risk** | `compliant_candidates` is a public field whose name can be misread. Mitigated by docstring, but a downstream UI that renders "compliant" without reading `is_finalizable` could mislead. |
| **Prevents finalization?** | No. Flagged as a documentation/API-wording risk, not a defect. |

---

## 3. Changes Made

| File | Change | Why safe |
| :-- | :-- | :-- |
| `src/beamgenius/engine/design_orchestration.py` | `is_compliant` now includes the `rect_tie_unrestrained_check` verdict as a gating term (`PASS`/`EXEMPT`/`COMPUTED`/`NOT_APPLICABLE` satisfied; anything else blocks) | Makes the verdict stricter, closes the mis-labelling defect, and reuses the outcome hierarchy already used by `check_verdict` and `_is_finalizable`. No rule status changed. No check skipped. |
| `src/beamgenius/engine/design_orchestration.py` | `CandidateComplianceResult` docstring updated to state rect_tie is mandatory and to narrow what `block_reason` implies | Documentation now matches behaviour. |
| `src/beamgenius/engine/design_orchestration.py` | Selection-policy comment updated: the minimum-excess candidate is chosen from the set that passes **all** mandatory checks | Comment only; the selection expression is unchanged. |
| `tests/test_design_orchestration.py` | Added `test_rect_tie_gate_lowest_excess_candidate_not_recommended_when_rect_tie_fails` and `test_rect_tie_blocked_prevents_compliant` | Targeted regression tests reproducing the confirmed defect. |

The provisional selection policy (single-diameter, minimum excess) is **unchanged and still explicitly provisional**. It is not claimed to be a Mabhas 9 requirement.

---

## 4. Remaining Blocked / Unverified Behaviour

1. **`is_finalizable` can never be True today.** `anchorage_verified` is `None` on both return paths, and `ld_check` is blocked whenever `steel_grade` is absent. Unblocking requires an owner decision on the available-embedment model plus source verification — **not** a code change.
2. **Development length is single-diameter only** (Phase B). Mixed layouts are explicitly blocked.
3. **`constructability_verified` remains permanently `False`** in `rebar/catalog.py`. No catalog candidate is asserted constructible.
4. **Rebar selection policy is provisional.** No Mabhas 9 clause prescribes a tie-breaker; the engine's single-diameter minimum-excess choice mirrors Mostofinejad's uniform-bar convention but is not a code requirement.
5. **No new source page was visually inspected in this session.** `BG-TRANS-RECT-TIE-001` retains its existing documented status (`VERIFIED`, printed p. 447 / PDF p. 467); this audit did **not** re-verify it and does not promote or demote it.

---

## 5. Tests and Exact Results

| Check | Command | Exit | Result |
| :-- | :-- | :-- | :-- |
| Focused orchestration | `python -m pytest tests/test_design_orchestration.py -q` | 0 | all passed (14 new assertions included) |
| Full suite | `python -m pytest` | 0 | **1077 passed** in 1.91 s (baseline before this task: 1075) |
| Strict typing | `python -m mypy --strict src` | 0 | `Success: no issues found in 24 source files` |
| Whitespace | `git diff --check` | 0 | no whitespace errors (one CRLF notice for `design_orchestration.py`) |

**These passing checks do not by themselves validate the engineering.** `is_finalizable` is still False for the traced design, and the development-length/anchorage path remains blocked by design.

Independent post-fix probes (run from `project/`):

```
bw=600 h=800 d=740 Mu=240 kN·m → recommended 2Φ32, rect_tie=NOT_APPLICABLE,
                                  is_compliant=True, in compliant_candidates
bw=800 h=800 d=740 Mu=900 kN·m → recommended None, compliant_candidates=0
                                  (all 12 enumerated candidates FAIL rect_tie)
Ex5-5 (bw=400, Mu=240, f'c=35) → recommended 7Φ18, as_design=1635.973139355086
                                  (unchanged — no regression)
```

---

## 6. Git Status

| Item | Value |
| :-- | :-- |
| Branch | `arena/b9cd291a-beamgenius` |
| HEAD | `ec4d1c4 feat: tie-spacing dispatcher with SeismicFrameType routing (Step 1)` |
| Staged | none |
| Modified (8) | `src/beamgenius/domain/models.py`, `src/beamgenius/engine/design_orchestration.py`, `src/beamgenius/engine/flexure_mabhas9.py`, `src/beamgenius/engine/shear_mabhas9.py`, `src/beamgenius/registry/catalog.py`, `tests/test_design_orchestration.py`, `tests/test_flexure_as_required.py`, `tests/test_mabhas9_shear_capacity.py` |
| Untracked (relevant) | `AGENTS.md`; `docs/ENGINEERING_FINALIZATION_BLOCKER_AUDIT_2026-10-16.md` (this file); `docs/ENGINEERING_SPRINT_RECOMMENDED_CANDIDATE_2026_10_13.md`; `docs/ENGINEERING_VALIDATION_RECOMMENDED_CANDIDATE_2026_10_13.md`; `docs/MOSTOFINEJAD_EXAMPLE_5_1_SOURCE_VERIFICATION.md`; `docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md`; `docs/SESSION_RECOVERY_REPORT_2026-10-16.md`; `docs/source_evidence/`; `phase2f-source-11558/`; `phase2f-source-442-472/`; `phase2h-source-flexure/`; `phase2h-source-flexure-rendered/`; `src/beamgenius.egg-info/`; `tests/test_mabhas9_seismic_tie_spacing_medium.py`; `tests/test_mabhas9_seismic_tie_spacing_high.py`; `tests/test_rect_tie_unrestrained_integration.py` |
| `origin/main` | untouched |

No commit, no reset, no clean, no destructive operation was performed. All pre-existing work is preserved.

---

## 7. Single Highest-Priority Next Task

**Define the available-embedment / anchorage model for `BG-DEV-LENGTH-TENSION-001` and supply `RebarMaterial.steel_grade`, so that `anchorage_verified` becomes a computed value instead of a hard-coded `None`.**

Until that exists, `is_finalizable` is structurally False and no design can be presented as construction-ready — which is the correct conservative state, but it also means the end-to-end design path has no completion signal. This requires an owner decision (which embedment geometry is authoritative) and visual source verification before implementation, so it must not be coded speculatively.

---

*End of audit. Generated in the resumed session on 2026-10-16; the fix and all measurements above were produced by the commands shown.*