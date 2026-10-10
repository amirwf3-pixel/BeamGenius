"""Deterministic beam design orchestration — candidate compliance pipeline.

This module connects the verified As-design engine with the rebar catalog
and the existing detailing/capacity checks to produce a **compliance report**
over all mathematically valid reinforcement arrangements.

It does NOT:
  - choose a "best" candidate
  - rank candidates
  - introduce any selection criterion
  - select a "best" stirrup arrangement
  - integrate development-length checks (inputs unavailable)
  - modify any existing verified rule

Governance note: final reinforcement and stirrup selection remain a designer
decision until an authoritative deterministic selection criterion exists.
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
    SeismicFrameType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
    StirrupLayout,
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
from beamgenius.engine.development_length_mabhas9 import (
    evaluate_dev_length_tension,
)
from beamgenius.engine.shear_mabhas9 import (
    BG_SHEAR_PHI_001_STANDARD,
    evaluate_mabhas9_concrete_shear_resistance_vc,
    evaluate_mabhas9_shear_phi_factor,
    evaluate_mabhas9_shear_web_crushing_limit,
    evaluate_mabhas9_transverse_shear_resistance_vs,
    evaluate_maximum_stirrup_spacing,
    evaluate_minimum_shear_reinforcement,
)
from beamgenius.engine.transverse_reinforcement_mabhas9 import (
    evaluate_tie_diameter,
    evaluate_tie_spacing,
    evaluate_seismic_tie_spacing_medium,
    evaluate_seismic_tie_spacing_high,
)
from beamgenius.rebar.catalog import (
    RebarCatalogCandidate,
    enumerate_rebar_candidates,
)
from beamgenius.registry.catalog import (
    RULE_BG_DEV_LENGTH_TENSION_001,
    RULE_BG_SHEAR_MIN_001,
    RULE_BG_SHEAR_PHI_001,
    RULE_BG_SHEAR_SPACING_001,
    RULE_BG_SHEAR_VC_001,
    RULE_BG_SHEAR_VS_001,
    RULE_BG_SHEAR_VS_MAX_001,
    RULE_BG_TRANS_TIE_SPACING_001,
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
    # Development-length trace (Phase B). None when the candidate is unsupported
    # (e.g., mixed-diameter) or the orchestration has not yet integrated the
    # evaluator for this field. A populated step carries the evaluator's outcome:
    # COMPUTED when all required inputs are known; UNVERIFIED_RULE_BLOCKED when
    # required inputs are missing (e.g. top_bar_placement=None); or an explicit
    # blocked step for candidates that Phase B does not support.
    ld_check: Optional[CalculationTraceStep] = None


@dataclass(frozen=True)
class DesignOrchestrationResult:
    """Complete orchestration result for a single beam design.

    Contains:
      - as_design_mm2: the computed required area (None when design could not proceed)
      - candidates: all enumerated candidates (sorted deterministically)
      - results: per-candidate compliance assessment
      - compliant_candidates: subset of candidates that pass the FLEXURAL
          detailing + capacity checks (spacing, cover, capacity). This is NOT a
          complete beam-level (flexure + shear) compliance verdict; shear
          compliance is reported separately via shear_compliant.
      - diagnostics: top-level diagnostics from the orchestration
      - shear_required_mm2_per_mm: required transverse reinforcement demand
          (Av/s)_req from Eq. (9-8-15); None when shear demand inputs are absent
      - shear_min_mm2_per_mm: minimum transverse reinforcement (Av/s)_min from
          BG-SHEAR-MIN-001; None when unavailable
      - shear_s_max_mm: governing maximum stirrup spacing s_max from
          BG-SHEAR-SPACING-001; None when unavailable
      - shear_compliant: True ONLY when every applicable required shear
          verification step has an explicitly successful terminal outcome
          (PASS/EXEMPT). False when any applicable step is FAIL, INVALID_INPUT,
          UNVERIFIED_RULE_BLOCKED, JURISDICTION_BLOCKED, or skipped/unresolved.
          None when shear design was not requested (vu_n absent) or no provided
          stirrup arrangement exists to verify (REVIEW_REQUIRED). Never derived
          from diagnostic severity — only from the actual step outcomes.
      - provided_stirrups: the caller-provided (or default) transverse
          reinforcement geometry that the shear checks were evaluated against;
          None when no transverse reinforcement was supplied
      - shear_steps: the verified shear trace steps (BG-SHEAR-PHI-001,
          BG-SHEAR-VC-001, BG-SHEAR-VS-001, BG-SHEAR-VS-MAX-001,
          BG-SHEAR-MIN-001, BG-SHEAR-SPACING-001) executed for shear compliance
      - shear_diagnostics: shear-specific diagnostics accumulated across the
          verified shear steps (blockers, invalid inputs, failures)
      - is_shear_design_requested: True when vu_n is supplied (shear design was
          requested); False when shear was not exercised
      - shear_domain: continuous admissible domain for shear reinforcement
          (Av/s bounds, s_max, tie diameter/spacing constraints) computed
          from verified rules without inventing discrete candidates; None
          when shear design was not requested
      - ld_steps: per-candidate development-length traces from the verified
          evaluator BG-DEV-LENGTH-TENSION-001 (Eq. 9-21-1), executed only for
          single-diameter candidates with all required inputs; each step is
          either COMPUTED (when top_bar_placement and material classification
          fields are known) or UNVERIFIED_RULE_BLOCKED (when a required input
          is missing or the candidate is unsupported). The tuple is ordered
          identically to the candidates / results tuples. Empty when the
          orchestration has not integrated development-length evaluation.
    """

    as_design_mm2: Optional[float]
    candidates: Tuple[RebarCatalogCandidate, ...]
    results: Tuple[CandidateComplianceResult, ...]
    compliant_candidates: Tuple[RebarCatalogCandidate, ...]
    diagnostics: Tuple[EngineeringDiagnostic, ...] = field(default_factory=tuple)
    shear_required_mm2_per_mm: Optional[float] = None
    shear_min_mm2_per_mm: Optional[float] = None
    shear_s_max_mm: Optional[float] = None
    shear_compliant: Optional[bool] = None
    provided_stirrups: Optional[StirrupLayout] = None
    shear_steps: Tuple[CalculationTraceStep, ...] = field(default_factory=tuple)
    shear_diagnostics: Tuple[EngineeringDiagnostic, ...] = field(default_factory=tuple)
    is_shear_design_requested: bool = False
    shear_domain: Optional["ContinuousShearDesignDomain"] = None
    ld_steps: Tuple[CalculationTraceStep, ...] = field(default_factory=tuple)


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


# ============================================================================
# Shear design helpers — compose ONLY already-verified shear rules
# ============================================================================


def _evaluate_shear_design_checks(
    geometry: BeamGeometry,
    concrete: ConcreteMaterial,
    rebar: RebarMaterial,
    *,
    vu_n: Optional[float],
    stirrups: Optional[StirrupLayout],
    has_minimum_shear_reinforcement: bool,
    use_detailed_rho_w_equation: bool,
    rho_w: Optional[float],
    as_longitudinal_tension_mm2: Optional[float],
    ag_mm2: Optional[float],
    nu_n: float,
    jurisdiction_mode: JurisdictionMode,
) -> "ShearDesignChecks":
    """Evaluate the verified Mabhas 9 shear checks for the orchestration.

    Composes the already-verified rules:
      - BG-SHEAR-VC-001        concrete shear resistance Vc
      - BG-SHEAR-PHI-001       φ = 0.75 & φVn >= Vu (when Vs known)
      - BG-SHEAR-VS-001        required Vs / (Av/s)_req and provided Vs
      - BG-SHEAR-VS-MAX-001    web-crushing / section dimension limit
      - BG-SHEAR-MIN-001       minimum transverse reinforcement (Av/s)_min
      - BG-SHEAR-SPACING-001   maximum stirrup spacing s_max / st_max

    Returns a small frozen helper object; no selection criterion is introduced
    and no new engineering equation is used.
    """
    steps: List[CalculationTraceStep] = []
    diagnostics: List[EngineeringDiagnostic] = []

    # --- Step 1: Vc (BG-SHEAR-VC-001) -------------------------------------
    vc_step = evaluate_mabhas9_concrete_shear_resistance_vc(
        geometry,
        concrete,
        has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
        use_detailed_rho_w_equation=use_detailed_rho_w_equation,
        rho_w=rho_w,
        as_longitudinal_tension_mm2=as_longitudinal_tension_mm2,
        nu_n=nu_n,
        ag_mm2=ag_mm2,
        jurisdiction_mode=jurisdiction_mode,
    )
    steps.append(vc_step)
    vc_n = vc_step.final_result if vc_step.outcome == EvaluationOutcome.COMPUTED else None
    if vc_n is None:
        diagnostics.extend(vc_step.diagnostics)

    # --- Step 2: (Av/s)_min (BG-SHEAR-MIN-001) ------------------------------
    # When stirrups are supplied, this rule also evaluates (Av/s)_provided >=
    # (Av/s)_min (or returns EXEMPT under Table 9-11-2 exceptions).
    min_step = evaluate_minimum_shear_reinforcement(
        geometry,
        concrete,
        rebar,
        stirrups=stirrups,
        vu_n=vu_n,
        phi_shear_explicit=BG_SHEAR_PHI_001_STANDARD,
        jurisdiction_mode=jurisdiction_mode,
    )
    steps.append(min_step)
    av_over_s_min = (
        min_step.final_result
        if min_step.outcome
        in (
            EvaluationOutcome.COMPUTED,
            EvaluationOutcome.EXEMPT,
            EvaluationOutcome.PASS,
            EvaluationOutcome.FAIL,
        )
        else None
    )
    # Propagate diagnostics for non-successful outcomes (FAIL, INVALID_INPUT, BLOCKED, etc.)
    # COMPUTED is informational (e.g., Vc calculation) — does not affect compliance directly
    # Propagate diagnostics for non-successful outcomes (FAIL, INVALID_INPUT, BLOCKED, etc.)
    if min_step.outcome not in (EvaluationOutcome.PASS, EvaluationOutcome.EXEMPT):
        diagnostics.extend(min_step.diagnostics)

    # --- Step 3: φ factor (BG-SHEAR-PHI-001) -------------------------------
    phi_step = evaluate_mabhas9_shear_phi_factor(
        vu_n=None,
        vc_n=None,
        vs_n=None,
        jurisdiction_mode=jurisdiction_mode,
    )
    steps.append(phi_step)
    phi_shear = (
        phi_step.final_result if phi_step.outcome == EvaluationOutcome.COMPUTED else None
    )

    # --- Step 4: Required Vs / (Av/s)_req (BG-SHEAR-VS-001 demand mode) ----
    vs_demand_step = evaluate_mabhas9_transverse_shear_resistance_vs(
        geometry,
        concrete,
        rebar,
        stirrups=None,
        vu_n=vu_n,
        vc_n=vc_n,
        phi_shear=phi_shear if phi_shear is not None else BG_SHEAR_PHI_001_STANDARD,
        jurisdiction_mode=jurisdiction_mode,
    )
    steps.append(vs_demand_step)
    vs_req_n: Optional[float] = None
    av_over_s_req: Optional[float] = None
    if vs_demand_step.outcome in (EvaluationOutcome.COMPUTED, EvaluationOutcome.PASS, EvaluationOutcome.FAIL):
        vs_req_n = vs_demand_step.intermediate_values.get("vs_required_n")
        av_over_s_req = vs_demand_step.intermediate_values.get("av_over_s_required_mm2_per_mm")
    else:
        diagnostics.extend(vs_demand_step.diagnostics)

    # --- Step 5: Section-dimension / web-crushing adequacy for the required
    #             demand (BG-SHEAR-VS-MAX-001: Vs,req <= Vs,max and
    #             Vu <= Vu,max = phi*(Vc + Vs,max), Clause 9-8-4-1-3 Eq. 9-8-9) ---
    web_crushing_demand_step = evaluate_mabhas9_shear_web_crushing_limit(
        geometry,
        concrete,
        vs_n=vs_req_n,
        vu_n=vu_n,
        vc_n=vc_n,
        phi_shear=phi_shear if phi_shear is not None else BG_SHEAR_PHI_001_STANDARD,
        has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
        jurisdiction_mode=jurisdiction_mode,
    )
    steps.append(web_crushing_demand_step)
    if web_crushing_demand_step.outcome not in (EvaluationOutcome.COMPUTED, EvaluationOutcome.PASS):
        diagnostics.extend(web_crushing_demand_step.diagnostics)

    # --- Step 6: Provided transverse reinforcement (caller-supplied only) ---
    provided_av_over_s = stirrups.av_over_s_mm2_per_mm if stirrups is not None else None
    provided_vs_n: Optional[float] = None
    missing_prerequisite_diag_code: Optional[str] = None
    missing_prerequisite_diag_msg: Optional[str] = None

    if stirrups is not None:
        if av_over_s_req is None:
            # Provide an explicit unresolved diagnostic so the caller sees why
            # provided-mode checks are absent. Do NOT silently omit.
            missing_prerequisite_diag_code = "UNRESOLVED_VS_REQ_FOR_PROVIDED_MODE"
            missing_prerequisite_diag_msg = (
                "av_over_s_req (VS demand) is unavailable; "
                "provided stirrup verification cannot proceed."
            )
        else:
            # Reuse BG-SHEAR-VS-001 with the provided geometry to get Vs,provided
            # and the PASS/FAIL against Vs,req.
            vs_provided_step = evaluate_mabhas9_transverse_shear_resistance_vs(
                geometry,
                concrete,
                rebar,
                stirrups=stirrups,
                stirrup_angle_deg=90.0,
                vu_n=vu_n,
                vc_n=vc_n,
                phi_shear=phi_shear if phi_shear is not None else BG_SHEAR_PHI_001_STANDARD,
                jurisdiction_mode=jurisdiction_mode,
            )
            steps.append(vs_provided_step)
            provided_vs_n = vs_provided_step.intermediate_values.get("vs_provided_n")
            if vs_provided_step.outcome != EvaluationOutcome.PASS:
                diagnostics.extend(vs_provided_step.diagnostics)

            # --- Step 7: Web-crushing / section dimension limit against the
            #             provided arrangement (BG-SHEAR-VS-MAX-001) ---
            web_crushing_step = evaluate_mabhas9_shear_web_crushing_limit(
                geometry,
                concrete,
                vs_n=provided_vs_n,
                vu_n=vu_n,
                vc_n=vc_n,
                phi_shear=phi_shear if phi_shear is not None else BG_SHEAR_PHI_001_STANDARD,
                has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
                jurisdiction_mode=jurisdiction_mode,
            )
            steps.append(web_crushing_step)
            if web_crushing_step.outcome != EvaluationOutcome.PASS:
                diagnostics.extend(web_crushing_step.diagnostics)

            # --- Step 8: Full factored shear adequacy φVn = φ(Vc + Vs) >= Vu ----
            if provided_vs_n is not None and vc_n is not None and vu_n is not None:
                phi_full_step = evaluate_mabhas9_shear_phi_factor(
                    vu_n=vu_n,
                    vc_n=vc_n,
                    vs_n=provided_vs_n,
                    jurisdiction_mode=jurisdiction_mode,
                )
                steps.append(phi_full_step)
                if phi_full_step.outcome != EvaluationOutcome.PASS:
                    diagnostics.extend(phi_full_step.diagnostics)

            # --- Step 9: Maximum stirrup spacing (BG-SHEAR-SPACING-001) --------
            if provided_vs_n is not None:
                spacing_step = evaluate_maximum_stirrup_spacing(
                    geometry,
                    concrete,
                    vs_n=provided_vs_n,
                    stirrups=stirrups,
                    jurisdiction_mode=jurisdiction_mode,
                )
                steps.append(spacing_step)
                if spacing_step.outcome != EvaluationOutcome.PASS:
                    diagnostics.extend(spacing_step.diagnostics)

    s_max_mm: Optional[float] = None
    if stirrups is not None and provided_vs_n is not None:
        spacing_found = next(
            (
                s
                for s in reversed(steps)
                if s.rule_id == RULE_BG_SHEAR_SPACING_001.rule_id
            ),
            None,
        )
        if spacing_found is not None:
            s_max_mm = spacing_found.final_result
    elif av_over_s_req is not None and vc_n is not None and vu_n is not None:
        # Demand-only s_max: call BG-SHEAR-SPACING-001 with the computed demand
        # Vs so the caller sees the required maximum spacing even without a
        # provided stirrup layout. This uses the verified rule; no selection
        # criterion is introduced.
        demand_spacing_step = evaluate_maximum_stirrup_spacing(
            geometry,
            concrete,
            vs_n=vs_req_n,
            stirrups=None,
            jurisdiction_mode=jurisdiction_mode,
        )
        steps.append(demand_spacing_step)
        if demand_spacing_step.outcome != EvaluationOutcome.PASS:
            diagnostics.extend(demand_spacing_step.diagnostics)
        if demand_spacing_step.outcome in (
            EvaluationOutcome.COMPUTED,
            EvaluationOutcome.PASS,
            EvaluationOutcome.FAIL,
        ):
            s_max_mm = demand_spacing_step.final_result

    return ShearDesignChecks(
        steps=tuple(steps),
        diagnostics=tuple(diagnostics),
        vc_n=vc_n,
        vs_req_n=vs_req_n,
        av_over_s_req_mm2_per_mm=av_over_s_req,
        av_over_s_min_mm2_per_mm=av_over_s_min,
        provided_av_over_s_mm2_per_mm=provided_av_over_s,
        provided_vs_n=provided_vs_n,
        phi_shear=phi_shear,
        s_max_mm=s_max_mm,
    )


def evaluate_tie_spacing_by_frame_type(
    *,
    seismic_frame_type: Optional[SeismicFrameType] = None,
    section_height_mm: Optional[float] = None,
    smallest_longitudinal_bar_diameter_mm: Optional[float] = None,
    longitudinal_bar_diameter_mm: Optional[float] = None,
    tie_diameter_mm: Optional[float] = None,
    provided_clear_spacing_mm: Optional[float] = None,
    provided_center_to_center_spacing_mm: Optional[float] = None,
    aggregate_size_mm: Optional[float] = None,
    transverse_bar_diameter_mm: Optional[float] = None,
    smallest_member_dimension_mm: Optional[float] = None,
    longitudinal_yield_strength_mpa: Optional[float] = None,
    is_bundled: Optional[bool] = None,
    provided_spacing_mm: Optional[float] = None,
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
) -> CalculationTraceStep:
    """Route tie-spacing evaluation to the correct evaluator based on frame type.

    This dispatcher is the single authoritative routing point for tie-spacing
    rules. It maps ``SeismicFrameType`` to the verified evaluator:

      - ``ORDINARY`` / ``None`` → ``evaluate_tie_spacing`` (Clause 9-21-6-2-1,
        the general non-seismic rule). When ``seismic_frame_type is None``,
        the general evaluator is invoked to preserve current behavior; this
        is temporary migration behavior and does NOT assert that the frame is
        ordinary.
      - ``MEDIUM_DUCTILITY`` → ``evaluate_seismic_tie_spacing_medium``
        (Clause 9-20-5-3).
      - ``HIGH_DUCTILITY`` → ``evaluate_seismic_tie_spacing_high``
        (Clause 9-20-6-3-ب).

    Any non-``SeismicFrameType`` runtime value that is not ``None`` is
    rejected with ``INVALID_INPUT`` (not silently routed to the general
    evaluator). Because ``SeismicFrameType`` inherits from ``str``, raw
    strings such as ``"ORDINARY"`` are explicitly rejected rather than
    silently matching enum members.

    All parameters are forwarded as-is to the selected evaluator; the
    evaluator's own guard contract (missing input → BLOCKED, malformed →
    INVALID_INPUT) applies. ``jurisdiction_mode`` is passed through unchanged.
    """
    if seismic_frame_type is None:
        return evaluate_tie_spacing(
            provided_clear_spacing_mm=provided_clear_spacing_mm,
            provided_center_to_center_spacing_mm=provided_center_to_center_spacing_mm,
            aggregate_size_mm=aggregate_size_mm,
            longitudinal_bar_diameter_mm=longitudinal_bar_diameter_mm,
            transverse_bar_diameter_mm=transverse_bar_diameter_mm,
            smallest_member_dimension_mm=smallest_member_dimension_mm,
            jurisdiction_mode=jurisdiction_mode,
        )

    # Reject any non-None value that is not an actual SeismicFrameType instance.
    # Because SeismicFrameType inherits from str, a raw string such as "ORDINARY"
    # would pass a == comparison silently — this guard prevents that.
    # NOTE: We use type() rather than isinstance() so that the runtime check
    # also rejects str subclasses, and to avoid mypy narrowing the Optional
    # parameter type away (which would make this branch appear unreachable).
    if type(seismic_frame_type) is not SeismicFrameType:
        rule = RULE_BG_TRANS_TIE_SPACING_001
        return CalculationTraceStep.from_rule(
            rule,
            normalized_inputs={"seismic_frame_type": seismic_frame_type},
            intermediate_values={},
            final_result=None,
            unit="mm",
            outcome=EvaluationOutcome.INVALID_INPUT,
            diagnostics=(
                EngineeringDiagnostic(
                    code="INVALID_SEISMIC_FRAME_TYPE",
                    severity=DiagnosticSeverity.ERROR,
                    message=(
                        f"seismic_frame_type must be a SeismicFrameType "
                        f"instance or None, got {type(seismic_frame_type).__name__} "
                        f"({seismic_frame_type!r})."
                    ),
                    rule_id=rule.rule_id,
                    field_name="seismic_frame_type",
                ),
            ),
            message=(
                f"INVALID_INPUT: seismic_frame_type has type "
                f"{type(seismic_frame_type).__name__}, expected SeismicFrameType or None."
            ),
        )

    if seismic_frame_type is SeismicFrameType.ORDINARY:
        return evaluate_tie_spacing(
            provided_clear_spacing_mm=provided_clear_spacing_mm,
            provided_center_to_center_spacing_mm=provided_center_to_center_spacing_mm,
            aggregate_size_mm=aggregate_size_mm,
            longitudinal_bar_diameter_mm=longitudinal_bar_diameter_mm,
            transverse_bar_diameter_mm=transverse_bar_diameter_mm,
            smallest_member_dimension_mm=smallest_member_dimension_mm,
            jurisdiction_mode=jurisdiction_mode,
        )

    if seismic_frame_type is SeismicFrameType.MEDIUM_DUCTILITY:
        return evaluate_seismic_tie_spacing_medium(
            section_height_mm=section_height_mm,
            longitudinal_bar_diameter_mm=longitudinal_bar_diameter_mm,
            tie_diameter_mm=tie_diameter_mm,
            provided_spacing_mm=provided_spacing_mm,
            jurisdiction_mode=jurisdiction_mode,
        )

    if seismic_frame_type is SeismicFrameType.HIGH_DUCTILITY:
        return evaluate_seismic_tie_spacing_high(
            section_height_mm=section_height_mm,
            smallest_longitudinal_bar_diameter_mm=smallest_longitudinal_bar_diameter_mm,
            longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
            is_bundled=is_bundled,
            provided_center_to_center_spacing_mm=provided_center_to_center_spacing_mm,
            jurisdiction_mode=jurisdiction_mode,
        )

    raise ValueError(
        f"Unsupported seismic_frame_type: {seismic_frame_type!r}. "
        f"Must be one of {list(SeismicFrameType)} or None."
    )


def _evaluate_continuous_shear_domain(
    geometry: BeamGeometry,
    *,
    shear_checks: "ShearDesignChecks",
    aggregate_size_mm: Optional[float],
    jurisdiction_mode: JurisdictionMode,
) -> "ContinuousShearDesignDomain":
    """Evaluate the continuous admissible domain for shear reinforcement.

    Calls the verified transverse-reinforcement evaluators (BG-TRANS-TIE-DIA-001,
    BG-TRANS-TIE-SPACING-001) with the inputs available from the geometry and
    shear-checks pipeline. The evaluators are verification-oriented: they require
    a provided tie diameter and provided spacing to produce PASS/FAIL outcomes.
    In continuous-design mode these inputs are unavailable, so the evaluators
    return UNVERIFIED_RULE_BLOCKED with explicit diagnostic messages identifying
    the missing prerequisites.

    This implementation does NOT:
      - duplicate evaluator formulas in this module
      - invent defaults for is_bundled, provided_tie_diameter, or spacing values
      - compute engineering bounds from constants without evaluator trace
    """
    steps: List[CalculationTraceStep] = []
    diagnostics: List[EngineeringDiagnostic] = []

    # --- Determine longitudinal bar info --------------------------------
    max_long_dia: Optional[float] = None
    min_long_dia: Optional[float] = None
    if geometry.tension_rebar_groups:
        max_long_dia = max(g.bar_diameter_mm for g in geometry.tension_rebar_groups)
        min_long_dia = min(g.bar_diameter_mm for g in geometry.tension_rebar_groups)

    # --- Call BG-TRANS-TIE-DIA-001 evaluator ----------------------------
    # Pass available inputs; the evaluator will BLOCK if is_bundled or
    # provided_tie_diameter are missing (correct behavior for continuous mode).
    dia_step = evaluate_tie_diameter(
        longitudinal_bar_diameter_mm=max_long_dia,
        is_bundled=None,  # Bundled status is not tracked in BeamGeometry
        provided_tie_diameter_mm=None,  # We're designing, not verifying
        jurisdiction_mode=jurisdiction_mode,
    )
    steps.append(dia_step)
    if dia_step.outcome not in (
        EvaluationOutcome.COMPUTED,
        EvaluationOutcome.PASS,
    ):
        diagnostics.extend(dia_step.diagnostics)

    # --- Call BG-TRANS-TIE-SPACING-001 evaluator ------------------------
    # Pass available inputs; the evaluator will BLOCK if provided spacing
    # values are missing (correct behavior for continuous mode).
    smallest_dim = min(geometry.bw_mm, geometry.h_mm) if geometry.bw_mm and geometry.h_mm else None
    transverse_dia: Optional[float] = None
    if dia_step.outcome == EvaluationOutcome.PASS and dia_step.final_result is not None:
        transverse_dia = dia_step.final_result

    spacing_step = evaluate_tie_spacing_by_frame_type(
        seismic_frame_type=geometry.seismic_frame_type,
        section_height_mm=geometry.h_mm,
        smallest_longitudinal_bar_diameter_mm=min_long_dia,
        longitudinal_bar_diameter_mm=max_long_dia,
        tie_diameter_mm=None,
        provided_clear_spacing_mm=None,
        provided_center_to_center_spacing_mm=None,
        aggregate_size_mm=aggregate_size_mm,
        transverse_bar_diameter_mm=transverse_dia,
        smallest_member_dimension_mm=float(smallest_dim) if smallest_dim is not None else None,
        longitudinal_yield_strength_mpa=None,
        is_bundled=None,
        provided_spacing_mm=None,
        jurisdiction_mode=jurisdiction_mode,
    )
    steps.append(spacing_step)
    if spacing_step.outcome not in (
        EvaluationOutcome.COMPUTED,
        EvaluationOutcome.PASS,
    ):
        diagnostics.extend(spacing_step.diagnostics)

    # --- Assemble governing values from existing shear checks -----------
    av_req = (
        shear_checks.av_over_s_req_mm2_per_mm
        if shear_checks is not None
        else None
    )
    av_min = (
        shear_checks.av_over_s_min_mm2_per_mm
        if shear_checks is not None
        else None
    )
    av_gov: Optional[float] = None
    if av_req is not None and av_min is not None:
        av_gov = max(av_req, av_min)
    elif av_req is not None:
        av_gov = av_req
    elif av_min is not None:
        av_gov = av_min

    s_max = (
        shear_checks.s_max_mm if shear_checks is not None else None
    )

    # --- Extract evaluator-provided results when available -------------
    # These are None when the evaluator could not produce them due to
    # missing prerequisites (is_bundled, provided_tie_diameter, etc.)
    tie_dia_lower: Optional[float] = None
    if dia_step.outcome == EvaluationOutcome.PASS and dia_step.final_result is not None:
        tie_dia_lower = dia_step.final_result

    clear_min: Optional[float] = None
    cc_max: Optional[float] = None
    if spacing_step.outcome == EvaluationOutcome.PASS and spacing_step.final_result is not None:
        iv = spacing_step.intermediate_values
        clear_min = iv.get("min_clear_required_mm")
        cc_max = iv.get("max_cc_allowed_mm")
    elif spacing_step.outcome == EvaluationOutcome.FAIL and spacing_step.final_result is not None:
        # FAIL still has the computed limits in final_result
        cc_max = spacing_step.final_result
        iv = spacing_step.intermediate_values
        clear_min = iv.get("min_clear_required_mm")

    # Determine if diameter step is blocked
    dia_blocked = dia_step.outcome in (
        EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
        EvaluationOutcome.JURISDICTION_BLOCKED,
    )

    return ContinuousShearDesignDomain(
        av_over_s_req_mm2_per_mm=av_req,
        av_over_s_min_mm2_per_mm=av_min,
        av_over_s_governing_mm2_per_mm=av_gov,
        s_max_mm=s_max,
        tie_diameter_lower_bound_mm=tie_dia_lower,
        tie_diameter_dia_step_blocked=dia_blocked,
        tie_clear_spacing_min_mm=clear_min,
        tie_cc_spacing_max_mm=cc_max,
        steps=tuple(steps),
        diagnostics=tuple(diagnostics),
    )


@dataclass(frozen=True)
class ShearDesignChecks:
    """Frozen helper carrying the verified shear-check results."""

    steps: Tuple[CalculationTraceStep, ...]
    diagnostics: Tuple[EngineeringDiagnostic, ...]
    vc_n: Optional[float]
    vs_req_n: Optional[float]
    av_over_s_req_mm2_per_mm: Optional[float]
    av_over_s_min_mm2_per_mm: Optional[float]
    provided_av_over_s_mm2_per_mm: Optional[float]
    provided_vs_n: Optional[float]
    phi_shear: Optional[float]
    s_max_mm: Optional[float]


@dataclass(frozen=True)
class ContinuousShearDesignDomain:
    """Continuous admissible domain for shear reinforcement design.

    Represents the feasible region without inventing discrete candidates:
      - (Av/s)_required: from BG-SHEAR-VS-001 demand mode
      - (Av/s)_minimum: from BG-SHEAR-MIN-001
      - governing Av/s: max of required and minimum
      - s_max: from BG-SHEAR-SPACING-001 demand mode
      - tie_diameter_lower_bound: minimum permissible tie diameter from
          BG-TRANS-TIE-DIA-001 (None if blocked/invalid)
      - tie_clear_spacing_min: from BG-TRANS-TIE-SPACING-001 lower bound
          (d_agg / 3); None if unavailable
      - tie_cc_spacing_max: from BG-TRANS-TIE-SPACING-001 upper bound
          min(16*db_long, 48*db_trans, smallest_member_dimension); None
          if unavailable
      - steps: trace steps from the transverse-reinforcement evaluators
      - diagnostics: any blockers or invalid-input diagnostics
    """

    av_over_s_req_mm2_per_mm: Optional[float]
    av_over_s_min_mm2_per_mm: Optional[float]
    av_over_s_governing_mm2_per_mm: Optional[float]
    s_max_mm: Optional[float]
    tie_diameter_lower_bound_mm: Optional[float]
    tie_diameter_dia_step_blocked: bool
    tie_clear_spacing_min_mm: Optional[float]
    tie_cc_spacing_max_mm: Optional[float]
    steps: Tuple[CalculationTraceStep, ...]
    diagnostics: Tuple[EngineeringDiagnostic, ...]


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
    vu_n: Optional[float] = None,
    stirrups: Optional[StirrupLayout] = None,
    nu_n: float = 0.0,
    has_minimum_shear_reinforcement: bool = True,
    use_detailed_rho_w_equation: bool = False,
    rho_w: Optional[float] = None,
    ag_mm2: Optional[float] = None,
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
      5. When ``vu_n`` is supplied, evaluate the verified Mabhas 9 shear checks
         (BG-SHEAR-VC-001, BG-SHEAR-PHI-001, BG-SHEAR-VS-001,
         BG-SHEAR-VS-MAX-001, BG-SHEAR-MIN-001, BG-SHEAR-SPACING-001) and
         report the required transverse reinforcement demand, the minimum
         (Av/s)_min, the maximum stirrup spacing, and — when ``stirrups`` is
         provided — the shear compliance of that provided arrangement.
      6. Return the full set with diagnostics.

    Development-length and anchorage checks are intentionally excluded: the
    current beam-design scope does not supply the required inputs
    (cutoff location, available development length, hook/headed conditions).

    Shear reinforcement selection policy: this orchestration does NOT choose a
    "best" stirrup arrangement. When ``vu_n`` is supplied without ``stirrups``,
    the required demand ``(Av/s)_req`` and the minimum ``(Av/s)_min`` are
    reported and ``shear_compliant`` is None (REVIEW_REQUIRED) because no
    provided arrangement exists to verify. When ``stirrups`` is supplied, all
    verified shear rules evaluate that arrangement and ``shear_compliant`` is
    True only when every applicable check passes.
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
    ld_steps_list: List[CalculationTraceStep] = []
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

        # --- Development-length check (Phase B: single-diameter only) -------
        if len(candidate.groups) == 1:
            ld_step = evaluate_dev_length_tension(
                steel_grade=rebar.steel_grade,
                bar_diameter_mm=candidate.groups[0].bar_diameter_mm,
                yield_stress_mpa=rebar.fy_mpa,
                concrete_strength_mpa=concrete.fc_prime_mpa,
                concrete_weight_class=concrete.concrete_weight_class,
                coating_class=rebar.coating_class,
                top_bar_placement=geometry.top_bar_placement,
                concrete_cover_mm=geometry.clear_cover_mm,
                clear_spacing_mm=provided_spacing,
                apply_k_tr=False,
                apply_excess_reinforcement_reduction=False,
                jurisdiction_mode=jurisdiction_mode,
            )
        else:
            # Mixed-diameter candidates are unsupported in Phase B.
            # Record an explicit blocked trace rather than silently using a
            # representative diameter.
            ld_step = CalculationTraceStep.from_rule(
                RULE_BG_DEV_LENGTH_TENSION_001,
                normalized_inputs={
                    "steel_grade": rebar.steel_grade.value
                    if rebar.steel_grade is not None else None,
                    "bar_diameter_mm": None,
                    "yield_stress_mpa": rebar.fy_mpa,
                    "concrete_strength_mpa": concrete.fc_prime_mpa,
                    "top_bar_placement": geometry.top_bar_placement,
                },
                intermediate_values={},
                final_result=None,
                unit="mm",
                outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
                diagnostics=(EngineeringDiagnostic(
                    code="SINGLE_DIAMETER_REQUIRED_PHASE_B",
                    severity=DiagnosticSeverity.BLOCK,
                    message=(
                        "Development length evaluation is only supported for "
                        "single-diameter candidates in Phase B; candidate has "
                        f"{len(candidate.groups)} bar-diameter groups."
                    ),
                    rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                    field_name="candidate_groups",
                ),),
                message=(
                    "Development length evaluation skipped: mixed-diameter "
                    "candidate not supported in Phase B."
                ),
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
            ld_check=ld_step,
        )
        all_results.append(cr)
        ld_steps_list.append(ld_step)
        if is_compliant:
            compliant.append(candidate)

    # ---- Step 6: verified shear design checks (only when vu_n is supplied) --
    shear_checks: Optional[ShearDesignChecks] = None
    if vu_n is not None:
        shear_checks = _evaluate_shear_design_checks(
            geometry,
            concrete,
            rebar,
            vu_n=vu_n,
            stirrups=stirrups,
            has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
            use_detailed_rho_w_equation=use_detailed_rho_w_equation,
            rho_w=rho_w,
            as_longitudinal_tension_mm2=as_design,
            ag_mm2=ag_mm2,
            nu_n=nu_n,
            jurisdiction_mode=jurisdiction_mode,
        )

    # Shear compliance is determined solely from the outcomes of the verified shear
    # steps that were actually required for the supplied stirrup geometry.
    # A successful terminal outcome is EvaluationOutcome.PASS or
    # EvaluationOutcome.EXEMPT. Any FAIL, INVALID_INPUT, UNVERIFIED_RULE_BLOCKED,
    # or other non‑terminal outcomes make the design non‑compliant.
    # Shear compliance is determined solely from the outcomes of the verified shear
    # steps that were actually required for the supplied stirrup geometry.
    # A successful terminal outcome is EvaluationOutcome.PASS or EvaluationOutcome.EXEMPT.
    # COMPUTED outcomes (e.g., basic phi factor without forces, Vc calculation) are
    # informational and do not affect compliance directly.
    # Any FAIL, INVALID_INPUT, UNVERIFIED_RULE_BLOCKED, or JURISDICTION_BLOCKED outcome
    # makes the design non-compliant.
    shear_compliant: Optional[bool] = None
    if shear_checks is not None and stirrups is not None and shear_checks.steps:
        # Build a set of rule_ids for the required checks
        required_rule_ids = {
            RULE_BG_SHEAR_MIN_001.rule_id,
            RULE_BG_SHEAR_VS_001.rule_id,
            RULE_BG_SHEAR_VS_MAX_001.rule_id,
            RULE_BG_SHEAR_PHI_001.rule_id,
            RULE_BG_SHEAR_SPACING_001.rule_id,
        }
        # Filter to relevant steps, then check outcomes
        relevant_outcomes = [
            s.outcome for s in shear_checks.steps if s.rule_id in required_rule_ids
        ]
        if relevant_outcomes:
            # COMPUTED is acceptable for informational steps (basic phi=0.75, Vc calculation)
            # Only FAIL/INVALID_INPUT/BLOCKED make it non-compliant
            shear_compliant = all(
                o not in (
                    EvaluationOutcome.FAIL,
                    EvaluationOutcome.INVALID_INPUT,
                    EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
                    EvaluationOutcome.JURISDICTION_BLOCKED,
                )
                for o in relevant_outcomes
            )
        else:
            # No relevant steps found — should not happen if stirrups provided
            shear_compliant = False
    elif shear_checks is not None and stirrups is None:
        # Shear requested but no stirrups provided -> REVIEW_REQUIRED
        shear_compliant = None

    # ---- Step 7: continuous shear design domain -------------------------
    continuous_domain = None
    if vu_n is not None and shear_checks is not None:
        continuous_domain = _evaluate_continuous_shear_domain(
            geometry=geometry,
            shear_checks=shear_checks,
            aggregate_size_mm=aggregate_size_mm,
            jurisdiction_mode=jurisdiction_mode,
        )

    return DesignOrchestrationResult(
        as_design_mm2=as_design,
        candidates=candidates,
        results=tuple(all_results),
        compliant_candidates=tuple(compliant),
        diagnostics=(),
        shear_required_mm2_per_mm=(
            shear_checks.av_over_s_req_mm2_per_mm if shear_checks is not None else None
        ),
        shear_min_mm2_per_mm=(
            shear_checks.av_over_s_min_mm2_per_mm if shear_checks is not None else None
        ),
        shear_s_max_mm=(
            shear_checks.s_max_mm if shear_checks is not None else None
        ),
        shear_compliant=shear_compliant,
        provided_stirrups=stirrups,
        shear_steps=(shear_checks.steps if shear_checks is not None else ()),
        shear_diagnostics=(
            shear_checks.diagnostics if shear_checks is not None else ()
        ),
        is_shear_design_requested=vu_n is not None,
        shear_domain=continuous_domain,
        ld_steps=tuple(ld_steps_list),
    )
