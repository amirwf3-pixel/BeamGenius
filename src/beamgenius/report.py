"""Deterministic, read-only report projection for BeamGenius design results.

This module is a *presentation* layer. It converts an already-computed
:class:`beamgenius.engine.design_orchestration.DesignOrchestrationResult` into

* a machine-readable JSON document (:func:`design_report_json`), and
* a deterministic plain-text report (:func:`design_report_text`).

Both formats are projections of the **same** canonical mapping produced by
:func:`build_design_report`, so there is a single source of truth for the
report content and no duplicated reporting logic.

Guarantees / non-goals
----------------------
* No engineering calculation, no unit conversion and no rounding is performed.
  The projection reads only the public attributes/properties of the result
  object; it never re-derives a quantity, and never adds a formula.
* No file, network or other external I/O happens at import time or during
  serialization; the serializers only return strings.
* No rule status, execution gate, jurisdiction classification or engineering
  assumption is read-write here; the module never mutates the result.

External status vocabulary (schema version 1.0)
-----------------------------------------------
Each check is reported with one of four external statuses -- ``PASS``,
``FAIL``, ``NOT_EVALUATED`` and ``UNVERIFIED_RULE_BLOCKED`` -- mapped from the
internal :class:`~beamgenius.domain.enums.EvaluationOutcome`. The original
internal outcome is always preserved verbatim in the ``evaluation_outcome``
field next to the external status, so no meaning is lost::

    PASS                    -> PASS
    EXEMPT                  -> PASS
    COMPUTED                -> PASS
    NOT_APPLICABLE          -> NOT_EVALUATED
    FAIL                    -> FAIL
    INVALID_INPUT           -> FAIL
    UNVERIFIED_RULE_BLOCKED -> UNVERIFIED_RULE_BLOCKED
    JURISDICTION_BLOCKED    -> UNVERIFIED_RULE_BLOCKED

A blocked, missing or unevaluated check is **never** reported as ``PASS``.

The top-level ``overall_status`` is not a synthesised verdict: it is the
engine's own verdict field mapped through the same vocabulary (``check_verdict``
in check mode, ``is_finalizable`` in design mode), defaulting to
``NOT_EVALUATED`` when the engine exposes no positive verdict. Per-check
statuses are always reported verbatim, and ``checks_summary`` gives a factual
tally of each status. The counting unit of that tally is the **distinct
evaluated step**: a step the report mentions twice (the candidate
development-length check is also listed in ``development_length_steps``) is
one evaluation and is counted once, while separate evaluations of the same
rule are counted separately.
"""

from __future__ import annotations

from enum import Enum
import json
import math
from types import MappingProxyType
from typing import Any, Dict, Iterator, List, Mapping, Optional, Tuple

from beamgenius.domain.enums import EvaluationOutcome
from beamgenius.domain.models import BeamGeometry, RebarGroup, StirrupLayout
from beamgenius.domain.trace import CalculationTraceStep, EngineeringDiagnostic
from beamgenius.engine.anchorage_mabhas9 import (
    MOSTOFINEJAD_ANCHORAGE_EVIDENCE,
    anchorage_evidence_trace,
    anchorage_limitation_detail,
)
from beamgenius.engine.design_orchestration import (
    CandidateComplianceResult,
    CandidateSelectionRationale,
    ContinuousShearDesignDomain,
    DesignInputSnapshot,
    DesignOrchestrationResult,
    FinalizationScope,
    InputOrigin,
    StirrupSelectionResult,
    _blocker_gates_finalization,
    candidate_recommendation_ineligibility_reason,
)
from beamgenius.engine.support_reinforcement_mabhas9 import (
    SupportContinuationType,
)
from beamgenius.rebar.catalog import RebarCatalogCandidate

#: Version of the JSON report schema emitted by this module.
#:
#: Schema history
#: --------------
#: * ``1.0`` -- initial published contract: ``schema_version``,
#:   ``report_kind``, ``mode``, ``overall_status``, ``is_finalizable``,
#:   ``check_verdict``, ``check_verdict_reason``, ``as_design``,
#:   ``candidates``, ``compliant_candidate_count``, ``recommended_candidate``,
#:   ``per_candidate_checks``, ``checks_summary``, ``shear``,
#:   ``development_length_steps``, ``diagnostics``, ``limitations``,
#:   ``warnings``.
#: * ``1.1`` -- additive: adds the top-level ``inputs`` field, which carries the
#:   immutable :class:`~beamgenius.engine.design_orchestration.DesignInputSnapshot`
#:   of the run (``null`` for a legacy or manually constructed result). No 1.0
#:   field was renamed, removed, retyped or given a new meaning, so a 1.0
#:   consumer that ignores unknown fields keeps working unchanged.
#: * ``1.2`` -- additive: adds the top-level ``flexural_extension`` field, which
#:   carries the opt-in Clause 9-11-6-2-4 (BG-FLEX-EXT-001) beam-level trace step
#:   (``null`` when neither explicit extension input was supplied), and adds the
#:   two extension inputs to ``inputs.flexural_extension`` and to
#:   ``inputs.origins``. No earlier field was renamed, removed, retyped or given
#:   a new meaning.
#: * ``1.3`` -- additive: adds the top-level ``selection_rationale`` field,
#:   which records the objective that produced ``recommended_candidate``, the
#:   size of the candidate space it was applied to, the winning candidate's
#:   characteristics and the runner-up it was preferred over (``null`` when
#:   there is no recommendation). No earlier field was renamed, removed,
#:   retyped or given a new meaning.
#: * ``1.4`` -- additive: extends ``selection_rationale`` with the
#:   candidate-specific effective depth, verified capacity and capacity
#:   margin of the winner and of the runner-up, the capacity margin traded
#:   away, the arrangement the policy ranked first, the arrangements withheld
#:   from the recommendation and the search bounds that bounded the candidate
#:   space; adds ``eligible_for_recommendation`` and
#:   ``recommendation_ineligibility_reason`` to every entry of
#:   ``per_candidate_checks``; and adds the search bounds to ``inputs``
#:   (already present) and to the text report. No earlier field was renamed,
#:   removed, retyped or given a new meaning.
#: * ``1.5`` -- additive: adds the per-candidate
#:   ``minimum_flexural_reinforcement`` check to every entry of
#:   ``per_candidate_checks`` (BG-FLEX-MIN-001, now evaluated on the
#:   candidate's own effective depth) and adds the
#:   ``selection_rationale.bounds_sensitivity`` record, which quantifies how
#:   many arrangements outside the searched bounds provide less steel than
#:   the recommendation. No earlier field was renamed, removed, retyped or
#:   given a new meaning.
#: * ``1.6`` -- additive: adds the top-level ``finalization`` record, which
#:   states ``is_finalizable`` together with the machine-readable list of the
#:   conditions that keep the design from being finalizable (kind: FAILURE =
#:   a mandatory check was evaluated and failed, BLOCKED = the check could
#:   not be evaluated to a verdict; scope: DESIGN = the recommended
#:   arrangement and the beam-level checks, ENUMERATION = candidates the
#:   search rejected). The design-mode ``overall_status`` now distinguishes
#:   the four states: it was NOT_EVALUATED for every non-finalizable design
#:   before, which also covered a design whose mandatory checks were
#:   evaluated and blocked; it is now UNVERIFIED_RULE_BLOCKED for a design
#:   that cannot be judged, FAIL for a design whose mandatory check failed,
#:   NOT_EVALUATED only when nothing was evaluated, and PASS only for a
#:   finalizable design. The ``is_finalizable`` value itself is unchanged.
#:   (Corrected 2026-10-21: the "nothing was evaluated" condition is now
#:   exactly "no mandatory check produced a verdict". A run whose design stage
#:   was **evaluated and failed** - the section cannot develop the demand -
#:   used to be classified NOT_EVALUATED because no candidate was left to
#:   check; it is now classified FAIL, and its reason is carried in
#:   ``finalization.blockers``.)
#: * ``1.7`` -- additive: adds the top-level ``anchorage_evidence`` record,
#:   which traces every supported anchorage case (governing clause and page,
#:   physical start and end points, the points the engine can derive from
#:   existing inputs, the points that require an explicit user/design input,
#:   the blocker kind, and the minimum evidence or authority decision that
#:   would close the case) and records the primary-methodology evidence
#:   check; and adds the per-candidate
#:   ``flexural_extension_at_candidate_development_length`` check, which
#:   compares the arrangement's own verified development length with the
#:   caller-declared available extension for the one anchorage case whose
#:   datum and acceptance criterion are established (Clause 9-11-6-2-4).
#:   The comparison is a reported finding: it does not change a candidate's
#:   compliance verdict, does not verify anchorage and does not make a
#:   design finalizable. No earlier field was renamed, removed, retyped or
#:   given a new meaning.
#: * ``1.8`` -- additive: adds the top-level ``recommendation_status`` record
#:   next to ``recommended_candidate``. It states whether the recommendation is
#:   ``FINAL`` (the design is finalizable), ``PROVISIONAL`` (the flexural
#:   design checks were evaluated and satisfied, but at least one required
#:   condition could not be resolved to a verdict) or ``NONE`` (there is no
#:   recommendation), together with the machine-readable list of the
#:   unresolved conditions. The status is derived from the run's own
#:   finalization blockers; it is never hard-coded. In addition, the
#:   per-candidate ``eligible_for_recommendation`` flag now also requires the
#:   arrangement to satisfy every mandatory design check, and
#:   ``recommendation_ineligibility_reason`` now names the failing check for
#:   such an arrangement. No earlier field was renamed or removed; the
#:   ``is_finalizable`` value, the ``finalization`` record and every
#:   per-check status are unchanged.
#: * ``1.9`` -- additive, and a correction of the meaning of one field:
#:   ``recommendation_status`` now separates the two blocker scopes and adds
#:   ``run_unresolved_checks_by_scope`` (both scopes, always complete),
#:   ``enumeration_blocker_count`` and ``enumeration_blockers`` (kind, label,
#:   rule_id, count, reason for each enumeration-scope group).
#:   ``unresolved_checks`` is **redefined** as the conditions of the
#:   **recommended arrangement only** (scope DESIGN) and is therefore empty
#:   when ``status == "NONE"``: before 1.9 it carried the run's DESIGN-scope
#:   blockers even when no recommendation existed, which attributed conditions
#:   to a recommendation that did not exist. Consumers that need the run-level
#:   picture (including the enumeration scope that keeps
#:   ``is_finalizable = False``) must read ``run_unresolved_checks_by_scope``
#:   or ``finalization.blockers``. The ``reason`` text for ``NONE`` now names
#:   where the run-level conditions are reported. A run whose finalization
#:   gate stops before any candidate is enumerated (a missing aggregate size,
#:   or an empty candidate enumeration) now carries a ``finalization`` blocker
#:   instead of an empty blocker list, so ``is_finalizable = False`` is never
#:   reported with no reason. The text report no longer prints
#:   ``is_finalizable`` twice. No field was removed or retyped.
#: * ``1.10`` -- additive: adds the top-level ``anchorage_verified`` field
#:   (True / False / None) and the per-candidate ``support_anchorage`` check
#:   (``BG-ANCH-SUPPORT-001``, Clause 9-11-6-3-3, item (ب) as corrected by the
#:   official errata item 20). The field is True only when the Clause
#:   9-11-6-3-3 support-anchorage length comparison was formed for the
#:   recommended arrangement and passed; the scope of that statement is
#:   reported in ``limitations``. Until 1.10 the field was always ``None``
#:   because no available-embedment datum was defined. No earlier field was
#:   renamed, removed or retyped.
#: * ``1.11`` -- additive: adds ``finalization_scope``, ``construction_readiness``
#:   and ``status_meaning`` to the ``recommendation_status`` record so the
#:   user-facing status distinguishes **software-rule finalizability** from
#:   **construction-ready approval**, and adds a finalization-scope limitation
#:   (plus an effective-depth-conflict limitation) to ``limitations``. The
#:   ``FINAL`` / ``PROVISIONAL`` / ``NONE`` status values, ``is_finalizable``,
#:   every per-check status and every engineering calculation are unchanged.
#:   No earlier field was renamed, removed, retyped or given a new meaning.
#: * ``1.12`` -- a correction of the meaning of one field, authorized by the
#:   owner on 2026-11-27 and recorded in
#:   ``docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md``:
#:   ``is_finalizable`` is now derived from the complete blocker list
#:   through a gating predicate — every blocker gates finalization EXCEPT a
#:   known ENUMERATION-scope FAILURE (a rejected candidate's own failed
#:   mandatory check, e.g. insufficient flexural capacity at that
#:   candidate's own effective depth), which is fully reported but does not,
#:   by itself, keep an otherwise fully verified recommended design from
#:   being finalizable. DESIGN-scope blockers and every BLOCKED condition,
#:   in either scope, still gate. Consequence: a run whose only blocker is
#:   a rejected candidate's known failure now reports
#:   ``is_finalizable = True``, ``overall_status = "PASS"`` and
#:   ``recommendation_status`` ``FINAL`` — while that failure remains in
#:   ``finalization.blockers`` (scope ENUMERATION, kind FAILURE) and in
#:   ``recommendation_status.run_unresolved_checks_by_scope``. No field was
#:   added, removed or retyped and the blocker list is exactly as before;
#:   only the value of ``is_finalizable`` (and the PASS / FINAL that derive
#:   from it) changed, and only for runs whose blockers are all non-gating.
#:   The engineering calculations, the compliance checks, the ranking and the
#:   candidate selection are unchanged; a ``FINAL`` status still says
#:   nothing about constructability or construction readiness.
SCHEMA_VERSION = "1.12"

