"""Focused tests for the Mabhas 9 positive-reinforcement support-continuation
evaluator (``BG-SUPPORT-POS-001``, Mabhas 9, 1399 5th ed.).

Source basis: the VERIFIED entry of ``docs/VERIFIED_RULES.md`` for
``BG-SUPPORT-POS-001`` and a visual re-read of the primary source
(``references/mabhas9/source/Mabhas9-v5.0-1399-ATNasr.ir.pdf`` PDF page 225,
printed footer 205) before this implementation:

    Clause 9-11-6-3-1 (simple supports)
        >= 1/3 of As,max(+) continued and extended into the support at least
        150 mm; except precast beams, which extend at least to the centre of
        the bearing length within the support.

    Clause 9-11-6-3-2 (other supports)
        >= 1/4 of As,max(+) continued and extended into the support at least
        150 mm; if the beam is part of the primary lateral-load-resisting
        system the continued bars shall be anchored to develop f_y at the
        support.

Neither clause states a minimum number of continued bars. Every expected value
below is the clause's own stated quantity; nothing is interpolated or inferred.
Primary lateral-load-resisting beams and precast beams at simple supports stay
fail-closed because their governing requirement is not verified.
"""

from __future__ import annotations

import inspect
import math
from typing import Dict

import pytest

from beamgenius.domain.enums import (
    EvaluationOutcome,
    JurisdictionMode,
    OverallComplianceStatus,
    RuleCategory,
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
from beamgenius.engine.support_reinforcement_mabhas9 import (
    BG_SUPPORT_POS_001_INTERIOR_RATIO,
    BG_SUPPORT_POS_001_MIN_EMBEDMENT_MM,
    BG_SUPPORT_POS_001_SIMPLE_RATIO,
    SupportContinuationType,
    evaluate_positive_reinforcement_support_continuation,
)
from beamgenius.registry.catalog import (
    RULE_BG_POS_SIMPLE_PENDING,
    RULE_BG_SUPPORT_POS_001,
    get_rule,
    list_all_rules,
    list_blocked_rules,
    list_mabhas9_executable_rules,
)
from beamgenius.registry.gatekeeper import evaluate_rule_gate

MOST = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY

RULE_ID = RULE_BG_SUPPORT_POS_001.rule_id


def _base_inputs() -> Dict[str, object]:
    """Return a compliant Clause 9-11-6-3-2 (interior support) input set.

    As,max(+)=1200 mm^2 -> required continued positive = 300 mm^2 (1/4, exact);
    embedment=150 mm satisfies the 150 mm minimum exactly.
    """
    return {
        "support_type": SupportContinuationType.INTERIOR,
        "as_max_positive_mm2": 1200.0,
        "as_positive_into_support_mm2": 300.0,
        "support_embedment_length_mm": 150.0,
        "is_primary_lateral_load_resisting": False,
        "is_precast_beam": False,
    }


def _simple_inputs() -> Dict[str, object]:
    """Return a compliant Clause 9-11-6-3-1 (simple support) input set.

    As,max(+)=1200 mm^2 -> required continued positive = 400 mm^2 (1/3, exact).
    """
    params = _base_inputs()
    params["support_type"] = SupportContinuationType.SIMPLE
    params["as_positive_into_support_mm2"] = 400.0
    return params


def _eval(**overrides: object):
    params = _base_inputs()
    params.update(overrides)
    return evaluate_positive_reinforcement_support_continuation(**params)  # type: ignore[arg-type]


# ============================================================================
# Clause constants
# ============================================================================


def test_ratios_are_the_clause_values() -> None:
    assert BG_SUPPORT_POS_001_SIMPLE_RATIO == pytest.approx(1.0 / 3.0)
    assert BG_SUPPORT_POS_001_INTERIOR_RATIO == 0.25
    assert BG_SUPPORT_POS_001_MIN_EMBEDMENT_MM == 150.0


def test_simple_ratio_is_strictly_larger_than_interior_ratio() -> None:
    """Clause 9-11-6-3-1 (1/3) is stricter than Clause 9-11-6-3-2 (1/4)."""
    assert BG_SUPPORT_POS_001_SIMPLE_RATIO > BG_SUPPORT_POS_001_INTERIOR_RATIO


# ============================================================================
# Clause 9-11-6-3-2 — interior supports (1/4 + 150 mm)
# ============================================================================


def test_interior_support_exact_boundary_passes() -> None:
    step = _eval()
    assert step.outcome is EvaluationOutcome.PASS
    assert step.rule_id == RULE_ID
    assert step.rule_reference is RULE_BG_SUPPORT_POS_001
    assert step.unit == "mm"
    assert step.final_result is None
    assert step.diagnostics == ()


def test_interior_support_ratio_just_below_boundary_fails() -> None:
    step = _eval(as_positive_into_support_mm2=299.99)
    assert step.outcome is EvaluationOutcome.FAIL
    codes = [diag.code for diag in step.diagnostics]
    assert codes == ["INSUFFICIENT_POSITIVE_CONTINUATION_INTO_SUPPORT"]


def test_interior_support_embedment_just_below_minimum_fails() -> None:
    step = _eval(support_embedment_length_mm=149.999)
    assert step.outcome is EvaluationOutcome.FAIL
    codes = [diag.code for diag in step.diagnostics]
    assert codes == ["INSUFFICIENT_SUPPORT_EMBEDMENT_LENGTH"]


def test_interior_support_embedment_zero_fails() -> None:
    step = _eval(support_embedment_length_mm=0.0)
    assert step.outcome is EvaluationOutcome.FAIL
    codes = [diag.code for diag in step.diagnostics]
    assert codes == ["INSUFFICIENT_SUPPORT_EMBEDMENT_LENGTH"]


def test_interior_support_reports_every_violation_together() -> None:
    step = _eval(as_positive_into_support_mm2=10.0, support_embedment_length_mm=50.0)
    assert step.outcome is EvaluationOutcome.FAIL
    assert [diag.code for diag in step.diagnostics] == [
        "INSUFFICIENT_POSITIVE_CONTINUATION_INTO_SUPPORT",
        "INSUFFICIENT_SUPPORT_EMBEDMENT_LENGTH",
    ]


def test_interior_failure_message_cites_clause_9_11_6_3_2() -> None:
    step = _eval(as_positive_into_support_mm2=10.0)
    assert "9-11-6-3-2" in step.message
    assert "one fourth" in step.message


def test_interior_required_area_is_recorded_as_an_intermediate() -> None:
    step = _eval(as_max_positive_mm2=2400.0, as_positive_into_support_mm2=600.0)
    assert step.outcome is EvaluationOutcome.PASS
    assert step.intermediate_values["required_ratio"] == 0.25
    assert step.intermediate_values["required_positive_into_support_mm2"] == 600.0
    assert (
        step.intermediate_values["min_support_embedment_length_mm"] == 150.0
    )


# ============================================================================
# Clause 9-11-6-3-1 — simple supports (1/3 + 150 mm)
# ============================================================================


def test_simple_support_exact_boundary_passes() -> None:
    step = _eval(**_simple_inputs())
    assert step.outcome is EvaluationOutcome.PASS
    assert step.intermediate_values["required_ratio"] == pytest.approx(1.0 / 3.0)


def test_simple_support_ratio_just_below_boundary_fails() -> None:
    params = _simple_inputs()
    params["as_positive_into_support_mm2"] = 399.99
    step = evaluate_positive_reinforcement_support_continuation(**params)  # type: ignore[arg-type]
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INSUFFICIENT_POSITIVE_CONTINUATION_INTO_SUPPORT"
    ]


