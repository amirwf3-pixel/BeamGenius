"""Regression tests for the Clause 9-11-6-3-3 support-anchorage closure (B1).

What is being tested
--------------------
Mabhas 9 Clause 9-11-6-3-3 was non-executable because the printed fifth
edition states item (الف) as ``l_d <= 1.3 M_n/V_u + l_a`` and item (ب) as
``l_d >= M_n/V_u + l_a`` — opposite directions for the same requirement. The
official errata of the fifth edition (غلط نامه, item 20, printed p. 205)
corrects item (ب) to ``l_d <= M_n/V_u + l_a``. With both items as upper bounds
they are alternatives selected by the confinement condition each item states,
so the clause defines an available embedment

    L_available = k * M_n / V_u + l_a,  k = 1.3 (confined) or 1.0 (not)

whose datums are: the section of maximum bar stress (``M_n/V_u`` is the length
over which the bar force falls to zero at the ultimate shear) and the bar end
(``l_a`` from the support axis, printed p. 206).

These tests pin:

1. the arithmetic of the clause, including the 1.3 confinement relaxation;
2. the two branch outcomes (PASS / FAIL) and the exact deficit;
3. fail-closed behaviour for missing, malformed and unsupported inputs;
4. the orchestration wiring: ``anchorage_verified`` is True only for a PASS of
   the recommended arrangement, False for a FAIL, and None when the comparison
   was not formed;
5. that the engineering core (policy, search default, example results) is
   unchanged.
"""

from __future__ import annotations

import inspect
from typing import Optional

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
    StirrupLayout,
)
from beamgenius.engine.anchorage_support_mabhas9 import (
    CONFINED_MOMENT_FACTOR,
    UNCONFINED_MOMENT_FACTOR,
    available_embedment_mm,
    evaluate_support_anchorage,
)
from beamgenius.engine.design_orchestration import run_design_orchestration
from beamgenius.engine.support_reinforcement_mabhas9 import (
    SupportContinuationType,
)
from beamgenius.report import build_design_report, design_report_text


# ---------------------------------------------------------------------------
# Shared inputs
# ---------------------------------------------------------------------------

FY_MPA = 400.0
FC_MPA = 35.0
COVER_MM = 40.0

_CLASSIFICATIONS = dict(
    steel_grade=SteelGradeClass.S400,
    concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    top_bar_placement=False,
    coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
)


def _evaluate(**overrides: object):
    base: dict = dict(
        required_development_length_mm=700.0,
        nominal_moment_capacity_nmm=250.0e6,
        ultimate_shear_n=200.0e3,
        support_placement_length_mm=300.0,
        bar_ends_confined_by_support_reaction=False,
    )
    base.update(overrides)
    return evaluate_support_anchorage(**base)  # type: ignore[arg-type]


def _codes(step) -> set:
    return {diagnostic.code for diagnostic in step.diagnostics}


def _geometry(**kwargs: object) -> BeamGeometry:
    base = dict(
        bw_mm=400.0,
        h_mm=500.0,
        d_effective_mm=435.0,
        clear_cover_mm=COVER_MM,
        stirrup_diameter_mm=10.0,
        is_bundled=False,
    )
    base.update(kwargs)
    return BeamGeometry(**base)  # type: ignore[arg-type]


def _run(
    geometry: BeamGeometry,
    *,
    mu_nmm: float = 240.0e6,
    vu_n: Optional[float] = 150.0e3,
    with_shear_arrangement: bool = False,
    **kwargs: object,
):
    extra: dict = {}
    if with_shear_arrangement:
        extra = dict(
            stirrups=StirrupLayout(
                bar_diameter_mm=10.0, num_legs=2, longitudinal_spacing_s_mm=150.0
            ),
            provided_tie_diameter_mm=10.0,
            provided_spacing_s_mm=150.0,
            provided_clear_spacing_mm=100.0,
            longitudinal_yield_strength_mpa=400.0,
        )
    # Later updates win, so a test can override (or unset) any classification.
    call: dict = dict(_CLASSIFICATIONS)
    call.update(extra)
    call.update(kwargs)
    return run_design_orchestration(
        geometry,
        ConcreteMaterial(fc_prime_mpa=FC_MPA),
        RebarMaterial(fy_mpa=FY_MPA),
        mu_nmm=mu_nmm,
        aggregate_size_mm=20.0,
        vu_n=vu_n,
        **call,  # type: ignore[arg-type]
    )


