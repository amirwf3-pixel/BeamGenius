"""Candidate-specific minimum reinforcement (BG-FLEX-MIN-001) and search
bounds — the 2026-10-21 audit.

Two engineering gaps are covered:

1. **BG-FLEX-MIN-001 was not evaluated at each candidate's own effective
   depth.** The design stage computes ``As,design = max(As,req, As,min at the
   preliminary design depth)`` and freezes that floor into the enumeration
   target; the candidate loop then verified spacing, cover, capacity and the
   rectangular-tie spacing but NOT the minimum-steel floor. Because
   ``As,min = max(0.25*sqrt(f'c)*bw*d/fy, 1.4*bw*d/fy)`` is LINEAR in d, a
   candidate whose own effective depth is deeper than the design depth has a
   LARGER As,min at its own depth, and the leanest arrangement could be
   recommended while providing less than the minimum steel. The rule is now
   evaluated per candidate, on the candidate's own geometry, and it gates the
   recommendation.

2. **The bounded candidate search could hide compliant arrangements.** The
   bar-count bound truncates the policy's primary criterion (minimum excess
   steel area) systematically, so the report now quantifies what the bound
   may have hidden from the ranking.

Governance
----------
``BG-FLEX-MIN-001`` is a VERIFIED Mabhas 9 CODE_RULE (Clause 9-11-5-1-1 /
9-11-5-1-2, waiver Clause 9-11-5-1-3). The equation, the applicability
conditions and the waiver are applied **unchanged**; only the geometry the
rule is applied to changed (the candidate's own bar arrangement and the
effective depth those bars produce). The project rule ``BG-PROJ-SEL-001``
(the ranking policy) is unchanged.

Expected values are recomputed independently in this file from the Mabhas 9
equation and from elementary bar geometry, never read back from the
implementation.
"""

from __future__ import annotations

import math
from typing import Optional, Tuple

import pytest

from beamgenius.domain.enums import (
    ConcreteCoverExposureClass,
    EvaluationOutcome,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.engine.design_orchestration import (
    CANDIDATE_SELECTION_POLICY_ID,
    run_design_orchestration,
)
from beamgenius.report import build_design_report, design_report_text


# ---------------------------------------------------------------------------
# Independent arithmetic
# ---------------------------------------------------------------------------


def _independent_as_min(
    bw_mm: float,
    d_mm: float,
    fc_prime_mpa: float,
    fy_mpa: float,
) -> float:
    """BG-FLEX-MIN-001: As,min = max(0.25*sqrt(f'c)*bw*d/fy, 1.4*bw*d/fy)."""
    return max(
        0.25 * math.sqrt(fc_prime_mpa) * bw_mm * d_mm / fy_mpa,
        1.4 * bw_mm * d_mm / fy_mpa,
    )


def _independent_as_req(
    b_mm: float,
    d_mm: float,
    mu_nmm: float,
    fc_prime_mpa: float,
    fy_mpa: float,
    phi: float = 0.90,
) -> float:
    """Independent inverse design from the Mabhas 9 equilibrium."""
    m = fy_mpa / (0.85 * fc_prime_mpa)
    rn = mu_nmm / (phi * b_mm * d_mm * d_mm)
    discriminant = 1.0 - 2.0 * m * rn / fy_mpa
    assert discriminant >= 0.0
    return (b_mm * d_mm / m) * (1.0 - math.sqrt(discriminant))


def _independent_phi_mn(
    *,
    as_provided_mm2: float,
    fy_mpa: float,
    fc_prime_mpa: float,
    b_mm: float,
    d_mm: float,
) -> float:
    """Independent forward capacity phi*Mn at a given effective depth."""
    beta_1 = max(0.85 - 0.05 * (fc_prime_mpa - 28.0) / 7.0, 0.65)
    a_mm = as_provided_mm2 * fy_mpa / (0.85 * fc_prime_mpa * b_mm)
    c_mm = a_mm / beta_1
    epsilon_t = 0.003 * (d_mm - c_mm) / c_mm
    eps_ty = fy_mpa / 200_000.0
    if epsilon_t >= eps_ty + 0.003:
        phi = 0.90
    elif epsilon_t <= eps_ty:
        phi = 0.65
    else:
        phi = 0.65 + 0.25 * (epsilon_t - eps_ty) / 0.003
    return phi * as_provided_mm2 * fy_mpa * (d_mm - a_mm / 2.0)


def _bar_area(diameter_mm: float, count: int) -> float:
    """Pure bar geometry: n * pi * db^2 / 4."""
    return count * math.pi * (diameter_mm ** 2) / 4.0


def _candidate_depth(h_mm: float, cover_mm: float, stirrup_mm: float, db_mm: float) -> float:
    """The effective depth of a single-layer arrangement of one diameter."""
    return h_mm - cover_mm - stirrup_mm - db_mm / 2.0


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _geometry(
    bw_mm: float,
    h_mm: float,
    *,
    d_mm: float,
    cover_mm: float = 40.0,
    stirrup_mm: float = 10.0,
) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=bw_mm,
        h_mm=h_mm,
        d_effective_mm=d_mm,
        clear_cover_mm=cover_mm,
        stirrup_diameter_mm=stirrup_mm,
    )


