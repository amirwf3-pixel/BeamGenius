"""Anchorage evidence trace and the candidate-specific development-length
comparison.

This suite covers the 2026-10-21 anchorage work:

1. **The anchorage evidence trace** — a machine-readable, per-case record of
   the physical datum of every supported anchorage case: the governing clause
   and its page, the physical start and end points, which of those points the
   engine can derive from inputs it already has, which require an explicit
   user/design input, and the minimum evidence or authority decision that
   would close the case. The trace also records the **primary-methodology
   evidence check**: the Mostofinejad material already in the project's
   record contains no development-length, anchorage or cutoff treatment, so it
   cannot supply the missing datum.

2. **The candidate-specific flexural-cutoff comparison** — the ONE anchorage
   case whose datum and acceptance criterion are both established (Clause
   9-11-6-2-4, ``BG-FLEX-EXT-001``) applied to the arrangement the engine
   actually recommends: the arrangement's OWN verified development length
   ``l_d`` against the caller-declared available extension, in millimetres.

Safety
------
The comparison is a REPORTED FINDING, never a gate: the clause governs the
*continued* bars, and whether the continued bars are the arrangement's bars
is an applicability condition the engine has no input for. It never sets
``anchorage_verified``, never makes a design finalizable, and never changes
a candidate's compliance verdict. The unsupported anchorage cases stay
blocked.
"""

from __future__ import annotations

import json
from typing import Optional

import pytest

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteWeightClass,
    EvaluationOutcome,
    SteelGradeClass,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarMaterial,
)
from beamgenius.engine.anchorage_mabhas9 import (
    ANCHORAGE_GEOMETRY_SOURCES,
    ANCHORAGE_DATUM_RECORDS,
    MOSTOFINEJAD_ANCHORAGE_EVIDENCE,
    AnchorageCase,
    anchorage_evidence_trace,
    anchorage_verification_plan,
)
from beamgenius.engine.design_orchestration import (
    CANDIDATE_SELECTION_POLICY_ID,
    run_design_orchestration,
)
from beamgenius.report import build_design_report

# The development-length typed inputs. Without them the verified
# development-length evaluator is blocked and no l_d exists.
_LD_INPUTS = dict(
    steel_grade=SteelGradeClass.S400,
    concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    top_bar_placement=False,
)


def _geometry(bw_mm: float = 400.0, h_mm: float = 500.0, d_mm: float = 435.0):
    return BeamGeometry(
        bw_mm=bw_mm,
        h_mm=h_mm,
        d_effective_mm=d_mm,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        # The layout development length fails closed on an unknown bundling
        # state (LAYOUT_BUNDLING_STATE_UNKNOWN): the caller declares the
        # arrangement unbundled so that l_d can actually be computed.
        is_bundled=False,
    )


def _design(mu_nmm: float = 240.0e6, **kwargs):
    return run_design_orchestration(
        _geometry(),
        ConcreteMaterial(fc_prime_mpa=35.0),
        RebarMaterial(fy_mpa=400.0, es_mpa=200_000.0),
        mu_nmm=mu_nmm,
        aggregate_size_mm=20.0,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        **kwargs,
    )


# ---------------------------------------------------------------------------
# 1. The anchorage evidence trace
# ---------------------------------------------------------------------------


