"""Deterministic beam design orchestration — candidate compliance pipeline.

This module connects the verified As-design engine with the rebar catalog
and the existing detailing/capacity checks to produce a **compliance report**
over all mathematically valid reinforcement arrangements.

It does NOT:
  - choose a "best" candidate
  - rank candidates
  - introduce any selection criterion
  - integrate development-length checks (inputs unavailable)
  - modify any existing verified rule

Governance note: final reinforcement selection remains a designer decision
until an authoritative deterministic selection criterion exists.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from beamgenius.domain.enums import (
    ConcreteCoverExposureClass,
    ConcreteCoverMemberClass,
    CoverReinforcementType,
    DiagnosticSeverity,
    EvaluationOutcome,
    JurisdictionMode,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.domain.trace import (
    CalculationTraceStep,
    EngineeringDiagnostic,
)
from beamgenius.engine.flexure_mabhas9 import evaluate_mabhas9_as_required
from beamgenius.engine.detailing_spacing_mabhas9 import (
    evaluate_beam_cover,
    evaluate_longitudinal_bar_clear_spacing,
)
from beamgenius.engine.flexure_mabhas9 import evaluate_mabhas9_flexural_capacity
from beamgenius.rebar.catalog import (
    RebarCatalogCandidate,
    enumerate_rebar_candidates,
)


# ============================================================================
# Result model
# ============================================================================


@dataclass(frozen=True)
class CandidateComplianceResult:
    """Per-candidate compliance assessment."""

    candidate: RebarCatalogCandidate
    spacing_check: CalculationTraceStep
    cover_check: CalculationTraceStep
    capacity_check: CalculationTraceStep
    is_compliant: bool
    block_reason: Optional[str] = None


@dataclass(frozen=True)
class DesignOrchestrationResult:
    """Complete orchestration result for a single beam design.

    Contains:
      - as_design_mm2: the computed required area (None when design could not proceed)
      - candidates: all enumerated candidates (sorted deterministically)
      - results: per-candidate compliance assessment
      - compliant_candidates: subset of candidates that pass all checks
      - diagnostics: top-level diagnostics from the orchestration
    """

    as_design_mm2: Optional[float]
    candidates: Tuple[RebarCatalogCandidate, ...]
    results: Tuple[CandidateComplianceResult, ...]
    compliant_candidates: Tuple[RebarCatalogCandidate, ...]
    diagnostics: Tuple[EngineeringDiagnostic, ...] = field(default_factory=tuple)


# ============================================================================
# Helper: build geometry for a candidate
# ============================================================================


def _compute_clear_horizontal_spacing_mm(
    bw_mm: float,
    clear_cover_mm: Optional[float],
    stirrup_diameter_mm: Optional[float],
    groups: Tuple[RebarGroup, ...],
) -> Optional[float]:
    """Compute actual clear horizontal spacing for a single-layer bar arrangement.

    Returns None when the geometry is insufficient to compute a spacing value.
    """
    if not groups:
        return None
    if clear_cover_mm is None or stirrup_diameter_mm is None:
        return None

    # Single layer only: spacing is uniform across (n-1) gaps
    n_bars = sum(g.bar_count for g in groups)
    if n_bars <= 1:
        return None

    db = max(g.bar_diameter_mm for g in groups)
    numerator = bw_mm - 2.0 * clear_cover_mm - 2.0 * stirrup_diameter_mm - n_bars * db
    if numerator <= 0.0:
        return 0.0
    return numerator / (n_bars - 1)


def _make_candidate_geometry(
    base_geometry: BeamGeometry,
    candidate: RebarCatalogCandidate,
) -> BeamGeometry:
    """Return a new BeamGeometry with tension_rebar_groups populated for checking.

    When adding candidate rebar groups we preserve any explicit d_effective_mm from
    the base geometry (caller may have supplied it for check mode).  The candidate's
    layer-1 bars sit at the tension face so the derived d will be consistent with
    the as_provided area used in the capacity evaluator.
    """
    groups = tuple(RebarGroup(bar_diameter_mm=g.bar_diameter_mm,
                               bar_count=g.bar_count,
                               layer_index=1)
                   for g in candidate.groups)
    # Preserve caller-supplied geometry when it is already populated (check mode).
    if base_geometry.tension_rebar_groups is not None:
        groups = base_geometry.tension_rebar_groups

    return BeamGeometry(
        bw_mm=base_geometry.bw_mm,
        h_mm=base_geometry.h_mm,
        d_effective_mm=base_geometry.d_effective_mm,
        section_type=base_geometry.section_type,
        flange_condition=base_geometry.flange_condition,
        bf_mm=base_geometry.bf_mm,
        tf_mm=base_geometry.tf_mm,
        is_integral_with_slab=base_geometry.is_integral_with_slab,
        is_one_way_joist=base_geometry.is_one_way_joist,
        tension_rebar_groups=groups,
        clear_cover_mm=base_geometry.clear_cover_mm,
        stirrup_diameter_mm=base_geometry.stirrup_diameter_mm,
        layer_clear_spacing_mm=base_geometry.layer_clear_spacing_mm,
        clear_web_spacing_sw_mm=base_geometry.clear_web_spacing_sw_mm,
        clear_span_ln_mm=base_geometry.clear_span_ln_mm,
        is_isolated_t_beam=base_geometry.is_isolated_t_beam,
    )


# ============================================================================
# Public API
# ============================================================================


def run_design_orchestration(
    geometry: BeamGeometry,
    concrete: ConcreteMaterial,
    rebar: RebarMaterial,
    *,
    mu_nmm: float,
    coverage_exposure: ConcreteCoverExposureClass = ConcreteCoverExposureClass.WEATHER_OR_EARTH_CONTACT,
    cover_member_class: ConcreteCoverMemberClass = ConcreteCoverMemberClass.BEAM,
    cover_reinforcement_type: CoverReinforcementType = CoverReinforcementType.LONGITUDINAL,
    aggregate_size_mm: Optional[float] = None,
    max_excess_ratio: Optional[float] = 0.50,
    min_bars: int = 2,
    max_bars: int = 8,
    allow_mixed_two_sizes: bool = False,
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
) -> DesignOrchestrationResult:
    """Run the deterministic beam-design orchestration pipeline.

    Flow:
      1. Compute As,design via BG-FLEX-RECT-REQ-AS-001.
      2. Enumerate all valid rebar candidates for As,design.
      3. For each candidate evaluate:
           - BG-DETAIL-LONG-SPACING-001 (horizontal clear spacing)
           - BG-DETAIL-COVER-001 (minimum concrete cover)
           - BG-FLEX-RECT-SINGLY-001 (final flexural capacity φMn ≥ Mu)
      4. Classify each candidate as compliant or not.
      5. Return the full set with diagnostics.

    Development-length and anchorage checks are intentionally excluded: the
    current beam-design scope does not supply the required inputs
    (cutoff location, available development length, hook/headed conditions).
    """
    # ---- Step 1: As,design --------------------------------------------------
    as_result = evaluate_mabhas9_as_required(
        geometry, concrete, rebar,
        mu_nmm=mu_nmm,
        jurisdiction_mode=jurisdiction_mode,
    )
    if as_result.outcome not in (EvaluationOutcome.COMPUTED, EvaluationOutcome.PASS):
        diag = EngineeringDiagnostic(
            code="AS_DESIGN_FAILED",
            severity=as_result.diagnostics[0].severity if as_result.diagnostics else DiagnosticSeverity.ERROR,
            message=f"Could not compute As,design: {as_result.message}",
            rule_id=as_result.rule_id,
        )
        return DesignOrchestrationResult(
            as_design_mm2=None,
            candidates=(),
            results=(),
            compliant_candidates=(),
            diagnostics=(diag,),
        )
    assert as_result.final_result is not None, "final_result must be non-None for COMPUTED/PASS outcome"
    as_design = as_result.final_result

    # ---- Step 2: Validate aggregate size -----------------------------------
    if aggregate_size_mm is None:
        diag = EngineeringDiagnostic(
            code="MISSING_AGGREGATE_SIZE",
            severity=DiagnosticSeverity.BLOCK,
            message=(
                "Nominal maximum aggregate size (aggregate_size_mm) is required "
                "for horizontal bar spacing checks (BG-DETAIL-LONG-SPACING-001, "
                "Clause 9-21-2-1-1 item پ). Missing required input -> BLOCKED."
            ),
        )
        return DesignOrchestrationResult(
            as_design_mm2=as_design,
            candidates=(),
            results=(),
            compliant_candidates=(),
            diagnostics=(diag,),
        )

    # ---- Step 3: enumerate candidates --------------------------------------
    try:
        candidates = enumerate_rebar_candidates(
            target_area_mm2=as_design,
            min_bars=min_bars,
            max_bars=max_bars,
            allow_mixed_two_sizes=allow_mixed_two_sizes,
            max_excess_ratio=max_excess_ratio,
        )
    except ValueError as exc:
        diag = EngineeringDiagnostic(
            code="ENUMERATION_ERROR",
            severity=DiagnosticSeverity.ERROR,
            message=str(exc),
        )
        return DesignOrchestrationResult(
            as_design_mm2=as_design,
            candidates=(),
            results=(),
            compliant_candidates=(),
            diagnostics=(diag,),
        )

    if not candidates:
        diag = EngineeringDiagnostic(
            code="NO_CANDIDATES_FOUND",
            severity=DiagnosticSeverity.ERROR,
            message=(
                f"No rebar combinations found for target As={as_design:.2f} mm2 "
                f"with min_bars={min_bars}, max_bars={max_bars}, "
                f"max_excess_ratio={max_excess_ratio}. Try relaxing constraints."
            ),
        )
        return DesignOrchestrationResult(
            as_design_mm2=as_design,
            candidates=candidates,
            results=(),
            compliant_candidates=(),
            diagnostics=(diag,),
        )

    # ---- Step 4–5: evaluate each candidate ----------------------------------
    all_results: List[CandidateComplianceResult] = []
    compliant: List[RebarCatalogCandidate] = []

    # Pre-compute geometry once (same bw, h, cover etc.)
    # The only per-candidate change is the tension_rebar_groups.
    for candidate in candidates:
        cand_geom = _make_candidate_geometry(geometry, candidate)

        # --- Spacing check ---
        max_db = float(
            max(g.bar_diameter_mm for g in candidate.groups)
        )
        # Compute actual clear spacing from geometry for a more accurate check.
        provided_spacing = _compute_clear_horizontal_spacing_mm(
            bw_mm=cand_geom.bw_mm,
            clear_cover_mm=cand_geom.clear_cover_mm,
            stirrup_diameter_mm=cand_geom.stirrup_diameter_mm,
            groups=candidate.groups,
        )
        spacing_step = evaluate_longitudinal_bar_clear_spacing(
            cand_geom,
            max_bar_diameter_mm=max_db,
            aggregate_size_mm=aggregate_size_mm,
            provided_clear_spacing_mm=provided_spacing,
            is_bundled=False,
        )

        # --- Cover check ---
        cover_step = evaluate_beam_cover(
            cand_geom,
            exposure=coverage_exposure,
            member_class=cover_member_class,
            reinforcement_type=cover_reinforcement_type,
            cover_bar_diameter_mm=max_db,
        )

        # --- Capacity check ---
        capacity_step = evaluate_mabhas9_flexural_capacity(
            cand_geom,
            concrete,
            rebar,
            as_provided_mm2=candidate.total_area_mm2,
            mu_nmm=mu_nmm,
            require_design_inputs=False,
        )

        # Determine compliance: only PASS on ALL three checks
        is_compliant = (
            spacing_step.outcome == EvaluationOutcome.PASS
            and cover_step.outcome == EvaluationOutcome.PASS
            and capacity_step.outcome == EvaluationOutcome.PASS
        )

        # Identify first blocking/failing reason (for diagnostics)
        block_reason: Optional[str] = None
        for step, label in [
            (spacing_step, "spacing"),
            (cover_step, "cover"),
            (capacity_step, "capacity"),
        ]:
            if step.outcome not in (
                EvaluationOutcome.PASS,
                EvaluationOutcome.NOT_APPLICABLE,
            ):
                block_reason = f"{label}: {step.message}"
                break

        cr = CandidateComplianceResult(
            candidate=candidate,
            spacing_check=spacing_step,
            cover_check=cover_step,
            capacity_check=capacity_step,
            is_compliant=is_compliant,
            block_reason=block_reason,
        )
        all_results.append(cr)
        if is_compliant:
            compliant.append(candidate)

    return DesignOrchestrationResult(
        as_design_mm2=as_design,
        candidates=candidates,
        results=tuple(all_results),
        compliant_candidates=tuple(compliant),
        diagnostics=(),
    )
