# BeamGenius — Candidate Selection Audit and Proposed Ranking Hierarchy

**Date:** 2026-10-21
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD at audit start:** `ec4d1c4` (unchanged — no commit made)
**Repository root:** `D:\BeamGenius\project`
**Baseline at audit start:** 1 442 tests passing, `mypy --strict src` clean (29 source files)
**After this work:** 1 464 tests passing, `mypy --strict src` clean (29 source files)

---

## 1. Repository Integrity

| Item | Value |
| :-- | :-- |
| Repository root | `D:\BeamGenius\project` |
| Branch | `arena/b9cd291a-beamgenius` |
| HEAD | `ec4d1c42c64b711590d25c31494787e47d3a8d1a` — unchanged |
| `origin/main` | `df8067a` — **untouched** |
| Working tree at start | 37 modified tracked + 43 untracked paths (pre-existing user work) |
| `pytest` (start) | **1442 passed** in 2.76 s |
| `mypy --strict src` (start) | **Success: no issues found in 29 source files** |

No commit, push, reset, clean, stash, checkout, switch, rebase or broad formatting.
All pre-existing modifications and untracked files preserved.

---

## 2. The Named Specification Does Not Exist

The task nominated `OPTIMIZATION_SPEC.md` as the authority for the software's
optimization policy. **No such file exists** — not in the repository, not in
the workspace, and no document references it:

```
Get-ChildItem D:\BeamGenius -Recurse -Filter "*OPTIMIZATION*"   -> (no results)
Select-String docs\*.md, *.md -Pattern "OPTIMIZATION_SPEC"        -> (no results)
```

The governing text that *does* exist is:

| Source | Text | Status |
| :-- | :-- | :-- |
| `CLAUDE.md` §Critical Constraints | "**Do NOT invent rebar selection criteria**. If asked to 'pick the best bar arrangement', report the governance gap. No Mabhas 9 clause specifies minimum bars, maximum excess, diameter preference, or similar tie-breakers." | Binding |
| `AGENTS.md` §Rebar catalog caveat | "**Do NOT invent rebar selection criteria.** If asked to 'pick the best bar arrangement', report the governance gap." | Binding |
| `docs/DESIGN_RULES.md` §Rule Status | Declares the status vocabulary `CODE_RULE`, `ENGINEERING_REFERENCE`, **`PROJECT_RULE`**, `TEMPORARY`, `VERIFY_PENDING`, `NOT_CHECKED`, `REVIEW_REQUIRED` — but contains **no** rebar-selection rule in any status. | Structure exists, content absent |
| `docs/VERIFIED_RULES.md` | No rebar-selection rule. | Absent |
| `src/beamgenius/registry/catalog.py` | 128 rules; **none** governs the choice among equal-pass arrangements. | Absent |
| `docs/NEXT_ENGINEERING_SUBSYSTEM_READINESS.md` §2 | "Rebar optimization / selection — **NOT STARTED** — catalog is math-only by design" | Confirms the gap |
| `docs/FLEXURE_AS_REQUIRED_MOSTOFINEJAD_MABHAS9_MAPPING.md` line 138 | "Produce **economical**, deterministic, traceable RC beam reinforcement that satisfies the governing code." | The only statement of intent; not a ranking objective |

**Conclusion: the optimization specification is INCOMPLETE.** The ranking
objective is therefore *not* specified anywhere — it is only encoded in
implementation details (§3). Per the task's own decision rule, this work
**does not invent a binding engineering policy**; §6 presents a concrete
proposed hierarchy for approval, and the runtime changes in §5 are limited to
those that the existing governance already requires (traceability,
determinism, non-misleading reporting, and preserving the mandatory checks).

---

## 3. Current Candidate Generation and Ranking Algorithm

### 3.1 Path

```
run_design_orchestration
  -> evaluate_mabhas9_as_required            BG-FLEX-RECT-REQ-AS-001   (As,design, full precision)
  -> enumerate_rebar_candidates              rebar/catalog.py          (bounded enumeration)
  -> for each candidate:                     candidate-specific geometry
       _make_candidate_geometry  -> d_effective_mm = None  -> d derived from the
                                     candidate's own cover + stirrup + bar geometry
       BG-DETAIL-LONG-SPACING-001   clear spacing   (gating)
       BG-DETAIL-COVER-001          concrete cover   (gating)
       BG-FLEX-RECT-SINGLY-001      forward capacity at the candidate's own d and As (gating)
       BG-TRANS-RECT-TIE-001        unrestrained-bar spacing (gating)
       BG-DEV-LENGTH-TENSION-001    development length (recorded; blocked without typed inputs)
     -> compliant = candidates where all gating checks PASS
  -> recommended = min-excess single-diameter compliant candidate
  -> shear path re-uses the recommended candidate's geometry and area
```

### 3.2 Enumeration bounds

`enumerate_rebar_candidates(target_area_mm2, allowed_diameters_mm=(10..40),
min_bars=2, max_bars=8, allow_mixed_two_sizes=False, max_excess_ratio=0.50)`

* **Diameters** — the 13 Iranian standard diameters 10–40 mm.
* **Bar count** — 2 to 8.
* **Area window** — `As,design <= As_total <= As,design * 1.5`.
* **Mixed diameters** — off by default.

None of these four limits is a Mabhas 9 requirement. They are **search
bounds**, and they are applied *before* the mandatory checks, so an
arrangement excluded by them is never evaluated and therefore cannot be
reported as feasible or infeasible.

### 3.3 Ranking — how it is actually implemented (before this work)

```python
single_dia = [c for c in compliant if len(c.groups) == 1]
recommended = single_dia[0] if single_dia else compliant[0]
```

`compliant` preserves the catalog's order, and the catalog sorts by
`(round(area, 6), bar_count, groups)`. So the objective was:

1. single bar diameter,
2. smallest area (= smallest excess),
3. fewest bars,
4. the group tuple,

but **only implicitly**, through a sort key living in a different module.
A consumer of `DesignOrchestrationResult` could not see the objective, the
runner-up, or how close the decision was.

### 3.4 Audit questions answered

| Question | Finding |
| :-- | :-- |
| Which diameters/counts are enumerated? | 13 standard diameters; 2–8 bars; area in `[As,design, 1.5·As,design]`; uniform diameter by default. |
| Can enumeration exclude a feasible candidate prematurely? | **Yes.** Measured over 6 720 swept designs: in 2 016 designs the default bounds hid *some* compliant arrangement, and in **one** design they hid *all* of them (see §4.3). |
| Is the ranking objective explicitly specified? | **No.** It was implicit in the catalog's sort order plus three lines of selection code. No rule, no spec, no doc. |
| How are excess, bar count, diameter, layers, spacing, constructibility, depth treated? | Excess: as the primary objective after uniformity. Bar count: only as the final tie-break. Diameter: only through uniformity and the tie-break. **Layers**: never — the catalog is single-layer only. Spacing/constructibility: as gates, not as objectives. Effective depth: used in the capacity check, **not** in the ranking. |
| Ranked before or after the mandatory checks? | **After** — the ranking operates on the compliant set only. Correct. |
| Does the final ranking use the same candidate-specific geometry as the capacity evaluator? | The *checks* do. The *ranking key* does not: it uses nominal area and bar count only, and is therefore indifferent to the candidate-specific effective depth at equal area. |
| Is the recommendation deterministic and explainable? | Deterministic: yes. Explainable: **no** — nothing exposed the objective, the runner-up or the margin. |
| Could the ranking prefer a compliant but impractical arrangement? | **Yes.** 7Φ18 (7 bars, 29.0 mm clear spacing) is preferred over 3Φ28 (3 bars, 108.0 mm clear spacing) purely on excess area, and over the book's own selection 2Φ25+1Φ30 (3 bars) because that arrangement is not enumerated by default. |

