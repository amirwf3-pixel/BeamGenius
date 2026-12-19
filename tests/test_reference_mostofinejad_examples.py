"""Isolated textbook regression tests for Mostofinejad Vol. 1 Chapter 5."""

from __future__ import annotations

import pytest

from beamgenius.domain import (
    BeamGeometry,
    ConcreteMaterial,
    EvaluationOutcome,
    JurisdictionMode,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.engine import (
    evaluate_longitudinal_bar_clear_spacing,
    evaluate_mabhas9_as_required,
    evaluate_mabhas9_flexural_capacity,
    evaluate_mabhas9_phi_factor,
)
from beamgenius.rebar import evaluate_rebar_combination
from beamgenius.reference import (
    evaluate_mostofinejad_eq_5_46_kn,
    evaluate_mostofinejad_eq_5_47_bd2,
    evaluate_mostofinejad_eq_5_48a_d_estimate,
    evaluate_mostofinejad_eq_5_48b_d_estimate,
    evaluate_mostofinejad_eq_5_49_alpha1,
    evaluate_mostofinejad_eq_5_50_beta1,
    evaluate_mostofinejad_eq_5_54_a,
    evaluate_mostofinejad_eq_5_55_mr,
    evaluate_mostofinejad_eq_5_56_mr_rho,
    evaluate_mostofinejad_eq_5_61_check,
    solve_mostofinejad_cs_form_rho,
    solve_mostofinejad_flexural_steel_from_kn,
)


def test_mostofinejad_example_5_1_exact_values() -> None:
    """Mostofinejad Vol. 1 Example 5-1 (printed p. 193; PDF p. 204).

    Source evidence: ``docs/MOSTOFINEJAD_EXAMPLE_5_1_SOURCE_VERIFICATION.md``,
    visually inspected from
    ``phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-204.jpg``
    (printed folio ``۱۹۳``). The underlying Mabhas 9 coefficients were also
    visually verified (Eq. 9-8-2 alpha_0, Eq. 9-8-3-ب beta_1, Table 9-7-2 phi).

    Book inputs (printed p. 193):
        b = 300 mm, d = 450 mm, As = 2121 mm^2 (3Φ30),
        f'c = 28 MPa, fy = 400 MPa.

    Book reported results:
        a = 118.8 mm, c = 139.8 mm, epsilon_t = 0.0067,
        tension-controlled -> phi = 0.90,
        Mn = 331.03 kN*m (= 331.03e6 N*mm), phi*Mn = 297.9 kN*m.

    This test drives the production capacity path
    (``evaluate_mabhas9_flexural_capacity`` -> ``BG-FLEX-RECT-SINGLY-001``); it
    does not re-derive the expected result in test code. The engine evaluates the
    exact Mabhas 9 equilibrium form
    ``Mn = As*fy*(d - a/2)`` with ``a = As*fy/(alpha_0*f'c*b)``, so its Mn
    lands ~0.11% above the book's printed value (book uses the rounded ACI
    ``0.59`` coefficient and a rounded rho = 0.0157). That documented
    difference is asserted within a 0.2% tolerance and is NOT silently
    reconciled; the exact engine magnitudes are asserted separately.
    """
    # h_mm is not reported by the book and does not enter this calculation
    # (d is supplied explicitly; the capacity expression depends only on
    # bw, d, As, fy, f'c). It is set > d purely to satisfy the geometry
    # container's positive-depth invariant.
    geometry = BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0)
    concrete = ConcreteMaterial(fc_prime_mpa=28.0)
    rebar = RebarMaterial(fy_mpa=400.0, es_mpa=200_000.0)

    step = evaluate_mabhas9_flexural_capacity(
        geometry,
        concrete,
        rebar,
        as_provided_mm2=2121.0,
    )

    # Actual relevant calculation path.
    assert step.rule_id == "BG-FLEX-RECT-SINGLY-001"
    assert step.outcome == EvaluationOutcome.COMPUTED
    assert step.final_result is not None

    iv = step.intermediate_values

    # --- Source inputs echoed by the trace --------------------------------
    assert iv["as_provided_mm2"] == pytest.approx(2121.0)
    assert iv["d_effective_mm"] == pytest.approx(450.0)
    # Eq. (9-8-2): alpha_0 = 0.85 for f'c <= 55 MPa.
    assert iv["alpha_0"] == pytest.approx(0.85)
    # Eq. (9-8-3-ب): beta_1 = 0.85 for f'c <= 28 MPa.
    assert iv["beta_1"] == pytest.approx(0.85)
    assert iv["epsilon_cu"] == pytest.approx(0.003)

    # --- Intermediate values vs. the book (printed p. 193) ----------------
    # a = As*fy/(alpha_0*f'c*b): exact 118.8235 mm; book prints 118.8 mm.
    # Tolerance: the book value is reported to 1 decimal place (abs 0.05 mm);
    # the exact-form value is asserted to 4 significant figures (rel 1e-4).
    assert iv["a_mm"] == pytest.approx(118.8235, rel=1e-4)
    assert iv["a_mm"] == pytest.approx(118.8, abs=0.05)
    # c = a/beta_1: exact 139.7924 mm; book prints 139.8 mm.
    assert iv["c_mm"] == pytest.approx(139.7924, rel=1e-4)
    assert iv["c_mm"] == pytest.approx(139.8, abs=0.05)
    # epsilon_t = eps_cu*(dt - c)/c: exact 0.0066572; book prints 0.0067.
    # Tolerance: book rounds to 2 significant figures (abs 1e-4).
    assert iv["epsilon_t"] == pytest.approx(0.0066572, rel=1e-3)
    assert iv["epsilon_t"] == pytest.approx(0.0067, abs=1e-4)
    # epsilon_t = 0.0067 > epsilon_ty + 0.003 = 0.005 -> tension-controlled,
    # phi = 0.90 (Mabhas 9 Table 9-7-2). Exact value, no tolerance needed.
    assert step.normalized_inputs["strain_regime"] == "TENSION_CONTROLLED"
    assert iv["phi"] == pytest.approx(0.90)
    # rho = As/(b*d) = 0.015711; book prints 0.0157.
    assert iv["rho_provided"] == pytest.approx(0.0157, abs=5e-5)

    # --- Reported results vs. the book ------------------------------------
    # Exact Mabhas 9 equilibrium form (engine path).
    assert iv["mn_nmm"] == pytest.approx(331.375e6, rel=1e-4)
    assert iv["phi_mn_nmm"] == pytest.approx(298.238e6, rel=1e-4)
    # Book's printed values (Mn = 331.03 kN*m, phi*Mn = 297.9 kN*m). The
    # documented ~0.11% formulation difference is captured by rel=2e-3.
    assert iv["mn_nmm"] == pytest.approx(331.03e6, rel=2e-3)
    assert iv["phi_mn_nmm"] == pytest.approx(297.9e6, rel=2e-3)
    # final_result is the design flexural resistance phi*Mn.
    assert step.final_result == pytest.approx(iv["phi_mn_nmm"], rel=1e-12)

    # --- Independent source arithmetic (book's own formulas, not engine) --
    # rho_b = 0.85*beta_1*(f'c/fy)*(600/(600+fy)) = 0.03035 (book prints
    # 0.0303); rho = 0.0157 < rho_b -> under-reinforced, confirming the
    # ductile regime. Note this balanced ratio is a distinct quantity from the
    # engine's tension-controlled limit rho_max_tc and the two are not equated.
    rho_b = 0.85 * 0.85 * (28.0 / 400.0) * (600.0 / (600.0 + 400.0))
    assert rho_b == pytest.approx(0.0303, abs=1e-4)
    assert iv["rho_provided"] < rho_b

    # --- Book bar selection: As = 3Φ30 ≈ 2121 mm^2 (pure geometry) --------
    import math

    area_3_phi30 = 3.0 * math.pi * (30.0 / 2.0) ** 2
    assert area_3_phi30 == pytest.approx(2121.0, abs=1.0)
    assert round(area_3_phi30) == 2121


