"""Mabhas 9 (1399) verified support-anchorage evaluator (Clause 9-11-6-3-3).

What this module evaluates
--------------------------
The **available embedment** of positive flexural bars at a simple support, and
whether the verified tension development length ``l_d`` fits inside it::

    l_d  <=  k * M_n / V_u + l_a

with

* ``k = 1.3`` when the flexural bar ends are **confined by the compressive
  reaction at the support** (item (الف));
* ``k = 1.0`` when they are **not** so confined (item (ب)).

Source and its state
--------------------
Mabhas 9 (1399, fifth edition), Clause 9-11-6-3-3, PDF p. 225 / printed folio
205, with the symbol definitions on PDF p. 226 / printed folio 206.

The clause as printed reads (visually verified, 430 dpi crop retained at
``docs/source_evidence/mabhas9/termination/visual_2026-10-19/``):

    (الف) l_d <= (1.3 M_n / V_u + l_a)   if the flexural bar ends are confined
                                          by the compressive reaction at the
                                          support
    (ب)   l_d >= (M_n / V_u + l_a)        if they are not so confined

Items (الف) and (ب) printed **opposite** comparison directions, and the
preamble requires both, so the clause was recorded as internally inconsistent
and left non-executable (see ``CLAUSE_9-11-6-3-3_CLARIFICATION_SEARCH.md``,
2026-10-19). That record states what would resolve it: *an official
errata/corrigenda sheet for Mabhas 9 (1399, fifth edition) restating Clause
9-11-6-3-3 items (الف)/(ب), issued by the Office of National Building
Regulations*.

That sheet is retained in the record:
``docs/source_evidence/mabhas9/termination/errata_2026-10-19/`` — the official
«غلط نامه ویرایش پنجم (1399) مبحث نهم», issued by دفتر مقررات ملی و کنترل
ساختمان, document date 99/12/26 (2021-03-16), retrieved from the issuing
authority's own file (``inbr.ir/upload/ghalatname/mabhas9-v5.pdf``, archived
copy, SHA-256 ``2896f997…4abde46e0``, verified against the Wayback digest).

Errata **item 20** (page 205 / clause 9-11-6-3-3) prints the two columns:

* «متن اصلی» (original text): ``l_d >= (M_n / V_u + l_a)``
* «اصلاحیه» (correction):       ``l_d <= (M_n / V_u + l_a)``

So the corrected item (ب) is an **upper** bound, like item (الف). Both items
are therefore bounds on ``l_d`` from the same side, and the two items are
**alternatives selected by the confinement condition**, exactly as their own
printed conditions state ("if … confined" / "if … not confined"). The
two-sided-interval reading is eliminated by the errata, so no authority
decision remains outstanding on the direction or the logical structure.

What the clause defines (the datum)
-----------------------------------
The notation on printed p. 206 defines every symbol used here:

* ``M_n`` — the nominal flexural strength of the section, computed on the
  basis of **all reinforcement yielding at the section**;
* ``V_u`` — the ultimate shear force present at the section;
* ``l_a`` — **at a support**, the placement length **from the support axis to
  the bar end**; at a point of inflection, the placement length beyond the
  point of inflection, taken as the greater of ``d`` and ``12 d_b``.

``M_n / V_u`` has the dimension of a length: at the ultimate shear it is the
length over which the bar force falls from the yield force ``A_s f_y`` to zero,
i.e. the theoretical distance from the section of maximum bar stress to the
point of zero bar force. The available embedment is that length plus the
physical placement ``l_a`` beyond the support axis.

So the two datums are:

* **start** — the section of maximum bar stress, whose distance to the point
  of zero bar force is ``M_n / V_u`` (the clause's own length expression, not
  a named offset from the support);
* **end** — the **bar end**, at ``l_a`` beyond the **support axis**.

Scope of this evaluator
-----------------------
* **Simple supports only.** The clause is written for simple supports and
  points of inflection; this evaluator implements the **support** branch.
* ``l_a`` is a bar-placement (detailing) value. It is an **explicit caller
  input** and is NEVER derived from ``bw``, ``h``, ``d``, cover, span or an
  assumed bar termination.
* The **confinement state** is an explicit caller input and is never assumed:
  it selects the ``k`` factor, and the two branches differ by 30 % of
  ``M_n / V_u``.
* ``M_n`` is consumed from the verified flexural-capacity evaluation
  (``BG-FLEX-RECT-SINGLY-001``), which computes it with all tension
  reinforcement yielding, and ``l_d`` from the verified development-length
  evaluation (``BG-DEV-LENGTH-TENSION-001``). Neither is recomputed here.

What this module does NOT establish
-----------------------------------
* It does not verify hooked anchorage, mechanical anchorage, anchorage of
  cut-off bars (Clause 9-11-6-2-4, ``BG-FLEX-EXT-001``), the point-of-
  inflection branch, or any clause other than 9-11-6-3-3.
* A PASS is a **length comparison at a simple support**. It does not certify
  that the bar is detailed as assumed, that the support is simple, or that no
  other anchorage requirement applies.
* It does not permit a bar to be cut in a tension zone (Clause 9-11-6-2-5,
  still non-executable).

Deterministic outcomes
----------------------
* ``PASS`` — ``l_d <= k*M_n/V_u + l_a``.
* ``FAIL`` — the available embedment is shorter than ``l_d`` (deficit and
  utilisation reported).
* ``INVALID_INPUT`` — an input is missing or malformed.
* ``UNVERIFIED_RULE_BLOCKED`` / ``JURISDICTION_BLOCKED`` — from the gatekeeper.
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
from beamgenius.registry.catalog import RULE_BG_ANCH_SUPPORT_001
from beamgenius.registry.gatekeeper import evaluate_rule_gate

_UNIT_MM: str = "mm"

#: Confinement relaxation of item (الف): the factor applied to ``M_n / V_u``
#: when the flexural bar ends are confined by the compressive reaction at the
#: support. Item (ب) applies the unrelaxed factor 1.0.
CONFINED_MOMENT_FACTOR: float = 1.3

#: Unrelaxed factor of item (ب) (bar ends not confined by the reaction).
UNCONFINED_MOMENT_FACTOR: float = 1.0


def _invalid(
    *, code: str, field_name: str, rule_id: str, message: str
) -> EngineeringDiagnostic:
    """Return an ERROR diagnostic for a missing or malformed input."""
    return EngineeringDiagnostic(
        code=code,
        severity=DiagnosticSeverity.ERROR,
        message=message,
        rule_id=rule_id,
        field_name=field_name,
    )


def _is_strict_bool(value: object) -> bool:
    """Return True when ``value`` is a real boolean (not 0/1, not a string).

    Typed ``object`` on purpose: the runtime value can be anything a caller
    passes, and the check must stay reachable regardless of how the calling
    signature is annotated.
    """
    return isinstance(value, bool)


def available_embedment_mm(
    *,
    nominal_moment_capacity_nmm: float,
    ultimate_shear_n: float,
    support_placement_length_mm: float,
    bar_ends_confined_by_support_reaction: bool,
) -> float:
    """Return the available embedment ``k * M_n / V_u + l_a`` in mm.

    ``k`` is :data:`CONFINED_MOMENT_FACTOR` (1.3) for confined bar ends and
    :data:`UNCONFINED_MOMENT_FACTOR` (1.0) otherwise. The caller is
    responsible for validating the inputs; this function is the single
    expression of the clause's right-hand side so that the arithmetic appears
    in exactly one place.
    """
    factor = (
        CONFINED_MOMENT_FACTOR
        if bar_ends_confined_by_support_reaction
        else UNCONFINED_MOMENT_FACTOR
    )
    return (
        factor * nominal_moment_capacity_nmm / ultimate_shear_n
        + support_placement_length_mm
    )


def evaluate_support_anchorage(
    *,
    required_development_length_mm: Optional[float] = None,
    nominal_moment_capacity_nmm: Optional[float] = None,
    ultimate_shear_n: Optional[float] = None,
    support_placement_length_mm: Optional[float] = None,
    bar_ends_confined_by_support_reaction: Optional[bool] = None,
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
) -> CalculationTraceStep:
    """Evaluate Mabhas 9 Clause 9-11-6-3-3 (``BG-ANCH-SUPPORT-001``).

    ``required_development_length_mm`` is the verified tension development
    length ``l_d`` of the arrangement's bars; ``nominal_moment_capacity_nmm``
    is ``M_n`` computed with all reinforcement yielding at the section;
    ``ultimate_shear_n`` is ``V_u`` at that section;
    ``support_placement_length_mm`` is ``l_a``, the placement length from the
    support axis to the bar end; and
    ``bar_ends_confined_by_support_reaction`` selects item (الف) (True, the
    1.3 relaxation) or item (ب) (False).

    Missing inputs are reported as ``INVALID_INPUT`` with a ``MISSING_*``
    code, matching the convention of ``BG-FLEX-EXT-001``; malformed values are
    reported as ``INVALID_INPUT`` with an ``INVALID_*`` code. No input is ever
    defaulted.
    """
    rule_id = RULE_BG_ANCH_SUPPORT_001.rule_id

    raw_inputs: Dict[str, ScalarInputValue] = {
        "required_development_length_mm": required_development_length_mm,
        "nominal_moment_capacity_nmm": nominal_moment_capacity_nmm,
        "ultimate_shear_n": ultimate_shear_n,
        "support_placement_length_mm": support_placement_length_mm,
        "bar_ends_confined_by_support_reaction": (
            bar_ends_confined_by_support_reaction
        ),
    }

    # 1. Central gatekeeper check.
    gate = evaluate_rule_gate(rule_id, active_jurisdiction=jurisdiction_mode)
    if not gate.allowed:
        return gate.to_blocked_trace_step(
            normalized_inputs=raw_inputs, unit=_UNIT_MM
        )

    # 2. Well-formedness of the supplied values (INVALID_INPUT dominates).
    malformed: List[EngineeringDiagnostic] = []

    if required_development_length_mm is not None and (
        not math.isfinite(required_development_length_mm)
        or required_development_length_mm <= 0.0
    ):
        malformed.append(
            _invalid(
                code="INVALID_REQUIRED_DEVELOPMENT_LENGTH",
                field_name="required_development_length_mm",
                rule_id=rule_id,
                message=(
                    "required_development_length_mm must be finite and > 0 mm, "
                    f"got {required_development_length_mm}."
                ),
            )
        )

    if nominal_moment_capacity_nmm is not None and (
        not math.isfinite(nominal_moment_capacity_nmm)
        or nominal_moment_capacity_nmm <= 0.0
    ):
        malformed.append(
            _invalid(
                code="INVALID_NOMINAL_MOMENT_CAPACITY",
                field_name="nominal_moment_capacity_nmm",
                rule_id=rule_id,
                message=(
                    "nominal_moment_capacity_nmm must be finite and > 0 N*mm, "
                    f"got {nominal_moment_capacity_nmm}."
                ),
            )
        )

    if ultimate_shear_n is not None and (
        not math.isfinite(ultimate_shear_n) or ultimate_shear_n <= 0.0
    ):
        malformed.append(
            _invalid(
                code="INVALID_ULTIMATE_SHEAR",
                field_name="ultimate_shear_n",
                rule_id=rule_id,
                message=(
                    "ultimate_shear_n must be finite and > 0 N: it is the "
                    "divisor of M_n / V_u, so a zero or negative value cannot "
                    f"produce an available embedment, got {ultimate_shear_n}."
                ),
            )
        )

    if support_placement_length_mm is not None and (
        not math.isfinite(support_placement_length_mm)
        or support_placement_length_mm < 0.0
    ):
        malformed.append(
            _invalid(
                code="INVALID_SUPPORT_PLACEMENT_LENGTH",
                field_name="support_placement_length_mm",
                rule_id=rule_id,
                message=(
                    "support_placement_length_mm must be finite and >= 0 mm "
                    "(the placement length from the support axis to the bar "
                    f"end), got {support_placement_length_mm}."
                ),
            )
        )

    if bar_ends_confined_by_support_reaction is not None and not _is_strict_bool(
        bar_ends_confined_by_support_reaction
    ):
        malformed.append(
            _invalid(
                code="INVALID_SUPPORT_ANCHORAGE_CONFINEMENT",
                field_name="bar_ends_confined_by_support_reaction",
                rule_id=rule_id,
                message=(
                    "bar_ends_confined_by_support_reaction must be a strict "
                    "boolean: it selects item (الف) (k = 1.3) or item (ب) "
                    "(k = 1.0) and is never assumed, got "
                    f"{bar_ends_confined_by_support_reaction!r}."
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

    # 3. Required inputs (never defaulted, never inferred).
    missing: List[EngineeringDiagnostic] = []

    if required_development_length_mm is None:
        missing.append(
            _invalid(
                code="MISSING_REQUIRED_DEVELOPMENT_LENGTH",
                field_name="required_development_length_mm",
                rule_id=rule_id,
                message=(
                    "required_development_length_mm is required: Clause "
                    "9-11-6-3-3 bounds l_d by the available embedment. Supply "
                    "l_d from the verified Clause 9-21-3 evaluation "
                    "(BG-DEV-LENGTH-TENSION-001); this rule never recomputes "
                    "it and never assumes a value."
                ),
            )
        )

    if nominal_moment_capacity_nmm is None:
        missing.append(
            _invalid(
                code="MISSING_NOMINAL_MOMENT_CAPACITY",
                field_name="nominal_moment_capacity_nmm",
                rule_id=rule_id,
                message=(
                    "nominal_moment_capacity_nmm (M_n) is required: printed p. "
                    "206 defines it as the nominal flexural strength of the "
                    "section computed with all reinforcement yielding. Supply "
                    "it from the verified flexural evaluation "
                    "(BG-FLEX-RECT-SINGLY-001); it is never assumed."
                ),
            )
        )

    if ultimate_shear_n is None:
        missing.append(
            _invalid(
                code="MISSING_ULTIMATE_SHEAR",
                field_name="ultimate_shear_n",
                rule_id=rule_id,
                message=(
                    "ultimate_shear_n (V_u) is required: printed p. 206 "
                    "defines it as the ultimate shear force present at the "
                    "section, and M_n / V_u is the length term of the clause. "
                    "It is never assumed."
                ),
            )
        )

    if support_placement_length_mm is None:
        missing.append(
            _invalid(
                code="MISSING_SUPPORT_PLACEMENT_LENGTH",
                field_name="support_placement_length_mm",
                rule_id=rule_id,
                message=(
                    "support_placement_length_mm (l_a) is required: printed "
                    "p. 206 defines it at a support as the placement length "
                    "from the support axis to the bar end. It is a bar-"
                    "placement value and is never derived from bw, h, d, "
                    "cover, span or an assumed bar termination."
                ),
            )
        )

    if bar_ends_confined_by_support_reaction is None:
        missing.append(
            _invalid(
                code="MISSING_SUPPORT_ANCHORAGE_CONFINEMENT",
                field_name="bar_ends_confined_by_support_reaction",
                rule_id=rule_id,
                message=(
                    "bar_ends_confined_by_support_reaction is required: it "
                    "selects item (الف) (bar ends confined by the compressive "
                    "reaction at the support, k = 1.3) or item (ب) (not "
                    "confined, k = 1.0). The two branches differ by 30 % of "
                    "M_n / V_u, so the state is never assumed."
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

    assert required_development_length_mm is not None
    assert nominal_moment_capacity_nmm is not None
    assert ultimate_shear_n is not None
    assert support_placement_length_mm is not None
    assert bar_ends_confined_by_support_reaction is not None

    # 4. Deterministic evaluation of the single verified requirement.
    confined = bar_ends_confined_by_support_reaction
    factor = CONFINED_MOMENT_FACTOR if confined else UNCONFINED_MOMENT_FACTOR
    moment_length_mm = nominal_moment_capacity_nmm / ultimate_shear_n
    available_mm = available_embedment_mm(
        nominal_moment_capacity_nmm=nominal_moment_capacity_nmm,
        ultimate_shear_n=ultimate_shear_n,
        support_placement_length_mm=support_placement_length_mm,
        bar_ends_confined_by_support_reaction=confined,
    )
    required_mm = required_development_length_mm
    deficit_mm = max(0.0, required_mm - available_mm)
    utilisation = required_mm / available_mm

    intermediate_values: Dict[str, float] = {
        "required_development_length_mm": required_mm,
        "nominal_moment_capacity_nmm": nominal_moment_capacity_nmm,
        "ultimate_shear_n": ultimate_shear_n,
        "moment_length_mn_over_vu_mm": moment_length_mm,
        "confinement_factor": factor,
        "support_placement_length_mm": support_placement_length_mm,
        "available_embedment_mm": available_mm,
        "embedment_deficit_mm": deficit_mm,
        "embedment_utilisation_ratio": utilisation,
    }

    branch = (
        "item (الف), bar ends confined by the compressive reaction at the "
        "support, k = 1.3"
        if confined
        else "item (ب), bar ends not confined by the compressive reaction at "
        "the support, k = 1.0"
    )

    if required_mm > available_mm:
        violation = EngineeringDiagnostic(
            code="INSUFFICIENT_SUPPORT_ANCHORAGE_EMBEDMENT",
            severity=DiagnosticSeverity.ERROR,
            message=(
                "FAIL: Clause 9-11-6-3-3 requires l_d <= k*M_n/V_u + l_a. "
                f"Required l_d = {required_mm:.2f} mm; available embedment = "
                f"{available_mm:.2f} mm ({branch}: {factor:.2f} x "
                f"M_n/V_u = {moment_length_mm:.2f} mm, plus l_a = "
                f"{support_placement_length_mm:.2f} mm); a deficit of "
                f"{deficit_mm:.2f} mm."
            ),
            rule_id=rule_id,
            field_name="support_placement_length_mm",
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
        final_result=available_mm,
        unit=_UNIT_MM,
        outcome=EvaluationOutcome.PASS,
        diagnostics=(),
        message=(
            "PASS: Clause 9-11-6-3-3 is satisfied — the required development "
            f"length l_d = {required_mm:.2f} mm does not exceed the available "
            f"embedment k*M_n/V_u + l_a = {available_mm:.2f} mm ({branch}: "
            f"{factor:.2f} x {moment_length_mm:.2f} mm + "
            f"{support_placement_length_mm:.2f} mm). This verifies the "
            "Clause 9-11-6-3-3 support-anchorage length comparison only."
        ),
    )


__all__: List[str] = [
    "CONFINED_MOMENT_FACTOR",
    "UNCONFINED_MOMENT_FACTOR",
    "available_embedment_mm",
    "evaluate_support_anchorage",
]