class TestAnchorageEvidenceTrace:
    """Every anchorage case must be traceable to its physical datum."""

    def test_every_case_is_traced(self) -> None:
        trace = anchorage_evidence_trace()
        assert trace["is_blocked"] is True
        cases = trace["cases"]
        assert len(cases) == len(ANCHORAGE_DATUM_RECORDS)
        recorded = {case.case for case in ANCHORAGE_DATUM_RECORDS}
        assert {c["case"] for c in cases} == {c.value for c in recorded}

    def test_each_case_states_its_datum_and_its_blocker(self) -> None:
        for case in anchorage_evidence_trace()["cases"]:
            assert case["governing_clause"]
            assert case["pdf_page"] > 0
            assert case["printed_page"] > 0
            assert case["evidence_paths"]
            assert case["start_point"]
            assert case["end_point"]
            assert case["required_quantity"]
            assert case["available_quantity"]
            assert case["missing_definition"]
            assert case["required_input"]
            assert case["required_decision"]
            assert case["blocker_kind"] in (
                "DATUM_NOT_DEFINED",
                "CLAUSE_UNRESOLVED_IN_PRINT",
                "GOVERNING_RULE_NOT_VERIFIED",
                "PLACEMENT_INPUT_REQUIRED",
                None,
            )
            assert case["is_verifiable"] is False

    def test_each_case_separates_derivable_from_user_supplied_geometry(self) -> None:
        """The key question: which points the engine can determine itself and
        which need an explicit user/design input."""
        for case in anchorage_evidence_trace()["cases"]:
            assert case["geometry_units"] == "mm"
            assert (
                case["derivable_geometry"] or case["requires_user_design_input"]
            ), case["case"]
            # No case may claim that everything is derivable: the available
            # length is a placement result in every case.
            assert case["requires_user_design_input"], case["case"]

    def test_the_geometry_sources_cover_every_case(self) -> None:
        assert set(ANCHORAGE_GEOMETRY_SOURCES) == {
            case.case for case in ANCHORAGE_DATUM_RECORDS
        }

    def test_the_cutoff_case_is_the_one_with_a_defined_datum(self) -> None:
        """Clause 9-11-6-2-4 defines both endpoints of the measured length,
        so only the placement value is missing."""
        plan = anchorage_verification_plan()
        cutoff = next(
            case
            for case in plan.cases
            if case.record.case is AnchorageCase.CONTINUED_AT_FLEXURAL_CUTOFF
        )
        assert cutoff.blocker_kind is not None
        assert cutoff.blocker_kind.value == "PLACEMENT_INPUT_REQUIRED"
        source = ANCHORAGE_GEOMETRY_SOURCES[AnchorageCase.CONTINUED_AT_FLEXURAL_CUTOFF]
        assert any("development length" in item for item in source.derivable)
        assert any(
            "provided extension" in item for item in source.requires_user_design_input
        )

    def test_the_support_face_case_still_needs_an_authority_decision(self) -> None:
        plan = anchorage_verification_plan()
        support = next(
            case
            for case in plan.cases
            if case.record.case is AnchorageCase.CONTINUED_AT_SUPPORT_FACE
        )
        assert support.blocker_kind is not None
        assert support.blocker_kind.value == "DATUM_NOT_DEFINED"
        assert "not defined" in support.record.start_point.lower() or (
            "undefined" in support.record.start_point.lower()
        )

    def test_the_mostofinejad_evidence_check_is_recorded(self) -> None:
        """The primary methodology cannot supply the missing datum from the
        material already in the record."""
        note = MOSTOFINEJAD_ANCHORAGE_EVIDENCE
        assert note["checked_on"] == "2026-10-21"
        assert note["transcription_occurrences"] == 0
        assert note["ocr_development_length_term_occurrences"] == 0
        conclusion = str(note["conclusion"])
        assert "cannot supply" in conclusion
        assert "methodology reference" in conclusion
        assert "authority decision" in str(note["consequence"])

    def test_the_trace_is_reported(self) -> None:
        result = _design()
        payload = build_design_report(result)
        evidence = payload["anchorage_evidence"]
        assert evidence["is_blocked"] is True
        assert evidence["blocked_case_count"] == 7
        assert evidence["cases"]
        assert evidence["mostofinejad_evidence"]["checked_on"] == "2026-10-21"
        json.dumps(payload)


# ---------------------------------------------------------------------------
# 2. The candidate-specific development-length comparison
# ---------------------------------------------------------------------------


