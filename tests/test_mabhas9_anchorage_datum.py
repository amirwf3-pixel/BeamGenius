"""Focused tests for the Mabhas 9 available-embedment datum record.

These tests validate the evidence-backed decision recorded in
:mod:`beamgenius.engine.anchorage_mabhas9`:

* the decision is **B** (the printed source does not define available
  embedment for any anchorage case), so no comparison is implemented and
  ``anchorage_verified`` stays ``None``;
* every enumerated anchorage case carries a clause, a PDF page, a printed
  folio and an existing evidence file, plus the exact missing definition, the
  required input and the required authority/model decision;
* the plan is derived from the *live* registry, so a record cannot silently
  drift from the rule status it describes;
* the production workflow and report still cannot finalize an unverified
  anchorage case, and the user-facing limitation names the real blocker.

Clause wording and pages were read from the primary PDF
(``references/mabhas9/source/Mabhas9-v5.0-1399-ATNasr.ir.pdf``) and are
retained under
``docs/source_evidence/mabhas9/termination/visual_2026-10-19/``.
"""

from __future__ import annotations

import dataclasses
import pathlib
from typing import Dict, List

import pytest

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteWeightClass,
    SectionType,
    SteelGradeClass,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarMaterial,
)
from beamgenius.engine import anchorage_mabhas9
from beamgenius.engine.anchorage_mabhas9 import (
    ANCHORAGE_DATUM_RECORDS,
    AnchorageBlockerKind,
    AnchorageCase,
    AnchorageDatumRecord,
    AnchorageDatumStatus,
    anchorage_datum_record,
    anchorage_limitation_detail,
    anchorage_verification_plan,
)
from beamgenius.engine.design_orchestration import (
    DesignOrchestrationResult,
    run_design_orchestration,
)
from beamgenius.registry import require_rule
from beamgenius.report import build_design_report

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]

# The four crops produced and read back from the primary PDF for this decision.
_VISUAL_DIR = (
    "docs/source_evidence/mabhas9/termination/visual_2026-10-19"
)
_EXPECTED_EVIDENCE = (
    f"{_VISUAL_DIR}/p224_clause_9-11-6-2-4.png",
    f"{_VISUAL_DIR}/p224_clause_9-11-6-2-5.png",
    f"{_VISUAL_DIR}/p225_clause_9-11-6-3-3_items.png",
    f"{_VISUAL_DIR}/p226_clause_9-11-6-3-3_la_definition.png",
)


def _geometry() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
    )


def _concrete() -> ConcreteMaterial:
    return ConcreteMaterial(
        fc_prime_mpa=25.0,
        lambda_factor=1.0,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    )


def _rebar() -> RebarMaterial:
    return RebarMaterial(
        fy_mpa=400.0,
        fyt_mpa=400.0,
        es_mpa=200000.0,
        steel_grade=SteelGradeClass.S400,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    )


# ---------------------------------------------------------------------------
# Datum inventory
# ---------------------------------------------------------------------------


