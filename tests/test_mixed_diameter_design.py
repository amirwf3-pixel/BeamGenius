"""Mixed-diameter longitudinal reinforcement — focused regression suite.

Scope
-----
This file is the executable form of the mixed-diameter support added to the
V1 rectangular singly-reinforced beam-design workflow on 2026-10-21. It
covers the three things the capability rests on, each verified against an
independent recomputation (never against the implementation's own output):

1. the **effective depth** of a mixed layout (the area-weighted centroid of
   the groups, with each group's own bar radius);
2. the **clear spacing** of a mixed layout (the exact gap of the modelled
   single-layer arrangement, which uses the ACTUAL bar widths);
3. the **development length** of a mixed layout (the verified per-bar rule
   BG-DEV-LENGTH-TENSION-001 applied once per distinct diameter, combined as
   the largest per-diameter value — the combination Mabhas 9 applies to
   different-diameter bars in Clauses 9-21-4-2 and 9-21-4-5-2).

Plus the behaviour around them: the required material classifications and
the missing-input behaviour, the rejection of unsupported and non-compliant
candidates, the ranking/recommendation consistency, the Mostofinejad
Example 5-5 production path, and the regression protection of the existing
single-diameter examples 5-1, 5-2, 5-5 and 5-6.

Sources
-------
* Mabhas 9 (1399, 5th ed.), Clause 9-21-3-2-1 and Eq. (9-21-1) — Printed
  p. 425 / PDF p. 445 (the development length and the definition of c_b);
  Eq. (9-21-2) — Printed p. 426 / PDF p. 446; Table 9-21-3 — Printed
  p. 427 / PDF p. 447;
* Mabhas 9 Clause 9-21-2-1-1 — the longitudinal clear-spacing rule
  (Printed p. 420 / PDF p. 440);
* Mabhas 9 Clause 9-21-4-2 — different-diameter tension lap splice
  (Printed p. 438 / PDF p. 458) and Clause 9-21-4-5-2 — different-diameter
  compression lap splice (Printed p. 440 / PDF p. 460): the code's own
  "take the larger value" combination of different-diameter requirements;
* Mostofinejad, *Reinforced Concrete Structures, Vol. 1*, Example 5-5
  (printed pp. 201-202) — the source's own mixed-diameter selection
  2Φ25 + 1Φ30 = 1689 mm² and its uniform-diameter alternative
  3Φ28 = 1847 mm².

The expected values below are recomputed from the Mabhas 9 equations in this
file, not read back from the implementation.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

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
    candidate_recommendation_ineligibility_reason,
    run_design_orchestration,
)
from beamgenius.engine.development_length_layout_mabhas9 import (
    distinct_bar_diameters_mm,
    equivalent_clear_spacing_mm,
    evaluate_layout_development_length,
)


# ---------------------------------------------------------------------------
# Independent arithmetic (Mabhas 9 / Mostofinejad source values)
# ---------------------------------------------------------------------------


def _bar_area(diameter_mm: float, count: int = 1) -> float:
    """Nominal bar area: n * pi * db^2 / 4."""
    return count * math.pi * (diameter_mm ** 2) / 4.0


def _alpha0(fc_prime_mpa: float) -> float:
    """Eq. (9-8-2): alpha_0 = 0.85 for f'c <= 55 MPa."""
    return 0.85


def _beta1(fc_prime_mpa: float) -> float:
    """Eq. (9-8-3-ب): beta_1 = 0.85 - 0.05*(f'c - 28)/7, floored at 0.65."""
    return max(0.85 - 0.05 * (fc_prime_mpa - 28.0) / 7.0, 0.65)


def _independent_as_req(
    b_mm: float,
    d_mm: float,
    mu_nmm: float,
    fc_prime_mpa: float,
    fy_mpa: float,
    phi: float = 0.90,
) -> float:
    """Independent inverse design from the Mabhas 9 equilibrium."""
    m = fy_mpa / (_alpha0(fc_prime_mpa) * fc_prime_mpa)
    rn = mu_nmm / (phi * b_mm * d_mm * d_mm)
    discriminant = 1.0 - 2.0 * m * rn / fy_mpa
    assert discriminant >= 0.0
    return (b_mm * d_mm / m) * (1.0 - math.sqrt(discriminant))


def _independent_phi_mn(
    *,
    as_provided_mm2: float,
    fy_mpa: float,
    fc_prime_mpa: float,
    b_mm: float,
    d_mm: float,
) -> float:
    """Independent forward capacity phi*Mn at a given effective depth."""
    a_mm = as_provided_mm2 * fy_mpa / (
        _alpha0(fc_prime_mpa) * fc_prime_mpa * b_mm
    )
    c_mm = a_mm / _beta1(fc_prime_mpa)
    epsilon_t = 0.003 * (d_mm - c_mm) / c_mm
    eps_ty = fy_mpa / 200_000.0
    if epsilon_t >= eps_ty + 0.003:
        phi = 0.90
    elif epsilon_t <= eps_ty:
        phi = 0.65
    else:
        phi = 0.65 + 0.25 * (epsilon_t - eps_ty) / 0.003
    return phi * as_provided_mm2 * fy_mpa * (d_mm - a_mm / 2.0)