### 3.5 The equal-area tie-break, measured

At identical steel area the "fewer bars" tie-break means a **larger** bar
diameter, hence a tension centroid **further** from the compression face,
hence a **smaller** effective depth:

| Arrangement | As (mm²) | bars | d (mm) | eps_t | phi*Mn (kN·m) |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 2Φ36 | 2035.752 | 2 | 432.0 | 0.012152 | 291.525 |
| 8Φ18 | 2035.752 | 8 | 441.0 | 0.012467 | 298.121 |

The tie-break therefore **trades 2.3 % of capacity margin for construction
ease** (fewer bars to place and to restrain). Both arrangements pass the
capacity check, so the trade never affects compliance — only the margin.
This is a genuine engineering trade-off and belongs in an approved
specification; it is *not* a code rule.

---

## 4. Mostofinejad Examples 5-5 and 5-6

### 4.1 What the source actually demonstrates

Evidence used (already in the repository; **no new visual inspection was
performed in this session**):

* `docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md` §1.1 and §2.3 —
  a **read-only audit with visually inspected page images**
  (`docs/source_evidence/mostofinejad/page-0212.png`, `page-0213.png`).
* `references/mostofinejad/…/فصل 5/transcriptions/5-5.txt` and `5-6.txt` —
  local transcriptions.
* `docs/MOSTOFINEJAD_EXAMPLE_5_6_SOURCE_VERIFICATION.md` — source values
  matched against the transcription; the source images for 5-6 were **not**
  visually inspected (recorded as `SOURCE_REVIEW_REQUIRED`).

What the source demonstrates:

1. **Example 5-5, printed p. 202, step 11 — the arrangement the author
   selects:**
   > "USE 2Φ25 & 1Φ30 = 1689 mm²"
   > "نتیجه: آرماتور انتخاب‌شده 2Φ25+1Φ30 با مساحت 1689 mm²"
   > ("Result: the selected reinforcement is 2Φ25+1Φ30 with area 1689 mm²")