def test_mostofinejad_example_5_2_transition_zone() -> None:
    """Mostofinejad Vol. 1 Example 5-2 (printed p. 194; PDF p. 205).

    Source evidence: ``docs/PHASE2G_H24_2_FLEXURAL_AS_VERIFICATION.md``
    sections 3.2 and 5.2, visually inspected from
    ``phase2h-source-flexure-rendered/Mostofinejad/mostofinejad_flex_base-205.jpg``
    (printed folio ``۱۹۴``). The governing phi limits/interpolation are Mabhas 9
    Table 9-7-2 and Clause 9-7-4-4 (Eqs. 9-7-10-الف/ب), verified on printed
    pp. 107-109.

    Book inputs (the same section as Example 5-1): b = 300 mm, d = 450 mm,
    As = 2724 mm^2, f'c = 28 MPa, fy = 400 MPa. Book reported results
    (printed p. 194): a = 152.6 mm, c = 179.5 mm, rho = 0.0202, eps_t = 0.00452,
    Mn = 407.29 kN*m. The source states 0.002 < eps_t < 0.005, i.e. the section
    is in the transition zone, and that phi "must be obtained by interpolation";
    with the printed eps_t the interpolated value is
    phi = 0.65 + 0.25*(0.00452 - 0.002)/0.003 = 0.860, giving the derived
    phi*Mn = 0.86 * 407.29 = 350.3 kN*m. (The 297.9 kN*m printed on the same
    page belongs to Example 5-1.)

    This test drives the production capacity path
    (``evaluate_mabhas9_flexural_capacity`` -> ``BG-FLEX-RECT-SINGLY-001``) and
    the public strength-reduction-factor rule
    (``evaluate_mabhas9_phi_factor`` -> ``BG-FLEX-PHI-FACTOR``), including the
    verified Table 9-7-2 endpoints. Printed source values are asserted
    separately from the engine's unrounded results.
    """
    geometry = BeamGeometry(bw_mm=300.0, h_mm=500.0, d_effective_mm=450.0)
    concrete = ConcreteMaterial(fc_prime_mpa=28.0)
    rebar = RebarMaterial(fy_mpa=400.0, es_mpa=200_000.0)

    step = evaluate_mabhas9_flexural_capacity(
        geometry,
        concrete,
        rebar,
        as_provided_mm2=2724.0,
    )

    # --- Production path provenance ---------------------------------------
    assert step.rule_id == "BG-FLEX-RECT-SINGLY-001"
    # The section is not tension-controlled (eps_t < eps_ty + 0.003), so the
    # capacity check reports FAIL per Clause 9-11-2-3 (not a PASS).
    assert step.outcome == EvaluationOutcome.FAIL
    assert "MAX_REINFORCEMENT_DUCTILITY_LIMIT_EXCEEDED" in {
        d.code for d in step.diagnostics
    }
    assert step.final_result is not None

    iv = step.intermediate_values

    # --- Source inputs echoed by the trace --------------------------------
    assert iv["as_provided_mm2"] == pytest.approx(2724.0)
    assert iv["d_effective_mm"] == pytest.approx(450.0)
    assert iv["alpha_0"] == pytest.approx(0.85)
    assert iv["beta_1"] == pytest.approx(0.85)

    # --- Intermediate values vs. the book (printed p. 194) ----------------
    # a = As*fy/(alpha_0*f'c*b): exact 152.6050 mm; book prints 152.6 (1 dp).
    assert iv["a_mm"] == pytest.approx(152.605, rel=1e-5)
    assert iv["a_mm"] == pytest.approx(152.6, abs=0.05)
    # c = a/beta_1: exact 179.5353 mm; book prints 179.5.
    assert iv["c_mm"] == pytest.approx(179.535, rel=1e-5)
    assert iv["c_mm"] == pytest.approx(179.5, abs=0.05)
    # eps_t = eps_cu*(dt - c)/c: exact 0.0045194; book prints 0.00452.
    assert iv["epsilon_t"] == pytest.approx(0.0045194, rel=1e-4)
    assert iv["epsilon_t"] == pytest.approx(0.00452, abs=1e-5)
    # rho = As/(b*d): exact 0.0201778; book prints 0.0202.
    assert iv["rho_provided"] == pytest.approx(0.0201778, rel=1e-4)
    assert iv["rho_provided"] == pytest.approx(0.0202, abs=5e-5)

    # --- Strain-regime classification -------------------------------------
    # 0.002 < eps_t < 0.005 -> transition zone (the source's own criterion).
    eps_ty = iv["epsilon_ty"]
    assert eps_ty == pytest.approx(0.002)
    assert eps_ty < iv["epsilon_t"] < eps_ty + 0.003
    assert step.normalized_inputs["strain_regime"] == "TRANSITION_ZONE"

    # --- phi: Mabhas 9 Table 9-7-2 endpoints + Clause 9-7-4-4 interpolation
    # Verified endpoints for a tied beam (BG-FLEX-PHI-FACTOR).
    phi_cc = evaluate_mabhas9_phi_factor(eps_ty, rebar)
    assert phi_cc.outcome == EvaluationOutcome.COMPUTED
    assert phi_cc.final_result == pytest.approx(0.65)  # compression-controlled
    assert phi_cc.normalized_inputs["strain_regime"] == "COMPRESSION_CONTROLLED"
    phi_tc = evaluate_mabhas9_phi_factor(eps_ty + 0.003, rebar)
    assert phi_tc.final_result == pytest.approx(0.90)  # tension-controlled
    assert phi_tc.normalized_inputs["strain_regime"] == "TENSION_CONTROLLED"
    assert phi_tc.intermediate_values["epsilon_t_tension_controlled_limit"] == (
        pytest.approx(0.005)
    )

    # Interpolated phi at the section's eps_t, via the public rule.
    phi_step = evaluate_mabhas9_phi_factor(iv["epsilon_t"], rebar)
    assert phi_step.normalized_inputs["strain_regime"] == "TRANSITION_ZONE"
    assert phi_step.final_result == pytest.approx(iv["phi"], rel=1e-12)
    # Source-derived interpolation from the printed eps_t = 0.00452 -> 0.860.
    assert iv["phi"] == pytest.approx(0.860, abs=5e-3)
    assert iv["phi"] == pytest.approx(0.85995, rel=1e-4)

    # --- Reported results vs. the book ------------------------------------
    # Exact Mabhas 9 equilibrium form (engine path).
    assert iv["mn_nmm"] == pytest.approx(407.181e6, rel=1e-4)
    assert iv["phi_mn_nmm"] == pytest.approx(350.155e6, rel=1e-4)
    # Book printed Mn = 407.29 kN*m (rounded-rho ACI 0.59 form); diff ~0.027%.
    assert iv["mn_nmm"] == pytest.approx(407.29e6, rel=3e-3)
    # Source-derived phi*Mn = 0.86 * 407.29 = 350.3 kN*m.
    assert iv["phi_mn_nmm"] == pytest.approx(350.3e6, rel=3e-3)
    # final_result is the design flexural resistance phi*Mn.
    assert step.final_result == pytest.approx(iv["phi_mn_nmm"], rel=1e-12)

    # --- Independent source arithmetic (book's own formulas) --------------
    # rho_b = 0.85*beta_1*(f'c/fy)*(600/(600+fy)) = 0.03035 (book 0.0303);
    # rho = 0.0202 < rho_b -> under-reinforced, as the source states.
    rho_b = 0.85 * 0.85 * (28.0 / 400.0) * (600.0 / (600.0 + 400.0))
    assert rho_b == pytest.approx(0.0303, abs=1e-4)
    assert iv["rho_provided"] < rho_b
    # The source also reports rho_max = 0.364*beta_1*f'c/fy = 0.0217 and
    # a/dt = 0.339 < a_max/dt = 0.364. Note the book's rho_max is stated on its
    # own (ACI 0.364) terms; the engine exposes a distinct tension-controlled
    # limit rho_max_tc and the two are deliberately not equated.
    rho_max_book = 0.364 * 0.85 * 28.0 / 400.0
    assert rho_max_book == pytest.approx(0.0217, abs=5e-5)
    assert (iv["a_mm"] / 450.0) == pytest.approx(0.339, abs=5e-4)


def test_mostofinejad_example_5_5_as_required_source_fidelity() -> None:
    """Mostofinejad Vol. 1 Example 5-5 (printed pp. 201-202; PDF pp. 212-213).

    Source evidence: ``docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md``, a
    read-only audit of the rendered pages
    ``docs/source_evidence/mostofinejad/page-0212.png`` and ``page-0213.png``
    (printed folios ``۲۰۱``, ``۲۰۲``, verified via top-right page footers). The
    governing Mabhas 9 provisions (Table 9-7-2, Eq. 9-8-2, Eq. 9-8-3-ب,
    §9-11-5-1) were visually verified separately and are cited by that audit.

    This is the *As-required inverse design* example. Book printed inputs
    (p. 201): b = 400 mm, h = 500 mm, Mu = 240 kN*m, f'c = 35 MPa, fy = 400 MPa.
    Book printed results: d = 435 mm (Eq. 5-48a, single tension layer),
    m = fy/(0.85 f'c) = 13.45, Rn = Mu/(phi b d^2) = 3.52 MPa, rho = 0.0094,
    **As,req = 1636 mm^2**, tension-controlled, phi = 0.90, plus the bar options
    2Φ25+1Φ30 = 1689 mm^2 and 3Φ28 = 1847 mm^2.

    This test drives the production inverse-design path
    (``evaluate_mabhas9_as_required`` -> ``BG-FLEX-RECT-REQ-AS-001``). The
    rule and its closed-form quadratic are sourced from Mabhas 9
    (Eq. 9-8-1-الف); the Mostofinejad example is used as an independent
    methodology cross-check only. Its 0.85 stress block coincides with the
    Mabhas 9 ``alpha_0 = 0.85`` for f'c <= 55 MPa, so the two are numerically
    comparable here without substituting models.

    The book's internal ``rho_cl`` inconsistency (0.0223 with beta_1 = 0.80 vs
    0.0227 with beta_1 = 0.85 on the same page) is preserved and not
    reconciled. Book-printed, source-derived, and unrounded engine values are
    kept explicitly separate.
    """
    geometry = BeamGeometry(bw_mm=400.0, h_mm=500.0, d_effective_mm=435.0)
    concrete = ConcreteMaterial(fc_prime_mpa=35.0)
    rebar = RebarMaterial(fy_mpa=400.0, es_mpa=200_000.0)
    mu_nmm = 240.0e6

    step = evaluate_mabhas9_as_required(geometry, concrete, rebar, mu_nmm=mu_nmm)

    # --- Production-path provenance ---------------------------------------
    assert step.rule_id == "BG-FLEX-RECT-REQ-AS-001"
    assert step.outcome == EvaluationOutcome.PASS
    assert not step.diagnostics
    assert step.normalized_inputs["strain_regime_assumed"] == "TENSION_CONTROLLED"
    assert step.final_result is not None

    iv = step.intermediate_values

    # --- Inputs and Mabhas 9 stress-block parameters ----------------------
    assert iv["bw_mm"] == pytest.approx(400.0)
    assert iv["d_effective_mm"] == pytest.approx(435.0)
    # Eq. (9-8-2): alpha_0 = 0.85 for f'c <= 55 MPa.
    assert iv["alpha_0"] == pytest.approx(0.85)
    # Eq. (9-8-3-ب): beta_1 = 0.85 - 0.05(f'c - 28)/7 = 0.80 at f'c = 35 MPa.
    assert iv["beta_1"] == pytest.approx(0.80)
    # Tension-controlled design target (Table 9-7-2).
    assert iv["phi_design_target"] == pytest.approx(0.90)
    assert iv["epsilon_ty"] == pytest.approx(0.002)
    assert iv["epsilon_t_tension_controlled_limit"] == pytest.approx(0.005)

    # --- Required steel: book printed vs. engine unrounded ----------------
    # Engine closed-form As,req = 1635.9731 mm^2; book prints 1636 mm^2 (from
    # its rounded m/Rn/rho). Difference 0.027 mm^2 (~0.0016%).
    assert iv["as_required_mm2"] == pytest.approx(1635.9731, rel=1e-5)
    assert iv["as_required_mm2"] == pytest.approx(1636.0, abs=0.5)
    assert step.final_result == pytest.approx(iv["as_required_mm2"], rel=1e-12)

    # --- Book's own printed calculation sequence (source arithmetic) ------
    # m = fy/(0.85 f'c) = 13.4454 -> book prints 13.45 (2 dp).
    assert 400.0 / (0.85 * 35.0) == pytest.approx(13.45, abs=0.01)
    # Rn = Mu/(phi b d^2) = 3.5231 MPa -> book prints 3.52 (2 dp).
    assert mu_nmm / (0.90 * 400.0 * 435.0 ** 2) == pytest.approx(3.52, abs=0.01)
    # As from the book's *printed* rho = 0.0094: 0.0094*400*435 = 1635.6 -> 1636.
    as_from_printed_rho = 0.0094 * 400.0 * 435.0
    assert as_from_printed_rho == pytest.approx(1635.6, abs=0.1)
    assert round(as_from_printed_rho) == 1636
    assert round(iv["as_required_mm2"]) == 1636

    # --- Minimum steel (Mabhas 9 §9-11-5-1; not computed by the book) -----
    # As,min = max(0.25 sqrt(f'c) bw d / fy, 1.4 bw d / fy) = 643.37 mm^2.
    assert iv["as_min_mm2"] == pytest.approx(643.374, rel=1e-5)
    assert iv["as_min_mm2"] == pytest.approx(643.37, abs=0.05)
    # As,req governs -> the design area is the required area, not the minimum.
    assert iv["as_governing"] == "As,req"
    assert iv["as_required_mm2"] > iv["as_min_mm2"]

    # --- Independent capacity / strain verification -----------------------
    # Engine-derived via the capacity path (Clause 9-11-2-3): a = 54.99 mm,
    # c = 68.74 mm, eps_t = 0.01599 -> tension-controlled, phi = 0.90.
    assert iv["phi_verified"] == pytest.approx(0.90)
    assert iv["epsilon_t_verified"] == pytest.approx(0.0159850, rel=1e-4)
    assert iv["epsilon_t_verified"] >= iv["epsilon_t_tension_controlled_limit"]
    # phi*Mn equals the demand Mu (240.00 kN*m) exactly by design.
    assert iv["phi_mn_nmm"] == pytest.approx(240.0e6, rel=1e-6)
    assert iv["phi_mn_nmm"] >= mu_nmm - 1e-3

    # --- Tension-control limit: engine vs. the book's rho_cl --------------
    # Engine tension-controlled steel limit as_max_tc = 3882.375 mm^2 ->
    # rho_max_tc = as_max_tc/(b*d) = 0.02231, matching the book's printed
    # rho_cl = 0.0223 (beta_1 = 0.80). The book separately prints rho_cl =
    # 0.0227 (beta_1 = 0.85) on the same page; that internal inconsistency is
    # recorded here and deliberately NOT equated to the engine value.
    assert iv["as_max_tc_mm2"] == pytest.approx(3882.375, rel=1e-5)
    rho_max_tc = iv["as_max_tc_mm2"] / (400.0 * 435.0)
    assert rho_max_tc == pytest.approx(0.0223, abs=5e-5)