def _independent_ld(
    *,
    bar_diameter_mm: float,
    clear_spacing_mm: float,
    concrete_cover_mm: float,
    fy_mpa: float,
    fc_prime_mpa: float,
    psi_s: Optional[float] = None,
    psi_e: float = 1.0,
    psi_t: float = 1.0,
    psi_g: float = 1.0,
    lam: float = 1.0,
) -> float:
    """Independent Eq. (9-21-1) development length for ONE bar diameter.

    l_d = (psi_t*psi_e*psi_s*psi_g / (lambda * min((c_b + K_tr)/d_b, 2.5)))
          * (0.9 * f_y / sqrt(f'c)) * d_b,  with K_tr = 0 and the 300 mm
    floor of Clause 9-21-3-2-1-ب.
    """
    if psi_s is None:
        psi_s = 0.8 if bar_diameter_mm < 20.0 else 1.0
    c_b = min(
        concrete_cover_mm + bar_diameter_mm / 2.0,
        (clear_spacing_mm + bar_diameter_mm) / 2.0,
    )
    confinement_index = min(c_b / bar_diameter_mm, 2.5)
    ld_equation = (
        (psi_t * psi_e * psi_s * psi_g)
        / (lam * confinement_index)
        * (0.9 * fy_mpa / math.sqrt(fc_prime_mpa))
        * bar_diameter_mm
    )
    return max(ld_equation, 300.0)


def _independent_ld_from_c_b(
    *,
    bar_diameter_mm: float,
    c_b_mm: float,
    fy_mpa: float,
    fc_prime_mpa: float,
    psi_s: Optional[float] = None,
    psi_e: float = 1.0,
    psi_t: float = 1.0,
    psi_g: float = 1.0,
    lam: float = 1.0,
) -> float:
    """Independent Eq. (9-21-1) development length from an EXPLICIT c_b.

    This is the form used by the conservative group-bound tests: the
    confinement distance is computed by the test itself, never taken from the
    implementation's own equivalent-spacing helper, so the test can fail when
    the implementation's derivation is wrong.
    """
    if psi_s is None:
        psi_s = 0.8 if bar_diameter_mm < 20.0 else 1.0
    confinement_index = min(c_b_mm / bar_diameter_mm, 2.5)
    ld_equation = (
        (psi_t * psi_e * psi_s * psi_g)
        / (lam * confinement_index)
        * (0.9 * fy_mpa / math.sqrt(fc_prime_mpa))
        * bar_diameter_mm
    )
    return max(ld_equation, 300.0)


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------


EXAMPLE_5_5_BW = 400.0
EXAMPLE_5_5_H = 500.0
EXAMPLE_5_5_D = 435.0
EXAMPLE_5_5_MU = 240.0e6
EXAMPLE_5_5_FC = 35.0
EXAMPLE_5_5_FY = 400.0
EXAMPLE_5_5_COVER = 40.0
EXAMPLE_5_5_STIRRUP = 10.0
EXAMPLE_5_5_AGG = 20.0


def _geometry(
    bw_mm: float,
    h_mm: float,
    *,
    d_mm: float,
    cover_mm: float = EXAMPLE_5_5_COVER,
    stirrup_mm: float = EXAMPLE_5_5_STIRRUP,
    groups: Tuple[RebarGroup, ...] = (),
) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=bw_mm,
        h_mm=h_mm,
        d_effective_mm=d_mm,
        clear_cover_mm=cover_mm,
        stirrup_diameter_mm=stirrup_mm,
        is_bundled=False,
        tension_rebar_groups=groups,
    )


def _design(geometry: BeamGeometry, **kwargs):
    """Run the production design path with the standard Example materials."""
    return run_design_orchestration(
        geometry,
        ConcreteMaterial(fc_prime_mpa=EXAMPLE_5_5_FC, lambda_factor=1.0),
        RebarMaterial(
            fy_mpa=EXAMPLE_5_5_FY, fyt_mpa=EXAMPLE_5_5_FY, es_mpa=200_000.0
        ),
        mu_nmm=EXAMPLE_5_5_MU,
        aggregate_size_mm=EXAMPLE_5_5_AGG,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        **kwargs,
    )


def _entry_for(result, label: str):
    """Return the per-candidate result whose candidate carries ``label``."""
    for entry in result.results:
        if entry.candidate.label == label:
            return entry
    raise AssertionError(f"no candidate labelled {label!r} in the result set")


def _mixed_example_5_5_result(**kwargs):
    """Run Example 5-5 with the mixed-diameter search enabled."""
    return _design(
        _geometry(EXAMPLE_5_5_BW, EXAMPLE_5_5_H, d_mm=EXAMPLE_5_5_D),
        allow_mixed_two_sizes=True,
        **kwargs,
    )


