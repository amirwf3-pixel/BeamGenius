"""Contract tests for the read-only design report projection (`beamgenius.report`).

These tests exercise the output layer only. They assert:

* deterministic, parseable JSON with a versioned schema,
* an explicit, total mapping from every internal ``EvaluationOutcome`` to the
  four external report statuses,
* that a blocked / unevaluated / invalid check is never reported as ``PASS``,
* that rule IDs, raw outcomes, inputs, intermediate values and units survive
  the projection,
* safe handling of non-finite numbers and of absent/optional values,
* that both output formats are projections of the same canonical mapping.

The fixtures reuse the real production entry point
(``run_design_orchestration``) so the report is tested against genuine engine
output rather than hand-built stand-ins.
"""

from __future__ import annotations

import json
from typing import Dict, Tuple

import pytest

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteWeightClass,
    DiagnosticSeverity,
    EvaluationOutcome,
    FlangeCondition,
    JurisdictionMode,
    SectionType,
    SeismicFrameType,
    SteelGradeClass,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
    StirrupLayout,
)
from beamgenius.domain.trace import CalculationTraceStep, EngineeringDiagnostic
from beamgenius.engine.design_orchestration import (
    CandidateComplianceResult,
    DesignOrchestrationResult,
    run_design_orchestration,
)
from beamgenius.engine.support_reinforcement_mabhas9 import (
    SupportContinuationType,
)
from beamgenius.rebar.catalog import RebarCatalogCandidate
from beamgenius.registry import require_rule
from beamgenius.report import (
    REPORT_KIND,
    SCHEMA_VERSION,
    ReportStatus,
    build_design_report,
    design_report_json,
    design_report_text,
    report_status_for,
)

# The external vocabulary is part of the published contract.
_EXPECTED_STATUSES = {"PASS", "FAIL", "NOT_EVALUATED", "UNVERIFIED_RULE_BLOCKED"}

# Internal outcomes that must never be upgraded to PASS by the projection.
_NON_PASSING_OUTCOMES = (
    EvaluationOutcome.FAIL,
    EvaluationOutcome.INVALID_INPUT,
    EvaluationOutcome.NOT_APPLICABLE,
    EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
    EvaluationOutcome.JURISDICTION_BLOCKED,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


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


@pytest.fixture
def concrete_with_classifications() -> ConcreteMaterial:
    return ConcreteMaterial(
        fc_prime_mpa=25.0,
        lambda_factor=1.0,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    )


@pytest.fixture
def rebar_with_all_classifications() -> RebarMaterial:
    return RebarMaterial(
        fy_mpa=400.0,
        fyt_mpa=400.0,
        es_mpa=200000.0,
        steel_grade=SteelGradeClass.S400,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    )


@pytest.fixture
def design_result(
    geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
) -> DesignOrchestrationResult:
    """Representative design-mode result with enumerated candidates."""
    return run_design_orchestration(
        geometry, concrete, rebar, mu_nmm=100e6, aggregate_size_mm=20.0
    )


@pytest.fixture
def shear_result(
    geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
) -> DesignOrchestrationResult:
    """Design-mode result that also exercises the shear path."""
    return run_design_orchestration(
        geometry,
        concrete,
        rebar,
        mu_nmm=100e6,
        aggregate_size_mm=20.0,
        vu_n=100e3,
        stirrups=StirrupLayout(
            bar_diameter_mm=10.0, num_legs=2, longitudinal_spacing_s_mm=150.0
        ),
        provided_tie_diameter_mm=10.0,
        provided_spacing_s_mm=150.0,
    )


@pytest.fixture
def blocked_result(
    geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
) -> DesignOrchestrationResult:
    """Unsuccessful orchestration: design could not proceed (no candidates)."""
    return run_design_orchestration(
        geometry,
        concrete,
        rebar,
        mu_nmm=100e6,
        aggregate_size_mm=20.0,
        jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    )


def _check_mode_geometry(*, bar_count: int, cover_mm: float, d_mm: float) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=d_mm,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=cover_mm,
        stirrup_diameter_mm=10.0,
        tension_rebar_groups=(
            RebarGroup(bar_diameter_mm=25.0, bar_count=bar_count, layer_index=1),
        ),
        is_bundled=False,
        top_bar_placement=False,
    )


# ---------------------------------------------------------------------------
# The counting unit of ``checks_summary``: the DISTINCT evaluated step
# ---------------------------------------------------------------------------


def _distinct_evaluated_steps(
    result: DesignOrchestrationResult,
) -> Tuple[CalculationTraceStep, ...]:
    """Return the distinct evaluated steps of a result, by object identity.

    This is an independent statement of what the report counts: it walks the
    result's own collections and keeps the first occurrence of each step
    OBJECT. Two references to the same immutable step object are one
    evaluation (the candidate development-length check is also listed in
    ``ld_steps``); two separate objects are two evaluations even when they
    carry the same rule id.
    """
    references = []
    for candidate_result in result.results:
        references += [
            candidate_result.spacing_check,
            candidate_result.cover_check,
            candidate_result.capacity_check,
            candidate_result.min_reinforcement_check,
            candidate_result.flexural_extension_check,
            candidate_result.rect_tie_unrestrained_check,
            candidate_result.ld_check,
        ]
    references += list(result.shear_steps)
    if result.shear_domain is not None:
        references += list(result.shear_domain.steps)
    references += list(result.ld_steps)
    if result.flexural_extension_step is not None:
        references += [result.flexural_extension_step]

    seen: Dict[int, CalculationTraceStep] = {}
    for step in references:
        if step is not None and id(step) not in seen:
            seen[id(step)] = step
    return tuple(seen.values())


def _tally_by_status(steps: Tuple[CalculationTraceStep, ...]) -> Dict[str, int]:
    """Tally a set of evaluated steps by their external report status."""
    tallied = {status: 0 for status in _EXPECTED_STATUSES}
    for step in steps:
        tallied[report_status_for(step.outcome).value] += 1
    return tallied