def test_mostofinejad_example_5_5_regression() -> None:
    """Mostofinejad Vol. 1 Example 5-5 (PDF pp. 212-213, Printed pp. 201-202).

    Given:
        b = 400 mm, h = 500 mm, Mu = 240 kN*m, f'c = 35 MPa, fy = 400 MPa, 1 layer.
    Expected textbook values:
        d = 435 mm (from Eq. 5-48-a)
        As ≈ 1636 mm^2
        2Φ25 + 1Φ30 ≈ 1689 mm^2
        3Φ28 ≈ 1847 mm^2
    """
    mode = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY
    step_d = evaluate_mostofinejad_eq_5_48a_d_estimate(500.0, jurisdiction_mode=mode)
    assert step_d.outcome == EvaluationOutcome.COMPUTED
    assert step_d.final_result == pytest.approx(435.0, rel=1e-12)

    step_47, step_46 = solve_mostofinejad_flexural_steel_from_kn(
        b_mm=400.0,
        d_mm=435.0,
        mu_nmm=240.0e6,
        fc_prime_mpa=35.0,
        fy_mpa=400.0,
        phi=0.90,
        jurisdiction_mode=mode,
    )
    assert step_47.outcome == EvaluationOutcome.COMPUTED
    assert step_46.outcome == EvaluationOutcome.COMPUTED
    assert step_46.final_result is not None
    assert round(step_46.final_result) == 1636
    assert step_46.final_result == pytest.approx(1636.33, abs=0.5)

    # Candidate 1: 2Φ25 + 1Φ30 ≈ 1689 mm^2
    cand_1 = evaluate_rebar_combination(
        (
            RebarGroup(bar_diameter_mm=25.0, bar_count=2),
            RebarGroup(bar_diameter_mm=30.0, bar_count=1),
        ),
        target_area_mm2=step_46.final_result,
    )
    assert round(cand_1.total_area_mm2) == 1689
    assert cand_1.constructability_verified is False

    # Candidate 2: 3Φ28 ≈ 1847 mm^2
    cand_2 = evaluate_rebar_combination(
        (RebarGroup(bar_diameter_mm=28.0, bar_count=3),),
        target_area_mm2=step_46.final_result,
    )
    assert round(cand_2.total_area_mm2) == 1847
    assert cand_2.constructability_verified is False


def test_mostofinejad_example_5_6_main_and_alternative_regression() -> None:
    """Mostofinejad Vol. 1 Example 5-6 (PDF pp. 213-216, Printed pp. 202-205).

    Main case:
        b = 350 mm, h = 600 mm, d = 535 mm, M_max = 401.6 kN*m, f'c = 28 MPa, fy = 350 MPa.
        Reported As ≈ 2659 mm^2, selection 4Φ30 = 2827 mm^2.

    Alternative case:
        b = 300 mm, h = 550 mm, d = 485 mm.
        Reported As ≈ 3056 mm^2, 4Φ32 = 3217 mm^2, 3Φ36 = 3054 mm^2.
    """
    mode = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY

    # Main case d estimate (600 - 65 = 535 mm)
    step_d_main = evaluate_mostofinejad_eq_5_48a_d_estimate(600.0, jurisdiction_mode=mode)
    assert step_d_main.final_result == pytest.approx(535.0)

    # Unrounded calculation and textbook-rounded rho = 0.0142 calculation
    _, step_main_unrounded = solve_mostofinejad_flexural_steel_from_kn(
        b_mm=350.0,
        d_mm=535.0,
        mu_nmm=401.6e6,
        fc_prime_mpa=28.0,
        fy_mpa=350.0,
        phi=0.90,
        jurisdiction_mode=mode,
    )
    assert step_main_unrounded.final_result == pytest.approx(2659.0, rel=0.002)

    _, step_main_textbook = solve_mostofinejad_flexural_steel_from_kn(
        b_mm=350.0,
        d_mm=535.0,
        mu_nmm=401.6e6,
        fc_prime_mpa=28.0,
        fy_mpa=350.0,
        phi=0.90,
        rho_override=0.0142,
        jurisdiction_mode=mode,
    )
    assert step_main_textbook.final_result is not None
    assert round(step_main_textbook.final_result) == 2659

    cand_4_30 = evaluate_rebar_combination(
        (RebarGroup(bar_diameter_mm=30.0, bar_count=4),),
        target_area_mm2=2659.0,
    )
    assert round(cand_4_30.total_area_mm2) == 2827
    assert cand_4_30.constructability_verified is False

    # Alternative case: b = 300 mm, h = 550 mm -> d = 550 - 65 = 485 mm
    step_d_alt = evaluate_mostofinejad_eq_5_48a_d_estimate(550.0, jurisdiction_mode=mode)
    assert step_d_alt.final_result == pytest.approx(485.0)

    _, step_alt_textbook = solve_mostofinejad_flexural_steel_from_kn(
        b_mm=300.0,
        d_mm=485.0,
        mu_nmm=395.8e6,
        fc_prime_mpa=28.0,
        fy_mpa=350.0,
        phi=0.90,
        rho_override=0.0210,
        jurisdiction_mode=mode,
    )
    assert step_alt_textbook.final_result is not None
    assert round(step_alt_textbook.final_result) == 3056

    cand_4_32 = evaluate_rebar_combination(
        (RebarGroup(bar_diameter_mm=32.0, bar_count=4),),
        target_area_mm2=3056.0,
    )
    assert round(cand_4_32.total_area_mm2) == 3217
    assert cand_4_32.constructability_verified is False

    cand_3_36 = evaluate_rebar_combination(
        (RebarGroup(bar_diameter_mm=36.0, bar_count=3),),
        target_area_mm2=3056.0,
    )
    assert round(cand_3_36.total_area_mm2) == 3054
    assert cand_3_36.constructability_verified is False

    # Confirm spacing constructability check is explicitly UNVERIFIED_RULE_BLOCKED
    spacing_step = evaluate_longitudinal_bar_clear_spacing(
        BeamGeometry(
            bw_mm=300.0,
            h_mm=550.0,
            d_effective_mm=485.0,
            tension_rebar_groups=cand_4_32.groups,
        )
    )
    assert spacing_step.outcome == EvaluationOutcome.UNVERIFIED_RULE_BLOCKED


def test_permitted_csa_reference_equations_consistency_and_jurisdiction_block() -> None:
    mode = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY
    fc = 35.0
    fy = 400.0
    b = 400.0
    d = 435.0
    as_mm2 = 1800.0
    rho = as_mm2 / (b * d)
    phi_c = 0.65
    phi_s = 0.85

    step_a1 = evaluate_mostofinejad_eq_5_49_alpha1(fc, jurisdiction_mode=mode)
    step_b1 = evaluate_mostofinejad_eq_5_50_beta1(fc, jurisdiction_mode=mode)
    assert step_a1.outcome == EvaluationOutcome.COMPUTED
    assert step_b1.outcome == EvaluationOutcome.COMPUTED
    assert step_a1.final_result == pytest.approx(0.85 - 0.0015 * 35.0)
    assert step_b1.final_result == pytest.approx(0.97 - 0.0025 * 35.0)

    # Lower-bound clamp at 0.67 for high f'c
    assert evaluate_mostofinejad_eq_5_49_alpha1(150.0, jurisdiction_mode=mode).final_result == pytest.approx(0.67)
    assert evaluate_mostofinejad_eq_5_50_beta1(150.0, jurisdiction_mode=mode).final_result == pytest.approx(0.67)

    alpha_1 = step_a1.final_result
    assert alpha_1 is not None

    step_54 = evaluate_mostofinejad_eq_5_54_a(
        as_mm2=as_mm2,
        fy_mpa=fy,
        fc_prime_mpa=fc,
        b_mm=b,
        alpha_1=alpha_1,
        phi_s=phi_s,
        phi_c=phi_c,
        jurisdiction_mode=mode,
    )
    assert step_54.outcome == EvaluationOutcome.COMPUTED
    assert step_54.final_result is not None

    step_55 = evaluate_mostofinejad_eq_5_55_mr(
        as_mm2=as_mm2,
        fy_mpa=fy,
        d_mm=d,
        a_mm=step_54.final_result,
        phi_s=phi_s,
        jurisdiction_mode=mode,
    )
    step_56 = evaluate_mostofinejad_eq_5_56_mr_rho(
        rho=rho,
        fy_mpa=fy,
        fc_prime_mpa=fc,
        b_mm=b,
        d_mm=d,
        alpha_1=alpha_1,
        phi_s=phi_s,
        phi_c=phi_c,
        jurisdiction_mode=mode,
    )
    assert step_55.outcome == EvaluationOutcome.COMPUTED
    assert step_56.outcome == EvaluationOutcome.COMPUTED
    # Eq. (5-55) and Eq. (5-56) must yield identical Mr
    assert step_55.final_result == pytest.approx(step_56.final_result, rel=1e-12)

    assert step_55.final_result is not None
    step_61_pass = evaluate_mostofinejad_eq_5_61_check(
        mf_nmm=240.0e6, mr_nmm=step_55.final_result, jurisdiction_mode=mode
    )
    assert step_61_pass.outcome == EvaluationOutcome.PASS

    step_61_fail = evaluate_mostofinejad_eq_5_61_check(
        mf_nmm=300.0e6, mr_nmm=step_55.final_result, jurisdiction_mode=mode
    )
    assert step_61_fail.outcome == EvaluationOutcome.FAIL

    # Calling any reference equation in MABHAS_9_COMPLIANCE returns JURISDICTION_BLOCKED
    mabhas_mode = JurisdictionMode.MABHAS_9_COMPLIANCE
    assert (
        evaluate_mostofinejad_eq_5_46_kn(35.0, omega=0.1, jurisdiction_mode=mabhas_mode).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_47_bd2(
            kn_mpa=3.5, mu_nmm=240e6, phi=0.9, jurisdiction_mode=mabhas_mode
        ).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_48a_d_estimate(500.0, jurisdiction_mode=mabhas_mode).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_48b_d_estimate(500.0, jurisdiction_mode=mabhas_mode).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_49_alpha1(35.0, jurisdiction_mode=mabhas_mode).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_50_beta1(35.0, jurisdiction_mode=mabhas_mode).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_54_a(
            as_mm2=as_mm2,
            fy_mpa=fy,
            fc_prime_mpa=fc,
            b_mm=b,
            alpha_1=alpha_1,
            phi_s=phi_s,
            phi_c=phi_c,
            jurisdiction_mode=mabhas_mode,
        ).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_55_mr(
            as_mm2=as_mm2,
            fy_mpa=fy,
            d_mm=d,
            a_mm=50.0,
            phi_s=phi_s,
            jurisdiction_mode=mabhas_mode,
        ).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_56_mr_rho(
            rho=rho,
            fy_mpa=fy,
            fc_prime_mpa=fc,
            b_mm=b,
            d_mm=d,
            alpha_1=alpha_1,
            phi_s=phi_s,
            phi_c=phi_c,
            jurisdiction_mode=mabhas_mode,
        ).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )
    assert (
        evaluate_mostofinejad_eq_5_61_check(
            mf_nmm=200e6, mr_nmm=240e6, jurisdiction_mode=mabhas_mode
        ).outcome
        == EvaluationOutcome.JURISDICTION_BLOCKED
    )