# ---------------------------------------------------------------------------
# 1. A supported mixed-diameter arrangement
# ---------------------------------------------------------------------------


class TestAMixedDiameterArrangementIsSupported:
    """The book's own Example 5-5 selection, 2Φ25 + 1Φ30, is a fully
    supported arrangement: it is compliant with every mandatory check and it
    is eligible for the recommendation."""

    def test_the_book_arrangement_is_enumerated_and_compliant(self) -> None:
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        assert entry.is_compliant, (
            "the book's mixed-diameter selection must satisfy every "
            "mandatory check"
        )
        assert entry.spacing_check.outcome is EvaluationOutcome.PASS
        assert entry.cover_check.outcome is EvaluationOutcome.PASS
        assert entry.capacity_check.outcome is EvaluationOutcome.PASS
        assert entry.min_reinforcement_check is not None
        assert entry.min_reinforcement_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
        )
        assert entry.rect_tie_unrestrained_check is not None
        assert entry.rect_tie_unrestrained_check.outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.NOT_APPLICABLE,
        )

    def test_the_book_arrangement_is_eligible_for_the_recommendation(self) -> None:
        """The model-capability gate no longer withholds a mixed arrangement."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        assert (
            candidate_recommendation_ineligibility_reason(entry.candidate) is None
        )
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.withheld_candidate_count == 0
        assert rationale.withheld_candidate_labels == ()

    def test_the_book_arrangement_provides_the_area_the_book_reports(self) -> None:
        """Mostofinejad Example 5-5, printed p. 202: 2Φ25 + 1Φ30 = 1689 mm²."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        assert entry.candidate.total_area_mm2 == pytest.approx(
            _bar_area(25.0, 2) + _bar_area(30.0, 1), rel=1e-12
        )
        # The book rounds to 1689 mm².
        assert entry.candidate.total_area_mm2 == pytest.approx(1689.0, abs=1.0)


# ---------------------------------------------------------------------------
# 2. Bar-area calculation
# ---------------------------------------------------------------------------


class TestBarAreaCalculation:
    def test_the_area_is_the_sum_of_the_nominal_bar_areas(self) -> None:
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        expected = (
            2 * math.pi * (25.0 ** 2) / 4.0 + 1 * math.pi * (30.0 ** 2) / 4.0
        )
        assert entry.candidate.total_area_mm2 == pytest.approx(expected, rel=1e-12)
        assert entry.candidate.total_bar_count == 3
        assert [g.bar_count for g in entry.candidate.groups] == [2, 1]
        assert [g.bar_diameter_mm for g in entry.candidate.groups] == [25.0, 30.0]

    def test_the_provided_area_is_what_the_capacity_check_used(self) -> None:
        """The capacity check must use the arrangement's OWN provided area."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        intermediates = entry.capacity_check.intermediate_values
        assert intermediates["as_provided_mm2"] == pytest.approx(
            entry.candidate.total_area_mm2, rel=1e-12
        )


# ---------------------------------------------------------------------------
# 3. Effective depth of a mixed layout
# ---------------------------------------------------------------------------


class TestEffectiveDepthOfAMixedLayout:
    def test_the_effective_depth_is_the_area_weighted_centroid(self) -> None:
        """d = h - (cover + stirrup) - sum(A_i * (d_b,i / 2)) / sum(A_i).

        The bars of one layer rest on the stirrup, so each diameter's
        centroid is at its OWN radius above the layer base. The centroid of
        the group is therefore area-weighted, not a single nominal radius.
        """
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        a25 = _bar_area(25.0, 2)
        a30 = _bar_area(30.0, 1)
        layer_base = EXAMPLE_5_5_COVER + EXAMPLE_5_5_STIRRUP
        weighted_y = (
            a25 * (layer_base + 25.0 / 2.0) + a30 * (layer_base + 30.0 / 2.0)
        ) / (a25 + a30)
        expected_d = EXAMPLE_5_5_H - weighted_y
        assert expected_d == pytest.approx(436.45348837209303, rel=1e-12)
        assert entry.capacity_check.intermediate_values["d_effective_mm"] == (
            pytest.approx(expected_d, rel=1e-12)
        )

    def test_the_effective_depth_is_not_the_single_diameter_one(self) -> None:
        """A naive 'largest bar radius' centroid would give a different (and
        wrong) depth: the mixed depth is checked against that difference."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        naive_d = (
            EXAMPLE_5_5_H
            - EXAMPLE_5_5_COVER
            - EXAMPLE_5_5_STIRRUP
            - 30.0 / 2.0
        )
        actual_d = entry.capacity_check.intermediate_values["d_effective_mm"]
        assert actual_d != pytest.approx(naive_d, abs=1e-6)
        assert actual_d > naive_d  # the smaller bars pull the centroid up


# ---------------------------------------------------------------------------
# 4. Clear spacing of the actual group geometry
# ---------------------------------------------------------------------------


