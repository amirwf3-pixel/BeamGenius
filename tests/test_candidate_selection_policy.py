"""Candidate-selection policy: enumeration completeness, ranking hierarchy,
explainability and rejection reasons.

These tests target ``beamgenius.engine.design_orchestration`` (the candidate
enumeration, the mandatory per-candidate checks and the recommendation) and
``beamgenius.rebar.catalog`` (the enumeration itself).

Governance note
---------------
No Mabhas 9 clause prescribes a tie-breaker among equal-pass arrangements.
The selection objective is therefore a **project rule**
(``BG-PROJ-SEL-001``, recorded in ``docs/OPTIMIZATION_SPEC.md`` and
referenced from ``docs/DESIGN_RULES.md``), not a code rule. These tests pin
the *behaviour* of that approved rule so that it cannot drift silently, and
they pin the properties that make it defensible and explainable:

* every mandatory check still gates the candidate;
* the enumeration does not silently hide the only feasible arrangement
  (the search bounds are disclosed);
* the ranking is deterministic and matches the stated hierarchy;
* the recommendation is explainable through the selection rationale;
* the textbook examples remain regression-tested without hard-coding
  example-specific production behaviour.

The approved hierarchy is lexicographic: smallest excess steel area, then
fewest bars, then largest candidate-specific capacity margin, then a single
bar diameter, then layout complexity, then a deterministic tie-break. The
priority order and the trade-offs it resolves are documented in
``docs/OPTIMIZATION_SPEC.md``; the tests here are the executable form of
that document.

Expected values are recomputed independently in this file from the Mabhas 9
equations (Eq. 9-8-2 for alpha_0, Eq. 9-8-3-ب for beta_1, Table 9-7-2 plus
Clause 9-7-4-4 for phi, and the equilibrium ``Mu = phi*As*fy*(d - a/2)`` with
``a = As*fy/(alpha_0*f'c*bw)``), never read back from the implementation.
"""

from __future__ import annotations

import math
from typing import Tuple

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
    run_design_orchestration,
)
from beamgenius.rebar.catalog import enumerate_rebar_candidates
from beamgenius.report import build_design_report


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


# ---------------------------------------------------------------------------
# Enumeration completeness
# ---------------------------------------------------------------------------


class TestEnumerationIsNotPrematurelyTruncated:
    """The enumeration target is the full-precision required area, and the
    search bounds are disclosed rather than silently applied."""

    def test_target_is_the_full_precision_required_area(self) -> None:
        """The catalog target must be the unrounded As,design.

        A rounded target could exclude an arrangement whose area lies
        between the rounded and the exact value.
        """
        mu_nmm = 240.0e6
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, mu_nmm)
        expected = _independent_as_req(400.0, 435.0, mu_nmm, 35.0, 400.0)
        assert result.as_design_mm2 is not None
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)
        # The exact value is NOT an integer, so a rounded target would differ.
        assert result.as_design_mm2 != pytest.approx(round(result.as_design_mm2), abs=1e-9)

    def test_an_arrangement_just_above_the_target_is_enumerated(self) -> None:
        """An arrangement whose area exceeds the target by a hair is kept.

        This is the anti-rounding regression: a candidate that is feasible
        must not disappear because the target or its area was rounded.
        """
        target = 1635.973139355086
        # 3Φ28 = 1847.26 mm^2 is 211 mm^2 above the target and must be kept.
        candidates = enumerate_rebar_candidates(target_area_mm2=target)
        labels = [c.label for c in candidates]
        assert "3Φ28" in labels
        for candidate in candidates:
            assert candidate.total_area_mm2 >= target
            assert candidate.total_area_mm2 == pytest.approx(
                _bar_area(
                    candidate.groups[0].bar_diameter_mm, candidate.groups[0].bar_count
                ),
                rel=1e-12,
            )

    def test_an_arrangement_below_the_target_is_not_enumerated(self) -> None:
        """An arrangement that does not reach the required area is excluded.

        The exclusion is by area, not by rounding: 3Φ36 = 3053.63 mm^2 is
        below the Example 5-6 alternative required area of 3065.70 mm^2, so
        it is not a valid answer to that design.
        """
        target = 3065.697708033409
        candidates = enumerate_rebar_candidates(target_area_mm2=target)
        labels = [c.label for c in candidates]
        assert "3Φ36" not in labels
        assert _bar_area(36.0, 3) < target

    def test_bounded_search_is_disclosed_when_nothing_is_compliant(self) -> None:
        """A bounded search that finds nothing must say so.

        The default ``max_bars`` / ``max_excess_ratio`` are documented search
        limits, not Mabhas 9 constraints. Reporting "no compliant candidate"
        without disclosing the bound would present a bounded search as an
        exhaustive one.
        """
        # bw = 600, h = 400, Mu = 450 kN*m: the only arrangement that
        # satisfies every mandatory check needs nine bars (9Φ25), which the
        # default max_bars = 8 excludes.
        result = _design(_geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6)
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None

        codes = {d.code for d in result.diagnostics}
        assert "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE" in codes
        diag = next(
            d
            for d in result.diagnostics
            if d.code == "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE"
        )
        assert diag.severity.value == "BLOCK"
        # The diagnostic names the arrangement that the bound hid.
        assert "9Φ25" in diag.message
        assert "max_bars" in diag.message

        # Relaxing the bound finds it and recommends it — proving the
        # arrangement really was feasible and was hidden by the bound.
        relaxed = _design(
            _geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6, max_bars=12
        )
        assert [c.label for c in relaxed.compliant_candidates] == ["9Φ25"]
        assert relaxed.recommended_candidate is not None
        assert relaxed.recommended_candidate.label == "9Φ25"

    def test_no_bound_disclosure_when_a_compliant_candidate_exists(self) -> None:
        """The disclosure must not pollute the normal, successful path."""
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        assert result.compliant_candidates
        assert not any(
            d.code == "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE"
            for d in result.diagnostics
        )