2. **Example 5-5, printed p. 202, step 12 — the alternative and its reason:**
   > "اگرچه در این طرح از دو قطر میلگرد استفاده شده است، اما **بهتر است
   > برای سهولت در اجرا تا حد امکان از یک قطر میلگرد استفاده شود**. بنابراین
   > می‌توان از گزینه‌ی **3Φ28 = 1847 mm²** نیز **به عنوان یک طرح عملی**
   > استفاده نمود."
   > ("Although this design uses two bar diameters, **it is better for ease of
   > construction to use one bar diameter as much as possible**. Therefore one
   > can also use the option **3Φ28 = 1847 mm² as a practical design**.")

3. **The book checks the chosen arrangement's clear spacing** with
   `a = 1/(n−1)·{b − 2(cover+stirrup) − n·db}` against `max(25 mm, db)`
   — exactly what `BG-DETAIL-LONG-SPACING-001` does. It rejects 4Φ32 in the
   Example 5-6 alternative case (24 mm < 32 mm) on that basis.

4. **The book does not state a general ranking objective over enumerated
   arrangements.** It computes `As` and then selects an arrangement. The
   selections it makes are consistently **few, large bars**: 2Φ25+1Φ30,
   3Φ28, 4Φ30, 3Φ36, 4Φ32, 3Φ25, 4Φ32 (Examples 5-1, 5-5, 5-6, 5-9, 5-12,
   5-16). The one 8-bar selection (8Φ32, Example 5-13) is explicitly
   "در دو ردیف" ("in two rows").

5. **The book's "uniform diameter" remark is a constructability preference,
   not the selection itself**, and the book's own *selected* answer
   (2Φ25+1Φ30) is the minimum-excess arrangement it considered.

**The source therefore does not demonstrate "minimum excess area" as the
objective, and it does not demonstrate "uniform diameter" as a hard filter
either.** It demonstrates a construction-ease preference for uniform diameter,
and it selects an arrangement with few bars in every case.

### 4.2 Correction of a false source claim already in the repository

`docs/ENGINEERING_SPRINT_RECOMMENDED_CANDIDATE_2026_10_13.md` §2 and
`docs/ENGINEERING_VALIDATION_RECOMMENDED_CANDIDATE_2026_10_13.md` §3.2
step 4 describe 7Φ18 as "**the book's recommended uniform-diameter option**"
and the policy as "mirroring the constructability convention from
Mostofinejad Example 5-5". **The source does not contain 7Φ18 at all.** The
visually-verified record and the transcription both show the book's selected
arrangement as 2Φ25+1Φ30 = 1689 mm² and its uniform-diameter practical
alternative as 3Φ28 = 1847 mm². The 2026-10-13 reports are historical
records of that session and are left unmodified; the correction is recorded
here and in the code comment, which now states the source basis accurately.

### 4.3 Engine versus textbook — measured comparison

Common inputs for all three cases: clear cover 40 mm, stirrup 10 mm,
`d_agg` 20 mm, not-exposed beam.

#### Example 5-5 — b = 400, h = 500, d = 435, Mu = 240 kN·m, f'c = 35, fy = 400

| Quantity | Source (book) | Independent recomputation | Production output |
| :-- | :-- | :-- | :-- |
| Required steel | `As = 1636 mm²` from the displayed `rho = 0.0094` | `1635.9731 mm²` (closed form, Eq. 9-8-1-الف) | `as_design_mm2 = 1635.973139355086` |
| Precision | 4 significant figures; `0.0094·400·435 = 1635.6 → 1636` | unrounded | unrounded — the enumeration target is **not** rounded |
| **Selected by the book** | **2Φ25 + 1Φ30 = 1689 mm²** (3 bars, mixed, minimum excess) | 1688.61 mm², excess 52.63 mm² | **not enumerated by default** (`allow_mixed_two_sizes=False`); with mixed diameters allowed it IS compliant |
| **Alternative by the book** | **3Φ28 = 1847 mm²** (3 bars, uniform, "practical design" for ease of construction) | 1847.26 mm², excess 211.28 mm² | compliant; **runner-up** |
| Engine recommendation | — | — | **7Φ18** = 1781.28 mm², 7 bars, uniform, d = 441.0 mm, clear spacing 29.00 mm (limit 26.67 mm), eps_t = 0.014677, phi = 0.90, phi*Mn = 263.599 kN·m |
| Compliant set | — | — | 10 of 11 enumerated: 7Φ18, 3Φ28, 6Φ20, 5Φ22, 4Φ25, 2Φ36, 3Φ30, 7Φ20, 6Φ22, 3Φ32 (8Φ18 rejected on spacing) |
| Rejection of 8Φ18 | — | clear spacing 22.29 mm < 26.67 mm | `spacing = FAIL` — correctly rejected |

#### Example 5-6 main — b = 350, h = 600, d = 535, Mu = 401.6 kN·m, f'c = 28, fy = 350

| Quantity | Source (book) | Independent recomputation | Production output |
| :-- | :-- | :-- | :-- |
| Required steel | `As = 2659 mm²` from the displayed `rho = 0.0142` | `2661.1051 mm²` | `as_design_mm2 = 2661.1051049081234` |
| Precision | `0.0142·350·535 = 2658.95 → 2659` | unrounded | unrounded; the book and the engine differ by 0.08 % |
| **Selected by the book** | **4Φ30 = 2827 mm²** | 2827.43 mm², excess 166.33 mm² | **the engine recommends exactly this arrangement** |
| Compliant set | — | — | 4 of 11: 4Φ30, 3Φ36, 4Φ32, 3Φ40 (6Φ25, 8Φ22, 5Φ28, 7Φ25, 5Φ30, 6Φ28, 8Φ25 rejected on spacing) |
| Recommendation detail | — | d = 600−40−10−15 = 535.0 mm, clear spacing 43.33 mm (limit 30.0), eps_t = 0.008484, phi = 0.90, phi*Mn = 423.589 kN·m | identical |
| Runner-up | — | 3Φ36 = 3053.63 mm², excess 392.52 mm² | margin 226.19 mm² |

#### Example 5-6 alternative — b = 300, h = 550, d = 485, Mu = 395.8 kN·m, f'c = 28, fy = 350

| Quantity | Source (book) | Independent recomputation | Production output |
| :-- | :-- | :-- | :-- |
| Required steel | `As = 3056 mm²` from the displayed `rho = 0.0210` | `3065.6977 mm²` | `as_design_mm2 = 3065.697708033409` |
| Precision | `0.0210·300·485 = 3055.5 → 3056` | unrounded | unrounded; book and engine differ by 0.32 % |
| Book option 1 | 4Φ32 = 3217 mm² | clear spacing 24.00 mm vs limit 32.0 mm | **rejected**: `spacing = FAIL` (capacity PASS, phi*Mn = 410.562 kN·m) |
| Book option 2 | 3Φ36 = 3054 mm² | 3053.63 mm² **< As,design** | **not enumerated** — the arrangement provides less than the required area |
| Engine candidates | — | — | 11 enumerated, **0 compliant**; every rejection carries a reason (7 on spacing, 4 on the Clause 9-11-2-3 ductility limit, e.g. 3Φ40: spacing PASS, eps_t = 0.003623 < 0.005, phi*Mn = 412.269 kN·m — a *ductility* rejection, not a strength one) |
| Recommendation | — | — | none; the run now reports `CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE` |

#### Effect of the printed reinforcement-ratio rounding

| Case | Book (rounded ρ) | Engine (unrounded) | Does the rounding change candidate feasibility? |
| :-- | :-- | :-- | :-- |
| 5-5 | 1636 | 1635.9731 | No. Both lie between the same neighbouring candidate areas (1781.28 and 1635.97…). |
| 5-6 main | 2659 | 2661.1051 | No. Both are below 2827.43 (4Φ30) and above the next smaller area 2120.58. |
| 5-6 alt | 3056 | 3065.6977 | **No, but the margin is small.** 3Φ36 = 3053.63 is below *both* values, so it is excluded either way — but the gap is only 2.37 mm² (0.08 %) below the book's 3056. A rounding of the required area to 3050 would have admitted it. The exclusion is therefore correct but fragile, and the engine's own capacity check would still have rejected 3Φ36 on Clause 9-11-2-3 at d = 482 mm. |

### 4.4 The measured enumeration defect

Over a 6 720-design sweep (bw 200–600 mm, h 400–800 mm, Mu 80–600 kN·m,
f'c/fy 25/28/30/35 MPa with fy 350/400/500, cover 20/25/40/50 mm), comparing
the default bounds against an unbounded enumeration:

* **2 016 designs** where the default bounds hid *some* compliant
  arrangement;
* **1 design where the default bounds hid every compliant arrangement**:
  bw = 600, h = 400, Mu = 450 kN·m, f'c = 35, fy = 400 → the only
  arrangement satisfying every mandatory check is **9Φ25**
  (As = 4417.86 mm², 9 bars, candidate d = 337.5 mm, clear spacing
  34.38 mm against a 26.67 mm limit, eps_t = 0.005182, phi·Mn =
  458.044 kN·m ≥ Mu), which the default `max_bars = 8` excludes. The engine
  reported "no compliant candidate" with **no explanation**, although a
  compliant design existed.

`max_bars = 8` and `max_excess_ratio = 0.50` are **not** Mabhas 9
constraints, and the engine presented a bounded search as an exhaustive one.

---

## 5. Implementation Changes

All changes are justified by governance that already exists. **No ranking
outcome changed**, no mandatory check was weakened, and no policy was
invented.

| # | Change | Justification |
| :-- | :-- | :-- |
| **C1** | **The ranking key is now computed explicitly in the orchestration** (`_candidate_ranking_key`: uniform diameter, then area, then bar count, then group tuple) instead of being inherited from `rebar/catalog.py`'s incidental sort order. The selected arrangement is **unchanged** for every case tested. | "Deterministic" is not enough when the objective depends on another module's implementation detail. `docs/ENGINEERING_VALIDATION_RECOMMENDED_CANDIDATE_2026_10_13.md` §6.2 already flagged "the selection assumes the catalog's existing sort order is stable" as a limitation. The area is compared at 1e-6 mm² so that mathematically equal areas (2Φ36 = 8Φ18 = 2035.7520 mm²) are separated by the *documented* tie-break rather than by a floating-point representation error. |
| **C2** | **The selection is now explainable.** `DesignOrchestrationResult.selection_rationale` (new frozen dataclass) records the policy id, the objective text, the candidate-space size, the winner's area/excess/bar count/uniformity, the runner-up and the selection margin, and whether the decision came from the explicit tie-break. It is exposed in the JSON report (schema 1.2 → 1.3, additive) and in the text report. | The recommendation was deterministic but unexplainable: a consumer could not tell which objective produced it or how close the decision was. `CLAUDE.md` §Evidence-Based Execution requires observable, non-misleading reporting. |
| **C3** | **A bounded search that finds nothing is now disclosed.** When the compliant set is empty in design mode, the engine re-enumerates with each bound relaxed in turn and emits `CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE` (severity BLOCK) naming the binding bound and the arrangements that were **not evaluated**; the report carries the same caveat in its limitations. | The bounds are documented search limits, not engineering constraints. Reporting "no compliant candidate" without disclosing the bound presents a bounded search as exhaustive — the defect measured in §4.4. The bounds remain in force; the engine discloses rather than silently overrides them. |
| **C4** | **The selection-policy comment no longer mis-attributes the source.** It now states the objective in full, names the Mostofinejad passages it is based on, and states explicitly that the source does **not** present 7Φ18 and that the objective is a project-level default rather than a code rule. A stale duplicated copy of the old comment block was removed. | §4.2: the previous comment asserted a source claim the source does not support. `docs/DESIGN_RULES.md` §Source Integrity requires every engineering rule to have a traceable source. |
| **C5** | **The equal-area tie-break is documented as the trade-off it is** — fewer bars ⇒ larger diameter ⇒ *smaller* effective depth ⇒ *less* capacity margin, in exchange for construction ease — with the measured numbers (2Φ36 291.525 kN·m vs 8Φ18 298.121 kN·m at identical steel). | The previous code comment claimed the opposite direction. Documenting the real trade-off is what makes the tie-break a candidate for an approved specification instead of an accident. |

### Deliberately **not** changed

* The tie-breaker itself (the selected arrangement) — changing it would be
  inventing a policy, which `CLAUDE.md` forbids and the task's §4 forbids
  while the specification is incomplete.
* The enumeration bounds (`max_bars`, `max_excess_ratio`,
  `allow_mixed_two_sizes`, the diameter list) — these are documented
  caller-tunable defaults. C3 makes their effect visible; the values
  themselves are an approval decision (§6).
* Every mandatory check, `is_compliant`, `is_finalizable`,
  `anchorage_verified` and every rule status.

---

## 6. Proposed Ranking Hierarchy — FOR APPROVAL (not implemented)

The specification is incomplete, so the following is **presented for
approval** rather than applied. It separates *engineering constraints* (already
in force, not negotiable) from *project-level optimization preferences* (the
part that needs an owner's decision).

### 6.1 Tier 1 — engineering constraints (already enforced, unchanged)

| # | Constraint | Rule | Status |
| :-- | :-- | :-- | :-- |
| E1 | Longitudinal clear spacing ≥ max(25 mm, db,max, 4/3·d_agg) | BG-DETAIL-LONG-SPACING-001 (Clause 9-21-2-1-1) | gating |
| E2 | Concrete cover ≥ Table 9-4-6 value | BG-DETAIL-COVER-001 (Clause 9-4-9-4/5) | gating |
| E3 | phi·Mn ≥ Mu **and** eps_t ≥ eps_ty + 0.003 | BG-FLEX-RECT-SINGLY-001 (Clauses 9-8-1-4, 9-11-2-3) | gating, at the candidate's own d and As |
| E4 | Unrestrained longitudinal bar spacing ≤ 150 mm | BG-TRANS-RECT-TIE-001 (Clause 9-21-6-2-4-ب) | gating |
| E5 | As ≥ As,min at the candidate's own effective depth | BG-FLEX-MIN-001 (Clause 9-11-5-1) | **gap**: currently evaluated once at the *design* depth, not per candidate |
| E6 | Development length l_d computable | BG-DEV-LENGTH-TENSION-001 (Eq. 9-21-1) | recorded, blocked without typed inputs |
| E7 | Anchorage within the available embedment | — | unresolved; `anchorage_verified` is always `None` |

### 6.2 Tier 2 — constructibility and placement (project preference)

| # | Preference | Source basis |
| :-- | :-- | :-- |
| C1 | Prefer a **single bar diameter** | Example 5-5, printed p. 202: "it is better for ease of construction to use one bar diameter as much as possible" |
| C2 | Prefer the **fewest bars** for a given area | Every source selection: 2Φ25+1Φ30, 3Φ28, 4Φ30, 3Φ36, 4Φ32, 3Φ25, 4Φ32 |
| C3 | Prefer the **fewest layers** | Example 5-13 selects 8Φ32 explicitly "در دو ردیف" (in two rows); the catalog is single-layer only, so multi-layer is not currently representable |
| C4 | Prefer arrangements with **larger clear spacing** | the book's own check `a = 1/(n−1){b − 2(cover+stirrup) − n·db} ≥ max(25, db)` |
| C5 | Prefer **larger bar diameters** for anchorage robustness | l_d ∝ db (Eq. 9-21-1) — a larger bar develops in a shorter length |

### 6.3 Tier 3 — verified capacity at candidate-specific geometry (project preference)

| # | Preference | Note |
| :-- | :-- | :-- |
| V1 | Prefer the arrangement with the **largest capacity margin** (phi·Mn − Mu) | At equal area this favours *more, smaller* bars (larger d), the opposite of C2. This is the central unresolved trade-off. |

### 6.4 Tier 4 — the optimization objective (needs a decision)

Three candidate objectives, with the measured effect on the two worked
examples:

| Objective | Example 5-5 | Example 5-6 main | Example 5-6 alt |
| :-- | :-- | :-- | :-- |
| **(a) Minimum excess area only** | 2Φ25+1Φ30 (1688.61, excess 52.63) — *the book's own selection* | 4Φ30 (2827.43, excess 166.33) | none |
| **(b) Single diameter, then minimum excess** (current behaviour) | 7Φ18 (1781.28, excess 145.31) | 4Φ30 | none |
| **(c) Single diameter, then fewest bars, then minimum excess** | 3Φ28 (1847.26, 3 bars, excess 211.28) — *the book's "practical design"* | 4Φ30 (4 bars) — *the book's selection* | none |

**Observation.** Objective (a) reproduces the book's *selection* for
Example 5-5 but contradicts its stated constructability preference.
Objective (c) reproduces the book's *preferred practical design* for both
5-5 and 5-6 but discards the minimum-excess answer. Objective (b), the
current behaviour, reproduces neither — because it lets the excess-area
objective outrank the bar-count preference, which the source consistently
demonstrates.

### 6.5 Tier 5 — deterministic tie-breaking (already implemented)

1. uniform diameter, 2. area, 3. bar count, 4. group tuple — with the
   area compared at 1e-6 mm² so that equal-area arrangements are separated
   by the documented rule rather than by representation error.

### 6.6 What an approval would need to decide

1. **Which objective in §6.4 is the project's policy?** The recommendation
   is currently (b); the source supports (a) for the *selection* and (c) for
   the *practical arrangement*.
2. **Whether a mixed-diameter arrangement may be recommended.** The book's
   Example 5-5 *selection* is mixed; the engine excludes mixed arrangements
   by default (`allow_mixed_two_sizes=False`), so it can never propose the
   book's own answer. Note that a mixed arrangement also has no
   development-length evaluation in Phase B, which is a second reason to
   prefer uniform diameter.
3. **Whether the search bounds should change** (`max_bars = 8`,
   `max_excess_ratio = 0.50`), and whether the enumeration should be
   exhaustive by default.
4. **Where the approved policy is recorded.** `docs/DESIGN_RULES.md` already
   declares the `PROJECT_RULE` status for exactly this kind of non-code
   engineering policy, but it currently contains no such rule, and
   `CLAUDE.md` forbids inventing one without approval.

---

## 7. Verification

| Check | Command | Result |
| :-- | :-- | :-- |
| Focused: candidate selection | `python -m pytest tests/test_candidate_selection_policy.py` | **22 passed** in 0.29 s |
| Focused: orchestration | `python -m pytest tests/test_design_orchestration.py` | **203 passed** in 0.63 s |
| Focused: report | `python -m pytest tests/test_design_report.py` | **51 passed** in 0.20 s |
| Focused: snapshot | `python -m pytest tests/test_design_input_snapshot.py` | **passed** |
| Focused: Mostofinejad production path | `python -m pytest tests/test_mostofinejad_production_path.py` | **10 passed** in 0.09 s |
| Full suite | `python -m pytest` | **1464 passed** in 3.01 s (baseline 1442) |
| Strict typing | `python -m mypy --strict src` | **Success: no issues found in 29 source files** |

### Live measurements after the change (design mode)

| Case | Recommendation | Rationale |
| :-- | :-- | :-- |
| Example 5-5 | **7Φ18** (unchanged) | selected 7Φ18, excess 145.31, runner-up 3Φ28 (excess 211.28), margin 65.97 mm², tie-break = False |
| Example 5-6 main | **4Φ30** (unchanged) | selected 4Φ30, excess 166.33, runner-up 3Φ36 (excess 392.52), margin 226.19 mm² |
| Example 5-6 alt | none | `CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE` (BLOCK) — names the excluded arrangements |
| bw 600, h 400, Mu 450 kN·m | none (default bounds) | the diagnostic names **9Φ25**, the arrangement the bound hid |
| same, `max_bars=12` | **9Φ25** | the arrangement is found and recommended once the bound is relaxed |

---

## 8. Remaining Optimization-Policy Decisions

1. **The optimization objective** (§6.4) — (a), (b) or (c). Undecided; the
   engine keeps (b) until an owner approves a change.
2. **Whether a mixed-diameter arrangement may be recommended** — the
   book's Example 5-5 selection is mixed; the engine currently cannot
   propose it.
3. **Whether the enumeration should be exhaustive by default** and what the
   search bounds should be.
4. **Whether `BG-FLEX-MIN-001` should be evaluated per candidate** at the
   candidate's own effective depth (currently it is evaluated once, at the
   design depth, inside the As,design computation).
5. **Where the approved policy is recorded** — `docs/DESIGN_RULES.md`
   (`PROJECT_RULE`) and/or a new `OPTIMIZATION_SPEC.md`.

Unrelated but still open from the previous audit: the available-embedment
model that keeps `anchorage_verified` at `None` and `is_finalizable` at
`False` for every run.

---

## 9. Next Recommended Task

**Obtain an owner decision on the optimization objective (§6.4) and record it
as a `PROJECT_RULE` in `docs/DESIGN_RULES.md`** (or in a new
`OPTIMIZATION_SPEC.md`), stating explicitly that it is a project-level
engineering preference and not a Mabhas 9 requirement, with the Mostofinejad
passages it is based on. The implementation change is then a one-line change
to `_candidate_ranking_key` plus the corresponding test updates — the ranking
is now explicit and isolated for exactly that reason.

---

*All measurements in this document were produced by the commands shown; no
result is stated as expected rather than observed. No source page was
visually inspected in this session; the source evidence cited is the
repository's existing, already-verified record.*

---

## 10. Resolution — the governance gap is closed (added 2026-10-21)

*This section was appended after the sections above were written. Sections
1–9 are the original audit record and are left unchanged.*

**§9 asked for an owner decision on the optimization objective.** That
decision was taken and is recorded as the approved project rule
**`BG-PROJ-SEL-001`**:

| Artefact | Location |
| :-- | :-- |
| The policy (authority) | `docs/OPTIMIZATION_SPEC.md` (new) |
| `PROJECT_RULE` entry in the rule catalogue | `docs/DESIGN_RULES.md` §Project Rules |
| Implementation (single ranking location) | `src/beamgenius/engine/design_orchestration.py` → `_candidate_ranking_key` |
| Executable form | `tests/test_candidate_selection_approved_policy.py` (new) |

**The approved hierarchy** (lexicographic, applied only to arrangements that
pass every mandatory check): (1) smallest excess steel area, (2) fewest bars,
(3) largest candidate-specific capacity margin, (4) single bar diameter,
(5) fewest diameter groups then fewest layers, (6) the group tuple.

**Which of §6.4's objectives was chosen?** None of (a), (b) or (c) verbatim.
The approved hierarchy is material-economy-led with the construction-ease
rules as tie-breaks, and it is justified on engineering grounds rather than
by preference:

* **Objective (b) is superseded.** It made "single diameter" a *first*
  criterion, which is a categorical prohibition on a mixed arrangement in all
  but name. Under the approved policy a mixed arrangement with less excess
  steel ranks **before** a uniform one (rule 4 is a preference, applied when
  the engineering outcomes are otherwise comparable).
* **Objective (c) is rejected**, and §6.4's table is **inaccurate** about
  it. Measured on the current code: objective (c) ("single diameter, then
  fewest bars, then minimum excess") does **not** reproduce the book's
  practical design for Example 5-5 — 2Φ36 (2 bars, 2035.7520 mm²) is
  compliant and has fewer bars than 3Φ28, so (c) would select **2Φ36**;
  and for Example 5-6 main it would select **3Φ36** (3 bars, 3053.63 mm²),
  not the book's 4Φ30. The two arrangements the table reports for (c) are
  therefore not what (c) produces. (The table's row for objective (a) is
  correct: the minimum-excess arrangement of Example 5-5 is the book's
  2Φ25+1Φ30 = 1689 mm².)
* **The approved policy reproduces the source's own selection for Example
  5-6 main**: 4Φ30 = 2827.43 mm², excess 166.33 mm², d = 535.0 mm,
  φ·M_n = 423.589 kN·m. It is the minimum-excess compliant arrangement, and
  the source selects the same one.
* For **Example 5-5** the approved policy recommends **7Φ18** (1781.28 mm²,
  excess 145.31, d = 441.0 mm, φ·M_n = 263.599 kN·m), with the book's
  3Φ28 = 1847.26 mm² as the runner-up. The divergence from the book is
  stated and explained in `docs/OPTIMIZATION_SPEC.md` §6: 2Φ25+1Φ30 cannot
  be verified by the model (see below), and 3Φ28 carries 45 % more excess
  steel than 7Φ18.

**Mixed-diameter arrangements (§6.6 item 2).** The policy does not prohibit
them, but they remain **unavailable for recommendation** for a model-capability
reason, now enforced explicitly rather than incidentally: the verified
development-length evaluator `BG-DEV-LENGTH-TENSION-001` (Eq. 9-21-1) is
specified for a single bar diameter, so a mixed layout's anchorage cannot be
verified. The engine now *withholds* every compliant mixed-diameter
arrangement from the recommendation and discloses it
(`CANDIDATE_SELECTION_MIXED_DIAMETER_WITHHELD`, plus
`withheld_candidate_count` and `policy_first_choice_label` in the selection
rationale). The mixed clear-spacing derivation remains a conservative
approximation, and multi-layer arrangements remain unsupported — both are
documented in `docs/OPTIMIZATION_SPEC.md` §4.

> **Superseded 2026-10-21.** The paragraph above records the state of the
> tree **at the time of this audit** and is kept unedited as the audit
> record. The limitation it describes no longer holds: the layout-level
> development length now computes a mixed-diameter arrangement's development
> length, the clear-spacing derivation is exact for a mixed layer, and the
> diameter-specific withholding code `CANDIDATE_SELECTION_MIXED_DIAMETER_WITHHELD`
> was retired in favour of `CANDIDATE_SELECTION_LAYOUT_WITHHELD`, which is
> not emitted for a mixed arrangement. The **mixed-diameter search** is still
> an explicit opt-in (`allow_mixed_two_sizes=False`). See
> `docs/ENGINEERING_MIXED_DIAMETER_DEVELOPMENT_LENGTH_2026-10-21.md` and
> `docs/OPTIMIZATION_SPEC.md` §4.

**Search bounds (§6.6 item 3).** The defaults are **unchanged**
(`max_bars = 8`, `max_excess_ratio = 0.50`, `min_bars = 2`, the 13 standard
diameters): widening them silently would change established recommendations
and is an approval decision, not a side effect. What changed is the
*reporting*: the bounded-search diagnostic now states **all** the bounds the
search actually used (bar range, excess ratio, mixed-diameter flag, diameter
range and the required-area window) in addition to naming the binding bound
and the arrangements that were not evaluated. The **9Φ25** arrangement of
§4.4 is therefore disclosed as **outside the active default bounds** and is
found and recommended only when the bound is explicitly widened
(`max_bars=12`).

**BG-FLEX-MIN-001 per candidate (§6.6 item 4).** Still open: the minimum
reinforcement area is evaluated once, at the design depth, inside the
As,design computation, and not per candidate at the candidate's own
effective depth. Not addressed by this policy.

**Available-embedment model (§8, unrelated).** Still open:
`anchorage_verified` remains `None` and `is_finalizable` remains `False` for
every run.

**Where the approved policy is recorded (§6.6 item 5).** Both places named
in §6.4 are used: `docs/OPTIMIZATION_SPEC.md` is the authority and
`docs/DESIGN_RULES.md` carries the `PROJECT_RULE` entry that points to it.
`CLAUDE.md` and `AGENTS.md` were updated so that they no longer instruct an
agent to "report the governance gap" for the rebar-selection objective, while
still forbidding the invention of criteria outside the approved rule.

---

## 11. Second resolution — candidate-specific minimum steel and search completeness (added 2026-10-21)

*Sections 1–10 are the original audit record and are left unchanged.*

The two engineering gaps left open by §8 (items 3 and 4) were audited and
corrected. The policy `BG-PROJ-SEL-001` itself was **preserved**; the
correction is a narrowly scoped addition to its *mandatory gate*, plus a
reporting change.

### 11.1 `BG-FLEX-MIN-001` was not evaluated at the candidate's own depth

**Defect confirmed.** `As,min = max(0.25·sqrt(f'c)·bw·d/fy, 1.4·bw·d/fy)`
(Clauses 9-11-5-1-1 / 9-11-5-1-2) is **linear in d**. The floor was
evaluated **once**, inside the `As,design` computation, at the caller's
preliminary design depth, and was then frozen into the enumeration target;
the candidate loop verified spacing, cover, capacity and the rectangular-tie
spacing but **not** the floor. A candidate whose own effective depth is
deeper than the design depth therefore has a **larger** `As,min` at its own
depth, and the leanest arrangement could be recommended while providing less
than the minimum steel.

Measured over a 1 440-design sweep (b 250–600, h 450–700, f'c 25/28/30/35,
f_y 350/400, d = h−65 / h−80 / h−100 / h−45, M_u 5–150 kN·m) using the
**real verified evaluator** (so the Clause 9-11-5-1-3 waiver is applied
exactly as verified): **63 designs** produced a currently-compliant candidate
that fails the rule at its own depth, and in **all 63** the failing
arrangement was the one that had been **recommended**.

Representative case — b 250, h 450, d(design) 385, M_u 40 kN·m, f'c 30,
f_y 400: the recommendation was 3Φ12 (A_s 339.29 mm²) whose own effective
depth is 394 mm, where `As,min` = 344.75 mm² > 339.29 mm². The waiver did
not apply (4/3·A_s,req = 394.3 mm² > 339.29 mm²), so the strict comparison
governed. 2Φ16 (A_s 402.12 mm², d 392 mm, `As,min` 343.0 mm²) passes and is
now recommended.

**Correction.** The rule is now evaluated **per candidate**, on the
candidate's own geometry (the same candidate-specific geometry the capacity
check uses) and with the candidate's own provided steel area, and it
**gates** `is_compliant` — so a candidate that fails the minimum-steel floor
can never be recommended, even when its flexural capacity check passes. The
equation, the applicability conditions and the Clause 9-11-5-1-3 waiver are
applied **unchanged** by the same verified evaluator; the rule's own
effective-depth precedence (`domain/validation.resolve_effective_depth`)
already prefers the actual reinforcement geometry over an explicit
assumption, so this is the rule's intended behaviour rather than a new
interpretation. The same sweep after the correction: **0** designs.

The check is also reported per candidate
(`per_candidate_checks[].minimum_flexural_reinforcement`) and participates in
the check-mode verdict and in the finalization predicate. The report schema
moves 1.4 → 1.5 (additive).

### 11.2 The bounded search, audited against a broader search

| Finding | Count (864 representative designs) |
| :-- | --: |
| Default search finds nothing while a broader search (`max_bars=24`, `max_excess_ratio=1.00`) finds a compliant design | 2 (the 9Φ25 family) |
| Broader search finds additional compliant arrangements | 607 |
| **The recommendation changes** when the bounds are widened | **55** (8.2 % of the 674 runs with a recommendation) |
| The bar-count bound hides at least one compliant arrangement | 60 |

**Why:** the policy's primary criterion is the *minimum excess steel area*,
and a required area can be hit more precisely with more, smaller bars; the
bar-count bound therefore truncates the primary criterion systematically, in
the direction of more and smaller bars.

**Why the defaults were not widened:** the bound is not merely a performance
limit — it is also the constraint that keeps the recommendation a *buildable*
layout. Widening it would replace five-bar layouts with ten-bar layouts to
save about 2 % of steel, moving opposite to the construction-ease preference
the reference methodology demonstrates (Mostofinejad's selections use 2–4
bars; its only eight-bar selection, Example 5-13, is explicitly noted as
"in two rows"). Widening the default is an **owner decision**; the production
defaults are unchanged.

**Accuracy of the existing diagnostic:** for the 9Φ25 case the bound hid 31
arrangements, of which exactly **one** (9Φ25) is compliant; the rest fail
the clear-spacing rule and/or the Clause 9-11-2-3 ductility limit. The
diagnostic names arrangements that were *not evaluated* and never claims they
are feasible — accurate. The arrangement it names as hidden is confirmed
compliant when the bound is widened.

**Gap that was found and closed:** the disclosure fired only when the search
found **nothing**. A bounded search that *did* find a compliant candidate
could still have hidden an arrangement the policy's primary criterion would
have preferred, and nothing said so. The report now carries the number
(`selection_rationale.bounds_hidden_lower_excess_count`,
`bounds_hidden_lowest_area_mm2`, `bounds_hidden_examples`,
`bounds_probe_max_bars`; the same in the JSON report under
`selection_rationale.bounds_sensitivity`, in the text report and in the
limitations). The hidden arrangements are **not** evaluated against the other
mandatory checks, and the report says so.

### 11.3 Items of §8 that remain open

* **§8 item 3** (search bounds) — audited and quantified; the *values* remain
  an owner decision (§11.2).
* **§8 item 4** (`BG-FLEX-MIN-001` per candidate) — **closed** (§11.1).
* **§8 item 5** (where the policy is recorded) — closed in §10.
* **Available-embedment model** (`anchorage_verified` is `None`,
  `is_finalizable` is `False` for every run) — still open, unrelated.

---

## 12. Third resolution — search-bound governance and the finalization blockers (added 2026-10-21)

*Sections 1–11 are the original audit record and are left unchanged.*

### 12.1 The search-bound decision is now a recorded project decision

§5.1 of `docs/OPTIMIZATION_SPEC.md` measured the bound sensitivity (the
recommendation changes in 55 of 864 swept designs; two designs have a
compliant arrangement only outside the default bounds). §8 item 3 left the
*values* as an owner decision. That decision is now taken and recorded:

* **`max_bars = 8` is kept** as the default production search bound, with
  `min_bars = 2`, `max_excess_ratio = 0.50` and the 13 Iranian standard
  diameters 10–40 mm.
* The bound is a **project-level practical-search preference, not a code
  requirement**.
* The default search is **not** exhaustive and is never described as
  exhaustive.
* The bounded-search diagnostics are **preserved**, and an **explicitly
  requested broader diagnostic search** remains available through the
  documented `max_bars` / `max_excess_ratio` inputs.
* The production default and the ranking hierarchy P1–P6 are **unchanged**.

The trade-off it resolves is stated in full: the bound trades steel area
(the primary criterion is truncated by it, because a required area can be hit
more precisely with more, smaller bars) against bar count, congestion and
constructibility. The project resolves it in favour of **constructibility** —
a wider search would replace, for example, 5Φ20 in a 500 mm beam with
10Φ14, halving the clear spacing to save about 2 % of steel — and the
bound's effect on the recommendation is disclosed with every recommendation.

Recorded in `docs/OPTIMIZATION_SPEC.md` §5.3 and pointed to from
`docs/DESIGN_RULES.md` §Project Rules.

### 12.2 The finalization blockers: what was traced, and what was found

`is_finalizable` is False on every run. The trace through the rule registry,
the domain model, the orchestration, the report and the tests established
the following, with measurements.

**Anchorage and available embedment — not correctable, and the reason is
precise.** The engine already carries a registry-backed anchor record
(`beamgenius.engine.anchorage_mabhas9`), and all **7 of 7** enumerated
anchorage cases are blocked, each with its governing clause, PDF/printed page,
retained source-image evidence, the exact missing definition, the required
input and the required authority decision:

| Case | Datum status | Blocker |
| :-- | :-- | :-- |
| CONTINUED_AT_SUPPORT_FACE | minimum only | `DATUM_NOT_DEFINED` — Clauses 9-11-6-3-1/2 state only minimum continuations, never the physical length available for development |
| CONTINUED_AT_FLEXURAL_CUTOFF | **datum defined** | `PLACEMENT_INPUT_REQUIRED` — Clause 9-11-6-2-4 and rule BG-FLEX-EXT-001 are verified and executable; only the placement value is missing |
| CUTOFF_IN_TENSION_ZONE | minimum only | `GOVERNING_RULE_NOT_VERIFIED` — BG-CUTOFF-COND-PENDING is VERIFY_PENDING |
| AT_POINT_OF_INFLECTION | unresolved in print | `CLAUSE_UNRESOLVED_IN_PRINT` — Clause 9-11-6-3-3 prints opposite comparisons for the same requirement |
| PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE | minimum only | `DATUM_NOT_DEFINED` |
| STANDARD_HOOK | minimum only | `DATUM_NOT_DEFINED` |
| MECHANICAL_ANCHORAGE | minimum only | `DATUM_NOT_DEFINED` |

Consequence: **no `l_d <= L_available` comparison can be formed**, and
`anchorage_verified` must stay `None`. The model *can* be completed — but
only with an authority/model decision (which physical start and end points
define the available embedment at a support face) plus an explicit
placement input. **No default embedment length was fabricated and no
anchorage was marked verified.** The minimum additional evidence is stated
per case in the anchor record, and the anchor record is the citation the
report now uses.

**Transverse ties — the previous report's statement was inaccurate.** For a
non-seismic frame the block is **not** a verification problem: the general
tie rules `BG-TRANS-TIE-DIA-001` and `BG-TRANS-TIE-SPACING-001` are
**VERIFIED and executable**. What is missing is **placement input**:
`is_bundled`, the finalized tie diameter, the centre-to-centre spacing and
the clear spacing. Measured, with every one of those supplied, the verified
tie rules reach **PASS**. The *seismic* tie-spacing rules
(BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001 / -HIGH-001) are a separate
matter: they are VERIFY_PENDING because the source's "effective section
height" term is undefined by Mabhas 9, and they were **not** relabelled
verified. For a non-seismic frame they are not evaluated at all (the
dispatcher routes to the general rule), so they do not block that case.

**The one blocker no input can remove.** With `is_bundled`, the tie
diameter, the c-c and clear spacings, the longitudinal yield strength and
every development-length typed input supplied, the development length is
COMPUTED, the tie rules PASS, `shear_compliant` is True — and
`is_finalizable` is still **False**, for exactly one reason:
`anchorage_verified is None`.

### 12.3 What was implemented

* **A machine-readable finalization analysis.** The finalization gate is now
  a single function, `_finalization_blockers`, that records every blocking
  condition with its kind (FAILURE = a mandatory check was evaluated and
  failed; BLOCKED = it could not be evaluated to a verdict), its scope
  (DESIGN = the recommended arrangement and the beam-level checks;
  ENUMERATION = candidates the search rejected) and the rule or input that
  produced it. `is_finalizable` is derived from that list, so the flag and
  the reasons can never disagree. **The gate itself is unchanged** — the
  same conditions block, in the same way.
* **The report now states the reason.** The JSON report carries a top-level
  `finalization` record (`is_finalizable`, the aggregated blockers and the
  note that explains the two axes), and the text report lists the blockers.
  Report schema 1.5 → 1.6 (additive).
* **The four report states are now distinguished consistently** in design
  mode. `overall_status` was `NOT_EVALUATED` for *every* non-finalizable
  design, which conflated "nothing was evaluated" with "the design cannot be
  judged". It is now `PASS` (finalizable), `FAIL` (a mandatory check
  definitively failed), `UNVERIFIED_RULE_BLOCKED` (the design cannot be
  judged) or `NOT_EVALUATED` (nothing was evaluated). The `is_finalizable`
  value itself did not change: it is still False on every run.

### 12.4 Items of §8 that remain open

* **§8 item 3** (search-bound values) — **decided and recorded** (§12.1);
  the values are unchanged and the limitation is disclosed.
* **§8 item 4** (`BG-FLEX-MIN-001` per candidate) — closed in §11.1.
* **§8 item 5** (where the policy is recorded) — closed in §10.
* **Available-embedment model** — still open, and now the *only* blocker
  that no input can remove (§12.2). It needs an authority/model decision
  about the physical start and end points of the available embedment, plus a
  placement input, and it cannot be closed by an agent.
* **Seismic tie-spacing rules** (MEDIUM/HIGH) — still VERIFY_PENDING; the
  undefined "effective section height" term needs a source decision, and no
  Mabhas 9 clause-retrieval workstream was started for this task.

---

## 13. Fourth resolution — the anchorage model gap (added 2026-10-21)

*Sections 1–12 are the original audit record and are left unchanged.*

§12.2 left one blocker that no caller input could remove: the
available-embedment datum. This section records the investigation of that
blocker, the evidence it produced, and what was implemented.

### 13.1 Why a computed `l_d` is not a verified anchorage

`BG-DEV-LENGTH-TENSION-001` (Clause 9-21-3-1, Eq. 9-21-1) computes the
length in which a bar must be embedded **to develop its yield stress**. It
answers "how much length does this bar need". It does not answer "how much
length does this section actually offer", and it says nothing about **where**
the development is measured from or **where** the bar ends. A computed `l_d`
is therefore a *required* quantity; the anchorage determination is the
*comparison* `l_d ≤ L_available` against a **physically defined** available
length. The engine has no such comparison available for the governing case,
so `anchorage_verified` stays `None` — and the report now says so in those
words.

### 13.2 The physical datum, case by case

Every supported anchorage case was traced to the physical points that define
its measured length, and to the question "can the engine derive this point
from inputs it already has, or must the designer supply it?". The result is
now a machine-readable record (`anchorage_evidence_trace()`, reported as
`anchorage_evidence` in the JSON report, schema 1.7):

| Case | Clause (page) | Derivable from existing inputs | Requires explicit user/design input | Blocker |
| :-- | :-- | :-- | :-- | :-- |
| CONTINUED_AT_SUPPORT_FACE | 9-11-6-3-1/2 (p. 225/205) | the continued bar's `l_d`; the section of maximum positive moment | the bar length available inside the support; **the point from which development is measured (support face / axis / section of maximum bar stress — not defined by the clause)**; the bar-end position | `DATUM_NOT_DEFINED` |
| CONTINUED_AT_FLEXURAL_CUTOFF | 9-11-6-2-4 (p. 224/204) | the continued bar's `l_d` | the provided extension beyond the cutoff point; the cutoff point itself | `PLACEMENT_INPUT_REQUIRED` — **the only case whose datum and acceptance criterion are both established** |
| CUTOFF_IN_TENSION_ZONE | 9-11-6-2-5 (p. 224/204) | `V_c`, `phi*V_n`, the bar diameter, the transverse demand | `V_u` at the cutoff; the extending and required areas; the extra transverse reinforcement and `beta_b` | `GOVERNING_RULE_NOT_VERIFIED` (BG-CUTOFF-COND-PENDING) |
| AT_POINT_OF_INFLECTION | 9-11-6-3-3 (p. 225/205) | `M_n`, `V_u`, `l_a = max(d, 12 d_b)`, `d_b`, `d` | nothing for the inflection branch; the support branch needs the placement length from the support axis | `CLAUSE_UNRESOLVED_IN_PRINT` |
| PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE | 9-11-6-3-2 (p. 225/205) | the continued bar's `l_d` | as CONTINUED_AT_SUPPORT_FACE | `DATUM_NOT_DEFINED` |
| STANDARD_HOOK | 9-11-6-3-3 / 9-21-3-3 | the hooked `l_dh`, the hook geometry | the length available for the hooked anchorage | `DATUM_NOT_DEFINED` |
| MECHANICAL_ANCHORAGE | 9-21-3-5-1 | nothing (no embedment length exists) | approved test results and the design engineer's approval | `DATUM_NOT_DEFINED` |

### 13.3 The primary-methodology evidence check

The governing source for the engineering content is Dr. Davoud Mostofinejad,
*Reinforced Concrete Structures, Vol. 1*, so the question was put to the
material **already in the project's record**:

* the Mostofinejad engineering text in the record is the Chapter 5
  transcription set (18 files), the Chapter 5/7 OCR set (244 files) and the
  rendered source pages;
* a search of the 18 transcriptions for "development length", "anchorage",
  "anchor", "l_d", "cutoff", "cut off", "critical section", "embed" and
  "l_a" returns **no occurrence at all** — Chapter 5 is flexural design;
* a search of the 244 OCR files for the Persian development-length term
  returns **no occurrence**; the terms that do occur appear in the flexural
  and shear chapters in their flexural-design and shear-cut senses, not in
  an anchorage sense;
* the book's index lists an anchorage/detail chapter, but it has **not** been
  extracted, transcribed or visually verified in this project.

**Conclusion: the primary methodology cannot supply the missing datum from
the material already in the record.** Extracting and visually verifying the
book's anchorage chapter would be a new source-verification workstream (and
the task for this session excluded it); and even a verified Mostofinejad rule
would be an `ENGINEERING_REFERENCE` / `METHODOLOGY` rule, not the Mabhas 9
code determination the finalization gate requires. The gap therefore remains
an **authority decision**, not a missing transcription. The check is recorded
in the engine (`MOSTOFINEJAD_ANCHORAGE_EVIDENCE`) and reported with every
run.

