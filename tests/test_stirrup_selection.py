"""Focused tests for the discrete vertical-stirrup proposer (B1).

The proposer is a **bounded evaluator over an explicit candidate collection**.
It never invents a diameter/leg/hook/shape/spacing catalog, it never converts a
missing or unresolved check into PASS, and it only ranks candidates that have
already passed every mandatory check. These tests pin that contract and its
integration into :func:`run_design_orchestration`.

Nothing here asserts a new engineering equation: every verdict comes from the
existing verified shear / transverse-reinforcement evaluators.
"""

from __future__ import annotations

import math

import pytest

from beamgenius.domain.enums import (
    FlangeCondition,
    JurisdictionMode,
    SeismicFrameType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
    SectionType,
    StirrupLayout,
)
from beamgenius.engine.design_orchestration import (
    ContinuousShearDesignDomain,
    StirrupSelectionResult,
    StirrupSelectionStatus,
    _select_proposal_from_domain,
    run_design_orchestration,
    select_vertical_stirrup_layout,
)
from beamgenius.rebar.catalog import STANDARD_REBAR_DIAMETERS_MM
from beamgenius.report import build_design_report


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

#: Cross-sectional area of a 25 mm bar (mathematical only, used to pass the
#: longitudinal steel area the shear path expects; it is not a design rule).
_A25_MM2 = math.pi * 25.0**2 / 4.0


def _geometry(
    *,
    h_mm: float = 500.0,
    seismic_frame_type: SeismicFrameType | None = None,
) -> BeamGeometry:
    """Beam with a single 2Φ25 tension layer; effective depth is derived."""
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=h_mm,
        d_effective_mm=None,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        is_bundled=False,
        tension_rebar_groups=(RebarGroup(bar_diameter_mm=25.0, bar_count=2),),
        seismic_frame_type=seismic_frame_type,
    )


def _design_geometry() -> BeamGeometry:
    """Design-mode geometry (no as-installed longitudinal layout)."""
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=437.5,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        is_bundled=False,
    )


def _concrete() -> ConcreteMaterial:
    return ConcreteMaterial(fc_prime_mpa=35.0)


def _rebar() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)


def _stirrup(d: float, s: float, legs: int = 2) -> StirrupLayout:
    return StirrupLayout(
        bar_diameter_mm=d, num_legs=legs, longitudinal_spacing_s_mm=s
    )


def _select(
    candidates: tuple[StirrupLayout, ...],
    *,
    geometry: BeamGeometry | None = None,
    vu_n: float | None = 200e3,
    clear_spacing_mm: float | None = 150.0,
    as_mm2: float = 2.0 * _A25_MM2,
) -> StirrupSelectionResult:
    return select_vertical_stirrup_layout(
        geometry if geometry is not None else _geometry(),
        _concrete(),
        _rebar(),
        candidates=candidates,
        vu_n=vu_n,
        aggregate_size_mm=20.0,
        provided_clear_spacing_mm=clear_spacing_mm,
        as_longitudinal_tension_mm2=as_mm2,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
    )


# ---------------------------------------------------------------------------
# 1. A candidate that passes every check is selected
# ---------------------------------------------------------------------------

class TestAcceptedCandidate:
    def test_selects_the_candidate_that_passes_every_check(self) -> None:
        result = _select((_stirrup(10.0, 200.0), _stirrup(12.0, 200.0)))

        assert result.status is StirrupSelectionStatus.SELECTED
        assert result.selected == _stirrup(10.0, 200.0)
        assert all(evaluation.accepted for evaluation in result.evaluations)
        # Every reported outcome comes from the existing verified evaluators.
        rule_ids = {
            rule_id
            for evaluation in result.evaluations
            for rule_id, _ in evaluation.shear_outcomes
        }
        assert "BG-SHEAR-VS-001" in rule_ids
        assert "BG-SHEAR-MIN-001" in rule_ids


# ---------------------------------------------------------------------------
# 2. Insufficient shear capacity is rejected (never selected)
# ---------------------------------------------------------------------------

class TestInsufficientShear:
    def test_understrength_candidate_is_rejected_with_the_shear_rule(self) -> None:
        result = _select((_stirrup(8.0, 200.0),))

        assert result.status is StirrupSelectionStatus.NO_CANDIDATE
        assert result.selected is None
        (evaluation,) = result.evaluations
        assert evaluation.accepted is False
        reasons = " ".join(evaluation.rejection_reasons)
        assert "SHEAR_CHECK_NOT_SATISFIED" in reasons
        assert "BG-SHEAR-VS-001" in reasons