def test_aud_02_solve_mostofinejad_flexural_steel_from_kn_defensive_input_validation() -> None:
    mode = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY
    base_kwargs = {
        "b_mm": 350.0,
        "d_mm": 535.0,
        "mu_nmm": 401.6e6,
        "fc_prime_mpa": 28.0,
        "fy_mpa": 350.0,
        "phi": 0.90,
        "jurisdiction_mode": mode,
    }

    invalid_cases = [
        {"b_mm": 0.0},
        {"d_mm": -10.0},
        {"mu_nmm": 0.0},
        {"fc_prime_mpa": 0.0},
        {"fy_mpa": 0.0},
        {"phi": 0.0},
        {"phi": 1.1},
        {"kn_override_mpa": 0.0},
        {"rho_override": -0.01},
        {"b_mm": float("nan")},
        {"d_mm": float("inf")},
    ]

    for override in invalid_cases:
        call_kwargs = {**base_kwargs, **override}
        step_47, step_46 = solve_mostofinejad_flexural_steel_from_kn(
            b_mm=float(call_kwargs["b_mm"]),  # type: ignore[arg-type]
            d_mm=float(call_kwargs["d_mm"]),  # type: ignore[arg-type]
            mu_nmm=float(call_kwargs["mu_nmm"]),  # type: ignore[arg-type]
            fc_prime_mpa=float(call_kwargs["fc_prime_mpa"]),  # type: ignore[arg-type]
            fy_mpa=float(call_kwargs["fy_mpa"]),  # type: ignore[arg-type]
            phi=float(call_kwargs["phi"]),  # type: ignore[arg-type]
            kn_override_mpa=call_kwargs.get("kn_override_mpa"),  # type: ignore[arg-type]
            rho_override=call_kwargs.get("rho_override"),  # type: ignore[arg-type]
            jurisdiction_mode=mode,
        )
        assert step_47.outcome == EvaluationOutcome.INVALID_INPUT
        assert step_46.outcome == EvaluationOutcome.INVALID_INPUT
        assert step_47.final_result is None
        assert step_46.final_result is None
        assert len(step_47.diagnostics) >= 1
        assert len(step_46.diagnostics) >= 1




def test_mostofinejad_example_5_6_alternative_mabhas9_capacity_audit() -> None:
    """Keep the textbook-method result separate from the Mabhas 9 capacity audit.

    The alternative example's printed rounded rho (0.0210) is retained as a
    methodology regression. The provided 3-36 mm bars are then checked using
    the physical effective depth inferred from the stated cover and stirrup.
    """
    mode = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY

    # Book-method calculation with the printed rounded reinforcement ratio.
    step_47, step_46 = solve_mostofinejad_flexural_steel_from_kn(
        b_mm=300.0,
        d_mm=485.0,
        mu_nmm=395.8e6,
        fc_prime_mpa=28.0,
        fy_mpa=350.0,
        phi=0.90,
        rho_override=0.0210,
        jurisdiction_mode=mode,
    )
    assert step_47.outcome == EvaluationOutcome.COMPUTED
    assert step_46.outcome == EvaluationOutcome.COMPUTED
    assert step_46.final_result == pytest.approx(3055.5, abs=1.0)

    # Independent Mabhas 9 check for the physically derived d:
    # d = 550 - 40 cover - 10 stirrup - 36/2 = 482 mm.
    geometry = BeamGeometry(
        bw_mm=300.0,
        h_mm=550.0,
        tension_rebar_groups=(RebarGroup(bar_diameter_mm=36.0, bar_count=3),),
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
    )
    step_capacity = evaluate_mabhas9_flexural_capacity(
        geometry,
        ConcreteMaterial(fc_prime_mpa=28.0),
        RebarMaterial(fy_mpa=350.0, es_mpa=200_000.0),
        mu_nmm=395.8e6,
    )

    assert step_capacity.outcome == EvaluationOutcome.FAIL
    assert step_capacity.intermediate_values["d_effective_mm"] == pytest.approx(482.0)
    assert step_capacity.intermediate_values["epsilon_t"] > 0.00475
    assert step_capacity.intermediate_values["phi_mn_nmm"] < 395.8e6
    assert any(
        diagnostic.code == "INSUFFICIENT_FLEXURAL_CAPACITY"
        for diagnostic in step_capacity.diagnostics
    )


# ============================================================================
# Mostofinejad Vol. 1 Example 5-9 (printed p. 213) — CSA-form rho solver
# Source: references/mostofinejad/مثال ها/فصل 5/5-9.png and 5-9 ب.png
# ============================================================================


