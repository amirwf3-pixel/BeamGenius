"""Focused integration tests for BG-TRANS-RECT-TIE-001 in design_orchestration.

These tests verify that the rectangular-tie unrestrained-bar spacing check
(Clause 9-21-6-2-4-ب) is correctly integrated into the candidate pipeline,
with proper NOT_APPLICABLE, BLOCKED, PASS, and FAIL handling.
"""

from __future__ import annotations

import math
import pytest

from beamgenius.domain.enums import (
    EvaluationOutcome,
    FlangeCondition,
    SectionType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.engine.design_orchestration import (
    run_design_orchestration,
    _evaluate_rect_tie_unrestrained_bar_spacing,
)


@pytest.fixture
def geometry() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
    )


@pytest.fixture
def concrete() -> ConcreteMaterial:
    return ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)


@pytest.fixture
def rebar() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)


class TestRectTieUnrestrainedNotApplicable:
    """Test NOT_APPLICABLE handling for n <= 2 bars."""

    def test_two_bars_not_applicable(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """Two bars: n=2 → NOT_APPLICABLE (both corner-restrained)."""
        result = run_design_orchestration(
            geometry, concrete, rebar,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        two_bar_candidates = [c for c in result.results if c.candidate.total_bar_count == 2]
        assert len(two_bar_candidates) > 0
        for cr in two_bar_candidates:
            assert cr.rect_tie_unrestrained_check is not None
            assert cr.rect_tie_unrestrained_check.outcome == EvaluationOutcome.NOT_APPLICABLE
            assert "n <= 2" in cr.rect_tie_unrestrained_check.message

    def test_one_bar_not_applicable(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """Single bar: n=1 → NOT_APPLICABLE (all bars corner-restrained).

        The catalog enforces min_bars=2 by default, so single-bar candidates
        don't arise through the candidate pipeline. Test the function directly.
        """
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=1, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome == EvaluationOutcome.NOT_APPLICABLE
        assert "n <= 2" in step.message


class TestRectTieUnrestrainedPass:
    """Test PASS scenarios for n >= 3."""

    def test_three_bars_pass(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """Three bars: governing spacing = 1*gap; gap large enough → PASS."""
        result = run_design_orchestration(
            geometry, concrete, rebar,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        three_bar_candidates = [c for c in result.results if c.candidate.total_bar_count == 3]
        assert len(three_bar_candidates) > 0
        for cr in three_bar_candidates:
            assert cr.rect_tie_unrestrained_check is not None
            assert cr.rect_tie_unrestrained_check.outcome == EvaluationOutcome.PASS
            assert "bar_count" in cr.rect_tie_unrestrained_check.intermediate_values
            assert cr.rect_tie_unrestrained_check.intermediate_values["bar_count"] == 3.0
            assert "governing_multiplier" in cr.rect_tie_unrestrained_check.intermediate_values
            assert cr.rect_tie_unrestrained_check.intermediate_values["governing_multiplier"] == 1.0
            assert "governing_clear_spacing_mm" in cr.rect_tie_unrestrained_check.intermediate_values

    def test_four_bars_multiplied_correctly(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """Four bars: governing spacing = 1*gap (floor(3/2)=1)."""
        # Use direct function call to test the multiplier for n=4
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=4, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=600.0,  # large beam, large gap
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.FAIL)
        assert step.intermediate_values["governing_multiplier"] == 1.0

    def test_five_bars_multiplied_correctly(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """Five bars: governing spacing = 2*gap (floor(4/2)=2)."""
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=5, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.FAIL)
        assert step.intermediate_values["governing_multiplier"] == 2.0
        assert "governing_clear_spacing_mm" in step.intermediate_values
        assert "gap_mm" in step.intermediate_values

    def test_six_bars_multiplied_correctly(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """Six bars: governing spacing = 2*gap (floor(5/2)=2)."""
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=6, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.FAIL)
        assert step.intermediate_values["governing_multiplier"] == 2.0


class TestRectTieUnrestrainedBoundary:
    """Test exact 150 mm boundary behavior."""

    def test_exactly_150mm_pass(
        self,
    ) -> None:
        """Governing spacing exactly 150 mm → PASS (limit is ≤ 150)."""
        # For n=3, governing = 1*gap. We need gap = 150 mm.
        # gap = (bw - 2*cover - 2*stirrup - 3*db) / 2
        # 150 = (bw - 80 - 20 - 60) / 2 → bw = 460
        groups = (RebarGroup(bar_diameter_mm=20.0, bar_count=3, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=460.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome == EvaluationOutcome.PASS
        assert step.intermediate_values["gap_mm"] == pytest.approx(150.0)
        assert step.intermediate_values["governing_clear_spacing_mm"] == pytest.approx(150.0)

    def test_just_over_150mm_fail(
        self,
    ) -> None:
        """Governing spacing 151 mm → FAIL (> 150)."""
        # bw=462 → gap = (462-80-20-60)/2 = 151
        groups = (RebarGroup(bar_diameter_mm=20.0, bar_count=3, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=462.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome == EvaluationOutcome.FAIL
        diag_codes = [d.code for d in step.diagnostics]
        assert "RECT_TIE_UNRESTRAINED_SPACING_EXCEEDS_LIMIT" in diag_codes
        assert step.intermediate_values["governing_clear_spacing_mm"] == pytest.approx(151.0)


class TestRectTieUnrestrainedZeroGap:
    """Test zero/negative derived clear gap → INVALID_INPUT, never PASS.

    _compute_clear_horizontal_spacing_mm returns 0.0 when the numerator
    (bw - 2*cover - 2*stirrup - n*db) is <= 0. The verified evaluator then
    rejects the zero/negative value via _require_positive, so the outcome
    is INVALID_INPUT — never PASS. This is a regression guard: a zero gap
    must never be silently accepted as compliant.
    """

    def test_zero_gap_returns_invalid_input_not_pass(
        self,
    ) -> None:
        """Zero derived clear gap → INVALID_INPUT (never PASS).

        3 bars of 25 mm in a 160 mm beam:
        numerator = 160 - 2*40 - 2*10 - 3*25 = 160 - 80 - 20 - 75 = -15
        _compute_clear_horizontal_spacing_mm returns 0.0 (numerator <= 0).
        evaluate_rect_tie_unrestrained_spacing rejects 0.0 via _require_positive.
        """
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=3, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=160.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome == EvaluationOutcome.INVALID_INPUT
        diag_codes = [d.code for d in step.diagnostics]
        assert "INVALID_UNRESTRAINED_BAR_CLEAR_SPACING_MM" in diag_codes
        assert step.intermediate_values["gap_mm"] == 0.0
        assert step.outcome != EvaluationOutcome.PASS

    def test_negative_numerator_also_invalid_input(
        self,
    ) -> None:
        """Negative numerator (bars physically cannot fit) → INVALID_INPUT.

        8 bars of 25 mm in a 250 mm beam:
        numerator = 250 - 80 - 20 - 200 = -50
        _compute_clear_horizontal_spacing_mm returns 0.0.
        """
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=8, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=250.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome == EvaluationOutcome.INVALID_INPUT
        diag_codes = [d.code for d in step.diagnostics]
        assert "INVALID_UNRESTRAINED_BAR_CLEAR_SPACING_MM" in diag_codes
        assert step.outcome != EvaluationOutcome.PASS


class TestRectTieUnrestrainedBlocked:
    """Test UNVERIFIED_RULE_BLOCKED for unsupported layouts."""

    def test_multi_layer_blocked(
        self,
    ) -> None:
        """Multi-layer arrangement: UNVERIFIED_RULE_BLOCKED."""
        multi_layer_groups = (
            RebarGroup(bar_diameter_mm=25.0, bar_count=4, layer_index=1),
            RebarGroup(bar_diameter_mm=25.0, bar_count=4, layer_index=2),
        )
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=multi_layer_groups,
            is_bundled=False,
        )
        assert step.outcome == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        diag_codes = [d.code for d in step.diagnostics]
        assert "UNSUPPORTED_CONFIGURATION" in diag_codes
        assert "multi-layer" in step.message.lower()

    def test_bundled_blocked(
        self,
    ) -> None:
        """Bundled bars: UNVERIFIED_RULE_BLOCKED."""
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=3, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=True,
        )
        assert step.outcome == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        diag_codes = [d.code for d in step.diagnostics]
        assert "UNVERIFIED_BUNDLE_RULE" in diag_codes

    def test_missing_cover_blocked(
        self,
    ) -> None:
        """Missing clear_cover_mm: UNVERIFIED_RULE_BLOCKED."""
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=3, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=None,  # missing
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        diag_codes = [d.code for d in step.diagnostics]
        assert "MISSING_UNRESTRAINED_BAR_CLEAR_SPACING" in diag_codes

    def test_missing_stirrup_blocked(
        self,
    ) -> None:
        """Missing stirrup_diameter_mm: UNVERIFIED_RULE_BLOCKED."""
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=3, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=None,  # missing
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.outcome == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        diag_codes = [d.code for d in step.diagnostics]
        assert "MISSING_UNRESTRAINED_BAR_CLEAR_SPACING" in diag_codes


class TestRectTieUnrestrainedGapComputation:
    """Test the gap computation and governing spacing derivation."""

    def test_gap_computation_surface_to_surface(
        self,
    ) -> None:
        """Verify _compute_clear_horizontal_spacing_mm returns surface-to-surface gap.

        For 3 bars of 25 mm in a 300 mm beam with cover=40, stirrup=10:
        numerator = 300 - 2*40 - 2*10 - 3*25 = 300 - 80 - 20 - 75 = 125
        gap = 125 / 2 = 62.5 mm
        governing = floor((3-1)/2) * 62.5 = 1 * 62.5 = 62.5 mm
        """
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=3, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.intermediate_values["gap_mm"] == pytest.approx(62.5)
        assert step.intermediate_values["governing_clear_spacing_mm"] == pytest.approx(62.5)
        assert step.outcome == EvaluationOutcome.PASS  # 62.5 <= 150

    def test_five_bars_governing_spacing(
        self,
    ) -> None:
        """Five bars: governing = 2 * gap (middle bar is 2 gaps from corners).

        For 5 bars of 25 mm in 300 mm beam:
        numerator = 300 - 80 - 20 - 125 = 75
        gap = 75 / 4 = 18.75
        governing = floor(4/2) * 18.75 = 2 * 18.75 = 37.5 mm
        """
        groups = (RebarGroup(bar_diameter_mm=25.0, bar_count=5, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        assert step.intermediate_values["gap_mm"] == pytest.approx(18.75)
        assert step.intermediate_values["governing_clear_spacing_mm"] == pytest.approx(37.5)
        assert step.intermediate_values["governing_multiplier"] == 2.0
        assert step.outcome == EvaluationOutcome.PASS  # 37.5 <= 150

    def test_rejects_cover_plus_stirrup_formula(
        self,
    ) -> None:
        """Confirm clear_cover_mm + stirrup_diameter_mm is NOT used.

        The wrong formula (cover + stirrup = 40 + 10 = 50 mm) would silently
        PASS for many layouts that should FAIL. The correct formula uses
        floor((n-1)/2) * gap. For 7 bars of 18 mm in 300 mm beam:
        numerator = 300 - 80 - 20 - 126 = 74
        gap = 74 / 6 = 12.33
        governing = floor(6/2) * 12.33 = 3 * 12.33 = 37.0 mm
        The wrong formula would give 50 mm — both PASS here, but the intermediate
        value must show the correct governing_clear_spacing_mm, not cover+stirrup.
        """
        groups = (RebarGroup(bar_diameter_mm=18.0, bar_count=7, layer_index=1),)
        step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=300.0,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            candidate_groups=groups,
            is_bundled=False,
        )
        gap_mm = step.intermediate_values["gap_mm"]
        expected_governing = math.floor((7 - 1) / 2) * gap_mm
        assert step.intermediate_values["governing_clear_spacing_mm"] == pytest.approx(expected_governing)
        # The governing spacing must NOT be cover + stirrup (50.0)
        assert step.intermediate_values["governing_clear_spacing_mm"] != 50.0


class TestRectTieIntegrationPreservation:
    """Test that integration preserves existing behavior."""

    def test_flexural_compliance_unaffected(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """rect_tie check must not affect is_compliant (flexural compliance only).

        is_compliant reflects spacing + cover + capacity only.
        """
        result = run_design_orchestration(
            geometry, concrete, rebar,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        assert len(result.results) > 0
        for cr in result.results:
            assert cr.rect_tie_unrestrained_check is not None
            assert cr.rect_tie_unrestrained_check.rule_id == "BG-TRANS-RECT-TIE-001"
            # is_compliant is determined by spacing/cover/capacity only
            expected_compliant = (
                cr.spacing_check.outcome == EvaluationOutcome.PASS
                and cr.cover_check.outcome == EvaluationOutcome.PASS
                and cr.capacity_check.outcome == EvaluationOutcome.PASS
            )
            assert cr.is_compliant == expected_compliant

    def test_rect_tie_trace_step_populated(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """Every candidate result must have rect_tie_unrestrained_check populated."""
        result = run_design_orchestration(
            geometry, concrete, rebar,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        assert len(result.results) > 0
        for cr in result.results:
            assert cr.rect_tie_unrestrained_check is not None
            assert cr.rect_tie_unrestrained_check.rule_id == "BG-TRANS-RECT-TIE-001"
            assert cr.rect_tie_unrestrained_check.unit == "mm"