#: Machine-readable status of the recommendation.
#:
#: ``NONE``         - the run makes no recommendation (check mode, or no
#:                    compliant arrangement was found).
#: ``PROVISIONAL``  - a recommendation exists and the flexural design checks
#:                    were evaluated and satisfied, but at least one required
#:                    condition could not be resolved to a verdict, so the
#:                    recommendation is **not** a finalized or buildable design.
#: ``FINAL``        - a recommendation exists and the design is finalizable.
RECOMMENDATION_STATUS_NONE = "NONE"
RECOMMENDATION_STATUS_PROVISIONAL = "PROVISIONAL"
RECOMMENDATION_STATUS_FINAL = "FINAL"

#: ``report_kind`` value identifying an orchestration design/check report.
REPORT_KIND = "beam_design_orchestration"


class ReportStatus(str, Enum):
    """External, four-value status vocabulary used by the report schema.

    This is a *reporting* vocabulary, deliberately separate from the internal
    :class:`~beamgenius.domain.enums.EvaluationOutcome`. The internal outcome is
    always preserved alongside it, so the reduction to four values never
    discards information.
    """

    PASS = "PASS"
    FAIL = "FAIL"
    NOT_EVALUATED = "NOT_EVALUATED"
    UNVERIFIED_RULE_BLOCKED = "UNVERIFIED_RULE_BLOCKED"


#: Explicit, total mapping from every internal outcome to an external status.
_OUTCOME_TO_STATUS: Mapping[EvaluationOutcome, ReportStatus] = MappingProxyType(
    {
        EvaluationOutcome.PASS: ReportStatus.PASS,
        EvaluationOutcome.EXEMPT: ReportStatus.PASS,
        EvaluationOutcome.COMPUTED: ReportStatus.PASS,
        EvaluationOutcome.NOT_APPLICABLE: ReportStatus.NOT_EVALUATED,
        EvaluationOutcome.FAIL: ReportStatus.FAIL,
        EvaluationOutcome.INVALID_INPUT: ReportStatus.FAIL,
        EvaluationOutcome.UNVERIFIED_RULE_BLOCKED: ReportStatus.UNVERIFIED_RULE_BLOCKED,
        EvaluationOutcome.JURISDICTION_BLOCKED: ReportStatus.UNVERIFIED_RULE_BLOCKED,
    }
)

#: Fixed emission order for the factual per-status check counts.
_STATUS_ORDER: Tuple[ReportStatus, ...] = (
    ReportStatus.PASS,
    ReportStatus.FAIL,
    ReportStatus.NOT_EVALUATED,
    ReportStatus.UNVERIFIED_RULE_BLOCKED,
)


def report_status_for(outcome: EvaluationOutcome) -> ReportStatus:
    """Return the external :class:`ReportStatus` for an internal outcome.

    The mapping is explicit and total; an unmapped outcome raises ``KeyError``
    rather than silently defaulting.
    """
    return _OUTCOME_TO_STATUS[outcome]


def _enum_value(value: Optional[Enum]) -> Optional[str]:
    """Return an enum's string value, or ``None`` when the field is absent."""
    if value is None:
        return None
    return str(value.value)


def _support_type_value(support_type: object) -> Optional[str]:
    """Return a JSON-safe rendering of a recorded ``support_type``.

    The snapshot records caller input verbatim, so a malformed value (a string
    or another object that is not a ``SupportContinuationType`` member) can
    reach this projection. It is rendered as-is (or via ``repr``) instead of
    being coerced, assumed or rejected: the projection never mutates the
    recorded value, and an invalid value must remain visible and never be
    mistaken for a valid classification.
    """
    if support_type is None:
        return None
    if isinstance(support_type, SupportContinuationType):
        return support_type.value
    if isinstance(support_type, str):
        return support_type
    return repr(support_type)


# ============================================================================
# Projection helpers
# ============================================================================


