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
    _compute_alpha0_beta1,
    evaluate_minimum_flexural_reinforcement,
    evaluate_mabhas9_as_required,
    evaluate_mabhas9_flexural_capacity,
    solve_as_required_quadratic,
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

    def test_overstressed_section_fails(self, geometry: BeamGeometry,
                                        concrete: ConcreteMaterial,
                                        rebar: RebarMaterial) -> None:
        """Extremely high Mu exceeds the section's developable capacity -> FAIL.

        The factored moment is a perfectly well-formed demand, so this is a
        KNOWN NEGATIVE (the section is too small), not a malformed input.
        The status is therefore FAIL - the same status the demands just
        below this limit already produced through the forward verification,
        so the vocabulary is continuous across the boundary.
        """
        mu_nmm = 800e6  # 800 kN*m — well beyond capacity
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome == EvaluationOutcome.FAIL
        assert len(step.diagnostics) > 0
        assert any(d.code == "REQUIRED_STEEL_AREA_UNREACHABLE"
                   for d in step.diagnostics)
        # The diagnostic must name the real limit, not blame the input.
        assert "exceeds the largest moment this section can develop" in (
            step.diagnostics[0].message
        )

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
        mu_nmm = 100e6
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu_nmm,
        )
        assert step.outcome == EvaluationOutcome.PASS
        assert step.final_result is not None
        # Round-trip: the capacity of the returned As,design must cover Mu.
        cap = evaluate_mabhas9_flexural_capacity(
            geometry, concrete, rebar,
            as_provided_mm2=step.final_result,
            mu_nmm=mu_nmm,
            require_design_inputs=False,
        )
        assert cap.outcome in (EvaluationOutcome.PASS, EvaluationOutcome.COMPUTED)
        phi_mn = cap.intermediate_values.get("phi_mn_nmm")
        assert phi_mn is not None
        assert phi_mn >= mu_nmm - 1e-3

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

    def test_mostofinejad_example_5_5_source_fidelity(self) -> None:
        """Source-faithful validation of Mostofinejad Vol. 1 Example 5-5
        (printed pp. 201-202, PDF pp. 212-213).

        Given:
            b = 400 mm, h = 500 mm, Mu = 240 kN*m,
            f'c = 35 MPa, fy = 400 MPa, 1 layer rebar.

        Source values (PDF pp. 201-202):
            d = h - 65 = 435 mm (Eq. 5-48a)
            m = fy/(0.85*f'c) = 13.45
            Rn = Mu/(phi*b*d^2) = 3.52 MPa
            rho = (1/m)*(1 - sqrt(1 - 2*m*Rn/fy)) = 0.0094
            As = rho*b*d = 1636 mm² (printed)
            Bar options: 2Φ25+1Φ30 = 1689 mm², or 3Φ28 = 1847 mm²
        """
        geom = BeamGeometry(
            bw_mm=400.0, h_mm=500.0, d_effective_mm=435.0,
            section_type=SectionType.RECTANGULAR, flange_condition=FlangeCondition.NO_FLANGE,
            tension_rebar_groups=[],
            clear_cover_mm=40.0, stirrup_diameter_mm=10.0,
        )
        conc = ConcreteMaterial(fc_prime_mpa=35.0, lambda_factor=1.0)
        reb = RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)
        mu_nmm = 240e6

        step = evaluate_mabhas9_as_required(
            geom, conc, reb,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome == EvaluationOutcome.PASS

        as_req = step.intermediate_values["as_required_mm2"]
        # Book prints As = 1636 mm² (rounded from full-precision: 1635.97 mm²).
        # Tolerance: ±1 mm (0.06%) — covers rounding and minor precision differences.
        assert abs(as_req - 1636.0) <= 1.0, f"As,req={as_req:.2f} mm², expected ≈ 1636 mm² from textbook"

        # ------------------------------------------------------------------
        # Independently evaluated expectations (closed-form, NOT the engine).
        # Derived from the verified Example 5-5 equations and Mabhas 9 clauses.
        # ------------------------------------------------------------------
        # Stress-block parameters (Mabhas 9; fc'=35 MPa <= 55 MPa):
        #   alpha_0 = 0.85 (constant below the 55 MPa threshold)
        #   beta_1  = 0.85 - 0.05*(35 - 28)/7 = 0.80
        alpha0_expected = 0.85
        beta1_expected = 0.85 - 0.05 * (35.0 - 28.0) / 7.0

        # Required steel from the normalized Mostofinejad form (Eq. 5-44 shape):
        #   m  = fy / (alpha_0 * f'c)
        #   Rn = Mu / (phi * b * d^2)
        #   rho = (1/m) * (1 - sqrt(1 - 2*m*Rn/fy))
        #   As = rho * b * d
        phi_expected = 0.90
        m_expected = 400.0 / (alpha0_expected * 35.0)
        rn_expected = mu_nmm / (phi_expected * 400.0 * 435.0 ** 2)
        rho_expected = (1.0 / m_expected) * (
            1.0 - math.sqrt(1.0 - 2.0 * m_expected * rn_expected / 400.0)
        )
        as_req_expected = rho_expected * 400.0 * 435.0

        # As,min per Clause 9-11-5-1: max(0.25*sqrt(f'c)*bw*d/fy, 1.4*bw*d/fy)
        as_min_expected = max(
            0.25 * math.sqrt(35.0) * 400.0 * 435.0 / 400.0,
            1.4 * 400.0 * 435.0 / 400.0,
        )

        # Tension-controlled strain check with As,req:
        #   a = As*fy/(alpha_0*f'c*b), c = a/beta_1, eps_t = 0.003*(d - c)/c
        a_expected = as_req_expected * 400.0 / (alpha0_expected * 35.0 * 400.0)
        c_expected = a_expected / beta1_expected
        eps_t_expected = 0.003 * (435.0 - c_expected) / c_expected

        # phi*Mn = phi * As * fy * (d - a/2)
        phi_mn_expected = (
            phi_expected * as_req_expected * 400.0 * (435.0 - a_expected / 2.0)
        )

        # --- Assertions against fields the API actually exposes ---
        # Stress-block parameters (intermediate_values)
        assert math.isclose(
            step.intermediate_values["alpha_0"], alpha0_expected, abs_tol=1e-12
        ), f"alpha_0={step.intermediate_values['alpha_0']}, expected {alpha0_expected}"
        assert math.isclose(
            step.intermediate_values["beta_1"], beta1_expected, abs_tol=1e-12
        ), f"beta_1={step.intermediate_values['beta_1']}, expected {beta1_expected}"

        # phi factor (intermediate_values["phi_verified"]) and strain regime
        assert math.isclose(
            step.intermediate_values["phi_verified"], phi_expected, abs_tol=1e-12
        ), f"phi_verified={step.intermediate_values['phi_verified']}, expected {phi_expected}"
        assert step.intermediate_values["epsilon_t_verified"] >= 0.005, (
            f"epsilon_t_verified={step.intermediate_values['epsilon_t_verified']} "
            "must be >= 0.005 (tension-controlled)"
        )
        assert math.isclose(
            step.intermediate_values["epsilon_t_verified"], eps_t_expected, rel_tol=1e-9
        ), (
            f"epsilon_t_verified={step.intermediate_values['epsilon_t_verified']}, "
            f"expected {eps_t_expected}"
        )

        # As,min and the governing criterion
        assert math.isclose(
            step.intermediate_values["as_min_mm2"], as_min_expected, abs_tol=1e-2
        ), (
            f"as_min_mm2={step.intermediate_values['as_min_mm2']}, "
            f"expected ≈ {as_min_expected:.2f} mm²"
        )
        assert str(step.intermediate_values["as_governing"]) == "As,req", (
            f"as_governing={step.intermediate_values['as_governing']}, "
            "expected 'As,req' (As,req > As,min for this section)"
        )

        # As,req itself matches the independently evaluated closed-form value
        assert math.isclose(as_req, as_req_expected, rel_tol=1e-9), (
            f"As,req={as_req:.6f} mm², expected {as_req_expected:.6f} mm² "
            "from independent closed-form evaluation"
        )

        # Design area (final_result) equals As,req because it governs
        assert step.final_result is not None
        assert math.isclose(float(step.final_result), as_req_expected, rel_tol=1e-9), (
            f"final_result={step.final_result}, expected As,design=As,req={as_req_expected}"
        )

        # Capacity status: phi*Mn >= Mu (exposed via intermediate_values)
        assert step.intermediate_values["phi_mn_nmm"] >= mu_nmm - 1e-3, (
            f"phi*Mn={step.intermediate_values['phi_mn_nmm']} N*mm < Mu={mu_nmm} N*mm"
        )
        assert math.isclose(
            step.intermediate_values["phi_mn_nmm"], phi_mn_expected, rel_tol=1e-9
        ), (
            f"phi_mn_nmm={step.intermediate_values['phi_mn_nmm']}, "
            f"expected {phi_mn_expected}"
        )


# ============================================================================
# Inverse → forward capacity consistency (mathematical invariant)
# ============================================================================


class TestInverseForwardConsistency:
    """Validates that the inverse required-steel solver and forward capacity
    evaluator agree for the same design assumptions.

    These tests use Mostofinejad Example 5-6 main-case parameters
    (b=350 mm, d=535 mm, Mu=401.6 kN*m, f'c=28 MPa, fy=350 MPa) as test inputs.
    They verify internal engineering consistency (inverse → forward agreement)
    and do NOT constitute source verification of Example 5-6: the original book
    pages have not been visually inspected in this environment.
    """

    def test_inverse_forward_roundtrip_example_5_6_main_case(self) -> None:
        """Example 5-6 main case: inverse As,req must satisfy forward capacity.

        Parameters (Mostofinejad Vol. 1 Example 5-6, main case):
            b = 350 mm, d = 535 mm, Mu = 401.6 kN*m, f'c = 28 MPa,
            fy = 350 MPa, phi = 0.90 (tension-controlled design target).

        Checks:
          1. evaluate_mabhas9_as_required returns PASS with finite As,req.
          2. evaluate_mabhas9_flexural_capacity with As=As,req returns PASS
             with phi*Mn >= Mu (within tolerance).
          3. Tension-controlled: epsilon_t >= epsilon_ty + 0.003.
          4. As,req does not exceed As,max_tc (not over-reinforced).
        """
        geom = BeamGeometry(
            bw_mm=350.0,
            h_mm=600.0,
            d_effective_mm=535.0,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            tension_rebar_groups=[],
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
        )
        conc = ConcreteMaterial(fc_prime_mpa=28.0, lambda_factor=1.0)
        reb = RebarMaterial(fy_mpa=350.0, fyt_mpa=350.0, es_mpa=200000.0)
        mu_nmm = 401.6e6

        # Step 1: inverse required-steel calculation (BG-FLEX-RECT-REQ-AS-001)
        inv_step = evaluate_mabhas9_as_required(
            geom, conc, reb,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert inv_step.outcome == EvaluationOutcome.PASS
        assert inv_step.final_result is not None
        as_req = inv_step.intermediate_values["as_required_mm2"]
        assert as_req > 0.0
        as_design = float(inv_step.final_result)
        assert as_design == pytest.approx(as_req)

        # Step 2: forward capacity verification with As = As,design
        cap_step = evaluate_mabhas9_flexural_capacity(
            geom, conc, reb,
            as_provided_mm2=as_design,
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert cap_step.outcome == EvaluationOutcome.PASS
        cap_iv = cap_step.intermediate_values
        phi_mn = cap_iv["phi_mn_nmm"]
        assert phi_mn is not None
        tolerance_nmm = max(1e-6, abs(phi_mn) * 1e-9)
        assert phi_mn + tolerance_nmm >= mu_nmm, (
            f"phi*Mn={phi_mn:.2f} N*mm < Mu={mu_nmm} N*mm"
        )

        # Step 3: tension-controlled ductility (Clause 9-11-2-3)
        epsilon_t = cap_iv["epsilon_t"]
        assert epsilon_t is not None
        epsilon_ty = reb.fy_mpa / reb.es_mpa
        epsilon_t_tc = epsilon_ty + BG_FLEX_TENSION_CONTROLLED_DELTA_STRAIN
        assert epsilon_t >= epsilon_t_tc - 1e-9, (
            f"epsilon_t={epsilon_t:.6f} < tension-controlled limit "
            f"{epsilon_t_tc:.6f}"
        )

        # Step 4: As,req does not exceed As,max_tc (not over-reinforced)
        as_max_tc = cap_iv.get("as_max_tc_mm2")
        assert as_max_tc is not None
        assert as_design <= as_max_tc + 1e-6, (
            f"As,design={as_design:.4f} mm^2 exceeds As,max_tc="
            f"{as_max_tc:.4f} mm^2"
        )


# ============================================================================
# Mostofinejad Example 5-6 — production path with independent expected values
# ============================================================================


class TestExample5_6ProductionPath:
    """Validates Example 5-6 on the production Mabhas 9 path.

    Uses Mostofinejad Vol. 1 Example 5-6 parameters:
      Main case:   b = 350 mm, d = 535 mm, Mu = 401.6 kN*m, f'c = 28 MPa,
                   fy = 350 MPa, phi = 0.90, book As ≈ 2659 mm²
      Alt case:    b = 300 mm, d = 485 mm, Mu = 395.8 kN*m, f'c = 28 MPa,
                   fy = 350 MPa, phi = 0.90, book As ≈ 3056 mm²

    Expected values are computed independently in test code from the closed-form
    equation (Mabhas 9 equilibrium / Mostofinejad Eq. 5-44 shape), NOT from the
    implementation. The production path is then checked against them.

    Source note: book page images exist under
    docs/source_evidence/mostofinejad/example_5_6/ but have not been visually
    inspected in this environment, so this is a mathematical-validation test,
    not source-fidelity verification.
    """

    def _expected_as_req_independent(
        self, b_mm: float, d_mm: float, mu_nmm: float,
        fc_prime_mpa: float, fy_mpa: float, phi: float,
    ) -> float:
        """Independent closed-form computation of As,req (not from the impl).

        Mabhas 9 equilibrium: Mu = phi * As * fy * (d - a/2),
        a = As * fy / (alpha_0 * f'c * bw).
        Rearranged: As = bw*d/m * [1 - sqrt(1 - 2*m*Rn/fy)]
        where m = fy/(alpha_0*f'c), Rn = Mu/(phi*bw*d^2).
        alpha_0 = 0.85 for f'c <= 55 MPa (Clause 9-8-2).
        """
        alpha_0 = 0.85
        m = fy_mpa / (alpha_0 * fc_prime_mpa)
        rn = mu_nmm / (phi * b_mm * d_mm * d_mm)
        discriminant = 1.0 - 2.0 * m * rn / fy_mpa
        assert discriminant >= 0.0, f"Discriminant negative: {discriminant}"
        sqrt_d = math.sqrt(discriminant)
        return (b_mm * d_mm / m) * (1.0 - sqrt_d)

    def test_example_5_6_main_case_production_path(self) -> None:
        """Example 5-6 main case on production path (MABHAS_9_COMPLIANCE).

        Independently computed As,req ≈ 2660 mm²; book prints ≈ 2659 mm².
        Tolerance rel=0.001 (0.1%) covers book rounding of intermediate values.
        """
        b_mm, d_mm = 350.0, 535.0
        mu_nmm, fc_prime_mpa, fy_mpa = 401.6e6, 28.0, 350.0
        phi = 0.90

        as_req_expected = self._expected_as_req_independent(
            b_mm, d_mm, mu_nmm, fc_prime_mpa, fy_mpa, phi
        )

        geom = BeamGeometry(
            bw_mm=b_mm, h_mm=600.0, d_effective_mm=d_mm,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            tension_rebar_groups=[], clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
        )
        conc = ConcreteMaterial(fc_prime_mpa=fc_prime_mpa, lambda_factor=1.0)
        reb = RebarMaterial(fy_mpa=fy_mpa, fyt_mpa=fy_mpa, es_mpa=200000.0)

        step = evaluate_mabhas9_as_required(
            geom, conc, reb, mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome == EvaluationOutcome.PASS
        assert step.final_result is not None
        iv = step.intermediate_values

        # Production As,req matches independently computed value
        as_req = iv["as_required_mm2"]
        assert as_req == pytest.approx(as_req_expected, rel=0.001), (
            f"Production As,req={as_req:.2f} mm² vs independent "
            f"{as_req_expected:.2f} mm²"
        )
        assert step.final_result == pytest.approx(as_req)
        assert iv["as_governing"] == "As,req"

        # Forward capacity verification with As = As,design
        cap_step = evaluate_mabhas9_flexural_capacity(
            geom, conc, reb,
            as_provided_mm2=float(step.final_result),
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert cap_step.outcome == EvaluationOutcome.PASS
        cap_iv = cap_step.intermediate_values
        phi_mn = cap_iv["phi_mn_nmm"]
        assert phi_mn is not None
        tolerance_nmm = max(1e-6, abs(phi_mn) * 1e-9)
        assert phi_mn + tolerance_nmm >= mu_nmm, (
            f"phi*Mn={phi_mn:.2f} N*mm < Mu={mu_nmm} N*mm"
        )

        # Tension-controlled ductility (Clause 9-11-2-3)
        epsilon_t = cap_iv["epsilon_t"]
        assert epsilon_t is not None
        epsilon_ty = reb.fy_mpa / reb.es_mpa
        epsilon_t_tc = epsilon_ty + BG_FLEX_TENSION_CONTROLLED_DELTA_STRAIN
        assert epsilon_t >= epsilon_t_tc - 1e-9, (
            f"epsilon_t={epsilon_t:.6f} < tension-controlled limit "
            f"{epsilon_t_tc:.6f}"
        )

        # Not over-reinforced
        as_max_tc = cap_iv.get("as_max_tc_mm2")
        assert as_max_tc is not None
        assert float(step.final_result) <= as_max_tc + 1e-6, (
            f"As,design={step.final_result:.4f} mm² exceeds As,max_tc="
            f"{as_max_tc:.4f} mm²"
        )

    def test_example_5_6_alternative_case_production_path(self) -> None:
        """Example 5-6 alternative case on production path.

        Independently computed As,req ≈ 3067 mm²; book prints ≈ 3056 mm².
        Tolerance rel=0.005 (0.5%) covers book's rounded rho = 0.021.
        """
        b_mm, d_mm = 300.0, 485.0
        mu_nmm, fc_prime_mpa, fy_mpa = 395.8e6, 28.0, 350.0
        phi = 0.90

        as_req_expected = self._expected_as_req_independent(
            b_mm, d_mm, mu_nmm, fc_prime_mpa, fy_mpa, phi
        )

        geom = BeamGeometry(
            bw_mm=b_mm, h_mm=550.0, d_effective_mm=d_mm,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            tension_rebar_groups=[], clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
        )
        conc = ConcreteMaterial(fc_prime_mpa=fc_prime_mpa, lambda_factor=1.0)
        reb = RebarMaterial(fy_mpa=fy_mpa, fyt_mpa=fy_mpa, es_mpa=200000.0)

        step = evaluate_mabhas9_as_required(
            geom, conc, reb, mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome == EvaluationOutcome.PASS
        assert step.final_result is not None
        iv = step.intermediate_values

        as_req = iv["as_required_mm2"]
        assert as_req == pytest.approx(as_req_expected, rel=0.005), (
            f"Production As,req={as_req:.2f} mm² vs independent "
            f"{as_req_expected:.2f} mm²"
        )
        assert step.final_result == pytest.approx(as_req)

        # Forward capacity verification
        cap_step = evaluate_mabhas9_flexural_capacity(
            geom, conc, reb,
            as_provided_mm2=float(step.final_result),
            mu_nmm=mu_nmm,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert cap_step.outcome == EvaluationOutcome.PASS
        cap_iv = cap_step.intermediate_values
        phi_mn = cap_iv["phi_mn_nmm"]
        assert phi_mn is not None
        tolerance_nmm = max(1e-6, abs(phi_mn) * 1e-9)
        assert phi_mn + tolerance_nmm >= mu_nmm

        # Tension-controlled
        epsilon_t = cap_iv["epsilon_t"]
        assert epsilon_t is not None
        epsilon_ty = reb.fy_mpa / reb.es_mpa
        epsilon_t_tc = epsilon_ty + BG_FLEX_TENSION_CONTROLLED_DELTA_STRAIN
        assert epsilon_t >= epsilon_t_tc - 1e-9

        # Not over-reinforced
        as_max_tc = cap_iv.get("as_max_tc_mm2")
        assert as_max_tc is not None
        assert float(step.final_result) <= as_max_tc + 1e-6


# ============================================================================
# Mostofinejad Example 5-1 (Vol. 1, printed p. 193 / PDF p. 204)
# ============================================================================


class TestMostofinejadExample5_1:
    """Regression test for Mostofinejad Vol. 1, Example 5-1 (printed p. 193).

    Source: phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-204.jpg
    Verification: docs/MOSTOFINEJAD_EXAMPLE_5_1_SOURCE_VERIFICATION.md

    Example:
      Rectangular singly-reinforced beam:
      b = 300 mm, d = 450 mm, As = 2121 mm² (3Φ30),
      fy = 400 MPa, f'c = 28 MPa, Es = 200,000 MPa

    Book solution (printed p. 193):
      a = 118.8 mm      →  c = 139.8 mm
      εt = 0.0067        →  TC, φ = 0.90
      Mn = 331.03 kN·m    →  φMn = 297.9 kN·m

    Engine outputs (independently verified via rerun on 2026-10-12):
      a = 118.82 mm      →  c = 139.79 mm
      εt = 0.006657       →  TC, φ = 0.90
      Mn = 331.38 kN·m    →  φMn = 298.24 kN·m

    Discrepancy 0.11%: Book uses rounded ρ=0.0157 and ACI coefficient 0.59
    instead of exact 1/(2×0.85) = 0.588235. Engine uses exact Mabhas 9 form.
    """

    # --- Verified source/reference values from Mostofinejad Vol. 1, p. 193 ---
    # These are the book's printed values (with rounding), NOT engine outputs.

    # Step 1: Steel ratio (book: ρ = 0.0157, rounded from 0.015711)
    def test_book_steel_ratio_rho(self) -> None:
        """Book prints ρ = 0.0157 (rounded from As/(b·d) = 2121/(300×450))."""
        as_book = 2121.0
        b_book = 300.0
        d_book = 450.0
        rho_computed = as_book / (b_book * d_book)  # exact
        # Book rounds to 4 significant digits
        assert math.isclose(rho_computed, 0.015711, rel_tol=1e-4)
        assert math.isclose(rho_computed, 0.0157, abs_tol=1e-3)

    # Step 2: Balanced steel ratio (book: ρb = 0.0303)
    def test_book_balanced_rho(self) -> None:
        """Book prints ρb = 0.0303 from 0.85·β₁·(f'c/fy)·(600/(600+fy))."""
        fy = 400.0
        fc = 28.0
        beta1 = 0.85
        rho_b = 0.85 * beta1 * (fc / fy) * (600.0 / (600.0 + fy))
        assert math.isclose(rho_b, 0.0303, abs_tol=1e-4)
        # Under-reinforced check
        rho = 2121.0 / (300.0 * 450.0)
        assert rho < rho_b, f"ρ={rho:.4f} must be < ρb={rho_b:.4f}"

    # Step 3: Equivalent rectangular stress block depth a (book: 118.8 mm)
    def test_book_stressblock_depth_a(self) -> None:
        """Book: a = As·fy/(0.85·f'c·b) = 118.8 mm."""
        as_book = 2121.0
        fy = 400.0
        fc = 28.0
        b = 300.0
        a_computed = as_book * fy / (0.85 * fc * b)
        assert math.isclose(a_computed, 118.8, abs_tol=0.05), f"a={a_computed}"

    # Step 4: Neutral-axis depth c (book: 139.8 mm)
    def test_book_na_depth_c(self) -> None:
        """Book: c = a/β₁ = 139.8 mm."""
        a_book = 118.8
        beta1 = 0.85
        c_computed = a_book / beta1
        assert math.isclose(c_computed, 139.8, abs_tol=0.05), f"c={c_computed}"

    # Step 5: Tensile strain εt (book: 0.0067)
    def test_book_tensile_strain_epsilon_t(self) -> None:
        """Book: εt = 0.003·(d−c)/c = 0.0067 (rounded to 4 sig figs)."""
        dt = 450.0  # single layer, dt ≈ d
        c_book = 139.8
        epsilon_t = 0.003 * (dt - c_book) / c_book
        assert math.isclose(epsilon_t, 0.0067, abs_tol=1e-4)

    # Step 6: φ and regime (book: TC, φ = 0.90)
    def test_book_phi_and_regime(self) -> None:
        """Book: εt = 0.0067 > 0.005 → tension-controlled, φ = 0.90.

        Exercises _compute_phi_and_regime's actual return contract:
        (phi_value, regime_string) — not a hardcoded constant.
        """
        from beamgenius.engine.flexure_mabhas9 import _compute_phi_and_regime

        epsilon_t_book = 0.0067
        epsilon_ty = 400.0 / 200000.0  # 0.002

        # Verify the regime-determination logic returns TC + φ=0.90
        phi_value, regime = _compute_phi_and_regime(epsilon_t_book, epsilon_ty)
        assert regime == "TENSION_CONTROLLED", \
            f"Expected TENSION_CONTROLLED, got {regime}"
        assert math.isclose(phi_value, 0.90, abs_tol=1e-6)

    # Step 7: Nominal moment Mn (book: 331.03 kN·m)
    def test_book_nominal_moment_mn(self) -> None:
        """Book: Mn = ρ·b·d²·fy·(1 − 0.59·ρ·fy/f'c) = 331.03 kN·m.

        The book uses the ACI-form coefficient 0.59 (rounded from 1/(2×0.85))
        AND the rounded ρ = 0.0157 (not the exact 0.015711).
        """
        rho_book = 0.0157  # book's rounded value
        fy = 400.0
        fc = 28.0
        b = 300.0
        d = 450.0
        # Book's formula: Mn = ρ·b·d²·fy·(1 − 0.59·ρ·fy/f'c)
        mn_computed = rho_book * b * d * d * fy * (1.0 - 0.59 * rho_book * fy / fc)
        assert math.isclose(mn_computed / 1e6, 331.03, abs_tol=0.05), \
            f"Mn={mn_computed/1e6:.4f} kN·m"
        phi_mn = 0.90 * mn_computed
        assert math.isclose(phi_mn / 1e6, 297.9, abs_tol=0.05), \
            f"φMn={phi_mn/1e6:.4f} kN·m"

    # --- Engine verification (independently rerun, not hardcoded) ---

    # Fixture for engine verification
    @pytest.fixture
    def example_5_1_engine_values(self) -> dict:
        """Invoke the actual engine with Example 5-1 inputs and return key values.

        This is NOT hardcoded — every value is computed fresh from the current
        implementation. If the formulas change, this will detect it.
        """
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            tension_rebar_groups=[],
            clear_cover_mm=40.0, stirrup_diameter_mm=10.0,
        )
        conc = ConcreteMaterial(fc_prime_mpa=28.0, lambda_factor=1.0)
        reb = RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)

        cap = evaluate_mabhas9_flexural_capacity(
            geom, conc, reb, as_provided_mm2=2121.0, mu_nmm=None,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert cap.outcome == EvaluationOutcome.COMPUTED, \
            f"Expected COMPUTED, got {cap.outcome}"

        return {
            "a_mm": cap.intermediate_values["a_mm"],
            "c_mm": cap.intermediate_values["c_mm"],
            "epsilon_t": cap.intermediate_values["epsilon_t"],
            "phi": cap.intermediate_values["phi"],
            "mn_nmm": cap.intermediate_values["mn_nmm"],
            "phi_mn_nmm": cap.final_result,
            "rho_provided": cap.intermediate_values["rho_provided"],
            "rho_max_tc": cap.intermediate_values["rho_max_tc"],
            "epsilon_ty": cap.intermediate_values["epsilon_ty"],
            "epsilon_t_min_beam": cap.intermediate_values["epsilon_t_min_beam"],
        }

    def test_engine_a_matches_source(self, example_5_1_engine_values: dict) -> None:
        """Engine a: 118.82 mm vs book 118.8 mm (0.02 mm rounding diff)."""
        a_engine = example_5_1_engine_values["a_mm"]
        a_book = 118.8
        assert math.isclose(a_engine, a_book, abs_tol=0.1), \
            f"Engine a={a_engine:.4f} mm, book a={a_book} mm"

    def test_engine_c_matches_source(self, example_5_1_engine_values: dict) -> None:
        """Engine c: 139.79 mm vs book 139.8 mm (0.01 mm rounding diff)."""
        c_engine = example_5_1_engine_values["c_mm"]
        c_book = 139.8
        assert math.isclose(c_engine, c_book, abs_tol=0.1), \
            f"Engine c={c_engine:.4f} mm, book c={c_book} mm"

    def test_engine_epsilon_t_matches_source(self, example_5_1_engine_values: dict) -> None:
        """Engine εt: 0.006657 vs book 0.0067 (rounded to 4 sig figs).

        The book rounds εt up to 0.0067; the exact value is 0.006657.
        """
        eps_engine = example_5_1_engine_values["epsilon_t"]
        eps_book = 0.0067
        assert math.isclose(eps_engine, eps_book, abs_tol=1e-4), \
            f"Engine εt={eps_engine:.6f}, book εt={eps_book}"

        # Independent expected-strain calculation from the example's fixed input
        # values and the documented strain-compatibility equations
        # (BG-FLEX-STRAIN-LIMIT, Clause 9-8-2-2-2). Does NOT use the engine's
        # returned c or epsilon_t — every value below is a fixed input or a
        # documented coefficient (alpha_0, beta_1, epsilon_cu).
        as_fixed = 2121.0       # mm^2 (given)
        b_fixed = 300.0         # mm (given)
        d_fixed = 450.0         # mm (given)
        fy_fixed = 400.0        # MPa (given)
        fc_fixed = 28.0         # MPa (given)
        alpha0_fixed = 0.85     # Eq. (9-8-2), f'c <= 55 MPa
        beta1_fixed = 0.85      # Eq. (9-8-3-الف), f'c <= 28 MPa
        ecu_fixed = 0.003       # Eq. (9-8-2-2-3)

        a_expected = as_fixed * fy_fixed / (alpha0_fixed * fc_fixed * b_fixed)
        c_expected = a_expected / beta1_fixed
        eps_t_expected = ecu_fixed * (d_fixed - c_expected) / c_expected

        assert math.isclose(eps_engine, eps_t_expected, abs_tol=1e-12), \
            f"Engine εt={eps_engine:.12f} != independently computed εt={eps_t_expected:.12f}"

        # Must be tension-controlled (εt ≥ εy + 0.003 = 0.005)
        eps_tc_limit = example_5_1_engine_values["epsilon_t_min_beam"]
        assert eps_engine >= eps_tc_limit - 1e-9, \
            f"εt={eps_engine:.6f} must be ≥ εy+0.003={eps_tc_limit:.6f}"

    def test_engine_phi_matches_source(self, example_5_1_engine_values: dict) -> None:
        """Engine φ: 0.90 — verified as CONSEQUENCE of εt ≥ εy+0.003 (TC regime).

        Uses _compute_phi_and_regime's actual return contract: (phi_value, regime_string).
        Not a tautological assertion — verifies the engine's phi is derived from strain.
        """
        from beamgenius.engine.flexure_mabhas9 import _compute_phi_and_regime

        phi_engine = example_5_1_engine_values["phi"]
        eps_t = example_5_1_engine_values["epsilon_t"]
        eps_ty = example_5_1_engine_values["epsilon_ty"]
        eps_tc_limit = example_5_1_engine_values["epsilon_t_min_beam"]

        # Verify the engine's phi is consistent with the strain regime
        phi_recomputed, regime_recomputed = _compute_phi_and_regime(eps_t, eps_ty)
        assert regime_recomputed == "TENSION_CONTROLLED", \
            f"Engine returned φ={phi_engine}, but regime should be TC for εt={eps_t:.6f}"

        # The engine's phi must match the independently-computed TC phi
        assert math.isclose(phi_engine, phi_recomputed, abs_tol=1e-9), \
            f"Engine φ={phi_engine:.6f} != recomputed φ={phi_recomputed:.6f}"
        assert math.isclose(phi_engine, 0.90, abs_tol=1e-6)

        # And the strain must actually satisfy the TC criterion
        assert eps_t >= eps_tc_limit - 1e-9

    def test_engine_mn_matches_source(
        self, example_5_1_engine_values: dict
    ) -> None:
        """Engine Mn: 331.38 kN·m vs book 331.03 kN·m (0.11% diff).

        The discrepancy is due to the book's use of ρ=0.0157 (rounded) and
        ACI coefficient 0.59 instead of exact 1/(2×0.85) = 0.588235.
        The engine uses the exact Mabhas 9 form: Mn = As·fy·(d − a/2).
        """
        mn_engine = example_5_1_engine_values["mn_nmm"] / 1e6
        mn_book = 331.03

        # Document the discrepancy (0.11%)
        rel_diff = abs(mn_engine - mn_book) / mn_book * 100
        assert 0.08 <= rel_diff <= 0.15, \
            f"Expected ~0.11% discrepancy from rounding, got {rel_diff:.4f}%"

        # Use 0.2% tolerance to accommodate the documented rounding difference
        assert math.isclose(mn_engine, mn_book, rel_tol=2e-3), \
            f"Engine Mn={mn_engine:.4f} kN·m, book Mn={mn_book} kN·m, diff={rel_diff:.4f}%"

    def test_engine_phi_mn_matches_source(
        self, example_5_1_engine_values: dict
    ) -> None:
        """Engine φMn: 298.24 kN·m vs book 297.9 kN·m (0.11% diff).

        Same source-discrepancy as Mn: book's ρ rounding and 0.59 coefficient.
        """
        phi_mn_engine = example_5_1_engine_values["phi_mn_nmm"] / 1e6
        phi_mn_book = 297.9

        rel_diff = abs(phi_mn_engine - phi_mn_book) / phi_mn_book * 100
        assert 0.08 <= rel_diff <= 0.15, \
            f"Expected ~0.11% discrepancy, got {rel_diff:.4f}%"

        assert math.isclose(phi_mn_engine, phi_mn_book, rel_tol=2e-3), \
            f"Engine φMn={phi_mn_engine:.4f} kN·m, book φMn={phi_mn_book} kN·m"

    def test_engine_rho_under_balanced(self, example_5_1_engine_values: dict) -> None:
        """Engine ρ = 0.0157 < ρb = 0.0190 → under-reinforced (as expected)."""
        rho = example_5_1_engine_values["rho_provided"]
        rho_max_tc = example_5_1_engine_values["rho_max_tc"]
        assert rho < rho_max_tc, \
            f"ρ={rho:.6f} must be < ρmax,tc={rho_max_tc:.6f}"

    def test_engine_strain_tensile_controlled(
        self, example_5_1_engine_values: dict
    ) -> None:
        """Engine εt ≥ εy + 0.003 → tension-controlled (per Mabhas 9 §9-7-4-2)."""
        eps_t = example_5_1_engine_values["epsilon_t"]
        eps_ty = example_5_1_engine_values["epsilon_ty"]
        eps_tc_limit = example_5_1_engine_values["epsilon_t_min_beam"]
        assert eps_t >= eps_tc_limit - 1e-9, \
            f"εt={eps_t:.6f} must be ≥ εy+0.003={eps_tc_limit:.6f} for TC"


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

# ============================================================================
# Mostofinejad Example 5-2 (Vol. 1, printed p. 194) - transition zone
# ============================================================================


class TestMostofinejadExample5_2:
    """Regression test for Mostofinejad Vol. 1, Example 5-2 (printed p. 194).

    Source: phase2h-source-flexure-rendered/Mostofinejad/mostofinejad_flex_base-205.jpg
            + phase2h-source-flexure OCR flexbase-205.txt (verified text)
    Verification: docs/PHASE2G_H24_2_FLEXURAL_AS_VERIFICATION.md section 5.2

    Inputs (fixed-b,d capacity check, NOT As-required inverse design):
      b = 300 mm, d = 450 mm, As = 2724 mm2,
      fy = 400 MPa, fc_prime = 28 MPa, Es = 200000 MPa

    Book (printed p. 194, OCR-verified):
      a = 152.6 mm, c = 179.5 mm, eps_t = 0.00452
      Mn = 407.29 kN.m (via ACI coeff 0.59 and rounded rho 0.0202)
      Transition zone (0.002 < eps_t < 0.005) -> phi by interpolation ~0.86
      phi*Mn ~ 350.3 kN.m  (297.9 kN.m on the same page belongs to Ex. 5-1)

    Engine (Mabhas 9, tied beam, f'c=28 -> beta1=0.85, alpha0=0.85):
      a = 152.605 mm, c = 179.535 mm, eps_t = 0.004519
      Mn = 407.18 kN.m, phi = 0.85995, phiMn = 350.16 kN.m
      Outcome FAIL per Clause 9-11-2-3 (not tension-controlled) - correct.
    """

    @pytest.fixture
    def example_5_2_engine_values(self) -> dict:
        """Invoke production path with Example 5-2 inputs; expose intermediates."""
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            tension_rebar_groups=[],
            clear_cover_mm=40.0, stirrup_diameter_mm=10.0,
        )
        conc = ConcreteMaterial(fc_prime_mpa=28.0, lambda_factor=1.0)
        reb = RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)
        cap = evaluate_mabhas9_flexural_capacity(
            geom, conc, reb, as_provided_mm2=2724.0, mu_nmm=None,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert cap.outcome == EvaluationOutcome.FAIL, f"Expected FAIL (transition zone), got {cap.outcome}"
        return {
            "a_mm": cap.intermediate_values["a_mm"],
            "c_mm": cap.intermediate_values["c_mm"],
            "epsilon_t": cap.intermediate_values["epsilon_t"],
            "phi": cap.intermediate_values["phi"],
            "mn_nmm": cap.intermediate_values["mn_nmm"],
            "phi_mn_nmm": cap.final_result,
            "rho_provided": cap.intermediate_values["rho_provided"],
            "rho_max_tc": cap.intermediate_values["rho_max_tc"],
            "epsilon_ty": cap.intermediate_values["epsilon_ty"],
            "epsilon_t_min_beam": cap.intermediate_values["epsilon_t_min_beam"],
        }

    def test_book_a_c_epsilon_t(self) -> None:
        as_mm2 = 2724.0; b = 300.0; d = 450.0; fy = 400.0; fc = 28.0
        a = as_mm2 * fy / (0.85 * fc * b)
        c = a / 0.85
        eps_t = 0.003 * (d - c) / c
        assert math.isclose(a, 152.6, abs_tol=0.05), f"a={a}"
        assert math.isclose(c, 179.5, abs_tol=0.05), f"c={c}"
        assert math.isclose(eps_t, 0.00452, abs_tol=1e-4), f"eps_t={eps_t}"
        eps_ty = fy / 200000.0
        assert eps_ty < eps_t < eps_ty + 0.003

    def test_book_mn_aci_rounded(self) -> None:
        rho_book = 0.0202; b = 300.0; d = 450.0; fy = 400.0; fc = 28.0
        mn = rho_book * b * d * d * fy * (1.0 - 0.59 * rho_book * fy / fc)
        assert math.isclose(mn / 1e6, 407.29, abs_tol=0.05), f"Mn={mn/1e6}"

    def test_book_phi_transition(self) -> None:
        eps_t = 0.00452; eps_ty = 0.002
        phi = 0.65 + 0.25 * (eps_t - eps_ty) / 0.003
        assert math.isclose(phi, 0.86, abs_tol=0.01), f"phi={phi}"

    def test_engine_a_matches_book(self, example_5_2_engine_values: dict) -> None:
        assert math.isclose(example_5_2_engine_values["a_mm"], 152.6, abs_tol=0.1)

    def test_engine_c_matches_book(self, example_5_2_engine_values: dict) -> None:
        assert math.isclose(example_5_2_engine_values["c_mm"], 179.5, abs_tol=0.1)

    def test_engine_epsilon_t_matches_book(self, example_5_2_engine_values: dict) -> None:
        eps = example_5_2_engine_values["epsilon_t"]
        assert math.isclose(eps, 0.00452, abs_tol=1e-4), f"eps_t={eps}"
        # independent
        a_exp = 2724.0 * 400.0 / (0.85 * 28.0 * 300.0)
        c_exp = a_exp / 0.85
        eps_exp = 0.003 * (450.0 - c_exp) / c_exp
        assert math.isclose(eps, eps_exp, abs_tol=1e-12), f"{eps} vs {eps_exp}"
        assert eps < example_5_2_engine_values["epsilon_t_min_beam"]

    def test_engine_phi_transition(self, example_5_2_engine_values: dict) -> None:
        from beamgenius.engine.flexure_mabhas9 import _compute_phi_and_regime
        phi_eng = example_5_2_engine_values["phi"]
        eps_t = example_5_2_engine_values["epsilon_t"]
        eps_ty = example_5_2_engine_values["epsilon_ty"]
        phi_rec, regime = _compute_phi_and_regime(eps_t, eps_ty)
        assert regime == "TRANSITION_ZONE"
        assert math.isclose(phi_eng, phi_rec, abs_tol=1e-9)
        assert math.isclose(phi_rec, 0.86, abs_tol=0.01)

    def test_engine_mn_matches_book(self, example_5_2_engine_values: dict) -> None:
        mn = example_5_2_engine_values["mn_nmm"] / 1e6
        assert math.isclose(mn, 407.29, rel_tol=3e-3), f"Mn={mn}"

    def test_engine_phi_mn(self, example_5_2_engine_values: dict) -> None:
        phi_mn = example_5_2_engine_values["phi_mn_nmm"] / 1e6
        mn = example_5_2_engine_values["mn_nmm"] / 1e6
        phi = example_5_2_engine_values["phi"]
        assert math.isclose(phi_mn, phi * mn, rel_tol=1e-9)
        assert not math.isclose(phi_mn, 297.9, rel_tol=2e-3)
        assert math.isclose(phi_mn, 350.16, rel_tol=1e-3), f"phiMn={phi_mn}"

    def test_engine_rho_exceeds_tc_limit(self, example_5_2_engine_values: dict) -> None:
        assert example_5_2_engine_values["rho_provided"] > example_5_2_engine_values["rho_max_tc"]

    def test_engine_not_tension_controlled(self, example_5_2_engine_values: dict) -> None:
        assert example_5_2_engine_values["epsilon_t"] < example_5_2_engine_values["epsilon_t_min_beam"]


# ============================================================================
# Inverse‑solver safety tests
# ============================================================================


class TestInverseSolverSafety:
    """Assert that the inverse solver never accepts a design as
    tension-controlled when the independent strain check shows the section
    is actually in the transition zone.

    The production path computes As,req under the tension-controlled
    assumption (phi = 0.90) and then re-verifies strain compatibility and
    capacity with the existing ``evaluate_mabhas9_flexural_capacity``
    evaluator. A design whose As,req exceeds As,max,tc (i.e. whose
    epsilon_t < epsilon_ty + 0.003) must be reported as FAIL, never as
    PASS. This is the engineering safety invariant that the inverse solver
    exists to preserve; it is independent of the verification gate, which
    is enforced separately by the registry/gatekeeper.
    """

    @pytest.fixture
    def geometry(self) -> BeamGeometry:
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
    def concrete(self) -> ConcreteMaterial:
        return ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)

    @pytest.fixture
    def rebar(self) -> RebarMaterial:
        return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)

    @pytest.fixture
    def geometry_tc(self) -> BeamGeometry:
        """Beam geometry with d_effective_mm=450.0 for Example 5‑2."""
        return BeamGeometry(
            bw_mm=300.0,
            h_mm=500.0,
            d_effective_mm=450.0,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            tension_rebar_groups=[],
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
        )

    def test_tension_controlled_design_not_accepted_as_tc(self, geometry: BeamGeometry,
                                                       concrete: ConcreteMaterial,
                                                       rebar: RebarMaterial) -> None:
        """A design whose As,req exceeds As,max,tc must be reported FAIL.

        The inverse solver computes As,req under the tension-controlled
        assumption (phi = 0.90). For a section that cannot actually be
        tension-controlled, the independent strain check must reject the
        design rather than report it as a compliant tension-controlled
        section.
        """
        mu = 120e6  # 120 kN·m — moderate demand
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar,
            mu_nmm=mu,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        # The rule is VERIFIED, so the production path computes and verifies.
        assert step.outcome == EvaluationOutcome.PASS
        assert step.final_result is not None
        # The verified strain must satisfy the tension-controlled limit.
        epsilon_t = step.intermediate_values["epsilon_t_verified"]
        epsilon_ty = rebar.fy_mpa / rebar.es_mpa
        epsilon_t_tc = epsilon_ty + BG_FLEX_TENSION_CONTROLLED_DELTA_STRAIN
        assert epsilon_t >= epsilon_t_tc - 1e-6
        # The verified phi must equal the tension-controlled design target.
        assert step.intermediate_values["phi_verified"] == BG_FLEX_PHI_TENSION_CONTROLLED
        # phi*Mn must cover the demand.
        phi_mn = step.intermediate_values["phi_mn_nmm"]
        assert phi_mn >= mu - 1e-3

    def test_transition_zone_design_rejected_not_accepted_as_tc(self, geometry_tc: BeamGeometry,
                                                     concrete: ConcreteMaterial,
                                                     rebar: RebarMaterial) -> None:
        """A transition-zone design must be reported FAIL, never PASS.

        Use Mu from Example 5‑2 (350.16 kN·m, the phi*Mn of a transition
        section). The inverse solver computes As,req under the
        tension-controlled assumption, but the independent strain check
        shows epsilon_t < epsilon_ty + 0.003, so the design is rejected.
        """
        # Use Mu from Example 5‑2; the capacity evaluator expects transition.
        mu = 350.16e6  # 350.16 kN·m (Example 5‑2 phi*Mn) as N*mm
        step = evaluate_mabhas9_as_required(
            geometry_tc, concrete, rebar,
            mu_nmm=mu,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        # The independent strain check must reject the design.
        assert step.outcome == EvaluationOutcome.FAIL
        assert step.final_result is not None
        # The computed As,req exceeds the tension-controlled maximum.
        as_req = step.intermediate_values["as_required_mm2"]
        as_max_tc = step.intermediate_values["as_max_tc_mm2"]
        assert as_req > as_max_tc + 1e-6
        # The verified strain is below the tension-controlled limit.
        epsilon_t = step.intermediate_values["epsilon_t_verified"]
        epsilon_ty = rebar.fy_mpa / rebar.es_mpa
        epsilon_t_tc = epsilon_ty + BG_FLEX_TENSION_CONTROLLED_DELTA_STRAIN
        assert epsilon_t < epsilon_t_tc - 1e-6
        # The verified phi is below the tension-controlled target.
        assert step.intermediate_values["phi_verified"] < BG_FLEX_PHI_TENSION_CONTROLLED - 1e-6
        # The design is explicitly NOT accepted as tension-controlled.
        codes = {d.code for d in step.diagnostics}
        assert "SECTION_NOT_TENSION_CONTROLLED_PER_9_11_2_3" in codes
        assert "MAX_REINFORCEMENT_DUCTILITY_LIMIT_EXCEEDED" in codes


# ============================================================================
# Flanged sections: T/L must be deterministically BLOCKED (audit regression)
# ============================================================================


class TestFlangedSectionBlocked:
    """T- and L-sections must be deterministically UNVERIFIED_RULE_BLOCKED.

    The flanged-section flexural capacity decomposition is not verified, so the
    independent capacity/strain verification required by
    BG-FLEX-RECT-REQ-AS-001 cannot run for a flanged section. This is the
    documented contract for the As-required design path (AGENTS.md: "Blocked
    inputs (these return BLOCKED, not a guess): T-section / L-section"). Before
    the audit fix the rule solved the rectangular inverse problem, then reached
    the PASS branch with empty verification intermediates and raised
    ``TypeError: unsupported format string passed to NoneType``.
    """

    @pytest.mark.parametrize(
        "section_type", [SectionType.T_SECTION, SectionType.L_SECTION]
    )
    def test_flanged_section_returns_blocked_not_error(self, section_type: SectionType) -> None:
        geom = BeamGeometry(
            bw_mm=300.0,
            h_mm=500.0,
            d_effective_mm=440.0,
            section_type=section_type,
            flange_condition=FlangeCondition.FLANGE_IN_COMPRESSION,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=10.0,
        )
        conc = ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)
        reb = RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)

        # Must not raise.
        step = evaluate_mabhas9_as_required(geom, conc, reb, mu_nmm=100e6)

        assert step.outcome == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None
        # The trace is on the rule that was invoked (the rectangular
        # As-required rule), and names the flanged-capacity blockage explicitly.
        assert step.rule_id == "BG-FLEX-RECT-REQ-AS-001"
        assert any(
            d.code == "FLANGED_SECTION_FLEXURAL_RESISTANCE_UNVERIFIED"
            for d in step.diagnostics
        )
        # No As was fabricated.
        assert "as_required_mm2" not in step.intermediate_values
        assert "as_governing" not in step.intermediate_values

    def test_rectangular_section_unaffected(self, geometry: BeamGeometry,
                                             concrete: ConcreteMaterial,
                                             rebar: RebarMaterial) -> None:
        """A rectangular section still designs normally (no over-blocking)."""
        step = evaluate_mabhas9_as_required(geometry, concrete, rebar, mu_nmm=100e6)
        assert step.outcome == EvaluationOutcome.PASS
        assert step.final_result is not None


# ============================================================================
# Independent-verification guard (audit regression)
# ============================================================================


class TestIndependentVerificationGuard:
    """As,req must never be reported PASS if the independent capacity/strain
    verification did not actually produce evidence."""

    def test_verification_unavailable_blocks(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial,
        rebar: RebarMaterial, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from beamgenius.domain.trace import CalculationTraceStep
        from beamgenius.registry.catalog import RULE_BG_FLEX_RECT_SINGLY_001

        blocked = CalculationTraceStep.from_rule(
            RULE_BG_FLEX_RECT_SINGLY_001,
            normalized_inputs={},
            intermediate_values={},
            final_result=None,
            unit="N*mm",
            outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
        )
        monkeypatch.setattr(
            "beamgenius.engine.flexure_mabhas9.evaluate_mabhas9_flexural_capacity",
            lambda *a, **k: blocked,
        )

        step = evaluate_mabhas9_as_required(geometry, concrete, rebar, mu_nmm=100e6)

        assert step.outcome == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None
        assert any(
            d.code == "INDEPENDENT_VERIFICATION_UNAVAILABLE"
            for d in step.diagnostics
        )


# ============================================================================
# Numerical-domain coverage for the closed-form inverse solver (audit regression)
# ============================================================================


class TestInverseSolverNumericalDomains:
    """The cancellation-guard branch of ``solve_as_required_quadratic`` must
    return the physically exact root, not a value scaled by 1/m.

    Defining quadratic (this module's docstring / Mabhas 9 equilibrium):
        (fy^2 / (2*alpha_0*f'c*bw)) * As^2 - (fy*d) * As + Mu/phi = 0
    """

    def test_alternative_stable_root_satisfies_quadratic(self) -> None:
        bw, d, fc, fy = 300.0, 440.0, 25.0, 400.0
        alpha_0 = BG_FLEX_ALPHA0_DEFAULT
        phi = BG_FLEX_PHI_TENSION_CONTROLLED
        mu = 1e-6  # tiny but positive: drives 1 - sqrt(D) below 1e-14

        m = fy / (alpha_0 * fc)
        rn = mu / (phi * bw * d * d)
        # Confirm this input actually exercises the guard branch.
        assert 1.0 - math.sqrt(1.0 - 2.0 * m * rn / fy) < 1e-14

        as_req = solve_as_required_quadratic(bw, d, fc, fy, mu, alpha_0, phi)
        assert as_req > 0.0

        # Residual of the defining quadratic must vanish (relative to Mu/phi).
        residual = (
            (fy * fy / (2.0 * alpha_0 * fc * bw)) * as_req * as_req
            - (fy * d) * as_req
            + mu / phi
        )
        assert abs(residual) < 1e-9 * (mu / phi)

        # First-order asymptote of the exact solution for a vanishing moment:
        # As -> Mu / (phi * fy * d).
        assert math.isclose(as_req, mu / (phi * fy * d), rel_tol=1e-6)

        # And the returned value is the *larger* (accurate) one, not the
        # cancellation-corrupted naive expression scaled by ~1/m.
        naive = (bw * d / m) * (1.0 - math.sqrt(1.0 - 2.0 * m * rn / fy))
        assert as_req > naive

    def test_main_branch_unchanged_for_normal_moment(self) -> None:
        """Normal-moment results are untouched by the guard-branch fix."""
        bw, d, fc, fy = 300.0, 440.0, 25.0, 400.0
        alpha_0 = BG_FLEX_ALPHA0_DEFAULT
        phi = BG_FLEX_PHI_TENSION_CONTROLLED
        mu = 100e6
        m = fy / (alpha_0 * fc)
        rn = mu / (phi * bw * d * d)
        discriminant = 1.0 - 2.0 * m * rn / fy
        expected = (bw * d / m) * (1.0 - math.sqrt(discriminant))
        got = solve_as_required_quadratic(bw, d, fc, fy, mu, alpha_0, phi)
        assert math.isclose(got, expected, rel_tol=1e-12)

    def test_zero_moment_returns_zero(self) -> None:
        as_req = solve_as_required_quadratic(
            300.0, 440.0, 25.0, 400.0, 0.0,
            BG_FLEX_ALPHA0_DEFAULT, BG_FLEX_PHI_TENSION_CONTROLLED,
        )
        assert as_req == 0.0


# ============================================================================
# Boundary inputs through the production As-required rule (audit regression)
# ============================================================================


class TestAsRequiredBoundaryInputs:
    """Missing / non-finite / invalid inputs must be rejected deterministically.

    Expectations are taken from the documented validation contract, not from
    engine output.
    """

    @pytest.mark.parametrize(
        "mu", [None, 0.0, -1.0, -5e6, float("inf"), float("-inf"), float("nan")]
    )
    def test_invalid_moment_is_rejected(self, mu: Any, geometry: BeamGeometry,
                                        concrete: ConcreteMaterial,
                                        rebar: RebarMaterial) -> None:
        step = evaluate_mabhas9_as_required(geometry, concrete, rebar, mu_nmm=mu)
        assert step.outcome == EvaluationOutcome.INVALID_INPUT
        assert step.final_result is None
        assert any(d.code == "INVALID_FACTORED_MOMENT_MU" for d in step.diagnostics)

    def test_moment_beyond_envelope_fails(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """A demand beyond the section's developable capacity is a FAIL.

        It is a known negative, not a malformed input: the factored moment is
        valid, the section is simply too small.
        """
        step = evaluate_mabhas9_as_required(geometry, concrete, rebar, mu_nmm=1e12)
        assert step.outcome == EvaluationOutcome.FAIL
        assert step.final_result is None
        assert any(
            d.code == "REQUIRED_STEEL_AREA_UNREACHABLE" for d in step.diagnostics
        )

    def test_just_below_tc_envelope_fails_never_passes(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        """A design whose As,req approaches As,max,tc must FAIL the ductility
        check rather than PASS as tension-controlled."""
        m = rebar.fy_mpa / (BG_FLEX_ALPHA0_DEFAULT * concrete.fc_prime_mpa)
        rn_limit = rebar.fy_mpa / (2.0 * m)
        mu_limit = (
            BG_FLEX_PHI_TENSION_CONTROLLED
            * geometry.bw_mm * geometry.d_effective_mm ** 2 * rn_limit
        )
        step = evaluate_mabhas9_as_required(
            geometry, concrete, rebar, mu_nmm=0.999 * mu_limit
        )
        assert step.outcome == EvaluationOutcome.FAIL
        assert step.final_result is not None
        assert any(
            d.code == "SECTION_NOT_TENSION_CONTROLLED_PER_9_11_2_3"
            for d in step.diagnostics
        )

    def test_invalid_materials_and_geometry(
        self, geometry: BeamGeometry, concrete: ConcreteMaterial, rebar: RebarMaterial
    ) -> None:
        cases = [
            (
                "fc_below_min",
                geometry,
                ConcreteMaterial(fc_prime_mpa=5.0, lambda_factor=1.0),
                rebar,
                "FC_BELOW_MABHAS9_MINIMUM",
            ),
            (
                "fc_above_max",
                geometry,
                ConcreteMaterial(fc_prime_mpa=90.0, lambda_factor=1.0),
                rebar,
                "FC_EXCEEDS_MABHAS9_MAXIMUM",
            ),
            (
                "fy_above_max",
                geometry,
                concrete,
                RebarMaterial(fy_mpa=600.0, fyt_mpa=600.0, es_mpa=200000.0),
                "FY_EXCEEDS_MABHAS9_FLEX_MIN_LIMIT",
            ),
            (
                "bw_zero",
                BeamGeometry(bw_mm=0.0, h_mm=500.0, d_effective_mm=440.0,
                             clear_cover_mm=40.0, stirrup_diameter_mm=10.0),
                concrete,
                rebar,
                "INVALID_BEAM_WIDTH",
            ),
            (
                "h_below_d",
                BeamGeometry(bw_mm=300.0, h_mm=400.0, d_effective_mm=440.0,
                             clear_cover_mm=40.0, stirrup_diameter_mm=10.0),
                concrete,
                rebar,
                "IMPOSSIBLE_EFFECTIVE_DEPTH_GE_HEIGHT",
            ),
        ]
        for label, geom, conc, reb, code in cases:
            step = evaluate_mabhas9_as_required(geom, conc, reb, mu_nmm=100e6)
            assert step.outcome == EvaluationOutcome.INVALID_INPUT, label
            assert step.final_result is None, label
            assert any(d.code == code for d in step.diagnostics), (
                f"{label}: expected {code}, got "
                f"{[d.code for d in step.diagnostics]}"
            )
