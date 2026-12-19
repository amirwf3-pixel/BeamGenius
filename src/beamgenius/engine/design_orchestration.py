"""Deterministic beam design orchestration — candidate compliance pipeline.

This module connects the verified As-design engine with the rebar catalog
and the existing detailing/capacity checks to produce a **compliance report**
over all mathematically valid reinforcement arrangements, and — in design mode
— a single **recommended arrangement** selected by the approved project-level
ranking policy ``BG-PROJ-SEL-001``.

It does NOT:
  - select a "best" stirrup arrangement
  - integrate development-length checks (inputs unavailable)
  - modify any existing verified rule

Governance note: the ranking used to choose among arrangements that all pass
the mandatory checks is a **project rule** (``BG-PROJ-SEL-001``, recorded in
``docs/OPTIMIZATION_SPEC.md`` and referenced from ``docs/DESIGN_RULES.md``),
not a Mabhas 9 requirement and not a universal rule of Mostofinejad. It is a
software-design preference, it is explicit and deterministic, and it never
relaxes a mandatory engineering check. The final reinforcement and stirrup
selection remain a designer decision.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
import math
from types import MappingProxyType
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteCoverMemberClass,
    ConcreteWeightClass,
    CoverReinforcementType,
    DiagnosticSeverity,
    EvaluationOutcome,
    JurisdictionMode,
    SeismicFrameType,
    SteelGradeClass,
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
    RuleReference,
    ScalarInputValue,
)
from beamgenius.domain.validation import resolve_effective_depth
from beamgenius.engine.anchorage_mabhas9 import anchorage_limitation_detail
from beamgenius.engine.anchorage_support_mabhas9 import evaluate_support_anchorage
from beamgenius.engine.flexure_mabhas9 import (
    evaluate_mabhas9_as_required,
    evaluate_minimum_flexural_reinforcement,
)
from beamgenius.engine.detailing_spacing_mabhas9 import (
    evaluate_beam_cover,
    evaluate_longitudinal_bar_clear_spacing,
)
from beamgenius.engine.flexure_mabhas9 import evaluate_mabhas9_flexural_capacity
from beamgenius.engine.development_length_layout_mabhas9 import (
    evaluate_layout_development_length,
)
from beamgenius.engine.flexural_extension_mabhas9 import (
    evaluate_flexural_extension_beyond_cutoff,
)
from beamgenius.engine.support_reinforcement_mabhas9 import (
    SupportContinuationType,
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
    evaluate_rect_tie_unrestrained_spacing,
    evaluate_tie_diameter,
    evaluate_tie_spacing,
    evaluate_seismic_tie_spacing_medium,
    evaluate_seismic_tie_spacing_high,
)
from beamgenius.rebar.catalog import (
    STANDARD_REBAR_DIAMETERS_MM,
    RebarCatalogCandidate,
    enumerate_rebar_candidates,
)
from beamgenius.registry.catalog import (
    RULE_BG_ANCH_SUPPORT_001,
    RULE_BG_DEV_LENGTH_TENSION_001,
    RULE_BG_DETAIL_LONG_SPACING_001,
    RULE_BG_SHEAR_MIN_001,
    RULE_BG_SHEAR_PHI_001,
    RULE_BG_SHEAR_SPACING_001,
    RULE_BG_SHEAR_VC_001,
    RULE_BG_SHEAR_VS_001,
    RULE_BG_SHEAR_VS_MAX_001,
    RULE_BG_TRANS_RECT_TIE_001,
    RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001,
    RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001,
    RULE_BG_TRANS_TIE_DIA_001,
    RULE_BG_TRANS_TIE_SPACING_001,
)


# ============================================================================
# Result model
# ============================================================================


#: Identifier of the approved project-level candidate-selection policy.
#:
#: ``BG-PROJ-SEL-001`` is a **PROJECT_RULE**, not a Mabhas 9 code rule and not
#: a universal rule of Mostofinejad. No Mabhas 9 clause prescribes a
#: tie-breaker among arrangements that all satisfy the mandatory checks (no
#: clause specifies a minimum bar count, a maximum excess area, a diameter
#: preference or any comparable criterion). The policy is the project's own
#: software-design decision, recorded in ``docs/OPTIMIZATION_SPEC.md`` and
#: referenced from ``docs/DESIGN_RULES.md``. The identifier is exposed so that
#: a consumer can tell *which* policy produced a recommendation instead of
#: having to infer it from the selected arrangement.
CANDIDATE_SELECTION_POLICY_ID = "BG-PROJ-SEL-001"

#: Human-readable statement of the approved candidate-selection objective.
#:
#: The statement names the mandatory gate (unchanged, non-negotiable), the
#: lexicographic preference order that the project applies to the surviving
#: candidates, the trade-off the fewer-bars rule makes, and the things the
#: policy explicitly does NOT claim. It is reproduced verbatim in the JSON and
#: text reports so that a recommendation is never presented without its
#: objective.
CANDIDATE_SELECTION_OBJECTIVE = (
    "Project rule BG-PROJ-SEL-001 (a project-level software-design preference, "
    "not a Mabhas 9 requirement and not a universal rule of Mostofinejad). "
    "Only arrangements that pass every applicable mandatory check - "
    "longitudinal clear spacing (BG-DETAIL-LONG-SPACING-001), concrete cover "
    "(BG-DETAIL-COVER-001), forward flexural capacity together with the "
    "Clause 9-11-2-3 tension-controlled ductility limit "
    "(BG-FLEX-RECT-SINGLY-001) evaluated at the candidate's own effective "
    "depth and its actual provided steel area, the minimum flexural "
    "reinforcement floor (BG-FLEX-MIN-001, Clauses 9-11-5-1-1 / 9-11-5-1-2) "
    "evaluated at the candidate's own effective depth, and rectangular-tie "
    "unrestrained-bar spacing (BG-TRANS-RECT-TIE-001) - are eligible. Among "
    "those, the approved lexicographic hierarchy is applied: (1) smallest "
    "excess steel area over the required area; (2) fewest bars; (3) largest "
    "verified capacity margin (phi*Mn at the candidate's own effective depth, "
    "minus Mu); (4) single bar diameter; (5) fewest diameter groups, then "
    "fewest layers; (6) the group tuple as a final deterministic tie-break. "
    "At equal steel area, rule (2) deliberately trades verified capacity "
    "margin for construction ease, because fewer and larger bars place the "
    "tension centroid further from the compression face and therefore give a "
    "smaller effective depth; the trade never affects compliance, because "
    "every ranked arrangement has already passed the forward capacity check "
    "at its own effective depth, and the reserve of both the winner and the "
    "runner-up is reported. This policy optimises steel area only: no "
    "monetary cost model exists, so no claim about cost is made."
)


@dataclass(frozen=True)
class CandidateSelectionRationale:
    """Why ``recommended_candidate`` is the candidate it is.

    The recommendation has always been deterministic, but a consumer could
    not tell *why* a particular arrangement was chosen, nor how close the
    decision was, nor which objective was applied. This record makes the
    selection inspectable. It introduces **no** engineering rule: it reports
    the objective that was applied, the size of the candidate space it was
    applied to, the winning candidate's characteristics, the runner-up it was
    preferred over, the candidate-specific geometry and capacity margin of
    both, the search bounds that bounded the candidate space, and any
    arrangement that the policy preferred but that was withheld from the
    recommendation because the model cannot verify it.

    ``selected_excess_area_mm2`` is the winning arrangement's area less the
    required area. ``selection_margin_mm2`` is the excess-area margin over
    the runner-up; ``decided_by_tie_break`` is True when the winner and the
    runner-up had equal excess and were separated only by an explicit
    tie-break rule of the hierarchy.
    """

    policy_id: str
    objective: str
    compliant_candidate_count: int
    total_candidate_count: int
    selected_label: str
    selected_total_area_mm2: float
    selected_excess_area_mm2: float
    selected_bar_count: int
    selected_is_uniform_diameter: bool
    runner_up_label: Optional[str]
    runner_up_excess_area_mm2: Optional[float]
    selection_margin_mm2: float
    decided_by_tie_break: bool
    # --- candidate-specific geometry and capacity margin (added with the
    # --- approved project rule BG-PROJ-SEL-001) ---------------------------
    #: The candidate's own effective depth (mm) used for the forward capacity
    #: verification, or None when the capacity check did not produce one.
    selected_effective_depth_mm: Optional[float] = None
    #: The candidate's own verified resistance phi*Mn (N*mm).
    selected_capacity_nmm: Optional[float] = None
    #: The candidate's own capacity margin phi*Mn - Mu (N*mm).
    selected_capacity_margin_nmm: Optional[float] = None
    #: The runner-up's candidate-specific values, for comparison.
    runner_up_effective_depth_mm: Optional[float] = None
    runner_up_capacity_nmm: Optional[float] = None
    runner_up_capacity_margin_nmm: Optional[float] = None
    #: The capacity margin (N*mm) the runner-up has over the winner. A
    #: positive value means the winner carries LESS verified reserve than
    #: the runner-up. When the two arrangements were separated by the
    #: fewer-bars rule (i.e. they carry the same steel area), this number
    #: is the explicit price of that rule; when they differ in steel area it
    #: simply reflects the different amounts of steel and is not the cost of
    #: any particular rule.
    capacity_margin_given_up_nmm: Optional[float] = None
    #: The arrangement the policy ranked first among ALL compliant
    #: candidates. It differs from ``selected_label`` only when the policy's
    #: first choice was withheld from the recommendation (see
    #: ``withheld_candidate_count``).
    policy_first_choice_label: Optional[str] = None
    #: Number of compliant arrangements that the policy ranked but that were
    #: withheld from the recommendation because the model cannot verify them
    #: (an arrangement the model-capability gate refuses). Since
    #: 2026-10-21 a mixed-diameter layout is NOT withheld: its development
    #: length is computed layout by layout.
    withheld_candidate_count: int = 0
    #: Labels of the withheld arrangements (the first few).
    withheld_candidate_labels: Tuple[str, ...] = ()
    #: The search bounds that bounded the candidate space. The search is
    #: always bounded; these are the bounds actually used.
    search_min_bars: Optional[int] = None
    search_max_bars: Optional[int] = None
    search_max_excess_ratio: Optional[float] = None
    search_allow_mixed_two_sizes: Optional[bool] = None
    # --- bound sensitivity (added with the candidate-specific minimum
    # --- reinforcement and search-completeness audit, 2026-10-21) --------
    #: Number of arrangements OUTSIDE the searched bounds that provide less
    #: steel than the recommendation. The policy's primary criterion is the
    #: minimum excess steel area, and the bar-count bound truncates it
    #: systematically (a given area can be hit more precisely with more,
    #: smaller bars), so this number says how many arrangements the bound
    #: excluded from the ranking. They were NOT evaluated against the other
    #: mandatory checks: the count is not a feasibility count.
    bounds_hidden_lower_excess_count: int = 0
    #: The smallest steel area among the arrangements outside the searched
    #: bounds that provide less steel than the recommendation, in mm^2.
    bounds_hidden_lowest_area_mm2: Optional[float] = None
    #: Examples of those arrangements (the first few).
    bounds_hidden_examples: Tuple[str, ...] = ()
    #: The bar-count limit of the probe that produced the numbers above. It
    #: bounds the count: the probe looked at most this many bars, so the
    #: count is not an exhaustive count of excluded arrangements.
    bounds_probe_max_bars: Optional[int] = None


@dataclass(frozen=True)
class CandidateComplianceResult:
    """Per-candidate compliance assessment.

    ``is_compliant`` is a **flexural-detailing + capacity + minimum-steel +
    rectangular-tie unrestrained-bar spacing verdict**. It is True when and
    only when ``spacing_check``, ``cover_check``, ``capacity_check``,
    ``min_reinforcement_check`` and ``rect_tie_unrestrained_check`` all
    satisfy their rule. The rectangular-tie check is
    a verified Mabhas 9 code rule (BG-TRANS-RECT-TIE-001, Clause 9-21-6-2-4-ب)
    and is therefore a **mandatory** part of the compliance verdict, not an
    optional diagnostic. A candidate whose ``rect_tie_unrestrained_check`` is
    FAIL, INVALID_INPUT, UNVERIFIED_RULE_BLOCKED, or JURISDICTION_BLOCKED
    has ``is_compliant == False``.

    ``is_compliant`` does NOT incorporate the development-length check
    (``ld_check``) or any shear check. A compliant candidate may still fail
    development length (Phase B inputs unavailable) or shear; those are
    reported separately via ``ld_check`` and ``shear_compliant``.

    ``block_reason`` is a **diagnostic aid only**. It records the first
    non-PASS/non-NOT_APPLICABLE step among spacing, cover, capacity, and
    rect_tie_unrestrained. Because it now includes the gating rect_tie step,
    a non-empty ``block_reason`` does NOT imply ``is_compliant == False``
    (the ld step may be the blocker) — consumers must not derive a
    compliance verdict from ``block_reason``; use ``is_compliant`` and
    ``shear_compliant`` instead.

    In **check mode** (``DesignOrchestrationResult.is_check_mode == True``)
    the caller has supplied the actual as-installed reinforcement in
    ``BeamGeometry.tension_rebar_groups``. Every trace step on this result —
    spacing, cover, capacity, rect_tie, and development length — evaluates the
    caller's layout. The ``candidate`` field still carries the catalog
    candidate that was enumerated alongside this trace (so that results,
    ld_steps, and candidates remain parallel and ordered), but it does NOT
    represent the layout that was verified. Consumers must not interpret
    ``candidate.total_bar_count`` or ``candidate.total_area_mm2`` as the
    verified reinforcement; read the trace steps instead. In check mode
    ``compliant_candidates`` is intentionally empty — no catalog candidate is
    advertised as a compliant result for the supplied layout.
    """

    candidate: RebarCatalogCandidate
    spacing_check: CalculationTraceStep
    cover_check: CalculationTraceStep
    capacity_check: CalculationTraceStep
    is_compliant: bool
    block_reason: Optional[str] = None
    # Candidate-specific flexural-cutoff comparison (BG-FLEX-EXT-001, Clause
    # 9-11-6-2-4): the arrangement's OWN verified development length l_d
    # against the caller-declared available extension beyond the cutoff
    # point, in millimetres. It is produced only when the caller declared an
    # available extension AND the arrangement's development length could be
    # computed; otherwise it is None (not evaluated, never PASS).
    #
    # It is a REPORTED FINDING, not a gate: the clause governs the CONTINUED
    # bars, and whether the continued bars are this arrangement's bars is an
    # applicability condition the engine has no input for. It never makes a
    # design finalizable and never sets ``anchorage_verified``.
    flexural_extension_check: Optional[CalculationTraceStep] = None
    # Minimum flexural reinforcement trace (BG-FLEX-MIN-001, Clauses
    # 9-11-5-1-1 / 9-11-5-1-2, waiver 9-11-5-1-3). The step is evaluated on
    # the CANDIDATE's own geometry - the candidate's own bar groups and the
    # effective depth those groups produce - and with the candidate's own
    # provided steel area, so As,min is the floor that belongs to the
    # section that would actually be built. It is a GATING check: a
    # candidate whose provided steel is below the minimum required at its
    # own effective depth is not compliant, even when its flexural
    # capacity check passes.
    #
    # ``None`` when the step was not produced (legacy or manually
    # constructed results). The successful outcomes are PASS (the provided
    # steel meets As,min) and EXEMPT (the Clause 9-11-5-1-3 waiver applies:
    # the provided steel is at least one third greater than the
    # reinforcement required by analysis).
    min_reinforcement_check: Optional[CalculationTraceStep] = None
    # Development-length trace (Phase B). None when the candidate is unsupported
    # (e.g., mixed-diameter) or the orchestration has not yet integrated the
    # evaluator for this field. A populated step carries the evaluator's outcome:
    # COMPUTED when all required inputs are known; UNVERIFIED_RULE_BLOCKED when
    # required inputs are missing (e.g. top_bar_placement=None); or an explicit
    # blocked step for candidates that Phase B does not support.
    ld_check: Optional[CalculationTraceStep] = None
    # Rectangular-tie unrestrained-bar spacing check (BG-TRANS-RECT-TIE-001,
    # Clause 9-21-6-2-4-ب). None when the rule is NOT_APPLICABLE (n <= 2 bars
    # — both are corner-restrained by the tie bend, so there is no unrestrained
    # bar); a populated step when the rule applies. For unsupported layouts
    # (multi-layer, missing geometry, etc.) the step carries an
    # UNVERIFIED_RULE_BLOCKED outcome with a diagnostic explaining the gap.
    rect_tie_unrestrained_check: Optional[CalculationTraceStep] = None
    # Support anchorage of the arrangement's positive flexural bars
    # (BG-ANCH-SUPPORT-001, Clause 9-11-6-3-3, item (ب) as corrected by the
    # official errata item 20): the arrangement's OWN verified development
    # length l_d against the available embedment k*M_n/V_u + l_a, where
    # k = 1.3 for bar ends confined by the compressive reaction at the support
    # and k = 1.0 otherwise, M_n is the arrangement's nominal flexural
    # strength, V_u the ultimate shear and l_a the caller-declared placement
    # length from the support axis to the bar end.
    #
    # It is produced only when the caller declared a support placement length;
    # otherwise it is None (not evaluated, never PASS). A PASS is a LENGTH
    # comparison at a simple support: it does not certify hook, cutoff or
    # mechanical anchorage, and it does not establish that no other anchorage
    # requirement applies.
    support_anchorage_check: Optional[CalculationTraceStep] = None


# Successful terminal outcomes for a mandatory check. COMPUTED is included
# because the development-length evaluator's scope is "compute l_d", not
# "compare l_d against available length" — a computed value is a verified
# result, not a blocked one.
_SUCCESSFUL_OUTCOMES: Tuple[EvaluationOutcome, ...] = (
    EvaluationOutcome.PASS,
    EvaluationOutcome.EXEMPT,
    EvaluationOutcome.COMPUTED,
)

# Outcomes that indicate a mandatory check is not satisfiable.
_BLOCKING_OUTCOMES: Tuple[EvaluationOutcome, ...] = (
    EvaluationOutcome.FAIL,
    EvaluationOutcome.INVALID_INPUT,
    EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
    EvaluationOutcome.JURISDICTION_BLOCKED,
)

# Outcomes that make a transverse-reinforcement trace step a *blocking*
# (non-satisfiable) result for the seismic/ordinary transverse-governance gate.
# Kept as its own named predicate (rather than an inline literal) so the gate's
# blocking condition can be exercised directly instead of only through a full
# orchestration run. JURISDICTION_BLOCKED belongs here for the same reason it
# belongs in ``_BLOCKING_OUTCOMES``: a rule the active jurisdiction forbids is a
# mandatory check that cannot be satisfied, exactly like an
# UNVERIFIED_RULE_BLOCKED outcome.
_TRANSVERSE_BLOCKING_OUTCOMES: Tuple[EvaluationOutcome, ...] = (
    EvaluationOutcome.FAIL,
    EvaluationOutcome.INVALID_INPUT,
    EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
    EvaluationOutcome.JURISDICTION_BLOCKED,
)


def _transverse_blocking_steps(
    steps: Sequence[CalculationTraceStep],
) -> Tuple[CalculationTraceStep, ...]:
    """Return the transverse-reinforcement steps that block the governance gate.

    Domain order is preserved so the caller can deterministically select the
    first blocking step as the governing failure. This is the single expression
    of the gate's blocking predicate.
    """
    return tuple(
        step for step in steps if step.outcome in _TRANSVERSE_BLOCKING_OUTCOMES
    )


class FinalizationBlockerKind(str, Enum):
    """What kind of condition keeps a design from being finalizable.

    ``FAILURE`` means a mandatory check was evaluated and **failed** — the
    engineering outcome is known and it is negative. ``BLOCKED`` means the
    check could not be evaluated to a verdict (an unverified rule, a missing
    input, an unresolved definition), so the engineering outcome is **unknown**.
    The distinction is the difference between "this design is wrong" and "this
    design cannot be judged"; it is the same distinction the report's
    ``PASS`` / ``FAIL`` / ``UNVERIFIED_RULE_BLOCKED`` / ``NOT_EVALUATED``
    vocabulary makes.
    """

    FAILURE = "FAILURE"
    BLOCKED = "BLOCKED"


class FinalizationScope(str, Enum):
    """Which part of the run a finalization blocker belongs to.

    ``DESIGN`` covers the recommended arrangement and the beam-level checks
    that a complete design needs (shear, transverse reinforcement, anchorage).
    ``ENUMERATION`` covers candidates that the search rejected: such a
    blocker says nothing about the recommended arrangement, which is why it
    is recorded with its own scope instead of being merged with the design
    blockers. Since the 2026-11-27 owner-authorized policy change, a
    rejected arrangement's *known check FAILURE* is fully reported but does
    not, by itself, keep the run from being finalizable — see
    :func:`_blocker_gates_finalization`; unresolved (BLOCKED)
    ENUMERATION-scope conditions still gate, and every DESIGN-scope blocker
    gates.
    """

    DESIGN = "DESIGN"
    ENUMERATION = "ENUMERATION"


@dataclass(frozen=True)
class FinalizationBlocker:
    """One condition that the finalization gate reports.

    The record is the machine-readable form of the answer to "what keeps a
    design from being finalizable, or what the search found that it did not
    recommend?". It introduces no engineering rule: every blocker quotes an
    outcome or an input that an existing rule or the existing domain model
    already produced. Every blocker is reported in full; which of them
    actually gate ``is_finalizable`` is the role of
    :func:`_blocker_gates_finalization` — since the 2026-11-27 policy
    change, a known ENUMERATION-scope FAILURE is reported without gating on
    its own, and the list stays complete even when the design IS
    finalizable.
    """

    kind: FinalizationBlockerKind
    scope: FinalizationScope
    label: str
    reason: str
    rule_id: Optional[str] = None


def _kind_for(outcome: EvaluationOutcome) -> FinalizationBlockerKind:
    """Map a rule outcome onto the finalization blocker's kind.

    ``FAILURE`` means the check was evaluated and the outcome is known and
    negative; ``BLOCKED`` means it could not be evaluated to a verdict, so the
    outcome is unknown. The report's four-value vocabulary reduces
    ``INVALID_INPUT`` to FAIL, and the reduction is applied here too so that
    the blocker kind and the reported per-check status never disagree.
    """
    if outcome == EvaluationOutcome.FAIL:
        return FinalizationBlockerKind.FAILURE
    if outcome == EvaluationOutcome.INVALID_INPUT:
        return FinalizationBlockerKind.FAILURE
    return FinalizationBlockerKind.BLOCKED


def _blocker_gates_finalization(blocker: FinalizationBlocker) -> bool:
    """Whether one reported blocker gates ``is_finalizable``.

    Every blocker gates finalization, with exactly one policy exception
    (owner-authorized 2026-11-27, recorded in
    ``docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md``): a known
    FAILURE that belongs to the ENUMERATION scope — a rejected arrangement
    whose mandatory check was evaluated and FAILED, such as a candidate
    whose own effective depth gives it insufficient flexural capacity. Such
    a failure is fully reported (it stays in ``finalization_blockers`` and
    in every report), but it does not, by itself, keep an otherwise fully
    verified recommended design from being finalizable: the search
    rejected that arrangement for a known reason, and the recommended
    arrangement's own checks all hold.

    Everything else still gates:

    * every DESIGN-scope blocker (the recommended arrangement's own checks,
      shear, transverse reinforcement, anchorage, check mode); a check that
      the RECOMMENDED candidate failed is recorded at DESIGN scope by
      :func:`_finalization_blockers`, so it is never masked by the
      exception;
    * every ENUMERATION-scope BLOCKED condition: an unevaluated check on an
      enumerated candidate is an unknown outcome, and the gate fails
      closed on unknowns.
    """
    return not (
        blocker.scope is FinalizationScope.ENUMERATION
        and blocker.kind is FinalizationBlockerKind.FAILURE
    )


def _is_finalizable(
    *,
    results: Tuple[CandidateComplianceResult, ...],
    shear_compliant: Optional[bool],
    shear_domain: Optional["ContinuousShearDesignDomain"],
    is_check_mode: bool,
    anchorage_verified: Optional[bool],
    recommended_candidate: Optional[RebarCatalogCandidate] = None,
) -> bool:
    """Compute the finalization signal from existing trace evidence only.

    A design is finalizable only when every mandatory engineering check that
    applies to the recommended arrangement and the beam-level checks has a
    successful terminal outcome — with the 2026-11-27 policy exception that
    a known FAILURE belonging only to a rejected enumerated candidate is
    reported but does not gate on its own (see
    :func:`_blocker_gates_finalization`). This predicate does NOT invent
    any new engineering rule; it aggregates outcomes that the existing rules
    already produced, and it is the boolean view of
    :func:`_finalization_blockers`, which records the same conditions
    together with their reasons.

    Required checks and their evidence sources:
      - longitudinal clear spacing  -> ``spacing_check`` on each result
      - concrete cover               -> ``cover_check`` on each result
      - flexural capacity            -> ``capacity_check`` on each result
      - minimum flexural reinforcement -> ``min_reinforcement_check`` on each
        result (BG-FLEX-MIN-001, evaluated at the candidate's own effective
        depth; EXEMPT counts as satisfied)
      - rectangular-tie spacing      -> ``rect_tie_unrestrained_check``
      - development length           -> ``ld_check`` on each result
      - shear verification           -> ``shear_compliant`` (must be True)
      - transverse reinforcement     -> tie diameter/spacing steps and the two
                                        seismic tie-spacing steps on
                                        ``shear_domain`` (must not be BLOCKED)
      - anchorage verification       -> ``anchorage_verified`` (must be True)
    """
    blockers = _finalization_blockers(
        results=results,
        shear_compliant=shear_compliant,
        shear_domain=shear_domain,
        is_check_mode=is_check_mode,
        anchorage_verified=anchorage_verified,
        recommended_candidate=recommended_candidate,
    )
    return not any(_blocker_gates_finalization(b) for b in blockers)


def _finalization_blockers(
    *,
    results: Tuple[CandidateComplianceResult, ...],
    shear_compliant: Optional[bool],
    shear_domain: Optional["ContinuousShearDesignDomain"],
    is_check_mode: bool,
    anchorage_verified: Optional[bool],
    recommended_candidate: Optional[RebarCatalogCandidate],
) -> Tuple[FinalizationBlocker, ...]:
    """Return every condition that the finalization gate reports.

    This is the single expression of the finalization gate. It aggregates
    outcomes that the existing rules already produced and introduces no new
    engineering rule. The list is COMPLETE: it includes conditions that are
    reported but do not gate ``is_finalizable`` (a known ENUMERATION-scope
    FAILURE, since the 2026-11-27 policy change) so that no rejection of
    the search is ever silently dropped from the report.

    Required checks and their evidence sources:

    ==============================  ==========================================
    longitudinal clear spacing      ``spacing_check`` on each result
    concrete cover                   ``cover_check`` on each result
    flexural capacity                ``capacity_check`` on each result
    minimum flexural reinforcement   ``min_reinforcement_check`` on each
                                     result (BG-FLEX-MIN-001, at the
                                     candidate's own effective depth)
    rectangular-tie spacing          ``rect_tie_unrestrained_check``
    development length               ``ld_check`` on each result
    shear verification               ``shear_compliant`` (must be True)
    transverse reinforcement         tie diameter/spacing steps and the two
                                     seismic tie-spacing steps on
                                     ``shear_domain`` (must not be BLOCKED)
    anchorage verification           ``anchorage_verified`` (must be True)
    ==============================  ==========================================

    The gate reports every enumerated arrangement's own mandatory checks,
    not only the recommended one's: such blockers are recorded with the
    ``ENUMERATION`` scope so that a reader can tell them apart from the
    blockers that apply to the recommended design itself. Since the
    2026-11-27 owner-authorized policy change, a known FAILURE belonging to
    a rejected arrangement is reported but does not gate ``is_finalizable``
    on its own (``_blocker_gates_finalization``); unresolved (BLOCKED)
    ENUMERATION-scope conditions still gate, because an unknown outcome
    fails closed.

    Ambiguous cases: transverse reinforcement (BG-TRANS-TIE-DIA-001,
    BG-TRANS-TIE-SPACING-001, and the seismic tie-spacing rules
    BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001 / -HIGH-001) is folded into
    ``shear_compliant`` only for seismic frames. A non-seismic design can
    therefore have ``shear_compliant is True`` while the general tie rules
    remain UNVERIFIED_RULE_BLOCKED. That ambiguity is treated as NOT
    finalizable — the gate does not guess which branch applies.
    """
    blockers: List[FinalizationBlocker] = []

    if not results:
        blockers.append(
            FinalizationBlocker(
                kind=FinalizationBlockerKind.BLOCKED,
                scope=FinalizationScope.DESIGN,
                label="design candidates",
                reason=(
                    "No reinforcement candidate was evaluated, so no mandatory "
                    "check produced a verdict."
                ),
            )
        )
        return tuple(blockers)

    # 1. Every candidate's mandatory flexural-detailing + capacity checks must
    #    have a successful terminal outcome. The recommended arrangement's
    #    blockers are recorded at DESIGN scope; the rejected arrangements' at
    #    ENUMERATION scope.
    for cr in results:
        is_recommended = recommended_candidate is not None and cr.candidate is recommended_candidate
        scope = (
            FinalizationScope.DESIGN
            if is_recommended
            else FinalizationScope.ENUMERATION
        )
        for step, label in (
            (cr.spacing_check, "longitudinal clear spacing"),
            (cr.cover_check, "concrete cover"),
            (cr.capacity_check, "flexural capacity"),
            (cr.min_reinforcement_check, "minimum flexural reinforcement"),
            (cr.rect_tie_unrestrained_check, "rectangular-tie unrestrained bar spacing"),
            (cr.ld_check, "development length"),
        ):
            if step is None:
                # A mandatory check that was never produced cannot be
                # satisfied; do not guess at its status.
                blockers.append(
                    FinalizationBlocker(
                        kind=FinalizationBlockerKind.BLOCKED,
                        scope=scope,
                        label=label,
                        reason=(
                            f"{label} was never evaluated for arrangement "
                            f"{cr.candidate.label}, so it cannot be satisfied."
                        ),
                    )
                )
                continue
            if step.outcome in _SUCCESSFUL_OUTCOMES:
                continue
            if step.outcome == EvaluationOutcome.NOT_APPLICABLE:
                continue
            # FAIL, INVALID_INPUT, UNVERIFIED_RULE_BLOCKED,
            # JURISDICTION_BLOCKED — any of these means the check is not
            # satisfiable.
            blockers.append(
                FinalizationBlocker(
                    kind=_kind_for(step.outcome),
                    scope=scope,
                    label=label,
                    reason=step.message,
                    rule_id=step.rule_id,
                )
            )

    # 2. Shear verification must be explicitly approved. ``None`` (not
    #    requested, REVIEW_REQUIRED) and ``False`` both mean not approved.
    if shear_compliant is not True:
        blockers.append(
            FinalizationBlocker(
                kind=(
                    FinalizationBlockerKind.FAILURE
                    if shear_compliant is False
                    else FinalizationBlockerKind.BLOCKED
                ),
                scope=FinalizationScope.DESIGN,
                label="shear verification",
                reason=(
                    "A required shear check did not pass."
                    if shear_compliant is False
                    else (
                        "Shear verification was not requested, or no provided "
                        "stirrup arrangement exists to verify, so the shear "
                        "design is unresolved."
                    )
                ),
            )
        )

    # 3. Transverse reinforcement (tie diameter BG-TRANS-TIE-DIA-001, tie
    #    spacing BG-TRANS-TIE-SPACING-001, and the two seismic tie-spacing
    #    rules BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001 / -HIGH-001) must not
    #    be blocked. These rules are evaluated on the continuous shear domain
    #    when shear design was requested; when the domain is absent the tie
    #    rules were never evaluated and the design is not finalizable. The
    #    seismic rules are included even though they are currently
    #    non-executable: when their registry status is promoted they must gate
    #    finalization without any further change here, and until then their
    #    UNVERIFIED_RULE_BLOCKED outcome fails closed.
    if shear_domain is None:
        blockers.append(
            FinalizationBlocker(
                kind=FinalizationBlockerKind.BLOCKED,
                scope=FinalizationScope.DESIGN,
                label="transverse reinforcement",
                reason=(
                    "The transverse reinforcement rules (tie diameter and tie "
                    "spacing) were never evaluated, because no shear design "
                    "was requested, so their inputs are absent."
                ),
            )
        )
    else:
        transverse_rule_ids = {
            RULE_BG_TRANS_TIE_DIA_001.rule_id,
            RULE_BG_TRANS_TIE_SPACING_001.rule_id,
            RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001.rule_id,
            RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001.rule_id,
        }
        for step in shear_domain.steps:
            if step.rule_id not in transverse_rule_ids:
                continue
            if step.outcome in _BLOCKING_OUTCOMES:
                blockers.append(
                    FinalizationBlocker(
                        # The blocker kind must agree with the reported
                        # per-check status (see the report's
                        # ``finalization.note``): a transverse rule that was
                        # evaluated and FAILED - or whose input was
                        # INVALID_INPUT - has a KNOWN, NEGATIVE engineering
                        # outcome and is a FAILURE, not an unresolved
                        # BLOCKED condition. Only the genuinely unevaluated
                        # outcomes (UNVERIFIED_RULE_BLOCKED,
                        # JURISDICTION_BLOCKED) are BLOCKED. The same
                        # ``_kind_for`` mapping is used for the per-candidate
                        # checks above; hard-coding BLOCKED here reported a
                        # rejected arrangement as "could not be evaluated".
                        kind=_kind_for(step.outcome),
                        scope=FinalizationScope.DESIGN,
                        label="transverse reinforcement",
                        reason=step.message,
                        rule_id=step.rule_id,
                    )
                )

    # 4. Anchorage verification. A computed development length (COMPUTED
    #    outcome on ``ld_check``) is NOT proof of adequate anchorage: the
    #    bars must also develop within the available embedment length.
    #    ``anchorage_verified`` is True only when that comparison has been
    #    made and passed — which, since 2026-10-23, is possible for the ONE
    #    anchorage case whose datum the source defines: Clause 9-11-6-3-3,
    #    with item (ب) in the direction corrected by the official errata
    #    item 20 (``BG-ANCH-SUPPORT-001``). It is None when no comparison was
    #    formed (the required geometric inputs are absent) and False when the
    #    comparison failed. Any non-True value blocks finalization.
    if anchorage_verified is not True:
        if anchorage_verified is False:
            anchorage_blocker_kind = FinalizationBlockerKind.FAILURE
            anchorage_blocker_reason = (
                "The Clause 9-11-6-3-3 support-anchorage comparison was "
                "evaluated and FAILED: the recommended arrangement's required "
                "development length l_d exceeds the available embedment "
                "k*M_n/V_u + l_a, under the caller-declared placement length "
                "and confinement state. The deficit is reported in the "
                "candidate's support-anchorage step. This is a known negative "
                "engineering outcome, not an unresolved condition."
            )
        else:
            anchorage_blocker_kind = FinalizationBlockerKind.BLOCKED
            anchorage_blocker_reason = anchorage_limitation_detail()
        blockers.append(
            FinalizationBlocker(
                kind=anchorage_blocker_kind,
                scope=FinalizationScope.DESIGN,
                label="anchorage verification",
                reason=anchorage_blocker_reason,
                rule_id=RULE_BG_ANCH_SUPPORT_001.rule_id,
            )
        )

    # 5. Check mode is a verification path, not a design path: there is no
    #    recommended candidate and no enumerated design to finalize.
    if is_check_mode:
        blockers.append(
            FinalizationBlocker(
                kind=FinalizationBlockerKind.BLOCKED,
                scope=FinalizationScope.DESIGN,
                label="check mode",
                reason=(
                    "Check mode verifies a caller-supplied layout; there is "
                    "no enumerated design to finalize, so is_finalizable is "
                    "False by construction in this mode."
                ),
            )
        )

    return tuple(blockers)


# ============================================================================
# Immutable input snapshot
# ============================================================================

#: Version of the immutable input-snapshot schema. Bump this only when the
#: *meaning* of a recorded input changes; adding a new recorded input is a
#: minor, additive change. Schema 1.0 is the initial published snapshot.
INPUT_SNAPSHOT_SCHEMA_VERSION = "1.0"

#: Inputs that ``run_design_orchestration`` requires (no default value).
SNAPSHOT_REQUIRED_INPUT_FIELDS: Tuple[str, ...] = (
    "geometry",
    "concrete",
    "rebar",
    "mu_nmm",
)

#: Documented defaults of the optional keyword-only inputs of
#: ``run_design_orchestration``. These are used *only* to label the provenance
#: of a recorded value (``DEFAULT`` vs ``SUPPLIED``); they are never used to
#: substitute a value that the run did not actually receive.
SNAPSHOT_OPTIONAL_INPUT_DEFAULTS: Mapping[str, object] = MappingProxyType(
    {
        "coverage_exposure": ConcreteCoverExposureClass.WEATHER_OR_EARTH_CONTACT,
        "cover_member_class": ConcreteCoverMemberClass.BEAM,
        "cover_reinforcement_type": CoverReinforcementType.LONGITUDINAL,
        "aggregate_size_mm": None,
        "max_excess_ratio": 0.50,
        "min_bars": 2,
        "max_bars": 8,
        "allow_mixed_two_sizes": False,
        "jurisdiction_mode": JurisdictionMode.MABHAS_9_COMPLIANCE,
        "vu_n": None,
        "stirrups": None,
        "provided_tie_diameter_mm": None,
        "provided_spacing_s_mm": None,
        "longitudinal_yield_strength_mpa": None,
        "provided_clear_spacing_mm": None,
        "nu_n": 0.0,
        "has_minimum_shear_reinforcement": True,
        "use_detailed_rho_w_equation": False,
        "rho_w": None,
        "ag_mm2": None,
        # Clause 9-11-6-2-4 (BG-FLEX-EXT-001) inputs. Both default to ``None``:
        # the rule is opt-in, and a missing value is never replaced by a
        # geometric derivation or by a default.
        "flexural_extension_provided_mm": None,
        "flexural_extension_required_development_length_mm": None,
        # Clause 9-11-6-3-3 (BG-ANCH-SUPPORT-001) inputs. All default to
        # ``None``: the comparison is opt-in, and none is ever derived from
        # geometry or replaced by a default.
        "support_anchorage_placement_length_mm": None,
        "support_anchorage_bar_ends_confined": None,
        "support_type": None,
        # Development length inputs (Clause 9-21-3). These default to ``None``
        # so that ``BG-DEV-LENGTH-TENSION-001`` returns
        # ``UNVERIFIED_RULE_BLOCKED`` when not supplied; they are never silently
        # assumed.
        "steel_grade": None,
        "concrete_weight_class": None,
        "coating_class": None,
        "top_bar_placement": None,
    }
)


class InputOrigin(str, Enum):
    """Provenance of an input value recorded in a :class:`DesignInputSnapshot`.

    ``REQUIRED``
        A mandatory argument of ``run_design_orchestration``.
    ``SUPPLIED``
        An optional argument whose value differs from its documented default,
        so it must have been supplied by the caller.
    ``DEFAULT``
        An optional argument whose value equals its documented default. The run
        used the default; a caller that passed the default explicitly is
        indistinguishable from one that omitted it (the Python signature does
        not expose that distinction).
    ``ABSENT``
        An optional argument whose default is ``None`` and no value was
        available to the run.
    """

    REQUIRED = "REQUIRED"
    SUPPLIED = "SUPPLIED"
    DEFAULT = "DEFAULT"
    ABSENT = "ABSENT"


def _copy_geometry(geometry: BeamGeometry) -> BeamGeometry:
    """Return a standalone copy of ``geometry`` for snapshot storage.

    ``BeamGeometry`` and ``RebarGroup`` are frozen dataclasses, so the copy is
    not needed for attribute safety; it exists so that the snapshot does not
    share the caller's object identity (a caller that force-mutates its own
    instance — or replaces its group list — cannot then alter the snapshot).
    It performs no numeric conversion and no calculation.
    """
    return replace(
        geometry,
        tension_rebar_groups=tuple(
            RebarGroup(
                bar_diameter_mm=group.bar_diameter_mm,
                bar_count=group.bar_count,
                layer_index=group.layer_index,
                centroid_from_tension_face_mm=group.centroid_from_tension_face_mm,
            )
            for group in geometry.tension_rebar_groups
        ),
    )


@dataclass(frozen=True)
class DesignInputSnapshot:
    """Immutable, self-contained record of the inputs used by one run.

    The snapshot records *exactly* the values ``run_design_orchestration``
    received for its documented parameters. It deliberately contains no
    derived quantity (``As,design``, candidate geometry, computed clear
    spacing, resolved effective depth, ...): those are outputs of the run and
    are reported separately. It also contains no runtime state, no file paths
    and no caller metadata.

    Values are stored verbatim: no rounding, no unit conversion and no
    default substitution. Absent optional inputs stay ``None``. Composite
    inputs are defensively copied in ``__post_init__`` so the snapshot cannot
    be changed by later mutation of the caller's objects.

    ``input_origins()`` labels each recorded field as ``REQUIRED``,
    ``SUPPLIED``, ``DEFAULT`` or ``ABSENT``; see :class:`InputOrigin`.
    """

    geometry: BeamGeometry
    concrete: ConcreteMaterial
    rebar: RebarMaterial
    mu_nmm: float
    coverage_exposure: ConcreteCoverExposureClass
    cover_member_class: ConcreteCoverMemberClass
    cover_reinforcement_type: CoverReinforcementType
    aggregate_size_mm: Optional[float]
    max_excess_ratio: Optional[float]
    min_bars: int
    max_bars: int
    allow_mixed_two_sizes: bool
    jurisdiction_mode: JurisdictionMode
    vu_n: Optional[float]
    stirrups: Optional[StirrupLayout]
    provided_tie_diameter_mm: Optional[float]
    provided_spacing_s_mm: Optional[float]
    longitudinal_yield_strength_mpa: Optional[float]
    provided_clear_spacing_mm: Optional[float]
    nu_n: float
    has_minimum_shear_reinforcement: bool
    use_detailed_rho_w_equation: bool
    rho_w: Optional[float]
    ag_mm2: Optional[float]
    # Clause 9-11-6-2-4 (BG-FLEX-EXT-001) inputs. Recorded verbatim (mm) and
    # never derived: ``flexural_extension_provided_mm`` is the caller-measured
    # extension of the continued tension bars beyond the point where the cut or
    # bent bars are no longer required to resist flexure, and
    # ``flexural_extension_required_development_length_mm`` is the verified
    # tension development length l_d. Both stay ``None`` when not supplied.
    flexural_extension_provided_mm: Optional[float]
    flexural_extension_required_development_length_mm: Optional[float]
    # Clause 9-11-6-3-3 (BG-ANCH-SUPPORT-001) inputs, recorded verbatim and
    # never derived: ``support_anchorage_placement_length_mm`` is l_a, the
    # placement length from the support axis to the bar end;
    # ``support_anchorage_bar_ends_confined`` is the confinement state that
    # selects item (الف) (k = 1.3) or item (ب) (k = 1.0); and
    # ``support_type`` is the support classification that determines whether
    # the clause applies (SIMPLE) or does not (INTERIOR). All stay ``None``
    # when not supplied, and the comparison is then not formed.
    support_anchorage_placement_length_mm: Optional[float]
    support_anchorage_bar_ends_confined: Optional[bool]
    support_type: Optional[SupportContinuationType]
    # Development-length inputs (Clause 9-21-3). All default to ``None``;
    # ``BG-DEV-LENGTH-TENSION-001`` returns
    # ``UNVERIFIED_RULE_BLOCKED`` when any required input is absent. They are
    # never silently assumed.
    steel_grade: Optional[SteelGradeClass]
    concrete_weight_class: Optional[ConcreteWeightClass]
    coating_class: Optional[BarCoatingClass]
    top_bar_placement: Optional[bool]
    schema_version: str = INPUT_SNAPSHOT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        # Defensive copies of the composite inputs. Frozen dataclasses cannot be
        # mutated through attribute assignment, and this removes the shared
        # object identity as well, so a caller that force-mutates its own
        # instance cannot reach into the snapshot.
        object.__setattr__(self, "geometry", _copy_geometry(self.geometry))
        object.__setattr__(self, "concrete", replace(self.concrete))
        object.__setattr__(self, "rebar", replace(self.rebar))
        if self.stirrups is not None:
            object.__setattr__(self, "stirrups", replace(self.stirrups))

    def input_origin(self, field_name: str) -> InputOrigin:
        """Return the :class:`InputOrigin` of one recorded input field."""
        if field_name in SNAPSHOT_REQUIRED_INPUT_FIELDS:
            return InputOrigin.REQUIRED
        if field_name not in SNAPSHOT_OPTIONAL_INPUT_DEFAULTS:
            raise KeyError(f"{field_name!r} is not a recorded input field")
        value = getattr(self, field_name)
        if value is None:
            return InputOrigin.ABSENT
        if value == SNAPSHOT_OPTIONAL_INPUT_DEFAULTS[field_name]:
            return InputOrigin.DEFAULT
        return InputOrigin.SUPPLIED

    def input_origins(self) -> Mapping[str, InputOrigin]:
        """Return ``field_name -> InputOrigin`` in a deterministic order.

        Required fields come first in declaration order, then the optional
        fields in their documented order.
        """
        origins: Dict[str, InputOrigin] = {
            name: InputOrigin.REQUIRED for name in SNAPSHOT_REQUIRED_INPUT_FIELDS
        }
        for name in SNAPSHOT_OPTIONAL_INPUT_DEFAULTS:
            origins[name] = self.input_origin(name)
        return MappingProxyType(origins)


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
          compliance is reported separately via shear_compliant. It also does
          NOT incorporate the rectangular-tie unrestrained-bar spacing check
          (BG-TRANS-RECT-TIE-001) or the development-length check
          (BG-DEV-LENGTH-TENSION-001): a candidate in this set may still fail
          one of those checks, and its outcome is recorded on the corresponding
          CandidateComplianceResult field.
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

          Semantic boundaries:
          * ``shear_compliant is True`` is the **only** explicit affirmative
            verdict. It means every applicable verified shear step passed.
          * ``shear_compliant is False`` means at least one required step
            failed or was rejected as invalid input.
          * ``shear_compliant is None`` means the shear design path could not
            be evaluated (no shear request, no stirrups supplied, or
            REVIEW_REQUIRED). Consumers must treat None as *not approved*,
            not as "pending approval".

          Calling-code contract: use ``is True`` / ``is False`` / ``is None``
          comparisons. **Never** use ``is not False`` as a proxy for approval —
          that expression is true for both True and None, and would silently
          approve a design whose shear compliance was never verified.
      - provided_stirrups: the caller-provided (or default) transverse
          reinforcement geometry that the shear checks were evaluated against;
          None when no transverse reinforcement was supplied. When the optional
          stirrup proposal selected a layout, that selected layout is reported
          here (and in ``stirrup_selection``).
      - stirrup_selection: the optional deterministic proposal over the
          caller-supplied ``stirrup_candidates`` (status, selected layout,
          per-candidate acceptance/rejection and the ranking rule). None when
          no candidates were supplied, in check mode, or when a manual layout
          made the proposal unnecessary. A selection is a proposal only; it
          does not make the design finalizable.
      - effective_provided_tie_diameter_mm / effective_provided_spacing_s_mm:
          the tie inputs actually forwarded to BG-TRANS-TIE-DIA-001 and
          BG-TRANS-TIE-SPACING-001 after P0 propagation from the supplied or
          selected stirrup layout. They differ from the values in ``inputs``
          (which keep the caller's originals, including ``None``) exactly when
          propagation occurred, so caller input and effective input stay
          distinguishable.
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
      - flexural_extension_step: beam-level Clause 9-11-6-2-4 verification
          (BG-FLEX-EXT-001) when the caller supplied the measured continued-bar
          extension and the required development length l_d. None when neither
          input was supplied. A PASS covers that clause only: it does not
          verify anchorage at a support face and does not make the design
          finalizable.
      - anchorage_verified: anchorage verification status for the
          recommended candidate. None when no anchorage check was attempted
          (the required geometric inputs for available embedment length are
          absent); True only when the computed development length has been
          verified to develop within the available embedment length; False
          when the comparison failed or the available embedment could not be
          resolved. A COMPUTED development length alone is NOT proof of
          adequate anchorage — the comparison against available embedment is
          the gating step. ``is_finalizable`` is False whenever
          ``anchorage_verified`` is not True.
      - is_check_mode: True when the caller supplied tension_rebar_groups and
          the orchestration verified the supplied as-installed layout. In
          check mode the per-candidate trace steps (spacing, cover, capacity,
          rect_tie, development length) all evaluate the caller's layout, and
          ``candidates`` / ``results`` each contain the single carrier that
          mirrors that layout, so every result names the arrangement that was
          actually verified. The catalog enumeration is provenance only: it
          produced ``as_design_mm2`` and a list of design proposals, but a
          proposal was never built and is never evaluated or attached to a
          check result. ``compliant_candidates`` is intentionally empty in
          check mode: no catalog candidate is advertised as a compliant result
          for the supplied layout. Consumers should read the trace outcomes on
          ``results`` to obtain the check verdict.
      - check_verdict: overall check-mode verdict. None in Design Mode.
          In check mode, True only when every applicable mandatory check has a
          successful terminal outcome (PASS or EXEMPT). False when any
          mandatory check fails (FAIL, INVALID_INPUT), cannot be verified
          (UNVERIFIED_RULE_BLOCKED, JURISDICTION_BLOCKED), or remains
          unresolved. A mandatory check that is NOT_APPLICABLE is treated as
          satisfied and does not lower the verdict. The mandatory checks are:
          longitudinal clear spacing (BG-DETAIL-LONG-SPACING-001), concrete
          cover (BG-DETAIL-COVER-001), flexural capacity
          (BG-FLEX-RECT-SINGLY-001), rectangular-tie unrestrained-bar spacing
          (BG-TRANS-RECT-TIE-001), and development length
          (BG-DEV-LENGTH-TENSION-001). Applicable shear checks
          (BG-SHEAR-PHI-001 … BG-SHEAR-SPACING-001) are folded in via
          ``shear_compliant`` when shear design was requested.
      - check_verdict_reason: short text naming the first mandatory check
          whose outcome is not a successful terminal outcome, when
          ``check_verdict`` is False. None when ``check_verdict`` is True or
          None. A boolean alone cannot distinguish a failed check from an
          incomplete one, so this field carries the distinction.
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
    # Deterministic proposal over the caller-supplied ``stirrup_candidates``
    # (design mode only). None when no candidates were supplied, in check mode,
    # or when a manual ``stirrups`` layout made the proposal unnecessary. The
    # selected layout, when present, is the same layout reported in
    # ``provided_stirrups`` and used by the shear/transverse checks.
    stirrup_selection: Optional["StirrupSelectionResult"] = None
    # Effective tie inputs actually used by the transverse-reinforcement
    # checks, after P0 propagation from a supplied/selected stirrup layout and
    # after any explicit caller override. The ``inputs`` snapshot keeps the
    # original caller-supplied values, so the two remain distinguishable.
    effective_provided_tie_diameter_mm: Optional[float] = None
    effective_provided_spacing_s_mm: Optional[float] = None
    shear_steps: Tuple[CalculationTraceStep, ...] = field(default_factory=tuple)
    shear_diagnostics: Tuple[EngineeringDiagnostic, ...] = field(default_factory=tuple)
    is_shear_design_requested: bool = False
    shear_domain: Optional["ContinuousShearDesignDomain"] = None
    ld_steps: Tuple[CalculationTraceStep, ...] = field(default_factory=tuple)
    # Clause 9-11-6-2-4 (BG-FLEX-EXT-001) beam-level verification step. None
    # when neither extension input was supplied (the rule is opt-in and is not
    # part of DEFAULT_MABHAS9_CHECK_RULES). When at least one input is supplied
    # the verified evaluator runs and this field carries its trace step: PASS
    # when the provided extension is at least l_d, FAIL with the deficit when it
    # is shorter, INVALID_INPUT when a value is missing or malformed, or a
    # gatekeeper outcome when the rule is not executable under the active
    # jurisdiction.
    #
    # This step is reported separately and is deliberately NOT folded into
    # ``is_finalizable``: a PASS covers Clause 9-11-6-2-4 only and says nothing
    # about anchorage at a support face (Clause 9-11-6-3-3 remains unresolved),
    # so it must never be read as anchorage verification or as a complete
    # design certificate.
    flexural_extension_step: Optional[CalculationTraceStep] = None
    # Anchorage verification status. None when no anchorage check was
    # attempted; True only when the recommended candidate's tension bars
    # have been verified to develop within the available embedment length.
    # False when the computed development length exceeds the available
    # embedment, or when the available embedment could not be resolved
    # because the required geometric inputs are absent. A COMPUTED
    # development length alone is NOT proof of adequate anchorage — the
    # comparison against available embedment is the gating step.
    anchorage_verified: Optional[bool] = None
    # Check-mode flag: True when the caller supplied tension_rebar_groups and
    # the orchestration verified the supplied as-installed layout rather than
    # enumerating catalog candidates. In check mode, compliant_candidates is
    # intentionally empty: the caller's layout is verified by the per-candidate
    # trace steps (spacing, cover, capacity, rect_tie, development length), not
    # by catalog enumeration, so no catalog candidate is advertised as a
    # compliant result for the supplied layout.
    is_check_mode: bool = False
    # Overall check-mode verdict (check mode only). None in Design Mode.
    # True only when every applicable mandatory check has a successful
    # terminal outcome. False when any mandatory check fails (FAIL,
    # INVALID_INPUT), cannot be verified (UNVERIFIED_RULE_BLOCKED,
    # JURISDICTION_BLOCKED), or remains unresolved. A boolean alone cannot
    # distinguish a failed check from an incomplete one, so
    # ``check_verdict_reason`` records the first blocking check.
    check_verdict: Optional[bool] = None
    check_verdict_reason: Optional[str] = None
    # Recommended candidate selection (design mode only). None when no
    # candidate is eligible for recommendation (e.g. no candidate passes the
    # mandatory checks, or every compliant candidate is withheld because the
    # model cannot verify it). This field implements the approved project
    # rule BG-PROJ-SEL-001 (docs/OPTIMIZATION_SPEC.md): a deterministic
    # lexicographic ranking of the arrangements that pass every applicable
    # mandatory check. It does NOT invent a Mabhas 9 requirement; it is a
    # project-level software-design preference and a convenience for callers
    # who need a single "next step" candidate to present to a designer.
    recommended_candidate: Optional[RebarCatalogCandidate] = None
    # Inspectable record of how ``recommended_candidate`` was chosen: the
    # objective that was applied, the size of the candidate space, the
    # winner's characteristics and the runner-up it was preferred over.
    # None when there is no recommendation (check mode, or no compliant
    # candidate). This is a reporting record only: it introduces no
    # engineering rule and never changes a verdict.
    selection_rationale: Optional[CandidateSelectionRationale] = None
    # Finalization signal: True ONLY when the orchestration has produced a
    # complete, verified beam design from existing evidence — not when a
    # partial or incomplete result is merely non-empty.
    #
    # This is deliberately NOT derived from ``is_compliant`` or from a
    # non-empty ``compliant_candidates`` tuple. Those reflect flexural
    # detailing + capacity only; a candidate can be "compliant" while shear,
    # development length, or transverse reinforcement remain unverified.
    #
    # ``is_finalizable`` is False whenever any GATING blocker exists: a
    # required design check that is BLOCKED, FAIL, SKIPPED, or not
    # evaluated — with the 2026-11-27 policy exception that a known
    # FAILURE belonging only to a rejected enumerated candidate (an
    # ENUMERATION-scope blocker) is reported but does not gate on its own.
    # It is computed solely from existing trace outcomes and the explicit
    # ``shear_compliant`` verdict — no new engineering rule is introduced
    # or inferred.
    #
    # Ambiguous cases: where the trace does not reliably distinguish a
    # required check from an optional one, ``is_finalizable`` stays False.
    # The current known ambiguity is transverse reinforcement (tie diameter
    # BG-TRANS-TIE-DIA-001 and tie spacing BG-TRANS-TIE-SPACING-001): these
    # are folded into ``shear_compliant`` only for seismic frames, so a
    # non-seismic design can have ``shear_compliant is True`` while both tie
    # rules remain BLOCKED. Such a design is NOT finalizable.
    is_finalizable: bool = False
    # The machine-readable record of every condition the finalization gate
    # reports: one record per condition, each with its kind (FAILURE = a
    # mandatory check was evaluated and failed; BLOCKED = the check could
    # not be evaluated to a verdict), its scope (DESIGN = the recommended
    # arrangement and the beam-level checks; ENUMERATION = a candidate that
    # the search rejected) and the rule or input that produced it. The
    # boolean is derived from this list through
    # ``_blocker_gates_finalization`` (since the 2026-11-27 policy change a
    # known ENUMERATION-scope FAILURE is reported without gating on its
    # own), so the two can never disagree. The list is complete even when
    # the design IS finalizable: non-gating blockers of rejected candidates
    # stay reported. Empty only when the gate found nothing at all.
    finalization_blockers: Tuple[FinalizationBlocker, ...] = ()
    # Immutable snapshot of the inputs that produced this result. Populated by
    # ``run_design_orchestration`` on every return path (including the early
    # "design could not proceed" returns), so a failed run is as reproducible
    # as a successful one. ``None`` for results constructed manually or
    # produced before the snapshot existed: consumers must read ``None`` as
    # "inputs unavailable", never as "the run had no inputs".
    inputs: Optional[DesignInputSnapshot] = None


# ============================================================================
# Helper: build geometry for a candidate
# ============================================================================


def _compute_clear_horizontal_spacing_mm(
    bw_mm: float,
    clear_cover_mm: Optional[float],
    stirrup_diameter_mm: Optional[float],
    groups: Tuple[RebarGroup, ...],
) -> Optional[float]:
    """Compute the clear horizontal spacing of a single-layer bar arrangement.

    **Modelled arrangement.** A single row of bars in one horizontal layer.
    The outermost bars sit against the stirrups, so the clear space between
    the inner faces of the stirrups is

        A = bw - 2 * (clear_cover + stirrup_diameter)

    and the ``n - 1`` clear gaps between adjacent bars are equal, giving

        gap = (A - sum(n_i * d_b,i)) / (n - 1).

    The derivation uses the **actual** bar widths ``sum(n_i * d_b,i)``, so it
    is EXACT for the modelled arrangement for any mix of diameters. For a
    uniform-diameter layout ``sum(n_i * d_b,i) = n * d_b`` and the expression
    is identical to the single-diameter derivation, so no uniform layout
    changes.

    (Before 2026-10-21 the derivation used the widest bar for every bar,
    which was a conservative approximation for a mixed layout: it reported
    the gap of a hypothetical all-widest-bar layout rather than the gap of the
    layout actually being checked. The exact derivation replaces it.)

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

    bar_width_sum = sum(g.bar_count * g.bar_diameter_mm for g in groups)
    numerator = bw_mm - 2.0 * clear_cover_mm - 2.0 * stirrup_diameter_mm - bar_width_sum
    if numerator <= 0.0:
        return 0.0
    return numerator / (n_bars - 1)