def test_simple_support_rejects_an_area_that_only_meets_one_fourth() -> None:
    """A simple support must NOT be checked with the interior 1/4 ratio.

    300 mm^2 = 1/4 of 1200 mm^2 would pass Clause 9-11-6-3-2 but violates
    Clause 9-11-6-3-1, so it has to FAIL for a simple support.
    """
    params = _simple_inputs()
    params["as_positive_into_support_mm2"] = 300.0
    step = evaluate_positive_reinforcement_support_continuation(**params)  # type: ignore[arg-type]
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INSUFFICIENT_POSITIVE_CONTINUATION_INTO_SUPPORT"
    ]
    assert "one third" in step.message
    assert "9-11-6-3-1" in step.message


def test_simple_support_failure_message_cites_clause_9_11_6_3_1() -> None:
    params = _simple_inputs()
    params["support_embedment_length_mm"] = 149.0
    step = evaluate_positive_reinforcement_support_continuation(**params)  # type: ignore[arg-type]
    assert step.outcome is EvaluationOutcome.FAIL
    assert "9-11-6-3-1" in step.message


def test_interior_support_does_not_apply_the_simple_ratio() -> None:
    """The same continued area is judged by different ratios per branch:
    300 mm^2 = 1/4 of 1200 mm^2 passes at an interior support but fails at a
    simple support."""
    interior = _eval(
        support_type=SupportContinuationType.INTERIOR,
        as_positive_into_support_mm2=300.0,
    )
    simple = _eval(
        support_type=SupportContinuationType.SIMPLE,
        as_positive_into_support_mm2=300.0,
    )
    assert interior.outcome is EvaluationOutcome.PASS
    assert simple.outcome is EvaluationOutcome.FAIL


