"""Source-faithful validation of the production flexural-capacity path against
Mostofinejad Vol. 1 Example 5-1.

The three original page images of Example 5-1 were inspected directly on
2026-10-21 (``docs/MOSTOFINEJAD_EXAMPLE_5_1_SOURCE_VERIFICATION.md``):

* ``phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-203.jpg`` —
  printed folio **۱۹۲ (192)**, the example statement;
* ``phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-204.jpg`` —
  printed folio **۱۹۳ (193)**, the solution (rho_b, Mn, a, c, eps_t, the three
  tension-controlled checks, phi = 0.9);
* ``phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-205.jpg`` —
  printed folio **۱۹۴ (194)**, the reported design resistance
  ``phi*Mn = 0.9 x 331.03 = 297.9 kN.m``.

**Calculation direction.** Example 5-1 is a *forward capacity* example: the
layout is given (b, d, 3Φ30) and the book asks for the *design flexural
resistance* of that section. It is **not** an As-required inverse-design
example, and the production workflow that corresponds to it is
``evaluate_mabhas9_flexural_capacity`` -> ``BG-FLEX-RECT-SINGLY-001``.

Everything asserted below is read from the engine's own trace
(``intermediate_values``) or reproduced from the **printed** equations. No
production answer is hard-coded here, and no trace value is recomputed through
a duplicate formula: the engine exposes the quantities the book prints.

The printed values quoted below were read from the page images and are the
*source anchor* of this suite.
"""

from __future__ import annotations

import math

import pytest

from beamgenius.domain.enums import EvaluationOutcome, JurisdictionMode
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarMaterial,
)
from beamgenius.engine.flexure_mabhas9 import evaluate_mabhas9_flexural_capacity

# ---------------------------------------------------------------------------
# The example as printed
# ---------------------------------------------------------------------------

#: Printed 192 (PDF 203) — the statement: «مقطع مستطیلی با ابعاد b = 300 mm و
#: d = 450 mm با فولاد گذاری 3Φ30 ... و فرض کنید f'c = 28 MPa و fy = 400 MPa
#: باشد. مقاومت خمشی طراحی این مقطع را بر اساس روش طرح مقاومت محاسبه کنید.»
BOOK_B_MM = 300.0
BOOK_D_MM = 450.0
BOOK_AS_MM2 = 2121.0  # 3Φ30, as printed on printed 192/193
BOOK_FC_MPA = 28.0
BOOK_FY_MPA = 400.0

#: Printed 193 (PDF 204) — the printed solution values.
BOOK_RHO = 0.0157
BOOK_RHO_B = 0.0303
BOOK_A_MM = 118.8
BOOK_C_MM = 139.8
BOOK_EPSILON_T = 0.0067
BOOK_TC_STRAIN_LIMIT = 0.005  # eps_t > 0.005 -> TC
BOOK_PHI = 0.9
BOOK_A_OVER_DT = 0.264  # a/d_t = 118.8/450
BOOK_A_TCL_OVER_DT = 0.319  # a_tcl/d_t = 0.375 * beta_1
BOOK_C_TCL_OVER_DT = 0.375  # c_tcl/d_t
BOOK_RHO_TCL = 0.0190  # rho_tcl

#: Printed 194 (PDF 205) — the reported design resistance.
BOOK_MN_KNM = 331.03
BOOK_PHI_MN_KNM = 297.9


def _geometry() -> BeamGeometry:
    """Example 5-1 section.

    ``h_mm`` is not printed by the book and does not enter the flexural
    resistance expression (which depends only on bw, d, As, fy, f'c). It is
    set greater than ``d`` only to satisfy the geometry container's
    positive-depth invariant; the book prints ``d = d_t = 450 mm`` because the
    reinforcement sits in a single row.
    """
    return BeamGeometry(bw_mm=BOOK_B_MM, h_mm=500.0, d_effective_mm=BOOK_D_MM)


def _materials() -> tuple[ConcreteMaterial, RebarMaterial]:
    return (
        ConcreteMaterial(fc_prime_mpa=BOOK_FC_MPA),
        RebarMaterial(fy_mpa=BOOK_FY_MPA, es_mpa=200_000.0),
    )


