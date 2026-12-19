"""Approved candidate-selection policy BG-PROJ-SEL-001 — executable form.

These tests are the executable form of ``docs/OPTIMIZATION_SPEC.md``: they
pin the behaviour of the approved **project rule** that ranks the
reinforcement arrangements which pass every mandatory check.

Governance
----------
``BG-PROJ-SEL-001`` is a PROJECT_RULE. It is **not** a Mabhas 9 requirement
(no Mabhas 9 clause specifies a minimum bar count, a maximum excess area, a
diameter preference or any comparable tie-breaker) and it is **not** a
universal rule of Mostofinejad. The exact preference ordering is a
software-design decision of this project, documented in
``docs/OPTIMIZATION_SPEC.md``.

What is pinned here
-------------------
* the mandatory gate: a candidate that fails an applicable mandatory check is
  never recommended, and forward capacity is verified at the candidate's own
  effective depth with the candidate's own provided steel area;
* the approved lexicographic hierarchy: excess steel area, then bar count,
  then the candidate-specific capacity margin, then a single bar diameter,
  then layout complexity, then a deterministic tie-break;
* determinism and stable tie-breaking;
* that a mixed-diameter arrangement is fully verifiable (exact clear
  spacing, layout-level development length) and may therefore be ranked
  first and recommended, with the model-capability gate reporting that
  nothing was withheld;
* that a bounded search is reported as bounded, with its actual bounds;
* that Mostofinejad Examples 5-5 and 5-6 remain regression cases, without
  their outputs being hard-coded into production logic.

Expected values are recomputed independently in this file from the Mabhas 9
equations (Eq. 9-8-2 for alpha_0, Eq. 9-8-3-ب for beta_1, and the
equilibrium ``Mu = phi*As*fy*(d - a/2)`` with
``a = As*fy/(alpha_0*f'c*bw)``), never read back from the implementation.
"""

from __future__ import annotations

import math
from pathlib import Path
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
    CANDIDATE_SELECTION_OBJECTIVE,
    CANDIDATE_SELECTION_POLICY_ID,
    _candidate_ranking_key,
    candidate_recommendation_ineligibility_reason,
    run_design_orchestration,
)
from beamgenius.rebar.catalog import (
    RebarCatalogCandidate,
    enumerate_rebar_candidates,
)
from beamgenius.report import build_design_report

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OPTIMIZATION_SPEC = PROJECT_ROOT / "docs" / "OPTIMIZATION_SPEC.md"


# ---------------------------------------------------------------------------
# Independent Mabhas 9 arithmetic
# ---------------------------------------------------------------------------


def _alpha0(fc_prime_mpa: float) -> float:
    """Eq. (9-8-2): alpha_0 = 0.85 for f'c <= 55 MPa."""
    return 0.85


def _beta1(fc_prime_mpa: float) -> float:
    """Eq. (9-8-3-ب): beta_1 = 0.85 - 0.05*(f'c - 28)/7, floored at 0.65."""
    return max(0.85 - 0.05 * (fc_prime_mpa - 28.0) / 7.0, 0.65)


def _independent_as_req(
    b_mm: float,
    d_mm: float,
    mu_nmm: float,
    fc_prime_mpa: float,
    fy_mpa: float,
    phi: float = 0.90,
) -> float:
    """Independent inverse design from the Mabhas 9 equilibrium."""
    m = fy_mpa / (_alpha0(fc_prime_mpa) * fc_prime_mpa)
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
    a_mm = as_provided_mm2 * fy_mpa / (_alpha0(fc_prime_mpa) * fc_prime_mpa * b_mm)
    c_mm = a_mm / _beta1(fc_prime_mpa)
    epsilon_t = 0.003 * (d_mm - c_mm) / c_mm
    eps_ty = fy_mpa / 200_000.0
    if epsilon_t >= eps_ty + 0.003:
        phi = 0.90
    elif epsilon_t <= eps_ty:
        phi = 0.65
    else:
        phi = 0.65 + 0.25 * (epsilon_t - eps_ty) / 0.003
    return phi * as_provided_mm2 * fy_mpa * (d_mm - a_mm / 2.0)