def _design(
    geometry: BeamGeometry,
    fc_prime_mpa: float,
    fy_mpa: float,
    mu_nmm: float,
    **kwargs,
):
    return run_design_orchestration(
        geometry,
        ConcreteMaterial(fc_prime_mpa=fc_prime_mpa),
        RebarMaterial(fy_mpa=fy_mpa, es_mpa=200_000.0),
        mu_nmm=mu_nmm,
        aggregate_size_mm=20.0,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        **kwargs,
    )


# The section used throughout: a 250 x 450 mm beam with 40 mm cover and 10 mm
# stirrups, designed at d = 385 mm (the reference's own h - 65 estimate). The
# physical depth of the bottom bars is DEEPER than the design depth
# (392 mm for Phi16, 394 mm for Phi12), so As,min at a candidate's own depth
# is larger than As,min at the design depth.
_SECTION = dict(bw_mm=250.0, h_mm=450.0, d_mm=385.0, cover_mm=40.0, stirrup_mm=10.0)
_FC = 30.0
_FY = 400.0


# ---------------------------------------------------------------------------
# 1. The rule is evaluated at the candidate's own effective depth
# ---------------------------------------------------------------------------


class TestMinimumReinforcementUsesTheCandidateDepth:
    """BG-FLEX-MIN-001 must be applied to the section that would be built."""

    def test_each_candidate_is_checked_at_its_own_effective_depth(self) -> None:
        result = _design(
            _geometry(
                _SECTION["bw_mm"],
                _SECTION["h_mm"],
                d_mm=_SECTION["d_mm"],
                cover_mm=_SECTION["cover_mm"],
                stirrup_mm=_SECTION["stirrup_mm"],
            ),
            _FC,
            _FY,
            40.0e6,
        )
        assert result.results
        seen_depths = set()
        for entry in result.results:
            step = entry.min_reinforcement_check
            assert step is not None
            assert step.rule_id == "BG-FLEX-MIN-001"
            intermediates = step.intermediate_values
            d_used = intermediates["d_effective_mm"]
            # The depth is the CANDIDATE's own depth, never the caller's
            # design depth: the two differ whenever the candidate's bar
            # diameter differs from the design assumption.
            expected_d = _candidate_depth(
                _SECTION["h_mm"],
                _SECTION["cover_mm"],
                _SECTION["stirrup_mm"],
                entry.candidate.groups[0].bar_diameter_mm,
            )
            assert d_used == pytest.approx(expected_d, rel=1e-9)
            assert d_used != pytest.approx(_SECTION["d_mm"], abs=1e-9)
            # The As,min reported is the one that follows from that depth.
            assert intermediates["as_min_mm2"] == pytest.approx(
                _independent_as_min(
                    _SECTION["bw_mm"], expected_d, _FC, _FY
                ),
                rel=1e-9,
            )
            seen_depths.add(round(d_used, 6))
        # The candidates really do have different depths, so the per-candidate
        # evaluation is not a single value repeated.
        assert len(seen_depths) > 1

    def test_the_minimum_steel_floor_is_linear_in_the_effective_depth(self) -> None:
        """The engineering reason the candidate depth matters.

        As,min is proportional to d, so a deeper centroid raises the floor.
        This is the property that made the design-depth-only evaluation
        unsafe, and it is asserted here from the equation itself.
        """
        shallow = _independent_as_min(250.0, 385.0, _FC, _FY)
        deep = _independent_as_min(250.0, 394.0, _FC, _FY)
        assert deep > shallow
        assert deep / shallow == pytest.approx(394.0 / 385.0, rel=1e-12)


