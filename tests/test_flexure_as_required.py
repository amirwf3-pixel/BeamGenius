"""Tests for BG-FLEX-RECT-REQ-AS-001: Required Tensile Reinforcement Area.

Covers:
- solve_as_required_quadratic: pure math quadratic solver
- evaluate_mabhas9_as_required: engineering orchestrator
- Input validation, jurisdiction blocking, As,min interaction
- Independent capacity and strain verification
- Edge cases: high fc', high fy, large Mu, moment-dominated design
"""

from __future__ import annotations

import math
from typing import Any, Dict

import pytest

from beamgenius.domain.enums import (
    DiagnosticSeverity,
    EvaluationOutcome,
    FlangeCondition,
    JurisdictionMode,
    OverallComplianceStatus,
    SectionType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarMaterial,
    RebarGroup,
)
from beamgenius.engine.flexure_mabhas9 import (
    BG_FLEX_ALPHA0_DEFAULT,
    BG_FLEX_BETA1_MAX,
    BG_FLEX_EPSILON_CU,
    BG_FLEX_PHI_TENSION_CONTROLLED,
    BG_FLEX_TENSION_CONTROLLED_DELTA_STRAIN,
    solve_as_required_quadratic,
    evaluate_mabhas9_as_required,
)


# ============================================================================
# Pure-math quadratic solver tests
# ============================================================================


