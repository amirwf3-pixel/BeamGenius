"""Unsupported geometry in the layout development length: bundles and layers.

Scope
-----
This file is the executable form of the 2026-10-21 audit correction of the
layout development-length evaluator
(``engine.development_length_layout_mabhas9``) for arrangements the engine
**cannot** verify.

The defect it protects against
------------------------------
The evaluator used to apply its "multiple layers" guard **only** on the
mixed-diameter path, after the uniform delegation.  A **uniform** layout that
spans two layers was therefore delegated to the verified single-bar
evaluator and returned a ``COMPUTED`` development length built on a
*fictitious single-layer clear gap*.  Bundled arrangements were not guarded
at all: they went through the same single-bar, unbundled path and returned a
``COMPUTED`` number that no verified rule supports.

The correction
--------------
* The multi-layer guard is applied **before** the uniform delegation as well
  as in the mixed path (``LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED``).
* A layout the caller declares to be a **bundle** is blocked
  (``LAYOUT_BUNDLED_UNSUPPORTED``): the bundle equivalent diameter of
  Clause 9-21-5-6 and the bundle development-length multipliers of Clause
  9-21-5-7 are **not** integrated into this evaluator, so a single-bar
  result would be misleading.
* The arrangement metadata is **passed into** the evaluator by the
  orchestration (``is_bundled``), not inferred from an unrelated check.
* A blocked layout never emits a numeric result, so no unsupported case can
  be represented as a verified calculation.

Bundle development-length design and multilayer development-length design are
explicitly **out of scope** for this work: this file only proves that they
are blocked rather than approximated.

Sources
-------
* Mabhas 9 Clause 9-21-5-6 (bundle equivalent diameter) and Clause 9-21-5-7
  (bundle development-length multipliers) — Printed p. 442 / PDF p. 462,
  ``VERIFIED_SOURCE_ONLY`` in the repository's verification matrix; their
  integration into the layout evaluator is a separate, future stage.
* Mabhas 9 Clause 9-21-2-1-1 (the longitudinal clear-spacing rule) — the
  single-layer derivation the layout evaluator uses.
"""

from __future__ import annotations

from typing import Optional, Sequence, Tuple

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
from beamgenius.engine.development_length_layout_mabhas9 import (
    LAYOUT_BUNDLED_UNSUPPORTED,
    LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED,
    evaluate_layout_development_length,
)
from beamgenius.engine.design_orchestration import run_design_orchestration


FY_MPA = 400.0
FC_MPA = 35.0
COVER_MM = 40.0
GAP_MM = 60.0


def _evaluate(
    groups: Sequence[RebarGroup],
    *,
    is_bundled: Optional[bool] = None,
    clear_spacing_mm: float = GAP_MM,
):
    return evaluate_layout_development_length(
        groups=tuple(groups),
        clear_spacing_mm=clear_spacing_mm,
        concrete_cover_mm=COVER_MM,
        yield_stress_mpa=FY_MPA,
        concrete_strength_mpa=FC_MPA,
        steel_grade=SteelGradeClass.S400,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
        top_bar_placement=False,
        is_bundled=is_bundled,
    )


#: The four unsupported combinations the audit required.
UNSUPPORTED_CASES: Tuple[Tuple[str, Tuple[RebarGroup, ...], Optional[bool], str], ...] = (
    (
        "bundled uniform",
        (RebarGroup(bar_diameter_mm=20.0, bar_count=4),),
        True,
        LAYOUT_BUNDLED_UNSUPPORTED,
    ),
    (
        "bundled mixed",
        (
            RebarGroup(bar_diameter_mm=25.0, bar_count=2),
            RebarGroup(bar_diameter_mm=30.0, bar_count=1),
        ),
        True,
        LAYOUT_BUNDLED_UNSUPPORTED,
    ),
    (
        "multilayer uniform",
        (
            RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=1),
            RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=2),
        ),
        False,
        LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED,
    ),
    (
        "multilayer mixed",
        (
            RebarGroup(bar_diameter_mm=16.0, bar_count=2, layer_index=1),
            RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=2),
        ),
        False,
        LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED,
    ),
)

_UNSUPPORTED_IDS = [case[0] for case in UNSUPPORTED_CASES]


# ---------------------------------------------------------------------------
# 1. Every unsupported combination is blocked, and blocked with a number-free
#    result
# ---------------------------------------------------------------------------