# ---------------------------------------------------------------------------
# 2. A physically valid case where the candidate-specific floor changes
#    eligibility
# ---------------------------------------------------------------------------


class TestCandidateSpecificFloorChangesEligibility:
    """A lightly loaded 250 x 450 beam whose leanest arrangement provides
    less than the minimum steel required at its OWN depth."""

    def _design_at(self, mu_nmm: float):
        return _design(
            _geometry(
                _SECTION["bw_mm"],
                _SECTION["h_mm"],
                d_mm=_SECTION["d_mm"],
                cover_mm=_SECTION["cover_mm"],
                stirrup_mm=_SECTION["stirrup_mm"],
            ),
            _FC,
            _FY,
            mu_nmm,
        )

    def test_the_leanest_arrangement_fails_the_rule_at_its_own_depth(self) -> None:
        result = self._design_at(40.0e6)
        by_label = {r.candidate.label: r for r in result.results}
        three_12 = by_label["3Φ12"]
        step = three_12.min_reinforcement_check
        assert step is not None
        d_cand = _candidate_depth(
            _SECTION["h_mm"],
            _SECTION["cover_mm"],
            _SECTION["stirrup_mm"],
            12.0,
        )
        as_min = _independent_as_min(
            _SECTION["bw_mm"], d_cand, _FC, _FY
        )
        # The engineering facts, recomputed independently:
        assert _bar_area(12.0, 3) == pytest.approx(339.292, abs=1e-3)
        assert _bar_area(12.0, 3) < as_min
        # The rule therefore rejects it, and the candidate is NOT compliant
        # even though its flexural capacity check passes.
        assert step.outcome == EvaluationOutcome.FAIL
        assert three_12.capacity_check.outcome == EvaluationOutcome.PASS
        assert three_12.is_compliant is False
        assert "3Φ12" not in {c.label for c in result.compliant_candidates}

    def test_the_failing_arrangement_is_never_recommended(self) -> None:
        result = self._design_at(40.0e6)
        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended.label != "3Φ12"
        # The recommendation satisfies the rule at its own depth.
        step = next(
            r for r in result.results if r.candidate is recommended
        ).min_reinforcement_check
        assert step is not None
        assert step.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
        )
        d_cand = step.intermediate_values["d_effective_mm"]
        assert recommended.total_area_mm2 >= _independent_as_min(
            _SECTION["bw_mm"], d_cand, _FC, _FY
        )

    def test_the_verified_waiver_is_honoured_exactly(self) -> None:
        """Clause 9-11-5-1-3: the requirement is waived when the provided
        steel is at least one third greater than the analysis demand.

        The same section with a smaller moment has a smaller analysis demand,
        so the waiver applies and the same arrangement becomes compliant
        again. This is the verified rule's own branch, applied unchanged.
        """
        result = self._design_at(10.0e6)
        by_label = {r.candidate.label: r for r in result.results}
        three_12 = by_label["3Φ12"]
        step = three_12.min_reinforcement_check
        assert step is not None
        assert step.outcome == EvaluationOutcome.EXEMPT
        as_req = _independent_as_req(
            _SECTION["bw_mm"], _SECTION["d_mm"], 10.0e6, _FC, _FY
        )
        assert three_12.candidate.total_area_mm2 >= (4.0 / 3.0) * as_req
        assert three_12.is_compliant is True
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "3Φ12"

    def test_the_waiver_threshold_is_the_analysis_demand_not_the_floor(self) -> None:
        """At the 40 kN*m demand the waiver does NOT apply, and the strict
        comparison is what rejects the arrangement."""
        result = self._design_at(40.0e6)
        as_req = _independent_as_req(
            _SECTION["bw_mm"], _SECTION["d_mm"], 40.0e6, _FC, _FY
        )
        by_label = {r.candidate.label: r for r in result.results}
        three_12 = by_label["3Φ12"]
        assert three_12.candidate.total_area_mm2 < (4.0 / 3.0) * as_req
        assert three_12.min_reinforcement_check is not None
        assert three_12.min_reinforcement_check.outcome == EvaluationOutcome.FAIL