def _mu_for_as_req(
    b_mm: float,
    d_mm: float,
    as_req_mm2: float,
    fc_prime_mpa: float,
    fy_mpa: float,
    phi: float = 0.90,
) -> float:
    """Invert the independent design relation: the Mu that yields ``as_req``."""
    m = fy_mpa / (_alpha0(fc_prime_mpa) * fc_prime_mpa)
    x = 1.0 - (as_req_mm2 * m) / (b_mm * d_mm)
    assert 0.0 < x <= 1.0
    rn = fy_mpa * (1.0 - x * x) / (2.0 * m)
    return phi * b_mm * d_mm * d_mm * rn


def _bar_area(diameter_mm: float, count: int) -> float:
    """Pure bar geometry: n * pi * db^2 / 4."""
    return count * math.pi * (diameter_mm ** 2) / 4.0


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


def _candidate(groups: Tuple[RebarGroup, ...]) -> RebarCatalogCandidate:
    """Build a catalog candidate for the given groups (mathematics only)."""
    total = sum(group.total_area_mm2 for group in groups)
    return RebarCatalogCandidate(
        groups=groups,
        total_area_mm2=total,
        target_area_mm2=0.0,
        excess_area_mm2=total,
    )


# ---------------------------------------------------------------------------
# The policy is identified, and identified as a project rule
# ---------------------------------------------------------------------------


class TestThePolicyIsAnIdentifiedProjectRule:
    """The policy must be nameable, and must not masquerade as a code rule."""

    def test_policy_id_is_the_project_rule(self) -> None:
        assert CANDIDATE_SELECTION_POLICY_ID == "BG-PROJ-SEL-001"

    def test_objective_states_it_is_not_a_mabhas_9_requirement(self) -> None:
        objective = CANDIDATE_SELECTION_OBJECTIVE
        assert "not a Mabhas 9 requirement" in objective
        assert "Mostofinejad" in objective

    def test_objective_makes_no_monetary_cost_claim(self) -> None:
        """No cost model exists, so the policy must not claim to optimise cost."""
        objective = CANDIDATE_SELECTION_OBJECTIVE.lower()
        assert "no monetary cost model exists" in objective
        assert "no claim about cost is made" in objective
        # It must not assert that it minimises cost.
        assert "cheapest" not in objective
        assert "minimum cost" not in objective

    def test_policy_is_recorded_in_the_optimization_spec(self) -> None:
        """The policy must exist as a written document, not only in code."""
        assert OPTIMIZATION_SPEC.exists(), (
            "docs/OPTIMIZATION_SPEC.md must record the approved policy"
        )
        text = OPTIMIZATION_SPEC.read_text(encoding="utf-8")
        assert CANDIDATE_SELECTION_POLICY_ID in text
        assert "PROJECT_RULE" in text
        assert "not a Mabhas 9" in text or "not a Mabhas 9 requirement" in text


# ---------------------------------------------------------------------------
# The approved hierarchy
# ---------------------------------------------------------------------------