def _recommended_result(result):
    recommended = result.recommended_candidate
    assert recommended is not None
    return next(cr for cr in result.results if cr.candidate is recommended)


# ===========================================================================
# 1. The clause arithmetic
# ===========================================================================


class TestTheClauseArithmetic:
    """``L_available = k * M_n / V_u + l_a`` with k = 1.3 / 1.0."""

    def test_the_unconfined_branch_uses_the_unrelaxed_factor(self) -> None:
        assert UNCONFINED_MOMENT_FACTOR == 1.0
        value = available_embedment_mm(
            nominal_moment_capacity_nmm=250.0e6,
            ultimate_shear_n=200.0e3,
            support_placement_length_mm=300.0,
            bar_ends_confined_by_support_reaction=False,
        )
        # 250e6 / 200e3 = 1250 mm; + 300 mm
        assert value == pytest.approx(1550.0)

    def test_the_confined_branch_applies_the_1_3_relaxation(self) -> None:
        assert CONFINED_MOMENT_FACTOR == 1.3
        value = available_embedment_mm(
            nominal_moment_capacity_nmm=250.0e6,
            ultimate_shear_n=200.0e3,
            support_placement_length_mm=300.0,
            bar_ends_confined_by_support_reaction=True,
        )
        # 1.3 * 1250 + 300 = 1925 mm
        assert value == pytest.approx(1925.0)

    def test_the_relaxation_is_exactly_thirty_percent_of_the_moment_term(
        self,
    ) -> None:
        unconfined = available_embedment_mm(
            nominal_moment_capacity_nmm=250.0e6,
            ultimate_shear_n=200.0e3,
            support_placement_length_mm=300.0,
            bar_ends_confined_by_support_reaction=False,
        )
        confined = available_embedment_mm(
            nominal_moment_capacity_nmm=250.0e6,
            ultimate_shear_n=200.0e3,
            support_placement_length_mm=300.0,
            bar_ends_confined_by_support_reaction=True,
        )
        assert confined - unconfined == pytest.approx(0.3 * 1250.0)

    def test_the_moment_term_is_a_length(self) -> None:
        """M_n/V_u is in mm, so the comparison is dimensionally sound."""
        step = _evaluate()
        assert step.intermediate_values["moment_length_mn_over_vu_mm"] == (
            pytest.approx(1250.0)
        )
        assert step.intermediate_values["available_embedment_mm"] == (
            pytest.approx(1550.0)
        )

    def test_the_placement_length_shifts_the_result_one_for_one(self) -> None:
        base = _evaluate()
        shifted = _evaluate(support_placement_length_mm=450.0)
        assert (
            shifted.intermediate_values["available_embedment_mm"]
            - base.intermediate_values["available_embedment_mm"]
        ) == pytest.approx(150.0)


# ===========================================================================
# 2. Sufficient and insufficient embedment
# ===========================================================================


class TestSufficientAndInsufficientEmbedment:
    def test_sufficient_embedment_passes_and_reports_the_available_length(
        self,
    ) -> None:
        step = _evaluate()
        assert step.outcome is EvaluationOutcome.PASS
        assert step.final_result == pytest.approx(1550.0)
        assert step.diagnostics == ()
        assert "Clause 9-11-6-3-3" in step.message
        assert "item (ب)" in step.message

    def test_insufficient_embedment_fails_and_reports_the_deficit(self) -> None:
        step = _evaluate(
            required_development_length_mm=1600.0,
            support_placement_length_mm=300.0,
        )
        assert step.outcome is EvaluationOutcome.FAIL
        assert step.final_result is None
        assert _codes(step) == {"INSUFFICIENT_SUPPORT_ANCHORAGE_EMBEDMENT"}
        assert step.intermediate_values["embedment_deficit_mm"] == (
            pytest.approx(50.0)
        )
        assert step.intermediate_values["embedment_utilisation_ratio"] == (
            pytest.approx(1600.0 / 1550.0)
        )

    def test_the_boundary_is_inclusive(self) -> None:
        """``l_d == L_available`` satisfies the clause (<=, not <)."""
        exact = _evaluate(required_development_length_mm=1550.0)
        assert exact.outcome is EvaluationOutcome.PASS
        assert exact.intermediate_values["embedment_deficit_mm"] == 0.0
        just_over = _evaluate(required_development_length_mm=1550.01)
        assert just_over.outcome is EvaluationOutcome.FAIL

    def test_the_confinement_branch_can_change_the_outcome(self) -> None:
        """The 1.3 relaxation is decision-relevant, not cosmetic."""
        l_d = 1800.0
        unconfined = _evaluate(required_development_length_mm=l_d)
        confined = _evaluate(
            required_development_length_mm=l_d,
            bar_ends_confined_by_support_reaction=True,
        )
        assert unconfined.outcome is EvaluationOutcome.FAIL
        assert confined.outcome is EvaluationOutcome.PASS

    def test_the_branch_is_named_in_the_trace(self) -> None:
        confined = _evaluate(bar_ends_confined_by_support_reaction=True)
        assert "item (الف)" in confined.message
        assert confined.intermediate_values["confinement_factor"] == 1.3
        unconfined = _evaluate(bar_ends_confined_by_support_reaction=False)
        assert "item (ب)" in unconfined.message
        assert unconfined.intermediate_values["confinement_factor"] == 1.0


