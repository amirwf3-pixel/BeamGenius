"""Mabhas 9 (1399) verified structural-integrity evaluator (Clause 9-11-6-6-1).

Verified production rule implemented here:

- ``BG-INTEG-PERIMETER-001`` — structural-integrity longitudinal reinforcement
  of cast-in-place perimeter beams (Mabhas 9 Clause 9-11-6-6-1, Printed p. 209 /
  PDF p. 229). The rule is registered from the VERIFIED entry of
  ``docs/VERIFIED_RULES.md`` (Verification Method: "Actual source page review
  (Mabhas 9, PDF Pages 229-230, Clause 9-11-6-6-1)") and was visually
  re-confirmed on the in-repository source image
  ``docs/source_evidence/mabhas9/page-0229.png``:

  1. item الف — at least one quarter of the maximum positive flexural
     reinforcement, and never fewer than two bars, shall be continuous over the
     span;
  2. item ب — at least one sixth of the support negative flexural reinforcement,
     and never fewer than two bars, shall be continuous;
  3. item پ — the structural-integrity longitudinal reinforcement shall be
     enclosed by closed stirrups or closed ties along the clear span of the
     beam.

Deterministic outcomes
----------------------

- ``PASS`` when all three requirements are provided and satisfied.
- ``FAIL`` when any requirement is provided but violated.
- ``INVALID_INPUT`` when a required input is missing or malformed.
- ``UNVERIFIED_RULE_BLOCKED`` when the applicating clause is not verified (see
  the fail-closed boundaries below).

Fail-closed boundaries (never invented, never inferred)
------------------------------------------------------

- Non-perimeter beams are governed by Clause 9-11-6-6-2, which is NOT verified
  in ``docs/VERIFIED_RULES.md``. ``is_perimeter_beam=False`` therefore returns
  ``UNVERIFIED_RULE_BLOCKED``; the numerical perimeter inputs are not required
  for that call.
- Welded / mechanical integrity-bar splices are governed by the unverified
  Clauses 9-21-4-7-1..-7-8
  (``BG-DEV-SPLICE-WELDED-MECH-PENDING``) and return
  ``UNVERIFIED_RULE_BLOCKED``.
- Lap and bearing splices are covered by separately verified rules
  (``BG-DEV-LAP-TENSION-001`` / ``BG-DEV-LAP-COMPRESSION-001`` and
  ``BG-DEV-SPLICE-BEARING-001``); this rule reports them as separately
  verifiable and never certifies the splice length itself.

No geometry is inferred anywhere: every reinforcement area, bar count,
enclosure flag, applicability flag, and splice class is an explicit
caller-supplied input.
"""

from __future__ import annotations

import math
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
from beamgenius.engine.development_lap_splice_mabhas9 import SpliceMethod
from beamgenius.registry.catalog import RULE_BG_INTEG_PERIMETER_001
from beamgenius.registry.gatekeeper import evaluate_rule_gate

# --- BG-INTEG-PERIMETER-001 (Clause 9-11-6-6-1, PDF p. 229 / Printed p. 209)
BG_INTEG_PERIMETER_001_POSITIVE_RATIO: float = 0.25
BG_INTEG_PERIMETER_001_NEGATIVE_RATIO: float = 1.0 / 6.0
BG_INTEG_PERIMETER_001_MIN_BAR_COUNT: int = 2

_UNIT_MM2: str = "mm^2"

# Splice mechanisms whose governing Mabhas 9 rule is verified separately.
_SEPARATELY_VERIFIED_SPLICE_METHODS: Dict[SpliceMethod, str] = {
    SpliceMethod.LAP: (
        "BG-DEV-LAP-TENSION-001 / BG-DEV-LAP-COMPRESSION-001 "
        "(Clauses 9-21-4-2-1 / 9-21-4-5-1)"
    ),
    SpliceMethod.BEARING: (
        "BG-DEV-SPLICE-BEARING-001 (Clause 9-21-4-6-1..-6-3)"
    ),
}