class _Projection:
    """Builds JSON-safe mappings and records non-finite-value warnings."""

    def __init__(self) -> None:
        self.warnings: List[str] = []

    def number(self, value: Optional[float], path: str) -> Optional[float]:
        """Return a JSON-safe number: finite floats unchanged, else ``None``."""
        if value is None:
            return None
        if not math.isfinite(value):
            self.warnings.append(
                f"{path}: non-finite value ({value!r}) reported as null"
            )
            return None
        return value

    def measurement(
        self,
        value: Optional[float],
        unit: str,
        path: str,
    ) -> Optional[Dict[str, Any]]:
        """Return ``{"value": ..., "unit": ...}`` or ``None`` when absent."""
        if value is None:
            return None
        return {"value": self.number(value, path), "unit": unit}

    def scalars(self, values: Mapping[str, object]) -> Dict[str, object]:
        """Project a mapping of scalar inputs with deterministic key order."""
        out: Dict[str, object] = {}
        for key in sorted(values):
            raw = values[key]
            if isinstance(raw, float):
                out[key] = self.number(raw, f"input.{key}")
            else:
                out[key] = raw
        return out

    def numbers(
        self, values: Mapping[str, float], path: str
    ) -> Dict[str, Optional[float]]:
        """Project a mapping of floats with deterministic key order."""
        return {key: self.number(values[key], f"{path}.{key}") for key in sorted(values)}

    def diagnostic(self, diag: EngineeringDiagnostic) -> Dict[str, Any]:
        return {
            "code": diag.code,
            "severity": diag.severity.value,
            "message": diag.message,
            "rule_id": diag.rule_id,
            "field_name": diag.field_name,
            "required_verification": diag.required_verification,
        }

    def trace_step(self, step: CalculationTraceStep, path: str) -> Dict[str, Any]:
        return {
            "rule_id": step.rule_id,
            "status": report_status_for(step.outcome).value,
            "evaluation_outcome": step.outcome.value,
            "verification_status": step.verification_status.value,
            "source_document": step.source_document,
            "clause_or_equation": step.clause_or_equation,
            "pdf_page": step.pdf_page,
            "printed_page": step.printed_page,
            "symbolic_formula": step.symbolic_formula,
            "unit": step.unit,
            "final_result": self.number(step.final_result, f"{path}.final_result"),
            "normalized_inputs": self.scalars(step.normalized_inputs),
            "intermediate_values": self.numbers(
                step.intermediate_values, f"{path}.intermediate_values"
            ),
            "message": step.message,
            "diagnostics": [self.diagnostic(d) for d in step.diagnostics],
        }

    def group(self, group: RebarGroup) -> Dict[str, Any]:
        return {
            "bar_diameter_mm": self.number(
                group.bar_diameter_mm, "rebar_group.bar_diameter_mm"
            ),
            "bar_count": group.bar_count,
            "layer_index": group.layer_index,
            "centroid_from_tension_face_mm": self.number(
                group.centroid_from_tension_face_mm,
                "rebar_group.centroid_from_tension_face_mm",
            ),
            "total_area_mm2": self.number(
                group.total_area_mm2, "rebar_group.total_area_mm2"
            ),
        }

    def candidate(self, candidate: RebarCatalogCandidate) -> Dict[str, Any]:
        return {
            "label": candidate.label,
            "groups": [self.group(g) for g in candidate.groups],
            "total_bar_count": candidate.total_bar_count,
            "total_area": self.measurement(
                candidate.total_area_mm2, "mm^2", "candidate.total_area_mm2"
            ),
            "target_area": self.measurement(
                candidate.target_area_mm2, "mm^2", "candidate.target_area_mm2"
            ),
            "excess_area": self.measurement(
                candidate.excess_area_mm2, "mm^2", "candidate.excess_area_mm2"
            ),
            "constructability_verified": candidate.constructability_verified,
        }

    def stirrups(self, stirrups: StirrupLayout) -> Dict[str, Any]:
        return {
            "bar_diameter_mm": self.number(
                stirrups.bar_diameter_mm, "stirrups.bar_diameter_mm"
            ),
            "num_legs": stirrups.num_legs,
            "longitudinal_spacing_s_mm": self.number(
                stirrups.longitudinal_spacing_s_mm, "stirrups.longitudinal_spacing_s_mm"
            ),
            "transverse_leg_spacing_st_mm": self.number(
                stirrups.transverse_leg_spacing_st_mm,
                "stirrups.transverse_leg_spacing_st_mm",
            ),
            "av_mm2": self.number(stirrups.av_mm2, "stirrups.av_mm2"),
            "av_over_s_mm2_per_mm": self.number(
                stirrups.av_over_s_mm2_per_mm, "stirrups.av_over_s_mm2_per_mm"
            ),
        }

    def stirrup_selection(
        self, selection: StirrupSelectionResult
    ) -> Dict[str, Any]:
        """Project the optional deterministic stirrup proposal.

        Reporting only: the evaluation outcomes are reproduced verbatim from
        the same checks the orchestration ran, and ``selected`` is the same
        layout reported in ``provided_stirrups``. No verdict is recomputed.
        """
        return {
            "status": selection.status.value,
            "selected": (
                None
                if selection.selected is None
                else self.stirrups(selection.selected)
            ),
            "ranking_rule": selection.ranking_rule,
            "evaluations": [
                {
                    "candidate": self.stirrups(evaluation.candidate),
                    "accepted": evaluation.accepted,
                    "rejection_reasons": list(evaluation.rejection_reasons),
                }
                for evaluation in selection.evaluations
            ],
            "diagnostics": [
                self.diagnostic(diag) for diag in selection.diagnostics
            ],
        }

    # -- immutable input snapshot -----------------------------------------

    def snapshot_geometry(self, geom: BeamGeometry) -> Dict[str, Any]:
        return {
            "bw_mm": self.measurement(geom.bw_mm, "mm", "inputs.geometry.bw_mm"),
            "h_mm": self.measurement(geom.h_mm, "mm", "inputs.geometry.h_mm"),
            "d_effective_mm": self.measurement(
                geom.d_effective_mm, "mm", "inputs.geometry.d_effective_mm"
            ),
            "section_type": geom.section_type.value,
            "flange_condition": geom.flange_condition.value,
            "bf_mm": self.measurement(geom.bf_mm, "mm", "inputs.geometry.bf_mm"),
            "tf_mm": self.measurement(geom.tf_mm, "mm", "inputs.geometry.tf_mm"),
            "is_integral_with_slab": geom.is_integral_with_slab,
            "is_one_way_joist": geom.is_one_way_joist,
            "tension_rebar_groups": [
                {
                    "bar_diameter_mm": self.measurement(
                        group.bar_diameter_mm,
                        "mm",
                        "inputs.geometry.tension_rebar_groups.bar_diameter_mm",
                    ),
                    "bar_count": {"value": group.bar_count, "unit": "count"},
                    "layer_index": {"value": group.layer_index, "unit": "count"},
                    "centroid_from_tension_face_mm": self.measurement(
                        group.centroid_from_tension_face_mm,
                        "mm",
                        "inputs.geometry.tension_rebar_groups.centroid_from_tension_face_mm",
                    ),
                }
                for group in geom.tension_rebar_groups
            ],
            "clear_cover_mm": self.measurement(
                geom.clear_cover_mm, "mm", "inputs.geometry.clear_cover_mm"
            ),
            "stirrup_diameter_mm": self.measurement(
                geom.stirrup_diameter_mm, "mm", "inputs.geometry.stirrup_diameter_mm"
            ),
            "layer_clear_spacing_mm": self.measurement(
                geom.layer_clear_spacing_mm, "mm", "inputs.geometry.layer_clear_spacing_mm"
            ),
            "clear_web_spacing_sw_mm": self.measurement(
                geom.clear_web_spacing_sw_mm, "mm", "inputs.geometry.clear_web_spacing_sw_mm"
            ),
            "clear_span_ln_mm": self.measurement(
                geom.clear_span_ln_mm, "mm", "inputs.geometry.clear_span_ln_mm"
            ),
            "is_isolated_t_beam": geom.is_isolated_t_beam,
            "top_bar_placement": geom.top_bar_placement,
            "seismic_frame_type": _enum_value(geom.seismic_frame_type),
            "is_bundled": geom.is_bundled,
        }

    def snapshot(self, snapshot: DesignInputSnapshot) -> Dict[str, Any]:
        """Project an immutable input snapshot into a JSON-safe mapping.

        Every recorded input appears exactly once, grouped for readability.
        Values are copied verbatim, with an explicit unit where the quantity
        has one; ``origins`` labels each input as ``REQUIRED``/``SUPPLIED``/
        ``DEFAULT``/``ABSENT``. No derived quantity is added here.
        """
        return {
            "schema_version": snapshot.schema_version,
            "geometry": self.snapshot_geometry(snapshot.geometry),
            "concrete": {
                "fc_prime_mpa": self.measurement(
                    snapshot.concrete.fc_prime_mpa,
                    "MPa",
                    "inputs.concrete.fc_prime_mpa",
                ),
                "lambda_factor": self.measurement(
                    snapshot.concrete.lambda_factor,
                    "dimensionless",
                    "inputs.concrete.lambda_factor",
                ),
                "concrete_weight_class": _enum_value(
                    snapshot.concrete.concrete_weight_class
                ),
                "is_steel_fiber_normal_rc": snapshot.concrete.is_steel_fiber_normal_rc,
            },
            "rebar": {
                "fy_mpa": self.measurement(
                    snapshot.rebar.fy_mpa, "MPa", "inputs.rebar.fy_mpa"
                ),
                "fyt_mpa": self.measurement(
                    snapshot.rebar.fyt_mpa, "MPa", "inputs.rebar.fyt_mpa"
                ),
                "es_mpa": self.measurement(
                    snapshot.rebar.es_mpa, "MPa", "inputs.rebar.es_mpa"
                ),
                "steel_grade": _enum_value(snapshot.rebar.steel_grade),
                "coating_class": _enum_value(snapshot.rebar.coating_class),
            },
            "design_actions": {
                "mu_nmm": self.measurement(snapshot.mu_nmm, "N*mm", "inputs.mu_nmm"),
                "vu_n": self.measurement(snapshot.vu_n, "N", "inputs.vu_n"),
                "nu_n": self.measurement(snapshot.nu_n, "N", "inputs.nu_n"),
            },
            "catalog_constraints": {
                "min_bars": {"value": snapshot.min_bars, "unit": "count"},
                "max_bars": {"value": snapshot.max_bars, "unit": "count"},
                "max_excess_ratio": self.measurement(
                    snapshot.max_excess_ratio,
                    "dimensionless",
                    "inputs.max_excess_ratio",
                ),
                "allow_mixed_two_sizes": snapshot.allow_mixed_two_sizes,
            },
            "detailing": {
                "aggregate_size_mm": self.measurement(
                    snapshot.aggregate_size_mm, "mm", "inputs.aggregate_size_mm"
                ),
                "coverage_exposure": snapshot.coverage_exposure.value,
                "cover_member_class": snapshot.cover_member_class.value,
                "cover_reinforcement_type": snapshot.cover_reinforcement_type.value,
            },
            "flexural_extension": {
                "provided_mm": self.measurement(
                    snapshot.flexural_extension_provided_mm,
                    "mm",
                    "inputs.flexural_extension_provided_mm",
                ),
                "required_development_length_mm": self.measurement(
                    snapshot.flexural_extension_required_development_length_mm,
                    "mm",
                    "inputs.flexural_extension_required_development_length_mm",
                ),
            },
            "anchorage": {
                "support_anchorage_placement_length_mm": self.measurement(
                    snapshot.support_anchorage_placement_length_mm,
                    "mm",
                    "inputs.support_anchorage_placement_length_mm",
                ),
                "support_anchorage_bar_ends_confined": (
                    snapshot.support_anchorage_bar_ends_confined
                ),
                "support_type": _support_type_value(snapshot.support_type),
            },
            "shear": {
                "stirrups": (
                    None
                    if snapshot.stirrups is None
                    else self.stirrups(snapshot.stirrups)
                ),
                "provided_tie_diameter_mm": self.measurement(
                    snapshot.provided_tie_diameter_mm,
                    "mm",
                    "inputs.provided_tie_diameter_mm",
                ),
                "provided_spacing_s_mm": self.measurement(
                    snapshot.provided_spacing_s_mm,
                    "mm",
                    "inputs.provided_spacing_s_mm",
                ),
                "provided_clear_spacing_mm": self.measurement(
                    snapshot.provided_clear_spacing_mm,
                    "mm",
                    "inputs.provided_clear_spacing_mm",
                ),
                "longitudinal_yield_strength_mpa": self.measurement(
                    snapshot.longitudinal_yield_strength_mpa,
                    "MPa",
                    "inputs.longitudinal_yield_strength_mpa",
                ),
                "ag_mm2": self.measurement(
                    snapshot.ag_mm2, "mm^2", "inputs.ag_mm2"
                ),
                "rho_w": self.measurement(
                    snapshot.rho_w, "dimensionless", "inputs.rho_w"
                ),
                "has_minimum_shear_reinforcement": (
                    snapshot.has_minimum_shear_reinforcement
                ),
                "use_detailed_rho_w_equation": snapshot.use_detailed_rho_w_equation,
            },
            "governance": {
                "jurisdiction_mode": snapshot.jurisdiction_mode.value,
            },
            "origins": {
                name: origin.value for name, origin in snapshot.input_origins().items()
            },
        }

    def nullable_step(
        self, name: str, step: Optional[CalculationTraceStep], path: str
    ) -> Dict[str, Any]:
        if step is None:
            return {"name": name, "step": None}
        return {"name": name, "step": self.trace_step(step, path)}

    def candidate_result(
        self, index: int, result: CandidateComplianceResult
    ) -> Dict[str, Any]:
        prefix = f"results[{index}]"
        checks = [
            self.nullable_step(
                "longitudinal_clear_spacing", result.spacing_check, f"{prefix}.spacing_check"
            ),
            self.nullable_step(
                "concrete_cover", result.cover_check, f"{prefix}.cover_check"
            ),
            self.nullable_step(
                "flexural_capacity", result.capacity_check, f"{prefix}.capacity_check"
            ),
            self.nullable_step(
                "minimum_flexural_reinforcement",
                result.min_reinforcement_check,
                f"{prefix}.min_reinforcement_check",
            ),
            self.nullable_step(
                "flexural_extension_at_candidate_development_length",
                result.flexural_extension_check,
                f"{prefix}.flexural_extension_check",
            ),
            self.nullable_step(
                "rect_tie_unrestrained_bar_spacing",
                result.rect_tie_unrestrained_check,
                f"{prefix}.rect_tie_unrestrained_check",
            ),
            self.nullable_step(
                "development_length", result.ld_check, f"{prefix}.ld_check"
            ),
            self.nullable_step(
                "support_anchorage",
                result.support_anchorage_check,
                f"{prefix}.support_anchorage_check",
            ),
        ]
        capability_reason = candidate_recommendation_ineligibility_reason(
            result.candidate
        )
        # A candidate that fails a required flexural / spacing / cover /
        # design check is NOT eligible for the recommendation, whatever the
        # model-capability gate says. The gate reason is the *model-capability*
        # reason; the design-check reason is reported alongside it, so the
        # report never labels a non-compliant arrangement as eligible and
        # never leaves the ineligibility unexplained.
        ineligibility_reason = capability_reason
        if ineligibility_reason is None and not result.is_compliant:
            ineligibility_reason = (
                "the arrangement does not satisfy every mandatory design check"
                + (f": {result.block_reason}" if result.block_reason else "")
            )
        return {
            "index": index,
            "candidate_label": result.candidate.label,
            "candidate": self.candidate(result.candidate),
            "is_compliant": result.is_compliant,
            "block_reason": result.block_reason,
            # Whether this arrangement may be RECOMMENDED, and why not. A
            # candidate can be compliant with every evaluated mandatory check
            # and still be withheld from the recommendation, because the
            # model cannot verify it. The reason is reported so that the
            # withholding is never silent.
            "eligible_for_recommendation": (
                result.is_compliant and capability_reason is None
            ),
            "recommendation_ineligibility_reason": ineligibility_reason,
            "checks": checks,
        }

    def recommendation_status(
        self, result: DesignOrchestrationResult
    ) -> Dict[str, Any]:
        """Project the status of the recommendation into a JSON-safe mapping.

        The status is derived from the run's **own** finalization blockers; it
        is never hard-coded and never assumed. A recommendation is
        ``PROVISIONAL`` when the design exists and the flexural design checks
        were evaluated and satisfied, but at least one required condition of
        the recommended arrangement could not be resolved to a verdict.

        Two scopes are reported, and they are never merged:

        * ``unresolved_checks`` / ``unresolved_checks_by_scope["DESIGN"]`` are
          the unresolved conditions **of the recommended arrangement** (and of
          the beam-level checks that a complete design needs). They are the
          conditions a reader must close to finalize *this* recommendation.
        * ``unresolved_checks_by_scope["ENUMERATION"]`` are the conditions
          contributed by arrangements the search **rejected**. Since the
          2026-11-27 owner-authorized policy change, a rejected arrangement's
          *known* check FAILURE is fully reported but does not, by itself,
          keep the run from being finalizable; only unresolved (BLOCKED)
          ENUMERATION-scope conditions still gate. Omitting them would tell
          the reader that nothing is unresolved while ``is_finalizable`` is
          False.

        ``run_unresolved_checks_by_scope`` always carries the complete picture
        (both scopes, every blocker, whether or not a recommendation exists),
        so the record can never imply "no unresolved conditions" while
        ``is_finalizable`` is False — and when ``is_finalizable`` is True it
        shows, if any, the reported-but-non-gating failures of rejected
        arrangements.

        When there is **no recommendation** (``status == "NONE"``) the
        recommendation-specific list is **empty by definition**: a
        recommendation that does not exist has no unresolved conditions of its
        own. The run-level blockers are still reported in
        ``run_unresolved_checks_by_scope`` and in ``finalization.blockers``.

        The record never implies that a development length was compared with
        an available embedment: no such comparison exists unless the run
        actually made one, and the unresolved list names the condition that is
        actually open.
        """
        design_blockers = [
            blocker
            for blocker in result.finalization_blockers
            if blocker.scope is FinalizationScope.DESIGN
        ]
        enumeration_blockers = [
            blocker
            for blocker in result.finalization_blockers
            if blocker.scope is FinalizationScope.ENUMERATION
        ]

        def _labels(blockers: List[Any]) -> List[str]:
            labels: List[str] = []
            for blocker in blockers:
                if blocker.label not in labels:
                    labels.append(blocker.label)
            return labels

        design_labels = _labels(design_blockers)
        enumeration_labels = _labels(enumeration_blockers)

        # The enumeration-scope detail, aggregated by (kind, label, rule_id) so
        # that a run with many rejected arrangements stays readable while the
        # count of each group is preserved.
        enumeration_groups: Dict[Tuple[str, str, Optional[str]], List[Any]] = {}
        for blocker in enumeration_blockers:
            enumeration_groups.setdefault(
                (blocker.kind.value, blocker.label, blocker.rule_id), []
            ).append(blocker)
        enumeration_detail: List[Dict[str, Any]] = [
            {
                "kind": kind,
                "label": label,
                "rule_id": rule_id,
                "count": len(items),
                "reason": items[0].reason,
            }
            for (kind, label, rule_id), items in enumeration_groups.items()
        ]

        if result.recommended_candidate is None:
            status = RECOMMENDATION_STATUS_NONE
            is_provisional = False
            # No recommendation exists, so it has no unresolved conditions of
            # its own. The run-level conditions remain visible through
            # ``run_unresolved_checks_by_scope``, ``enumeration_blockers`` and
            # ``finalization.blockers``.
            unresolved_checks: List[str] = []
            reason: Optional[str] = (
                None
                if result.is_check_mode
                else "this run made no recommendation"
            )
        elif result.is_finalizable:
            status = RECOMMENDATION_STATUS_FINAL
            is_provisional = False
            unresolved_checks = list(design_labels)
            reason = None
        else:
            status = RECOMMENDATION_STATUS_PROVISIONAL
            is_provisional = True
            unresolved_checks = list(design_labels)
            if unresolved_checks:
                reason = (
                    "the recommendation is provisional: the following required "
                    "condition(s) of the recommended arrangement could not be "
                    "resolved to a verdict: "
                    + ", ".join(unresolved_checks)
                )
            else:
                reason = (
                    "the recommendation is provisional: the design is not "
                    "finalizable, so the recommendation is a design proposal "
                    "and not a finalized or buildable design"
                )
            # Since the 2026-11-27 policy change only the GATING
            # ENUMERATION-scope conditions (the BLOCKED ones — an unevaluated
            # check on a rejected arrangement) keep the run from being
            # finalizable; a rejected arrangement's known failure is reported
            # in 'enumeration_blockers' without gating.
            gating_enumeration_labels: List[str] = []
            for blocker in enumeration_blockers:
                if _blocker_gates_finalization(blocker) and blocker.label not in gating_enumeration_labels:
                    gating_enumeration_labels.append(blocker.label)
            if gating_enumeration_labels:
                reason += (
                    "; the run is additionally not finalizable because of "
                    "unresolved (BLOCKED) condition(s) in the ENUMERATION "
                    "scope — an enumerated arrangement's mandatory check could "
                    "not be evaluated to a verdict: "
                    + ", ".join(gating_enumeration_labels)
                    + " (these are not conditions of the recommended "
                    "arrangement itself; known failures of rejected "
                    "arrangements remain reported in 'enumeration_blockers' "
                    "but do not gate finalization)"
                )
            if "development length" in unresolved_checks:
                reason += (
                    "; the development length of the recommended arrangement is "
                    "not resolved (it is a required length, not a verified "
                    "anchorage: no available embedment has been compared with "
                    "it in this run)"
                )
            if "anchorage verification" in unresolved_checks:
                reason += (
                    "; the anchorage of the recommended arrangement is not "
                    "verified (the source defines no available-embedment datum "
                    "for it)"
                )

        # Distinguish software-rule finalizability from construction-ready
        # approval. ``is_finalizable`` aggregates the checks the ENGINE models;
        # it is not a constructibility or construction-release verdict. The
        # fields below make that distinction explicit next to the status
        # instead of leaving it to the reader to infer from ``limitations``.
        if status == RECOMMENDATION_STATUS_FINAL:
            finalization_scope = "SOFTWARE_RULE_FINALIZABILITY"
            status_meaning = (
                "FINAL is software-rule finalizability within the declared "
                "design scope: every mandatory Mabhas 9 check that this engine "
                "models and that applies to the recommended arrangement and "
                "the beam-level checks passed. Since the 2026-11-27 policy "
                "change, a known failure of a REJECTED arrangement (scope "
                "ENUMERATION, kind FAILURE) may still be reported in "
                "'enumeration_blockers' without preventing FINAL: it says "
                "nothing about the recommended arrangement. It is NOT "
                "construction-ready approval: constructability is not "
                "verified (constructability_verified is always False), any "
                "opt-in check that was not requested (for example flexural bar "
                "extension, Clause 9-11-6-2-4) was not evaluated, and anchorage "
                "is verified only for the Clause 9-11-6-3-3 simple-support "
                "length comparison. See limitations."
            )
        elif status == RECOMMENDATION_STATUS_PROVISIONAL:
            finalization_scope = "NOT_FINALIZABLE"
            status_meaning = (
                "PROVISIONAL is a flexural design proposal, not a finalized or "
                "buildable design: at least one required condition could not be "
                "resolved to a verdict, so is_finalizable is False. It is not "
                "construction-ready approval."
            )
        else:
            finalization_scope = "NO_RECOMMENDATION"
            status_meaning = (
                "NONE means this run made no recommendation (check mode, or no "
                "compliant arrangement was found); it is not a design approval."
            )

        return {
            "status": status,
            "is_provisional": is_provisional,
            "is_finalizable": bool(result.is_finalizable),
            # Scope of the finalization signal. ``is_finalizable`` aggregates
            # the checks the engine models; it is not a construction-release
            # verdict. ``construction_readiness`` is always NOT_ESTABLISHED in
            # V1 because no constructibility model exists.
            "finalization_scope": finalization_scope,
            "construction_readiness": "NOT_ESTABLISHED",
            "status_meaning": status_meaning,
            # Recommendation-specific conditions (DESIGN scope). Empty for
            # status NONE: a recommendation that does not exist has none.
            "unresolved_checks": unresolved_checks,
            # The complete run-level picture, always both scopes.
            "run_unresolved_checks_by_scope": {
                "DESIGN": list(design_labels),
                "ENUMERATION": list(enumeration_labels),
            },
            "enumeration_blocker_count": len(enumeration_blockers),
            "enumeration_blockers": enumeration_detail,
            "reason": reason,
            "note": (
                "PROVISIONAL means the flexural design checks were evaluated "
                "and satisfied, but at least one required condition could not "
                "be resolved to a verdict. A provisional recommendation is a "
                "design proposal, not a finalized or buildable design: "
                "is_finalizable stays False and the unresolved conditions are "
                "listed above. 'unresolved_checks' lists the conditions of the "
                "RECOMMENDED arrangement (scope DESIGN); conditions contributed "
                "by REJECTED arrangements are listed separately under scope "
                "ENUMERATION. Since the 2026-11-27 policy change, a rejected "
                "arrangement's known failure is reported there without gating "
                "finalization; only unresolved (BLOCKED) ENUMERATION-scope "
                "conditions and every DESIGN-scope condition still gate. The "
                "status is derived from the run's own finalization blockers, "
                "not assumed."
            ),
            "scope_note": (
                "scope DESIGN = the recommended arrangement and the beam-level "
                "checks; scope ENUMERATION = candidates that the search "
                "rejected. 'run_unresolved_checks_by_scope' always carries both "
                "scopes, including for status NONE, so an empty "
                "'unresolved_checks' never means that the run has no unresolved "
                "conditions."
            ),
        }

    def finalization(
        self, result: DesignOrchestrationResult
    ) -> Dict[str, Any]:
        """Project the finalization analysis into a JSON-safe mapping.

        The record answers "what does the finalization gate report?" in
        machine-readable form: the complete list of the conditions the gate
        knows about, so the blockers are aggregated by (kind, scope, label)
        so that a run with many rejected candidates stays readable, while the
        count of each group is preserved. Since the 2026-11-27 policy change
        the list can contain conditions that do not gate
        ``is_finalizable`` (a known ENUMERATION-scope FAILURE of a rejected
        candidate); no condition is ever omitted.
        """
        groups: Dict[Tuple[str, str, str], List[Any]] = {}
        for blocker in result.finalization_blockers:
            key = (blocker.kind.value, blocker.scope.value, blocker.label)
            groups.setdefault(key, []).append(blocker)
        blockers: List[Dict[str, Any]] = []
        for (kind, scope, label), items in groups.items():
            first = items[0]
            blockers.append(
                {
                    "kind": kind,
                    "scope": scope,
                    "label": label,
                    "count": len(items),
                    "rule_id": first.rule_id,
                    "reason": first.reason,
                }
            )
        return {
            "is_finalizable": result.is_finalizable,
            "blocker_count": len(result.finalization_blockers),
            "blockers": blockers,
            "note": (
                "kind FAILURE = a mandatory check was evaluated and failed; "
                "kind BLOCKED = the check could not be evaluated to a verdict. "
                "scope DESIGN = the recommended arrangement and the beam-level "
                "checks; scope ENUMERATION = candidates that the search "
                "rejected. Since the 2026-11-27 policy change, not every "
                "listed condition gates is_finalizable: an ENUMERATION-scope "
                "condition of kind FAILURE (a rejected candidate's known "
                "failed check) is reported without gating; every other "
                "condition (all DESIGN-scope conditions and every BLOCKED "
                "condition in either scope) still gates."
            ),
        }

    def selection_rationale(
        self, rationale: "CandidateSelectionRationale"
    ) -> Dict[str, Any]:
        """Project the candidate-selection rationale into a JSON-safe mapping.

        The rationale is a *reporting* record of the policy that was applied
        and of how close the decision was. It carries no engineering rule and
        no verdict of its own.
        """
        return {
            "policy_id": rationale.policy_id,
            "objective": rationale.objective,
            "compliant_candidate_count": rationale.compliant_candidate_count,
            "total_candidate_count": rationale.total_candidate_count,
            "selected_label": rationale.selected_label,
            "selected_total_area": self.measurement(
                rationale.selected_total_area_mm2, "mm^2", "selection_rationale"
            ),
            "selected_excess_area": self.measurement(
                rationale.selected_excess_area_mm2,
                "mm^2",
                "selection_rationale.selected_excess_area_mm2",
            ),
            "selected_bar_count": rationale.selected_bar_count,
            "selected_is_uniform_diameter": rationale.selected_is_uniform_diameter,
            "runner_up_label": rationale.runner_up_label,
            "runner_up_excess_area": self.measurement(
                rationale.runner_up_excess_area_mm2,
                "mm^2",
                "selection_rationale.runner_up_excess_area_mm2",
            ),
            "selection_margin": self.measurement(
                rationale.selection_margin_mm2,
                "mm^2",
                "selection_rationale.selection_margin_mm2",
            ),
            "decided_by_tie_break": rationale.decided_by_tie_break,
            # --- candidate-specific geometry and capacity margin -------------
            "selected_effective_depth": self.measurement(
                rationale.selected_effective_depth_mm,
                "mm",
                "selection_rationale.selected_effective_depth_mm",
            ),
            "selected_capacity": self.measurement(
                rationale.selected_capacity_nmm,
                "N*mm",
                "selection_rationale.selected_capacity_nmm",
            ),
            "selected_capacity_margin": self.measurement(
                rationale.selected_capacity_margin_nmm,
                "N*mm",
                "selection_rationale.selected_capacity_margin_nmm",
            ),
            "runner_up_effective_depth": self.measurement(
                rationale.runner_up_effective_depth_mm,
                "mm",
                "selection_rationale.runner_up_effective_depth_mm",
            ),
            "runner_up_capacity": self.measurement(
                rationale.runner_up_capacity_nmm,
                "N*mm",
                "selection_rationale.runner_up_capacity_nmm",
            ),
            "runner_up_capacity_margin": self.measurement(
                rationale.runner_up_capacity_margin_nmm,
                "N*mm",
                "selection_rationale.runner_up_capacity_margin_nmm",
            ),
            "capacity_margin_given_up": self.measurement(
                rationale.capacity_margin_given_up_nmm,
                "N*mm",
                "selection_rationale.capacity_margin_given_up_nmm",
            ),
            # --- policy application and search bounds ------------------------
            "policy_first_choice_label": rationale.policy_first_choice_label,
            "withheld_candidate_count": rationale.withheld_candidate_count,
            "withheld_candidate_labels": list(rationale.withheld_candidate_labels),
            "search_bounds": {
                "min_bars": rationale.search_min_bars,
                "max_bars": rationale.search_max_bars,
                "max_excess_ratio": self.measurement(
                    rationale.search_max_excess_ratio,
                    "dimensionless",
                    "selection_rationale.search_max_excess_ratio",
                ),
                "allow_mixed_two_sizes": rationale.search_allow_mixed_two_sizes,
            },
            "bounds_sensitivity": {
                "hidden_lower_excess_count": (
                    rationale.bounds_hidden_lower_excess_count
                ),
                "hidden_lowest_area": self.measurement(
                    rationale.bounds_hidden_lowest_area_mm2,
                    "mm^2",
                    "selection_rationale.bounds_hidden_lowest_area_mm2",
                ),
                "hidden_examples": list(rationale.bounds_hidden_examples),
                "probe_max_bars": rationale.bounds_probe_max_bars,
                "note": (
                    "Arrangements outside the searched bounds that provide less "
                    "steel than the recommendation. They were NOT evaluated "
                    "against the other mandatory checks, so this count is not a "
                    "feasibility count; the recommendation is the least-excess "
                    "compliant arrangement WITHIN the searched bounds."
                ),
            },
        }

    def shear_domain(
        self, domain: Optional[ContinuousShearDesignDomain]
    ) -> Optional[Dict[str, Any]]:
        if domain is None:
            return None
        return {
            "av_over_s_required": self.measurement(
                domain.av_over_s_req_mm2_per_mm, "mm^2/mm", "shear_domain.required"
            ),
            "av_over_s_minimum": self.measurement(
                domain.av_over_s_min_mm2_per_mm, "mm^2/mm", "shear_domain.minimum"
            ),
            "av_over_s_governing": self.measurement(
                domain.av_over_s_governing_mm2_per_mm, "mm^2/mm", "shear_domain.governing"
            ),
            "s_max": self.measurement(domain.s_max_mm, "mm", "shear_domain.s_max"),
            "tie_diameter_lower_bound": self.measurement(
                domain.tie_diameter_lower_bound_mm, "mm", "shear_domain.tie_diameter_lower_bound"
            ),
            "tie_diameter_dia_step_blocked": domain.tie_diameter_dia_step_blocked,
            "tie_clear_spacing_min": self.measurement(
                domain.tie_clear_spacing_min_mm, "mm", "shear_domain.tie_clear_spacing_min"
            ),
            "tie_cc_spacing_max": self.measurement(
                domain.tie_cc_spacing_max_mm, "mm", "shear_domain.tie_cc_spacing_max"
            ),
            "steps": [
                self.trace_step(s, f"shear_domain.steps[{i}]")
                for i, s in enumerate(domain.steps)
            ],
            "diagnostics": [self.diagnostic(d) for d in domain.diagnostics],
        }


