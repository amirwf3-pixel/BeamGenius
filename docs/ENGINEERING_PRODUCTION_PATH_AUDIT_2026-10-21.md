# BeamGenius — Production-Path Audit and Check-Mode Defect Fix

**Date:** 2026-10-21
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD at audit start:** `ec4d1c4` (unchanged — no commit made)
**Repository root:** `D:\BeamGenius\project`
**Baseline:** 1 425 tests passing, `mypy --strict src` clean (29 source files)
**After this work:** 1 442 tests passing, `mypy --strict src` clean (29 source files)
**Registry:** 128 rules (67 Mabhas 9 executable, 11 reference executable, 50 blocked);
0 duplicate rule ids.

---

## 1. Repository State and Integrity

| Item | Value |
| :-- | :-- |
| Repository root | `D:\BeamGenius\project` (`git rev-parse --show-toplevel`) |
| Branch | `arena/b9cd291a-beamgenius` |
| HEAD | `ec4d1c42c64b711590d25c31494787e47d3a8d1a` |
| `origin/main` | `df8067a` — **untouched** |
| Working tree at start | 37 modified tracked files + 41 untracked paths (pre-existing user work) |
| `pytest` (start) | **1425 passed** in 2.70 s |
| `mypy --strict src` (start) | **Success: no issues found in 29 source files** |
| `pytest` (end) | **1442 passed** in 2.74 s |
| `mypy --strict src` (end) | **Success: no issues found in 29 source files** |

The reported baseline (1 425 tests, clean strict mypy) was **verified, not
assumed**. No commit, push, reset, clean, stash, checkout, switch, rebase or
broad formatting was performed. All pre-existing modifications and untracked
files were preserved; the four files listed in §5 are the only ones touched.

---

## 2. Production-Path Audit Findings

The full chain was traced by reading the code and by **executing** the
production path (`run_design_orchestration`) against live inputs, not by
inferring behaviour from names.

### 2.1 Items confirmed correct (no change needed)

| # | Area | Finding |
| :-- | :-- | :-- |
| C1 | Required steel area | `evaluate_mabhas9_as_required` (BG-FLEX-RECT-REQ-AS-001) solves the Mabhas 9 equilibrium quadratic `Mu = phi*As*fy*(d - a/2)`, `a = As*fy/(alpha_0*f'c*b)`, with `phi = 0.90` (Table 9-7-2), and **independently re-verifies** the result through the forward capacity evaluator (strain + `phi*Mn >= Mu`). The tension-controlled assumption is *not* silently kept: the forward check fails the candidate when `eps_t < eps_ty + 0.003`. Verified numerically against a from-scratch re-derivation in the test file. |
| C2 | Candidate enumeration | `enumerate_rebar_candidates` is pure area math (`pi*db^2/4`), deterministic, sorted by `(area, bar_count, groups)`, and `constructability_verified` is permanently `False`. No selection criterion is invented. |
| C3 | Candidate-specific effective depth | `_make_candidate_geometry` forces `d_effective_mm=None` in design mode so the capacity evaluator derives `d` from the candidate's own bar geometry. Confirmed live: for Example 5-5 the recommended 7Φ18 was checked at `d = 441 mm`, not at the caller's 435 mm; the mismatch is surfaced as the `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` warning. |
| C4 | Forward capacity | Uses the candidate's own `As` (not `As,req`) and the candidate's own `d`. Verified live for every candidate of Examples 5-5 and 5-6. |
| C5 | Recommendation withdrawal | A definitive shear failure or a definitive transverse-rule failure clears both `recommended_candidate` and `compliant_candidates`; `BLOCKED` and `None` never become PASS. The invariant `recommended is None or recommended in compliant_candidates` holds on every path. |
| C6 | Optional vs mandatory | `shear_compliant` distinguishes `True` / `False` / `None` (REVIEW_REQUIRED); `None` is never read as approval. `is_finalizable` requires `shear_compliant is True`. |
| C7 | Finalization gate | `_is_finalizable` requires every mandatory step to have a successful terminal outcome, a resolved transverse domain, `anchorage_verified is True`, and design mode. `anchorage_verified` is hard-coded `None`, so **`is_finalizable` is structurally `False` for every run today** — by construction, not by accident. |
| C8 | Rectangular-tie gating | `BG-TRANS-RECT-TIE-001` is a gating term of `is_compliant` (fix of 2026-10-16, confirmed still in place). |

