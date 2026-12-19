"""Mabhas 9 (1399) available-embedment datum record and anchorage blocker.

Purpose
-------
``anchorage_verified`` on :class:`~beamgenius.engine.design_orchestration.DesignOrchestrationResult`
is ``None`` for every result this engine produces, because the required
``l_d <= L_available`` comparison has no verified definition of
``L_available``. This module records *why* in machine-readable form: one entry
per anchorage case, each carrying the governing clause, the PDF page and
printed folio, the retained source-image evidence, the physical start/end
points the clause does or does not define, the exact missing definition, the
required engineering input, and the required authority/model decision.

Decision recorded here: **B was the datum not explicitly supported. Since
2026-10-23 it is supported for ONE case** — Clause 9-11-6-3-3, whose printed
comparison direction is corrected by the official errata of the fifth edition
(item 20, printed p. 205), and whose datum is now implemented as
``BG-ANCH-SUPPORT-001`` (see :mod:`beamgenius.engine.anchorage_support_mabhas9`).
Every other case still has no defined datum: no quantity is derived from
``bw``, ``h``, ``d``, cover, support type, or a presumed bar termination.

Primary-source findings (visually inspected; OCR used for navigation only)
-------------------------------------------------------------------------
Source: ``references/mabhas9/source/Mabhas9-v5.0-1399-ATNasr.ir.pdf``
(Mabhas 9, 1399, fifth edition).

Clause 9-11-6-2-4 — PDF p. 224 / printed folio 204 — verified verbatim:

    "میلگردهای کششی ادامه داده شده باید حداقل طول گیرایی l_d را پس از
     نقطه‌ای که دیگر به میلگردهای قطع یا خم شده برای تحمل خمش نیازی نیست،
     تامین کنند."

    "Continued tension bars shall provide at least the development length l_d
     beyond the point where the cut or bent bars are no longer required to
     resist flexure."

This defines the *comparison* (provided extension >= ``l_d``) and names its
starting point, but it supplies no value for the extension provided nor for
the bar-end position: both are detailing/analysis results. It does not define
available embedment as a code quantity.

Clause 9-11-6-2-5 — PDF p. 224 / printed folio 204 — verified verbatim
(conditions under which flexural tension bars may be cut in a tension zone,
"یکی از موارد (الف) تا (پ)" = one of items (الف) to (پ)):

    (الف) V_u <= (2/3) phi V_n   (shear capacity >= 1.5 x ultimate shear)
    (ب)   d_b <= 36 mm, the extending area >= 2 x the area required for
          flexure at the cutoff section, and V_u <= (3/4) phi V_n
    (پ)   extra transverse reinforcement over a length >= 0.75 d, with
          A_v,extra >= 0.41 b_w s / f_yt and spacing <= d / (8 beta_b),
          where beta_b is the ratio of cut-off to total tension reinforcement.

None of these quantities is an embedment length. Clause 9-11-6-2-5 defines
cutoff *conditions* only and states no available-embedment datum.

Clause 9-11-6-3-3 — PDF p. 225 / printed folio 205 (notation on PDF p. 226 /
printed folio 206) — verified verbatim:

    "در تکیه‌گاه‌های ساده و در نقاط عطف منحنی، قطر میلگردهای خمشی مثبت باید
     چنان باشد که طول گیرایی آنها موارد (الف) و (ب) را تامین کند."
    (الف) l_d <= (1.3 M_n / V_u + l_a)  if the flexural bar ends are confined
          by the compressive reaction at the support
    (ب)   l_d >= (M_n / V_u + l_a)      if they are not so confined

and the notation states ``l_a`` explicitly: *at a support* it is the placement
length from the support axis to its end; *at a point of inflection* it is the
placement length beyond the point of inflection, taken as the greater of ``d``
and ``12 d_b``.

So the only embedment length this clause family defines with explicit start and
end points is ``l_a`` — and for the support branch it is a placement
(detailing) quantity, not a code-fixed length. The clause's two required items
also print *opposite* comparisons for the same requirement (item (الف) an upper
bound on ``l_d``, item (ب) a lower bound), while the preamble requires both,
so the governing comparison cannot be determined from the printed fifth
edition without an errata/authority decision.

Clause 9-11-6-3-1 / 9-11-6-3-2 — PDF p. 225 / printed folio 205 — state only
minimum continuations (>= 1/3 or 1/4 of ``As,max(+)`` and >= 150 mm into the
support); they define no available embedment length.

Consequence: aside from the flexural-cutoff case, no anchorage case can be
reduced to a verified ``l_d <= L_available`` comparison. The flexural-cutoff case
is now datum-defined **and** implemented as the opt-in rule ``BG-FLEX-EXT-001``
(see :mod:`beamgenius.engine.flexural_extension_mabhas9`), which accepts the
provided extension as an explicit placement input; it still cannot run in the
design workflow, which supplies no such input. Every other case is fail-closed
and ``anchorage_verified`` remains ``None``.

Update 2026-10-23 — the Clause 9-11-6-3-3 support branch
--------------------------------------------------------
The clarification search recorded above concluded that the clause could be
resolved by *"an official errata/corrigenda sheet for Mabhas 9 (1399, fifth
edition) restating Clause 9-11-6-3-3 items (الف)/(ب)"*. That sheet is now in
the record: ``docs/source_evidence/mabhas9/termination/errata_2026-10-19/``
(the official «غلط نامه ویرایش پنجم (1399)», item 20, page 205), SHA-256
verified against the issuing authority's own file. It prints the original
item (ب) as ``l_d >= (M_n / V_u + l_a)`` and the correction as
``l_d <= (M_n / V_u + l_a)``.

With that correction both items are upper bounds and are alternatives selected
by the confinement condition each item states, so the datum is defined:

* **start** — the section of maximum bar stress, whose distance to the point
  of zero bar force is ``M_n / V_u`` at the ultimate shear;
* **end** — the bar end, at ``l_a`` beyond the support axis (printed p. 206).

That case is implemented as ``BG-ANCH-SUPPORT-001`` and can set
``anchorage_verified`` to ``True`` when the caller declares ``l_a`` and the
confinement state and the comparison passes. The **inflection** branch of the
same clause is not wired, because the model carries no input that locates the
point of inflection. All other cases above remain fail-closed.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Mapping, Optional, Tuple

from beamgenius.registry.catalog import require_rule


class AnchorageCase(str, Enum):
    """Anchorage cases whose available embedment would have to be defined."""

    CONTINUED_AT_SUPPORT_FACE = "CONTINUED_AT_SUPPORT_FACE"
    CONTINUED_AT_FLEXURAL_CUTOFF = "CONTINUED_AT_FLEXURAL_CUTOFF"
    CUTOFF_IN_TENSION_ZONE = "CUTOFF_IN_TENSION_ZONE"
    AT_POINT_OF_INFLECTION = "AT_POINT_OF_INFLECTION"
    PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE = "PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE"
    STANDARD_HOOK = "STANDARD_HOOK"
    MECHANICAL_ANCHORAGE = "MECHANICAL_ANCHORAGE"


class AnchorageDatumStatus(str, Enum):
    """What the printed source does for the available-embedment datum."""

    #: The clause defines the physical start and end of the length explicitly.
    SOURCE_DEFINES_DATUM = "SOURCE_DEFINES_DATUM"
    #: The clause states only a minimum or a qualitative requirement; the
    #: available length itself is a bar-placement quantity.
    SOURCE_DEFINES_MINIMUM_ONLY = "SOURCE_DEFINES_MINIMUM_ONLY"
    #: The printed clause is self-inconsistent: the same requirement is stated
    #: with opposite comparisons, or the referent of a symbol is absent.
    UNRESOLVED_IN_PRINT = "UNRESOLVED_IN_PRINT"


class AnchorageBlockerKind(str, Enum):
    """Why an anchorage case cannot be evaluated today."""

    #: The source defines no available-embedment length for this case.
    DATUM_NOT_DEFINED = "DATUM_NOT_DEFINED"
    #: The datum is defined but the printed comparison is self-inconsistent.
    CLAUSE_UNRESOLVED_IN_PRINT = "CLAUSE_UNRESOLVED_IN_PRINT"
    #: The datum is defined but the governing registry rule is not executable.
    GOVERNING_RULE_NOT_VERIFIED = "GOVERNING_RULE_NOT_VERIFIED"
    #: The datum and the governing rule are verified and executable, but the
    #: extension/embedment is a bar-placement value that no current workflow
    #: supplies, so the comparison still cannot run by default.
    PLACEMENT_INPUT_REQUIRED = "PLACEMENT_INPUT_REQUIRED"


@dataclass(frozen=True)
class AnchorageGeometrySource:
    """Where the physical geometry of one anchorage case comes from.

    ``derivable`` lists the points of the measured length that the engine can
    determine from inputs it already has (the arrangement, the materials, the
    cover and the computed development length). ``requires_user_design_input``
    lists the points that are bar-placement or flexural-analysis results and
    therefore require an explicit input from the designer. The split is the
    answer to "which of these points can be determined from existing inputs
    and which require explicit user/design input", and it is what decides
    whether a case can be closed by a model change alone or whether an
    authority decision is needed first.

    ``units`` names the unit of the measured length (always mm in this
    project) so that a comparison is never made across units.
    """

    derivable: Tuple[str, ...]
    requires_user_design_input: Tuple[str, ...]
    units: str = "mm"


ANCHORAGE_GEOMETRY_SOURCES: Mapping[AnchorageCase, AnchorageGeometrySource] = {
    # The continued bars, their development length and the bar diameter are
    # all known to the engine for a given arrangement; the *length of bar
    # available* inside the support and the *point from which development is
    # measured* are not.
    AnchorageCase.CONTINUED_AT_SUPPORT_FACE: AnchorageGeometrySource(
        derivable=(
            "the continued bar diameter and its development length l_d "
            "(BG-DEV-LENGTH-TENSION-001, Eq. 9-21-1) at the arrangement's own "
            "cover and clear spacing",
            "the section of maximum positive moment (the design section)",
        ),
        requires_user_design_input=(
            "the length of bar available inside the support (the support "
            "embedment length, e.g. the input BG-SUPPORT-POS-001 already "
            "accepts as support_embedment_length_mm)",
            "the point from which the development length is measured at the "
            "support (support face vs support axis vs the section of maximum "
            "bar stress) - NOT DEFINED by the clause",
            "the bar-end position inside the support (a detailing result)",
        ),
    ),
    AnchorageCase.CONTINUED_AT_FLEXURAL_CUTOFF: AnchorageGeometrySource(
        derivable=(
            "the continued bar diameter and its development length l_d for the "
            "arrangement (BG-DEV-LENGTH-TENSION-001, Eq. 9-21-1)",
        ),
        requires_user_design_input=(
            "the provided extension beyond the cutoff point (the distance "
            "from the point where the cut or bent bars are no longer required "
            "for flexure to the end of the continued bar) - the input "
            "BG-FLEX-EXT-001 accepts as provided_extension_beyond_cutoff_mm",
            "the cutoff point itself (a flexural-analysis result)",
        ),
    ),
    AnchorageCase.CUTOFF_IN_TENSION_ZONE: AnchorageGeometrySource(
        derivable=(
            "the concrete shear resistance V_c and phi*V_n of the section",
            "the bar diameter and the transverse reinforcement demand",
        ),
        requires_user_design_input=(
            "the shear demand V_u at the cutoff section",
            "the extending area and the area required for flexure at the "
            "cutoff section",
            "the extra transverse reinforcement actually provided and the "
            "cut-off-to-total tension reinforcement ratio beta_b",
        ),
    ),
    AnchorageCase.AT_POINT_OF_INFLECTION: AnchorageGeometrySource(
        derivable=(
            "the nominal flexural strength M_n with all section "
            "reinforcement yielding",
            "the shear demand V_u at the inflection point",
            "l_a at a point of inflection = max(d, 12 d_b) (source-defined)",
            "the bar diameter d_b and the effective depth d",
        ),
        requires_user_design_input=(
            "nothing for the inflection branch; the SUPPORT branch of the "
            "same clause needs the placement length from the support axis to "
            "the bar end",
        ),
    ),
    AnchorageCase.PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE: AnchorageGeometrySource(
        derivable=(
            "the continued bar diameter and its development length l_d",
            "the section of maximum positive moment (the design section)",
        ),
        requires_user_design_input=(
            "the length of bar available inside the support",
            "the point from which the development length is measured at the "
            "support - NOT DEFINED by the clause",
            "the bar-end position inside the support (a detailing result)",
        ),
    ),
    AnchorageCase.STANDARD_HOOK: AnchorageGeometrySource(
        derivable=(
            "the bar diameter and the hooked development length l_dh "
            "(BG-DEV-LENGTH-HOOKED-001)",
            "the hook geometry (bend diameter, bearing length)",
        ),
        requires_user_design_input=(
            "the length available for the hooked anchorage (a placement "
            "value; the hook geometry alone does not establish it)",
        ),
    ),
    AnchorageCase.MECHANICAL_ANCHORAGE: AnchorageGeometrySource(
        derivable=(),
        requires_user_design_input=(
            "approved test results and the design engineer's approval for the "
            "device; there is no embedment length, so no geometric comparison "
            "can be formed for this case",
        ),
    ),
}


@dataclass(frozen=True)
class AnchorageDatumRecord:
    """One anchorage case and the state of its available-embedment datum.

    ``missing_definition`` is the exact unresolved definition,
    ``required_input`` the explicit quantity a caller would have to supply,
    and ``required_decision`` the authority/model decision that must precede
    any implementation. None of these may be filled in by assumption.
    """

    case: AnchorageCase
    required_quantity: str
    available_quantity: str
    datum_status: AnchorageDatumStatus
    start_point: str
    end_point: str
    governing_clause: str
    pdf_page: int
    printed_page: int
    evidence_paths: Tuple[str, ...]
    related_rule_id: str
    related_rule_status: str
    missing_definition: str
    required_input: str
    required_decision: str


_P225_FULL = "verification/page_224_226_verified/p225_4x_full.png"
_P226_FULL = "verification/page_224_226_verified/p226_4x_full.png"
_P224_FULL = "verification/page_224_226_verified/p224_4x_full.png"
_VISUAL = "docs/source_evidence/mabhas9/termination/visual_2026-10-19"
_CLARIFICATION_SEARCH = (
    "docs/source_evidence/mabhas9/termination/"
    "CLAUSE_9-11-6-3-3_CLARIFICATION_SEARCH.md"
)
_ERRATA = "docs/source_evidence/mabhas9/termination/errata_2026-10-19"

ANCHORAGE_DATUM_RECORDS: Tuple[AnchorageDatumRecord, ...] = (
    AnchorageDatumRecord(
        case=AnchorageCase.CONTINUED_AT_SUPPORT_FACE,
        required_quantity=(
            "l_d from the verified evaluator BG-DEV-LENGTH-TENSION-001 "
            "(Clause 9-21-3-1, Eq. 9-21-1)"
        ),
        available_quantity=(
            "unspecified: the length of the continued bar from the critical "
            "section for development to the bar end within the support"
        ),
        datum_status=AnchorageDatumStatus.SOURCE_DEFINES_MINIMUM_ONLY,
        start_point=(
            "undefined by the clause (support face, support axis and the "
            "section of maximum bar stress are not distinguished)"
        ),
        end_point=(
            "undefined by the clause (the actual bar end inside the support "
            "is a detailing result, not a code quantity)"
        ),
        governing_clause="9-11-6-3-1 / 9-11-6-3-2",
        pdf_page=225,
        printed_page=205,
        evidence_paths=(_P225_FULL,),
        related_rule_id="BG-SUPPORT-POS-001",
        related_rule_status="VERIFIED",
        missing_definition=(
            "Clause 9-11-6-3-1 / 9-11-6-3-2 state only minimum continuations "
            "(>= 1/3 or 1/4 of As,max(+) and >= 150 mm into the support). They "
            "do not define the physical length available for development: "
            "neither the start section (support face vs support axis vs "
            "section of maximum bar stress) nor the bar-end position is given."
        ),
        required_input=(
            "An explicit available_embedment_length_mm supplied by the caller "
            "from the bar-placement layout. It is never derived from bw, h, d, "
            "cover, support type, or an assumed bar termination."
        ),
        required_decision=(
            "Record in docs/VERIFIED_RULES.md which physical start and end "
            "points define available embedment at a support face, then add the "
            "l_d <= L_available comparison as its own opt-in rule. PARTIALLY "
            "DONE 2026-10-23: Clause 9-11-6-3-3 defines the datum for positive "
            "bars at a SIMPLE support (support axis -> bar end, plus the "
            "M_n/V_u length term) and is implemented as BG-ANCH-SUPPORT-001. "
            "Clauses 9-11-6-3-1 / 9-11-6-3-2 themselves still define no length."
        ),
    ),
    AnchorageDatumRecord(
        case=AnchorageCase.CONTINUED_AT_FLEXURAL_CUTOFF,
        required_quantity=(
            "l_d from the verified evaluator BG-DEV-LENGTH-TENSION-001 "
            "(Clause 9-21-3-1, Eq. 9-21-1)"
        ),
        available_quantity=(
            "extension of the continued tension bars beyond the point where "
            "the cut or bent bars are no longer required to resist flexure"
        ),
        datum_status=AnchorageDatumStatus.SOURCE_DEFINES_DATUM,
        start_point=(
            "the point where the cut or bent bars are no longer required to "
            "resist flexure (a result of the flexural analysis, not a fixed "
            "offset from the support)"
        ),
        end_point="the end of the continued bar",
        governing_clause="9-11-6-2-4",
        pdf_page=224,
        printed_page=204,
        evidence_paths=(
            f"{_VISUAL}/p224_clause_9-11-6-2-4.png",
            _P224_FULL,
        ),
        related_rule_id="BG-FLEX-EXT-001",
        related_rule_status="VERIFIED",
        missing_definition=(
            "Clause 9-11-6-2-4 defines the comparison datum (at least l_d "
            "beyond the point where the cut or bent bars are no longer "
            "required to resist flexure) but states no value for the extension "
            "provided and no bar-end position; both are detailing/analysis "
            "results. The clause therefore defines the datum, not the length: "
            "the provided extension is an explicit placement input and cannot "
            "be derived from the section geometry."
        ),
        required_input=(
            "An explicit provided_extension_beyond_cutoff_mm: the distance "
            "from the point where the cut or bent bars are no longer required "
            "for flexure to the end of the continued bar (implemented as "
            "flexural_extension_provided_mm in run_mabhas9_beam_check)."
        ),
        required_decision=(
            "RESOLVED for the flexural-cutoff case: BG-FLEX-EXT-001 (Clause "
            "9-11-6-2-4) is registered VERIFIED and implemented, so the "
            "comparison runs once the caller supplies the placement input. "
            "This does not unblock anchorage finalization, because it covers "
            "only the flexural-cutoff datum, not anchorage at a support face."
        ),
    ),
    AnchorageDatumRecord(
        case=AnchorageCase.CUTOFF_IN_TENSION_ZONE,
        required_quantity=(
            "none: Clause 9-11-6-2-5 states cutoff conditions, not a "
            "development or embedment length"
        ),
        available_quantity=(
            "not defined: the clause states when a flexural tension bar may be "
            "cut in a tension zone, not how much embedment it has"
        ),
        datum_status=AnchorageDatumStatus.SOURCE_DEFINES_MINIMUM_ONLY,
        start_point="not defined (no embedment datum in the clause)",
        end_point="not defined (no embedment datum in the clause)",
        governing_clause="9-11-6-2-5",
        pdf_page=224,
        printed_page=204,
        evidence_paths=(
            f"{_VISUAL}/p224_clause_9-11-6-2-5.png",
            _P224_FULL,
        ),
        related_rule_id="BG-CUTOFF-COND-PENDING",
        related_rule_status="VERIFY_PENDING",
        missing_definition=(
            "Clause 9-11-6-2-5 permits a flexural tension bar to be cut in a "
            "tension zone if one of items (الف) to (پ) is met: (الف) "
            "V_u <= (2/3) phi V_n; (ب) d_b <= 36 mm with the extending area "
            ">= 2 x the area required for flexure at the cutoff section and "
            "V_u <= (3/4) phi V_n; (پ) extra transverse reinforcement over a "
            "length >= 0.75 d with A_v,extra >= 0.41 b_w s / f_yt and spacing "
            "<= d / (8 beta_b). These are shear-strength and detailing "
            "thresholds. The clause states no start point, end point or length "
            "for available embedment, so it cannot establish the datum."
        ),
        required_input=(
            "No embedment input would help for this clause; it needs the "
            "shear-capacity and detailing quantities only. It must not be "
            "treated as evidence of an available-embedment definition."
        ),
        required_decision=(
            "Keep BG-CUTOFF-COND-PENDING non-executable until its own inputs "
            "(V_u, phi V_n, d_b, areas, transverse reinforcement) are modelled; "
            "it is independent of the available-embedment decision."
        ),
    ),
    AnchorageDatumRecord(
        case=AnchorageCase.AT_POINT_OF_INFLECTION,
        required_quantity=(
            "l_d from the verified evaluator BG-DEV-LENGTH-TENSION-001 "
            "(Clause 9-21-3-1, Eq. 9-21-1) and M_n (nominal flexural strength "
            "computed with all section reinforcement yielding)"
        ),
        available_quantity=(
            "k * M_n / V_u + l_a, where l_a is source-defined at a point of "
            "inflection as max(d, 12 d_b) and at a support as the placement "
            "length from the support axis to the bar end, and k = 1.3 when the "
            "bar ends are confined by the compressive reaction at the support "
            "(item (الف)) or 1.0 otherwise (item (ب))"
        ),
        datum_status=AnchorageDatumStatus.SOURCE_DEFINES_DATUM,
        start_point=(
            "the section of maximum bar stress: M_n / V_u is the length over "
            "which the bar force falls from the yield force to zero at the "
            "ultimate shear (support branch); the point of inflection "
            "(inflection branch)"
        ),
        end_point=(
            "the end of the positive flexural bar, at l_a beyond the support "
            "axis (support branch) or at l_a beyond the point of inflection "
            "(inflection branch)"
        ),
        governing_clause="9-11-6-3-3",
        pdf_page=225,
        printed_page=205,
        evidence_paths=(
            f"{_VISUAL}/p225_clause_9-11-6-3-3_items.png",
            f"{_VISUAL}/p226_clause_9-11-6-3-3_la_definition.png",
            _P225_FULL,
            _P226_FULL,
            _CLARIFICATION_SEARCH,
            f"{_ERRATA}/MANIFEST.json",
            f"{_ERRATA}/errata_p2_item20_page205_600dpi.png",
        ),
        related_rule_id="BG-ANCH-SUPPORT-001",
        related_rule_status="VERIFIED",
        missing_definition=(
            "RESOLVED 2026-10-23 for the SUPPORT branch. The printed fifth "
            "edition states item (الف) as l_d <= (1.3 M_n / V_u + l_a) for bar "
            "ends confined by the compressive reaction and item (ب) as "
            "l_d >= (M_n / V_u + l_a) for bar ends not so confined - opposite "
            "directions, which made the clause non-executable. The official "
            "errata of the fifth edition (غلط نامه, item 20, page 205 / clause "
            "9-11-6-3-3) prints the original as l_d >= (M_n / V_u + l_a) and "
            "the correction as l_d <= (M_n / V_u + l_a). With item (ب) "
            "corrected, both items are upper bounds and are alternatives "
            "selected by the confinement condition stated in each item, so no "
            "authority decision remains outstanding on the direction or on the "
            "logical relation. The support branch is implemented as "
            "BG-ANCH-SUPPORT-001. The INFLECTION branch is not wired: its l_a "
            "is source-defined (max(d, 12 d_b)) but the model carries no input "
            "that locates the point of inflection."
        ),
        required_input=(
            "Support branch: the placement length from the support axis to the "
            "bar end (l_a), the confinement state of the bar ends, and V_u. "
            "M_n is taken from the verified flexural evaluation and l_d from "
            "the verified development-length evaluation. Inflection branch: the "
            "point of inflection is not representable in the current model."
        ),
        required_decision=(
            "RESOLVED for the support branch: the errata item 20 supplies the "
            "direction, and the datum (support axis -> bar end, plus the "
            "M_n/V_u length term) is now recorded in docs/VERIFIED_RULES.md "
            "and implemented as BG-ANCH-SUPPORT-001. An owner decision is still "
            "required only for the INFLECTION branch: whether to add an input "
            "that locates the point of inflection so that l_a = max(d, 12 d_b) "
            "can be applied there."
        ),
    ),
    AnchorageDatumRecord(
        case=AnchorageCase.PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE,
        required_quantity=(
            "anchorage developing f_y at the support face (l_d or l_dh); the "
            "governing evaluator is not yet verified "
            "(BG-DEV-LENGTH-PENDING / BG-BENT-ANCHOR-PENDING)"
        ),
        available_quantity=(
            "unspecified: the embedment of the continued bar into the support "
            "measured from the support face"
        ),
        datum_status=AnchorageDatumStatus.SOURCE_DEFINES_MINIMUM_ONLY,
        start_point="the support face",
        end_point=(
            "undefined by the clause (the bar end inside the support is a "
            "detailing result)"
        ),
        governing_clause="9-11-6-3-2 (third sentence)",
        pdf_page=225,
        printed_page=205,
        evidence_paths=(_P225_FULL,),
        related_rule_id="BG-SUPPORT-POS-001",
        related_rule_status="VERIFIED",
        missing_definition=(
            "Clause 9-11-6-3-2 requires the continued positive reinforcement "
            "of a beam that is part of the primary lateral-load-resisting "
            "system to be anchored at the support to develop f_y, but defines "
            "neither the bar-end position nor the available embedment, and the "
            "required side still depends on the unverified anchorage rules."
        ),
        required_input=(
            "An explicit embedment length measured from the support face plus "
            "a verified required-anchorage rule. A caller-supplied assertion "
            "that f_y is developed cannot substitute for a length."
        ),
        required_decision=(
            "Same decision as CONTINUED_AT_SUPPORT_FACE, applied to the "
            "primary lateral-load-resisting branch; until then the branch "
            "stays UNVERIFIED_RULE_BLOCKED inside BG-SUPPORT-POS-001."
        ),
    ),
    AnchorageDatumRecord(
        case=AnchorageCase.STANDARD_HOOK,
        required_quantity=(
            "l_dh from the verified evaluator BG-DEV-LENGTH-HOOKED-001 "
            "(Clause 9-21-3-3-1, Eq. 9-21-3) plus the hook straight-extension "
            "geometry from Table 9-21-1 (longitudinal bars; erratum item 51: "
            "90-degree hook l_ext = 12*d_b, superseding 4*d_b). "
            "BG-TRANS-STANDARD-HOOK-001 uses Table 9-21-2 (transverse bars) and "
            "is not the source for longitudinal-bar hook geometry."
        ),
        available_quantity=(
            "unspecified: the straight embedment from the section where "
            "development begins to the start of the hook, and the hook's "
            "position relative to the support"
        ),
        datum_status=AnchorageDatumStatus.SOURCE_DEFINES_MINIMUM_ONLY,
        start_point=(
            "undefined by the clause (only the condition 'terminates beyond "
            "the support axis' is stated)"
        ),
        end_point="the end of the hook extension",
        governing_clause="9-11-6-3-3 (escape) / 9-21-3-3",
        pdf_page=225,
        printed_page=205,
        evidence_paths=(f"{_VISUAL}/p225_clause_9-11-6-3-3_items.png", _P225_FULL),
        related_rule_id="BG-DEV-LENGTH-HOOKED-001",
        related_rule_status="VERIFIED",
        missing_definition=(
            "Clause 9-11-6-3-3 states that items (الف) and (ب) need not be "
            "satisfied when the positive bars terminate beyond the support "
            "axis with a standard hook or at least equivalent mechanical "
            "anchorage, but it states no embedment length for the hooked "
            "anchorage. The hook geometry is verified; the available "
            "embedment of the hooked bar is not defined by this clause family."
        ),
        required_input=(
            "An explicit embedment length for the hooked anchorage. The hook "
            "geometry rules alone do not establish that the required l_dh fits "
            "the available length."
        ),
        required_decision=(
            "Decide whether the Clause 9-11-6-3-3 hook escape is to be "
            "implemented as an exemption (no length check) or as an l_dh <= "
            "L_available check, and record that decision in "
            "docs/VERIFIED_RULES.md."
        ),
    ),
    AnchorageDatumRecord(
        case=AnchorageCase.MECHANICAL_ANCHORAGE,
        required_quantity=(
            "device capability to develop f_y (BG-DEV-MECH-ANCHOR-001, "
            "Clause 9-21-3-5-1); no length equation is given"
        ),
        available_quantity=(
            "not defined: acceptance is device qualification with approved "
            "test results plus design-engineer approval, not a length"
        ),
        datum_status=AnchorageDatumStatus.SOURCE_DEFINES_MINIMUM_ONLY,
        start_point="not defined (no length datum in the clause)",
        end_point="not defined (no length datum in the clause)",
        governing_clause="9-21-3-5-1 / 9-11-6-3-3 (escape)",
        pdf_page=453,
        printed_page=433,
        evidence_paths=(f"{_VISUAL}/p225_clause_9-11-6-3-3_items.png",),
        related_rule_id="BG-DEV-MECH-ANCHOR-001",
        related_rule_status="VERIFIED",
        missing_definition=(
            "Clause 9-21-3-5-1 requires the mechanical device to develop f_y "
            "with approved test results and design-engineer approval but "
            "provides no geometric embedment quantity; Clause 9-11-6-3-3 "
            "accepts anchorage 'at least equivalent to a standard hook' "
            "without defining equivalence."
        ),
        required_input=(
            "Approved test results and design-engineer approval. There is no "
            "embedment length to compare, so no geometric check can be formed."
        ),
        required_decision=(
            "Decide whether mechanical anchorage is out of scope for geometric "
            "anchorage verification or requires an approved-device registry "
            "with recorded test evidence."
        ),
    ),
)


@dataclass(frozen=True)
class AnchorageCasePlan:
    """One case with its computed blocker state."""

    record: AnchorageDatumRecord
    blocker_kind: Optional[AnchorageBlockerKind]
    blocker_detail: str

    @property
    def is_verifiable(self) -> bool:
        """True only when a verified comparison can be formed for this case."""
        return self.blocker_kind is None


@dataclass(frozen=True)
class AnchorageVerificationPlan:
    """Deterministic, fail-closed plan for the available-embedment comparison."""

    cases: Tuple[AnchorageCasePlan, ...]

    @property
    def blocked_cases(self) -> Tuple[AnchorageCasePlan, ...]:
        return tuple(case for case in self.cases if not case.is_verifiable)

    @property
    def is_blocked(self) -> bool:
        """True when any anchorage case lacks a verified datum or rule."""
        return bool(self.blocked_cases)

    def summary(self) -> str:
        """Return the precise, actionable blocker text.

        The text distinguishes the cases whose datum is defined and whose
        comparison is implemented (Clause 9-11-6-3-3, and the flexural-cutoff
        case) from the cases that still have no available-embedment datum.
        A defined datum does not make the comparison run by itself: it needs an
        explicit placement input, and that input is never assumed.
        """
        blocked = self.blocked_cases
        if not blocked:
            return (
                "Every enumerated anchorage case has a verified "
                "available-embedment datum; a comparison may be formed."
            )
        defined = [
            case
            for case in blocked
            if case.blocker_kind is AnchorageBlockerKind.PLACEMENT_INPUT_REQUIRED
        ]
        undefined = [
            case
            for case in blocked
            if case.blocker_kind is not AnchorageBlockerKind.PLACEMENT_INPUT_REQUIRED
        ]
        parts: List[str] = []
        if defined:
            parts.append(
                "The available embedment is DEFINED and implemented for "
                + ", ".join(
                    f"{case.record.case.value} (Clause "
                    f"{case.record.governing_clause}, rule "
                    f"{case.record.related_rule_id})"
                    for case in defined
                )
                + ", but the comparison runs only when the caller supplies the "
                "explicit bar-placement input it needs; it is never assumed. "
            )
        if undefined:
            parts.append(
                "The available embedment is NOT a defined quantity for the "
                "remaining anchorage case(s), so no l_d <= L_available "
                "comparison can be formed for them. Blocked cases: "
            )
            for case in undefined:
                record = case.record
                parts.append(
                    f"[{record.case.value}] Clause {record.governing_clause} "
                    f"(PDF p. {record.pdf_page} / printed p. "
                    f"{record.printed_page}): {case.blocker_detail} "
                )
        decisions = sorted(
            {case.record.required_decision for case in undefined}
        )
        if decisions:
            parts.append(
                "Required authority/model decisions before implementation: "
                + " | ".join(decisions)
            )
        return "".join(parts)


def _rule_executable(rule_id: str) -> Tuple[bool, str]:
    """Return ``(execution_allowed, status_name)`` from the live registry."""
    rule = require_rule(rule_id)
    return rule.execution_allowed, rule.status.name


def _plan_case(record: AnchorageDatumRecord) -> AnchorageCasePlan:
    """Compute the blocker for one record from the record and the registry."""
    executable, status_name = _rule_executable(record.related_rule_id)
    if record.datum_status is AnchorageDatumStatus.UNRESOLVED_IN_PRINT:
        kind = AnchorageBlockerKind.CLAUSE_UNRESOLVED_IN_PRINT
        detail = record.missing_definition
    elif not executable:
        kind = AnchorageBlockerKind.GOVERNING_RULE_NOT_VERIFIED
        detail = (
            f"the datum is defined but governing rule "
            f"'{record.related_rule_id}' is {status_name} and not executable, "
            f"so the comparison cannot be executed. {record.missing_definition}"
        )
    elif record.datum_status is AnchorageDatumStatus.SOURCE_DEFINES_DATUM:
        # Datum and governing rule are both available: the remaining gap is the
        # explicit bar-placement input, which cannot be derived from geometry.
        kind = AnchorageBlockerKind.PLACEMENT_INPUT_REQUIRED
        detail = (
            "the clause defines both ends of the measured length and the "
            f"governing rule '{record.related_rule_id}' is {status_name} and "
            "executable, but the placement value it needs (the distance from "
            "the named start datum to the bar end) is a bar-placement input "
            "that no workflow supplies by default, so the comparison is formed "
            "only when the caller declares it."
        )
    else:
        kind = AnchorageBlockerKind.DATUM_NOT_DEFINED
        detail = record.missing_definition
    return AnchorageCasePlan(
        record=record, blocker_kind=kind, blocker_detail=detail
    )


def anchorage_verification_plan() -> AnchorageVerificationPlan:
    """Return the fail-closed plan for every enumerated anchorage case."""
    return AnchorageVerificationPlan(
        cases=tuple(_plan_case(record) for record in ANCHORAGE_DATUM_RECORDS)
    )


def anchorage_datum_record(case: AnchorageCase) -> AnchorageDatumRecord:
    """Return the record for ``case`` (``KeyError`` when it is absent)."""
    for record in ANCHORAGE_DATUM_RECORDS:
        if record.case is case:
            return record
    raise KeyError(f"Anchorage case {case!r} has no datum record.")


#: The result of the primary-methodology evidence check (2026-10-21).
#:
#: The governing source for the *engineering* content of this project is
#: Dr. Davoud Mostofinejad, *Reinforced Concrete Structures, Vol. 1*. The
#: question this record answers is narrow and factual: does the Mostofinejad
#: material **already in the project's record** contain a reproducible rule
#: for any of the anchorage cases, so that the missing datum could be taken
#: from the primary methodology instead of from a Mabhas 9 authority
#: decision?
#:
#: Method and result:
#:
#: * the Mostofinejad engineering text in the record is the Chapter 5
#:   transcription set (18 files under
#:   ``references/mostofinejad/<chapters>/فصل 5/transcriptions/``), the
#:   Chapter 5/7 OCR set (244 files under ``ocr/mostofinejad/``) and the
#:   rendered source pages (``working/mostofinejad_shear_ch7/`` and the
#:   Chapter 5 example images);
#: * a search of the 18 transcriptions for "development length", "anchorage",
#:   "anchor", "l_d", "cutoff", "cut off", "critical section", "embed" and
#:   "l_a" returns **no occurrence at all** - Chapter 5 is flexural design
#:   and contains no anchorage, development-length or cutoff treatment;
#: * a search of the 244 OCR files for the Persian development-length term
#:   returns **no occurrence**; the terms that do occur occur in the flexural
#:   and shear chapters in their flexural-design and shear-cut senses, not in
#:   an anchorage sense;
#: * the book's own index (OCR) lists an anchorage/detail chapter, but that
#:   chapter has **not** been extracted, transcribed or visually verified in
#:   this project.
#:
#: Consequences:
#:
#: 1. The primary methodology **cannot** supply the missing available-embedment
#:    datum from the material already in the record. The book's anchorage
#:    chapter would have to be extracted and visually verified first, which is
#:    a new source-verification workstream and is explicitly out of scope for
#:    the 2026-10-21 anchorage work.
#: 2. Even a verified Mostofinejad rule would be an ``ENGINEERING_REFERENCE`` /
#:    ``METHODOLOGY`` rule, not a Mabhas 9 code determination, so it could not
#:    by itself set ``anchorage_verified`` to True.
#: 3. The gap therefore remains an **authority decision** (the physical
#:    start/end points of the available embedment, and the printed comparison
#:    of Clause 9-11-6-3-3), not a missing transcription.
MOSTOFINEJAD_ANCHORAGE_EVIDENCE: Mapping[str, object] = {
    "checked_on": "2026-10-21",
    "primary_source": (
        "Davood Mostofinejad, Reinforced Concrete Structures, Vol. 1 "
        "(references/mostofinejad/source/sazehaye beton arme v2 dr "
        "mostofinejad Prozhefa.com.pdf)"
    ),
    "material_in_record": (
        "18 Chapter 5 transcriptions, 244 OCR files (Chapters 5 and 7 and "
        "related), the rendered Chapter 5 example pages and the rendered "
        "Chapter 7 shear pages"
    ),
    "transcription_search_terms": (
        "development length, anchorage, anchor, l_d, cutoff, cut off, "
        "critical section, embed, l_a"
    ),
    "transcription_occurrences": 0,
    "ocr_development_length_term_occurrences": 0,
    "conclusion": (
        "The Mostofinejad material already in the project's record contains no "
        "development-length, anchorage or cutoff treatment, so the primary "
        "methodology cannot supply the missing available-embedment datum from "
        "it. The book's anchorage chapter has not been extracted, transcribed "
        "or visually verified in this project, and doing so would be a new "
        "source-verification workstream; and even a verified Mostofinejad rule "
        "would be a methodology reference, not the Mabhas 9 code determination "
        "that the finalization gate requires."
    ),
    "consequence": (
        "The available-embedment gap remains an authority decision: the "
        "physical start and end points of the measured length, and the "
        "printed comparison of Clause 9-11-6-3-3."
    ),
}


def anchorage_evidence_trace() -> Dict[str, object]:
    """Return the machine-readable anchorage evidence trace.

    The trace is the answer to "why is the anchorage not verified?", per
    case: the governing clause and its page, the physical start and end
    points, which of those points the engine can derive from inputs it
    already has, which require an explicit user/design input, the blocker
    kind, and the minimum evidence or authority decision that would close the
    case. It is a reporting record: it changes no registry status and no
    verdict.
    """
    plan = anchorage_verification_plan()
    cases: List[Dict[str, object]] = []
    for case in plan.cases:
        record = case.record
        geometry = ANCHORAGE_GEOMETRY_SOURCES.get(record.case)
        cases.append(
            {
                "case": record.case.value,
                "governing_clause": record.governing_clause,
                "pdf_page": record.pdf_page,
                "printed_page": record.printed_page,
                "evidence_paths": list(record.evidence_paths),
                "related_rule_id": record.related_rule_id,
                "related_rule_status": record.related_rule_status,
                "datum_status": record.datum_status.value,
                "required_quantity": record.required_quantity,
                "available_quantity": record.available_quantity,
                "start_point": record.start_point,
                "end_point": record.end_point,
                "blocker_kind": (
                    case.blocker_kind.value if case.blocker_kind else None
                ),
                "blocker_detail": case.blocker_detail,
                "missing_definition": record.missing_definition,
                "required_input": record.required_input,
                "required_decision": record.required_decision,
                "derivable_geometry": list(geometry.derivable) if geometry else [],
                "requires_user_design_input": (
                    list(geometry.requires_user_design_input) if geometry else []
                ),
                "geometry_units": geometry.units if geometry else "mm",
                "is_verifiable": case.is_verifiable,
            }
        )
    return {
        "is_blocked": plan.is_blocked,
        "blocked_case_count": len(plan.blocked_cases),
        "cases": cases,
        "mostofinejad_evidence": dict(MOSTOFINEJAD_ANCHORAGE_EVIDENCE),
    }


def anchorage_limitation_detail() -> str:
    """Return the report-ready, source-cited anchorage limitation detail."""
    return anchorage_verification_plan().summary()