class TestUnsupportedGeometryIsBlocked:
    @pytest.mark.parametrize(
        "label,groups,is_bundled,code",
        UNSUPPORTED_CASES,
        ids=_UNSUPPORTED_IDS,
    )
    def test_the_step_is_blocked(
        self,
        label: str,
        groups: Sequence[RebarGroup],
        is_bundled: Optional[bool],
        code: str,
    ) -> None:
        step = _evaluate(groups, is_bundled=is_bundled)
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None
        assert code in {diagnostic.code for diagnostic in step.diagnostics}

    @pytest.mark.parametrize(
        "label,groups,is_bundled,code",
        UNSUPPORTED_CASES,
        ids=_UNSUPPORTED_IDS,
    )
    def test_no_numeric_result_is_ever_reported(
        self,
        label: str,
        groups: Sequence[RebarGroup],
        is_bundled: Optional[bool],
        code: str,
    ) -> None:
        """No unsupported case may emit a number that could be read as a
        verified calculation."""
        step = _evaluate(groups, is_bundled=is_bundled)
        assert step.final_result is None
        assert not any(
            key.startswith("ld_diameter_")
            for key in step.intermediate_values
        )
        assert "ld_layout_mm" not in step.intermediate_values

    @pytest.mark.parametrize(
        "label,groups,is_bundled,code",
        UNSUPPORTED_CASES,
        ids=_UNSUPPORTED_IDS,
    )
    def test_the_block_is_a_diagnostic_not_an_error(
        self,
        label: str,
        groups: Sequence[RebarGroup],
        is_bundled: Optional[bool],
        code: str,
    ) -> None:
        """The outcome is BLOCKED (the check could not be evaluated), never
        FAIL and never INVALID_INPUT: nothing was disproved, the engine just
        cannot evaluate this geometry."""
        step = _evaluate(groups, is_bundled=is_bundled)
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.outcome is not EvaluationOutcome.FAIL
        assert step.outcome is not EvaluationOutcome.INVALID_INPUT

    def test_a_uniform_single_layer_unbundled_layout_is_still_computed(
        self,
    ) -> None:
        """The supported case is preserved: a uniform, single-layer,
        unbundled layout produces its development length."""
        step = _evaluate(
            (RebarGroup(bar_diameter_mm=20.0, bar_count=4),),
            is_bundled=False,
        )
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.final_result is not None
        assert step.final_result > 0.0

    def test_a_mixed_single_layer_unbundled_layout_is_still_computed(self) -> None:
        step = _evaluate(
            (
                RebarGroup(bar_diameter_mm=25.0, bar_count=2),
                RebarGroup(bar_diameter_mm=30.0, bar_count=1),
            ),
            is_bundled=False,
        )
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.final_result is not None


# ---------------------------------------------------------------------------
# 2. Negative controls: the pre-correction behaviour must fail these tests
# ---------------------------------------------------------------------------


class TestNegativeControls:
    def test_a_uniform_multilayer_layout_is_not_delegated_to_the_single_bar_rule(
        self,
    ) -> None:
        """The exact defect: before the correction the multi-layer guard was
        applied only on the mixed path, so a uniform two-layer layout was
        delegated to the verified per-bar evaluator and came back COMPUTED."""
        step = _evaluate(
            (
                RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=1),
                RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=2),
            ),
            is_bundled=False,
        )
        assert step.outcome is not EvaluationOutcome.COMPUTED
        assert step.final_result is None

    def test_a_bundled_layout_is_not_evaluated_through_the_unbundled_path(
        self,
    ) -> None:
        """The exact defect: a bundle has no guard at all before the
        correction, so it returned a single-bar development length."""
        step = _evaluate(
            (RebarGroup(bar_diameter_mm=20.0, bar_count=4),),
            is_bundled=True,
        )
        assert step.outcome is not EvaluationOutcome.COMPUTED
        assert step.final_result is None
        assert LAYOUT_BUNDLED_UNSUPPORTED in {
            diagnostic.code for diagnostic in step.diagnostics
        }


# ---------------------------------------------------------------------------
# 3. The orchestration passes the arrangement metadata in
# ---------------------------------------------------------------------------


def _geometry(
    groups: Tuple[RebarGroup, ...],
    *,
    is_bundled: Optional[bool],
) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        is_bundled=is_bundled,
        tension_rebar_groups=groups,
    )


def _check_mode_result(geometry: BeamGeometry):
    return run_design_orchestration(
        geometry,
        ConcreteMaterial(fc_prime_mpa=FC_MPA, lambda_factor=1.0),
        RebarMaterial(fy_mpa=FY_MPA, fyt_mpa=FY_MPA, es_mpa=200_000.0),
        mu_nmm=100.0e6,
        aggregate_size_mm=20.0,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        steel_grade=SteelGradeClass.S400,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
        top_bar_placement=False,
    )


class TestTheOrchestrationPassesTheArrangementMetadata:
    def test_a_declared_bundle_blocks_the_layout_development_length(self) -> None:
        """The bundle flag reaches the evaluator; the bundling is not
        inferred from an unrelated check."""
        result = _check_mode_result(
            _geometry(
                (RebarGroup(bar_diameter_mm=20.0, bar_count=4),),
                is_bundled=True,
            )
        )
        ld = result.results[0].ld_check
        assert ld is not None
        assert ld.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert ld.final_result is None
        assert LAYOUT_BUNDLED_UNSUPPORTED in {
            diagnostic.code for diagnostic in ld.diagnostics
        }

    def test_a_declared_multilayer_layout_blocks_the_layout_development_length(
        self,
    ) -> None:
        result = _check_mode_result(
            _geometry(
                (
                    RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=1),
                    RebarGroup(bar_diameter_mm=20.0, bar_count=2, layer_index=2),
                ),
                is_bundled=False,
            )
        )
        ld = result.results[0].ld_check
        assert ld is not None
        assert ld.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert ld.final_result is None
        assert LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED in {
            diagnostic.code for diagnostic in ld.diagnostics
        }

    def test_a_supported_single_layer_layout_still_computes(self) -> None:
        result = _check_mode_result(
            _geometry(
                (RebarGroup(bar_diameter_mm=20.0, bar_count=4),),
                is_bundled=False,
            )
        )
        ld = result.results[0].ld_check
        assert ld is not None
        assert ld.outcome is EvaluationOutcome.COMPUTED
        assert ld.final_result is not None