class TestMostofinejadExample5_9:
    """Regression test for the CSA-form (limit-states) solution of
    Mostofinejad Vol. 1 Example 5-9 (printed p. 213).

    Inputs (visually verified from the source images):
        b = 400 mm, h = 500 mm, d = 500 - 65 = 435 mm,
        M_f = 240 kN·m (source labels the moment M_f),
        f'c = 35 MPa, fy = 400 MPa,
        phi_s = 0.85, phi_c = 0.65, alpha_1 = 0.798 (Eq. 5-49).

    Book solution (printed p. 213):
        alpha_1 = 0.798, m_f = 18.73, R_f = 3.17 MPa,
        rho = 0.0103 (displayed, rounded), rho_min = 0.0034 (rho > rho_min OK),
        beta_1 = 0.883, rho_b = 0.030 (rho < rho_max OK),
        A_s = 1792 mm^2 (from the DISPLAYED rounded rho = 0.0103),
        selection 3Φ28 = 1847 mm^2.

    Rounding note: the book's printed A_s = 1792 mm^2 follows from its
    displayed 4-significant-figure rho = 0.0103 (0.0103*400*435 = 1792.2).
    The full-precision rho (0.010325...) gives A_s ≈ 1796.5 mm^2. The tests
    below assert the full-precision solver result and separately recompute
    the book's displayed rounded path; the two are NOT forced to be equal.
    """

    MODE = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY

    @pytest.fixture
    def base_kwargs(self) -> dict:
        return {
            "b_mm": 400.0,
            "d_mm": 435.0,
            "mf_nmm": 240.0e6,
            "fc_prime_mpa": 35.0,
            "fy_mpa": 400.0,
            "phi_s": 0.85,
            "phi_c": 0.65,
            "alpha_1": 0.798,
            "jurisdiction_mode": self.MODE,
        }

    def test_intermediate_values_mf_rf_discriminant(self, base_kwargs: dict) -> None:
        """Book: m_f = 18.73, R_f = 3.17 MPa; discriminant calculated from
        the implemented formula with full-precision inputs.

        Engine:
          discriminant = 1 - 2*m_f*R_f/(phi_s*fy)

        With fixture inputs:
          m_f = 18.728139028890908
          rf_mpa = 3.1708283789139915
          phi_s = 0.85 (engine default)
          fy_mpa = 400
        """
        step = solve_mostofinejad_cs_form_rho(**base_kwargs)
        assert step.outcome == EvaluationOutcome.COMPUTED

        iv = step.intermediate_values
        # m_f = (0.85*400)/(0.798*0.65*35) = 18.728...
        assert iv["m_f"] == pytest.approx(18.728, rel=2e-3)
        # R_f = 240e6/(400*435^2) = 3.1708 MPa
        assert iv["rf_mpa"] == pytest.approx(3.1708, rel=1e-3)
        # discriminant = 1 - 2*m_f*R_f/(phi_s*fy) = 0.6506840310761528
        assert iv["discriminant"] == pytest.approx(0.6506840310761528, abs=1e-10)

    def test_rho_and_as_full_precision(self, base_kwargs: dict) -> None:
        """Full-precision rho ≈ 0.010325 -> A_s ≈ 1796.5 mm^2.

        The book displays rho = 0.0103 (rounded) and prints A_s = 1792 mm^2
        from that rounded value. The solver must NOT be forced to 1792: the
        full-precision result is ≈ 1796.5 mm^2 (see
        test_book_displayed_rounded_rho_path for the book's arithmetic).
        """
        step = solve_mostofinejad_cs_form_rho(**base_kwargs)
        assert step.outcome == EvaluationOutcome.COMPUTED
        assert step.final_result is not None

        iv = step.intermediate_values
        rho = iv["rho"]
        assert rho == pytest.approx(0.010325, rel=1e-3)
        assert rho > 0.0103 - 1e-9
        assert rho < 0.0104

        # Full-precision A_s
        assert iv["as_required_mm2"] == pytest.approx(1796.5, rel=2e-3)
        assert step.final_result == pytest.approx(1796.5, rel=2e-3)

    def test_book_displayed_rounded_rho_path(self, base_kwargs: dict) -> None:
        """The book's printed A_s = 1792 mm^2 arises from its displayed
        rho = 0.0103, not from the full-precision rho. Recomputed here
        separately, never through the solver."""
        book_displayed_rho = 0.0103
        b, d = 400.0, 435.0
        as_from_displayed_rho = book_displayed_rho * b * d
        assert as_from_displayed_rho == pytest.approx(1792.2, abs=0.5)
        assert round(as_from_displayed_rho) == 1792

        # And the two paths genuinely differ (rounding effect, not an error).
        step = solve_mostofinejad_cs_form_rho(**base_kwargs)
        assert step.final_result is not None
        assert step.final_result > as_from_displayed_rho
        assert step.final_result - as_from_displayed_rho == pytest.approx(4.3, abs=1.5)

    def test_bar_selection_areas_recomputed_not_via_solver(self) -> None:
        """Book selection: 3Φ28 = 1847 mm^2. Areas are pure geometry and are
        recomputed here independently; no rebar-selection rule is invoked."""
        import math

        area_3_phi28 = 3.0 * math.pi * (28.0 / 2.0) ** 2
        assert round(area_3_phi28) == 1847

    def test_invalid_inputs_return_invalid_input(self, base_kwargs: dict) -> None:
        """Non-positive / non-finite inputs and out-of-range phi factors."""
        invalid_overrides = [
            {"b_mm": 0.0},
            {"d_mm": -10.0},
            {"mf_nmm": 0.0},
            {"fc_prime_mpa": -1.0},
            {"fy_mpa": 0.0},
            {"alpha_1": 0.0},
            {"phi_s": 0.0},
            {"phi_c": 1.0},
            {"phi_s": 1.5},
            {"b_mm": float("nan")},
            {"d_mm": float("inf")},
        ]
        for override in invalid_overrides:
            kwargs = {**base_kwargs, **override}
            step = solve_mostofinejad_cs_form_rho(**kwargs)
            assert step.outcome == EvaluationOutcome.INVALID_INPUT, override
            assert step.final_result is None, override
            assert len(step.diagnostics) >= 1, override
            assert step.diagnostics[0].severity.value == "ERROR", override

    def test_negative_discriminant_is_blocked_not_clamped(
        self, base_kwargs: dict
    ) -> None:
        """A moment far beyond the single-reinforcement limit must surface a
        negative-discriminant block. The solver must never clamp the
        discriminant to zero or substitute a different equation."""
        # Solve for the moment that makes the discriminant exactly zero:
        #   1 = 2*m_f*R_f/(phi_s*fy)  ->  R_f = phi_s*fy/(2*m_f)
        kwargs = dict(base_kwargs)
        m_f = (kwargs["phi_s"] * kwargs["fy_mpa"]) / (
            kwargs["alpha_1"] * kwargs["phi_c"] * kwargs["fc_prime_mpa"]
        )
        rf_limit = kwargs["phi_s"] * kwargs["fy_mpa"] / (2.0 * m_f)
        bd2 = kwargs["b_mm"] * kwargs["d_mm"] ** 2
        mu_limit = rf_limit * bd2

        # Just inside the limit the discriminant is positive and rho is
        # computable. (At the exact limit the discriminant is 0; float
        # rounding can make it -2e-16 there, which is correctly blocked.)
        step_near_limit = solve_mostofinejad_cs_form_rho(
            **{**kwargs, "mf_nmm": mu_limit * 0.999}
        )
        assert step_near_limit.outcome == EvaluationOutcome.COMPUTED
        assert step_near_limit.intermediate_values["discriminant"] > 0.0

        # Beyond the limit: negative discriminant -> INVALID_INPUT, no clamping.
        step_over = solve_mostofinejad_cs_form_rho(
            **{**kwargs, "mf_nmm": mu_limit * 1.5}
        )
        assert step_over.outcome == EvaluationOutcome.INVALID_INPUT
        assert step_over.final_result is None
        assert step_over.intermediate_values == {}
        assert any(
            diag.code == "SECTION_OVERSTRESSED_FOR_SINGLE_REINFORCEMENT"
            for diag in step_over.diagnostics
        )
        # No clamping: the failure path carries no partial rho/As values.
        assert "rho" not in step_over.intermediate_values
        assert "as_required_mm2" not in step_over.intermediate_values

    def test_jurisdiction_blocked_in_mabhas9_mode(self, base_kwargs: dict) -> None:
        """Under MABHAS_9_COMPLIANCE the solver must be JURISDICTION_BLOCKED
        via the central gatekeeper — this is a textbook-method rule and must
        never execute as an Iranian code compliance check."""
        kwargs = {**base_kwargs, "jurisdiction_mode": JurisdictionMode.MABHAS_9_COMPLIANCE}
        step = solve_mostofinejad_cs_form_rho(**kwargs)
        assert step.outcome == EvaluationOutcome.JURISDICTION_BLOCKED
        assert step.final_result is None
        assert len(step.diagnostics) >= 1
        assert step.rule_id == "BG-MOST-CSA-RHO-001"

    def test_rule_registration_and_provenance(self) -> None:
        """The rule is registered, Mostofinejad-only, CSA category, and does
        NOT depend on Eq. (5-53) (rho_max stays blocked)."""
        from beamgenius.registry import get_rule

        rule = get_rule("BG-MOST-CSA-RHO-001")
        assert rule is not None
        assert rule.jurisdiction == JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY
        assert rule.status.value == "VERIFIED_SOURCE"
        assert rule.execution_allowed is True
        assert "Example 5-9" in rule.clause_or_equation
        # rho_max / Eq. (5-53) must remain blocked and not be a dependency.
        assert "BG-MOST-5-53" not in rule.dependencies
        from beamgenius.registry import get_rule as _get

        rho_max = _get("BG-MOST-5-53")
        assert rho_max is not None
        assert rho_max.execution_allowed is False

    def test_csa_path_distinct_from_mabhas9_path(self) -> None:
        """The CSA-form path and the Mabhas 9 path give different required
        steel areas for the same numeric inputs.

        LABEL CAVEAT (do not remove): Example 5-9 labels the moment M_f
        (source factored moment under the CSA limit-states framework with
        phi_s/phi_c material factors), while Example 5-5 labels the same
        numeric 240 kN·m as M_u with a single phi = 0.90. The two labels are
        NOT definitionally identical — M_f is not M_u. This test therefore
        compares two *calculation paths applied to the same numeric inputs*,
        which is exactly how Example 5-9 poses itself against Example 5-5
        ("solve Example 5-5 by the limit-states method"). It does not assert
        that M_f and M_u are the same quantity.
        """
        mode = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY

        # CSA-form path (Example 5-9): alpha_1 = 0.798, phi_s = 0.85, phi_c = 0.65
        csa_step = solve_mostofinejad_cs_form_rho(
            b_mm=400.0,
            d_mm=435.0,
            mf_nmm=240.0e6,
            fc_prime_mpa=35.0,
            fy_mpa=400.0,
            phi_s=0.85,
            phi_c=0.65,
            alpha_1=0.798,
            jurisdiction_mode=mode,
        )
        assert csa_step.outcome == EvaluationOutcome.COMPUTED
        assert csa_step.final_result is not None

        # ACI-form path (Example 5-5): alpha_0 = 0.85 constant, phi = 0.90,
        # R_n = Mu / (phi * b * d^2) with phi inside the denominator.
        _, step_46 = solve_mostofinejad_flexural_steel_from_kn(
            b_mm=400.0,
            d_mm=435.0,
            mu_nmm=240.0e6,
            fc_prime_mpa=35.0,
            fy_mpa=400.0,
            phi=0.90,
            jurisdiction_mode=mode,
        )
        assert step_46.outcome == EvaluationOutcome.COMPUTED
        assert step_46.final_result is not None

        # The paths are numerically distinct (CSA: ≈1796.5; ACI: ≈1636).
        assert csa_step.final_result > step_46.final_result
        assert csa_step.intermediate_values["rho"] > 0.0102
        # Discriminants differ because R_f excludes phi while R_n includes it
        # and m_f carries phi_c/phi_s while m does not.
        csa_rf = csa_step.intermediate_values["rf_mpa"]
        assert csa_rf == pytest.approx(3.1708, rel=1e-3)


# ============================================================================
# Mostofinejad Vol. 1 Example 5-3 (printed p. 196) — capacity analysis
# Source: references/mostofinejad/مثال ها/فصل 5/5-3.png and 5-3 ب.png
# ============================================================================