def _tally_distinct_reported_steps(payload: dict) -> Dict[str, int]:
    """Tally the DISTINCT evaluated steps the report itself represents.

    The report projects the candidate development-length evaluation twice: in
    ``per_candidate_checks`` (in the context of its candidate) and in the
    top-level ``development_length_steps``. The two projections are the same
    evaluation, so the step is counted once - here from the top-level list,
    after the correspondence has been matched (and asserted) rather than
    assumed.
    """
    tallied = {status: 0 for status in _EXPECTED_STATUSES}
    ld_steps = payload["development_length_steps"]
    ld_matched = [False] * len(ld_steps)

    for entry in payload["per_candidate_checks"]:
        for check in entry["checks"]:
            step = check["step"]
            if step is None:
                continue
            if check["name"] == "development_length":
                index = next(
                    (
                        i
                        for i, reported in enumerate(ld_steps)
                        if reported == step and not ld_matched[i]
                    ),
                    None,
                )
                if index is not None:
                    # The same evaluation is projected in
                    # ``development_length_steps``; it is counted there.
                    ld_matched[index] = True
                    continue
            tallied[step["status"]] += 1

    for index, step in enumerate(ld_steps):
        # Every top-level development-length projection is one evaluation and
        # is counted here. A per-candidate development_length check that was
        # matched above is the SAME evaluation and was therefore skipped
        # there; one that has no counterpart here is an evaluation the report
        # represents only in the candidate context and is counted in the loop
        # above.
        tallied[step["status"]] += 1

    for step in payload["shear"]["steps"]:
        tallied[step["status"]] += 1

    domain = payload["shear"]["domain"]
    if domain is not None:
        for step in domain["steps"]:
            tallied[step["status"]] += 1

    extension_step = payload["flexural_extension"]["step"]
    if extension_step is not None:
        tallied[extension_step["status"]] += 1

    return tallied


# ---------------------------------------------------------------------------
# JSON contract
# ---------------------------------------------------------------------------