class TestCandidateSpecificExtensionComparison:
    """Clause 9-11-6-2-4 applied to the arrangement the engine recommends."""

    def test_no_available_extension_declared_means_no_comparison(self) -> None:
        """Missing input: the comparison is not evaluated, and it is never
        reported as PASS."""
        result = _design(**_LD_INPUTS)
        for entry in result.results:
            assert entry.flexural_extension_check is None

    def test_an_ample_extension_passes(self) -> None:
        result = _design(flexural_extension_provided_mm=2000.0, **_LD_INPUTS)
        recommended = result.recommended_candidate
        assert recommended is not None
        entry = next(r for r in result.results if r.candidate is recommended)
        step = entry.flexural_extension_check
        assert step is not None
        assert step.outcome == EvaluationOutcome.PASS
        intermediates = step.intermediate_values
        assert intermediates["provided_extension_beyond_cutoff_mm"] == pytest.approx(
            2000.0
        )
        assert intermediates["required_development_length_mm"] == pytest.approx(
            entry.ld_check.final_result
        )

    def test_a_short_extension_fails_and_reports_the_deficit(self) -> None:
        result = _design(flexural_extension_provided_mm=300.0, **_LD_INPUTS)
        recommended = result.recommended_candidate
        assert recommended is not None
        entry = next(r for r in result.results if r.candidate is recommended)
        step = entry.flexural_extension_check
        assert step is not None
        assert step.outcome == EvaluationOutcome.FAIL
        intermediates = step.intermediate_values
        required = intermediates["required_development_length_mm"]
        provided = intermediates["provided_extension_beyond_cutoff_mm"]
        assert required > provided
        assert intermediates["extension_deficit_mm"] == pytest.approx(
            required - provided
        )

    def test_the_comparison_uses_the_arrangements_own_development_length(self) -> None:
        """The required length is the arrangement's OWN l_d, not a
        caller-supplied number."""
        result = _design(flexural_extension_provided_mm=300.0, **_LD_INPUTS)
        for entry in result.results:
            step = entry.flexural_extension_check
            if step is None:
                continue
            assert entry.ld_check is not None
            assert entry.ld_check.outcome == EvaluationOutcome.COMPUTED
            assert step.intermediate_values[
                "required_development_length_mm"
            ] == pytest.approx(entry.ld_check.final_result)

    def test_an_undetermined_development_length_yields_no_comparison(self) -> None:
        """Unsupported case: without the typed inputs the verified
        development-length evaluator is blocked, so no l_d exists and the
        comparison is not evaluated (never PASS)."""
        result = _design(flexural_extension_provided_mm=300.0)
        for entry in result.results:
            assert entry.ld_check is not None
            assert entry.ld_check.outcome == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
            assert entry.flexural_extension_check is None

    def test_a_mixed_diameter_layout_yields_a_comparison(self) -> None:
        """A mixed-diameter layout's development length IS computed (since
        2026-10-21), so the candidate-specific comparison runs and uses the
        layout's own governing development length.

        A mixed arrangement whose clear spacing cannot be resolved under the
        conservative mixed-group confinement bound is BLOCKED instead
        (fail-closed). Such an arrangement always violates the verified
        clear-spacing rule of Clause 9-21-2-1-1, so it is not compliant
        either, and the comparison is legitimately absent for it.
        """
        result = _design(
            flexural_extension_provided_mm=300.0,
            allow_mixed_two_sizes=True,
            **_LD_INPUTS,
        )
        mixed = [
            entry
            for entry in result.results
            if len(entry.candidate.groups) > 1
        ]
        assert mixed
        comparable = [entry for entry in mixed if entry.is_compliant]
        assert comparable, "the mixed search must contain compliant arrangements"
        for entry in comparable:
            assert entry.ld_check is not None
            assert entry.ld_check.outcome == EvaluationOutcome.COMPUTED
            step = entry.flexural_extension_check
            assert step is not None
            assert step.intermediate_values[
                "required_development_length_mm"
            ] == pytest.approx(entry.ld_check.final_result)
        # An unresolvable mixed layout is blocked, never reported with a
        # number: no numeric result and no comparison.
        for entry in mixed:
            if entry.ld_check is None or entry.is_compliant:
                continue
            if entry.ld_check.outcome == EvaluationOutcome.COMPUTED:
                continue
            assert entry.ld_check.final_result is None
            assert entry.flexural_extension_check is None

    def test_the_comparison_is_reported_per_candidate(self) -> None:
        result = _design(flexural_extension_provided_mm=300.0, **_LD_INPUTS)
        payload = build_design_report(result)
        names = {
            check["name"]
            for entry in payload["per_candidate_checks"]
            for check in entry["checks"]
        }
        assert "flexural_extension_at_candidate_development_length" in names