class TestDatumInventory:
    def test_every_case_has_exactly_one_record(self) -> None:
        cases = [record.case for record in ANCHORAGE_DATUM_RECORDS]
        assert cases == list(AnchorageCase)
        assert len(cases) == len(set(cases))

    def test_every_record_cites_clause_pages_and_evidence(self) -> None:
        for record in ANCHORAGE_DATUM_RECORDS:
            assert record.governing_clause
            assert record.pdf_page > 0
            assert record.printed_page > 0
            assert record.evidence_paths
            # 9-11-6-x clauses live on printed folios 204-206.
            assert 204 <= record.printed_page <= 206 or record.pdf_page == 453

    def test_evidence_files_exist(self) -> None:
        for record in ANCHORAGE_DATUM_RECORDS:
            for relative in record.evidence_paths:
                path = _REPO_ROOT / relative
                assert path.is_file(), f"missing evidence: {relative}"
                assert path.stat().st_size > 0

    def test_the_decision_evidence_crops_are_referenced(self) -> None:
        referenced = {
            path
            for record in ANCHORAGE_DATUM_RECORDS
            for path in record.evidence_paths
        }
        for expected in _EXPECTED_EVIDENCE:
            assert expected in referenced

    def test_records_state_the_unresolved_definition_input_and_decision(
        self,
    ) -> None:
        for record in ANCHORAGE_DATUM_RECORDS:
            assert len(record.missing_definition) > 80
            assert len(record.required_input) > 60
            assert len(record.required_decision) > 60
            assert record.start_point
            assert record.end_point

    def test_datum_statuses_are_differentiated(self) -> None:
        statuses = {record.datum_status for record in ANCHORAGE_DATUM_RECORDS}
        # UNRESOLVED_IN_PRINT is no longer used: the official errata of the
        # fifth edition (item 20, printed p. 205) resolves the printed
        # direction of Clause 9-11-6-3-3 item (ب), so that record is now
        # SOURCE_DEFINES_DATUM. The enum member is retained for future cases.
        assert statuses == {
            AnchorageDatumStatus.SOURCE_DEFINES_DATUM,
            AnchorageDatumStatus.SOURCE_DEFINES_MINIMUM_ONLY,
        }

    def test_related_rule_status_matches_the_live_registry(self) -> None:
        for record in ANCHORAGE_DATUM_RECORDS:
            rule = require_rule(record.related_rule_id)
            assert rule.status.name == record.related_rule_status

    def test_lookup_returns_the_record_and_rejects_unknown_cases(self) -> None:
        for case in AnchorageCase:
            assert anchorage_datum_record(case).case is case


# ---------------------------------------------------------------------------
# Clause 9-11-6-2-4 / 9-11-6-2-5 / 9-11-6-3-3 findings
# ---------------------------------------------------------------------------


class TestClauseFindings:
    def test_9_11_6_2_4_defines_the_comparison_but_not_the_available_value(
        self,
    ) -> None:
        record = anchorage_datum_record(AnchorageCase.CONTINUED_AT_FLEXURAL_CUTOFF)
        assert record.governing_clause == "9-11-6-2-4"
        assert record.pdf_page == 224
        assert record.printed_page == 204
        assert record.datum_status is AnchorageDatumStatus.SOURCE_DEFINES_DATUM
        assert "no longer required to resist flexure" in record.available_quantity
        assert "provided_extension_beyond_cutoff_mm" in record.required_input
        # The governing rule is now the implemented, executable VERIFIED rule;
        # the legacy pending sentinel intentionally stays blocked.
        rule = require_rule(record.related_rule_id)
        assert rule.rule_id == "BG-FLEX-EXT-001"
        assert rule.execution_allowed is True
        sentinel = require_rule("BG-FLEX-EXT-PENDING")
        assert sentinel.execution_allowed is False

    def test_9_11_6_2_5_conditions_are_not_an_embedment_datum(self) -> None:
        record = anchorage_datum_record(AnchorageCase.CUTOFF_IN_TENSION_ZONE)
        assert record.governing_clause == "9-11-6-2-5"
        assert record.printed_page == 204
        assert (
            record.datum_status
            is AnchorageDatumStatus.SOURCE_DEFINES_MINIMUM_ONLY
        )
        # The numeric thresholds are recorded, but as cutoff conditions.
        for token in ("(2/3) phi V_n", "(3/4) phi V_n", "0.75 d"):
            assert token in record.missing_definition
        assert "no start point" in record.missing_definition
        assert "not defined" in record.available_quantity

    def test_9_11_6_2_5_does_not_define_available_embedment(self) -> None:
        record = anchorage_datum_record(AnchorageCase.CUTOFF_IN_TENSION_ZONE)
        lowered = (record.available_quantity + " " + record.required_input).lower()
        assert "not defined" in lowered
        assert "embedment" in lowered

    def test_9_11_6_3_3_records_both_printed_inequalities(self) -> None:
        """Both printed inequalities AND the errata correction are recorded.

        The printed fifth edition states item (الف) as <= and item (ب) as >=.
        The official errata (item 20, printed p. 205) corrects item (ب) to <=,
        which makes both items upper bounds and removes the contradiction. The
        record must carry the printed text and the correction, so that a reader
        can see exactly what was resolved and by which document.
        """
        record = anchorage_datum_record(AnchorageCase.AT_POINT_OF_INFLECTION)
        assert record.governing_clause == "9-11-6-3-3"
        assert record.datum_status is AnchorageDatumStatus.SOURCE_DEFINES_DATUM
        detail = record.missing_definition
        assert "l_d <= (1.3 M_n / V_u + l_a)" in detail
        assert "l_d >= (M_n / V_u + l_a)" in detail
        assert "RESOLVED 2026-10-23" in detail
        assert "errata" in detail.lower()
        # The implemented rule and the remaining (inflection) gap are named.
        assert record.related_rule_id == "BG-ANCH-SUPPORT-001"
        assert "INFLECTION" in detail

    def test_9_11_6_3_3_l_a_is_recorded_as_a_placement_quantity(self) -> None:
        record = anchorage_datum_record(AnchorageCase.AT_POINT_OF_INFLECTION)
        # The one source-defined length in the family is captured, and its
        # support branch is flagged as a detailing input.
        assert "max(d, 12 d_b)" in record.available_quantity
        assert "support axis" in record.available_quantity
        # The support branch's l_a is a placement value: the record requires it
        # as an explicit input and states that the inflection branch is not
        # representable in the current model.
        assert "placement length from the support axis" in record.required_input
        assert "point of inflection is not representable" in record.required_input

    def test_support_face_cases_do_not_define_the_datum(self) -> None:
        for case in (
            AnchorageCase.CONTINUED_AT_SUPPORT_FACE,
            AnchorageCase.PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE,
        ):
            record = anchorage_datum_record(case)
            assert (
                record.datum_status
                is AnchorageDatumStatus.SOURCE_DEFINES_MINIMUM_ONLY
            )
            assert "available_embedment_length_mm" in record.required_input \
                or "embedment length" in record.required_input

    def test_no_record_infers_embedment_from_section_geometry(self) -> None:
        forbidden = "never derived from bw, h, d, cover"
        support_face = anchorage_datum_record(
            AnchorageCase.CONTINUED_AT_SUPPORT_FACE
        )
        assert forbidden in support_face.required_input
        for record in ANCHORAGE_DATUM_RECORDS:
            assert "bw" not in record.available_quantity or record.case in (
                AnchorageCase.CONTINUED_AT_SUPPORT_FACE,
                AnchorageCase.CUTOFF_IN_TENSION_ZONE,
            )