### 13.4 What was implemented

1. **The candidate-specific development-length comparison** — the ONE case
   whose datum and acceptance criterion are both established (Clause
   9-11-6-2-4) is now applied to the arrangement the engine actually
   recommends: the arrangement's **own** verified `l_d`
   (BG-DEV-LENGTH-TENSION-001, Eq. 9-21-1) against the **caller-declared**
   available extension, in millimetres, reported per candidate
   (`flexural_extension_at_candidate_development_length`).

   It closes a real traceability gap: the beam-level step compares the
   caller's declared extension against a **caller-supplied** `l_d`, which may
   belong to a different bar than the recommended arrangement's own bars. The
   new step shows both numbers for the arrangement in question.

   It is a **reported finding, not a gate**: the clause governs the
   *continued* bars, and whether the continued bars are the arrangement's bars
   is an applicability condition the engine has no input for. It therefore
   never changes a candidate's compliance verdict, never verifies anchorage
   and never makes a design finalizable. It is absent — never PASS — when
   the caller declared no extension, or when the arrangement's own `l_d`
   could not be computed (mixed diameter, or the typed inputs the
   development-length evaluator requires are absent).

2. **The machine-readable anchorage evidence trace** in the report
   (`anchorage_evidence`): per case the governing clause and page, the
   physical start and end points, the derivable/user-supplied split, the
   blocker kind, and the minimum evidence or authority decision that would
   close it; plus the primary-methodology evidence check.

3. **The report now states the reason in plain words**: "A computed `l_d` is
   NOT proof of anchorage: it is the length required to develop the bar, and
   nothing in the record states how much of that length the section actually
   offers."

### 13.5 What was deliberately NOT done

* No default available embedment length was fabricated, and no embedment
  length was derived from `bw`, `h`, `d`, cover, support type or a presumed
  bar termination.
* `anchorage_verified` was **not** set to True, and `is_finalizable` remains
  False on every run.
* No unverified material was promoted: the Clause 9-11-6-3-3 print
  inconsistency stays unresolved, BG-CUTOFF-COND-PENDING stays
  VERIFY_PENDING, and the seismic tie-spacing rules stay VERIFY_PENDING.
* The candidate-specific minimum-steel gate, the candidate-selection policy
  BG-PROJ-SEL-001, the search-bound governance and the report's four-state
  status distinction are unchanged.