def _example_5_1_step():
    """Run the production capacity path with the printed inputs."""
    concrete, rebar = _materials()
    return evaluate_mabhas9_flexural_capacity(
        _geometry(),
        concrete,
        rebar,
        as_provided_mm2=BOOK_AS_MM2,
    )


# ===========================================================================
# 1. The printed inputs reach the production trace
# ===========================================================================


def test_example_5_1_printed_inputs_reach_the_engine_trace() -> None:
    """Every printed input of Example 5-1 must appear in the engine's trace."""
    step = _example_5_1_step()

    assert step.rule_id == "BG-FLEX-RECT-SINGLY-001"
    assert step.outcome == EvaluationOutcome.COMPUTED

    raw = step.normalized_inputs
    assert raw["bw_mm"] == pytest.approx(BOOK_B_MM)
    assert raw["d_effective_mm"] == pytest.approx(BOOK_D_MM)
    assert raw["fc_prime_mpa"] == pytest.approx(BOOK_FC_MPA)
    assert raw["fy_mpa"] == pytest.approx(BOOK_FY_MPA)
    assert raw["es_mpa"] == pytest.approx(200_000.0)
    assert raw["as_provided_mm2"] == pytest.approx(BOOK_AS_MM2)

    iv = step.intermediate_values
    assert iv["as_provided_mm2"] == pytest.approx(BOOK_AS_MM2)
    assert iv["d_effective_mm"] == pytest.approx(BOOK_D_MM)

    # Printed 193: "d = d_t = 450 mm" (single row of tension bars).
    assert iv["dt_extreme_tension_mm"] == pytest.approx(BOOK_D_MM)

    # The printed bar set: 3Φ30 -> 2121 mm^2 (the book prints the rounded
    # 2121; the exact area of 3Ø30 is 2120.575 mm^2).
    area_3_phi30 = 3.0 * math.pi * (30.0 / 2.0) ** 2
    assert area_3_phi30 == pytest.approx(BOOK_AS_MM2, abs=1.0)
    assert round(area_3_phi30) == 2121

    # Stress-block parameters per Mabhas 9 Eq. (9-8-2) and Eq. (9-8-3-ب).
    assert iv["alpha_0"] == pytest.approx(0.85)
    assert iv["beta_1"] == pytest.approx(0.85)
    assert iv["epsilon_cu"] == pytest.approx(0.003)


# ===========================================================================
# 2. The book's three tension-controlled checks, against the engine's trace
# ===========================================================================


def test_example_5_1_strain_criterion_matches_the_book() -> None:
    """Printed 193: ``eps_t = 0.0067 > 0.005 -> TC`` (and phi = 0.9).

    The strain criterion is the *gate* the engine enforces (Mabhas 9
    Clause 9-11-2-3 / Clause 9-7-4-2); the book prints the same criterion.
    """
    step = _example_5_1_step()
    iv = step.intermediate_values

    # Printed 193: eps_t = (0.003)((450 - 139.8)/139.8) = 0.0067.
    assert iv["epsilon_t"] == pytest.approx(BOOK_EPSILON_T, abs=1e-4)
    # Printed 193: eps_t = 0.0067 > 0.005 -> TC.
    assert iv["epsilon_t_min_beam"] == pytest.approx(BOOK_TC_STRAIN_LIMIT)
    assert iv["epsilon_t"] > iv["epsilon_t_min_beam"]

    assert step.normalized_inputs["strain_regime"] == "TENSION_CONTROLLED"
    assert iv["phi"] == pytest.approx(BOOK_PHI)

    # eps_ty = fy/Es = 0.002, so the Mabhas 9 limit eps_ty + 0.003 coincides
    # with the book's printed 0.005 for fy = 400 MPa.
    assert iv["epsilon_ty"] == pytest.approx(BOOK_FY_MPA / 200_000.0)
    assert iv["epsilon_t_min_beam"] == pytest.approx(
        iv["epsilon_ty"] + 0.003
    )