class TestClearSpacingOfTheActualGroupGeometry:
    def test_the_clear_gap_is_the_exact_gap_of_the_mixed_layer(self) -> None:
        """gap = (bw - 2*(cover + stirrup) - sum(n_i*d_b,i)) / (n - 1).

        For 2Φ25 + 1Φ30 in a 400 mm beam with 40 mm cover and 10 mm stirrups:
        (400 - 80 - 20 - 80) / 2 = 110.0 mm.
        """
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        expected_gap = (400.0 - 80.0 - 20.0 - 80.0) / 2.0
        assert expected_gap == pytest.approx(110.0)
        assert entry.spacing_check.intermediate_values[
            "provided_clear_spacing_mm"
        ] == pytest.approx(expected_gap, rel=1e-12)

    def test_the_gap_is_not_the_conservative_all_widest_bar_approximation(
        self,
    ) -> None:
        """The superseded approximation used the widest bar for every bar and
        therefore reported 105.0 mm for this layout. The derivation is now
        exact, so 105.0 mm must NOT be reported."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        conservative = (400.0 - 80.0 - 20.0 - 3 * 30.0) / 2.0
        assert conservative == pytest.approx(105.0)
        reported = entry.spacing_check.intermediate_values[
            "provided_clear_spacing_mm"
        ]
        assert reported == pytest.approx(110.0)
        assert reported != pytest.approx(conservative)

    def test_a_uniform_layout_gap_is_unchanged_by_the_exact_derivation(self) -> None:
        """The exact derivation reduces to the old one for a uniform layout:
        sum(n_i*d_b,i) = n*d_b. No uniform layout may change."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "7Φ18")
        expected_gap = (400.0 - 80.0 - 20.0 - 7 * 18.0) / 6.0
        assert expected_gap == pytest.approx(29.0)
        assert entry.spacing_check.intermediate_values[
            "provided_clear_spacing_mm"
        ] == pytest.approx(expected_gap, rel=1e-12)

    def test_the_spacing_rule_limit_is_checked_against_the_actual_diameter(
        self,
    ) -> None:
        """Clause 9-21-2-1-1: gap >= max(25, d_b,max, 4/3*d_agg)."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        intermediates = entry.spacing_check.intermediate_values
        limit = intermediates["required_clear_spacing_mm"]
        assert limit == pytest.approx(max(25.0, 30.0, 4.0 / 3.0 * 20.0))
        assert intermediates["provided_clear_spacing_mm"] >= limit


# ---------------------------------------------------------------------------
# 5. Capacity at the arrangement's own effective depth
# ---------------------------------------------------------------------------


class TestCapacityAtTheArrangementsOwnEffectiveDepth:
    def test_the_capacity_is_verified_at_the_mixed_effective_depth(self) -> None:
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        intermediates = entry.capacity_check.intermediate_values
        as_provided = entry.candidate.total_area_mm2
        d = intermediates["d_effective_mm"]
        expected_phi_mn = _independent_phi_mn(
            as_provided_mm2=as_provided,
            fy_mpa=EXAMPLE_5_5_FY,
            fc_prime_mpa=EXAMPLE_5_5_FC,
            b_mm=EXAMPLE_5_5_BW,
            d_mm=d,
        )
        assert intermediates["phi_mn_nmm"] == pytest.approx(
            expected_phi_mn, rel=1e-9
        )
        assert intermediates["phi_mn_nmm"] >= EXAMPLE_5_5_MU

    def test_the_section_is_tension_controlled(self) -> None:
        """Clause 9-11-2-3: eps_t >= eps_ty + 0.003 -> phi = 0.90."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        intermediates = entry.capacity_check.intermediate_values
        eps_ty = EXAMPLE_5_5_FY / 200_000.0
        assert intermediates["epsilon_t"] >= eps_ty + 0.003
        assert intermediates["phi"] == pytest.approx(0.90)

    def test_the_capacity_is_not_evaluated_at_the_callers_design_depth(self) -> None:
        """The caller's explicit d = 435 mm must not be used for the mixed
        arrangement: the check runs at the arrangement's own d."""
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        d = entry.capacity_check.intermediate_values["d_effective_mm"]
        assert d != pytest.approx(EXAMPLE_5_5_D, abs=1e-6)
        assert d == pytest.approx(436.45348837209303, rel=1e-12)


# ---------------------------------------------------------------------------
# 6. Material classifications, missing inputs, and the layout development length
# ---------------------------------------------------------------------------