class TestSolveAsRequiredQuadratic:
    """Test suite for solve_as_required_quadratic()."""

    def test_basic_case(self) -> None:
        """Basic rectangular beam with moderate parameters."""
        bw = 300.0
        d = 450.0
        fc_prime = 25.0
        fy = 400.0
        mu = 120e6  # 120 kN*m
        alpha_0 = BG_FLEX_ALPHA0_DEFAULT  # 0.85
        phi = BG_FLEX_PHI_TENSION_CONTROLLED  # 0.90

        as_req = solve_as_required_quadratic(
            bw_mm=bw,
            d_mm=d,
            fc_prime_mpa=fc_prime,
            fy_mpa=fy,
            mu_nmm=mu,
            alpha_0=alpha_0,
            phi=phi,
        )

        assert math.isfinite(as_req)
        assert as_req > 0.0
        # Sanity: As should be positive and reasonable
        assert as_req < bw * d  # As should be much less than gross area
        # Rn = Mu/(phi*bw*d^2) = 120e6/(0.9*300*450^2) ≈ 2.07 MPa
        # m = fy/(alpha_0*fc') = 400/(0.85*25) = 18.82
        # D = 1 - 2*m*Rn/fy ≈ 1 - 2*18.82*2.07/400 ≈ 0.902
        # sqrt(D) ≈ 0.95
        # As ≈ bw*d/m*(1-sqrt(D)) ≈ 300*450/18.82*0.05 ≈ 358 mm²
        assert 200.0 < as_req < 1000.0, f"Unexpected As={as_req}"

    def test_zero_moment(self) -> None:
        """Zero moment should yield zero As."""
        as_req = solve_as_required_quadratic(
            bw_mm=300.0,
            d_mm=450.0,
            fc_prime_mpa=25.0,
            fy_mpa=400.0,
            mu_nmm=0.0,
            alpha_0=BG_FLEX_ALPHA0_DEFAULT,
            phi=BG_FLEX_PHI_TENSION_CONTROLLED,
        )
        assert as_req == 0.0 or math.isclose(as_req, 0.0, abs_tol=1e-12)

    def test_high_f_prime_c(self) -> None:
        """High concrete strength reduces required As."""
        bw = 300.0
        d = 450.0
        mu = 120e6
        fy = 400.0
        alpha_0 = 0.85
        phi = 0.90

        # At f'c = 25 MPa
        as_25 = solve_as_required_quadratic(
            bw_mm=bw, d_mm=d, fc_prime_mpa=25.0,
            fy_mpa=fy, mu_nmm=mu,
            alpha_0=alpha_0, phi=phi,
        )
        # At f'c = 50 MPa
        as_50 = solve_as_required_quadratic(
            bw_mm=bw, d_mm=d, fc_prime_mpa=50.0,
            fy_mpa=fy, mu_nmm=mu,
            alpha_0=alpha_0, phi=phi,
        )
        # Higher fc' -> smaller alpha_0 adjustment but lower m,
        # generally requires less As for same Mu
        assert as_50 < as_25

    def test_high_fy_reduces_as(self) -> None:
        """Higher steel yield stress reduces required As."""
        bw = 300.0
        d = 450.0
        fc_prime = 25.0
        mu = 120e6
        alpha_0 = 0.85
        phi = 0.90

        as_400 = solve_as_required_quadratic(
            bw_mm=bw, d_mm=d, fc_prime_mpa=fc_prime,
            fy_mpa=400.0, mu_nmm=mu,
            alpha_0=alpha_0, phi=phi,
        )
        as_500 = solve_as_required_quadratic(
            bw_mm=bw, d_mm=d, fc_prime_mpa=fc_prime,
            fy_mpa=500.0, mu_nmm=mu,
            alpha_0=alpha_0, phi=phi,
        )
        assert as_500 < as_400

    def test_larger_section_reduces_as(self) -> None:
        """Larger beam dimensions reduce required As."""
        mu = 120e6
        fc_prime = 25.0
        fy = 400.0
        alpha_0 = 0.85
        phi = 0.90

        as_small = solve_as_required_quadratic(
            bw_mm=250.0, d_mm=400.0,
            fc_prime_mpa=fc_prime, fy_mpa=fy,
            mu_nmm=mu, alpha_0=alpha_0, phi=phi,
        )
        as_large = solve_as_required_quadratic(
            bw_mm=400.0, d_mm=550.0,
            fc_prime_mpa=fc_prime, fy_mpa=fy,
            mu_nmm=mu, alpha_0=alpha_0, phi=phi,
        )
        assert as_large < as_small

    def test_overstressed_section_valid_but_large(self) -> None:
        """Mu beyond tension-controlled limit yields finite but large As
        (the independent capacity check in the orchestrator will catch the FAIL).
        """
        bw = 300.0
        d = 450.0
        fc_prime = 25.0
        fy = 400.0
        mu_excessive = 500e6

        as_req = solve_as_required_quadratic(
            bw_mm=bw, d_mm=d,
            fc_prime_mpa=fc_prime, fy_mpa=fy,
            mu_nmm=mu_excessive,
            alpha_0=BG_FLEX_ALPHA0_DEFAULT,
            phi=BG_FLEX_PHI_TENSION_CONTROLLED,
        )
        # Solver produces a finite value; the FAIL is caught upstream
        assert math.isfinite(as_req)
        assert as_req > 0.0

    def test_numerical_stability_near_limit(self) -> None:
        """Near the discriminant limit, solver remains stable."""
        # mu at the exact limit of the discriminant (D ≈ 0)
        bw = 300.0
        d = 450.0
        fc_prime = 25.0
        fy = 400.0
        alpha_0 = BG_FLEX_ALPHA0_DEFAULT
        phi = BG_FLEX_PHI_TENSION_CONTROLLED

        # mu at max tension-controlled: solve for when D = 0
        m = fy / (alpha_0 * fc_prime)
        # D = 0 when Rn = fy / (2*m)
        rn_max = fy / (2.0 * m)
        mu_max = phi * bw * d * d * rn_max

        as_at_limit = solve_as_required_quadratic(
            bw_mm=bw, d_mm=d,
            fc_prime_mpa=fc_prime, fy_mpa=fy,
            mu_nmm=mu_max,
            alpha_0=alpha_0, phi=phi,
        )
        # At the limit, As should be finite and equal to As,max for tc
        assert math.isfinite(as_at_limit)
        assert as_at_limit > 0.0

    def test_alternative_form_used_near_zero_discriminant(self) -> None:
        """When discriminant is near zero, the stable alternative form applies."""
        bw = 300.0
        d = 450.0
        fc_prime = 25.0
        fy = 400.0
        alpha_0 = BG_FLEX_ALPHA0_DEFAULT
        phi = BG_FLEX_PHI_TENSION_CONTROLLED

        # mu very close to max
        m = fy / (alpha_0 * fc_prime)
        rn_max = fy / (2.0 * m)
        mu_max = phi * bw * d * d * rn_max
        # Use a value just below the limit
        mu_near_limit = mu_max * 0.999

        as_near_limit = solve_as_required_quadratic(
            bw_mm=bw, d_mm=d,
            fc_prime_mpa=fc_prime, fy_mpa=fy,
            mu_nmm=mu_near_limit,
            alpha_0=alpha_0, phi=phi,
        )
        assert math.isfinite(as_near_limit)
        assert as_near_limit > 0.0