# ============================================================================
# Overall status
# ============================================================================


def _iter_evaluated_steps(
    result: DesignOrchestrationResult,
) -> Iterator[CalculationTraceStep]:
    """Yield every DISTINCT evaluated trace step of the result exactly once.

    The counting unit of ``checks_summary`` is the **evaluated step**, not the
    number of places the report mentions it. One evaluation can be reachable
    through more than one collection of the result: the development-length
    step of a candidate is stored both as
    ``CandidateComplianceResult.ld_check`` and in the result's ``ld_steps``
    sequence, and the report projects both (``per_candidate_checks`` and
    ``development_length_steps``). Counting the references would therefore
    count that one evaluation twice.

    The stable identity of an evaluated step is the **step object itself**:
    the two references above are the same immutable ``CalculationTraceStep``
    instance, and it is the same instance in every run. Two genuinely
    separate evaluations are separate instances and stay separately counted -
    for example the required and the provided BG-SHEAR-VS-001 checks (same
    rule, different inputs), the two shear-domain steps, the per-candidate
    and the beam-level BG-FLEX-EXT-001 checks, and the two BG-SHEAR-PHI-001
    steps. Identity is therefore used, and not the rule id, the display name
    or the content of the step: two distinct evaluations of the same rule must
    never be collapsed into one.

    The step is kept alive in ``seen`` for the duration of the iteration, so
    the identity keys cannot be recycled while the iteration is running.
    """
    seen: Dict[int, CalculationTraceStep] = {}

    def _emit(
        step: Optional[CalculationTraceStep],
    ) -> Iterator[CalculationTraceStep]:
        if step is None:
            return
        key = id(step)
        if key in seen:
            return
        seen[key] = step
        yield step

    for candidate_result in result.results:
        yield from _emit(candidate_result.spacing_check)
        yield from _emit(candidate_result.cover_check)
        yield from _emit(candidate_result.capacity_check)
        if candidate_result.min_reinforcement_check is not None:
            yield from _emit(candidate_result.min_reinforcement_check)
        if candidate_result.flexural_extension_check is not None:
            yield from _emit(candidate_result.flexural_extension_check)
        if candidate_result.rect_tie_unrestrained_check is not None:
            yield from _emit(candidate_result.rect_tie_unrestrained_check)
        if candidate_result.ld_check is not None:
            yield from _emit(candidate_result.ld_check)
    for step in result.shear_steps:
        yield from _emit(step)
    if result.shear_domain is not None:
        for step in result.shear_domain.steps:
            yield from _emit(step)
    for step in result.ld_steps:
        yield from _emit(step)
    # Opt-in Clause 9-11-6-2-4 step (BG-FLEX-EXT-001). Included in the factual
    # tally when it was evaluated so a FAIL / INVALID_INPUT is never dropped
    # from the summary; absent (not requested) when the step is None.
    if result.flexural_extension_step is not None:
        yield from _emit(result.flexural_extension_step)


