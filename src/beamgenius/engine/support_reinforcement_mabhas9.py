"""Mabhas 9 (1399) verified positive-reinforcement support-continuation evaluator.

Verified production rule implemented here:

- ``BG-SUPPORT-POS-001`` — continuation of positive flexural reinforcement into
  supports (Mabhas 9 Clauses 9-11-6-3-1 and 9-11-6-3-2, Printed p. 205 /
  PDF p. 225). Registered from the VERIFIED entry of ``docs/VERIFIED_RULES.md``
  ("Actual source page review (Mabhas 9, PDF Page 225, Clause 9-11-6-3-2)") and
  re-read visually at readable zoom from
  ``references/mabhas9/source/Mabhas9-v5.0-1399-ATNasr.ir.pdf`` page 225
  (printed footer 205) before implementation. The two source clauses read:

  Clause 9-11-6-3-1 (simple supports) — "At simple supports, at least one third
  of the maximum positive flexural reinforcement shall be continued at the
  bottom of the beam and shall extend into the support at least 150 mm; except
  for precast beams, where these bars shall extend at least to the centre of the
  bearing length within the support."

  Clause 9-11-6-3-2 (other supports) — "At other supports, at least one fourth of
  the maximum positive flexural reinforcement shall be continued at the bottom
  of the beam and shall extend into the support at least 150 mm. If the beam is
  part of the primary lateral-load-resisting system, such bars shall be anchored
  at the support to develop the yield stress f_y."

  Neither clause states a minimum number of continued bars; no minimum-bar
  condition is implemented here and none may be inferred.

Deterministic outcomes
----------------------

- ``PASS`` when every requirement of the applicable branch is supplied and met.
- ``FAIL`` when a supplied quantity violates the applicable branch.
- ``INVALID_INPUT`` when a required input is missing or malformed.
- ``UNVERIFIED_RULE_BLOCKED`` for the source branches whose governing requirement
  is not verified (see below).

Fail-closed boundaries (never invented, never inferred)
------------------------------------------------------

- ``support_embedment_length_mm`` is an explicit caller input. The available
  embedment is NEVER derived from ``bw``, ``h``, ``d``, cover, or an assumed bar
  termination.
- Primary lateral-load-resisting beams (Clause 9-11-6-3-2, third sentence) shall
  be anchored to develop ``f_y`` at the support. Establishing that requires the
  required/available anchorage comparison that is still unverified
  (``BG-DEV-LENGTH-PENDING`` / ``BG-BENT-ANCHOR-PENDING``), so
  ``is_primary_lateral_load_resisting=True`` returns
  ``UNVERIFIED_RULE_BLOCKED``. A caller-supplied
  ``develops_fy_at_support_face`` assertion is never accepted as a substitute and
  can never produce ``PASS``; an explicit ``False`` is reported as ``FAIL``
  because it is a definite, clause-attributed non-compliance.
- Precast beams at simple supports are governed by a different embedment datum
  (Clause 9-11-6-3-1 exception: extension at least to the centre of the bearing
  length within the support). That datum requires a bearing-length input that is
  not part of the VERIFIED record, so ``support_type=SIMPLE`` with
  ``is_precast_beam=True`` returns ``UNVERIFIED_RULE_BLOCKED`` rather than being
  checked against the 150 mm minimum alone. Interior supports carry no precast
  exception in Clause 9-11-6-3-2 and are evaluated normally.
- Clause 9-11-6-3-3 (development-length adequacy at simple supports and points of
  inflection) is NOT part of this rule and is not implemented.
"""

from __future__ import annotations

import math
from enum import Enum
from typing import Dict, List, Optional

from beamgenius.domain.enums import (
    DiagnosticSeverity,
    EvaluationOutcome,
    JurisdictionMode,
)
from beamgenius.domain.trace import (
    CalculationTraceStep,
    EngineeringDiagnostic,
    ScalarInputValue,
)
from beamgenius.registry.catalog import RULE_BG_SUPPORT_POS_001
from beamgenius.registry.gatekeeper import evaluate_rule_gate


class SupportContinuationType(str, Enum):
    """Support classification of Clauses 9-11-6-3-1 / 9-11-6-3-2."""

    SIMPLE = "SIMPLE"
    INTERIOR = "INTERIOR"


