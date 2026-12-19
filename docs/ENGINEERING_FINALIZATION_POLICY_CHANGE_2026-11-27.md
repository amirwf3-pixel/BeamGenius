# BeamGenius — Engineering finalization policy change (2026-11-27)

**Date:** 2026-11-27
**Branch:** `arena/b9cd291a-beamgenius` · **HEAD:** `ec4d1c4` (unchanged — no commit made)
**Authorization:** owner-authorized, post-V1-freeze policy correction (`docs/V1_FROZEN.md`
freeze of 2026-11-27; complete backup preserved at
`D:\BeamGenius\Backup_V1_2026-11-27_full\project`, untouched by this change)
**Scope:** finalization composition only. No engineering formula, compliance check,
ranking rule, candidate selection, anchorage calculation or geometry resolution was
touched.

---

## 1. What changed and why

Before this change, `is_finalizable` was the Boolean negation of the **complete**
finalization-blocker list: every blocker — including a known, evaluated, *FAILED*
mandatory check belonging to a **rejected** enumerated candidate — kept an otherwise
fully verified recommended design from being finalizable.

That conservative ENUMERATION-gate was documented and test-pinned behaviour, not a
defect. The owner authorized the minimal correction of its meaning:

> A known ENUMERATION-scope FAILURE that belongs exclusively to a rejected candidate
> must not, by itself, block finalization of an otherwise fully verified selected
> design. DESIGN-scope failures and blocked conditions, and ENUMERATION-scope BLOCKED
> conditions, continue to gate. Every rejected-candidate failure remains fully
> reported.

Rationale: the rejected candidate's failed check is a *known* negative outcome about
an arrangement the search did not select. The gate's purpose is to keep an *unknown*
or *governing* condition from certifying the recommended design. Failing closed on a
known failure of a candidate that will never be the recommendation added no safety:
the recommendation's own checks, the beam-level checks, and every BLOCKED condition
in either scope all still gate.

## 2. The rule, precisely

A blocker gates `is_finalizable` **unless** it is simultaneously:

* `scope = ENUMERATION` (it belongs to a candidate the search rejected), **and**
* `kind = FAILURE` (its mandatory check was *evaluated* and FAILED — a known outcome).

Equivalently, `_blocker_gates_finalization(blocker)` in
`src/beamgenius/engine/design_orchestration.py` is:

| kind | scope = DESIGN | scope = ENUMERATION |
|---|---|---|
| FAILURE | **gates** | **does not gate** (the single exception) |
| BLOCKED | gates | gates |
| NOT_EVALUATED (never-produced check, recorded as BLOCKED) | gates | gates |

`is_finalizable = not any(_blocker_gates_finalization(b) for b in finalization_blockers)`
at the main-path assembly; the `FinalizationBlocker`-based `_is_finalizable` helper
delegates through the same predicate. Check mode and the no-candidate early returns
remain hardcoded `is_finalizable = False` (both carry DESIGN-scope blockers or no
candidates at all).

**Unchanged, by requirement:**

* `result.finalization_blockers` stays the **complete** list. No blocker is removed,
  suppressed or re-labelled; a non-gating rejected-candidate failure remains in
  `finalization.blockers`, in `recommendation_status.run_unresolved_checks_by_scope`
  and in `enumeration_blockers`.
* DESIGN-scope FAILURE or BLOCKED (e.g. the 9-11-6-3-3 support-anchorage comparison
  FAILED, or a required beam-level check not supplied) still gates.
* ENUMERATION-scope BLOCKED / NOT_EVALUATED (an unevaluated check on a rejected
  arrangement) still gates — an unknown outcome fails closed.
* `recommendation_status` is `FINAL` **iff** `is_finalizable` is True; `PASS`
  iff the design is finalizable and no DESIGN-scope condition failed.
* The 455-vs-442 effective-depth-conflict WARNING
  (`CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY`) is preserved.