def _design_overall_status(result: DesignOrchestrationResult) -> ReportStatus:
    """Return the design-mode overall status from the finalization analysis.

    The four states have distinct meanings and are used consistently:

    - ``PASS``: the design is complete - every mandatory check has a
      successful terminal outcome and the design is finalizable.
    - ``FAIL``: a mandatory check was evaluated and **failed**. The
      engineering outcome is known and it is negative.
    - ``UNVERIFIED_RULE_BLOCKED``: the design cannot be judged because a
      mandatory check is blocked, unresolved or not supplied. The engineering
      outcome is **unknown** - which is not the same as "failed".
    - ``NOT_EVALUATED``: nothing was evaluated (the design stage produced no
      candidate to check).

    The status is derived from the same blocker analysis that produces
    ``is_finalizable``, so the two can never disagree. A rejected candidate
    (an ``ENUMERATION``-scope blocker) does not by itself make the design
    FAIL: the arrangement that is actually recommended is what the design
    verdict is about. Since the 2026-11-27 owner-authorized policy change,
    a known ``ENUMERATION``-scope FAILURE (a rejected candidate's own
    failed mandatory check) is reported but does not, by itself, keep an
    otherwise fully verified recommended design from being finalizable, so
    such a run now reports ``PASS`` while that failure remains in
    ``finalization_blockers``; every DESIGN-scope blocker and every BLOCKED
    condition in either scope still gates.

    The ``DESIGN``-scope blockers are consulted **before** the "no candidate
    was checked" shortcut, because the design stage itself is a mandatory,
    evaluated check: when it fails there is no candidate to check, but the
    outcome is still a known negative (FAIL) or an unknown one
    (UNVERIFIED_RULE_BLOCKED), never "nothing was evaluated".
    """
    if result.is_finalizable:
        return ReportStatus.PASS
    design_blockers = [
        blocker
        for blocker in result.finalization_blockers
        if blocker.scope.value == "DESIGN"
    ]
    if any(blocker.kind.value == "FAILURE" for blocker in design_blockers):
        return ReportStatus.FAIL
    if design_blockers:
        return ReportStatus.UNVERIFIED_RULE_BLOCKED
    if not result.results:
        # Nothing was evaluated: the design stage produced no candidate to
        # check and no mandatory check produced a verdict at all.
        return ReportStatus.NOT_EVALUATED
    if result.recommended_candidate is None:
        # No compliant arrangement was found. When the search was bounded the
        # determination is incomplete - a compliant arrangement may exist
        # outside the searched space - so the verdict is BLOCKED, not FAIL.
        if any(
            d.code == "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE"
            for d in result.diagnostics
        ):
            return ReportStatus.UNVERIFIED_RULE_BLOCKED
        return ReportStatus.FAIL
    return ReportStatus.UNVERIFIED_RULE_BLOCKED


def _overall_status(result: DesignOrchestrationResult) -> ReportStatus:
    """Report the engine's own verdict, mapped to the external vocabulary.

    No verdict is synthesised here: the value is derived only from the fields
    the engine already exposes -- ``check_verdict`` in check mode and the
    finalization analysis in design mode. An absent or False verdict maps to a
    non-PASS status, so a PASS is never emitted without explicit support. In
    particular, a FAIL in one enumerated candidate is *not* escalated to an
    overall FAIL, because a non-compliant candidate in an enumeration is not a
    verdict on the design; those statuses remain visible per check and in
    ``checks_summary``.
    """
    if result.is_check_mode:
        if result.check_verdict is True:
            return ReportStatus.PASS
        if result.check_verdict is False:
            return ReportStatus.FAIL
        return ReportStatus.NOT_EVALUATED
    return _design_overall_status(result)


def _checks_summary(result: DesignOrchestrationResult) -> Dict[str, int]:
    """Count every DISTINCT evaluated trace step by external status.

    This is a factual tally, not a verdict; it lets a consumer confirm that no
    blocked or unevaluated check was folded into a PASS.

    The counting unit is the evaluated step (see
    :func:`_iter_evaluated_steps`): a step that the result exposes through
    more than one collection - the candidate development-length check, which
    is also in ``ld_steps`` - is counted once, because it is one evaluation.
    Distinct evaluations of the same rule remain separately counted.
    """
    counts: Dict[str, int] = {status.value: 0 for status in _STATUS_ORDER}
    for step in _iter_evaluated_steps(result):
        counts[report_status_for(step.outcome).value] += 1
    return counts


def _shear_compliant_status(value: Optional[bool]) -> ReportStatus:
    if value is True:
        return ReportStatus.PASS
    if value is False:
        return ReportStatus.FAIL
    return ReportStatus.NOT_EVALUATED


def _anchorage_evidence_for(
    result: DesignOrchestrationResult,
) -> Dict[str, Any]:
    """Return the anchorage evidence trace, scoped to this run's outcome.

    ``anchorage_evidence_trace()`` describes the *plan*: which anchorage cases
    have a defined datum and which do not. That is a statement about the
    record, not about the run, so a run whose Clause 9-11-6-3-3 comparison
    PASSED would otherwise show ``is_blocked: true`` next to
    ``anchorage_verified: true`` and read as a contradiction. The two fields
    answer different questions and both are correct; this wrapper adds the
    run-scoped answer next to the plan-scoped one so a reader can tell them
    apart.
    """
    trace = anchorage_evidence_trace()
    trace["run_outcome"] = {
        "anchorage_verified": result.anchorage_verified,
        "verified_case": (
            "CONTINUED_AT_SUPPORT_FACE via Clause 9-11-6-3-3 "
            "(BG-ANCH-SUPPORT-001)"
            if result.anchorage_verified is True
            else None
        ),
        "note": (
            "'is_blocked' above describes the EVIDENCE RECORD (which "
            "anchorage cases have a defined available-embedment datum and "
            "which do not). 'anchorage_verified' describes THIS RUN: True "
            "means the Clause 9-11-6-3-3 support-anchorage comparison was "
            "formed for the recommended arrangement and passed, which does "
            "not establish any other anchorage case."
        ),
    }
    return trace