class TestMostofinejadExample5_3:
    """Regression test for the capacity analysis of Mostofinejad Vol. 1
    Example 5-3 (printed p. 196).

    The example is a plain capacity check of a singly-reinforced rectangular
    section with MORE steel than the previous example: it computes the nominal
    moment of a section with A_s = 3500 mm^2 and d = d_t = 450 mm, then
    corrects phi because epsilon_t falls below 0.004.

    Inputs (visually verified from 5-3.png and 5-3 ب.png):
        b = 300 mm, d = d_t = 450 mm, A_s = 3500 mm^2,
        f'c = 28 MPa, fy = 400 MPa, epsilon_cu = 0.003.

    The source arithmetic implies alpha_0 = beta_1 = 0.85 (neither is printed
    explicitly as a number, but c = 230.7 mm inverts to beta_1 = 0.8500 and the
    M_n expression carries the ACI 0.59 coefficient, i.e. alpha_0 = 0.85).

    Book reported values (printed p. 196):
        rho = 0.0259, rho_b = 0.0303 -> UR,
        c = 230.7 mm, epsilon_t = 0.00285,
        phi = 0.483 + 83.3*epsilon_t = 0.720,
        M_n = 491.98 x 10^6 N.mm, phi*M_n = 354.2 kN.m.

    M_n rounding note: the book's M_n comes from the ACI-style expression
    rho*b*d^2*f_y*(1 - 0.59*rho*f_y/f'c) evaluated with the ROUNDED
    rho = 0.0259, which gives 491.9785 x 10^6 N.mm -> printed 491.98. The
    direct equilibrium form A_s*fy*(d - a/2) gives 492.745; the 0.77 kN.m
    difference is the rounding of rho in the book's expression. Both are
    recorded; the equilibrium value is the one asserted exactly.

    This test recomputes the equilibrium quantities here from the verified
    inputs and the standard rectangular-stress-block form; it does NOT use the
    Mabhas 9 capacity evaluator as the oracle.
    """

    B = 300.0
    D = 450.0
    D_T = 450.0
    AS = 3500.0
    FC = 28.0
    FY = 400.0
    ALPHA0 = 0.85
    BETA1 = 0.85
    EPSILON_CU = 0.003

    @pytest.fixture
    def book_values(self) -> dict:
        return {
            "rho": 0.0259,
            "c_mm": 230.7,
            "epsilon_t": 0.00285,
            "phi": 0.720,
            "mn_knm": 491.98,
            "phi_mn_knm": 354.2,
        }

    @pytest.fixture
    def computed(self) -> dict:
        """Independent equilibrium calculation, written out in this file."""
        a = self.AS * self.FY / (self.ALPHA0 * self.FC * self.B)
        c = a / self.BETA1
        epsilon_t = self.EPSILON_CU * (self.D_T - c) / c
        mn_nmm = self.AS * self.FY * (self.D - a / 2.0)
        phi_from_printed_eps = 0.483 + 83.3 * 0.00285
        phi_from_full_eps = 0.483 + 83.3 * epsilon_t
        return {
            "a_mm": a,
            "c_mm": c,
            "epsilon_t": epsilon_t,
            "mn_knm": mn_nmm / 1e6,
            "phi_from_printed_eps": phi_from_printed_eps,
            "phi_from_full_eps": phi_from_full_eps,
            "phi_mn_knm_from_printed": phi_from_printed_eps * (mn_nmm / 1e6),
        }

    def test_rho_matches_book(self, book_values: dict) -> None:
        rho = self.AS / (self.B * self.D)
        assert rho == pytest.approx(0.025926, rel=1e-4)
        # Book rounds to 4 decimals: 0.025926 -> 0.0259.
        assert round(rho, 4) == book_values["rho"]

    def test_rho_b_matches_book(self, book_values: dict) -> None:
        rho_b = (0.85 * self.BETA1 * self.FC / self.FY) * (600 / (600 + self.FY))
        assert rho_b == pytest.approx(0.030345, rel=1e-4)
        # Book rounds to 4 decimals: 0.030345 -> 0.0303.
        assert round(rho_b, 4) == 0.0303

    def test_a_and_c_match_book(self, computed: dict, book_values: dict) -> None:
        # a = A_s*fy/(alpha_0*f'c*b) = 196.078 mm; book does not print a.
        assert computed["a_mm"] == pytest.approx(196.078431, abs=1e-4)
        # c = a/beta_1: book prints 230.7 mm (1 decimal place).
        assert computed["c_mm"] == pytest.approx(230.680507, abs=1e-4)
        assert computed["c_mm"] == pytest.approx(book_values["c_mm"], abs=0.05)

    def test_epsilon_t_matches_book(self, computed: dict, book_values: dict) -> None:
        # epsilon_t = epsilon_cu*(d_t - c)/c: book prints 0.00285 (5 decimals).
        assert computed["epsilon_t"] == pytest.approx(0.00285225, abs=1e-8)
        assert computed["epsilon_t"] == pytest.approx(book_values["epsilon_t"], abs=5e-6)
        # The section is under-reinforced (rho < rho_b) but epsilon_t < 0.004,
        # so phi must be corrected rather than taken as 0.90.
        assert computed["epsilon_t"] < 0.004

    def test_phi_from_book_formula(self, computed: dict, book_values: dict) -> None:
        """phi = 0.483 + 83.3*epsilon_t, with the book's printed epsilon_t.

        0.483 + 83.3*0.00285 = 0.720405 -> book prints 0.720 (3 decimals).
        The full-precision epsilon_t gives 0.720592; either way the printed
        0.720 is the correctly-rounded value of the book's own expression.
        """
        assert computed["phi_from_printed_eps"] == pytest.approx(0.720405, abs=1e-6)
        assert computed["phi_from_printed_eps"] == pytest.approx(
            book_values["phi"], abs=5e-4
        )
        assert round(computed["phi_from_printed_eps"], 3) == book_values["phi"]

    def test_mn_equilibrium_vs_book(self, computed: dict, book_values: dict) -> None:
        """M_n = A_s*fy*(d - a/2) from the verified inputs.

        Independent equilibrium arithmetic:
            a = A_s*fy/(alpha_0*f'c*b) = 196.078431 mm
            d - a/2 = 351.960784 mm
            M_n = 3500*400*351.960784 = 492.745 x 10^6 N.mm = 492.745 kN.m.

        The book prints M_n = 491.98 x 10^6 N.mm from the ACI-style expression
        rho*b*d^2*f_y*(1 - 0.59*rho*f_y/f'c). Reproducing that expression with
        the book's ROUNDED rho = 0.0259 gives 491.9785 x 10^6 N.mm, which
        rounds to the printed 491.98. The book's value is therefore NOT an
        error: it is the ACI expression evaluated with the rounded rho. The
        equilibrium form (which uses the exact A_s directly, without rho) gives
        492.745, a 0.77 kN.m (0.15 %) difference attributable to the rounding
        of rho in the book's expression. Both values are asserted: the
        equilibrium value exactly, and the book's value within a tolerance that
        admits the source discrepancy.
        """
        assert computed["mn_knm"] == pytest.approx(492.745098, abs=1e-4)
        # Tolerance chosen to admit the source's printed value (491.98) as
        # well as the reproducible equilibrium value (492.745).
        assert computed["mn_knm"] == pytest.approx(book_values["mn_knm"], abs=0.8)

    def test_book_mn_expression_reproduces_printed_value(self) -> None:
        """Confirm the book's printed M_n comes from its own ACI expression
        with the rounded rho = 0.0259, not from an independent error.

        0.0259*300*450^2*400*(1 - 0.59*0.0259*400/28) = 491.9785 x 10^6 N.mm
        -> rounds to the printed 491.98.
        """
        rho_rounded = 0.0259
        mn = (rho_rounded * self.B * self.D**2 * self.FY
              * (1 - 0.59 * rho_rounded * self.FY / self.FC))
        # mn is in N.mm (491,978,529); the book reports it in kN.m.
        assert mn / 1e6 == pytest.approx(491.9785, abs=1e-4)
        assert round(mn / 1e6, 2) == 491.98

    def test_phi_mn(self, computed: dict, book_values: dict) -> None:
        """phi*M_n.

        Book: 0.72 * 491.98 = 354.2256 -> printed 354.2 kN.m (consistent with
        the book's own phi and its own M_n).
        Independently: 0.720405 (phi from the book's formula with printed eps_t)
        * 492.745 (equilibrium M_n) = 354.98 kN.m.
        Reported separately so the two are not conflated.
        """
        assert book_values["phi_mn_knm"] == pytest.approx(354.2, abs=0.05)
        assert computed["phi_mn_knm_from_printed"] == pytest.approx(354.98, abs=0.02)


# ============================================================================
# Mostofinejad Vol. 1 Example 5-7 (printed p. 212) — limit-states (CSA form)
# Source: references/mostofinejad/مثال ها/فصل 5/5-7.png and 5-7 ب.png
# ============================================================================