* `constructability_verified` stays permanently `False`;
  `construction_readiness` stays `NOT_ESTABLISHED`; the bounded-search disclosure
  and scope limitations are unchanged; **no rejected candidate is ever recommended**
  (the recommendation is drawn from the compliant candidates only).

## 3. Implementation (smallest isolated change)

| File | Change |
|---|---|
| `src/beamgenius/engine/design_orchestration.py` | New module-level predicate `_blocker_gates_finalization(blocker)` (the single policy point); the main-path assembly and the `_is_finalizable` helper now use it; docstrings on `FinalizationScope`, `FinalizationBlocker`, `_kind_for`, `_finalization_blockers`, the gate-tail table and the `finalization_blockers` field updated to state the rule. No other logic touched. |
| `src/beamgenius/report.py` | Schema `"1.11"` → `"1.12"` with a changelog entry (precedent: 1.9, an additive semantics correction). `recommendation_status` now names, in its enumeration-scope reason text, only the *gating* ENUMERATION-scope (BLOCKED) conditions as additionally-not-finalizable; known ENUMERATION failures stay visible in `enumeration_blockers` and `finalization.blockers`. `status_meaning` / `PROVISIONAL` note / Limitation-A texts updated to state the non-gating reported-but-not-gating case. Logic untouched. |
| `src/beamgenius/cli.py` | No change. The exit-code rule (exit 0 iff `overall_status == "PASS"` **and** `is_finalizable == True`) already implements the fail-closed contract. |
| `tests/test_acceptance_matrix.py` | Scenario S5 rewritten: a run whose only blocker is a rejected candidate's `BG-DETAIL-LONG-SPACING-001` FAILURE now expects exit 0 / `PASS` / `is_finalizable=True` / `FINAL`, with the failure still listed at scope ENUMERATION; cross-scenario tests updated (any remaining FAILURE blocker must be ENUMERATION-scoped when `is_finalizable` is True). |
| `tests/test_search_bound_governance_and_finalization.py` | Schema assertion 1.11 → 1.12; module docstring and the finalization-blocker section updated to the new policy. All its `is_finalizable is False` pins rest on DESIGN-scope blockers and survive unchanged. |
| `tests/test_finalization_enumeration_policy.py` | **New** regression file: scenarios A–F below. |
| `docs/ENGINEERING_RELEASE_READINESS_BLOCKER_REGISTER_2026-10-21.md` | Dated addendum appended (§7 of this register); the historical text is not rewritten. |

## 4. Regression scenarios (A–F, `tests/test_finalization_enumeration_policy.py`)

* **A** — Run B shape (bw=400, h=500, d-assumed=455, fc=35, fy=400, Mu=150 kN·m,
  Vu=150 kN, 10 mm aggregate-20 NOT_EXPOSED, 10 mm 2-leg stirrups @150, tie 10/100,
  anchorage 600 mm SIMPLE unconfined): 12 candidates enumerated, 11 compliant.
  The 2Φ25 arrangement (own depth ≈437.5, φMn=148.79 kN·m < 150.0) is REJECTED;
  5Φ16 (own depth 442, φMn=153.85 kN·m) is recommended. → `is_finalizable=True`,
  `FINAL`, `PASS`; the 2Φ25 failure remains in `finalization.blockers` (ENUMERATION
  / FAILURE / `BG-FLEX-RECT-SINGLY-001`, count 1) and in `per_candidate_checks`;
  the depth-conflict WARNING is present; `construction_readiness=NOT_ESTABLISHED`.
* **B** — a known failure belonging to the SELECTED design: the beam-level
  shear check evaluated and FAILED (DESIGN-scope FAILURE; Run B with
  Vu = 400 kN against the provided transverse arrangement) →
  `is_finalizable=False`, overall `FAIL`. (At Run B scale the 9-11-6-3-3
  support-anchorage comparison cannot fail: its `M_n / V_u` term (~1.1 m)
  already exceeds the development length (~0.35 m), so even a 50 mm
  placement length still passes — pinned as a documentation test.)