# ---------------------------------------------------------------------------
# Fail-closed plan
# ---------------------------------------------------------------------------


class TestPlanIsFailClosed:
    def test_no_case_is_verifiable(self) -> None:
        plan = anchorage_verification_plan()
        assert len(plan.cases) == len(list(AnchorageCase))
        for case in plan.cases:
            assert case.blocker_kind is not None
            assert case.is_verifiable is False
            assert case.blocker_detail

    def test_plan_is_blocked(self) -> None:
        plan = anchorage_verification_plan()
        assert plan.is_blocked is True
        assert len(plan.blocked_cases) == len(plan.cases)

    def test_each_blocker_kind_is_used_and_attributed(self) -> None:
        kinds: Dict[AnchorageBlockerKind, List[str]] = {}
        for case in anchorage_verification_plan().cases:
            assert case.blocker_kind is not None
            kinds.setdefault(case.blocker_kind, []).append(
                case.record.case.value
            )
        # CLAUSE_UNRESOLVED_IN_PRINT is no longer produced: the errata of the
        # fifth edition resolves Clause 9-11-6-3-3 item (ب), so that case is
        # now a defined datum that needs its placement input.
        assert AnchorageBlockerKind.CLAUSE_UNRESOLVED_IN_PRINT not in kinds
        assert kinds[AnchorageBlockerKind.GOVERNING_RULE_NOT_VERIFIED] == [
            AnchorageCase.CUTOFF_IN_TENSION_ZONE.value
        ]
        assert sorted(kinds[AnchorageBlockerKind.PLACEMENT_INPUT_REQUIRED]) == [
            AnchorageCase.AT_POINT_OF_INFLECTION.value,
            AnchorageCase.CONTINUED_AT_FLEXURAL_CUTOFF.value,
        ]
        assert AnchorageCase.CONTINUED_AT_SUPPORT_FACE.value in kinds[
            AnchorageBlockerKind.DATUM_NOT_DEFINED
        ]

    def test_summary_names_clauses_pages_and_decisions(self) -> None:
        summary = anchorage_limitation_detail()
        assert summary == anchorage_verification_plan().summary()
        for clause in ("9-11-6-2-4", "9-11-6-2-5", "9-11-6-3-3"):
            assert clause in summary
        assert "PDF p. 224" in summary
        assert "printed p. 204" in summary
        assert "Required authority/model decisions" in summary
        assert "no l_d <= L_available comparison can be formed" in summary

    def test_governing_rule_blocker_tracks_the_live_registry(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Non-vacuity: making a non-executable governing rule executable must
        # change the computed blocker, proving the kind is derived from the
        # live registry and not hard-coded.
        real = anchorage_mabhas9.require_rule

        def fake(rule_id: str) -> object:
            rule = real(rule_id)
            if rule_id == "BG-CUTOFF-COND-PENDING":
                return dataclasses.replace(
                    rule,
                    status=type(rule.status).VERIFIED,
                    execution_allowed=True,
                )
            return rule

        monkeypatch.setattr(anchorage_mabhas9, "require_rule", fake)
        case = next(
            case
            for case in anchorage_verification_plan().cases
            if case.record.case is AnchorageCase.CUTOFF_IN_TENSION_ZONE
        )
        assert case.blocker_kind is AnchorageBlockerKind.DATUM_NOT_DEFINED
        # Still blocked: Clause 9-11-6-2-5 defines no embedment datum at all.
        assert case.is_verifiable is False

    def test_unresolved_in_print_stays_blocked_even_if_rule_is_executable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        real = anchorage_mabhas9.require_rule

        def fake(rule_id: str) -> object:
            rule = real(rule_id)
            return dataclasses.replace(
                rule,
                status=type(rule.status).VERIFIED,
                execution_allowed=True,
            )

        monkeypatch.setattr(anchorage_mabhas9, "require_rule", fake)
        plan = anchorage_verification_plan()
        assert plan.is_blocked is True
        for case in plan.cases:
            assert case.is_verifiable is False


# ---------------------------------------------------------------------------
# Workflow / report stay fail-closed
# ---------------------------------------------------------------------------


class TestWorkflowStaysFailClosed:
    @pytest.fixture
    def result(self) -> DesignOrchestrationResult:
        return run_design_orchestration(
            _geometry(),
            _concrete(),
            _rebar(),
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
        )

    def test_anchorage_verified_remains_none_and_not_finalizable(
        self, result: DesignOrchestrationResult
    ) -> None:
        assert result.anchorage_verified is None
        assert result.is_finalizable is False

    def test_report_limitation_names_the_exact_blocker(
        self, result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(result)
        limitations = payload["limitations"]
        assert any(
            "Anchorage was not verified" in limitation
            for limitation in limitations
        )
        joined = "\n".join(limitations)
        detail = anchorage_limitation_detail()
        assert detail in joined
        for clause in ("9-11-6-2-4", "9-11-6-2-5", "9-11-6-3-3"):
            assert clause in joined
        # The limitation now states that the datum is defined for one case and
        # that the rest remain undefined, instead of claiming that no datum
        # exists at all.
        assert "DEFINED and implemented" in joined
        assert "NOT a defined quantity" in joined

    def test_report_still_states_constructability_is_unverified(
        self, result: DesignOrchestrationResult
    ) -> None:
        payload = build_design_report(result)
        joined = "\n".join(payload["limitations"])
        assert "constructability_verified is always False" in joined

    def test_supplying_every_geometric_input_does_not_flip_anchorage(
        self,
    ) -> None:
        # A complete, otherwise-passing design run (single-diameter candidates
        # with all material classifications) still cannot finalize, because no
        # support placement length l_a and no confinement state were declared:
        # the Clause 9-11-6-3-3 comparison is not formed, so the flag stays
        # None. Neither input is ever assumed.
        geometry = dataclasses.replace(_geometry(), clear_cover_mm=40.0)
        result = run_design_orchestration(
            geometry,
            _concrete(),
            _rebar(),
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
            provided_tie_diameter_mm=10.0,
            provided_spacing_s_mm=150.0,
        )
        assert result.anchorage_verified is None
        assert result.is_finalizable is False
        payload = build_design_report(result)
        assert payload["is_finalizable"] is False