def _limitations(result: DesignOrchestrationResult) -> List[str]:
    """Collect explicit, evidence-derived limitations of the report."""
    out: List[str] = []
    if result.inputs is None:
        out.append(
            "No input snapshot is attached to this result (legacy or manually "
            "constructed DesignOrchestrationResult): the section geometry, "
            "material properties and design actions that produced it are not "
            "available to this report. The normalized inputs that each rule "
            "actually received are still reported under that rule's trace step."
        )
    else:
        out.append(
            "Input values are reproduced verbatim from the attached "
            "DesignInputSnapshot; derived quantities (As,design, candidate "
            "geometry, computed clear spacing, resolved effective depth) are "
            "outputs of the run and are reported separately, not as inputs."
        )
        out.append(
            "Input provenance labels the optional inputs: 'DEFAULT' means the "
            "value equals the documented default of run_design_orchestration "
            "(a caller that passed that default explicitly cannot be "
            "distinguished from one that omitted it); 'ABSENT' means no value "
            "was available to the run."
        )
    if result.as_design_mm2 is None:
        if result.is_check_mode:
            out.append(
                "No required tension steel area (As,design) was produced by this "
                "run. In check mode the required area is a design-stage "
                "artefact: the caller asked for an as-installed layout to be "
                "verified, and the verification of that layout was carried out "
                "independently of the design stage. The design-stage failure "
                "itself is reported under diagnostics."
            )
        else:
            out.append(
                "No required tension steel area (As,design) was produced; the "
                "design did not proceed to candidate enumeration."
            )
    if not result.candidates:
        out.append("No reinforcement candidate was enumerated.")
    if result.is_check_mode:
        out.append(
            "Check mode: the caller-supplied layout was verified against the "
            "mandatory checks; no catalog candidate is advertised as a compliant "
            "final design."
        )
    if not result.compliant_candidates and not result.is_check_mode:
        out.append(
            "No catalog candidate passed every mandatory flexural-detailing and "
            "capacity check."
        )
    if any(
        d.code == "CANDIDATE_SEARCH_BOUNDED_NO_COMPLIANT_CANDIDATE"
        for d in result.diagnostics
    ):
        out.append(
            "The candidate search was BOUNDED (max_bars / max_excess_ratio are "
            "documented search limits, not Mabhas 9 engineering constraints). "
            "Arrangements beyond those bounds were not evaluated, so 'no "
            "compliant candidate' is not an exhaustive result and a compliant "
            "arrangement may exist outside the searched space. Relax the "
            "bounds and re-run before concluding that no design is possible."
        )
    if any(
        d.code == "CANDIDATE_SELECTION_LAYOUT_WITHHELD"
        for d in result.diagnostics
    ):
        out.append(
            "Some compliant arrangements were WITHHELD from the "
            "recommendation: the model cannot verify them with its current "
            "rules, so their anchorage is unverified. The policy does not "
            "prohibit any particular arrangement; they are withheld only for "
            "as long as the model and the checks cannot verify them."
        )
    if result.selection_rationale is not None:
        bounds = result.selection_rationale
        out.append(
            "The candidate search was BOUNDED: the arrangements considered "
            f"were limited to {bounds.search_min_bars}-{bounds.search_max_bars} "
            "bars, a maximum excess ratio of "
            f"{bounds.search_max_excess_ratio}, and "
            f"allow_mixed_two_sizes={bounds.search_allow_mixed_two_sizes}. "
            "The recommendation is the best of the arrangements that were "
            "searched, not the best of all possible arrangements."
        )
        if bounds.bounds_hidden_lower_excess_count:
            out.append(
                "The bar-count search bound excluded "
                f"{bounds.bounds_hidden_lower_excess_count} arrangement(s) that "
                "provide less steel than the recommendation (least: "
                f"{bounds.bounds_hidden_lowest_area_mm2:.2f} mm2; e.g. "
                f"{', '.join(bounds.bounds_hidden_examples)}). The policy's "
                "primary criterion is the minimum excess steel area, and the "
                "bar-count bound truncates it systematically, so the "
                "recommendation is the least-excess compliant arrangement "
                "WITHIN the searched bounds; a leaner compliant arrangement "
                "may exist beyond the bound. Those arrangements were NOT "
                "evaluated against the other mandatory checks. Widen max_bars "
                "to search them."
            )
    if result.anchorage_verified is True:
        # Since 2026-10-23 the ONE anchorage case whose datum the source
        # defines is implemented (Clause 9-11-6-3-3, BG-ANCH-SUPPORT-001).
        # State exactly what was verified and what was not: a PASS of that
        # comparison is not a certificate for any other anchorage case.
        out.append(
            "Anchorage WAS verified for the recommended arrangement, for "
            "Clause 9-11-6-3-3 only (BG-ANCH-SUPPORT-001): the arrangement's "
            "required development length l_d does not exceed the available "
            "embedment k*M_n/V_u + l_a, using the caller-declared support "
            "placement length and confinement state. Scope of that statement: "
            "it is a LENGTH comparison for positive flexural bars at a simple "
            "support. It does NOT verify hooked anchorage, mechanical "
            "anchorage, anchorage of cut-off bars (Clause 9-11-6-2-4), the "
            "point-of-inflection branch, or that no other anchorage "
            "requirement applies, and it does not permit a bar to be cut in a "
            "tension zone (Clause 9-11-6-2-5 remains non-executable)."
        )
    elif result.anchorage_verified is False:
        out.append(
            "Anchorage was evaluated and FAILED (anchorage_verified is "
            "False): the recommended arrangement's required development length "
            "l_d exceeds the available embedment k*M_n/V_u + l_a under the "
            "caller-declared support placement length and confinement state "
            "(Clause 9-11-6-3-3, BG-ANCH-SUPPORT-001). The deficit and the "
            "utilisation ratio are reported in the candidate's "
            "support_anchorage check. This is a known negative engineering "
            "outcome: the arrangement as declared does not fit."
        )
    elif result.anchorage_verified is None:
        # ``anchorage_verified`` is None on every result this engine produces:
        # no verified clause defines the physical start/end points of the
        # available embedment length, so the comparison that would verify
        # anchorage is never made. Do not claim a development length was
        # computed when the ld steps are blocked (e.g. a layout whose required
        # material classifications are absent) or absent (a run that never
        # reached candidate enumeration). The
        anchorage_detail = anchorage_limitation_detail()
        trace = anchorage_evidence_trace()
        mostofinejad_note = MOSTOFINEJAD_ANCHORAGE_EVIDENCE
        if any(
            step.outcome == EvaluationOutcome.COMPUTED for step in result.ld_steps
        ):
            if (
                result.inputs is not None
                and result.inputs.support_anchorage_placement_length_mm
                is not None
            ):
                if result.inputs.support_type is None:
                    reason = (
                        "support_type was not declared. BG-ANCH-SUPPORT-001 "
                        "requires an explicit SIMPLE support type"
                    )
                elif isinstance(
                    result.inputs.support_type, SupportContinuationType
                ):
                    reason = (
                        f"support_type is {result.inputs.support_type.value}, "
                        "and BG-ANCH-SUPPORT-001 applies only to simple supports"
                    )
                else:
                    # Unreachable through the type system; reachable at
                    # runtime from an untyped caller whose value the snapshot
                    # recorded verbatim. Rendered as-is, never coerced.
                    reason = (  # type: ignore[unreachable]
                        "support_type is invalid ("
                        + repr(result.inputs.support_type)
                        + "), and BG-ANCH-SUPPORT-001 was not evaluated"
                    )
            else:
                reason = (
                    "no support placement length and confinement state were declared"
                )
            out.append(
                "Anchorage was not verified (anchorage_verified is None): the "
                "Clause 9-11-6-3-3 comparison was not formed, because "
                + reason
                + ", so the computed development length was not checked against an "
                "available embedment length. A computed l_d is NOT proof of "
                "anchorage: it is the length required to develop the bar, and "
                "nothing in the record states how much of that length the "
                "section actually offers. "
                + anchorage_detail
            )
        else:
            out.append(
                "Anchorage was not verified (anchorage_verified is None): the "
                "Clause 9-11-6-3-3 comparison was not formed and no "
                "development length was computed for this run, so anchorage "
                "could not be evaluated. A computed l_d is NOT proof of "
                "anchorage: it is the length required to develop the bar, and "
                "nothing in the record states how much of that length the "
                "section actually offers. "
                + anchorage_detail
            )
        out.append(
            "Anchorage evidence check (primary methodology, "
            + str(mostofinejad_note["checked_on"])
            + "): "
            + str(mostofinejad_note["conclusion"])
            + " Per-case detail - the governing clause, the physical start "
            "and end points, which points the engine can derive from existing "
            "inputs, which require an explicit user/design input, and the "
            "minimum evidence or authority decision that would close the case "
            "- is reported under 'anchorage_evidence'."
        )
    # --- Mixed-diameter layout development length: the assumptions ---------
    # A mixed-diameter layout's development length is a *project composition*
    # of the verified per-bar rule, not a verbatim source equation for a mixed
    # group. When such a value was produced, the assumptions it rests on must
    # be visible in the human-facing report, not only in the module docstring.
    mixed_ld_steps = [
        step
        for step in result.ld_steps
        if step.outcome == EvaluationOutcome.COMPUTED
        and "number_of_distinct_diameters" in step.intermediate_values
        and step.intermediate_values["number_of_distinct_diameters"] > 1.0
    ]
    if mixed_ld_steps:
        out.append(
            "The development length reported for a MIXED-DIAMETER arrangement "
            "is a project-level composition of the verified per-bar rule "
            "(BG-DEV-LENGTH-TENSION-001, Eq. 9-21-1), not a verbatim "
            "source-defined equation for a group of different diameters. It "
            "uses the conservative, order-independent group bound on the "
            "confinement distance, c_b(d) = min(cover + d/2, g/2 + d_min/2), "
            "reproduced through the verified evaluator with the synthetic "
            "equivalent clear spacing clear_eq(d) = g + d_min - d, and it takes "
            "the LARGEST per-diameter development length as the layout value "
            "(the 'take the larger value' combination Mabhas 9 applies to "
            "different-diameter bars in Clauses 9-21-4-2 and 9-21-4-5-2)."
        )
        out.append(
            "Consequences of that composition, stated so that the number is "
            "not over-read: (a) the group bound is conservative, so the "
            "composition can require a LONGER development length than a strict "
            "per-bar interpretation would; (b) the result assumes the modelled "
            "arrangement, namely a SINGLE horizontal layer with equal clear "
            "gaps between adjacent bars - a multi-layer or bundled layout is "
            "blocked rather than composed; and (c) the value is a REQUIRED "
            "length, not proof that the available embedment is sufficient. No "
            "available embedment length is compared with it in this run."
        )
    if result.flexural_extension_step is not None:
        extension_outcome = result.flexural_extension_step.outcome
        if extension_outcome is EvaluationOutcome.PASS:
            out.append(
                "BG-FLEX-EXT-001 passed for Clause 9-11-6-2-4 only: the continued "
                "tension bars extend at least l_d beyond the stated flexural "
                "cutoff point. This does not verify anchorage at a support face, "
                "bar-cutoff permission (Clause 9-11-6-2-5), or any other clause, "
                "and it does not make the design finalizable."
            )
        elif extension_outcome is EvaluationOutcome.FAIL:
            out.append(
                "BG-FLEX-EXT-001 reports FAIL: the supplied continued-bar "
                "extension is shorter than the required development length l_d. "
                "The step is reported as a discrete, opt-in beam-level check and "
                "is not folded into is_finalizable or check_verdict, both of "
                "which are computed from their documented check lists only; "
                "is_finalizable remains False."
            )
        elif extension_outcome is EvaluationOutcome.INVALID_INPUT:
            out.append(
                "BG-FLEX-EXT-001 could not evaluate Clause 9-11-6-2-4 because a "
                "required explicit input was missing or malformed; no default "
                "was substituted and no PASS is reported for that clause."
            )
    if result.shear_compliant is None and result.is_shear_design_requested:
        out.append(
            "Shear compliance was not evaluated (shear_compliant is None): shear "
            "demand was requested but no provided stirrup arrangement was supplied "
            "to verify."
        )
    out.append(
        "Reinforcement candidates are mathematical area matches only "
        "(constructability_verified is always False); constructibility and economy "
        "are not established by this report."
    )
    if not result.is_finalizable:
        if result.is_check_mode:
            # ``is_finalizable`` is False by construction in check mode: check
            # mode verifies a caller-supplied layout and has no enumerated
            # design to finalize. Claiming that a required check failed would
            # contradict a passing ``check_verdict`` in the same report.
            out.append(
                "is_finalizable is False by construction in check mode: this run "
                "verifies a caller-supplied layout and has no enumerated design "
                "to finalize, so it is not a complete design certificate. The "
                "verdict for the supplied layout is check_verdict."
            )
        else:
            out.append(
                "is_finalizable is False: at least one required check is failed, "
                "blocked or unevaluated, so this report is not a complete design "
                "certificate."
            )

    # Limitation A -- finalization scope. Emitted only when the design is
    # finalizable and not in check mode, so a FINAL / is_finalizable=True
    # result cannot be read as construction-ready approval. It separates
    # "every mandatory check the engine models for the declared scope passed"
    # from checks that were not evaluated (a required input was missing, the
    # check is not applicable, or it is outside the implemented V1 scope)
    # and from any construction-release verdict.
    if result.is_finalizable and not result.is_check_mode:
        out.append(
            "Finalization scope: is_finalizable=True means every mandatory "
            "check this engine models and that applies to the declared design "
            "scope was evaluated and passed. It is software-rule "
            "finalizability, not construction-ready or execution-drawing "
            "approval. constructability_verified is always False, so the "
            "recommended arrangement has not been checked against real "
            "placement, congestion, economy or fabrication; any check "
            "reported NOT_EVALUATED was not evaluated, for one of three "
            "reasons: a required input for that check was missing, the "
            "check is not applicable to this arrangement, or the check is "
            "outside the implemented V1 scope; NOT_EVALUATED is therefore "
            "not a pass, and it does not by itself establish that the "
            "check is irrelevant to the design; and anchorage was verified "
            "only for the Clause "
            "9-11-6-3-3 simple-support development-length comparison, not for "
            "bar cutoff, hooks, mechanical anchorage or a full detailing "
            "review. Since the 2026-11-27 policy change the finalization "
            "gate may report conditions that do not gate: a known failure "
            "belonging to a rejected enumerated candidate (scope "
            "ENUMERATION, kind FAILURE) is listed in finalization.blockers "
            "while is_finalizable is True, because that failure says "
            "nothing about the recommended arrangement. The "
            "construction-ready decision is the engineer's, based on this "
            "report plus the unmodeled requirements."
        )

    # Limitation B -- effective-depth conflict. Emitted only when the
    # WARNING-level diagnostic is present. It explains that the supplied
    # design-assumption depth and the candidate-resolved depth differ, so the
    # As,req calculation and the candidate's capacity verification may use
    # different depths. The actual result values are used when available;
    # when they are not, the statement stays accurate without hardcoding.
    conflict_present = any(
        d.code == "CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY"
        for d in result.diagnostics
    )
    if conflict_present:
        explicit_d = (
            result.inputs.geometry.d_effective_mm
            if result.inputs is not None
            else None
        )
        candidate_d = (
            result.selection_rationale.selected_effective_depth_mm
            if result.selection_rationale is not None
            else None
        )
        if explicit_d is not None and candidate_d is not None:
            depth_statement = (
                f"the supplied design-assumption effective depth "
                f"d_effective_mm={explicit_d:g} mm differs from the "
                f"recommended candidate's effective depth resolved from its "
                f"actual bar geometry, {candidate_d:g} mm"
            )
        else:
            depth_statement = (
                "the supplied design-assumption effective depth differs from "
                "the recommended candidate's effective depth resolved from "
                "its actual bar geometry"
            )
        out.append(
            "Effective-depth conflict: " + depth_statement + ". Because of this "
            "difference the required-reinforcement area As,req is computed at "
            "the supplied design-assumption depth, while the recommended "
            "candidate's flexural-capacity and minimum-reinforcement checks "
            "are evaluated at the candidate-resolved depth; the two "
            "calculations may therefore use different effective-depth values. "
            "Review and resolve the input/geometry discrepancy before relying "
            "on this result as a final engineering design."
        )
    return out


# ============================================================================
# Canonical report mapping (single source of truth)
# ============================================================================