### 2.2 Defects found

#### D1 (FIXED) — In check mode, a design-stage gate voided the entire verification, and the run was mislabelled as a design

`run_design_orchestration` performed the **design** stages (As,design → aggregate
size → catalog enumeration) **before** the per-candidate verification and
returned early from each of them. In check mode the caller supplies an
as-installed layout and asks for it to be verified, but those early returns
discarded the verification completely: `results=()`, `check_verdict=None`, and
— because none of the four early-return paths set `is_check_mode` — the
returned result reported **`is_check_mode == False`**, i.e. the JSON/text report
published `"mode": "DESIGN"` for a check request with an empty
`checks_summary`.

Measured before the fix (`bw=400, h=500, d=436, 3Φ28, Mu=240 kN·m`):

| Trigger | `is_check_mode` | `results` | `check_verdict` | report `mode` | report `overall_status` |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `aggregate_size_mm` omitted | `False` | 0 | `None` | `DESIGN` | `NOT_EVALUATED` |
| explicit `d = 435` vs layout depth `436` | `False` | 0 | `None` | `DESIGN` | `NOT_EVALUATED` |
| T-section (flanged capacity unverified) | `False` | 0 | `None` | `DESIGN` | `NOT_EVALUATED` |

None of these three triggers is a property of the layout: they are artefacts of
the *design* task. The consequences were material:

* A check-mode caller could not distinguish "my layout failed check X" from
  "my layout was never checked". The limitations text read *"No catalog
  candidate passed every mandatory flexural-detailing and capacity check"*,
  i.e. it looked like a **design failure** when in fact **nothing had been
  evaluated**.
* The check-mode reports of the layout's spacing, cover, capacity,
  rectangular-tie and development-length outcomes were lost entirely — most
  severely for **T- and L-beams**, where the design stage is *always*
  blocked, so *every* flanged-beam check returned nothing.
* A 1 mm disagreement between the caller's design-estimate depth and the
  layout's own depth (the normal outcome of designing with `d ≈ h - 65` and
  then checking the real bars) voided the whole check.

#### D2 (FIXED) — In check mode the shear path used the *required* area, not the *provided* area

The detailed concrete shear equation uses `rho_w = As / (bw * d)`. The
orchestration passed `as_longitudinal_tension_mm2 = as_design` — the **required**
area of the design task — in check mode, where the section under verification is
the caller's own layout. The shear resistance was therefore evaluated for a
section that was never built.

Measured before the fix (3Φ28, `d = 436`, `As_provided = 1847.26 mm²`,
`As,design = 1631.68 mm²`):

```
rho_w reported      0.009355964   <- As,design / (bw*d)   (wrong section)
rho_w from provided 0.010592067   <- As_provided / (bw*d) (the section checked)
```