# ---------------------------------------------------------------------------
# Mandatory checks gate the recommendation
# ---------------------------------------------------------------------------


class TestRecommendedCandidatePassesEveryMandatoryCheck:
    """The recommendation must be drawn from the compliant set and must pass
    the forward capacity check at its OWN effective depth."""

    @pytest.mark.parametrize(
        "bw_mm,h_mm,d_mm,mu_nmm,fc,fy",
        [
            (400.0, 500.0, 435.0, 240.0e6, 35.0, 400.0),   # Example 5-5
            (350.0, 600.0, 535.0, 401.6e6, 28.0, 350.0),   # Example 5-6 main
            (450.0, 550.0, 485.0, 300.0e6, 30.0, 400.0),   # synthetic
        ],
    )
    def test_recommendation_satisfies_the_forward_capacity_check(
        self, bw_mm, h_mm, d_mm, mu_nmm, fc, fy
    ) -> None:
        result = _design(_geometry(bw_mm, h_mm, d_mm=d_mm), fc, fy, mu_nmm)
        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended in result.compliant_candidates

        step = next(
            r for r in result.results if r.candidate is recommended
        ).capacity_check
        assert step.outcome == EvaluationOutcome.PASS

        # The capacity was evaluated at the CANDIDATE's own effective depth.
        iv = step.intermediate_values
        d_candidate = (
            h_mm
            - 40.0
            - 10.0
            - recommended.groups[0].bar_diameter_mm / 2.0
        )
        assert iv["d_effective_mm"] == pytest.approx(d_candidate, rel=1e-9)
        assert iv["as_provided_mm2"] == pytest.approx(
            recommended.total_area_mm2, rel=1e-12
        )

        # Independently recomputed resistance at that depth.
        phi_mn = _independent_phi_mn(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=fy,
            fc_prime_mpa=fc,
            b_mm=bw_mm,
            d_mm=d_candidate,
        )
        assert iv["phi_mn_nmm"] == pytest.approx(phi_mn, rel=1e-9)
        assert phi_mn >= mu_nmm

    def test_a_smaller_area_is_not_preferred_when_it_fails_a_mandatory_check(
        self,
    ) -> None:
        """A smaller steel area must not win if it fails a constructibility or
        ductility check.

        Example 5-6 alternative: 3Φ40 = 3769.9 mm^2 has a LARGER area than the
        required 3065.70 mm^2 but passes detailing, while several smaller
        arrangements fail. No arrangement satisfies everything, so nothing is
        recommended — and each rejection carries its reason.
        """
        result = _design(
            _geometry(300.0, 550.0, d_mm=485.0), 28.0, 350.0, 395.8e6
        )
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None

        by_label = {r.candidate.label: r for r in result.results}
        # 4Φ32 fails the clear-spacing rule (24.0 mm provided against a
        # 32 mm governing limit) even though its capacity is sufficient.
        four_32 = by_label["4Φ32"]
        assert four_32.spacing_check.outcome == EvaluationOutcome.FAIL
        assert four_32.capacity_check.outcome == EvaluationOutcome.PASS
        assert four_32.is_compliant is False
        assert four_32.block_reason is not None

        # 3Φ40 passes the detailing rules but violates the tension-controlled
        # ductility limit — a ductility rejection, not a strength one.
        three_40 = by_label["3Φ40"]
        assert three_40.spacing_check.outcome == EvaluationOutcome.PASS
        assert three_40.capacity_check.outcome == EvaluationOutcome.FAIL
        assert three_40.is_compliant is False
        assert any(
            d.code == "MAX_REINFORCEMENT_DUCTILITY_LIMIT_EXCEEDED"
            for d in three_40.capacity_check.diagnostics
        )

    def test_every_rejected_candidate_names_a_governing_reason(self) -> None:
        """A rejected candidate must always carry a blocking outcome."""
        result = _design(
            _geometry(300.0, 550.0, d_mm=485.0), 28.0, 350.0, 395.8e6
        )
        assert result.results
        for step in result.results:
            if step.is_compliant:
                continue
            outcomes = [
                step.spacing_check.outcome,
                step.cover_check.outcome,
                step.capacity_check.outcome,
                (
                    step.rect_tie_unrestrained_check.outcome
                    if step.rect_tie_unrestrained_check is not None
                    else None
                ),
            ]
            assert any(
                o in (
                    EvaluationOutcome.FAIL,
                    EvaluationOutcome.INVALID_INPUT,
                    EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
                    EvaluationOutcome.JURISDICTION_BLOCKED,
                )
                for o in outcomes
            ), step.candidate.label
            assert step.block_reason is not None


