"""Focused tests for evaluate_tie_spacing_by_frame_type() dispatcher.

This dispatcher is the single authoritative routing point for tie-spacing
rules based on ``SeismicFrameType``. Tests verify routing correctness,
input forwarding, diagnostic conventions, and safety guards.

Routing map:
  - ``None``         → ``evaluate_tie_spacing`` (general, Clause 9-21-6-2-1)
  - ``ORDINARY``     → ``evaluate_tie_spacing`` (general, Clause 9-21-6-2-1)
  - ``MEDIUM_DUCTILITY`` → ``evaluate_seismic_tie_spacing_medium`` (9-20-5-2-3-2) —
    BLOCKED / VERIFY_PENDING, so the route always returns UNVERIFIED_RULE_BLOCKED
  - ``HIGH_DUCTILITY``   → ``evaluate_seismic_tie_spacing_high`` (9-20-6-2-3-2-ب) —
    BLOCKED / VERIFY_PENDING, so the route always returns UNVERIFIED_RULE_BLOCKED

Both seismic rules were demoted on 2026-10-18 because the source's first limit
term («ارتفاع موثر مقطع», the effective section height) is undefined by Mabhas 9.
The dispatcher still routes correctly, but MEDIUM/HIGH can never PASS or FAIL
until the term is defined and the rules are re-promoted.
"""

from __future__ import annotations

import pytest

from beamgenius.domain.enums import EvaluationOutcome, JurisdictionMode, SeismicFrameType
from beamgenius.engine.design_orchestration import evaluate_tie_spacing_by_frame_type
from beamgenius.engine.transverse_reinforcement_mabhas9 import (
    RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001,
    RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001,
    RULE_BG_TRANS_TIE_SPACING_001,
)


def _assert_fail_closed(step: object, rule_id: str) -> None:
    """The seismic tie-spacing routes must never report PASS/FAIL.

    Both rules are VERIFY_PENDING with execution_allowed=False because the
    source's effective-section-height term is undefined. Every MEDIUM/HIGH
    call must therefore come back blocked at the central gatekeeper.
    """
    assert step.rule_id == rule_id  # type: ignore[attr-defined]
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED  # type: ignore[attr-defined]
    assert step.final_result is None  # type: ignore[attr-defined]
    assert any(  # type: ignore[attr-defined]
        d.code == "UNVERIFIED_STATUS_BLOCKED" for d in step.diagnostics
    )


# ============================================================================
# Test 1: None preserves current general-evaluator behavior
# ============================================================================