# --- BG-TRANS-RECT-TIE-001 (Clause 9-21-6-2-4-ب, PDF p. 467 / Printed p. 447) ---
# Helper: compute the governing clear spacing of the most distant unrestrained
# longitudinal bar to the nearest restrained longitudinal bar in a uniform
# single-layer arrangement.
#
# Restrained bars are the corner bars (positions 0 and n-1) held by the 135-degree
# tie bend per sub-clause (الف). Interior bars (positions 1..n-2) are unrestrained.
# For uniform surface-to-surface clear gap `g`, the bar farthest from any restrained
# bar is at position floor((n-1)/2), which is floor((n-1)/2) * g clear spacing
# from position 0.
#
# With n <= 2, every bar is a corner bar — all are restrained by tie bends — so
# the rule has no subject (NOT_APPLICABLE).
def _compute_unrestrained_bar_clear_spacing_mm(
    gap_mm: Optional[float],
    n_bars: int,
) -> Optional[float]:
    """Compute the governing unrestrained-to-restrained clear spacing for BG-TRANS-RECT-TIE-001.

    Returns None when the rule is NOT_APPLICABLE (n_bars <= 2: all bars are
    corner-restrained by the rectangular tie bend, so there is no unrestrained
    bar to check). Returns the governing clear spacing for n_bars >= 3.
    """
    if n_bars <= 2:
        return None
    if gap_mm is None:
        return None
    multiplier = math.floor((n_bars - 1) / 2)
    return multiplier * gap_mm


