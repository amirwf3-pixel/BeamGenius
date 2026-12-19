# Mixed-diameter longitudinal reinforcement — engineering basis and implementation record

**BeamGenius — V1 rectangular singly-reinforced beam design.**

**Branch:** `arena/b9cd291a-beamgenius` (HEAD at `ec4d1c4`)
**Date:** 2026-10-21
**Status:** IMPLEMENTED (capability delivered); the mixed-diameter *search* remains an explicit opt-in.

---

## 0. Summary

A longitudinal tension arrangement may contain **more than one bar diameter**.
Before 2026-10-21 the model could not verify such an arrangement: the
development-length evaluator `BG-DEV-LENGTH-TENSION-001` (Eq. 9-21-1) was
applied to a single bar diameter, and the clear-spacing derivation reported a
*conservative approximation* of a mixed layout's gap instead of the gap of
the layout actually being checked. Every compliant mixed arrangement was
therefore withheld from the recommendation, and the withholding was disclosed.

Both gaps are now closed, using **existing verified evidence only**:

| Gap | Before | After |
| :-- | :-- | :-- |
| Clear spacing of a mixed layer | conservative approximation (widest bar repeated for every bar) | **exact** for the modelled arrangement (actual bar widths) |
| Development length of a mixed layout | `UNVERIFIED_RULE_BLOCKED` (`SINGLE_DIAMETER_REQUIRED_PHASE_B`) | **computed**: the verified per-bar rule applied once per distinct diameter, combined as the largest per-diameter value |
| Confinement distance of a mixed layout | a per-bar bound that was **non-conservative** under the clause's group wording | **conservative, order-independent group bound** (`g/2 + d_min/2`); corrected 2026-10-21, see §1.3.1 |
| Model-capability gate | withheld every mixed arrangement | **implemented**: it withholds only the geometry the engine cannot model (a multi-layer layout); a compliant mixed arrangement is eligible for the recommendation |
| Bundled / multi-layer layout development length | evaluated through a single-bar, unbundled path (a number with no verified rule behind it) | **blocked** with a stable diagnostic code (`LAYOUT_BUNDLED_UNSUPPORTED`, `LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED`); corrected 2026-10-21 |
| Status of the recommendation | not stated | **stated** next to the recommended candidate (`FINAL` / `PROVISIONAL` / `NONE`); corrected 2026-10-21 |

**No new Mabhas 9 clause is invoked and no new registry entry is created.**
The per-diameter development length is the *existing* verified rule
`BG-DEV-LENGTH-TENSION-001`; only the composition of its per-diameter results
is new, and that composition is the code's own "take the larger value"
practice for different-diameter bars (Clauses 9-21-4-2 and 9-21-4-5-2, both
already registered and executable as `BG-DEV-LAP-TENSION-DIFFDIA-001` and
`BG-DEV-LAP-COMPRESSION-DIFFDIA-001`).

**Search bounds are unchanged.** `allow_mixed_two_sizes` remains `False` by
default; see §6.

---

## 1. The engineering basis

### 1.1 Eq. (9-21-1) is written for a bar, and for *the bars being developed*

**Source:** Mabhas 9 (1399, 5th ed.), Clause 9-21-3-2-1-الف and Eq. (9-21-1) —
**Printed p. 425 / PDF p. 445**. Evidence: `phase2f-source-442-472/p445-full-6x.png`
(inspected in this session).

The clause reads (translated): *"the development length of deformed bars and
deformed wires in tension, `l_d`, shall not be less than the following"*, and
gives

```
l_d = [ psi_t · psi_e · psi_s · psi_g / ( lambda · ((c_b + K_tr)/d_b) ) ]
      · [ 0.9 · f_y / sqrt(f'c) ] · d_b                                    (9-21-1)
```

Every quantity in the equation belongs to **the bar being developed**: `d_b`
and `psi_s` (0.8 for `d_b < 20 mm`, 1.0 otherwise, Table 9-21-3, Printed
p. 427 / PDF p. 447) and `c_b`.

The same page defines `c_b` (the sentence continues onto Printed p. 426 /
PDF p. 446 for the `K_tr` part): *"in this relation, `c_b` is the smallest
distance from the centre of the bar or wire **being developed** to the
nearest concrete surface, or **half the centre-to-centre distance of the bars
or wires being developed**"*.

Both formulations are **plural** and neither restricts a layout to a single
diameter. `c_b` is the confinement distance of *the bar being developed*, and
the half centre-to-centre distance is a property of *the bars being
developed*.

### 1.2 Mabhas 9 combines different-diameter requirements by the larger value

This is the code's own, already-verified practice:

| Clause | Form | Registry entry | Source |
| :-- | :-- | :-- | :-- |
| 9-21-4-2 (different-diameter tension lap splice) | `l_s >= max(l_d of the larger bar, l_st of the smaller bar)` | `BG-DEV-LAP-TENSION-DIFFDIA-001` (VERIFIED, executable) | Printed p. 438 / PDF p. 458 |
| 9-21-4-5-2 (different-diameter compression lap splice) | `l_sc >= max(l_dc of the larger bar, l_sc of the smaller bar)` | `BG-DEV-LAP-COMPRESSION-DIFFDIA-001` (VERIFIED, executable) | Printed p. 440 / PDF p. 460 |

Every bar of a tension group must be developed for the group's anchorage to
be adequate, so the **layout's** required development length is the **largest**
`l_d` among the diameters it contains. This is the same "take the larger
value" rule the code applies when different diameters have to be developed
together.

### 1.3 The confinement distance of a mixed layer

The verified definition is

```
c_b(d) = min( distance from the bar centre of diameter d to the nearest
             concrete surface,
             half the centre-to-centre distance of the bars being developed )
```

For a **uniform** layer the centre-to-centre distance is the same for every
adjacent pair, so the half distance is `(clear + d_b)/2` — exactly what the
verified per-bar evaluator computes.

For a **mixed** layer the centre-to-centre distance depends on the diameter of
the *neighbouring* bar, and the code does not state which bar a bar is
adjacent to (the bar order is a detailing decision, and the model does not
fix it). The clause's wording — "half the centre-to-centre distance of **the
bars or wires being developed**" — is a property of the *group*, not of one
bar.

**Modelling decision (conservative, order-independent group bound).** For a
single horizontal layer with equal clear gaps `g`, the centre-to-centre
distance of two adjacent bars of diameters `d_i` and `d_j` is

```
c_c(i, j) = g + d_i/2 + d_j/2
```

so the smallest such half-distance that can occur anywhere in the layout is
bounded below by the pair of two smallest bars, `d_i/2 + d_j/2 >= d_min`:

```
group half centre-to-centre distance = g/2 + d_min/2
```

This bound is **independent of the bar order** and it is a **lower** bound of
the true minimum, so using it can only *reduce* `c_b` and therefore only
*increase* `l_d` — the conservative direction. The concrete-surface limb stays
the **established per-bar rule** `cover + d/2`; the group's smallest
concrete-surface distance is `cover + d_min/2`, which the per-bar rule
already produces for the smallest bar. The conservative group bound for a bar
of diameter `d` is therefore

```
c_b(d) = min( cover + d/2 , g/2 + d_min/2 )                                (1)
```

and the *group* value — the smallest `c_b` that applies anywhere in the
layout — is attained at `d = d_min`.

The verified per-bar evaluator expresses its second limb as
`(clear_spacing_mm + d_b)/2`. Solving that for the group bound of (1),

```
(clear_equivalent(d) + d)/2 = g/2 + d_min/2   =>   clear_equivalent(d) = g + d_min - d   (2)
```

* for `d == d_min` this is exactly the layout's own gap (the uniform and the
  mixed formulations coincide);
* for `d > d_min` it is smaller than the gap — the conservative direction.

**This composition is a project composition, not a verbatim code equation.**
The source states `c_b` for *a bar*; it does not state `c_b` for a group of
different diameters, and it does not state the group bound of (1) or the
equivalent spacing of (2). Both are recorded here as the project's
conservative reading of the clause's plural wording, and they are recorded as
such in `docs/VERIFIED_RULES.md` (the traceability entry for the layout-level
development length).

**Representability.** `clear_equivalent(d) > 0` for every diameter of a
layout that satisfies the verified clear-spacing rule, because
Clause 9-21-2-1-1 requires `gap >= max(25, d_b,max, 4/3·d_agg) >= d_b,max`
and `d_b,max + d_min - d_b,max = d_min > 0`. A layout where the equivalent
spacing would not be positive is **blocked**
(`LAYOUT_EQUIVALENT_CLEAR_SPACING_NOT_POSITIVE`), never silently passed. In
the Example 5-5 mixed search this affects exactly three arrangements — all of
them arrangements whose clear spacing already violates Clause 9-21-2-1-1, and
therefore not compliant in any case.

**Known limitation of the encoding.** The synthetic input of (2) also
reaches the Table 9-21-3 `psi_e` classification of the verified evaluator
(the "epoxy tight" test compares the clear spacing with `6·d_b`). Because
`clear_equivalent <= g`, that classification can only become **more**
conservative (a larger `psi_e`, hence a larger `l_d`), never less.

### 1.3.1 Correction of 2026-10-21 (independent audit)