class TestNonePreservesGeneralBehavior:
    """When seismic_frame_type is None, the general evaluator is invoked."""

    def test_none_routes_to_general_rule(self) -> None:
        """None → evaluate_tie_spacing (RuleReference BG-TRANS-TIE-SPACING-001)."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=None,
            provided_clear_spacing_mm=80.0,
            provided_center_to_center_spacing_mm=100.0,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
        )
        assert step.rule_id == RULE_BG_TRANS_TIE_SPACING_001.rule_id
        assert step.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.FAIL)

    def test_none_with_missing_inputs_returns_blocked(self) -> None:
        """None routing still requires inputs; missing → BLOCKED."""
        step = evaluate_tie_spacing_by_frame_type(seismic_frame_type=None)
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.rule_id == RULE_BG_TRANS_TIE_SPACING_001.rule_id
        assert any(
            d.code == "MISSING_PROVIDED_CLEAR_SPACING" for d in step.diagnostics
        )

    def test_none_docstring_warning_present(self) -> None:
        """The dispatcher docstring must warn that None is temporary."""
        import beamgenius.engine.design_orchestration as mod

        assert "temporary" in mod.evaluate_tie_spacing_by_frame_type.__doc__
        assert "None" in mod.evaluate_tie_spacing_by_frame_type.__doc__


# ============================================================================
# Test 2: ORDINARY selects the general evaluator
# ============================================================================

class TestOrdinaryRoutesToGeneral:
    """SeismicFrameType.ORDINARY → evaluate_tie_spacing (general rule)."""

    def test_ordinary_routes_to_general_rule(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.ORDINARY,
            provided_clear_spacing_mm=80.0,
            provided_center_to_center_spacing_mm=100.0,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
        )
        assert step.rule_id == RULE_BG_TRANS_TIE_SPACING_001.rule_id
        assert step.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.FAIL)

    def test_ordinary_with_missing_inputs_returns_blocked(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.ORDINARY
        )
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.rule_id == RULE_BG_TRANS_TIE_SPACING_001.rule_id
        assert any(
            d.code == "MISSING_PROVIDED_CLEAR_SPACING" for d in step.diagnostics
        )


# ============================================================================
# Test 3: MEDIUM_DUCTILITY selects the medium evaluator when inputs available
# ============================================================================

class TestMediumDuctilityRouting:
    """SeismicFrameType.MEDIUM_DUCTILITY → evaluate_seismic_tie_spacing_medium.

    The medium rule is BLOCKED / VERIFY_PENDING (undefined effective section
    height), so the route always returns a blocked step — never PASS/FAIL and
    never one of the evaluator's own MISSING_* diagnostics.
    """

    def test_medium_blocks_with_full_inputs(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=150.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)

    def test_medium_blocks_even_when_spacing_would_exceed(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=500.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)

    def test_medium_blocks_when_tie_diameter_missing(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            provided_spacing_mm=150.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)

    def test_medium_blocks_when_section_height_missing(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=150.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)

    def test_medium_blocked_under_mostofinejad_jurisdiction(self) -> None:
        """Blocked by the status gate before jurisdiction is ever considered."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=150.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)


# ============================================================================
# Test 4: HIGH_DUCTILITY selects the high evaluator when inputs available
# ============================================================================

class TestHighDuctilityRouting:
    """SeismicFrameType.HIGH_DUCTILITY → evaluate_seismic_tie_spacing_high.

    The high rule is BLOCKED / VERIFY_PENDING (undefined effective section
    height), so the route always returns a blocked step — never PASS/FAIL and
    never one of the evaluator's own MISSING_*/gap diagnostics.
    """

    def test_high_blocks_with_full_inputs_low_fy(self) -> None:
        """f_y=400 MPa, non-bundled would hit the 6*d_b branch — now blocked."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=400.0,
            is_bundled=False,
            provided_center_to_center_spacing_mm=96.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)

    def test_high_blocks_with_full_inputs_520_non_bundled(self) -> None:
        """f_y=520 MPa, non-bundled would hit the 5*d_b branch — now blocked."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=520.0,
            is_bundled=False,
            provided_center_to_center_spacing_mm=80.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)

    def test_high_blocks_when_is_bundled_is_none(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=400.0,
            is_bundled=None,  # Not available in the model
            provided_center_to_center_spacing_mm=100.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)

    def test_high_blocks_when_yield_strength_missing(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=None,
            is_bundled=False,
            provided_center_to_center_spacing_mm=100.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)

    def test_high_blocked_under_mostofinejad_jurisdiction(self) -> None:
        """Blocked by the status gate before jurisdiction is ever considered."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=400.0,
            is_bundled=False,
            provided_center_to_center_spacing_mm=96.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)


# ============================================================================
# Test 5: High-ductility routing blocks when is_bundled is unavailable
# ============================================================================

class TestHighIsBundledUnavailable:
    """The high rule is fail-closed regardless of is_bundled."""

    def test_is_bundled_none_returns_blocked_not_pass(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=400.0,
            is_bundled=None,
            provided_center_to_center_spacing_mm=96.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)

    def test_is_bundled_true_520_returns_blocked(self) -> None:
        """Bundled bars at f_y=520 MPa were already unsupported; now the whole
        rule is blocked at the status gate."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=520.0,
            is_bundled=True,
            provided_center_to_center_spacing_mm=80.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)


# ============================================================================
# Test 6: Empty longitudinal bar groups block cleanly without raising
# ============================================================================

