"""End-to-end integration tests for BG-FLEX-EXT-001 in the design orchestrator.

Scope
-----

These tests cover the *integration* of the already-verified Clause 9-11-6-2-4
rule (``flexural_extension_mabhas9.evaluate_flexural_extension_beyond_cutoff``)
into ``run_design_orchestration``:

* the two explicit inputs are recorded verbatim in the immutable
  :class:`DesignInputSnapshot`, labelled with their provenance, and serialized
  into the design report,
* changing either value changes the snapshot identity, and no stale result is
  reused (there is no result cache; each run carries its own step),
* the real orchestrator path produces PASS / FAIL / INVALID_INPUT /
  JURISDICTION_BLOCKED outcomes from the verified evaluator (no duplicated
  engineering calculation here),
* the rule stays opt-in (not in ``DEFAULT_MABHAS9_CHECK_RULES``) and is only
  executable under ``MABHAS_9_COMPLIANCE``,
* a PASS never implies anchorage verification or finalizability, and the
  unresolved anchorage boundaries (Clause 9-11-6-3-3, support-face embedment)
  are untouched.

No test in this file claims source correctness beyond the verified clause and
the explicit caller inputs.
"""

from __future__ import annotations

import json
import math

import pytest

from beamgenius import design_report_json, design_report_text
from beamgenius.domain.enums import (
    EvaluationOutcome,
    FlangeCondition,
    JurisdictionMode,
    SectionType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.engine import DEFAULT_MABHAS9_CHECK_RULES, run_mabhas9_beam_check
from beamgenius.engine.anchorage_mabhas9 import anchorage_verification_plan
from beamgenius.engine.design_orchestration import (
    DesignOrchestrationResult,
    InputOrigin,
    run_design_orchestration,
)
from beamgenius.registry import require_rule
from beamgenius.registry.catalog import RULE_BG_FLEX_EXT_001

RULE_ID = RULE_BG_FLEX_EXT_001.rule_id


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def _geometry() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
    )


def _concrete() -> ConcreteMaterial:
    return ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)


def _rebar() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)


def _run(
    *, geometry: BeamGeometry | None = None, **overrides: object
) -> DesignOrchestrationResult:
    kwargs: dict[str, object] = {
        "mu_nmm": 100e6,
        "aggregate_size_mm": 20.0,
    }
    kwargs.update(overrides)
    return run_design_orchestration(
        _geometry() if geometry is None else geometry,
        _concrete(),
        _rebar(),
        **kwargs,  # type: ignore[arg-type]
    )


def _geometry_with_bars() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=437.5,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        tension_rebar_groups=(RebarGroup(25.0, 4, 1),),
    )


def _document(result: DesignOrchestrationResult) -> dict[str, object]:
    return json.loads(design_report_json(result))


# ---------------------------------------------------------------------------
# 1. Snapshot capture, provenance, identity
# ---------------------------------------------------------------------------