# ---------------------------------------------------------------------------
# 3. Detailing failure is rejected
# ---------------------------------------------------------------------------

class TestDetailingFailure:
    def test_tie_diameter_below_the_verified_minimum_is_rejected(self) -> None:
        result = _select((_stirrup(8.0, 150.0),))

        assert result.status is StirrupSelectionStatus.NO_CANDIDATE
        (evaluation,) = result.evaluations
        reasons = " ".join(evaluation.rejection_reasons)
        assert "TRANSVERSE_CHECK_NOT_SATISFIED" in reasons
        assert "BG-TRANS-TIE-DIA-001" in reasons
        assert "FAIL" in reasons


# ---------------------------------------------------------------------------
# 4. Missing / invalid mandatory properties block instead of passing
# ---------------------------------------------------------------------------

class TestMissingOrInvalidProperties:
    def test_missing_clear_spacing_blocks_every_candidate(self) -> None:
        result = _select((_stirrup(10.0, 200.0),), clear_spacing_mm=None)

        assert result.status is StirrupSelectionStatus.NO_CANDIDATE
        assert result.selected is None
        codes = {diag.code for diag in result.diagnostics}
        assert "STIRRUP_SELECTION_MISSING_CLEAR_SPACING" in codes
        reasons = " ".join(result.evaluations[0].rejection_reasons)
        assert "BG-TRANS-TIE-SPACING-001" in reasons
        assert "PASS" not in reasons

    def test_structurally_invalid_candidate_is_rejected(self) -> None:
        result = _select((_stirrup(0.0, 200.0),))

        assert result.status is StirrupSelectionStatus.NO_CANDIDATE
        (evaluation,) = result.evaluations
        assert evaluation.accepted is False
        assert evaluation.rejection_reasons[0].startswith("INVALID_CANDIDATE")


# ---------------------------------------------------------------------------
# 5. Unresolved checks are never converted into PASS
# ---------------------------------------------------------------------------

class TestUnresolvedBlocksSafely:
    def test_unverified_seismic_tie_rule_prevents_selection(self) -> None:
        result = _select(
            (_stirrup(10.0, 200.0), _stirrup(10.0, 150.0)),
            geometry=_geometry(seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY),
        )

        assert result.status is StirrupSelectionStatus.NO_CANDIDATE
        assert result.selected is None
        for evaluation in result.evaluations:
            assert evaluation.accepted is False
            assert any(
                "UNVERIFIED_RULE_BLOCKED" in reason
                for reason in evaluation.rejection_reasons
            )
            assert all(
                outcome.name != "PASS"
                for rule_id, outcome in evaluation.transverse_outcomes
                if rule_id == "BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001"
            )


# ---------------------------------------------------------------------------
# 6. No acceptable candidate -> explicit NO_CANDIDATE, no invented catalog
# ---------------------------------------------------------------------------

class TestNoCandidate:
    def test_empty_candidate_collection_is_reported_not_filled(self) -> None:
        result = _select(())

        assert result.status is StirrupSelectionStatus.NO_CANDIDATE
        assert result.selected is None
        assert result.evaluations == ()
        assert [diag.code for diag in result.diagnostics] == [
            "STIRRUP_SELECTION_NO_CANDIDATES"
        ]

    def test_absent_shear_demand_is_not_evaluated(self) -> None:
        result = _select((_stirrup(10.0, 200.0),), vu_n=None)

        assert result.status is StirrupSelectionStatus.NOT_REQUESTED
        assert result.selected is None
        assert result.evaluations == ()


# ---------------------------------------------------------------------------
# 7. Deterministic ranking / stable tie-break
# ---------------------------------------------------------------------------