class TestEmptyLongitudinalGroups:
    """When no tension_rebar_groups are present, min/max bar diameter is None.

    The seismic routes are blocked either way, so these cases must still come
    back blocked rather than raising or silently passing.
    """

    def test_high_blocks_without_bar_diameter(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=None,
            longitudinal_yield_strength_mpa=400.0,
            is_bundled=False,
            provided_center_to_center_spacing_mm=96.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)

    def test_medium_blocks_without_bar_diameter(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=None,
            tie_diameter_mm=12.0,
            provided_spacing_mm=150.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)


# ============================================================================
# Test 7: Missing stirrup layout blocks seismic spacing checks cleanly
# ============================================================================

class TestMissingStirrupLayout:
    """When provided_spacing_mm is None, seismic routes still BLOCK cleanly."""

    def test_medium_blocks_without_provided_spacing(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=None,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)

    def test_high_blocks_without_provided_spacing(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=400.0,
            is_bundled=False,
            provided_center_to_center_spacing_mm=None,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)


# ============================================================================
# Test 8: Unsupported classification does not silently invoke general evaluator
# ============================================================================

class TestUnsupportedClassification:
    """A value that is not a SeismicFrameType and not None must not fall
    through to the general evaluator silently.

    The dispatcher uses isinstance() to reject any non-None value that is
    not an actual SeismicFrameType instance. This prevents str enum members
    from accidentally matching raw strings (e.g., "ORDINARY").
    """

    def test_raw_string_ordinary_rejected(self) -> None:
        """Raw string "ORDINARY" must NOT match SeismicFrameType.ORDINARY."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type="ORDINARY",  # type: ignore[arg-type]
            provided_clear_spacing_mm=80.0,
            provided_center_to_center_spacing_mm=100.0,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert any(
            d.code == "INVALID_SEISMIC_FRAME_TYPE" for d in step.diagnostics
        )

    def test_raw_string_unknown_rejected(self) -> None:
        """Raw string "UNKNOWN" must be rejected, not silently routed."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type="UNKNOWN",  # type: ignore[arg-type]
            provided_clear_spacing_mm=80.0,
            provided_center_to_center_spacing_mm=100.0,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert any(
            d.code == "INVALID_SEISMIC_FRAME_TYPE" for d in step.diagnostics
        )

    def test_integer_rejected(self) -> None:
        """Integer 42 cannot be cast to SeismicFrameType; must be rejected."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=42,  # type: ignore[arg-type]
            provided_clear_spacing_mm=80.0,
            provided_center_to_center_spacing_mm=100.0,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert any(
            d.code == "INVALID_SEISMIC_FRAME_TYPE" for d in step.diagnostics
        )

    def test_invalid_step_carries_correct_rule_id(self) -> None:
        """The INVALID_INPUT step must carry the general tie-spacing rule ID."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type="ORDINARY",  # type: ignore[arg-type]
            provided_clear_spacing_mm=80.0,
        )
        assert step.rule_id == "BG-TRANS-TIE-SPACING-001"


# ============================================================================
# Test 9: Longitudinal-bar spacing is not confused with stirrup spacing
# ============================================================================

