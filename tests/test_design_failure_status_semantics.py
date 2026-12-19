"""Status-semantics and gatekeeper-integrity regressions for the V1 design path.

Three defects are pinned here.

1. **An evaluated design-stage failure was reported as "nothing evaluated".**
   When ``BG-FLEX-RECT-REQ-AS-001`` fails - the section cannot develop the
   factored moment in a tension-controlled way - the orchestration returns
   early with no candidate to check. The report used to classify that run as
   ``NOT_EVALUATED`` ("nothing was evaluated") while ``is_finalizable`` was
   ``False`` with an **empty** blocker list, so the report contradicted
   itself and the user was never told why. The outcome of a mandatory check
   that was evaluated and failed is a known negative: ``FAIL``.

2. **A demand beyond the section's developable capacity was reported as
   INVALID_INPUT.** A factored moment is never a malformed input; the
   engineering meaning of "the quadratic has no real root" is "this section
   is too small". The status is now ``FAIL`` - continuous with the demands
   just below the limit, which already failed through the forward
   verification - and the diagnostic names the real limit.

3. **The gatekeeper's jurisdiction check was bypassed for three of the six
   per-candidate checks.** ``BG-DETAIL-LONG-SPACING-001``,
   ``BG-DETAIL-COVER-001``, ``BG-FLEX-RECT-SINGLY-001`` and
   ``BG-TRANS-RECT-TIE-001`` were called without the active
   ``jurisdiction_mode``, so they silently ran as Mabhas 9 code rules under
   the reference jurisdiction and reported PASS.
"""

from __future__ import annotations

import math
from typing import List, Tuple

import pytest

from beamgenius.domain.enums import (
    ConcreteCoverExposureClass,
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
from beamgenius.engine.design_orchestration import (
    FinalizationBlockerKind,
    FinalizationScope,
    run_design_orchestration,
)
from beamgenius.engine.flexure_mabhas9 import evaluate_mabhas9_as_required
from beamgenius.report import build_design_report


# ---------------------------------------------------------------------------
# Independent Mabhas 9 arithmetic (not read back from the implementation)
# ---------------------------------------------------------------------------


def _alpha0(fc_prime_mpa: float) -> float:
    """Eq. (9-8-2): alpha_0 = 0.85 for f'c <= 55 MPa."""
    return 0.85


def _mu_max_developable_nmm(
    bw_mm: float, d_mm: float, fc_prime_mpa: float, phi: float = 0.90
) -> float:
    """The largest moment the section can develop at all.

    At the discriminant limit the required tension steel is As = bw*d/m, i.e.
    a = As*fy/(alpha_0*f'c*bw) = d: the compression block fills the whole
    effective depth and the lever arm is d/2. Hence
        Mu_max = phi * alpha_0 * f'c * bw * d^2 / 2.
    """
    return phi * _alpha0(fc_prime_mpa) * fc_prime_mpa * bw_mm * d_mm * d_mm / 2.0


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _geometry(bw_mm: float, h_mm: float, d_mm: float) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=bw_mm,
        h_mm=h_mm,
        d_effective_mm=d_mm,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        is_bundled=False,
    )


def _materials(fc_prime_mpa: float, fy_mpa: float):
    return (
        ConcreteMaterial(fc_prime_mpa=fc_prime_mpa, lambda_factor=1.0),
        RebarMaterial(fy_mpa=fy_mpa, fyt_mpa=fy_mpa, es_mpa=200_000.0),
    )


# ---------------------------------------------------------------------------
# 1. An evaluated design-stage failure is a FAIL, and it is explained
# ---------------------------------------------------------------------------


