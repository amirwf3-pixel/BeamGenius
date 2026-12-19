"""Regression tests for the Clause 9-21-6-2-1(الف) / 9-21-6-3-1(الف) aggregate factor.

Background
----------
Mabhas 9 (1399, 5th ed.) prints the transverse clear-spacing aggregate factor
as the three-glyph token «۱/۳۳»:

* Clause 9-21-6-2-1(الف), PDF p. 466 / printed folio 446:
  «الف- فاصله‌ی آزاد حداقل ۱/۳۳ برابر حداکثر قطر اسمی سنگ دانه.»
* Clause 9-21-6-3-1(الف), PDF p. 468 / printed folio 448:
  «الف- حداقل ۱/۳۳ برابر اندازه‌ی بزرگ‌ترین سنگ‌دانه و ۲۵ میلی‌متر.»

«۱/۳۳» is the **Persian decimal notation for 1.33** (Persian writes the decimal
separator as "/"), and the explicit multiplier word «برابر» ("times") follows
it. It is **not** "one third": read as a fraction the printed token would be
1/33, so the "one third" reading requires deleting a printed digit and is not
a reading of the token at all. The identical token, with the identical
multiplier word and the identical aggregate quantity, is printed in Clause
9-21-2-1-1(پ) and is already VERIFIED and implemented in this repository as
(4/3)*d_agg (``BG-DETAIL-LONG-SPACING-001``).

The engine therefore uses the factor 4/3 = 1.3333..., which is **>= the
printed 1.33**, so the implemented limit is never less restrictive than the
printed value.

These tests lock the factor in place so it cannot silently drift back to the
superseded "one third" reading, and they assert the safety-critical
consequence: an arrangement whose tie clear spacing only satisfied
d_agg/3 must now FAIL.
"""

from __future__ import annotations

from typing import Dict, Optional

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
    RebarMaterial,
    StirrupLayout,
)
from beamgenius.engine.design_orchestration import (
    FinalizationBlockerKind,
    run_design_orchestration,
)
from beamgenius.engine.detailing_spacing_mabhas9 import (
    BG_DETAIL_LONG_SPACING_001_AGGREGATE_FACTOR,
)
from beamgenius.engine.transverse_reinforcement_mabhas9 import (
    BG_TRANS_SPIRAL_CLEAR_AGG_FACTOR,
    BG_TRANS_TIE_CLEAR_AGG_FACTOR,
    evaluate_spiral_spacing,
    evaluate_tie_spacing,
)
from beamgenius.registry.catalog import (
    RULE_BG_TRANS_SPIRAL_SPACING_001,
    RULE_BG_TRANS_TIE_SPACING_001,
)

# The Persian decimal ۱/۳۳ = 1.33, implemented as 4/3 (the value this
# repository already uses for the identical printed token in Clause
# 9-21-2-1-1(پ)). 4/3 >= 1.33, so the limit is never less restrictive than
# the printed value.
EXPECTED_AGG_FACTOR: float = 4.0 / 3.0

AGGREGATE_SIZE_MM = 20.0
TIE_BAR_DIAMETER_MM = 10.0
TIE_CC_SPACING_MM = 200.0
LONGITUDINAL_BAR_DIAMETER_MM = 18.0


# ===========================================================================
# 1. Notation consistency — the factor is 4/3 everywhere the token appears
# ===========================================================================


class TestNotationConsistency:
    def test_tie_and_spiral_factors_are_the_persian_decimal_1_33(self) -> None:
        """Both transverse rules use 4/3 = 1.3333... , never 1/3."""
        assert BG_TRANS_TIE_CLEAR_AGG_FACTOR == pytest.approx(EXPECTED_AGG_FACTOR)
        assert BG_TRANS_SPIRAL_CLEAR_AGG_FACTOR == pytest.approx(EXPECTED_AGG_FACTOR)

        # The superseded reading was "one third". It must not reappear.
        assert BG_TRANS_TIE_CLEAR_AGG_FACTOR != pytest.approx(1.0 / 3.0)
        assert BG_TRANS_SPIRAL_CLEAR_AGG_FACTOR != pytest.approx(1.0 / 3.0)

    def test_factor_matches_the_longitudinal_clear_spacing_rule(self) -> None:
        """The same printed token governs the longitudinal clear spacing.

        Clause 9-21-2-1-1(پ) prints «۱/۳۳ برابر قطر اسمی بزرگ‌ترین سنگ‌دانه» and
        is implemented as (4/3)*d_agg. The transverse clauses print the same
        token with the same multiplier word, so the factor must be identical;
        this assertion prevents the two from drifting apart.
        """
        assert BG_TRANS_TIE_CLEAR_AGG_FACTOR == pytest.approx(
            BG_DETAIL_LONG_SPACING_001_AGGREGATE_FACTOR
        )
        assert BG_TRANS_SPIRAL_CLEAR_AGG_FACTOR == pytest.approx(
            BG_DETAIL_LONG_SPACING_001_AGGREGATE_FACTOR
        )

    def test_printed_value_is_not_more_restrictive_than_the_implementation(self) -> None:
        """4/3 = 1.3333... >= the printed 1.33, so the limit cannot be laxer."""
        assert EXPECTED_AGG_FACTOR >= 1.33


