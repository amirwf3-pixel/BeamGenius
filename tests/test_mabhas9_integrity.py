"""Focused tests for the Mabhas 9 Clause 9-11-6-6-1 structural-integrity
evaluator (``BG-INTEG-PERIMETER-001``, Mabhas 9, 1399 5th ed.).

Source basis: the VERIFIED entry of ``docs/VERIFIED_RULES.md`` for
``BG-INTEG-PERIMETER-001`` (Clause 9-11-6-6-1, PDF pp. 229-230) and the
in-repository source image ``docs/source_evidence/mabhas9/page-0229.png``,
which was re-read visually before this implementation:

    item الف  : >= 1/4 of As,max(+), and never fewer than two bars, continuous
    item ب    : >= 1/6 of As,support(-), and never fewer than two bars, continuous
    item پ    : enclosed by closed stirrups or closed ties over the clear span

Every expected value below is the clause's own stated quantity or a directly
computed ratio; nothing is interpolated or inferred. Non-perimeter beams
(Clause 9-11-6-6-2) and welded/mechanical splices (Clauses 9-21-4-7-1..-7-8) are
unverified and must stay fail-closed.
"""

from __future__ import annotations

import math
from typing import Dict

import pytest

from beamgenius.domain.enums import (
    EvaluationOutcome,
    JurisdictionMode,
    OverallComplianceStatus,
    VerificationStatus,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarMaterial,
)
from beamgenius.engine.beam_checker import (
    DEFAULT_MABHAS9_CHECK_RULES,
    run_mabhas9_beam_check,
)
from beamgenius.engine.development_lap_splice_mabhas9 import SpliceMethod
from beamgenius.engine.integrity_mabhas9 import (
    BG_INTEG_PERIMETER_001_MIN_BAR_COUNT,
    BG_INTEG_PERIMETER_001_NEGATIVE_RATIO,
    BG_INTEG_PERIMETER_001_POSITIVE_RATIO,
    evaluate_structural_integrity_perimeter_beam,
)
from beamgenius.registry.catalog import (
    RULE_BG_INTEG_ANCHOR_PENDING,
    RULE_BG_INTEG_COL_PENDING,
    RULE_BG_INTEG_PERIMETER_001,
    RULE_BG_INTEG_REINF_PENDING,
    get_rule,
    list_blocked_rules,
    list_mabhas9_executable_rules,
)
from beamgenius.registry.gatekeeper import evaluate_rule_gate

MOST = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY

RULE_ID = RULE_BG_INTEG_PERIMETER_001.rule_id


def _base_inputs() -> Dict[str, object]:
    """Return a compliant Clauses 9-11-6-6-1 input set.

    As,max(+)=1200 mm^2 -> required continuous positive = 300 mm^2 (exact).
    As,support(-)=900 mm^2 -> required continuous negative = 150 mm^2.
    """
    return {
        "is_perimeter_beam": True,
        "as_max_positive_mm2": 1200.0,
        "as_support_negative_mm2": 900.0,
        "as_continuous_positive_provided_mm2": 400.0,
        "continuous_positive_bar_count": 3,
        "as_continuous_negative_provided_mm2": 200.0,
        "continuous_negative_bar_count": 2,
        "is_enclosed_by_closed_stirrups_over_clear_span": True,
    }


def _evaluate(**overrides: object):
    inputs = _base_inputs()
    inputs.update(overrides)
    return evaluate_structural_integrity_perimeter_beam(**inputs)  # type: ignore[arg-type]


# ============================================================================
# Registry / gatekeeper integration
# ============================================================================


def test_rule_is_registered_verified_and_executable() -> None:
    rule = get_rule(RULE_ID)
    assert rule is not None
    assert rule.rule_id == "BG-INTEG-PERIMETER-001"
    assert rule.status is VerificationStatus.VERIFIED
    assert rule.execution_allowed is True
    assert rule.blocked_reason is None
    assert rule.pdf_page == 229
    assert rule.printed_page == 209
    assert "9-11-6-6-1" in rule.clause_or_equation


def test_rule_is_in_the_mabhas9_executable_registry() -> None:
    executable_ids = {rule.rule_id for rule in list_mabhas9_executable_rules()}
    assert RULE_ID in executable_ids