def build_design_report(result: DesignOrchestrationResult) -> Dict[str, Any]:
    """Project a design orchestration result into a JSON-safe mapping.

    Deterministic: the same result always yields an equal mapping (identical
    key insertion order and identical values).
    """
    projection = _Projection()

    candidates = [
        {"index": index, **projection.candidate(candidate)}
        for index, candidate in enumerate(result.candidates)
    ]
    per_candidate_checks = [
        projection.candidate_result(index, candidate_result)
        for index, candidate_result in enumerate(result.results)
    ]

    payload: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "report_kind": REPORT_KIND,
        "mode": "CHECK" if result.is_check_mode else "DESIGN",
        "inputs": (
            None if result.inputs is None else projection.snapshot(result.inputs)
        ),
        "overall_status": _overall_status(result).value,
        "is_finalizable": result.is_finalizable,
        # Anchorage verification status (schema 1.10, additive). True only when
        # the Clause 9-11-6-3-3 support-anchorage comparison was formed for the
        # recommended arrangement and PASSED; False when it was formed and
        # FAILED; None when it was not formed. The scope is reported in
        # ``limitations`` and in each candidate's ``support_anchorage`` step.
        "anchorage_verified": result.anchorage_verified,
        "check_verdict": result.check_verdict,
        "check_verdict_reason": result.check_verdict_reason,
        "as_design": projection.measurement(
            result.as_design_mm2, "mm^2", "as_design_mm2"
        ),
        "candidates": {"count": len(candidates), "items": candidates},
        "compliant_candidate_count": len(result.compliant_candidates),
        "recommended_candidate": (
            None
            if result.recommended_candidate is None
            else projection.candidate(result.recommended_candidate)
        ),
        "recommendation_status": projection.recommendation_status(result),
        "selection_rationale": (
            None
            if result.selection_rationale is None
            else projection.selection_rationale(result.selection_rationale)
        ),
        "finalization": projection.finalization(result),
        "anchorage_evidence": _anchorage_evidence_for(result),
        "per_candidate_checks": per_candidate_checks,
        "checks_summary": _checks_summary(result),
        "shear": {
            "is_shear_design_requested": result.is_shear_design_requested,
            "shear_compliant": result.shear_compliant,
            "shear_compliant_status": _shear_compliant_status(
                result.shear_compliant
            ).value,
            "required_av_over_s": projection.measurement(
                result.shear_required_mm2_per_mm,
                "mm^2/mm",
                "shear_required_mm2_per_mm",
            ),
            "minimum_av_over_s": projection.measurement(
                result.shear_min_mm2_per_mm, "mm^2/mm", "shear_min_mm2_per_mm"
            ),
            "s_max": projection.measurement(
                result.shear_s_max_mm, "mm", "shear_s_max_mm"
            ),
            "provided_stirrups": (
                None
                if result.provided_stirrups is None
                else projection.stirrups(result.provided_stirrups)
            ),
            # Effective tie inputs actually forwarded to the transverse rules.
            # They differ from ``inputs.shear.provided_*`` only when the run
            # propagated them from a supplied/selected stirrup layout (P0). The
            # snapshot above keeps the caller's original values, so the two are
            # always distinguishable.
            "effective_provided_tie_diameter_mm": projection.measurement(
                result.effective_provided_tie_diameter_mm,
                "mm",
                "effective_provided_tie_diameter_mm",
            ),
            "effective_provided_spacing_s_mm": projection.measurement(
                result.effective_provided_spacing_s_mm,
                "mm",
                "effective_provided_spacing_s_mm",
            ),
            "stirrup_selection": (
                None
                if result.stirrup_selection is None
                else projection.stirrup_selection(result.stirrup_selection)
            ),
            "steps": [
                projection.trace_step(step, f"shear_steps[{index}]")
                for index, step in enumerate(result.shear_steps)
            ],
            "diagnostics": [
                projection.diagnostic(diag) for diag in result.shear_diagnostics
            ],
            "domain": projection.shear_domain(result.shear_domain),
        },
        "development_length_steps": [
            projection.trace_step(step, f"ld_steps[{index}]")
            for index, step in enumerate(result.ld_steps)
        ],
        "flexural_extension": {
            "is_requested": result.flexural_extension_step is not None,
            "step": (
                None
                if result.flexural_extension_step is None
                else projection.trace_step(
                    result.flexural_extension_step, "flexural_extension_step"
                )
            ),
        },
        "diagnostics": [projection.diagnostic(diag) for diag in result.diagnostics],
        "limitations": _limitations(result),
    }
    payload["warnings"] = list(projection.warnings)
    return payload


# ============================================================================
# JSON output
# ============================================================================


def design_report_json(
    result: DesignOrchestrationResult, *, indent: Optional[int] = 2
) -> str:
    """Serialize an orchestration result to a deterministic JSON string.

    ``allow_nan=False`` guarantees the output is strict, parseable JSON: a
    non-finite value is projected to ``null`` (and recorded in ``warnings``)
    rather than emitted as the invalid literals ``NaN``/``Infinity``.
    """
    payload = build_design_report(result)
    return json.dumps(payload, indent=indent, ensure_ascii=False, allow_nan=False)


# ============================================================================
# Text output
# ============================================================================


def _fmt_measurement(measurement: Optional[Mapping[str, Any]]) -> str:
    if measurement is None:
        return "not available"
    if measurement["value"] is None:
        return f"non-finite/null ({measurement['unit']})"
    return f"{measurement['value']} {measurement['unit']}"


def _fmt_number(value: Optional[float]) -> str:
    """Render an optional scalar for the text report (2 decimals, or n/a)."""
    if value is None:
        return "not available"
    return f"{value:.2f}"


_ORIGIN_ORDER: Tuple[str, ...] = ("REQUIRED", "SUPPLIED", "DEFAULT", "ABSENT")


def _render_inputs(inputs: Optional[Mapping[str, Any]]) -> List[str]:
    """Render the INPUTS section from the canonical serialized snapshot."""
    lines: List[str] = ["INPUTS"]
    if inputs is None:
        lines.append(
            "  (no input snapshot attached to this result — see LIMITATIONS)"
        )
        return lines

    geometry = inputs["geometry"]
    lines.append(f"  snapshot_schema_version: {inputs['schema_version']}")
    lines.append(
        "  geometry: "
        f"bw={_fmt_measurement(geometry['bw_mm'])}; "
        f"h={_fmt_measurement(geometry['h_mm'])}; "
        f"d_effective={_fmt_measurement(geometry['d_effective_mm'])}; "
        f"section_type={geometry['section_type']}; "
        f"flange_condition={geometry['flange_condition']}; "
        f"clear_cover={_fmt_measurement(geometry['clear_cover_mm'])}; "
        f"stirrup_d={_fmt_measurement(geometry['stirrup_diameter_mm'])}"
    )
    groups = geometry["tension_rebar_groups"]
    if groups:
        described_groups = "; ".join(
            f"{group['bar_count']['value']}Φ{group['bar_diameter_mm']['value']} "
            f"(layer {group['layer_index']['value']})"
            for group in groups
        )
    else:
        described_groups = "(none supplied — design mode)"
    lines.append(f"    tension_rebar_groups: {described_groups}")

    concrete = inputs["concrete"]
    lines.append(
        "  concrete: "
        f"fc'={_fmt_measurement(concrete['fc_prime_mpa'])}; "
        f"lambda={_fmt_measurement(concrete['lambda_factor'])}; "
        f"concrete_weight_class={concrete['concrete_weight_class']}; "
        f"is_steel_fiber_normal_rc={concrete['is_steel_fiber_normal_rc']}"
    )
    rebar = inputs["rebar"]
    lines.append(
        "  rebar: "
        f"fy={_fmt_measurement(rebar['fy_mpa'])}; "
        f"fyt={_fmt_measurement(rebar['fyt_mpa'])}; "
        f"Es={_fmt_measurement(rebar['es_mpa'])}; "
        f"steel_grade={rebar['steel_grade']}; "
        f"coating_class={rebar['coating_class']}"
    )
    actions = inputs["design_actions"]
    lines.append(
        "  design actions: "
        f"Mu={_fmt_measurement(actions['mu_nmm'])}; "
        f"Vu={_fmt_measurement(actions['vu_n'])}; "
        f"Nu={_fmt_measurement(actions['nu_n'])}"
    )
    detailing = inputs["detailing"]
    lines.append(
        "  detailing: "
        f"aggregate_size={_fmt_measurement(detailing['aggregate_size_mm'])}; "
        f"coverage_exposure={detailing['coverage_exposure']}; "
        f"cover_member_class={detailing['cover_member_class']}; "
        f"cover_reinforcement_type={detailing['cover_reinforcement_type']}"
    )
    extension_inputs = inputs["flexural_extension"]
    lines.append(
        "  flexural extension inputs (Clause 9-11-6-2-4): "
        "provided_extension="
        f"{_fmt_measurement(extension_inputs['provided_mm'])}; "
        "required_development_length="
        f"{_fmt_measurement(extension_inputs['required_development_length_mm'])}"
    )
    constraints = inputs["catalog_constraints"]
    lines.append(
        "  catalog constraints: "
        f"min_bars={constraints['min_bars']['value']}; "
        f"max_bars={constraints['max_bars']['value']}; "
        f"max_excess_ratio={_fmt_measurement(constraints['max_excess_ratio'])}; "
        f"allow_mixed_two_sizes={constraints['allow_mixed_two_sizes']}"
    )
    shear = inputs["shear"]
    stirrups = shear["stirrups"]
    if stirrups is None:
        stirrup_text = "absent"
    else:
        stirrup_text = (
            f"{stirrups['num_legs']} legs d={stirrups['bar_diameter_mm']} mm "
            f"@ s={stirrups['longitudinal_spacing_s_mm']} mm"
        )
    lines.append(
        "  shear inputs: "
        f"stirrups={stirrup_text}; "
        f"provided_tie_diameter={_fmt_measurement(shear['provided_tie_diameter_mm'])}; "
        f"provided_spacing_s={_fmt_measurement(shear['provided_spacing_s_mm'])}; "
        f"provided_clear_spacing={_fmt_measurement(shear['provided_clear_spacing_mm'])}"
    )
    lines.append(
        "    longitudinal_yield_strength="
        f"{_fmt_measurement(shear['longitudinal_yield_strength_mpa'])}; "
        f"rho_w={_fmt_measurement(shear['rho_w'])}; "
        f"ag={_fmt_measurement(shear['ag_mm2'])}; "
        f"has_minimum_shear_reinforcement={shear['has_minimum_shear_reinforcement']}; "
        f"use_detailed_rho_w_equation={shear['use_detailed_rho_w_equation']}"
    )
    lines.append(
        f"  jurisdiction_mode: {inputs['governance']['jurisdiction_mode']}"
    )

    origins = inputs["origins"]
    counts = {origin: 0 for origin in _ORIGIN_ORDER}
    for origin in origins.values():
        counts[origin] += 1
    lines.append(
        "  input provenance: "
        + "; ".join(f"{origin}={counts[origin]}" for origin in _ORIGIN_ORDER)
    )
    supplied = sorted(name for name, origin in origins.items() if origin == "SUPPLIED")
    absent = sorted(name for name, origin in origins.items() if origin == "ABSENT")
    lines.append(
        "    supplied optional inputs: "
        + (", ".join(supplied) if supplied else "(none)")
    )
    lines.append(
        "    absent optional inputs: " + (", ".join(absent) if absent else "(none)")
    )
    return lines