class TestTheApprovedHierarchy:
    """The ranking must follow the documented lexicographic hierarchy."""

    def test_excess_steel_area_is_the_primary_criterion(self) -> None:
        """The recommendation is the compliant arrangement with the least
        excess steel area over the required area."""
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        recommended = result.recommended_candidate
        assert recommended is not None
        assert result.as_design_mm2 is not None
        best_excess = min(
            c.total_area_mm2 - result.as_design_mm2
            for c in result.compliant_candidates
        )
        assert recommended.total_area_mm2 - result.as_design_mm2 == pytest.approx(
            best_excess, abs=1e-6
        )

    def test_fewer_bars_decides_at_equal_steel_area(self) -> None:
        """At identical steel area the fewer-bars rule wins.

        2Φ36 and 8Φ18 both give 2035.7520 mm². The approved policy prefers
        the fewer-bars arrangement (constructibility), and therefore accepts
        the smaller effective depth and the smaller verified capacity of the
        2-bar arrangement. The trade is documented and reported, and it never
        affects compliance.
        """
        target = 1635.973139355086
        candidates = enumerate_rebar_candidates(target_area_mm2=target)
        by_label = {c.label: c for c in candidates}
        two_36 = by_label["2Φ36"]
        eight_18 = by_label["8Φ18"]
        assert two_36.total_area_mm2 == pytest.approx(
            eight_18.total_area_mm2, abs=1e-6
        )

        # The capacity consequence of the rule, computed independently.
        d_two_36 = 500.0 - 40.0 - 10.0 - 36.0 / 2.0
        d_eight_18 = 500.0 - 40.0 - 10.0 - 18.0 / 2.0
        phi_mn_two_36 = _independent_phi_mn(
            as_provided_mm2=two_36.total_area_mm2,
            fy_mpa=400.0,
            fc_prime_mpa=35.0,
            b_mm=400.0,
            d_mm=d_two_36,
        )
        phi_mn_eight_18 = _independent_phi_mn(
            as_provided_mm2=eight_18.total_area_mm2,
            fy_mpa=400.0,
            fc_prime_mpa=35.0,
            b_mm=400.0,
            d_mm=d_eight_18,
        )
        assert phi_mn_two_36 < phi_mn_eight_18

        # Fewer bars wins, even though the margin is smaller.
        assert _candidate_ranking_key(
            two_36, capacity_margin_nmm=phi_mn_two_36 - 240.0e6
        ) < _candidate_ranking_key(
            eight_18, capacity_margin_nmm=phi_mn_eight_18 - 240.0e6
        )

    def test_capacity_margin_decides_at_equal_area_and_equal_bar_count(
        self,
    ) -> None:
        """Rule (3) is live: at equal steel area and equal bar count, the
        larger candidate-specific capacity margin wins.

        1Φ10+1Φ28 and 1Φ20+1Φ22 both give 694.2936 mm² and both use two
        bars, but their tension centroids sit at different heights, so their
        effective depths - and therefore their verified capacities - differ.
        """
        ten_28 = _candidate(
            (
                RebarGroup(bar_diameter_mm=10.0, bar_count=1),
                RebarGroup(bar_diameter_mm=28.0, bar_count=1),
            )
        )
        twenty_22 = _candidate(
            (
                RebarGroup(bar_diameter_mm=20.0, bar_count=1),
                RebarGroup(bar_diameter_mm=22.0, bar_count=1),
            )
        )
        assert ten_28.total_area_mm2 == pytest.approx(
            twenty_22.total_area_mm2, abs=1e-9
        )
        assert ten_28.total_bar_count == twenty_22.total_bar_count

        # The two arrangements have different effective depths, because their
        # area-weighted centroids sit at different heights.
        def _centroid(candidate: RebarCatalogCandidate) -> float:
            total = candidate.total_area_mm2
            return sum(
                group.total_area_mm2 * (50.0 + group.bar_diameter_mm / 2.0)
                for group in candidate.groups
            ) / total

        d_ten_28 = 500.0 - _centroid(ten_28)
        d_twenty_22 = 500.0 - _centroid(twenty_22)
        assert d_twenty_22 > d_ten_28

        margin_ten_28 = _independent_phi_mn(
            as_provided_mm2=ten_28.total_area_mm2,
            fy_mpa=400.0,
            fc_prime_mpa=35.0,
            b_mm=400.0,
            d_mm=d_ten_28,
        )
        margin_twenty_22 = _independent_phi_mn(
            as_provided_mm2=twenty_22.total_area_mm2,
            fy_mpa=400.0,
            fc_prime_mpa=35.0,
            b_mm=400.0,
            d_mm=d_twenty_22,
        )
        assert margin_twenty_22 > margin_ten_28

        assert _candidate_ranking_key(
            twenty_22, capacity_margin_nmm=margin_twenty_22
        ) < _candidate_ranking_key(ten_28, capacity_margin_nmm=margin_ten_28)

    def test_single_diameter_is_a_preference_not_a_prohibition(self) -> None:
        """A mixed arrangement with less excess steel ranks BEFORE a uniform
        arrangement with more. The policy does not prohibit mixed diameters."""
        target = 1635.973139355086
        candidates = enumerate_rebar_candidates(
            target_area_mm2=target, allow_mixed_two_sizes=True
        )
        uniform = [c for c in candidates if len(c.groups) == 1]
        mixed = [c for c in candidates if len(c.groups) == 2]
        assert uniform and mixed
        best_uniform = min(uniform, key=_candidate_ranking_key)
        best_mixed = min(mixed, key=_candidate_ranking_key)
        assert best_mixed.excess_area_mm2 < best_uniform.excess_area_mm2
        assert _candidate_ranking_key(best_mixed) < _candidate_ranking_key(best_uniform)

    def test_ranking_is_independent_of_the_input_order(self) -> None:
        """The policy must not be inherited from an incidental sort order."""
        target = 1635.973139355086
        candidates = enumerate_rebar_candidates(target_area_mm2=target)
        forward = sorted(candidates, key=_candidate_ranking_key)
        backward = sorted(reversed(candidates), key=_candidate_ranking_key)
        assert [c.label for c in forward] == [c.label for c in backward]

    def test_ranking_is_deterministic_across_repeated_runs(self) -> None:
        labels = set()
        for _ in range(3):
            result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
            assert result.recommended_candidate is not None
            labels.add(result.recommended_candidate.label)
        assert len(labels) == 1

    def test_ranking_key_is_stable_for_identical_candidates(self) -> None:
        """Two equal candidates compare equal — the tie-break is total but
        never arbitrary."""
        candidate = _candidate((RebarGroup(bar_diameter_mm=20.0, bar_count=2),))
        same = _candidate((RebarGroup(bar_diameter_mm=20.0, bar_count=2),))
        assert _candidate_ranking_key(candidate) == _candidate_ranking_key(same)