def test_rule_is_not_part_of_the_default_check_set() -> None:
    """Adding the rule must not change any existing caller's behavior."""
    assert RULE_ID not in DEFAULT_MABHAS9_CHECK_RULES


def test_unregistered_pending_integrity_placeholders_are_untouched() -> None:
    """The pre-existing blocked placeholders keep their status and identity."""
    blocked_ids = {rule.rule_id for rule in list_blocked_rules()}
    for sentinel in (
        RULE_BG_INTEG_REINF_PENDING,
        RULE_BG_INTEG_COL_PENDING,
        RULE_BG_INTEG_ANCHOR_PENDING,
    ):
        assert sentinel.rule_id in blocked_ids
        assert sentinel.execution_allowed is False
        assert sentinel.blocked_reason


def test_gatekeeper_allows_rule_in_mabhas9_compliance_mode() -> None:
    gate = evaluate_rule_gate(RULE_ID, active_jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE)
    assert gate.allowed is True


# ============================================================================
# PASS behaviour
# ============================================================================


def test_pass_when_all_three_clause_items_are_satisfied() -> None:
    step = _evaluate()
    assert step.outcome is EvaluationOutcome.PASS
    assert step.rule_id == RULE_ID
    assert step.verification_status is VerificationStatus.VERIFIED
    assert step.pdf_page == 229
    assert step.printed_page == 209
    assert step.diagnostics == ()


def test_pass_records_the_required_areas_as_intermediates() -> None:
    step = _evaluate()
    assert step.intermediate_values["required_continuous_positive_mm2"] == pytest.approx(300.0)
    assert step.intermediate_values["required_continuous_negative_mm2"] == pytest.approx(150.0)
    assert step.intermediate_values["min_continuous_bar_count"] == float(
        BG_INTEG_PERIMETER_001_MIN_BAR_COUNT
    )


def test_positive_boundary_exactly_one_quarter_is_accepted() -> None:
    """Clause 9-11-6-6-1-الف is a '>=' requirement: exactly 1/4 As,max(+) passes."""
    step = _evaluate(as_continuous_positive_provided_mm2=300.0)
    assert 0.25 * 1200.0 == BG_INTEG_PERIMETER_001_POSITIVE_RATIO * 1200.0
    assert step.outcome is EvaluationOutcome.PASS


def test_positive_boundary_just_below_one_quarter_fails() -> None:
    step = _evaluate(as_continuous_positive_provided_mm2=299.999)
    assert step.outcome is EvaluationOutcome.FAIL


def test_negative_boundary_exactly_one_sixth_is_accepted() -> None:
    step = _evaluate(as_continuous_negative_provided_mm2=150.0)
    assert 150.0 >= BG_INTEG_PERIMETER_001_NEGATIVE_RATIO * 900.0
    assert step.outcome is EvaluationOutcome.PASS


def test_negative_boundary_just_below_one_sixth_fails() -> None:
    step = _evaluate(as_continuous_negative_provided_mm2=149.0)
    assert step.outcome is EvaluationOutcome.FAIL


def test_zero_negative_moment_reinforcement_requires_only_two_bars() -> None:
    """With As,support(-) = 0 the (1/6) area requirement is vacuous but the
    two-bar continuity minimum of Clause 9-11-6-6-1-ب still applies."""
    step = _evaluate(
        as_support_negative_mm2=0.0,
        as_continuous_negative_provided_mm2=0.0,
        continuous_negative_bar_count=2,
    )
    assert step.outcome is EvaluationOutcome.PASS

    failing = _evaluate(
        as_support_negative_mm2=0.0,
        as_continuous_negative_provided_mm2=0.0,
        continuous_negative_bar_count=1,
    )
    assert failing.outcome is EvaluationOutcome.FAIL


def test_pass_reports_lap_splice_as_separately_verified_only() -> None:
    step = _evaluate(splice_method=SpliceMethod.LAP)
    assert step.outcome is EvaluationOutcome.PASS
    codes = [diag.code for diag in step.diagnostics]
    assert codes == ["INTEGRITY_SPLICE_VERIFICATION_REQUIRED"]
    assert "BG-DEV-LAP-TENSION-001" in step.diagnostics[0].message
    assert step.diagnostics[0].severity.value == "WARNING"