# ============================================================================
# Clause 9-11-6-3-1 precast exception — must stay fail-closed
# ============================================================================


def test_precast_simple_support_is_blocked() -> None:
    params = _simple_inputs()
    params["is_precast_beam"] = True
    step = evaluate_positive_reinforcement_support_continuation(**params)  # type: ignore[arg-type]
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
    assert [d.code for d in step.diagnostics] == [
        "PRECAST_SIMPLE_SUPPORT_EMBEDMENT_UNVERIFIED"
    ]
    diag = step.diagnostics[0]
    assert diag.field_name == "is_precast_beam"
    assert diag.required_verification is not None
    assert "bearing" in diag.required_verification.lower()


def test_precast_simple_support_blocks_even_when_reinforcement_is_generous() -> None:
    """No amount of provided steel/embedment may convert the precast datum to PASS."""
    params = _simple_inputs()
    params["is_precast_beam"] = True
    params["as_positive_into_support_mm2"] = 1_000_000.0
    params["support_embedment_length_mm"] = 10_000.0
    step = evaluate_positive_reinforcement_support_continuation(**params)  # type: ignore[arg-type]
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED


def test_precast_interior_support_is_evaluated_normally() -> None:
    """Clause 9-11-6-3-2 carries no precast exception."""
    step = _eval(is_precast_beam=True)
    assert step.outcome is EvaluationOutcome.PASS


# ============================================================================
# Clause 9-11-6-3-2 primary lateral-load-resisting system — must stay fail-closed
# ============================================================================


def test_primary_lateral_system_is_blocked() -> None:
    step = _eval(
        is_primary_lateral_load_resisting=True,
        develops_fy_at_support_face=True,
    )
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
    assert [d.code for d in step.diagnostics] == [
        "PRIMARY_LATERAL_SYSTEM_ANCHORAGE_UNVERIFIED"
    ]
    diag = step.diagnostics[0]
    assert diag.field_name == "is_primary_lateral_load_resisting"
    assert diag.required_verification is not None
    assert "BG-DEV-LENGTH-PENDING" in diag.required_verification


def test_primary_lateral_system_cannot_pass_via_caller_assertion() -> None:
    """A supplied develops_fy_at_support_face=True is not a substitute for the
    unverified quantitative requirement."""
    step = _eval(
        is_primary_lateral_load_resisting=True,
        develops_fy_at_support_face=True,
        as_positive_into_support_mm2=1_000_000.0,
        support_embedment_length_mm=10_000.0,
    )
    assert step.outcome is not EvaluationOutcome.PASS
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED


def test_primary_lateral_system_requires_the_develops_flag() -> None:
    step = _eval(is_primary_lateral_load_resisting=True)
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == [
        "MISSING_DEVELOPS_FY_AT_SUPPORT_FACE"
    ]


def test_primary_lateral_system_explicit_non_development_fails() -> None:
    """An explicit False is a definite, clause-attributed non-compliance."""
    step = _eval(
        is_primary_lateral_load_resisting=True,
        develops_fy_at_support_face=False,
    )
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "DEVELOPS_FY_AT_SUPPORT_FACE_NOT_DEMONSTRATED"
    ]


def test_primary_lateral_system_blocked_for_simple_support_too() -> None:
    params = _simple_inputs()
    params["is_primary_lateral_load_resisting"] = True
    params["develops_fy_at_support_face"] = True
    step = evaluate_positive_reinforcement_support_continuation(**params)  # type: ignore[arg-type]
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED


# ============================================================================
# Missing inputs — nothing is defaulted
# ============================================================================


@pytest.mark.parametrize(
    ("field", "code"),
    (
        ("support_type", "MISSING_SUPPORT_TYPE"),
        ("as_max_positive_mm2", "MISSING_MAX_POSITIVE_REINFORCEMENT"),
        (
            "as_positive_into_support_mm2",
            "MISSING_POSITIVE_INTO_SUPPORT_REINFORCEMENT",
        ),
        ("support_embedment_length_mm", "MISSING_SUPPORT_EMBEDMENT_LENGTH"),
        (
            "is_primary_lateral_load_resisting",
            "MISSING_PRIMARY_LATERAL_SYSTEM_FLAG",
        ),
        ("is_precast_beam", "MISSING_PRECAST_FLAG"),
    ),
)
def test_each_required_input_is_mandatory(field: str, code: str) -> None:
    step = _eval(**{field: None})
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert code in [d.code for d in step.diagnostics]
    assert step.diagnostics[0].severity.name == "ERROR"


def test_no_inputs_at_all_is_invalid_input_not_pass() -> None:
    step = evaluate_positive_reinforcement_support_continuation()
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert len(step.diagnostics) == 6
    assert step.rule_id == RULE_ID


def test_missing_embedment_explains_that_it_is_never_derived() -> None:
    step = _eval(support_embedment_length_mm=None)
    message = next(
        d.message
        for d in step.diagnostics
        if d.code == "MISSING_SUPPORT_EMBEDMENT_LENGTH"
    )
    assert "never derived" in message
    assert "bw" in message


def test_missing_support_type_is_not_silently_assumed() -> None:
    step = _eval(support_type=None)
    message = next(
        d.message for d in step.diagnostics if d.code == "MISSING_SUPPORT_TYPE"
    )
    assert "never" in message


# ============================================================================
# Malformed / contradictory inputs
# ============================================================================


def test_string_support_type_is_rejected_not_coerced() -> None:
    step = _eval(support_type="INTERIOR")
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == ["INVALID_SUPPORT_TYPE"]


def test_lowercase_string_support_type_is_rejected() -> None:
    step = _eval(support_type="simple")
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert [d.code for d in step.diagnostics] == ["INVALID_SUPPORT_TYPE"]


def test_non_boolean_flags_are_rejected() -> None:
    step = _eval(is_primary_lateral_load_resisting=1)
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert "INVALID_IS_PRIMARY_LATERAL_LOAD_RESISTING" in [
        d.code for d in step.diagnostics
    ]


def test_non_boolean_precast_flag_is_rejected() -> None:
    step = _eval(is_precast_beam="no")
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert "INVALID_IS_PRECAST_BEAM" in [d.code for d in step.diagnostics]


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("as_max_positive_mm2", -1.0),
        ("as_max_positive_mm2", 0.0),
        ("as_max_positive_mm2", float("nan")),
        ("as_max_positive_mm2", float("inf")),
        ("as_positive_into_support_mm2", -1.0),
        ("as_positive_into_support_mm2", float("nan")),
        ("as_positive_into_support_mm2", float("inf")),
        ("support_embedment_length_mm", -1.0),
        ("support_embedment_length_mm", float("nan")),
        ("support_embedment_length_mm", float("inf")),
    ),
)
def test_malformed_quantities_are_invalid_input(field: str, value: float) -> None:
    step = _eval(**{field: value})
    assert step.outcome is EvaluationOutcome.INVALID_INPUT
    assert step.outcome is not EvaluationOutcome.PASS


def test_zero_continued_area_is_a_valid_failing_value() -> None:
    """0 mm^2 is well-formed (it is simply insufficient), not malformed."""
    step = _eval(as_positive_into_support_mm2=0.0)
    assert step.outcome is EvaluationOutcome.FAIL
    assert [d.code for d in step.diagnostics] == [
        "INSUFFICIENT_POSITIVE_CONTINUATION_INTO_SUPPORT"
    ]