# Splice mechanisms whose governing Mabhas 9 rule is NOT verified.
_UNVERIFIED_SPLICE_METHODS = (SpliceMethod.WELDED, SpliceMethod.MECHANICAL)


def _missing_input_diagnostic(
    *,
    code: str,
    field_name: str,
    rule_id: str,
    message: str,
) -> EngineeringDiagnostic:
    """Return an ERROR diagnostic for a required input that was not supplied."""
    return EngineeringDiagnostic(
        code=code,
        severity=DiagnosticSeverity.ERROR,
        message=message,
        rule_id=rule_id,
        field_name=field_name,
    )


def _invalid_area_diagnostic(
    value: float,
    *,
    field_name: str,
    rule_id: str,
    must_be_positive: bool,
) -> EngineeringDiagnostic:
    """Return an ERROR diagnostic for a non-finite or out-of-range area."""
    lower_bound = "> 0" if must_be_positive else ">= 0"
    return EngineeringDiagnostic(
        code="INVALID_INTEGRITY_REINFORCEMENT_AREA",
        severity=DiagnosticSeverity.ERROR,
        message=(
            f"{field_name} must be finite and {lower_bound} mm^2, got {value}."
        ),
        rule_id=rule_id,
        field_name=field_name,
    )


def evaluate_structural_integrity_perimeter_beam(
    *,
    is_perimeter_beam: Optional[bool] = None,
    as_max_positive_mm2: Optional[float] = None,
    as_support_negative_mm2: Optional[float] = None,
    as_continuous_positive_provided_mm2: Optional[float] = None,
    continuous_positive_bar_count: Optional[int] = None,
    as_continuous_negative_provided_mm2: Optional[float] = None,
    continuous_negative_bar_count: Optional[int] = None,
    is_enclosed_by_closed_stirrups_over_clear_span: Optional[bool] = None,
    splice_method: Optional[SpliceMethod] = None,
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
) -> CalculationTraceStep:
    """Evaluate Mabhas 9 Clause 9-11-6-6-1 (``BG-INTEG-PERIMETER-001``).

    Requirements evaluated (all inputs explicit, nothing inferred):

    1. ``as_continuous_positive_provided_mm2 >= 0.25 * as_max_positive_mm2``
       and ``continuous_positive_bar_count >= 2``;
    2. ``as_continuous_negative_provided_mm2 >= (1/6) * as_support_negative_mm2``
       and ``continuous_negative_bar_count >= 2``;
    3. ``is_enclosed_by_closed_stirrups_over_clear_span`` is True.

    ``is_perimeter_beam`` is a REQUIRED classification: ``True`` executes the
    perimeter-beam requirements, ``False`` is governed by the unverified Clause
    9-11-6-6-2 and returns ``UNVERIFIED_RULE_BLOCKED``.

    ``splice_method`` describes how the structural-integrity bars are spliced
    (``None`` means they are continuous without a splice). Lap and bearing
    splices are governed by separately verified rules; welded and mechanical
    splices are governed by unverified rules and return
    ``UNVERIFIED_RULE_BLOCKED``.
    """
    rule_id = RULE_BG_INTEG_PERIMETER_001.rule_id

    raw_inputs: Dict[str, ScalarInputValue] = {
        "is_perimeter_beam": is_perimeter_beam,
        "as_max_positive_mm2": as_max_positive_mm2,
        "as_support_negative_mm2": as_support_negative_mm2,
        "as_continuous_positive_provided_mm2": (
            as_continuous_positive_provided_mm2
        ),
        "continuous_positive_bar_count": continuous_positive_bar_count,
        "as_continuous_negative_provided_mm2": (
            as_continuous_negative_provided_mm2
        ),
        "continuous_negative_bar_count": continuous_negative_bar_count,
        "is_enclosed_by_closed_stirrups_over_clear_span": (
            is_enclosed_by_closed_stirrups_over_clear_span
        ),
        "splice_method": (
            splice_method.value
            if isinstance(splice_method, SpliceMethod)
            else None
        ),
    }

    # 1. Central Gatekeeper check
    gate = evaluate_rule_gate(rule_id, active_jurisdiction=jurisdiction_mode)
    if not gate.allowed:
        return gate.to_blocked_trace_step(
            normalized_inputs=raw_inputs, unit=_UNIT_MM2
        )

    # 2. Deterministic input validation (well-formedness of supplied values)
    diagnostics: List[EngineeringDiagnostic] = []

    perimeter_raw: object = is_perimeter_beam
    splice_raw: object = splice_method

    if perimeter_raw is not None and not isinstance(perimeter_raw, bool):
        diagnostics.append(
            EngineeringDiagnostic(
                code="INVALID_PERIMETER_BEAM_CLASSIFICATION",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "is_perimeter_beam must be a boolean, got "
                    f"{perimeter_raw!r}."
                ),
                rule_id=rule_id,
                field_name="is_perimeter_beam",
            )
        )

    enclosure_raw: object = is_enclosed_by_closed_stirrups_over_clear_span
    if enclosure_raw is not None and not isinstance(enclosure_raw, bool):
        diagnostics.append(
            EngineeringDiagnostic(
                code="INVALID_TRANSVERSE_ENCLOSURE_FLAG",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "is_enclosed_by_closed_stirrups_over_clear_span must be a "
                    f"boolean, got {enclosure_raw!r}."
                ),
                rule_id=rule_id,
                field_name="is_enclosed_by_closed_stirrups_over_clear_span",
            )
        )

    if splice_raw is not None and not isinstance(splice_raw, SpliceMethod):
        diagnostics.append(
            EngineeringDiagnostic(
                code="INVALID_SPLICE_METHOD",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "splice_method must be a SpliceMethod enumeration member, "
                    f"got {splice_raw!r}."
                ),
                rule_id=rule_id,
                field_name="splice_method",
            )
        )

    area_inputs = (
        (
            "as_max_positive_mm2",
            as_max_positive_mm2,
            True,
        ),
        (
            "as_support_negative_mm2",
            as_support_negative_mm2,
            False,
        ),
        (
            "as_continuous_positive_provided_mm2",
            as_continuous_positive_provided_mm2,
            False,
        ),
        (
            "as_continuous_negative_provided_mm2",
            as_continuous_negative_provided_mm2,
            False,
        ),
    )
    for field_name, value, must_be_positive in area_inputs:
        if value is None:
            continue
        if not math.isfinite(value) or value < 0.0:
            diagnostics.append(
                _invalid_area_diagnostic(
                    value,
                    field_name=field_name,
                    rule_id=rule_id,
                    must_be_positive=must_be_positive,
                )
            )
        elif must_be_positive and value <= 0.0:
            diagnostics.append(
                _invalid_area_diagnostic(
                    value,
                    field_name=field_name,
                    rule_id=rule_id,
                    must_be_positive=True,
                )
            )

    resolved_positive_count: Optional[int] = None
    positive_count_raw: object = continuous_positive_bar_count
    if positive_count_raw is None:
        pass
    elif isinstance(positive_count_raw, int) and not isinstance(
        positive_count_raw, bool
    ):
        if positive_count_raw < 0:
            diagnostics.append(
                EngineeringDiagnostic(
                    code="INVALID_INTEGRITY_BAR_COUNT",
                    severity=DiagnosticSeverity.ERROR,
                    message=(
                        "continuous_positive_bar_count must be an integer "
                        f">= 0, got {positive_count_raw}."
                    ),
                    rule_id=rule_id,
                    field_name="continuous_positive_bar_count",
                )
            )
        else:
            resolved_positive_count = positive_count_raw
    else:
        diagnostics.append(
            EngineeringDiagnostic(
                code="INVALID_INTEGRITY_BAR_COUNT",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "continuous_positive_bar_count must be an integer, got "
                    f"{positive_count_raw!r}."
                ),
                rule_id=rule_id,
                field_name="continuous_positive_bar_count",
            )
        )

    resolved_negative_count: Optional[int] = None
    negative_count_raw: object = continuous_negative_bar_count
    if negative_count_raw is None:
        pass
    elif isinstance(negative_count_raw, int) and not isinstance(
        negative_count_raw, bool
    ):
        if negative_count_raw < 0:
            diagnostics.append(
                EngineeringDiagnostic(
                    code="INVALID_INTEGRITY_BAR_COUNT",
                    severity=DiagnosticSeverity.ERROR,
                    message=(
                        "continuous_negative_bar_count must be an integer "
                        f">= 0, got {negative_count_raw}."
                    ),
                    rule_id=rule_id,
                    field_name="continuous_negative_bar_count",
                )
            )
        else:
            resolved_negative_count = negative_count_raw
    else:
        diagnostics.append(
            EngineeringDiagnostic(
                code="INVALID_INTEGRITY_BAR_COUNT",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "continuous_negative_bar_count must be an integer, got "
                    f"{negative_count_raw!r}."
                ),
                rule_id=rule_id,
                field_name="continuous_negative_bar_count",
            )
        )

    if diagnostics:
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM2,
            outcome=EvaluationOutcome.INVALID_INPUT,
            diagnostics=diagnostics,
            message=diagnostics[0].message,
        )

    # 3. Applicability: Clause 9-11-6-6-1 governs perimeter beams only.
    if perimeter_raw is None:
        missing_perimeter = _missing_input_diagnostic(
            code="MISSING_PERIMETER_BEAM_CLASSIFICATION",
            field_name="is_perimeter_beam",
            rule_id=rule_id,
            message=(
                "is_perimeter_beam is required: Clause 9-11-6-6-1 governs "
                "cast-in-place perimeter beams and the member classification "
                "must never be assumed."
            ),
        )
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM2,
            outcome=EvaluationOutcome.INVALID_INPUT,
            diagnostics=(missing_perimeter,),
            message=missing_perimeter.message,
        )
    assert isinstance(perimeter_raw, bool)
    if not perimeter_raw:
        non_perimeter_diag = EngineeringDiagnostic(
            code="NON_PERIMETER_BEAM_INTEGRITY_UNVERIFIED",
            severity=DiagnosticSeverity.BLOCK,
            message=(
                f"Rule '{rule_id}' is blocked: non-perimeter beams are governed "
                "by Mabhas 9 Clause 9-11-6-6-2, which is NOT verified in "
                "docs/VERIFIED_RULES.md. "
                "UNVERIFIED_RULE_BLOCKED (UNSUPPORTED_CONFIGURATION)."
            ),
            rule_id=rule_id,
            field_name="is_perimeter_beam",
            required_verification=(
                "Visually verify and promote Mabhas 9 Clause 9-11-6-6-2 "
                "(non-perimeter structural-integrity reinforcement) before "
                "executing this rule for non-perimeter beams."
            ),
        )
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM2,
            outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
            diagnostics=(non_perimeter_diag,),
            message=non_perimeter_diag.message,
        )

    # 4. Required perimeter-beam inputs
    missing: List[EngineeringDiagnostic] = []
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
    if as_support_negative_mm2 is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_SUPPORT_NEGATIVE_REINFORCEMENT",
                field_name="as_support_negative_mm2",
                rule_id=rule_id,
                message=(
                    "as_support_negative_mm2 is required: negative flexural "
                    "reinforcement area at the support."
                ),
            )
        )
    if as_continuous_positive_provided_mm2 is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_CONTINUOUS_POSITIVE_REINFORCEMENT",
                field_name="as_continuous_positive_provided_mm2",
                rule_id=rule_id,
                message=(
                    "as_continuous_positive_provided_mm2 is required: provided "
                    "continuous positive reinforcement area."
                ),
            )
        )
    if resolved_positive_count is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_CONTINUOUS_POSITIVE_BAR_COUNT",
                field_name="continuous_positive_bar_count",
                rule_id=rule_id,
                message=(
                    "continuous_positive_bar_count is required: number of "
                    "continuous positive bars."
                ),
            )
        )
    if as_continuous_negative_provided_mm2 is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_CONTINUOUS_NEGATIVE_REINFORCEMENT",
                field_name="as_continuous_negative_provided_mm2",
                rule_id=rule_id,
                message=(
                    "as_continuous_negative_provided_mm2 is required: provided "
                    "continuous negative reinforcement area."
                ),
            )
        )
    if resolved_negative_count is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_CONTINUOUS_NEGATIVE_BAR_COUNT",
                field_name="continuous_negative_bar_count",
                rule_id=rule_id,
                message=(
                    "continuous_negative_bar_count is required: number of "
                    "continuous negative bars."
                ),
            )
        )
    if not isinstance(enclosure_raw, bool):
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_TRANSVERSE_ENCLOSURE",
                field_name="is_enclosed_by_closed_stirrups_over_clear_span",
                rule_id=rule_id,
                message=(
                    "is_enclosed_by_closed_stirrups_over_clear_span is "
                    "required: whether the structural-integrity longitudinal "
                    "reinforcement is enclosed by closed stirrups or closed "
                    "ties along the clear span."
                ),
            )
        )

    if missing:
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM2,
            outcome=EvaluationOutcome.INVALID_INPUT,
            diagnostics=missing,
            message=missing[0].message,
        )

    assert as_max_positive_mm2 is not None
    assert as_support_negative_mm2 is not None
    assert as_continuous_positive_provided_mm2 is not None
    assert as_continuous_negative_provided_mm2 is not None
    assert resolved_positive_count is not None
    assert resolved_negative_count is not None
    assert isinstance(enclosure_raw, bool)

    # 5. Splice-mechanism gate (verified vs unverified governing rules)
    assert splice_raw is None or isinstance(splice_raw, SpliceMethod)
    if isinstance(splice_raw, SpliceMethod) and (
        splice_raw in _UNVERIFIED_SPLICE_METHODS
    ):
        splice_diag = EngineeringDiagnostic(
            code="INTEGRITY_SPLICE_MECHANISM_UNVERIFIED",
            severity=DiagnosticSeverity.BLOCK,
            message=(
                f"Rule '{rule_id}' is blocked: the structural-integrity bars "
                f"are spliced by a {splice_raw.value} splice, governed by the "
                "unverified Mabhas 9 Clauses 9-21-4-7-1..-7-8 "
                "(BG-DEV-SPLICE-WELDED-MECH-PENDING). "
                "UNVERIFIED_RULE_BLOCKED (UNSUPPORTED_CONFIGURATION)."
            ),
            rule_id=rule_id,
            field_name="splice_method",
            required_verification=(
                "Visually verify and promote Mabhas 9 Clauses 9-21-4-7-1..-7-8 "
                "for welded and mechanical splices before executing this rule "
                "with spliced structural-integrity reinforcement."
            ),
        )
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values={},
            final_result=None,
            unit=_UNIT_MM2,
            outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
            diagnostics=(splice_diag,),
            message=splice_diag.message,
        )

    # 6. Deterministic evaluation of the three Clause 9-11-6-6-1 items
    required_positive_mm2 = (
        BG_INTEG_PERIMETER_001_POSITIVE_RATIO * as_max_positive_mm2
    )
    required_negative_mm2 = (
        BG_INTEG_PERIMETER_001_NEGATIVE_RATIO * as_support_negative_mm2
    )

    intermediates: Dict[str, float] = {
        "required_continuous_positive_mm2": required_positive_mm2,
        "required_continuous_negative_mm2": required_negative_mm2,
        "min_continuous_bar_count": float(
            BG_INTEG_PERIMETER_001_MIN_BAR_COUNT
        ),
        "continuous_positive_bar_count": float(resolved_positive_count),
        "continuous_negative_bar_count": float(resolved_negative_count),
    }

    violations: List[EngineeringDiagnostic] = []

    positive_area_short = (
        as_continuous_positive_provided_mm2 < required_positive_mm2
    )
    positive_count_short = (
        resolved_positive_count < BG_INTEG_PERIMETER_001_MIN_BAR_COUNT
    )
    if positive_area_short or positive_count_short:
        violations.append(
            EngineeringDiagnostic(
                code="INSUFFICIENT_CONTINUOUS_POSITIVE_INTEGRITY_REINFORCEMENT",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "FAIL: Clause 9-11-6-6-1-الف requires at least one quarter "
                    "of the maximum positive reinforcement (>= "
                    f"{required_positive_mm2} mm^2) and not fewer than "
                    f"{BG_INTEG_PERIMETER_001_MIN_BAR_COUNT} continuous bars; "
                    f"provided {as_continuous_positive_provided_mm2} mm^2 in "
                    f"{resolved_positive_count} bars."
                ),
                rule_id=rule_id,
                field_name="as_continuous_positive_provided_mm2",
            )
        )

    negative_area_short = (
        as_continuous_negative_provided_mm2 < required_negative_mm2
    )
    negative_count_short = (
        resolved_negative_count < BG_INTEG_PERIMETER_001_MIN_BAR_COUNT
    )
    if negative_area_short or negative_count_short:
        violations.append(
            EngineeringDiagnostic(
                code="INSUFFICIENT_CONTINUOUS_NEGATIVE_INTEGRITY_REINFORCEMENT",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "FAIL: Clause 9-11-6-6-1-ب requires at least one sixth of "
                    "the support negative reinforcement (>= "
                    f"{required_negative_mm2} mm^2) and not fewer than "
                    f"{BG_INTEG_PERIMETER_001_MIN_BAR_COUNT} continuous bars; "
                    f"provided {as_continuous_negative_provided_mm2} mm^2 in "
                    f"{resolved_negative_count} bars."
                ),
                rule_id=rule_id,
                field_name="as_continuous_negative_provided_mm2",
            )
        )

    if not enclosure_raw:
        violations.append(
            EngineeringDiagnostic(
                code="INTEGRITY_REINFORCEMENT_NOT_ENCLOSED",
                severity=DiagnosticSeverity.ERROR,
                message=(
                    "FAIL: Clause 9-11-6-6-1-پ requires the structural-"
                    "integrity longitudinal reinforcement to be enclosed by "
                    "closed stirrups or closed ties along the clear span of the "
                    "beam; is_enclosed_by_closed_stirrups_over_clear_span is "
                    "False."
                ),
                rule_id=rule_id,
                field_name="is_enclosed_by_closed_stirrups_over_clear_span",
            )
        )

    if violations:
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values=intermediates,
            final_result=None,
            unit=_UNIT_MM2,
            outcome=EvaluationOutcome.FAIL,
            diagnostics=violations,
            message=" | ".join(diag.message for diag in violations),
        )

    pass_diagnostics: List[EngineeringDiagnostic] = []
    if isinstance(splice_raw, SpliceMethod):
        splice_rule = _SEPARATELY_VERIFIED_SPLICE_METHODS[splice_raw]
        pass_diagnostics.append(
            EngineeringDiagnostic(
                code="INTEGRITY_SPLICE_VERIFICATION_REQUIRED",
                severity=DiagnosticSeverity.WARNING,
                message=(
                    f"Clause 9-11-6-6-1 is satisfied with {splice_raw.value} "
                    f"integrity-bar splices; the splice length itself is "
                    f"governed by the separately verified rule {splice_rule} "
                    "and is NOT certified by this check."
                ),
                rule_id=rule_id,
                field_name="splice_method",
            )
        )

    return CalculationTraceStep.from_rule(
        gate.rule,
        normalized_inputs=raw_inputs,
        intermediate_values=intermediates,
        final_result=None,
        unit=_UNIT_MM2,
        outcome=EvaluationOutcome.PASS,
        diagnostics=tuple(pass_diagnostics),
        message=(
            "PASS: structural-integrity reinforcement of the perimeter beam "
            "satisfies Clause 9-11-6-6-1 items الف, ب, and پ "
            f"(positive >= {required_positive_mm2} mm^2 in "
            f">= {BG_INTEG_PERIMETER_001_MIN_BAR_COUNT} bars; negative >= "
            f"{required_negative_mm2} mm^2 in "
            f">= {BG_INTEG_PERIMETER_001_MIN_BAR_COUNT} bars; closed "
            "stirrup/tie enclosure over the clear span)."
        ),
    )