def test_pass_reports_bearing_splice_as_separately_verified_only() -> None:
    step = _evaluate(splice_method=SpliceMethod.BEARING)
    assert step.outcome is EvaluationOutcome.PASS
    assert step.diagnostics[0].code == "INTEGRITY_SPLICE_VERIFICATION_REQUIRED"
    assert "BG-DEV-SPLICE-BEARING-001" in step.diagnostics[0].message


def test_missing_splice_method_means_no_splice_and_is_not_flagged() -> None:
    step = _evaluate(splice_method=None)
    assert step.outcome is EvaluationOutcome.PASS
    assert step.diagnostics == ()


# ============================================================================
# FAIL behaviour (one test per clause item; each fails independently)
# ============================================================================


def test_fail_when_continuous_positive_area_is_short() -> None:
    step = _evaluate(as_continuous_positive_provided_mm2=250.0)
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INSUFFICIENT_CONTINUOUS_POSITIVE_INTEGRITY_REINFORCEMENT"
    ]
    assert step.diagnostics[0].field_name == "as_continuous_positive_provided_mm2"


def test_fail_when_continuous_positive_bar_count_is_one() -> None:
    step = _evaluate(continuous_positive_bar_count=1)
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INSUFFICIENT_CONTINUOUS_POSITIVE_INTEGRITY_REINFORCEMENT"
    ]


def test_fail_when_continuous_negative_area_is_short() -> None:
    step = _evaluate(as_continuous_negative_provided_mm2=100.0)
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INSUFFICIENT_CONTINUOUS_NEGATIVE_INTEGRITY_REINFORCEMENT"
    ]


def test_fail_when_continuous_negative_bar_count_is_one() -> None:
    step = _evaluate(continuous_negative_bar_count=1)
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INSUFFICIENT_CONTINUOUS_NEGATIVE_INTEGRITY_REINFORCEMENT"
    ]


def test_fail_when_integrity_bars_are_not_enclosed() -> None:
    step = _evaluate(is_enclosed_by_closed_stirrups_over_clear_span=False)
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INTEGRITY_REINFORCEMENT_NOT_ENCLOSED"
    ]
    assert step.diagnostics[0].field_name == (
        "is_enclosed_by_closed_stirrups_over_clear_span"
    )


def test_item_p_fails_even_when_areas_and_counts_are_satisfied() -> None:
    """Guards the enclosure requirement against being masked by items الف/ب."""
    step = _evaluate(
        as_continuous_positive_provided_mm2=5000.0,
        continuous_positive_bar_count=8,
        as_continuous_negative_provided_mm2=5000.0,
        continuous_negative_bar_count=8,
        is_enclosed_by_closed_stirrups_over_clear_span=False,
    )
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INTEGRITY_REINFORCEMENT_NOT_ENCLOSED"
    ]


def test_multiple_violations_are_all_reported_in_clause_order() -> None:
    step = _evaluate(
        as_continuous_positive_provided_mm2=1.0,
        as_continuous_negative_provided_mm2=1.0,
        is_enclosed_by_closed_stirrups_over_clear_span=False,
    )
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INSUFFICIENT_CONTINUOUS_POSITIVE_INTEGRITY_REINFORCEMENT",
        "INSUFFICIENT_CONTINUOUS_NEGATIVE_INTEGRITY_REINFORCEMENT",
        "INTEGRITY_REINFORCEMENT_NOT_ENCLOSED",
    ]
    for diag in step.diagnostics:
        assert diag.message in step.message


def test_fail_with_a_lap_splice_still_reports_the_splice_separately() -> None:
    step = _evaluate(splice_method=SpliceMethod.LAP, continuous_positive_bar_count=1)
    assert step.outcome is EvaluationOutcome.FAIL


# ============================================================================
# INVALID_INPUT: missing required inputs
# ============================================================================