class TestMostofinejadExample5_7:
    """Regression test for Mostofinejad Vol. 1 Example 5-7 (printed p. 212).

    The example re-solves Example 1-5 by the LIMIT-STATES design method
    («طراحی در حالات حدی»): given a section and its tension steel, it computes
    the factored resistance M_r and contrasts it with the phi*M_n = 297.9 kN.m
    obtained in Example 1-5 by the earlier method.

    Inputs (visually verified from 5-7.png and 5-7 ب.png). None are printed in
    a separate data block; b, f'c, fy are read off the numerical substitutions:
        b = 300 mm, d = 450 mm, A_s = 2121 mm^2,
        f'c = 28 MPa, fy = 400 MPa,
        phi_c = 0.65, phi_f = phi_s = 0.85 (printed in the rho_b and M_r
        substitutions; the module API names this parameter phi_s).

    Book reported values (printed p. 212):
        rho = 0.0157                       (rounded; exact 2121/(300*450) = 0.0157111...)
        alpha_1 = 0.85 - 0.0015*28 = 0.808 >= 0.67
        beta_1  = 0.97 - 0.0025*28 = 0.90  >= 0.67
        rho_b = rho_max = 0.0248           (rounded; exact 0.0247715...)
        M_r = 265.43 x 10^6 N.mm = 265.4 kN.m
        comparison: phi*M_n = 297.9 kN.m from Example 1-5, "about 11 % lower".

    SOURCE ERRATUM (documented, never silently corrected):
        The book's maximum-ratio control line visibly PRINTS
            rho = 0.157 < rho_max = 0.0248      O.K.
        The printed "0.157" is a TYPOGRAPHICAL ERROR. The intended value is
        0.0157, as established by (a) the book's own rho calculation two lines
        above, (b) the rho = 0.0157 the book substitutes into its M_r
        expression immediately below, and (c) the fact that 0.157 > 0.0248
        would FAIL the stated check, yet the book writes "O.K.". These tests
        therefore quote 0.157 as printed, but never treat it as a valid
        passing value.

    These tests use ONLY the reference/methodology-only layer
    (`beamgenius.reference.mostofinejad_ch5`) under
    JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY; the Mabhas 9 capacity
    evaluator is not used as the oracle. The cited phi*M_n = 297.9 kN.m from
    Example 1-5 is a QUOTED, NOT independently validated, comparison figure —
    Example 1-5's own images are not part of this evidence set, so no test
    here reproduces 297.9 kN.m.
    """

    B = 300.0
    D = 450.0
    AS = 2121.0
    FC = 28.0
    FY = 400.0
    PHI_C = 0.65
    PHI_S = 0.85
    RHO_BOOK = 0.0157
    RHO_MAX_BOOK = 0.0248
    MODE = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY

    def test_alpha1_and_beta1_match_book(self) -> None:
        """alpha_1 and beta_1 via the reference evaluators BG-MOST-5-49/5-50.

        alpha_1 = 0.85 - 0.0015*28 = 0.808 (>= 0.67)
        beta_1  = 0.97 - 0.0025*28 = 0.90  (>= 0.67)
        Both controls are satisfied, as printed in the source.
        """
        step_a1 = evaluate_mostofinejad_eq_5_49_alpha1(self.FC, jurisdiction_mode=self.MODE)
        step_b1 = evaluate_mostofinejad_eq_5_50_beta1(self.FC, jurisdiction_mode=self.MODE)
        assert step_a1.outcome == EvaluationOutcome.COMPUTED
        assert step_b1.outcome == EvaluationOutcome.COMPUTED
        assert step_a1.final_result == pytest.approx(0.808, abs=1e-12)
        assert step_b1.final_result == pytest.approx(0.90, abs=1e-12)
        assert step_a1.final_result is not None
        assert step_b1.final_result is not None
        # Printed lower-bound controls: both >= 0.67.
        assert step_a1.final_result >= 0.67
        assert step_b1.final_result >= 0.67

    def test_rho_book_rounded_and_full_precision(self) -> None:
        """rho = A_s/(b*d): printed rounded 0.0157, exact 0.0157111..."""
        rho_exact = self.AS / (self.B * self.D)
        assert rho_exact == pytest.approx(0.0157111, abs=1e-6)
        # Book displays rho rounded to 4 decimals.
        assert round(rho_exact, 4) == self.RHO_BOOK
        assert rho_exact < self.RHO_MAX_BOOK

    def test_rho_b_matches_book(self) -> None:
        """rho_b = alpha_1*beta_1*(phi_c/phi_s)*(f'c/fy)*(700/(700+fy)) = 0.0248.

        Computed directly here because the CSA rho_b rule in the catalog
        (BG-MOST-5-52-style balanced-ratio branch) is transitively blocked and
        has NO executable evaluator; this test performs the source formula with
        the book's own alpha_1/beta_1 values rather than calling a blocked rule.
        """
        alpha_1 = 0.808
        beta_1 = 0.90
        rho_b = (
            alpha_1 * beta_1 * (self.PHI_C / self.PHI_S)
            * (self.FC / self.FY) * (700.0 / (700.0 + self.FY))
        )
        assert rho_b == pytest.approx(0.0247715, abs=1e-6)
        # Book rounds to 4 decimals -> 0.0248.
        assert round(rho_b, 4) == self.RHO_MAX_BOOK

    def test_max_ratio_check_documented_source_erratum(self) -> None:
        """Record the printed control line verbatim and prove the typo.

        As PRINTED in the source: "rho = 0.157 < rho_max = 0.0248  O.K."
        That quoted line is a typographical error (see class docstring):
          - the value computed one line above is 0.0157,
          - the value substituted into M_r immediately below is 0.0157,
          - the printed 0.157 would VIOLATE the check it claims to pass.
        This test asserts the arithmetically correct comparison for the
        INTENDED value and asserts that the printed 0.157 does NOT satisfy
        the stated maximum. It never endorses 0.157 as a valid passing value.
        """
        # The value printed in the source (erratum) — quoted, not used as truth.
        printed_rho_as_is: float = 0.157
        intended_rho: float = self.RHO_BOOK
        # The intended, correct comparison: 0.0157 < 0.0248 -> O.K.
        assert intended_rho < self.RHO_MAX_BOOK
        # The printed value would FAIL the check it is marked "O.K." for.
        assert printed_rho_as_is > self.RHO_MAX_BOOK
        # Consistency: intended value reproduces both neighbouring printed
        # quantities (rho computed above and rho substituted into M_r below).
        assert round(self.AS / (self.B * self.D), 4) == intended_rho
        assert self.AS / (self.B * self.D) < self.RHO_MAX_BOOK

    def test_mr_book_rounded_rho_reproduces_265_43(self) -> None:
        """M_r from the book's OWN printed substitution with rho = 0.0157.

        BG-MOST-5-56 reference form:
            M_r = rho*phi_s*fy*b*d^2*(1 - rho*phi_s*fy/(2*alpha_1*phi_c*f'c))
        With the book's displayed rho = 0.0157 this yields 265427509 N.mm
        = 265.43 x 10^6 N.mm, reproducing the book's printed M_r exactly.
        """
        step_56 = evaluate_mostofinejad_eq_5_56_mr_rho(
            rho=self.RHO_BOOK,
            fy_mpa=self.FY,
            fc_prime_mpa=self.FC,
            b_mm=self.B,
            d_mm=self.D,
            alpha_1=0.808,
            phi_s=self.PHI_S,
            phi_c=self.PHI_C,
            jurisdiction_mode=self.MODE,
        )
        assert step_56.outcome == EvaluationOutcome.COMPUTED
        assert step_56.final_result is not None
        assert step_56.final_result == pytest.approx(265427509.0, rel=1e-9)
        # Book prints M_r = 265.43 x 10^6 N.mm = 265.4 kN.m.
        assert step_56.final_result / 1e6 == pytest.approx(265.43, abs=5e-3)
        assert round(step_56.final_result / 1e6, 2) == 265.43
        assert round(step_56.final_result / 1e6, 1) == 265.4

    def test_mr_full_precision_via_as_and_small_difference(self) -> None:
        """M_r from full-precision A_s (no rounded rho) via BG-MOST-5-54/5-55.

        a = A_s*phi_s*fy/(alpha_1*phi_c*f'c*b);  M_r = A_s*phi_s*fy*(d - a/2).
        Using A_s directly (rho = 0.0157111...) gives M_r = 265.5737 kN.m,
        which is 0.146 kN.m ABOVE the book's 265.43 kN.m. That gap is the
        book's rounding of rho to 0.0157 in its own M_r substitution, recorded
        here without asserting the two are equal.
        """
        step_54 = evaluate_mostofinejad_eq_5_54_a(
            as_mm2=self.AS,
            fy_mpa=self.FY,
            fc_prime_mpa=self.FC,
            b_mm=self.B,
            alpha_1=0.808,
            phi_s=self.PHI_S,
            phi_c=self.PHI_C,
            jurisdiction_mode=self.MODE,
        )
        assert step_54.outcome == EvaluationOutcome.COMPUTED
        assert step_54.final_result is not None
        step_55 = evaluate_mostofinejad_eq_5_55_mr(
            as_mm2=self.AS,
            fy_mpa=self.FY,
            d_mm=self.D,
            a_mm=step_54.final_result,
            phi_s=self.PHI_S,
            jurisdiction_mode=self.MODE,
        )
        assert step_55.outcome == EvaluationOutcome.COMPUTED
        assert step_55.final_result is not None
        assert step_55.final_result == pytest.approx(265573673.0, rel=1e-9)
        assert step_55.final_result / 1e6 == pytest.approx(265.5737, abs=1e-3)

        # Signed, small difference between the full-precision and the
        # book-rounded paths (rounding of rho, NOT a source error).
        mr_book = evaluate_mostofinejad_eq_5_56_mr_rho(
            rho=self.RHO_BOOK,
            fy_mpa=self.FY,
            fc_prime_mpa=self.FC,
            b_mm=self.B,
            d_mm=self.D,
            alpha_1=0.808,
            phi_s=self.PHI_S,
            phi_c=self.PHI_C,
            jurisdiction_mode=self.MODE,
        )
        assert mr_book.final_result is not None
        diff_knm = step_55.final_result / 1e6 - mr_book.final_result / 1e6
        assert diff_knm == pytest.approx(0.1462, abs=1e-3)
        assert 0.0 < diff_knm < 0.5

    def test_mr_both_reference_forms_agree_at_full_precision(self) -> None:
        """BG-MOST-5-56 (rho form) and BG-MOST-5-55 (A_s form) agree exactly
        when rho is the full-precision A_s/(b*d) — the identity the existing
        consistency guard already asserts for generic inputs.
        """
        rho_exact = self.AS / (self.B * self.D)
        step_56 = evaluate_mostofinejad_eq_5_56_mr_rho(
            rho=rho_exact,
            fy_mpa=self.FY,
            fc_prime_mpa=self.FC,
            b_mm=self.B,
            d_mm=self.D,
            alpha_1=0.808,
            phi_s=self.PHI_S,
            phi_c=self.PHI_C,
            jurisdiction_mode=self.MODE,
        )
        step_54 = evaluate_mostofinejad_eq_5_54_a(
            as_mm2=self.AS,
            fy_mpa=self.FY,
            fc_prime_mpa=self.FC,
            b_mm=self.B,
            alpha_1=0.808,
            phi_s=self.PHI_S,
            phi_c=self.PHI_C,
            jurisdiction_mode=self.MODE,
        )
        step_55 = evaluate_mostofinejad_eq_5_55_mr(
            as_mm2=self.AS,
            fy_mpa=self.FY,
            d_mm=self.D,
            a_mm=step_54.final_result,
            phi_s=self.PHI_S,
            jurisdiction_mode=self.MODE,
        )
        assert step_56.final_result is not None
        assert step_55.final_result is not None
        assert step_56.final_result == pytest.approx(step_55.final_result, rel=1e-12)

    def test_comparison_with_example_1_5_is_quoted_not_validated(self) -> None:
        """The "about 11 %" comparison against phi*M_n = 297.9 kN.m.

        The source states the limit-states method rates the flexural capacity
        about 11 % lower than the phi*M_n = 297.9 kN.m of Example 1-5. That
        297.9 kN.m is a CITED figure: Example 1-5 is not in this evidence set
        and is NOT recomputed or validated here. This test only checks the
        arithmetic of the comparison itself, clearly labelled as such.
        """
        phi_mn_example_1_5_knm = 297.9  # quoted from source, NOT validated here
        mr_book_knm = 265.4
        relative_drop = (phi_mn_example_1_5_knm - mr_book_knm) / phi_mn_example_1_5_knm
        assert relative_drop == pytest.approx(0.1091, abs=1e-3)
        # The source's rounded statement: approximately 11 % lower.
        assert round(relative_drop * 100) == 11
        # The relation direction is as stated: M_r is LOWER, not higher.
        assert mr_book_knm < phi_mn_example_1_5_knm

    def test_reference_equations_blocked_in_mabhas9_mode(self) -> None:
        """The limit-states reference equations are jurisdiction-blocked under
        MABHAS_9_COMPLIANCE: they are textbook methodology, not Mabhas 9 rules.
        """
        mabhas_mode = JurisdictionMode.MABHAS_9_COMPLIANCE
        a1 = evaluate_mostofinejad_eq_5_49_alpha1(self.FC, jurisdiction_mode=mabhas_mode)
        assert a1.outcome == EvaluationOutcome.JURISDICTION_BLOCKED
        mr = evaluate_mostofinejad_eq_5_56_mr_rho(
            rho=self.RHO_BOOK,
            fy_mpa=self.FY,
            fc_prime_mpa=self.FC,
            b_mm=self.B,
            d_mm=self.D,
            alpha_1=0.808,
            phi_s=self.PHI_S,
            phi_c=self.PHI_C,
            jurisdiction_mode=mabhas_mode,
        )
        assert mr.outcome == EvaluationOutcome.JURISDICTION_BLOCKED


# ============================================================================
# Mostofinejad Vol. 1 Example 5-4 (printed page 197) — over-reinforced section
# analysed by two methods (ACI / equilibrium form)
# Source: references/mostofinejad/مثال ها/فصل 5/5-4 .png and 5-4 ب.png
# ============================================================================


