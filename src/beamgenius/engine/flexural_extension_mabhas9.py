"""Mabhas 9 (1399) verified flexural-bar-extension evaluator (Clause 9-11-6-2-4).

Verified production rule implemented here
-----------------------------------------

``BG-FLEX-EXT-001`` — extension of continued tension bars beyond the flexural
cutoff point (Mabhas 9 Clause 9-11-6-2-4, PDF p. 224 / printed folio 204).

The clause was re-read visually from the primary source
(``references/mabhas9/source/Mabhas9-v5.0-1399-ATNasr.ir.pdf``, 430 dpi crop,
retained as
``docs/source_evidence/mabhas9/termination/visual_2026-10-19/p224_clause_9-11-6-2-4.png``)
before implementation:

    «میلگردهای کششی ادامه داده شده باید حداقل طول گیرایی l_d را پس از نقطه‌ای
     که دیگر به میلگردهای قطع یا خم شده برای تحمل خمش نیازی نیست، تامین کنند.»

    "Continued tension bars shall provide at least the development length l_d
     beyond the point where the cut or bent bars are no longer required to
     resist flexure."

Why this rule is independently executable
-----------------------------------------

The clause names **both** endpoints of the measured length:

* start — the point where the cut or bent bars are no longer required to resist
  flexure (a flexural-analysis result, not a fixed offset from a support);
* end — the end of the continued bar.

It therefore defines an available-embedment datum that can be accepted as an
explicit caller input. Nothing here depends on Clause 9-11-6-3-3, whose printed
items (الف)/(ب) compare ``l_d`` in opposite directions
(``l_d <= 1.3 M_n/V_u + l_a`` vs ``l_d >= M_n/V_u + l_a``) and therefore remain
non-executable (see :mod:`beamgenius.engine.anchorage_mabhas9`).

Deterministic outcomes
----------------------

* ``PASS`` — ``provided_extension_beyond_cutoff_mm >= required_development_length_mm``.
* ``FAIL`` — the provided extension is shorter than ``l_d`` (deficit reported).
* ``INVALID_INPUT`` — an input is missing or malformed.
* ``UNVERIFIED_RULE_BLOCKED`` / ``JURISDICTION_BLOCKED`` — from the gatekeeper.

Fail-closed boundaries (never inferred, never defaulted)
-------------------------------------------------------

* ``provided_extension_beyond_cutoff_mm`` is an explicit caller input measured
  between the two datums named by the clause. It is NEVER derived from ``bw``,
  ``h``, ``d``, cover, support type, span, or an assumed bar termination.
* ``required_development_length_mm`` is the verified tension development length
  ``l_d`` (``BG-DEV-LENGTH-TENSION-001``, Clause 9-21-3, Eq. (9-21-1)). It is
  consumed as an explicit input and is NEVER recomputed here, exactly as
  ``BG-DETAIL-BUNDLE-007`` consumes its single-bar development length.
* A PASS covers Clause 9-11-6-2-4 only. It does not establish that cutting bars
  in a tension zone is permitted (Clause 9-11-6-2-5, still non-executable), does
  not verify anchorage at a support face (``anchorage_verified`` stays ``None``),
  and does not make a design finalizable.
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
from beamgenius.registry.catalog import RULE_BG_FLEX_EXT_001
from beamgenius.registry.gatekeeper import evaluate_rule_gate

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


def evaluate_flexural_extension_beyond_cutoff(
    *,
    provided_extension_beyond_cutoff_mm: Optional[float] = None,
    required_development_length_mm: Optional[float] = None,
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
) -> CalculationTraceStep:
    """Evaluate Mabhas 9 Clause 9-11-6-2-4 (``BG-FLEX-EXT-001``).

    ``provided_extension_beyond_cutoff_mm`` is the distance from the point where
    the cut or bent bars are no longer required to resist flexure to the end of
    the continued bar; ``required_development_length_mm`` is the verified tension
    development length ``l_d``. The clause is satisfied when the provided
    extension is at least ``l_d``.
    """
    rule_id = RULE_BG_FLEX_EXT_001.rule_id

    raw_inputs: Dict[str, ScalarInputValue] = {
        "provided_extension_beyond_cutoff_mm": (
            provided_extension_beyond_cutoff_mm
        ),
        "required_development_length_mm": required_development_length_mm,
    }

    # 1. Central Gatekeeper check
    gate = evaluate_rule_gate(rule_id, active_jurisdiction=jurisdiction_mode)
    if not gate.allowed:
        return gate.to_blocked_trace_step(
            normalized_inputs=raw_inputs, unit=_UNIT_MM
        )

    # 2. Well-formedness of supplied values (INVALID_INPUT dominates)
    malformed: List[EngineeringDiagnostic] = []

    if provided_extension_beyond_cutoff_mm is not None and (
        not math.isfinite(provided_extension_beyond_cutoff_mm)
        or provided_extension_beyond_cutoff_mm < 0.0
    ):
        malformed.append(
            _invalid_input_diagnostic(
                code="INVALID_PROVIDED_EXTENSION_BEYOND_CUTOFF",
                field_name="provided_extension_beyond_cutoff_mm",
                rule_id=rule_id,
                message=(
                    "provided_extension_beyond_cutoff_mm must be finite and "
                    f">= 0 mm, got {provided_extension_beyond_cutoff_mm}."
                ),
            )
        )

    if required_development_length_mm is not None and (
        not math.isfinite(required_development_length_mm)
        or required_development_length_mm <= 0.0
    ):
        malformed.append(
            _invalid_input_diagnostic(
                code="INVALID_REQUIRED_DEVELOPMENT_LENGTH",
                field_name="required_development_length_mm",
                rule_id=rule_id,
                message=(
                    "required_development_length_mm must be finite and > 0 mm, "
                    f"got {required_development_length_mm}."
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

    # 3. Required inputs (never defaulted, never inferred)
    missing: List[EngineeringDiagnostic] = []

    if provided_extension_beyond_cutoff_mm is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_PROVIDED_EXTENSION_BEYOND_CUTOFF",
                field_name="provided_extension_beyond_cutoff_mm",
                rule_id=rule_id,
                message=(
                    "provided_extension_beyond_cutoff_mm is required: Clause "
                    "9-11-6-2-4 measures the continued-bar extension from the "
                    "point where the cut or bent bars are no longer required to "
                    "resist flexure to the end of the continued bar. It is never "
                    "derived from bw, h, d, cover, support type, or an assumed "
                    "bar termination."
                ),
            )
        )

    if required_development_length_mm is None:
        missing.append(
            _missing_input_diagnostic(
                code="MISSING_REQUIRED_DEVELOPMENT_LENGTH",
                field_name="required_development_length_mm",
                rule_id=rule_id,
                message=(
                    "required_development_length_mm is required: Clause "
                    "9-11-6-2-4 requires at least the development length l_d "
                    "beyond the cutoff point. Supply l_d from the verified "
                    "Clause 9-21-3 evaluation (BG-DEV-LENGTH-TENSION-001); this "
                    "rule never recomputes it and never assumes a value."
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

    assert provided_extension_beyond_cutoff_mm is not None
    assert required_development_length_mm is not None

    # 4. Deterministic evaluation of the single verified requirement
    provided_mm = provided_extension_beyond_cutoff_mm
    required_mm = required_development_length_mm
    deficit_mm = max(0.0, required_mm - provided_mm)
    ratio = provided_mm / required_mm

    intermediate_values: Dict[str, float] = {
        "provided_extension_beyond_cutoff_mm": provided_mm,
        "required_development_length_mm": required_mm,
        "extension_to_development_length_ratio": ratio,
        "extension_deficit_mm": deficit_mm,
    }

    if provided_mm < required_mm:
        violation = EngineeringDiagnostic(
            code="INSUFFICIENT_FLEXURAL_BAR_EXTENSION_BEYOND_CUTOFF",
            severity=DiagnosticSeverity.ERROR,
            message=(
                "FAIL: Clause 9-11-6-2-4 requires the continued tension bars to "
                f"provide at least l_d = {required_mm} mm beyond the point where "
                "the cut or bent bars are no longer required to resist flexure; "
                f"provided {provided_mm} mm, a deficit of {deficit_mm} mm."
            ),
            rule_id=rule_id,
            field_name="provided_extension_beyond_cutoff_mm",
        )
        return CalculationTraceStep.from_rule(
            gate.rule,
            normalized_inputs=raw_inputs,
            intermediate_values=intermediate_values,
            final_result=None,
            unit=_UNIT_MM,
            outcome=EvaluationOutcome.FAIL,
            diagnostics=(violation,),
            message=violation.message,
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
            "PASS: Clause 9-11-6-2-4 is satisfied — the continued tension bars "
            f"extend {provided_mm} mm beyond the point where the cut or bent "
            f"bars are no longer required to resist flexure, which is at least "
            f"l_d = {required_mm} mm."
        ),
    )