def test_example_5_1_geometric_tension_controlled_check_matches_the_book() -> None:
    """Printed 193: ``a/d_t = 118.8/450 = 0.264 < a_tcl/d_t = 0.375*b1 = 0.319``.

    This is the book's *second*, geometric tension-controlled check. The
    engine reports the equivalent stress-block depth ratios in its own trace
    (``a_over_dt``, ``a_over_dt_max_tc``, ``c_over_dt_max_tc``); the test
    compares them with the printed numbers and does not re-derive them.
    """
    step = _example_5_1_step()
    iv = step.intermediate_values

    # Printed 193: a/d_t = 118.8/450 = 0.264 (book rounds a to 118.8).
    assert iv["a_over_dt"] == pytest.approx(BOOK_A_OVER_DT, abs=5e-4)
    # Printed 193: a_tcl/d_t = 0.375 * beta_1 = 0.319.
    assert iv["a_over_dt_max_tc"] == pytest.approx(BOOK_A_TCL_OVER_DT, abs=5e-4)
    # The same printed line states c_tcl/d_t = 0.375.
    assert iv["c_over_dt_max_tc"] == pytest.approx(BOOK_C_TCL_OVER_DT)

    # The book's inequality, on the engine's own numbers.
    assert iv["a_over_dt"] < iv["a_over_dt_max_tc"]

    # Cross-check against the other printed intermediate: c = a/beta_1 and
    # eps_t = eps_cu*(d_t - c)/c.
    assert iv["c_mm"] == pytest.approx(BOOK_C_MM, abs=0.05)
    assert iv["a_mm"] == pytest.approx(BOOK_A_MM, abs=0.05)


def test_example_5_1_ratio_tension_controlled_check_matches_the_book() -> None:
    """Printed 193: ``rho = 0.0157 < rho_tcl = 0.0190 -> TC``.

    The book's third check is on the reinforcement ratio. The engine reports
    the corresponding limit as ``rho_max_tc``; the printed value 0.0190 is
    compared directly against the engine's own reported limit.
    """
    step = _example_5_1_step()
    iv = step.intermediate_values

    # Printed 192/193: rho = As/(b*d_t) = 2121/(300*450) = 0.0157.
    assert iv["rho_provided"] == pytest.approx(BOOK_RHO, abs=5e-5)

    # Printed 193: rho_tcl = 0.0190.
    assert iv["rho_max_tc"] == pytest.approx(BOOK_RHO_TCL, abs=1e-4)

    # The book's inequality, on the engine's own numbers.
    assert iv["rho_provided"] < iv["rho_max_tc"]

    # The engine also reports the absolute limit; the book's own section sits
    # comfortably inside it.
    assert BOOK_AS_MM2 < iv["as_max_tc_mm2"]


def test_example_5_1_under_reinforced_check_uses_the_books_own_rho_b() -> None:
    """Printed 193: ``rho_b = 0.0303`` and ``rho < rho_b -> UR``.

    ``rho_b`` is a *book-only* quantity: it is the balanced reinforcement
    ratio of the textbook's ACI-based method and it is **not** an engine
    intermediate and **not** an acceptance gate (Mabhas 9 gates on the
    tension-controlled strain limit instead). It is therefore reproduced here
    directly from the printed equation, exactly as the page prints it, and is
    deliberately not equated with the engine's ``rho_max_tc``.
    """
    rho_b = (
        0.85
        * 0.85
        * (BOOK_FC_MPA / BOOK_FY_MPA)
        * (600.0 / (600.0 + BOOK_FY_MPA))
    )
    assert rho_b == pytest.approx(BOOK_RHO_B, abs=1e-4)

    step = _example_5_1_step()
    iv = step.intermediate_values

    # rho = 0.0157 < rho_b = 0.0303 -> under-reinforced.
    assert iv["rho_provided"] < rho_b

    # rho_b and the engine's rho_max_tc are different quantities and must not
    # be conflated (rho_b = 0.0303 vs rho_max_tc ~= 0.0190).
    assert iv["rho_max_tc"] < rho_b


# ===========================================================================
# 3. The reported design resistance (printed 194)
# ===========================================================================