class TestMostofinejadExample5_4:
    """Reference-only regression tests for Mostofinejad Vol. 1 Example 5-4.

    Metadata (visually verified from 5-4 .png and 5-4 ب.png):
        - Example 5-4, PRINTED PAGE 197 (the «۱۹۷» in the top-left of the
          second image).  NOT 147 — the transcription's 147 is a misread.
        - Problem statement: «مثال ۵-۴ ... که d = d_t = 450 mm و A_s = 4800
          mm² باشد».  The source prints d = d_t (NOT d') and A_s (NOT A'_s).
          A_s = 4800 mm² is TENSION reinforcement; there is no A'_s in the
          verified statement, and the section is singly reinforced.

    Inputs and provenance:
        b = 300 mm        — INFERRED from the M_n substitution (...(300)...).
        d = d_t = 450 mm  — EXPLICIT (problem statement and narrative text).
        A_s = 4800 mm²    — EXPLICIT (tension reinforcement).
        f'c = 28 MPa      — INFERRED from the M_n substitution (0.85)(28) and
                            from the numerical consistency of alpha and M_n.
        phi = 0.65        — EXPLICIT for Method 1.
        rho_b = 0.0303    — QUOTED from the source's preceding example.
        beta_1 = 0.85     — INFERRED from the displayed calculation; the
                            symbol beta_1 is printed, but its numeric value
                            is NOT printed.
        fy                — NOT visible in these two images; no value is
                            assumed or asserted here.

    SOURCE ERRATUM (quoted, never silently rewritten):
        The image visibly prints the alpha denominator as «(0.85)(30)»:
            alpha = 600*rho*d/(0.85*f'c) = (600)(0.0356)(450) / ((0.85)(30))
                  = 403.86 mm
        The printed result 403.86 and the subsequent M_n substitution (which
        explicitly uses (0.85)(28)) are consistent with f'c = 28, NOT 30.
        With f'c = 30 the formula gives 376.47, not 403.86.  The printed
        «(30)» is therefore preserved here as a source error; the verified
        numeric evaluation uses f'c = 28.

    Method 2: the source states the assumptions epsilon_t = 0.004 and
        rho = rho_max, then reports phi*M_n = 351.5 kN.m «similar to the
        preceding problem».  351.5 is a QUOTED value from that reference to
        the preceding example; it is NOT independently derived in Example
        5-4 and is not used as a solver-accuracy assertion here.

    The «4% difference»: the source says Method 2 «differs from the previous
        answer by only 4%».  With Method 1 = 367.5 and the quoted 351.5,
        (367.5 - 351.5)/367.5 = 4.35% -> ~4%.  However, the exact referent of
        «previous answer» is ambiguous in the source; only this arithmetic is
        documented, without asserting a stronger reading.

    Equation provenance: the source only REFERENCES Eq. (5-19) (it is not
        printed in these images).  The visible closed forms are
            alpha = 600*rho*d/(0.85*f'c)                         and
            a = 0.5*(sqrt(alpha**2 + 4*beta_1*d*alpha) - alpha),
        attributed by the source text to equations (5-20)/(5-21).  Any
        quadratic form a**2 + alpha*a - alpha*beta_1*d = 0 is an INFERRED
        derivation, not direct visual evidence.

    Implementation: these equations (ACI/equilibrium form, printed p. 197)
        have no genuinely applicable registry-gated reference evaluator — the
        reference module's BG-MOST-5-4x/5-5x functions implement the CSA
        equations (different constants and page), and equations (5-19)..(5-21)
        are not registered.  The tests therefore use transparent
        reference-only arithmetic and do NOT route through the Mabhas 9
        production flexural-capacity evaluator.  Because no gate-able
        reference evaluator is called, the methodology-only jurisdiction gate
        is not exercised here (not applicable).
    """

    B = 300.0
    D = 450.0
    AS = 4800.0
    FC = 28.0
    PHI = 0.65
    RHO_B = 0.0303
    RHO_BOOK = 0.0356
    # beta_1 = 0.85 is INFERRED from the displayed calculation (the symbol is
    # printed, the numeric value is not).
    BETA1 = 0.85

    @staticmethod
    def _alpha(rho: float, d: float, fc: float) -> float:
        return 600.0 * rho * d / (0.85 * fc)

    @staticmethod
    def _a_from_quadratic(alpha: float, beta1: float, d: float) -> float:
        return 0.5 * ((alpha * alpha + 4.0 * beta1 * d * alpha) ** 0.5 - alpha)

    def _mn_knm(self, a: float) -> float:
        return 0.85 * self.FC * a * self.B * (self.D - a / 2.0) / 1e6

    def test_rho_full_precision_and_book_rounding(self) -> None:
        """rho = A_s/(b*d) = 0.0355555...; book prints the rounded 0.0356."""
        rho = self.AS / (self.B * self.D)
        assert rho == pytest.approx(0.0355555556, abs=1e-10)
        assert round(rho, 4) == self.RHO_BOOK

    def test_over_reinforced_classification(self) -> None:
        """rho > rho_b (0.0356 > 0.0303), matching the source's «OR» class."""
        rho = self.AS / (self.B * self.D)
        assert rho > self.RHO_B
        assert self.RHO_BOOK > self.RHO_B

    def test_alpha_with_book_rounded_rho(self) -> None:
        """alpha = 600*rho*d/(0.85*f'c) with rho = 0.0356, f'c = 28 MPa."""
        alpha = self._alpha(self.RHO_BOOK, self.D, self.FC)
        assert alpha == pytest.approx(403.8655462, abs=1e-6)
        # Book prints 403.86; the exact value 403.86555 lies within 0.01 of it
        # (half-up rounding would show 403.87, so the book appears to truncate).
        assert alpha == pytest.approx(403.86, abs=0.01)

    def test_alpha_denominator_erratum_quoted_as_printed(self) -> None:
        """Preserve the printed «(0.85)(30)» erratum and prove it inconsistent.

        The source prints the denominator (0.85)(30), but its own result
        403.86 corresponds to f'c = 28, not 30.  This test quotes the printed
        value and demonstrates the mismatch without rewriting the source.
        """
        printed_denominator_fc = 30.0  # quoted as printed: (0.85)(30)
        alpha_if_printed_30 = self._alpha(
            self.RHO_BOOK, self.D, printed_denominator_fc
        )
        alpha_if_28 = self._alpha(self.RHO_BOOK, self.D, self.FC)
        # Using the printed 30 does NOT reproduce 403.86:
        assert alpha_if_printed_30 == pytest.approx(376.9411765, abs=1e-6)
        assert abs(alpha_if_printed_30 - 403.86) > 0.1
        # Using f'c = 28 DOES reproduce the printed 403.86:
        assert alpha_if_28 == pytest.approx(403.8655462, abs=1e-6)
        assert alpha_if_28 == pytest.approx(403.86, abs=0.01)

    def test_a_from_displayed_quadratic(self) -> None:
        """a = 0.5*(sqrt(alpha^2 + 4*beta_1*d*alpha) - alpha), inferred beta_1.

        alpha comes from the book-rounded rho path.  beta_1 = 0.85 is INFERRED
        from the displayed calculation (the symbol is printed, the value is
        not).  Eq. (5-19) itself is not visible; the quadratic identity below
        is an inferred derivation, not direct visual evidence.
        """
        alpha = self._alpha(self.RHO_BOOK, self.D, self.FC)
        a = self._a_from_quadratic(alpha, self.BETA1, self.D)
        assert a == pytest.approx(239.9443776, abs=1e-6)
        assert round(a, 2) == 239.94  # printed result
        # INFERRED quadratic a^2 + alpha*a - alpha*beta_1*d = 0 has this root.
        assert a * a + alpha * a - alpha * self.BETA1 * self.D == pytest.approx(
            0.0, abs=1e-6
        )

    def test_mn_and_phi_mn_book_rounded_path(self) -> None:
        """M_n = 0.85*f'c*a*b*(d - a/2); phi*M_n = 0.65*M_n (Method 1)."""
        alpha = self._alpha(self.RHO_BOOK, self.D, self.FC)
        a = self._a_from_quadratic(alpha, self.BETA1, self.D)
        mn = self._mn_knm(a)
        assert mn == pytest.approx(565.4045887, rel=1e-9)
        assert round(mn, 2) == 565.40  # printed result
        phi_mn = self.PHI * mn
        assert phi_mn == pytest.approx(367.5129826, rel=1e-9)
        assert round(phi_mn, 1) == 367.5  # printed result

    def test_printed_substitution_with_a_239_94(self) -> None:
        """Re-run the book's own visible substitution with a = 239.94 mm."""
        mn = 0.85 * 28.0 * 239.94 * 300.0 * (450.0 - 239.94 / 2.0) / 1e6
        assert mn == pytest.approx(565.3980231, abs=1e-4)
        assert round(mn, 2) == 565.40
        phi_mn = 0.65 * mn
        assert phi_mn == pytest.approx(367.5087150, rel=1e-9)
        assert round(phi_mn, 1) == 367.5

    def test_full_precision_rho_path_recorded_separately(self) -> None:
        """Record the unrounded-rho path without requiring it to match the
        book's rounded intermediate/result values.
        """
        rho_full = self.AS / (self.B * self.D)
        alpha = self._alpha(rho_full, self.D, self.FC)
        a = self._a_from_quadratic(alpha, self.BETA1, self.D)
        mn = self._mn_knm(a)
        phi_mn = self.PHI * mn
        assert alpha == pytest.approx(403.3613445, abs=1e-6)
        assert a == pytest.approx(239.8629924, abs=1e-6)
        assert mn == pytest.approx(565.2825039, rel=1e-9)
        assert phi_mn == pytest.approx(367.4336275, rel=1e-9)
        # Recorded separately: the full-precision path gives 565.28 kN.m where
        # the book prints 565.40; it is NOT asserted to reproduce the book.
        assert abs(mn - 565.40) > 0.01

    def test_method2_assumptions_and_quoted_value(self) -> None:
        """Method 2 assumptions (source-stated) and quoted phi*M_n.

        epsilon_t = 0.004 and rho = rho_max are source-stated assumptions.
        phi*M_n = 351.5 kN.m is QUOTED from the source's reference to the
        preceding problem; it is NOT independently derived in Example 5-4 and
        is not used as a solver-accuracy assertion.
        """
        epsilon_t_method2 = 0.004  # source-stated assumption
        assert epsilon_t_method2 == 0.004
        # The source states «rho = rho_max» symbolically; no numeric value for
        # rho_max appears in these images.
        phi_mn_method2_quoted_knm = 351.5  # quoted, not derived here
        method1_knm = 367.5
        assert phi_mn_method2_quoted_knm == pytest.approx(351.5)
        # Recorded relation only: the quoted value is below Method 1's value.
        assert phi_mn_method2_quoted_knm < method1_knm
        assert method1_knm - phi_mn_method2_quoted_knm == pytest.approx(16.0)

    def test_four_percent_comparison(self) -> None:
        """(367.5 - 351.5)/367.5 = 4.35% ~ 4% (the source's stated figure).

        The exact referent of «previous answer» is ambiguous in the source;
        no stronger reading is asserted.
        """
        method1 = 367.5
        method2_quoted = 351.5
        relative = (method1 - method2_quoted) / method1
        assert relative == pytest.approx(0.0435374, abs=1e-5)
        assert round(relative * 100) == 4
        # For the record: the alternative base (351.5) gives 4.55% (~5%), so
        # only the 367.5 base rounds to the source's stated «4%».  Not
        # asserted as the intended referent.
        alt = (method1 - method2_quoted) / method2_quoted
        assert alt == pytest.approx(0.0455192, abs=1e-5)