# ===========================================================================
# 3. Fail-closed behaviour
# ===========================================================================


class TestFailClosedBehaviour:
    @pytest.mark.parametrize(
        "field_name,code",
        [
            ("required_development_length_mm", "MISSING_REQUIRED_DEVELOPMENT_LENGTH"),
            ("nominal_moment_capacity_nmm", "MISSING_NOMINAL_MOMENT_CAPACITY"),
            ("ultimate_shear_n", "MISSING_ULTIMATE_SHEAR"),
            ("support_placement_length_mm", "MISSING_SUPPORT_PLACEMENT_LENGTH"),
            (
                "bar_ends_confined_by_support_reaction",
                "MISSING_SUPPORT_ANCHORAGE_CONFINEMENT",
            ),
        ],
    )
    def test_every_missing_input_blocks_with_its_own_code(
        self, field_name: str, code: str
    ) -> None:
        step = _evaluate(**{field_name: None})
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.final_result is None
        assert code in _codes(step)

    @pytest.mark.parametrize(
        "field_name,bad,code",
        [
            ("required_development_length_mm", 0.0, "INVALID_REQUIRED_DEVELOPMENT_LENGTH"),
            ("required_development_length_mm", -5.0, "INVALID_REQUIRED_DEVELOPMENT_LENGTH"),
            ("required_development_length_mm", float("nan"), "INVALID_REQUIRED_DEVELOPMENT_LENGTH"),
            ("nominal_moment_capacity_nmm", 0.0, "INVALID_NOMINAL_MOMENT_CAPACITY"),
            ("nominal_moment_capacity_nmm", -1.0, "INVALID_NOMINAL_MOMENT_CAPACITY"),
            ("ultimate_shear_n", 0.0, "INVALID_ULTIMATE_SHEAR"),
            ("ultimate_shear_n", -1.0, "INVALID_ULTIMATE_SHEAR"),
            ("support_placement_length_mm", -1.0, "INVALID_SUPPORT_PLACEMENT_LENGTH"),
            ("support_placement_length_mm", float("inf"), "INVALID_SUPPORT_PLACEMENT_LENGTH"),
            (
                "bar_ends_confined_by_support_reaction",
                "yes",
                "INVALID_SUPPORT_ANCHORAGE_CONFINEMENT",
            ),
        ],
    )
    def test_malformed_input_is_invalid_not_blocked(
        self, field_name: str, bad: object, code: str
    ) -> None:
        step = _evaluate(**{field_name: bad})
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.final_result is None
        assert code in _codes(step)

    def test_a_zero_shear_cannot_produce_an_available_length(self) -> None:
        """V_u is the divisor of M_n/V_u; zero is malformed, not a limit."""
        step = _evaluate(ultimate_shear_n=0.0)
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert "divisor" in step.diagnostics[0].message

    def test_a_zero_placement_length_is_allowed(self) -> None:
        """l_a = 0 is physically meaningful (the bar ends at the support axis)."""
        step = _evaluate(support_placement_length_mm=0.0)
        assert step.outcome is EvaluationOutcome.PASS
        assert step.intermediate_values["available_embedment_mm"] == (
            pytest.approx(1250.0)
        )

    def test_no_input_is_defaulted(self) -> None:
        """Calling with nothing must not produce a number."""
        step = evaluate_support_anchorage()
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.final_result is None
        assert len(step.diagnostics) == 5

    def test_the_reference_jurisdiction_blocks_the_rule(self) -> None:
        step = evaluate_support_anchorage(
            required_development_length_mm=700.0,
            nominal_moment_capacity_nmm=250.0e6,
            ultimate_shear_n=200.0e3,
            support_placement_length_mm=300.0,
            bar_ends_confined_by_support_reaction=False,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        assert step.outcome is EvaluationOutcome.JURISDICTION_BLOCKED
        assert step.final_result is None


# ===========================================================================
# 4. Orchestration wiring and the anchorage_verified flag
# ===========================================================================


class TestOrchestrationWiring:
    def test_without_the_placement_input_the_step_is_absent(self) -> None:
        result = _run(_geometry())
        cr = _recommended_result(result)
        assert cr.support_anchorage_check is None
        assert result.anchorage_verified is None

    def test_a_passing_comparison_sets_anchorage_verified_true(self) -> None:
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )
        cr = _recommended_result(result)
        assert cr.support_anchorage_check is not None
        assert cr.support_anchorage_check.outcome is EvaluationOutcome.PASS
        assert result.anchorage_verified is True
        # The arrangement's own l_d and M_n are the inputs.
        step = cr.support_anchorage_check
        assert step.intermediate_values["required_development_length_mm"] == (
            pytest.approx(cr.ld_check.final_result)
        )
        assert step.intermediate_values["nominal_moment_capacity_nmm"] == (
            pytest.approx(cr.capacity_check.intermediate_values["mn_nmm"])
        )

    def test_a_failing_comparison_sets_anchorage_verified_false(self) -> None:
        result = _run(
            _geometry(),
            vu_n=600.0e3,
            support_anchorage_placement_length_mm=50.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )
        cr = _recommended_result(result)
        assert cr.support_anchorage_check is not None
        assert cr.support_anchorage_check.outcome is EvaluationOutcome.FAIL
        assert result.anchorage_verified is False

    def test_a_failing_comparison_is_a_failure_scope_blocker(self) -> None:
        result = _run(
            _geometry(),
            vu_n=600.0e3,
            support_anchorage_placement_length_mm=50.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )
        blocker = next(
            b
            for b in result.finalization_blockers
            if b.label == "anchorage verification"
        )
        assert blocker.kind.value == "FAILURE"
        assert blocker.scope.value == "DESIGN"
        assert blocker.rule_id == "BG-ANCH-SUPPORT-001"
        assert "FAILED" in blocker.reason

    def test_a_passing_comparison_clears_the_anchorage_blocker(self) -> None:
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )
        labels = {b.label for b in result.finalization_blockers}
        assert "anchorage verification" not in labels

    def test_an_undeclared_confinement_state_blocks_the_comparison(self) -> None:
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_type=SupportContinuationType.SIMPLE,
        )
        cr = _recommended_result(result)
        assert cr.support_anchorage_check is not None
        assert cr.support_anchorage_check.outcome is EvaluationOutcome.INVALID_INPUT
        assert "MISSING_SUPPORT_ANCHORAGE_CONFINEMENT" in _codes(
            cr.support_anchorage_check
        )
        assert result.anchorage_verified is None

    def test_an_unavailable_development_length_blocks_the_comparison(self) -> None:
        """The cause is named, and the caller is not blamed for it."""
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            steel_grade=None,
            support_type=SupportContinuationType.SIMPLE,
        )
        cr = _recommended_result(result)
        step = cr.support_anchorage_check
        assert step is not None
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert "SUPPORT_ANCHORAGE_DEVELOPMENT_LENGTH_UNAVAILABLE" in _codes(step)
        assert result.anchorage_verified is None

    def test_check_mode_never_sets_the_flag(self) -> None:
        """Check mode has no recommended arrangement to certify."""
        result = _run(
            _geometry(tension_rebar_groups=(RebarGroup(18.0, 7),)),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )
        assert result.is_check_mode is True
        assert result.anchorage_verified is None

    def test_the_flag_is_not_set_by_a_computed_development_length(self) -> None:
        """A computable l_d is not proof of anchorage (the core rule)."""
        result = _run(_geometry())
        cr = _recommended_result(result)
        assert cr.ld_check.outcome is EvaluationOutcome.COMPUTED
        assert result.anchorage_verified is None

    def test_the_two_inputs_are_recorded_in_the_input_snapshot(self) -> None:
        """The inputs that can change the verdict are in the audit record."""
        from beamgenius.engine.design_orchestration import InputOrigin

        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.support_anchorage_placement_length_mm == 600.0
        assert snapshot.support_anchorage_bar_ends_confined is False
        assert (
            snapshot.input_origin("support_anchorage_placement_length_mm")
            is InputOrigin.SUPPLIED
        )
        assert (
            snapshot.input_origin("support_anchorage_bar_ends_confined")
            is InputOrigin.SUPPLIED
        )

    def test_an_undeclared_input_is_recorded_as_absent(self) -> None:
        from beamgenius.engine.design_orchestration import InputOrigin

        result = _run(_geometry())
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.support_anchorage_placement_length_mm is None
        assert (
            snapshot.input_origin("support_anchorage_placement_length_mm")
            is InputOrigin.ABSENT
        )