# ---------------------------------------------------------------------------
# The mandatory gate
# ---------------------------------------------------------------------------


class TestMandatoryChecksGateTheRecommendation:
    """A candidate that fails an applicable mandatory check is never
    recommended, and capacity is verified at the candidate's own depth."""

    def test_recommendation_passes_every_applicable_mandatory_check(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended in result.compliant_candidates
        entry = next(r for r in result.results if r.candidate is recommended)
        assert entry.is_compliant is True
        assert entry.spacing_check.outcome == EvaluationOutcome.PASS
        assert entry.cover_check.outcome == EvaluationOutcome.PASS
        assert entry.capacity_check.outcome == EvaluationOutcome.PASS
        assert entry.rect_tie_unrestrained_check is not None
        assert entry.rect_tie_unrestrained_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.NOT_APPLICABLE,
        )

    def test_forward_capacity_uses_the_candidate_specific_depth_and_area(
        self,
    ) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        recommended = result.recommended_candidate
        assert recommended is not None
        entry = next(r for r in result.results if r.candidate is recommended)
        intermediates = entry.capacity_check.intermediate_values
        d_candidate = 500.0 - 40.0 - 10.0 - recommended.groups[0].bar_diameter_mm / 2.0
        assert intermediates["d_effective_mm"] == pytest.approx(d_candidate, rel=1e-9)
        assert intermediates["as_provided_mm2"] == pytest.approx(
            recommended.total_area_mm2, rel=1e-12
        )
        phi_mn = _independent_phi_mn(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=400.0,
            fc_prime_mpa=35.0,
            b_mm=400.0,
            d_mm=d_candidate,
        )
        assert intermediates["phi_mn_nmm"] == pytest.approx(phi_mn, rel=1e-9)
        assert phi_mn >= 240.0e6

    def test_candidate_failing_a_mandatory_check_is_never_recommended(self) -> None:
        """Example 5-6 alternative: every arrangement fails a mandatory check
        (clear spacing, or the Clause 9-11-2-3 ductility limit), so nothing
        is recommended."""
        result = _design(_geometry(300.0, 550.0, d_mm=485.0), 28.0, 350.0, 395.8e6)
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None
        assert result.selection_rationale is None

        by_label = {r.candidate.label: r for r in result.results}
        four_32 = by_label["4Φ32"]
        assert four_32.spacing_check.outcome == EvaluationOutcome.FAIL
        assert four_32.capacity_check.outcome == EvaluationOutcome.PASS
        assert four_32.is_compliant is False

        three_40 = by_label["3Φ40"]
        assert three_40.spacing_check.outcome == EvaluationOutcome.PASS
        assert three_40.capacity_check.outcome == EvaluationOutcome.FAIL
        assert three_40.is_compliant is False
        assert any(
            d.code == "MAX_REINFORCEMENT_DUCTILITY_LIMIT_EXCEEDED"
            for d in three_40.capacity_check.diagnostics
        )

    def test_a_rejected_candidate_never_appears_as_the_recommendation(self) -> None:
        """Even when a rejected arrangement has less excess steel than the
        recommendation, it is not recommended."""
        result = _design(_geometry(300.0, 550.0, d_mm=485.0), 28.0, 350.0, 395.8e6)
        assert result.recommended_candidate is None
        for entry in result.results:
            if not entry.is_compliant:
                assert entry.candidate not in result.compliant_candidates