# ---------------------------------------------------------------------------
# 3. A candidate failing a mandatory check is rejected
# ---------------------------------------------------------------------------


class TestMandatoryChecksStillGateTheRecommendation:
    def test_a_candidate_failing_the_minimum_steel_floor_is_excluded(self) -> None:
        result = _design(
            _geometry(
                _SECTION["bw_mm"],
                _SECTION["h_mm"],
                d_mm=_SECTION["d_mm"],
                cover_mm=_SECTION["cover_mm"],
                stirrup_mm=_SECTION["stirrup_mm"],
            ),
            _FC,
            _FY,
            40.0e6,
        )
        for entry in result.results:
            step = entry.min_reinforcement_check
            assert step is not None
            if step.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.EXEMPT):
                continue
            assert entry.is_compliant is False
            assert entry.candidate not in result.compliant_candidates
            assert entry.block_reason is not None
            assert "min_reinforcement" in entry.block_reason

    def test_the_recommendation_passes_every_applicable_mandatory_check(self) -> None:
        result = _design(
            _geometry(
                _SECTION["bw_mm"],
                _SECTION["h_mm"],
                d_mm=_SECTION["d_mm"],
                cover_mm=_SECTION["cover_mm"],
                stirrup_mm=_SECTION["stirrup_mm"],
            ),
            _FC,
            _FY,
            40.0e6,
        )
        recommended = result.recommended_candidate
        assert recommended is not None
        entry = next(r for r in result.results if r.candidate is recommended)
        assert entry.spacing_check.outcome == EvaluationOutcome.PASS
        assert entry.cover_check.outcome == EvaluationOutcome.PASS
        assert entry.capacity_check.outcome == EvaluationOutcome.PASS
        assert entry.min_reinforcement_check is not None
        assert entry.min_reinforcement_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
        )
        assert entry.rect_tie_unrestrained_check is not None
        assert entry.rect_tie_unrestrained_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.NOT_APPLICABLE,
        )

    def test_the_minimum_steel_check_is_reported_for_every_candidate(self) -> None:
        result = _design(
            _geometry(
                _SECTION["bw_mm"],
                _SECTION["h_mm"],
                d_mm=_SECTION["d_mm"],
                cover_mm=_SECTION["cover_mm"],
                stirrup_mm=_SECTION["stirrup_mm"],
            ),
            _FC,
            _FY,
            40.0e6,
        )
        payload = build_design_report(result)
        for entry in payload["per_candidate_checks"]:
            names = [check["name"] for check in entry["checks"]]
            assert "minimum_flexural_reinforcement" in names
            step = next(
                check["step"]
                for check in entry["checks"]
                if check["name"] == "minimum_flexural_reinforcement"
            )
            assert step is not None
            assert step["rule_id"] == "BG-FLEX-MIN-001"


# ---------------------------------------------------------------------------
# 4. Search bounds: honest disclosure
# ---------------------------------------------------------------------------