The first implementation of this composition used

```
half_c_c(d) = g/2 + (d + d_min)/4          (superseded)
clear_equivalent(d) = g + (d_min - d)/2    (superseded)
```

which is the half centre-to-centre distance of the bar of diameter `d`
**assuming it is adjacent to the smallest bar** — a *per-bar* reading. It is
conservative under that reading, but it is **not** conservative under the
clause's **group** reading: for every bar larger than `d_min` it reported a
half centre-to-centre distance *larger* than the group minimum, i.e. a
larger `c_b` and therefore a **smaller** `l_d` than the group bound allows.

The measured difference is **~17.1 %** in the `2Φ16 + 1Φ40` small-cover
case as tested, and up to **~21.4 %** at the smallest code-compliant gap of
the same layout. It is **zero** whenever the concrete-surface limb is the
binding one — for instance the Example 5-5 `2Φ25 + 1Φ30` arrangement, where
both formulations give the same `c_b` and the same `l_d`.

Measured through the production evaluator (f'c = 35 MPa, f_y = 400 MPa,
uncoated, normal-weight, not a top bar, K_tr = 0):

| Arrangement | gap | cover | superseded `l_d` | corrected `l_d` | change |
| :-- | --: | --: | --: | --: | --: |
| `2Φ16 + 1Φ40` (small cover) | 54.0 mm | 25 mm | 2374.7 mm | **2781.8 mm** | +17.14 % |
| `2Φ16 + 1Φ40` (min. compliant gap `d_b,max`) | 40.0 mm | 25 mm | 2863.6 mm | **3477.2 mm** | +21.43 % |
| `2Φ20 + 1Φ36` | 49.5 mm | 40 mm | 2035.2 mm | **2269.4 mm** | +11.51 % |
| `3Φ25 + 1Φ36` | 45.0 mm | 40 mm | 2089.1 mm | **2253.2 mm** | +7.86 % |
| Example 5-5 `4Φ20 + 1Φ22` | 49.5 mm | 40 mm | 835.5 mm | **847.5 mm** | +1.44 % |
| Example 5-5 `2Φ25 + 1Φ30` | 110.0 mm | 40 mm | 995.7 mm | **995.7 mm** | 0.00 % |

The superseded formula has been replaced by (1) and (2); the regression set
is `tests/test_layout_development_length_c_b_bound.py`, which recomputes the
bound and the resulting `l_d` independently.

**No recommendation changed.** The corrected `l_d` is larger wherever it
differs, and the development length is a *reported* quantity (it is not a
compliance gate for the candidate selection), so the recommended
arrangements of Example 5-5 and Example 5-6 are unchanged. What did change is
the value that the report now carries for the mixed layouts, and it now
carries the conservative one.

### 1.4 What the formulation does NOT need

No **additional material classification** is required:

* the steel grade, the concrete weight class, the coating class and the
  top-bar placement condition are properties of the **reinforcement set**, and
  the domain model carries exactly one set per section (`RebarMaterial`,
  `ConcreteMaterial`, `BeamGeometry.top_bar_placement`). Every diameter in a
  layout therefore shares them, and each is still a **REQUIRED, never
  assumed** input: a missing one blocks the step exactly as it blocks the
  uniform case;
* the per-diameter quantities that *do* vary (`d_b`, `psi_s`, the epoxy
  branch condition of `psi_e`, and `c_b`) are all derived from the diameter
  and the layout geometry by the existing verified evaluator.

---

## 2. The implementation

### 2.1 New module: `src/beamgenius/engine/development_length_layout_mabhas9.py`

`evaluate_layout_development_length(...)` composes the verified per-bar
evaluator over a layout:

* **uniform layout** → delegates to `evaluate_dev_length_tension` **unchanged**
  and returns its step unchanged. A single-diameter layout therefore produces
  exactly the same trace step, bit for bit, as before this change;
* **mixed layout** → calls the verified evaluator once per distinct diameter,
  each with that diameter's own equivalent clear spacing (the synthetic input
  that reproduces the conservative group bound of §1.3), and combines the
  results as the **largest** per-diameter value;
* **unsupported layout** (bars in more than one layer) → an explicit
  `UNVERIFIED_RULE_BLOCKED` step
  (`LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED`), because the clear-gap derivation
  used here is the single-layer derivation. The guard is applied **before**
  the uniform delegation, so a uniform multi-layer layout is blocked too;
* **unsupported layout** (the caller declares the layout to be a bundle) → an
  explicit `UNVERIFIED_RULE_BLOCKED` step (`LAYOUT_BUNDLED_UNSUPPORTED`),
  because the bundle equivalent diameter of Clause 9-21-5-6 and the bundle
  development-length multipliers of Clause 9-21-5-7 are not integrated here;