class TestMaterialClassificationsAndMissingInputs:
    """The development-length evaluator requires steel grade, concrete weight
    class, coating class and the top-bar placement condition. None of them is
    ever assumed: a missing one blocks the step, for a mixed layout exactly
    as for a uniform one."""

    @staticmethod
    def _classified():
        return dict(
            steel_grade=SteelGradeClass.S400,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
            top_bar_placement=False,
        )

    def test_without_the_classifications_the_mixed_layout_is_blocked(self) -> None:
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        ld = entry.ld_check
        assert ld is not None
        assert ld.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert ld.final_result is None
        codes = {d.code for d in ld.diagnostics}
        assert "MISSING_STEEL_GRADE" in codes
        assert "MISSING_CONCRETE_WEIGHT_CLASS" in codes
        assert "MISSING_COATING_CLASS" in codes
        assert "MISSING_TOP_BAR_PLACEMENT" in codes

    @pytest.mark.parametrize(
        "omitted",
        [
            "steel_grade",
            "concrete_weight_class",
            "coating_class",
            "top_bar_placement",
        ],
    )
    def test_every_single_missing_classification_blocks_the_step(
        self, omitted: str
    ) -> None:
        inputs = self._classified()
        inputs[omitted] = None
        result = _mixed_example_5_5_result(**inputs)
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        ld = entry.ld_check
        assert ld is not None
        assert ld.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert ld.final_result is None
        assert f"MISSING_{omitted.upper()}" in {d.code for d in ld.diagnostics}

    def test_with_the_classifications_the_layout_length_is_computed(self) -> None:
        result = _mixed_example_5_5_result(**self._classified())
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        ld = entry.ld_check
        assert ld is not None
        assert ld.outcome is EvaluationOutcome.COMPUTED
        assert ld.final_result is not None

    def test_the_layout_length_is_the_largest_per_diameter_value(self) -> None:
        """The composition is the code's own 'take the larger value' rule
        (Clauses 9-21-4-2 / 9-21-4-5-2), applied to the verified per-bar
        results."""
        result = _mixed_example_5_5_result(**self._classified())
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        ld = entry.ld_check
        assert ld is not None
        intermediates = ld.intermediate_values
        per_diameter = {
            key: value
            for key, value in intermediates.items()
            if key.startswith("ld_diameter_")
        }
        assert set(per_diameter) == {"ld_diameter_25mm", "ld_diameter_30mm"}
        assert ld.final_result == pytest.approx(
            max(per_diameter.values()), rel=1e-12
        )
        assert intermediates["governing_diameter_mm"] == pytest.approx(30.0)

    def test_the_per_diameter_values_match_an_independent_recomputation(
        self,
    ) -> None:
        """The per-diameter values are recomputed here from the geometry,
        NOT read back from the implementation's own equivalent-spacing helper.

        The independent recomputation uses the conservative group bound
        directly: the half centre-to-centre distance of the group is
        ``gap/2 + d_min/2``, and the concrete-surface limb is the established
        per-bar rule ``cover + d/2``.
        """
        result = _mixed_example_5_5_result(**self._classified())
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        intermediates = entry.ld_check.intermediate_values
        gap = entry.spacing_check.intermediate_values[
            "provided_clear_spacing_mm"
        ]
        group_half_cc = gap / 2.0 + 25.0 / 2.0
        for diameter in (25.0, 30.0):
            c_b = min(
                EXAMPLE_5_5_COVER + diameter / 2.0,
                group_half_cc,
            )
            expected = _independent_ld_from_c_b(
                bar_diameter_mm=diameter,
                c_b_mm=c_b,
                fy_mpa=EXAMPLE_5_5_FY,
                fc_prime_mpa=EXAMPLE_5_5_FC,
            )
            key = f"ld_diameter_{int(diameter)}mm"
            assert intermediates[key] == pytest.approx(expected, rel=1e-12)

    def test_the_equivalent_clear_spacing_reduces_to_the_gap_for_the_smallest(
        self,
    ) -> None:
        """For the smallest bar the equivalent clear spacing IS the layout's
        own gap, so the uniform and the mixed formulations coincide."""
        assert equivalent_clear_spacing_mm(
            layout_clear_spacing_mm=110.0,
            bar_diameter_mm=25.0,
            smallest_diameter_mm=25.0,
        ) == pytest.approx(110.0)
        # The larger bar gets a SMALLER equivalent clear spacing (the
        # conservative direction): the equivalent spacing reproduces the
        # conservative group half centre-to-centre bound
        # gap/2 + d_min/2 = 110/2 + 25/2 = 67.5 mm, so
        # (clear_equivalent + 30)/2 = 67.5 -> clear_equivalent = 105.0 mm.
        assert equivalent_clear_spacing_mm(
            layout_clear_spacing_mm=110.0,
            bar_diameter_mm=30.0,
            smallest_diameter_mm=25.0,
        ) == pytest.approx(105.0)

    def test_a_uniform_layout_length_is_unchanged(self) -> None:
        """The uniform path delegates to the verified per-bar evaluator, so a
        single-diameter layout produces exactly the same l_d as before."""
        result = _mixed_example_5_5_result(**self._classified())
        entry = _entry_for(result, "7Φ18")
        ld = entry.ld_check
        assert ld is not None
        assert ld.outcome is EvaluationOutcome.COMPUTED
        gap = entry.spacing_check.intermediate_values[
            "provided_clear_spacing_mm"
        ]
        expected = _independent_ld(
            bar_diameter_mm=18.0,
            clear_spacing_mm=gap,
            concrete_cover_mm=EXAMPLE_5_5_COVER,
            fy_mpa=EXAMPLE_5_5_FY,
            fc_prime_mpa=EXAMPLE_5_5_FC,
        )
        assert ld.final_result == pytest.approx(expected, rel=1e-12)

    def test_the_layout_helper_distinguishes_the_distinct_diameters(self) -> None:
        groups = (
            RebarGroup(bar_diameter_mm=30.0, bar_count=1),
            RebarGroup(bar_diameter_mm=25.0, bar_count=2),
        )
        assert distinct_bar_diameters_mm(groups) == (25.0, 30.0)