# ===========================================================================
# 5. A FINAL design is reachable — within the declared scope
# ===========================================================================


class TestFinalIsReachableWithinScope:
    """With every input declared and every check passing, FINAL is reachable.

    This is the state change the closure of B1 produces: before 2026-10-23 no
    run could be finalizable because ``anchorage_verified`` was ``None`` on
    every path. The test pins the *reachability* and the reported scope, not a
    claim that the design is complete for every clause.
    """

    def _final_run(self):
        return _run(
            _geometry(),
            mu_nmm=150.0e6,
            vu_n=150.0e3,
            with_shear_arrangement=True,
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )

    def test_the_run_is_finalizable(self) -> None:
        result = self._final_run()
        assert result.anchorage_verified is True
        assert result.finalization_blockers == ()
        assert result.is_finalizable is True

    def test_every_mandatory_check_of_the_recommendation_passed(self) -> None:
        cr = _recommended_result(self._final_run())
        assert cr.is_compliant is True
        assert cr.spacing_check.outcome is EvaluationOutcome.PASS
        assert cr.cover_check.outcome is EvaluationOutcome.PASS
        assert cr.capacity_check.outcome is EvaluationOutcome.PASS
        assert cr.ld_check.outcome is EvaluationOutcome.COMPUTED
        assert cr.support_anchorage_check.outcome is EvaluationOutcome.PASS

    def test_the_report_states_final_and_the_anchorage_scope(self) -> None:
        result = self._final_run()
        payload = build_design_report(result)
        assert payload["is_finalizable"] is True
        assert payload["anchorage_verified"] is True
        assert payload["recommendation_status"]["status"] == "FINAL"
        assert payload["recommendation_status"]["is_provisional"] is False
        joined = "\n".join(payload["limitations"])
        assert "Anchorage WAS verified" in joined
        assert "Clause 9-11-6-3-3 only" in joined
        # The scope limits are stated, not implied.
        assert "hooked anchorage" in joined
        assert "mechanical" in joined

    def test_the_text_report_states_the_verified_comparison(self) -> None:
        text = design_report_text(self._final_run())
        assert "recommendation status: FINAL" in text
        assert "support anchorage: VERIFIED per Clause 9-11-6-3-3" in text
        assert "not hook, mechanical or cutoff anchorage" in text

    def test_the_evidence_record_and_the_run_outcome_are_distinguished(
        self,
    ) -> None:
        """``is_blocked`` describes the record; ``anchorage_verified`` the run.

        Without the run-scoped record a FINAL report would show
        ``is_blocked: true`` next to ``anchorage_verified: true`` and read as a
        contradiction.
        """
        payload = build_design_report(self._final_run())
        evidence = payload["anchorage_evidence"]
        # The evidence record still lists the cases with no defined datum.
        assert evidence["is_blocked"] is True
        assert evidence["blocked_case_count"] >= 1
        # The run-scoped answer is stated next to it, and they are consistent.
        assert evidence["run_outcome"]["anchorage_verified"] is True
        assert "Clause 9-11-6-3-3" in evidence["run_outcome"]["verified_case"]
        assert "does not establish any other anchorage case" in (
            evidence["run_outcome"]["note"]
        )

    def test_the_same_run_without_the_declaration_is_not_final(self) -> None:
        """Negative control: the flag is not reachable by omission."""
        result = _run(
            _geometry(),
            mu_nmm=150.0e6,
            vu_n=150.0e3,
            with_shear_arrangement=True,
        )
        assert result.anchorage_verified is None
        assert result.is_finalizable is False