# ===========================================================================
# 2. Tie clear spacing — Clause 9-21-6-2-1(الف)
# ===========================================================================


class TestTieClearSpacingLimit:
    def _evaluate(self, clear_spacing_mm: float, aggregate_size_mm: float = AGGREGATE_SIZE_MM):
        return evaluate_tie_spacing(
            provided_clear_spacing_mm=clear_spacing_mm,
            provided_center_to_center_spacing_mm=TIE_CC_SPACING_MM,
            aggregate_size_mm=aggregate_size_mm,
            longitudinal_bar_diameter_mm=LONGITUDINAL_BAR_DIAMETER_MM,
            transverse_bar_diameter_mm=TIE_BAR_DIAMETER_MM,
            smallest_member_dimension_mm=300.0,
        )

    def test_required_clear_spacing_is_four_thirds_of_the_aggregate(self) -> None:
        step = self._evaluate(clear_spacing_mm=30.0)
        assert step.outcome is EvaluationOutcome.PASS
        assert step.intermediate_values["min_clear_required_mm"] == pytest.approx(
            EXPECTED_AGG_FACTOR * AGGREGATE_SIZE_MM
        )
        # Explicitly NOT the superseded d_agg/3 = 6.667 mm.
        assert step.intermediate_values["min_clear_required_mm"] != pytest.approx(
            AGGREGATE_SIZE_MM / 3.0
        )

    def test_clear_spacing_that_only_satisfied_one_third_now_fails(self) -> None:
        """Safety-critical: 10 mm passed under the superseded reading."""
        step = self._evaluate(clear_spacing_mm=10.0)
        assert step.outcome is EvaluationOutcome.FAIL
        assert step.diagnostics[0].code == "TIE_SPACING_LIMIT_VIOLATED"
        assert "(4/3)*d_agg" in step.diagnostics[0].message

    def test_boundary_is_inclusive_at_the_required_clear_spacing(self) -> None:
        required = EXPECTED_AGG_FACTOR * AGGREGATE_SIZE_MM
        assert self._evaluate(clear_spacing_mm=required).outcome is EvaluationOutcome.PASS
        assert (
            self._evaluate(clear_spacing_mm=required - 0.01).outcome
            is EvaluationOutcome.FAIL
        )

    def test_requirement_scales_with_the_aggregate_size(self) -> None:
        for aggregate_size_mm in (12.5, 20.0, 32.0):
            step = self._evaluate(
                clear_spacing_mm=100.0, aggregate_size_mm=aggregate_size_mm
            )
            assert step.intermediate_values["min_clear_required_mm"] == pytest.approx(
                EXPECTED_AGG_FACTOR * aggregate_size_mm
            )


# ===========================================================================
# 3. Spiral clear spacing — Clause 9-21-6-3-1(الف)
# ===========================================================================


class TestSpiralClearSpacingLimit:
    def _evaluate(self, clear_spacing_mm: float, aggregate_size_mm: float):
        return evaluate_spiral_spacing(
            provided_clear_spacing_mm=clear_spacing_mm,
            provided_pitch_mm=60.0,
            aggregate_size_mm=aggregate_size_mm,
        )

    def test_aggregate_factor_governs_above_the_25mm_floor(self) -> None:
        """d_agg = 20 -> max((4/3)*20, 25) = 26.667 mm, not max(20/3, 25) = 25 mm."""
        step = self._evaluate(clear_spacing_mm=30.0, aggregate_size_mm=20.0)
        assert step.outcome is EvaluationOutcome.PASS
        assert step.intermediate_values["min_clear_required_mm"] == pytest.approx(
            EXPECTED_AGG_FACTOR * 20.0
        )
        # A clear spacing between the superseded 6.667 mm and the corrected
        # 26.667 mm limit now fails.
        assert (
            self._evaluate(clear_spacing_mm=20.0, aggregate_size_mm=20.0).outcome
            is EvaluationOutcome.FAIL
        )

    def test_25mm_floor_governs_for_small_aggregate(self) -> None:
        step = self._evaluate(clear_spacing_mm=25.0, aggregate_size_mm=18.0)
        assert step.outcome is EvaluationOutcome.PASS
        assert step.intermediate_values["min_clear_required_mm"] == pytest.approx(25.0)

    def test_clear_spacing_that_only_satisfied_one_third_now_fails(self) -> None:
        """d_agg = 20 -> old limit 6.667 mm, new limit 26.667 mm."""
        step = self._evaluate(clear_spacing_mm=10.0, aggregate_size_mm=20.0)
        assert step.outcome is EvaluationOutcome.FAIL
        assert step.diagnostics[0].code == "SPIRAL_SPACING_LIMIT_VIOLATED"