def _evaluate_rect_tie_unrestrained_bar_spacing(
    *,
    bw_mm: float,
    clear_cover_mm: Optional[float],
    stirrup_diameter_mm: Optional[float],
    candidate_groups: Tuple[RebarGroup, ...],
    is_bundled: Optional[bool],
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
) -> CalculationTraceStep:
    """Evaluate BG-TRANS-RECT-TIE-001 for a single-layer candidate arrangement.

    Deterministic contract:
    - n_bars <= 2 → NOT_APPLICABLE (all bars corner-restrained by tie bends;
      no unrestrained bar exists).
    - Multi-layer arrangements (any group with layer_index != 1) →
      UNVERIFIED_RULE_BLOCKED (the single-layer derivation does not model
      vertical bar-to-bar restraint).
    - Bundled bars → UNVERIFIED_RULE_BLOCKED (equivalent diameter not yet
      integrated into the spacing derivation).
    - Missing cover or stirrup diameter → UNVERIFIED_RULE_BLOCKED
      (geometry insufficient; never inferred).
    - Otherwise → compute gap via _compute_clear_horizontal_spacing_mm,
      then floor((n-1)/2) * gap, and pass to the verified evaluator.
    """
    rule = RULE_BG_TRANS_RECT_TIE_001
    n_bars = sum(g.bar_count for g in candidate_groups)

    # n <= 2: every bar is a corner bar, restrained by the 135-degree tie bend.
    # No unrestrained bar exists → the rule does not apply.
    if n_bars <= 2:
        raw_inputs: Dict[str, ScalarInputValue] = {
            "n_bars": n_bars,
            "unrestrained_bar_clear_spacing_mm": None,
        }
        return CalculationTraceStep.from_rule(
            rule,
            normalized_inputs=raw_inputs,
            intermediate_values={"bar_count": float(n_bars)},
            final_result=None,
            unit="mm",
            outcome=EvaluationOutcome.NOT_APPLICABLE,
            diagnostics=(),
            message=(
                "NOT_APPLICABLE: with n <= 2 longitudinal bars, every bar is a "
                "corner bar restrained by the rectangular tie bend (sub-clause "
                "(الف)); no unrestrained longitudinal bar exists to check "
                "(sub-clause (ب))."
            ),
        )

    # Multi-layer: the single-layer derivation does not model vertical
    # bar-to-bar restraint.
    has_multiple_layers = any(
        g.layer_index != 1 for g in candidate_groups
    )
    if has_multiple_layers:
        raw_inputs_multi = {
            "n_bars": n_bars,
            "unrestrained_bar_clear_spacing_mm": None,
        }
        return CalculationTraceStep.from_rule(
            rule,
            normalized_inputs=raw_inputs_multi,
            intermediate_values={"bar_count": float(n_bars)},
            final_result=None,
            unit="mm",
            outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
            diagnostics=(
                EngineeringDiagnostic(
                    code="UNSUPPORTED_CONFIGURATION",
                    severity=DiagnosticSeverity.BLOCK,
                    message=(
                        "Multi-layer longitudinal bar arrangements are not "
                        "supported for BG-TRANS-RECT-TIE-001: the governing "
                        "unrestrained-bar spacing derivation assumes a single "
                        "horizontal layer. Multi-layer layouts require "
                        "layer-by-layer analysis."
                    ),
                    rule_id=rule.rule_id,
                    field_name="tension_rebar_groups",
                ),
            ),
            message=(
                "UNVERIFIED_RULE_BLOCKED: multi-layer bar arrangement "
                "is not supported for the single-layer unrestrained-bar spacing "
                "derivation."
            ),
        )

    # Bundled bars: spacing check uses equivalent diameter (BG-DETAIL-BUNDLE-006),
    # not yet integrated.
    if is_bundled is True:
        raw_inputs_bundle = {
            "n_bars": n_bars,
            "is_bundled": is_bundled,
            "unrestrained_bar_clear_spacing_mm": None,
        }
        return CalculationTraceStep.from_rule(
            rule,
            normalized_inputs=raw_inputs_bundle,
            intermediate_values={"bar_count": float(n_bars)},
            final_result=None,
            unit="mm",
            outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
            diagnostics=(
                EngineeringDiagnostic(
                    code="UNVERIFIED_BUNDLE_RULE",
                    severity=DiagnosticSeverity.BLOCK,
                    message=(
                        "BG-TRANS-RECT-TIE-001 is blocked for bundled bars: "
                        "the equivalent bar diameter of Clause 9-21-5-6 is "
                        "VERIFIED as BG-DETAIL-BUNDLE-006, but integrating it "
                        "into the unrestrained-bar spacing derivation is a "
                        "separate, not yet implemented integration stage."
                    ),
                    rule_id=rule.rule_id,
                    field_name="is_bundled",
                ),
            ),
            message=(
                "UNVERIFIED_RULE_BLOCKED: bundled-bar equivalent diameter "
                "integration not yet implemented."
            ),
        )

    # Compute surface-to-surface clear gap.
    gap_mm = _compute_clear_horizontal_spacing_mm(
        bw_mm=bw_mm,
        clear_cover_mm=clear_cover_mm,
        stirrup_diameter_mm=stirrup_diameter_mm,
        groups=candidate_groups,
    )

    # Missing geometry → BLOCKED.
    if gap_mm is None:
        raw_inputs_missing = {
            "n_bars": n_bars,
            "clear_cover_mm": clear_cover_mm,
            "stirrup_diameter_mm": stirrup_diameter_mm,
            "unrestrained_bar_clear_spacing_mm": None,
        }
        return CalculationTraceStep.from_rule(
            rule,
            normalized_inputs=raw_inputs_missing,
            intermediate_values={"bar_count": float(n_bars)},
            final_result=None,
            unit="mm",
            outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
            diagnostics=(
                EngineeringDiagnostic(
                    code="MISSING_UNRESTRAINED_BAR_CLEAR_SPACING",
                    severity=DiagnosticSeverity.BLOCK,
                    message=(
                        "The clear spacing of the laterally-unrestrained "
                        "longitudinal bar to the nearest restrained longitudinal "
                        "bar is required for the Clause 9-21-6-2-4-ب check; it "
                        "is never assumed. Missing geometry (clear_cover_mm, "
                        "stirrup_diameter_mm, or bar count) -> BLOCKED."
                    ),
                    rule_id=rule.rule_id,
                    field_name="unrestrained_bar_clear_spacing_mm",
                ),
            ),
            message=(
                "UNVERIFIED_RULE_BLOCKED: insufficient geometry to compute "
                "unrestrained-bar clear spacing."
            ),
        )

    # Compute governing spacing: floor((n-1)/2) * gap.
    governing_spacing = _compute_unrestrained_bar_clear_spacing_mm(
        gap_mm=gap_mm,
        n_bars=n_bars,
    )
    # governing_spacing is guaranteed non-None here since n_bars > 2 and gap_mm
    # is not None.
    assert governing_spacing is not None, (
        "Logic error: governing_spacing should be non-None for n > 2 "
        "with valid gap"
    )

    raw_inputs_eval: Dict[str, ScalarInputValue] = {
        "n_bars": n_bars,
        "clear_cover_mm": clear_cover_mm,
        "stirrup_diameter_mm": stirrup_diameter_mm,
        "clear_spacing_gap_mm": gap_mm,
        "governing_clear_spacing_mm": governing_spacing,
        "unrestrained_bar_clear_spacing_mm": governing_spacing,
    }
    intermediates: Dict[str, float] = {
        "bar_count": float(n_bars),
        "gap_mm": gap_mm,
        "governing_multiplier": float(
            math.floor((n_bars - 1) / 2)
        ),
        "governing_clear_spacing_mm": governing_spacing,
    }

    # Delegate to the verified evaluator for the actual 150 mm check.
    step = evaluate_rect_tie_unrestrained_spacing(
        unrestrained_bar_clear_spacing_mm=governing_spacing,
        jurisdiction_mode=jurisdiction_mode,
    )
    # Rebuild the step with orchestration-enriched inputs/intermediates.
    return CalculationTraceStep.from_rule(
        rule,
        normalized_inputs=raw_inputs_eval,
        intermediate_values=intermediates,
        final_result=step.final_result,
        unit="mm",
        outcome=step.outcome,
        diagnostics=step.diagnostics,
        message=step.message,
    )


def _make_candidate_geometry(
    base_geometry: BeamGeometry,
    candidate: RebarCatalogCandidate,
    *,
    fallback_stirrup_diameter_mm: Optional[float] = None,
) -> BeamGeometry:
    """Return a new BeamGeometry with tension_rebar_groups populated for checking.

    In **design mode** (no caller tension_rebar_groups), the effective depth is
    derived from the candidate's actual bar geometry rather than blindly
    reusing the base geometry's explicit d_effective_mm.  This prevents a
    systematic error where a candidate with a different bar diameter would
    be capacity-checked against an effective depth that does not match its
    own physical layout (e.g. 2Φ36 with d=435 mm when its true centroid
    implies d=432 mm, producing a non-conservative capacity overestimate).

    In **check mode** (caller tension_rebar_groups populated), the explicit
    d_effective_mm is preserved because the caller's layout is verified
    directly and its depth is authoritative.

    If ``base_geometry.stirrup_diameter_mm`` is None, falls back to
    ``fallback_stirrup_diameter_mm`` (typically the caller-supplied
    ``provided_tie_diameter_mm``) so that ``resolve_effective_depth`` can
    derive depth from the rebar groups without failing on a missing stirrup
    diameter.
    """
    # In **check mode** (caller tension_rebar_groups populated), the caller's
    # own layout is verified directly and its depth is authoritative, so the
    # derived geometry is identical to the base geometry.
    if base_geometry.tension_rebar_groups:
        return replace(
            base_geometry,
            d_effective_mm=base_geometry.d_effective_mm,
        )

    # In **design mode** (no caller tension_rebar_groups), populate the
    # candidate's own bar groups and force d_effective_mm=None so that the
    # capacity evaluator derives the effective depth from this candidate's
    # actual bar geometry rather than blindly reusing the caller's assumed
    # depth. This prevents a systematic error where a candidate with a
    # different bar diameter would be capacity-checked against an effective
    # depth that does not match its own physical layout (e.g. 2Phi36 with
    # d=435 mm when its true centroid implies d=432 mm, producing a
    # non-conservative capacity overestimate).
    #
    # ``dataclasses.replace`` is used so that every unrelated base-geometry
    # field is preserved by construction rather than enumerated by hand.
    # This is load-bearing: the continuous shear domain and the seismic
    # tie-spacing routing read geometry.seismic_frame_type, geometry.is_bundled,
    # and geometry.top_bar_placement, and an earlier hand-rolled constructor
    # silently dropped them.
    groups = tuple(
        RebarGroup(
            bar_diameter_mm=g.bar_diameter_mm,
            bar_count=g.bar_count,
            layer_index=1,
        )
        for g in candidate.groups
    )
    # Resolve stirrup diameter: prefer the base geometry's value, fall back to
    # the explicitly-supplied default (typically provided_tie_diameter_mm).
    # This is required because design-mode candidate evaluation forces
    # d_effective_mm=None and relies on resolve_effective_depth deriving depth
    # from clear_cover + stirrup_diameter + bar groups; without a stirrup
    # diameter that derivation fails even though the auto-proposer will later
    # select one.
    effective_stirrup_d = (
        base_geometry.stirrup_diameter_mm
        if base_geometry.stirrup_diameter_mm is not None
        else fallback_stirrup_diameter_mm
    )
    return replace(
        base_geometry,
        tension_rebar_groups=groups,
        d_effective_mm=None,
        stirrup_diameter_mm=effective_stirrup_d,
    )


#: Maximum number of withheld (non-recommendable) candidate labels that the
#: selection rationale reports. The count is always reported in full; only the
#: label list is truncated, so that a report never grows without bound when a
#: caller opts into a mixed-diameter enumeration.
_MAX_REPORTED_WITHHELD_LABELS = 8


#: Bar-count ceiling used when probing whether the enumeration bounds hid
#: arrangements. It is a *probe* value, not a selection rule: it only has to
#: be large enough for the probe to detect a binding bound.
_ENUMERATION_PROBE_MAX_BARS: int = 24


def _bounded_search_sensitivity(
    *,
    target_area_mm2: float,
    min_bars: int,
    max_bars: int,
    allow_mixed_two_sizes: bool,
    max_excess_ratio: Optional[float],
    recommended_area_mm2: float,
    bounded_labels: Sequence[str],
) -> Tuple[int, Optional[float], Tuple[str, ...], int]:
    """Quantify what the search bounds may have hidden from the ranking.

    The bar-count bound is not only a performance limit: it is also a
    *congestion limit* on the recommended layout, and it truncates the
    policy's primary criterion (minimum excess steel area) in a systematic
    direction, because a given area can be hit more precisely with more,
    smaller bars. The approved policy therefore ranks only the arrangements
    that were searched, and the report must say so with numbers rather than
    with a caveat.

    This probe re-enumerates the same target area with the bar-count bound
    relaxed (the excess-area bound is NOT relaxed: it can only admit
    arrangements with MORE steel, which the minimum-excess criterion can
    never prefer) and reports:

    * how many arrangements outside the searched bounds provide LESS steel
      than the recommended arrangement - i.e. how many the bound may have
      hidden from the policy's primary criterion;
    * the smallest steel area among them;
    * a few examples, with their areas;
    * the probe's own bar-count limit, so that the number is never read as
      an exhaustive count.

    Arrangements that the original bounded enumeration already contained are
    never reported as hidden: they were evaluated in the main search and, if
    they did not win, rejected. ``bounded_labels`` is the label set of that
    original enumeration (the same exclusion pattern that
    ``_bounded_enumeration_report`` uses), so the count and the examples
    contain only arrangements the bar-count bound genuinely excluded from
    the search.

    The hidden arrangements are **not evaluated** against the other
    mandatory checks: the probe is a disclosure, not a second design pass.
    The count therefore says how many arrangements the bound excluded from
    the search, not how many of them are feasible.
    """
    probe_max_bars = max(max_bars * 2, _ENUMERATION_PROBE_MAX_BARS)
    if probe_max_bars == max_bars:
        # The bound is already at (or above) the probe limit: nothing can be
        # relaxed, so nothing can be hidden by the bar-count bound.
        return (0, None, (), probe_max_bars)
    relaxed = enumerate_rebar_candidates(
        target_area_mm2=target_area_mm2,
        min_bars=min_bars,
        max_bars=probe_max_bars,
        allow_mixed_two_sizes=allow_mixed_two_sizes,
        max_excess_ratio=max_excess_ratio,
    )
    bounded = set(bounded_labels)
    hidden = [
        candidate
        for candidate in relaxed
        if candidate.total_area_mm2 < recommended_area_mm2
        and candidate.label not in bounded
    ]
    if not hidden:
        return (0, None, (), probe_max_bars)
    lowest_area = min(candidate.total_area_mm2 for candidate in hidden)
    examples = tuple(
        candidate.label
        for candidate in sorted(hidden, key=lambda c: c.total_area_mm2)[
            :_MAX_REPORTED_WITHHELD_LABELS
        ]
    )
    return (len(hidden), lowest_area, examples, probe_max_bars)