# ===========================================================================
# 5b. Support-type gate: INTERIOR and missing block the rule
# ===========================================================================


class TestSupportTypeGate:
    """BG-ANCH-SUPPORT-001 applies only to simple supports.

    INTERIOR, missing, or invalid support_type must fail closed: the rule is
    not evaluated, anchorage_verified stays None, and FINAL is blocked.
    """

    def test_interior_support_type_blocks_anchorage_even_with_inputs(self) -> None:
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.INTERIOR,
        )
        cr = _recommended_result(result)
        assert cr.support_anchorage_check is not None
        assert (
            cr.support_anchorage_check.outcome
            is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        )
        assert "SUPPORT_ANCHORAGE_NOT_SIMPLE_SUPPORT" in _codes(
            cr.support_anchorage_check
        )
        assert result.anchorage_verified is None
        assert result.is_finalizable is False
        blocker = next(
            b
            for b in result.finalization_blockers
            if b.label == "anchorage verification"
        )
        assert blocker.kind.value == "BLOCKED"

    def test_missing_support_type_blocks_anchorage_when_inputs_present(self) -> None:
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            # support_type deliberately omitted
        )
        cr = _recommended_result(result)
        assert cr.support_anchorage_check is not None
        assert (
            cr.support_anchorage_check.outcome
            is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        )
        assert "MISSING_SUPPORT_TYPE" in _codes(cr.support_anchorage_check)
        assert result.anchorage_verified is None
        assert result.is_finalizable is False

    def test_simple_support_type_allows_existing_verified_path(self) -> None:
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )
        cr = _recommended_result(result)
        assert cr.support_anchorage_check is not None
        assert cr.support_anchorage_check.outcome is EvaluationOutcome.PASS
        assert result.anchorage_verified is True

    def test_support_type_is_recorded_in_snapshot(self) -> None:
        from beamgenius.engine.design_orchestration import InputOrigin

        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.SIMPLE,
        )
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.support_type is SupportContinuationType.SIMPLE
        assert snapshot.input_origin("support_type") is InputOrigin.SUPPLIED

    def test_interior_support_type_is_recorded_in_snapshot(self) -> None:
        from beamgenius.engine.design_orchestration import InputOrigin

        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.INTERIOR,
        )
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.support_type is SupportContinuationType.INTERIOR
        assert snapshot.input_origin("support_type") is InputOrigin.SUPPLIED

    def test_missing_support_type_is_absent_in_snapshot(self) -> None:
        from beamgenius.engine.design_orchestration import InputOrigin

        result = _run(_geometry())
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.support_type is None
        assert snapshot.input_origin("support_type") is InputOrigin.ABSENT

    def test_report_shows_support_type_for_interior(self) -> None:
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=SupportContinuationType.INTERIOR,
        )
        payload = build_design_report(result)
        assert payload["anchorage_verified"] is None
        assert payload["inputs"]["anchorage"]["support_type"] == "INTERIOR"
        # The limitation text must name the support-type blocker.
        limitations = "\n".join(payload["limitations"])
        assert "support_type is INTERIOR" in limitations

    def test_report_shows_support_type_for_missing(self) -> None:
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
        )
        payload = build_design_report(result)
        assert payload["anchorage_verified"] is None
        assert payload["inputs"]["anchorage"]["support_type"] is None
        limitations = "\n".join(payload["limitations"])
        assert "support_type was not declared" in limitations

    def test_no_unsupported_support_condition_can_reach_final(self) -> None:
        """Exhaustive: every non-SIMPLE support_type blocks finalization."""
        for support_type in (SupportContinuationType.INTERIOR, None):
            result = _run(
                _geometry(),
                mu_nmm=150.0e6,
                vu_n=150.0e3,
                with_shear_arrangement=True,
                support_anchorage_placement_length_mm=600.0,
                support_anchorage_bar_ends_confined=False,
                support_type=support_type,  # type: ignore[arg-type]
            )
            assert result.is_finalizable is False, support_type
            assert result.anchorage_verified is None, support_type
            assert any(
                b.label == "anchorage verification"
                for b in result.finalization_blockers
            ), support_type

    @pytest.mark.parametrize(
        "bad_value", ["GARBAGE", "simple", 42, object()]
    )
    def test_an_invalid_non_null_support_type_is_blocked(
        self, bad_value: object
    ) -> None:
        """An invalid non-null support_type fails closed with an explicit
        blocked step: it is never assumed to be SIMPLE, never crashes, and
        never reaches anchorage_verified=True or is_finalizable=True."""
        result = _run(
            _geometry(),
            mu_nmm=150.0e6,
            vu_n=150.0e3,
            with_shear_arrangement=True,
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type=bad_value,  # type: ignore[arg-type]
        )
        cr = _recommended_result(result)
        step = cr.support_anchorage_check
        assert step is not None
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert "INVALID_SUPPORT_TYPE" in _codes(step)
        assert result.anchorage_verified is None
        assert result.is_finalizable is False
        assert any(
            b.label == "anchorage verification"
            for b in result.finalization_blockers
        )

    def test_an_invalid_support_type_is_rendered_safely_in_the_report(
        self,
    ) -> None:
        """The report projects the invalid value verbatim instead of crashing
        or coercing it to a valid classification."""
        result = _run(
            _geometry(),
            support_anchorage_placement_length_mm=600.0,
            support_anchorage_bar_ends_confined=False,
            support_type="GARBAGE",  # type: ignore[arg-type]
        )
        payload = build_design_report(result)
        assert payload["anchorage_verified"] is None
        assert payload["inputs"]["anchorage"]["support_type"] == "GARBAGE"
        limitations = "\n".join(payload["limitations"])
        assert "support_type is invalid" in limitations
        # The text report is produced without error.
        assert design_report_text(result)