# ===========================================================================
# 4. Production path — the corrected limit reaches the orchestration
# ===========================================================================


def _geometry() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=400.0,
        h_mm=500.0,
        d_effective_mm=435.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=TIE_BAR_DIAMETER_MM,
        is_bundled=False,
    )


def _materials():
    return (
        ConcreteMaterial(fc_prime_mpa=35.0),
        RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200_000.0),
    )


def _run(provided_clear_spacing_mm: Optional[float]):
    concrete, rebar = _materials()
    return run_design_orchestration(
        _geometry(),
        concrete,
        rebar,
        mu_nmm=240.0e6,
        aggregate_size_mm=AGGREGATE_SIZE_MM,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        vu_n=100.0e3,
        stirrups=StirrupLayout(
            bar_diameter_mm=TIE_BAR_DIAMETER_MM,
            num_legs=2,
            longitudinal_spacing_s_mm=TIE_CC_SPACING_MM,
        ),
        provided_tie_diameter_mm=TIE_BAR_DIAMETER_MM,
        provided_spacing_s_mm=TIE_CC_SPACING_MM,
        provided_clear_spacing_mm=provided_clear_spacing_mm,
    )


def _outcomes(result) -> Dict[str, EvaluationOutcome]:
    assert result.shear_domain is not None
    return {step.rule_id: step.outcome for step in result.shear_domain.steps}


class TestProductionPath:
    def test_arrangement_satisfying_the_corrected_limit_passes(self) -> None:
        """29 mm clear spacing >= (4/3)*20 = 26.67 mm -> the tie rule PASSes."""
        result = _run(provided_clear_spacing_mm=29.0)
        assert _outcomes(result)["BG-TRANS-TIE-SPACING-001"] is EvaluationOutcome.PASS
        assert result.shear_domain is not None
        assert result.shear_domain.tie_clear_spacing_min_mm == pytest.approx(
            EXPECTED_AGG_FACTOR * AGGREGATE_SIZE_MM
        )

    def test_arrangement_satisfying_only_one_third_is_withdrawn(self) -> None:
        """10 mm clear spacing -> FAIL, blocker kind FAILURE, no recommendation."""
        result = _run(provided_clear_spacing_mm=10.0)
        assert _outcomes(result)["BG-TRANS-TIE-SPACING-001"] is EvaluationOutcome.FAIL
        assert result.recommended_candidate is None
        assert result.compliant_candidates == ()

        blockers = [
            b for b in result.finalization_blockers if b.label == "transverse reinforcement"
        ]
        assert blockers
        assert all(b.kind is FinalizationBlockerKind.FAILURE for b in blockers)

    def test_the_corrected_limit_does_not_weaken_the_shear_verdict(self) -> None:
        """The shear verdict is independent of the transverse detailing rules."""
        passing = _run(provided_clear_spacing_mm=29.0)
        failing = _run(provided_clear_spacing_mm=10.0)
        assert passing.shear_compliant is True
        assert failing.shear_compliant is True


# ===========================================================================
# 5. Registry record — the authoritative rule text reflects the source
# ===========================================================================


class TestRegistryRecord:
    def test_tie_rule_records_the_decimal_factor(self) -> None:
        rule = RULE_BG_TRANS_TIE_SPACING_001
        assert "(4/3)*d_agg" in rule.symbolic_formula
        assert "1.33" in rule.description
        assert "DECIMAL" in rule.description
        # Status and executability are unchanged by the factor correction.
        assert rule.status.value == "VERIFIED"
        assert rule.execution_allowed is True

    def test_spiral_rule_records_the_decimal_factor(self) -> None:
        rule = RULE_BG_TRANS_SPIRAL_SPACING_001
        assert "(4/3)*d_agg" in rule.symbolic_formula
        assert "1.33" in rule.description
        assert "DECIMAL" in rule.description
        assert rule.status.value == "VERIFIED"
        assert rule.execution_allowed is True
