"""Focused tests for ``BG-FLEX-EXT-001`` (Mabhas 9 Clause 9-11-6-2-4).

The rule is the flexural-bar-extension requirement verified from the primary
source (PDF p. 224 / printed folio 204, evidence crop
``docs/source_evidence/mabhas9/termination/visual_2026-10-19/p224_clause_9-11-6-2-4.png``):

    continued tension bars shall provide at least the development length l_d
    beyond the point where the cut or bent bars are no longer required to
    resist flexure.

These tests pin four things:

* the rule is registered, gate-permitted and reachable from the workflow;
* both endpoints of the measured extension are explicit caller inputs and
  nothing is derived from section geometry (fail-closed on missing input);
* the comparison is exact and deterministic at its boundary;
* the rule is independent of the unresolved Clause 9-11-6-3-3 interpretation
  and does not unblock anchorage finalization.
"""

from __future__ import annotations

import math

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
from beamgenius.engine import DEFAULT_MABHAS9_CHECK_RULES, run_mabhas9_beam_check
from beamgenius.engine.anchorage_mabhas9 import (
    AnchorageBlockerKind,
    AnchorageCase,
    anchorage_verification_plan,
)
from beamgenius.engine.flexural_extension_mabhas9 import (
    evaluate_flexural_extension_beyond_cutoff,
)
from beamgenius.registry import require_rule
from beamgenius.registry.gatekeeper import evaluate_rule_gate

RULE_ID = "BG-FLEX-EXT-001"
SENTINEL_RULE_ID = "BG-FLEX-EXT-PENDING"
EVIDENCE_CROP = (
    "docs/source_evidence/mabhas9/termination/visual_2026-10-19/"
    "p224_clause_9-11-6-2-4.png"
)


# ============================================================================
# Registry registration
# ============================================================================


class TestRuleRegistration:
    def test_rule_is_registered_as_verified_code_rule(self) -> None:
        rule = require_rule(RULE_ID)
        assert rule.status is VerificationStatus.VERIFIED
        assert rule.execution_allowed is True
        assert rule.blocked_reason == ""
        assert rule.pdf_page == 224
        assert rule.printed_page == 204
        assert rule.clause_or_equation.startswith("Clause 9-11-6-2-4")

    def test_rule_depends_only_on_the_verified_development_length(self) -> None:
        rule = require_rule(RULE_ID)
        assert rule.dependencies == ("BG-DEV-LENGTH-TENSION-001",)
        # Independence from the unresolved 9-11-6-3-3 family: neither the
        # bent-anchor sentinel nor the cutoff-conditions sentinel is a
        # dependency, so the rule can execute while they are blocked.
        assert SENTINEL_RULE_ID not in rule.dependencies
        assert "BG-BENT-ANCHOR-PENDING" not in rule.dependencies
        assert "BG-CUTOFF-COND-PENDING" not in rule.dependencies
        assert require_rule("BG-BENT-ANCHOR-PENDING").execution_allowed is False
        assert require_rule("BG-CUTOFF-COND-PENDING").execution_allowed is False

    def test_gate_allows_the_rule_under_mabhas9_compliance(self) -> None:
        gate = evaluate_rule_gate(
            RULE_ID, active_jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE
        )
        assert gate.allowed is True
        assert gate.blocked_outcome is None

    def test_legacy_sentinel_stays_blocked(self) -> None:
        sentinel = require_rule(SENTINEL_RULE_ID)
        assert sentinel.status is VerificationStatus.VERIFY_PENDING
        assert sentinel.execution_allowed is False
        assert sentinel.blocked_reason

    def test_rule_is_opt_in_not_in_the_default_check_set(self) -> None:
        assert RULE_ID not in DEFAULT_MABHAS9_CHECK_RULES
        assert SENTINEL_RULE_ID not in DEFAULT_MABHAS9_CHECK_RULES

    def test_source_evidence_crop_is_retained(self) -> None:
        import pathlib

        root = pathlib.Path(__file__).resolve().parents[1]
        assert (root / EVIDENCE_CROP).is_file()


# ============================================================================
# Deterministic boundary behaviour
# ============================================================================