* **C** — required beam-level inputs omitted (no shear / transverse / anchorage
  inputs) → DESIGN-scope BLOCKED conditions ("shear verification", "transverse
  reinforcement", "anchorage verification") → `is_finalizable=False`,
  `UNVERIFIED_RULE_BLOCKED`.
* **D** — gate composition over synthetic blockers: the full 2×2 matrix
  (DESIGN/FAILURE gates; DESIGN/BLOCKED gates; ENUMERATION/FAILURE **does not**
  gate; ENUMERATION/BLOCKED gates) and composition: a known ENUMERATION failure
  alone yields finalizable; the same failure plus one BLOCKED condition does not.
* **E** — the C24 reporting contract: every enumeration-scope blocker is visible in
  `recommendation_status` (both scopes always carried, enumeration blockers verbatim
  with kind/rule/count) and in `finalization.blockers`; nothing was dropped from the
  machine-readable record.
* **F** — the recommendation is drawn from the compliant candidates only; a rejected
  arrangement (2Φ25) is in the rejected set, never in the recommendation.

## 5. Verification performed

1. Focused tests: `test_acceptance_matrix.py`, `test_finalization_enumeration_policy.py`,
   `test_search_bound_governance_and_finalization.py`, `test_design_report.py`,
   `test_design_orchestration.py`, `test_release_readiness_corrections.py` — all pass
   (counts recorded in the session report).
2. Full `python -m pytest` and `mypy --strict src` from `project/` — recorded in the
   session report.
3. CLI reproduction of the exact Run B inputs (evidence: `runB_post.json`):
   exit 0; `overall_status=PASS`; `is_finalizable=True`;
   `recommendation_status.status=FINAL` / `construction_readiness=NOT_ESTABLISHED`;
   recommended **5Φ16** (1005.31 mm²) with φMn = 153.85 kN·m; the rejected 2Φ25
   remains reported as a failed alternative (its φMn = 148.79 kN·m < Mu); exactly one
   blocker, ENUMERATION / FAILURE / `BG-FLEX-RECT-SINGLY-001`; the 455-vs-442
   depth-conflict WARNING present. Pre-fix evidence: `gateinv_runB_json.txt` /
   `gateinv_runB_text.txt` (exit 1, UNVERIFIED_RULE_BLOCKED, PROVISIONAL) and
   `s5_probe.json`.
4. A genuine selected-design failure variant (Run B with `--vu 400000`)
   still exits 1 with `FAIL` — the gate has not become permissive.

## 6. What this record does NOT assert

This is a post-freeze, owner-authorized **policy** correction. It changes the meaning
of one Boolean in the software's scope declaration; it changes no formula, no
compliance verdict and no ranking. Nothing here is a certification of engineering
correctness, construction readiness or buildability: `FINAL` is
software-rule finalizability within the declared design scope, and
`construction_readiness` remains `NOT_ESTABLISHED`.

---

## 7. Addendum — 2026-12-16: separate bounded-search reporting correction

*Historical clarification; the 2026-11-27 record above is preserved unchanged.*

The statements above that the bounded-search disclosure was unchanged and that
"No other logic touched" described the original 2026-11-27 finalization-policy
change. They were accurate for that change and are not rewritten here.

A later, separately authorized post-freeze V1 reporting correction (2026-12-16)
retains the `bounded_labels` exclusion in `_bounded_search_sensitivity` and its call
site in `src/beamgenius/engine/design_orchestration.py`. It prevents
already-enumerated and evaluated candidates from being falsely reported as hidden
bounded-search arrangements. It changes only bounded-search sensitivity disclosure
fields and derived report text; it changes no finalization logic, engineering
calculation, enumeration, ranking, selection or engineering diagnostic. It is outside
the scope of this 2026-11-27 finalization-policy change and does not modify its
authorization or policy rule.

Full record: `docs/ENGINEERING_BOUNDED_SEARCH_REPORTING_CORRECTION_2026-12-16.md`.