# ---------------------------------------------------------------------------
# 7. Unsupported and non-compliant candidates are rejected
# ---------------------------------------------------------------------------


class TestUnsupportedAndNonCompliantCandidatesAreRejected:
    def test_a_multi_layer_mixed_layout_is_blocked(self) -> None:
        """The clear-gap derivation is the single-layer one, so a layout that
        spans more than one layer cannot be evaluated -> BLOCKED, never
        silently passed."""
        groups = (
            RebarGroup(bar_diameter_mm=16.0, bar_count=2, layer_index=1),
            RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=2),
        )
        geometry = _geometry(
            300.0,
            500.0,
            d_mm=440.0,
            groups=groups,
        )
        result = run_design_orchestration(
            geometry,
            ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0),
            RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200_000.0),
            mu_nmm=100.0e6,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        )
        assert result.is_check_mode is True
        ld = result.results[0].ld_check
        assert ld is not None
        assert ld.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert ld.final_result is None
        assert "LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED" in {
            d.code for d in ld.diagnostics
        }

    def test_a_non_compliant_mixed_candidate_is_never_recommended(self) -> None:
        """A mixed arrangement that fails a mandatory check is rejected and
        is never the recommendation."""
        result = _mixed_example_5_5_result()
        rejected = [
            entry
            for entry in result.results
            if len(entry.candidate.groups) > 1 and not entry.is_compliant
        ]
        assert rejected, "the mixed search must contain rejected arrangements"
        recommended = result.recommended_candidate
        assert recommended is not None
        for entry in rejected:
            assert entry.candidate is not recommended
            assert entry.block_reason is not None

    def test_a_mixed_candidate_that_fails_the_spacing_rule_is_rejected(
        self,
    ) -> None:
        """A mixed arrangement whose clear spacing violates Clause
        9-21-2-1-1 must fail the spacing check."""
        result = _mixed_example_5_5_result()
        spacing_failures = [
            entry
            for entry in result.results
            if len(entry.candidate.groups) > 1
            and entry.spacing_check.outcome is EvaluationOutcome.FAIL
        ]
        assert spacing_failures
        for entry in spacing_failures:
            assert entry.is_compliant is False
            intermediates = entry.spacing_check.intermediate_values
            assert (
                intermediates["provided_clear_spacing_mm"]
                < intermediates["required_clear_spacing_mm"]
            )

    def test_the_layout_evaluator_rejects_an_empty_layout(self) -> None:
        step = evaluate_layout_development_length(
            groups=(),
            clear_spacing_mm=50.0,
            concrete_cover_mm=40.0,
            yield_stress_mpa=400.0,
            concrete_strength_mpa=35.0,
        )
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None


# ---------------------------------------------------------------------------
# 8. Ranking and recommendation consistency
# ---------------------------------------------------------------------------


class TestRankingAndRecommendationConsistency:
    def test_the_recommendation_is_the_minimum_excess_compliant_arrangement(
        self,
    ) -> None:
        """BG-PROJ-SEL-001 rule 1: the smallest excess steel area among the
        arrangements that pass every mandatory check."""
        result = _mixed_example_5_5_result()
        recommended = result.recommended_candidate
        assert recommended is not None
        compliant_excess = [
            entry.candidate.excess_area_mm2
            for entry in result.results
            if entry.is_compliant
        ]
        assert compliant_excess
        assert recommended.excess_area_mm2 == pytest.approx(
            min(compliant_excess), abs=1e-9
        )

    def test_the_reported_rationale_names_the_reported_arrangement(self) -> None:
        """The selected arrangement is the arrangement that was evaluated and
        reported."""
        result = _mixed_example_5_5_result()
        recommended = result.recommended_candidate
        rationale = result.selection_rationale
        assert recommended is not None
        assert rationale is not None
        assert rationale.selected_label == recommended.label
        assert rationale.selected_total_area_mm2 == pytest.approx(
            recommended.total_area_mm2, rel=1e-12
        )
        assert rationale.policy_first_choice_label == recommended.label
        assert rationale.selected_is_uniform_diameter is False
        entry = next(e for e in result.results if e.candidate is recommended)
        assert rationale.selected_effective_depth_mm == pytest.approx(
            entry.capacity_check.intermediate_values["d_effective_mm"], rel=1e-12
        )
        assert rationale.selected_capacity_nmm == pytest.approx(
            entry.capacity_check.intermediate_values["phi_mn_nmm"], rel=1e-12
        )

    def test_the_mixed_arrangement_is_recommended_for_an_engineering_reason(
        self,
    ) -> None:
        """The recommendation changed because the mixed arrangement carries
        LESS steel and still satisfies the demand and every mandatory check
        — not merely because it became eligible."""
        uniform_run = _design(
            _geometry(EXAMPLE_5_5_BW, EXAMPLE_5_5_H, d_mm=EXAMPLE_5_5_D)
        )
        mixed_run = _mixed_example_5_5_result()
        uniform = uniform_run.recommended_candidate
        mixed = mixed_run.recommended_candidate
        assert uniform is not None and mixed is not None
        # Both are compliant with every mandatory check.
        for run, candidate in ((uniform_run, uniform), (mixed_run, mixed)):
            entry = next(e for e in run.results if e.candidate is candidate)
            assert entry.is_compliant
            assert entry.capacity_check.intermediate_values["phi_mn_nmm"] >= (
                EXAMPLE_5_5_MU
            )
        # The mixed arrangement carries less steel.
        assert mixed.total_area_mm2 < uniform.total_area_mm2
        assert mixed.excess_area_mm2 < uniform.excess_area_mm2

    def test_the_search_bounds_are_reported_with_the_recommendation(self) -> None:
        result = _mixed_example_5_5_result()
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.search_allow_mixed_two_sizes is True
        assert rationale.search_min_bars == 2
        assert rationale.search_max_bars == 8
        assert rationale.search_max_excess_ratio == pytest.approx(0.50)