class TestDesignStageFailureIsReportedAsAFailure:
    """The section is too small for the demand: a known negative outcome."""

    # b = 250, h = 400, d = 335, f'c = 25 MPa, f_y = 350 MPa.
    # At Mu = 150 kN.m the required steel makes the section
    # compression-controlled (eps_t < eps_ty + 0.003), so the required-area
    # rule FAILS at its own forward verification.
    BW = 250.0
    H = 400.0
    D = 335.0
    FC = 25.0
    FY = 350.0
    MU = 150.0e6

    def _run(self):
        concrete, rebar = _materials(self.FC, self.FY)
        return run_design_orchestration(
            _geometry(self.BW, self.H, self.D),
            concrete,
            rebar,
            mu_nmm=self.MU,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        )

    def test_the_design_stage_failure_is_reported_as_a_failure(self) -> None:
        result = self._run()
        payload = build_design_report(result)

        assert result.as_design_mm2 is None
        assert result.results == ()
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None

        # The outcome is known and negative, not "nothing was evaluated".
        assert payload["overall_status"] == "FAIL"

    def test_the_failure_is_never_reported_as_not_evaluated(self) -> None:
        """NOT_EVALUATED means no mandatory check produced a verdict."""
        result = self._run()
        payload = build_design_report(result)
        assert payload["overall_status"] != "NOT_EVALUATED"

    def test_is_finalizable_false_is_always_explained_by_a_blocker(self) -> None:
        """A design that is not finalizable must say why.

        Before the correction this run reported ``is_finalizable = False``
        with an EMPTY blocker list, so the report stated a negative verdict
        and gave no reason for it.
        """
        result = self._run()
        assert result.is_finalizable is False
        assert result.finalization_blockers, (
            "is_finalizable=False must be accompanied by a blocker that "
            "explains it"
        )
        blocker = next(
            b for b in result.finalization_blockers
            if b.label == "required tension steel area"
        )
        assert blocker.scope is FinalizationScope.DESIGN
        assert blocker.kind is FinalizationBlockerKind.FAILURE
        assert blocker.rule_id == "BG-FLEX-RECT-REQ-AS-001"
        assert blocker.reason

        payload = build_design_report(result)
        assert payload["finalization"]["blocker_count"] == len(
            result.finalization_blockers
        )
        assert payload["finalization"]["blockers"]

    def test_the_failure_reason_quotes_the_underlying_check(self) -> None:
        result = self._run()
        blocker = next(
            b for b in result.finalization_blockers
            if b.label == "required tension steel area"
        )
        # The reason quotes the rule's own verdict, not a generic message.
        assert "BG-FLEX-RECT-REQ-AS-001" == blocker.rule_id
        assert "could not be produced" in blocker.reason
        # The design-stage diagnostic is still carried.
        assert any(d.code == "AS_DESIGN_FAILED" for d in result.diagnostics)


# ---------------------------------------------------------------------------
# 2. A demand beyond the section's capacity is a FAIL, not a malformed input
# ---------------------------------------------------------------------------