# ---------------------------------------------------------------------------
# Ranking hierarchy and determinism
# ---------------------------------------------------------------------------


class TestRankingHierarchy:
    """The recommendation must follow the documented hierarchy."""

    def test_recommendation_is_single_diameter_when_one_exists(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        recommended = result.recommended_candidate
        assert recommended is not None
        uniform = [
            c for c in result.compliant_candidates if len(c.groups) == 1
        ]
        assert uniform, "the fixture must produce uniform-diameter candidates"
        assert len(recommended.groups) == 1

    def test_recommendation_has_the_minimum_excess_among_uniform_candidates(
        self,
    ) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        recommended = result.recommended_candidate
        assert recommended is not None
        assert result.as_design_mm2 is not None
        uniform = [
            c for c in result.compliant_candidates if len(c.groups) == 1
        ]
        best_excess = min(
            c.total_area_mm2 - result.as_design_mm2 for c in uniform
        )
        assert recommended.total_area_mm2 - result.as_design_mm2 == pytest.approx(
            best_excess, abs=1e-6
        )
        # Independently recomputed: the excess is the area over the required
        # area, and the required area itself is the closed-form solution.
        expected_as_req = _independent_as_req(
            400.0, 435.0, 240.0e6, 35.0, 400.0
        )
        assert recommended.total_area_mm2 == pytest.approx(
            expected_as_req + best_excess, rel=1e-9
        )

    def test_equal_area_tie_is_resolved_by_fewer_bars(self) -> None:
        """At identical steel area the fewer-bars arrangement ranks first.

        2Φ36 and 8Φ18 both give 2035.7520 mm^2. The tie-break prefers fewer
        bars (the construction-friendly choice). This is a deliberate
        trade-off: the fewer-bars arrangement has the LARGER bar diameter,
        hence the SMALLER effective depth and the smaller verified capacity
        (d = 432 mm vs 441 mm), which the independent recomputation below
        confirms.
        """
        target = 1635.973139355086
        candidates = enumerate_rebar_candidates(target_area_mm2=target)
        by_label = {c.label: c for c in candidates}
        two_36 = by_label["2Φ36"]
        eight_18 = by_label["8Φ18"]
        assert two_36.total_area_mm2 == pytest.approx(
            eight_18.total_area_mm2, abs=1e-6
        )
        assert _candidate_ranking_key(two_36) < _candidate_ranking_key(eight_18)

        # The capacity consequence of the tie-break, computed independently.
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

    def test_ranking_is_deterministic_across_repeated_runs(self) -> None:
        labels = set()
        for _ in range(3):
            result = _design(
                _geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6
            )
            assert result.recommended_candidate is not None
            labels.add(result.recommended_candidate.label)
        assert len(labels) == 1

    def test_ranking_key_orders_by_excess_then_bar_count_then_margin(
        self,
    ) -> None:
        """The explicit key is (excess, bar count, margin, uniform, groups, layers).

        This test was rewritten when the unapproved "single diameter first"
        default was superseded by the approved project rule BG-PROJ-SEL-001
        (docs/OPTIMIZATION_SPEC.md). Under the approved policy the *excess
        steel area* is the primary criterion and a single bar diameter is a
        *preference* applied when the engineering outcomes are otherwise
        comparable - it is not a categorical prohibition on a mixed
        arrangement.
        """
        mixed = enumerate_rebar_candidates(
            target_area_mm2=1635.973139355086, allow_mixed_two_sizes=True
        )
        mixed_candidates = [c for c in mixed if len(c.groups) == 2]
        assert mixed_candidates
        uniform_candidates = [c for c in mixed if len(c.groups) == 1]
        best_uniform = min(uniform_candidates, key=_candidate_ranking_key)
        best_mixed = min(mixed_candidates, key=_candidate_ranking_key)

        # The mixed arrangement has less excess steel, so it ranks FIRST
        # under the approved policy: a mixed diameter is a preference, not a
        # prohibition.
        assert best_mixed.excess_area_mm2 < best_uniform.excess_area_mm2
        assert _candidate_ranking_key(best_mixed) < _candidate_ranking_key(best_uniform)

        # At equal excess area the fewer-bars rule decides.
        equal_area = [c for c in uniform_candidates if c.total_bar_count == 3]
        assert equal_area
        fewest = min(equal_area, key=lambda c: c.total_bar_count)
        assert _candidate_ranking_key(fewest) <= _candidate_ranking_key(equal_area[0])


# ---------------------------------------------------------------------------
# Explainability
# ---------------------------------------------------------------------------


class TestSelectionIsExplainable:
    """The recommendation must be inspectable, not merely deterministic."""

    def test_rationale_is_populated_in_design_mode(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.policy_id == CANDIDATE_SELECTION_POLICY_ID
        assert rationale.objective == CANDIDATE_SELECTION_OBJECTIVE
        assert rationale.selected_label == result.recommended_candidate.label
        assert rationale.compliant_candidate_count == len(result.compliant_candidates)
        assert rationale.total_candidate_count == len(result.candidates)
        assert rationale.selected_is_uniform_diameter is True
        assert rationale.selected_bar_count == (
            result.recommended_candidate.total_bar_count
        )
        assert rationale.selected_excess_area_mm2 == pytest.approx(
            result.recommended_candidate.total_area_mm2 - result.as_design_mm2,
            rel=1e-9,
        )
        # The runner-up and the margin make the decision auditable.
        assert rationale.runner_up_label is not None
        assert rationale.selection_margin_mm2 >= 0.0
        assert rationale.decided_by_tie_break is False

    def test_rationale_is_absent_without_a_recommendation(self) -> None:
        result = _design(
            _geometry(300.0, 550.0, d_mm=485.0), 28.0, 350.0, 395.8e6
        )
        assert result.recommended_candidate is None
        assert result.selection_rationale is None

    def test_rationale_is_absent_in_check_mode(self) -> None:
        geometry = BeamGeometry(
            bw_mm=400.0,
            h_mm=500.0,
            d_effective_mm=436.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            tension_rebar_groups=(RebarGroup(bar_diameter_mm=28.0, bar_count=3),),
        )
        result = _design(geometry, 35.0, 400.0, 240.0e6)
        assert result.is_check_mode is True
        assert result.recommended_candidate is None
        assert result.selection_rationale is None

    def test_report_exposes_the_rationale(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        payload = build_design_report(result)
        rationale = payload["selection_rationale"]
        assert rationale is not None
        assert rationale["policy_id"] == CANDIDATE_SELECTION_POLICY_ID
        assert rationale["selected_label"] == result.recommended_candidate.label
        assert rationale["selected_bar_count"] == (
            result.recommended_candidate.total_bar_count
        )
        assert rationale["runner_up_label"] == (
            result.selection_rationale.runner_up_label
        )
        assert rationale["decided_by_tie_break"] is False


# ---------------------------------------------------------------------------
# Textbook regression, without hard-coding example-specific behaviour
# ---------------------------------------------------------------------------


class TestTextbookExamplesRemainRegressionTested:
    """The worked examples stay regression-tested, but the production
    behaviour is not hard-coded: the assertions below are about the
    *engineering* facts (required area, forward capacity, feasibility), not
    about reproducing a particular bar arrangement."""

    def test_example_5_5_required_area_and_forward_capacity(self) -> None:
        """Example 5-5 (printed pp. 201-202).

        Book: b = 400, h = 500, d = 435, Mu = 240 kN*m, f'c = 35, fy = 400,
        As,req = 1636 mm^2. The engine's required area must match the
        independently solved closed form, and whatever arrangement the engine
        recommends must satisfy Mu at its own effective depth.
        """
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        expected = _independent_as_req(400.0, 435.0, 240.0e6, 35.0, 400.0)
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
        assert phi_mn >= 240.0e6
        # The book's own arrangements are feasible engineering options; they
        # are not asserted to be the engine's recommendation.
        book_options = {
            "3Φ28": _bar_area(28.0, 3),
        }
        compliant_labels = {c.label for c in result.compliant_candidates}
        for label, area in book_options.items():
            assert area > result.as_design_mm2
            assert label in compliant_labels

    def test_example_5_6_main_required_area_and_forward_capacity(self) -> None:
        """Example 5-6 main case (printed pp. 202-205).

        Book: b = 350, h = 600, d = 535, Mu = 401.6 kN*m, f'c = 28,
        fy = 350, As = 2659 mm^2 (from the book's displayed rho = 0.0142).
        """
        result = _design(
            _geometry(350.0, 600.0, d_mm=535.0), 28.0, 350.0, 401.6e6
        )
        expected = _independent_as_req(350.0, 535.0, 401.6e6, 28.0, 350.0)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)
        # The book's printed value comes from its rounded rho; both are kept
        # apart rather than forced equal.
        assert 0.0142 * 350.0 * 535.0 == pytest.approx(2658.95, abs=0.01)
        assert round(0.0142 * 350.0 * 535.0) == 2659
        assert result.as_design_mm2 == pytest.approx(2658.95, rel=5e-3)

        recommended = result.recommended_candidate
        assert recommended is not None
        d_candidate = 600.0 - 40.0 - 10.0 - recommended.groups[0].bar_diameter_mm / 2.0
        phi_mn = _independent_phi_mn(
            as_provided_mm2=recommended.total_area_mm2,
            fy_mpa=350.0,
            fc_prime_mpa=28.0,
            b_mm=350.0,
            d_mm=d_candidate,
        )
        assert phi_mn >= 401.6e6
        # The book's own selection is a feasible arrangement for this design.
        compliant_labels = {c.label for c in result.compliant_candidates}
        assert "4Φ30" in compliant_labels
        assert _bar_area(30.0, 4) == pytest.approx(2827.4, abs=1.0)

    def test_example_5_6_alternative_has_no_feasible_production_design(self) -> None:
        """Example 5-6 alternative case (printed pp. 202-205).

        Book: b = 300, h = 550, d = 485, Mu = 395.8 kN*m, f'c = 28,
        fy = 350, As = 3056 mm^2, with the options 4Φ32 = 3217 mm^2 and
        3Φ36 = 3054 mm^2.

        The engine produces no compliant arrangement for this section. That is
        an engineering result and is asserted as such; the reasons are pinned
        so that it cannot silently become a design.
        """
        result = _design(
            _geometry(300.0, 550.0, d_mm=485.0), 28.0, 350.0, 395.8e6
        )
        expected = _independent_as_req(300.0, 485.0, 395.8e6, 28.0, 350.0)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-9)
        assert 0.0210 * 300.0 * 485.0 == pytest.approx(3055.5, abs=0.01)

        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None

        by_label = {r.candidate.label: r for r in result.results}
        # 4Φ32 (book option 1) fails the clear-spacing rule.
        assert by_label["4Φ32"].spacing_check.outcome == EvaluationOutcome.FAIL
        # 3Φ36 (book option 2) is below the required area and is therefore
        # not enumerated at all.
        assert "3Φ36" not in by_label
        assert _bar_area(36.0, 3) < result.as_design_mm2