* **any missing required input** → the per-diameter evaluator blocks exactly
  as it does for a uniform layout, and the layout step inherits that outcome
  (fail-closed).

The returned step is a step of `BG-DEV-LENGTH-TENSION-001` (the rule that was
applied). Its `intermediate_values` carry the per-diameter development
lengths (`ld_diameter_<d>mm`), the conservative group bound
(`group_half_centre_to_centre_mm`), the per-diameter equivalent clear
spacings (`equivalent_clear_spacing_<d>mm`), the governing diameter and the
layout development length, so the composition is fully auditable:

```
{'number_of_distinct_diameters': 2.0,
 'smallest_diameter_mm': 25.0,
 'layout_clear_spacing_mm': 110.0,
 'group_half_centre_to_centre_mm': 67.5,
 'ld_diameter_25mm': 724.4179326244426,
 'equivalent_clear_spacing_25mm': 110.0,
 'ld_diameter_30mm': 995.7453764801432,
 'equivalent_clear_spacing_30mm': 105.0,
 'governing_diameter_mm': 30.0,
 'ld_layout_mm': 995.7453764801432}
```

### 2.2 Changed: the clear-spacing derivation (`design_orchestration.py`)

```
gap = (bw - 2*(clear_cover + stirrup_diameter) - sum(n_i * d_b,i)) / (n - 1)
```

The modelled arrangement is a single row of bars in one layer whose outermost
bars sit against the stirrups, with equal clear gaps between adjacent bars.
The derivation now uses the **actual** bar widths. For a uniform layout
`sum(n_i·d_b,i) = n·d_b`, so the expression is **identical** to the previous
one: **no uniform layout changed** (verified: the golden design values and
the golden report summary in `tests/test_design_input_snapshot.py` still pass
unchanged).

### 2.3 Changed: the model-capability gate

`design_orchestration._candidate_recommendation_block_reason` returns `None`
for a mixed arrangement. The gate itself is retained and is now
**implemented** rather than decorative: it withholds the arrangements whose
geometry the engine cannot model — a layout that spans more than one bar
layer, whose anchorage the single-layer development-length evaluation cannot
verify. It deliberately does **not** withhold an arrangement merely because
its development length is *unverified* (for instance because the caller
supplied no steel grade): such a gate would suppress every ordinary flexural
recommendation, because the development-length step is blocked whenever the
typed material classifications are absent. An arrangement that passes the
evaluated flexural-design checks but whose development length is blocked may
therefore remain a **provisional** flexural recommendation; the report states
that next to the recommendation, and `is_finalizable` stays `False`.

The withholding is disclosed
(`selection_rationale.withheld_candidate_count` / `withheld_candidate_labels`
/ `policy_first_choice_label`, and the per-candidate
`eligible_for_recommendation` / `recommendation_ineligibility_reason`).

**Corrected 2026-10-21 (independent audit).** Three defects in this area
were found and fixed:

1. The gate returned `None` **unconditionally**, while its docstring and the
   surrounding documentation claimed that it still withheld unsupported
   arrangements. It is now implemented (multi-layer geometry) and its
   docstring describes what it actually does.
2. `eligible_for_recommendation` was a function of the gate alone, so a
   candidate that **failed** a mandatory design check was still labelled
   eligible for the recommendation. The label now requires **both** that the
   arrangement satisfies every mandatory design check **and** that the model
   is able to verify it, and `recommendation_ineligibility_reason` names
   whichever fact fails.
3. `withheld_candidate_count` is only ever incremented for an arrangement
   that is **actually** withheld by the gate.

The withholding diagnostic code was generalised from
`CANDIDATE_SELECTION_MIXED_DIAMETER_WITHHELD` to
`CANDIDATE_SELECTION_LAYOUT_WITHHELD`, because it no longer refers to a
diameter-specific limitation. It is not emitted for a mixed arrangement
anymore.

---

## 3. Worked verification — Mostofinejad Example 5-5

**Inputs (Mostofinejad Vol. 1, printed pp. 201-202):** b = 400 mm,
h = 500 mm, d = 435 mm, M_u = 240 kN·m, f'c = 35 MPa, f_y = 400 MPa, clear
cover 40 mm, stirrup 10 mm, d_agg 20 mm.

**The source's own selection:** 2Φ25 + 1Φ30 = 1689 mm², with 3Φ28 =
1847 mm² offered as the uniform-diameter "practical design".

### 3.1 The source's arrangement, verified