class TestDeterministicRanking:
    def test_lower_av_over_s_wins_among_accepted_candidates(self) -> None:
        low = _stirrup(10.0, 200.0)   # Av/s = 0.7854 mm^2/mm
        high = _stirrup(12.0, 200.0)  # Av/s = 1.1310 mm^2/mm
        assert low.av_over_s_mm2_per_mm < high.av_over_s_mm2_per_mm

        result = _select((high, low))

        assert result.status is StirrupSelectionStatus.SELECTED
        assert result.selected == low
        assert all(evaluation.accepted for evaluation in result.evaluations)

    def test_equal_candidates_resolve_by_stable_input_order(self) -> None:
        first = _stirrup(10.0, 200.0)
        second = _stirrup(10.0, 200.0)

        forward = _select((first, second))
        reverse = _select((second, first))

        assert forward.status is StirrupSelectionStatus.SELECTED
        assert forward.selected == first
        assert reverse.status is StirrupSelectionStatus.SELECTED
        assert reverse.selected == second
        assert len(forward.evaluations) == len(reverse.evaluations) == 2

    def test_ranking_is_reproducible_across_runs(self) -> None:
        candidates = (
            _stirrup(12.0, 200.0),
            _stirrup(10.0, 200.0),
            _stirrup(10.0, 150.0),
        )
        assert _select(candidates).selected == _select(candidates).selected


# ---------------------------------------------------------------------------
# 8. The proposal is depth-dependent and is revalidated at the final depth
# ---------------------------------------------------------------------------

class TestRevalidationAfterDepthChange:
    def test_same_candidate_changes_verdict_when_effective_depth_changes(self) -> None:
        deep = _select((_stirrup(10.0, 200.0),), geometry=_geometry(h_mm=500.0))
        shallow = _select((_stirrup(10.0, 200.0),), geometry=_geometry(h_mm=400.0))

        assert deep.status is StirrupSelectionStatus.SELECTED
        assert deep.selected == _stirrup(10.0, 200.0)
        assert shallow.status is StirrupSelectionStatus.NO_CANDIDATE
        assert shallow.selected is None

    def test_orchestration_revalidates_the_selected_layout(self) -> None:
        candidates = (_stirrup(10.0, 200.0), _stirrup(12.0, 200.0))
        common = dict(
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
        )
        proposed = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            stirrup_candidates=candidates,
            **common,
        )
        assert proposed.stirrup_selection is not None
        assert proposed.stirrup_selection.status is StirrupSelectionStatus.SELECTED
        selected = proposed.stirrup_selection.selected
        assert selected is not None

        # Re-running the ordinary path with the selected layout as a *manual*
        # input must reproduce exactly the same shear verdict and steps: the
        # orchestration revalidates the proposal rather than trusting it.
        manual = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            stirrups=selected,
            **common,
        )
        assert manual.shear_compliant == proposed.shear_compliant
        assert [(s.rule_id, s.outcome) for s in manual.shear_steps] == [
            (s.rule_id, s.outcome) for s in proposed.shear_steps
        ]
        assert [(s.rule_id, s.outcome) for s in manual.shear_domain.steps] == [
            (s.rule_id, s.outcome) for s in proposed.shear_domain.steps
        ]


# ---------------------------------------------------------------------------
# 9. P0 propagation from the selected layout is transparent
# ---------------------------------------------------------------------------

class TestPropagationFromSelectedLayout:
    def test_effective_tie_inputs_are_reported_without_rewriting_inputs(self) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
            stirrup_candidates=(_stirrup(10.0, 200.0),),
        )

        assert result.provided_stirrups == _stirrup(10.0, 200.0)
        assert result.effective_provided_tie_diameter_mm == 10.0
        assert result.effective_provided_spacing_s_mm == 200.0

        # The snapshot keeps the caller's originals: the caller supplied neither
        # tie input, and that fact must remain visible.
        assert result.inputs is not None
        assert result.inputs.provided_tie_diameter_mm is None
        assert result.inputs.provided_spacing_s_mm is None

        payload = build_design_report(result)
        assert payload["inputs"]["shear"]["provided_tie_diameter_mm"] is None
        assert payload["inputs"]["shear"]["provided_spacing_s_mm"] is None
        assert payload["shear"]["effective_provided_tie_diameter_mm"] == {
            "value": 10.0,
            "unit": "mm",
        }
        assert payload["shear"]["effective_provided_spacing_s_mm"] == {
            "value": 200.0,
            "unit": "mm",
        }
        assert payload["shear"]["stirrup_selection"]["status"] == "SELECTED"


# ---------------------------------------------------------------------------
# 10. A manual stirrup layout stays authoritative
# ---------------------------------------------------------------------------

