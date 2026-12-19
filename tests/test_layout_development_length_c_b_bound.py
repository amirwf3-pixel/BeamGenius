"""Conservative mixed-group ``c_b`` bound for the layout development length.

Scope
-----
This file is the executable form of the 2026-10-21 audit correction of the
mixed-diameter development-length composition
(``engine.development_length_layout_mabhas9``).

The defect it protects against
------------------------------
Before the correction the layout evaluator derived a per-diameter equivalent
clear spacing as

    clear_equivalent(d) = gap + (d_min - d) / 2

which reproduces the half centre-to-centre distance of the bar of diameter
``d`` **assuming it is adjacent to the smallest bar** — a per-bar reading of
the code's definition of ``c_b``.  Under the clause's *group* wording ("half
the centre-to-centre distance of the bars or wires being developed") the
confinement distance of the whole developed group is the **minimum** half
centre-to-centre distance anywhere in the group, which the superseded
formula did not bound: it reported a development length up to ~15 % (and in
the extreme ~29 %) **smaller** than the conservative group bound.

The correction
--------------
The module now uses the **order-independent conservative group bound**

    group half centre-to-centre distance = gap/2 + d_min/2

which is a lower bound of the true minimum half centre-to-centre distance of
the group (for two adjacent bars of diameters ``d_i`` and ``d_j`` the half
centre-to-centre distance is ``(gap + d_i/2 + d_j/2)/2 >= gap/2 + d_min/2``),
and it reproduces that bound through the verified per-bar evaluator with the
equivalent clear-spacing input

    clear_equivalent(d) = gap + d_min - d

because ``(clear_equivalent(d) + d)/2 == gap/2 + d_min/2``.

How these tests are written
---------------------------
Every expected number is **recomputed in this file** from the geometry and
from the Mabhas 9 equations.  Nothing is read back from the implementation's
own equivalent-spacing helper, so a wrong derivation in the implementation
fails these tests instead of being confirmed by them.

Sources
-------
* Mabhas 9 (1399, 5th ed.) Clause 9-21-3-2-1 and Eq. (9-21-1) — Printed
  p. 425 / PDF p. 445 (the development length and the definition of ``c_b``);
* Eq. (9-21-2) — Printed p. 426 / PDF p. 446 (K_tr, the 2.5 confinement cap);
* Table 9-21-3 — Printed p. 427 / PDF p. 447 (psi_g, psi_e, psi_s, psi_t);
* Clause 9-21-2-1-1 — the longitudinal clear-spacing rule (Printed p. 420 /
  PDF p. 440);
* Clause 9-21-4-2 (different-diameter tension lap) — Printed p. 438 /
  PDF p. 458 — and Clause 9-21-4-5-2 (different-diameter compression lap) —
  Printed p. 440 / PDF p. 460: the code's own "take the larger value"
  combination of different-diameter requirements.
"""

from __future__ import annotations

import itertools
import math
from typing import Dict, Iterable, List, Sequence, Tuple

import pytest

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteWeightClass,
    EvaluationOutcome,
    SteelGradeClass,
)
from beamgenius.domain.models import RebarGroup
from beamgenius.engine.development_length_layout_mabhas9 import (
    evaluate_layout_development_length,
    group_half_centre_to_centre_mm,
)
from beamgenius.engine.development_length_mabhas9 import (
    evaluate_dev_length_tension,
)


# ---------------------------------------------------------------------------
# Independent arithmetic (Mabhas 9 source values, recomputed here)
# ---------------------------------------------------------------------------

FY_MPA = 400.0
FC_MPA = 35.0


def _psi_s(bar_diameter_mm: float) -> float:
    """Table 9-21-3: psi_s = 0.8 for d_b < 20 mm, else 1.0."""
    return 0.8 if bar_diameter_mm < 20.0 else 1.0


def _ld_from_c_b(
    *,
    bar_diameter_mm: float,
    c_b_mm: float,
    fy_mpa: float = FY_MPA,
    fc_prime_mpa: float = FC_MPA,
) -> float:
    """Independent Eq. (9-21-1) development length from an EXPLICIT c_b.

    l_d = (psi_t*psi_e*psi_s*psi_g / (lambda * min(c_b/d_b, 2.5)))
          * (0.9 * f_y / sqrt(f'c)) * d_b,  with K_tr = 0 and the 300 mm floor
    of Clause 9-21-3-2-1-ب.  The c_b is supplied by the caller, so the test
    decides the confinement distance itself.
    """
    confinement_index = min(c_b_mm / bar_diameter_mm, 2.5)
    ld_equation = (
        (1.0 * 1.0 * _psi_s(bar_diameter_mm) * 1.0)
        / (1.0 * confinement_index)
        * (0.9 * fy_mpa / math.sqrt(fc_prime_mpa))
        * bar_diameter_mm
    )
    return max(ld_equation, 300.0)