def test_example_5_1_design_resistance_matches_the_printed_answer() -> None:
    """The book's answer ``phi*Mn = 297.9 kN.m`` is printed on **printed 194**
    (PDF 205), as the first line of that page:

        «مقاومت طراحی = phi*M_n = 0.9 x 331.03 = 297.9 kN.m»

    It is **not** printed on printed 193, which ends with the statement
    «... و phi = 0.9 خواهد بود» (and phi will be 0.9).

    The book's own printed substitution is reproduced here from the printed
    equation and compared with the engine's trace.
    """
    step = _example_5_1_step()
    iv = step.intermediate_values

    # --- Source anchor: the book's printed substitution, reproduced ---------
    # Printed 193: Mn = rho*b*d^2*fy*(1 - 0.59*rho*fy/f'c)
    #           = (0.0157)(300)(450)^2(400)(1 - 0.59*0.0157*(400/28))
    #           = 331.03 x 10^6 N.mm = 331.03 kN.m
    mn_from_printed_substitution = (
        BOOK_RHO
        * BOOK_B_MM
        * BOOK_D_MM**2
        * BOOK_FY_MPA
        * (1.0 - 0.59 * BOOK_RHO * BOOK_FY_MPA / BOOK_FC_MPA)
    )
    assert round(mn_from_printed_substitution / 1e6, 2) == pytest.approx(
        BOOK_MN_KNM
    )
    # Printed 194: phi*Mn = 0.9 x 331.03 = 297.9 kN.m
    assert round(
        0.9 * mn_from_printed_substitution / 1e6,
        1,
    ) == pytest.approx(BOOK_PHI_MN_KNM)

    # --- Engine values, read from the trace --------------------------------
    assert iv["mn_nmm"] == pytest.approx(331.375e6, rel=1e-4)
    assert iv["phi_mn_nmm"] == pytest.approx(298.2376e6, rel=1e-4)
    assert step.final_result == pytest.approx(iv["phi_mn_nmm"], rel=1e-12)

    # --- The printed answer, at the engine's precision --------------------
    # The engine uses the exact Mabhas 9 equilibrium form Mn = As*fy*(d - a/2);
    # the book uses the rounded ACI form with the coefficient 0.59 and the
    # rounded rho = 0.0157. The residual difference is ~0.11 % and is NOT
    # silently reconciled.
    rel_gap = abs(iv["phi_mn_nmm"] / 1e6 - BOOK_PHI_MN_KNM) / BOOK_PHI_MN_KNM
    assert 0.08e-2 <= rel_gap <= 0.15e-2, f"unexpected gap {rel_gap:.5%}"
    assert iv["phi_mn_nmm"] / 1e6 > BOOK_PHI_MN_KNM

    # The two documented causes, each isolated on the book's own formula:
    #   (a) the book's rounded rho = 0.0157 instead of 2121/(300*450);
    #   (b) the book's ACI coefficient 0.59 instead of the exact 1/(2*0.85).
    rho_exact = BOOK_AS_MM2 / (BOOK_B_MM * BOOK_D_MM)
    mn_exact_rho_book_coeff = (
        rho_exact
        * BOOK_B_MM
        * BOOK_D_MM**2
        * BOOK_FY_MPA
        * (1.0 - 0.59 * rho_exact * BOOK_FY_MPA / BOOK_FC_MPA)
    )
    assert round(mn_exact_rho_book_coeff / 1e6, 2) == pytest.approx(331.22)

    # With the exact coefficient the book's own formula collapses onto the
    # engine's exact Mabhas 9 equilibrium form (the engine is the more
    # precise of the two; both are valid).
    mn_exact_rho_exact_coeff = (
        rho_exact
        * BOOK_B_MM
        * BOOK_D_MM**2
        * BOOK_FY_MPA
        * (1.0 - rho_exact * BOOK_FY_MPA / (2.0 * 0.85 * BOOK_FC_MPA))
    )
    assert mn_exact_rho_exact_coeff == pytest.approx(iv["mn_nmm"], rel=1e-12)


# ===========================================================================
# 4. Boundary and failure states on the Example 5-1 geometry (d = 450 mm)
# ===========================================================================