# ===========================================================================
# 6. The engineering core is untouched
# ===========================================================================


class TestTheEngineeringCoreIsUntouched:
    def test_the_policy_identifier_is_unchanged(self) -> None:
        from beamgenius.engine.design_orchestration import (
            CANDIDATE_SELECTION_POLICY_ID,
        )

        assert CANDIDATE_SELECTION_POLICY_ID == "BG-PROJ-SEL-001"

    def test_the_mixed_search_is_still_opt_in(self) -> None:
        signature = inspect.signature(run_design_orchestration)
        assert signature.parameters["allow_mixed_two_sizes"].default is False

    def test_the_new_inputs_default_to_absent(self) -> None:
        signature = inspect.signature(run_design_orchestration)
        assert (
            signature.parameters["support_anchorage_placement_length_mm"].default
            is None
        )
        assert (
            signature.parameters["support_anchorage_bar_ends_confined"].default
            is None
        )

    def test_example_5_5_default_recommendation_is_unchanged(self) -> None:
        result = _run(_geometry())
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "7Φ18"

    def test_example_5_6_default_recommendation_is_unchanged(self) -> None:
        result = run_design_orchestration(
            BeamGeometry(
                bw_mm=350.0,
                h_mm=600.0,
                d_effective_mm=535.0,
                clear_cover_mm=COVER_MM,
                stirrup_diameter_mm=10.0,
                is_bundled=False,
            ),
            ConcreteMaterial(fc_prime_mpa=28.0),
            RebarMaterial(fy_mpa=350.0),
            mu_nmm=401.6e6,
            aggregate_size_mm=20.0,
            steel_grade=SteelGradeClass.S350,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
            top_bar_placement=False,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        )
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "4Φ30"

    def test_the_rule_is_verified_and_executable_in_the_registry(self) -> None:
        from beamgenius.registry.catalog import require_rule

        rule = require_rule("BG-ANCH-SUPPORT-001")
        assert rule.status.name == "VERIFIED"
        assert rule.execution_allowed is True
        assert rule.pdf_page == 225
        assert rule.printed_page == 205
        assert "errata" in rule.clause_or_equation.lower()
        assert "9-11-6-3-3" in rule.clause_or_equation