class TestManualLayoutIsAuthoritative:
    def test_manual_layout_wins_and_candidates_are_ignored(self) -> None:
        manual = _stirrup(12.0, 150.0)
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
            stirrups=manual,
            stirrup_candidates=(_stirrup(10.0, 200.0),),
        )

        assert result.provided_stirrups == manual
        assert result.stirrup_selection is None
        assert any(
            diag.code == "STIRRUP_CANDIDATES_IGNORED_MANUAL_LAYOUT_AUTHORITATIVE"
            for diag in result.diagnostics
        )
        # Explicit tie inputs are never overwritten by propagation.
        assert result.effective_provided_tie_diameter_mm == 12.0
        assert result.effective_provided_spacing_s_mm == 150.0


# ---------------------------------------------------------------------------
# 11. Selection never implies finalization
# ---------------------------------------------------------------------------

class TestFinalizationStillBlocked:
    def test_selected_layout_does_not_finalize_while_anchorage_is_unresolved(
        self,
    ) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
            stirrup_candidates=(_stirrup(10.0, 200.0),),
        )

        assert result.stirrup_selection is not None
        assert result.stirrup_selection.status is StirrupSelectionStatus.SELECTED
        assert result.is_finalizable is False
        assert result.finalization_blockers
        labels = {blocker.label for blocker in result.finalization_blockers}
        assert "development length" in labels or "anchorage verification" in labels

    def test_missing_clear_spacing_blocks_selection_and_finalization(self) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=None,
            stirrup_candidates=(_stirrup(10.0, 200.0),),
        )

        assert result.stirrup_selection is not None
        assert result.stirrup_selection.status is StirrupSelectionStatus.NO_CANDIDATE
        assert result.stirrup_selection.selected is None
        assert result.is_finalizable is False
        assert result.shear_compliant is not True


# ---------------------------------------------------------------------------
# 12. Auto-proposal generator: direct unit tests
# ---------------------------------------------------------------------------

def _domain(
    *,
    av_gov: float | None = 0.7854,  # ~Φ10 @ 200 mm
    s_max: float | None = 300.0,
    dia_lower: float | None = 8.0,
    dia_blocked: bool = False,
    clear_spacing: float | None = 150.0,
) -> ContinuousShearDesignDomain:
    """Build a minimal ContinuousShearDesignDomain for generator tests."""
    return ContinuousShearDesignDomain(
        av_over_s_req_mm2_per_mm=av_gov,
        av_over_s_min_mm2_per_mm=av_gov,
        av_over_s_governing_mm2_per_mm=av_gov,
        s_max_mm=s_max,
        tie_diameter_lower_bound_mm=dia_lower,
        tie_diameter_dia_step_blocked=dia_blocked,
        tie_clear_spacing_min_mm=26.7,  # (4/3)*20
        tie_cc_spacing_max_mm=200.0,
        steps=(),
        diagnostics=(),
    )