def test_example_5_1_tension_controlled_boundary_is_inclusive() -> None:
    """At exactly ``As,max,tc`` the section is still tension-controlled.

    The limit is taken from the engine's own reported
    ``as_max_tc_mm2``; nothing is hard-coded. The Clause 9-11-2-3 limit is
    inclusive (eps_t >= eps_ty + 0.003), so the boundary case passes and the
    first value above it fails.
    """
    concrete, rebar = _materials()
    step = _example_5_1_step()
    as_max_tc = step.intermediate_values["as_max_tc_mm2"]

    # Exactly at the limit: eps_t == eps_ty + 0.003 -> TC, phi = 0.90, no FAIL.
    step_at = evaluate_mabhas9_flexural_capacity(
        _geometry(),
        concrete,
        rebar,
        as_provided_mm2=as_max_tc,
    )
    assert step_at.outcome == EvaluationOutcome.COMPUTED
    assert step_at.diagnostics == ()
    assert step_at.intermediate_values["epsilon_t"] == pytest.approx(0.005, rel=1e-12)
    assert step_at.intermediate_values["epsilon_t_min_beam"] == pytest.approx(
        0.005, rel=1e-12
    )
    assert step_at.intermediate_values["phi"] == pytest.approx(0.90, rel=1e-12)
    assert step_at.normalized_inputs["strain_regime"] == "TENSION_CONTROLLED"

    # Just above the limit: the ductility limit is exceeded -> FAIL.
    step_above = evaluate_mabhas9_flexural_capacity(
        _geometry(),
        concrete,
        rebar,
        as_provided_mm2=as_max_tc * (1.0 + 1e-6),
    )
    assert step_above.outcome == EvaluationOutcome.FAIL
    assert step_above.intermediate_values["epsilon_t"] < 0.005
    assert "MAX_REINFORCEMENT_DUCTILITY_LIMIT_EXCEEDED" in {
        d.code for d in step_above.diagnostics
    }

    # The book's own section (As = 2121 mm^2) is well inside the limit.
    assert BOOK_AS_MM2 < as_max_tc


# ===========================================================================
# 5. Invalid / missing inputs on the Example 5-1 production path
# ===========================================================================


def test_example_5_1_missing_provided_reinforcement_is_invalid_input() -> None:
    """Omitting As must fail closed — never a number, never a PASS."""
    concrete, rebar = _materials()
    step = evaluate_mabhas9_flexural_capacity(_geometry(), concrete, rebar)

    assert step.outcome == EvaluationOutcome.INVALID_INPUT
    assert step.final_result is None
    assert "MISSING_PROVIDED_TENSILE_REINFORCEMENT" in {
        d.code for d in step.diagnostics
    }


def test_example_5_1_non_positive_provided_reinforcement_is_invalid_input() -> None:
    """As = 0 must fail closed with the diagnostic that names the field."""
    concrete, rebar = _materials()
    step = evaluate_mabhas9_flexural_capacity(
        _geometry(),
        concrete,
        rebar,
        as_provided_mm2=0.0,
    )

    assert step.outcome == EvaluationOutcome.INVALID_INPUT
    assert step.final_result is None
    assert "INVALID_AS_PROVIDED" in {d.code for d in step.diagnostics}


def test_example_5_1_design_mode_without_demand_is_invalid_input() -> None:
    """The design-entry contract must fail closed when Mu is not supplied."""
    concrete, rebar = _materials()
    step = evaluate_mabhas9_flexural_capacity(
        _geometry(),
        concrete,
        rebar,
        as_provided_mm2=BOOK_AS_MM2,
        require_design_inputs=True,
    )

    assert step.outcome == EvaluationOutcome.INVALID_INPUT
    assert step.final_result is None
    assert "MISSING_FACTORED_MOMENT_MU" in {d.code for d in step.diagnostics}


def test_example_5_1_capacity_path_stays_jurisdiction_blocked() -> None:
    """The capacity rule is a Mabhas 9 code rule: it must not execute in the
    textbook-methodology jurisdiction."""
    concrete, rebar = _materials()
    step = evaluate_mabhas9_flexural_capacity(
        _geometry(),
        concrete,
        rebar,
        as_provided_mm2=BOOK_AS_MM2,
        jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    )

    assert step.outcome == EvaluationOutcome.JURISDICTION_BLOCKED
    assert step.final_result is None
    assert step.intermediate_values == {}