def _group_bound_c_b(
    *,
    bar_diameter_mm: float,
    cover_mm: float,
    gap_mm: float,
    smallest_diameter_mm: float,
) -> float:
    """The conservative group bound of c_b for a bar of ``bar_diameter_mm``.

    ``min(cover + d/2, gap/2 + d_min/2)``: the established per-bar
    concrete-surface limb, and the group half centre-to-centre bound.
    """
    return min(
        cover_mm + bar_diameter_mm / 2.0,
        gap_mm / 2.0 + smallest_diameter_mm / 2.0,
    )


def _adjacent_half_centre_to_centre(
    *, gap_mm: float, diameter_a_mm: float, diameter_b_mm: float
) -> float:
    """Half the centre-to-centre distance of two adjacent bars."""
    return (gap_mm + diameter_a_mm / 2.0 + diameter_b_mm / 2.0) / 2.0


def _bars_of(spec: Sequence[Tuple[float, int]]) -> List[float]:
    """Expand a (diameter, count) specification into the physical bar list."""
    bars: List[float] = []
    for diameter, count in spec:
        bars.extend([diameter] * count)
    return bars


# ---------------------------------------------------------------------------
# The regression cases required by the audit
# ---------------------------------------------------------------------------

#: ``(label, groups, gap_mm, cover_mm)``.  The gap of the Example 5-5 cases is
#: the exact gap of the modelled single layer of the 400 x 500 mm beam with a
#: 40 mm cover and 10 mm stirrups:
#:   4Φ20 + 1Φ22 -> (400 - 2*(40+10) - (4*20+22)) / 4 = 49.5 mm
#:   2Φ25 + 1Φ30 -> (400 - 2*(40+10) - (2*25+30)) / 2 = 110.0 mm
_CASES: Tuple[Tuple[str, Tuple[Tuple[float, int], ...], float, float], ...] = (
    (
        "2x16 + 1x40 (small cover)",
        ((16.0, 2), (40.0, 1)),
        54.0,
        25.0,
    ),
    (
        "2x20 + 1x36",
        ((20.0, 2), (36.0, 1)),
        49.5,
        40.0,
    ),
    (
        "3x25 + 1x36",
        ((25.0, 3), (36.0, 1)),
        45.0,
        40.0,
    ),
    (
        "Ex5-5 4x20 + 1x22",
        ((20.0, 4), (22.0, 1)),
        49.5,
        40.0,
    ),
    (
        "Ex5-5 2x25 + 1x30",
        ((25.0, 2), (30.0, 1)),
        110.0,
        40.0,
    ),
)

_CASE_IDS = [case[0] for case in _CASES]


def _groups(spec: Sequence[Tuple[float, int]]) -> Tuple[RebarGroup, ...]:
    return tuple(
        RebarGroup(bar_diameter_mm=diameter, bar_count=count)
        for diameter, count in spec
    )


def _evaluate(
    spec: Sequence[Tuple[float, int]],
    *,
    gap_mm: float,
    cover_mm: float,
):
    return evaluate_layout_development_length(
        groups=_groups(spec),
        clear_spacing_mm=gap_mm,
        concrete_cover_mm=cover_mm,
        yield_stress_mpa=FY_MPA,
        concrete_strength_mpa=FC_MPA,
        steel_grade=SteelGradeClass.S400,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
        top_bar_placement=False,
        # The bundling state must be established: only an explicit False
        # unlocks the unbundled evaluation (see
        # LAYOUT_BUNDLING_STATE_UNKNOWN).
        is_bundled=False,
    )


# ---------------------------------------------------------------------------
# 1. The group bound itself
# ---------------------------------------------------------------------------