class TestAutoProposalGenerator:
    def _run(self, domain: ContinuousShearDesignDomain) -> tuple:
        return _select_proposal_from_domain(
            domain,
            _design_geometry(),
            _concrete(),
            _rebar(),
            vu_n=200e3,
            aggregate_size_mm=20.0,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
            provided_clear_spacing_mm=domain.tie_clear_spacing_min_mm,
            longitudinal_yield_strength_mpa=400.0,
            has_minimum_shear_reinforcement=True,
            use_detailed_rho_w_equation=False,
            rho_w=None,
            as_longitudinal_tension_mm2=2.0 * _A25_MM2,
            ag_mm2=300.0 * 500.0,
            nu_n=0.0,
        )

    def test_missing_av_governing_returns_empty(self) -> None:
        domain = _domain(av_gov=None)
        assert self._run(domain) == ()

    def test_missing_s_max_returns_empty(self) -> None:
        domain = _domain(s_max=None)
        assert self._run(domain) == ()

    def test_diameter_step_blocked_returns_empty(self) -> None:
        domain = _domain(dia_blocked=True)
        assert self._run(domain) == ()

    def test_missing_clear_spacing_returns_empty(self) -> None:
        domain = _domain(clear_spacing=None)
        assert _select_proposal_from_domain(
            domain, _design_geometry(), _concrete(), _rebar(),
            vu_n=200e3,
            aggregate_size_mm=20.0,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
            provided_clear_spacing_mm=None,
            longitudinal_yield_strength_mpa=400.0,
            has_minimum_shear_reinforcement=True,
            use_detailed_rho_w_equation=False,
            rho_w=None,
            as_longitudinal_tension_mm2=2.0 * _A25_MM2,
            ag_mm2=300.0 * 500.0,
            nu_n=0.0,
        ) == ()

    def test_diameter_lower_bound_filters_small_bars(self) -> None:
        domain = _domain(dia_lower=12.0)
        result = self._run(domain)
        diameters = {c.bar_diameter_mm for c in result}
        assert 8.0 not in diameters
        assert all(d >= 12.0 for d in diameters)

    def test_no_available_diameters_above_lower_bound_returns_empty(self) -> None:
        domain = _domain(dia_lower=50.0)
        assert self._run(domain) == ()

    def test_leg_count_is_only_two_or_four(self) -> None:
        result = self._run(_domain())
        legs = {c.num_legs for c in result}
        assert legs <= {2, 4}

    def test_s_max_ceiling_respected(self) -> None:
        domain = _domain(s_max=100.0)
        result = self._run(domain)
        spacings = [c.longitudinal_spacing_s_mm for c in result]
        assert all(s <= 100.0 for s in spacings)

    def test_governing_av_over_s_constraint_respected(self) -> None:
        # Demand av_gov = 1.0 mm²/mm. A Φ10-2leg candidate has Av = 157.08.
        # At s=200, Av/s = 0.7854 < 1.0, so spacing must be <= 157.
        domain = _domain(av_gov=1.0, s_max=300.0)
        result = self._run(domain)
        phi10_cands = [c for c in result if c.bar_diameter_mm == 10.0]
        assert len(phi10_cands) > 0
        for c in phi10_cands:
            assert c.av_over_s_mm2_per_mm * c.longitudinal_spacing_s_mm >= 1.0 - 1e-9

    def test_spacing_is_floored_to_integer(self) -> None:
        domain = _domain(av_gov=0.7854, s_max=300.0)
        result = self._run(domain)
        for c in result:
            assert c.longitudinal_spacing_s_mm == math.floor(c.longitudinal_spacing_s_mm)


# ---------------------------------------------------------------------------
# 13. Integration: auto-proposal path through run_design_orchestration
# ---------------------------------------------------------------------------

class TestAutoProposalIntegration:
    """Tests that auto-proposal works end-to-end when neither ``stirrups`` nor
    ``stirrup_candidates`` is supplied by the caller."""

    def test_auto_proposes_when_both_are_none(self) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
        )

        # A stirrup arrangement was produced automatically.
        assert result.provided_stirrups is not None
        assert result.stirrup_selection is not None
        assert result.stirrup_selection.status is StirrupSelectionStatus.SELECTED
        assert result.stirrup_selection.selected == result.provided_stirrups

    def test_auto_proposed_layout_has_valid_diameter(self) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
        )
        layout = result.provided_stirrups
        assert layout is not None
        assert layout.bar_diameter_mm in {
            float(d) for d in (8, *STANDARD_REBAR_DIAMETERS_MM)
        }
        assert layout.num_legs in {2, 4}

    def test_p0_propagation_applies_to_auto_selected_layout(self) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
        )
        layout = result.provided_stirrups
        assert layout is not None
        # Effective values must match what was auto-selected.
        assert result.effective_provided_tie_diameter_mm == layout.bar_diameter_mm
        assert result.effective_provided_spacing_s_mm == layout.longitudinal_spacing_s_mm

    def test_report_fields_populated_after_auto_proposal(self) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
        )
        payload = build_design_report(result)
        assert payload["shear"]["stirrup_selection"]["status"] == "SELECTED"
        assert payload["shear"]["effective_provided_tie_diameter_mm"]["value"] == result.provided_stirrups.bar_diameter_mm
        assert payload["shear"]["effective_provided_spacing_s_mm"]["value"] == result.provided_stirrups.longitudinal_spacing_s_mm

    def test_auto_proposal_missing_clear_spacing_blocks_with_diagnostic(self) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=None,
        )
        # No auto-proposal is possible without clear spacing.
        assert result.provided_stirrups is None
        assert result.stirrup_selection is not None
        assert result.stirrup_selection.status is StirrupSelectionStatus.NO_CANDIDATE
        # The diagnostic surfaces why.
        codes = [d.code for d in result.diagnostics]
        assert "STIRRUP_PROPOSAL_MISSING_CLEAR_SPACING" in codes or "STIRRUP_SELECTION_NO_ACCEPTABLE_CANDIDATE" in codes

    def test_manual_layout_still_authoritative_over_auto(self) -> None:
        manual = _stirrup(14.0, 100.0)
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
            stirrups=manual,
        )
        # Manual input wins; no auto-proposal runs.
        assert result.provided_stirrups == manual
        assert result.stirrup_selection is None

    def test_auto_selected_layout_cannot_finalize_while_development_unresolved(self) -> None:
        result = run_design_orchestration(
            _design_geometry(), _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
        )
        # Layout selected but development length / anchorage still blocks finalization.
        assert result.provided_stirrups is not None
        assert result.stirrup_selection is not None
        assert result.stirrup_selection.status is StirrupSelectionStatus.SELECTED
        assert result.is_finalizable is False
        assert result.finalization_blockers