# ---------------------------------------------------------------------------
# Candidate-specific geometry and capacity margin in the report
# ---------------------------------------------------------------------------


class TestCandidateSpecificGeometryIsReported:
    """The rationale must expose the candidate-specific depth and margin."""

    def test_rationale_reports_the_candidate_specific_depth_and_margin(self) -> None:
        mu = 240.0e6
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, mu)
        rationale = result.selection_rationale
        assert rationale is not None
        recommended = result.recommended_candidate
        assert recommended is not None
        d_candidate = 500.0 - 40.0 - 10.0 - recommended.groups[0].bar_diameter_mm / 2.0
        phi_mn = _independent_phi_mn(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=400.0,
            fc_prime_mpa=35.0,
            b_mm=400.0,
            d_mm=d_candidate,
        )
        assert rationale.selected_effective_depth_mm == pytest.approx(
            d_candidate, rel=1e-9
        )
        assert rationale.selected_capacity_nmm == pytest.approx(phi_mn, rel=1e-9)
        assert rationale.selected_capacity_margin_nmm == pytest.approx(
            phi_mn - mu, rel=1e-9
        )

    def test_rationale_reports_the_runner_up_and_the_margin_given_up(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.runner_up_label is not None
        assert rationale.runner_up_effective_depth_mm is not None
        assert rationale.runner_up_capacity_nmm is not None
        assert rationale.runner_up_capacity_margin_nmm is not None
        # The traded margin is visible: a positive value means the winner
        # has LESS reserve than the runner-up.
        given_up = rationale.capacity_margin_given_up_nmm
        assert given_up is not None
        assert given_up == pytest.approx(
            rationale.runner_up_capacity_margin_nmm
            - rationale.selected_capacity_margin_nmm,
            rel=1e-9,
        )

    def test_rationale_reports_the_search_bounds(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.search_min_bars == 2
        assert rationale.search_max_bars == 8
        assert rationale.search_max_excess_ratio == pytest.approx(0.50)
        assert rationale.search_allow_mixed_two_sizes is False


# ---------------------------------------------------------------------------
# Mixed-diameter availability
# ---------------------------------------------------------------------------


class TestMixedDiameterArrangementsAreVerifiable:
    """A mixed-diameter arrangement is now fully verifiable: its clear
    spacing is exact, its development length is computed layout by layout, and
    the policy may therefore rank it first and recommend it.

    What changed on 2026-10-21: the model could not verify a mixed-diameter
    development length, so every mixed arrangement was withheld from the
    recommendation and the withholding was disclosed. The layout-level
    development length (``engine.development_length_layout_mabhas9``) and the
    exact clear-spacing derivation removed that limitation, so the model-capability
    gate now returns ``None`` and the policy's single-diameter preference
    (rule 4 of BG-PROJ-SEL-001) applies as a *preference* rather than as a
    prohibition.

    These tests keep the substance of the tests they replace: they still
    check the model-capability gate, the disclosure of that gate, and the
    end-to-end behaviour of the capacity-margin criterion on two equal-area
    mixed arrangements.
    """

    def test_mixed_diameter_layout_is_not_flagged_as_ineligible(self) -> None:
        mixed = _candidate(
            (
                RebarGroup(bar_diameter_mm=25.0, bar_count=2),
                RebarGroup(bar_diameter_mm=30.0, bar_count=1),
            )
        )
        uniform = _candidate((RebarGroup(bar_diameter_mm=28.0, bar_count=3),))
        assert candidate_recommendation_ineligibility_reason(mixed) is None
        assert candidate_recommendation_ineligibility_reason(uniform) is None

    def test_the_least_excess_mixed_arrangement_is_recommended(self) -> None:
        """The mixed arrangement with the least excess steel is recommended,
        and it is recommended because it carries LESS steel that still
        satisfies every mandatory check — not merely because it became
        eligible."""
        result = _design(
            _geometry(400.0, 500.0, d_mm=435.0),
            35.0,
            400.0,
            240.0e6,
            allow_mixed_two_sizes=True,
        )
        recommended = result.recommended_candidate
        assert recommended is not None
        assert len(recommended.groups) == 2, (
            "the minimum-excess compliant arrangement for this design is "
            "mixed-diameter"
        )
        assert len({g.bar_diameter_mm for g in recommended.groups}) == 2

        # It is recommended because it carries less steel than the best
        # uniform arrangement, while still passing every mandatory check.
        uniform_excess = [
            entry.candidate.excess_area_mm2
            for entry in result.results
            if len(entry.candidate.groups) == 1 and entry.is_compliant
        ]
        assert uniform_excess, "the design must have a compliant uniform option"
        assert recommended.excess_area_mm2 < min(uniform_excess)

        recommended_result = next(
            entry for entry in result.results if entry.candidate is recommended
        )
        assert recommended_result.is_compliant
        assert recommended_result.spacing_check.outcome is EvaluationOutcome.PASS
        assert recommended_result.cover_check.outcome is EvaluationOutcome.PASS
        assert recommended_result.capacity_check.outcome is EvaluationOutcome.PASS
        assert recommended_result.min_reinforcement_check is not None
        assert recommended_result.min_reinforcement_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
        )

    def test_nothing_is_withheld_and_the_disclosure_is_absent(self) -> None:
        """With the limitation removed there is nothing to withhold, so the
        withholding disclosure must NOT be emitted and the rationale must
        report an empty withheld set."""
        result = _design(
            _geometry(400.0, 500.0, d_mm=435.0),
            35.0,
            400.0,
            240.0e6,
            allow_mixed_two_sizes=True,
        )
        codes = {d.code for d in result.diagnostics}
        assert "CANDIDATE_SELECTION_MIXED_DIAMETER_WITHHELD" not in codes
        assert "CANDIDATE_SELECTION_LAYOUT_WITHHELD" not in codes

        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.withheld_candidate_count == 0
        assert rationale.withheld_candidate_labels == ()
        # Nothing was withheld, so the policy's first choice IS the
        # recommendation.
        assert rationale.policy_first_choice_label == rationale.selected_label

    def test_mixed_diameter_candidates_are_reported_as_eligible(self) -> None:
        """A mixed arrangement that satisfies every mandatory design check is
        eligible for the recommendation; one that fails a mandatory check is
        NOT, whatever the model-capability gate says.

        The eligibility label is the conjunction of two independent facts:
        the arrangement satisfies every mandatory design check
        (``is_compliant``) and the model is able to verify it (the
        model-capability gate returns ``None``). Before 2026-10-21 the second
        fact was not required, so a non-compliant arrangement could be
        labelled eligible for the recommendation.
        """
        result = _design(
            _geometry(400.0, 500.0, d_mm=435.0),
            35.0,
            400.0,
            240.0e6,
            allow_mixed_two_sizes=True,
        )
        payload = build_design_report(result)
        mixed_entries = [
            entry
            for entry in payload["per_candidate_checks"]
            if len(entry["candidate"]["groups"]) > 1
        ]
        assert mixed_entries
        compliant_mixed = [e for e in mixed_entries if e["is_compliant"]]
        rejected_mixed = [e for e in mixed_entries if not e["is_compliant"]]
        assert compliant_mixed
        assert rejected_mixed
        for entry in compliant_mixed:
            assert entry["eligible_for_recommendation"] is True
            assert entry["recommendation_ineligibility_reason"] is None
        for entry in rejected_mixed:
            assert entry["eligible_for_recommendation"] is False
            assert entry["recommendation_ineligibility_reason"] is not None
            assert "mandatory design check" in (
                entry["recommendation_ineligibility_reason"]
            )

    def test_the_margin_criterion_is_live_end_to_end(self) -> None:
        """Two arrangements with identical steel area and identical bar count
        but different effective depth: the larger candidate-specific margin
        decides, and the mixed winner is now RECOMMENDED.

        The design is built so that the two equal-area arrangements
        1Φ10+1Φ28 and 1Φ20+1Φ22 (both 694.2923 mm², two bars) are the two
        arrangements with the least excess in the searched window. Their
        effective depths differ (337.02 mm against 339.45 mm), so the
        capacity margin criterion separates them. Before 2026-10-21 the mixed
        winner was withheld from the recommendation; it is now recommended,
        and the margin criterion is what decides it.
        """
        as_req = 693.0
        mu = _mu_for_as_req(300.0, 320.0, as_req, 25.0, 350.0)
        result = _design(
            _geometry(300.0, 400.0, d_mm=320.0),
            25.0,
            350.0,
            mu,
            min_bars=2,
            max_bars=2,
            allow_mixed_two_sizes=True,
        )
        assert result.as_design_mm2 == pytest.approx(as_req, rel=1e-9)
        rationale = result.selection_rationale
        assert rationale is not None
        # The policy's first choice is the arrangement with the larger
        # candidate-specific effective depth, i.e. the larger margin.
        assert rationale.policy_first_choice_label == "1Φ20 + 1Φ22"
        # It is mixed and it is verifiable, so it is recommended.
        assert rationale.selected_label == "1Φ20 + 1Φ22"
        assert rationale.withheld_candidate_count == 0
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "1Φ20 + 1Φ22"

        # The two equal-area arrangements really do carry the same steel and
        # the same number of bars, and the winner of the pair really does
        # have the larger candidate-specific effective depth.
        by_label = {entry.candidate.label: entry for entry in result.results}
        ten_28 = by_label["1Φ10 + 1Φ28"]
        twenty_22 = by_label["1Φ20 + 1Φ22"]
        assert ten_28.candidate.total_area_mm2 == pytest.approx(
            twenty_22.candidate.total_area_mm2, abs=1e-9
        )
        assert (
            ten_28.candidate.total_bar_count == twenty_22.candidate.total_bar_count
        )
        d_ten_28 = ten_28.capacity_check.intermediate_values["d_effective_mm"]
        d_twenty_22 = twenty_22.capacity_check.intermediate_values["d_effective_mm"]
        assert d_twenty_22 > d_ten_28
        phi_mn_ten_28 = ten_28.capacity_check.intermediate_values["phi_mn_nmm"]
        phi_mn_twenty_22 = twenty_22.capacity_check.intermediate_values["phi_mn_nmm"]
        assert phi_mn_twenty_22 > phi_mn_ten_28


# ---------------------------------------------------------------------------
# Bounded-search honesty
# ---------------------------------------------------------------------------


class TestBoundedSearchIsReportedHonestly:
    """A bounded search must never be presented as an exhaustive one."""

    def test_bounded_search_reports_its_actual_bounds(self) -> None:
        result = _design(_geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6)
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None
        diag = next(
            d
            for d in result.diagnostics
            if d.code == "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE"
        )
        message = diag.message
        assert "BOUNDED" in message
        assert "not an exhaustive" in message
        # The actual bounds of the search are stated.
        assert "min_bars=2" in message
        assert "max_bars=8" in message
        assert "max_excess_ratio=0.5" in message
        assert "allow_mixed_two_sizes=False" in message
        assert "10..40 mm" in message
        # The arrangement the bound hid is named.
        assert "9Φ25" in message

    def test_the_hidden_9phi25_arrangement_is_found_by_a_broader_search(self) -> None:
        """The arrangement that the default bound hides is found — and
        recommended — when the bound is explicitly widened."""
        result = _design(
            _geometry(600.0, 400.0, d_mm=335.0),
            35.0,
            400.0,
            450.0e6,
            max_bars=12,
        )
        assert [c.label for c in result.compliant_candidates] == ["9Φ25"]
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "9Φ25"
        # The widened bound is reported with the recommendation.
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.search_max_bars == 12

    def test_the_report_states_that_the_search_is_not_exhaustive(self) -> None:
        result = _design(_geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6)
        payload = build_design_report(result)
        limitations = " ".join(payload["limitations"])
        assert "BOUNDED" in limitations
        assert "not an exhaustive result" in limitations

    def test_the_report_carries_the_search_bounds(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        payload = build_design_report(result)
        bounds = payload["selection_rationale"]["search_bounds"]
        assert bounds["min_bars"] == 2
        assert bounds["max_bars"] == 8
        assert bounds["max_excess_ratio"]["value"] == pytest.approx(0.50)
        assert bounds["allow_mixed_two_sizes"] is False
        limitations = " ".join(payload["limitations"])
        assert "BOUNDED" in limitations


# ---------------------------------------------------------------------------
# Textbook regressions
# ---------------------------------------------------------------------------


class TestMostofinejadExamplesRemainRegressionCases:
    """Examples 5-5 and 5-6 stay regression-tested, but their outputs are not
    hard-coded into production logic: the assertions are about the
    engineering facts, not about reproducing a bar arrangement."""

    def test_example_5_5_required_area_and_feasible_arrangements(self) -> None:
        mu = 240.0e6
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, mu)
        expected = _independent_as_req(400.0, 435.0, mu, 35.0, 400.0)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)
        assert round(result.as_design_mm2) == 1636

        recommended = result.recommended_candidate
        assert recommended is not None
        d_candidate = 500.0 - 40.0 - 10.0 - recommended.groups[0].bar_diameter_mm / 2.0
        phi_mn = _independent_phi_mn(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=400.0,
            fc_prime_mpa=35.0,
            b_mm=400.0,
            d_mm=d_candidate,
        )
        assert phi_mn >= mu

        # The book's own uniform alternative (3Φ28 = 1847 mm²) is a feasible
        # engineering option for this design.
        compliant_labels = {c.label for c in result.compliant_candidates}
        assert "3Φ28" in compliant_labels
        assert _bar_area(28.0, 3) > result.as_design_mm2

    def test_example_5_6_main_reproduces_the_source_selection(self) -> None:
        """Example 5-6 main (printed pp. 202-205).

        The source selects 4Φ30 = 2827 mm² for As = 2659 mm². The approved
        policy (smallest excess steel area among the compliant
        arrangements) selects the same arrangement, and the forward capacity
        is verified at the candidate's own effective depth.
        """
        mu = 401.6e6
        result = _design(_geometry(350.0, 600.0, d_mm=535.0), 28.0, 350.0, mu)
        expected = _independent_as_req(350.0, 535.0, mu, 28.0, 350.0)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)

        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended.label == "4Φ30"
        assert _bar_area(30.0, 4) == pytest.approx(2827.4, abs=1.0)

        d_candidate = 600.0 - 40.0 - 10.0 - 30.0 / 2.0
        phi_mn = _independent_phi_mn(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=350.0,
            fc_prime_mpa=28.0,
            b_mm=350.0,
            d_mm=d_candidate,
        )
        assert phi_mn >= mu

    def test_example_5_6_alternative_has_no_compliant_arrangement(self) -> None:
        """Example 5-6 alternative: the book rejects 4Φ32 on clear spacing
        and rejects 3Φ36 because 3054 mm² is below the required 3056 mm².

        The engine produces no compliant arrangement either, and says that
        the search was bounded.
        """
        mu = 395.8e6
        result = _design(_geometry(300.0, 550.0, d_mm=485.0), 28.0, 350.0, mu)
        expected = _independent_as_req(300.0, 485.0, mu, 28.0, 350.0)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)

        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None
        by_label = {r.candidate.label: r for r in result.results}
        assert by_label["4Φ32"].spacing_check.outcome == EvaluationOutcome.FAIL
        # 3Φ36 provides less than the required area, so it is not enumerated.
        assert "3Φ36" not in by_label
        assert _bar_area(36.0, 3) < result.as_design_mm2

        codes = {d.code for d in result.diagnostics}
        assert "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE" in codes