def test_geometry_inputs_are_not_accepted_or_inferred() -> None:
    """The evaluator takes no geometric inputs; embedment never comes from the
    section."""
    signature = inspect.signature(
        evaluate_positive_reinforcement_support_continuation
    )
    assert "bw_mm" not in signature.parameters
    assert "h_mm" not in signature.parameters
    assert "d_effective_mm" not in signature.parameters
    assert "cover_mm" not in signature.parameters


def test_no_minimum_bar_count_condition_is_applied() -> None:
    """Neither Clause 9-11-6-3-1 nor -3-2 states a minimum bar count, so the
    evaluator must expose no bar-count input at all."""
    signature = inspect.signature(
        evaluate_positive_reinforcement_support_continuation
    )
    assert not [
        name
        for name in signature.parameters
        if "bar_count" in name or "min_bar" in name
    ]


# ============================================================================
# Gatekeeper / jurisdiction behaviour
# ============================================================================


def test_gatekeeper_allows_the_rule_under_mabhas_9_compliance() -> None:
    decision = evaluate_rule_gate(
        RULE_ID, active_jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE
    )
    assert decision.allowed is True
    assert decision.rule is RULE_BG_SUPPORT_POS_001


def test_mostofinejad_jurisdiction_blocks_the_rule() -> None:
    step = _eval(jurisdiction_mode=MOST)
    assert step.outcome is EvaluationOutcome.JURISDICTION_BLOCKED
    assert step.rule_id == RULE_ID


# ============================================================================
# Registry
# ============================================================================


def test_registry_entry_metadata() -> None:
    rule = get_rule(RULE_ID)
    assert rule.rule_id == RULE_ID
    assert rule.status is VerificationStatus.VERIFIED
    assert rule.category is RuleCategory.CODE_RULE
    assert rule.execution_allowed is True
    assert rule.blocked_reason is None
    assert rule.dependencies == ()
    assert rule.pdf_page == 225
    assert rule.printed_page == 205


def test_registry_clause_cites_both_source_clauses() -> None:
    rule = get_rule(RULE_ID)
    assert "9-11-6-3-1" in rule.clause_or_equation
    assert "9-11-6-3-2" in rule.clause_or_equation


def test_registry_formula_records_both_ratios_and_the_150_mm_minimum() -> None:
    rule = get_rule(RULE_ID)
    assert "1/3" in rule.symbolic_formula
    assert "1/4" in rule.symbolic_formula
    assert "150" in rule.symbolic_formula


def test_registry_description_does_not_claim_a_minimum_bar_count() -> None:
    rule = get_rule(RULE_ID)
    description = rule.description or ""
    lowercase = description.lower()
    assert "bar count" not in lowercase
    assert "minimum number of bars" not in lowercase
    assert "no fewer than two" not in lowercase


def test_preexisting_pending_sentinel_is_untouched() -> None:
    """Registering the verified rule must not silently promote the placeholder."""
    pending = get_rule(RULE_BG_POS_SIMPLE_PENDING.rule_id)
    assert pending.execution_allowed is False
    assert pending.blocked_reason


def test_registry_counts_include_the_new_rule() -> None:
    all_rules = list_all_rules()
    # 129 / 68 since BG-ANCH-SUPPORT-001 (Clause 9-11-6-3-3) was
    # registered as VERIFIED + executable on 2026-10-23.
    assert len(all_rules) == 129
    assert len(list_mabhas9_executable_rules()) == 68
    assert len(list_blocked_rules()) == 50


def test_rule_is_registered_exactly_once() -> None:
    ids = [rule.rule_id for rule in list_all_rules()]
    assert ids.count(RULE_ID) == 1


# ============================================================================
# Opt-in behaviour
# ============================================================================


def test_rule_is_opt_in_and_not_a_default_check() -> None:
    assert RULE_ID not in DEFAULT_MABHAS9_CHECK_RULES


def test_default_workflow_does_not_run_the_rule() -> None:
    report = run_mabhas9_beam_check(
        BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0),
        ConcreteMaterial(fc_prime_mpa=25.0),
        RebarMaterial(fy_mpa=400.0),
    )
    assert RULE_ID not in [step.rule_id for step in report.trace_steps]
    assert report.overall_status is not OverallComplianceStatus.BLOCKED


# ============================================================================
# Workflow wiring through run_mabhas9_beam_check
# ============================================================================