class TestSearchBoundDisclosure:
    """A bounded search must disclose what it did and did not evaluate."""

    def test_the_9phi25_case_is_disclosed_as_outside_the_active_bounds(self) -> None:
        result = _design(_geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6)
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None
        diag = next(
            d
            for d in result.diagnostics
            if d.code == "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE"
        )
        assert "max_bars=8" in diag.message
        assert "9Φ25" in diag.message
        assert "not an exhaustive result" in diag.message
        # The actual bounds of the search are stated in full.
        assert "min_bars=2" in diag.message
        assert "max_excess_ratio=0.5" in diag.message
        assert "allow_mixed_two_sizes=False" in diag.message
        assert "10..40 mm" in diag.message

    def test_the_9phi25_case_is_found_by_an_authorized_broader_search(self) -> None:
        result = _design(
            _geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6, max_bars=12
        )
        assert [c.label for c in result.compliant_candidates] == ["9Φ25"]
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "9Φ25"
        # The arrangement satisfies the minimum-steel floor at its own depth.
        entry = result.results[0]
        assert entry.min_reinforcement_check is not None
        assert entry.min_reinforcement_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
        )

    def test_the_bound_sensitivity_of_the_recommendation_is_quantified(self) -> None:
        """The bar-count bound truncates the policy's primary criterion.

        For this section an arrangement outside the default bound provides
        less steel than the default recommendation. The report must say so
        with numbers, and must say that the hidden arrangements were NOT
        evaluated.
        """
        result = _design(_geometry(500.0, 400.0, d_mm=335.0), 25.0, 350.0, 150.0e6)
        recommended = result.recommended_candidate
        assert recommended is not None
        rationale = result.selection_rationale
        assert rationale is not None
        sensitivity = rationale.bounds_hidden_lower_excess_count
        assert sensitivity >= 1
        assert rationale.bounds_hidden_lowest_area_mm2 is not None
        assert rationale.bounds_hidden_lowest_area_mm2 < recommended.total_area_mm2
        assert rationale.bounds_hidden_examples
        assert rationale.bounds_probe_max_bars is not None
        assert rationale.bounds_probe_max_bars > rationale.search_max_bars

    def test_the_bound_sensitivity_is_visible_in_the_report(self) -> None:
        result = _design(_geometry(500.0, 400.0, d_mm=335.0), 25.0, 350.0, 150.0e6)
        payload = build_design_report(result)
        sensitivity = payload["selection_rationale"]["bounds_sensitivity"]
        assert sensitivity["hidden_lower_excess_count"] >= 1
        assert sensitivity["hidden_examples"]
        assert sensitivity["probe_max_bars"] > 8
        assert "NOT evaluated" in sensitivity["note"]
        limitations = " ".join(payload["limitations"])
        assert "BOUNDED" in limitations
        assert "WITHIN the searched bounds" in limitations
        text = design_report_text(result)
        assert "bound sensitivity" in text

    def test_a_search_that_finds_nothing_is_not_called_exhaustive(self) -> None:
        result = _design(_geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6)
        payload = build_design_report(result)
        limitations = " ".join(payload["limitations"])
        assert "not an exhaustive result" in limitations


# ---------------------------------------------------------------------------
# 5. Determinism after the eligibility change
# ---------------------------------------------------------------------------


class TestDeterminismAfterTheEligibilityChange:
    def test_the_recommendation_is_stable_across_repeated_runs(self) -> None:
        labels = set()
        for _ in range(3):
            result = _design(
                _geometry(
                    _SECTION["bw_mm"],
                    _SECTION["h_mm"],
                    d_mm=_SECTION["d_mm"],
                    cover_mm=_SECTION["cover_mm"],
                    stirrup_mm=_SECTION["stirrup_mm"],
                ),
                _FC,
                _FY,
                40.0e6,
            )
            assert result.recommended_candidate is not None
            labels.add(result.recommended_candidate.label)
        assert len(labels) == 1

    def test_the_compliant_set_is_stable_across_repeated_runs(self) -> None:
        sets = set()
        for _ in range(3):
            result = _design(
                _geometry(
                    _SECTION["bw_mm"],
                    _SECTION["h_mm"],
                    d_mm=_SECTION["d_mm"],
                    cover_mm=_SECTION["cover_mm"],
                    stirrup_mm=_SECTION["stirrup_mm"],
                ),
                _FC,
                _FY,
                40.0e6,
            )
            sets.add(tuple(c.label for c in result.compliant_candidates))
        assert len(sets) == 1

    def test_the_policy_is_unchanged(self) -> None:
        """The ranking policy itself must not have been altered."""
        result = _design(
            _geometry(
                _SECTION["bw_mm"],
                _SECTION["h_mm"],
                d_mm=_SECTION["d_mm"],
                cover_mm=_SECTION["cover_mm"],
                stirrup_mm=_SECTION["stirrup_mm"],
            ),
            _FC,
            _FY,
            40.0e6,
        )
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.policy_id == CANDIDATE_SELECTION_POLICY_ID
        # The recommendation is still the least-excess COMPLIANT arrangement.
        compliant = list(result.compliant_candidates)
        assert result.as_design_mm2 is not None
        best_excess = min(
            c.total_area_mm2 - result.as_design_mm2 for c in compliant
        )
        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended.total_area_mm2 - result.as_design_mm2 == pytest.approx(
            best_excess, abs=1e-6
        )