class TestTheConservativeGroupBound:
    """The group half centre-to-centre bound is ``gap/2 + d_min/2``."""

    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_bound_is_half_the_gap_plus_half_the_smallest_bar(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        smallest = min(diameter for diameter, _ in spec)
        assert group_half_centre_to_centre_mm(
            layout_clear_spacing_mm=gap_mm,
            smallest_diameter_mm=smallest,
        ) == pytest.approx(gap_mm / 2.0 + smallest / 2.0)

    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_bound_is_never_larger_than_any_actual_adjacent_pair(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        """For EVERY physical ordering of the bars, the smallest actual half
        centre-to-centre distance is at least the group bound.

        This is what makes the bound conservative *and* order-independent: it
        is a lower bound of the true minimum, so using it can only reduce
        ``c_b`` and therefore only increase ``l_d``.
        """
        smallest = min(diameter for diameter, _ in spec)
        bound = gap_mm / 2.0 + smallest / 2.0
        bars = _bars_of(spec)
        orderings = set(itertools.permutations(bars))
        assert orderings
        for ordering in orderings:
            actual_min = min(
                _adjacent_half_centre_to_centre(
                    gap_mm=gap_mm,
                    diameter_a_mm=ordering[index],
                    diameter_b_mm=ordering[index + 1],
                )
                for index in range(len(ordering) - 1)
            )
            assert actual_min >= bound - 1e-12, (
                f"ordering {ordering} has a half centre-to-centre distance "
                f"{actual_min} mm below the group bound {bound} mm"
            )

    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_bound_is_stricter_than_the_superseded_per_bar_value(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        """The superseded formula assumed the bar of diameter ``d`` is
        adjacent to the SMALLEST bar.  Its implied half centre-to-centre
        distance is ``gap/2 + d_min/4 + d/4``, which is LARGER than the group
        bound for every bar larger than ``d_min`` — the direction in which the
        superseded result was non-conservative.
        """
        smallest = min(diameter for diameter, _ in spec)
        bound = gap_mm / 2.0 + smallest / 2.0
        for diameter, _ in spec:
            superseded_half_cc = gap_mm / 2.0 + smallest / 4.0 + diameter / 4.0
            assert superseded_half_cc >= bound - 1e-12
            if diameter > smallest:
                assert superseded_half_cc > bound + 1e-12


# ---------------------------------------------------------------------------
# 2. The layout development length equals the independent group-bound result
# ---------------------------------------------------------------------------


class TestTheLayoutDevelopmentLengthMatchesTheGroupBound:
    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_layout_value_is_the_largest_per_diameter_group_bound_value(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        step = _evaluate(spec, gap_mm=gap_mm, cover_mm=cover_mm)
        assert step.outcome is EvaluationOutcome.COMPUTED
        smallest = min(diameter for diameter, _ in spec)
        expected_by_diameter = {
            diameter: _ld_from_c_b(
                bar_diameter_mm=diameter,
                c_b_mm=_group_bound_c_b(
                    bar_diameter_mm=diameter,
                    cover_mm=cover_mm,
                    gap_mm=gap_mm,
                    smallest_diameter_mm=smallest,
                ),
            )
            for diameter, _ in spec
        }
        expected = max(expected_by_diameter.values())
        assert step.final_result is not None
        assert step.final_result == pytest.approx(expected, rel=1e-12)
        # The per-diameter intermediates agree with the independent values.
        for diameter, value in expected_by_diameter.items():
            key = f"ld_diameter_{int(diameter)}mm"
            assert step.intermediate_values[key] == pytest.approx(
                value, rel=1e-12
            )

    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_layout_value_is_never_below_the_group_bound_for_any_ordering(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        """For every physical ordering of the bars, the reported layout
        development length is at least the value that ordering's own actual
        minimum half centre-to-centre distance would produce.

        The reported value is therefore never an under-estimate for any
        arrangement the engineer might build.
        """
        step = _evaluate(spec, gap_mm=gap_mm, cover_mm=cover_mm)
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.final_result is not None
        smallest = min(diameter for diameter, _ in spec)
        bars = _bars_of(spec)
        for ordering in set(itertools.permutations(bars)):
            actual_min = min(
                _adjacent_half_centre_to_centre(
                    gap_mm=gap_mm,
                    diameter_a_mm=ordering[index],
                    diameter_b_mm=ordering[index + 1],
                )
                for index in range(len(ordering) - 1)
            )
            ordering_value = max(
                _ld_from_c_b(
                    bar_diameter_mm=diameter,
                    c_b_mm=min(cover_mm + diameter / 2.0, actual_min),
                )
                for diameter, _ in spec
            )
            assert step.final_result >= ordering_value - 1e-9

    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_permuted_group_decomposition_gives_the_same_value(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        """The composition depends on the diameters present, not on the order
        in which the groups are declared."""
        forward = _evaluate(spec, gap_mm=gap_mm, cover_mm=cover_mm)
        reversed_groups = _evaluate(
            tuple(reversed(spec)), gap_mm=gap_mm, cover_mm=cover_mm
        )
        assert forward.outcome is EvaluationOutcome.COMPUTED
        assert reversed_groups.outcome is EvaluationOutcome.COMPUTED
        assert forward.final_result == pytest.approx(
            reversed_groups.final_result, rel=1e-12
        )
        assert (
            forward.intermediate_values["governing_diameter_mm"]
            == pytest.approx(
                reversed_groups.intermediate_values["governing_diameter_mm"]
            )
        )

    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_layout_trace_reports_the_bar_counts_not_the_group_counts(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        """The human-readable trace names the number of BARS in each diameter
        group (``2x25mm + 1x30mm``), not the number of groups."""
        step = _evaluate(spec, gap_mm=gap_mm, cover_mm=cover_mm)
        expected = " + ".join(
            f"{count}x{diameter:g}mm"
            for diameter, count in sorted(spec, key=lambda item: item[0])
        )
        assert step.normalized_inputs["layout"] == expected
        assert expected in step.message


# ---------------------------------------------------------------------------
# 3. The equivalent spacing reproduces the bound (algebra verified here)
# ---------------------------------------------------------------------------


class TestTheEquivalentSpacingReproducesTheBound:
    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_equivalent_spacing_solves_the_bound_equation(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        """``(clear_equivalent(d) + d)/2 == gap/2 + d_min/2``.

        The equivalent spacing is derived HERE (not taken from the
        implementation) and the implementation's own reported per-diameter
        equivalent spacing is checked against it.
        """
        smallest = min(diameter for diameter, _ in spec)
        bound = gap_mm / 2.0 + smallest / 2.0
        step = _evaluate(spec, gap_mm=gap_mm, cover_mm=cover_mm)
        assert step.outcome is EvaluationOutcome.COMPUTED
        for diameter, _ in spec:
            equivalent = gap_mm + smallest - diameter
            assert (equivalent + diameter) / 2.0 == pytest.approx(bound)
            reported = step.intermediate_values[
                f"equivalent_clear_spacing_{int(diameter)}mm"
            ]
            assert reported == pytest.approx(equivalent, rel=1e-12)

    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_group_bound_is_reported_for_auditability(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        smallest = min(diameter for diameter, _ in spec)
        step = _evaluate(spec, gap_mm=gap_mm, cover_mm=cover_mm)
        assert step.intermediate_values["group_half_centre_to_centre_mm"] == (
            pytest.approx(gap_mm / 2.0 + smallest / 2.0, rel=1e-12)
        )
        assert step.intermediate_values["layout_clear_spacing_mm"] == (
            pytest.approx(gap_mm, rel=1e-12)
        )
        assert step.intermediate_values["smallest_diameter_mm"] == (
            pytest.approx(smallest, rel=1e-12)
        )


# ---------------------------------------------------------------------------
# 4. The uniform path is untouched
# ---------------------------------------------------------------------------


class TestTheUniformPathIsUntouched:
    def test_a_uniform_layout_delegates_to_the_verified_per_bar_evaluator(
        self,
    ) -> None:
        """A single-diameter layout produces exactly the per-bar evaluator's
        step: the mixed-layout correction must not touch the verified
        uniform arithmetic."""
        per_bar = evaluate_dev_length_tension(
            steel_grade=SteelGradeClass.S400,
            bar_diameter_mm=18.0,
            yield_stress_mpa=FY_MPA,
            concrete_strength_mpa=FC_MPA,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
            top_bar_placement=False,
            concrete_cover_mm=40.0,
            clear_spacing_mm=29.0,
            apply_k_tr=False,
            apply_excess_reinforcement_reduction=False,
        )
        layout = evaluate_layout_development_length(
            groups=(RebarGroup(bar_diameter_mm=18.0, bar_count=7),),
            clear_spacing_mm=29.0,
            concrete_cover_mm=40.0,
            yield_stress_mpa=FY_MPA,
            concrete_strength_mpa=FC_MPA,
            steel_grade=SteelGradeClass.S400,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
            top_bar_placement=False,
            is_bundled=False,
        )
        assert layout.outcome is EvaluationOutcome.COMPUTED
        assert per_bar.outcome is EvaluationOutcome.COMPUTED
        assert layout.final_result == pytest.approx(
            per_bar.final_result, rel=1e-12
        )
        assert dict(layout.normalized_inputs) == dict(
            per_bar.normalized_inputs
        )

    def test_a_uniform_layout_equals_the_independent_recomputation(self) -> None:
        step = _evaluate(((18.0, 7),), gap_mm=29.0, cover_mm=40.0)
        expected = _ld_from_c_b(
            bar_diameter_mm=18.0,
            c_b_mm=min(40.0 + 18.0 / 2.0, (29.0 + 18.0) / 2.0),
        )
        assert step.final_result == pytest.approx(expected, rel=1e-12)


# ---------------------------------------------------------------------------
# 5. Negative control: the superseded formula was non-conservative
# ---------------------------------------------------------------------------


class TestTheSupersededFormulaWasNonConservative:
    """The correction is only meaningful if the superseded formula really did
    under-report the development length.  This class is the negative control:
    it recomputes the superseded value and proves the implementation is now
    strictly more conservative wherever the confinement limb binds."""

    @pytest.mark.parametrize("label,spec,gap_mm,cover_mm", _CASES, ids=_CASE_IDS)
    def test_the_superseded_value_is_not_below_the_corrected_one(
        self,
        label: str,
        spec: Sequence[Tuple[float, int]],
        gap_mm: float,
        cover_mm: float,
    ) -> None:
        smallest = min(diameter for diameter, _ in spec)
        superseded_by_diameter = {
            diameter: _ld_from_c_b(
                bar_diameter_mm=diameter,
                c_b_mm=min(
                    cover_mm + diameter / 2.0,
                    (gap_mm + (smallest - diameter) / 2.0 + diameter) / 2.0,
                ),
            )
            for diameter, _ in spec
        }
        superseded = max(superseded_by_diameter.values())
        step = _evaluate(spec, gap_mm=gap_mm, cover_mm=cover_mm)
        assert step.final_result is not None
        assert step.final_result >= superseded - 1e-9

    def test_the_small_cover_case_is_strictly_more_conservative(self) -> None:
        """The ``2x16 + 1x40`` small-cover case is the one the audit named:
        there the superseded formula under-reported the development length by
        a double-digit percentage."""
        spec = ((16.0, 2), (40.0, 1))
        gap_mm = 54.0
        cover_mm = 25.0
        smallest = 16.0
        superseded_c_b = {
            diameter: min(
                cover_mm + diameter / 2.0,
                (gap_mm + (smallest - diameter) / 2.0 + diameter) / 2.0,
            )
            for diameter, _ in spec
        }
        superseded = max(
            _ld_from_c_b(bar_diameter_mm=diameter, c_b_mm=c_b)
            for diameter, c_b in superseded_c_b.items()
        )
        step = _evaluate(spec, gap_mm=gap_mm, cover_mm=cover_mm)
        assert step.final_result is not None
        assert step.final_result > superseded
        relative = (step.final_result - superseded) / superseded
        assert relative > 0.10, (
            "the correction must move the small-cover case by more than 10 %, "
            f"got {relative * 100:.2f} %"
        )


# ---------------------------------------------------------------------------
# 6. The composition is documented as a composition, not as a code equation
# ---------------------------------------------------------------------------


class TestTheCompositionIsNotClaimedAsACodeEquation:
    def test_the_module_docstring_states_the_distinction(self) -> None:
        from beamgenius.engine import development_length_layout_mabhas9 as module

        doc = module.__doc__ or ""
        assert "verbatim code equation" in doc
        assert "PROJECT COMPOSITION" in doc
        # The compression lap-splice clause is 9-21-4-5-2, not 9-21-5-2
        # (which is the bundle clause).
        assert "9-21-4-5-2" in doc
        assert "9-21-5-2" not in doc

    def test_the_trace_message_names_the_correct_clauses(self) -> None:
        step = _evaluate(((25.0, 2), (30.0, 1)), gap_mm=110.0, cover_mm=40.0)
        assert "9-21-4-2" in step.message
        assert "9-21-4-5-2" in step.message
        assert "9-21-5-2" not in step.message
