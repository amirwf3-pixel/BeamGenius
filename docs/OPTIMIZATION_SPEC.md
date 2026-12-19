# BeamGenius — Project Optimization Policy (Candidate Selection)

**Policy id:** `BG-PROJ-SEL-001`
**Status:** `PROJECT_RULE` — approved, in force
**Approved:** 2026-10-21
**Owner:** BeamGenius technical owner (project-level decision)
**Supersedes:** the unapproved `SINGLE_DIAMETER_MINIMUM_EXCESS` default that
`src/beamgenius/engine/design_orchestration.py` used before this document
existed (see `docs/ENGINEERING_CANDIDATE_SELECTION_AUDIT_2026-10-21.md`).

---

## 0. What this document is, and what it is not

| This document **is** | This document is **not** |
| :-- | :-- |
| A project-level **software-design decision** about how the engine ranks reinforcement arrangements that all pass the mandatory code checks. | A Mabhas 9 requirement. **No Mabhas 9 clause specifies a minimum bar count, a maximum excess area, a diameter preference, a capacity-margin preference or any comparable tie-breaker.** |
| A `PROJECT_RULE` in the vocabulary already declared by `docs/DESIGN_RULES.md` §Rule Status. | A universal rule of Dr. Mostofinejad, *Reinforced Concrete Structures, Volume 1*. The book demonstrates a *practice* in its worked examples; it does not state a general ranking objective, and the examples are not exhaustive (Example 5-5 does not even consider 7Φ18). |
| A statement of the **exact preference ordering**, which is a software-design decision and not a code requirement. | A claim that the arrangement it recommends is the cheapest, the best, or the only possible design. |
| A statement of the **mandatory engineering constraints** that the ranking is not allowed to relax. | An authorization to weaken, skip or reinterpret any verified engineering check. |

The primary methodology reference for the *engineering* content is Dr. Davoud
Mostofinejad, *Reinforced Concrete Structures, Volume 1* (worked Examples 5-5
and 5-6, with the source transcriptions in
`references/mostofinejad/…/فصل 5/transcriptions/5-5.txt` and `5-6.txt` and
the visual verifications in `docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md`
and `docs/MOSTOFINEJAD_EXAMPLE_5_6_SOURCE_VERIFICATION.md`). Mabhas 9
governs every mandatory check and every conflict. No new Mabhas 9 clause
retrieval was performed for this policy.

---

## 1. Mandatory constraints (engineering — not negotiable, not negotiable by this policy)

These are enforced by the engine as **gates**. A candidate that fails any of
them is excluded from the ranking and is never recommended. The ranking has
no authority to relax, re-interpret or "trade off" any of them.