# ---------------------------------------------------------------------------
# 6. Mostofinejad Examples 5-5 and 5-6 remain regression cases
# ---------------------------------------------------------------------------


class TestMostofinejadExamplesRemainRegressionCases:
    """The worked examples stay regression-tested through their engineering
    facts, not through hard-coded production outputs."""

    def test_example_5_5(self) -> None:
        mu = 240.0e6
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, mu)
        expected = _independent_as_req(400.0, 435.0, mu, 35.0, 400.0)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)
        assert round(result.as_design_mm2) == 1636

        recommended = result.recommended_candidate
        assert recommended is not None
        d_cand = _candidate_depth(500.0, 40.0, 10.0, recommended.groups[0].bar_diameter_mm)
        phi_mn = _independent_phi_mn(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=400.0,
            fc_prime_mpa=35.0,
            b_mm=400.0,
            d_mm=d_cand,
        )
        assert phi_mn >= mu
        # The minimum-steel floor holds at the candidate's own depth.
        entry = next(r for r in result.results if r.candidate is recommended)
        assert entry.min_reinforcement_check is not None
        assert entry.min_reinforcement_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
        )
        assert recommended.total_area_mm2 >= _independent_as_min(
            400.0, d_cand, 35.0, 400.0
        )
        # The book's own uniform alternative is a feasible option.
        assert "3Φ28" in {c.label for c in result.compliant_candidates}

    def test_example_5_6_main(self) -> None:
        mu = 401.6e6
        result = _design(_geometry(350.0, 600.0, d_mm=535.0), 28.0, 350.0, mu)
        expected = _independent_as_req(350.0, 535.0, mu, 28.0, 350.0)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)

        recommended = result.recommended_candidate
        assert recommended is not None
        d_cand = _candidate_depth(600.0, 40.0, 10.0, recommended.groups[0].bar_diameter_mm)
        phi_mn = _independent_phi_mn(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=350.0,
            fc_prime_mpa=28.0,
            b_mm=350.0,
            d_mm=d_cand,
        )
        assert phi_mn >= mu
        entry = next(r for r in result.results if r.candidate is recommended)
        assert entry.min_reinforcement_check is not None
        assert entry.min_reinforcement_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
        )
        # The source's own selection is a feasible arrangement for this design.
        assert "4Φ30" in {c.label for c in result.compliant_candidates}

    def test_example_5_6_alternative_has_no_compliant_arrangement(self) -> None:
        mu = 395.8e6
        result = _design(_geometry(300.0, 550.0, d_mm=485.0), 28.0, 350.0, mu)
        expected = _independent_as_req(300.0, 485.0, mu, 28.0, 350.0)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None
        by_label = {r.candidate.label: r for r in result.results}
        assert by_label["4Φ32"].spacing_check.outcome == EvaluationOutcome.FAIL
        # Every rejected candidate names a blocking reason.
        for entry in result.results:
            assert entry.block_reason is not None
        codes = {d.code for d in result.diagnostics}
        assert "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE" in codes