# --- BG-SUPPORT-POS-001 (Clause 9-11-6-3-1 / 9-11-6-3-2, PDF p. 225) ------
BG_SUPPORT_POS_001_SIMPLE_RATIO: float = 1.0 / 3.0
BG_SUPPORT_POS_001_INTERIOR_RATIO: float = 0.25
BG_SUPPORT_POS_001_MIN_EMBEDMENT_MM: float = 150.0

_UNIT_MM: str = "mm"


def _missing_input_diagnostic(
    *, code: str, field_name: str, rule_id: str, message: str
) -> EngineeringDiagnostic:
    """Return an ERROR diagnostic for a required input that was not supplied."""
    return EngineeringDiagnostic(
        code=code,
        severity=DiagnosticSeverity.ERROR,
        message=message,
        rule_id=rule_id,
        field_name=field_name,
    )


def _invalid_input_diagnostic(
    *, code: str, field_name: str, rule_id: str, message: str
) -> EngineeringDiagnostic:
    """Return an ERROR diagnostic for a malformed input value."""
    return EngineeringDiagnostic(
        code=code,
        severity=DiagnosticSeverity.ERROR,
        message=message,
        rule_id=rule_id,
        field_name=field_name,
    )


def evaluate_positive_reinforcement_support_continuation(
    *,
    support_type: Optional[SupportContinuationType] = None,
    as_max_positive_mm2: Optional[float] = None,
    as_positive_into_support_mm2: Optional[float] = None,
    support_embedment_length_mm: Optional[float] = None,
    is_primary_lateral_load_resisting: Optional[bool] = None,
    develops_fy_at_support_face: Optional[bool] = None,
    is_precast_beam: Optional[bool] = None,
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
) -> CalculationTraceStep:
    """Evaluate Mabhas 9 Clause 9-11-6-3-1 / 9-11-6-3-2.

    Requirements evaluated for non-primary, cast-in-place beams (all quantities
    explicit, nothing inferred):

    - ``support_type == SIMPLE``: ``as_positive_into_support_mm2`` shall be at
      least ``(1/3) * as_max_positive_mm2``, and
      ``support_embedment_length_mm`` shall be at least 150 mm.
    - ``support_type == INTERIOR``: the ratio is ``1/4`` and the embedment
      minimum is again 150 mm.

    Blocked branches (see the module docstring): primary lateral-load-resisting
    beams, and precast beams at simple supports.
    """
    rule_id = RULE_BG_SUPPORT_POS_001.rule_id

    raw_inputs: Dict[str, ScalarInputValue] = {
        "support_type": (
            support_type.value
            if isinstance(support_type, SupportContinuationType)
            else None
        ),
        "as_max_positive_mm2": as_max_positive_mm2,
        "as_positive_into_support_mm2": as_positive_into_support_mm2,
        "support_embedment_length_mm": support_embedment_length_mm,
        "is_primary_lateral_load_resisting": is_primary_lateral_load_resisting,
        "develops_fy_at_support_face": develops_fy_at_support_face,
        "is_precast_beam": is_precast_beam,
    }

    # 1. Central Gatekeeper check
    gate = evaluate_rule_gate(rule_id, active_jurisdiction=jurisdiction_mode)
    if not gate.allowed:
        return gate.to_blocked_trace_step(
            normalized_inputs=raw_inputs, unit=_UNIT_MM
        )

    # 2. Well-formedness of supplied values (INVALID_INPUT dominates)
    malformed: List[EngineeringDiagnostic] = []

    support_type_raw: object = support_type
    primary_raw: object = is_primary_lateral_load_resisting
    develops_raw: object = develops_fy_at_support_face
    precast_raw: object = is_precast_beam

    if support_type_raw is not None and not isinstance(
        support_type_raw, SupportContinuationType
    ):
        malformed.append(
            _invalid_input_diagnostic(
                code="INVALID_SUPPORT_TYPE",
                field_name="support_type",
                rule_id=rule_id,
                message=(
                    "support_type must be a SupportContinuationType member "
                    f"(SIMPLE / INTERIOR), got {support_type_raw!r}."
                ),
            )
        )

    for flag_name, flag_raw in (
        ("is_primary_lateral_load_resisting", primary_raw),
        ("develops_fy_at_support_face", develops_raw),
        ("is_precast_beam", precast_raw),
    ):
        if flag_raw is not None and not isinstance(flag_raw, bool):
            malformed.append(
                _invalid_input_diagnostic(
                    code=f"INVALID_{flag_name.upper()}",
                    field_name=flag_name,
                    rule_id=rule_id,
                    message=(
                        f"{flag_name} must be a boolean, got {flag_raw!r}."
                    ),
                )
            )

    area_inputs = (
        ("as_max_positive_mm2", as_max_positive_mm2, True),
        ("as_positive_into_support_mm2", as_positive_into_support_mm2, False),
    )
    for field_name, value, must_be_positive in area_inputs:
        if value is None:
            continue
        if not math.isfinite(value) or value < 0.0:
            malformed.append(
                _invalid_input_diagnostic(
                    code="INVALID_SUPPORT_REINFORCEMENT_AREA",
                    field_name=field_name,
                    rule_id=rule_id,
                    message=(
                        f"{field_name} must be finite and "
                        f"{'> 0' if must_be_positive else '>= 0'} mm^2, "
                        f"got {value}."
                    ),
                )
            )
        elif must_be_positive and value <= 0.0:
            malformed.append(
                _invalid_input_diagnostic(
                    code="INVALID_SUPPORT_REINFORCEMENT_AREA",
                    field_name=field_name,
                    rule_id=rule_id,
                    message=(
                        f"{field_name} must be finite and > 0 mm^2, got {value}."
                    ),
                )
            )

    if support_embedment_length_mm is not None and (
        not math.isfinite(support_embedment_length_mm)
        or support_embedment_length_mm < 0.0
    ):
        malformed.append(
            _invalid_input_diagnostic(
                code="INVALID_SUPPORT_EMBEDMENT_LENGTH",
                field_name="support_embedment_length_mm",
                rule_id=rule_id,
                message=(
                    "support_embedment_length_mm must be finite and >= 0 mm, "
                    f"got {support_embedment_length_mm}."
                ),
            )
        )

    if malformed:
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM,
            outcome=EvaluationOutcome.INVALID_INPUT,
            diagnostics=malformed,
            message=malformed[0].message,
        )

    # 3. Required inputs (never defaulted)
    missing: List[EngineeringDiagnostic] = []
    if support_type_raw is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_SUPPORT_TYPE",
                field_name="support_type",
                rule_id=rule_id,
                message=(
                    "support_type is required: the governing ratio is 1/3 at "
                    "simple supports (Clause 9-11-6-3-1) and 1/4 at other "
                    "supports (Clause 9-11-6-3-2) and must never be assumed."
                ),
            )
        )
    if as_max_positive_mm2 is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_MAX_POSITIVE_REINFORCEMENT",
                field_name="as_max_positive_mm2",
                rule_id=rule_id,
                message=(
                    "as_max_positive_mm2 is required: maximum positive flexural "
                    "reinforcement area in the span."
                ),
            )
        )
    if as_positive_into_support_mm2 is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_POSITIVE_INTO_SUPPORT_REINFORCEMENT",
                field_name="as_positive_into_support_mm2",
                rule_id=rule_id,
                message=(
                    "as_positive_into_support_mm2 is required: positive flexural "
                    "reinforcement area continued into the support."
                ),
            )
        )
    if support_embedment_length_mm is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_SUPPORT_EMBEDMENT_LENGTH",
                field_name="support_embedment_length_mm",
                rule_id=rule_id,
                message=(
                    "support_embedment_length_mm is required: the explicit "
                    "embedment length of the continued positive reinforcement "
                    "into the support. It is never derived from bw, h, d, cover, "
                    "or an assumed bar termination."
                ),
            )
        )
    if primary_raw is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_PRIMARY_LATERAL_SYSTEM_FLAG",
                field_name="is_primary_lateral_load_resisting",
                rule_id=rule_id,
                message=(
                    "is_primary_lateral_load_resisting is required: it selects "
                    "the Clause 9-11-6-3-2 f_y anchorage requirement."
                ),
            )
        )
    if precast_raw is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_PRECAST_FLAG",
                field_name="is_precast_beam",
                rule_id=rule_id,
                message=(
                    "is_precast_beam is required: Clause 9-11-6-3-1 applies a "
                    "different embedment datum to precast beams at simple "
                    "supports and must never be assumed."
                ),
            )
        )

    if missing:
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM,
            outcome=EvaluationOutcome.INVALID_INPUT,
            diagnostics=missing,
            message=missing[0].message,
        )

    assert isinstance(support_type_raw, SupportContinuationType)
    assert isinstance(primary_raw, bool)
    assert isinstance(precast_raw, bool)
    assert as_max_positive_mm2 is not None
    assert as_positive_into_support_mm2 is not None
    assert support_embedment_length_mm is not None

    # 4. Clause 9-11-6-3-2 third sentence: primary lateral-load-resisting system
    if primary_raw:
        if develops_raw is None:
            undeclared = _missing_input_diagnostic(
                code="MISSING_DEVELOPS_FY_AT_SUPPORT_FACE",
                field_name="develops_fy_at_support_face",
                rule_id=rule_id,
                message=(
                    "develops_fy_at_support_face is required when "
                    "is_primary_lateral_load_resisting is True (Clause "
                    "9-11-6-3-2): the continued positive reinforcement shall be "
                    "anchored to develop f_y at the support."
                ),
            )
            return CalculationTraceStep.from_rule(
                gate.rule,
                normalized_inputs=raw_inputs,
                intermediate_values={},
                final_result=None,
                unit=_UNIT_MM,
                outcome=EvaluationOutcome.INVALID_INPUT,
                diagnostics=(undeclared,),
                message=undeclared.message,
            )

        assert isinstance(develops_raw, bool)
        if not develops_raw:
            non_demonstrated = EngineeringDiagnostic(
                code="DEVELOPS_FY_AT_SUPPORT_FACE_NOT_DEMONSTRATED",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "FAIL: Clause 9-11-6-3-2 requires the positive reinforcement "
                    "continued into the support of a primary lateral-load-"
                    "resisting beam to be anchored to develop the yield stress "
                    "f_y at the support face; develops_fy_at_support_face is "
                    "reported False."
                ),
                rule_id=rule_id,
                field_name="develops_fy_at_support_face",
            )
            return CalculationTraceStep.from_rule(
                gate.rule,
                normalized_inputs=raw_inputs,
                intermediate_values={},
                final_result=None,
                unit=_UNIT_MM,
                outcome=EvaluationOutcome.FAIL,
                diagnostics=(non_demonstrated,),
                message=non_demonstrated.message,
            )

        unverified = EngineeringDiagnostic(
            code="PRIMARY_LATERAL_SYSTEM_ANCHORAGE_UNVERIFIED",
            severity=DiagnosticSeverity.BLOCK,
            message=(
                f"Rule '{rule_id}' is blocked: Clause 9-11-6-3-2 requires the "
                "continued positive reinforcement of a primary lateral-load-"
                "resisting beam to be anchored to develop f_y at the support, "
                "which needs the required/available anchorage comparison that is "
                "not verified. A caller-supplied develops_fy_at_support_face "
                "assertion cannot substitute for it. "
                "UNVERIFIED_RULE_BLOCKED (UNSUPPORTED_CONFIGURATION)."
            ),
            rule_id=rule_id,
            field_name="is_primary_lateral_load_resisting",
            required_verification=(
                "Visually verify and promote the required yield anchorage "
                "requirement (docs/VERIFIED_RULES.md entries BG-DEV-LENGTH-PENDING "
                "and BG-BENT-ANCHOR-PENDING) plus the available-embedment model "
                "before this branch can be evaluated."
            ),
        )
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM,
            outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
            diagnostics=(unverified,),
            message=unverified.message,
        )

    # 5. Clause 9-11-6-3-1 precast exception (simple supports only)
    if precast_raw and support_type_raw is SupportContinuationType.SIMPLE:
        precast_block = EngineeringDiagnostic(
            code="PRECAST_SIMPLE_SUPPORT_EMBEDMENT_UNVERIFIED",
            severity=DiagnosticSeverity.BLOCK,
            message=(
                f"Rule '{rule_id}' is blocked: Clause 9-11-6-3-1 requires the "
                "continued positive reinforcement of a PRECAST beam at a simple "
                "support to extend at least to the centre of the bearing length "
                "within the support, a different embedment datum from the 150 mm "
                "minimum. That datum is not part of the VERIFIED record and "
                "checking 150 mm alone could accept a non-compliant beam. "
                "UNVERIFIED_RULE_BLOCKED (UNSUPPORTED_CONFIGURATION)."
            ),
            rule_id=rule_id,
            field_name="is_precast_beam",
            required_verification=(
                "Record the Clause 9-11-6-3-1 precast embedment datum (centre of "
                "the bearing length) in docs/VERIFIED_RULES.md together with an "
                "explicit bearing/embedment input before this branch can be "
                "evaluated."
            ),
        )
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM,
            outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
            diagnostics=(precast_block,),
            message=precast_block.message,
        )

    # 6. Deterministic evaluation of the applicable clause branch
    if support_type_raw is SupportContinuationType.SIMPLE:
        required_ratio = BG_SUPPORT_POS_001_SIMPLE_RATIO
        ratio_clause = "9-11-6-3-1"
    else:
        required_ratio = BG_SUPPORT_POS_001_INTERIOR_RATIO
        ratio_clause = "9-11-6-3-2"

    required_area_mm2 = required_ratio * as_max_positive_mm2

    intermediate_values: Dict[str, float] = {
        "required_ratio": required_ratio,
        "required_positive_into_support_mm2": required_area_mm2,
        "min_support_embedment_length_mm": (
            BG_SUPPORT_POS_001_MIN_EMBEDMENT_MM
        ),
        "as_max_positive_mm2": as_max_positive_mm2,
        "as_positive_into_support_mm2": as_positive_into_support_mm2,
        "support_embedment_length_mm": support_embedment_length_mm,
    }

    violations: List[EngineeringDiagnostic] = []

    if as_positive_into_support_mm2 < required_area_mm2:
        violations.append(
            EngineeringDiagnostic(
                code="INSUFFICIENT_POSITIVE_CONTINUATION_INTO_SUPPORT",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    f"FAIL: Clause {ratio_clause} requires at least "
                    f"{'one third' if ratio_clause == '9-11-6-3-1' else 'one fourth'} "
                    f"of the maximum positive flexural reinforcement "
                    f"(>= {required_area_mm2} mm^2) to be continued into the "
                    f"support; provided {as_positive_into_support_mm2} mm^2."
                ),
                rule_id=rule_id,
                field_name="as_positive_into_support_mm2",
            )
        )

    if support_embedment_length_mm < BG_SUPPORT_POS_001_MIN_EMBEDMENT_MM:
        # Clause 9-11-6-3-1/-3-2 both state the 150 mm minimum; the governing
        # clause is the branch clause for a simple support and, for an interior
        # support, the same clause pair (both state 150 mm).
        embedment_clause = (
            "9-11-6-3-1" if ratio_clause == "9-11-6-3-1" else "9-11-6-3-2"
        )
        violations.append(
            EngineeringDiagnostic(
                code="INSUFFICIENT_SUPPORT_EMBEDMENT_LENGTH",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    f"FAIL: Clause {embedment_clause} requires the continued "
                    "positive reinforcement to extend into the support at least "
                    f"{BG_SUPPORT_POS_001_MIN_EMBEDMENT_MM} mm; provided "
                    f"{support_embedment_length_mm} mm."
                ),
                rule_id=rule_id,
                field_name="support_embedment_length_mm",
            )
        )

    if violations:
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values=intermediate_values,
            final_result=None,
            unit=_UNIT_MM,
            outcome=EvaluationOutcome.FAIL,
            diagnostics=violations,
            message=" | ".join(diag.message for diag in violations),
        )

    return CalculationTraceStep.from_rule(
        gate.rule,
        normalized_inputs=raw_inputs,
        intermediate_values=intermediate_values,
        final_result=None,
        unit=_UNIT_MM,
        outcome=EvaluationOutcome.PASS,
        diagnostics=(),
        message=(
            f"PASS: Clause {ratio_clause} is satisfied "
            f"({support_type_raw.value} support): "
            f"{as_positive_into_support_mm2} mm^2 continued "
            f">= {required_area_mm2} mm^2 "
            f"({'1/3' if ratio_clause == '9-11-6-3-1' else '1/4'} of "
            f"As,max(+) = {as_max_positive_mm2} mm^2) and embedment "
            f"{support_embedment_length_mm} mm >= "
            f"{BG_SUPPORT_POS_001_MIN_EMBEDMENT_MM} mm."
        ),
    )
