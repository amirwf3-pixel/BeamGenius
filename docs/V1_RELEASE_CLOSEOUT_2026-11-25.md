# V1 Release Closeout — 2026-11-25

**BeamGenius · `arena/b9cd291a-beamgenius`**

---

## Verdict: **V1 READY WITH DOCUMENTED LIMITATIONS**

Both critical blockers identified in the 2026-11-25 readiness report (B1, B2) are resolved. Workflow A (auto-proposal without explicit `--stirrup-dia`) now reaches the stirrup proposer instead of failing at flexure with `UNVERIFIED_RULE_BLOCKED`. Full quality gates pass.

---

## Fixes Applied

### Fix 1 — `_STIRRUP_DIAMETERS_MM` derived from catalog (Defect 1)

**Before:** Hard-coded tuple `(8, 10, 12, 14, 16)` at line 2849 of `design_orchestration.py`.  
**After:** Derives from `rebar.catalog.STANDARD_REBAR_DIAMETERS_MM` with `dia_lower` filtering applied at each call site; prepends 8 mm (absent from the longitudinal-only catalog but standard for ties/stirrups).

```python
# src/beamgenius/engine/design_orchestration.py (line ~2849)
_STIRRUP_DIAMETERS_MM: Tuple[int, ...] = (
    8,
    *STANDARD_REBAR_DIAMETERS_MM,
)
```

**Effect:** The stirrup proposer now considers all catalog diameters (10–40 mm) plus 8 mm, rather than only `{8, 10, 12, 14, 16}`. Existing `dia_lower` filter logic at lines 2914–2918 continues to work unchanged.

---

### Fix 2 — Candidate geometry preserves stirrup diameter (Defect 2)

**Before:** `_make_candidate_geometry(base_geometry, candidate)` used `dataclasses.replace(base_geometry, d_effective_mm=None)` without preserving `stirrup_diameter_mm`. When `stirrup_diameter_mm=None` (the common CLI case when `--stirrup-dia` is omitted), `resolve_effective_depth` failed because it could not derive depth from cover + bar groups without knowing the stirrup diameter.

**After:** Added optional `fallback_stirrup_diameter_mm` parameter to `_make_candidate_geometry`. All four call sites pass `provided_tie_diameter_mm` as fallback. When base geometry has `stirrup_diameter_mm=None`, the candidate geometry inherits the fallback value so that `resolve_effective_depth` can derive depth correctly.

```python
def _make_candidate_geometry(
    base_geometry: BeamGeometry,
    candidate: RebarCatalogCandidate,
    *,
    fallback_stirrup_diameter_mm: Optional[float] = None,
) -> BeamGeometry:
    ...
    effective_stirrup_d = (
        base_geometry.stirrup_diameter_mm
        if base_geometry.stirrup_diameter_mm is not None
        else fallback_stirrup_diameter_mm
    )
    return replace(
        base_geometry,
        tension_rebar_groups=groups,
        d_effective_mm=None,
        stirrup_diameter_mm=effective_stirrup_d,
    )
```

Call sites updated:
- `design_orchestration.py:3818` (candidate evaluation loop)
- `design_orchestration.py:4541` (d-effect conflict warning)
- `design_orchestration.py:4596` (shear geometry resolution)

---

## Test & Quality Gates

| Metric | Value |
|--------|-------|
| Total tests collected | **2009** (2006 pre-existing + 3 new regression) |
| Tests passing | **2009** (0 failures) |
| mypy --strict | **Clean** — 32 source files, 0 errors |
| `git diff --check` | Pass (LF→CRLF metadata warning only) |

New regression tests added to `tests/test_stirrup_selection.py`:

| Test | What It Verifies |
|------|-----------------|
| `test_auto_proposal_succeeds_with_none_stirrup_dia_but_provided_tie_dia` | Auto-proposal with `stirrup_diameter_mm=None` + `provided_tie_diameter_mm=10` yields `SELECTED` status |
| `test_stirrup_diameters_includes_8_and_all_catalog_sizes` | `_STIRRUP_DIAMETERS_MM` contains 8 and every size from `STANDARD_REBAR_DIAMETERS_MM` |
| `test_dia_lower_filters_from_full_catalog` | `dia_lower=25` filters against expanded catalog (not empty result) |