# ---------------------------------------------------------------------------
# 3. Safety: nothing about the anchorage work weakens the gates
# ---------------------------------------------------------------------------


class TestFinalizationSafetyIsUnchanged:
    def test_anchorage_is_never_verified(self) -> None:
        """A computed development length - even one compared against a
        declared extension - never verifies the anchorage."""
        for kwargs in ({}, {"flexural_extension_provided_mm": 300.0}, dict(_LD_INPUTS)):
            result = _design(**kwargs)
            assert result.anchorage_verified is None
            assert result.is_finalizable is False

    def test_the_comparison_does_not_change_a_candidate_verdict(self) -> None:
        """The comparison is a reported finding, not a gate: the clause
        governs the continued bars, and that applicability is not an input."""
        with_extension = _design(flexural_extension_provided_mm=300.0, **_LD_INPUTS)
        without_extension = _design(**_LD_INPUTS)
        assert [
            (r.candidate.label, r.is_compliant) for r in with_extension.results
        ] == [(r.candidate.label, r.is_compliant) for r in without_extension.results]
        assert (
            with_extension.recommended_candidate is not None
            and without_extension.recommended_candidate is not None
        )
        assert (
            with_extension.recommended_candidate.label
            == without_extension.recommended_candidate.label
        )

    def test_the_minimum_steel_gate_is_unchanged(self) -> None:
        result = _design()
        for entry in result.results:
            assert entry.min_reinforcement_check is not None
        # The candidate-specific floor still gates the recommendation.
        light = run_design_orchestration(
            _geometry(250.0, 450.0, d_mm=385.0),
            ConcreteMaterial(fc_prime_mpa=30.0),
            RebarMaterial(fy_mpa=400.0, es_mpa=200_000.0),
            mu_nmm=40.0e6,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        )
        by_label = {r.candidate.label: r for r in light.results}
        assert by_label["3Φ12"].min_reinforcement_check is not None
        assert (
            by_label["3Φ12"].min_reinforcement_check.outcome
            == EvaluationOutcome.FAIL
        )
        assert light.recommended_candidate is not None
        assert light.recommended_candidate.label != "3Φ12"

    def test_the_candidate_selection_policy_and_bounds_are_unchanged(self) -> None:
        result = _design()
        assert result.selection_rationale is not None
        assert result.selection_rationale.policy_id == CANDIDATE_SELECTION_POLICY_ID
        assert result.inputs is not None
        assert result.inputs.max_bars == 8
        assert result.inputs.max_excess_ratio == pytest.approx(0.50)

    def test_the_anchorage_blocker_is_still_reported(self) -> None:
        result = _design()
        payload = build_design_report(result)
        assert payload["finalization"]["is_finalizable"] is False
        assert any(
            blocker["label"] == "anchorage verification"
            for blocker in payload["finalization"]["blockers"]
        )
        limitations = " ".join(payload["limitations"])
        assert "Anchorage was not verified" in limitations
        assert "A computed l_d is NOT proof of anchorage" in limitations