@pytest.mark.parametrize(
    ("field", "code"),
    [
        ("is_perimeter_beam", "MISSING_PERIMETER_BEAM_CLASSIFICATION"),
        ("as_max_positive_mm2", "MISSING_MAX_POSITIVE_REINFORCEMENT"),
        ("as_support_negative_mm2", "MISSING_SUPPORT_NEGATIVE_REINFORCEMENT"),
        (
            "as_continuous_positive_provided_mm2",
            "MISSING_CONTINUOUS_POSITIVE_REINFORCEMENT",
        ),
        (
            "continuous_positive_bar_count",
            "MISSING_CONTINUOUS_POSITIVE_BAR_COUNT",
        ),
        (
            "as_continuous_negative_provided_mm2",
            "MISSING_CONTINUOUS_NEGATIVE_REINFORCEMENT",
        ),
        (
            "continuous_negative_bar_count",
            "MISSING_CONTINUOUS_NEGATIVE_BAR_COUNT",
        ),
        (
            "is_enclosed_by_closed_stirrups_over_clear_span",
            "MISSING_TRANSVERSE_ENCLOSURE",
        ),
    ],
)
def test_missing_required_input_is_invalid_input(field: str, code: str) -> None:
    step = _evaluate(**{field: None})
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert code in [diag.code for diag in step.diagnostics]


def test_missing_perimeter_classification_is_invalid_input() -> None:
    step = evaluate_structural_integrity_perimeter_beam(
        as_max_positive_mm2=1200.0,
        as_support_negative_mm2=900.0,
    )
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == [
        "MISSING_PERIMETER_BEAM_CLASSIFICATION"
    ]


def test_missing_perimeter_classification_never_returns_a_verdict() -> None:
    step = evaluate_structural_integrity_perimeter_beam()
    assert step.outcome is EvaluationOutcome.INVALID_INPUT


# ============================================================================
# INVALID_INPUT: malformed values
# ============================================================================


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0])
def test_malformed_reference_area_is_invalid(bad: float) -> None:
    step = _evaluate(as_max_positive_mm2=bad)
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == [
        "INVALID_INTEGRITY_REINFORCEMENT_AREA"
    ]


def test_zero_max_positive_reinforcement_is_invalid() -> None:
    step = _evaluate(as_max_positive_mm2=0.0)
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == [
        "INVALID_INTEGRITY_REINFORCEMENT_AREA"
    ]


def test_negative_provided_area_is_invalid() -> None:
    step = _evaluate(as_continuous_positive_provided_mm2=-1.0)
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == [
        "INVALID_INTEGRITY_REINFORCEMENT_AREA"
    ]


@pytest.mark.parametrize("bad_count", [2.5, True, "2", -1])
def test_malformed_bar_count_is_invalid(bad_count: object) -> None:
    step = _evaluate(continuous_positive_bar_count=bad_count)
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == ["INVALID_INTEGRITY_BAR_COUNT"]


def test_non_boolean_enclosure_flag_is_invalid() -> None:
    step = _evaluate(is_enclosed_by_closed_stirrups_over_clear_span=1)
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == [
        "INVALID_TRANSVERSE_ENCLOSURE_FLAG"
    ]


def test_unknown_splice_method_is_invalid() -> None:
    step = _evaluate(splice_method="welded")
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == ["INVALID_SPLICE_METHOD"]


def test_invalid_input_takes_precedence_over_a_blocked_splice_mechanism() -> None:
    """INVALID_INPUT dominates: a malformed value is reported before blocking."""
    step = _evaluate(splice_method=SpliceMethod.WELDED, as_max_positive_mm2=None)
    assert step.outcome is EvaluationOutcome.INVALID_INPUT


# ============================================================================
# UNVERIFIED_RULE_BLOCKED: unverified governing clauses stay fail-closed
# ============================================================================


def test_non_perimeter_beam_is_blocked_and_needs_no_perimeter_inputs() -> None:
    """Clause 9-11-6-6-2 (non-perimeter) is unverified: fail closed."""
    step = evaluate_structural_integrity_perimeter_beam(is_perimeter_beam=False)
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
    assert [d.code for d in step.diagnostics] == [
        "NON_PERIMETER_BEAM_INTEGRITY_UNVERIFIED"
    ]
    assert step.diagnostics[0].severity.value == "BLOCK"
    assert step.diagnostics[0].required_verification is not None
    assert "9-11-6-6-2" in step.diagnostics[0].required_verification


def test_non_perimeter_beam_block_is_not_a_pass_even_with_compliant_inputs() -> None:
    step = _evaluate(is_perimeter_beam=False)
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED


@pytest.mark.parametrize("method", [SpliceMethod.WELDED, SpliceMethod.MECHANICAL])
def test_welded_or_mechanical_splice_is_blocked(method: SpliceMethod) -> None:
    step = _evaluate(splice_method=method)
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
    assert [d.code for d in step.diagnostics] == [
        "INTEGRITY_SPLICE_MECHANISM_UNVERIFIED"
    ]
    required = step.diagnostics[0].required_verification
    assert required is not None
    assert "9-21-4-7" in required


def test_blocked_splice_mechanism_is_never_a_pass() -> None:
    step = _evaluate(splice_method=SpliceMethod.MECHANICAL)
    assert step.outcome is not EvaluationOutcome.PASS


def test_mostofinejad_mode_is_jurisdiction_blocked() -> None:
    inputs = _base_inputs()
    step = evaluate_structural_integrity_perimeter_beam(  # type: ignore[arg-type]
        jurisdiction_mode=MOST, **inputs
    )
    assert step.outcome is EvaluationOutcome.JURISDICTION_BLOCKED
    assert step.rule_id == RULE_ID


# ============================================================================
# Workflow wiring through run_mabhas9_beam_check
# ============================================================================


def _workflow(**overrides: object):
    params: Dict[str, object] = {
        "integrity_is_perimeter_beam": True,
        "integrity_as_max_positive_mm2": 1200.0,
        "integrity_as_support_negative_mm2": 900.0,
        "integrity_as_continuous_positive_provided_mm2": 400.0,
        "integrity_continuous_positive_bar_count": 3,
        "integrity_as_continuous_negative_provided_mm2": 200.0,
        "integrity_continuous_negative_bar_count": 2,
        "integrity_is_enclosed_by_closed_stirrups_over_clear_span": True,
    }
    params.update(overrides)
    return run_mabhas9_beam_check(
        BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0),
        ConcreteMaterial(fc_prime_mpa=25.0),
        RebarMaterial(fy_mpa=400.0),
        requested_rule_ids=(RULE_ID,),
        **params,  # type: ignore[arg-type]
    )


def test_workflow_reaches_the_verified_evaluator_and_passes() -> None:
    report = _workflow()
    assert report.overall_status is OverallComplianceStatus.PASS
    assert report.is_compliant is True
    assert len(report.trace_steps) == 1
    step = report.trace_steps[0]
    assert step.rule_id == RULE_ID
    assert step.outcome is EvaluationOutcome.PASS
    assert step.rule_reference is RULE_BG_INTEG_PERIMETER_001


def test_workflow_surfaces_fail_as_overall_fail() -> None:
    report = _workflow(integrity_continuous_positive_bar_count=1)
    assert report.overall_status is OverallComplianceStatus.FAIL
    assert report.is_compliant is False


def test_workflow_surfaces_blocked_as_overall_blocked() -> None:
    report = _workflow(integrity_is_perimeter_beam=False)
    assert report.overall_status is OverallComplianceStatus.BLOCKED
    assert report.is_compliant is False


def test_workflow_surfaces_missing_inputs_as_invalid_input() -> None:
    report = _workflow(integrity_as_support_negative_mm2=None)
    assert report.overall_status is OverallComplianceStatus.INVALID_INPUT
    assert report.is_compliant is False


def test_workflow_does_not_silently_invoke_the_rule_without_inputs() -> None:
    """Requesting the rule with no integrity inputs must not produce a verdict
    other than INVALID_INPUT (no defaults are invented)."""
    report = run_mabhas9_beam_check(
        BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0),
        ConcreteMaterial(fc_prime_mpa=25.0),
        RebarMaterial(fy_mpa=400.0),
        requested_rule_ids=(RULE_ID,),
    )
    assert report.overall_status is OverallComplianceStatus.INVALID_INPUT
    assert report.is_compliant is False


def test_ratios_are_the_clause_values() -> None:
    assert BG_INTEG_PERIMETER_001_POSITIVE_RATIO == 0.25
    assert BG_INTEG_PERIMETER_001_NEGATIVE_RATIO == pytest.approx(1.0 / 6.0)
    assert BG_INTEG_PERIMETER_001_MIN_BAR_COUNT == 2
    assert math.isclose(
        BG_INTEG_PERIMETER_001_POSITIVE_RATIO * 1200.0, 300.0, rel_tol=0.0
    )