class TestComparison:
    def test_pass_when_provided_equals_required(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=400.0,
            required_development_length_mm=400.0,
        )
        assert step.outcome is EvaluationOutcome.PASS
        assert step.rule_id == RULE_ID
        assert step.diagnostics == ()
        assert step.intermediate_values["extension_deficit_mm"] == 0.0

    def test_pass_when_provided_exceeds_required(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=520.0,
            required_development_length_mm=400.0,
        )
        assert step.outcome is EvaluationOutcome.PASS
        assert step.intermediate_values["extension_to_development_length_ratio"] == (
            pytest.approx(1.3)
        )

    def test_fail_immediately_below_required(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=399.9,
            required_development_length_mm=400.0,
        )
        assert step.outcome is EvaluationOutcome.FAIL
        assert step.intermediate_values["extension_deficit_mm"] == pytest.approx(
            0.1
        )
        assert [diag.code for diag in step.diagnostics] == [
            "INSUFFICIENT_FLEXURAL_BAR_EXTENSION_BEYOND_CUTOFF"
        ]
        message = step.diagnostics[0].message
        assert "Clause 9-11-6-2-4" in message
        assert "l_d = 400.0 mm" in message
        assert "provided 399.9 mm" in message
        assert "deficit of" in message
        assert step.intermediate_values["extension_deficit_mm"] > 0.0

    def test_zero_provided_extension_fails(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=0.0,
            required_development_length_mm=400.0,
        )
        assert step.outcome is EvaluationOutcome.FAIL

    def test_evaluation_is_deterministic(self) -> None:
        kwargs = dict(
            provided_extension_beyond_cutoff_mm=450.0,
            required_development_length_mm=400.0,
        )
        first = evaluate_flexural_extension_beyond_cutoff(**kwargs)
        second = evaluate_flexural_extension_beyond_cutoff(**kwargs)
        assert first.outcome is second.outcome
        assert first.intermediate_values == second.intermediate_values
        assert first.message == second.message


# ============================================================================
# Fail-closed input handling — nothing is inferred from section geometry
# ============================================================================