class TestSpacingSemanticsDistinct:
    """The dispatcher must NOT feed stirrup spacing into longitudinal-bar
    spacing inputs or vice versa.

    For the general evaluator, provided_clear_spacing_mm and
    provided_center_to_center_spacing_mm refer to **longitudinal bar**
    spacing. For seismic evaluators, provided_spacing_mm (medium) and
    provided_center_to_center_spacing_mm (high) refer to **stirrup/tie**
    spacing.

    This test verifies that passing only stirrup spacing to the general
    evaluator's longitudinal-bar parameters does not produce a false PASS.
    """

    def test_stirrup_spacing_not_passed_as_longitudinal_clear(self) -> None:
        """If we pass stirrup cc spacing as longitudinal clear spacing with
        a small longitudinal bar diameter, the general evaluator should
        BLOCK or FAIL — not silently PASS because of conflated inputs."""
        # Use only stirrup-type spacing values for the general evaluator;
        # the general evaluator requires longitudinal bar clear spacing.
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.ORDINARY,
            provided_clear_spacing_mm=None,  # Not a stirrup spacing value
            provided_center_to_center_spacing_mm=None,  # Not a stirrup spacing value
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
        )
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert any(
            d.code == "MISSING_PROVIDED_CLEAR_SPACING" for d in step.diagnostics
        )

    def test_medium_uses_provided_spacing_for_tie_not_longitudinal(self) -> None:
        """The medium evaluator receives provided_spacing_mm as tie cc spacing,
        not longitudinal bar spacing. Verify it routes correctly and stays
        fail-closed."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=150.0,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)
        assert step.normalized_inputs["provided_spacing_mm"] == 150.0


# ============================================================================
# Test 10: Verify exact forwarded arguments via normalized_inputs
# ============================================================================

class TestNormalizedInputsForwarding:
    """Verify that arguments are forwarded exactly to the underlying evaluator,
    not just that the evaluator ran.

    Every evaluator stores its raw inputs in ``normalized_inputs`` on the
    returned CalculationTraceStep. We assert the exact values to confirm
    no argument is dropped, renamed, or silently defaulted.
    """

    def test_ordinary_forwards_all_general_inputs(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.ORDINARY,
            provided_clear_spacing_mm=80.0,
            provided_center_to_center_spacing_mm=100.0,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.rule_id == RULE_BG_TRANS_TIE_SPACING_001.rule_id
        ni = step.normalized_inputs
        assert ni["provided_clear_spacing_mm"] == 80.0
        assert ni["provided_center_to_center_spacing_mm"] == 100.0
        assert ni["aggregate_size_mm"] == 19.0
        assert ni["longitudinal_bar_diameter_mm"] == 16.0
        assert ni["transverse_bar_diameter_mm"] == 10.0
        assert ni["smallest_member_dimension_mm"] == 200.0

    def test_none_forwards_all_general_inputs(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=None,
            provided_clear_spacing_mm=80.0,
            provided_center_to_center_spacing_mm=100.0,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
        )
        assert step.rule_id == RULE_BG_TRANS_TIE_SPACING_001.rule_id
        ni = step.normalized_inputs
        assert ni["provided_clear_spacing_mm"] == 80.0
        assert ni["aggregate_size_mm"] == 19.0
        assert ni["longitudinal_bar_diameter_mm"] == 16.0

    def test_medium_forwards_all_medium_inputs(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=150.0,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.rule_id == RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id
        ni = step.normalized_inputs
        assert ni["section_height_mm"] == 600.0
        assert ni["longitudinal_bar_diameter_mm"] == 30.0
        assert ni["tie_diameter_mm"] == 12.0
        assert ni["provided_spacing_mm"] == 150.0

    def test_high_forwards_all_high_inputs(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=400.0,
            is_bundled=False,
            provided_center_to_center_spacing_mm=96.0,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.rule_id == RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id
        ni = step.normalized_inputs
        assert ni["section_height_mm"] == 600.0
        assert ni["smallest_longitudinal_bar_diameter_mm"] == 16.0
        assert ni["longitudinal_yield_strength_mpa"] == 400.0
        assert ni["is_bundled"] is False
        assert ni["provided_center_to_center_spacing_mm"] == 96.0

    def test_jurisdiction_mode_is_passed_through_medium(self) -> None:
        """Jurisdiction mode is forwarded; the status gate blocks first."""
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=150.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)


# ============================================================================
# Test 11: Integration-level call from continuous-design (design_orchestration)
# ============================================================================

class TestContinuousDesignCallSite:
    """Verify that the production call site in _evaluate_continuous_shear_domain
    passes None for unavailable inputs and does not conflate spacing semantics.

    This test constructs a BeamGeometry with seismic_frame_type=None (the
    current default) and calls the dispatcher the same way the production
    code does, then verifies that all stirrup/provided-spacing inputs are
    None and the outcome is UNVERIFIED_RULE_BLOCKED (not a false PASS).
    """

    def test_continuous_call_preserves_none_spacing_and_does_not_pass(
        self,
    ) -> None:
        """Mirror the exact production call from _evaluate_continuous_shear_domain.

        In continuous-design mode:
          - seismic_frame_type comes from geometry.seismic_frame_type (defaults to None)
          - tie_diameter_mm=None (we're designing, not verifying)
          - provided_clear_spacing_mm=None (not a verification context)
          - provided_center_to_center_spacing_mm=None (not a verification context)
          - provided_spacing_mm=None (not a verification context)
          - longitudinal_yield_strength_mpa=None (not available at this call site)
          - is_bundled=None (not tracked in model)
        """
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=None,
            section_height_mm=500.0,
            smallest_longitudinal_bar_diameter_mm=None,  # empty groups in continuous mode
            longitudinal_bar_diameter_mm=None,
            tie_diameter_mm=None,
            provided_clear_spacing_mm=None,
            provided_center_to_center_spacing_mm=None,
            aggregate_size_mm=19.0,
            transverse_bar_diameter_mm=None,  # no provided tie dia in design mode
            smallest_member_dimension_mm=300.0,
            longitudinal_yield_strength_mpa=None,
            is_bundled=None,
            provided_spacing_mm=None,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        # Must be BLOCKED — we're designing, not verifying
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.rule_id == RULE_BG_TRANS_TIE_SPACING_001.rule_id
        # Must NOT silently pass by fabricating a spacing value
        assert step.final_result is None

    def test_continuous_call_no_stirrup_spacing_confused_with_longitudinal(
        self,
    ) -> None:
        """Explicitly verify that none of the seismic spacing inputs receive
        a value when in None/ordinary mode — confirming no semantic mixing."""
        # In the production call site, all provided_spacing_* and
        # provided_clear_spacing_* are None. The dispatcher must forward
        # these None values unchanged, not substitute stirrup spacing.
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.ORDINARY,
            provided_clear_spacing_mm=None,
            provided_center_to_center_spacing_mm=None,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=None,
            smallest_member_dimension_mm=200.0,
        )
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        ni = step.normalized_inputs
        assert ni["provided_clear_spacing_mm"] is None
        assert ni["provided_center_to_center_spacing_mm"] is None
        # These longitudinal-bar spacing inputs must remain None
        # (not accidentally set to a stirrup spacing value)


# ============================================================================
# Test 12: MOSTOFINEJAD_METHODOLOGY_ONLY behavior remains governed by evaluators
# ============================================================================

class TestJurisdictionModeGovernance:
    """Under MOSTOFINEJAD_METHODOLOGY_ONLY, all seismic tie-spacing routes block.

    The general (non-seismic) rule blocks with JURISDICTION_BLOCKED. The two
    seismic rules are already blocked by their VERIFY_PENDING status, so they
    return UNVERIFIED_RULE_BLOCKED with code UNVERIFIED_STATUS_BLOCKED.
    """

    def test_medium_jurisdiction_blocked(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            section_height_mm=600.0,
            longitudinal_bar_diameter_mm=30.0,
            tie_diameter_mm=12.0,
            provided_spacing_mm=150.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id)

    def test_high_jurisdiction_blocked(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.HIGH_DUCTILITY,
            section_height_mm=600.0,
            smallest_longitudinal_bar_diameter_mm=16.0,
            longitudinal_yield_strength_mpa=400.0,
            is_bundled=False,
            provided_center_to_center_spacing_mm=96.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        _assert_fail_closed(step, RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id)

    def test_general_jurisdiction_blocked(self) -> None:
        step = evaluate_tie_spacing_by_frame_type(
            seismic_frame_type=SeismicFrameType.ORDINARY,
            provided_clear_spacing_mm=80.0,
            provided_center_to_center_spacing_mm=100.0,
            aggregate_size_mm=19.0,
            longitudinal_bar_diameter_mm=16.0,
            transverse_bar_diameter_mm=10.0,
            smallest_member_dimension_mm=200.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        assert step.outcome is EvaluationOutcome.JURISDICTION_BLOCKED
        assert step.rule_id == RULE_BG_TRANS_TIE_SPACING_001.rule_id
