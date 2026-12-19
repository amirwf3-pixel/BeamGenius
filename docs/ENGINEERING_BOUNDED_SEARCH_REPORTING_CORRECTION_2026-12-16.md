# BeamGenius — Bounded-search reporting correction (2026-12-16)

**Date:** 2026-12-16
**Branch:** `arena/b9cd291a-beamgenius` · **HEAD:** `ec4d1c4` (unchanged — no commit made)
**Status:** Owner-authorized, narrowly scoped post-freeze V1 correction
**Authorization:** The project owner has authorized retaining the existing `bounded_labels`
reporting-correctness correction in `src/beamgenius/engine/design_orchestration.py`,
based on the completed read-only provenance investigation. This decision is recorded
as of 2026-12-16.

---

## 1. Decision

Retain the existing `bounded_labels` implementation in
`src/beamgenius/engine/design_orchestration.py` without further source changes. The
correction is approved strictly because it prevents already-enumerated and evaluated
candidates from being falsely reported as hidden bounded-search arrangements.

This is a later, separately authorized post-freeze V1 reporting correction. It does
not retroactively alter the historical 2026-11-27 freeze record or the scope of the
2026-11-27 finalization-policy authorization; those records are clarified by
cross-reference rather than rewritten.

## 2. Technical reason for retaining the correction

Before this correction, `_bounded_search_sensitivity` re-enumerated candidates with a
relaxed bar-count bound and treated every relaxed candidate whose area was less than the
recommendation's area as hidden. That included candidates already contained in the
original bounded enumeration. Those candidates had already been evaluated by the main
search and, if they did not win, rejected; reporting them as "hidden" or "NOT
evaluated" was factually incorrect.

The correction passes the label set of the original bounded enumeration into the probe
and excludes those labels from the hidden-candidate list. It follows the same exclusion
pattern already used by `_bounded_enumeration_report`. Genuinely out-of-bounds
arrangements remain reported as hidden and are still explicitly described as not
evaluated against the other mandatory checks.

## 3. Exact implementation retained

Only the following bounded-search correction is covered by this decision, in
`src/beamgenius/engine/design_orchestration.py`:

* **`_bounded_search_sensitivity` (lines 1714–1788)**
  * `bounded_labels: Sequence[str]` parameter — line 1722.
  * Docstring explaining that already-enumerated arrangements are never reported as
    hidden — lines 1747–1753.
  * `bounded = set(bounded_labels)` — line 1772.
  * Hidden-candidate filter condition `and candidate.label not in bounded` — line 1777.
* **Call site in `run_design_orchestration` (lines 4558–4566)**
  * `bounded_labels=[c.label for c in candidates],` — line 4565.

Other differences between the current `design_orchestration.py` and the 2026-11-27
backup belong to the separately authorized finalization-policy change and are outside
this decision.

## 4. Reporting-only behavioral scope

The authorized correction changes only the bounded-search sensitivity disclosure:

* `selection_rationale.bounds_sensitivity`:
  * `hidden_lower_excess_count`
  * `hidden_lowest_area`
  * `hidden_examples`
* The derived text-report "bound sensitivity" line and hidden-arrangement limitation
  paragraph when the hidden count is non-zero.
* The same fields are observable through the CLI JSON/text output and the web API's
  canonical `report` / `text_report` response.

The correction does **not** change the CLI exit code or HTTP status behavior.

**Explicitly unchanged:**

* Engineering calculations and formulas.
* Candidate enumeration.
* Candidate ranking or selection.
* Recommended reinforcement.
* Finalization logic.
* Engineering diagnostics.

No report schema change is made by this correction; schema `1.12` belongs to the
separate 2026-11-27 finalization-policy change.

## 5. Verification evidence

The existing focused tests covering this correction and the bounded-search disclosure
are:

* `tests/test_search_bound_governance_and_finalization.py`
  * `TestBoundSensitivityNeverReportsEvaluatedCandidates` (lines 292–367): unit case
    at target 980 mm² and end-to-end 400×600 case with evaluated-and-rejected `7Φ12`.
* `tests/test_candidate_min_reinforcement_and_search_bounds.py`
  * Existing bound-sensitivity quantification and report-visibility tests
    (lines 473–505).

Recorded focused-test result: **43 passed** with:

```text
python -B -m pytest tests/test_search_bound_governance_and_finalization.py tests/test_candidate_min_reinforcement_and_search_bounds.py -q -p no:cacheprovider
```

The provenance investigation also compared current and pre-change behavior in isolated
processes: enumeration, recommended candidate, engineering calculations, finalization
status/blockers, and diagnostics were unchanged; only the bounded-search sensitivity
disclosure fields and derived text differed.

## 6. Relationship to the 2026-11-27 finalization-policy change

`docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md` states that the
bounded-search disclosure was unchanged and that "No other logic touched" in its
implementation table. Those statements described the original 2026-11-27
finalization-policy change and remain preserved in the historical record. A dated
clarification appended to that document records that this later, separately authorized
2026-12-16 reporting correction is outside the original finalization-policy scope and
does not alter its rule.

## 7. Status and limitations

This record authorizes retaining one narrowly scoped post-freeze V1 reporting
correction. It does not reopen V1 feature development, does not authorize any other
post-freeze change, and does not assert production readiness or construction
verification. `constructability_verified` remains permanently `False` and
`construction_readiness` remains `NOT_ESTABLISHED`.