| # | Constraint | Rule | Where it is enforced |
| :-- | :-- | :-- | :-- |
| **M1** | Longitudinal clear spacing ≥ max(25 mm, d_b,max, 4/3·d_agg) | `BG-DETAIL-LONG-SPACING-001` (Clause 9-21-2-1-1) | `detailing_spacing_mabhas9.evaluate_longitudinal_bar_clear_spacing` |
| **M2** | Concrete cover ≥ the Table 9-4-6 value for the exposure / member / reinforcement class | `BG-DETAIL-COVER-001` (Clause 9-4-9-4/5) | `detailing_spacing_mabhas9.evaluate_beam_cover` |
| **M3** | φ·M_n ≥ M_u **and** ε_t ≥ ε_ty + 0.003 (tension-controlled ductility limit) | `BG-FLEX-RECT-SINGLY-001` (Clauses 9-8-1-4, 9-11-2-3) | `flexure_mabhas9.evaluate_mabhas9_flexural_capacity` |
| **M4** | **Minimum flexural reinforcement** A_s,provided ≥ A_s,min at the **candidate's own effective depth** (waiver: A_s,provided ≥ 4/3·A_s,req ⇒ EXEMPT) | `BG-FLEX-MIN-001` (Clauses 9-11-5-1-1 / 9-11-5-1-2, waiver 9-11-5-1-3) | `flexure_mabhas9.evaluate_minimum_flexural_reinforcement` |
| **M5** | Unrestrained longitudinal bar spacing ≤ 150 mm | `BG-TRANS-RECT-TIE-001` (Clause 9-21-6-2-4-ب) | `transverse_reinforcement_mabhas9.evaluate_rect_tie_unrestrained_spacing` |
| **M6** | The forward capacity verification uses the **candidate-specific effective depth** and the **actual provided steel area** of that candidate — never the caller's assumed design depth and never As,design | M3 applies at the candidate's own geometry | `design_orchestration._make_candidate_geometry` (forces `d_effective_mm=None` so the capacity evaluator resolves d from the candidate's own bar geometry) |
| **M7** | A candidate that fails a mandatory check is never recommended, whatever its ranking | M1–M5 | `design_orchestration` (compliance classification precedes the ranking) |
| **M8** | A bounded search is never presented as an exhaustive one; a search that finds nothing reports the bounds it used | — | `design_orchestration._bounded_enumeration_report` → `CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE` |
| **M9** | An arrangement whose **geometry** the model cannot model is not recommended. Currently that is exactly one case: a **multi-layer** layout (the layout development length is verified for a single horizontal layer only). A **mixed-diameter** layout is **NOT** withheld: it is evaluated, and any unresolved finalization condition makes the recommendation `PROVISIONAL` rather than `FINAL`. | see §4 and §4.3 | `design_orchestration._candidate_recommendation_block_reason` (exposed as `candidate_recommendation_ineligibility_reason`) |

M1–M5 are verified Mabhas 9 code rules and are recorded in
`docs/VERIFIED_RULES.md`. M6–M9 are governance constraints on how the engine
uses them; they add no engineering rule.

> **Corrected 2026-10-23.** M9 previously read "An arrangement whose anchorage
> the model cannot verify (currently: any mixed-diameter layout) is not
> recommended". That wording is stale and contradicted the implementation in
> two ways: (a) the layout-level development length evaluates a mixed-diameter
> layout, so a mixed arrangement is not withheld; and (b) what the gate
> actually withholds is the *geometry the engine cannot model*, not an
> arrangement whose development length happens to be unresolved — withholding
> on that basis would suppress every ordinary flexural recommendation whose
> typed material classifications were not supplied. The approved ranking
> algorithm (`BG-PROJ-SEL-001`), its ordering, the search bounds and the
> `allow_mixed_two_sizes=False` default are **unchanged** by this correction;
> only the description of the gate is corrected. See §4.3 for the reachability
> of the one case the gate withholds.

### 1.1 The minimum-steel floor is a property of the provided section

`BG-FLEX-MIN-001` reads

```
As,min = max(0.25 * sqrt(f'c) * bw * d / fy,  1.4 * bw * d / fy)      (Clauses 9-11-5-1-1 / 9-11-5-1-2)
```

and **As,min is linear in d**. The floor is therefore a property of the
section that is actually built, not of a preliminary design assumption: a
candidate whose own effective depth is deeper than the design depth (a
smaller bar diameter, hence a tension centroid further from the compression
face) has a **larger** As,min at its own depth.

*Before the 2026-10-21 audit* the floor was evaluated **once**, inside the
As,design computation, at the caller's design depth, and was frozen into the
enumeration target. The candidate loop verified spacing, cover, capacity and
the rectangular-tie spacing but not the floor, so the leanest arrangement
could be recommended while providing less than the minimum steel required at
its own depth. Measured over a 1 440-design sweep: **63 designs** produced a
recommended arrangement that failed the rule at its own depth, and in **all
63** the failing arrangement was the one that had been recommended.

*Now* the rule is evaluated **per candidate**, on the candidate's own
geometry and with the candidate's own provided steel area, and it **gates**
the recommendation (M4/M7). The equation, the applicability conditions
(fy ≤ 550 MPa, the flanged flange-in-tension block) and the Clause
9-11-5-1-3 waiver are applied **unchanged** — the same verified evaluator
decides, including the waiver, which the rule itself reports as `EXEMPT` when
the provided steel is at least one third greater than the reinforcement
required by analysis. The verified rule's own effective-depth precedence
already prefers the *actual* reinforcement geometry over an explicit
assumption (`domain/validation.resolve_effective_depth`), so evaluating the
rule on the candidate's own bar groups is the rule's intended behaviour, not
a new interpretation.

The same sweep after the correction: **0** designs in which a compliant
arrangement fails the rule at its own depth.


---

## 2. Selection preferences (project-level — the approved hierarchy)

Applied **only** to the candidates that pass M1–M5 and M9. The hierarchy is
**lexicographic**: the first criterion that separates two candidates decides
between them, and the later criteria are never consulted. No weighted score
with undocumented weights is used.

| # | Criterion | Direction | Why (rationale) |
| :-- | :-- | :-- | :-- |
| **P1** | Steel-area **excess** over the required area | ascending (least excess first) | The least steel that satisfies the same demand and the same verified checks. This is the *material* criterion. It is **not** a monetary-cost criterion: no cost model exists in this project, so no cost claim is made (§3). |
| **P2** | **Bar count** | ascending (fewest bars first) | Constructibility: fewer bars to place, fewer bars for the transverse reinforcement to restrain, less congestion in the layer. |
| **P3** | **Candidate-specific capacity margin** (φ·M_n − M_u, with φ·M_n evaluated at the candidate's own effective depth and its own provided steel area) | descending (largest margin first) | Prefer verified reserve over a bare pass. It is the only criterion that reads a candidate-specific *computed* quantity other than the area. |
| **P4** | **Single bar diameter** | 0 for one diameter, 1 for a mixed arrangement | Ease of construction: a single diameter is easier to order, cut and place. Mostofinejad Example 5-5, printed p. 202: *"it is better for ease of construction to use one bar diameter as much as possible. Therefore one can also use the option 3Φ28 = 1847 mm² as a practical design."* This is a **preference applied when the engineering outcomes above are otherwise comparable** — it is **not** a categorical prohibition on mixed diameters. |
| **P5** | **Layout complexity** | fewest diameter groups, then fewest layers | Simpler fabrication and simpler placing. |
| **P6** | **Deterministic tie-break** | the group tuple `(d_b, n)` per group | Full reproducibility: no decision may depend on an incidental enumeration order. |

The single, explicit and testable implementation of this hierarchy is
`_candidate_ranking_key` in
`src/beamgenius/engine/design_orchestration.py`. The catalog's own sort order
is **not** the source of the policy.

### 2.1 Why this order and not another

The two obvious alternatives were rejected for reasons that are engineering
reasons, not preferences:

* **"Fewest bars first"** would recommend 2Φ36 for Example 5-5 — two bars in
  a 400 mm wide beam, i.e. 228 mm clear spacing and no unrestrained-bar
  subject at all. A bar count is a constructibility measure, not a
  sufficient design objective; it cannot lead.
* **"Largest capacity margin first"** would systematically select the
  **most over-reinforced** arrangement in the search window, because φ·M_n
  grows monotonically with A_s in the tension-controlled branch. A margin
  that leads is a licence to waste steel; it cannot lead.
* **Material economy first** (P1) is the criterion that the reference
  practice demonstrates: the arrangement selected in both worked examples is
  the one whose provided area is closest to the required area
  (Example 5-5: 2Φ25+1Φ30 = 1689 mm² against A_s = 1636 mm²; Example 5-6
  main: 4Φ30 = 2827 mm² against A_s = 2659 mm²).

### 2.2 The trade-off the hierarchy resolves

**At equal steel area, P2 (fewer bars) wins, and the verified capacity
margin is traded away.** The mechanism is geometric and unavoidable: at equal
steel area, fewer bars means a larger bar diameter, which places the tension
centroid further from the compression face, which gives a **smaller** effective
depth, a smaller lever arm and therefore a **smaller** verified capacity.

Measured pair (Example 5-5's section, b = 400, h = 500, cover 40 mm, stirrup
10 mm, f'c = 35 MPa, f_y = 400 MPa) — both arrangements provide
2035.7520 mm² and both pass the forward capacity check at their own depth:

| Arrangement | bars | d (mm) | φ·M_n (kN·m) | margin over M_u = 240 kN·m |
| :-- | --: | --: | --: | --: |
| 2Φ36 | 2 | 432.0 | 291.525 | +51.525 |
| 8Φ18 | 8 | 441.0 | 298.121 | +58.121 |

The policy prefers **2Φ36**: 6 fewer bars to place and to restrain, at the
price of 2.3 % of the verified capacity margin. The trade **never affects
compliance** — both arrangements have already passed M3 at their own
effective depth — and the margin difference is reported
(`selection_rationale.capacity_margin_given_up_nmm`, and the runner-up's
margin beside it), so the cost of the trade is always visible in the report.
(That field is the *runner-up minus winner* margin: when the two
arrangements carry the same steel area it is exactly the price of the
fewer-bars rule; when they differ in steel area it simply reflects the
different amounts of steel and is not the cost of any particular rule.)

**At equal steel area *and* equal bar count, P3 (the candidate-specific
capacity margin) decides.** Example: 1Φ10+1Φ28 and 1Φ20+1Φ22 both provide
694.2936 mm² with two bars, but their area-weighted tension centroids sit at
different heights, so their effective depths differ and so do their verified
capacities. This is the only place where a candidate-specific *computed*
quantity influences the outcome, and it is exercised by the test suite.

**At equal steel area, equal bar count and equal margin, P4 decides** — that
is, a single diameter is preferred over a mixed arrangement with the same
outcome.

---

## 3. What the policy explicitly does **not** claim

* It does **not** optimise monetary cost. No cost model (unit prices,
  fabrication rates, placement labour) exists in this project, so the
  policy ranks by *steel area* and claims nothing about cost.
* It does **not** claim that the recommended arrangement is constructible.
  `constructability_verified` remains permanently `False` on every catalog
  candidate; the policy ranks *engineering outcomes*, not buildability in the
  field.
* It does **not** replace the designer. The report exposes the whole
  compliant set, the winner, the runner-up and the search bounds, and the
  final reinforcement decision remains the designer's.
* It does **not** claim to be exhaustive. The candidate space is bounded
  (§5).
* It does **not** weaken, replace or reinterpret any verified Mabhas 9 rule.
  Where the policy and a code rule appear to conflict, **Mabhas 9 governs**
  and the policy yields.

---

## 4. Mixed-diameter arrangements — supported (2026-10-21)

**The policy does not prohibit mixed-diameter arrangements.** P4 treats a
single diameter as a *preference* applied when the engineering outcomes are
otherwise comparable, and a mixed arrangement with less excess steel than a
uniform one ranks **before** it (this is exercised by the test suite).

**A mixed-diameter arrangement is now fully verifiable and may be
recommended.** The limitation that used to withhold every mixed arrangement
has been removed (2026-10-21):

| Aspect | State in the model | Verdict |
| :-- | :-- | :-- |
| Bar count and diameter groups | Representable: `RebarGroup` carries a diameter and a count; the catalog enumerates two-diameter groups. | Supported |
| Candidate steel area | `Σ n_i·π·d_b,i²/4`. | Supported |
| Effective depth | The area-weighted centroid of the groups is resolved from cover + stirrup + bar geometry (`domain/validation.resolve_effective_depth`). Each group's centroid is at **its own** bar radius above the layer base, so a mixed layout's centroid is genuinely area-weighted. | Supported |
| Clear spacing | `_compute_clear_horizontal_spacing_mm` derives the gap of the modelled single-layer arrangement as `(bw - 2*(cover + stirrup) - sum(n_i*d_b,i)) / (n - 1)`. It uses the **actual** bar widths, so it is **exact** for the modelled arrangement. For a uniform layout the sum reduces to `n*d_b`, so **no uniform layout changed**. | Supported, exact |
| Layer spacing / multiple layers | The catalog is single-layer only; the checks refuse a multi-layer layout explicitly. The **layout development length** refuses a multi-layer layout explicitly as well (`LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED`) — for a layout of **any** diameter mix, uniform included, because the confinement-distance derivation is the single-layer one. | Not supported |
| **Development length / anchorage** | `engine/development_length_layout_mabhas9` applies the verified per-bar rule `BG-DEV-LENGTH-TENSION-001` (Eq. 9-21-1) **once per distinct diameter** and combines the results as the **largest** per-diameter value - the combination Mabhas 9 itself applies to different-diameter bars in Clauses 9-21-4-2 and 9-21-4-5-2. The confinement distance of the mixed layout uses a **conservative, order-independent group bound** for `c_b`, which is a project composition and is recorded as such in `docs/VERIFIED_RULES.md`. | **Supported** (single layer, unbundled) |
| **Bundled layout development length** | A layout the caller declares to be a bundle is **blocked** (`LAYOUT_BUNDLED_UNSUPPORTED`): the bundle equivalent diameter of Clause 9-21-5-6 and the bundle development-length multipliers of Clause 9-21-5-7 are verified but not integrated into the layout evaluator, so a single-bar result would be misleading. | Not supported |

The engineering basis for the development-length composition, the derivation
of the per-diameter confinement distance, and the measured consequences are
recorded in
`docs/ENGINEERING_MIXED_DIAMETER_DEVELOPMENT_LENGTH_2026-10-21.md`.

The withholding machinery is retained and still discloses whatever the gate
withholds:

* `CANDIDATE_SELECTION_LAYOUT_WITHHELD` (severity WARNING) names the
  withheld arrangements and the reason (it is no longer emitted for a mixed
  arrangement; the gate above is retained for any other configuration the
  model cannot verify);
* `selection_rationale.withheld_candidate_count` /
  `selection_rationale.withheld_candidate_labels` report the count and the
  labels (both are now zero for a mixed-diameter search);
* `selection_rationale.policy_first_choice_label` reports the arrangement the
  policy ranked first, so a reader can see when the policy's own first choice
  was withheld;
* every per-candidate report entry carries `eligible_for_recommendation` and
  `recommendation_ineligibility_reason`.

### 4.1 The mixed-diameter search is still an explicit opt-in

`allow_mixed_two_sizes` **remains `False` by default**. The capability now
exists, but enabling the mixed search in the production default is a
*search-bound* decision that section 5 of this document reserves to the owner,
and it is **not** taken here.

The measured consequence of enabling it (Example 5-5, b = 400, h = 500,
d = 435, M_u = 240 kN.m, f'c = 35 MPa, f_y = 400 MPa):

| | Default search (uniform only) | Mixed search enabled |
| :-- | :-- | :-- |
| Recommended arrangement | 7Φ18 = 1781.28 mm² | 4Φ20 + 1Φ22 = 1636.77 mm² |
| Excess steel over A_s,req | 145.31 mm² | **0.80 mm²** |
| Effective depth of the arrangement | 441.0 mm | 439.77 mm |
| phi*Mn | 263.60 kN·m | 242.92 kN·m (margin 2.92 kN·m = 1.2 %) |
| Candidates enumerated | 11 | 433 |
| Run time (measured, same machine) | 2.9 ms | 156 ms |
| Example 5-6 main recommendation | 4Φ30 = 2827.43 mm² (the source's own selection) | 1Φ16 + 4Φ28 = 2664.07 mm² (**the source's selection is lost**) |

The reason the default is *not* changed is the same reason section 5.1 of
this document already records for `max_bars`: **P1 is the minimum excess
steel area, and the mixed search resolves that area far more finely**, so
enabling it replaces the reference methodology's few-bar layouts with
two-diameter layouts that carry almost no reserve (1.2 % capacity margin in
Example 5-5) and it costs the Example 5-6 main case its agreement with
Mostofinejad's own selection of 4Φ30. That is an owner decision about the
engineering trade-off, not a side effect of a capability change.

The capability is fully available to any caller that opts in:
`run_design_orchestration(..., allow_mixed_two_sizes=True)`. The choice is
recorded in the immutable input snapshot
(`inputs.input_origin("allow_mixed_two_sizes")`).

### 4.2 What the mixed search costs the recommendation (measured, 2026-10-21)

**The policy is not changed by this section.** `BG-PROJ-SEL-001` is unchanged,
no numerical reserve threshold is introduced, and the ranking order is
unchanged. What follows is a measurement of the *consequences* of the
approved policy, so that the owner who decides whether to widen the default
search decides on evidence.

**Reproduce with** (Example 5-5: b = 400 mm, h = 500 mm, d = 435 mm,
M_u = 240 kN·m, f'c = 35 MPa, f_y = 400 MPa, 40 mm cover, 10 mm stirrup,
d_agg = 20 mm; Example 5-6 main: b = 350 mm, h = 600 mm, d = 535 mm,
M_u = 401.6 kN·m, f'c = 28 MPa, f_y = 350 MPa):

```python
run_design_orchestration(..., allow_mixed_two_sizes=False)   # default
run_design_orchestration(..., allow_mixed_two_sizes=True)    # opt-in
```

#### (a) The mixed search selects a candidate with a far smaller capacity reserve

| Case | Search | Recommended | Excess (mm²) | φ·M_n (kN·m) | Capacity margin (kN·m) | Margin % of M_u |
| :-- | :-- | :-- | --: | --: | --: | --: |
| Example 5-5 | uniform (default) | 7Φ18 | 145.31 | 263.60 | **23.599** | 9.8 % |
| Example 5-5 | mixed | 4Φ20 + 1Φ22 | 0.80 | 242.92 | **2.918** | 1.2 % |
| Example 5-6 main | uniform (default) | 4Φ30 | 166.33 | 423.59 | **21.989** | 5.5 % |
| Example 5-6 main | mixed | 1Φ16 + 4Φ28 | 2.97 | 403.21 | **1.614** | 0.4 % |

The mixed search resolves the required area far more finely, so the
minimum-excess criterion lands on an arrangement that is *just* big enough.
The verified reserve of the recommendation drops by roughly an order of
magnitude in both examples. **The recommendation is still compliant** — the
capacity check is performed at the arrangement's own effective depth and
passes — but it carries very little margin for anything the model does not
compute (support-face anchorage, bar cut-off, the shear interaction, the
construction tolerances).

#### (b) `capacity_margin_given_up_nmm` and its sign

The field is the **runner-up margin minus the winner margin**:

* **positive** ⇒ the winner carries **less** verified reserve than its
  immediate runner-up (reserve was given up);
* **negative** ⇒ the winner carries **more** verified reserve than its
  immediate runner-up (reserve was gained);
* it measures the winner against its **immediate runner-up**, not against the
  uniform-search recommendation, so its sign is **not** an indicator of how
  much absolute reserve the recommendation carries.

Measured:

| Case | Search | winner margin (kN·m) | runner-up margin (kN·m) | `capacity_margin_given_up_nmm` |
| :-- | :-- | --: | --: | --: |
| Example 5-5 | uniform | 23.599 | 29.299 (3Φ28) | **+5.700** (reserve given up) |
| Example 5-5 | mixed | 2.918 | 1.272 (2Φ12 + 2Φ30) | **−1.647** (reserve gained) |
| Example 5-6 main | uniform | 21.989 | 48.420 (3Φ36) | **+26.431** (reserve given up) |
| Example 5-6 main | mixed | 1.614 | 0.535 (1Φ18 + 3Φ32) | **−1.080** (reserve gained) |

So the field is **negative** in both mixed-search examples above: P1's
minimum-excess criterion selected a winner that happens to carry more reserve
than its immediate runner-up. That is *not* evidence that the mixed
recommendation is well reserved — the absolute margin is 2.918 kN·m against
the uniform search's 23.599 kN·m (case (a)). A negative value is a statement
about the winner and its runner-up only.

In a 27-design sweep (5 sections × 6 moments, f'c = 28 MPa, f_y = 400 MPa,
mixed search enabled) **7 of the 27** runs produced a **negative**
`capacity_margin_given_up_nmm`; in the other 20 the winner carried less
reserve than its runner-up. The sign therefore varies from run to run and
must not be used as a reserve indicator.

#### (c) P3 (the capacity-margin preference) does not protect against this

P3 is the **third** criterion of the lexicographic hierarchy. It is reached
only when P1 (excess steel area) **and** P2 (bar count) are both tied. In
every mixed-search example above, P1 already resolves the comparison, so P3
never runs and never protects the recommendation. P3 cannot be a reserve
guarantee; it is a tie-break between candidates of *equal* excess area and
*equal* bar count. **No criterion of the approved policy constrains the
absolute reserve of the recommendation**, and none is introduced here: doing
so would be a change to the approved policy, and it is recorded here as an
open owner decision alongside the recorded search-bound decision of §5.3.

#### (d) The result remains provisional

Every measurement above is a **provisional** result. `is_finalizable` is
`False` on every path, because the required development-length / anchorage
checks are unresolved (the available-embedment datum is not defined by the
source — `docs/ENGINEERING_RELEASE_READINESS_BLOCKER_REGISTER_2026-10-21.md`,
item B1). The report states the recommendation's status explicitly next to
the recommended candidate (`recommendation_status`: `FINAL` / `PROVISIONAL` /
`NONE`) and names the unresolved conditions. A mixed-search recommendation is
**not** a finalized or buildable design, in the same way and for the same
reasons as a uniform-search one.

#### (e) The mixed search remains an opt-in

`allow_mixed_two_sizes` **remains `False` by default**. Nothing in this
section changes the default, the search bounds, the policy identifier
(`BG-PROJ-SEL-001`) or the ranking order.

### 4.3 The multi-layer gate: implemented, but not reachable today

M9 withholds exactly one geometry: a **multi-layer** longitudinal layout. The
gate is implemented and functional
(`_candidate_recommendation_block_reason` returns a reason for any candidate
with a group whose `layer_index != 1`), and it is exercised directly by
`tests/test_release_readiness_corrections.py::TestMultiLayerGateBoundary`.

**It is not, however, reachable as a selection-stage withholding mechanism
under the current search policy.** The catalog enumerator produces
**single-layer candidates only** — every candidate it emits has all of its
groups in layer 1. The multi-layer guard therefore never fires during
selection, and:

* `CANDIDATE_SELECTION_LAYOUT_WITHHELD` is **not** emitted for a multi-layer
  arrangement, because no multi-layer arrangement is ever enumerated;
* `selection_rationale.withheld_candidate_count` is **0** for this reason (its
  other causes are unaffected);
* the multi-layer *rejection* a caller actually sees comes from the mandatory
  checks themselves — `BG-DETAIL-LAYER-SPACING-001`,
  `BG-TRANS-RECT-TIE-001` and the layout development length each block a
  multi-layer layout with their own explicit diagnostic — not from M9.

This is a statement about the **present** boundary, not an architectural
prohibition. Expanding the enumerator to multi-layer candidates later requires
no change to the gate: the withheld arrangement would then be reported through
the existing `withheld_candidate_count` / `CANDIDATE_SELECTION_LAYOUT_WITHHELD`
path, and the development-length evaluation would still block it
(`LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED`) until a layer-by-layer derivation is
implemented and verified. Multi-layer enumeration is **not** implemented in
this release.

---

## 5. Search-bound policy

The candidate enumeration is bounded. These are **search bounds**, not
engineering constraints, and none of them is a Mabhas 9 requirement.

| Bound | Default | Meaning |
| :-- | :-- | :-- |
| `allowed_diameters_mm` | the 13 Iranian standard diameters 10–40 mm | The bar diameters considered. |
| `min_bars` | 2 | The fewest longitudinal bars considered. |
| `max_bars` | 8 | The most longitudinal bars considered. |
| `max_excess_ratio` | 0.50 | The provided area may exceed the required area by at most 50 %. |
| `allow_mixed_two_sizes` | `False` | Mixed-diameter arrangements are not enumerated by default. |

Rules:

1. The defaults are **not** widened silently. Changing a bound is an explicit
   caller decision and is recorded in the immutable input snapshot.
2. A search that finds **no** compliant candidate emits
   `CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE` (severity BLOCK), which
   names the **binding** bound, the arrangements that were **not evaluated**,
   and **all** the bounds the search actually used.
3. A bounded search is **never** described as exhaustive, in the diagnostics,
   in the report limitations, or in the text report.
4. The bounds and the fact that the search is bounded are reported with every
   recommendation (`selection_rationale.search_bounds`).
5. The arrangement that the default `max_bars = 8` hides — **9Φ25** for
   b = 600, h = 400, M_u = 450 kN·m, f'c = 35, f_y = 400 — is disclosed by
   the diagnostic at the default bounds, and is found and recommended when
   the bound is explicitly widened (`max_bars=12`). It is **outside the
   active default bounds**, and that is stated, not hidden.

### 5.1 Audit of the bounds (2026-10-21)

**Which limit is what.**

| Limit | Nature | Justification |
| :-- | :-- | :-- |
| `allowed_diameters_mm` (13 Iranian standard diameters 10–40 mm) | **Search bound** — and a *physical* one | The section can only be built with bars that exist. It is not a Mabhas 9 limit on the arrangement. |
| `min_bars = 2` | **Engineering constraint** in substance, search bound in form | A flexural member needs at least two bars; the enumeration refuses fewer. |
| `max_bars = 8` | **Search bound**, and a *congestion limit* on the recommended layout | No Mabhas 9 clause limits the bars in a layer to eight. Measured effect below. |
| `max_excess_ratio = 0.50` | **Search bound** | No clause caps the surplus steel at 50 %. It cannot hide a *leaner* arrangement (relaxing it only admits more steel, which P1 never prefers); it can hide a *compliant* arrangement when every lean one fails a check. |
| The enumeration's **lower** bound, As,design = max(As,req, As,min at the design depth) | **Design target**, not a search bound | It is the steel the section must provide. It is stricter than the per-candidate rule when the caller's design depth is deeper than an arrangement's own depth; that direction is conservative (it never proposes less steel than the design target). |

**Measured comparison of the default search with a broader diagnostic search**
(`max_bars = 24`, `max_excess_ratio = 1.00`; 864 representative designs —
b 250–600 mm, h 400–800 mm, f'c 25/28/30/35 MPa, f_y 350/400, M_u 40–600 kN·m):

| Finding | Count |
| :-- | --: |
| The default search finds **no** compliant candidate while the broader search does | **2** (both the 9Φ25 family: b 600 h 400 and b 600 h 450, M_u 450 kN·m) |
| The broader search finds **additional** compliant candidates | 607 |
| The **recommendation changes** when the bounds are widened | **55** (8.2 % of the 674 runs that produced a recommendation) |
| The bar-count bound hides at least one compliant arrangement | 60 of 864 |

**Why the recommendation is bound-sensitive.** P1 is the *minimum excess steel
area*, and a required area can be hit more precisely with more, smaller bars
(the area granularity π·d_b²/4 is finer). The bar-count bound therefore
truncates the policy's primary criterion **systematically, in the direction of
more and smaller bars**. For example, for b = 500, h = 400, d = 335,
M_u = 150 kN·m, f'c = 25, f_y = 350 the default search recommends 5Φ20
(1570.80 mm²); 10Φ14 (1539.38 mm²) is compliant and leaner, but it has ten
bars in one layer (28.9 mm clear spacing against 5Φ20's 60.8 mm) and lies
outside the bound.

**This is why the bound is not widened here.** The bound is not merely a
performance limit: it is also the constraint that keeps the recommendation a
*buildable* layout. Removing it would replace five-bar layouts with ten-bar
layouts to save about 2 % of steel, and would take the layout in the opposite
direction from the construction-ease preference the reference methodology
demonstrates (Mostofinejad's own selections use 2–4 bars, and its only
eight-bar selection, Example 5-13, is explicitly noted as "in two rows").
Widening the default is therefore an **owner decision**, and the production
defaults are unchanged by this audit.

**What the diagnostic does and does not say.** Of the 31 arrangements that
the `max_bars = 8` bound hid in the 9Φ25 case, exactly **one** (9Φ25) is
compliant; the rest fail the clear-spacing rule and/or the Clause 9-11-2-3
ductility limit. The diagnostic therefore names arrangements that were *not
evaluated*, and it never says they are feasible. Its accuracy was checked
against the engine: the arrangement it names as hidden (9Φ25) is confirmed
compliant when the bound is widened.

### 5.2 Bound-sensitivity disclosure (added 2026-10-21)

The 9Φ25 disclosure only fires when the search finds **nothing**. A bounded
search that *does* find a compliant candidate can still have hidden an
arrangement that the policy's primary criterion would have preferred, and
that case was previously **not disclosed at all**. The report now carries the
number:

* `selection_rationale.bounds_hidden_lower_excess_count` — how many
  arrangements **outside** the searched bounds provide less steel than the
  recommendation;
* `selection_rationale.bounds_hidden_lowest_area_mm2` — the smallest of those
  areas;
* `selection_rationale.bounds_hidden_examples` — a few of them;
* `selection_rationale.bounds_probe_max_bars` — the bar-count limit of the
  probe, so the count is never read as exhaustive;
* the same information in the JSON report
  (`selection_rationale.bounds_sensitivity`), in the text report
  ("bound sensitivity: …") and in the report limitations.

The hidden arrangements are **not** evaluated against the other mandatory
checks: the disclosure is a bound statement, not a second design pass, and
the report says so explicitly. The recommendation is therefore stated as the
least-excess compliant arrangement **within the searched bounds**, and the
reader is told to widen `max_bars` to search beyond them.


### 5.3 The recorded search-bound decision (approved 2026-10-21)

**Decision.** `max_bars = 8` is **kept** as the default production search
bound. The bound is a **project-level practical-search preference**, not a
code requirement: no Mabhas 9 clause limits the longitudinal bars in a layer
to eight. The default search is **not** exhaustive and is never described as
exhaustive. The bounded-search diagnostics are preserved, and an **explicitly
requested broader diagnostic search** remains available to the caller through
the documented `max_bars` / `max_excess_ratio` inputs. The production
default and the ranking hierarchy P1–P6 are **unchanged** by this decision.

**Why the default is kept, given the measured sensitivity.** §5.1 measured
that widening the bound changes the recommendation in 8.2 % of the swept
designs and that it revealed a compliant design in two of them. The reason
is systematic, not accidental: P1 is the *minimum excess steel area*, and a
required area can be hit more precisely with more, smaller bars, so the
bar-count bound truncates the policy's primary criterion in the direction of
more and smaller bars. Removing the bound would therefore replace, for
example, a 5Φ20 layout in a 500 mm beam (1570.80 mm², 60.8 mm clear
spacing) with a 10Φ14 layout (1539.38 mm², 28.9 mm clear spacing) — about
2 % less steel for twice the bars in one layer. That moves the
recommendation away from the construction-ease preference the reference
methodology demonstrates (Mostofinejad's selections use 2–4 bars; its only
eight-bar selection, Example 5-13, is explicitly noted as "in two rows").

**The trade-off, stated in full.** The bound trades:

* **steel area** — a wider search finds leaner arrangements (the primary
  criterion P1 is truncated by the bound);
* against **bar count** — more bars means a finer area granularity, hence
  less surplus steel, but also more bars to place and more bars for the tie
  to restrain;
* against **congestion** — the clear spacing between the bars shrinks as
  their number grows in a fixed width, and the 50 mm / d_b detailing limit
  and the 150 mm unrestrained-bar limit then become governing;
* against **constructibility** — the reference methodology's consistent
  practice of few, large bars is the constructibility preference the
  project inherits.

The project resolves the trade in favour of **constructibility**, by keeping
the bound, and by **disclosing** the bound's effect on the recommendation so
that the reader can widen it deliberately.

**What the decision does not do.** It does not widen the default, does not
change the ranking hierarchy, does not make the search exhaustive, and does
not suppress the diagnostics. The bound-sensitivity record of §5.2 is
attached to every recommendation, and the `CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE`
diagnostic still names the binding bound and the arrangements that were not
evaluated when a bounded search finds nothing.
---

## 6. Worked-example outcomes under this policy

Measured with the commands recorded in §8.

| Case | Required A_s | Policy outcome | Note |
| :-- | --: | :-- | :-- |
| Example 5-5 (b 400, h 500, d 435, M_u 240 kN·m, f'c 35, f_y 400) | 1635.9731 mm² | **7Φ18** (1781.28 mm², excess 145.31, 7 bars, d = 441.0 mm, φ·M_n = 263.599 kN·m); runner-up **3Φ28** (excess 211.28) | The book's own arrangements are 2Φ25+1Φ30 (1689 mm²) and 3Φ28 (1847 mm²). In the **default** (uniform-only) search 2Φ25+1Φ30 is not enumerated at all, and 7Φ18 is the least-excess arrangement of the searched set; the book's 3Φ28 remains a compliant alternative and is the runner-up. With the mixed search **enabled** (§4.1) 2Φ25+1Φ30 *is* enumerated and compliant, and the policy selects 4Φ20 + 1Φ22 instead — see §4.2 for the measured cost of that choice. |
| Example 5-6 main (b 350, h 600, d 535, M_u 401.6 kN·m, f'c 28, f_y 350) | 2661.1051 mm² | **4Φ30** (2827.43 mm², excess 166.33, 4 bars, d = 535.0 mm, φ·M_n = 423.589 kN·m); runner-up **3Φ36** (excess 392.52) | **Identical to the source's own selection** (4Φ30 = 2827 mm²). |
| Example 5-6 alternative (b 300, h 550, d 485, M_u 395.8 kN·m, f'c 28, f_y 350) | 3065.6977 mm² | **no recommendation** — `CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE` | The book rejects 4Φ32 on clear spacing (24 mm against a 32 mm limit) and rejects 3Φ36 because 3054 mm² is below the required 3056 mm². The engine's required area is 0.32 % higher than the book's rounded value, so 3Φ36 is likewise not enumerated. |
| b 600, h 400, M_u 450 kN·m, f'c 35, f_y 400 (default bounds) | 4370.0880 mm² | **no recommendation**, and the diagnostic **names 9Φ25** as the arrangement the `max_bars = 8` bound hid | 9Φ25 (4417.86 mm²) satisfies every mandatory check; it is outside the active default bounds. |
| the same design with `max_bars=12` | 4370.0880 mm² | **9Φ25** (excess 47.78, d = 337.5 mm, φ·M_n = 458.044 kN·m) | The arrangement is found once the bound is explicitly widened. |

**Divergence from the source, stated plainly.** For Example 5-5 the **default**
search recommends 7Φ18, not the book's 2Φ25+1Φ30 or its "practical design"
alternative 3Φ28. The reason is visible in the table: 7Φ18 provides the least
excess steel of the arrangements the searched set contains, while 3Φ28
carries 45 % more excess steel than 7Φ18. 2Φ25+1Φ30 is not in the default
(uniform-only) search space; it *is* enumerated and compliant once the mixed
search is enabled, and then the policy selects a still leaner arrangement
(4Φ20 + 1Φ22) — with the reserve cost measured in §4.2. The compliant set and
the runner-up are reported, so a designer who prefers the book's arrangement
has everything needed to choose it.

---

## 7. Where this policy lives in the repository

| Artefact | Location |
| :-- | :-- |
| This policy (the authority) | `docs/OPTIMIZATION_SPEC.md` |
| `PROJECT_RULE` entry in the rule catalogue | `docs/DESIGN_RULES.md` §Project Rules |
| The implementation (the single ranking location) | `src/beamgenius/engine/design_orchestration.py` → `_candidate_ranking_key`, `_candidate_recommendation_block_reason`, `_build_selection_rationale` |
| The policy id and the objective text exposed to consumers | `CANDIDATE_SELECTION_POLICY_ID`, `CANDIDATE_SELECTION_OBJECTIVE` |
| The report projection | `src/beamgenius/report.py` → `selection_rationale`, `per_candidate_checks`, `recommendation_status`, `limitations`, `finalization`, `anchorage_evidence` (JSON schema `1.8`) |
| The executable form of this policy | `tests/test_candidate_selection_approved_policy.py` |
| The executable form of the candidate-specific minimum-steel floor and the search-bound audit | `tests/test_candidate_min_reinforcement_and_search_bounds.py` |
| The executable form of the eligibility label and the provisional status | `tests/test_candidate_eligibility_and_provisional_status.py` |
| The decision that produced this policy | `docs/ENGINEERING_CANDIDATE_SELECTION_AUDIT_2026-10-21.md` |

---

## 8. Verification of this policy

| Check | Command | Result |
| :-- | :-- | :-- |
| Focused: approved policy | `python -m pytest tests/test_candidate_selection_approved_policy.py` | **30 passed** |
| Focused: candidate selection (pre-existing suite) | `python -m pytest tests/test_candidate_selection_policy.py` | **22 passed** |
| Focused: minimum steel + search bounds | `python -m pytest tests/test_candidate_min_reinforcement_and_search_bounds.py` | **20 passed** |
| Focused: search-bound governance + finalization blockers | `python -m pytest tests/test_search_bound_governance_and_finalization.py` | **21 passed** |
| Focused: anchorage evidence + candidate extension | `python -m pytest tests/test_anchorage_evidence_and_candidate_extension.py` | **20 passed** |
| Focused: mixed-layout `c_b` group bound (2026-10-21) | `python -m pytest tests/test_layout_development_length_c_b_bound.py` | **55 passed** |
| Focused: unsupported layout geometry (2026-10-21) | `python -m pytest tests/test_layout_development_length_unsupported_geometry.py` | **19 passed** |
| Focused: eligibility + provisional status (2026-10-21) | `python -m pytest tests/test_candidate_eligibility_and_provisional_status.py` | **22 passed** |
| Focused: report / snapshot | `python -m pytest tests/test_design_report.py tests/test_design_input_snapshot.py` | **passed** |
| Focused: orchestration | `python -m pytest tests/test_design_orchestration.py` | **passed** |
| Full suite | `python -m pytest` | **1555 passed** at the time this table was written (1464 before this policy; 1494 before the minimum-steel correction; 1514 before the finalization record; 1535 before the anchorage work) |
| Full suite, after the 2026-10-21 independent audit | `python -m pytest` | **1783 passed**, 0 failed, 0 errors, 0 skipped (1687 collected in the tree immediately before the audit corrections; the corrections added 96 tests) |
| Strict typing | `python -m mypy --strict src` | **Success: no issues found in 29 source files** (30 source files after the 2026-10-21 audit corrections) |

The focused and full runs are counted from the JUnit XML produced by
`python -m pytest --junitxml=…`; the pytest console summary line is not
rendered in this environment, so the counts are taken from the machine
readable report rather than from the console output.

> **The recorded full-suite counts are historical, not a running total.**
> 1 555 is the count of the tree **as it stood when this table was written**;
> 1 687 is the count of the tree immediately before the independent audit of
> 2026-10-21; 1 783 is the count after it. A report that quotes two
> different numbers is comparing two different **tree states**, not two
> different test configurations. The authoritative count for any review is
> the one produced by `python -m pytest --collect-only` in the tree under
> review. No test was added, removed or weakened to reach any of these
> numbers.

### 8.1 Amendment history

| Date | Change | Engineering reason |
| :-- | :-- | :-- |
| 2026-10-21 | Policy approved as `BG-PROJ-SEL-001`. | The governance gap identified by the candidate-selection audit was closed by an owner decision. |
| 2026-10-21 | **M4 added** (minimum flexural reinforcement at the candidate's own effective depth) and the M-list renumbered. | A 1 440-design sweep found 63 designs whose **recommended** arrangement failed `BG-FLEX-MIN-001` at its own effective depth, because the floor had been frozen at the preliminary design depth. The rule is now applied per candidate, unchanged, and gates the recommendation. The *preference* hierarchy P1–P6 is unchanged. |
| 2026-10-21 | **§5.1** (bounds audit) and **§5.2** (bound-sensitivity disclosure) added. | The bar-count bound was measured to change the recommendation in 8.2 % of runs, and the disclosure for the "search found something but the bound hid a better arrangement" case did not exist. The bounds are unchanged; the limitation is now quantified and reported. |
| 2026-10-21 | **§5.3** — the search-bound **decision** recorded: `max_bars = 8` is kept as the default production search bound, as a project-level practical-search preference and not a code requirement; the search is not exhaustive; the diagnostics are preserved; an explicitly requested broader diagnostic search remains available. | The measured bound sensitivity made the bound a project decision rather than an implicit default. The production default and the preference hierarchy P1–P6 are unchanged. |
| 2026-10-21 | The report's design-mode `overall_status` now distinguishes the four states (PASS / FAIL / UNVERIFIED_RULE_BLOCKED / NOT_EVALUATED) and a top-level `finalization` record states **why** a design is not finalizable. | The finalization audit showed that `is_finalizable` was False for four independent reasons, none of them visible in the report, and that `NOT_EVALUATED` was reported for a design whose mandatory checks had been evaluated and blocked. The gate itself and the `is_finalizable` value are unchanged. |
| 2026-10-21 | **§4.2 added** (measured limitations of the mixed search: the capacity reserve of the recommendation, the sign of `capacity_margin_given_up_nmm`, and the fact that P3 does not protect the reserve when P1 resolves the comparison first). | The independent audit of the mixed-diameter work found that the reserve cost of enabling the mixed search was asserted but not measured, and that the sign of the `capacity_margin_given_up_nmm` field was not explained. **The policy, the ranking order, the policy identifier and the search bounds are unchanged**, and no numerical reserve threshold is introduced. |
| 2026-10-21 | The per-candidate label `eligible_for_recommendation` now requires **compliance** as well as verifiability, and `recommendation_ineligibility_reason` names the failing check. The model-capability gate is **implemented** (it withholds a multi-layer layout) instead of returning `None` unconditionally. | The independent audit found the gate was dead code with a misleading contract, and that a candidate which failed a mandatory design check was still labelled eligible for the recommendation. The **selection** is unchanged: the policy still ranks only the compliant candidates. |
| 2026-10-21 | The report carries a `recommendation_status` record next to the recommended candidate (JSON schema **1.8**, additive), and the text report states the provisional status in words. | The independent audit found that neither report format said whether the recommendation was a finalized design or a provisional proposal whose anchorage is unresolved. `is_finalizable`, the `finalization` record and every per-check status are unchanged. |

---

*Approved 2026-10-21 as `BG-PROJ-SEL-001`. The preference ordering recorded
here is a software-design decision of this project. It is not a Mabhas 9
requirement and it is not a universal rule of Mostofinejad. Mabhas 9 governs
every mandatory check, and where the two appear to conflict, Mabhas 9 wins.*

---

## 9. Dated addendum — 2026-12-19: final release-candidate closure record

This addendum is appended to the approved policy record; it does not alter
`BG-PROJ-SEL-001` or the main ranking hierarchy in §§1–8 (which remain as written).

- **Final release candidate (2026-12-19):** HEAD
  `4a617d75b69aa443b2ddcbb3a74eadeca909fb63` (working tree; no commit, stage or push in
  the closure pass); `origin/main` remains
  `df8067a750ffc7984c9dc5d80220ad9013503aa6` untouched. Historical freeze HEAD remains
  `ec4d1c4` (2019-test snapshot). Final actual baseline: **2079 engine tests + 41 web tests
  = 2120 tests passed**, `mypy --strict src` clean (32 source files), wheel/sdist built,
  fresh installs, CLI and web-API smoke passed.
- **KI-1 closed:** implementation `webapp/main.py` (`_json_safe` +
  `_request_validation_exception_handler`, lines 43–72); regression
  `tests_web/test_web_api.py::test_non_finite_d_effective_mm_rejected_cleanly` (line 300,
  `NaN` / `Infinity` / `-Infinity` → clean 422). Records: `docs/V1_FROZEN.md` §12.5 and
  `docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md` §8–§9.
- **Deterministic stirrup ranking (`_stirrup_rank_key`, project-level):**
  `src/beamgenius/engine/design_orchestration.py:2934` (with
  `_STIRRUP_SELECTION_RANKING_RULE` at lines 2880–2892) implements a deterministic
  project-level software preference applied only among stirrup candidates that pass every
  mandatory shear and transverse-reinforcement check, ordered: (1) Av/s ascending,
  (2) bar diameter ascending, (3) number of legs ascending, (4) longitudinal spacing s
  descending, (5) transverse leg spacing ascending with `None` last, (6) stable input
  order for exact ties. Like `BG-PROJ-SEL-001`, this is a project software-design decision,
  not a Mabhas 9 requirement and not a universal rule of Mostofinejad; it never admits a
  candidate that failed a mandatory check. Regression-pinned in
  `tests/test_stirrup_selection.py::TestDeterministicRanking` and recorded in
  `docs/V1_FROZEN.md` §12.5.
- **Final scope / limitations / construction readiness:** policy applies only to
  arrangements passing every mandatory check; `allow_mixed_two_sizes` remains opt-in
  (`False` default); no cost model or monetary-optimality claim; bounded search is not
  exhaustive. `constructability_verified` is permanently `False`;
  `construction_readiness` is always `NOT_ESTABLISHED`; software-rule finalization is not
  construction approval or execution drawings. `BG-MOST-CSA-RHO-001` is isolated reference
  methodology only (`JURISDICTION_BLOCKED` under `MABHAS_9_COMPLIANCE`); shear errata item
  18 doc correction and the unused `0.08` constant deferred cleanup are recorded in
  `docs/VERIFIED_RULES.md`. No engineering calculation source changed in this closure.