def _render_text(payload: Mapping[str, Any]) -> str:
    lines: List[str] = []
    lines.append("BeamGenius design report")
    lines.append("=" * 24)
    lines.append(f"schema_version: {payload['schema_version']}")
    lines.append(f"report_kind: {payload['report_kind']}")
    lines.append(f"mode: {payload['mode']}")
    lines.append(f"overall_status: {payload['overall_status']}")
    lines.append(f"is_finalizable: {payload['is_finalizable']}")
    lines.append(f"check_verdict: {payload['check_verdict']}")
    lines.append(f"check_verdict_reason: {payload['check_verdict_reason']}")
    finalization = payload["finalization"]
    if finalization["blockers"]:
        lines.append(
            "FINALIZATION BLOCKERS "
            f"({finalization['blocker_count']} condition(s) in "
            f"{len(finalization['blockers'])} group(s))"
        )
        for blocker in finalization["blockers"]:
            count = "" if blocker["count"] == 1 else f" x{blocker['count']}"
            rule = f" [{blocker['rule_id']}]" if blocker["rule_id"] else ""
            lines.append(
                f"  - {blocker['kind']}/{blocker['scope']}: {blocker['label']}"
                f"{count}{rule}"
            )
            lines.append(f"      {blocker['reason']}")
    lines.append("")
    lines.extend(_render_inputs(payload["inputs"]))
    lines.append("")
    lines.append("DESIGN RESULT")
    lines.append(f"  As,design: {_fmt_measurement(payload['as_design'])}")
    lines.append("")

    candidates = payload["candidates"]
    lines.append(
        "REINFORCEMENT CANDIDATES "
        f"(enumerated: {candidates['count']}; compliant: {payload['compliant_candidate_count']})"
    )
    if not candidates["items"]:
        lines.append("  (none)")
    for item in candidates["items"]:
        lines.append(
            f"  [{item['index']}] {item['label']}  "
            f"total_area={_fmt_measurement(item['total_area'])}  "
            f"target={_fmt_measurement(item['target_area'])}  "
            f"excess={_fmt_measurement(item['excess_area'])}  "
            f"constructability_verified={item['constructability_verified']}"
        )
    lines.append("")

    recommended = payload["recommended_candidate"]
    lines.append("RECOMMENDED CANDIDATE")
    lines.append(f"  {recommended['label'] if recommended else '(none)'}")
    status = payload["recommendation_status"]
    lines.append(
        f"  recommendation status: {status['status']} "
        f"(is_provisional={status['is_provisional']}, "
        f"is_finalizable={status['is_finalizable']})"
    )
    if status["unresolved_checks"]:
        lines.append(
            "  unresolved required condition(s) of this arrangement (scope "
            "DESIGN): "
            + ", ".join(status["unresolved_checks"])
        )
    enumeration_scope = status["run_unresolved_checks_by_scope"]["ENUMERATION"]
    if enumeration_scope:
        lines.append(
            "  unresolved condition(s) contributed by REJECTED arrangements "
            "(scope ENUMERATION, they do not describe this arrangement): "
            + ", ".join(enumeration_scope)
        )
    if status["enumeration_blockers"]:
        for blocker in status["enumeration_blockers"]:
            count = "" if blocker["count"] == 1 else f" x{blocker['count']}"
            rule = f" [{blocker['rule_id']}]" if blocker["rule_id"] else ""
            lines.append(
                f"    - {blocker['kind']}/{blocker['label']}{count}{rule}"
            )
    if status["reason"]:
        lines.append(f"  {status['reason']}")
    # The support-anchorage step of the recommended arrangement, stated next
    # to the recommendation so that "FINAL" is never read without the scope
    # of the one anchorage clause that was actually verified.
    anchorage_value = payload["anchorage_verified"]
    anchorage_step = None
    if recommended is not None:
        for entry in payload["per_candidate_checks"]:
            if entry["candidate_label"] == recommended["label"]:
                for check in entry["checks"]:
                    if check["name"] == "support_anchorage":
                        anchorage_step = check["step"]
                break
    if anchorage_value is True and anchorage_step is not None:
        available = anchorage_step["intermediate_values"].get(
            "available_embedment_mm"
        )
        required = anchorage_step["intermediate_values"].get(
            "required_development_length_mm"
        )
        lines.append(
            "  support anchorage: VERIFIED per Clause 9-11-6-3-3 "
            f"(BG-ANCH-SUPPORT-001) — l_d = {_fmt_number(required)} mm <= "
            f"available embedment {_fmt_number(available)} mm. This verifies "
            "the Clause 9-11-6-3-3 support length comparison only, not hook, "
            "mechanical or cutoff anchorage."
        )
    elif anchorage_value is False and anchorage_step is not None:
        available = anchorage_step["intermediate_values"].get(
            "available_embedment_mm"
        )
        required = anchorage_step["intermediate_values"].get(
            "required_development_length_mm"
        )
        deficit = anchorage_step["intermediate_values"].get(
            "embedment_deficit_mm"
        )
        lines.append(
            "  support anchorage: FAILED per Clause 9-11-6-3-3 "
            f"(BG-ANCH-SUPPORT-001) — l_d = {_fmt_number(required)} mm > "
            f"available embedment {_fmt_number(available)} mm "
            f"(deficit {_fmt_number(deficit)} mm)."
        )
    if status["is_provisional"]:
        lines.append(
            "  This recommendation is PROVISIONAL: it is a flexural design "
            "proposal, not a finalized or buildable design. The unresolved "
            "condition(s) listed above must be closed by the designer."
        )
    rationale = payload["selection_rationale"]
    if rationale is None:
        lines.append(
            "  (no selection rationale: there is no recommended candidate)"
        )
    else:
        lines.append("CANDIDATE SELECTION RATIONALE")
        lines.append(f"  policy: {rationale['policy_id']}")
        lines.append(f"  objective: {rationale['objective']}")
        lines.append(
            f"  candidate space: {rationale['compliant_candidate_count']} compliant "
            f"of {rationale['total_candidate_count']} enumerated"
        )
        lines.append(
            f"  selected: {rationale['selected_label']} "
            f"({rationale['selected_bar_count']} bars, "
            f"uniform diameter={rationale['selected_is_uniform_diameter']}), "
            f"excess={_fmt_measurement(rationale['selected_excess_area'])}"
        )
        lines.append(
            f"  runner-up: {rationale['runner_up_label'] or '(none)'} "
            f"excess={_fmt_measurement(rationale['runner_up_excess_area'])}"
        )
        lines.append(
            f"  selection margin: {_fmt_measurement(rationale['selection_margin'])}"
            f"  (decided by the explicit tie-break: "
            f"{rationale['decided_by_tie_break']})"
        )
        lines.append(
            "  winner at its own effective depth: "
            f"d={_fmt_measurement(rationale['selected_effective_depth'])}, "
            f"phi*Mn={_fmt_measurement(rationale['selected_capacity'])}, "
            f"margin={_fmt_measurement(rationale['selected_capacity_margin'])}"
        )
        lines.append(
            "  runner-up at its own effective depth: "
            f"d={_fmt_measurement(rationale['runner_up_effective_depth'])}, "
            f"phi*Mn={_fmt_measurement(rationale['runner_up_capacity'])}, "
            f"margin={_fmt_measurement(rationale['runner_up_capacity_margin'])}"
        )
        lines.append(
            "  runner-up minus winner capacity margin "
            "(positive = the winner carries less verified reserve): "
            f"{_fmt_measurement(rationale['capacity_margin_given_up'])}"
        )
        if rationale["policy_first_choice_label"] != rationale["selected_label"]:
            lines.append(
                "  policy first choice (withheld from the recommendation): "
                f"{rationale['policy_first_choice_label']}"
            )
        if rationale["withheld_candidate_count"]:
            lines.append(
                "  withheld from the recommendation: "
                f"{rationale['withheld_candidate_count']} arrangement(s) the "
                "model cannot verify with its current rules, "
                f"e.g. {', '.join(rationale['withheld_candidate_labels'])}"
            )
        search_bounds = rationale["search_bounds"]
        lines.append(
            "  search bounds (the search is NOT exhaustive): "
            f"min_bars={search_bounds['min_bars']}, "
            f"max_bars={search_bounds['max_bars']}, "
            f"max_excess_ratio={_fmt_measurement(search_bounds['max_excess_ratio'])}, "
            f"allow_mixed_two_sizes={search_bounds['allow_mixed_two_sizes']}"
        )
        sensitivity = rationale["bounds_sensitivity"]
        if sensitivity["hidden_lower_excess_count"]:
            lines.append(
                "  bound sensitivity: "
                f"{sensitivity['hidden_lower_excess_count']} arrangement(s) "
                "outside the searched bounds provide less steel than the "
                "recommendation (least: "
                f"{_fmt_measurement(sensitivity['hidden_lowest_area'])}; "
                f"e.g. {', '.join(sensitivity['hidden_examples'])}) and were "
                "NOT evaluated; the recommendation is the least-excess "
                "compliant arrangement within the searched bounds"
            )
    lines.append("")

    lines.append(f"PER-CANDIDATE CHECKS ({len(payload['per_candidate_checks'])})")
    for entry in payload["per_candidate_checks"]:
        lines.append(
            f"  [{entry['index']}] {entry['candidate_label']}  "
            f"is_compliant={entry['is_compliant']}  "
            f"eligible_for_recommendation={entry['eligible_for_recommendation']}"
        )
        if entry["recommendation_ineligibility_reason"]:
            lines.append(
                "    withheld from the recommendation: "
                f"{entry['recommendation_ineligibility_reason']}"
            )
        for check in entry["checks"]:
            step = check["step"]
            if step is None:
                lines.append(
                    f"    - {check['name']}: NOT_EVALUATED (no trace step recorded)"
                )
            else:
                lines.append(
                    f"    - {check['name']}: {step['status']} "
                    f"(outcome={step['evaluation_outcome']}, rule={step['rule_id']}, "
                    f"value={step['final_result']} {step['unit']})"
                )
        lines.append(f"    block_reason: {entry['block_reason']}")
    lines.append("")

    summary = payload["checks_summary"]
    lines.append("CHECKS SUMMARY (trace outcomes by status)")
    lines.append(
        f"  PASS={summary['PASS']} FAIL={summary['FAIL']} "
        f"NOT_EVALUATED={summary['NOT_EVALUATED']} "
        f"UNVERIFIED_RULE_BLOCKED={summary['UNVERIFIED_RULE_BLOCKED']}"
    )
    lines.append("")

    shear = payload["shear"]
    lines.append("SHEAR")
    lines.append(f"  requested: {shear['is_shear_design_requested']}")
    lines.append(f"  shear_compliant: {shear['shear_compliant_status']}")
    lines.append(f"  required (Av/s): {_fmt_measurement(shear['required_av_over_s'])}")
    lines.append(f"  minimum (Av/s): {_fmt_measurement(shear['minimum_av_over_s'])}")
    lines.append(f"  s_max: {_fmt_measurement(shear['s_max'])}")
    stirrups = shear["provided_stirrups"]
    if stirrups is None:
        lines.append("  provided stirrups: (none)")
    else:
        lines.append(
            "  provided stirrups: "
            f"{stirrups['num_legs']} legs d={stirrups['bar_diameter_mm']} mm "
            f"@ s={stirrups['longitudinal_spacing_s_mm']} mm"
        )
    # Effective tie inputs actually used by the transverse rules. They can
    # differ from the recorded caller inputs when the run propagated them from
    # the stirrup layout (P0); the input snapshot keeps the originals.
    lines.append(
        "  effective tie diameter used: "
        f"{_fmt_measurement(shear['effective_provided_tie_diameter_mm'])}"
    )
    lines.append(
        "  effective tie spacing used: "
        f"{_fmt_measurement(shear['effective_provided_spacing_s_mm'])}"
    )
    selection = shear["stirrup_selection"]
    if selection is not None:
        lines.append(f"  stirrup selection: {selection['status']}")
        if selection["selected"] is not None:
            chosen = selection["selected"]
            lines.append(
                "    selected: "
                f"{chosen['num_legs']} legs d={chosen['bar_diameter_mm']} mm "
                f"@ s={chosen['longitudinal_spacing_s_mm']} mm"
            )
        lines.append(f"    candidates evaluated: {len(selection['evaluations'])}")
        lines.append(f"    ranking rule: {selection['ranking_rule']}")
    for step in shear["steps"]:
        lines.append(
            f"    - {step['rule_id']}: {step['status']} "
            f"(outcome={step['evaluation_outcome']})"
        )
    lines.append("")

    # Transverse-reinforcement (tie) domain. This is a projection of data the
    # canonical payload already carries under ``shear.domain``; the text report
    # previously dropped it, so an unresolved mandatory tie rule (for example a
    # MEDIUM/HIGH seismic tie-spacing rule that is not executable) was invisible
    # here while ``s_max`` above — the *shear* spacing limit of a different
    # clause — stayed numeric. The tie limits are therefore rendered explicitly,
    # including the case where no maximum was resolved.
    domain = shear["domain"]
    lines.append("TRANSVERSE REINFORCEMENT (tie rules)")
    if domain is None:
        lines.append(
            "  (no continuous shear domain was built, so the tie rules were "
            "not evaluated)"
        )
    else:
        lines.append(
            "  tie diameter lower bound: "
            f"{_fmt_measurement(domain['tie_diameter_lower_bound'])}"
        )
        lines.append(
            "  tie clear spacing minimum: "
            f"{_fmt_measurement(domain['tie_clear_spacing_min'])}"
        )
        lines.append(
            "  tie centre-to-centre spacing maximum: "
            f"{_fmt_measurement(domain['tie_cc_spacing_max'])}"
        )
        if domain["tie_cc_spacing_max"] is None:
            lines.append(
                "    (UNRESOLVED: no numeric maximum tie spacing was produced "
                "because the applicable tie-spacing rule did not pass; do not "
                "read the s_max value above as the tie-spacing requirement)"
            )
        if domain["tie_diameter_dia_step_blocked"]:
            lines.append("    (the tie-diameter step is blocked)")
        for step in domain["steps"]:
            lines.append(
                f"    - {step['rule_id']}: {step['status']} "
                f"(outcome={step['evaluation_outcome']})"
            )
    lines.append("")

    ld_steps = payload["development_length_steps"]
    lines.append(f"DEVELOPMENT LENGTH STEPS ({len(ld_steps)})")
    if not ld_steps:
        lines.append("  (none)")
    for step in ld_steps:
        lines.append(
            f"  - {step['rule_id']}: {step['status']} "
            f"(outcome={step['evaluation_outcome']}, value={step['final_result']} {step['unit']})"
        )
    lines.append("")

    extension = payload["flexural_extension"]
    lines.append("FLEXURAL BAR EXTENSION (Clause 9-11-6-2-4)")
    if not extension["is_requested"]:
        lines.append(
            "  (not requested: neither flexural_extension_provided_mm nor "
            "flexural_extension_required_development_length_mm was supplied, so "
            "BG-FLEX-EXT-001 was not evaluated)"
        )
    else:
        extension_step = extension["step"]
        if extension_step is None:
            lines.append("  (requested, but no trace step was recorded)")
        else:
            lines.append(
                f"  {extension_step['rule_id']}: {extension_step['status']} "
                f"(outcome={extension_step['evaluation_outcome']})"
            )
            for key in (
                "provided_extension_beyond_cutoff_mm",
                "required_development_length_mm",
                "extension_to_development_length_ratio",
                "extension_deficit_mm",
            ):
                if key in extension_step["intermediate_values"]:
                    lines.append(
                        "    "
                        f"{key}={extension_step['intermediate_values'][key]}"
                    )
            for diag in extension_step["diagnostics"]:
                lines.append(f"    [{diag['severity']}] {diag['code']}")
            lines.append(f"    message: {extension_step['message']}")
    lines.append("")

    diagnostics = payload["diagnostics"]
    lines.append(f"DIAGNOSTICS ({len(diagnostics)})")
    if not diagnostics:
        lines.append("  (none)")
    for diag in diagnostics:
        lines.append(
            f"  [{diag['severity']}] {diag['code']}: {diag['message']} "
            f"(rule={diag['rule_id']})"
        )
    lines.append("")

    lines.append("LIMITATIONS")
    for limitation in payload["limitations"]:
        lines.append(f"  - {limitation}")

    warnings = payload["warnings"]
    lines.append("")
    lines.append(f"WARNINGS ({len(warnings)})")
    if not warnings:
        lines.append("  (none)")
    for warning in warnings:
        lines.append(f"  - {warning}")

    return "\n".join(lines) + "\n"


def design_report_text(result: DesignOrchestrationResult) -> str:
    """Render a deterministic, engineer-readable plain-text design report."""
    return _render_text(build_design_report(result))


__all__: Tuple[str, ...] = (
    "REPORT_KIND",
    "SCHEMA_VERSION",
    "ReportStatus",
    "build_design_report",
    "design_report_json",
    "design_report_text",
    "report_status_for",
)
