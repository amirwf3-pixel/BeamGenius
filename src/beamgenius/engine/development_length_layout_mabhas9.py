"""Layout-level tension development length for BeamGenius (multi-diameter layouts).

WHAT THIS MODULE IS
-------------------
``development_length_mabhas9`` evaluates the **verified** Mabhas 9 (1399)
Clause 9-21-3 development length of a **single bar** (Eq. 9-21-1, printed
p. 425 / PDF p. 445).  This module composes that verified, per-bar result over
a whole *layout* of longitudinal tension bars, so that an arrangement which
contains **more than one bar diameter** can be verified instead of being
withheld.

The composition introduces **no new Mabhas 9 clause and no new engineering
equation**.  It applies the existing verified rule to each bar diameter
present in the layout, combined the way Mabhas 9 itself combines
different-diameter requirements.

WHAT IS SOURCE-DEFINED AND WHAT IS A PROJECT COMPOSITION
--------------------------------------------------------
Three distinct things are involved.  They must not be conflated, and none of
them is a verbatim code equation for a mixed group:

1. **SOURCE-DEFINED (single bar).**  Eq. (9-21-1) and Clause 9-21-3-2-1-الف
   (Printed p. 425 / PDF p. 445) are written for *a bar*: ``l_d`` is the
   development length of *the bars in tension*, and every quantity in the
   equation (``d_b``, ``psi_s``, ``c_b``) belongs to the bar being developed.
   ``c_b`` is resolved by the verified per-bar evaluator as
   ``min(cover + d_b/2, (clear + d_b)/2)`` — the distance from the centre of
   the bar being developed to the nearest concrete surface, or half the
   centre-to-centre distance of the bars being developed.

2. **PROJECT COMPOSITION (maximum over diameters).**  The *layout's* required
   development length is the **largest** of the per-diameter values.  The
   precedent is the code's own, already-verified practice of combining
   different-diameter requirements by taking the larger value:
   * Clause 9-21-4-2 (Printed p. 438 / PDF p. 458) — different-diameter
     tension lap splice: ``l_s >= max(l_d of the larger bar, l_st of the
     smaller bar)`` — registered and executable as
     ``BG-DEV-LAP-TENSION-DIFFDIA-001``;
   * Clause 9-21-4-5-2 (Printed p. 440 / PDF p. 460) — different-diameter
     compression lap splice: ``l_sc >= max(l_dc of the larger bar, l_sc of the
     smaller bar)`` — registered as ``BG-DEV-LAP-COMPRESSION-DIFFDIA-001``.

   Every bar of a tension group must be developed for the group's anchorage to
   be adequate, so the group's required development length is the **largest**
   ``l_d`` among the diameters it contains.  This is a *composition* of a
   source-defined single-bar rule, not a source-defined mixed-group rule.

3. **PROJECT COMPOSITION (conservative mixed-group ``c_b`` bound).**  The
   source does not state which neighbour a bar is adjacent to, and it does not
   state a ``c_b`` for a group of different diameters.  This module therefore
   uses an **order-independent conservative bound** (derived in full below),
   and *documents it as a project composition* — it is NOT a verbatim code
   equation for a mixed group.

THE CONSERVATIVE MIXED-GROUP ``c_b`` BOUND (the derivation)
-----------------------------------------------------------
For a single horizontal layer with an equal clear gap ``g`` between adjacent
bars, the centre-to-centre distance of two adjacent bars of diameters
``d_i`` and ``d_j`` is

    c_c(i, j) = g + d_i/2 + d_j/2

and the code's ``c_b`` uses *half* of that distance.  The smallest such
half-distance that can occur anywhere in the layout is bounded below by the
pair of two smallest bars:

    half_c_c_group = g/2 + d_min/2        (d_min = smallest diameter present)

because ``d_i/2 + d_j/2 >= d_min`` for any adjacent pair.  This bound is
**independent of the order of the bars in the layer** and it is a **lower**
bound of the true minimum, so using it can only *reduce* ``c_b`` and therefore
only *increase* ``l_d`` — the conservative direction.

The concrete-surface limb is the **established per-bar rule**, unchanged:
the distance from the centre of a bar of diameter ``d`` to the nearest
concrete surface is ``cover + d/2``.  Across the group the smallest such
distance is ``cover + d_min/2``, i.e. the value the per-bar rule already
produces for the smallest bar.

The conservative group bound for a bar of diameter ``d`` is therefore

    c_b(d) = min( cover + d/2 , g/2 + d_min/2 )                     [1]

and the *group* value — the smallest ``c_b`` that applies anywhere in the
layout — is attained at ``d = d_min``, where [1] reduces to
``min(cover + d_min/2, g/2 + d_min/2)``.

The verified per-bar evaluator expresses its second limb as
``(clear_spacing_mm + d_b)/2``.  Solving

    (clear_equivalent(d) + d) / 2  ==  g/2 + d_min/2

gives the equivalent clear-spacing input

    clear_equivalent(d) = g + d_min - d                             [2]

which is the layout's own gap ``g`` when ``d == d_min`` (the uniform case,
where the two formulations coincide exactly) and is **smaller** than the gap
for every larger diameter — the conservative direction.  Equation [2] is what
this module feeds to the verified per-bar evaluator; it is a *synthetic*
input, not a physical clear spacing, and it is used only to reproduce the
bound [1].

The equivalent input is positive whenever the layout satisfies the verified
clear-spacing rule (Clause 9-21-2-1-1 requires
``gap >= max(25, d_b,max, 4/3*d_agg) >= d_b,max``, and therefore
``gap + d_min - d_b,max >= d_min > 0``).  If it is not positive the layout
cannot be evaluated and the step is blocked — never silently passed.

KNOWN LIMITATIONS OF THE COMPOSITION (stated, not hidden)
---------------------------------------------------------
* The **group bound is a project composition**, not a source-defined
  mixed-group equation.  The source states ``c_b`` for a bar; it does not
  state ``c_b`` for a group of different diameters.  The bound above is the
  conservative reading of the plural wording ("the bars or wires being
  developed") and it is documented as a composition.
* The **bar order inside the layer is not fixed** by the model.  The bound
  above is order-independent, so the result does not depend on it.
* The synthetic ``clear_equivalent`` input of [2] also reaches the
  Table 9-21-3 ``psi_e`` classification of the verified evaluator (the
  "epoxy tight" test compares the clear spacing with ``6*d_b``).  Because
  ``clear_equivalent <= g``, that classification can only become **more**
  conservative (a larger ``psi_e``, hence a larger ``l_d``), never less.
  It is never *less* accurate than the physical gap in the unconservative
  direction.
* Different steel grades, coating classes or top-bar placement conditions
  within one layout are **not representable**: the domain model carries one
  reinforcement set per section.

WHAT THIS MODULE DOES NOT DO
----------------------------
* It does not invent a development-length equation, a factor or a threshold.
* It does not change the verified per-bar evaluator: the uniform path
  delegates to it unchanged, so a single-diameter layout produces exactly the
  same step, bit for bit, as before.
* It does not change the anchor connection class, the top-bar placement
  condition, the coating class, the steel grade or the concrete weight class:
  those remain single, layout-level inputs, exactly as the domain model
  defines them, and they are never assumed — a missing one blocks the step.
* It does not model **bundled** bars or **multiple layers**.  A layout that
  spans more than one layer, or that the caller declares to be a bundle, is
  blocked explicitly with a stable diagnostic code and never returns a
  numeric result.  The bundle equivalent-diameter treatment of Clause
  9-21-5-6 and the bundle development-length multipliers of Clause 9-21-5-7
  are **not** integrated here; this module is not their substitute.
* It does not model **K_tr** (Eq. 9-21-2) at layout level. The per-bar
  evaluator accepts ``apply_k_tr=True`` together with explicit transverse
  reinforcement inputs, but this layout interface has no way to express the
  per-diameter bar count that Eq. (9-21-2) needs, so requesting it here is
  **blocked with a capability-specific diagnostic**
  (``LAYOUT_K_TR_NOT_SUPPORTED``) instead of being forwarded and failing on
  unrelated missing-input diagnostics. The supported path keeps the
  conservative ``K_tr = 0`` of Clause 9-21-3-2-1-الف, which is always
  permitted.

FAIL-CLOSED GUARDS (order matters)
----------------------------------
Every guard below runs **before** any path can return a numeric result:

1. **Malformed reinforcement groups** (a non-positive bar count, a non-finite
   or non-positive diameter, a non-positive layer index) return
   ``INVALID_INPUT``. A zero-count group is not a physical bar group: it must
   never contribute a diameter to the layout description, the per-diameter
   evaluation or the governing-diameter choice.
2. **Unknown bundling state** (``is_bundled is None``) returns
   ``UNVERIFIED_RULE_BLOCKED`` with ``LAYOUT_BUNDLING_STATE_UNKNOWN``. The
   engine has not established that the arrangement is unbundled, and the
   bundle-specific development-length provisions are not implemented, so a
   numeric single-bar result would be a claim the model cannot support.
   ``is_bundled=True`` keeps its existing block
   (``LAYOUT_BUNDLED_UNSUPPORTED``); only an explicit ``False`` unlocks the
   unbundled path.
3. **Unsupported K_tr** (``apply_k_tr is True``) returns
   ``UNVERIFIED_RULE_BLOCKED`` with ``LAYOUT_K_TR_NOT_SUPPORTED``.
4. **Malformed physical clear spacing** (non-finite, zero or negative)
   returns ``INVALID_INPUT`` with ``LAYOUT_INVALID_CLEAR_SPACING``. This is a
   *malformed input*, not a valid-but-unsupported geometry: the two are
   reported with different outcomes and different codes.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteWeightClass,
    DiagnosticSeverity,
    EvaluationOutcome,
    JurisdictionMode,
    SteelGradeClass,
)
from beamgenius.domain.models import RebarGroup
from beamgenius.domain.trace import (
    CalculationTraceStep,
    EngineeringDiagnostic,
    ScalarInputValue,
)
from beamgenius.domain.validation import validate_rebar_group
from beamgenius.engine.development_length_mabhas9 import evaluate_dev_length_tension
from beamgenius.registry.catalog import RULE_BG_DEV_LENGTH_TENSION_001


#: Diagnostic code emitted when the layout's clear spacing cannot be resolved
#: or is not physically positive.
LAYOUT_CLEAR_SPACING_UNRESOLVED = "LAYOUT_CLEAR_SPACING_UNRESOLVED"

#: Diagnostic code emitted when a layout spans more than one bar layer.
LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED = "LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED"

#: Diagnostic code emitted when the caller declares the layout to be a bundle.
#: The bundle equivalent-diameter treatment of Clause 9-21-5-6 and the bundle
#: development-length multipliers of Clause 9-21-5-7 are not integrated into
#: this evaluator, so a bundled layout must never be reported with a
#: single-bar, unbundled development length.
LAYOUT_BUNDLED_UNSUPPORTED = "LAYOUT_BUNDLED_UNSUPPORTED"

#: Diagnostic code emitted when the bundling state of the layout was not
#: established (``is_bundled is None``). The evaluator fails closed: it cannot
#: report a single-bar, unbundled development length for a layout it has not
#: established to be unbundled, because the bundle-specific provisions of
#: Clauses 9-21-5-6 / 9-21-5-7 are not implemented here.
LAYOUT_BUNDLING_STATE_UNKNOWN = "LAYOUT_BUNDLING_STATE_UNKNOWN"

#: Diagnostic code emitted when the bundling flag is neither a boolean nor
#: ``None`` (for example the string ``"yes"``).
LAYOUT_INVALID_BUNDLING_STATE = "LAYOUT_INVALID_BUNDLING_STATE"

#: Diagnostic code emitted when the caller requests ``apply_k_tr=True``.
#: Eq. (9-21-2) needs a per-diameter developed-bar count, which this
#: layout-level interface does not carry, so the request is refused as an
#: unsupported capability rather than reported as a set of missing inputs.
LAYOUT_K_TR_NOT_SUPPORTED = "LAYOUT_K_TR_NOT_SUPPORTED"

#: Diagnostic code emitted when the equivalent per-diameter clear spacing
#: would not be positive.
LAYOUT_EQUIVALENT_CLEAR_SPACING_NOT_POSITIVE = (
    "LAYOUT_EQUIVALENT_CLEAR_SPACING_NOT_POSITIVE"
)

#: Diagnostic code emitted when the layout's physical clear spacing is
#: malformed (non-finite, zero or negative). This is an INVALID_INPUT
#: condition, deliberately distinct from a valid-but-unsupported geometry.
LAYOUT_INVALID_CLEAR_SPACING = "LAYOUT_INVALID_CLEAR_SPACING"

#: Diagnostic code emitted when the layout declares no physical bars.
LAYOUT_NO_TENSION_BARS = "LAYOUT_NO_TENSION_BARS"

#: Diagnostic code emitted when a declared reinforcement group is not a
#: physically valid bar group (for example ``bar_count = 0``).
LAYOUT_INVALID_REBAR_GROUP = "LAYOUT_INVALID_REBAR_GROUP"


def _diameter_key(diameter_mm: float) -> str:
    """Return a stable, readable key for a bar diameter."""
    if float(diameter_mm).is_integer():
        return f"ld_diameter_{int(diameter_mm)}mm"
    return f"ld_diameter_{diameter_mm:g}mm"


def _equivalent_clear_key(diameter_mm: float) -> str:
    """Return a stable, readable key for a per-diameter equivalent spacing."""
    if float(diameter_mm).is_integer():
        return f"equivalent_clear_spacing_{int(diameter_mm)}mm"
    return f"equivalent_clear_spacing_{diameter_mm:g}mm"


def distinct_bar_diameters_mm(
    groups: Sequence[RebarGroup],
) -> Tuple[float, ...]:
    """Return the distinct bar diameters of a layout, ascending."""
    return tuple(sorted({float(group.bar_diameter_mm) for group in groups}))


def group_half_centre_to_centre_mm(
    *,
    layout_clear_spacing_mm: float,
    smallest_diameter_mm: float,
) -> float:
    """Return the conservative group bound on the half centre-to-centre
    distance of a single-layer layout with equal clear gaps.

    The bound is ``g/2 + d_min/2``: for two adjacent bars of diameters
    ``d_i`` and ``d_j`` the centre-to-centre distance is
    ``g + d_i/2 + d_j/2``, whose half is at least ``g/2 + d_min/2`` because
    ``d_i/2 + d_j/2 >= d_min`` for every pair.  It is therefore a lower bound
    of the true minimum half centre-to-centre distance and it does not depend
    on the order of the bars in the layer.

    See the module docstring for the full derivation.
    """
    return layout_clear_spacing_mm / 2.0 + smallest_diameter_mm / 2.0


def equivalent_clear_spacing_mm(
    *,
    layout_clear_spacing_mm: float,
    bar_diameter_mm: float,
    smallest_diameter_mm: float,
) -> float:
    """Return the per-diameter clear-spacing input that reproduces the layout's
    conservative group half centre-to-centre bound for ``bar_diameter_mm``.

    The verified per-bar evaluator resolves its second ``c_b`` limb as
    ``(clear_spacing_mm + d_b)/2``.  Solving that for the group bound
    ``g/2 + d_min/2`` gives ``clear + d_b = g + d_min``, i.e.

        clear_equivalent(d) = g + d_min - d

    For a uniform layout (``bar_diameter_mm == smallest_diameter_mm``) the
    result is exactly the layout's own clear gap, so the uniform and the mixed
    paths agree; for every larger diameter it is **smaller** than the gap,
    which is the conservative direction.

    See the module docstring for the derivation.
    """
    return layout_clear_spacing_mm + smallest_diameter_mm - bar_diameter_mm


def _blocked_layout_step(
    *,
    code: str,
    message: str,
    normalized_inputs: Dict[str, ScalarInputValue],
    intermediate_values: Optional[Dict[str, float]] = None,
    diagnostics: Sequence[EngineeringDiagnostic] = (),
) -> CalculationTraceStep:
    """Return an explicit blocked step for an unsupported layout."""
    return CalculationTraceStep.from_rule(
        RULE_BG_DEV_LENGTH_TENSION_001,
        normalized_inputs=normalized_inputs,
        intermediate_values=intermediate_values or {},
        final_result=None,
        unit="mm",
        outcome=EvaluationOutcome.UNVERIFIED_RULE_BLOCKED,
        diagnostics=tuple(diagnostics),
        message=message,
    )


def _invalid_layout_step(
    *,
    message: str,
    normalized_inputs: Dict[str, ScalarInputValue],
    diagnostics: Sequence[EngineeringDiagnostic] = (),
    intermediate_values: Optional[Dict[str, float]] = None,
) -> CalculationTraceStep:
    """Return an explicit INVALID_INPUT step for a malformed layout.

    Malformed input is deliberately *not* reported as
    ``UNVERIFIED_RULE_BLOCKED``: a zero-count bar group or a negative clear
    spacing is a caller error, not a valid-but-unsupported geometry.
    """
    return CalculationTraceStep.from_rule(
        RULE_BG_DEV_LENGTH_TENSION_001,
        normalized_inputs=normalized_inputs,
        intermediate_values=intermediate_values or {},
        final_result=None,
        unit="mm",
        outcome=EvaluationOutcome.INVALID_INPUT,
        diagnostics=tuple(diagnostics),
        message=message,
    )


def _invalid_flag_diagnostic(
    value: object,
    *,
    field: str,
    code: str,
    allow_none: bool,
) -> Optional[EngineeringDiagnostic]:
    """Return an INVALID_INPUT diagnostic when a flag has the wrong type.

    The parameter is typed ``object`` on purpose: the runtime value can be
    anything a caller passes, and the check must remain reachable regardless of
    how the calling signature is annotated.
    """
    if isinstance(value, bool):
        return None
    if value is None and allow_none:
        return None
    return EngineeringDiagnostic(
        code=code,
        severity=DiagnosticSeverity.ERROR,
        message=(
            f"Input '{field}' must be a strict boolean"
            + (" or None" if allow_none else "")
            + f", got {value!r} ({type(value).__name__}) -> INVALID_INPUT."
        ),
        rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
        field_name=field,
    )


def evaluate_layout_development_length(
    *,
    groups: Sequence[RebarGroup],
    clear_spacing_mm: Optional[float],
    concrete_cover_mm: Optional[float],
    yield_stress_mpa: float,
    concrete_strength_mpa: float,
    steel_grade: Optional[SteelGradeClass] = None,
    concrete_weight_class: Optional[ConcreteWeightClass] = None,
    coating_class: Optional[BarCoatingClass] = None,
    top_bar_placement: Optional[bool] = None,
    apply_k_tr: bool = False,
    is_bundled: Optional[bool] = None,
    jurisdiction_mode: JurisdictionMode = JurisdictionMode.MABHAS_9_COMPLIANCE,
) -> CalculationTraceStep:
    """Evaluate the tension development length of a longitudinal bar layout.

    For a **uniform** layout the verified per-bar evaluator
    (``evaluate_dev_length_tension``) is called unchanged and its step is
    returned unchanged: a single-diameter layout therefore behaves exactly as
    it did before this module existed.

    For a **mixed-diameter** layout the verified evaluator is called once per
    distinct diameter, each with that diameter's own equivalent clear spacing
    (the synthetic input that reproduces the conservative group bound of the
    module docstring), and the layout's development length is the **largest**
    of the per-diameter results — the same "take the larger value"
    combination Mabhas 9 applies to different-diameter bars in Clauses
    9-21-4-2 and 9-21-4-5-2.

    The returned step is a step of ``BG-DEV-LENGTH-TENSION-001`` (the rule
    that was applied).  Its ``intermediate_values`` carry the per-diameter
    development lengths, the governing diameter, the layout development
    length, the conservative group half centre-to-centre bound and the
    per-diameter equivalent clear spacings, so the composition is fully
    auditable.

    Missing required inputs (steel grade, concrete weight class, coating
    class, top-bar placement, cover or clear spacing) are **never assumed**:
    they block the step exactly as they block the per-bar evaluator.

    **Unsupported geometry is blocked, never approximated.** A layout that
    spans more than one layer (``LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED``) or that
    the caller declares to be a bundle (``LAYOUT_BUNDLED_UNSUPPORTED``)
    returns an explicit blocked step with no numeric result.  The guard is
    applied **before** the uniform delegation as well as in the mixed path, so
    a uniform layout is never evaluated through a single-layer or unbundled
    derivation that does not apply to it.

    **The bundling state must be established.** Only an explicit
    ``is_bundled=False`` unlocks the unbundled evaluation. ``is_bundled=True``
    keeps its block (``LAYOUT_BUNDLED_UNSUPPORTED``); ``is_bundled=None``
    blocks with ``LAYOUT_BUNDLING_STATE_UNKNOWN``, because the engine has not
    established that the arrangement is unbundled and the bundle-specific
    development-length provisions are not implemented here. No path returns a
    numeric result for an unknown bundling state.

    **Malformed input is INVALID_INPUT, not BLOCKED.** A reinforcement group
    that is not a physical bar group (``bar_count <= 0``, a non-finite or
    non-positive diameter, a non-positive layer index) and a physical clear
    spacing that is non-finite, zero or negative are caller errors: they are
    rejected with ``INVALID_INPUT`` before they can influence the layout
    description, the per-diameter evaluation or the governing diameter. A
    zero-count group is never accepted as a physical bar group, so it can
    never introduce a phantom diameter.

    **K_tr is not supported at layout level.** ``apply_k_tr=True`` blocks with
    the capability-specific code ``LAYOUT_K_TR_NOT_SUPPORTED`` rather than
    being forwarded and failing on unrelated missing-input diagnostics. The
    supported path keeps the conservative ``K_tr = 0`` of Clause
    9-21-3-2-1-الف.
    """
    group_list = list(groups)

    # --- Malformed reinforcement groups (INVALID_INPUT) ------------------
    # A group that is not a physical bar group must be rejected BEFORE its
    # diameter can reach the layout description, the per-diameter evaluation
    # or the governing-diameter choice. A zero-count group would otherwise
    # introduce a phantom diameter and change the reported layout and the
    # reported development length.
    group_diagnostics: List[EngineeringDiagnostic] = []
    for index, group in enumerate(group_list):
        found = list(
            validate_rebar_group(
                group, rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id
            )
        )
        if not found:
            continue
        group_diagnostics.extend(found)
        group_diagnostics.append(EngineeringDiagnostic(
            code=LAYOUT_INVALID_REBAR_GROUP,
            severity=DiagnosticSeverity.ERROR,
            message=(
                f"The layout declares reinforcement group #{index} "
                f"({group.bar_count} x {group.bar_diameter_mm:g} mm, layer "
                f"{group.layer_index}) which is not a physically valid bar "
                "group; a zero-count group is not a bar group and must not "
                "contribute a diameter to the layout -> INVALID_INPUT."
            ),
            rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
            field_name="tension_rebar_groups",
        ))
        break
    if group_diagnostics:
        return _invalid_layout_step(
            message=(
                "Development length evaluation refused: the layout declares a "
                "reinforcement group that is not a physically valid bar group "
                "-> INVALID_INPUT."
            ),
            normalized_inputs={
                "declared_groups": ", ".join(
                    f"{group.bar_count}x{group.bar_diameter_mm:g}mm"
                    f"@layer{group.layer_index}"
                    for group in group_list
                ),
                "is_bundled": is_bundled,
            },
            diagnostics=tuple(group_diagnostics),
        )

    diameters = distinct_bar_diameters_mm(group_list)

    if not diameters:
        return _blocked_layout_step(
            code=LAYOUT_CLEAR_SPACING_UNRESOLVED,
            message=(
                "Development length evaluation skipped: the layout declares "
                "no longitudinal tension bars."
            ),
            normalized_inputs={"bar_diameter_mm": None},
            diagnostics=(EngineeringDiagnostic(
                code=LAYOUT_CLEAR_SPACING_UNRESOLVED,
                severity=DiagnosticSeverity.BLOCK,
                message=(
                    "No tension rebar group was supplied, so the development "
                    "length cannot be evaluated -> BLOCKED."
                ),
                rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                field_name="tension_rebar_groups",
            ),),
        )

    # The layout description counts BARS, not groups: a group of two Φ25 bars
    # is "2x25mm", not "1x25mm".
    layout_description = " + ".join(
        f"{sum(g.bar_count for g in group_list if g.bar_diameter_mm == d)}x"
        f"{d:g}mm"
        for d in diameters
    )

    normalized_inputs: Dict[str, ScalarInputValue] = {
        "layout": layout_description,
        "distinct_bar_diameters_mm": ", ".join(f"{d:g}" for d in diameters),
        "steel_grade": getattr(steel_grade, "value", None),
        "yield_stress_mpa": yield_stress_mpa,
        "concrete_strength_mpa": concrete_strength_mpa,
        "concrete_weight_class": getattr(concrete_weight_class, "value", None),
        "coating_class": getattr(coating_class, "value", None),
        "top_bar_placement": top_bar_placement,
        "concrete_cover_mm": concrete_cover_mm,
        "clear_spacing_mm": clear_spacing_mm,
        "is_bundled": is_bundled,
    }

    # --- Unsupported geometry: multiple layers ---------------------------
    # The clear-gap derivation used here is the single-layer derivation, and
    # the repository's multi-layer spacing is explicitly blocked elsewhere too.
    # The guard is applied BEFORE the uniform delegation: a uniform layout
    # spanning two layers would otherwise be evaluated through a fictitious
    # single-layer clear gap.
    if any(group.layer_index != 1 for group in group_list):
        return _blocked_layout_step(
            code=LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED,
            message=(
                "Development length evaluation skipped: the layout spans "
                "more than one bar layer, and the development-length "
                "evaluation is supported for a single layer only."
            ),
            normalized_inputs=normalized_inputs,
            diagnostics=(EngineeringDiagnostic(
                code=LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED,
                severity=DiagnosticSeverity.BLOCK,
                message=(
                    "The development-length evaluation uses the single-layer "
                    "clear-gap derivation; a layout with bars in more than one "
                    "layer cannot be evaluated -> BLOCKED."
                ),
                rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                field_name="tension_rebar_groups",
            ),),
        )

    # --- Malformed control flags (INVALID_INPUT) -------------------------
    # Checked before the geometry guards so that a wrongly-typed flag is
    # reported as malformed input instead of being silently coerced.
    bundling_flag_diag = _invalid_flag_diagnostic(
        is_bundled,
        field="is_bundled",
        code=LAYOUT_INVALID_BUNDLING_STATE,
        allow_none=True,
    )
    if bundling_flag_diag is not None:
        return _invalid_layout_step(
            message=(
                "Development length evaluation refused: is_bundled must be a "
                f"strict boolean or None, got {is_bundled!r} -> INVALID_INPUT."
            ),
            normalized_inputs=normalized_inputs,
            diagnostics=(bundling_flag_diag,),
        )
    k_tr_flag_diag = _invalid_flag_diagnostic(
        apply_k_tr,
        field="apply_k_tr",
        code="LAYOUT_INVALID_K_TR_FLAG",
        allow_none=False,
    )
    if k_tr_flag_diag is not None:
        return _invalid_layout_step(
            message=(
                "Development length evaluation refused: apply_k_tr must be a "
                f"strict boolean, got {apply_k_tr!r} -> INVALID_INPUT."
            ),
            normalized_inputs=normalized_inputs,
            diagnostics=(k_tr_flag_diag,),
        )

    # --- Unsupported geometry: bundled bars ------------------------------
    # The bundle equivalent diameter of Clause 9-21-5-6 and the bundle
    # development-length multipliers of Clause 9-21-5-7 are NOT integrated
    # here, so a bundled layout must never be reported with a single-bar,
    # unbundled development length.
    if is_bundled is True:
        return _blocked_layout_step(
            code=LAYOUT_BUNDLED_UNSUPPORTED,
            message=(
                "Development length evaluation skipped: the layout is a "
                "bundle, and the bundle development-length treatment of "
                "Clause 9-21-5-7 is not integrated into this evaluation."
            ),
            normalized_inputs=normalized_inputs,
            diagnostics=(EngineeringDiagnostic(
                code=LAYOUT_BUNDLED_UNSUPPORTED,
                severity=DiagnosticSeverity.BLOCK,
                message=(
                    "A bundled layout cannot be evaluated by the single-bar "
                    "development-length rule: the bundle equivalent diameter "
                    "of Clause 9-21-5-6 and the bundle development-length "
                    "multipliers of Clause 9-21-5-7 are not integrated here, "
                    "so a single-bar result would be misleading -> BLOCKED."
                ),
                rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                field_name="is_bundled",
            ),),
        )

    # --- Bundling state must be established (FAIL CLOSED) ----------------
    # Only an explicit False unlocks the unbundled evaluation. ``None`` means
    # the engine has NOT established that the arrangement is unbundled, and
    # the bundle-specific provisions are not implemented, so a numeric
    # single-bar result would be a claim the model cannot support. This guard
    # runs before the uniform delegation AND before the mixed path, so no
    # path can return a computed development length for an unknown bundling
    # state.
    if is_bundled is None:
        return _blocked_layout_step(
            code=LAYOUT_BUNDLING_STATE_UNKNOWN,
            message=(
                "Development length evaluation skipped: the bundling state of "
                "the layout was not declared, and the bundle-specific "
                "development-length provisions of Clauses 9-21-5-6 / 9-21-5-7 "
                "are not implemented, so the layout cannot be evaluated as an "
                "unbundled arrangement -> BLOCKED."
            ),
            normalized_inputs=normalized_inputs,
            diagnostics=(EngineeringDiagnostic(
                code=LAYOUT_BUNDLING_STATE_UNKNOWN,
                severity=DiagnosticSeverity.BLOCK,
                message=(
                    "is_bundled is None: the bundling state is unknown or "
                    "missing. The engine cannot assume the layout is unbundled, "
                    "because a bundled layout is developed with the equivalent "
                    "diameter of Clause 9-21-5-6 and the multipliers of Clause "
                    "9-21-5-7, which are not integrated here. Declare "
                    "is_bundled=False for an unbundled arrangement -> BLOCKED."
                ),
                rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                field_name="is_bundled",
            ),),
        )

    # --- K_tr is not supported by this interface -------------------------
    # The per-bar evaluator can resolve Eq. (9-21-2) when it is given
    # transverse_area_mm2, transverse_spacing_mm and developed_bar_count.
    # This layout interface carries none of them, and the developed bar count
    # would have to be resolved per diameter, so the request is refused as an
    # unsupported capability - with its own code, not a missing-input report.
    if apply_k_tr is True:
        return _blocked_layout_step(
            code=LAYOUT_K_TR_NOT_SUPPORTED,
            message=(
                "Development length evaluation skipped: K_tr (Eq. 9-21-2) is "
                "not supported at layout level, because the transverse "
                "reinforcement inputs and the per-diameter developed-bar count "
                "that Eq. (9-21-2) requires are not part of this interface. "
                "The supported evaluation uses the conservative K_tr = 0 of "
                "Clause 9-21-3-2-1-الف -> BLOCKED."
            ),
            normalized_inputs=normalized_inputs,
            diagnostics=(EngineeringDiagnostic(
                code=LAYOUT_K_TR_NOT_SUPPORTED,
                severity=DiagnosticSeverity.BLOCK,
                message=(
                    "apply_k_tr=True was requested, but this layout-level "
                    "evaluation does not implement K_tr: it has no transverse "
                    "area, transverse spacing or per-diameter developed-bar "
                    "count input, and resolving the bar count per diameter is "
                    "not implemented. This is a capability limitation, not a "
                    "missing-input condition -> BLOCKED. Evaluate the "
                    "arrangement with apply_k_tr=False (K_tr = 0, always "
                    "permitted by Clause 9-21-3-2-1-الف) instead."
                ),
                rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                field_name="apply_k_tr",
            ),),
        )

    # --- Malformed physical clear spacing (INVALID_INPUT) ----------------
    # Applied before the uniform/mixed delegation so both paths reject the
    # same malformed value with the same outcome and the same code. A missing
    # spacing (None) is NOT malformed: it stays a missing input, which the
    # per-bar evaluator blocks as MISSING_CLEAR_SPACING_MM.
    if clear_spacing_mm is not None and (
        not isinstance(clear_spacing_mm, (int, float))
        or isinstance(clear_spacing_mm, bool)
        or not math.isfinite(float(clear_spacing_mm))
        or float(clear_spacing_mm) <= 0.0
    ):
        return _invalid_layout_step(
            message=(
                "Development length evaluation refused: the physical clear "
                f"spacing {clear_spacing_mm!r} mm is not finite and positive "
                "-> INVALID_INPUT."
            ),
            normalized_inputs=normalized_inputs,
            diagnostics=(EngineeringDiagnostic(
                code=LAYOUT_INVALID_CLEAR_SPACING,
                severity=DiagnosticSeverity.ERROR,
                message=(
                    f"The physical clear spacing between adjacent longitudinal "
                    f"bars must be finite and > 0 mm, got {clear_spacing_mm!r}. "
                    "A non-finite, zero or negative spacing is a malformed "
                    "input, not an unsupported geometry -> INVALID_INPUT."
                ),
                rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                field_name="clear_spacing_mm",
            ),),
        )

    # --- Uniform layout: delegate unchanged ------------------------------
    if len(diameters) == 1:
        return evaluate_dev_length_tension(
            steel_grade=steel_grade,
            bar_diameter_mm=diameters[0],
            yield_stress_mpa=yield_stress_mpa,
            concrete_strength_mpa=concrete_strength_mpa,
            concrete_weight_class=concrete_weight_class,
            coating_class=coating_class,
            top_bar_placement=top_bar_placement,
            concrete_cover_mm=concrete_cover_mm,
            clear_spacing_mm=clear_spacing_mm,
            apply_k_tr=apply_k_tr,
            apply_excess_reinforcement_reduction=False,
            jurisdiction_mode=jurisdiction_mode,
        )

    # --- Mixed layout ----------------------------------------------------
    smallest = diameters[0]
    group_half_cc = (
        group_half_centre_to_centre_mm(
            layout_clear_spacing_mm=clear_spacing_mm,
            smallest_diameter_mm=smallest,
        )
        if clear_spacing_mm is not None
        else None
    )

    per_diameter_steps: Dict[float, CalculationTraceStep] = {}
    for diameter in diameters:
        if clear_spacing_mm is None:
            equivalent_clear: Optional[float] = None
        else:
            equivalent_clear = equivalent_clear_spacing_mm(
                layout_clear_spacing_mm=clear_spacing_mm,
                bar_diameter_mm=diameter,
                smallest_diameter_mm=smallest,
            )
        if equivalent_clear is not None and equivalent_clear <= 0.0:
            return _blocked_layout_step(
                code=LAYOUT_EQUIVALENT_CLEAR_SPACING_NOT_POSITIVE,
                message=(
                    f"Development length evaluation skipped: the equivalent "
                    f"clear spacing for the {diameter:g} mm bars of the mixed "
                    "layout is not positive, so the confinement distance of "
                    "Clause 9-21-3-2-1 cannot be established -> BLOCKED."
                ),
                normalized_inputs=normalized_inputs,
                intermediate_values={"equivalent_clear_spacing_mm": equivalent_clear},
                diagnostics=(EngineeringDiagnostic(
                    code=LAYOUT_EQUIVALENT_CLEAR_SPACING_NOT_POSITIVE,
                    severity=DiagnosticSeverity.BLOCK,
                    message=(
                        f"For the {diameter:g} mm bars the conservative group "
                        "half centre-to-centre bound implies a non-positive "
                        "equivalent clear spacing; the layout's geometry is "
                        "not resolvable -> BLOCKED."
                    ),
                    rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                    field_name="clear_spacing_mm",
                ),),
            )
        per_diameter_steps[diameter] = evaluate_dev_length_tension(
            steel_grade=steel_grade,
            bar_diameter_mm=diameter,
            yield_stress_mpa=yield_stress_mpa,
            concrete_strength_mpa=concrete_strength_mpa,
            concrete_weight_class=concrete_weight_class,
            coating_class=coating_class,
            top_bar_placement=top_bar_placement,
            concrete_cover_mm=concrete_cover_mm,
            clear_spacing_mm=equivalent_clear,
            apply_k_tr=apply_k_tr,
            apply_excess_reinforcement_reduction=False,
            jurisdiction_mode=jurisdiction_mode,
        )

    # Fail closed: if any diameter cannot be evaluated, the layout cannot be
    # evaluated either.
    for diameter, step in per_diameter_steps.items():
        if step.outcome is not EvaluationOutcome.COMPUTED:
            return CalculationTraceStep.from_rule(
                RULE_BG_DEV_LENGTH_TENSION_001,
                normalized_inputs=normalized_inputs,
                intermediate_values={"failing_diameter_mm": float(diameter)},
                final_result=None,
                unit="mm",
                outcome=step.outcome,
                diagnostics=step.diagnostics + (
                    EngineeringDiagnostic(
                        code="LAYOUT_DEVELOPMENT_LENGTH_NOT_COMPUTED",
                        severity=DiagnosticSeverity.BLOCK,
                        message=(
                            f"The development length of the {diameter:g} mm "
                            "bars of this mixed layout could not be computed, "
                            "so the layout's development length is unknown "
                            "-> BLOCKED."
                        ),
                        rule_id=RULE_BG_DEV_LENGTH_TENSION_001.rule_id,
                        field_name="bar_diameter_mm",
                    ),
                ),
                message=(
                    f"Development length of the mixed layout is blocked: the "
                    f"{diameter:g} mm bars could not be evaluated "
                    f"({step.outcome.value})."
                ),
            )

    ld_by_diameter: Dict[float, float] = {}
    intermediates: Dict[str, float] = {
        "number_of_distinct_diameters": float(len(diameters)),
        "smallest_diameter_mm": float(smallest),
    }
    if clear_spacing_mm is not None:
        intermediates["layout_clear_spacing_mm"] = float(clear_spacing_mm)
    if group_half_cc is not None:
        intermediates["group_half_centre_to_centre_mm"] = float(group_half_cc)
    for diameter, step in per_diameter_steps.items():
        assert step.final_result is not None
        ld_by_diameter[diameter] = float(step.final_result)
        intermediates[_diameter_key(diameter)] = float(step.final_result)
        equivalent_value = step.normalized_inputs.get("clear_spacing_mm")
        if isinstance(equivalent_value, (int, float)):
            intermediates[_equivalent_clear_key(diameter)] = float(
                equivalent_value
            )

    governing = max(ld_by_diameter.items(), key=lambda item: (item[1], item[0]))
    layout_ld_mm = governing[1]
    intermediates["governing_diameter_mm"] = float(governing[0])
    intermediates["ld_layout_mm"] = layout_ld_mm

    per_diameter_text = ", ".join(
        f"{diameter:g} mm -> {ld_by_diameter[diameter]:.1f} mm"
        for diameter in diameters
    )
    return CalculationTraceStep.from_rule(
        RULE_BG_DEV_LENGTH_TENSION_001,
        normalized_inputs=normalized_inputs,
        intermediate_values=intermediates,
        final_result=layout_ld_mm,
        unit="mm",
        outcome=EvaluationOutcome.COMPUTED,
        diagnostics=(),
        message=(
            f"Computed the layout development length of the mixed-diameter "
            f"arrangement {layout_description}: l_d = {layout_ld_mm:.1f} mm "
            f"(per diameter: {per_diameter_text}; the governing value is the "
            f"{governing[0]:g} mm bars, combined as the largest per-diameter "
            "development length in the manner of Clauses 9-21-4-2 / "
            "9-21-4-5-2)."
        ),
    )


__all__: List[str] = [
    "LAYOUT_BUNDLED_UNSUPPORTED",
    "LAYOUT_BUNDLING_STATE_UNKNOWN",
    "LAYOUT_CLEAR_SPACING_UNRESOLVED",
    "LAYOUT_EQUIVALENT_CLEAR_SPACING_NOT_POSITIVE",
    "LAYOUT_INVALID_BUNDLING_STATE",
    "LAYOUT_INVALID_CLEAR_SPACING",
    "LAYOUT_INVALID_REBAR_GROUP",
    "LAYOUT_K_TR_NOT_SUPPORTED",
    "LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED",
    "LAYOUT_NO_TENSION_BARS",
    "distinct_bar_diameters_mm",
    "equivalent_clear_spacing_mm",
    "evaluate_layout_development_length",
    "group_half_centre_to_centre_mm",
]