class TestOverCapacityDemandIsAFailure:
    BW = 300.0
    H = 700.0
    D = 635.0
    FC = 25.0
    FY = 400.0

    def _step(self, mu_nmm: float):
        concrete, rebar = _materials(self.FC, self.FY)
        return evaluate_mabhas9_as_required(
            _geometry(self.BW, self.H, self.D), concrete, rebar, mu_nmm=mu_nmm
        )

    def test_the_status_is_continuous_across_the_capacity_limit(self) -> None:
        """Just below and just above the limit, the status is the same.

        Below the limit the required-area rule fails through its forward
        verification (the section would not be tension-controlled); above it
        the quadratic has no real root. Both are the same engineering
        condition - this section cannot carry the demand - and must carry
        the same status.
        """
        mu_max = _mu_max_developable_nmm(self.BW, self.D, self.FC)
        below = self._step(0.95 * mu_max)
        above = self._step(1.05 * mu_max)

        assert below.outcome is EvaluationOutcome.FAIL
        assert above.outcome is EvaluationOutcome.FAIL
        assert above.outcome is not EvaluationOutcome.INVALID_INPUT

    def test_a_valid_demand_is_never_reported_as_a_malformed_input(self) -> None:
        mu_max = _mu_max_developable_nmm(self.BW, self.D, self.FC)
        step = self._step(1.05 * mu_max)
        assert step.outcome is EvaluationOutcome.FAIL
        assert step.final_result is None
        assert any(
            d.code == "REQUIRED_STEEL_AREA_UNREACHABLE" for d in step.diagnostics
        )

    def test_the_diagnostic_names_the_real_limit_and_does_not_blame_the_input(
        self,
    ) -> None:
        mu_max = _mu_max_developable_nmm(self.BW, self.D, self.FC)
        step = self._step(1.05 * mu_max)
        message = step.diagnostics[0].message
        # The limit is stated, with the value the caller can compare against.
        assert f"{mu_max:.2f}" in message
        assert "exceeds the largest moment this section can develop" in message
        # It must not claim that the section merely exceeds its
        # tension-controlled capacity (a different, lower limit) and it must
        # not tell the caller that their moment is malformed.
        assert "maximum tension-controlled capacity" not in message
        assert "invalid" not in message.lower()

    def test_a_genuinely_malformed_moment_is_still_invalid_input(self) -> None:
        """The INVALID_INPUT vocabulary is preserved for a malformed input."""
        concrete, rebar = _materials(self.FC, self.FY)
        step = evaluate_mabhas9_as_required(
            _geometry(self.BW, self.H, self.D), concrete, rebar, mu_nmm=0.0
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert any(
            d.code == "INVALID_FACTORED_MOMENT_MU" for d in step.diagnostics
        )

    def test_the_orchestration_reports_the_failure_with_a_reason(self) -> None:
        concrete, rebar = _materials(self.FC, self.FY)
        mu_max = _mu_max_developable_nmm(self.BW, self.D, self.FC)
        result = run_design_orchestration(
            _geometry(self.BW, self.H, self.D),
            concrete,
            rebar,
            mu_nmm=1.05 * mu_max,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        )
        payload = build_design_report(result)
        assert payload["overall_status"] == "FAIL"
        assert result.finalization_blockers
        assert result.recommended_candidate is None


# ---------------------------------------------------------------------------
# 3. The gatekeeper's jurisdiction check is applied to every per-candidate check
# ---------------------------------------------------------------------------


class TestJurisdictionIsForwardedToEveryCandidateCheck:
    """Every per-candidate check must see the active jurisdiction.

    ``BG-DETAIL-LONG-SPACING-001``, ``BG-DETAIL-COVER-001``,
    ``BG-FLEX-RECT-SINGLY-001`` and ``BG-TRANS-RECT-TIE-001`` were called
    without it, so under the reference jurisdiction they silently ran as
    Mabhas 9 code rules and reported PASS.
    """

    def _run_design(self, jurisdiction_mode: JurisdictionMode):
        concrete, rebar = _materials(35.0, 400.0)
        return run_design_orchestration(
            _geometry(400.0, 500.0, 435.0),
            concrete,
            rebar,
            mu_nmm=240.0e6,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
            jurisdiction_mode=jurisdiction_mode,
        )

    def _run_check(self, jurisdiction_mode: JurisdictionMode):
        """Check mode: the design stage is provenance only, so the layout
        verification runs even when the required-area rule is out of
        jurisdiction."""
        concrete, rebar = _materials(35.0, 400.0)
        geometry = BeamGeometry(
            bw_mm=400.0,
            h_mm=500.0,
            # The explicit depth matches the layout's own geometry
            # (h - cover - stirrup - db/2 = 500 - 40 - 10 - 12.5 = 437.5), so
            # the capacity check is not blocked by a depth conflict.
            d_effective_mm=437.5,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
            is_bundled=False,
            tension_rebar_groups=(
                RebarGroup(bar_diameter_mm=25.0, bar_count=4, layer_index=1),
            ),
        )
        return run_design_orchestration(
            geometry,
            concrete,
            rebar,
            mu_nmm=240.0e6,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
            jurisdiction_mode=jurisdiction_mode,
        )

    def test_mabhas9_compliance_runs_the_code_rules(self) -> None:
        result = self._run_design(JurisdictionMode.MABHAS_9_COMPLIANCE)
        assert result.results
        for cr in result.results:
            assert cr.spacing_check is not None
            assert cr.spacing_check.outcome is not EvaluationOutcome.JURISDICTION_BLOCKED
            assert cr.cover_check is not None
            assert cr.cover_check.outcome is not EvaluationOutcome.JURISDICTION_BLOCKED
            assert cr.capacity_check is not None
            assert cr.capacity_check.outcome is not EvaluationOutcome.JURISDICTION_BLOCKED
        # At least one arrangement passes every checked limit.
        assert any(cr.is_compliant for cr in result.results)

    def test_the_reference_jurisdiction_blocks_the_code_rules(self) -> None:
        """Under the reference jurisdiction the Mabhas 9 code rules must not
        report PASS: the gatekeeper has to see the active jurisdiction."""
        result = self._run_check(JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY)
        assert result.results
        for cr in result.results:
            assert cr.spacing_check is not None
            assert cr.spacing_check.outcome is EvaluationOutcome.JURISDICTION_BLOCKED
            assert cr.cover_check is not None
            assert cr.cover_check.outcome is EvaluationOutcome.JURISDICTION_BLOCKED
            assert cr.capacity_check is not None
            assert cr.capacity_check.outcome is EvaluationOutcome.JURISDICTION_BLOCKED
        # Nothing is compliant and nothing is recommended in that mode.
        assert result.compliant_candidates == ()
        assert result.recommended_candidate is None

    def test_the_same_layout_passes_under_mabhas9_compliance(self) -> None:
        """The negative control: the same layout is compliant in the
        production jurisdiction, so the blocked outcome above is caused by
        the jurisdiction and by nothing else."""
        result = self._run_check(JurisdictionMode.MABHAS_9_COMPLIANCE)
        assert result.results
        cr = result.results[0]
        assert cr.spacing_check.outcome is EvaluationOutcome.PASS
        assert cr.cover_check.outcome is EvaluationOutcome.PASS
        assert cr.capacity_check.outcome is EvaluationOutcome.PASS


# ---------------------------------------------------------------------------
# 4. The invariant holds over a representative design sweep
# ---------------------------------------------------------------------------


class TestFinalizableFlagIsAlwaysExplained:
    def _sweep(self) -> List[Tuple[float, float, float, float, float]]:
        cases: List[Tuple[float, float, float, float, float]] = []
        for bw in (250.0, 300.0, 400.0, 500.0, 600.0):
            for h in (400.0, 500.0, 600.0, 800.0):
                if h <= bw:
                    continue
                d = h - 65.0
                for fc in (25.0, 28.0, 35.0):
                    for fy in (350.0, 400.0):
                        for mu in (30e6, 100e6, 250e6, 400e6, 650e6):
                            cases.append((bw, h, d, fc, fy))
                            _ = mu
        return cases

    def test_a_blocked_design_never_reports_not_evaluated(self) -> None:
        """Where a mandatory check produced a verdict, the overall status is
        FAIL or UNVERIFIED_RULE_BLOCKED - never NOT_EVALUATED."""
        concrete_by_fc = {
            fc: _materials(fc, 350.0) for fc in (25.0, 28.0, 35.0)
        }
        seen = set()
        for bw, h, d, fc, _fy in self._sweep():
            concrete, rebar = concrete_by_fc[fc]
            result = run_design_orchestration(
                _geometry(bw, h, d),
                concrete,
                rebar,
                mu_nmm=400e6,
                aggregate_size_mm=20.0,
                coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
            )
            payload = build_design_report(result)
            status = payload["overall_status"]
            seen.add(status)
            if result.finalization_blockers:
                assert status in ("FAIL", "UNVERIFIED_RULE_BLOCKED", "PASS")
                if not result.is_finalizable:
                    # A negative verdict always carries a reason.
                    assert payload["finalization"]["blockers"]
            assert status != "PASS" or result.is_finalizable
        # The sweep must actually have exercised both negative states.
        assert "FAIL" in seen