class TestFailClosed:
    def test_missing_extension_never_passes(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            required_development_length_mm=400.0
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert [diag.code for diag in step.diagnostics] == [
            "MISSING_PROVIDED_EXTENSION_BEYOND_CUTOFF"
        ]
        message = step.diagnostics[0].message
        assert "never derived from bw, h, d, cover" in message
        assert "assumed bar termination" in message

    def test_missing_development_length_never_passes(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=450.0
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert [diag.code for diag in step.diagnostics] == [
            "MISSING_REQUIRED_DEVELOPMENT_LENGTH"
        ]
        assert "never recomputes it" in step.diagnostics[0].message

    def test_both_inputs_missing_reports_both(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff()
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert {diag.code for diag in step.diagnostics} == {
            "MISSING_PROVIDED_EXTENSION_BEYOND_CUTOFF",
            "MISSING_REQUIRED_DEVELOPMENT_LENGTH",
        }

    @pytest.mark.parametrize(
        "provided",
        [-1.0, math.inf, -math.inf, math.nan],
    )
    def test_malformed_extension_is_invalid_input(self, provided: float) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=provided,
            required_development_length_mm=400.0,
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert [diag.code for diag in step.diagnostics] == [
            "INVALID_PROVIDED_EXTENSION_BEYOND_CUTOFF"
        ]

    @pytest.mark.parametrize(
        "required",
        [0.0, -400.0, math.inf, math.nan],
    )
    def test_malformed_development_length_is_invalid_input(
        self, required: float
    ) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=450.0,
            required_development_length_mm=required,
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert [diag.code for diag in step.diagnostics] == [
            "INVALID_REQUIRED_DEVELOPMENT_LENGTH"
        ]

    def test_malformed_input_dominates_missing_input(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=-5.0
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert [diag.code for diag in step.diagnostics] == [
            "INVALID_PROVIDED_EXTENSION_BEYOND_CUTOFF"
        ]

    def test_rule_is_jurisdiction_blocked_under_mostofinejad_only(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=450.0,
            required_development_length_mm=400.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        assert step.outcome is EvaluationOutcome.JURISDICTION_BLOCKED


# ============================================================================
# Workflow wiring through run_mabhas9_beam_check
# ============================================================================


def _geometry() -> BeamGeometry:
    return BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0)


def _concrete() -> ConcreteMaterial:
    return ConcreteMaterial(fc_prime_mpa=25.0)


def _rebar() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0)


class TestWorkflowWiring:
    def test_default_workflow_does_not_run_the_rule(self) -> None:
        report = run_mabhas9_beam_check(_geometry(), _concrete(), _rebar())
        assert RULE_ID not in report.outcomes_by_rule
        assert report.overall_status is not OverallComplianceStatus.BLOCKED

    def test_opt_in_workflow_reports_pass_step(self) -> None:
        report = run_mabhas9_beam_check(
            _geometry(),
            _concrete(),
            _rebar(),
            requested_rule_ids=(RULE_ID,),
            flexural_extension_provided_mm=450.0,
            flexural_extension_required_development_length_mm=400.0,
        )
        assert list(report.outcomes_by_rule) == [RULE_ID]
        assert report.outcomes_by_rule[RULE_ID] is EvaluationOutcome.PASS
        assert len(report.trace_steps) == 1
        step = report.trace_steps[0]
        assert step.rule_id == RULE_ID
        assert step.pdf_page == 224
        assert step.printed_page == 204

    def test_opt_in_workflow_without_inputs_is_not_pass(self) -> None:
        report = run_mabhas9_beam_check(
            _geometry(),
            _concrete(),
            _rebar(),
            requested_rule_ids=(RULE_ID,),
        )
        assert report.outcomes_by_rule[RULE_ID] is EvaluationOutcome.INVALID_INPUT
        assert report.overall_status is not OverallComplianceStatus.PASS

    def test_fail_propagates_to_overall_status(self) -> None:
        report = run_mabhas9_beam_check(
            _geometry(),
            _concrete(),
            _rebar(),
            requested_rule_ids=(RULE_ID,),
            flexural_extension_provided_mm=300.0,
            flexural_extension_required_development_length_mm=400.0,
        )
        assert report.outcomes_by_rule[RULE_ID] is EvaluationOutcome.FAIL
        assert report.overall_status is not OverallComplianceStatus.PASS


# ============================================================================
# Independence from the unresolved Clause 9-11-6-3-3 and from finalization
# ============================================================================


class TestIndependenceAndScope:
    def test_pass_does_not_resolve_the_inflection_case(self) -> None:
        step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=450.0,
            required_development_length_mm=400.0,
        )
        assert step.outcome is EvaluationOutcome.PASS
        plan = anchorage_verification_plan()
        inflection = next(
            case
            for case in plan.cases
            if case.record.case is AnchorageCase.AT_POINT_OF_INFLECTION
        )
        # The errata (item 20) resolved the printed direction, so the
        # inflection case is no longer a clause-print contradiction: it is a
        # defined datum that needs a placement input the model cannot express.
        assert (
            inflection.blocker_kind
            is AnchorageBlockerKind.PLACEMENT_INPUT_REQUIRED
        )
        assert plan.is_blocked is True

    def test_cutoff_case_now_only_needs_the_placement_input(self) -> None:
        plan = anchorage_verification_plan()
        cutoff = next(
            case
            for case in plan.cases
            if case.record.case is AnchorageCase.CONTINUED_AT_FLEXURAL_CUTOFF
        )
        assert (
            cutoff.blocker_kind is AnchorageBlockerKind.PLACEMENT_INPUT_REQUIRED
        )
        assert cutoff.record.related_rule_id == RULE_ID
        assert cutoff.is_verifiable is False

    def test_rule_does_not_make_a_design_finalizable(self) -> None:
        from beamgenius.engine.design_orchestration import (
            run_design_orchestration,
        )

        result = run_design_orchestration(
            BeamGeometry(
                bw_mm=300.0,
                h_mm=500.0,
                d_effective_mm=440.0,
                clear_cover_mm=40.0,
                stirrup_diameter_mm=10.0,
            ),
            ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0),
            RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0),
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        assert result.anchorage_verified is None
        assert result.is_finalizable is False