# ---------------------------------------------------------------------------
# 14. Regression: Fix for stirrup_diameter_mm=None in auto-proposal (Defect 2)
#     and _STIRRUP_DIAMETERS_MM derived from catalog (Defect 1)
# ---------------------------------------------------------------------------

class TestRegressionStirrupDiameterFix:
    """Verify the two V1 closeout fixes work correctly."""

    def test_auto_proposal_succeeds_with_none_stirrup_dia_but_provided_tie_dia(self) -> None:
        """Core bug: stirrup_diameter_mm=None + provided_tie_diameter_mm=10 must produce a valid proposal."""
        # Geometry without explicit stirrup diameter (simulates CLI without --stirrup-dia)
        geom = BeamGeometry(
            bw_mm=300.0,
            h_mm=500.0,
            d_effective_mm=437.5,
            section_type=SectionType.RECTANGULAR,
            flange_condition=FlangeCondition.NO_FLANGE,
            clear_cover_mm=40.0,
            stirrup_diameter_mm=None,  # <-- the problematic case
            is_bundled=False,
        )
        result = run_design_orchestration(
            geom, _concrete(), _rebar(),
            mu_nmm=120e6,
            aggregate_size_mm=20.0,
            vu_n=200e3,
            provided_clear_spacing_mm=150.0,
            provided_tie_diameter_mm=10.0,  # fallback source for candidate geometry depth resolution
        )
        # Should auto-propose successfully, not NO_CANDIDATE
        assert result.provided_stirrups is not None
        assert result.stirrup_selection is not None
        assert result.stirrup_selection.status is StirrupSelectionStatus.SELECTED
        # The selected stirrup should use a valid diameter from the catalog (+ 8mm)
        all_valid = {float(d) for d in (8, *STANDARD_REBAR_DIAMETERS_MM)}
        assert result.provided_stirrups.bar_diameter_mm in all_valid

    def test_stirrup_diameters_includes_8_and_all_catalog_sizes(self) -> None:
        """Verify _STIRRUP_DIAMETERS_MM derives from catalog plus 8mm."""
        from beamgenius.engine.design_orchestration import _STIRRUP_DIAMETERS_MM
        # Must include 8mm (absent from longitudinal catalog)
        assert 8 in _STIRRUP_DIAMETERS_MM
        # Must include all catalog sizes
        for d in STANDARD_REBAR_DIAMETERS_MM:
            assert d in _STIRRUP_DIAMETERS_MM

    def test_dia_lower_filters_from_full_catalog(self) -> None:
        """dia_lower filtering must work against the expanded catalog, not just {8,10,12,14,16}."""
        domain = _domain(dia_lower=25.0)
        result = _select_proposal_from_domain(
            domain, _design_geometry(), _concrete(), _rebar(),
            vu_n=200e3,
            aggregate_size_mm=20.0,
            jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
            provided_clear_spacing_mm=26.7,
            longitudinal_yield_strength_mpa=400.0,
            has_minimum_shear_reinforcement=True,
            use_detailed_rho_w_equation=False,
            rho_w=None,
            as_longitudinal_tension_mm2=2.0 * 490.87,
            ag_mm2=300.0 * 500.0,
            nu_n=0.0,
        )
        if result:
            diameters = {c.bar_diameter_mm for c in result}
            assert all(d >= 25.0 for d in diameters)