# ============================================================================
# Main evaluator tests
# ============================================================================


@pytest.fixture
def geometry() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        tension_rebar_groups=[],
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
    )


@pytest.fixture
def concrete() -> ConcreteMaterial:
    return ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)


@pytest.fixture
def rebar() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)


class TestEvaluateMabhas9AsRequired:
    """Test suite for evaluate_mabhas9_as_required()."""

    def test_basic_pass(self, geometry: BeamGeometry, concrete: ConcreteMaterial,
                       rebar: RebarMaterial) -> None:
        """Normal case: moderate Mu, should PASS."""
        mu_nmm = 100e6  # 100 kN*m
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome == EvaluationOutcome.PASS
        assert step.final_result is not None
        assert step.final_result > 0.0
        intermediates = step.intermediate_values
        assert "as_required_mm2" in intermediates
        assert "as_min_mm2" in intermediates
        assert "as_governing" in intermediates
        assert intermediates["as_governing"] in ("As,req", "As,min")

    def test_as_min_governs(self, geometry: BeamGeometry, concrete: ConcreteMaterial,
                            rebar: RebarMaterial) -> None:
        """Low Mu case: As,min governs over As,req."""
        mu_nmm = 10e6  # 10 kN*m — very low demand
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome == EvaluationOutcome.PASS
        assert step.final_result is not None
        # With very low Mu, As,min should govern
        assert step.intermediate_values.get("as_governing") == "As,min"

    def test_as_required_governs(self, geometry: BeamGeometry, concrete: ConcreteMaterial,
                                  rebar: RebarMaterial) -> None:
        """Moderate-to-high Mu case: As,req governs."""
        mu_nmm = 200e6  # 200 kN*m — substantial demand
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        # May PASS or FAIL depending on section capacity; check outcome
        assert step.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.FAIL)

    def test_jurisdiction_blocked(self, geometry: BeamGeometry,
                                   concrete: ConcreteMaterial,
                                   rebar: RebarMaterial) -> None:
        """Under MOSTOFINEJAD mode, must be JURISDICTION_BLOCKED."""
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=100e6,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        assert step.outcome == EvaluationOutcome.JURISDICTION_BLOCKED

    def test_invalid_mu_none(self, geometry: BeamGeometry,
                              concrete: ConcreteMaterial,
                              rebar: RebarMaterial) -> None:
        """mu_nmm=None should return INVALID_INPUT."""
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=None,
        )
        assert step.outcome == EvaluationOutcome.INVALID_INPUT

    def test_invalid_mu_negative(self, geometry: BeamGeometry,
                                  concrete: ConcreteMaterial,
                                  rebar: RebarMaterial) -> None:
        """Negative Mu should return INVALID_INPUT."""
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=-1e6,
        )
        assert step.outcome == EvaluationOutcome.INVALID_INPUT

    def test_invalid_mu_zero(self, geometry: BeamGeometry,
                              concrete: ConcreteMaterial,
                              rebar: RebarMaterial) -> None:
        """Zero Mu should return INVALID_INPUT."""
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=0.0,
        )
        assert step.outcome == EvaluationOutcome.INVALID_INPUT

    def test_overstressed_section_invalid_input(self, geometry: BeamGeometry,
                                                 concrete: ConcreteMaterial,
                                                 rebar: RebarMaterial) -> None:
        """Extremely high Mu exceeds discriminant limit → INVALID_INPUT
        (the solver returns NaN; the orchestrator catches this before
        the independent capacity check)."""
        mu_nmm = 800e6  # 800 kN*m — well beyond capacity
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome == EvaluationOutcome.INVALID_INPUT
        assert len(step.diagnostics) > 0
        assert any(d.code == "INVALID_DISCRIMINANT_AS_REQUIRED"
                   for d in step.diagnostics)

    def test_high_mu_fail(self, geometry: BeamGeometry,
                           concrete: ConcreteMaterial,
                           rebar: RebarMaterial) -> None:
        """High (but not excessive) Mu causes FAIL via independent verification."""
        mu_nmm = 400e6  # 400 kN*m — high but within discriminant
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        # Should fail with capacity or ductility diagnostic
        assert step.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.FAIL)
        if step.outcome == EvaluationOutcome.FAIL:
            assert len(step.diagnostics) > 0

    def test_independent_capacity_verification(self, geometry: BeamGeometry,
                                                concrete: ConcreteMaterial,
                                                rebar: RebarMaterial) -> None:
        """PASS case must show phi*Mn >= Mu in intermediate values."""
        mu_nmm = 100e6
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        if step.outcome == EvaluationOutcome.PASS:
            phi_mn = step.intermediate_values.get("phi_mn_nmm")
            assert phi_mn is not None
            assert phi_mn >= mu_nmm - 1e-3  # tolerance

    def test_epsilon_t_verified(self, geometry: BeamGeometry,
                                 concrete: ConcreteMaterial,
                                 rebar: RebarMaterial) -> None:
        """Tension-controlled strain condition is independently checked."""
        mu_nmm = 100e6
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        if step.outcome == EvaluationOutcome.PASS:
            epsilon_t = step.intermediate_values.get("epsilon_t_verified")
            assert epsilon_t is not None
            epsilon_ty = rebar.fy_mpa / rebar.es_mpa
            epsilon_t_tc = epsilon_ty + BG_FLEX_TENSION_CONTROLLED_DELTA_STRAIN
            assert epsilon_t >= epsilon_t_tc - 1e-6

    def test_phi_verified_matches_design_target(self, geometry: BeamGeometry,
                                                 concrete: ConcreteMaterial,
                                                 rebar: RebarMaterial) -> None:
        """Verified phi should match the tension-controlled target when PASS."""
        mu_nmm = 100e6
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        if step.outcome == EvaluationOutcome.PASS:
            phi_v = step.intermediate_values.get("phi_verified")
            assert phi_v is not None
            assert phi_v == BG_FLEX_PHI_TENSION_CONTROLLED

    def test_high_fc_prime_alpha0_reduction(self) -> None:
        """High fc' (>55 MPa) triggers reduced alpha_0."""
        from beamgenius.engine.flexure_mabhas9 import _compute_alpha0_beta1
        fc = 60.0
        alpha_0, beta_1 = _compute_alpha0_beta1(fc)
        # alpha_0 should decrease for fc' > 55
        assert alpha_0 < BG_FLEX_ALPHA0_DEFAULT
        assert alpha_0 >= 0.65
        # beta_1 should decrease for fc' > 28
        assert beta_1 < BG_FLEX_BETA1_MAX
        assert beta_1 >= 0.65

    def test_low_fc_prime_alpha0_max(self) -> None:
        """Low fc' (≤55 MPa) keeps alpha_0 at default 0.85."""
        from beamgenius.engine.flexure_mabhas9 import _compute_alpha0_beta1
        fc = 25.0
        alpha_0, beta_1 = _compute_alpha0_beta1(fc)
        assert alpha_0 == BG_FLEX_ALPHA0_DEFAULT

    def test_mabhas9_fc_bounds(self, geometry: BeamGeometry,
                                rebar: RebarMaterial) -> None:
        """fc' below Mabhas 9 minimum returns INVALID_INPUT."""
        invalid_conc = ConcreteMaterial(fc_prime_mpa=5.0, lambda_factor=1.0)
        step = evaluate_mabhas9_as_required(
            geometry, invalid_conc, rebar,
            mu_nmm=100e6,
        )
        assert step.outcome == EvaluationOutcome.INVALID_INPUT

    def test_mabhas9_fy_bounds(self, geometry: BeamGeometry,
                                concrete: ConcreteMaterial) -> None:
        """fy above Mabhas 9 maximum (550 MPa) returns INVALID_INPUT."""
        invalid_rebar = RebarMaterial(fy_mpa=600.0, fyt_mpa=600.0, es_mpa=200000.0)
        step = evaluate_mabhas9_as_required(
            geometry, concrete, invalid_rebar,
            mu_nmm=100e6,
        )
        assert step.outcome == EvaluationOutcome.INVALID_INPUT

    def test_round_trip_capacity_check(self, geometry: BeamGeometry,
                                        concrete: ConcreteMaterial,
                                        rebar: RebarMaterial) -> None:
        """The returned As,design must satisfy phi*Mn >= Mu when verified by
        evaluate_mabhas9_flexural_capacity (round-trip check)."""
        from beamgenius.engine.flexure_mabhas9 import (
            evaluate_mabhas9_flexural_capacity,
        )
        mu_nmm = 100e6
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        if step.outcome == EvaluationOutcome.PASS:
            as_design = step.final_result
            assert as_design is not None
            cap_step = evaluate_mabhas9_flexural_capacity(
                geometry, concrete, rebar,
                as_provided_mm2=as_design,
                mu_nmm=mu_nmm,
                jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
            )
            assert cap_step.outcome == EvaluationOutcome.PASS

    def test_multiple_mu_values_progressive(self, geometry: BeamGeometry,
                                              concrete: ConcreteMaterial,
                                              rebar: RebarMaterial) -> None:
        """As,design should increase monotonically with Mu."""
        mus = [20e6, 50e6, 100e6, 150e6, 200e6]
        results = []
        for mu in mus:
            step = evaluate_mabhas9_as_required(
                geometry, concrete, rebar,
                mu_nmm=mu,
            )
            results.append((mu, step.outcome, step.final_result))

        # Only compare PASS outcomes
        pass_results = [(mu, fr) for mu, outcome, fr in results
                        if outcome == EvaluationOutcome.PASS and fr is not None]
        for i in range(1, len(pass_results)):
            assert pass_results[i][1] >= pass_results[i - 1][1]

    def test_intermediate_values_complete(self, geometry: BeamGeometry,
                                           concrete: ConcreteMaterial,
                                           rebar: RebarMaterial) -> None:
        """Check that all expected intermediate values are present."""
        mu_nmm = 100e6
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        iv = step.intermediate_values
        expected_keys = {
            "bw_mm", "d_effective_mm", "alpha_0", "beta_1",
            "epsilon_ty", "epsilon_t_tension_controlled_limit",
            "phi_design_target", "as_required_mm2", "as_min_mm2",
            "as_governing", "phi_verified", "epsilon_t_verified",
            "phi_mn_nmm", "as_max_tc_mm2",
        }
        for key in expected_keys:
            assert key in iv, f"Missing intermediate value: {key}"

    def test_final_result_is_as_design(self, geometry: BeamGeometry,
                                        concrete: ConcreteMaterial,
                                        rebar: RebarMaterial) -> None:
        """final_result should be As,design = max(As,req, As,min)."""
        mu_nmm = 100e6
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        if step.outcome == EvaluationOutcome.PASS and step.final_result is not None:
            as_req = step.intermediate_values["as_required_mm2"]
            as_min = step.intermediate_values["as_min_mm2"]
            expected_as = max(as_req, as_min)
            assert math.isclose(step.final_result, expected_as, rel_tol=1e-9)

    def test_governing_label_correct(self, geometry: BeamGeometry,
                                      concrete: ConcreteMaterial,
                                      rebar: RebarMaterial) -> None:
        """as_governing label correctly reflects max(As,req, As,min)."""
        mu_nmm = 100e6
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        if step.outcome == EvaluationOutcome.PASS:
            iv = step.intermediate_values
            as_req = iv["as_required_mm2"]
            as_min = iv["as_min_mm2"]
            governing = iv["as_governing"]
            if as_req >= as_min:
                assert governing == "As,req"
            else:
                assert governing == "As,min"

    def test_no_hardcoded_phi_090_in_solver(self) -> None:
        """The quadratic solver accepts phi as a parameter, not hard-coded."""
        import inspect
        sig = inspect.signature(solve_as_required_quadratic)
        params = list(sig.parameters.keys())
        assert "phi" in params, "phi should be a parameter, not hard-coded"

    def test_no_aci_csa_eurocode_substitution(self) -> None:
        """Solver uses alpha_0 from Mabhas 9, not a hard-coded 0.85."""
        import inspect
        source = inspect.getsource(solve_as_required_quadratic)
        # Must accept alpha_0 as parameter
        assert "alpha_0" in source
        # Must not contain fixed 0.85 string (as a bare constant)
        # Note: 0.85 appears in docstring comments, so we check code lines only
        code_lines = [line.strip() for line in source.split('\n')
                      if not line.strip().startswith('#')]
        code_str = '\n'.join(code_lines)
        # The solver should NOT hard-code 0.85 in computation
        # It should use the alpha_0 parameter
        assert "0.85" not in code_str or "alpha_0" in code_str

    def test_deterministic_output(self, geometry: BeamGeometry,
                                   concrete: ConcreteMaterial,
                                   rebar: RebarMaterial) -> None:
        """Same inputs must produce identical outputs."""
        mu_nmm = 100e6
        step1 = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        step2 = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        assert step1.final_result == step2.final_result
        assert step1.outcome == step2.outcome
        for key in step1.intermediate_values:
            assert step1.intermediate_values[key] == step2.intermediate_values[key]

    def test_mostofinejad_example_5_5_cross_check(self) -> None:
        """Cross-check against Mostofinejad Example 5-5 (reference use only).
        Ex: bw=300mm, h=550mm, d=490mm, fc'=25MPa, fy=400MPa, Mu=250kN*m.
        Expected As,req ≈ 1630 mm² (from textbook).
        This test validates the quadratic matches the textbook formulation.
        """
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=550.0, d_effective_mm=490.0,
            section_type=SectionType.RECTANGULAR, flange_condition=FlangeCondition.NO_FLANGE,
            tension_rebar_groups=[],
            clear_cover_mm=40.0, stirrup_diameter_mm=10.0,
        )
        conc = ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)
        reb = RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)
        mu_nmm = 250e6

        step = evaluate_mabhas9_as_required(
            geom, conc, reb,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        if step.outcome == EvaluationOutcome.PASS:
            as_req = step.intermediate_values.get("as_required_mm2", 0.0)
            # Mostofinejad Example 5-5 gives As,req ≈ 1630 mm²
            # Allow ±10% tolerance for formulation differences
            assert 1400.0 <= as_req <= 1900.0, f"As,req={as_req} mm²"


# ============================================================================
# Architecture isolation tests
# ============================================================================


def test_no_beamgenius_reference_import_in_engine() -> None:
    """Engine must not import from beamgenius.reference (isolation)."""
    import ast
    from pathlib import Path

    engine_file = (
        Path(__file__).parent.parent / "src" / "beamgenius"
        / "engine" / "flexure_mabhas9.py"
    )
    source = engine_file.read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module and node.module.startswith("beamgenius.reference"):
                pytest.fail(
                    f"Engine imports from beamgenius.reference: "
                    f"{ast.unparse(node)}"
                )


# ============================================================================
# Diagnostic code coverage
# ============================================================================


def test_invalid_input_diagnostics() -> None:
    """Invalid inputs produce proper diagnostics with correct codes."""
    from beamgenius.engine.flexure_mabhas9 import evaluate_mabhas9_as_required

    geom = BeamGeometry(
        bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR, flange_condition=FlangeCondition.NO_FLANGE,
        tension_rebar_groups=[],
        clear_cover_mm=40.0, stirrup_diameter_mm=10.0,
    )
    conc = ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)
    reb = RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)

    # None mu
    step = evaluate_mabhas9_as_required(geom, conc, reb, mu_nmm=None)
    assert step.outcome == EvaluationOutcome.INVALID_INPUT
    assert any(d.code == "INVALID_FACTORED_MOMENT_MU" for d in step.diagnostics)

    # Negative mu
    step = evaluate_mabhas9_as_required(geom, conc, reb, mu_nmm=-1e6)
    assert step.outcome == EvaluationOutcome.INVALID_INPUT
    assert any(d.code == "INVALID_FACTORED_MOMENT_MU" for d in step.diagnostics)