def _workflow(**overrides: object):
    params: Dict[str, object] = {
        "support_type": SupportContinuationType.INTERIOR,
        "support_as_max_positive_mm2": 1200.0,
        "support_as_positive_into_support_mm2": 300.0,
        "support_embedment_length_mm": 150.0,
        "support_is_primary_lateral_load_resisting": False,
        "support_is_precast_beam": False,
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
    assert step.rule_reference is RULE_BG_SUPPORT_POS_001
    assert step.rule_reference.pdf_page == 225
    assert step.rule_reference.printed_page == 205


def test_workflow_surfaces_fail_as_overall_fail() -> None:
    report = _workflow(support_as_positive_into_support_mm2=100.0)
    assert report.overall_status is OverallComplianceStatus.FAIL
    assert report.is_compliant is False


def test_workflow_surfaces_blocked_as_overall_blocked() -> None:
    report = _workflow(support_is_primary_lateral_load_resisting=True)
    assert report.overall_status is OverallComplianceStatus.INVALID_INPUT

    blocked = _workflow(
        support_is_primary_lateral_load_resisting=True,
        support_develops_fy_at_support_face=True,
    )
    assert blocked.overall_status is OverallComplianceStatus.BLOCKED
    assert blocked.is_compliant is False


def test_workflow_surfaces_missing_inputs_as_invalid_input() -> None:
    report = _workflow(support_embedment_length_mm=None)
    assert report.overall_status is OverallComplianceStatus.INVALID_INPUT
    assert report.is_compliant is False


def test_workflow_does_not_silently_invoke_the_rule_without_inputs() -> None:
    report = run_mabhas9_beam_check(
        BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0),
        ConcreteMaterial(fc_prime_mpa=25.0),
        RebarMaterial(fy_mpa=400.0),
        requested_rule_ids=(RULE_ID,),
    )
    assert report.overall_status is OverallComplianceStatus.INVALID_INPUT
    assert report.is_compliant is False


def test_workflow_simple_support_branch_is_reachable() -> None:
    report = _workflow(
        support_type=SupportContinuationType.SIMPLE,
        support_as_positive_into_support_mm2=400.0,
    )
    assert report.overall_status is OverallComplianceStatus.PASS


def test_workflow_simple_support_rejects_interior_sized_area() -> None:
    report = _workflow(
        support_type=SupportContinuationType.SIMPLE,
        support_as_positive_into_support_mm2=300.0,
    )
    assert report.overall_status is OverallComplianceStatus.FAIL


def test_workflow_precast_simple_support_is_blocked() -> None:
    report = _workflow(
        support_type=SupportContinuationType.SIMPLE,
        support_as_positive_into_support_mm2=400.0,
        support_is_precast_beam=True,
    )
    assert report.overall_status is OverallComplianceStatus.BLOCKED


def test_workflow_does_not_claim_anchorage_or_constructability() -> None:
    step = _workflow().trace_steps[0]
    assert "develop" not in step.message.lower()
    assert "anchorage" not in step.message.lower()
    assert "constructab" not in step.message.lower()


def test_workflow_output_is_deterministic() -> None:
    first = _workflow()
    second = _workflow()
    assert first.overall_status is second.overall_status
    assert [s.outcome for s in first.trace_steps] == [
        s.outcome for s in second.trace_steps
    ]


# ============================================================================
# Non-vacuity: the branch predicates themselves drive the verdict
# ============================================================================


def test_branch_predicates_drive_the_verdict() -> None:
    """Each predicate independently flips the outcome, so no test passes only
    because of an upstream gate."""
    assert _eval(support_embedment_length_mm=150.0).outcome is (
        EvaluationOutcome.PASS
    )
    assert _eval(support_embedment_length_mm=149.9).outcome is (
        EvaluationOutcome.FAIL
    )
    assert _eval(
        support_type=SupportContinuationType.SIMPLE,
        as_positive_into_support_mm2=400.0,
    ).outcome is EvaluationOutcome.PASS
    assert _eval(
        support_type=SupportContinuationType.SIMPLE,
        as_positive_into_support_mm2=399.0,
    ).outcome is EvaluationOutcome.FAIL
    assert math.isclose(1200.0 / 3.0, 400.0, rel_tol=1e-12)