| Quantity | Value | Derivation |
| :-- | :-- | :-- |
| Total steel area | 1688.6061 mm² | 2·π·25²/4 + π·30²/4 |
| Effective depth | 436.4535 mm | h − (cover + stirrup) − Σ(A_i·d_b,i/2)/ΣA_i |
| Clear gap | 110.0000 mm | (400 − 80 − 20 − 80)/2 |
| Spacing limit | 26.6667 mm | max(25, d_b,max = 30, 4/3·20) → PASS |
| a | 56.7599 mm | A_s·f_y/(α₀·f'c·b), α₀ = 0.85 |
| ε_t | 0.015455 | 0.003·(d − c)/c, c = a/β₁ = 70.9498 mm, β₁ = 0.80 |
| Regime | tension-controlled | ε_t ≥ ε_ty + 0.003 = 0.005 → φ = 0.90 |
| φ·M_n | 248.067 kN·m | ≥ M_u = 240 kN·m → PASS |
| A_s,min | 645.523 mm² | max(0.25·√f'c·b·d/f_y, 1.4·b·d/f_y) → PASS |
| Rect-tie unrestrained spacing | 110.0 mm ≤ 150 mm | n = 3 → ⌊(n−1)/2⌋·gap = 110 → PASS |
| l_d (layout) | 995.745 mm | Φ25 → 724.418 mm; Φ30 → 995.745 mm (governing) |

### 3.2 The layout development length, recomputed independently

For Φ30 with the equivalent clear spacing `110 + 25 − 30 = 105.0 mm` (the
conservative group bound of §1.3):

```
c_b = min(40 + 30/2, (105.0 + 30)/2) = min(55, 67.5) = 55 mm
confinement index = min(55/30, 2.5) = 1.83333
l_d = (1.0·1.0·1.0·1.0)/(1.0·1.83333) · (0.9·400/√35) · 30 = 995.745 mm
```

The binding limb here is the **concrete-surface** one (`cover + d_b/2 = 55`),
so this arrangement's `l_d` is the same under the corrected bound and under
the superseded one. For Φ25 the equivalent clear spacing is the layout's own
gap (110 mm) and `c_b = min(52.5, 67.5) = 52.5 mm` → `l_d = 724.418 mm`.

### 3.3 The recommendation before and after

| | Default search (uniform only) | Mixed search enabled (`allow_mixed_two_sizes=True`) |
| :-- | :-- | :-- |
| Recommended arrangement | **7Φ18** | **4Φ20 + 1Φ22** |
| Total steel area | 1781.2830 mm² | 1636.7698 mm² |
| Excess steel over A_s,req = 1635.9731 mm² | 145.3099 mm² | **0.7966 mm²** |
| Effective depth of the arrangement | 441.0 mm | 439.7678 mm |
| Clear gap | 29.000 mm | 49.500 mm |
| Spacing verdict | PASS (29.0 ≥ 26.667) | PASS (49.5 ≥ 26.667) |
| ε_t / regime | 0.014677 / TC | 0.016184 / TC |
| φ·M_n | 263.599 kN·m | 242.918 kN·m |
| Capacity margin | 23.599 kN·m (9.8 %) | 2.918 kN·m (1.2 %) |
| A_s,min at the arrangement's own d | 643.4 mm² (PASS) | 650.4 mm² (PASS) |
| Rect-tie verdict | PASS | PASS (99.0 mm ≤ 150) |
| Development-length verdict | BLOCKED (the typed material classifications were not supplied) | BLOCKED (same reason) |
| Runners-up | 3Φ28 (excess 211.28) | 2Φ12 + 2Φ30 (excess 3.94) |
| The source's own 2Φ25 + 1Φ30 | not enumerated | enumerated, **compliant**, excess 52.63 |

**Why the recommendation changed.** It changed because the mixed arrangement
carries **144.5 mm² less steel** (8.1 %) and still satisfies the demand and
**every** mandatory check at its **own** effective depth (φ·M_n = 242.92 kN·m
≥ 240 kN·m, ε_t ≥ ε_ty + 0.003, A_s ≥ A_s,min at d = 439.77 mm, clear gap
49.5 mm ≥ 26.67 mm, unrestrained-bar spacing 99.0 mm ≤ 150 mm) — not merely
because the candidate became eligible. The selection policy
`BG-PROJ-SEL-001` was **not** changed: criterion 1 (smallest excess steel
area) decides, and it is the criterion that was already approved.

**The cost of that change is disclosed by the policy itself**: the capacity
margin falls from 9.8 % to 1.2 %, because P1 (minimum excess steel area)
resolves the required area far more finely once two diameters are available.
`selection_rationale.selected_capacity_margin_nmm` and
`capacity_margin_given_up_nmm` report it.

---

## 4. Regression protection

`tests/test_mixed_diameter_design.py` (new, 42 tests) covers the supported
arrangement, the bar-area calculation, the area-weighted effective depth, the
exact clear spacing of the actual group geometry, the capacity at the
arrangement's own effective depth, the required material classifications and
the missing-input behaviour, the rejection of unsupported and non-compliant
candidates, the ranking/recommendation consistency, the Example 5-5
production path, and the regression protection of the single-diameter
examples 5-1, 5-2, 5-5 and 5-6.

**17 of the 42 new tests fail against the pre-2026-10-21 behaviour** (the
conservative gap derivation, the withheld mixed arrangement, and the blocked
mixed development length were temporarily restored to produce this count).

The existing capability-limitation assertions were updated — and only those:

| File | Change |
| :-- | :-- |
| `tests/test_candidate_selection_approved_policy.py` | `TestMixedDiameterArrangementsStayUnavailable` → `TestMixedDiameterArrangementsAreVerifiable`; the same gate / disclosure / margin-criterion substance, with the expected outcome inverted. |
| `tests/test_development_length_integration.py` | `TestMixedDiameterBlocked` → `TestMixedDiameterLayoutDevelopmentLength`; the mixed candidate's step is now `COMPUTED` and is the largest per-diameter value. |
| `tests/test_design_orchestration.py` | `test_check_mode_mixed_diameter_ld_blocked` → `test_check_mode_mixed_diameter_ld_is_not_blocked_by_the_diameter`; the step is blocked only for the missing typed inputs, never because of the diameters. |
| `tests/test_anchorage_evidence_and_candidate_extension.py` | `test_a_mixed_diameter_layout_yields_no_comparison` → `test_a_mixed_diameter_layout_yields_a_comparison`. |

No other existing assertion was changed or weakened: the golden design values,
the golden report summary, the Example 5-5 uniform recommendation, the
Example 5-6 main source selection and the bounded-search governance all pass
unchanged.

### 4.1 Regression protection added by the 2026-10-21 independent audit

Three new test files were added for the audit corrections. Each recomputes
its expectation from the geometry and from the Mabhas 9 equations; none of
them reads the implementation's own output back as its own expectation.

| File | Tests | Covers |
| :-- | --: | :-- |
| `tests/test_layout_development_length_c_b_bound.py` | 55 | the conservative group bound `g/2 + d_min/2`; the order-independence (every physical bar ordering); the equivalent-spacing algebra; the five required regression arrangements (`2Φ16 + 1Φ40` small cover, `2Φ20 + 1Φ36`, `3Φ25 + 1Φ36`, Example 5-5 `4Φ20 + 1Φ22`, Example 5-5 `2Φ25 + 1Φ30`); the per-grouped permutations; the unchanged uniform path; and the negative control that the superseded formula was non-conservative. |
| `tests/test_layout_development_length_unsupported_geometry.py` | 19 | the four unsupported combinations (bundled uniform, bundled mixed, multi-layer uniform, multi-layer mixed): blocked, with a stable diagnostic code and **no** numeric result; the supported single-layer cases preserved; the arrangement metadata reaching the evaluator from the orchestration. |
| `tests/test_candidate_eligibility_and_provisional_status.py` | 23 | the implemented model-capability gate; the eligibility label (compliant / non-compliant); the withheld count; the provisional status in the JSON and in the text report; the absence of a falsely emitted provisional development-length claim; the unchanged policy identifier and the unchanged opt-in default. |

The existing assertions that changed with the corrections, and only those:

| File | Change |
| :-- | :-- |
| `tests/test_mixed_diameter_design.py` | the equivalent-spacing expectation (`107.5` → `105.0` mm, the conservative group bound) and the per-diameter recomputation, which now derives the confinement distance **itself** instead of calling the implementation's helper. |
| `tests/test_candidate_selection_approved_policy.py` | the eligibility assertion: a mixed arrangement that fails a mandatory check is **not** eligible for the recommendation, and its ineligibility reason names the failing check. |
| `tests/test_anchorage_evidence_and_candidate_extension.py` | the mixed-layout comparison assertion: it now applies to the **compliant** mixed arrangements, and asserts that an arrangement whose layout is unresolvable is blocked and carries **no** comparison. |
| `tests/test_design_report.py`, `tests/test_design_input_snapshot.py`, `tests/test_search_bound_governance_and_finalization.py` | the report schema version `1.7` → `1.8` (the additive `recommendation_status` record). |

---

## 5. What is NOT supported

| Item | State |
| :-- | :-- |
| Multiple layers | Not supported by the **layout development length** for a layout of **any** diameter mix: a layout spanning more than one layer is blocked (`LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED`), both mixed and uniform. The guard is applied **before** the uniform delegation, so a uniform two-layer layout is no longer evaluated through a fictitious single-layer clear gap. The repository's other multi-layer paths (the longitudinal clear-spacing check, the rectangular-tie unrestrained-bar spacing check) are blocked independently. The catalog is single-layer only. |
| Bundled bars | Not supported by the **layout development length**: a layout the caller declares to be a bundle is blocked (`LAYOUT_BUNDLED_UNSUPPORTED`), both mixed and uniform. The equivalent-diameter treatment of Clause 9-21-5-6 is verified (`BG-DETAIL-BUNDLE-006`) and the bundle development-length multipliers of Clause 9-21-5-7 are verified (`BG-DETAIL-BUNDLE-007`), but neither is integrated into the layout evaluator, so a single-bar result would be misleading. The bundle rules are also blocked in the spacing and cover checks. |
| Different steel grades / coating classes within one layout | Not representable: the domain model carries one reinforcement set per section. A layout with two grades is outside the model, not silently approximated. |
| Anchorage within an available embedment length | Still unresolved: `anchorage_verified` remains `None` for every run and `is_finalizable` remains `False`. This is unchanged by the mixed-diameter work. The report now states the recommendation's **provisional** status explicitly, next to the recommended candidate, and names the unresolved conditions. |
| Bar order inside a mixed layer | Not fixed by the model. The confinement distance uses the order-independent conservative group bound of §1.3. |
| A mixed-group `c_b` as a source-defined equation | Not available. The source states `c_b` for a bar; the group bound of §1.3 is the project's conservative composition, recorded as such in `docs/VERIFIED_RULES.md`, and it is **not** presented as a verbatim code clause. |

---

## 6. Why the mixed-diameter search is still an explicit opt-in

`allow_mixed_two_sizes` remains **`False` by default**. The capability now
exists, but widening the default search is a **search-bound** decision that
`docs/OPTIMIZATION_SPEC.md` §5 reserves to the owner ("the defaults are not
widened silently"), and the task's own instruction for this work was not to
change search bounds.

The measured consequences of enabling it are recorded in
`docs/OPTIMIZATION_SPEC.md` §4.1. The decisive ones:

* **Example 5-6 main loses its agreement with the source.** The reference
  methodology's own selection for Example 5-6 main is 4Φ30 = 2827.43 mm²; with
  the mixed search enabled the policy selects 1Φ16 + 4Φ28 = 2664.07 mm².
  4Φ30 remains compliant but is ranked **19th of the 67 compliant
  candidates** in that run (and it is the **77th of the 470 enumerated
  candidates** — 0-based index 76 in the catalog enumeration order). The two
  numbers are different denominators and must not be conflated: *"rank 19"*
  is the position among the arrangements that pass every mandatory check,
  which is the population the policy actually ranks; *"76 / 77"* is the
  position in the raw enumeration, most of which is rejected by the
  mandatory checks and never ranked against the winner. (Corrected
  2026-10-21: the earlier "ranked 4th" statement in this file did not
  correspond to either population.)
* **The reserve becomes very thin.** The policy's primary criterion is the
  minimum excess steel area, and the mixed search resolves the required area
  far more finely: the Example 5-5 recommendation's capacity margin falls
  from 9.8 % to 1.2 %.
* **The search and the report grow by ~40×**: 11 → 433 candidates, 2.9 ms →
  156 ms per run.

That trade-off is an engineering decision about how much reserve a
*recommendation* should carry, and it belongs to the owner, not to a
capability change. The capability is fully available to any caller that opts
in: `run_design_orchestration(..., allow_mixed_two_sizes=True)`.

---

## 7. Files changed

| File | Effect |
| :-- | :-- |
| `src/beamgenius/engine/development_length_layout_mabhas9.py` | **NEW.** The layout-level development length: the verified per-bar rule applied once per distinct diameter, combined as the largest per-diameter value. **Corrected 2026-10-21:** the conservative mixed-group `c_b` bound, the multi-layer guard before the uniform delegation, the bundled-layout guard, and the bar-count layout description. |
| `src/beamgenius/engine/design_orchestration.py` | The clear-spacing derivation is now exact for a mixed layout; the development-length step is layout-level; the model-capability gate no longer withholds a mixed arrangement; the withholding diagnostic generalised. **Corrected 2026-10-21:** the arrangement metadata (`is_bundled`) is passed into the layout evaluator, the gate is implemented rather than decorative, and the `allow_mixed_two_sizes` default is documented correctly. |
| `src/beamgenius/report.py` | The withholding diagnostic code and the report wording follow the generalised gate. **Corrected 2026-10-21:** the `recommendation_status` record (schema 1.8) and the corrected eligibility label. |
| `src/beamgenius/engine/__init__.py` | The layout evaluator and its stable diagnostic constants are re-exported. |
| `tests/test_mixed_diameter_design.py` | **NEW.** 42 focused regression tests. |
| `tests/test_layout_development_length_c_b_bound.py` | **NEW (2026-10-21).** 55 tests for the conservative group bound. |
| `tests/test_layout_development_length_unsupported_geometry.py` | **NEW (2026-10-21).** 19 tests for the bundled / multi-layer guards. |
| `tests/test_candidate_eligibility_and_provisional_status.py` | **NEW (2026-10-21).** 22 tests for the gate, the eligibility label and the provisional status. |
| `tests/test_candidate_selection_approved_policy.py` | The capability-limitation class inverted. **Corrected 2026-10-21:** the eligibility assertion now requires compliance as well. |
| `tests/test_development_length_integration.py` | The capability-limitation class inverted. |
| `tests/test_design_orchestration.py` | The capability-limitation test inverted. |
| `tests/test_anchorage_evidence_and_candidate_extension.py` | The capability-limitation test inverted. **Corrected 2026-10-21:** the comparison assertion applies to the compliant mixed arrangements. |
| `docs/OPTIMIZATION_SPEC.md` | §4 rewritten: the mixed-diameter capability is supported; §4.1 records that the search stays an opt-in and why. **Corrected 2026-10-21:** the selection-policy limitations of §4.2. |
| `docs/DESIGN_RULES.md` | The project-rule statement M9 updated. |
| `docs/VERIFIED_RULES.md` | **Corrected 2026-10-21:** the traceability entry for the layout-level development length (the source-defined single-bar equation, the project-level maximum-over-diameters composition, the conservative mixed-group `c_b` bound, the unsupported geometry and the remaining limitations). |
| `docs/ENGINEERING_RELEASE_READINESS_BLOCKER_REGISTER_2026-10-21.md` | Item C7 closed. **Corrected 2026-10-21:** the retired diagnostic code reference and the test baseline. |
| `AGENTS.md` | The "do not recommend a mixed-diameter arrangement" instruction replaced by the new rule. |

---

## 8. Sources used (all pre-existing, all already verified)

| Source | Where | Status |
| :-- | :-- | :-- |
| Mabhas 9 Clause 9-21-3-2-1-الف, Eq. (9-21-1), the definition of `c_b` | Printed p. 425 / PDF p. 445 (`phase2f-source-442-472/p445-full-6x.png`, inspected in this session) | Verified rule `BG-DEV-LENGTH-TENSION-001` |
| Mabhas 9 Eq. (9-21-2), `K_tr`, the 2.5 confinement cap, the 300 mm floor | Printed p. 426 / PDF p. 446 (`phase2f-source-442-472/p446-full-6x.png`, inspected in this session) | Verified rule `BG-DEV-LENGTH-TENSION-001` |
| Mabhas 9 Table 9-21-3 (`psi_g`, `psi_e`, `psi_s`, `psi_t`) | Printed p. 427 / PDF p. 447 | Verified rule `BG-DEV-LENGTH-TENSION-001` |
| Mabhas 9 Clause 9-21-2-1-1 (clear spacing `>= max(25, d_b,max, 4/3·d_agg)`) | Printed p. 420 / PDF p. 440 | Verified rule `BG-DETAIL-LONG-SPACING-001` |
| Mabhas 9 Clause 9-21-4-2 (different-diameter tension lap: `max(...)`) | Printed p. 438 / PDF p. 458 | Verified rule `BG-DEV-LAP-TENSION-DIFFDIA-001` |
| Mabhas 9 Clause 9-21-4-5-2 (different-diameter compression lap: `max(...)`) | Printed p. 440 / PDF p. 460 | Verified rule `BG-DEV-LAP-COMPRESSION-DIFFDIA-001` |
| Mostofinejad Vol. 1 Example 5-5 (2Φ25 + 1Φ30 = 1689 mm²; 3Φ28 = 1847 mm²) | Printed pp. 201-202 | `docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md` |
| Mostofinejad Vol. 1 Examples 5-1, 5-2, 5-6 | Printed pp. 193, 194, 202-205 | `docs/MOSTOFINEJAD_EXAMPLE_5_1_SOURCE_VERIFICATION.md`, `docs/PHASE2G_H24_2_FLEXURAL_AS_VERIFICATION.md` |

**No new source page was retrieved and no OCR work was performed.** The two
Mabhas 9 pages that were re-read for this record (PDF p. 445 and p. 446) were
already in the repository's committed evidence scan.

---