class TestJsonContract:
    def test_serialization_is_deterministic(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        first = design_report_json(design_result)
        second = design_report_json(design_result)
        assert first == second

    def test_json_is_parseable_and_versioned(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        document = json.loads(design_report_json(design_result))
        # Schema 1.12 corrects the meaning of one field (owner-authorized
        # 2026-11-27): ``is_finalizable`` is derived through a gating
        # predicate — every blocker gates except a known ENUMERATION-scope
        # FAILURE (a rejected candidate's own failed mandatory check), which
        # stays fully reported but no longer, by itself, blocks
        # finalization; 1.11 added ``finalization_scope``,
        # ``construction_readiness``
        # and ``status_meaning`` to the ``recommendation_status`` record so
        # the user-facing status distinguishes software-rule finalizability
        # from construction-ready approval, and adds a finalization-scope
        # limitation (plus a conditional effective-depth-conflict
        # limitation) to ``limitations``. 1.10 added the top-level
        # ``anchorage_verified`` field and the per-candidate
        # ``support_anchorage`` check (BG-ANCH-SUPPORT-001, Clause
        # 9-11-6-3-3, errata item 20); 1.9 separated the two blocker
        # scopes in ``recommendation_status`` and redefined
        # ``unresolved_checks`` as the conditions of the recommended
        # arrangement only (1.8 added the top-level
        # ``recommendation_status`` record next to
        # ``recommended_candidate``; 1.7 added the top-level
        # ``anchorage_evidence`` record and the per-candidate
        # ``flexural_extension_at_candidate_development_length`` check, 1.6
        # added ``finalization`` and the four-state ``overall_status``, 1.5
        # added the per-candidate minimum reinforcement check and
        # ``bounds_sensitivity``, 1.4 extended ``selection_rationale``, 1.3
        # introduced it, 1.2 introduced ``flexural_extension``, 1.1
        # introduced ``inputs``); every earlier field is unchanged (see
        # report.SCHEMA_VERSION).
        assert document["schema_version"] == SCHEMA_VERSION == "1.12"
        assert document["report_kind"] == REPORT_KIND
        assert document["mode"] == "DESIGN"
        assert set(document.keys()) >= {
            "schema_version",
            "report_kind",
            "mode",
            "inputs",
            "overall_status",
            "candidates",
            "per_candidate_checks",
            "checks_summary",
            "limitations",
            "warnings",
            "selection_rationale",
            "recommended_candidate",
            "recommendation_status",
        }

    def test_repeated_serialization_stable_across_indent(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        compact = json.loads(design_report_json(design_result, indent=None))
        pretty = json.loads(design_report_json(design_result, indent=2))
        assert compact == pretty

    def test_text_and_json_are_the_same_projection(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        assert json.loads(design_report_json(design_result)) == build_design_report(
            design_result
        )

    def test_report_does_not_mutate_the_result(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        before = build_design_report(design_result)
        design_report_json(design_result)
        design_report_text(design_result)
        assert build_design_report(design_result) == before


# ---------------------------------------------------------------------------
# Status vocabulary and mapping
# ---------------------------------------------------------------------------


class TestStatusMapping:
    def test_mapping_is_total_over_every_outcome(self) -> None:
        for outcome in EvaluationOutcome:
            status = report_status_for(outcome)
            assert isinstance(status, ReportStatus)
            assert status.value in _EXPECTED_STATUSES

    def test_mapping_is_explicit(self) -> None:
        expected = {
            EvaluationOutcome.PASS: ReportStatus.PASS,
            EvaluationOutcome.EXEMPT: ReportStatus.PASS,
            EvaluationOutcome.COMPUTED: ReportStatus.PASS,
            EvaluationOutcome.NOT_APPLICABLE: ReportStatus.NOT_EVALUATED,
            EvaluationOutcome.FAIL: ReportStatus.FAIL,
            EvaluationOutcome.INVALID_INPUT: ReportStatus.FAIL,
            EvaluationOutcome.UNVERIFIED_RULE_BLOCKED: (
                ReportStatus.UNVERIFIED_RULE_BLOCKED
            ),
            EvaluationOutcome.JURISDICTION_BLOCKED: (
                ReportStatus.UNVERIFIED_RULE_BLOCKED
            ),
        }
        assert set(expected) == set(EvaluationOutcome)
        for outcome, status in expected.items():
            assert report_status_for(outcome) is status

    @pytest.mark.parametrize("outcome", list(EvaluationOutcome))
    def test_projected_status_matches_mapping(self, outcome: EvaluationOutcome) -> None:
        result = _synthetic_result(capacity_outcome=outcome)
        payload = build_design_report(result)
        step = _first_capacity_step(payload)
        assert step["evaluation_outcome"] == outcome.value
        assert step["status"] == report_status_for(outcome).value

    @pytest.mark.parametrize("outcome", list(_NON_PASSING_OUTCOMES))
    def test_blocked_or_unevaluated_is_never_pass(
        self, outcome: EvaluationOutcome
    ) -> None:
        result = _synthetic_result(capacity_outcome=outcome)
        payload = build_design_report(result)
        step = _first_capacity_step(payload)
        assert step["status"] != ReportStatus.PASS.value

    def test_no_projected_step_upgrades_a_non_passing_outcome(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        for entry in payload["per_candidate_checks"]:
            for check in entry["checks"]:
                step = check["step"]
                if step is None:
                    continue
                outcome = EvaluationOutcome(step["evaluation_outcome"])
                assert step["status"] == report_status_for(outcome).value
                if outcome in _NON_PASSING_OUTCOMES:
                    assert step["status"] != ReportStatus.PASS.value

    def test_absent_steps_are_reported_as_not_evaluated(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        """An unrecorded optional check must be visible, never silently dropped."""
        payload = build_design_report(design_result)
        names = {
            check["name"]
            for entry in payload["per_candidate_checks"]
            for check in entry["checks"]
        }
        assert "longitudinal_clear_spacing" in names
        assert "concrete_cover" in names
        assert "flexural_capacity" in names
        assert "minimum_flexural_reinforcement" in names
        assert "flexural_extension_at_candidate_development_length" in names
        assert "rect_tie_unrestrained_bar_spacing" in names
        assert "development_length" in names
        assert "support_anchorage" in names
        for entry in payload["per_candidate_checks"]:
            for check in entry["checks"]:
                if check["step"] is None:
                    assert check["name"] in (
                        "rect_tie_unrestrained_bar_spacing",
                        "minimum_flexural_reinforcement",
                        "flexural_extension_at_candidate_development_length",
                        "support_anchorage",
                    )

        # A result with an explicitly absent check must still name the check.
        synthetic = build_design_report(_synthetic_result())
        absent = [
            check
            for check in synthetic["per_candidate_checks"][0]["checks"]
            if check["step"] is None
        ]
        assert [check["name"] for check in absent] == [
            "minimum_flexural_reinforcement",
            "flexural_extension_at_candidate_development_length",
            "rect_tie_unrestrained_bar_spacing",
            # Absent unless the caller declares a support placement length;
            # it is never assumed and never reported as PASS when absent.
            "support_anchorage",
        ]

    def test_checks_summary_counts_agree_with_reported_steps(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        summary = payload["checks_summary"]
        assert set(summary) == _EXPECTED_STATUSES

        tallied = _tally_distinct_reported_steps(payload)
        assert summary == tallied
        assert sum(summary.values()) > 0


# ---------------------------------------------------------------------------
# checks_summary: the counting unit is the DISTINCT evaluated step
# ---------------------------------------------------------------------------


class TestChecksSummaryCounting:
    """``checks_summary`` must count every evaluated step exactly once.

    One evaluation can be reachable through more than one collection of the
    result: the candidate development-length check is stored both as
    ``CandidateComplianceResult.ld_check`` and in the result's ``ld_steps``
    sequence, and the report projects both. Counting the references would
    count that single evaluation twice, while collapsing evaluations by rule
    id or display name would merge genuinely separate ones.
    """

    def test_development_length_step_referenced_twice_is_counted_once(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        """The candidate development-length evaluation is ONE evaluation."""
        # The two references really are the same immutable step object.
        assert len(design_result.ld_steps) == len(design_result.results)
        for candidate_result, ld_step in zip(
            design_result.results, design_result.ld_steps
        ):
            assert candidate_result.ld_check is ld_step

        blocked_ld = [
            step
            for step in design_result.ld_steps
            if step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        ]
        assert blocked_ld, "the fixture must exercise a blocked development-length rule"

        payload = build_design_report(design_result)
        # The blocked development-length evaluations are counted once each,
        # not twice. The fixture has no other blocked step, so the whole
        # UNVERIFIED_RULE_BLOCKED bucket is exactly this set.
        assert payload["checks_summary"]["UNVERIFIED_RULE_BLOCKED"] == len(blocked_ld)

        # And the total is the number of distinct evaluated steps, not the
        # number of references to them.
        distinct = _distinct_evaluated_steps(design_result)
        references = (
            len(design_result.results) * 7
            + len(design_result.shear_steps)
            + (0 if design_result.shear_domain is None else len(design_result.shear_domain.steps))
            + len(design_result.ld_steps)
            + (0 if design_result.flexural_extension_step is None else 1)
        )
        assert len(distinct) < references, "the fixture must contain a duplicate reference"
        assert sum(payload["checks_summary"].values()) == len(distinct)

    def test_distinct_evaluations_of_the_same_rule_stay_separate(
        self, shear_result: DesignOrchestrationResult
    ) -> None:
        """Two separate evaluations of one rule are counted separately.

        The shear path evaluates BG-SHEAR-VS-001 twice - once for the required
        demand and once for the provided arrangement - and BG-SHEAR-PHI-001
        twice. They are different evaluations with different inputs and must
        not be collapsed.
        """
        vs_steps = [
            step
            for step in _distinct_evaluated_steps(shear_result)
            if step.rule_id == "BG-SHEAR-VS-001"
        ]
        assert len(vs_steps) == 2, "the shear path must evaluate BG-SHEAR-VS-001 twice"
        assert len({id(step) for step in vs_steps}) == 2
        # They are different evaluations: the required-demand evaluation and
        # the provided-arrangement verification carry different results.
        assert vs_steps[0] != vs_steps[1]
        assert vs_steps[0].final_result != vs_steps[1].final_result

        payload = build_design_report(shear_result)
        reported = [
            step
            for step in payload["shear"]["steps"]
            if step["rule_id"] == "BG-SHEAR-VS-001"
        ]
        assert len(reported) == 2

        # Both are counted: the summary agrees with the distinct-step tally.
        assert payload["checks_summary"] == _tally_distinct_reported_steps(payload)
        assert payload["checks_summary"] == _tally_by_status(
            _distinct_evaluated_steps(shear_result)
        )

    def test_summary_keeps_every_status_meaning(
        self,
        design_result: DesignOrchestrationResult,
        shear_result: DesignOrchestrationResult,
    ) -> None:
        """No step is dropped, and no step changes its meaning.

        A blocked, invalid or jurisdiction-blocked check never lands in the
        PASS bucket, a failure is never dropped, and a not-applicable rule is
        reported as NOT_EVALUATED rather than as a pass.
        """
        for result in (design_result, shear_result):
            payload = build_design_report(result)
            summary = payload["checks_summary"]
            steps = _distinct_evaluated_steps(result)

            # Nothing is dropped and nothing is invented.
            assert sum(summary.values()) == len(steps)

            expected = _tally_by_status(steps)
            assert summary == expected

            # Every individual outcome keeps its own bucket.
            for step in steps:
                status = report_status_for(step.outcome).value
                assert status in _EXPECTED_STATUSES
                if step.outcome in (
                    EvaluationOutcome.FAIL,
                    EvaluationOutcome.INVALID_INPUT,
                    EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
                    EvaluationOutcome.JURISDICTION_BLOCKED,
                ):
                    assert status != ReportStatus.PASS.value

    def test_check_mode_summary_matches_its_distinct_steps(
        self,
        concrete_with_classifications: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """The corrected check-mode workflow reports a faithful summary."""
        geom = _check_mode_geometry(bar_count=3, cover_mm=60.0, d_mm=417.5)
        result = run_design_orchestration(
            geom,
            concrete_with_classifications,
            rebar_with_all_classifications,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        assert result.is_check_mode is True

        payload = build_design_report(result)
        assert payload["mode"] == "CHECK"
        # The check-mode correction is unaffected: one arrangement, one set of
        # per-candidate checks.
        assert payload["candidates"]["count"] == 1
        assert len(payload["per_candidate_checks"]) == 1

        assert payload["checks_summary"] == _tally_distinct_reported_steps(payload)
        assert payload["checks_summary"] == _tally_by_status(
            _distinct_evaluated_steps(result)
        )

    def test_summary_of_a_run_whose_design_stage_was_blocked_is_not_a_pass(
        self, blocked_result: DesignOrchestrationResult
    ) -> None:
        """A run whose design stage was blocked reports no PASS.

        The required-area rule WAS evaluated - the gatekeeper refused it on
        the jurisdiction - so the outcome is *unknown*
        (UNVERIFIED_RULE_BLOCKED), which is not the same as "nothing was
        evaluated" (NOT_EVALUATED). The overall status now agrees with the
        per-check status of the step that was blocked.
        """
        payload = build_design_report(blocked_result)
        assert payload["overall_status"] == ReportStatus.UNVERIFIED_RULE_BLOCKED.value
        assert payload["checks_summary"]["PASS"] == 0
        assert sum(payload["checks_summary"].values()) == len(
            _distinct_evaluated_steps(blocked_result)
        )


# ---------------------------------------------------------------------------
# Traceability: rule IDs, inputs, intermediate values, units
# ---------------------------------------------------------------------------


class TestTraceability:
    def test_rule_ids_are_preserved(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        rule_ids = {step["rule_id"] for step in _all_steps(payload)}
        assert "BG-DETAIL-LONG-SPACING-001" in rule_ids
        assert "BG-DETAIL-COVER-001" in rule_ids
        assert "BG-FLEX-RECT-SINGLY-001" in rule_ids
        for step in _all_steps(payload):
            assert step["rule_id"]
            assert isinstance(step["verification_status"], str)
            assert step["verification_status"]

    def test_units_are_explicit_where_known(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        assert payload["as_design"]["unit"] == "mm^2"
        for item in payload["candidates"]["items"]:
            assert item["total_area"]["unit"] == "mm^2"
        for step in _all_steps(payload):
            assert "unit" in step

    def test_shear_units_are_explicit(
        self, shear_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(shear_result)
        shear = payload["shear"]
        assert shear["required_av_over_s"]["unit"] == "mm^2/mm"
        assert shear["minimum_av_over_s"]["unit"] == "mm^2/mm"
        assert shear["s_max"]["unit"] == "mm"
        assert shear["provided_stirrups"]["av_over_s_mm2_per_mm"] is not None
        assert shear["steps"], "expected shear trace steps"

    def test_inputs_and_intermediate_values_are_included(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        capacity = _first_capacity_step(payload)
        assert capacity["normalized_inputs"]["as_provided_mm2"] is not None
        assert capacity["intermediate_values"], "expected capacity intermediates"
        assert capacity["final_result"] is not None

    def test_rebar_candidate_details_are_preserved(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        assert payload["candidates"]["count"] == len(design_result.candidates)
        item = payload["candidates"]["items"][0]
        assert item["label"] == design_result.candidates[0].label
        assert item["constructability_verified"] is False
        assert item["groups"]
        group = item["groups"][0]
        assert group["bar_diameter_mm"] is not None
        assert group["bar_count"] >= 1

    def test_source_metadata_is_preserved(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        step = _first_capacity_step(payload)
        assert step["source_document"]
        assert step["clause_or_equation"]
        assert step["symbolic_formula"]
        assert step["pdf_page"] is not None
        assert step["printed_page"] is not None


# ---------------------------------------------------------------------------
# Optional / absent / non-finite values
# ---------------------------------------------------------------------------


class TestOptionalAndNonFiniteValues:
    def test_unsuccessful_result_reports_absent_values_as_null(
        self, blocked_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(blocked_result)
        assert payload["as_design"] is None
        assert payload["candidates"] == {"count": 0, "items": []}
        assert payload["compliant_candidate_count"] == 0
        assert payload["recommended_candidate"] is None
        assert payload["per_candidate_checks"] == []
        assert payload["shear"]["provided_stirrups"] is None
        assert payload["shear"]["required_av_over_s"] is None
        assert payload["shear"]["domain"] is None
        assert payload["development_length_steps"] == []
        # The failure itself must remain visible, not be hidden.
        assert payload["diagnostics"]
        assert payload["diagnostics"][0]["code"] == "AS_DESIGN_FAILED"

    def test_unsuccessful_result_payload_serializes(
        self, blocked_result: DesignOrchestrationResult
    ) -> None:
        document = json.loads(design_report_json(blocked_result))
        assert document["mode"] == "DESIGN"
        # The design stage was evaluated and blocked, so the outcome is
        # unknown rather than "nothing was evaluated".
        assert document["overall_status"] == ReportStatus.UNVERIFIED_RULE_BLOCKED.value

    def test_absent_shear_is_not_reported_as_passing(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        shear = payload["shear"]
        assert shear["shear_compliant"] is None
        assert shear["shear_compliant_status"] == ReportStatus.NOT_EVALUATED.value

    @pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
    def test_non_finite_values_are_encoded_as_null_with_a_warning(
        self, bad: float
    ) -> None:
        result = _synthetic_result(capacity_intermediate=bad, capacity_final=bad)
        text = design_report_json(result)
        # Must be strict JSON: no NaN / Infinity literals.
        assert "NaN" not in text
        assert "Infinity" not in text
        document = json.loads(text)
        step = _first_capacity_step(document)
        assert step["final_result"] is None
        assert document["warnings"], "non-finite values must be reported"
        assert any("non-finite" in warning for warning in document["warnings"])

    def test_finite_values_are_not_rounded_or_reformatted(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(design_result)
        assert payload["as_design"]["value"] == design_result.as_design_mm2
        capacity = _first_capacity_step(payload)
        raw = design_result.results[0].capacity_check.final_result
        assert capacity["final_result"] == raw


# ---------------------------------------------------------------------------
# Text output
# ---------------------------------------------------------------------------


class TestTextReport:
    def test_text_report_is_deterministic(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        assert design_report_text(design_result) == design_report_text(design_result)

    def test_text_report_covers_inputs_outputs_statuses_and_limitations(
        self, shear_result: DesignOrchestrationResult
    ) -> None:
        text = design_report_text(shear_result)
        # Outputs and units.
        assert "As,design:" in text
        assert "mm^2" in text
        # Statuses (including non-passing ones) and rule IDs.
        assert "PER-CANDIDATE CHECKS" in text
        assert "UNVERIFIED_RULE_BLOCKED" in text
        assert "BG-FLEX-RECT-SINGLY-001" in text
        assert "CHECKS SUMMARY" in text
        # Shear section with explicit units and provenance.
        assert "SHEAR" in text
        assert "mm^2/mm" in text
        assert "provided stirrups:" in text
        # Limitations must be stated, not implied.
        assert "LIMITATIONS" in text
        assert "constructability_verified is always False" in text
        assert "not a complete design certificate" in text

    def test_text_report_lists_absent_checks_as_not_evaluated(self) -> None:
        text = design_report_text(_synthetic_result())
        assert "NOT_EVALUATED" in text
        assert "no trace step recorded" in text

    def test_text_report_of_unsuccessful_result(
        self, blocked_result: DesignOrchestrationResult
    ) -> None:
        text = design_report_text(blocked_result)
        assert "AS_DESIGN_FAILED" in text
        assert "REINFORCEMENT CANDIDATES (enumerated: 0" in text
        # The design stage was evaluated and blocked: the outcome is unknown,
        # not "nothing was evaluated".
        assert "overall_status: UNVERIFIED_RULE_BLOCKED" in text
        assert "RECOMMENDED CANDIDATE" in text
        assert "(none)" in text

    def test_text_report_shows_transverse_domain_and_unresolved_tie_limit(
        self, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """The text report must expose the transverse-reinforcement (tie) domain.

        For a MEDIUM_DUCTILITY beam the seismic tie-spacing rule is not
        executable, so no maximum tie spacing is resolved. That unresolved state
        must be visible in the engineer-facing text — otherwise the only spacing
        value rendered is the unrelated shear ``s_max`` of a different clause,
        which could be mistaken for the tie-spacing requirement.
        """
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            clear_cover_mm=40.0, stirrup_diameter_mm=10.0,
            is_bundled=False,
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
        )
        result = run_design_orchestration(
            geom, concrete, rebar,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
            vu_n=100e3,
            stirrups=StirrupLayout(
                bar_diameter_mm=10.0, num_legs=2, longitudinal_spacing_s_mm=100.0
            ),
            provided_tie_diameter_mm=10.0,
            provided_spacing_s_mm=100.0,
            longitudinal_yield_strength_mpa=400.0,
            provided_clear_spacing_mm=100.0,
        )
        # The JSON mapping already carries the unresolved state...
        payload = build_design_report(result)
        assert payload["shear"]["domain"]["tie_cc_spacing_max"] is None
        # ...and the text report must not drop it.
        text = design_report_text(result)
        assert "TRANSVERSE REINFORCEMENT (tie rules)" in text
        assert "BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001" in text
        assert "UNVERIFIED_RULE_BLOCKED" in text
        assert "tie centre-to-centre spacing maximum: not available" in text
        assert "UNRESOLVED" in text
        assert "do not read the s_max value above as the tie-spacing requirement" in text


# ---------------------------------------------------------------------------
# Engine-verdict semantics for overall_status
# ---------------------------------------------------------------------------


class TestOverallStatus:
    def test_design_mode_without_finalization_is_not_pass(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        assert design_result.is_finalizable is False
        payload = build_design_report(design_result)
        assert payload["overall_status"] != ReportStatus.PASS.value
        assert payload["is_finalizable"] is False

    def test_check_mode_passing_uses_engine_verdict(
        self,
        concrete_with_classifications: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        geom = _check_mode_geometry(bar_count=3, cover_mm=60.0, d_mm=417.5)
        result = run_design_orchestration(
            geom,
            concrete_with_classifications,
            rebar_with_all_classifications,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        assert result.is_check_mode is True
        assert result.check_verdict is True
        payload = build_design_report(result)
        assert payload["mode"] == "CHECK"
        assert payload["overall_status"] == ReportStatus.PASS.value

    def test_check_mode_failing_uses_engine_verdict(
        self,
        concrete_with_classifications: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        geom = BeamGeometry(
            bw_mm=300.0,
            h_mm=500.0,
            d_effective_mm=422.0,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            clear_cover_mm=60.0,
            stirrup_diameter_mm=10.0,
            tension_rebar_groups=(
                RebarGroup(bar_diameter_mm=16.0, bar_count=3, layer_index=1),
            ),
            is_bundled=False,
            top_bar_placement=False,
        )
        result = run_design_orchestration(
            geom,
            concrete_with_classifications,
            rebar_with_all_classifications,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        assert result.check_verdict is False
        payload = build_design_report(result)
        assert payload["overall_status"] == ReportStatus.FAIL.value
        assert payload["check_verdict_reason"]

    def test_a_blocked_design_stage_is_not_a_verdict(
        self, blocked_result: DesignOrchestrationResult
    ) -> None:
        """A design-mode run whose design stage was blocked has no verdict.

        The design stage was evaluated and blocked, so the run has no
        finalization verdict and its overall status is the *unknown* state,
        not the "nothing was evaluated" state.
        """
        payload = build_design_report(blocked_result)
        assert payload["check_verdict"] is None
        assert payload["overall_status"] == ReportStatus.UNVERIFIED_RULE_BLOCKED.value


# ---------------------------------------------------------------------------
# Design-status contract and diagnostic truthfulness
# ---------------------------------------------------------------------------


class TestStatusContractDiagnostics:
    """Keep calculated, compliant, provisional, finalized and constructible
    states distinct, and make the diagnostics name the real blocker.

    A numerical flexural result (``as_design_mm2 is not None``), flexural /
    detailing compliance (``compliant_candidates``), a provisional
    recommendation (``recommended_candidate``) and full design finalization
    (``is_finalizable``) are separate claims. These tests assert the
    user-facing projection never upgrades one into another.
    """

    def test_numerical_flexural_result_is_not_finalized_without_anchorage(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        # State 1: a numerical result exists.
        assert design_result.as_design_mm2 is not None
        assert design_result.candidates
        # Anchorage evidence is absent, so state 4 (finalized) is unreachable.
        assert design_result.anchorage_verified is None
        assert design_result.is_finalizable is False
        payload = build_design_report(design_result)
        # The design cannot be JUDGED (the anchorage datum is not defined), so
        # the overall status is UNVERIFIED_RULE_BLOCKED - not "not evaluated",
        # because the mandatory checks WERE evaluated, and not FAIL, because
        # no mandatory check failed.
        assert payload["overall_status"] == ReportStatus.UNVERIFIED_RULE_BLOCKED.value
        assert payload["is_finalizable"] is False
        assert any(
            "Anchorage was not verified" in limitation
            for limitation in payload["limitations"]
        )

    def test_flexural_compliance_and_recommendation_do_not_imply_finalization(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        # State 2/3: flexural/detailing compliance and a provisional
        # recommendation are allowed to coexist with non-finalization.
        assert design_result.compliant_candidates
        assert design_result.recommended_candidate is not None
        assert (
            design_result.recommended_candidate
            in design_result.compliant_candidates
        )
        assert design_result.is_finalizable is False
        payload = build_design_report(design_result)
        assert payload["compliant_candidate_count"] > 0
        assert payload["recommended_candidate"] is not None
        assert payload["overall_status"] != ReportStatus.PASS.value

    def test_blocked_mandatory_check_keeps_design_provisional(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        # A mandatory check that returned UNVERIFIED_RULE_BLOCKED cannot be
        # folded into PASS, and the diagnostic must not claim a computation
        # that did not happen.
        blocked = [
            result.ld_check
            for result in design_result.results
            if result.ld_check is not None
            and result.ld_check.outcome
            == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        ]
        assert blocked, "fixture must exercise a blocked mandatory check"
        assert design_result.is_finalizable is False
        payload = build_design_report(design_result)
        # A blocked mandatory check keeps the design provisional: the status
        # is UNVERIFIED_RULE_BLOCKED (the check could not be evaluated to a
        # verdict), and it is never PASS and never FAIL.
        assert payload["overall_status"] == ReportStatus.UNVERIFIED_RULE_BLOCKED.value
        assert payload["overall_status"] != ReportStatus.FAIL.value
        assert any(
            "no development length was computed" in limitation
            for limitation in payload["limitations"]
        )
        # And no limitation may assert the opposite.
        assert not any(
            "development length is computed" in limitation
            for limitation in payload["limitations"]
        )

    def test_explicit_mandatory_failure_maps_to_fail_and_is_not_finalized(
        self,
        concrete_with_classifications: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        # 3Φ16 in a 300 mm web with 60 mm clear cover cannot satisfy the
        # mandatory longitudinal clear-spacing check.
        geom = BeamGeometry(
            bw_mm=300.0,
            h_mm=500.0,
            d_effective_mm=422.0,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            clear_cover_mm=60.0,
            stirrup_diameter_mm=10.0,
            tension_rebar_groups=(
                RebarGroup(bar_diameter_mm=16.0, bar_count=3, layer_index=1),
            ),
            is_bundled=False,
            top_bar_placement=False,
        )
        result = run_design_orchestration(
            geom,
            concrete_with_classifications,
            rebar_with_all_classifications,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        assert result.check_verdict is False
        assert result.check_verdict_reason
        assert result.is_finalizable is False
        payload = build_design_report(result)
        assert payload["overall_status"] == ReportStatus.FAIL.value
        assert payload["is_finalizable"] is False

    def test_passing_check_mode_does_not_claim_a_mandatory_check_failed(
        self,
        concrete_with_classifications: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        # Regression: a passing check-mode report previously carried the
        # limitation "at least one required check is failed, blocked or
        # unevaluated", which contradicts check_verdict=True in the same
        # report. In check mode is_finalizable is False by construction, not
        # because a check failed.
        geom = _check_mode_geometry(bar_count=3, cover_mm=60.0, d_mm=417.5)
        result = run_design_orchestration(
            geom,
            concrete_with_classifications,
            rebar_with_all_classifications,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )
        assert result.check_verdict is True
        assert result.is_finalizable is False
        payload = build_design_report(result)
        assert payload["overall_status"] == ReportStatus.PASS.value
        assert payload["is_finalizable"] is False
        joined = "\n".join(payload["limitations"])
        assert "at least one required check is failed" not in joined
        assert (
            "is_finalizable is False by construction in check mode" in joined
        )

    def test_anchorage_limitation_does_not_claim_an_uncomputed_development_length(
        self, blocked_result: DesignOrchestrationResult
    ) -> None:
        # Regression: the report claimed development length was "computed"
        # even when the run produced no development-length step at all.
        assert blocked_result.ld_steps == ()
        assert blocked_result.anchorage_verified is None
        payload = build_design_report(blocked_result)
        joined = "\n".join(payload["limitations"])
        assert "no development length was computed" in joined
        assert "development length is computed" not in joined


# ---------------------------------------------------------------------------
# Finalization scope (schema 1.11) and the effective-depth conflict
# ---------------------------------------------------------------------------


def _classified_concrete(fc_mpa: float = 35.0) -> ConcreteMaterial:
    return ConcreteMaterial(
        fc_prime_mpa=fc_mpa,
        lambda_factor=1.0,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    )


def _classified_rebar(fy_mpa: float = 400.0) -> RebarMaterial:
    return RebarMaterial(
        fy_mpa=fy_mpa,
        fyt_mpa=fy_mpa,
        es_mpa=200000.0,
        steel_grade=SteelGradeClass.S400,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    )


def _beam_geometry(d_mm: float) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=400.0,
        h_mm=500.0,
        d_effective_mm=d_mm,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        is_bundled=False,
    )


# The transverse (shear/tie) arrangement required for the Clause 9-11-6-3-3
# support-anchorage comparison to be formed.
_SHEAR_KWARGS: Dict[str, object] = {
    "stirrups": StirrupLayout(
        bar_diameter_mm=10.0, num_legs=2, longitudinal_spacing_s_mm=150.0
    ),
    "provided_tie_diameter_mm": 10.0,
    "provided_spacing_s_mm": 150.0,
    "provided_clear_spacing_mm": 100.0,
    "longitudinal_yield_strength_mpa": 400.0,
}


def _final_conflict_result() -> DesignOrchestrationResult:
    """A FINAL design that also carries the effective-depth conflict.

    The supplied design-assumption depth is 435 mm, but the recommended
    candidate's physical depth resolves to 442 mm (500 - 40 cover - 10 stirrup
    - 16/2 bar radius). Every mandatory check the engine models for the
    declared scope passes, including the Clause 9-11-6-3-3 support-anchorage
    comparison, so ``is_finalizable`` is True.
    """
    return run_design_orchestration(
        _beam_geometry(435.0),
        _classified_concrete(),
        _classified_rebar(),
        mu_nmm=150.0e6,
        vu_n=150.0e3,
        aggregate_size_mm=20.0,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        top_bar_placement=False,
        support_type=SupportContinuationType.SIMPLE,
        support_anchorage_placement_length_mm=600.0,
        support_anchorage_bar_ends_confined=False,
        **_SHEAR_KWARGS,
    )


def _notfinal_conflict_result() -> DesignOrchestrationResult:
    """A non-finalizable run that still carries the effective-depth conflict.

    A larger moment selects a 7-bar arrangement whose resolved depth (441 mm)
    differs from the supplied 435 mm. There is no support-anchorage comparison
    and no shear arrangement, so ``is_finalizable`` is False. This proves the
    effective-depth-conflict limitation is emitted independently of
    finalization.
    """
    return run_design_orchestration(
        _beam_geometry(435.0),
        _classified_concrete(),
        _classified_rebar(),
        mu_nmm=240.0e6,
        vu_n=150.0e3,
        aggregate_size_mm=20.0,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        top_bar_placement=False,
    )


def _matching_depth_result() -> DesignOrchestrationResult:
    """A run whose supplied depth equals the candidate-resolved depth.

    d_effective_mm=442 mm matches the recommended candidate's physical depth,
    so no CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY diagnostic is
    emitted and the effective-depth-conflict limitation is absent.
    """
    return run_design_orchestration(
        _beam_geometry(442.0),
        _classified_concrete(),
        _classified_rebar(),
        mu_nmm=150.0e6,
        vu_n=150.0e3,
        aggregate_size_mm=20.0,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        top_bar_placement=False,
        support_type=SupportContinuationType.SIMPLE,
        support_anchorage_placement_length_mm=600.0,
        support_anchorage_bar_ends_confined=False,
        **_SHEAR_KWARGS,
    )


class TestFinalizationScopeAndEffectiveDepthConflict:
    """Schema 1.11: distinguish software-rule finalizability from
    construction-ready approval, and surface the effective-depth conflict.

    These tests exercise the real production entry point
    (``run_design_orchestration``) and assert that the report:

    * names the FINAL/PROVISIONAL/NONE meaning and the fixed
      ``construction_readiness`` verdict next to the status;
    * carries the finalization-scope limitation (FINAL only) and the
      conditional effective-depth-conflict limitation (actual result values,
      never hardcoded);
    * keeps a WARNING-severity diagnostic out of the ``warnings`` count while
      still surfacing it in the ``diagnostics`` section; and
    * reports NOT_EVALUATED checks honestly without turning them into
      finalization blockers.
    """

    _CONFLICT_CODE = "CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY"

    def _has_conflict(self, result: DesignOrchestrationResult) -> bool:
        return any(d.code == self._CONFLICT_CODE for d in result.diagnostics)

    def _conflict_limitation(self, payload: dict) -> str:
        return next(
            text
            for text in payload["limitations"]
            if text.startswith("Effective-depth conflict:")
        )

    # -- conflict propagation: result -> serialized report -> text --------

    def test_effective_depth_conflict_is_carried_by_the_result(self) -> None:
        result = _final_conflict_result()
        conflict = [
            d for d in result.diagnostics if d.code == self._CONFLICT_CODE
        ]
        assert len(conflict) == 1
        assert conflict[0].severity == DiagnosticSeverity.WARNING
        # The diagnostic message names both depths (435 supplied, 442 resolved).
        assert "435" in conflict[0].message
        assert "442" in conflict[0].message

    def test_conflict_is_serialized_in_the_report_and_text(
        self,
    ) -> None:
        result = _final_conflict_result()
        payload = build_design_report(result)
        serialized = [
            d for d in payload["diagnostics"] if d.get("code") == self._CONFLICT_CODE
        ]
        assert len(serialized) == 1
        assert serialized[0]["severity"] == "WARNING"
        # It renders in the human-readable DIAGNOSTICS section too.
        assert self._CONFLICT_CODE in design_report_text(result)

    # -- the two new limitations ------------------------------------------

    def test_finalization_scope_limitation_is_present_for_a_final_result(
        self,
    ) -> None:
        result = _final_conflict_result()
        payload = build_design_report(result)
        assert payload["is_finalizable"] is True
        joined = "\n".join(payload["limitations"])
        assert "Finalization scope: is_finalizable=True" in joined
        assert "not construction-ready" in joined
        # The finalization-scope limitation is FINAL-only.
        not_final = build_design_report(_notfinal_conflict_result())
        assert "Finalization scope: is_finalizable=True" not in "\n".join(
            not_final["limitations"]
        )

    def test_effective_depth_conflict_limitation_uses_actual_values(
        self,
    ) -> None:
        result = _final_conflict_result()
        payload = build_design_report(result)
        limitation = self._conflict_limitation(payload)
        # The values come from the result, not hardcoded: 435 mm supplied vs
        # 442 mm resolved for the recommended candidate.
        assert "d_effective_mm=435 mm" in limitation
        assert "442 mm" in limitation
        # It names what uses each depth.
        assert "As,req is computed at the supplied design-assumption depth" in (
            limitation
        )

    def test_conflict_limitation_is_independent_of_finalization(
        self,
    ) -> None:
        result = _notfinal_conflict_result()
        assert not result.is_finalizable
        assert self._has_conflict(result)
        payload = build_design_report(result)
        # Limitation B is present even when the run is not finalizable.
        limitation = self._conflict_limitation(payload)
        assert "d_effective_mm=435 mm" in limitation
        assert "441 mm" in limitation
        # ...and the status is PROVISIONAL, so the FINAL-only Limitation A is
        # absent in the same report.
        assert payload["recommendation_status"]["status"] == "PROVISIONAL"
        assert "Finalization scope: is_finalizable=True" not in "\n".join(
            payload["limitations"]
        )

    def test_no_conflict_emits_no_effective_depth_limitation(self) -> None:
        result = _matching_depth_result()
        assert not self._has_conflict(result)
        payload = build_design_report(result)
        assert not any(
            text.startswith("Effective-depth conflict:")
            for text in payload["limitations"]
        )
        assert not any(
            d["code"] == self._CONFLICT_CODE for d in payload["diagnostics"]
        )

    # -- status fields (introduced in 1.11, now versioned at 1.12) and the
    #    warning-count policy ---------------------------------------------

    def test_recommendation_status_carries_the_schema_fields(self) -> None:
        # ``finalization_scope``, ``construction_readiness`` and
        # ``status_meaning`` were introduced in 1.11; the version moved to
        # 1.12 with the owner-authorized finalization gating correction.
        assert SCHEMA_VERSION == "1.12"
        status = build_design_report(_final_conflict_result())[
            "recommendation_status"
        ]
        for key in (
            "status",
            "is_provisional",
            "is_finalizable",
            "finalization_scope",
            "construction_readiness",
            "status_meaning",
        ):
            assert key in status
        # FINAL is software-rule finalizability, never construction-ready.
        assert status["status"] == "FINAL"
        assert status["finalization_scope"] == "SOFTWARE_RULE_FINALIZABILITY"
        assert status["construction_readiness"] == "NOT_ESTABLISHED"
        assert "NOT construction-ready" in status["status_meaning"]

    def test_a_warning_diagnostic_is_not_a_projection_warning(self) -> None:
        payload = build_design_report(_final_conflict_result())
        # The CONFLICTING_... diagnostic is a WARNING-severity Engineering
        # Diagnostic in the DIAGNOSTICS section; it is NOT counted in the
        # "warnings" list, which records only non-finite-value projections.
        assert any(
            d["code"] == self._CONFLICT_CODE and d["severity"] == "WARNING"
            for d in payload["diagnostics"]
        )
        assert payload["warnings"] == []

    def test_not_evaluated_checks_are_reported_honestly_and_do_not_block(
        self,
    ) -> None:
        result = _final_conflict_result()
        payload = build_design_report(result)
        # At least one check is NOT_EVALUATED (the transverse-tie check is not
        # applicable to a two-bar rejected candidate), yet the design is still
        # finalizable: NOT_EVALUATED is not a failed mandatory check.
        assert payload["checks_summary"]["NOT_EVALUATED"] >= 1
        assert payload["checks_summary"]["FAIL"] == 0
        assert payload["is_finalizable"] is True
        joined = "\n".join(payload["limitations"])
        # The limitation distinguishes the three reasons a check may be
        # NOT_EVALUATED instead of equating it with not-applicable or
        # out-of-scope; it must not imply that every NOT_EVALUATED check is
        # automatically irrelevant.
        assert "any check reported NOT_EVALUATED was not evaluated" in joined
        assert "a required input for that check was missing" in joined
        assert "the check is not applicable to this arrangement" in joined
        assert "the check is outside the implemented V1 scope" in joined
        assert "does not by itself establish that the check is irrelevant" in joined


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _all_steps(payload: dict) -> Tuple[dict, ...]:
    steps = []
    for entry in payload["per_candidate_checks"]:
        for check in entry["checks"]:
            if check["step"] is not None:
                steps.append(check["step"])
    steps.extend(payload["shear"]["steps"])
    steps.extend(payload["development_length_steps"])
    domain = payload["shear"]["domain"]
    if domain is not None:
        steps.extend(domain["steps"])
    return tuple(steps)


def _first_capacity_step(payload: dict) -> dict:
    for entry in payload["per_candidate_checks"]:
        for check in entry["checks"]:
            if check["name"] == "flexural_capacity":
                step = check["step"]
                assert step is not None
                return step
    raise AssertionError("no flexural_capacity check found in report")


def _synthetic_candidate() -> RebarCatalogCandidate:
    return RebarCatalogCandidate(
        groups=(RebarGroup(bar_diameter_mm=20.0, bar_count=3, layer_index=1),),
        total_area_mm2=942.4777960769379,
        target_area_mm2=900.0,
        excess_area_mm2=42.47779607693788,
    )


def _synthetic_result(
    *,
    capacity_outcome: EvaluationOutcome = EvaluationOutcome.PASS,
    capacity_intermediate: float = 1.0,
    capacity_final: float = 1.0,
) -> DesignOrchestrationResult:
    """Build a minimal synthetic result to probe the projection directly.

    This deliberately constructs the *existing* models without invoking the
    engine, so unusual values (non-finite numbers, blocked outcomes) can be
    exercised without altering any engineering rule.
    """
    rule = require_rule("BG-FLEX-RECT-SINGLY-001")
    step = CalculationTraceStep.from_rule(
        rule,
        normalized_inputs={"as_provided_mm2": 942.4777960769379, "bw_mm": 300.0},
        intermediate_values={"a_mm": capacity_intermediate},
        final_result=capacity_final,
        unit="N*mm",
        outcome=capacity_outcome,
        diagnostics=(
            EngineeringDiagnostic(
                code="SYNTHETIC",
                severity=DiagnosticSeverity.INFO,
                message="synthetic diagnostic",
                rule_id=rule.rule_id,
                field_name="synthetic_field",
                required_verification="synthetic_verification",
            ),
        ),
        message="synthetic step",
    )
    candidate = _synthetic_candidate()
    compliance = CandidateComplianceResult(
        candidate=candidate,
        spacing_check=step,
        cover_check=step,
        capacity_check=step,
        is_compliant=capacity_outcome is EvaluationOutcome.PASS,
        ld_check=step,
    )
    return DesignOrchestrationResult(
        as_design_mm2=900.0,
        candidates=(candidate,),
        results=(compliance,),
        compliant_candidates=(
            (candidate,) if capacity_outcome is EvaluationOutcome.PASS else ()
        ),
        recommended_candidate=candidate,
        ld_steps=(step,),
    )
