"""Candidate eligibility, the model-capability gate, and the provisional status.

Scope
-----
This file is the executable form of the 2026-10-21 audit corrections of

* the **model-capability gate** on the recommendation
  (``_candidate_recommendation_block_reason`` /
  ``candidate_recommendation_ineligibility_reason`` in
  ``engine.design_orchestration``), and
* the **per-candidate eligibility label** and the **provisional status** of
  the recommendation (``engine.report``).

The defects it protects against
--------------------------------
1. The model-capability gate returned ``None`` **unconditionally**, while its
   docstring and the surrounding documentation claimed that it still withheld
   arrangements the model cannot verify.  The gate was therefore dead code
   with a misleading contract.
2. ``eligible_for_recommendation`` was a function of the model-capability
   gate alone, so a candidate that **failed** a mandatory design check was
   still labelled eligible for the recommendation.
3. The recommendation itself carried no status: a reader of the JSON or of
   the text report could not tell a finalized design from a provisional
   flexural proposal whose anchorage is unresolved.

The corrections
---------------
* The gate is **implemented**: it withholds the arrangements whose geometry
  the engine cannot model (a multi-layer layout), and it does **not**
  withhold an arrangement merely because its development length is unverified
  — that would suppress every ordinary flexural recommendation, because the
  development-length step is blocked whenever the typed material
  classifications are absent.
* ``eligible_for_recommendation`` now requires **both** that the arrangement
  satisfies every mandatory design check **and** that the model is able to
  verify it.  ``recommendation_ineligibility_reason`` names whichever fact
  fails.
* The report carries a machine-readable ``recommendation_status`` record next
  to the recommendation (``FINAL`` / ``PROVISIONAL`` / ``NONE``), derived
  from the run's own finalization blockers, and the text report states the
  provisional status in words.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any, Dict, Optional, Tuple

import pytest

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteWeightClass,
    EvaluationOutcome,
    JurisdictionMode,
    SteelGradeClass,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.engine.design_orchestration import (
    CANDIDATE_SELECTION_POLICY_ID,
    candidate_recommendation_ineligibility_reason,
    run_design_orchestration,
)
from beamgenius.report import (
    RECOMMENDATION_STATUS_FINAL,
    RECOMMENDATION_STATUS_NONE,
    RECOMMENDATION_STATUS_PROVISIONAL,
    build_design_report,
    design_report_json,
    design_report_text,
)


FY_MPA = 400.0
FC_MPA = 35.0
MU_NMM = 240.0e6
COVER_MM = 40.0
STIRRUP_MM = 10.0
AGG_MM = 20.0

_CLASSIFICATIONS: Dict[str, Any] = dict(
    steel_grade=SteelGradeClass.S400,
    concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    top_bar_placement=False,
)


def _geometry(
    groups: Tuple[RebarGroup, ...] = (),
    *,
    bw_mm: float = 400.0,
    h_mm: float = 500.0,
    d_mm: float = 435.0,
) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=bw_mm,
        h_mm=h_mm,
        d_effective_mm=d_mm,
        clear_cover_mm=COVER_MM,
        stirrup_diameter_mm=STIRRUP_MM,
        is_bundled=False,
        tension_rebar_groups=groups,
    )


def _design(geometry: Optional[BeamGeometry] = None, **kwargs: Any):
    return run_design_orchestration(
        geometry if geometry is not None else _geometry(),
        ConcreteMaterial(fc_prime_mpa=FC_MPA, lambda_factor=1.0),
        RebarMaterial(fy_mpa=FY_MPA, fyt_mpa=FY_MPA, es_mpa=200_000.0),
        mu_nmm=MU_NMM,
        aggregate_size_mm=AGG_MM,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        **kwargs,
    )


def _entries(result) -> Tuple[Dict[str, Any], ...]:
    return tuple(build_design_report(result)["per_candidate_checks"])


# ---------------------------------------------------------------------------
# 1. The model-capability gate is implemented, not decorative
# ---------------------------------------------------------------------------


class TestTheModelCapabilityGateIsImplemented:
    def test_a_single_layer_arrangement_is_not_withheld(self) -> None:
        from beamgenius.rebar.catalog import evaluate_rebar_combination

        candidate = evaluate_rebar_combination(
            (
                RebarGroup(bar_diameter_mm=25.0, bar_count=2),
                RebarGroup(bar_diameter_mm=30.0, bar_count=1),
            )
        )
        assert candidate_recommendation_ineligibility_reason(candidate) is None

    def test_a_multi_layer_arrangement_is_withheld(self) -> None:
        """The gate has a live trigger: the layout development length is
        verified for a single horizontal layer only."""
        from beamgenius.rebar.catalog import evaluate_rebar_combination

        candidate = evaluate_rebar_combination(
            (
                RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=1),
                RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=2),
            )
        )
        reason = candidate_recommendation_ineligibility_reason(candidate)
        assert reason is not None
        assert "more than one bar layer" in reason

    def test_the_gate_does_not_withhold_for_an_unverified_development_length(
        self,
    ) -> None:
        """A blocked development length (for instance because the caller
        supplied no steel grade) must NOT withhold the arrangement: doing so
        would suppress every ordinary flexural recommendation and silently
        change the flexure-only workflow."""
        result = _design()
        assert result.recommended_candidate is not None
        entry = next(
            item for item in result.results
            if item.candidate is result.recommended_candidate
        )
        assert entry.ld_check is not None
        assert entry.ld_check.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert (
            candidate_recommendation_ineligibility_reason(entry.candidate) is None
        )
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.withheld_candidate_count == 0
        assert rationale.withheld_candidate_labels == ()

    def test_nothing_is_counted_as_withheld_when_nothing_is_withheld(self) -> None:
        result = _design(allow_mixed_two_sizes=True)
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.withheld_candidate_count == 0
        assert rationale.withheld_candidate_labels == ()
        codes = {diagnostic.code for diagnostic in result.diagnostics}
        assert "CANDIDATE_SELECTION_LAYOUT_WITHHELD" not in codes


# ---------------------------------------------------------------------------
# 2. The eligibility label
# ---------------------------------------------------------------------------


class TestTheEligibilityLabel:
    def test_a_compliant_candidate_is_eligible(self) -> None:
        result = _design()
        entries = _entries(result)
        compliant = [e for e in entries if e["is_compliant"]]
        assert compliant
        for entry in compliant:
            assert entry["eligible_for_recommendation"] is True
            assert entry["recommendation_ineligibility_reason"] is None

    def test_a_non_compliant_candidate_is_not_eligible(self) -> None:
        """The defect: the label used to be a function of the model-capability
        gate alone, so a candidate that failed a mandatory design check was
        still labelled eligible."""
        result = _design()
        entries = _entries(result)
        rejected = [e for e in entries if not e["is_compliant"]]
        assert rejected, "the enumeration must contain rejected arrangements"
        for entry in rejected:
            assert entry["eligible_for_recommendation"] is False
            reason = entry["recommendation_ineligibility_reason"]
            assert reason is not None
            assert "mandatory design check" in reason
            # The reason names the check that actually failed.
            assert entry["block_reason"] is not None
            assert entry["block_reason"] in reason

    def test_the_rejected_candidates_are_not_the_recommendation(self) -> None:
        result = _design()
        recommended = result.recommended_candidate
        assert recommended is not None
        for entry in _entries(result):
            if not entry["is_compliant"]:
                assert entry["candidate_label"] != recommended.label
                assert entry["eligible_for_recommendation"] is False

    def test_the_recommended_candidate_is_eligible(self) -> None:
        result = _design()
        recommended = result.recommended_candidate
        assert recommended is not None
        entry = next(
            item for item in _entries(result)
            if item["candidate_label"] == recommended.label
        )
        assert entry["is_compliant"] is True
        assert entry["eligible_for_recommendation"] is True


# ---------------------------------------------------------------------------
# 3. The provisional status in the JSON report
# ---------------------------------------------------------------------------


class TestTheProvisionalStatusInTheJsonReport:
    def test_the_status_record_is_present_next_to_the_recommendation(self) -> None:
        result = _design()
        document = json.loads(design_report_json(result))
        assert "recommendation_status" in document
        keys = list(document.keys())
        assert keys.index("recommendation_status") == (
            keys.index("recommended_candidate") + 1
        )
        status = document["recommendation_status"]
        assert status["status"] == RECOMMENDATION_STATUS_PROVISIONAL
        assert status["is_provisional"] is True
        assert status["is_finalizable"] is False
        assert status["unresolved_checks"]
        assert status["reason"]
        assert status["note"]

    def test_the_status_is_bound_to_the_actual_check_results(self) -> None:
        """Without the material classifications the development-length step
        is blocked, so the development length IS an unresolved condition and
        the report must say so."""
        result = _design()
        status = build_design_report(result)["recommendation_status"]
        assert "development length" in status["unresolved_checks"]
        assert "development length" in status["reason"]

    def test_the_status_is_not_falsely_emitted_when_the_check_passes(self) -> None:
        """With the classifications supplied the development length IS
        computed, so the report must NOT claim that the development length is
        unresolved."""
        result = _design(**_CLASSIFICATIONS)
        entry = next(
            item for item in result.results
            if item.candidate is result.recommended_candidate
        )
        assert entry.ld_check is not None
        assert entry.ld_check.outcome is EvaluationOutcome.COMPUTED
        status = build_design_report(result)["recommendation_status"]
        assert "development length" not in status["unresolved_checks"]
        assert "development length" not in status["reason"]
        # The recommendation is still provisional, because other required
        # conditions (shear, transverse reinforcement, anchorage) remain
        # unresolved - the label follows the evidence, it is not hard-coded.
        assert status["status"] == RECOMMENDATION_STATUS_PROVISIONAL

    def test_a_missing_classification_does_not_withhold_the_recommendation(
        self,
    ) -> None:
        result = _design()
        assert result.recommended_candidate is not None
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.withheld_candidate_count == 0
        assert result.is_finalizable is False

    def test_check_mode_reports_no_recommendation_status(self) -> None:
        result = _design(
            _geometry((RebarGroup(bar_diameter_mm=18.0, bar_count=7),))
        )
        assert result.is_check_mode is True
        assert result.recommended_candidate is None
        status = build_design_report(result)["recommendation_status"]
        assert status["status"] == RECOMMENDATION_STATUS_NONE
        assert status["is_provisional"] is False
        assert status["reason"] is None

    def test_a_finalizable_design_reports_the_final_status(self) -> None:
        """Projection unit test: the FINAL branch of the status record.

        No production run can be finalizable today (``anchorage_verified`` is
        ``None`` on every path by construction), so the branch is exercised
        on a constructed result.  This is a test of the REPORT PROJECTION,
        not an engineering claim.
        """
        result = _design()
        finalizable = dataclasses.replace(
            result, is_finalizable=True, finalization_blockers=()
        )
        status = build_design_report(finalizable)["recommendation_status"]
        assert status["status"] == RECOMMENDATION_STATUS_FINAL
        assert status["is_provisional"] is False
        assert status["is_finalizable"] is True
        assert status["reason"] is None

    def test_the_status_never_claims_a_development_length_anchor_comparison(
        self,
    ) -> None:
        """The report must not imply that a development length was compared
        with an available embedment: no such comparison exists unless the
        run actually made one.

        The wording states the opposite fact explicitly — that no available
        embedment was compared with the computed development length.
        """
        result = _design()
        status = build_design_report(result)["recommendation_status"]
        reason = status["reason"] or ""
        assert "no available embedment has been compared with it" in reason
        assert "the source defines no available-embedment datum" in reason
        # Nothing in the record asserts that a comparison was performed.
        for forbidden in (
            "l_d is less than",
            "does not fit the available embedment",
            "exceeds the available embedment",
            "available embedment is insufficient",
        ):
            assert forbidden not in reason


# ---------------------------------------------------------------------------
# 4. The provisional status in the text report
# ---------------------------------------------------------------------------


class TestTheProvisionalStatusInTheTextReport:
    def test_the_text_report_states_the_provisional_status(self) -> None:
        result = _design()
        text = design_report_text(result)
        assert "recommendation status: PROVISIONAL" in text
        assert "is_provisional=True" in text
        assert "is_finalizable=False" in text
        assert "unresolved required condition(s) of this arrangement (scope " in text
        assert "development length" in text
        assert "This recommendation is PROVISIONAL" in text
        assert "not a finalized or buildable design" in text

    def test_the_text_report_does_not_claim_the_development_length_failed(
        self,
    ) -> None:
        """When the development length IS computed, the text must not say it
        is unresolved."""
        result = _design(**_CLASSIFICATIONS)
        text = design_report_text(result)
        assert "recommendation status: PROVISIONAL" in text
        unresolved_line = next(
            line for line in text.splitlines()
            if line.strip().startswith(
                "unresolved required condition(s) of this arrangement"
            )
        )
        assert "development length" not in unresolved_line

    def test_the_text_report_shows_the_status_next_to_the_candidate(self) -> None:
        result = _design()
        text = design_report_text(result)
        lines = text.splitlines()
        index = lines.index("RECOMMENDED CANDIDATE")
        # The candidate, then the status, in the two lines that follow.
        assert lines[index + 1].strip() == (
            result.recommended_candidate.label
            if result.recommended_candidate
            else "(none)"
        )
        assert "recommendation status:" in lines[index + 2]

    def test_check_mode_reports_no_recommendation_status(self) -> None:
        result = _design(
            _geometry((RebarGroup(bar_diameter_mm=18.0, bar_count=7),))
        )
        text = design_report_text(result)
        assert "recommendation status: NONE" in text


# ---------------------------------------------------------------------------
# 5. The approved policy is unchanged
# ---------------------------------------------------------------------------


class TestTheApprovedPolicyIsUnchanged:
    def test_the_policy_identifier_is_unchanged(self) -> None:
        assert CANDIDATE_SELECTION_POLICY_ID == "BG-PROJ-SEL-001"

    def test_the_mixed_search_is_still_opt_in(self) -> None:
        import inspect

        signature = inspect.signature(run_design_orchestration)
        parameter = signature.parameters["allow_mixed_two_sizes"]
        assert parameter.default is False

    def test_the_default_search_is_unchanged(self) -> None:
        result = _design()
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "7Φ18"
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.search_allow_mixed_two_sizes is False