def _bounded_enumeration_report(
    *,
    target_area_mm2: float,
    min_bars: int,
    max_bars: int,
    allow_mixed_two_sizes: bool,
    max_excess_ratio: Optional[float],
    bounded_labels: Sequence[str],
) -> Optional[EngineeringDiagnostic]:
    """Report arrangements that the enumeration bounds excluded.

    The catalog enumeration is bounded by ``max_bars`` and
    ``max_excess_ratio``. Those are **search bounds**, not engineering
    constraints: no Mabhas 9 clause limits the number of longitudinal bars in
    a layer to eight, and none caps the excess steel at fifty per cent. A
    bounded search that finds nothing must therefore not be reported as
    "no arrangement exists" — the engine must state that arrangements beyond
    the bounds were not evaluated.

    The probe re-enumerates twice, relaxing one bound at a time, so that the
    diagnostic can name *which* bound was binding. It returns ``None`` when
    neither bound excluded anything, i.e. when the search was exhaustive for
    the given target.
    """
    bounded = set(bounded_labels)

    relaxed_bars = enumerate_rebar_candidates(
        target_area_mm2=target_area_mm2,
        min_bars=min_bars,
        max_bars=max(max_bars * 2, _ENUMERATION_PROBE_MAX_BARS),
        allow_mixed_two_sizes=allow_mixed_two_sizes,
        max_excess_ratio=max_excess_ratio,
    )
    hidden_by_bar_count = [
        c.label for c in relaxed_bars if c.label not in bounded
    ]

    hidden_by_excess_ratio: List[str] = []
    if max_excess_ratio is not None:
        relaxed_area = enumerate_rebar_candidates(
            target_area_mm2=target_area_mm2,
            min_bars=min_bars,
            max_bars=max_bars,
            allow_mixed_two_sizes=allow_mixed_two_sizes,
            max_excess_ratio=None,
        )
        hidden_by_excess_ratio = [
            c.label for c in relaxed_area if c.label not in bounded
        ]

    if not hidden_by_bar_count and not hidden_by_excess_ratio:
        return None

    parts: List[str] = []
    if hidden_by_bar_count:
        parts.append(
            f"max_bars={max_bars} (bar-count search bound) excluded "
            f"{len(hidden_by_bar_count)} arrangement(s) that were NOT "
            f"evaluated, e.g. {', '.join(hidden_by_bar_count[:4])}"
        )
    if hidden_by_excess_ratio:
        parts.append(
            f"max_excess_ratio={max_excess_ratio} (excess-area search bound) "
            f"excluded {len(hidden_by_excess_ratio)} arrangement(s) that were "
            f"NOT evaluated, e.g. {', '.join(hidden_by_excess_ratio[:4])}"
        )
    # The actual bounds of this search are stated in full, so that a reader
    # can tell exactly how wide the searched space was. The search is ALWAYS
    # bounded: the bar-diameter list and the bar-count range alone make it
    # finite, so the result is never presented as an exhaustive search of
    # "all possible arrangements".
    max_area = (
        target_area_mm2 * (1.0 + max_excess_ratio)
        if max_excess_ratio is not None
        else None
    )
    area_window = (
        f"{target_area_mm2:.2f} to {max_area:.2f} mm2"
        if max_area is not None
        else f">= {target_area_mm2:.2f} mm2 (no upper bound)"
    )
    return EngineeringDiagnostic(
        code="CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE",
        severity=DiagnosticSeverity.BLOCK,
        message=(
            "No compliant reinforcement arrangement was found, but the "
            "candidate search was BOUNDED, so this is not an exhaustive "
            "result: " + "; ".join(parts) + ". The bounds are documented "
            "search limits, not Mabhas 9 engineering constraints. Arrangements "
            "beyond them were not checked, so a compliant arrangement may "
            "exist outside the searched space. Relax max_bars / "
            "max_excess_ratio (or supply the geometry for a wider beam) and "
            "re-run. Search bounds actually used for this run: "
            f"min_bars={min_bars}, max_bars={max_bars}, "
            f"max_excess_ratio={max_excess_ratio}, "
            f"allow_mixed_two_sizes={allow_mixed_two_sizes}, "
            f"bar diameters={STANDARD_REBAR_DIAMETERS_MM[0]}.."
            f"{STANDARD_REBAR_DIAMETERS_MM[-1]} mm "
            f"(13 Iranian standard diameters), required-area window "
            f"{area_window}."
        ),
        rule_id=RULE_BG_DETAIL_LONG_SPACING_001.rule_id,
        field_name="max_bars",
    )


#: Maximum number of withheld (non-recommendable) candidate labels that the
#: selection rationale reports. The count is always reported in full; only the
#: label list is truncated, so that a report never grows without bound when a
#: caller opts into a mixed-diameter enumeration.
_MAX_REPORTED_WITHHELD_LABELS = 8