# ---------------------------------------------------------------------------
# 9. Mostofinejad Example 5-5 through the real production path
# ---------------------------------------------------------------------------


class TestExample5_5ThroughTheProductionPath:
    """Mostofinejad Vol. 1 Example 5-5 (printed pp. 201-202):
    b = 400 mm, h = 500 mm, d = 435 mm, Mu = 240 kN*m, f'c = 35 MPa,
    fy = 400 MPa. The book requires As = 1636 mm² and selects
    2Φ25 + 1Φ30 = 1689 mm²."""

    def test_the_required_area_matches_the_independent_recomputation(self) -> None:
        result = _mixed_example_5_5_result()
        expected = _independent_as_req(
            EXAMPLE_5_5_BW, EXAMPLE_5_5_D, EXAMPLE_5_5_MU, EXAMPLE_5_5_FC,
            EXAMPLE_5_5_FY,
        )
        assert expected == pytest.approx(1635.973139355086, rel=1e-9)
        assert result.as_design_mm2 == pytest.approx(expected, rel=1e-12)

    def test_the_book_arrangement_is_compliant_in_the_production_path(
        self,
    ) -> None:
        result = _mixed_example_5_5_result()
        entry = _entry_for(result, "2Φ25 + 1Φ30")
        assert entry.is_compliant
        assert entry.candidate.total_area_mm2 == pytest.approx(1688.606051, rel=1e-9)
        assert entry.capacity_check.intermediate_values["d_effective_mm"] == (
            pytest.approx(436.45348837209303, rel=1e-12)
        )
        assert entry.capacity_check.intermediate_values["phi_mn_nmm"] == (
            pytest.approx(248.067171e6, abs=1.0)
        )
        assert entry.capacity_check.intermediate_values["phi_mn_nmm"] >= (
            EXAMPLE_5_5_MU
        )
        assert entry.spacing_check.intermediate_values[
            "provided_clear_spacing_mm"
        ] == pytest.approx(110.0)
        assert entry.spacing_check.outcome is EvaluationOutcome.PASS

    def test_the_default_search_is_unchanged_by_the_capability(self) -> None:
        """The default search is a documented search bound and is NOT widened
        by this capability: the default recommendation for Example 5-5 is
        still the uniform 7Φ18."""
        result = _design(
            _geometry(EXAMPLE_5_5_BW, EXAMPLE_5_5_H, d_mm=EXAMPLE_5_5_D)
        )
        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended.label == "7Φ18"
        assert recommended.total_area_mm2 == pytest.approx(1781.283035, rel=1e-9)
        assert len(result.candidates) == 11

    def test_the_mixed_search_recommendation_is_verified_and_reported(self) -> None:
        """With the mixed search enabled the policy selects the minimum-excess
        compliant arrangement, which is mixed, and every reported number
        belongs to that same arrangement."""
        result = _mixed_example_5_5_result()
        recommended = result.recommended_candidate
        assert recommended is not None
        assert len(recommended.groups) == 2
        entry = next(e for e in result.results if e.candidate is recommended)
        assert entry.is_compliant
        assert entry.capacity_check.intermediate_values["phi_mn_nmm"] >= (
            EXAMPLE_5_5_MU
        )
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.selected_label == recommended.label
        assert rationale.selected_total_area_mm2 == pytest.approx(
            recommended.total_area_mm2, rel=1e-12
        )


# ---------------------------------------------------------------------------
# 10. Regression protection for the existing single-diameter examples
# ---------------------------------------------------------------------------


