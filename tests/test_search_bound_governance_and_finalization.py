"""Search-bound governance (project decision) and design-finalization blockers.

Two project decisions are pinned here:

1. **The search-bound decision.** ``max_bars = 8`` is kept as the default
   production search bound. It is a project-level *practical-search*
   preference, not a code requirement; the default search is not exhaustive
   and is never described as exhaustive; the bounded-search diagnostics are
   preserved; and an explicitly requested broader diagnostic search remains
   available to the caller.

   The hidden-sensitivity disclosure (``bounds_hidden_*``) describes only
   what the bound genuinely hid: candidates inside the searched bounds were
   evaluated by the main search, so an evaluated-and-rejected candidate is
   never reported as hidden or unevaluated.

2. **The design-finalization blockers.** The report states *why* a design
   is (or is not) finalizable, in machine-readable form, using the four
   report states PASS / FAIL / UNVERIFIED_RULE_BLOCKED / NOT_EVALUATED
   consistently. As of schema 1.12 (2026-11-27 owner-authorized policy
   change, ``docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md``),
   a known ENUMERATION-scope FAILURE of a rejected candidate is reported
   without gating ``is_finalizable``; the tests below exercise runs that
   carry DESIGN-scope blockers (missing or unresolvable beam-level checks),
   so they remain finalization-blocked.

Governance
----------
``BG-PROJ-SEL-001`` (the candidate-selection policy) and the mandatory
checks are unchanged by this task. The search bounds, the ranking hierarchy
and the minimum-reinforcement gate are untouched.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Tuple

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
    StirrupLayout,
)
from beamgenius.engine.anchorage_mabhas9 import anchorage_verification_plan
from beamgenius.engine.design_orchestration import (
    DesignOrchestrationResult,
    _bounded_search_sensitivity,
    run_design_orchestration,
)
from beamgenius.rebar.catalog import enumerate_rebar_candidates
from beamgenius.report import SCHEMA_VERSION, build_design_report, design_report_text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OPTIMIZATION_SPEC = PROJECT_ROOT / "docs" / "OPTIMIZATION_SPEC.md"
DESIGN_RULES = PROJECT_ROOT / "docs" / "DESIGN_RULES.md"

DEFAULT_MAX_BARS = 8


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
    is_bundled: Optional[bool] = None,
) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=bw_mm,
        h_mm=h_mm,
        d_effective_mm=d_mm,
        clear_cover_mm=cover_mm,
        stirrup_diameter_mm=stirrup_mm,
        is_bundled=is_bundled,
        top_bar_placement=False,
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


def _all_inputs_supplied_design(
    bw_mm: float = 400.0,
    h_mm: float = 500.0,
    d_mm: float = 435.0,
    mu_nmm: float = 240.0e6,
    vu_n: float = 100.0e3,
    tie_diameter_mm: float = 10.0,
    tie_spacing_mm: float = 150.0,
    clear_spacing_mm: float = 100.0,
) -> DesignOrchestrationResult:
    """A design run with EVERY input the engine accepts for the checks it owns.

    The development-length typed inputs, the finalized tie diameter and
    spacing, the clear spacing and the longitudinal yield strength are all
    supplied, so the verified development-length and transverse rules can
    reach a verdict.
    """
    stirrups = StirrupLayout(
        bar_diameter_mm=tie_diameter_mm,
        num_legs=2,
        longitudinal_spacing_s_mm=tie_spacing_mm,
    )
    return _design(
        _geometry(bw_mm, h_mm, d_mm=d_mm, is_bundled=False),
        35.0,
        400.0,
        mu_nmm,
        vu_n=vu_n,
        stirrups=stirrups,
        provided_tie_diameter_mm=tie_diameter_mm,
        provided_spacing_s_mm=tie_spacing_mm,
        provided_clear_spacing_mm=clear_spacing_mm,
        longitudinal_yield_strength_mpa=400.0,
        steel_grade=SteelGradeClass.S400,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    )


# ---------------------------------------------------------------------------
# 1. The recorded search-bound decision
# ---------------------------------------------------------------------------


class TestSearchBoundDecisionIsRecorded:
    """The decision is a written project decision, not an implicit default."""

    def test_the_optimization_spec_records_the_decision(self) -> None:
        text = OPTIMIZATION_SPEC.read_text(encoding="utf-8")
        assert "max_bars = 8" in text
        assert "search bound" in text.lower()
        # The decision must state that the bound is a project preference and
        # not a code requirement, and that the search is not exhaustive.
        assert "not a code requirement" in text or "not a Mabhas 9" in text
        assert "exhaustive" in text

    def test_the_design_rules_pointer_records_the_decision(self) -> None:
        text = DESIGN_RULES.read_text(encoding="utf-8")
        assert "max_bars" in text
        assert "search bound" in text.lower()

    def test_the_decision_does_not_change_the_production_default(self) -> None:
        """The default bound is 8 and the default recommendation is stable."""
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        assert result.inputs is not None
        assert result.inputs.max_bars == DEFAULT_MAX_BARS
        assert result.inputs.max_excess_ratio == pytest.approx(0.50)
        assert result.recommended_candidate is not None
        # The recommendation is reproducible under the default bounds.
        again = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        assert again.recommended_candidate is not None
        assert (
            again.recommended_candidate.label == result.recommended_candidate.label
        )

    def test_the_ranking_hierarchy_is_unchanged(self) -> None:
        """The approved policy is preserved: the recommendation is still the
        least-excess COMPLIANT arrangement within the searched bounds."""
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        assert result.as_design_mm2 is not None
        compliant = list(result.compliant_candidates)
        assert compliant
        best_excess = min(
            c.total_area_mm2 - result.as_design_mm2 for c in compliant
        )
        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended.total_area_mm2 - result.as_design_mm2 == pytest.approx(
            best_excess, abs=1e-6
        )


class TestBroaderSearchRemainsExplicitlyAvailable:
    """A caller can still ask for a broader diagnostic search."""

    def test_a_broader_search_finds_the_arrangement_the_bound_hides(self) -> None:
        """The 9Phi25 case: hidden at the default bound, found when widened."""
        default = _design(_geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6)
        assert default.compliant_candidates == ()
        assert default.recommended_candidate is None

        broader = _design(
            _geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6, max_bars=12
        )
        assert [c.label for c in broader.compliant_candidates] == ["9Φ25"]
        assert broader.recommended_candidate is not None
        assert broader.recommended_candidate.label == "9Φ25"
        # The widened bound is recorded in the immutable input snapshot.
        assert broader.inputs is not None
        assert broader.inputs.max_bars == 12

    def test_a_broader_search_can_change_the_recommendation(self) -> None:
        """The bound-sensitivity the decision accepts: a wider search can
        find a leaner compliant arrangement.

        For this section the default search recommends 5Phi20 (1570.80 mm2);
        10Phi14 (1539.38 mm2) is compliant and leaner, but it has ten bars in
        one layer and lies outside the default bound.
        """
        default = _design(_geometry(500.0, 400.0, d_mm=335.0), 25.0, 350.0, 150.0e6)
        assert default.recommended_candidate is not None
        assert default.recommended_candidate.label == "5Φ20"
        # The default run discloses that the bound hid a leaner arrangement.
        default_rationale = default.selection_rationale
        assert default_rationale is not None
        assert default_rationale.bounds_hidden_lower_excess_count >= 1
        assert default_rationale.bounds_hidden_lowest_area_mm2 is not None
        assert default_rationale.bounds_hidden_lowest_area_mm2 < (
            default.recommended_candidate.total_area_mm2
        )

        broader = _design(
            _geometry(500.0, 400.0, d_mm=335.0), 25.0, 350.0, 150.0e6, max_bars=24
        )
        assert broader.recommended_candidate is not None
        assert broader.recommended_candidate.label == "10Φ14"
        # With the bound widened, nothing leaner remains hidden.
        broader_rationale = broader.selection_rationale
        assert broader_rationale is not None
        assert broader_rationale.bounds_hidden_lower_excess_count == 0


class TestTheSearchIsNeverCalledExhaustive:
    """A bounded search must not be presented as an exhaustive one."""

    def test_the_bounded_diagnostic_says_so(self) -> None:
        result = _design(_geometry(600.0, 400.0, d_mm=335.0), 35.0, 400.0, 450.0e6)
        diag = next(
            d
            for d in result.diagnostics
            if d.code == "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE"
        )
        assert "not an exhaustive result" in diag.message
        assert "9Φ25" in diag.message

    def test_the_report_states_the_bound_with_every_recommendation(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        payload = build_design_report(result)
        bounds = payload["selection_rationale"]["search_bounds"]
        assert bounds["max_bars"] == DEFAULT_MAX_BARS
        assert bounds["min_bars"] == 2
        assert bounds["max_excess_ratio"]["value"] == pytest.approx(0.50)
        assert bounds["allow_mixed_two_sizes"] is False
        limitations = " ".join(payload["limitations"])
        assert "BOUNDED" in limitations
        assert "not the best of all possible arrangements" in limitations
        text = design_report_text(result)
        assert "the search is NOT exhaustive" in text

    def test_the_bound_sensitivity_is_reported(self) -> None:
        result = _design(_geometry(500.0, 400.0, d_mm=335.0), 25.0, 350.0, 150.0e6)
        payload = build_design_report(result)
        sensitivity = payload["selection_rationale"]["bounds_sensitivity"]
        assert sensitivity["hidden_lower_excess_count"] >= 1
        assert "NOT evaluated" in sensitivity["note"]
        assert "WITHIN the searched bounds" in " ".join(payload["limitations"])


class TestBoundSensitivityNeverReportsEvaluatedCandidates:
    """``bounds_hidden_*`` may describe only what the bound genuinely hid.

    A candidate inside the searched bounds was evaluated by the main
    search; if it lost to the recommendation it was evaluated-and-rejected,
    and it must never surface in the "hidden / not evaluated" disclosure.
    The probe takes its exclusion from the label set of the original
    bounded enumeration, exactly like ``_bounded_enumeration_report``.
    """

    def test_the_2phi25_scenario_never_reports_evaluated_labels_as_hidden(self) -> None:
        """Unit-level repro of the reported defect (target = 980 mm2).

        The main search (2-8 bars, no mixed sizes, 50% max excess) enumerates
        12 candidates whose leanest is 2Φ25 (981.7 mm2). If the
        recommendation is 2Φ30 (1413.7 mm2), the eleven leaner in-bounds
        candidates were all evaluated and rejected. The pre-fix probe
        miscounted all eleven as hidden (reporting 21 instead of the ten
        genuinely out-of-bounds arrangements).
        """
        target = 980.0
        main_candidates = enumerate_rebar_candidates(
            target_area_mm2=target,
            min_bars=2,
            max_bars=8,
            allow_mixed_two_sizes=False,
            max_excess_ratio=0.5,
        )
        main_labels = [c.label for c in main_candidates]
        assert "2Φ25" in main_labels
        recommended = next(c for c in main_candidates if c.label == "2Φ30")

        count, lowest, examples, probe_max_bars = _bounded_search_sensitivity(
            target_area_mm2=target,
            min_bars=2,
            max_bars=8,
            allow_mixed_two_sizes=False,
            max_excess_ratio=0.5,
            recommended_area_mm2=recommended.total_area_mm2,
            bounded_labels=main_labels,
        )
        # Nothing the main search evaluated may be disclosed as hidden.
        assert set(examples).isdisjoint(main_labels)
        assert "2Φ25" not in examples
        # Ten genuinely out-of-bounds arrangements are leaner than 2Φ30.
        assert count == 10
        assert set(examples) == {
            "9Φ12", "13Φ10", "14Φ10", "10Φ12",
            "15Φ10", "11Φ12", "16Φ10", "17Φ10",
        }
        assert lowest == pytest.approx(1017.88, abs=0.01)
        assert probe_max_bars == 24

    def test_an_evaluated_rejected_candidate_is_not_hidden_end_to_end(self) -> None:
        """400x600 section: 7Φ12 was evaluated in the main search and rejected
        by the minimum-reinforcement gate; it must not be disclosed as a
        hidden/unevaluated arrangement of the bar-count bound.
        """
        result = _design(_geometry(400.0, 600.0, d_mm=535.0), 35.0, 400.0, 115.0e6)
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "4Φ16"
        evaluated = {x.candidate.label: x for x in result.results}
        rejected_7phi12 = evaluated["7Φ12"]
        assert rejected_7phi12.is_compliant is False
        assert "min_reinforcement" in rejected_7phi12.block_reason
        rationale = result.selection_rationale
        assert rationale is not None
        # Pre-fix the probe reported count=1 with examples ('7Φ12',); no
        # arrangement outside the searched bound is leaner than the 4Φ16
        # recommendation, so the corrected disclosure is empty.
        assert rationale.bounds_hidden_lower_excess_count == 0
        assert rationale.bounds_hidden_examples == ()
        assert rationale.bounds_hidden_lowest_area_mm2 is None
        # General invariant: no label the main search evaluated is disclosed
        # as hidden.
        assert set(rationale.bounds_hidden_examples).isdisjoint(evaluated)


# ---------------------------------------------------------------------------
# 2. The design-finalization blockers
# ---------------------------------------------------------------------------


class TestFinalizationBlockersAreReported:
    """The report states WHY a design is not finalizable."""

    def test_the_blockers_are_recorded_and_agree_with_the_flag(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        assert result.is_finalizable is False
        assert result.finalization_blockers
        payload = build_design_report(result)
        finalization = payload["finalization"]
        assert finalization["is_finalizable"] is False
        assert finalization["blocker_count"] == len(result.finalization_blockers)
        assert finalization["blockers"]
        for blocker in finalization["blockers"]:
            assert blocker["kind"] in ("FAILURE", "BLOCKED")
            assert blocker["scope"] in ("DESIGN", "ENUMERATION")
            assert blocker["reason"]

    def test_the_anchorage_is_named_as_a_blocker(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        labels = {b.label for b in result.finalization_blockers}
        assert "anchorage verification" in labels
        anchorage = next(
            b for b in result.finalization_blockers if b.label == "anchorage verification"
        )
        assert anchorage.kind.value == "BLOCKED"
        assert anchorage.scope.value == "DESIGN"
        # The reason quotes the source-cited anchor record, not a guess.
        assert "available embedment" in anchorage.reason.lower()

    def test_a_rejected_candidate_is_scoped_as_an_enumeration_blocker(self) -> None:
        """A candidate the search rejected must not be reported as a failure
        of the recommended design."""
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        rejected = [
            b
            for b in result.finalization_blockers
            if b.scope.value == "ENUMERATION" and b.kind.value == "FAILURE"
        ]
        assert rejected, "the fixture enumerates an arrangement that fails spacing"
        # The recommended arrangement itself has no FAILURE blocker.
        assert result.recommended_candidate is not None
        design_failures = [
            b
            for b in result.finalization_blockers
            if b.scope.value == "DESIGN" and b.kind.value == "FAILURE"
        ]
        assert design_failures == []

    def test_the_json_and_the_text_report_agree(self) -> None:
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        payload = build_design_report(result)
        text = design_report_text(result)
        assert f"overall_status: {payload['overall_status']}" in text
        assert "FINALIZATION BLOCKERS" in text
        for blocker in payload["finalization"]["blockers"]:
            assert blocker["label"] in text


class TestTheFourReportStatesAreDistinguished:
    """PASS, FAIL, UNVERIFIED_RULE_BLOCKED and NOT_EVALUATED each mean one
    thing, and the design mode uses them consistently."""

    def test_a_blocked_design_is_unverified_rule_blocked(self) -> None:
        """A design whose mandatory checks were evaluated but could not be
        judged (the anchorage datum is not defined) is BLOCKED - it is not
        "not evaluated", because the checks DID run."""
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        payload = build_design_report(result)
        assert payload["overall_status"] == "UNVERIFIED_RULE_BLOCKED"
        assert payload["overall_status"] != "NOT_EVALUATED"
        assert payload["overall_status"] != "FAIL"
        assert payload["overall_status"] != "PASS"

    def test_a_failed_mandatory_check_is_fail(self) -> None:
        """A required shear check that fails is a FAILURE, not a BLOCK."""
        stirrups = StirrupLayout(
            bar_diameter_mm=8.0, num_legs=2, longitudinal_spacing_s_mm=300.0
        )
        result = _design(
            _geometry(400.0, 500.0, d_mm=435.0, is_bundled=False),
            35.0,
            400.0,
            240.0e6,
            vu_n=400.0e3,
            stirrups=stirrups,
            provided_tie_diameter_mm=10.0,
            provided_spacing_s_mm=150.0,
            provided_clear_spacing_mm=100.0,
            longitudinal_yield_strength_mpa=400.0,
            steel_grade=SteelGradeClass.S400,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
        )
        assert result.shear_compliant is False
        payload = build_design_report(result)
        assert payload["overall_status"] == "FAIL"
        assert any(
            blocker["kind"] == "FAILURE"
            for blocker in payload["finalization"]["blockers"]
        )

    def test_a_run_that_evaluated_nothing_is_not_evaluated(self) -> None:
        """A run whose finalization gate stops on a missing required input is
        UNVERIFIED_RULE_BLOCKED, not NOT_EVALUATED.

        Corrected 2026-10-23: a missing aggregate size stops the design stage
        before any candidate is enumerated. The status is "the design cannot
        be judged" (UNVERIFIED_RULE_BLOCKED), and the run now carries a
        DESIGN-scope finalization blocker naming that condition. Before the
        correction the run reported NOT_EVALUATED *and* an empty blocker
        list while ``is_finalizable`` was False, which told the reader that
        nothing was unresolved. NOT_EVALUATED is reserved for a run in which
        no mandatory check produced a verdict *and* nothing stopped it either.
        """
        result = run_design_orchestration(
            _geometry(400.0, 500.0, d_mm=435.0),
            ConcreteMaterial(fc_prime_mpa=35.0),
            RebarMaterial(fy_mpa=400.0, es_mpa=200_000.0),
            mu_nmm=240.0e6,
            aggregate_size_mm=None,
        )
        assert result.results == ()
        payload = build_design_report(result)
        assert payload["overall_status"] == "UNVERIFIED_RULE_BLOCKED"
        # is_finalizable=False is never reported with no reason.
        assert payload["is_finalizable"] is False
        assert payload["finalization"]["blockers"]
        assert any(
            blocker["scope"] == "DESIGN"
            for blocker in payload["finalization"]["blockers"]
        )

    def test_a_finalizable_design_is_pass(self) -> None:
        """PASS is reserved for a design that is finalizable."""
        result = _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        payload = build_design_report(result)
        assert payload["overall_status"] != "PASS"
        assert result.is_finalizable is False


class TestFinalizationRemainsBlocked:
    """The safety property: no design becomes finalizable while a mandatory
    check is unknown, blocked or failed."""

    def test_the_anchorage_blocks_finalization_even_with_every_input(self) -> None:
        """Even with every input the engine accepts, the anchorage keeps the
        design from being finalizable - because the available-embedment datum
        is not a defined quantity in the verified record."""
        result = _all_inputs_supplied_design()
        assert result.is_finalizable is False
        # The development length and the transverse tie rules DID reach a
        # verdict with the supplied inputs ...
        assert result.ld_steps
        assert all(
            step.outcome == EvaluationOutcome.COMPUTED for step in result.ld_steps
        )
        assert result.shear_domain is not None
        tie_steps = [
            step
            for step in result.shear_domain.steps
            if step.rule_id.startswith("BG-TRANS-TIE")
        ]
        assert tie_steps
        assert all(step.outcome == EvaluationOutcome.PASS for step in tie_steps)
        # ... but the anchorage is the one blocker that no input can remove.
        assert result.anchorage_verified is None
        blockers = {
            b.label
            for b in result.finalization_blockers
            if b.scope.value == "DESIGN"
        }
        assert "anchorage verification" in blockers

    def test_the_anchorage_blocker_is_backed_by_the_anchor_record(self) -> None:
        """The blocker quotes the registry-backed anchor record, and every
        anchorage case is accounted for."""
        plan = anchorage_verification_plan()
        assert plan.is_blocked
        assert plan.blocked_cases
        for case in plan.blocked_cases:
            assert case.record.governing_clause
            assert case.record.required_input
            assert case.record.required_decision
        result = _all_inputs_supplied_design()
        anchorage = next(
            b
            for b in result.finalization_blockers
            if b.label == "anchorage verification"
        )
        assert anchorage.reason == plan.summary()

    def test_the_minimum_steel_gate_still_gates_the_recommendation(self) -> None:
        """The candidate-specific minimum-reinforcement gate is not weakened:
        a candidate that fails it is neither compliant nor recommended."""
        result = _design(
            _geometry(250.0, 450.0, d_mm=385.0), 30.0, 400.0, 40.0e6
        )
        by_label = {r.candidate.label: r for r in result.results}
        three_12 = by_label["3Φ12"]
        assert three_12.min_reinforcement_check is not None
        assert three_12.min_reinforcement_check.outcome == EvaluationOutcome.FAIL
        assert three_12.is_compliant is False
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label != "3Φ12"

    def test_the_schema_version_documents_the_1_12_semantic_change(self) -> None:
        """1.12 corrects the meaning of ``is_finalizable`` (2026-11-27
        policy change): a known ENUMERATION-scope FAILURE is reported
        without gating; every field is additive-preserving — nothing was
        renamed, removed, retyped or given a second meaning."""
        assert SCHEMA_VERSION == "1.12"
        payload = build_design_report(
            _design(_geometry(400.0, 500.0, d_mm=435.0), 35.0, 400.0, 240.0e6)
        )
        assert payload["schema_version"] == "1.12"
        assert "finalization" in payload
        assert "anchorage_evidence" in payload
        assert "recommendation_status" in payload
        # 1.11: the user-facing status distinguishes software-rule
        # finalizability from construction-ready approval.
        status = payload["recommendation_status"]
        assert status["finalization_scope"] in {
            "SOFTWARE_RULE_FINALIZABILITY",
            "NOT_FINALIZABLE",
            "NO_RECOMMENDATION",
        }
        assert status["construction_readiness"] == "NOT_ESTABLISHED"
        assert status["status_meaning"]
        # 1.9: the two blocker scopes are reported separately, and the
        # run-level picture is always complete.
        assert set(status["run_unresolved_checks_by_scope"]) == {
            "DESIGN",
            "ENUMERATION",
        }
        assert "enumeration_blockers" in status
        assert "enumeration_blocker_count" in status
        # This run carries a DESIGN-scope blocker (the anchorage record is
        # unresolved), so is_finalizable is False for a GATING reason —
        # the 1.12 change does not affect it.
        assert payload["is_finalizable"] is False
        assert any(
            blocker["scope"] == "DESIGN"
            for blocker in payload["finalization"]["blockers"]
        )
        json.dumps(payload)  # the record must be JSON-serialisable