Design mode was already correct (it uses the recommended candidate's area) and
is unchanged.

#### D3 (NOT A DEFECT — recorded) — `block_reason` docstring wording

`CandidateComplianceResult.block_reason` only ever names spacing, cover,
capacity or rectangular-tie, but its docstring parenthetical says *"the ld step
may be the blocker"*. The development-length step is not in the list, so the
parenthetical is misleading. The substantive contract — `block_reason` is a
diagnostic aid, the verdict is `is_compliant` — is unaffected. Left unchanged
to avoid touching a field that other code and documents reference.

---

## 3. Mostofinejad Worked-Example Validation Matrix

Examples were run through the **production** path
(`run_design_orchestration`), not only through isolated functions. "Independently
computed" means the expected value was re-derived in the test file from the
Mabhas 9 equations (`alpha_0` per Eq. 9-8-2, `beta_1` per Eq. 9-8-3-ب,
`phi` per Table 9-7-2 + Clause 9-7-4-4, equilibrium `Mu = phi*As*fy*(d-a/2)`,
`a = As*fy/(alpha_0*f'c*b)`), never by calling the implementation.

| Example | Source verification | Independent expected values | Production output (measured) | Tolerance / rounding attributable to the textbook | Still unverified |
| :-- | :-- | :-- | :-- | :-- | :-- |
| **5-1** (printed p. 193) | Visually inspected per `docs/MOSTOFINEJAD_EXAMPLE_5_1_SOURCE_VERIFICATION.md` (page image `phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-204.jpg`); Mabhas 9 coefficients verified separately | `a = 118.8235`, `c = 139.7924`, `eps_t = 0.0066572`, `rho = 0.015711`, `rho_b = 0.03035` | Capacity path only (`BG-FLEX-RECT-SINGLY-001`): `Mn = 331.375e6`, `phi*Mn = 298.238e6`, `phi = 0.90`, regime TENSION_CONTROLLED | Book prints `a = 118.8`, `c = 139.8`, `eps_t = 0.0067`, `rho = 0.0157`, `Mn = 331.03 kN·m`, `phi*Mn = 297.9 kN·m`; the ~0.11 % difference is the book's rounded ACI `0.59` coefficient and its rounded `rho` — asserted at `rel = 2e-3`, not reconciled | The orchestration path (enumeration → recommendation) is **not** exercised for 5-1: it is a capacity example with a given layout, not a design example |
| **5-2** (printed p. 194) | Visually inspected per `docs/PHASE2G_H24_2_FLEXURAL_AS_VERIFICATION.md` (page image `phase2h-source-flexure-rendered/.../mostofinejad_flex_base-205.jpg`) | `a = 152.605`, `c = 179.535`, `eps_t = 0.0045194`, `rho = 0.0201778`, interpolated `phi = 0.85995` | Capacity path only: `Mn = 407.181e6`, `phi*Mn = 350.155e6`; outcome **FAIL** (`MAX_REINFORCEMENT_DUCTILITY_LIMIT_EXCEEDED`, Clause 9-11-2-3) | Book prints `a = 152.6`, `c = 179.5`, `eps_t = 0.00452`, `rho = 0.0202`, `Mn = 407.29 kN·m`; ~0.027 % from the rounded-`rho` ACI form | Same as 5-1: not an end-to-end design example |
| **5-5** (printed pp. 201-202) | Visually inspected per `docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md` (rendered pages `docs/source_evidence/mostofinejad/page-0212.png`, `page-0213.png`) | `As,req = 1635.9731 mm²` (closed form re-derived); book-path `0.0094*400*435 = 1635.6 → 1636`; `As,min = 643.374 mm²` | **End-to-end production path already covered** by `TestExample5_5EndToEndForwardCapacity`: `As,design = 1635.973139355086`, recommendation **7Φ18** (1781.28 mm²), candidate depth **441 mm**, `phi*Mn = 263.60e6 >= 240e6`, `eps_t = 0.014677` | Book's own `rho_cl` inconsistency (0.0223 at `beta_1 = 0.80` vs 0.0227 at `beta_1 = 0.85` on the same page) is preserved and **not** equated to the engine's `rho_max_tc` | The book's own selection (2Φ25+1Φ30 = 1689 mm², 3Φ28 = 1847 mm²) is not the engine's recommendation: the engine's tie-breaker is *minimum excess* (7Φ18, excess 145 mm²), the book's is *fewest/largest bars*. The tie-breaker is explicitly provisional and is **not** changed by this work |
| **5-6 main** (printed pp. 202-205) | Printed values used here are the ones already transcribed in the repository (`references/mostofinejad/.../فصل 5/5-6*.png` and `transcriptions/5-6.txt`); the governing Mabhas 9 provisions (Table 9-7-2, Eq. 9-8-2/9-8-3-ب, Clauses 9-21-2-1-1, 9-11-2-3) are separately verified | `As,req = 2661.1051 mm²` (re-derived); book-path `0.0142*350*535 = 2658.95 → 2659` | **Newly added end-to-end coverage** (`tests/test_mostofinejad_production_path.py`): `As,design = 2661.1051049081234`; **the production path reproduces the book's selection 4Φ30 = 2827.43 mm²**; forward capacity at the candidate's own `d = 535 mm`: `a = 118.7997`, `c = 139.7644`, `eps_t = 0.008483613`, `phi = 0.90`, `phi*Mn = 423.589229e6 >= 401.6e6` | The book prints `As = 2659` from its **displayed** `rho = 0.0142`; the production value uses the unrounded ratio and is 0.08 % higher. Both are asserted separately and are **not** forced equal | Whether the *book's* selection rule (fewest/largest bars) or the engine's provisional tie-breaker should govern is a **policy** question, not a code question — deliberately left open |
| **5-6 alternative** (printed pp. 202-205) | Same as 5-6 main | `As,req = 3065.6977 mm²` (re-derived); book-path `0.0210*300*485 = 3055.5 → 3056` | **Newly added end-to-end coverage**: `As,design = 3065.697708033409`; **zero compliant candidates**, `recommended_candidate is None`, `is_finalizable is False`. Rejection reasons pinned down: the book's 4Φ32 fails clear spacing (24.0 mm provided vs the 32 mm governing limit, Clause 9-21-2-1-1); the book's 3Φ36 = 3053.63 mm² (book prints 3054) falls **12.07 mm² (0.39 %) below** the required area and is therefore never enumerated; 3Φ40 passes detailing but violates Clause 9-11-2-3 (`eps_t = 0.003623392 < 0.005`) while its `phi*Mn = 412.269038e6` is sufficient — a **ductility** rejection, not a strength rejection | The 3Φ36 shortfall is a pure artefact of the book displaying `rho` to four significant figures (0.0210 vs the exact 0.021054). Recorded, not reconciled | — |

**Summary of the matrix.** Example 5-1 and 5-2 validate the **capacity**
evaluator only. Example 5-5 validates the **full production chain** but not
the book's own selection (a policy difference). Example 5-6 had **no**
end-to-end production validation before this work: only the Mostofinejad
reference solver (`BG-MOST-*`, jurisdiction-blocked in production) and pure bar
geometry were exercised. It now is, and the result is materially informative:
the main case reproduces the book's selection exactly, while the alternative
case has **no** valid production design.

**Important limitation retained.** The Mostofinejad pages were *not*
re-verified visually in this session; the printed values used above are the
ones the repository's existing source-verification documents and local
transcriptions already record. This work adds **engineering validation of the
production path**, not new source verification. No rule status was changed.

---

## 4. Anchorage — the Missing Engineering Dependency

### 4.1 Actual model and orchestration state

* `DesignOrchestrationResult.anchorage_verified` is **`None` on every return
  path** of `run_design_orchestration` (both the check-mode and the design-mode
  returns). It is never computed and never set to `True`.
* `_is_finalizable` step 4 requires `anchorage_verified is True`. Because the
  value is always `None`, **`is_finalizable` is `False` for every run**,
  independently of any other check. This is the intended fail-closed state and
  it was **not** weakened.
* `src/beamgenius/engine/anchorage_mabhas9.py` already records, per case, the
  governing clause, the PDF/printed page, the retained source-image evidence,
  the physical start/end points, the exact missing definition, the required
  engineering input and the required authority decision — for all seven
  anchorage cases.

### 4.2 The exact missing dependency

The missing quantity is the **available development length** `L_available`,
i.e. the length of the tension bar actually available for development between
the section where development begins and the end of the bar.

| Property | Conclusion |
| :-- | :-- |
| Is it derivable from the section model? | **No.** It depends on where the bar ends, which is a placement result. `bw`, `h`, `d`, cover, stirrup diameter, support type and bar diameter do not determine it. |
| Whose data is it? | The **bar-layout / placement model** (the bar's actual termination), or — where the bar is not yet placed — a separate explicit **verification input** supplied by the caller. |
| Which cases can be closed at all? | Only the **flexural-cutoff** case: Clause 9-11-6-2-4 (PDF p. 224 / printed p. 204) defines both ends of the measured extension, and it is already implemented as the opt-in rule `BG-FLEX-EXT-001` with the explicit input `flexural_extension_provided_mm`. |
| Which cases cannot? | The support-face case (Clauses 9-11-6-3-1/9-11-6-3-2 state only minimum continuations, not an embedment datum); the point-of-inflection case (Clause 9-11-6-3-3 prints **opposite** comparisons in items (الف) and (ب) for the same requirement — unresolved in print, and no official clarification is on file); the standard-hook and mechanical-anchorage cases (hook geometry is verified, available embedment is not defined). |

### 4.3 Decision taken

**The safety gate was left intact and no embedment-length field was invented.**
Adding an arbitrary `available_embedment_length_mm` to the beam model would
manufacture the very quantity whose definition is unresolved, and would let
`anchorage_verified` become `True` on the strength of an assumed number — the
precise failure mode `anchorage_mabhas9.py` exists to prevent.

### 4.4 What is required before the gate can be opened

1. **An owner/source decision** on the physical start and end points that define
   the available embedment at a support face (support face vs support axis vs
   section of maximum bar stress; the bar-end position), recorded in
   `docs/VERIFIED_RULES.md`.
2. **An errata/authority decision** on the direction of Clause 9-11-6-3-3
   item (ب) and on whether items (الف) and (ب) are alternatives or jointly
   required.
3. **A new opt-in rule** comparing the computed `l_d`
   (BG-DEV-LENGTH-TENSION-001, Eq. 9-21-1) against the explicitly supplied
   `L_available`, following the pattern already established by
   `BG-SUPPORT-POS-001` (`support_embedment_length_mm`) and `BG-FLEX-EXT-001`
   (`flexural_extension_provided_mm`) — i.e. an explicit **verification input**,
   never derived from the section geometry.
4. Only then: `anchorage_verified` becomes a computed value and
   `is_finalizable` can become `True`.

**Note:** `l_d` being computed (`ld_check.outcome == COMPUTED`) is **not**
anchorage verification, and the engine does not treat it as such. A computed
`l_d` with no available length to compare against leaves `anchorage_verified`
at `None` and `is_finalizable` at `False`.

---

## 5. Changes Made

| File | Change | Engineering reason |
| :-- | :-- | :-- |
| `src/beamgenius/engine/design_orchestration.py` | **(a)** `is_check_mode` is now detected *before* the design stage. **(b)** The As,design gate, the aggregate-size gate and the catalog-enumeration gate no longer abort a check-mode run: in check mode they are recorded as diagnostics and the verification of the caller's layout proceeds. **(c)** When the catalog yields no candidate, the supplied layout is carried as the single carrier (`_caller_layout_carrier`) so the mandatory checks still produce trace steps and a check verdict. **(d)** The shear path uses the caller's **provided** longitudinal area in check mode instead of `As,design`. **(e)** `run_design_orchestration` docstring documents the design-mode / check-mode split. **(f)** Design-stage diagnostics are carried into the result's `diagnostics` on both return paths. | Fixes D1 and D2. The design-stage gates are properties of the *design* task, not of the layout under verification; in check mode they must be reported without suppressing the mandatory checks. The shear path must evaluate the steel that is actually in the section being checked. **No gate was weakened**: every mandatory check still blocks the verdict exactly as before, and `is_finalizable` is untouched (still structurally `False` because `anchorage_verified` is still `None`). Design-mode behaviour is unchanged. |
| `src/beamgenius/report.py` | The "no As,design was produced" limitation is now mode-aware: in check mode it states that the required area is a design-stage artefact and that the layout verification was carried out independently. | Prevents the report from implying that the *design* failed when in fact only the design stage failed and the check was performed. |
| `tests/test_design_orchestration.py` | New `TestCheckModeIsIndependentOfTheDesignStage` (6 tests) and `TestCheckModeShearUsesTheProvidedArea` (1 test); added the `build_design_report` import. | Regression tests reproducing D1 and D2, plus two tests pinning the **unchanged** design-mode early returns, so the fix cannot be mistaken for a behaviour change in design mode. |
| `tests/test_mostofinejad_production_path.py` (new) | 10 tests: Example 5-6 main (As,design vs independent closed form; the production path reproduces the book's 4Φ30; forward capacity at the candidate's own depth vs an independent re-derivation; every compliant candidate satisfies Mu) and Example 5-6 alternative (As,design; no compliant candidate and no recommendation; 4Φ32 rejected on clear spacing; 3Φ36 below the required area and therefore not enumerated; 3Φ40 rejected on the ductility limit while its resistance is sufficient; every rejected candidate names a governing reason). | Closes the end-to-end validation gap for Example 5-6. The expected values are re-derived from the Mabhas 9 equations in the test file, not read back from the implementation, and the book's rounded and the engine's unrounded numbers are asserted separately and never forced equal. |

**Not changed on purpose:** the rebar selection tie-breaker (no Mabhas 9 clause
prescribes one — `AGENTS.md` forbids inventing one), `is_finalizable`,
`anchorage_verified`, every rule status, and every acceptance gate.

---

## 6. Tests and Exact Results

| Check | Command | Result |
| :-- | :-- | :-- |
| Focused: orchestration | `python -m pytest tests/test_design_orchestration.py` | **203 passed** in 0.64 s |
| Focused: new example validation | `python -m pytest tests/test_mostofinejad_production_path.py` | **10 passed** in 0.09 s |
| Focused: Mostofinejad reference | `python -m pytest tests/test_reference_mostofinejad_examples.py` | **17 passed** in 0.08 s |
| Focused: report | `python -m pytest tests/test_design_report.py` | **51 passed** in 0.20 s |
| Full suite | `python -m pytest` | **1442 passed** in 2.74 s (baseline before this work: 1425) |
| Strict typing | `python -m mypy --strict src` | **Success: no issues found in 29 source files** |

**These passing checks do not by themselves validate the engineering.**
`is_finalizable` is still `False` for every run, the development-length check
is still blocked without the typed material classifications, and anchorage
remains unverified by construction.

Live production measurements after the fix (same inputs as §2.2):

| Trigger | `is_check_mode` | `results` | `check_verdict` | report `mode` | report `overall_status` | `checks_summary` |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `aggregate_size_mm` omitted | `True` | 11 | `False` ("longitudinal clear spacing: UNVERIFIED_RULE_BLOCKED …") | `CHECK` | `FAIL` | PASS 33 / UNVERIFIED_RULE_BLOCKED 33 |
| explicit `d = 435` vs layout depth `436` | `True` | 1 | `False` ("flexural capacity: INVALID_INPUT — Explicit d_effective_mm (435.0 mm) conflicts with effective depth derived from actual reinforcement geometry (436.0 mm).") | `CHECK` | `FAIL` | — |
| T-section | `True` | 1 | `False` ("flexural capacity: UNVERIFIED_RULE_BLOCKED — Flexural resistance is blocked for T_SECTION …") | `CHECK` | `FAIL` | — |

---

## 7. Remaining Blockers

1. **Anchorage / available embedment** — the exact dependency is specified in
   §4. It needs an owner/source decision plus a new opt-in comparison rule;
   it cannot be closed by a code change that invents a length.
2. **Development length is blocked without typed classifications** —
   `steel_grade`, `concrete_weight_class`, `coating_class` and
   `top_bar_placement` must be supplied (directly or on the material models);
   `ld_check` is `UNVERIFIED_RULE_BLOCKED` otherwise. Supplying them makes
   `l_d` computable — still **not** anchorage verification.
3. **Development length is single-diameter only** (Phase B).
4. **Shear / transverse rules need explicit finalized values** —
   `provided_tie_diameter_mm`, `provided_spacing_s_mm`,
   `provided_clear_spacing_mm` and `longitudinal_yield_strength_mpa` are
   deliberately not derived from `stirrups` or from the recommended candidate.
5. **`constructability_verified` remains permanently `False`.**
6. **The rebar selection tie-breaker is provisional** and is not a code rule.
7. **The seismic tie-spacing rules (medium/high ductility) are not executable**
   in their committed registry state, so a seismic frame cannot finalize.
8. **No source page was visually inspected in this session.** No rule status
   was changed; no rule was promoted or demoted.

---

## 8. Single Next Recommended Task

**Define the available-embedment model for the support-face anchorage case and
implement it as an opt-in `l_d <= L_available` comparison with an explicit
caller-supplied embedment length**, following the established
`BG-SUPPORT-POS-001` / `BG-FLEX-EXT-001` pattern — *after* the physical start
and end points have been recorded in `docs/VERIFIED_RULES.md` by an
owner/source decision.

That is the only remaining step between the current state and a design that
can actually be finalized. It cannot be done speculatively, and it must not be
approximated by an invented field.

---

## Addendum — 2026-10-21, later session: the check-mode carrier rule was generalised

Item (c) of §5 above states that the caller's layout "is carried as the single
carrier **when the catalog yields no candidate**". That condition was found to
be too narrow in a later session: whenever the enumeration *did* yield
candidates, the catalog proposals remained the subjects of the per-candidate
evaluation loop in check mode, while every check inside each result evaluated
the caller's own layout. The result therefore named one arrangement while
every check in it described another, and the report presented unbuilt design
proposals as verified and compliant.

The rule is now: **in check mode the subject of every mandatory check is the
caller's own as-installed layout, always.** The catalog enumeration remains
provenance only (`as_design_mm2` + design-stage diagnostics). The design-mode
workflow is provably unchanged (byte-identical report payload).

See `docs/ENGINEERING_CHECK_MODE_INTEGRATION_AUDIT_2026-10-21.md` for the
full defect record, the measured evidence, the correction and the
mutation-verified regression tests.

---

*All measurements in this document were produced by the commands shown; no
result is stated as expected rather than observed.*