def _candidate_capacity_metrics(
    result: CandidateComplianceResult,
    *,
    mu_nmm: float,
) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Return the candidate-specific ``(d, phi*Mn, margin)`` of a candidate.

    The values are read from the candidate's OWN capacity trace step, i.e.
    from the forward verification that was performed at the candidate's own
    effective depth with the candidate's own provided steel area. They are
    never re-derived from the caller's design depth or from As,design.

    Returns ``(None, None, None)`` when the capacity check did not produce a
    resistance (the candidate then failed the check and is not ranked).
    """
    intermediates = result.capacity_check.intermediate_values
    d_mm = intermediates.get("d_effective_mm")
    phi_mn_nmm = intermediates.get("phi_mn_nmm")
    margin_nmm = (
        phi_mn_nmm - mu_nmm if phi_mn_nmm is not None else None
    )
    return d_mm, phi_mn_nmm, margin_nmm


def _candidate_recommendation_block_reason(
    candidate: RebarCatalogCandidate,
) -> Optional[str]:
    """Return why a compliant candidate may not be recommended, or ``None``.

    This is a **model-capability gate**, not an engineering check and not a
    ranking preference. It exists because the ranking must not propose an
    arrangement whose anchorage the engine is unable to verify.

    The gate is about the **arrangement geometry the engine can model**, and
    it is implemented rather than decorative:

    * **Mixed-diameter layouts are NOT withheld.** They were withheld until
      2026-10-21 because the verified development-length evaluator
      (BG-DEV-LENGTH-TENSION-001, Eq. 9-21-1) could only evaluate a single bar
      diameter, so the anchorage of a mixed layout could not be verified. The
      layout-level development length
      (`engine.development_length_layout_mabhas9`) now evaluates the verified
      per-bar rule once per distinct diameter and combines the results as the
      largest per-diameter value — the combination Mabhas 9 itself applies to
      different-diameter bars in Clauses 9-21-4-2 and 9-21-4-5-2. The
      policy's single-diameter preference (rule 4 of BG-PROJ-SEL-001) applies
      as a preference, not as a prohibition.

    * **Multi-layer layouts ARE withheld.** The layout development length is
      verified for a single horizontal layer only (the clear-gap derivation
      used for the confinement distance is the single-layer one), so the
      anchorage of a multi-layer arrangement cannot be verified by this
      engine. Such an arrangement is blocked with
      ``LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED`` and is not recommended.

    The gate deliberately does **not** withhold an arrangement because its
    development length is *unverified* — for instance because the caller
    supplied no steel grade, so the typed material classifications are
    absent. Such a gate would suppress every ordinary flexural
    recommendation, because the development-length step is blocked whenever
    those classifications are missing, and it would silently change the
    intended flexure-only workflow. An arrangement that passes the
    currently evaluated flexural-design checks but whose development length
    is blocked may therefore remain a **provisional** flexural
    recommendation; the report states that next to the recommendation, and
    ``is_finalizable`` stays ``False``.
    """
    if any(group.layer_index != 1 for group in candidate.groups):
        return (
            "the arrangement spans more than one bar layer, and the "
            "development-length evaluation is verified for a single "
            "horizontal layer only"
        )
    return None


def candidate_recommendation_ineligibility_reason(
    candidate: RebarCatalogCandidate,
) -> Optional[str]:
    """Public accessor for the model-capability gate on the recommendation.

    Returns ``None`` when the arrangement may be recommended, and otherwise a
    human-readable reason why it is withheld. The same function drives the
    selection in this module and the per-candidate disclosure in the report,
    so the two can never disagree.

    This reason is the **model-capability** reason only. Whether the
    arrangement also satisfies every mandatory design check is a separate
    question, answered by ``CandidateComplianceResult.is_compliant``; the
    report combines the two before it labels a candidate eligible for the
    recommendation.
    """
    return _candidate_recommendation_block_reason(candidate)


def _candidate_ranking_key(
    candidate: RebarCatalogCandidate,
    *,
    capacity_margin_nmm: Optional[float] = None,
) -> Tuple[float, int, float, int, int, int, Tuple[Tuple[float, int], ...]]:
    """Return the explicit ranking key of a candidate — project rule BG-PROJ-SEL-001.

    This is the **single, explicit and testable location** of the approved
    project-level selection policy. The catalog's own sort order is NOT the
    source of the policy: the catalog enumerates and orders candidates for
    its own reasons, and the recommendation must not depend on another
    module's incidental ordering.

    The key is a **lexicographic** tuple, so every criterion is transparent
    and the decision is reproducible; no weighted score with undocumented
    weights is used. The criteria, in order:

    1. **smallest excess steel area** (ascending) — the candidate's own
       provided area less the required area. The required area is identical
       for every candidate in the set, so this is the material criterion:
       the least steel that satisfies the demand and every mandatory check.
       This is *steel area*, not money: no cost model exists, and no cost
       claim is made.
    2. **fewest bars** (ascending) — constructibility: fewer bars to place,
       fewer bars for the tie to restrain, less congestion. At equal steel
       area this rule deliberately trades verified capacity margin for
       construction ease, because fewer and larger bars place the tension
       centroid further from the compression face and therefore give a
       SMALLER effective depth, lever arm and verified capacity. The trade
       never affects compliance: every ranked candidate has already passed
       the forward capacity check at its own effective depth. The traded
       margin is reported in the selection rationale.
    3. **largest candidate-specific capacity margin** (descending) — the
       margin phi*Mn - Mu, with phi*Mn evaluated at the candidate's OWN
       effective depth and its own provided steel area. This is the
       reserve criterion, and it is the only criterion that reads a
       candidate-specific computed quantity other than the area.
    4. **single bar diameter** — 0 for one diameter, 1 for a mixed
       arrangement. A single diameter is easier to order, cut and place
       (Mostofinejad Example 5-5, printed p. 202: "it is better for ease of
       construction to use one bar diameter as much as possible"). It is a
       *preference*, applied when the engineering outcomes above are
       otherwise comparable — it is NOT a categorical prohibition on mixed
       diameters.
    5. **fewest diameter groups, then fewest layers** — layout complexity.
    6. **the group tuple** — a final, fully deterministic tie-break.

    The area and the margin are compared at 1e-6 of their unit because two
    arrangements with the same nominal bar composition can differ in the last
    floating-point bit (for example 2Φ36 and 8Φ18 both give 2035.7520 mm²);
    without the rounding the comparison would be decided by an arbitrary
    representation error instead of by the documented rule.

    A candidate whose capacity margin is unknown (``None``) sorts after every
    candidate with a known margin. In the production path the margin is
    always known, because a candidate without a computed resistance has
    failed the capacity check and is therefore not ranked at all.
    """
    margin_rank = (
        -round(capacity_margin_nmm, 6)
        if capacity_margin_nmm is not None
        else float("inf")
    )
    layer_count = max((group.layer_index for group in candidate.groups), default=1)
    return (
        round(candidate.excess_area_mm2, 6),
        candidate.total_bar_count,
        margin_rank,
        0 if len(candidate.groups) == 1 else 1,
        len(candidate.groups),
        layer_count,
        tuple((g.bar_diameter_mm, g.bar_count) for g in candidate.groups),
    )


def _build_selection_rationale(
    *,
    ranked: Sequence[CandidateComplianceResult],
    eligible: Sequence[CandidateComplianceResult],
    withheld: Sequence[CandidateComplianceResult],
    compliant: Sequence[RebarCatalogCandidate],
    total_candidates: int,
    target_area_mm2: Optional[float],
    mu_nmm: float,
    min_bars: int,
    max_bars: int,
    max_excess_ratio: Optional[float],
    allow_mixed_two_sizes: bool,
    bounds_hidden_lower_excess_count: int = 0,
    bounds_hidden_lowest_area_mm2: Optional[float] = None,
    bounds_hidden_examples: Tuple[str, ...] = (),
    bounds_probe_max_bars: Optional[int] = None,
) -> CandidateSelectionRationale:
    """Build the inspectable record of how the recommendation was chosen.

    ``ranked`` is the compliant set in policy order, ``eligible`` the subset
    of it that the model is able to verify (and therefore recommend), and
    ``withheld`` the compliant arrangements that the policy ranked but that
    are withheld from the recommendation. ``eligible`` is always non-empty
    when this function is called.
    """
    winner = eligible[0]
    runner_up = eligible[1] if len(eligible) > 1 else None
    winner_candidate = winner.candidate
    runner_up_candidate = runner_up.candidate if runner_up is not None else None
    winner_excess = (
        winner_candidate.total_area_mm2 - target_area_mm2
        if target_area_mm2 is not None
        else None
    )
    runner_up_excess = (
        runner_up_candidate.total_area_mm2 - target_area_mm2
        if runner_up_candidate is not None and target_area_mm2 is not None
        else None
    )
    margin = (
        abs(winner_excess - runner_up_excess)
        if winner_excess is not None and runner_up_excess is not None
        else 0.0
    )
    winner_d, winner_phi_mn, winner_capacity_margin = _candidate_capacity_metrics(
        winner, mu_nmm=mu_nmm
    )
    runner_up_d: Optional[float] = None
    runner_up_phi_mn: Optional[float] = None
    runner_up_capacity_margin: Optional[float] = None
    if runner_up is not None:
        (
            runner_up_d,
            runner_up_phi_mn,
            runner_up_capacity_margin,
        ) = _candidate_capacity_metrics(runner_up, mu_nmm=mu_nmm)
    margin_given_up: Optional[float] = None
    if winner_capacity_margin is not None and runner_up_capacity_margin is not None:
        margin_given_up = runner_up_capacity_margin - winner_capacity_margin
    return CandidateSelectionRationale(
        policy_id=CANDIDATE_SELECTION_POLICY_ID,
        objective=CANDIDATE_SELECTION_OBJECTIVE,
        compliant_candidate_count=len(compliant),
        total_candidate_count=total_candidates,
        selected_label=winner_candidate.label,
        selected_total_area_mm2=winner_candidate.total_area_mm2,
        selected_excess_area_mm2=(
            winner_excess if winner_excess is not None else float("nan")
        ),
        selected_bar_count=winner_candidate.total_bar_count,
        selected_is_uniform_diameter=len(winner_candidate.groups) == 1,
        runner_up_label=(
            runner_up_candidate.label if runner_up_candidate is not None else None
        ),
        runner_up_excess_area_mm2=(
            runner_up_excess if runner_up_excess is not None else None
        ),
        selection_margin_mm2=margin,
        decided_by_tie_break=(
            runner_up is not None
            and winner_excess is not None
            and runner_up_excess is not None
            and abs(winner_excess - runner_up_excess) <= 1e-6
        ),
        selected_effective_depth_mm=winner_d,
        selected_capacity_nmm=winner_phi_mn,
        selected_capacity_margin_nmm=winner_capacity_margin,
        runner_up_effective_depth_mm=runner_up_d,
        runner_up_capacity_nmm=runner_up_phi_mn,
        runner_up_capacity_margin_nmm=runner_up_capacity_margin,
        capacity_margin_given_up_nmm=margin_given_up,
        policy_first_choice_label=(
            ranked[0].candidate.label if ranked else winner_candidate.label
        ),
        withheld_candidate_count=len(withheld),
        withheld_candidate_labels=tuple(
            item.candidate.label
            for item in withheld[:_MAX_REPORTED_WITHHELD_LABELS]
        ),
        search_min_bars=min_bars,
        search_max_bars=max_bars,
        search_max_excess_ratio=max_excess_ratio,
        search_allow_mixed_two_sizes=allow_mixed_two_sizes,
        bounds_hidden_lower_excess_count=bounds_hidden_lower_excess_count,
        bounds_hidden_lowest_area_mm2=bounds_hidden_lowest_area_mm2,
        bounds_hidden_examples=bounds_hidden_examples,
        bounds_probe_max_bars=bounds_probe_max_bars,
    )


def _caller_layout_carrier(
    groups: Tuple[RebarGroup, ...],
    *,
    target_area_mm2: Optional[float],
) -> RebarCatalogCandidate:
    """Return a catalog carrier that mirrors the caller's supplied layout.

    This helper exists for **check mode only**. In check mode the mandatory
    checks always evaluate the *caller's* layout, never a catalog candidate,
    so the carrier carries no engineering information: it exists only so that
    ``results`` and ``candidates`` stay parallel and ordered, so that the
    mandatory checks have a set of results to aggregate into the check verdict,
    and so that every check result names the arrangement that was actually
    verified instead of an unrelated design proposal.

    It is never advertised as a design proposal: check mode reports
    ``compliant_candidates == ()`` and ``recommended_candidate is None`` by
    construction, and ``constructability_verified`` is permanently ``False``
    on every catalog candidate.

    The area is the plain ``n * pi * db^2 / 4`` sum of the supplied groups. It
    is computed directly (rather than through ``evaluate_rebar_combination``)
    because that helper *rejects* a non-positive diameter or bar count, and a
    carrier must never raise: an invalid supplied layout is reported by the
    mandatory checks themselves, which validate the bar groups.
    """
    total_area_mm2 = sum(group.total_area_mm2 for group in groups)
    target = target_area_mm2 if target_area_mm2 is not None else 0.0
    return RebarCatalogCandidate(
        groups=tuple(groups),
        total_area_mm2=total_area_mm2,
        target_area_mm2=target,
        excess_area_mm2=total_area_mm2 - target,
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
        (Clause 9-20-5-2-3-2). That rule is BLOCKED / VERIFY_PENDING because
        the source's first limit term («ارتفاع موثر مقطع», the effective
        section height) is undefined by Mabhas 9, so this route returns
        UNVERIFIED_RULE_BLOCKED — never PASS/FAIL.
      - ``HIGH_DUCTILITY`` → ``evaluate_seismic_tie_spacing_high``
        (Clause 9-20-6-2-3-2-ب). Also BLOCKED / VERIFY_PENDING for the same
        undefined effective-height term; this route returns
        UNVERIFIED_RULE_BLOCKED — never PASS/FAIL.

    Callers must therefore treat MEDIUM/HIGH_DUCTILITY tie-spacing results as
    unresolved (e.g. a maximum spacing of ``None``), not as satisfied.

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
    provided_tie_diameter_mm: Optional[float] = None,
    provided_spacing_s_mm: Optional[float] = None,
    longitudinal_yield_strength_mpa: Optional[float] = None,
    provided_clear_spacing_mm: Optional[float] = None,
    recommended_long_bar_diameter_mm: Optional[float] = None,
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
    elif recommended_long_bar_diameter_mm is not None:
        # In design mode (no caller-supplied reinforcement geometry), pull the
        # longitudinal bar diameter from the recommended candidate so the
        # continuous shear domain can resolve the general tie rules
        # (BG-TRANS-TIE-DIA-001 / BG-TRANS-TIE-SPACING-001) for non-seismic
        # frames. When seismic_frame_type is set the seismic evaluators own
        # this derivation and the recommended_long_bar_diameter_mm fallback
        # is irrelevant there.
        max_long_dia = recommended_long_bar_diameter_mm
        min_long_dia = recommended_long_bar_diameter_mm

    # --- Call BG-TRANS-TIE-DIA-001 evaluator ----------------------------
    # Pass available inputs; the evaluator will BLOCK if is_bundled or
    # provided_tie_diameter are missing (correct behavior for continuous mode).
    dia_step = evaluate_tie_diameter(
        longitudinal_bar_diameter_mm=max_long_dia,
        is_bundled=geometry.is_bundled,
        provided_tie_diameter_mm=provided_tie_diameter_mm,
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
    # If the diameter evaluator could not produce a result (e.g. blocked on
    # is_bundled in continuous design mode) but a tie diameter was explicitly
    # supplied, forward it as the transverse bar diameter so the spacing
    # evaluator can evaluate the provided clear spacing.
    if transverse_dia is None and provided_tie_diameter_mm is not None:
        transverse_dia = provided_tie_diameter_mm

    spacing_step = evaluate_tie_spacing_by_frame_type(
        seismic_frame_type=geometry.seismic_frame_type,
        section_height_mm=geometry.h_mm,
        smallest_longitudinal_bar_diameter_mm=min_long_dia,
        longitudinal_bar_diameter_mm=max_long_dia,
        tie_diameter_mm=transverse_dia,
        provided_clear_spacing_mm=provided_clear_spacing_mm,
        provided_center_to_center_spacing_mm=provided_spacing_s_mm,
        aggregate_size_mm=aggregate_size_mm,
        transverse_bar_diameter_mm=transverse_dia,
        smallest_member_dimension_mm=float(smallest_dim) if smallest_dim is not None else None,
        longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
        is_bundled=geometry.is_bundled,
        provided_spacing_mm=provided_spacing_s_mm,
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
        # General evaluator exposes "min_clear_required_mm"; seismic evaluators
        # do not. Extract only when the key actually exists.
        clear_min = iv.get("min_clear_required_mm")
        # General evaluator uses "max_cc_allowed_mm"; seismic evaluators use
        # "max_allowable_spacing_mm". Check both explicitly so a legitimate
        # zero value is not silently discarded by truthiness.
        cc_max = (
            iv.get("max_allowable_spacing_mm")
            if iv.get("max_allowable_spacing_mm") is not None
            else iv.get("max_cc_allowed_mm")
        )
    elif spacing_step.outcome == EvaluationOutcome.FAIL and spacing_step.final_result is not None:
        # FAIL still has the computed limits in final_result
        cc_max = spacing_step.final_result
        iv = spacing_step.intermediate_values
        # clear_min is only meaningful for the general evaluator; for seismic
        # evaluators the key does not exist and we leave it as None.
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
          ((4/3)*d_agg); None if unavailable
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


# ============================================================================
# Discrete vertical-stirrup proposer (B1, V1 scope)
# ============================================================================

class StirrupSelectionStatus(str, Enum):
    """Outcome of a discrete vertical-stirrup proposal."""

    SELECTED = "SELECTED"
    NO_CANDIDATE = "NO_CANDIDATE"
    NOT_REQUESTED = "NOT_REQUESTED"


@dataclass(frozen=True)
class StirrupCandidateEvaluation:
    """Auditable record of one caller-supplied stirrup candidate.

    ``accepted`` is True only when every mandatory shear check and both
    transverse-reinforcement checks (tie diameter and tie spacing) returned a
    successful terminal outcome. A missing or unresolved input is never
    converted to PASS; it makes the candidate ineligible and is listed in
    ``rejection_reasons``.
    """

    candidate: StirrupLayout
    accepted: bool
    rejection_reasons: Tuple[str, ...] = ()
    shear_outcomes: Tuple[Tuple[str, EvaluationOutcome], ...] = ()
    transverse_outcomes: Tuple[Tuple[str, EvaluationOutcome], ...] = ()


@dataclass(frozen=True)
class StirrupSelectionResult:
    """Result of a deterministic proposal over a caller-supplied candidate set.

    The proposer never invents a candidate catalog: ``evaluations`` mirrors the
    finite collection the caller supplied. ``selected`` is the highest-ranked
    candidate that passed every mandatory check, or ``None`` with
    ``status=NO_CANDIDATE`` when no candidate was acceptable.
    """

    status: StirrupSelectionStatus
    selected: Optional[StirrupLayout]
    evaluations: Tuple[StirrupCandidateEvaluation, ...]
    ranking_rule: str
    diagnostics: Tuple[EngineeringDiagnostic, ...] = ()


#: Documented ranking for the stirrup proposer. It applies **only** among
#: candidates that already passed every mandatory check, and it is a
#: project-level software-design preference — not a Mabhas 9 requirement.
_STIRRUP_SELECTION_RANKING_RULE = (
    "Deterministic project-level ordering among candidates that pass every "
    "mandatory shear and transverse-reinforcement check: (1) Av/s ascending "
    "(less transverse steel per unit length); (2) bar diameter ascending; "
    "(3) number of legs ascending; (4) longitudinal spacing descending (fewer "
    "stirrups along the beam); (5) transverse leg spacing ascending, with None "
    "last; (6) stable input order for exactly equal candidates. This is a "
    "software-design preference, not a Mabhas 9 requirement, and it never "
    "admits a candidate that failed a mandatory check."
)


def _stirrup_candidate_invalid_reason(candidate: object) -> Optional[str]:
    """Return why a candidate is structurally invalid, or ``None`` when valid.

    This is input validation only. It introduces no engineering limit: the
    engineering limits are evaluated by the existing verified rules.
    """
    if not isinstance(candidate, StirrupLayout):
        return f"candidate is not a StirrupLayout (got {type(candidate).__name__})"
    if (
        not isinstance(candidate.bar_diameter_mm, (int, float))
        or isinstance(candidate.bar_diameter_mm, bool)
        or not math.isfinite(candidate.bar_diameter_mm)
        or candidate.bar_diameter_mm <= 0.0
    ):
        return "bar_diameter_mm must be a finite positive number"
    if (
        not isinstance(candidate.num_legs, int)
        or isinstance(candidate.num_legs, bool)
        or candidate.num_legs < 1
    ):
        return "num_legs must be a positive integer"
    if (
        not isinstance(candidate.longitudinal_spacing_s_mm, (int, float))
        or isinstance(candidate.longitudinal_spacing_s_mm, bool)
        or not math.isfinite(candidate.longitudinal_spacing_s_mm)
        or candidate.longitudinal_spacing_s_mm <= 0.0
    ):
        return "longitudinal_spacing_s_mm must be a finite positive number"
    st = candidate.transverse_leg_spacing_st_mm
    if st is not None and (
        not isinstance(st, (int, float))
        or isinstance(st, bool)
        or not math.isfinite(st)
        or st <= 0.0
    ):
        return "transverse_leg_spacing_st_mm must be None or a finite positive number"
    return None


def _stirrup_rank_key(candidate: StirrupLayout) -> Tuple[float, float, int, float, float]:
    """Return the deterministic ranking key documented above."""
    st = candidate.transverse_leg_spacing_st_mm
    return (
        candidate.av_over_s_mm2_per_mm,
        candidate.bar_diameter_mm,
        candidate.num_legs,
        -candidate.longitudinal_spacing_s_mm,
        math.inf if st is None else st,
    )


# Stirrup/tie bar diameters derived from the longitudinal rebar catalog plus
# 8 mm, which is common for ties and stirrups but absent from the
# longitudinal-only STANDARD_REBAR_DIAMETERS_MM. dia_lower filtering is applied
# at each call site (see _select_proposal_from_domain).
_STIRRUP_DIAMETERS_MM: Tuple[int, ...] = (
    8,
    *STANDARD_REBAR_DIAMETERS_MM,
)

#: Leg-count configurations considered for automatic proposal. Other counts
#: (e.g. 3) are unusual for rectangular stirrups and are not enumerated here.
_STIRRUP_LEG_OPTIONS: Tuple[int, ...] = (2, 4)


def _select_proposal_from_domain(
    shear_domain: "ContinuousShearDesignDomain",
    geometry: BeamGeometry,
    concrete: ConcreteMaterial,
    rebar: RebarMaterial,
    *,
    vu_n: float,
    aggregate_size_mm: Optional[float],
    jurisdiction_mode: JurisdictionMode,
    provided_clear_spacing_mm: Optional[float],
    longitudinal_yield_strength_mpa: Optional[float],
    has_minimum_shear_reinforcement: bool,
    use_detailed_rho_w_equation: bool,
    rho_w: Optional[float],
    as_longitudinal_tension_mm2: Optional[float],
    ag_mm2: Optional[float],
    nu_n: float,
) -> Tuple[StirrupLayout, ...]:
    """Generate a bounded set of discrete ``StirrupLayout`` candidates from a
    ``ContinuousShearDesignDomain``.

    This is a **bounded generator**, not an optimizer and not a catalog: it
    derives only the finite combinations that the existing domain bounds
    permit — diameter (filtered by the verified lower bound), leg count
    (``2`` and ``4``), and spacing (the largest value that satisfies both
    ``(Av/s)_governing`` and ``s_max``). No arbitrary standard-spacing list
    is invented.

    When ``provided_clear_spacing_mm`` is absent no candidate can pass the
    tie-spacing rule, so the generator returns an empty tuple rather than
    producing candidates that are guaranteed to be rejected. The caller
    receives an explicit diagnostic instead.

    Returns an empty tuple when the domain itself is unusable (missing
    governing bounds or blocked diameter step).
    """
    av_gov = shear_domain.av_over_s_governing_mm2_per_mm
    s_max = shear_domain.s_max_mm
    dia_lower = shear_domain.tie_diameter_lower_bound_mm
    dia_blocked = shear_domain.tie_diameter_dia_step_blocked

    # If the domain cannot establish the governing shear requirement we cannot
    # derive any meaningful candidate. A blocked diameter step with no available
    # lower bound is normal in auto-proposal mode (the chosen diameter is what
    # we are about to determine); only treat it as a hard block when we have an
    # explicit lower bound that came from a passing evaluator.
    if av_gov is None or s_max is None:
        return ()
    if dia_blocked and dia_lower is not None:
        return ()

    # Clear spacing is required by BG-TRANS-TIE-SPACING-001. Without it every
    # candidate would fail the transverse check, so skip generation entirely
    # and let the caller surface the appropriate diagnostic.
    if provided_clear_spacing_mm is None:
        return ()

    # Filter available diameters by the verified lower bound.
    available_diameters: List[float] = [
        float(d)
        for d in _STIRRUP_DIAMETERS_MM
        if dia_lower is None or float(d) >= dia_lower
    ]
    if not available_diameters:
        return ()

    candidates: List[StirrupLayout] = []
    for d in available_diameters:
        for legs in _STIRRUP_LEG_OPTIONS:
            av = legs * math.pi * d**2 / 4.0
            # Maximum spacing that satisfies both the strength requirement and
            # the code maximum. Using the larger allowable spacing minimizes
            # transverse steel, which is consistent with the ranking policy.
            s_by_strength = av / av_gov if av_gov > 0 else None
            s_allowed = min(s_max, s_by_strength) if s_by_strength is not None else s_max
            if s_allowed is None or s_allowed <= 0 or not math.isfinite(s_allowed):
                continue
            # Floor to integer mm for a constructible spacing; never round up
            # since that could violate the governing constraint.
            s_candidate = math.floor(s_allowed)
            if s_candidate < 1:
                continue
            candidates.append(
                StirrupLayout(
                    bar_diameter_mm=d,
                    num_legs=legs,
                    longitudinal_spacing_s_mm=float(s_candidate),
                )
            )

    return tuple(candidates)


def select_vertical_stirrup_layout(
    geometry: BeamGeometry,
    concrete: ConcreteMaterial,
    rebar: RebarMaterial,
    *,
    candidates: Sequence[StirrupLayout],
    vu_n: Optional[float],
    aggregate_size_mm: Optional[float],
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
    provided_clear_spacing_mm: Optional[float] = None,
    longitudinal_yield_strength_mpa: Optional[float] = None,
    has_minimum_shear_reinforcement: bool = True,
    use_detailed_rho_w_equation: bool = False,
    rho_w: Optional[float] = None,
    as_longitudinal_tension_mm2: Optional[float] = None,
    ag_mm2: Optional[float] = None,
    nu_n: float = 0.0,
    required_tie_diameter_mm: Optional[float] = None,
    required_spacing_s_mm: Optional[float] = None,
) -> StirrupSelectionResult:
    """Select one vertical-stirrup layout from an explicit candidate set.

    This is a **bounded evaluator**, not an optimizer and not a catalog:

    * the candidate collection is supplied by the caller (``candidates``); the
      function never synthesizes diameters, leg counts, hooks or spacings;
    * every candidate is evaluated with the existing verified shear rules
      (``BG-SHEAR-*``) and the existing verified transverse rules
      (``BG-TRANS-TIE-DIA-001``, ``BG-TRANS-TIE-SPACING-001``);
    * a candidate is accepted only when every mandatory shear outcome and both
      transverse outcomes are successful; missing, invalid or unresolved
      inputs make it ineligible (never PASS);
    * the winner is chosen by :data:`_STIRRUP_SELECTION_RANKING_RULE` among the
      accepted candidates only;
    * when no candidate is acceptable, ``status`` is ``NO_CANDIDATE`` and
      ``selected`` is ``None``.

    ``required_tie_diameter_mm`` / ``required_spacing_s_mm`` let the caller
    keep explicitly supplied tie inputs authoritative: when present, only
    candidates matching those values are eligible. ``provided_clear_spacing_mm``
    is required by the tie-spacing rule and is never inferred; when absent the
    spacing rule blocks and no candidate can be accepted.

    The caller must revalidate the returned layout against the final design
    inputs; the orchestration does so by re-running the same evaluators on the
    selected layout before using it.
    """
    candidate_list = tuple(candidates)
    evaluations: List[StirrupCandidateEvaluation] = []
    diagnostics: List[EngineeringDiagnostic] = []

    if not candidate_list:
        diagnostics.append(
            EngineeringDiagnostic(
                code="STIRRUP_SELECTION_NO_CANDIDATES",
                severity=DiagnosticSeverity.BLOCK,
                message=(
                    "No stirrup candidates were supplied; the proposer does "
                    "not invent a candidate catalog."
                ),
            )
        )
        return StirrupSelectionResult(
            status=StirrupSelectionStatus.NO_CANDIDATE,
            selected=None,
            evaluations=(),
            ranking_rule=_STIRRUP_SELECTION_RANKING_RULE,
            diagnostics=tuple(diagnostics),
        )

    if vu_n is None:
        diagnostics.append(
            EngineeringDiagnostic(
                code="STIRRUP_SELECTION_NOT_REQUESTED",
                severity=DiagnosticSeverity.WARNING,
                message=(
                    "Stirrup selection requires a factored shear demand "
                    "(vu_n); none was supplied, so no candidate was evaluated."
                ),
            )
        )
        return StirrupSelectionResult(
            status=StirrupSelectionStatus.NOT_REQUESTED,
            selected=None,
            evaluations=(),
            ranking_rule=_STIRRUP_SELECTION_RANKING_RULE,
            diagnostics=tuple(diagnostics),
        )

    required_shear_rule_ids = {
        RULE_BG_SHEAR_MIN_001.rule_id,
        RULE_BG_SHEAR_VS_001.rule_id,
        RULE_BG_SHEAR_VS_MAX_001.rule_id,
        RULE_BG_SHEAR_PHI_001.rule_id,
        RULE_BG_SHEAR_SPACING_001.rule_id,
    }

    for candidate in candidate_list:
        invalid_reason = _stirrup_candidate_invalid_reason(candidate)
        if invalid_reason is not None:
            evaluations.append(
                StirrupCandidateEvaluation(
                    candidate=candidate,
                    accepted=False,
                    rejection_reasons=(f"INVALID_CANDIDATE: {invalid_reason}",),
                )
            )
            continue

        conflicts: List[str] = []
        if (
            required_tie_diameter_mm is not None
            and candidate.bar_diameter_mm != required_tie_diameter_mm
        ):
            conflicts.append(
                "EXPLICIT_TIE_DIAMETER_CONFLICT: candidate "
                f"bar_diameter_mm={candidate.bar_diameter_mm!r} does not match "
                f"the explicit provided_tie_diameter_mm={required_tie_diameter_mm!r}"
            )
        if (
            required_spacing_s_mm is not None
            and candidate.longitudinal_spacing_s_mm != required_spacing_s_mm
        ):
            conflicts.append(
                "EXPLICIT_TIE_SPACING_CONFLICT: candidate "
                f"longitudinal_spacing_s_mm={candidate.longitudinal_spacing_s_mm!r} "
                f"does not match the explicit provided_spacing_s_mm="
                f"{required_spacing_s_mm!r}"
            )
        if conflicts:
            evaluations.append(
                StirrupCandidateEvaluation(
                    candidate=candidate,
                    accepted=False,
                    rejection_reasons=tuple(conflicts),
                )
            )
            continue

        shear_checks = _evaluate_shear_design_checks(
            geometry,
            concrete,
            rebar,
            vu_n=vu_n,
            stirrups=candidate,
            has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
            use_detailed_rho_w_equation=use_detailed_rho_w_equation,
            rho_w=rho_w,
            as_longitudinal_tension_mm2=as_longitudinal_tension_mm2,
            ag_mm2=ag_mm2,
            nu_n=nu_n,
            jurisdiction_mode=jurisdiction_mode,
        )
        shear_outcomes = tuple(
            (step.rule_id, step.outcome) for step in shear_checks.steps
        )
        shear_blocking = tuple(
            (rule_id, outcome)
            for rule_id, outcome in shear_outcomes
            if rule_id in required_shear_rule_ids
            and outcome in _BLOCKING_OUTCOMES
        )

        domain = _evaluate_continuous_shear_domain(
            geometry=geometry,
            shear_checks=shear_checks,
            aggregate_size_mm=aggregate_size_mm,
            jurisdiction_mode=jurisdiction_mode,
            provided_tie_diameter_mm=candidate.bar_diameter_mm,
            provided_spacing_s_mm=candidate.longitudinal_spacing_s_mm,
            longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
            provided_clear_spacing_mm=provided_clear_spacing_mm,
            recommended_long_bar_diameter_mm=None,
        )
        transverse_outcomes = tuple(
            (step.rule_id, step.outcome) for step in domain.steps
        )
        transverse_blocking = tuple(
            (rule_id, outcome)
            for rule_id, outcome in transverse_outcomes
            if outcome is not EvaluationOutcome.PASS
        )

        rejection_reasons = tuple(
            [f"SHEAR_CHECK_NOT_SATISFIED: {rule_id} -> {outcome.name}"
             for rule_id, outcome in shear_blocking]
            + [f"TRANSVERSE_CHECK_NOT_SATISFIED: {rule_id} -> {outcome.name}"
               for rule_id, outcome in transverse_blocking]
        )
        evaluations.append(
            StirrupCandidateEvaluation(
                candidate=candidate,
                accepted=not rejection_reasons,
                rejection_reasons=rejection_reasons,
                shear_outcomes=shear_outcomes,
                transverse_outcomes=transverse_outcomes,
            )
        )

    accepted = [e for e in evaluations if e.accepted]
    if not accepted:
        if provided_clear_spacing_mm is None:
            diagnostics.append(
                EngineeringDiagnostic(
                    code="STIRRUP_SELECTION_MISSING_CLEAR_SPACING",
                    severity=DiagnosticSeverity.BLOCK,
                    message=(
                        "The tie clear spacing (provided_clear_spacing_mm) is "
                        "required by BG-TRANS-TIE-SPACING-001 and is never "
                        "inferred from the stirrup layout; without it no "
                        "candidate can be verified."
                    ),
                )
            )
        diagnostics.append(
            EngineeringDiagnostic(
                code="STIRRUP_SELECTION_NO_ACCEPTABLE_CANDIDATE",
                severity=DiagnosticSeverity.BLOCK,
                message=(
                    f"None of the {len(evaluations)} supplied stirrup "
                    "candidate(s) passed every mandatory shear and transverse "
                    "check; no layout was selected."
                ),
            )
        )
        return StirrupSelectionResult(
            status=StirrupSelectionStatus.NO_CANDIDATE,
            selected=None,
            evaluations=tuple(evaluations),
            ranking_rule=_STIRRUP_SELECTION_RANKING_RULE,
            diagnostics=tuple(diagnostics),
        )

    winner = min(accepted, key=lambda evaluation: _stirrup_rank_key(evaluation.candidate))
    return StirrupSelectionResult(
        status=StirrupSelectionStatus.SELECTED,
        selected=winner.candidate,
        evaluations=tuple(evaluations),
        ranking_rule=_STIRRUP_SELECTION_RANKING_RULE,
        diagnostics=tuple(diagnostics),
    )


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
    stirrup_candidates: Optional[Sequence[StirrupLayout]] = None,
    provided_tie_diameter_mm: Optional[float] = None,
    provided_spacing_s_mm: Optional[float] = None,
    longitudinal_yield_strength_mpa: Optional[float] = None,
    provided_clear_spacing_mm: Optional[float] = None,
    nu_n: float = 0.0,
    has_minimum_shear_reinforcement: bool = True,
    use_detailed_rho_w_equation: bool = False,
    rho_w: Optional[float] = None,
    ag_mm2: Optional[float] = None,
    flexural_extension_provided_mm: Optional[float] = None,
    flexural_extension_required_development_length_mm: Optional[float] = None,
    support_anchorage_placement_length_mm: Optional[float] = None,
    support_anchorage_bar_ends_confined: Optional[bool] = None,
    support_type: Optional[SupportContinuationType] = None,
    steel_grade: Optional[SteelGradeClass] = None,
    concrete_weight_class: Optional[ConcreteWeightClass] = None,
    coating_class: Optional[BarCoatingClass] = None,
    top_bar_placement: Optional[bool] = None,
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
      6. In design mode, when ``stirrup_candidates`` is supplied and no manual
         ``stirrups`` layout is, propose one layout from that explicit
         collection (see "Optional stirrup proposal" below) and revalidate it
         through the same checks.
      7. Return the full set with diagnostics.

    Development length is evaluated **per candidate** (and, in check mode, on
    the caller's own layout) by the verified Clause 9-21-3 rule
    BG-DEV-LENGTH-TENSION-001 (Eq. 9-21-1). It is a *computed* quantity, not a
    comparison against an available embedment length: the required inputs
    (steel grade, concrete weight class, coating class, top-bar placement,
    cover and clear spacing) are never assumed, so the step is
    UNVERIFIED_RULE_BLOCKED whenever one of them is absent. The beam-level
    Clause 9-11-6-2-4 check (BG-FLEX-EXT-001) runs as an opt-in beam-level
    step when the caller supplies
    ``flexural_extension_provided_mm`` and
    ``flexural_extension_required_development_length_mm``. It is not part of
    ``DEFAULT_MABHAS9_CHECK_RULES``, does not participate in candidate
    enumeration, and does not make the design finalizable.

    Mixed-diameter arrangements
    ----------------------------
    A candidate may contain more than one bar diameter. Such an arrangement is
    verified, **for a single horizontal layer**:

    * the **effective depth** is resolved from the area-weighted centroid of
      the groups (``domain.validation.resolve_effective_depth``), so each
      candidate is checked at the depth its own layout produces;
    * the **clear spacing** is the exact gap of the modelled single-layer
      arrangement (``_compute_clear_horizontal_spacing_mm``), which uses the
      actual bar widths rather than the widest bar repeated;
    * the **development length** is the layout-level value computed by
      ``engine.development_length_layout_mabhas9``: the verified per-bar rule
      applied once per distinct diameter, combined as the largest per-diameter
      value in the manner of Clauses 9-21-4-2 and 9-21-4-5-2.

    The confinement distance of the mixed layout uses a **conservative,
    order-independent group bound** for ``c_b`` (the minimum half
    centre-to-centre distance of the group, ``g/2 + d_min/2``). That bound is
    a **project composition** of the source-defined single-bar definition of
    ``c_b``, not a verbatim code equation for a mixed group; the derivation is
    recorded in ``engine.development_length_layout_mabhas9`` and in
    ``docs/VERIFIED_RULES.md``.

    A layout that spans **more than one layer**, or that the caller declares
    to be a **bundle**, is not evaluated: the layout development length is
    blocked with ``LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED`` respectively
    ``LAYOUT_BUNDLED_UNSUPPORTED`` and never returns a numeric result.

    ``allow_mixed_two_sizes`` therefore remains **False** by default: the
    flag existed as a model-capability guard because mixed-diameter
    arrangements could not be verified, and that guard is no longer needed,
    but widening the *default* search is a search-bound decision that
    ``docs/OPTIMIZATION_SPEC.md`` section 4.1 reserves to the owner, and it
    is not taken here. Every other search bound (``min_bars``, ``max_bars``,
    ``max_excess_ratio``, the bar-diameter list) is unchanged, and the
    approved selection policy BG-PROJ-SEL-001 is unchanged: a single
    diameter remains a *preference* (rule 4), applied only when the
    engineering outcomes above it are otherwise comparable. A caller that
    wants the mixed search can pass ``allow_mixed_two_sizes=True``; the
    choice is recorded in the immutable input snapshot.

    Shear reinforcement selection policy: the orchestration does not synthesize
    a stirrup arrangement and does not search a diameter/leg/spacing catalog.
    When ``vu_n`` is supplied without ``stirrups`` and without
    ``stirrup_candidates``, the required demand ``(Av/s)_req`` and the minimum
    ``(Av/s)_min`` are reported and ``shear_compliant`` is None
    (REVIEW_REQUIRED) because no provided arrangement exists to verify. When
    ``stirrups`` is supplied, all verified shear rules evaluate that arrangement
    and ``shear_compliant`` is True only when every applicable check passes.

    Optional stirrup proposal (``stirrup_candidates``)
    --------------------------------------------------
    ``stirrup_candidates`` is an explicit, caller-supplied collection of
    ``StirrupLayout`` objects. It is the **only** candidate source: the
    orchestration never invents diameters, leg counts, hooks, shapes or
    spacings. In design mode, when no manual ``stirrups`` layout is supplied,
    :func:`select_vertical_stirrup_layout` evaluates every supplied candidate
    with the same verified shear rules and the same verified transverse rules
    (BG-TRANS-TIE-DIA-001, BG-TRANS-TIE-SPACING-001) that the ordinary design
    path uses, and accepts a candidate only when **every** mandatory step is a
    successful terminal outcome. A missing, invalid or unresolved input is never
    converted into PASS: it makes the candidate ineligible and is reported in
    the candidate's ``rejection_reasons``.

    Among the accepted candidates the winner is chosen by a documented,
    deterministic project-level ordering (ascending Av/s, then bar diameter,
    then leg count, then descending longitudinal spacing, then transverse leg
    spacing, then stable input order). That ordering is a software-design
    preference, not a Mabhas 9 requirement, and it can only choose among
    candidates that already passed every check.

    The selected layout is then **revalidated** by the ordinary Step 6/7 checks
    on the same candidate-derived effective depth, and the result is reported in
    ``stirrup_selection`` and ``provided_stirrups``. Selection is a proposal,
    not a finalization: ``is_finalizable`` still requires every other mandatory
    check (anchorage, clear spacing, development length) to pass. When no
    candidate is acceptable, ``status`` is ``NO_CANDIDATE``, no layout is
    selected, and a BLOCK diagnostic is reported. A manual ``stirrups`` layout
    always takes precedence over ``stirrup_candidates``; the ignored candidate
    collection is reported as a WARNING diagnostic.

    Design mode versus check mode
    ------------------------------
    Check mode is entered when the caller supplies ``tension_rebar_groups``,
    i.e. an as-installed layout to be verified. In that mode the *design*
    stages (As,design, the aggregate-size gate, the catalog enumeration) are
    provenance only: they produce ``as_design_mm2`` and the enumerated design
    proposals, but a design-stage failure (a blocked or invalid As,design; a
    missing aggregate size; a catalog enumeration that yields nothing) is
    reported as a diagnostic and the mandatory checks on the caller's layout
    are still executed, so the caller always receives a check verdict for the
    layout it supplied.

    The **subject** of every mandatory check in check mode is the caller's own
    as-installed layout, never an enumerated design proposal. The catalog
    proposals are therefore not evaluated and are not attached to any check
    result: ``candidates`` and ``results`` each contain the single carrier
    that mirrors the caller's groups, so every per-candidate trace step and
    the report's ``per_candidate_checks`` describe the arrangement that was
    actually verified. The design-stage provenance remains visible through
    ``as_design_mm2`` and the design-stage diagnostics.

    In design mode the same gates keep their early returns: without As,design
    there is no target area, and without a target area there is no candidate
    set, so there is nothing further to evaluate.

    Longitudinal steel used by the shear path: in design mode it is the
    recommended candidate's area (the steel that will be placed); in check
    mode it is the caller's provided area (the steel that is actually in the
    section under verification). The required area As,design is a quantity of
    the design task and is never substituted for the steel in the section
    being checked.

    Tie-diameter verification: ``provided_tie_diameter_mm`` is an explicit,
    optional input for the *selected* stirrup diameter. It is forwarded to
    BG-TRANS-TIE-DIA-001 (Clause 9-21-6-2-2) so the rule can be verified when
    a finalized tie diameter is available.

    Effective tie inputs (P0 propagation): when the caller supplies a complete
    ``stirrups`` layout (manually, or through an accepted
    ``stirrup_candidates`` proposal) and omits ``provided_tie_diameter_mm``,
    the run uses ``stirrups.bar_diameter_mm``; when it omits
    ``provided_spacing_s_mm``, the run uses
    ``stirrups.longitudinal_spacing_s_mm``. Propagation is one-directional and
    narrow: an explicit caller value is never overwritten, nothing else is
    inferred, and the propagated values are reported separately as
    ``effective_provided_tie_diameter_mm`` / ``effective_provided_spacing_s_mm``
    while the immutable ``inputs`` snapshot keeps the caller's original values
    (``None``) — so original and effective inputs remain distinguishable.

    When no stirrup layout exists at all (no manual layout, no accepted
    proposal) the tie-diameter rule remains UNVERIFIED_RULE_BLOCKED
    (MISSING_PROVIDED_TIE_DIAMETER); no default is assumed and the rule is
    never marked verified.

    Spacing verification: ``provided_spacing_s_mm`` is an explicit, optional
    input for the *selected* center-to-center stirrup spacing. It is forwarded
    to BG-TRANS-TIE-SPACING-001 (Clause 9-21-6-2-1) so the rule can be verified
    when a finalized stirrup arrangement is available. It is populated by the
    same narrow P0 propagation described above, and when no layout exists the
    spacing rule remains UNVERIFIED_RULE_BLOCKED
    (MISSING_PROVIDED_CC_SPACING); no default is assumed.

    Longitudinal yield strength: ``longitudinal_yield_strength_mpa`` is an
    explicit, optional input for the high-ductility (special) seismic tie-
    spacing rule (Clause 9-20-6-2-3-2-ب), which requires f_y to select the 6*d_b
    (fy ≤ 420 MPa) or 5*d_b (fy = 520 MPa) branch. It is NOT inferred from
    ``rebar.fy_mpa`` unless the caller explicitly passes it; when omitted the
    high-seismic spacing rule remains UNVERIFIED_RULE_BLOCKED
    (MISSING_LONGITUDINAL_YIELD_STRENGTH). No default is assumed.

    Clear spacing verification: ``provided_clear_spacing_mm`` is an explicit,
    optional input for the **tie** clear spacing - the clear distance between
    adjacent transverse ties of the finalized arrangement (Clause
    9-21-6-2-1-الف, verified as "clear spacing >= (4/3)*d_agg"). It is forwarded
    unchanged to BG-TRANS-TIE-SPACING-001, whose own required-input contract
    names it the tie clear spacing.
    It is NOT the longitudinal-bar clear spacing: that quantity is never
    supplied by the caller, because the engine derives it from the bars that
    are actually present (the catalog candidate's own bars in design mode, the
    caller's layout in check mode) and checks it with
    BG-DETAIL-LONG-SPACING-001 (Clause 9-21-2-1-1).
    ``provided_clear_spacing_mm`` is NOT derived from ``BeamGeometry``,
    ``StirrupLayout``, cover, bar diameters, or any other field - such a
    derivation would conflate candidate geometry with a finalized design
    selection. When ``provided_clear_spacing_mm`` is absent the tie clear
    spacing check remains UNVERIFIED_RULE_BLOCKED
    (MISSING_PROVIDED_CLEAR_SPACING); no default is assumed.

    Flexural-bar extension (Clause 9-11-6-2-4):
    ``flexural_extension_provided_mm`` and
    ``flexural_extension_required_development_length_mm`` are explicit,
    optional caller inputs. The first is the measured distance from the point
    where the cut or bent bars are no longer required to resist flexure to the
    end of the continued tension bars; the second is the verified tension
    development length l_d (BG-DEV-LENGTH-TENSION-001). Both are recorded
    verbatim in the input snapshot and forwarded unchanged to
    BG-FLEX-EXT-001. Neither is derived from ``bw``, ``h``, ``d``, cover,
    support type, bar diameter, span or an assumed bar termination, and no
    default is substituted. When neither value is supplied the rule does not
    run (``flexural_extension_step is None``); when only one is supplied the
    rule returns INVALID_INPUT. The rule is not part of
    ``DEFAULT_MABHAS9_CHECK_RULES``.

    Support-anchorage classification (Clause 9-11-6-3-3):
    ``support_type`` is an explicit, optional caller input that selects the
    support classification for Clause 9-11-6-3-3 (BG-ANCH-SUPPORT-001). It
    must be ``SupportContinuationType.SIMPLE`` for the support-anchorage
    comparison to run; ``INTERIOR`` or a missing value blocks the comparison
    even when the placement length and confinement state are supplied. The
    rule applies only to simple supports, and the engine never assumes the
    support type.
    """
    # ---- Step 0: immutable input snapshot ----------------------------------
    # Record the exact inputs this run received, before any early return, so
    # that every returned DesignOrchestrationResult is reproducible. This is a
    # pure record: it performs no calculation, no validation, no unit
    # conversion and no default substitution, so it cannot change the
    # behaviour, ordering or verdict of the orchestration below.
    input_snapshot = DesignInputSnapshot(
        geometry=geometry,
        concrete=concrete,
        rebar=rebar,
        mu_nmm=mu_nmm,
        coverage_exposure=coverage_exposure,
        cover_member_class=cover_member_class,
        cover_reinforcement_type=cover_reinforcement_type,
        aggregate_size_mm=aggregate_size_mm,
        max_excess_ratio=max_excess_ratio,
        min_bars=min_bars,
        max_bars=max_bars,
        allow_mixed_two_sizes=allow_mixed_two_sizes,
        jurisdiction_mode=jurisdiction_mode,
        vu_n=vu_n,
        stirrups=stirrups,
        provided_tie_diameter_mm=provided_tie_diameter_mm,
        provided_spacing_s_mm=provided_spacing_s_mm,
        longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
        provided_clear_spacing_mm=provided_clear_spacing_mm,
        nu_n=nu_n,
        has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
        use_detailed_rho_w_equation=use_detailed_rho_w_equation,
        rho_w=rho_w,
        ag_mm2=ag_mm2,
        flexural_extension_provided_mm=flexural_extension_provided_mm,
        flexural_extension_required_development_length_mm=(
            flexural_extension_required_development_length_mm
        ),
        support_anchorage_placement_length_mm=(
            support_anchorage_placement_length_mm
        ),
        support_anchorage_bar_ends_confined=(
            support_anchorage_bar_ends_confined
        ),
        support_type=support_type,
        steel_grade=steel_grade,
        concrete_weight_class=concrete_weight_class,
        coating_class=coating_class,
        top_bar_placement=top_bar_placement,
    )

    # ---- Step 0a: automatic tie-input propagation from stirrup layout --------
    # When a complete StirrupLayout is supplied but the caller has omitted one or
    # both of the tie-detailing verification inputs that are derived from it,
    # fill them in automatically. The propagation is narrow and deterministic:
    #   * provided_tie_diameter_mm ← stirrups.bar_diameter_mm   (when None)
    #   * provided_spacing_s_mm    ← stirrups.longitudinal_spacing_s_mm  (when None)
    # It does NOT infer provided_clear_spacing_mm (that depends on the longitudinal
    # bar layout, not just the stirrup geometry) and never overwrites an explicit
    # caller value — only the absence of a value triggers propagation. The intent
    # is to eliminate the most common redundancy between "here is my stirrup
    # layout" and "here is the tie diameter/spacing separately".
    if stirrups is not None:
        if provided_tie_diameter_mm is None:
            provided_tie_diameter_mm = stirrups.bar_diameter_mm
        if provided_spacing_s_mm is None:
            provided_spacing_s_mm = stirrups.longitudinal_spacing_s_mm

    # ---- Step 0b: Clause 9-11-6-2-4 flexural-bar extension (opt-in) --------
    # Evaluated once, immediately after the snapshot, because it depends only on
    # the two explicit caller inputs recorded there. Running it before the
    # As-design stage means an early return still carries the step, and it keeps
    # the rule independent of candidate enumeration (it is a beam-level check,
    # not a per-candidate one).
    #
    # Neither input is defaulted or derived. When both are absent the rule was
    # not requested and the step stays None — identical to the behaviour of
    # every earlier release. When only one is present the evaluator receives the
    # incomplete pair and returns INVALID_INPUT naming the missing field.
    flexural_extension_step: Optional[CalculationTraceStep] = None
    if (
        flexural_extension_provided_mm is not None
        or flexural_extension_required_development_length_mm is not None
    ):
        flexural_extension_step = evaluate_flexural_extension_beyond_cutoff(
            provided_extension_beyond_cutoff_mm=flexural_extension_provided_mm,
            required_development_length_mm=(
                flexural_extension_required_development_length_mm
            ),
            jurisdiction_mode=jurisdiction_mode,
        )

    # ---- Mode detection -----------------------------------------------------
    # Check mode is decided by the caller supplying an as-installed layout
    # (``tension_rebar_groups``). It MUST be decided *before* the design
    # stage, because in check mode the design stage is provenance only: the
    # verification of the caller's layout (spacing, cover, capacity,
    # rectangular-tie, development length) does not depend on As,design or on
    # the catalog enumeration, so a design-stage gate must never abort it.
    #
    # In design mode the same gates still abort the run, because there is
    # nothing else to verify: without As,design there is no target area and
    # therefore no candidate set.
    is_check_mode = bool(geometry.tension_rebar_groups)
    caller_groups: Tuple[RebarGroup, ...] = (
        geometry.tension_rebar_groups if is_check_mode else ()
    )

    # ---- Step 1: As,design --------------------------------------------------
    as_result = evaluate_mabhas9_as_required(
        geometry, concrete, rebar,
        mu_nmm=mu_nmm,
        jurisdiction_mode=jurisdiction_mode,
    )
    as_design: Optional[float] = None
    # Diagnostics raised by the design stage. In design mode any of them
    # aborts the run; in check mode they are reported alongside the layout
    # verification instead of replacing it.
    design_stage_diagnostics: List[EngineeringDiagnostic] = []
    if as_result.outcome not in (EvaluationOutcome.COMPUTED, EvaluationOutcome.PASS):
        design_stage_diagnostics.append(
            EngineeringDiagnostic(
                code="AS_DESIGN_FAILED",
                severity=as_result.diagnostics[0].severity if as_result.diagnostics else DiagnosticSeverity.ERROR,
                message=f"Could not compute As,design: {as_result.message}",
                rule_id=as_result.rule_id,
            )
        )
    else:
        assert as_result.final_result is not None, "final_result must be non-None for COMPUTED/PASS outcome"
        as_design = as_result.final_result

    # The reinforcement area required by ANALYSIS (As,req), as opposed to the
    # design target (As,design = max(As,req, As,min at the design depth)).
    #
    # It is needed for the verified Clause 9-11-5-1-3 waiver of
    # BG-FLEX-MIN-001, which is evaluated per candidate: the minimum-steel
    # requirement is waived when the PROVIDED tensile reinforcement is at
    # least one third greater than the reinforcement required by analysis.
    # The value is taken from the As-design trace, so it is the same
    # analysis demand the design stage used - it is never re-derived here.
    #
    # When it is unavailable (the As-design stage did not run to a computed
    # result) the waiver cannot be claimed, and the per-candidate
    # minimum-steel check falls back to the strict comparison (fail-closed).
    as_required_by_analysis_mm2: Optional[float] = None
    raw_as_required = as_result.intermediate_values.get("as_required_mm2")
    if raw_as_required is not None and math.isfinite(raw_as_required):
        as_required_by_analysis_mm2 = float(raw_as_required)

    if design_stage_diagnostics and not is_check_mode:
        # The required-area step WAS evaluated and produced a verdict, so this
        # is a known outcome and not "nothing was evaluated". A FAIL is a
        # known negative (the section cannot develop the demand); an
        # UNVERIFIED outcome is an unknown one. The blocker kind follows the
        # same mapping the per-candidate checks use, so the reported per-check
        # status and the finalization verdict never disagree.
        as_design_blocker = FinalizationBlocker(
            kind=_kind_for(as_result.outcome),
            scope=FinalizationScope.DESIGN,
            label="required tension steel area",
            reason=(
                "The required tension steel area could not be produced, so no "
                "reinforcement arrangement was designed or checked: "
                + as_result.message
            ),
            rule_id=as_result.rule_id,
        )
        return DesignOrchestrationResult(
            as_design_mm2=None,
            candidates=(),
            results=(),
            compliant_candidates=(),
            is_finalizable=False,
            finalization_blockers=(as_design_blocker,),
            flexural_extension_step=flexural_extension_step,
            inputs=input_snapshot,
            diagnostics=tuple(design_stage_diagnostics),
        )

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
        if not is_check_mode:
            return DesignOrchestrationResult(
                as_design_mm2=as_design,
                candidates=(),
                results=(),
                compliant_candidates=(),
                is_finalizable=False,
                # A run that stops here is NOT finalizable, so it must name the
                # condition that stops it: reporting an empty blocker list
                # would tell the reader that no unresolved condition remains
                # while is_finalizable is False.
                finalization_blockers=(
                    FinalizationBlocker(
                        kind=FinalizationBlockerKind.BLOCKED,
                        scope=FinalizationScope.DESIGN,
                        label="longitudinal clear spacing",
                        reason=(
                            "The nominal maximum aggregate size is required by "
                            "BG-DETAIL-LONG-SPACING-001 (Clause 9-21-2-1-1 item "
                            "پ) and was not supplied, so the design stage could "
                            "not enumerate or check any arrangement: "
                            + diag.message
                        ),
                        rule_id="BG-DETAIL-LONG-SPACING-001",
                    ),
                ),
                flexural_extension_step=flexural_extension_step,
                inputs=input_snapshot,
                diagnostics=(diag,),
            )
        # Check mode: the aggregate size is an input of ONE mandatory check
        # (BG-DETAIL-LONG-SPACING-001), not of the whole verification. The
        # spacing rule blocks itself with MISSING_AGGREGATE_SIZE; the other
        # mandatory checks on the caller's layout still run and are reported.
        design_stage_diagnostics.append(diag)

    # ---- Step 3: enumerate candidates --------------------------------------
    candidates: Tuple[RebarCatalogCandidate, ...] = ()
    enumeration_failed = False
    if as_design is None:
        # The design stage did not produce a target area, so the catalog has
        # nothing to enumerate against.
        enumeration_failed = True
    else:
        try:
            candidates = enumerate_rebar_candidates(
                target_area_mm2=as_design,
                min_bars=min_bars,
                max_bars=max_bars,
                allow_mixed_two_sizes=allow_mixed_two_sizes,
                max_excess_ratio=max_excess_ratio,
            )
        except ValueError as exc:
            enumeration_failed = True
            design_stage_diagnostics.append(
                EngineeringDiagnostic(
                    code="ENUMERATION_ERROR",
                    severity=DiagnosticSeverity.ERROR,
                    message=str(exc),
                )
            )

    if not candidates and not enumeration_failed:
        design_stage_diagnostics.append(
            EngineeringDiagnostic(
                code="NO_CANDIDATES_FOUND",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    f"No rebar combinations found for target As={as_design:.2f} mm2 "
                    f"with min_bars={min_bars}, max_bars={max_bars}, "
                    f"max_excess_ratio={max_excess_ratio}. Try relaxing constraints."
                ),
            )
        )

    if is_check_mode:
        # Check mode: the subject of every mandatory check is the caller's own
        # as-installed layout, and nothing else.
        #
        # The catalog enumeration is provenance only in check mode: it produced
        # ``as_design_mm2`` and a list of design PROPOSALS, but a proposal was
        # never built, so it must never be the subject of a check and it must
        # never be attached to a check result as the arrangement that was
        # checked. The per-candidate trace steps below already evaluate the
        # caller's groups, cover and area (see ``groups_for_spacing`` and
        # ``capacity_as_provided``), so attaching a catalog candidate to them
        # produced a result whose ``candidate`` named one arrangement while
        # every check in it described another: the machine-readable output
        # then advertised arrangements that were never built as verified and
        # compliant, and the checks_summary tallied the same layout once per
        # proposal.
        #
        # The carrier mirrors the caller's own groups, so ``results`` and
        # ``candidates`` stay parallel and ordered, every per-candidate trace
        # step and the report's ``per_candidate_checks`` describe the layout
        # that was actually verified, and the design-stage provenance remains
        # visible through ``as_design_mm2`` and the design-stage diagnostics.
        # The carrier is not a design proposal.
        candidates = (
            _caller_layout_carrier(caller_groups, target_area_mm2=as_design),
        )
    elif not candidates:
        return DesignOrchestrationResult(
            as_design_mm2=as_design,
            candidates=candidates,
            results=(),
            compliant_candidates=(),
            is_finalizable=False,
            # No candidate was enumerated, so no mandatory check produced a
            # verdict. The blocker is produced by the same single expression
            # of the finalization gate that every other path uses, so the
            # report can never show is_finalizable=False with no reason.
            finalization_blockers=_finalization_blockers(
                results=(),
                shear_compliant=None,
                shear_domain=None,
                is_check_mode=False,
                anchorage_verified=None,
                recommended_candidate=None,
            ),
            flexural_extension_step=flexural_extension_step,
            inputs=input_snapshot,
            diagnostics=tuple(design_stage_diagnostics),
        )

    # ---- Step 4–5: evaluate each candidate ----------------------------------
    all_results: List[CandidateComplianceResult] = []
    ld_steps_list: List[CalculationTraceStep] = []
    compliant: List[RebarCatalogCandidate] = []
    # The compliant *results* (not just their candidates) are kept so that the
    # ranking can read the candidate-specific effective depth and the
    # candidate-specific capacity margin from each candidate's own capacity
    # trace step. The two lists are parallel and in the same order.
    compliant_results: List[CandidateComplianceResult] = []

    # In check mode the caller has supplied explicit tension_rebar_groups
    # representing the actual as-installed layout. Those groups must be used
    # for all per-candidate detailing checks (spacing, cover, rect_tie) so
    # that the check verifies the supplied layout, not the catalog-generated
    # candidate. In design mode (no caller groups) each candidate is evaluated
    # on its own.

    # Pre-compute geometry once (same bw, h, cover etc.)
    # The only per-candidate change is the tension_rebar_groups.
    for candidate in candidates:
        cand_geom = _make_candidate_geometry(
            geometry, candidate,
            fallback_stirrup_diameter_mm=provided_tie_diameter_mm,
        )

        # In check mode, use the caller-supplied layout for detailing checks
        # so that the check verifies the actual as-installed reinforcement.
        # In design mode, use the catalog candidate's groups.
        groups_for_spacing = caller_groups if is_check_mode else candidate.groups
        groups_for_rect_tie = caller_groups if is_check_mode else candidate.groups
        max_db = float(
            max(g.bar_diameter_mm for g in groups_for_spacing)
        )
        # Compute actual clear spacing from geometry for a more accurate check.
        # Multi-layer layouts are unsupported for the single-layer spacing
        # derivation; short-circuit to an explicit blocked result rather than
        # computing a misleading single-layer value.
        if is_check_mode and any(
            g.layer_index != 1 for g in groups_for_spacing
        ):
            spacing_step = CalculationTraceStep.from_rule(
                RULE_BG_DETAIL_LONG_SPACING_001,
                normalized_inputs={
                    "bw_mm": cand_geom.bw_mm,
                    "h_mm": cand_geom.h_mm,
                    "max_bar_diameter_mm": max_db,
                    "aggregate_size_mm": aggregate_size_mm,
                    "provided_clear_spacing_mm": None,
                    "is_bundled": cand_geom.is_bundled,
                    "is_shotcrete": False,
                },
                intermediate_values={"bar_count": float(
                    sum(g.bar_count for g in groups_for_spacing)
                )},
                final_result=None,
                unit="mm",
                outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
                diagnostics=(
                    EngineeringDiagnostic(
                        code="MULTI_LAYER_SPACING_UNSUPPORTED",
                        severity=DiagnosticSeverity.BLOCK,
                        message=(
                            "BG-DETAIL-LONG-SPACING-001 (Clause 9-21-2-1-1) "
                            "is verified only for a single horizontal layer. "
                            "Multi-layer longitudinal bar arrangements require "
                            "layer-by-layer spacing analysis that is not "
                            "integrated in this orchestration stage."
                        ),
                        rule_id=RULE_BG_DETAIL_LONG_SPACING_001.rule_id,
                        field_name="tension_rebar_groups",
                    ),
                ),
                message=(
                    "UNVERIFIED_RULE_BLOCKED: multi-layer longitudinal bar "
                    "arrangement is not supported for single-layer clear "
                    "spacing evaluation."
                ),
            )
        else:
            provided_spacing = _compute_clear_horizontal_spacing_mm(
                bw_mm=cand_geom.bw_mm,
                clear_cover_mm=cand_geom.clear_cover_mm,
                stirrup_diameter_mm=cand_geom.stirrup_diameter_mm,
                groups=groups_for_spacing,
            )
            spacing_step = evaluate_longitudinal_bar_clear_spacing(
                cand_geom,
                max_bar_diameter_mm=max_db,
                aggregate_size_mm=aggregate_size_mm,
                provided_clear_spacing_mm=provided_spacing,
                is_bundled=cand_geom.is_bundled if cand_geom.is_bundled is not None else False,
                jurisdiction_mode=jurisdiction_mode,
            )

        # --- Minimum flexural reinforcement (BG-FLEX-MIN-001) ---------------
        # The minimum-steel floor is a property of the PROVIDED section, and
        # As,min is LINEAR in d (Mabhas 9 Clauses 9-11-5-1-1 / 9-11-5-1-2:
        #
        #     As,min = max(0.25 * sqrt(f'c) * bw * d / fy, 1.4 * bw * d / fy)
        #
        # The design stage evaluates that floor ONCE, at the preliminary
        # design depth, and freezes it into the enumeration target. A
        # candidate whose OWN effective depth is deeper than the design depth
        # - a smaller bar diameter, hence a tension centroid further from the
        # compression face - has a LARGER As,min at its own depth, so the
        # design-stage floor is not the floor that applies to it.
        #
        # The floor is therefore re-evaluated here, per candidate, on the
        # CANDIDATE's own geometry (the same candidate-specific geometry the
        # capacity check uses) and with the candidate's own provided steel
        # area. The verified rule is applied unchanged: the same equation,
        # the same applicability conditions (fy <= 550 MPa, the flanged
        # flange-in-tension block) and the same Clause 9-11-5-1-3 waiver,
        # which the rule itself reports as EXEMPT when the provided steel is
        # at least one third greater than the reinforcement required by
        # analysis. When the analysis demand is not available the waiver
        # cannot be claimed and the strict comparison applies (fail-closed).
        #
        # The provided area is taken from the geometry's own bar groups (the
        # candidate's groups in design mode, the caller's groups in check
        # mode), so the check always applies to the steel that would
        # actually be placed.
        min_reinforcement_step = evaluate_minimum_flexural_reinforcement(
            cand_geom,
            concrete,
            rebar,
            as_required_by_analysis_mm2=as_required_by_analysis_mm2,
            require_provided_rebar=True,
            jurisdiction_mode=jurisdiction_mode,
        )

        # --- Cover check ---
        cover_step = evaluate_beam_cover(
            cand_geom,
            exposure=coverage_exposure,
            member_class=cover_member_class,
            reinforcement_type=cover_reinforcement_type,
            cover_bar_diameter_mm=max_db,
            jurisdiction_mode=jurisdiction_mode,
        )

        # --- Capacity check ---
        # In check mode, use the caller's actual reinforcement area so that
        # the effective depth and As_provided refer to the same layout. In
        # design mode, each candidate's own area is evaluated against the
        # caller's depth.
        capacity_as_provided = (
            None if is_check_mode else candidate.total_area_mm2
        )
        capacity_step = evaluate_mabhas9_flexural_capacity(
            cand_geom,
            concrete,
            rebar,
            as_provided_mm2=capacity_as_provided,
            mu_nmm=mu_nmm,
            require_design_inputs=False,
            jurisdiction_mode=jurisdiction_mode,
        )

        # --- BG-TRANS-RECT-TIE-001: unrestrained longitudinal bar
        # spacing (Clause 9-21-6-2-4-ب, PDF p. 467 / Printed p. 447).
        # Computes the governing clear spacing of the most distant interior
        # bar to the nearest corner-restrained bar. NOT_APPLICABLE for n <= 2
        # (all bars corner-restrained); UNVERIFIED_RULE_BLOCKED for unsupported
        # layouts (multi-layer, bundled, missing geometry).
        rect_tie_step = _evaluate_rect_tie_unrestrained_bar_spacing(
            bw_mm=cand_geom.bw_mm,
            clear_cover_mm=cand_geom.clear_cover_mm,
            stirrup_diameter_mm=cand_geom.stirrup_diameter_mm,
            candidate_groups=groups_for_rect_tie,
            is_bundled=cand_geom.is_bundled,
            jurisdiction_mode=jurisdiction_mode,
        )

        # Determine compliance: PASS on ALL mandatory checks.
        # The rectangular-tie unrestrained-bar spacing check
        # (BG-TRANS-RECT-TIE-001, Clause 9-21-6-2-4-ب) is a verified Mabhas 9
        # code rule and is therefore a GATING check, not an optional
        # diagnostic. A candidate whose rect_tie check is FAIL,
        # INVALID_INPUT, UNVERIFIED_RULE_BLOCKED, or JURISDICTION_BLOCKED is
        # NOT compliant, even if spacing, cover, and capacity all PASS.
        # Development length (ld_check) and shear are NOT part of this
        # verdict; they are reported separately.
        _rt_outcome = (
            rect_tie_step.outcome
            if rect_tie_step is not None
            else EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        )
        # NOT_APPLICABLE is a satisfied outcome: with n <= 2 longitudinal bars
        # every bar is corner-restrained by the rectangular tie bend, so
        # sub-clause (ب) of Clause 9-21-6-2-4 has no unrestrained bar to
        # check. It is treated as satisfied, exactly as check_verdict and
        # _is_finalizable treat it.
        #
        # The minimum-reinforcement step (BG-FLEX-MIN-001) is a GATING check
        # on the same footing as the capacity check: a candidate that
        # provides less steel than the minimum required at its OWN effective
        # depth is not compliant, even when its flexural capacity check
        # passes. PASS (the provided steel meets As,min) and EXEMPT (the
        # verified Clause 9-11-5-1-3 waiver applies) are the satisfied
        # outcomes; every other outcome - FAIL, INVALID_INPUT,
        # UNVERIFIED_RULE_BLOCKED, JURISDICTION_BLOCKED - fails closed.
        _min_outcome = min_reinforcement_step.outcome
        _min_satisfied = _min_outcome in (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
        )
        is_compliant = (
            spacing_step.outcome == EvaluationOutcome.PASS
            and cover_step.outcome == EvaluationOutcome.PASS
            and capacity_step.outcome == EvaluationOutcome.PASS
            and _min_satisfied
            and (
                _rt_outcome in _SUCCESSFUL_OUTCOMES
                or _rt_outcome == EvaluationOutcome.NOT_APPLICABLE
            )
        )

        # --- Development-length check (Clause 9-21-3) ----------------------
        # In check mode, use the caller's actual bar groups and spacing so
        # that the development-length evaluation is consistent with the
        # supplied layout. In design mode, use the catalog candidate.
        #
        # The evaluation is LAYOUT-level: a layout may contain more than one
        # bar diameter. The verified per-bar rule (BG-DEV-LENGTH-TENSION-001,
        # Eq. 9-21-1) is applied once per distinct diameter with that
        # diameter's own equivalent clear spacing (the synthetic input that
        # reproduces the conservative mixed-group confinement bound), and the
        # layout's development length is the largest of the per-diameter
        # results — the combination Mabhas 9 itself applies to
        # different-diameter bars in Clauses 9-21-4-2 and 9-21-4-5-2. See
        # `engine.development_length_layout_mabhas9` for the derivation.
        #
        # A uniform layout is delegated to the verified per-bar evaluator
        # unchanged, so its development length is exactly what it was before.
        if is_check_mode:
            ld_groups = caller_groups
        else:
            ld_groups = candidate.groups
        # Compute caller-derived spacing for check mode; reuse provided_spacing
        # otherwise.
        if is_check_mode:
            ld_clear_spacing = _compute_clear_horizontal_spacing_mm(
                bw_mm=cand_geom.bw_mm,
                clear_cover_mm=cand_geom.clear_cover_mm,
                stirrup_diameter_mm=cand_geom.stirrup_diameter_mm,
                groups=groups_for_spacing,
            )
        else:
            ld_clear_spacing = provided_spacing
        # Use orchestration-level inputs if provided, otherwise fall back to
        # the domain-model values (which may be None). The development-length
        # evaluator requires steel_grade, concrete_weight_class, coating_class,
        # and top_bar_placement as REQUIRED typed inputs; they are never
        # silently assumed.
        ld_step = evaluate_layout_development_length(
            groups=ld_groups,
            clear_spacing_mm=ld_clear_spacing,
            concrete_cover_mm=geometry.clear_cover_mm,
            yield_stress_mpa=rebar.fy_mpa,
            concrete_strength_mpa=concrete.fc_prime_mpa,
            steel_grade=(
                steel_grade if steel_grade is not None else rebar.steel_grade
            ),
            concrete_weight_class=(
                concrete_weight_class
                if concrete_weight_class is not None
                else concrete.concrete_weight_class
            ),
            coating_class=(
                coating_class if coating_class is not None else rebar.coating_class
            ),
            top_bar_placement=(
                top_bar_placement
                if top_bar_placement is not None
                else geometry.top_bar_placement
            ),
            apply_k_tr=False,
            # The arrangement metadata is passed in, not inferred: the layout
            # evaluator blocks a bundled layout explicitly, because the bundle
            # equivalent diameter of Clause 9-21-5-6 and the bundle
            # development-length multipliers of Clause 9-21-5-7 are not
            # integrated into it.
            is_bundled=cand_geom.is_bundled,
            jurisdiction_mode=jurisdiction_mode,
        )

        # --- Candidate-specific flexural-cutoff comparison -------------------
        # Clause 9-11-6-2-4 (BG-FLEX-EXT-001, VERIFIED) requires the CONTINUED
        # tension bars to provide at least l_d beyond the point where the cut
        # or bent bars are no longer required for flexure.
        #
        # The beam-level step above compares the caller's declared available
        # extension against a caller-supplied l_d. That comparison is complete
        # on its own, but it says nothing about the arrangement the engine
        # actually recommends: the supplied l_d may belong to a different bar
        # (a different diameter, a different cover or clear spacing) than the
        # recommended arrangement's own bars. This step closes that gap for
        # the ONE case whose datum and acceptance criterion are both
        # established: the arrangement's OWN verified development length
        # (BG-DEV-LENGTH-TENSION-001, Eq. 9-21-1) against the caller's
        # declared available extension, in millimetres.
        #
        # It is reported, not gated, because the applicability condition is
        # not established by the caller: the comparison applies when the
        # continued bars ARE the arrangement's bars, and the engine has no
        # input that says so. A FAIL here is therefore a finding to be
        # resolved by the designer, not a reason to reject the arrangement.
        #
        # The step is absent (not evaluated) when the caller declared no
        # available extension, or when the arrangement's own development
        # length could not be computed (mixed diameter, or the typed inputs
        # the development-length evaluator requires are absent). It is never
        # reported as PASS in those cases.
        flexural_extension_candidate_step: Optional[CalculationTraceStep] = None
        if flexural_extension_provided_mm is not None:
            candidate_ld_mm = (
                ld_step.final_result
                if ld_step.outcome == EvaluationOutcome.COMPUTED
                else None
            )
            if candidate_ld_mm is not None:
                flexural_extension_candidate_step = (
                    evaluate_flexural_extension_beyond_cutoff(
                        provided_extension_beyond_cutoff_mm=(
                            flexural_extension_provided_mm
                        ),
                        required_development_length_mm=candidate_ld_mm,
                        jurisdiction_mode=jurisdiction_mode,
                    )
                )

        # --- Support anchorage of the arrangement's own bars -----------------
        # Clause 9-11-6-3-3 (BG-ANCH-SUPPORT-001, VERIFIED): the available
        # embedment of positive flexural bars at a simple support is
        #
        #     L_available = k * M_n / V_u + l_a
        #
        # where M_n is the arrangement's own nominal flexural strength (all
        # reinforcement yielding at the section, printed p. 206), V_u is the
        # ultimate shear at the section, l_a is the caller-declared placement
        # length from the support axis to the bar end, and k = 1.3 for bar
        # ends confined by the compressive reaction at the support (item
        # (الف)) or 1.0 otherwise (item (ب), in the direction corrected by the
        # official errata item 20).
        #
        # Nothing here is derived from bw, h, d or cover: l_a and the
        # confinement state are explicit caller inputs. The step is absent
        # (not evaluated, never PASS) when l_a was not declared, or when the
        # support type is not explicitly SIMPLE (BG-ANCH-SUPPORT-001 applies
        # only to simple supports per Clause 9-11-6-3-3).
        support_anchorage_step: Optional[CalculationTraceStep] = None
        if support_type is SupportContinuationType.SIMPLE:
            if support_anchorage_placement_length_mm is not None:
                candidate_ld_for_anchorage_mm = (
                    ld_step.final_result
                    if ld_step.outcome == EvaluationOutcome.COMPUTED
                    else None
                )
                raw_mn_nmm = capacity_step.intermediate_values.get("mn_nmm")
                candidate_mn_nmm = (
                    float(raw_mn_nmm)
                    if isinstance(raw_mn_nmm, (int, float))
                    else None
                )
                if candidate_ld_for_anchorage_mm is None:
                    # The clause needs the arrangement's own l_d. Without it the
                    # comparison cannot be formed, and reporting "missing input"
                    # would blame the caller for a development-length block that
                    # happened upstream. Report the real cause instead.
                    support_anchorage_step = CalculationTraceStep.from_rule(
                        RULE_BG_ANCH_SUPPORT_001,
                        normalized_inputs={
                            "support_placement_length_mm": (
                                support_anchorage_placement_length_mm
                            ),
                            "bar_ends_confined_by_support_reaction": (
                                support_anchorage_bar_ends_confined
                            ),
                            "required_development_length_mm": None,
                            "nominal_moment_capacity_nmm": candidate_mn_nmm,
                            "ultimate_shear_n": vu_n,
                        },
                        intermediate_values={},
                        final_result=None,
                        unit="mm",
                        outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
                        diagnostics=(
                            EngineeringDiagnostic(
                                code=(
                                    "SUPPORT_ANCHORAGE_DEVELOPMENT_LENGTH_"
                                    "UNAVAILABLE"
                                ),
                                severity=DiagnosticSeverity.BLOCK,
                                message=(
                                    "Clause 9-11-6-3-3 compares l_d with the "
                                    "available embedment k*M_n/V_u + l_a, but this "
                                    "arrangement's own development length was not "
                                    "computed, so the comparison cannot be formed "
                                    "-> BLOCKED. Resolve the development-length "
                                    "step first (it needs the typed material "
                                    "classifications and the bundling state)."
                                ),
                                rule_id=RULE_BG_ANCH_SUPPORT_001.rule_id,
                                field_name="required_development_length_mm",
                            ),
                        ),
                        message=(
                            "UNVERIFIED_RULE_BLOCKED: the arrangement's own "
                            "development length is unavailable, so the Clause "
                            "9-11-6-3-3 support-anchorage comparison was not "
                            "formed."
                        ),
                    )
                else:
                    support_anchorage_step = evaluate_support_anchorage(
                        required_development_length_mm=(
                            candidate_ld_for_anchorage_mm
                        ),
                        nominal_moment_capacity_nmm=candidate_mn_nmm,
                        ultimate_shear_n=vu_n,
                        support_placement_length_mm=(
                            support_anchorage_placement_length_mm
                        ),
                        bar_ends_confined_by_support_reaction=(
                            support_anchorage_bar_ends_confined
                        ),
                        jurisdiction_mode=jurisdiction_mode,
                    )
        elif support_anchorage_placement_length_mm is not None:
            # INTERIOR, missing, or invalid support_type, but the caller
            # supplied anchorage inputs. Fail closed: the rule applies only to
            # simple supports, so the comparison is explicitly blocked.
            #
            # ``support_type`` is annotated ``Optional[SupportContinuationType]``,
            # but Python does not enforce annotations at runtime: an untyped
            # caller (a JSON request body, a UI binding, a script) can pass any
            # value. The ``isinstance`` check below therefore runs before the
            # enum comparison, so a non-null value that is not a
            # SupportContinuationType member is rejected as invalid input and
            # is never assumed to be SIMPLE.
            if support_type is None:
                diag_code = "MISSING_SUPPORT_TYPE"
                diag_message = (
                    "BG-ANCH-SUPPORT-001 requires an explicit support_type "
                    "(SupportContinuationType.SIMPLE) to determine "
                    "applicability. Support type is missing."
                )
                step_message = (
                    "UNVERIFIED_RULE_BLOCKED: support_type is required to "
                    "evaluate BG-ANCH-SUPPORT-001."
                )
            elif isinstance(support_type, SupportContinuationType):
                # Only INTERIOR can reach this branch: SIMPLE was handled by
                # the enclosing ``if`` and the enum has exactly two members.
                diag_code = "SUPPORT_ANCHORAGE_NOT_SIMPLE_SUPPORT"
                diag_message = (
                    "BG-ANCH-SUPPORT-001 applies only to simple supports. "
                    "The support type is INTERIOR."
                )
                step_message = (
                    "UNVERIFIED_RULE_BLOCKED: BG-ANCH-SUPPORT-001 applies "
                    "only to simple supports."
                )
            else:
                # Unreachable through the type system; reachable at runtime
                # from an untyped caller. Never assumed to be SIMPLE.
                diag_code = "INVALID_SUPPORT_TYPE"  # type: ignore[unreachable]
                diag_message = (
                    "support_type must be a SupportContinuationType member "
                    "(SIMPLE or INTERIOR) or None; got "
                    f"{support_type!r}. The value is never assumed to be "
                    "SIMPLE."
                )
                step_message = (
                    "UNVERIFIED_RULE_BLOCKED: support_type is invalid, so "
                    "BG-ANCH-SUPPORT-001 was not evaluated."
                )
            support_anchorage_step = CalculationTraceStep.from_rule(
                RULE_BG_ANCH_SUPPORT_001,
                normalized_inputs={
                    "support_placement_length_mm": (
                        support_anchorage_placement_length_mm
                    ),
                    "bar_ends_confined_by_support_reaction": (
                        support_anchorage_bar_ends_confined
                    ),
                    "support_type": (
                        support_type.value
                        if isinstance(support_type, SupportContinuationType)
                        else (
                            None
                            if support_type is None
                            else repr(support_type)
                        )
                    ),
                },
                intermediate_values={},
                final_result=None,
                unit="mm",
                outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
                diagnostics=(
                    EngineeringDiagnostic(
                        code=diag_code,
                        severity=DiagnosticSeverity.BLOCK,
                        message=diag_message,
                        rule_id=RULE_BG_ANCH_SUPPORT_001.rule_id,
                        field_name="support_type",
                    ),
                ),
                message=step_message,
            )

        # Identify first blocking/failing reason (for diagnostics)
        block_reason: Optional[str] = None
        for step, label in [
            (spacing_step, "spacing"),
            (cover_step, "cover"),
            (capacity_step, "capacity"),
            # BG-TRANS-RECT-TIE-001 is an additional transverse-reinforcement
            # check; it does not change is_compliant (which reflects flexural
            # detail + capacity only), but its outcome is recorded as a blocker
            # for diagnostics.
            (rect_tie_step, "rect_tie_unrestrained"),
        ]:
            if step.outcome not in (
                EvaluationOutcome.PASS,
                EvaluationOutcome.NOT_APPLICABLE,
            ):
                block_reason = f"{label}: {step.message}"
                break
        if block_reason is None and not _min_satisfied:
            # BG-FLEX-MIN-001 is a GATING check (see is_compliant above). It
            # is evaluated after the other steps so that the reported reason
            # for a candidate that fails several checks keeps naming the
            # same first failure as before this check existed. EXEMPT (the
            # verified Clause 9-11-5-1-3 waiver) is a satisfied outcome and
            # is therefore never a blocking reason.
            block_reason = f"min_reinforcement: {min_reinforcement_step.message}"

        cr = CandidateComplianceResult(
            candidate=candidate,
            spacing_check=spacing_step,
            cover_check=cover_step,
            capacity_check=capacity_step,
            is_compliant=is_compliant,
            block_reason=block_reason,
            ld_check=ld_step,
            rect_tie_unrestrained_check=rect_tie_step,
            min_reinforcement_check=min_reinforcement_step,
            flexural_extension_check=flexural_extension_candidate_step,
            support_anchorage_check=support_anchorage_step,
        )
        all_results.append(cr)
        ld_steps_list.append(ld_step)
        if is_compliant:
            compliant.append(candidate)
            compliant_results.append(cr)

    # ---- Enumeration-bound disclosure ------------------------------------
    # The catalog enumeration is bounded by ``max_bars`` and
    # ``max_excess_ratio``. Those are search bounds, not engineering
    # constraints, so a search that finds no compliant arrangement must not
    # be presented as "no arrangement exists". The probe re-enumerates with
    # each bound relaxed in turn and reports what was left unevaluated.
    bounded_search_diag: Optional[EngineeringDiagnostic] = None
    if not is_check_mode and not compliant and as_design is not None:
        bounded_search_diag = _bounded_enumeration_report(
            target_area_mm2=as_design,
            min_bars=min_bars,
            max_bars=max_bars,
            allow_mixed_two_sizes=allow_mixed_two_sizes,
            max_excess_ratio=max_excess_ratio,
            bounded_labels=[c.label for c in candidates],
        )

    # ---- Select recommended candidate (design mode only) ------------------
    # Policy: beam-design workflows need a single actionable candidate.
    #
    # The governing policy is the approved project rule **BG-PROJ-SEL-001**,
    # recorded in `docs/OPTIMIZATION_SPEC.md` and referenced from
    # `docs/DESIGN_RULES.md`. It is a **project-level software-design
    # preference**, NOT a Mabhas 9 requirement and NOT a universal rule of
    # Mostofinejad: no Mabhas 9 clause specifies minimum bars, maximum excess,
    # diameter preference or any comparable tie-breaker among arrangements
    # that all pass the mandatory checks.
    #
    #   Gate (non-negotiable, unchanged): only arrangements that pass EVERY
    #   applicable mandatory check (longitudinal clear spacing, concrete
    #   cover, forward capacity AND the Clause 9-11-2-3 ductility limit at
    #   the candidate's own effective depth and own provided steel area, the
    #   minimum flexural reinforcement floor BG-FLEX-MIN-001 at the
    #   candidate's own effective depth, and rectangular-tie unrestrained-bar
    #   spacing) are eligible. A candidate that fails any of them is never
    #   recommended.
    #
    #   Preference (lexicographic, applied only to the eligible set):
    #     (1) smallest excess steel area over the required area;
    #     (2) fewest bars;
    #     (3) largest candidate-specific capacity margin (phi*Mn at the
    #         candidate's own effective depth, minus Mu);
    #     (4) single bar diameter;
    #     (5) fewest diameter groups, then fewest layers;
    #     (6) the group tuple (final deterministic tie-break).
    #
    #   Rationale for (1): the least steel that satisfies the same demand and
    #   the same verified checks. This is a STEEL-AREA criterion, not a money
    #   criterion: no cost model exists, so no cost claim is made.
    #   Rationale for (2): constructibility - fewer bars to place, fewer bars
    #   for the tie to restrain, less congestion. At equal steel area this
    #   rule TRADES VERIFIED CAPACITY MARGIN FOR CONSTRUCTION EASE, because
    #   fewer and larger bars place the tension centroid further from the
    #   compression face and therefore give a SMALLER effective depth, lever
    #   arm and verified capacity (for the equal-area pair 2Phi36 and 8Phi18,
    #   both 2035.7520 mm2, 2Phi36 at d = 432 mm gives phi*Mn = 291.53e6
    #   N*mm against 8Phi18 at d = 441 mm giving phi*Mn = 298.12e6 N*mm).
    #   The trade never affects compliance - both arrangements have already
    #   passed the forward capacity check at their own effective depth - and
    #   the traded margin is reported in the selection rationale.
    #   Rationale for (3): prefer verified reserve over a bare pass; it is
    #   the only criterion that reads a candidate-specific computed quantity
    #   other than the area.
    #   Rationale for (4): a single diameter is easier to order, cut and
    #   place (Mostofinejad Example 5-5, printed p. 202: "it is better for
    #   ease of construction to use one bar diameter as much as possible.
    #   Therefore one can also use the option 3Phi28 = 1847 mm2 as a
    #   practical design"). It is a preference applied when the engineering
    #   outcomes above are otherwise comparable - NOT a categorical
    #   prohibition on mixed diameters.
    #
    # Source fidelity note: the Mostofinejad examples do NOT present 7Phi18.
    # Example 5-5 selects 2Phi25+1Phi30 = 1689 mm2 and offers 3Phi28 = 1847
    # mm2 as the uniform-diameter practical alternative; Example 5-6 selects
    # 4Phi30 (main) and 3Phi36 (alternative). The engine's objective is a
    # project preference informed by those examples, not a reproduction of
    # them.
    #
    # The ranking key is computed HERE, explicitly, through
    # `_candidate_ranking_key` - the single, testable location of the policy
    # - rather than inherited from the catalog's sort order: the
    # recommendation must not depend on an incidental implementation detail
    # of another module.
    #
    # ``compliant`` includes the rectangular-tie unrestrained-bar spacing
    # check (BG-TRANS-RECT-TIE-001, Clause 9-21-6-2-4) as a gating check, so
    # the selection below never recommends a candidate whose rect_tie check
    # FAILs or is BLOCKED.
    #
    # The recommendation is computed here - before the shear design checks -
    # because the continuous shear domain (Step 7) needs the recommended
    # longitudinal bar diameter to resolve the general tie rules
    # (BG-TRANS-TIE-DIA-001 / BG-TRANS-TIE-SPACING-001) for non-seismic
    # frames. In check mode there is no enumerated design to recommend, so
    # ``recommended`` stays None and the domain falls back to the
    # caller-supplied geometry.
    recommended: Optional[RebarCatalogCandidate] = None
    selection_rationale: Optional[CandidateSelectionRationale] = None
    mixed_diameter_withheld_diag: Optional[EngineeringDiagnostic] = None
    if not is_check_mode and compliant:

        def _ranking_key(
            item: CandidateComplianceResult,
        ) -> Tuple[float, int, float, int, int, int, Tuple[Tuple[float, int], ...]]:
            """Sort key of a compliant candidate under BG-PROJ-SEL-001."""
            _, _, margin = _candidate_capacity_metrics(item, mu_nmm=mu_nmm)
            return _candidate_ranking_key(
                item.candidate, capacity_margin_nmm=margin
            )

        ranked = sorted(compliant_results, key=_ranking_key)
        eligible: List[CandidateComplianceResult] = []
        withheld: List[CandidateComplianceResult] = []
        for item in ranked:
            if _candidate_recommendation_block_reason(item.candidate) is None:
                eligible.append(item)
            else:
                withheld.append(item)
        if eligible and as_design is not None:
            recommended = eligible[0].candidate
            # Quantify what the search bounds may have hidden from the
            # ranking (see _bounded_search_sensitivity). The bar-count bound
            # truncates the policy's primary criterion systematically, so the
            # report must carry the number rather than a bare caveat.
            (
                hidden_count,
                hidden_lowest_area,
                hidden_examples,
                probe_max_bars,
            ) = _bounded_search_sensitivity(
                target_area_mm2=as_design,
                min_bars=min_bars,
                max_bars=max_bars,
                allow_mixed_two_sizes=allow_mixed_two_sizes,
                max_excess_ratio=max_excess_ratio,
                recommended_area_mm2=recommended.total_area_mm2,
                bounded_labels=[c.label for c in candidates],
            )
            selection_rationale = _build_selection_rationale(
                ranked=ranked,
                eligible=eligible,
                withheld=withheld,
                compliant=compliant,
                total_candidates=len(candidates),
                target_area_mm2=as_design,
                mu_nmm=mu_nmm,
                min_bars=min_bars,
                max_bars=max_bars,
                max_excess_ratio=max_excess_ratio,
                allow_mixed_two_sizes=allow_mixed_two_sizes,
                bounds_hidden_lower_excess_count=hidden_count,
                bounds_hidden_lowest_area_mm2=hidden_lowest_area,
                bounds_hidden_examples=hidden_examples,
                bounds_probe_max_bars=probe_max_bars,
            )
        if withheld:
            # The policy ranked these arrangements, but the model cannot
            # verify them, so they are withheld from the recommendation. The
            # disclosure names them and says why.
            mixed_diameter_withheld_diag = EngineeringDiagnostic(
                code="CANDIDATE_SELECTION_LAYOUT_WITHHELD",
                severity=DiagnosticSeverity.WARNING,
                message=(
                    f"{len(withheld)} compliant arrangement(s) were ranked by "
                    "the candidate-selection policy but are WITHHELD from the "
                    "recommendation: the model cannot verify them with its "
                    "current rules. Examples: "
                    f"{', '.join(item.candidate.label for item in withheld[:4])}."
                    + (
                        " The best arrangement that the model CAN verify was "
                        "recommended instead."
                        if eligible
                        else " No compliant arrangement that the model can "
                        "verify is left, so NO recommendation is made."
                    )
                ),
                rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                field_name="tension_rebar_groups",
            )

    # Design-assumption versus candidate-geometry diagnostic
    # Compare caller's explicit geometry.d_effective_mm with recommended candidate's
    # resolved physical effective depth when both are available and in design mode.
    # Emit a single WARNING-level diagnostic into the orchestration-level
    # diagnostics collection when they differ beyond the documented numerical
    # tolerance. Does not block, change calculations, or alter compliance.
    conflict_diag: Optional[EngineeringDiagnostic] = None
    if not is_check_mode and recommended is not None and geometry.d_effective_mm is not None:
        candidate_geom = _make_candidate_geometry(
            geometry, recommended,
            fallback_stirrup_diameter_mm=provided_tie_diameter_mm,
        )
        d_resolution = resolve_effective_depth(candidate_geom)
        if d_resolution.is_valid and d_resolution.d_mm is not None:
            explicit_d = geometry.d_effective_mm
            candidate_d = d_resolution.d_mm
            if abs(explicit_d - candidate_d) > 1e-6:
                conflict_diag = EngineeringDiagnostic(
                    code="CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY",
                    severity=DiagnosticSeverity.WARNING,
                    message=(
                        f"Design assumption d_effective_mm={explicit_d:.3f} mm "
                        f"(source: EXPLICIT_D) conflicts with recommended candidate "
                        f"resolved physical effective depth={candidate_d:.3f} mm "
                        f"(source: {d_resolution.source}) for candidate "
                        f"{recommended}."
                    ),
                )

    # The shear path and the continuous shear domain receive the recommended
    # candidate's tension area rather than as_design (required steel). This
    # ensures rho_w in the detailed Vc equation and (Av/s)_req are computed
    # from the actual longitudinal reinforcement the design would place, not
    # the bare As,req floor that could be far below the candidate's area. When
    # no recommended candidate exists the fallback remains the existing behavior.
    #
    # In check mode the layout under verification is the caller's own, so the
    # longitudinal tension area is the area the caller actually provided —
    # NOT As,design, which is the *required* area of a different (design) task
    # and is unrelated to the section being checked. Using As,design here would
    # make the detailed Vc equation (rho_w = As/(bw*d)) evaluate the shear
    # resistance of a section that was never built. When the caller supplied
    # no groups the provided area is None and the shear evaluator falls back to
    # its own documented behaviour.
    if is_check_mode:
        as_recommended_mm2 = geometry.provided_tensile_area_mm2
    else:
        as_recommended_mm2 = (
            recommended.total_area_mm2
            if recommended is not None
            else as_design
        )

    # ---- Step 6: verified shear design checks (only when vu_n is supplied) --
    # Effective-depth consistency: in design mode the flexural capacity of each
    # candidate is checked against its own candidate-specific effective depth
    # (see _make_candidate_geometry, which forces d_effective_mm=None so the
    # capacity evaluator derives d from the candidate's actual bar geometry).
    # The shear demand and checks must use the SAME depth, so the shear path
    # receives the candidate geometry of the recommended candidate rather than
    # the caller's assumed d_effective_mm. In check mode the caller's explicit
    # d_effective_mm is authoritative and must not be silently replaced, so the
    # original geometry is used unchanged.
    if is_check_mode:
        shear_geometry = geometry
    elif recommended is not None:
        shear_geometry = _make_candidate_geometry(
            geometry, recommended,
            fallback_stirrup_diameter_mm=provided_tie_diameter_mm,
        )
    else:
        shear_geometry = geometry

    # ---- Step 6a: optional deterministic stirrup proposal -------------------
    # The proposer is opt-in: it runs only in design mode, only when no manual
    # layout was supplied (a manual ``stirrups`` layout is authoritative and
    # unchanged), and only when either an explicit candidate collection or a
    # usable continuous shear domain is available. The selected layout is then
    # revalidated by the ordinary Step 6/7 checks below, using the same
    # candidate-derived effective depth, so the proposal can never bypass a
    # mandatory check.
    stirrup_selection: Optional[StirrupSelectionResult] = None
    stirrup_selection_diag: Optional[EngineeringDiagnostic] = None
    if not is_check_mode and vu_n is not None:
        if stirrups is not None:
            if stirrup_candidates is not None:
                stirrup_selection_diag = EngineeringDiagnostic(
                    code="STIRRUP_CANDIDATES_IGNORED_MANUAL_LAYOUT_AUTHORITATIVE",
                    severity=DiagnosticSeverity.WARNING,
                    message=(
                        "A manual stirrup layout was supplied, so the optional "
                        "stirrup candidate collection was not used. Manual input "
                        "remains authoritative."
                    ),
                )
            # Manual layout is authoritative; nothing else to do here.
        elif stirrup_candidates is not None:
            # Caller-supplied candidate collection: evaluate and select.
            stirrup_selection = select_vertical_stirrup_layout(
                shear_geometry,
                concrete,
                rebar,
                candidates=stirrup_candidates,
                vu_n=vu_n,
                aggregate_size_mm=aggregate_size_mm,
                jurisdiction_mode=jurisdiction_mode,
                provided_clear_spacing_mm=provided_clear_spacing_mm,
                longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
                has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
                use_detailed_rho_w_equation=use_detailed_rho_w_equation,
                rho_w=rho_w,
                as_longitudinal_tension_mm2=as_recommended_mm2,
                ag_mm2=ag_mm2,
                nu_n=nu_n,
                required_tie_diameter_mm=provided_tie_diameter_mm,
                required_spacing_s_mm=provided_spacing_s_mm,
            )
            if stirrup_selection.selected is not None:
                stirrups = stirrup_selection.selected
                # P0 propagation for the selected layout: only fill inputs the
                # caller did not supply explicitly.
                if provided_tie_diameter_mm is None:
                    provided_tie_diameter_mm = stirrups.bar_diameter_mm
                if provided_spacing_s_mm is None:
                    provided_spacing_s_mm = stirrups.longitudinal_spacing_s_mm
            else:
                stirrup_selection_diag = EngineeringDiagnostic(
                    code="STIRRUP_SELECTION_NO_ACCEPTABLE_CANDIDATE",
                    severity=DiagnosticSeverity.BLOCK,
                    message=(
                        "The optional stirrup candidate collection produced no "
                        "acceptable layout, so no stirrup arrangement was "
                        "selected. Shear compliance remains unresolved."
                    ),
                )
        else:
            # Auto-proposal: no manual layout and no explicit candidates.
            # Generate a bounded set of candidates from the continuous shear
            # domain, then run the ordinary evaluator over them.
            prelim_shear_checks = _evaluate_shear_design_checks(
                shear_geometry,
                concrete,
                rebar,
                vu_n=vu_n,
                stirrups=None,
                has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
                use_detailed_rho_w_equation=use_detailed_rho_w_equation,
                rho_w=rho_w,
                as_longitudinal_tension_mm2=as_recommended_mm2,
                ag_mm2=ag_mm2,
                nu_n=nu_n,
                jurisdiction_mode=jurisdiction_mode,
            )
            shear_domain = _evaluate_continuous_shear_domain(
                geometry=shear_geometry,
                shear_checks=prelim_shear_checks,
                aggregate_size_mm=aggregate_size_mm,
                jurisdiction_mode=jurisdiction_mode,
                provided_tie_diameter_mm=provided_tie_diameter_mm,
                provided_spacing_s_mm=provided_spacing_s_mm,
                longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
                provided_clear_spacing_mm=provided_clear_spacing_mm,
                recommended_long_bar_diameter_mm=(
                    recommended.groups[0].bar_diameter_mm
                    if recommended is not None and recommended.groups
                    else None
                ),
            )
            proposal_candidates = _select_proposal_from_domain(
                shear_domain,
                shear_geometry,
                concrete,
                rebar,
                vu_n=vu_n,
                aggregate_size_mm=aggregate_size_mm,
                jurisdiction_mode=jurisdiction_mode,
                provided_clear_spacing_mm=provided_clear_spacing_mm,
                longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
                has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
                use_detailed_rho_w_equation=use_detailed_rho_w_equation,
                rho_w=rho_w,
                as_longitudinal_tension_mm2=as_recommended_mm2,
                ag_mm2=ag_mm2,
                nu_n=nu_n,
            )
            if not proposal_candidates:
                # Domain could not produce any candidate (missing bounds or
                # missing clear spacing). Surface diagnostics so the user knows
                # why auto-proposal was not possible, and report NO_CANDIDATE
                # so callers can inspect the selection status uniformly.
                diag_messages = [d.message for d in shear_domain.diagnostics]
                if provided_clear_spacing_mm is None:
                    stirrup_selection_diag = EngineeringDiagnostic(
                        code="STIRRUP_PROPOSAL_MISSING_CLEAR_SPACING",
                        severity=DiagnosticSeverity.BLOCK,
                        message=(
                            "Auto-proposal cannot proceed: the tie clear spacing "
                            "(provided_clear_spacing_mm) is required by "
                            "BG-TRANS-TIE-SPACING-001 and was not supplied. "
                            "Either provide --tie-clear-spacing on the CLI, or "
                            "supply an explicit --stirrup-dia / --stirrup-legs / "
                            "--stirrup-spacing arrangement."
                        ),
                    )
                else:
                    stirrup_selection_diag = EngineeringDiagnostic(
                        code="STIRRUP_PROPOSAL_NO_CANDIDATES_GENERATED",
                        severity=DiagnosticSeverity.BLOCK,
                        message=(
                            "Auto-proposal generated no candidates from the "
                            "continuous shear domain (missing governing bounds, "
                            "blocked diameter step, or all combinations failed "
                            "spacing constraints)."
                            + (
                                f" Diagnostics: {'; '.join(diag_messages[:3])}"
                                if diag_messages
                                else ""
                            )
                        ),
                    )
                stirrup_selection = StirrupSelectionResult(
                    status=StirrupSelectionStatus.NO_CANDIDATE,
                    selected=None,
                    evaluations=(),
                    ranking_rule=_STIRRUP_SELECTION_RANKING_RULE,
                    diagnostics=(stirrup_selection_diag,),
                )
            else:
                stirrup_selection = select_vertical_stirrup_layout(
                    shear_geometry,
                    concrete,
                    rebar,
                    candidates=proposal_candidates,
                    vu_n=vu_n,
                    aggregate_size_mm=aggregate_size_mm,
                    jurisdiction_mode=jurisdiction_mode,
                    provided_clear_spacing_mm=provided_clear_spacing_mm,
                    longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
                    has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
                    use_detailed_rho_w_equation=use_detailed_rho_w_equation,
                    rho_w=rho_w,
                    as_longitudinal_tension_mm2=as_recommended_mm2,
                    ag_mm2=ag_mm2,
                    nu_n=nu_n,
                    required_tie_diameter_mm=provided_tie_diameter_mm,
                    required_spacing_s_mm=provided_spacing_s_mm,
                )
                if stirrup_selection.selected is not None:
                    stirrups = stirrup_selection.selected
                    if provided_tie_diameter_mm is None:
                        provided_tie_diameter_mm = stirrups.bar_diameter_mm
                    if provided_spacing_s_mm is None:
                        provided_spacing_s_mm = stirrups.longitudinal_spacing_s_mm
                else:
                    stirrup_selection_diag = EngineeringDiagnostic(
                        code="STIRRUP_SELECTION_NO_ACCEPTABLE_CANDIDATE",
                        severity=DiagnosticSeverity.BLOCK,
                        message=(
                            "Auto-proposal generated candidates but none passed "
                            "every mandatory shear and transverse-reinforcement "
                            "check. Shear compliance remains unresolved."
                        ),
                    )

    shear_checks: Optional[ShearDesignChecks] = None
    if vu_n is not None:
        shear_checks = _evaluate_shear_design_checks(
            shear_geometry,
            concrete,
            rebar,
            vu_n=vu_n,
            stirrups=stirrups,
            has_minimum_shear_reinforcement=has_minimum_shear_reinforcement,
            use_detailed_rho_w_equation=use_detailed_rho_w_equation,
            rho_w=rho_w,
            as_longitudinal_tension_mm2=as_recommended_mm2,
            ag_mm2=ag_mm2,
            nu_n=nu_n,
            jurisdiction_mode=jurisdiction_mode,
        )

    # Shear compliance is determined solely from the outcomes of the verified shear
    # steps that were actually required for the supplied stirrup geometry.
    # A successful terminal outcome is EvaluationOutcome.PASS or
    # EvaluationOutcome.EXEMPT. COMPUTED outcomes (e.g., basic phi factor
    # without forces, Vc calculation) are informational and do not affect
    # compliance directly. Any FAIL, INVALID_INPUT, UNVERIFIED_RULE_BLOCKED,
    # or JURISDICTION_BLOCKED outcome makes the design non-compliant.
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
            geometry=shear_geometry,
            shear_checks=shear_checks,
            aggregate_size_mm=aggregate_size_mm,
            jurisdiction_mode=jurisdiction_mode,
            provided_tie_diameter_mm=provided_tie_diameter_mm,
            provided_spacing_s_mm=provided_spacing_s_mm,
            longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
            provided_clear_spacing_mm=provided_clear_spacing_mm,
            recommended_long_bar_diameter_mm=(
                recommended.groups[0].bar_diameter_mm
                if recommended is not None and recommended.groups
                else None
            ),
        )

    # --- Integrate transverse-reinforcement domain outcomes into compliance ---
    # ContinuousShearDesignDomain.steps carries the results of all transverse
    # reinforcement evaluators executed above. On a seismic frame with a supplied
    # stirrup arrangement those steps are mandatory: FAIL / INVALID_INPUT means the
    # supplied stirrup geometry cannot be verified against the applicable code, and
    # UNVERIFIED_RULE_BLOCKED means the limit could not be established at all.
    # Either way ``shear_compliant`` must not remain True and the reason must be
    # reported. The gate deliberately does NOT depend on the *current* value of
    # ``shear_compliant``: when a shear check had already failed, the unresolved
    # seismic tie-spacing requirement used to produce no diagnostic at all, leaving
    # the mandatory unresolved rule invisible on the machine-readable channel.
    transverse_governance_diag: Optional[EngineeringDiagnostic] = None
    if (
        continuous_domain is not None
        and stirrups is not None
        and geometry.seismic_frame_type is not None
    ):
        bad_steps = list(_transverse_blocking_steps(continuous_domain.steps))
        if bad_steps:
            shear_compliant = False
            # Deterministic attribution: the first failing step in domain order
            # governs, and its rule_id is reported as the diagnostic's rule_id so
            # the machine-readable attribution and the message agree. The previous
            # wording hard-coded the phrase "the seismic tie-spacing rule" while
            # reporting whichever step happened to be first — the evaluator also
            # runs BG-TRANS-TIE-DIA-001 on the same domain, so a tie-DIAMETER
            # failure was reported as a tie-SPACING failure.
            governing = bad_steps[0]
            step_details = "; ".join(
                f"{s.rule_id} -> {s.outcome.name}"
                + (
                    " (" + ", ".join(d.code for d in s.diagnostics) + ")"
                    if s.diagnostics
                    else ""
                )
                for s in bad_steps
            )
            # Describe the governing outcome accurately. A FAIL is an evaluated
            # code-rule violation of the supplied arrangement — not a missing
            # input — and an UNVERIFIED_RULE_BLOCKED outcome is either a missing
            # input or a rule whose registry status is not executable
            # (VERIFY_PENDING). The latter cannot be resolved by supplying
            # further inputs, so no input list is advertised as a remedy.
            if governing.outcome is EvaluationOutcome.FAIL:
                cause = (
                    "an evaluated code-rule violation of the supplied stirrup "
                    "arrangement, not a missing input"
                )
            elif governing.outcome is EvaluationOutcome.INVALID_INPUT:
                cause = "the evaluator rejected the supplied input as malformed"
            else:
                cause = (
                    "the rule is not executable in its committed registry state "
                    "(its status is not one of the executable statuses), or a "
                    "required input was absent; a rule that is not executable "
                    "cannot be resolved by supplying further inputs"
                )
            transverse_governance_diag = EngineeringDiagnostic(
                code="TRANVERSE_REINFORCEMENT_NOT_VERIFIED",
                severity=DiagnosticSeverity.BLOCK,
                message=(
                    f"Transverse reinforcement was not verified for frame "
                    f"type={geometry.seismic_frame_type!r}: {len(bad_steps)} of "
                    f"{len(continuous_domain.steps)} transverse-reinforcement "
                    f"step(s) in the continuous shear domain did not pass. "
                    f"Failing step(s): {step_details}. Governing step "
                    f"{governing.rule_id} returned {governing.outcome.name}: "
                    f"{cause}. shear_compliant is therefore False and no maximum "
                    f"tie spacing is reported for this design."
                ),
                rule_id=governing.rule_id,
            )

    # --- Migration-path warning for seismic_frame_type=None with BLOCKED
    # transverse steps. When seismic_frame_type is None the general
    # tie-spacing evaluator is invoked (temporary migration behaviour — see
    # evaluate_tie_spacing_by_frame_type docstring). The general evaluator
    # requires inputs (provided_clear_spacing_mm, longitudinal_bar_diameter_mm,
    # etc.) that are rarely supplied in the original code-path; consequently
    # those steps are normally UNVERIFIED_RULE_BLOCKED. The transverse-gate
    # above is intentionally skipped when seismic_frame_type is None so that
    # existing callers are not broken. Instead we emit a WARNING-level
    # diagnostic to make the gap visible without changing the compliance
    # verdict or compliant_candidates behaviour.
    transverse_migration_diag: Optional[EngineeringDiagnostic] = None
    if (
        shear_compliant is True
        and continuous_domain is not None
        and stirrups is not None
        and geometry.seismic_frame_type is None
    ):
        blocked_steps = [
            s for s in continuous_domain.steps
            if s.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        ]
        if blocked_steps:
            transverse_migration_diag = EngineeringDiagnostic(
                code="TRANVERSE_RULES_NOT_EVALUATED_NONE_FRAME",
                severity=DiagnosticSeverity.WARNING,
                message=(
                    "seismic_frame_type is None (migration path): transverse "
                    f"reinforcement rules are BLOCKED in the continuous shear domain "
                    f"({len(blocked_steps)} step(s) UNVERIFIED_RULE_BLOCKED). "
                    "The applicable general tie-diameter (Clause 9-21-6-2-2) and "
                    "tie-spacing (Clause 9-21-6-2-1) limits require "
                    "longitudinal_bar_diameter_mm, is_bundled, provided_clear_spacing_mm, "
                    "provided_center_to_center_spacing_mm, and transverse_bar_diameter_mm, "
                    "none of which are supplied. shear_compliant=True reflects only the "
                    "shear_checks path (BG-SHEAR-PHI-001 … BG-SHEAR-SPACING-001); tie "
                    "diameter and tie spacing limits were NOT verified."
                ),
                rule_id=blocked_steps[0].rule_id,
            )

    # In check mode the caller's layout is verified by the per-candidate
    # trace steps; compliant_candidates must not advertise unrelated catalog
    # layouts as compliant results for the supplied reinforcement.
    if is_check_mode:
        compliant = []

    # ---- Overall check-mode verdict --------------------------------------
    # Computed only in check mode. In Design Mode both fields stay None.
    # Success hierarchy for each mandatory check:
    #   - PASS / EXEMPT: the check passed.
    #   - NOT_APPLICABLE: the rule does not apply (e.g. n <= 2 bars for
    #     BG-TRANS-RECT-TIE-001). Treated as satisfied — not a failure.
    #   - COMPUTED: a positive value was computed without a FAIL verdict.
    #     This is the successful terminal outcome for the development-length
    #     evaluator (BG-DEV-LENGTH-TENSION-001) in Phase B, whose scope is
    #     "compute l_d", not "compare l_d against available length".
    #   - Any other outcome — FAIL, INVALID_INPUT,
    #     UNVERIFIED_RULE_BLOCKED, JURISDICTION_BLOCKED — makes the overall
    #     verdict False.
    # Applicable shear checks are folded in via ``shear_compliant``
    # when shear design was requested.
    check_verdict: Optional[bool] = None
    check_verdict_reason: Optional[str] = None
    if is_check_mode and all_results:
        cr0 = all_results[0]
        mandatory_steps: List[Tuple[Optional[CalculationTraceStep], str]] = [
            (cr0.spacing_check, "longitudinal clear spacing"),
            (cr0.cover_check, "concrete cover"),
            (cr0.capacity_check, "flexural capacity"),
            (cr0.rect_tie_unrestrained_check, "rectangular-tie unrestrained bar spacing"),
            (cr0.ld_check, "development length"),
            # BG-FLEX-MIN-001 (Clauses 9-11-5-1-1 / 9-11-5-1-2) is a verified
            # Mabhas 9 code rule and is evaluated on the caller's own layout
            # at the caller's own effective depth. It is listed last so that
            # the reported reason for a layout that fails several checks
            # keeps naming the same first failure as before this check
            # existed. EXEMPT (the Clause 9-11-5-1-3 waiver) is a satisfied
            # outcome.
            (cr0.min_reinforcement_check, "minimum flexural reinforcement"),
        ]
        successful_outcomes = (
            EvaluationOutcome.PASS,
            EvaluationOutcome.EXEMPT,
            EvaluationOutcome.COMPUTED,
        )
        blocking_step: Optional[Tuple[Optional[CalculationTraceStep], str]] = None
        for step_value, label in mandatory_steps:
            if step_value is None:
                continue
            if step_value.outcome in successful_outcomes:
                continue
            if step_value.outcome == EvaluationOutcome.NOT_APPLICABLE:
                continue
            # Any other outcome — FAIL, INVALID_INPUT,
            # UNVERIFIED_RULE_BLOCKED, JURISDICTION_BLOCKED — blocks the
            # verdict.
            blocking_step = (step_value, label)
            break
        if blocking_step is None and vu_n is not None and shear_compliant is not True:
            blocking_step = (None, "shear verification")
        if blocking_step is None:
            check_verdict = True
            check_verdict_reason = None
        else:
            check_verdict = False
            blocking_step_value = blocking_step
            blocking_step_value_value, blocking_label = blocking_step_value
            if blocking_step_value_value is not None:
                check_verdict_reason = (
                    f"{blocking_label}: "
                    f"{blocking_step_value_value.outcome.name} — "
                    f"{blocking_step_value_value.message}"
                )
            elif shear_compliant is None:
                check_verdict_reason = (
                    "shear verification: REVIEW_REQUIRED — shear demand was "
                    "requested but no provided stirrup arrangement exists to verify"
                )
            else:
                check_verdict_reason = (
                    "shear verification: FAILED — at least one required shear "
                    "check did not pass"
                )

    if is_check_mode:
        # Check mode verifies the caller's supplied layout; there is no
        # enumerated design to finalize. ``is_finalizable`` is False: the
        # caller's own verdict is carried by ``check_verdict``.
        return DesignOrchestrationResult(
            as_design_mm2=as_design,
            candidates=candidates,
            results=tuple(all_results),
            compliant_candidates=(),
            recommended_candidate=None,
            selection_rationale=None,
            is_check_mode=is_check_mode,
            check_verdict=check_verdict,
            check_verdict_reason=check_verdict_reason,
            diagnostics=tuple(
                d
                for d in (
                    *design_stage_diagnostics,
                    bounded_search_diag,
                    mixed_diameter_withheld_diag,
                    conflict_diag,
                    transverse_governance_diag,
                    transverse_migration_diag,
                )
                if d is not None
            ),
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
            stirrup_selection=stirrup_selection,
            effective_provided_tie_diameter_mm=provided_tie_diameter_mm,
            effective_provided_spacing_s_mm=provided_spacing_s_mm,
            shear_steps=(shear_checks.steps if shear_checks is not None else ()),
            shear_diagnostics=(
                shear_checks.diagnostics if shear_checks is not None else ()
            ),
            is_shear_design_requested=vu_n is not None,
            shear_domain=continuous_domain,
            ld_steps=tuple(ld_steps_list),
            flexural_extension_step=flexural_extension_step,
            anchorage_verified=None,
            is_finalizable=False,
            finalization_blockers=_finalization_blockers(
                results=tuple(all_results),
                shear_compliant=shear_compliant,
                shear_domain=continuous_domain,
                is_check_mode=True,
                anchorage_verified=None,
                recommended_candidate=None,
            ),
            inputs=input_snapshot,
        )

    # ---- Post-gate recommendation consistency ------------------------------
    # ``recommended`` above is a *provisional* selection: it is computed before
    # the shear verification so that the continuous shear domain can resolve the
    # longitudinal bar diameter (see the note at the selection site). A
    # candidate must not remain positively recommended after a required,
    # evaluated design check has definitively FAILED.
    #
    # Two distinct signals withdraw the recommendation (and empty
    # ``compliant_candidates``), so that the invariant
    # ``recommended_candidate is None or recommended_candidate in
    # compliant_candidates`` holds on every path:
    #
    #   1. ``shear_compliant is False`` -- a required shear check failed, or a
    #      seismic frame's transverse governance gate failed (Step 7 note).
    #   2. A required transverse reinforcement check
    #      (BG-TRANS-TIE-DIA-001 / BG-TRANS-TIE-SPACING-001) returned FAIL or
    #      INVALID_INPUT. The transverse governance gate folds these into
    #      ``shear_compliant`` only for seismic frames; for non-seismic frames
    #      (``seismic_frame_type is None``) the general tie evaluators are used
    #      and that gate is intentionally skipped, so the definitive failure
    #      must be detected here directly. FAIL is an evaluated code-rule
    #      violation; INVALID_INPUT is a determinate rejection of the current
    #      design evaluation. Neither is reinterpreted as PASS.
    #
    # Genuinely unevaluated states (UNVERIFIED_RULE_BLOCKED,
    # JURISDICTION_BLOCKED) do NOT withdraw the recommendation: ``None`` (shear
    # not requested / REVIEW_REQUIRED) and BLOCKED checks keep the existing
    # provisional-recommendation behaviour, and are never reinterpreted as
    # either PASS or FAIL by this stage.
    transverse_required_rule_ids = {
        RULE_BG_TRANS_TIE_DIA_001.rule_id,
        RULE_BG_TRANS_TIE_SPACING_001.rule_id,
    }
    transverse_definitive_failure = continuous_domain is not None and any(
        step.rule_id in transverse_required_rule_ids
        and step.outcome in (
            EvaluationOutcome.FAIL,
            EvaluationOutcome.INVALID_INPUT,
        )
        for step in continuous_domain.steps
    )
    withdraw_recommendation = (
        shear_compliant is False or transverse_definitive_failure
    )
    recommended_after_gates = None if withdraw_recommendation else recommended

    # --- Support anchorage of the recommended arrangement -----------------
    # ``anchorage_verified`` is derived from the recommended arrangement's OWN
    # Clause 9-11-6-3-3 step (BG-ANCH-SUPPORT-001), and from nothing else:
    #
    # * True  - the caller declared the support placement length l_a and the
    #           confinement state, and the comparison
    #           l_d <= k*M_n/V_u + l_a PASSED for the recommended arrangement;
    # * False - the comparison was formed and FAILED;
    # * None  - the comparison was not formed (no placement length declared,
    #           or the arrangement's own l_d is unavailable).
    #
    # A True value means exactly "the Clause 9-11-6-3-3 support-anchorage
    # length comparison passed for this arrangement under the declared
    # placement and confinement". It is NOT a certificate for hooked,
    # mechanical or cutoff anchorage, and it does not establish that no other
    # anchorage requirement applies.
    #
    # Check mode has no recommended arrangement to certify, so the flag stays
    # None there; the per-candidate step is still reported.
    anchorage_verified: Optional[bool] = None
    if not is_check_mode and recommended_after_gates is not None:
        recommended_result = next(
            (
                cr
                for cr in all_results
                if cr.candidate is recommended_after_gates
            ),
            None,
        )
        if (
            recommended_result is not None
            and recommended_result.support_anchorage_check is not None
        ):
            anchorage_outcome = recommended_result.support_anchorage_check.outcome
            if anchorage_outcome is EvaluationOutcome.PASS:
                anchorage_verified = True
            elif anchorage_outcome is EvaluationOutcome.FAIL:
                anchorage_verified = False

    # --- Finalization analysis -------------------------------------------
    # The single expression of the finalization gate: it records every
    # condition the gate reports, and the boolean is derived from it
    # through ``_blocker_gates_finalization``. Since the 2026-11-27 policy
    # change, a known FAILURE belonging only to a rejected enumerated
    # candidate is reported without gating; everything else — the
    # recommended arrangement's own checks, the beam-level shear /
    # transverse / anchorage checks, and every BLOCKED condition in either
    # scope — still gates, so the REASON stays machine-readable and
    # complete.
    finalization_blockers = _finalization_blockers(
        results=tuple(all_results),
        shear_compliant=shear_compliant,
        shear_domain=continuous_domain,
        is_check_mode=is_check_mode,
        anchorage_verified=anchorage_verified,
        recommended_candidate=recommended_after_gates,
    )

    return DesignOrchestrationResult(
        as_design_mm2=as_design,
        candidates=candidates,
        results=tuple(all_results),
        compliant_candidates=tuple(compliant if not withdraw_recommendation else []),
        recommended_candidate=recommended_after_gates,
        selection_rationale=(
            selection_rationale if recommended_after_gates is not None else None
        ),
        is_check_mode=is_check_mode,
        check_verdict=check_verdict,
        check_verdict_reason=check_verdict_reason,
        diagnostics=tuple(
            d
            for d in (
                *design_stage_diagnostics,
                bounded_search_diag,
                mixed_diameter_withheld_diag,
                # Suppress the effective-depth conflict diagnostic on the
                # recommendation-withdrawal path. It describes the pre-gate
                # ``recommended`` candidate; once the finalization/withdrawal
                # gates remove the recommendation (``recommended_after_gates``
                # is None) that candidate is no longer the run's recommendation,
                # so naming it here would be stale. When not withdrawn,
                # ``recommended == recommended_after_gates`` and this is
                # unchanged, so Test-14 (non-withdrawal) behaviour is preserved.
                None if withdraw_recommendation else conflict_diag,
                transverse_governance_diag,
                transverse_migration_diag,
                stirrup_selection_diag,
            )
            if d is not None
        ),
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
        stirrup_selection=stirrup_selection,
        effective_provided_tie_diameter_mm=provided_tie_diameter_mm,
        effective_provided_spacing_s_mm=provided_spacing_s_mm,
        shear_steps=(shear_checks.steps if shear_checks is not None else ()),
        shear_diagnostics=(
            shear_checks.diagnostics if shear_checks is not None else ()
        ),
        is_shear_design_requested=vu_n is not None,
        shear_domain=continuous_domain,
        ld_steps=tuple(ld_steps_list),
        flexural_extension_step=flexural_extension_step,
        anchorage_verified=anchorage_verified,
        inputs=input_snapshot,
        is_finalizable=not any(
            _blocker_gates_finalization(b) for b in finalization_blockers
        ),
        finalization_blockers=finalization_blockers,
    )