class TestSingleDiameterExamplesAreUnaffected:
    """The mixed-diameter capability must not change any single-diameter
    result. Examples 5-1 and 5-2 are fixed-As capacity checks; Examples 5-5
    and 5-6 are design examples whose default recommendations are the
    uniform arrangements the repository already documents."""

    def test_example_5_1_capacity_check_is_unchanged(self) -> None:
        """Mostofinejad Example 5-1 (printed p. 193): b = 300, d = 450,
        As = 2121 mm² (3Φ30), f'c = 28, fy = 400 -> phi*Mn = 297.9 kN*m."""
        from beamgenius.engine.flexure_mabhas9 import (
            evaluate_mabhas9_flexural_capacity,
        )

        geometry = _geometry(300.0, 500.0, d_mm=450.0)
        step = evaluate_mabhas9_flexural_capacity(
            geometry,
            ConcreteMaterial(fc_prime_mpa=28.0, lambda_factor=1.0),
            RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200_000.0),
            as_provided_mm2=2121.0,
            mu_nmm=None,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.intermediate_values["a_mm"] == pytest.approx(118.82, abs=0.05)
        assert step.intermediate_values["epsilon_t"] == pytest.approx(
            0.006657, abs=1e-5
        )
        assert step.intermediate_values["phi"] == pytest.approx(0.90)
        assert step.final_result == pytest.approx(297.9e6, rel=2e-3)

    def test_example_5_2_capacity_check_is_unchanged(self) -> None:
        """Mostofinejad Example 5-2 (printed p. 194): b = 300, d = 450,
        As = 2724 mm², transition zone -> phi*Mn = 350.16 kN*m and a FAIL
        per Clause 9-11-2-3."""
        from beamgenius.engine.flexure_mabhas9 import (
            evaluate_mabhas9_flexural_capacity,
        )

        geometry = _geometry(300.0, 500.0, d_mm=450.0)
        step = evaluate_mabhas9_flexural_capacity(
            geometry,
            ConcreteMaterial(fc_prime_mpa=28.0, lambda_factor=1.0),
            RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200_000.0),
            as_provided_mm2=2724.0,
            mu_nmm=None,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        )
        assert step.outcome is EvaluationOutcome.FAIL
        assert step.intermediate_values["a_mm"] == pytest.approx(152.605, abs=0.05)
        assert step.intermediate_values["epsilon_t"] == pytest.approx(
            0.004519, abs=1e-5
        )
        assert step.intermediate_values["phi"] == pytest.approx(0.85995, abs=1e-4)
        assert step.final_result == pytest.approx(350.16e6, rel=1e-4)

    def test_example_5_5_default_recommendation_is_unchanged(self) -> None:
        """7Φ18 = 1781.28 mm², excess 145.31 mm², d = 441.0 mm."""
        result = _design(
            _geometry(EXAMPLE_5_5_BW, EXAMPLE_5_5_H, d_mm=EXAMPLE_5_5_D)
        )
        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended.label == "7Φ18"
        assert recommended.total_area_mm2 == pytest.approx(1781.283035, rel=1e-9)
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.selected_excess_area_mm2 == pytest.approx(
            145.3099, abs=1e-3
        )
        assert rationale.selected_effective_depth_mm == pytest.approx(
            441.0, rel=1e-12
        )
        assert rationale.runner_up_label == "3Φ28"

    def test_example_5_6_main_default_recommendation_is_unchanged(self) -> None:
        """Mostofinejad Example 5-6 main (printed pp. 202-205): b = 350,
        h = 600, d = 535, Mu = 401.6 kN*m, f'c = 28, fy = 350. The source's
        own selection is 4Φ30 = 2827.43 mm²."""
        result = run_design_orchestration(
            _geometry(350.0, 600.0, d_mm=535.0),
            ConcreteMaterial(fc_prime_mpa=28.0, lambda_factor=1.0),
            RebarMaterial(fy_mpa=350.0, fyt_mpa=350.0, es_mpa=200_000.0),
            mu_nmm=401.6e6,
            aggregate_size_mm=20.0,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        )
        recommended = result.recommended_candidate
        assert recommended is not None
        assert recommended.label == "4Φ30"
        assert recommended.total_area_mm2 == pytest.approx(2827.4334, rel=1e-6)
        rationale = result.selection_rationale
        assert rationale is not None
        assert rationale.selected_effective_depth_mm == pytest.approx(
            535.0, rel=1e-12
        )

    def test_the_uniform_candidate_set_is_unchanged(self) -> None:
        """The compliant uniform set of Example 5-5 is the one the repository
        already documented."""
        result = _design(
            _geometry(EXAMPLE_5_5_BW, EXAMPLE_5_5_H, d_mm=EXAMPLE_5_5_D)
        )
        assert sorted(c.label for c in result.compliant_candidates) == [
            "2Φ36",
            "3Φ28",
            "3Φ30",
            "3Φ32",
            "4Φ25",
            "5Φ22",
            "6Φ20",
            "6Φ22",
            "7Φ18",
            "7Φ20",
        ]