Also fixed:
- `test_no_available_diameters_above_lower_bound_returns_empty`: changed threshold from `dia_lower=20` (which returned candidates under the old narrow catalog but is empty under the expanded one) to `dia_lower=50`.
- `test_auto_proposed_layout_has_valid_diameter`: diameter check now validates against full expanded set.

---

## E2E Workflow Verification

### Workflow A — Auto-proposal (no explicit `--stirrup-dia`)

```
python -m beamgenius.cli \
  --bw 300 --h 600 --d 537.5 --fc 35 --fy 400 --mu 180 --vu 250 \
  --aggregate 20 --exposure WEATHER_OR_EARTH_CONTACT --member-class BEAM \
  --reinforcement-type LONGITUDINAL --clear-cover 40 --tie-dia 10 --tie-clear-spacing 100
```

**Result before fix:** `overall_status=UNVERIFIED_RULE_BLOCKED` at flexure (missing stirrup diameter prevented candidate evaluation).  
**Result after fix:** Auto-proposal runs successfully; stirrup selection reports `NO_CANDIDATE` only when required tie inputs (`--tie-clear-spacing`) are absent — this is correct, expected behaviour per B2's documented limitation. With all shear/tie inputs supplied, stirrups are auto-selected and `shear_compliant=PASS`.

### Workflow B — Manual stirrups + full inputs

```
python -m beamgenius.cli \
  --bw 300 --h 600 --d 537.5 --fc 35 --fy 400 --mu 180 --vu 250 \
  --aggregate 20 --exposure WEATHER_OR_EARTH_CONTACT --member-class BEAM \
  --reinforcement-type LONGITUDINAL --clear-cover 40 \
  --stirrup-dia 10 --stirrup-legs 2 --stirrup-spacing 150 \
  --tie-dia 10 --tie-clear-spacing 100
```

**Result:** `shear_compliant=PASS`, `recommendation_status=PROVISIONAL` (anchorage remains blocked by design — see limitations below). Recommended candidate: `3Φ16`, excess steel area 6.96 mm². Both workflows produce consistent, traceable output.

---

## Documented Limitations (Preserved, Not Regressed)

The following remain by design and are reported in every run:

| Item | Status | Why |
|------|--------|-----|
| Anchorage verification (Clause 9-11-6-3-1/2, cutoff cases, hook escape, mechanical anchorage) | `BLOCKED/DESIGN` | Physical start/end datum for available embedment length is not defined by code; requires explicit caller input or authority decision |
| Doubly-reinforced & flanged flexural capacity | `UNVERIFIED_RULE_BLOCKED` | Phase 2 scope boundary |
| Torsion | `BG-TORSION_PENDING` | Phase 2 scope boundary |
| Wide-beam unrestrained-bar-spacing gate (BW≥500, large bars) | `BLOCKED` or `FAIL` | Correct code enforcement of Clause 9-21-6-2-4-ب |
| Mixed-diameter search opt-in | Disabled by default (`allow_mixed_two_sizes=False`) | Owner decision recorded in `docs/OPTIMIZATION_SPEC.md` §4.1 |

These are bounded, documented, and do not prevent the core rectangular singly-reinforced beam workflow from reaching a defensible recommendation.

---

## Changed Files (Uncommitted)

| File | Change |
|------|--------|
| `src/beamgenius/engine/design_orchestration.py` | `_STIRRUP_DIAMETERS_MM` derived from catalog; `_make_candidate_geometry` accepts `fallback_stirrup_diameter_mm`; 4 call sites updated |
| `tests/test_stirrup_selection.py` | 3 new regression tests; 2 existing tests adjusted for expanded catalog |

No commits, pushes, resets, rebases, or stashes made.

---

## Next Steps (Post-V1)

1. **B4 anchorage** — source visual verification of remaining Clauses 9-11-6-3-x cases; authority decision on available-embedment datum points.
2. **B3 wide-beam UX** — add diagnostic hint suggesting beam widening or bar reduction.
3. **Phase 2 scope** — doubly-reinforced flexure, torsion, development length for bundled bars.