class TestSnapshotCapture:
    def test_absent_by_default(self) -> None:
        result = _run()
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.flexural_extension_provided_mm is None
        assert snapshot.flexural_extension_required_development_length_mm is None
        assert (
            snapshot.input_origin("flexural_extension_provided_mm")
            is InputOrigin.ABSENT
        )
        assert (
            snapshot.input_origin(
                "flexural_extension_required_development_length_mm"
            )
            is InputOrigin.ABSENT
        )
        # The rule was not requested: no step, unchanged result shape.
        assert result.flexural_extension_step is None

    def test_values_are_recorded_verbatim_and_labelled_supplied(self) -> None:
        result = _run(
            flexural_extension_provided_mm=852.5,
            flexural_extension_required_development_length_mm=731.25,
        )
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.flexural_extension_provided_mm == 852.5
        assert (
            snapshot.flexural_extension_required_development_length_mm == 731.25
        )
        assert (
            snapshot.input_origin("flexural_extension_provided_mm")
            is InputOrigin.SUPPLIED
        )
        assert (
            snapshot.input_origin(
                "flexural_extension_required_development_length_mm"
            )
            is InputOrigin.SUPPLIED
        )

    def test_snapshot_identity_changes_with_either_value(self) -> None:
        base = _run(
            flexural_extension_provided_mm=800.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        same = _run(
            flexural_extension_provided_mm=800.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        different_provided = _run(
            flexural_extension_provided_mm=800.5,
            flexural_extension_required_development_length_mm=700.0,
        )
        different_required = _run(
            flexural_extension_provided_mm=800.0,
            flexural_extension_required_development_length_mm=700.5,
        )
        assert base.inputs is not None
        assert same.inputs is not None
        assert different_provided.inputs is not None
        assert different_required.inputs is not None
        assert base.inputs == same.inputs
        assert base.inputs != different_provided.inputs
        assert base.inputs != different_required.inputs
        assert base.inputs.geometry is not same.inputs.geometry

    def test_no_stale_result_is_reused_between_runs(self) -> None:
        """Each run evaluates the values it received; there is no result cache."""
        failing = _run(
            flexural_extension_provided_mm=650.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        passing = _run(
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        assert failing.flexural_extension_step is not None
        assert passing.flexural_extension_step is not None
        assert failing.flexural_extension_step.outcome is EvaluationOutcome.FAIL
        assert passing.flexural_extension_step.outcome is EvaluationOutcome.PASS
        assert (
            failing.flexural_extension_step.intermediate_values[
                "extension_deficit_mm"
            ]
            == 50.0
        )
        assert (
            passing.flexural_extension_step.intermediate_values[
                "extension_deficit_mm"
            ]
            == 0.0
        )

    def test_report_snapshot_carries_both_values_and_origins(self) -> None:
        result = _run(
            flexural_extension_provided_mm=812.5,
            flexural_extension_required_development_length_mm=700.0,
        )
        document = _document(result)
        inputs = document["inputs"]
        assert isinstance(inputs, dict)
        assert inputs["flexural_extension"] == {
            "provided_mm": {"value": 812.5, "unit": "mm"},
            "required_development_length_mm": {"value": 700.0, "unit": "mm"},
        }
        origins = inputs["origins"]
        assert isinstance(origins, dict)
        assert origins["flexural_extension_provided_mm"] == "SUPPLIED"
        assert (
            origins["flexural_extension_required_development_length_mm"]
            == "SUPPLIED"
        )

    def test_report_snapshot_keeps_absent_values_absent(self) -> None:
        document = _document(_run())
        inputs = document["inputs"]
        assert isinstance(inputs, dict)
        assert inputs["flexural_extension"] == {
            "provided_mm": None,
            "required_development_length_mm": None,
        }
        origins = inputs["origins"]
        assert isinstance(origins, dict)
        assert origins["flexural_extension_provided_mm"] == "ABSENT"
        assert (
            origins["flexural_extension_required_development_length_mm"]
            == "ABSENT"
        )


# ---------------------------------------------------------------------------
# 2. Real orchestrator execution path
# ---------------------------------------------------------------------------


class TestExecutionOutcomes:
    def test_equality_at_the_boundary_passes(self) -> None:
        result = _run(
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.PASS
        assert step.rule_id == RULE_ID
        assert step.clause_or_equation == RULE_BG_FLEX_EXT_001.clause_or_equation
        assert step.pdf_page == 224
        assert step.printed_page == 204
        assert step.intermediate_values["extension_deficit_mm"] == 0.0
        assert (
            step.intermediate_values["extension_to_development_length_ratio"]
            == 1.0
        )

    def test_extension_above_required_passes(self) -> None:
        result = _run(
            flexural_extension_provided_mm=900.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.PASS
        assert (
            step.intermediate_values["extension_to_development_length_ratio"]
            == pytest.approx(900.0 / 700.0)
        )

    def test_extension_below_required_fails_with_the_deficit(self) -> None:
        result = _run(
            flexural_extension_provided_mm=650.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.FAIL
        assert step.intermediate_values["extension_deficit_mm"] == 50.0
        assert [d.code for d in step.diagnostics] == [
            "INSUFFICIENT_FLEXURAL_BAR_EXTENSION_BEYOND_CUTOFF"
        ]
        assert "50.0 mm" in step.message

    def test_only_provided_extension_is_invalid_input(self) -> None:
        result = _run(flexural_extension_provided_mm=700.0)
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert [d.code for d in step.diagnostics] == [
            "MISSING_REQUIRED_DEVELOPMENT_LENGTH"
        ]
        assert step.diagnostics[0].field_name == "required_development_length_mm"

    def test_only_required_length_is_invalid_input(self) -> None:
        result = _run(flexural_extension_required_development_length_mm=700.0)
        step = result.flexural_extension_step
        assert step is not None
        # A partial request must not be silently treated as "not requested":
        # that would hide a missing value behind a None step.
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert [d.code for d in step.diagnostics] == [
            "MISSING_PROVIDED_EXTENSION_BEYOND_CUTOFF"
        ]
        assert (
            step.diagnostics[0].field_name
            == "provided_extension_beyond_cutoff_mm"
        )

    @pytest.mark.parametrize("provided", [-1.0, -0.001, math.inf, math.nan])
    def test_malformed_provided_extension_is_invalid_and_never_pass(
        self, provided: float
    ) -> None:
        result = _run(
            flexural_extension_provided_mm=provided,
            flexural_extension_required_development_length_mm=700.0,
        )
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.outcome is not EvaluationOutcome.PASS
        assert [d.code for d in step.diagnostics] == [
            "INVALID_PROVIDED_EXTENSION_BEYOND_CUTOFF"
        ]

    @pytest.mark.parametrize("required", [0.0, -5.0, math.inf, math.nan])
    def test_malformed_required_length_is_invalid_and_never_pass(
        self, required: float
    ) -> None:
        result = _run(
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=required,
        )
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.outcome is not EvaluationOutcome.PASS
        assert [d.code for d in step.diagnostics] == [
            "INVALID_REQUIRED_DEVELOPMENT_LENGTH"
        ]

    def test_zero_provided_extension_with_positive_requirement_fails(self) -> None:
        result = _run(
            flexural_extension_provided_mm=0.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.FAIL
        assert step.intermediate_values["extension_deficit_mm"] == 700.0


# ---------------------------------------------------------------------------
# 3. Jurisdiction gating and opt-in membership
# ---------------------------------------------------------------------------


class TestGatingAndOptIn:
    def test_rule_is_verified_and_executable(self) -> None:
        rule = require_rule(RULE_ID)
        assert rule.status.name == "VERIFIED"
        assert rule.category.name == "CODE_RULE"
        assert rule.execution_allowed is True
        assert rule.blocked_reason == ""

    def test_not_in_default_check_rule_set(self) -> None:
        assert RULE_ID not in DEFAULT_MABHAS9_CHECK_RULES

    def test_default_beam_check_does_not_run_the_rule(self) -> None:
        report = run_mabhas9_beam_check(_geometry(), _concrete(), _rebar())
        assert RULE_ID not in report.outcomes_by_rule
        # Supplying the inputs does not activate the rule: it must be requested
        # explicitly (the inputs are not a request signal in the check workflow).
        report_with_inputs = run_mabhas9_beam_check(
            _geometry(),
            _concrete(),
            _rebar(),
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        assert RULE_ID not in report_with_inputs.outcomes_by_rule

    def test_beam_check_runs_the_rule_when_explicitly_requested(self) -> None:
        report = run_mabhas9_beam_check(
            _geometry(),
            _concrete(),
            _rebar(),
            requested_rule_ids=(RULE_ID,),
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        assert report.outcomes_by_rule[RULE_ID] is EvaluationOutcome.PASS

    def test_beam_check_jurisdiction_blocks_the_rule(self) -> None:
        report = run_mabhas9_beam_check(
            _geometry(),
            _concrete(),
            _rebar(),
            requested_rule_ids=(RULE_ID,),
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        assert (
            report.outcomes_by_rule[RULE_ID]
            is EvaluationOutcome.JURISDICTION_BLOCKED
        )

    def test_orchestrator_jurisdiction_blocks_the_rule(self) -> None:
        result = _run(
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.JURISDICTION_BLOCKED
        # The run itself cannot proceed under the blocked jurisdiction; the
        # extension step is still recorded honestly.
        assert result.as_design_mm2 is None
        document = _document(result)
        extension = document["flexural_extension"]
        assert isinstance(extension, dict)
        step_payload = extension["step"]
        assert isinstance(step_payload, dict)
        assert step_payload["evaluation_outcome"] == "JURISDICTION_BLOCKED"

    def test_mabhas9_jurisdiction_allows_the_rule(self) -> None:
        result = _run(
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        step = result.flexural_extension_step
        assert step is not None
        assert step.outcome is EvaluationOutcome.PASS


# ---------------------------------------------------------------------------
# 4. Fail-closed boundaries: anchorage, finalization, unrelated results
# ---------------------------------------------------------------------------


class TestFailClosedBoundaries:
    def test_pass_does_not_verify_anchorage_or_finalize(self) -> None:
        result = _run(
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        step = result.flexural_extension_step
        assert step is not None and step.outcome is EvaluationOutcome.PASS
        assert result.anchorage_verified is None
        assert result.is_finalizable is False
        document = _document(result)
        assert document["is_finalizable"] is False
        limitations = "\n".join(document["limitations"])  # type: ignore[arg-type]
        assert "Anchorage was not verified" in limitations
        assert "BG-FLEX-EXT-001 passed for Clause 9-11-6-2-4 only" in limitations

    def test_anchorage_boundaries_are_unchanged(self) -> None:
        plan = anchorage_verification_plan()
        assert plan.is_blocked is True
        assert require_rule("BG-BENT-ANCHOR-PENDING").execution_allowed is False
        assert require_rule("BG-FLEX-EXT-PENDING").execution_allowed is False

    def test_extension_fail_is_reported_and_does_not_fake_a_verdict(self) -> None:
        result = _run(
            flexural_extension_provided_mm=650.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        step = result.flexural_extension_step
        assert step is not None and step.outcome is EvaluationOutcome.FAIL
        document = _document(result)
        limitations = "\n".join(document["limitations"])  # type: ignore[arg-type]
        assert "BG-FLEX-EXT-001 reports FAIL" in limitations
        assert result.is_finalizable is False
        assert result.anchorage_verified is None
        # The FAIL is not reinterpreted as a candidate-level PASS/FAIL, and it
        # is not promoted to an overall FAIL: the opt-in extension step is not
        # part of the finalization gate, so the design's overall status stays
        # the blocked state that the unresolved anchorage and the unevaluated
        # shear/transverse/development-length checks produce.
        assert document["overall_status"] == "UNVERIFIED_RULE_BLOCKED"

    def test_extension_step_does_not_change_candidate_results(self) -> None:
        without = _run()
        with_pass = _run(
            flexural_extension_provided_mm=900.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        with_fail = _run(
            flexural_extension_provided_mm=300.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        for other in (with_pass, with_fail):
            assert other.as_design_mm2 == without.as_design_mm2
            assert tuple(c.label for c in other.candidates) == tuple(
                c.label for c in without.candidates
            )
            assert tuple(c.label for c in other.compliant_candidates) == tuple(
                c.label for c in without.compliant_candidates
            )
            assert tuple(
                (
                    r.spacing_check.outcome,
                    r.cover_check.outcome,
                    r.capacity_check.outcome,
                    (
                        r.rect_tie_unrestrained_check.outcome
                        if r.rect_tie_unrestrained_check is not None
                        else None
                    ),
                    r.ld_check.outcome if r.ld_check is not None else None,
                )
                for r in other.results
            ) == tuple(
                (
                    r.spacing_check.outcome,
                    r.cover_check.outcome,
                    r.capacity_check.outcome,
                    (
                        r.rect_tie_unrestrained_check.outcome
                        if r.rect_tie_unrestrained_check is not None
                        else None
                    ),
                    r.ld_check.outcome if r.ld_check is not None else None,
                )
                for r in without.results
            )
            assert other.anchorage_verified is None
            assert other.is_finalizable is False

    def test_extension_step_does_not_change_the_check_verdict(self) -> None:
        """The opt-in step is reported separately; it does not edit the verdict."""
        without = _run(geometry=_geometry_with_bars())
        with_fail = _run(
            geometry=_geometry_with_bars(),
            flexural_extension_provided_mm=300.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        assert without.is_check_mode is True
        assert with_fail.is_check_mode is True
        assert with_fail.flexural_extension_step is not None
        assert (
            with_fail.flexural_extension_step.outcome is EvaluationOutcome.FAIL
        )
        assert with_fail.check_verdict == without.check_verdict
        assert with_fail.check_verdict_reason == without.check_verdict_reason
        assert with_fail.anchorage_verified is None
        assert with_fail.is_finalizable is False

    def test_no_placement_input_is_inferred_from_geometry(self) -> None:
        """Geometry alone never produces an extension step or a PASS."""
        result = _run(geometry=_geometry_with_bars())
        assert result.flexural_extension_step is None
        assert result.inputs is not None
        assert result.inputs.flexural_extension_provided_mm is None
        assert (
            result.inputs.flexural_extension_required_development_length_mm is None
        )


# ---------------------------------------------------------------------------
# 5. Report visibility
# ---------------------------------------------------------------------------


class TestReportVisibility:
    def test_json_reports_not_requested_when_absent(self) -> None:
        document = _document(_run())
        extension = document["flexural_extension"]
        assert isinstance(extension, dict)
        assert extension["is_requested"] is False
        assert extension["step"] is None

    def test_json_reports_pass_step(self) -> None:
        document = _document(
            _run(
                flexural_extension_provided_mm=700.0,
                flexural_extension_required_development_length_mm=700.0,
            )
        )
        extension = document["flexural_extension"]
        assert isinstance(extension, dict)
        assert extension["is_requested"] is True
        step = extension["step"]
        assert isinstance(step, dict)
        assert step["rule_id"] == RULE_ID
        assert step["status"] == "PASS"
        assert step["evaluation_outcome"] == "PASS"
        assert step["clause_or_equation"] == (
            RULE_BG_FLEX_EXT_001.clause_or_equation
        )
        assert step["pdf_page"] == 224
        assert step["printed_page"] == 204
        assert step["intermediate_values"]["extension_deficit_mm"] == 0.0

    def test_json_reports_fail_step_with_deficit(self) -> None:
        document = _document(
            _run(
                flexural_extension_provided_mm=650.0,
                flexural_extension_required_development_length_mm=700.0,
            )
        )
        step = document["flexural_extension"]["step"]  # type: ignore[index]
        assert isinstance(step, dict)
        assert step["status"] == "FAIL"
        assert step["intermediate_values"]["extension_deficit_mm"] == 50.0
        assert [d["code"] for d in step["diagnostics"]] == [
            "INSUFFICIENT_FLEXURAL_BAR_EXTENSION_BEYOND_CUTOFF"
        ]

    def test_json_reports_missing_input_as_fail_status(self) -> None:
        document = _document(_run(flexural_extension_provided_mm=700.0))
        step = document["flexural_extension"]["step"]  # type: ignore[index]
        assert isinstance(step, dict)
        assert step["status"] == "FAIL"
        assert step["evaluation_outcome"] == "INVALID_INPUT"
        assert [d["code"] for d in step["diagnostics"]] == [
            "MISSING_REQUIRED_DEVELOPMENT_LENGTH"
        ]

    def test_text_report_shows_the_extension_section(self) -> None:
        text = design_report_text(
            _run(
                flexural_extension_provided_mm=650.0,
                flexural_extension_required_development_length_mm=700.0,
            )
        )
        assert "FLEXURAL BAR EXTENSION (Clause 9-11-6-2-4)" in text
        assert f"{RULE_ID}: FAIL" in text
        assert "extension_deficit_mm=50.0" in text
        assert "required_development_length_mm=700.0" in text
        assert "provided_extension=650.0 mm" in text

    def test_text_report_shows_not_requested(self) -> None:
        text = design_report_text(_run())
        assert "FLEXURAL BAR EXTENSION (Clause 9-11-6-2-4)" in text
        assert "not requested" in text

    def test_extension_outcome_is_counted_in_checks_summary(self) -> None:
        base = _document(_run())["checks_summary"]
        passing = _document(
            _run(
                flexural_extension_provided_mm=700.0,
                flexural_extension_required_development_length_mm=700.0,
            )
        )["checks_summary"]
        failing = _document(
            _run(
                flexural_extension_provided_mm=650.0,
                flexural_extension_required_development_length_mm=700.0,
            )
        )["checks_summary"]
        assert isinstance(base, dict)
        assert isinstance(passing, dict)
        assert isinstance(failing, dict)
        assert passing["PASS"] == base["PASS"] + 1
        assert failing["FAIL"] == base["FAIL"] + 1
        assert failing["PASS"] == base["PASS"]

    def test_serialization_is_deterministic(self) -> None:
        result = _run(
            flexural_extension_provided_mm=700.0,
            flexural_extension_required_development_length_mm=700.0,
        )
        first = design_report_json(result)
        second = design_report_json(result)
        assert first == second
        assert json.loads(first)["flexural_extension"] == json.loads(second)[
            "flexural_extension"
        ]
