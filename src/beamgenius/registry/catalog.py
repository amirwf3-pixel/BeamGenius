"""Single authoritative in-code Rule Registry for BeamGenius Phase 1."""

from __future__ import annotations

from types import MappingProxyType
from typing import Dict, Mapping, Optional, Tuple

from beamgenius.domain.enums import (
    JurisdictionMode,
    RuleCategory,
    VerificationStatus,
)
from beamgenius.domain.trace import RuleReference

SOURCE_MABHAS_9: str = "Iranian National Building Regulations — Mabhas 9"
SOURCE_MOSTOFINEJAD_VOL1: str = (
    "Davood Mostofinejad, Reinforced Concrete Structures, Vol. 1"
)

# ============================================================================
# 1. VERIFIED PRODUCTION MABHAS 9 CODE RULES (docs/VERIFIED_RULES.md)
# ============================================================================

RULE_BG_FLEX_MIN_001 = RuleReference(
    rule_id="BG-FLEX-MIN-001",
    title="Minimum Flexural Reinforcement",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=220,
    printed_page=200,
    clause_or_equation="Clause 9-11-5-1-1 / 9-11-5-1-2 (Waiver: Clause 9-11-5-1-3)",
    symbolic_formula="As,min = max(0.25 * sqrt(f'c) * bw * d / fy, 1.4 * bw * d / fy)",
    description=(
        "Minimum tensile flexural reinforcement required in flexural member sections, "
        "subject to fy <= 550 MPa and Clause 9-11-5-1-3 one-third excess waiver."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_FLEX_STRESS_BLOCK = RuleReference(
    rule_id="BG-FLEX-STRESS-BLOCK",
    title="Mabhas 9 Equivalent Rectangular Concrete Compression Stress-Block Parameters",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=133,
    printed_page=113,
    clause_or_equation=(
        "Clauses 9-8-2-2-6 & 9-8-2-2-7, Eq. (9-8-2), Eq. (9-8-3-الف), "
        "Eq. (9-8-3-ب), Eq. (9-8-4) (f'c limits: Clause 9-3-3-3)"
    ),
    symbolic_formula=(
        "a = beta_1 * c; beta_1 = 0.85 (f'c <= 28) else max(0.85 - 0.05*(f'c - 28)/7, 0.65); "
        "alpha_0 = 0.85 (f'c <= 55) else max(0.85 - (0.022/7)*(f'c - 55), 0.70)"
    ),
    description=(
        "Equivalent rectangular concrete compression stress-block intensity factor "
        "alpha_0 and depth factor beta_1 under Mabhas 9 (1399) Chapter 9-8."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_FLEX_STRAIN_LIMIT = RuleReference(
    rule_id="BG-FLEX-STRAIN-LIMIT",
    title="Mabhas 9 Flexural Strain Compatibility and Tension-Controlled Beam Ductility Limit",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=133,
    printed_page=113,
    clause_or_equation=(
        "Clauses 9-8-2-2-2, 9-8-2-2-3, 9-7-4-2, 9-11-2-3 "
        "(Es = 200,000 MPa per 9-4-8-4; fy <= 550 MPa per Table 9-4-4)"
    ),
    symbolic_formula=(
        "epsilon_cu = 0.003; epsilon_ty = fy / Es; "
        "epsilon_t = 0.003 * (dt - c) / c >= epsilon_ty + 0.003 "
        "(c / dt <= 0.003 / (epsilon_ty + 0.006))"
    ),
    description=(
        "Linear strain compatibility at ultimate concrete strain epsilon_cu = 0.003 "
        "and mandatory tension-controlled ductility limit (epsilon_t >= epsilon_ty + 0.003) "
        "for non-prestressed beams with Pu < 0.10 * f'c * Ag."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_FLEX_PHI_FACTOR = RuleReference(
    rule_id="BG-FLEX-PHI-FACTOR",
    title="Mabhas 9 Flexural Strength Reduction Factor phi",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=16,
    printed_page=107,
    clause_or_equation=(
        "Clauses 9-7-4-1 through 9-7-4-4, Table 9-7-2, "
        "Eq. (9-7-10-الف), Eq. (9-7-10-ب)"
    ),
    symbolic_formula=(
        "phi = 0.90 (epsilon_t >= epsilon_ty + 0.003); "
        "phi = 0.75 spiral / 0.65 other (epsilon_t <= epsilon_ty); "
        "linear transition Eq. (9-7-10-الف)/(9-7-10-ب) for epsilon_ty < epsilon_t < epsilon_ty + 0.003"
    ),
    description=(
        "Strength reduction factor phi for flexure and axial force as a function "
        "of extreme net tensile strain epsilon_t and yield strain epsilon_ty."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_FLEX_RECT_SINGLY_001 = RuleReference(
    rule_id="BG-FLEX-RECT-SINGLY-001",
    title="Mabhas 9 Rectangular Singly-Reinforced Beam Flexural Resistance",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=133,
    printed_page=113,
    clause_or_equation=(
        "Clauses 9-8-1-4 Eq. (9-8-1-الف), 9-8-2-1-1, 9-8-2-2-1 through 9-8-2-2-8, "
        "9-7-4-2, Table 9-7-2, 9-11-2-3, 9-3-3-3, Table 9-4-4"
    ),
    symbolic_formula=(
        "a = (As * fy) / (alpha_0 * f'c * bw); c = a / beta_1; "
        "Mn = As * fy * (d - a / 2); phi * Mn >= Mu (with epsilon_t >= epsilon_ty + 0.003, phi = 0.90)"
    ),
    description=(
        "Nominal and design flexural capacity (Mn, phi*Mn >= Mu) and tension-controlled "
        "ductility check for rectangular singly-reinforced non-prestressed concrete beams."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(
        "BG-FLEX-STRESS-BLOCK",
        "BG-FLEX-STRAIN-LIMIT",
        "BG-FLEX-PHI-FACTOR",
    ),
)

# --------------------------------------------------------------------------
# 5. NEW EXECUTABLE MABHAS 9 RULE: REQUIRED TENSILE REINFORCEMENT AREA
# --------------------------------------------------------------------------

RULE_BG_FLEX_RECT_REQ_AS_001 = RuleReference(
    rule_id="BG-FLEX-RECT-REQ-AS-001",
    title="Mabhas 9 Required Tensile Reinforcement Area for Rectangular Singly‑Reinforced Beam",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=127,
    printed_page=107,
    clause_or_equation=(
        "Clauses 9-8-1-4 (Eq. 9-8-1-الف), 9-8-2-2, 9-7-4-2, 9-11-2-3"
    ),
    symbolic_formula="As_req = bw*d/m * [1 - sqrt(1 - 2*m*Rn/fy)]; where m = fy/(alpha_0*fc'), Rn = Mu/(phi*bw*d^2), phi=0.90 (tension‑controlled)",
    description=(
        "Closed‑form inverse solution for the required tensile reinforcement area As,req "
        "based on a factored moment demand Mu. The design assumes a tension‑controlled "
        "section (phi=0.90) but independently verifies strain compatibility and capacity."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(
        "BG-FLEX-STRESS-BLOCK",
        "BG-FLEX-STRAIN-LIMIT",
        "BG-FLEX-PHI-FACTOR",
        "BG-FLEX-MIN-001",
    ),
)


RULE_BG_FLEX_TBEAM_B_EFF_001 = RuleReference(
    rule_id="BG-FLEX-TBEAM-B-EFF-001",
    title="Mabhas 9 Non-Prestressed T-Beam and L-Beam Effective Compression Flange Width",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=12,
    printed_page=103,
    clause_or_equation="Clauses 9-6-3-3-1, Table 9-6-1, 9-6-3-3-2, and 9-11-2-5",
    symbolic_formula=(
        "T-beam: bf <= bw + 2 * min(8*hf, sw/2, ln/8); "
        "L-beam: bf <= bw + min(6*hf, sw/2, ln/12); "
        "Isolated T-beam: hf >= 0.5*bw and bf <= 4*bw"
    ),
    description=(
        "Effective compression flange width bf for non-prestressed T-beams and L-beams "
        "integral with slabs (Table 9-6-1) and isolated T-beams (Clause 9-6-3-3-2)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_DETAIL_TRANS_DIA_001 = RuleReference(
    rule_id="BG-DETAIL-TRANS-DIA-001",
    title="Mabhas 9 Minimum Transverse Reinforcement Diameter",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=228,
    printed_page=None,
    clause_or_equation="Clause 9-11-6-5-11",
    symbolic_formula="db <= 32 mm -> dbt >= 10 mm; db >= 36 mm -> dbt >= 12 mm; bundled -> dbt >= 12 mm",
    description=(
        "Minimum transverse reinforcement diameter enclosing longitudinal bars in "
        "beams. The 32 < db < 36 mm interval for non-bundled bars has no verified "
        "interpolation and deterministically returns UNVERIFIED_RULE_BLOCKED."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_DETAIL_COMP_LAT_001 = RuleReference(
    rule_id="BG-DETAIL-COMP-LAT-001",
    title="Mabhas 9 Compression Reinforcement Lateral Support Spacing",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=229,
    printed_page=None,
    clause_or_equation="Clause 9-11-6-5-12",
    symbolic_formula="sc <= min(16 * db, 48 * dbt, b_min)",
    description=(
        "Longitudinal spacing of transverse reinforcement enclosing compression bars: "
        "db is the smallest diameter of longitudinal compression bars, dbt the "
        "transverse bar diameter, and b_min the least section dimension."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_DETAIL_LONG_SPACING_001 = RuleReference(
    rule_id="BG-DETAIL-LONG-SPACING-001",
    title="Mabhas 9 Longitudinal Bar Minimum Clear Spacing in a Horizontal Layer",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=440,
    printed_page=420,
    clause_or_equation=(
        "Clause 9-21-2-1-1 (with scope exceptions 9-21-2-1-3 columns/pedestals/"
        "ties/wall boundary elements & 9-21-2-1-4 shotcrete)"
    ),
    symbolic_formula=(
        "s_clear >= max(25 mm, db_max, (4/3) * d_agg); bundled bars blocked "
        "(equivalent diameter 9-21-5-6 VERIFIED as BG-DETAIL-BUNDLE-006; integration pending)"
    ),
    description=(
        "Minimum clear distance between parallel longitudinal bars placed in one "
        "horizontal layer: not less than each of 25 mm, the largest bar diameter "
        "db_max, and 4/3 times the nominal maximum aggregate size d_agg. The column "
        "rule (Clause 9-21-2-1-3: 40 mm / 1.5*db_max) is never substituted; "
        "shotcrete is excluded per Clause 9-21-2-1-4 (NOT_APPLICABLE); bundled "
        "bars deterministically return UNVERIFIED_RULE_BLOCKED until Clause "
        "the Clause 9-21-5-6 equivalent diameter is integrated here (VERIFIED as BG-DETAIL-BUNDLE-006 in a separate stage)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_DETAIL_LAYER_SPACING_001 = RuleReference(
    rule_id="BG-DETAIL-LAYER-SPACING-001",
    title="Mabhas 9 Multi-Layer Longitudinal Bar Vertical Clear Spacing and Alignment",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=440,
    printed_page=420,
    clause_or_equation="Clause 9-21-2-1-2",
    symbolic_formula=(
        "multiple horizontal layers: upper bars directly above lower bars "
        "(alignment) AND clear inter-layer distance >= 25 mm"
    ),
    description=(
        "For parallel longitudinal bars placed in several horizontal layers, "
        "the bars of each upper layer must be placed directly above the bars of "
        "the layer below, and the clear distance between two successive layers "
        "must be at least 25 mm (independent of bar diameter and aggregate "
        "size). Vertical alignment is a required typed input and is never "
        "silently assumed; bundled bars deterministically return "
        "UNVERIFIED_RULE_BLOCKED until the Clause 9-21-5-6 equivalent diameter (VERIFIED as BG-DETAIL-BUNDLE-006) is integrated here in a separate stage."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_DETAIL_COVER_001 = RuleReference(
    rule_id="BG-DETAIL-COVER-001",
    title="Mabhas 9 Minimum Concrete Cover over Beam Reinforcement (Normal Environment)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=92,
    printed_page=72,
    clause_or_equation=(
        "Clauses 9-4-9-4, 9-4-9-5, 9-4-9-5-1..3 + Table 9-4-6 "
        "(PDF pp. 91-92, Printed pp. 71-72; corrosive routing 9-4-9-6)"
    ),
    symbolic_formula=(
        "cover >= Table 9-4-6 (beams): no air/earth contact -> 40 mm; air/weather "
        "or non-permanent earth contact -> 50 mm (db 18-58) / 40 mm (db <= 16); "
        "permanent earth contact -> 75 mm"
    ),
    description=(
        "Minimum concrete cover over all longitudinal and transverse beam "
        "reinforcement (longitudinal bars, stirrups, ties, spirals, hoops; also "
        "headed shear reinforcement heads/plates per Clause 9-4-9-5-3) under "
        "normal (non-corrosive) conditions per Clauses 9-4-9-4/9-4-9-5-1 and "
        "Table 9-4-6. The exposure condition is a required typed input; "
        "corrosive/unusual environments are routed to Appendix 9-پ1 per Clause "
        "9-4-9-6 and deterministically blocked; the bundled-group rule (Clause "
        "9-4-9-5-2, min(d_eq, 75|50 mm)) is blocked pending integration of the "
        "Clause 9-21-5-6 equivalent diameter, VERIFIED as BG-DETAIL-BUNDLE-006 "
        "and implemented in a separate stage; diameter classes outside db <= 16 mm and 18-58 mm "
        "are never interpolated."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_SHEAR_PHI_001 = RuleReference(
    rule_id="BG-SHEAR-PHI-001",
    title="Mabhas 9 Shear Strength Reduction Factor phi and Factored One-Way Shear Check",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=128,
    printed_page=108,
    clause_or_equation=(
        "Clauses 9-7-4-1, Table 9-7-2 (Row 2), 9-7-4-5, 9-8-1-4 Eq. (9-8-1-ب), "
        "9-8-4-1-1, 9-8-4-1-2 Eq. (9-8-8), 9-11-3-3, 9-11-4-3"
    ),
    symbolic_formula="phi = 0.75; Vn = Vc + Vs; phi * Vn = phi * (Vc + Vs) >= Vu",
    description=(
        "Strength reduction factor phi = 0.75 for standard one-way shear and "
        "factored shear adequacy check phi*Vn = phi*(Vc + Vs) >= Vu."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_SHEAR_VC_001 = RuleReference(
    rule_id="BG-SHEAR-VC-001",
    title="Mabhas 9 Concrete One-Way Shear Resistance Vc",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=140,
    printed_page=120,
    clause_or_equation=(
        "Clauses 9-8-4-4-1 through 9-8-4-4-5, Eq. (9-8-12-الف), Eq. (9-8-12-ب), "
        "Eq. (9-8-13), Eq. (9-8-14), 9-8-4-2-2, 9-3-2-2, Tables 9-3-1 & 9-3-2"
    ),
    symbolic_formula=(
        "Av >= Av,min: Vc = (0.17*lambda*sqrt(f'c) + Nu/(6*Ag))*bw*d or "
        "(0.66*lambda*(rho_w)^(1/3)*sqrt(f'c) + Nu/(6*Ag))*bw*d; "
        "Av < Av,min: Vc = (0.66*lambda_s*lambda*(rho_w)^(1/3)*sqrt(f'c) + Nu/(6*Ag))*bw*d; "
        "lambda_s = min(sqrt(2/(1 + d/250)), 1.0); Nu/(6*Ag) <= 0.05*f'c; "
        "0 <= Vc <= 0.42*lambda*sqrt(f'c)*bw*d"
    ),
    description=(
        "Nominal one-way shear resistance Vc provided by concrete under Mabhas 9 (1399) "
        "Section 9-8-4-4 with lightweight factor lambda, size-effect factor lambda_s, "
        "axial load modifier Nu/(6*Ag), and upper/lower bounds."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_SHEAR_VS_001 = RuleReference(
    rule_id="BG-SHEAR-VS-001",
    title="Mabhas 9 Transverse Reinforcement One-Way Shear Resistance Vs and Demand",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=141,
    printed_page=121,
    clause_or_equation=(
        "Clauses 9-8-4-2-3, 9-4-8-5, Table 9-4-4, 9-8-4-5-1 Eq. (9-8-15), "
        "9-8-4-5-3 Eq. (9-8-16), 9-8-4-5-4 Eq. (9-8-17)"
    ),
    symbolic_formula=(
        "Vs,req = max(Vu / phi - Vc, 0); "
        "Vertical (alpha = 90 deg): Vs = Av * fyt * d / s; "
        "Inclined (45 deg <= alpha <= 90 deg): Vs = Av * fyt * (sin(alpha) + cos(alpha)) * d / s "
        "(with fyt <= 420 MPa per Table 9-4-4)"
    ),
    description=(
        "Transverse shear reinforcement resistance Vs for vertical (Eq. 9-8-16) and "
        "inclined (Eq. 9-8-17) stirrups and required Vs,req = max(Vu/phi - Vc, 0) (Eq. 9-8-15)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-SHEAR-PHI-001",),
)

RULE_BG_SHEAR_VS_MAX_001 = RuleReference(
    rule_id="BG-SHEAR-VS-MAX-001",
    title="Mabhas 9 Maximum One-Way Shear / Web-Crushing Limit (Vs,max and Vu,max)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=137,
    printed_page=117,
    clause_or_equation="Clause 9-8-4-1-3, Eq. (9-8-9) (with Eq. (9-8-1-ب) & Eq. (9-8-8))",
    symbolic_formula=(
        "Vu <= phi * (Vc + 0.66 * sqrt(f'c) * bw * d); "
        "Vs <= Vs,max = 0.66 * sqrt(f'c) * bw * d"
    ),
    description=(
        "Cross-sectional dimension adequacy / web-crushing limit on Vu and Vs "
        "under Mabhas 9 Clause 9-8-4-1-3 Eq. (9-8-9)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-SHEAR-PHI-001",),
)

RULE_BG_SHEAR_MIN_001 = RuleReference(
    rule_id="BG-SHEAR-MIN-001",
    title="Minimum Shear Reinforcement",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=221,
    printed_page=201,
    clause_or_equation="Clause 9-11-5-2 & Table 9-11-2",
    symbolic_formula="(Av/s)min = max(0.062 * sqrt(f'c) * bw / fyt, 0.35 * bw / fyt)",
    description=(
        "Minimum required transverse shear reinforcement ratio (Av/s)min where "
        "minimum shear reinforcement is required after evaluating Table 9-11-2 exceptions."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_SHEAR_SPACING_001 = RuleReference(
    rule_id="BG-SHEAR-SPACING-001",
    title="Maximum Stirrup Spacing",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=227,
    printed_page=207,
    clause_or_equation="Clause 9-11-6-5-3",
    symbolic_formula=(
        "If Vs <= 0.33*sqrt(f'c)*bw*d: s <= min(d/2, 600), st <= min(d, 600); "
        "else: s <= min(d/4, 300), st <= min(d/2, 300)"
    ),
    description=(
        "Maximum longitudinal (s) and transverse-leg (st) stirrup spacing limits "
        "governed by threshold Vs = 0.33 * sqrt(f'c) * bw * d."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

# ============================================================================
# 2. ISOLATED MOSTOFINEJAD CHAPTER 5 REFERENCE METHODOLOGY
#    (docs/MOSTOFINEJAD_FORMULA_REGISTRY.md)
# ============================================================================

RULE_BG_MOST_5_46 = RuleReference(
    rule_id="BG-MOST-5-46",
    title="Flexural Resistance Factor kn",
    category=RuleCategory.METHODOLOGY,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=211,
    printed_page=200,
    clause_or_equation="Eq. (5-46)",
    symbolic_formula="kn = f'c * omega * (1 - 0.59 * omega), where omega = rho * fy / f'c",
    description=(
        "Calculates the nominal flexural capacity coefficient kn for a rectangular "
        "section in Mostofinejad reference methodology."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_MOST_5_47 = RuleReference(
    rule_id="BG-MOST-5-47",
    title="Section-Size Parameter b*d^2",
    category=RuleCategory.METHODOLOGY,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=211,
    printed_page=200,
    clause_or_equation="Eq. (5-47)",
    symbolic_formula="b * d^2 = Mn / kn = Mu / (phi * kn)",
    description="Determines the section-size parameter b*d^2 in Mostofinejad reference methodology.",
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_MOST_5_48A = RuleReference(
    rule_id="BG-MOST-5-48A",
    title="Practical Effective Depth Estimate (Single Layer)",
    category=RuleCategory.PRACTICAL_ESTIMATION,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=211,
    printed_page=200,
    clause_or_equation="Eq. (5-48-a)",
    symbolic_formula="d ≈ h - 65 mm",
    description=(
        "Practical initial dimensioning estimate for one layer of tension reinforcement; "
        "never overrides explicit or geometry-derived effective depth d."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_MOST_5_48B = RuleReference(
    rule_id="BG-MOST-5-48B",
    title="Practical Effective Depth Estimate (Two Layers)",
    category=RuleCategory.PRACTICAL_ESTIMATION,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=211,
    printed_page=200,
    clause_or_equation="Eq. (5-48-b)",
    symbolic_formula="d ≈ h - 90 mm",
    description=(
        "Practical initial dimensioning estimate for two layers of tension reinforcement; "
        "never overrides explicit or geometry-derived effective depth d."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_MOST_5_49 = RuleReference(
    rule_id="BG-MOST-5-49",
    title="CSA Equivalent Rectangular Stress-Block Parameter alpha_1",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=218,
    printed_page=207,
    clause_or_equation="Eq. (5-49)",
    symbolic_formula="alpha_1 = max(0.85 - 0.0015 * f'c, 0.67)",
    description=(
        "CSA A23.3-14 equivalent rectangular stress-block parameter alpha_1. "
        "Isolated textbook reference methodology only; not an Iranian Mabhas 9 rule."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_MOST_5_50 = RuleReference(
    rule_id="BG-MOST-5-50",
    title="CSA Equivalent Rectangular Stress-Block Parameter beta_1",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=218,
    printed_page=207,
    clause_or_equation="Eq. (5-50)",
    symbolic_formula="beta_1 = max(0.97 - 0.0025 * f'c, 0.67)",
    description=(
        "CSA A23.3-14 equivalent rectangular stress-block parameter beta_1. "
        "Isolated textbook reference methodology only; not an Iranian Mabhas 9 rule."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_MOST_5_54 = RuleReference(
    rule_id="BG-MOST-5-54",
    title="CSA Tension-Controlled Stress-Block Depth a",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=219,
    printed_page=208,
    clause_or_equation="Eq. (5-54)",
    symbolic_formula="a = (As * phi_s * fy) / (alpha_1 * phi_c * f'c * b)",
    description=(
        "Stress-block depth for the source's tension-controlled path (CSA A23.3-14). "
        "Isolated reference methodology only."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-MOST-5-49",),
)

RULE_BG_MOST_5_55 = RuleReference(
    rule_id="BG-MOST-5-55",
    title="CSA Tension-Controlled Resisting Moment Mr",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=219,
    printed_page=208,
    clause_or_equation="Eq. (5-55)",
    symbolic_formula="Mr = T * z = As * phi_s * fy * (d - a / 2)",
    description=(
        "Resisting moment for the source's tension-controlled path (CSA A23.3-14). "
        "Isolated reference methodology only."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-MOST-5-54",),
)

RULE_BG_MOST_5_56 = RuleReference(
    rule_id="BG-MOST-5-56",
    title="CSA Tension-Controlled Resisting Moment Mr (Reinforcement Ratio Form)",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=219,
    printed_page=208,
    clause_or_equation="Eq. (5-56)",
    symbolic_formula=(
        "Mr = rho * phi_s * fy * b * d^2 * (1 - (rho * phi_s * fy) / (2 * alpha_1 * phi_c * f'c))"
    ),
    description=(
        "Alternative form of Eq. (5-55) using reinforcement ratio rho (CSA A23.3-14). "
        "Isolated reference methodology only."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-MOST-5-49",),
)

RULE_BG_MOST_5_61 = RuleReference(
    rule_id="BG-MOST-5-61",
    title="Source Limit-State Flexural Resistance Check",
    category=RuleCategory.DESIGN_CHECK,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=220,
    printed_page=209,
    clause_or_equation="Eq. (5-61)",
    symbolic_formula="Mf <= Mr",
    description=(
        "Source limit-state flexural resistance check; final Iranian-code resistance "
        "framework must come from Mabhas 9."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

# The Example 5-9 solution form: the CSA-form reinforcement-ratio equation as
# printed in the worked solution of Example 5-9. This is NOT a numbered
# textbook equation (Eq. (5-44), the ACI-form counterpart, is registered as
# VERIFIED_SOURCE but remains hard-blocked from execution, execution_allowed=False);
# it is the closed-form inverse of Eq. (5-54)/(5-55) as the textbook prints
# it in the example. Provenance: printed page 213 per the transcription of
# the Example 5-9 images (page numeral visible in the first image); the PDF
# page number is derived from the project-established offset PDF = printed
# + 11 for this volume (Eq. (5-54) printed 208 = PDF 219; Example 5-5
# printed 201 = PDF 212). The footer of the second source image was not
# independently re-read in the implementing session, so the PDF page is
# recorded as derived rather than directly re-verified.
RULE_BG_MOST_CSA_RHO_001 = RuleReference(
    rule_id="BG-MOST-CSA-RHO-001",
    title="CSA-Form Required Reinforcement Ratio rho (Example 5-9 Solution Form)",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=224,
    printed_page=213,
    clause_or_equation="Example 5-9 solution form (printed p. 213); derived from Eq. (5-54) and Eq. (5-55)",
    symbolic_formula=(
        "m_f = (phi_s * fy) / (alpha_1 * phi_c * f'c); "
        "R_f = Mf / (b * d^2); "
        "rho = (1 / m_f) * (1 - sqrt(1 - 2 * m_f * R_f / (phi_s * fy))); "
        "As = rho * b * d"
    ),
    description=(
        "Required tensile reinforcement ratio rho and area As for the CSA-form "
        "limit-states method, printed in the worked solution of Mostofinejad Vol. 1 "
        "Example 5-9 (printed p. 213). Algebraically the closed-form inverse of "
        "Eq. (5-54) (stress-block depth a) and Eq. (5-55) (resisting moment Mr), "
        "with phi_s and phi_c material reduction factors. Isolated textbook "
        "reference methodology only; NOT an Iranian Mabhas 9 rule and never "
        "executable under MABHAS_9_COMPLIANCE. Intentionally does NOT include "
        "rho_min, rho_max / Eq. (5-53) (which remains blocked), bar selection, or "
        "any beam-depth selection policy."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-MOST-5-49", "BG-MOST-5-54", "BG-MOST-5-55"),
)

# ============================================================================
# 3. HARD-BLOCKED MOSTOFINEJAD EQUATIONS
# ============================================================================

RULE_BG_MOST_5_44 = RuleReference(
    rule_id="BG-MOST-5-44",
    title="Mostofinejad Reference Equation (5-44) - Required Steel Ratio (strength-design method)",
    category=RuleCategory.METHODOLOGY,
    # Promoted UNRESOLVED -> VERIFIED_SOURCE after visual source audit of the
    # actual page (printed folio 198 / PDF 209; footer numeral 198 read directly
    # from the page image). See docs/MOSTOFINEJAD_EQ_5_44_SOURCE_VERIFICATION.md.
    # execution_allowed stays False: the equation remains hard-blocked in ALL
    # modes. Source verification of a reference equation does not grant
    # execution permission, and no engineering/gate behaviour is changed here.
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=209,
    printed_page=198,
    clause_or_equation="Eq. (5-44)",
    symbolic_formula=(
        "rho = (1 / m) * (1 - sqrt(1 - 2 * m * R_n / f_y)); "
        "m = f_y / (0.85 * f'_c); "
        "R_n = M_n / (b * d^2) = M_u / (phi * b * d^2)"
    ),
    description=(
        "Source-verified on printed p. 198 / PDF p. 209 (footer numeral 198 read "
        "directly from the page image). Closed-form solution of the stress-block "
        "second-degree equation (5-43), printed in Mostofinejad Vol. 1 Sec. 5-6 "
        "(strength-design method). Companion equations on the same page: "
        "(5-42-alef) R_n = M_u/(phi b d^2), (5-42-be) m = f_y/(0.85 f'_c), and "
        "(5-43) rho^2 - (2/m) rho + 2 R_n/(m f_y) = 0. Isolated textbook reference "
        "methodology only; NOT an Iranian Mabhas 9 rule."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Eq. (5-44) source form is now visually verified (printed p. 198 / PDF "
        "p. 209), but this remains a HARD-BLOCKED textbook reference equation: no "
        "execution in ANY jurisdiction mode. It is the ACI/0.85 stress-block form "
        "and has not been reconciled with Mabhas 9; the production As-required "
        "rule BG-FLEX-RECT-REQ-AS-001 derives its quadratic from Mabhas 9 "
        "Eq. (9-8-1-alef) directly and does NOT depend on this entry."
    ),
    dependencies=(),
)

RULE_BG_MOST_5_45 = RuleReference(
    rule_id="BG-MOST-5-45",
    title="Mostofinejad Reference Equation (5-45) - Tensile-Control Limit Reinforcement Ratio",
    category=RuleCategory.METHODOLOGY,
    # Promoted UNRESOLVED -> VERIFIED_SOURCE after visual source audit of the
    # actual page (printed folio 199 / PDF 210; footer numeral 199 read directly
    # from the page image). See docs/MOSTOFINEJAD_EQ_5_45_SOURCE_VERIFICATION.md.
    # execution_allowed stays False: the equation remains hard-blocked in ALL
    # modes. Source verification of a reference equation does not grant
    # execution permission, and no engineering/gate behaviour is changed here.
    status=VerificationStatus.VERIFIED_SOURCE,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=210,
    printed_page=199,
    clause_or_equation="Eq. (5-45)",
    symbolic_formula="rho_tcl = ((600 + f_y) / 1600) * rho_b",
    description=(
        "Source-verified on printed p. 199 / PDF p. 210 (footer numeral 199 read "
        "directly from the page image). Reinforcement ratio at the tension-control "
        "strain boundary (epsilon_t = 0.005): obtained, per the printed text, by "
        "substituting epsilon_t = 0.005 into Eq. (5-34), stated for the case of a "
        "single tension-steel layer. Printed in Mostofinejad Vol. 1 Sec. 5-6 "
        "(strength-design method). rho_tcl is also written rho_t on the page. "
        "Printed worked ratios: 0.625 rho_b (f_y=400 MPa, A-III), 0.563 rho_b "
        "(f_y=300 MPa, A-II), 0.688 rho_b (f_y=500 MPa, A-IV). Isolated textbook "
        "reference methodology only; NOT an Iranian Mabhas 9 rule."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Eq. (5-45) source form is now visually verified (printed p. 199 / PDF "
        "p. 210), but this remains a HARD-BLOCKED textbook reference equation: no "
        "execution in ANY jurisdiction mode. It is Mostofinejad source methodology "
        "and has not been reconciled with Mabhas 9; the production As-required "
        "rule BG-FLEX-RECT-REQ-AS-001 does NOT depend on this entry."
    ),
    dependencies=(),
)

RULE_BG_MOST_5_51 = RuleReference(
    rule_id="BG-MOST-5-51",
    title="Balanced-Condition Neutral-Axis Depth cb",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.SOURCE_NOTE_REQUIRES_REVIEW,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=218,
    printed_page=207,
    clause_or_equation="Eq. (5-51)",
    symbolic_formula="cb = (epsilon_cu / (epsilon_cu + epsilon_y)) * d = (700 / (700 + fy)) * d",
    description=(
        "Balanced-condition neutral-axis depth; flagged SOURCE_NOTE_REQUIRES_REVIEW "
        "due to 700-vs-600 (epsilon_cu=0.003) discrepancy."
    ),
    execution_allowed=False,
    blocked_reason=(
        "BG-MOST-5-51 is blocked (SOURCE_NOTE_REQUIRES_REVIEW): the origin of the "
        "numerical factor 700 alongside epsilon_cu = 0.003 must be reconciled against "
        "the surrounding source text before execution."
    ),
    dependencies=(),
)

RULE_BG_MOST_5_52 = RuleReference(
    rule_id="BG-MOST-5-52",
    title="CSA Balanced Reinforcement Area Asb",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.SOURCE_NOTE_REQUIRES_REVIEW,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=218,
    printed_page=207,
    clause_or_equation="Eq. (5-52)",
    symbolic_formula="Asb = alpha_1 * beta_1 * b * d * (phi_c / phi_s) * (f'c / fy) * (700 / (700 + fy))",
    description=(
        "CSA balanced reinforcement area Asb; transitively blocked by BG-MOST-5-51 "
        "(700-vs-600 review issue)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Transitively blocked by BG-MOST-5-51: embeds the unresolved 700 / (700 + fy) "
        "balanced neutral-axis term."
    ),
    dependencies=("BG-MOST-5-49", "BG-MOST-5-50", "BG-MOST-5-51"),
)

RULE_BG_MOST_5_53 = RuleReference(
    rule_id="BG-MOST-5-53",
    title="CSA Balanced Reinforcement Ratio rho_b",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.SOURCE_NOTE_REQUIRES_REVIEW,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=218,
    printed_page=207,
    clause_or_equation="Eq. (5-53)",
    symbolic_formula="rho_b = alpha_1 * beta_1 * (phi_c / phi_s) * (f'c / fy) * (700 / (700 + fy))",
    description=(
        "CSA balanced reinforcement ratio rho_b; transitively blocked by BG-MOST-5-51 "
        "(700-vs-600 review issue)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Transitively blocked by BG-MOST-5-51: embeds the unresolved 700 / (700 + fy) "
        "balanced neutral-axis term."
    ),
    dependencies=("BG-MOST-5-49", "BG-MOST-5-50", "BG-MOST-5-51"),
)

RULE_BG_MOST_5_57 = RuleReference(
    rule_id="BG-MOST-5-57",
    title="CSA Over-Reinforced Stress-Block Quadratic Equation",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.SOURCE_NOTE_REQUIRES_REVIEW,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=219,
    printed_page=208,
    clause_or_equation="Eq. (5-57)",
    symbolic_formula=(
        "a^2 + ((700 * phi_s * rho) / (alpha_1 * phi_c * f'c)) * d * a "
        "- ((700 * phi_s * rho) / (alpha_1 * phi_c * f'c)) * beta_1 * d^2 = 0"
    ),
    description=(
        "Quadratic formulation for CSA compression-controlled path; transitively "
        "blocked by BG-MOST-5-51 (factor 700)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Transitively blocked by BG-MOST-5-51: embeds the unresolved factor 700 "
        "from Eq. (5-51)."
    ),
    dependencies=("BG-MOST-5-49", "BG-MOST-5-50", "BG-MOST-5-51"),
)

RULE_BG_MOST_5_58 = RuleReference(
    rule_id="BG-MOST-5-58",
    title="CSA Over-Reinforced Auxiliary Variable alpha",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.SOURCE_NOTE_REQUIRES_REVIEW,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=220,
    printed_page=209,
    clause_or_equation="Eq. (5-58)",
    symbolic_formula="alpha = (700 * phi_s * rho * d) / (alpha_1 * phi_c * f'c)",
    description=(
        "Auxiliary parameter alpha used to solve Eq. (5-57); transitively blocked "
        "by BG-MOST-5-51 (factor 700)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Transitively blocked by BG-MOST-5-51 and BG-MOST-5-57: embeds the "
        "unresolved factor 700."
    ),
    dependencies=("BG-MOST-5-49", "BG-MOST-5-51", "BG-MOST-5-57"),
)

RULE_BG_MOST_5_59 = RuleReference(
    rule_id="BG-MOST-5-59",
    title="CSA Over-Reinforced Stress-Block Depth Solution a",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.SOURCE_NOTE_REQUIRES_REVIEW,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=220,
    printed_page=209,
    clause_or_equation="Eq. (5-59)",
    symbolic_formula="a = 0.5 * (sqrt(alpha^2 + 4 * beta_1 * d * alpha) - alpha)",
    description=(
        "Positive root of Eq. (5-57) using alpha from Eq. (5-58); transitively "
        "blocked by BG-MOST-5-51."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Transitively blocked by BG-MOST-5-51, BG-MOST-5-57, and BG-MOST-5-58."
    ),
    dependencies=("BG-MOST-5-50", "BG-MOST-5-57", "BG-MOST-5-58"),
)

RULE_BG_MOST_5_60 = RuleReference(
    rule_id="BG-MOST-5-60",
    title="CSA Over-Reinforced Resisting Moment Mr",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.SOURCE_NOTE_REQUIRES_REVIEW,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=220,
    printed_page=209,
    clause_or_equation="Eq. (5-60)",
    symbolic_formula="Mr = alpha_1 * phi_c * f'c * a * b * (d - a / 2)",
    description=(
        "Resisting moment for CSA over-reinforced/compression-controlled path; "
        "transitively blocked by BG-MOST-5-59 and BG-MOST-5-51."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Transitively blocked by BG-MOST-5-59 and BG-MOST-5-51: requires "
        "over-reinforced stress-block depth a derived from factor 700."
    ),
    dependencies=("BG-MOST-5-49", "BG-MOST-5-59"),
)

RULE_BG_MOST_5_62 = RuleReference(
    rule_id="BG-MOST-5-62",
    title="CSA Factored Moment Load Combination",
    category=RuleCategory.CSA_LSD_METHODOLOGY,
    status=VerificationStatus.CODE_REVIEW_REQUIRED,
    jurisdiction=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
    source_document=SOURCE_MOSTOFINEJAD_VOL1,
    pdf_page=220,
    printed_page=209,
    clause_or_equation="Eq. (5-62)",
    symbolic_formula="Mf = 1.25 * MD + 1.5 * ML >= 1.4 * MD",
    description=(
        "CSA A23.3-14 factored load combination recorded in source registry; "
        "strictly prohibited as an executable load-combination engine."
    ),
    execution_allowed=False,
    blocked_reason=(
        "BG-MOST-5-62 is hard-blocked as an executable rule: it is a CSA load "
        "combination and must never be used as an Iranian load-combination engine."
    ),
    dependencies=(),
)

# ============================================================================
# 4. BLOCKED UNVERIFIED MABHAS 9 & CHAPTER 7 WORKFLOWS
# ============================================================================

RULE_BG_FLEX_RECT_DOUBLY_001 = RuleReference(
    rule_id="BG-FLEX-RECT-DOUBLY-001",
    title="Mabhas 9 Doubly-Reinforced Rectangular Beam Flexural Resistance",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=133,
    printed_page=113,
    clause_or_equation=(
        "Clause 9-8-2-2 (general principles only; procedural doubly-reinforced "
        "decomposition VERIFY_PENDING)"
    ),
    symbolic_formula="UNAVAILABLE (Pending verification of doubly-reinforced procedural rules)",
    description=(
        "Mabhas 9 flexural resistance for rectangular beams with compression "
        "reinforcement As' > 0. The completed source audit positively verified the "
        "general flexural principles only (equilibrium 9-8-2-2-1; strain "
        "compatibility 9-8-2-2-2; equivalent stress block 9-8-2-2-6; steel-stress "
        "rule 9-8-2-2-8; strength-reduction Table 9-7-2; ductility condition 9-7-4-2 "
        "with applicability 9-11-2-3). An explicit complete doubly reinforced "
        "capacity formulation was SOURCE_NOT_LOCATED within the inspected scope "
        "(not proof that no applicable provision exists elsewhere in Mabhas 9). The "
        "proposed complete formulation is the Mostofinejad-based Convention A "
        "engineering-model assumption, not a Mabhas 9 mandate."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Block retained on source-verification and governance-classification "
        "grounds, NOT because Mabhas 9 requires an Mn1 + Mn2 split or "
        "displaced-concrete subtraction (no such clause was located in the inspected "
        "source). Only the general flexural principles are positively verified "
        "(9-8-2-2-1/-2/-6/-8, Table 9-7-2, 9-7-4-2, 9-11-2-3); an explicit complete "
        "doubly reinforced capacity formulation was SOURCE_NOT_LOCATED within the "
        "inspected scope (not proof of absence elsewhere in Mabhas 9). The proposed "
        "complete formulation (Mostofinejad-based engineering-model assumption) is "
        "not yet source-verified, classified, or promoted, and the "
        "architecture/validation blockers remain open (d_prime_mm ownership and "
        "validation; axial load-case applicability for Pu < 0.10 f'c Ag; explicit "
        "NOT_EVALUATED behavior; independent numerical verification against Examples "
        "5-11/5-12; independent review of signs, branches, root solving, moment, and phi)."
    ),
    dependencies=(
        "BG-FLEX-STRESS-BLOCK",
        "BG-FLEX-STRAIN-LIMIT",
        "BG-FLEX-PHI-FACTOR",
    ),
)

RULE_BG_FLEX_TBEAM_CAP_001 = RuleReference(
    rule_id="BG-FLEX-TBEAM-CAP-001",
    title="Mabhas 9 T-Beam Flanged Flexural Resistance",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=12,
    printed_page=103,
    clause_or_equation=(
        "Clauses 9-6-3-3-1 & 9-8-2-2 (bf verified in BG-FLEX-TBEAM-B-EFF-001; "
        "flanged flexural capacity decomposition VERIFY_PENDING)"
    ),
    symbolic_formula="UNAVAILABLE (Pending verification of T-beam flanged flexural capacity rules)",
    description=(
        "Mabhas 9 flexural resistance for T-beams (neutral axis in flange vs web "
        "decomposition and flange-in-tension slab reinforcement distribution)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "While T-beam effective compression flange width bf is verified under "
        "BG-FLEX-TBEAM-B-EFF-001, full T-beam flanged flexural capacity decomposition "
        "is not yet verified in docs/VERIFIED_RULES.md; silent rectangular fallback "
        "is prohibited."
    ),
    dependencies=(
        "BG-FLEX-TBEAM-B-EFF-001",
        "BG-FLEX-STRESS-BLOCK",
        "BG-FLEX-STRAIN-LIMIT",
        "BG-FLEX-PHI-FACTOR",
    ),
)

RULE_BG_FLEX_LBEAM_CAP_001 = RuleReference(
    rule_id="BG-FLEX-LBEAM-CAP-001",
    title="Mabhas 9 L-Beam Flanged Flexural Resistance",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=12,
    printed_page=103,
    clause_or_equation=(
        "Clauses 9-6-3-3-1 & 9-8-2-2 (bf verified in BG-FLEX-TBEAM-B-EFF-001; "
        "L-beam flanged flexural capacity decomposition VERIFY_PENDING)"
    ),
    symbolic_formula="UNAVAILABLE (Pending verification of L-beam flanged flexural capacity rules)",
    description=(
        "Mabhas 9 flexural resistance for L-beams (flange on one side of web)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "While L-beam effective compression flange width bf is verified under "
        "BG-FLEX-TBEAM-B-EFF-001, full L-beam flanged flexural capacity decomposition "
        "is not yet verified in docs/VERIFIED_RULES.md; silent rectangular fallback "
        "is prohibited."
    ),
    dependencies=(
        "BG-FLEX-TBEAM-B-EFF-001",
        "BG-FLEX-STRESS-BLOCK",
        "BG-FLEX-STRAIN-LIMIT",
        "BG-FLEX-PHI-FACTOR",
    ),
)

RULE_BG_FLEX_STRESS_BLOCK_PENDING = RuleReference(
    rule_id="BG-FLEX-STRESS-BLOCK-PENDING",
    title="Mabhas 9 Equivalent Rectangular Compression Stress-Block Parameters",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending visual verification of Mabhas 9 stress-block clauses)",
    symbolic_formula="UNAVAILABLE",
    description=(
        "Mabhas 9 equivalent rectangular concrete compression stress-block "
        "intensity and depth factors (alpha_1, beta_1)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 equivalent rectangular stress-block parameters are not yet "
        "visually verified from the Mabhas 9 source PDF in docs/VERIFIED_RULES.md; "
        "ACI/CSA stress-block formulas must not be substituted."
    ),
    dependencies=(),
)

RULE_BG_FLEX_PHI_FACTOR_PENDING = RuleReference(
    rule_id="BG-FLEX-PHI-FACTOR-PENDING",
    title="Mabhas 9 Flexural Strength / Material Reduction Factors",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending visual verification of Mabhas 9 resistance factor clauses)",
    symbolic_formula="UNAVAILABLE",
    description=(
        "Mabhas 9 flexural resistance reduction factor phi (or material partial "
        "factors) and transition-zone strain interpolation."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 flexural resistance reduction factors are not yet visually "
        "verified from the Mabhas 9 source PDF in docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_FLEX_STRAIN_LIMIT_PENDING = RuleReference(
    rule_id="BG-FLEX-STRAIN-LIMIT-PENDING",
    title="Mabhas 9 Flexural Strain Compatibility and Ductility / Maximum Steel Limits",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending visual verification of Mabhas 9 strain/ductility limits)",
    symbolic_formula="UNAVAILABLE",
    description=(
        "Mabhas 9 maximum usable concrete compressive strain epsilon_cu, minimum "
        "net tensile strain epsilon_t, neutral-axis ratio c/d limit, and maximum "
        "reinforcement limit."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 ultimate concrete strain and tension-controlled ductility limits "
        "are not yet visually verified from the Mabhas 9 source PDF in docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_FLEX_DOUBLY_REINF_PENDING = RuleReference(
    rule_id="BG-FLEX-DOUBLY-REINF-PENDING",
    title="Mabhas 9 Doubly Reinforced Beam Flexural Resistance",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending visual verification of Mabhas 9 compression-steel flexure clauses)",
    symbolic_formula="UNAVAILABLE",
    description=(
        "Mabhas 9 flexural resistance procedure for doubly reinforced sections "
        "with compression reinforcement As'."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 doubly reinforced beam flexural resistance and compression-steel "
        "strain-compatibility clauses are not yet visually verified in docs/VERIFIED_RULES.md."
    ),
    dependencies=(
        "BG-FLEX-STRESS-BLOCK-PENDING",
        "BG-FLEX-PHI-FACTOR-PENDING",
        "BG-FLEX-STRAIN-LIMIT-PENDING",
    ),
)

RULE_BG_FLEX_FLANGE_WIDTH_PENDING = RuleReference(
    rule_id="BG-FLEX-FLANGE-WIDTH-PENDING",
    title="Mabhas 9 T- and L-Beam Effective Flange Width and Flanged Flexural Resistance",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending visual verification of Mabhas 9 T/L-beam clauses)",
    symbolic_formula="UNAVAILABLE",
    description=(
        "Mabhas 9 effective flange width bf and flanged flexural resistance for "
        "T- and L-sections."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 T- and L-section effective flange width and flanged flexural "
        "resistance clauses are not yet visually verified in docs/VERIFIED_RULES.md."
    ),
    dependencies=(
        "BG-FLEX-STRESS-BLOCK-PENDING",
        "BG-FLEX-PHI-FACTOR-PENDING",
        "BG-FLEX-STRAIN-LIMIT-PENDING",
    ),
)

RULE_BG_MABHAS9_FLEX_CAP_BLOCKED = RuleReference(
    rule_id="BG-MABHAS9-FLEX-CAP-BLOCKED",
    title="Mabhas 9 Flexural Capacity and Resistance Check",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending Mabhas 9 flexural resistance verification)",
    symbolic_formula="UNAVAILABLE",
    description=(
        "Mabhas 9 flexural capacity/resistance calculation (stress-block parameters, "
        "resistance factors, strain/reinforcement limits)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 flexural resistance equations, material/strength reduction factors, "
        "and maximum reinforcement limits are not yet verified in docs/VERIFIED_RULES.md."
    ),
    dependencies=(
        "BG-FLEX-STRESS-BLOCK-PENDING",
        "BG-FLEX-PHI-FACTOR-PENDING",
        "BG-FLEX-STRAIN-LIMIT-PENDING",
    ),
)

RULE_BG_SHEAR_CAP_BLOCKED = RuleReference(
    rule_id="BG-SHEAR-CAP-BLOCKED",
    title="Full Shear Capacity Design and Check",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending Mabhas 9 & Mostofinejad Ch. 7 verification)",
    symbolic_formula="UNAVAILABLE",
    description="Full beam shear capacity design and compliance checking.",
    execution_allowed=False,
    blocked_reason=(
        "Full shear capacity design/checking is blocked until Mabhas 9 and "
        "Mostofinejad Chapter 7 shear capacity rules (Vc, Vs demand, Vs,max) are "
        "visually verified and registered in docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_SHEAR_VC_BLOCKED = RuleReference(
    rule_id="BG-SHEAR-VC-BLOCKED",
    title="Concrete Shear Resistance Vc Calculation",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending Vc verification)",
    symbolic_formula="UNAVAILABLE",
    description="Nominal/factored shear resistance provided by concrete Vc.",
    execution_allowed=False,
    blocked_reason=(
        "Concrete shear resistance Vc equation is not yet verified in "
        "docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_SHEAR_VS_DEMAND_BLOCKED = RuleReference(
    rule_id="BG-SHEAR-VS-DEMAND-BLOCKED",
    title="Required Transverse Steel Shear Force Vs from Vu and Vc",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending Vs demand & Vc verification)",
    symbolic_formula="UNAVAILABLE",
    description="Derivation of required shear steel resistance Vs from factored shear Vu and Vc.",
    execution_allowed=False,
    blocked_reason=(
        "Cannot derive Vs from Vu because Vc and shear strength reduction factors "
        "are not yet verified in docs/VERIFIED_RULES.md."
    ),
    dependencies=("BG-SHEAR-VC-BLOCKED",),
)

RULE_BG_SHEAR_VS_MAX_BLOCKED = RuleReference(
    rule_id="BG-SHEAR-VS-MAX-BLOCKED",
    title="Maximum Shear Reinforcement Capacity Limit Vs,max",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending Vs,max verification)",
    symbolic_formula="UNAVAILABLE",
    description="Upper limit on shear force Vs carried by transverse reinforcement.",
    execution_allowed=False,
    blocked_reason=(
        "Maximum cross-sectional shear limit Vs,max is not yet verified in "
        "docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_DETAIL_SPACING_BLOCKED = RuleReference(
    rule_id="BG-DETAIL-SPACING-BLOCKED",
    title="Longitudinal Bar Clear Spacing Check",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending clear spacing verification)",
    symbolic_formula="UNAVAILABLE",
    description="Minimum clear horizontal spacing between parallel longitudinal bars.",
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 minimum horizontal clear spacing rules for longitudinal bars are "
        "not yet verified in docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_DETAIL_LAYER_SPACING_BLOCKED = RuleReference(
    rule_id="BG-DETAIL-LAYER-SPACING-BLOCKED",
    title="Multi-Layer Reinforcement Vertical Clear Spacing Check",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending layer spacing verification)",
    symbolic_formula="UNAVAILABLE",
    description="Minimum vertical clear spacing between layers of longitudinal reinforcement.",
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 minimum vertical layer spacing rules are not yet verified in "
        "docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_DETAIL_COVER_BLOCKED = RuleReference(
    rule_id="BG-DETAIL-COVER-BLOCKED",
    title="Minimum Concrete Cover Check",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending concrete cover verification)",
    symbolic_formula="UNAVAILABLE",
    description="Minimum required concrete protection cover for reinforcement.",
    execution_allowed=False,
    blocked_reason=(
        "Mabhas 9 minimum concrete cover requirements are not yet verified in "
        "docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_DETAIL_TRANS_DIA_PENDING = RuleReference(
    rule_id="BG-DETAIL-TRANS-DIA-PENDING",
    title="Minimum Transverse Reinforcement Diameter",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=228,
    printed_page=None,
    clause_or_equation="Clause 11-5-6-11-9 (docs/DESIGN_RULES.md, unverified)",
    symbolic_formula="db <= 32 -> >= 10 mm; db >= 36 -> >= 12 mm; bundled -> >= 12 mm",
    description=(
        "Minimum transverse bar diameter rule listed in docs/DESIGN_RULES.md; "
        "not yet promoted to docs/VERIFIED_RULES.md (32-36 mm interval unverified)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Listed in docs/DESIGN_RULES.md only; not yet visually verified and promoted "
        "to docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_DETAIL_COMP_LAT_PENDING = RuleReference(
    rule_id="BG-DETAIL-COMP-LAT-PENDING",
    title="Compression Reinforcement Lateral Support Spacing",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=229,
    printed_page=None,
    clause_or_equation="Clause 12-5-6-11-9 (docs/DESIGN_RULES.md, unverified)",
    symbolic_formula="sc <= min(16 * db, 48 * dbt, bmin)",
    description="Lateral support spacing for compression reinforcement in beams.",
    execution_allowed=False,
    blocked_reason=(
        "Listed in docs/DESIGN_RULES.md only; not yet visually verified and promoted "
        "to docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_INTEG_PERIMETER_001 = RuleReference(
    rule_id="BG-INTEG-PERIMETER-001",
    title="Structural Integrity Reinforcement for Perimeter Beams",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=229,
    printed_page=209,
    clause_or_equation="Clause 9-11-6-6-1 (Printed p. 209 / PDF p. 229)",
    symbolic_formula=(
        "As,cont(+) >= max(0.25 * As,max(+), 2 bars) and "
        "As,cont(-) >= max((1/6) * As,support(-), 2 bars) and "
        "integrity bars enclosed by closed stirrups/ties over the clear span"
    ),
    description=(
        "Structural-integrity longitudinal reinforcement of cast-in-place "
        "perimeter beams: Clause 9-11-6-6-1 items الف (>= 1/4 of the maximum "
        "positive flexural reinforcement, and never fewer than two bars, "
        "continuous), ب (>= 1/6 of the support negative flexural reinforcement, "
        "and never fewer than two bars, continuous), and پ (enclosure by closed "
        "stirrups or closed ties along the clear span). Registered from the "
        "VERIFIED entry of docs/VERIFIED_RULES.md; the non-perimeter Clause "
        "9-11-6-6-2 branch remains unverified and is blocked."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_INTEG_REINF_PENDING = RuleReference(
    rule_id="BG-INTEG-REINF-PENDING",
    title="Structural Integrity Reinforcement",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=229,
    printed_page=None,
    clause_or_equation="PDF pages 229-230 (docs/DESIGN_RULES.md, unverified)",
    symbolic_formula=">= max(1/4 As,max+, 2 bars) and >= max(1/6 As-, 2 bars)",
    description="Structural integrity longitudinal reinforcement continuity requirements.",
    execution_allowed=False,
    blocked_reason=(
        "Listed in docs/DESIGN_RULES.md only; not yet visually verified and promoted "
        "to docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_INTEG_COL_PENDING = RuleReference(
    rule_id="BG-INTEG-COL-PENDING",
    title="Continuity Through Column Region",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=230,
    printed_page=None,
    clause_or_equation="Clause 11-6-6-3-9 (docs/DESIGN_RULES.md, unverified)",
    symbolic_formula="UNAVAILABLE (detailing continuity requirement)",
    description="Passage of structural-integrity reinforcement through column core.",
    execution_allowed=False,
    blocked_reason=(
        "Listed in docs/DESIGN_RULES.md only; not yet visually verified and promoted "
        "to docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_INTEG_ANCHOR_PENDING = RuleReference(
    rule_id="BG-INTEG-ANCHOR-PENDING",
    title="Non-Continuous Supports Structural Integrity Anchorage",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=230,
    printed_page=None,
    clause_or_equation="Clause 11-6-6-4-9 (docs/DESIGN_RULES.md, unverified)",
    symbolic_formula="UNAVAILABLE (depends on development/anchorage rules)",
    description="Full yield anchorage of structural-integrity bars at non-continuous supports.",
    execution_allowed=False,
    blocked_reason=(
        "Listed in docs/DESIGN_RULES.md only and depends on unverified anchorage rules; "
        "not yet in docs/VERIFIED_RULES.md."
    ),
    dependencies=("BG-DEV-LENGTH-PENDING",),
)

RULE_BG_FLEX_EXT_PENDING = RuleReference(
    rule_id="BG-FLEX-EXT-PENDING",
    title="Flexural Bar Extension Beyond Cutoff Point",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=224,
    printed_page=204,
    clause_or_equation="Clause 9-11-6-2-4",
    symbolic_formula="Extension >= Ld",
    description="Extension of remaining tension reinforcement beyond theoretical cutoff point.",
    execution_allowed=False,
    blocked_reason=(
        "Listed in docs/DESIGN_RULES.md only and depends on unverified development "
        "length Ld; not yet in docs/VERIFIED_RULES.md."
    ),
    dependencies=("BG-DEV-LENGTH-PENDING",),
)

RULE_BG_FLEX_EXT_001 = RuleReference(
    rule_id="BG-FLEX-EXT-001",
    title="Flexural Bar Extension Beyond Flexural Cutoff Point",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=224,
    printed_page=204,
    clause_or_equation="Clause 9-11-6-2-4 (Printed p. 204 / PDF p. 224)",
    symbolic_formula=(
        "l_ext >= l_d, where l_ext is measured from the point where the cut or "
        "bent bars are no longer required to resist flexure to the end of the "
        "continued bar"
    ),
    description=(
        "Continued tension flexural bars shall provide at least the development "
        "length l_d beyond the point where the cut or bent bars are no longer "
        "required to resist flexure. The clause names both endpoints of the "
        "measured extension, so the provided extension is an explicit caller "
        "input (never derived from bw, h, d, cover, support type, or an assumed "
        "bar termination) and l_d is supplied from the verified Clause 9-21-3 "
        "evaluation rather than recomputed. Supersedes the BG-FLEX-EXT-PENDING "
        "sentinel, which remains blocked."
    ),
    execution_allowed=True,
    blocked_reason="",
    dependencies=("BG-DEV-LENGTH-TENSION-001",),
)

RULE_BG_SUPPORT_POS_001 = RuleReference(
    rule_id="BG-SUPPORT-POS-001",
    title="Positive Flexural Reinforcement Continuation at Supports",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=225,
    printed_page=205,
    clause_or_equation=(
        "Clause 9-11-6-3-1 (simple supports) / 9-11-6-3-2 (other supports) "
        "(Printed p. 205 / PDF p. 225)"
    ),
    symbolic_formula=(
        "SIMPLE: As,cont(+) >= (1/3) * As,max(+) and l_embed,support >= 150 mm; "
        "INTERIOR: As,cont(+) >= (1/4) * As,max(+) and l_embed,support >= 150 mm; "
        "primary lateral-load-resisting: anchor to develop f_y (blocked)"
    ),
    description=(
        "Continuation of positive flexural reinforcement into beam supports. "
        "Clause 9-11-6-3-1: at simple supports at least one third of the maximum "
        "positive flexural reinforcement shall be continued and extend into the "
        "support at least 150 mm (precast beams instead extend at least to the "
        "centre of the bearing length, an unverified datum kept blocked). "
        "Clause 9-11-6-3-2: at other supports the ratio is one fourth and the "
        "embedment minimum is again 150 mm, and if the beam is part of the "
        "primary lateral-load-resisting system the continued bars shall be "
        "anchored to develop f_y at the support (still unverified: blocked). "
        "Neither clause states a minimum number of continued bars. The available "
        "embedment is an explicit caller input and is never derived from "
        "geometry."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_ANCH_SUPPORT_001 = RuleReference(
    rule_id="BG-ANCH-SUPPORT-001",
    title="Support Anchorage of Positive Flexural Bars (Clause 9-11-6-3-3)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=225,
    printed_page=205,
    clause_or_equation=(
        "Clause 9-11-6-3-3 items (الف) and (ب) (Printed p. 205 / PDF p. 225), "
        "item (ب) in the direction corrected by the official errata "
        "(غلط‌نامه ویرایش پنجم ۱۳۹۹, item 20, printed p. 205); symbol "
        "definitions on printed p. 206 / PDF p. 226"
    ),
    symbolic_formula=(
        "l_d <= k * M_n / V_u + l_a, where k = 1.3 when the flexural bar ends "
        "are confined by the compressive reaction at the support and k = 1.0 "
        "otherwise; l_a is the placement length from the support axis to the "
        "bar end; M_n is the nominal flexural strength computed with all "
        "reinforcement yielding at the section; V_u is the ultimate shear at "
        "the section"
    ),
    description=(
        "Positive flexural bars at a simple support shall have a development "
        "length l_d that does not exceed the length available for their "
        "anchorage, l_d <= k*M_n/V_u + l_a. The clause states both ends of the "
        "measured length: M_n/V_u is the length over which the bar force falls "
        "from the yield force to zero at the ultimate shear, and l_a is the "
        "placement length from the support axis to the bar end (printed p. "
        "206). Printed fifth edition item (ب) reads l_d >= (M_n/V_u + l_a), "
        "which is the opposite direction to item (الف); the official errata "
        "for the fifth edition (item 20) corrects item (ب) to "
        "l_d <= (M_n/V_u + l_a), so both items are upper bounds and are "
        "alternatives selected by the confinement condition, exactly as the "
        "printed conditions state. l_a is a bar-placement value and is an "
        "explicit caller input, never derived from bw, h, d or cover; the "
        "confinement state is an explicit caller input and is never assumed."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-DEV-LENGTH-TENSION-001", "BG-FLEX-RECT-SINGLY-001"),
)

RULE_BG_POS_SIMPLE_PENDING = RuleReference(
    rule_id="BG-POS-SIMPLE-PENDING",
    title="Positive Reinforcement Continuation at Simple Supports",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=225,
    printed_page=205,
    clause_or_equation="Clause 9-11-6-3-1",
    symbolic_formula=">= 1/3 As,max+ extended >= 150 mm into support",
    description="Positive flexural reinforcement continuation into simple supports.",
    execution_allowed=False,
    blocked_reason=(
        "Listed in docs/DESIGN_RULES.md only; not yet visually verified and promoted "
        "to docs/VERIFIED_RULES.md."
    ),
    dependencies=(),
)

RULE_BG_CUTOFF_COND_PENDING = RuleReference(
    rule_id="BG-CUTOFF-COND-PENDING",
    title="Flexural Reinforcement Cutoff Conditions",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=224,
    printed_page=204,
    clause_or_equation="Clause 9-11-6-2-5",
    symbolic_formula="UNAVAILABLE",
    description="Shear/moment conditions required at flexural bar cutoff locations.",
    execution_allowed=False,
    blocked_reason="Explicitly listed under Pending Verification in docs/DESIGN_RULES.md.",
    dependencies=(),
)

RULE_BG_DEV_LENGTH_PENDING = RuleReference(
    rule_id="BG-DEV-LENGTH-PENDING",
    title="Development Length Ld Equations",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="Clause 2-3-6-9 (Pending Verification in docs/DESIGN_RULES.md)",
    symbolic_formula="UNAVAILABLE",
    description="Tension and compression bar development length equations.",
    execution_allowed=False,
    blocked_reason="Explicitly listed under Pending Verification in docs/DESIGN_RULES.md.",
    dependencies=(),
)

RULE_BG_NEG_EXT_PENDING = RuleReference(
    rule_id="BG-NEG-EXT-PENDING",
    title="Negative Reinforcement Extension Equation",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=224,
    printed_page=204,
    clause_or_equation="Clause 9-11-6-2-6",
    symbolic_formula="UNAVAILABLE",
    description="Inflection-point extension length requirement for negative reinforcement.",
    execution_allowed=False,
    blocked_reason="Explicitly listed under Pending Verification in docs/DESIGN_RULES.md.",
    dependencies=(),
)

RULE_BG_SKIN_REINF_PENDING = RuleReference(
    rule_id="BG-SKIN-REINF-PENDING",
    title="Skin Reinforcement Spacing",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending Verification in docs/DESIGN_RULES.md)",
    symbolic_formula="UNAVAILABLE",
    description="Side-face skin reinforcement distribution and spacing in deep webs.",
    execution_allowed=False,
    blocked_reason="Explicitly listed under Pending Verification in docs/DESIGN_RULES.md.",
    dependencies=(),
)

RULE_BG_BENT_ANCHOR_PENDING = RuleReference(
    rule_id="BG-BENT-ANCHOR-PENDING",
    title="Bent-Bar Standard Hook Anchorage Length",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending Verification in docs/DESIGN_RULES.md)",
    symbolic_formula="UNAVAILABLE",
    description="Development length ldh of bars in tension terminating in a standard hook.",
    execution_allowed=False,
    blocked_reason="Explicitly listed under Pending Verification in docs/DESIGN_RULES.md.",
    dependencies=(),
)

RULE_BG_TORSION_PENDING = RuleReference(
    rule_id="BG-TORSION-PENDING",
    title="Beam Torsion Design and Compliance Rules",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=None,
    printed_page=None,
    clause_or_equation="UNAVAILABLE (Pending Verification in docs/DESIGN_RULES.md)",
    symbolic_formula="UNAVAILABLE",
    description="Threshold torsion, torsional shear stress, and longitudinal/transverse torsion steel.",
    execution_allowed=False,
    blocked_reason="Explicitly listed under Pending Verification in docs/DESIGN_RULES.md.",
    dependencies=(),
)

RULE_BG_TABLE_2_11_99_PENDING = RuleReference(
    rule_id="BG-TABLE-2-11-99-PENDING",
    title="Remaining Table 2-11-99 / 9-11-2 Shear Exceptions",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=221,
    printed_page=None,
    clause_or_equation="Table 9-11-2 / OCR Table 2-11-99 (Pending Verification)",
    symbolic_formula="UNAVAILABLE",
    description="Unverified exception clauses (including one-way joists) in Table 9-11-2.",
    execution_allowed=False,
    blocked_reason=(
        "Explicitly listed under Pending Verification in docs/DESIGN_RULES.md and "
        "requires visual source verification of the applicable joist/exception clauses."
    ),
    dependencies=(),
)


RULE_BG_DETAIL_BUNDLE_001 = RuleReference(
    rule_id="BG-DETAIL-BUNDLE-001",
    title="Mabhas 9 Bundled Bars — Maximum Number of Bars per Bundle",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=461,
    printed_page=441,
    clause_or_equation="Clause 9-21-5-1 (Printed p. 441 / PDF p. 461)",
    symbolic_formula="n_bundle <= 4",
    description=(
        "The number of bars in a bar bundle (group of bars acting as one unit) "
        "is limited to four (Clause 9-21-5-1). Visually verified from the "
        "Mabhas 9 (1399, 5th ed.) source-page capture with visible footer "
        "‘۴۴۱’ (Printed p. 441; PDF p. 461; verification confirmed 2026-10-03 "
        "and re-confirmed 2026-10-05). Applicability: bar bundles acting as "
        "one unit in structural members (longitudinal bars). A single bar is "
        "not a bundle (NOT_APPLICABLE); more than four bars is a verifiable "
        "code violation (FAIL). Required typed input (never assumed): "
        "bundle_n_bars (integer >= 1)."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DETAIL_BUNDLE_002 = RuleReference(
    rule_id="BG-DETAIL-BUNDLE-002",
    title="Mabhas 9 Bundled Bars — Transverse Enclosure & Compressed-Bundle Tie Diameter",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=462,
    printed_page=442,
    clause_or_equation="Clause 9-21-5-2 (Printed p. 442 / PDF p. 462)",
    symbolic_formula="transverse enclosure required; compressed bundle -> dbt >= 12 mm",
    description=(
        "A bar bundle must be enclosed by transverse reinforcement; the "
        "transverse bars of bundles under compression must be at least 12 mm "
        "in diameter (Clause 9-21-5-2). Visually verified from the Mabhas 9 "
        "(1399, 5th ed.) source-page capture (Printed p. 442 / PDF p. 462; "
        "verification confirmed 2026-10-03 and re-confirmed 2026-10-05). "
        "Applicability: bar bundles including compressed bundles (e.g. "
        "columns, compressed beam bars). Unresolved transverse-spacing "
        "details of Clause 9-21-6 remain outside this rule (no dependency "
        "invented). Required typed inputs (never assumed): bundle_n_bars, "
        "bundle_has_transverse_enclosure, bundle_is_compressed; "
        "transverse_bar_diameter_mm required when bundle_is_compressed."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DETAIL_BUNDLE_003 = RuleReference(
    rule_id="BG-DETAIL-BUNDLE-003",
    title="Mabhas 9 Bundled Bars — Beam Bundle Bar Diameter Prohibition",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=462,
    printed_page=442,
    clause_or_equation="Clause 9-21-5-3 (Printed p. 442 / PDF p. 462)",
    symbolic_formula="beam: bundled db > 34 mm prohibited",
    description=(
        "In beams, bars with diameter larger than 34 mm are not permitted in "
        "bundles (Clause 9-21-5-3 — beam-specific). Visually verified from "
        "the Mabhas 9 (1399, 5th ed.) source-page capture (Printed p. 442 / "
        "PDF p. 462). Applicability: beams only; non-beam member classes "
        "return NOT_APPLICABLE; unknown member classes return INVALID_INPUT; "
        "a bundled beam bar above 34 mm is a verifiable violation (FAIL). "
        "Required typed inputs (never assumed): bundle_n_bars, member_class "
        "(ConcreteCoverMemberClass), bundle_bar_diameter_mm."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DETAIL_BUNDLE_004 = RuleReference(
    rule_id="BG-DETAIL-BUNDLE-004",
    title="Mabhas 9 Bundled Bars — Cutoff Point Staggering in Flexural Members",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=462,
    printed_page=442,
    clause_or_equation="Clause 9-21-5-4 (Printed p. 442 / PDF p. 462)",
    symbolic_formula="min |xi - xj| >= 40 * db between bundle bar cutoff points",
    description=(
        "Along the span of flexural members, the cutoff point of each bar of "
        "a bundle must be at least 40 bar diameters from the cutoff points "
        "of the other bars of the bundle (Clause 9-21-5-4). Visually "
        "verified from the Mabhas 9 (1399, 5th ed.) source-page capture "
        "(Printed p. 442 / PDF p. 462). Applicability: flexural members with "
        "bundled bars being curtailed along the span; when no bundle bar is "
        "cut the rule is NOT_APPLICABLE; insufficient stagger is a verifiable "
        "violation (FAIL). Required typed inputs (never assumed): "
        "bundle_n_bars, bundle_has_cutoffs; bundle_bar_diameter_mm and "
        "bundle_cutoff_positions_mm required when bundle_has_cutoffs."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DETAIL_BUNDLE_005 = RuleReference(
    rule_id="BG-DETAIL-BUNDLE-005",
    title="Mabhas 9 Bundled Bars — Bar Plane Arrangement Limit",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=462,
    printed_page=442,
    clause_or_equation="Clause 9-21-5-5 (Printed p. 442 / PDF p. 462)",
    symbolic_formula="n > 2: bars per plane <= 2, except at splice locations",
    description=(
        "In bundles with more than two bars, not all bar axes may lie in one "
        "plane, and at most two bars may lie in one plane, except at splice "
        "locations (Clause 9-21-5-5). Visually verified from the Mabhas 9 "
        "(1399, 5th ed.) source-page capture (Printed p. 442 / PDF p. 462). "
        "Applicability: bundles with more than two bars (n <= 2 is "
        "NOT_APPLICABLE); an oversized plane arrangement at a non-splice "
        "location is a verifiable violation (FAIL). Required typed inputs "
        "(never assumed): bundle_n_bars, bundle_max_bars_in_single_plane, "
        "bundle_is_splice_location."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DETAIL_BUNDLE_006 = RuleReference(
    rule_id="BG-DETAIL-BUNDLE-006",
    title="Mabhas 9 Bundled Bars — Equivalent Bar Diameter",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=462,
    printed_page=442,
    clause_or_equation="Clause 9-21-5-6 (Printed p. 442 / PDF p. 462)",
    symbolic_formula="d_eq = db * sqrt(n) for n identical bars (equal total area, coincident centroid)",
    description=(
        "For checks whose calculation is based on bar diameter — spacing "
        "limits, minimum cover, confinement coefficient of Clause 9-21-3-2-1 "
        "and coating factor of Clause 9-21-3-2-2 — a bundle is treated as "
        "one equivalent bar of equal total area whose centroid coincides "
        "with the bundle centroid (Clause 9-21-5-6); for n identical bars "
        "the equivalent diameter is db*sqrt(n). Visually verified from the "
        "Mabhas 9 (1399, 5th ed.) source-page capture (Printed p. 442 / PDF "
        "p. 462). Applicability: identical-bar bundles for spacing-limit, "
        "minimum-cover, confinement-coefficient and coating-factor "
        "calculations. Only the identical-bar form is implemented; "
        "mixed-diameter bundles remain BLOCKED (UNSUPPORTED_CONFIGURATION); "
        "development length is NOT computed via d_eq (Clause 9-21-5-7 "
        "provides its own multipliers). Required typed inputs (never "
        "assumed): bundle_n_bars, bundle_bar_diameter_mm, "
        "bundle_bars_identical."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DETAIL_BUNDLE_007 = RuleReference(
    rule_id="BG-DETAIL-BUNDLE-007",
    title="Mabhas 9 Bundled Bars — Development Length Multiplier",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=462,
    printed_page=442,
    clause_or_equation="Clause 9-21-5-7 (Printed p. 442 / PDF p. 462)",
    symbolic_formula="ld_bundle = factor * ld_single; factor: 2-bar 1.00, 3-bar 1.20, 4-bar 1.33",
    description=(
        "The development length of bars in a bundle, in tension or "
        "compression, equals the single-bar development length for a 2-bar "
        "bundle, and is 20% and 33% greater for 3-bar and 4-bar bundles "
        "respectively (Clause 9-21-5-7). Visually verified from the Mabhas 9 "
        "(1399, 5th ed.) source-page capture (Printed p. 442 / PDF p. 462). "
        "Applicability: bar bundles in tension or compression "
        "(development-length scaling only). The underlying development "
        "length of Clause 9-21-3 is NOT computed here — a missing verified "
        "single-bar development length deterministically yields BLOCKED "
        "(MISSING_SINGLE_BAR_DEVELOPMENT_LENGTH), never an invented value. "
        "Required typed inputs (never assumed): bundle_n_bars, "
        "single_bar_development_length_mm."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DETAIL_BUNDLE_008 = RuleReference(
    rule_id="BG-DETAIL-BUNDLE-008",
    title="Mabhas 9 Bundled Bars — Lap Splice Constraints & Multiplier",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=462,
    printed_page=442,
    clause_or_equation="Clause 9-21-5-8 (Printed p. 442 / PDF p. 462)",
    symbolic_formula=(
        "lap = ld_single * factor(9-21-5-7); individual laps must not overlap; "
        "bundle-to-bundle lap prohibited"
    ),
    description=(
        "The lap splice length of each bar in a bundle is computed from the "
        "single-bar development length including the Clause 9-21-5-7 bundle "
        "increase; the laps of individual bars of a bundle must not overlap "
        "along the bars; a lap splice of a whole bundle with another bundle "
        "is prohibited (Clause 9-21-5-8). Visually verified from the Mabhas "
        "9 (1399, 5th ed.) source-page capture (Printed p. 442 / PDF p. 462, "
        "text continuing onto the following page). Applicability: "
        "bar bundles being lap-spliced (bundle-specific splice constraints). "
        "The underlying lap rules of Clause 9-21-4 are NOT computed here — "
        "a missing verified single-bar development length is BLOCKED, never "
        "invented. Required typed inputs (never assumed): bundle_n_bars, "
        "single_bar_development_length_mm, bundle_is_bundle_to_bundle_lap, "
        "bundle_laps_overlap."
    ),
    execution_allowed=True,
    dependencies=(),
)


# ============================================================================
# 1b. VERIFIED PRODUCTION MABHAS 9 CODE RULES: CLAUSE 9-21-3 DEVELOPMENT
#     LENGTH (Phase 2F Stage C, promoted 2026-10-05 — visual verification of
#     the committed phase2f-source-442-472 evidence scan; see
#     docs/VERIFIED_RULES.md and matrix §4B/§4C)
# ============================================================================

RULE_BG_DEV_LENGTH_TENSION_001 = RuleReference(
    rule_id="BG-DEV-LENGTH-TENSION-001",
    title="Mabhas 9 Development Length of Deformed Bars in Tension (General Relation)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=445,
    printed_page=425,
    clause_or_equation=(
        "Clause 9-21-3-1-3..6 & 9-21-3-2-1 & Eq. (9-21-1) (Printed pp. 425-426 / "
        "PDF pp. 445-446); Eq. (9-21-2) K_tr & cap (Printed p. 426 / PDF p. 446); "
        "Table 9-21-3 factors (Printed p. 427 / PDF p. 447); reduction limits "
        "9-21-3-9 (Printed pp. 435-436 / PDF pp. 455-456)"
    ),
    symbolic_formula=(
        "l_d = (psi_t*psi_e*psi_s*psi_g / (lambda * min((c_b+K_tr)/d_b, 2.5))) * "
        "(0.9 * f_y / sqrt(min(sqrt(f'c), 8.3)**2)) * d_b, >= 300 mm; "
        "K_tr = 40*A_tr/(s*n) (K_tr = 0 always permitted); psi_t*psi_e <= 1.7"
    ),
    description=(
        "Development length of deformed bars or wires in tension, Clause "
        "9-21-3-2-1-الف: l_d = [psi_t*psi_e*psi_s*psi_g/(lambda*((c_b+K_tr)/d_b))] "
        "* (0.9*f_y/sqrt(f'c)) * d_b per Eq. (9-21-1), with c_b = min(distance "
        "from bar center to nearest concrete surface, half center-to-center bar "
        "spacing), K_tr = 40*A_tr/(s*n) per Eq. (9-21-2) (K_tr = 0 is always "
        "permitted even when transverse reinforcement is present), confinement "
        "index (c_b+K_tr)/d_b capped at 2.5, minimum l_d = 300 mm "
        "(9-21-3-2-1-ب). No resistance factor phi (9-21-3-1-4); sqrt(f'c) "
        "clamped at 8.3 MPa (9-21-3-1-5); lambda = 1.0 normal-weight / 0.75 "
        "lightweight (9-21-3-1-6). Modification factors per Table 9-21-3 "
        "(9-21-3-2-2): psi_g = 1.0 (S340/S350/S400/S420) or 1.15 (S500/S520); "
        "psi_e = 1.5 (epoxy/dual-coated with cover < 3*d_b or clear spacing "
        "< 6*d_b) / 1.2 (other epoxy/dual-coated) / 1.0 (uncoated or "
        "galvanized); psi_s = 0.8 (d_b < 20 mm) / 1.0; psi_t = 1.3 (horizontal "
        "bar with >= 300 mm fresh concrete cast below) / 1.0; psi_t*psi_e "
        "<= 1.7. Excess-reinforcement reduction (9-21-3-9) permitted by the "
        "ratio A_s,required/A_s,provided only for the listed equation cases "
        "and only when none of the 9-21-3-9-2 contexts apply; the 300 mm "
        "floor is preserved after any reduction. Visually verified 2026-10-05 "
        "from the committed phase2f-source-442-472 evidence scan "
        "(git show df8067a:phase2f-source-442-472/page-NNN.jpg). Applicability: "
        "tension development of single deformed bars/wires (not hooks/heads — "
        "see BG-DEV-LENGTH-HOOKED-001 / BG-DEV-LENGTH-HEADED-001). Required "
        "typed inputs (never assumed): steel_grade, bar_diameter_mm, "
        "yield_stress_mpa, concrete_strength_mpa, concrete_weight_class, "
        "concrete_cover_mm, clear_spacing_mm, provide_top_bar_placement, "
        "coating_class, apply_k_tr (with transverse_area_mm2, "
        "transverse_spacing_mm, developed_bar_count when True). Reduction "
        "inputs only when excess_reinforcement_reduction is requested."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LENGTH_TENSION_TABLE_001 = RuleReference(
    rule_id="BG-DEV-LENGTH-TENSION-TABLE-001",
    title="Mabhas 9 Simplified Development Length of Deformed Bars in Tension (Table 9-21-4)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=448,
    printed_page=428,
    clause_or_equation=(
        "Clause 9-21-3-2-3 & Table 9-21-4 (Printed p. 428 / PDF p. 448); "
        "Table 9-21-3 factors (Printed p. 427 / PDF p. 447); floors "
        "9-21-3-2-1-ب (Printed p. 426 / PDF p. 446)"
    ),
    symbolic_formula=(
        "l_d = psi_t*psi_e*psi_g * f_y/(D*lambda*sqrt(min(sqrt(f'c),8.3)**2)) "
        "* d_b, D = 2.1/1.7 (confined row: (clear >= d_b & min ties) or "
        "(clear >= 2*d_b & cover >= d_b), d_b<20/>=20) or 1.4/1.1 (other); "
        ">= 300 mm"
    ),
    description=(
        "Simplified development length of deformed bars or wires in tension "
        "per Clause 9-21-3-2-3 and Table 9-21-4: l_d = (psi_t*psi_e*psi_g) * "
        "f_y/(D*lambda*sqrt(f'c)) * d_b. Confined row (clear spacing or "
        "splice >= d_b with minimum code ties provided along l_d, OR clear "
        "spacing or splice >= 2*d_b with cover >= d_b): D = 2.1 (d_b < 20 mm) "
        "/ 1.7 (d_b >= 20 mm). Other cases: D = 1.4 / 1.1. In all cases the "
        "300 mm minimum of 9-21-3-2-1-ب governs. Factors per Table 9-21-3 "
        "with the same verification as BG-DEV-LENGTH-TENSION-001 "
        "(psi_t*psi_e <= 1.7; sqrt(f'c) <= 8.3 clamp; lambda weight class). "
        "Excess-reinforcement reduction per 9-21-3-9 with the 300 mm floor "
        "preserved; prohibited contexts (9-21-3-9-2) block the reduction. "
        "Visually verified 2026-10-05 (page-447/448 evidence JPGs). "
        "Applicability: tension development via the simplified table; the "
        "general relation path is BG-DEV-LENGTH-TENSION-001. Required typed "
        "inputs (never assumed): steel_grade, bar_diameter_mm, "
        "yield_stress_mpa, concrete_strength_mpa, concrete_weight_class, "
        "concrete_cover_mm, clear_spacing_mm, provide_top_bar_placement, "
        "coating_class, min_code_ties_provided_along_ld."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LENGTH_HOOKED_001 = RuleReference(
    rule_id="BG-DEV-LENGTH-HOOKED-001",
    title="Mabhas 9 Development Length of Deformed Bars with Standard Hooks in Tension",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=448,
    printed_page=428,
    clause_or_equation=(
        "Clause 9-21-3-3-1 & Eq. (9-21-3) (Printed p. 428 / PDF p. 448); "
        "Table 9-21-5 factors (Printed p. 430 / PDF p. 450); A_th definition "
        "9-21-3-3-3 (Printed p. 429 / PDF p. 449)"
    ),
    symbolic_formula=(
        "l_dh = (psi_e*psi_r*psi_o*psi_c / lambda) * (0.043 * f_y / "
        "sqrt(min(sqrt(f'c),8.3)**2)) * d_b^1.5, >= max(8*d_b, 150 mm)"
    ),
    description=(
        "Development length of deformed bars anchored with a standard hook in "
        "tension, Clause 9-21-3-3-1-الف: l_dh = [psi_e*psi_r*psi_o*psi_c/lambda] "
        "* (0.043*f_y/sqrt(f'c)) * d_b^1.5 per Eq. (9-21-3); minimum "
        "max(8*d_b, 150 mm) (3-3-1-ب). Table 9-21-5 factors (9-21-3-3-2): "
        "psi_e = 1.2 (epoxy/dual-coated) / 1.0 (uncoated/galvanized); "
        "psi_r = 1.0 (d_b <= 34 mm AND A_th >= 0.40*A_hs AND anchored-bar "
        "spacing > 6*d_b), else 1.6; psi_o = 1.0 (d_b <= 34 mm AND anchored "
        "in a column core AND side cover normal to hook plane > 65 mm or "
        "> 6*d_b), else 1.25; psi_c = f'c/105 + 0.6 (f'c < 42 MPa) / 1.0. "
        "A_th is the total area of enclosing ties/hoops per 9-21-3-3-3 "
        "(length >= 0.75*l_dh from the hook bend; tie placement zones of "
        "3-3-3-الف/ب and the cover < 65 mm enclosure of 3-3-4 are placement "
        "requirements recorded for traceability, not computed by this "
        "length evaluator). Hooks/heads never develop bars in compression "
        "(9-21-3-1-3). Excess-reinforcement reduction is NOT permitted for "
        "hooked anchorage (9-21-3-9-2-ث). Visually verified 2026-10-05 "
        "(page-448/449/450 evidence JPGs). Applicability: tension anchorage "
        "with standard hooks (anchor geometry of Table 9-21-2 out of scope "
        "here). Required typed inputs (never assumed): bar_diameter_mm, "
        "yield_stress_mpa, concrete_strength_mpa, concrete_weight_class, "
        "coating_class, a_th_mm2, a_hs_mm2, anchored_bar_clear_spacing_mm, "
        "anchored_in_column_core, side_cover_normal_to_hook_plane_mm."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LENGTH_HEADED_001 = RuleReference(
    rule_id="BG-DEV-LENGTH-HEADED-001",
    title="Mabhas 9 Development Length of Headed Deformed Bars in Tension",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=450,
    printed_page=430,
    clause_or_equation=(
        "Clause 9-21-3-4-1 (Printed p. 430-431 / PDF pp. 450-451); Eq. (9-21-4) "
        "9-21-3-4-2 (Printed p. 431 / PDF p. 451); Table 9-21-6 factors "
        "(Printed p. 432 / PDF p. 452)"
    ),
    symbolic_formula=(
        "l_dt = (psi_e*psi_c*psi_p*psi_o / lambda) * (0.032 * f_y / "
        "sqrt(min(sqrt(f'c),8.3)**2)) * d_b^1.5, >= max(8*d_b, 150 mm); "
        "limits: d_b <= 34, A_brg >= 4*A_b, normal-weight only, cover >= "
        "2*d_b, spacing >= 3*d_b"
    ),
    description=(
        "Development length of headed deformed bars in tension, Clause "
        "9-21-3-4-2-الف: l_dt = [psi_e*psi_c*psi_p*psi_o/lambda] * "
        "(0.032*f_y/sqrt(f'c)) * d_b^1.5 per Eq. (9-21-4); minimum "
        "max(8*d_b, 150 mm). Applicability limits of 9-21-3-4-1: bar "
        "diameter <= 34 mm (ب), bearing section of the head >= 4 * bar "
        "area (پ), normal-weight concrete only (ت), clear cover >= 2*d_b "
        "(ث), center-to-center spacing >= 3*d_b (ج). Table 9-21-6 factors "
        "(9-21-3-4-3): psi_e = 1.2 (epoxy/dual-coated) / 1.0 "
        "(uncoated/galvanized); psi_p = 1.0 (d_b <= 34 AND (anchored in a "
        "beam-column joint with A_tt >= 0.3*A_ts, A_tt per 9-21-3-4-4 "
        "within 8*d_b of head, OR anchorage connection with anchored-bar "
        "spacing > 6*d_b)), else 1.6; psi_o = 1.0 (anchored in a column "
        "core with side cover normal to head plane > 65 mm or > 6*d_b), "
        "else 1.25; psi_c = f'c/105 + 0.6 (f'c < 42 MPa) / 1.0. "
        "Excess-reinforcement reduction is NOT permitted for headed "
        "anchorage (9-21-3-9-2-ث); hooks/heads never develop bars in "
        "compression (9-21-3-1-3). Visually verified 2026-10-05 "
        "(page-450/451/452 evidence JPGs). Applicability: tension anchorage "
        "with headed bars meeting every 9-21-3-4-1 limit. Required typed "
        "inputs (never assumed): bar_diameter_mm, yield_stress_mpa, "
        "concrete_strength_mpa, concrete_weight_class, coating_class, "
        "head_bearing_area_mm2, concrete_cover_mm, bar_spacing_cc_mm, "
        "anchored_in_column_core, side_cover_normal_to_head_plane_mm, "
        "connection_class, a_tt_mm2/a_ts_mm2 (beam-column joints), "
        "anchored_bar_clear_spacing_mm."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_MECH_ANCHOR_001 = RuleReference(
    rule_id="BG-DEV-MECH-ANCHOR-001",
    title="Mabhas 9 Mechanical Anchorage of Deformed Bars in Tension",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=453,
    printed_page=433,
    clause_or_equation="Clause 9-21-3-5-1 (Printed p. 433 / PDF p. 453)",
    symbolic_formula=(
        "device/attachment provides f_y capability + design engineer approval "
        "+ approved test results for combined anchorage (no length equation "
        "given)"
    ),
    description=(
        "Clause 9-21-3-5-1: the use of any welded attachment or mechanical "
        "device capable of developing the yield strength f_y of the bar is "
        "permitted only with the design engineer's approval; combined "
        "anchorage (mechanical anchor plus development length between the "
        "critical section and the attachment/device) is permitted on the "
        "basis of approved test results. This evaluator enforces exactly "
        "this three-part gate: required typed inputs (never assumed) "
        "device_supplies_yield_capacity, designer_engineer_approved, and "
        "approved_test_results_present; any missing input is BLOCKED; any "
        "false input is a verifiable FAIL; all three true PASS (admissible "
        "mechanical anchorage). No anchorage length is computed — none is "
        "given by the verified clause and none is invented. Visually verified "
        "2026-10-05 (page-453 evidence JPG). Applicability: tension "
        "mechanical anchorage of deformed bars. Excess-reinforcement "
        "reduction is NOT applicable (9-21-3-9-2-ث)."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_WIRE_DEFORMED_001 = RuleReference(
    rule_id="BG-DEV-WIRE-DEFORMED-001",
    title="Mabhas 9 Development Length of Welded Deformed Wire Mesh in Tension",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=453,
    printed_page=433,
    clause_or_equation=(
        "Clause 9-21-3-6-1 & Eq. (9-21-5) (Printed p. 433 / PDF p. 453); "
        "Eq. (9-21-6-الف/ب) psi_w & 9-21-3-6-3/-4 routing (Printed p. 434 / "
        "PDF p. 454)"
    ),
    symbolic_formula=(
        "l_d = (psi_t*psi_e*psi_s*psi_w / (lambda*min((c_b+K_tr)/d_b,2.5))) * "
        "(0.90*f_y/sqrt(f'c)) * d_b, >= 200 mm; psi_w = max(min((f_y-240)/"
        "f_y,1.0), min(5*d_b/s,1.0)) with cross wire >= 50 mm in l_d, else 1.0"
    ),
    description=(
        "Development length of welded deformed-wire mesh in tension from the "
        "critical section, Clause 9-21-3-6-1-الف: l_d = [psi_t*psi_e*psi_s*"
        "psi_w/(lambda*((c_b+K_tr)/d_b))] * (0.90*f_y/sqrt(f'c)) * d_b per "
        "Eq. (9-21-5); minimum 200 mm (3-6-1-ب). Applicability: DEFORMED "
        "wires with d_b <= 16 mm; plain wire of any diameter, deformed wire "
        "> 16 mm, and galvanized mesh are routed to 9-21-3-7 (3-6-3/-4) and "
        "are NOT_APPLICABLE here. psi_t/psi_e/psi_s per 9-21-3-2-2 "
        "(psi_t*psi_e <= 1.7); for epoxy-coated welded-wire mesh psi_e MAY "
        "be taken 1.0 (explicit permission of 3-6-1). c_b and K_tr per "
        "9-21-3-2-1 (K_tr = 0 always permitted; index <= 2.5). psi_w "
        "(9-21-3-6-2): with at least one cross wire within l_d at >= 50 mm "
        "from the critical section, psi_w is the greater of (f_y-240)/f_y "
        "and 5*d_b/s, each capped at 1.0; with no cross wire in l_d or a "
        "cross wire at < 50 mm, psi_w = 1.0 (s = spacing of the anchored "
        "wires). Excess-reinforcement reduction permitted for the Eq. "
        "(9-21-5) case (9-21-3-9) with the 200 mm floor preserved. "
        "Visually verified 2026-10-05 (page-453/454 evidence JPGs). Required "
        "typed inputs (never assumed): bar_diameter_mm, yield_stress_mpa, "
        "concrete_strength_mpa, concrete_weight_class, wire_surface_class, "
        "epoxy_coated_psi_e_unit_permission (when epoxy), "
        "cross_wire_in_development, cross_wire_distance_from_critical_mm and "
        "anchored_wire_spacing_mm (when a cross wire is present), geometry "
        "cover/spacing inputs as BG-DEV-LENGTH-TENSION-001, apply_k_tr "
        "bundle of transverse inputs."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_WIRE_PLAIN_001 = RuleReference(
    rule_id="BG-DEV-WIRE-PLAIN-001",
    title="Mabhas 9 Development Length of Welded Plain Wire Mesh in Tension",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=454,
    printed_page=434,
    clause_or_equation=(
        "Clause 9-21-3-7-1 & Eq. (9-21-7) (Printed pp. 434-435 / PDF pp. "
        "454-455)"
    ),
    symbolic_formula=(
        "l_dt = (3.3 * f_y / (lambda*sqrt(f'c))) * (A_b / s); floors "
        "max(150 mm, s + 50 mm); >= 2 cross wires within l_dt"
    ),
    description=(
        "Development length of welded plain-wire mesh in tension from the "
        "critical section to the OUTERMOST cross wire, Clause 9-21-3-7-1-الف: "
        "l_dt = (3.3*f_y/(lambda*sqrt(f'c))) * (A_b/s) per Eq. (9-21-7), "
        "where s is the spacing of the anchored wires and A_b the wire "
        "cross-sectional area; minimum: the greater of 150 mm and s + 50 mm "
        "(3-7-1-ب); at least two cross wires must exist within l_dt in all "
        "cases — fewer than two is a verifiable FAIL. No psi factors apply "
        "to this equation. Excess-reinforcement reduction permitted "
        "(9-21-3-9) with both floors (150 mm and s+50 mm) preserved. "
        "Visually verified 2026-10-05 (page-454/455 evidence JPGs). "
        "Applicability: tension development of welded PLAIN wire mesh "
        "(also governs deformed wires > 16 mm and galvanized mesh per "
        "9-21-3-6-3/-4 routing). Required typed inputs (never assumed): "
        "bar_diameter_mm, anchored_wire_spacing_mm, yield_stress_mpa, "
        "concrete_strength_mpa, concrete_weight_class, "
        "cross_wires_in_development_length."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_COMPRESSION_001 = RuleReference(
    rule_id="BG-DEV-LENGTH-COMPRESSION-001",
    title="Mabhas 9 Development Length of Deformed Bars and Wires in Compression",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=455,
    printed_page=435,
    clause_or_equation="Clause 9-21-3-8-1 (Printed p. 435 / PDF p. 455)",
    symbolic_formula=(
        "l_dc = max{ (psi_r * 0.24 * f_y / (lambda*sqrt(f'c))) * d_b, "
        "0.043 * f_y * psi_r * d_b }, >= 200 mm; psi_r = 0.75 for the "
        "listed confinement classes else 1.0"
    ),
    description=(
        "Development length of deformed bars and wires in compression, "
        "Clause 9-21-3-8-1-الف: l_dc = max{ (psi_r*0.24*f_y/(lambda*"
        "sqrt(f'c)))*d_b , 0.043*f_y*psi_r*d_b }; minimum 200 mm "
        "(3-8-1-ب). psi_r = 0.75 for confinement by: a spiral (دورپیچ); a "
        "continuous circular tie with diameter > 6 mm at spacing < 100 mm; "
        "a wire tie (تنگ سیمی) with diameter > 12 mm at spacing < 100 mm "
        "[the exact Persian noun of this branch is VERIFY_PENDING per the "
        "source-verification record — the branch is deterministically "
        "BLOCKED, never executed]; or a دوریگر/دورگیر (confinement tie per "
        "Clause 9-21-6-4) at spacing < 100 mm; psi_r = 1.0 for all other "
        "cases. Hooks/heads never develop bars in compression (9-21-3-1-3). "
        "Excess-reinforcement reduction permitted (9-21-3-9) with the "
        "200 mm floor preserved; prohibited contexts (9-21-3-9-2) block the "
        "reduction. Visually verified 2026-10-05 (page-455 evidence JPG). "
        "Applicability: compression development of single deformed bars/"
        "wires. Required typed inputs (never assumed): bar_diameter_mm, "
        "yield_stress_mpa, concrete_strength_mpa, concrete_weight_class, "
        "confinement_tie_class (with confinement tie diameter/spacing where "
        "a class qualifies)."
    ),
    execution_allowed=True,
    dependencies=(),
)

# ============================================================================
# Phase 2F Stage E — Clause 9-21-4 Lap / Bearing Splices (docs/VERIFIED_RULES.md)
# Visually re-verified 2026-10-06 from phase2f-source-442-472 @ df8067a;
# footer-confirmed Printed pp. 436-441 / PDF pp. 456-461.
# ============================================================================

RULE_BG_DEV_LAP_APPLIC_001 = RuleReference(
    rule_id="BG-DEV-LAP-APPLIC-001",
    title="Mabhas 9 Bar-Splice Methods and Lap Diameter Applicability",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=456,
    printed_page=436,
    clause_or_equation=(
        "Clause 9-21-4-1-1 & 9-21-4-1-2 (Printed p. 436 / PDF p. 456); "
        "9-21-4-1-2-ب (Printed p. 437 / PDF p. 457)"
    ),
    symbolic_formula=(
        "methods in {lap, bearing, welded, mechanical}; lap permitted "
        "(tension & compression) for d_b <= 34 mm; compression lap of a "
        "<= 42 mm bar to a <= 34 mm bar"
    ),
    description=(
        "General Clause 9-21-4-1: bar splices are permitted by one of four "
        "methods (9-21-4-1-1: lap / bearing / welded / mechanical); a lap "
        "splice is permitted, in tension and compression, for bars with "
        "diameter d_b <= 34 mm (9-21-4-1-2-الف), and in compression a lap "
        "splice of a bar of maximum diameter 42 mm to a bar of diameter "
        "<= 34 mm is permitted with the length governed by 9-21-4-5-2 "
        "(9-21-4-1-2-ب). Visually re-verified 2026-10-06 (page-456/457 "
        "evidence JPGs). Applicability: all bar splices (the diameter limit "
        "is lap-specific). Required typed inputs (never assumed): "
        "splice_method, bar_stress_action (for lap), bar_diameter_mm, "
        "larger_bar_diameter_mm (optional, compression different-diameter "
        "case). Missing -> BLOCKED; malformed -> INVALID_INPUT; a lap with "
        "d_b > 34 mm in tension (or outside the compression limits) -> FAIL."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LAP_SPACING_001 = RuleReference(
    rule_id="BG-DEV-LAP-SPACING-001",
    title="Mabhas 9 Contact-Lap Transverse Centre-to-Centre Spacing",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=457,
    printed_page=437,
    clause_or_equation="Clause 9-21-4-1-4 (Printed p. 437 / PDF p. 457)",
    symbolic_formula="s_transverse <= min(lap_length / 5, 150 mm)",
    description=(
        "For a contact lap splice in flexural members, the transverse "
        "centre-to-centre spacing of the spliced bars shall not exceed one "
        "fifth of the lap length and 150 mm (Clause 9-21-4-1-4). Visually "
        "re-verified 2026-10-06 (page-457 evidence JPG). Applicability: "
        "contact lap splices in flexural members. Required typed inputs "
        "(never assumed): lap_length_mm, "
        "transverse_center_to_center_spacing_mm. Missing -> BLOCKED; "
        "malformed -> INVALID_INPUT; spacing above min(lap/5, 150 mm) -> FAIL."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LAP_TENSION_001 = RuleReference(
    rule_id="BG-DEV-LAP-TENSION-001",
    title="Mabhas 9 Tension Lap Splice Length",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=457,
    printed_page=437,
    clause_or_equation="Clause 9-21-4-2-1 (Printed p. 437 / PDF p. 457)",
    symbolic_formula=(
        "l_st = 1.3*l_d (type B); l_st = 1.0*l_d (type A) only if provided "
        ">= 2*required AND <= 1/2 of provided spliced; l_st >= 300 mm"
    ),
    description=(
        "Tension lap splice length l_st of deformed bars/wires: general "
        "(type B) l_st = 1.3*l_d; reduced (type A) l_st = 1.0*l_d only when "
        "the reinforcement provided within the lap length is at least 2x the "
        "required AND at most half of the provided reinforcement is spliced "
        "within the lap length (Clause 9-21-4-2-1); minimum l_st = 300 mm. "
        "l_d is the tension development length per 9-21-4-2-1-1 (Clause "
        "9-21-3-1) and is a caller-provided VERIFIED value — never computed "
        "here (missing l_d -> BLOCKED). The excess-reinforcement development "
        "reduction of 9-21-3-9 is NOT applied (9-21-4-1-5). Visually "
        "re-verified 2026-10-06 (page-457 evidence JPG). Applicability: "
        "tension lap splices of bars with d_b <= 34 mm (9-21-4-1-2). Required "
        "typed inputs (never assumed): development_length_mm, "
        "tension_lap_class; as_provided_over_required_ratio and "
        "fraction_of_provided_bars_spliced required for type A. Type A with "
        "unmet conditions -> FAIL."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LAP_TENSION_DIFFDIA_001 = RuleReference(
    rule_id="BG-DEV-LAP-TENSION-DIFFDIA-001",
    title="Mabhas 9 Different-Diameter Tension Lap Splice Length",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=458,
    printed_page=438,
    clause_or_equation="Clause 9-21-4-2 (different diameters) (Printed p. 438 / PDF p. 458)",
    symbolic_formula=(
        "l_s >= max(l_d for the larger bar, l_st for the smaller bar)"
    ),
    description=(
        "When a tension lap splice joins bars of different diameters, the "
        "lap length l_s shall not be less than either the development length "
        "l_d for the larger bar or the tension lap length l_st for the "
        "smaller bar (Clause 9-21-4-2). Both governing lengths are "
        "caller-provided VERIFIED values (Stage C l_d; Clause 9-21-4-2-1 "
        "l_st) — never computed here (missing -> BLOCKED). Visually "
        "re-verified 2026-10-06 (page-458 evidence JPG). Applicability: "
        "tension lap splices of different-diameter bars (d_b <= 34 mm per "
        "9-21-4-1-2, checked by BG-DEV-LAP-APPLIC-001). Required typed "
        "inputs (never assumed): development_length_larger_bar_mm, "
        "tension_lap_length_smaller_bar_mm."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LAP_COMPRESSION_001 = RuleReference(
    rule_id="BG-DEV-LAP-COMPRESSION-001",
    title="Mabhas 9 Compression Lap Splice Length",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=459,
    printed_page=439,
    clause_or_equation="Clause 9-21-4-5-1 (Printed p. 439 / PDF p. 459)",
    symbolic_formula=(
        "l_sc = 0.071*f_y*d_b (f_y <= 420 MPa); l_sc = (0.13*f_y - 24)*d_b "
        "(f_y > 420 MPa); l_sc >= 300 mm; d_b <= 34 mm"
    ),
    description=(
        "Compression lap splice length l_sc of deformed bars with diameter "
        "d_b <= 34 mm (Clause 9-21-4-5-1): l_sc = 0.071*f_y*d_b for "
        "f_y <= 420 MPa, and l_sc = (0.13*f_y - 24)*d_b for f_y > 420 MPa; "
        "minimum l_sc = 300 mm. Visually re-verified 2026-10-06 (page-459 "
        "evidence JPG). Applicability: compression lap splices of bars with "
        "d_b <= 34 mm (d_b > 34 mm -> NOT_APPLICABLE, use the "
        "different-diameter compression lap of 9-21-4-5-2 for the smaller "
        "bar). Required typed inputs (never assumed): bar_diameter_mm, "
        "yield_stress_mpa. Missing -> BLOCKED; malformed -> INVALID_INPUT."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LAP_COMPRESSION_DIFFDIA_001 = RuleReference(
    rule_id="BG-DEV-LAP-COMPRESSION-DIFFDIA-001",
    title="Mabhas 9 Different-Diameter Compression Lap Splice Length",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=460,
    printed_page=440,
    clause_or_equation="Clause 9-21-4-5-2 (Printed p. 440 / PDF p. 460)",
    symbolic_formula=(
        "l_s >= max(l_dc for the larger bar per 9-21-3-8, l_sc for the "
        "smaller bar per 9-21-4-5-1)"
    ),
    description=(
        "When a compression lap splice joins bars of different diameters, "
        "the lap length shall not be less than either the compression "
        "development length l_dc for the larger bar (per Clause 9-21-3-8) or "
        "the compression lap length l_sc for the smaller bar (per Clause "
        "9-21-4-5-1) (Clause 9-21-4-5-2). Both governing lengths are "
        "caller-provided VERIFIED values (Stage C l_dc; Clause 9-21-4-5-1 "
        "l_sc) — never computed here (missing -> BLOCKED). Visually "
        "re-verified 2026-10-06 (page-460 evidence JPG). Applicability: "
        "compression lap splices of different-diameter bars. Required typed "
        "inputs (never assumed): compression_dev_length_larger_bar_mm, "
        "compression_lap_length_smaller_bar_mm."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_SPLICE_BEARING_001 = RuleReference(
    rule_id="BG-DEV-SPLICE-BEARING-001",
    title="Mabhas 9 Bearing Splice of Compression-Only Bars",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=460,
    printed_page=440,
    clause_or_equation="Clause 9-21-4-6-1..-6-3 (Printed p. 440 / PDF p. 460)",
    symbolic_formula=(
        "compression-only bars; ends cut perpendicular; coaxial; confined "
        "member; end-face deviation <= 5 deg; axial misalignment <= 3 deg"
    ),
    description=(
        "Bearing splice of bars under compression alone (Clause 9-21-4-6): "
        "force transfer by bearing between two bars whose ends are cut "
        "perpendicular to the bar axis, the two spliced bars coaxial (e.g. "
        "via a ring) (9-21-4-6-1); permitted only in members with "
        "confinement (خاموت: tied / spiral / دورگیر) (9-21-4-6-2); the bar "
        "ends must lie on a flat surface perpendicular to the bar axis with "
        "a maximum end-face deviation of 5 degrees, and the axial "
        "misalignment of the two bars must not exceed 3 degrees (9-21-4-6-3; "
        "the 5 deg value refines an earlier 1.5 deg reading). Visually "
        "re-verified 2026-10-06 (page-460 evidence JPG). Applicability: "
        "bearing splices of compression-only bars; this rule checks "
        "geometry/applicability only and does not transfer force. Required "
        "typed inputs (never assumed): bars_compression_only, "
        "ends_cut_perpendicular, bars_coaxial, member_has_confinement, "
        "end_face_deviation_deg, axial_misalignment_deg. Missing -> BLOCKED; "
        "malformed -> INVALID_INPUT; any unmet condition -> FAIL."
    ),
    execution_allowed=True,
    dependencies=(),
)

RULE_BG_DEV_LAP_WIRE_DEFORMED_PENDING = RuleReference(
    rule_id="BG-DEV-LAP-WIRE-DEFORMED-PENDING",
    title="Welded Deformed-Wire Mesh Tension Lap Splice (PENDING)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=458,
    printed_page=438,
    clause_or_equation="Clause 9-21-4-3-1..-3-4 (Printed p. 438 / PDF p. 458)",
    symbolic_formula="UNAVAILABLE (execution blocked)",
    description=(
        "Lap splice of welded deformed-wire reinforcement mesh in tension "
        "(Clause 9-21-4-3): l_sd >= max(1.3*l_d, 200 mm) with l_d per "
        "9-21-4-2-1-الف, plus outer cross-wire overlap >= 50 mm and all "
        "wires deformed with d <= 20 mm; unmet conditions route to 9-21-4-2 "
        "or 9-21-4-4, and galvanized welded deformed wire routes to 9-21-4-4."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Execution BLOCKED: Clause 9-21-4-3 depends on National Building "
        "Regulations Chapter 9-4 welded-wire steel specifications (incl. "
        "9-4-8), whose pages are out of the verified window (VERIFY_PENDING), "
        "and its branch conditions reference the plain-wire clause 9-21-4-4 "
        "(unresolved 9-21-4-4-1-ب disjunct). No formula/number is executed."
    ),
    dependencies=(),
)

RULE_BG_DEV_LAP_WIRE_PLAIN_PENDING = RuleReference(
    rule_id="BG-DEV-LAP-WIRE-PLAIN-PENDING",
    title="Welded Plain-Wire Mesh Tension Lap Splice (PENDING)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=459,
    printed_page=439,
    clause_or_equation="Clause 9-21-4-4-1 (Printed p. 439 / PDF p. 459)",
    symbolic_formula="UNAVAILABLE (execution blocked)",
    description=(
        "Lap splice of welded plain-wire reinforcement mesh in tension "
        "(Clause 9-21-4-4): l_s >= max(1.5*l_d per 9-21-3-7-1-الف; "
        "cross-wire spacing + 50 mm, و یا 150 mm). The 9-21-4-4-1-ب branch "
        "carries the unresolved «و یا» disjunct and is recorded verbatim but "
        "NOT interpreted and NOT executed."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Execution BLOCKED: the 9-21-4-4-1-ب «و یا» disjunct "
        "(«فاصله‌ی بین سیم‌های عمود بر امتداد وصله به علاوه‌ی ۵۰ میلی‌متر، "
        "و یا ۱۵۰ میلی‌متر») leaves the governing combination undetermined "
        "(VERIFY_PENDING; recorded verbatim in the source-verification matrix "
        "§4D.3), and the clause depends on Chapter 9-4 welded-wire steel "
        "specifications (out of window). No interpretation or execution."
    ),
    dependencies=(),
)

RULE_BG_DEV_SPLICE_WELDED_MECH_PENDING = RuleReference(
    rule_id="BG-DEV-SPLICE-WELDED-MECH-PENDING",
    title="Welded and Mechanical Bar Splices (PENDING)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=460,
    printed_page=440,
    clause_or_equation=(
        "Clause 9-21-4-7-1..-7-8 (Printed pp. 440-441 / PDF pp. 460-461)"
    ),
    symbolic_formula="UNAVAILABLE (execution blocked)",
    description=(
        "Welded and mechanical splices of deformed bars in tension and "
        "compression (Clause 9-21-4-7): welded splices mainly for "
        "d_b >= 20 mm (9-21-4-7-1/-2); welding must satisfy National "
        "Building Regulations Chapter 10 (9-21-4-7-3); mechanical splices "
        "transfer force by bearing/friction/coupler and develop 1.25*f_y "
        "(9-21-4-7-4..-6); adjacent welded/mechanical splices in tension "
        "members staggered >= 750 mm (9-21-4-7-7/-8)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Execution BLOCKED: Clause 9-21-4-7-3 requires welding to satisfy "
        "National Building Regulations Chapter 10, whose pages are out of "
        "the verified window (VERIFY_PENDING). (Stage H.21 correction: the "
        "previously recorded second reason - that the mechanical-splice "
        "strength-transfer coefficient glyph was not independently "
        "re-confirmed - was STALE and is removed; the Clause 9-21-4-7-6 "
        "coefficient was re-read from the page image and is the document's "
        "1.25 notation. This documentation correction changes no status, no "
        "count and no execution behaviour.) No formula/number is executed."
    ),
    dependencies=(),
)


# ============================================================================
# Phase 2F Stage G — Clause 9-21-6 Transverse Reinforcement (promoted)
# Values visually re-verified 2026-10-06 from the committed evidence scan
# phase2f-source-442-472 @ df8067a (footer-confirmed Printed pp. 443-450 /
# PDF pp. 463-470). Only fully-verified clauses without unresolved dependency
# are execution_allowed=True; every ambiguity/dependency stays BLOCKED.
# ============================================================================

RULE_BG_TRANS_TIE_SHEAR_EXTENT_001 = RuleReference(
    rule_id="BG-TRANS-TIE-SHEAR-EXTENT-001",
    title="Mabhas 9 Confining Tie Extent When Used as Shear Reinforcement",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=463,
    printed_page=443,
    clause_or_equation="Clause 9-21-6-1-1 (Printed p. 443 / PDF p. 463)",
    symbolic_formula=(
        "shear-reinforcement tie extent from compression face >= effective depth d"
    ),
    description=(
        "Clause 9-21-6-1-1: confining ties extend, as far as bar-cover limits "
        "allow, toward the tension and compression faces and are anchored at "
        "both ends; where a tie is used as shear reinforcement it must extend "
        "to the effective depth d measured from the compression face. The "
        "evaluated requirement is the shear-reinforcement extent >= d. The "
        "provided tie extent and the effective depth d are REQUIRED typed "
        "inputs (never assumed); a tie not used as shear reinforcement is "
        "NOT_APPLICABLE for this d-extent check. Visually re-verified "
        "2026-10-06 (page-463 evidence JPG; the earlier Stage F note of "
        "'50% of d' was a misreading corrected here to the full effective "
        "depth d)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_CLOSED_TIE_LAP_001 = RuleReference(
    rule_id="BG-TRANS-CLOSED-TIE-LAP-001",
    title="Mabhas 9 Closed-Tie Two-Piece U-Leg Lap",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=466,
    printed_page=446,
    clause_or_equation=(
        "Clause 9-21-6-1-8 (Printed pp. 445-446 / PDF pp. 465-466)"
    ),
    symbolic_formula=(
        "U-tie leg lap >= anchorage_length/3; a full-depth leg lap is "
        "sufficient when total depth >= 450 mm AND force_per_leg "
        "(= f_y * tie_area) < 40 kN"
    ),
    description=(
        "Clause 9-21-6-1-8: except where a tie is for torsion/integrity, a "
        "closed tie may be built from two U-ties; the U-tie leg lap must be "
        "at least one third of the anchorage length. In members with total "
        "depth >= 450 mm and force per leg (f_y times tie cross-sectional "
        "area) < 40 kN, a leg lap continuing across the full member depth is "
        "sufficient. The anchorage length is a caller-provided verified value "
        "(never computed here; missing -> BLOCKED). Total depth, force per "
        "leg, and the provided leg lap are REQUIRED typed inputs. Visually "
        "re-verified 2026-10-06 (page-466 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_TIE_SPACING_001 = RuleReference(
    rule_id="BG-TRANS-TIE-SPACING-001",
    title="Mabhas 9 Tie Spacing Limits",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=466,
    printed_page=446,
    clause_or_equation="Clause 9-21-6-2-1 (Printed p. 446 / PDF p. 466)",
    symbolic_formula=(
        "clear spacing >= (4/3)*d_agg; centre-to-centre spacing <= "
        "min(16*db_longitudinal, 48*db_transverse, smallest_member_dimension)"
    ),
    description=(
        "Clause 9-21-6-2-1 tie spacing: (الف) clear spacing at least 1.33 "
        "times the largest nominal aggregate size; (ب) centre-to-centre "
        "tie spacing not greater than the least of 16 times the longitudinal "
        "bar diameter, 48 times the transverse (tie) bar diameter, and the "
        "smallest member dimension. Provided clear spacing, provided "
        "centre-to-centre spacing, aggregate size, both bar diameters, and "
        "the smallest member dimension are REQUIRED typed inputs (never "
        "assumed). PASS only when both limits are satisfied; a violated "
        "limit -> FAIL. Visually re-verified 2026-10-06 (page-466 evidence "
        "JPG; OCR misread 16x/48x as 6x/8x). The (الف) aggregate factor was "
        "re-read from the primary page image on 2026-10-21: the clause prints "
        "«فاصله‌ی آزاد حداقل ۱/۳۳ برابر حداکثر قطر اسمی سنگ دانه», and «۱/۳۳» "
        "is the Persian DECIMAL notation for 1.33 (the explicit multiplier word "
        "«برابر» = 'times' follows it), NOT 'one third'. It is the identical "
        "token, with the identical multiplier word and the identical aggregate "
        "quantity, that Clause 9-21-2-1-1(پ) prints and that this repository "
        "already implements as (4/3)*d_agg "
        "(BG-DETAIL-LONG-SPACING-001). The implemented factor 4/3 = 1.3333... is "
        ">= the printed 1.33, so the limit is never less restrictive than the "
        "printed value. Evidence: phase2f-source-442-472/p466-full-14x.png, "
        "p466-clause-2-3-12x.png, p466-clause-2-3-14x-cropped.png. "
        "See docs/ENGINEERING_TRANSVERSE_CLEAR_SPACING_FACTOR_AUDIT_2026-10-21.md."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001 = RuleReference(
    rule_id="BG-TRANS-SEISMIC-TIE-SPACING-HIGH-001",
    title="Seismic Tie Spacing — High-Ductility (Special) Beams",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=383,
    printed_page=363,
    clause_or_equation="Clause 9-20-6-2-3-2-ب (Printed p. 363 / PDF p. 383)",
    symbolic_formula=(
        "s_cc_max = min(h/4, 6*d_b_long (f_y<=420 MPa), "
        "5*d_b_long (f_y=520 MPa, not bundled), 150 mm); "
        "s_cc_provided <= s_cc_max -> PASS"
    ),
    description=(
        "Clause 9-20-6-2-3-2-ب tie spacing for high-ductility (special) beams: "
        "centre-to-centre tie spacing must not exceed the least of one-quarter "
        "the effective section height (source wording: یک چهارم ارتفاع موثر مقطع), "
        "six times the smallest longitudinal bar diameter "
        "d_b for steels with f_y <= 420 MPa, five times d_b for steels with "
        "f_y = 520 MPa (excluding bundled longitudinal bars) and 150 mm. "
        "The section height h_mm, the smallest longitudinal bar diameter, "
        "the longitudinal yield strength f_y_mpa, the is_bundled flag, and "
        "the provided centre-to-centre spacing are REQUIRED typed inputs "
        "(never assumed). Steel grades between 420 and 520 MPa are outside "
        "both verified yield-stress branches and deterministically BLOCKED "
        "(never interpolated). "
        "BLOCKED PENDING DEFINITION (VERIFY_PENDING; execution_allowed=False): the "
        "first limit term is the source's effective section height (یک چهارم ارتفاع "
        "موثر مقطع). Mabhas 9's own symbols/definitions section (9-2-2 علائم "
        "اختصاری, PDF pp. 36-37 / printed folios 16-17) defines h as 'ضخامت، ارتفاع "
        "یا عمق کلی یک عضو' (overall member thickness/height/depth) and defines "
        "every effective section dimension as an effective DEPTH (عمق موثر — e.g. d "
        "in the shear chapter), but contains NO entry for 'ارتفاع موثر مقطع'. The "
        "governing source therefore neither defines this quantity nor selects between "
        "h, d and any other measure, so the implemented h/4 term cannot be represented "
        "as verified. The rule is fail-closed until the term is defined by the source; "
        "the record and the engine arithmetic are retained unchanged for re-verification. "
        "Visually verified from the committed Mabhas 9, "
        "1399 5th ed. evidence scan phase2f-source-442-472 (footer-confirmed "
        "Printed p. 363 / PDF p. 383, OCR page-383) @ df8067a, re-read 2026-10-09; "
        "definitional re-check 2026-10-18."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Clause 9-20-6-2-3-2-ب limits the tie spacing to one-quarter of the source's "
        "'effective section height' (ارتفاع موثر مقطع). Mabhas 9 does not define that "
        "quantity: its symbols/definitions section (9-2-2 علائم اختصاری, PDF pp. 36-37 "
        "/ printed folios 16-17) defines h as the overall member height "
        "('ضخامت، ارتفاع یا عمق کلی یک عضو') and defines all effective section "
        "dimensions as effective depths (عمق موثر, e.g. d), with no 'ارتفاع موثر مقطع' "
        "entry anywhere in the code. The requirement's quantity is therefore undefined "
        "and cannot be mapped to section_height_mm without guessing. The implemented "
        "h/4 term is the more permissive of the plausible readings (h/4 > d/4 if the "
        "term means effective depth), so executing it as verified could under-reinforce. "
        "UNVERIFIED_RULE_BLOCKED until the source defines the term."
    ),
    dependencies=(),
)

RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001 = RuleReference(
    rule_id="BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001",
    title="Seismic Tie Spacing — Medium-Ductility Beams",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=373,
    printed_page=353,
    clause_or_equation="Clause 9-20-5-2-3-2 (Printed p. 353 / PDF p. 373)",
    symbolic_formula=(
        "s_cc_max = min(h/4, 8*d_b_long, 24*d_tie, 300 mm); "
        "tie_dia >= 8 mm; s_cc_provided <= s_cc_max -> PASS"
    ),
    description=(
        "Clause 9-20-5-2-3-2 tie spacing and diameter for medium-ductility seismic "
        "beams: (الف) tie diameter must not be less than 8 mm; (ب) centre-to-centre "
        "tie spacing must not exceed the least of one-quarter the effective section "
        "height (source wording: یک چهارم ارتفاع موثر مقطع), eight times the smallest "
        "longitudinal bar diameter d_b, twenty-four times the tie diameter d_tie, and "
        "300 mm. The section height h_mm, the smallest longitudinal bar diameter d_b, "
        "the tie diameter d_tie, and the provided centre-to-centre spacing are "
        "REQUIRED typed inputs (never assumed). This rule applies ONLY when the beam "
        "is in a medium-ductility moment frame; it is not applicable to ordinary or "
        "high-ductility (special) frames. "
        "BLOCKED PENDING DEFINITION (VERIFY_PENDING; execution_allowed=False): the "
        "first limit term is the source's effective section height (یک چهارم ارتفاع "
        "موثر مقطع). Mabhas 9's own symbols/definitions section (9-2-2 علائم "
        "اختصاری, PDF pp. 36-37 / printed folios 16-17) defines h as 'ضخامت، ارتفاع "
        "یا عمق کلی یک عضو' (overall member thickness/height/depth) and defines "
        "every effective section dimension as an effective DEPTH (عمق موثر — e.g. d "
        "in the shear chapter), but contains NO entry for 'ارتفاع موثر مقطع'. The "
        "governing source therefore neither defines this quantity nor selects between "
        "h, d and any other measure, so the implemented h/4 term cannot be represented "
        "as verified. The rule is fail-closed until the term is defined by the source; "
        "the record and the engine arithmetic are retained unchanged for re-verification. "
        "Clause identity and the 300 mm limit were pixel-re-verified 2026-10-18 "
        "against the primary scan (PDF p. 373 / printed folio 353): the clause token "
        "reads 9-20-5-2-3-2 (not 9-20-5-3) and the limit reads 300 (the OCR's 200 is "
        "the document's systematic Arabic-indic 3 -> 2 misread). The 9-20-5-2-3-2 "
        "clause identifier and the 300 mm limit remain source-confirmed; only the "
        "effective-height term keeps the rule non-executable. "
        "Originally visually verified from the committed Mabhas 9, 1399 5th ed. "
        "evidence scan phase2f-source-442-472 (footer-confirmed Printed p. 353, "
        "OCR page-373) @ df8067a, re-read 2026-10-09."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Clause 9-20-5-2-3-2-ب limits the tie spacing to one-quarter of the source's "
        "'effective section height' (ارتفاع موثر مقطع). Mabhas 9 does not define that "
        "quantity: its symbols/definitions section (9-2-2 علائم اختصاری, PDF pp. 36-37 "
        "/ printed folios 16-17) defines h as the overall member height "
        "('ضخامت، ارتفاع یا عمق کلی یک عضو') and defines all effective section "
        "dimensions as effective depths (عمق موثر, e.g. d), with no 'ارتفاع موثر مقطع' "
        "entry anywhere in the code. The 300 mm limit, the 8*d_b and 24*d_tie terms and "
        "the 8 mm minimum tie diameter are source-confirmed (clause identity "
        "9-20-5-2-3-2 pixel-re-verified 2026-10-18), but the effective-height term is "
        "undefined and cannot be mapped to section_height_mm without guessing. The "
        "implemented h/4 term is the more permissive of the plausible readings "
        "(h/4 > d/4 if the term means effective depth), so executing it as verified "
        "could under-reinforce. UNVERIFIED_RULE_BLOCKED until the source defines the term."
    ),
    dependencies=(),
)

RULE_BG_TRANS_TIE_DIA_001 = RuleReference(
    rule_id="BG-TRANS-TIE-DIA-001",
    title="Mabhas 9 Minimum Tie Diameter",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=466,
    printed_page=446,
    clause_or_equation="Clause 9-21-6-2-2 (Printed p. 446 / PDF p. 466)",
    symbolic_formula=(
        "tie_dia >= 10 mm if db_longitudinal <= 32 mm; tie_dia >= 12 mm if "
        "db_longitudinal >= 34 mm or bundled; 32 < db_longitudinal < 34 mm "
        "(non-bundled) -> BLOCKED (no verified branch)"
    ),
    description=(
        "Clause 9-21-6-2-2 minimum tie diameter: (الف) 10 mm for longitudinal "
        "bars up to 32 mm; (ب) 12 mm for longitudinal bars of 34 mm and "
        "larger, or longitudinal bar bundles. A non-bundled longitudinal bar "
        "with 32 < d_b < 34 mm (e.g. 33 mm) falls in neither verified branch "
        "and is deterministically BLOCKED (never interpolated). The "
        "longitudinal bar diameter, the bundled flag, and the provided tie "
        "diameter are REQUIRED typed inputs. This clause is distinct from "
        "the already-executable beam rule BG-DETAIL-TRANS-DIA-001 (Clause "
        "9-11-6-5-11, 32/36 mm boundary). Visually re-verified 2026-10-06 "
        "(page-466 evidence JPG; OCR misread 34 mm as 24 mm)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_RECT_TIE_001 = RuleReference(
    rule_id="BG-TRANS-RECT-TIE-001",
    title="Mabhas 9 Rectangular-Tie Unrestrained Longitudinal Bar Spacing",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=467,
    printed_page=447,
    clause_or_equation="Clause 9-21-6-2-4-ب (Printed p. 447 / PDF p. 467)",
    symbolic_formula=(
        "clear spacing of a laterally-unrestrained longitudinal bar <= 150 mm "
        "from the nearest restrained longitudinal bar"
    ),
    description=(
        "Clause 9-21-6-2-4-ب: within the rectangular-tie requirements, a "
        "longitudinal bar without lateral (tie-bend) restraint must not have "
        "clear spacing greater than 150 mm from a restrained longitudinal "
        "bar. The evaluated requirement is this 150 mm limit; the provided "
        "clear spacing to the nearest restrained longitudinal bar is a "
        "REQUIRED typed input. The other sub-parts of 9-21-6-2-4 (الف 135 "
        "deg bend restraint, پ standard-hook anchorage, ت headed-bar "
        "prohibition) are positional/hook requirements verified by "
        "inspection and are NOT computed by this rule. Visually re-verified "
        "2026-10-06 (page-467 evidence JPG; the earlier Stage F note named a "
        "'tie bar' as the subject — corrected here to the longitudinal bar "
        "printed in the source)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_CIRC_TIE_001 = RuleReference(
    rule_id="BG-TRANS-CIRC-TIE-001",
    title="Mabhas 9 Circular-Tie End Overlap",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=467,
    printed_page=447,
    clause_or_equation="Clause 9-21-6-2-5-الف (Printed p. 447 / PDF p. 467)",
    symbolic_formula="circular tie end overlap >= 150 mm",
    description=(
        "Clause 9-21-6-2-5-الف: where longitudinal bars have a circular "
        "arrangement, at each circular-tie end the bars must overlap by at "
        "least 150 mm. The provided end overlap is a REQUIRED typed input. "
        "The other sub-parts of 9-21-6-2-5 (ب standard-hook ends, پ "
        "non-coincident successive overlaps on opposite faces) are "
        "positional/hook requirements verified by inspection and are NOT "
        "computed by this rule. Visually re-verified 2026-10-06 (page-467 "
        "evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_SPIRAL_SPACING_001 = RuleReference(
    rule_id="BG-TRANS-SPIRAL-SPACING-001",
    title="Mabhas 9 Spiral Clear Spacing and Pitch Limits",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=468,
    printed_page=448,
    clause_or_equation="Clause 9-21-6-3-1 (Printed p. 448 / PDF p. 468)",
    symbolic_formula=(
        "clear spacing >= max((4/3)*d_agg, 25 mm); pitch <= 75 mm"
    ),
    description=(
        "Clause 9-21-6-3-1 spiral spacing: (الف) clear spacing at least the "
        "greater of 1.33 times the largest aggregate size and 25 mm; (ب) "
        "pitch at most 75 mm. Provided clear spacing, provided pitch, and "
        "aggregate size are REQUIRED typed inputs. PASS only when both "
        "limits are satisfied; a violated limit -> FAIL. Visually "
        "re-verified 2026-10-06 (page-468 evidence JPG). The (الف) aggregate "
        "factor was re-read from the primary page image on 2026-10-21: the "
        "clause prints «حداقل ۱/۳۳ برابر اندازه‌ی بزرگ‌ترین سنگ‌دانه و ۲۵ "
        "میلی‌متر», and «۱/۳۳» is the Persian DECIMAL notation for 1.33 (the "
        "explicit multiplier word «برابر» = 'times' follows it), NOT 'one "
        "third'. The companion '25 mm' term is the same term Clause "
        "9-21-2-1-1(الف) pairs with the (4/3)*d_agg aggregate term, and this "
        "clause explicitly cross-references those longitudinal clear-spacing "
        "clauses. The implemented factor 4/3 = 1.3333... is >= the printed "
        "1.33, so the limit is never less restrictive than the printed value. "
        "Evidence: phase2f-source-442-472/h12-p468-full-6x.png. "
        "See docs/ENGINEERING_TRANSVERSE_CLEAR_SPACING_FACTOR_AUDIT_2026-10-21.md."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_SPIRAL_DIA_001 = RuleReference(
    rule_id="BG-TRANS-SPIRAL-DIA-001",
    title="Mabhas 9 Minimum Spiral Diameter (Cast-in-Place)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=468,
    printed_page=448,
    clause_or_equation="Clause 9-21-6-3-2 (Printed p. 448 / PDF p. 468)",
    symbolic_formula="spiral wire/bar diameter >= 10 mm (cast-in-place)",
    description=(
        "Clause 9-21-6-3-2: the diameter of the spiral wire or bar for "
        "cast-in-place concrete must be at least 10 mm. The provided spiral "
        "diameter is a REQUIRED typed input. Visually re-verified 2026-10-06 "
        "(page-468 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_SPIRAL_RATIO_001 = RuleReference(
    rule_id="BG-TRANS-SPIRAL-RATIO-001",
    title="Mabhas 9 Spiral Volumetric Reinforcement Ratio (Eq. 9-21-8)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=468,
    printed_page=448,
    clause_or_equation=(
        "Clause 9-21-6-3-3 & Eq. (9-21-8) (Printed p. 448 / PDF p. 468)"
    ),
    symbolic_formula=(
        "rho_s >= 0.45*(A_g/A_ch - 1)*f'c/f_y_tau; f_y_tau <= 700 MPa"
    ),
    description=(
        "Clause 9-21-6-3-3 for transverse reinforcement in deep foundations "
        "(Eq. 9-21-8): the spiral volumetric ratio rho_s must satisfy "
        "rho_s >= 0.45*(A_g/A_ch - 1)*f'c/f_y_tau, and the spiral yield "
        "stress f_y_tau must not be taken greater than 700 MPa. Gross area "
        "A_g, core area A_ch, concrete strength f'c, spiral yield stress "
        "f_y_tau, and provided rho_s are REQUIRED typed inputs (never "
        "assumed). f_y_tau > 700 MPa -> FAIL (not permitted for this "
        "equation per 9-21-6-3-3). Visually re-verified 2026-10-06 "
        "(page-468 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_SPIRAL_ANCHOR_001 = RuleReference(
    rule_id="BG-TRANS-SPIRAL-ANCHOR-001",
    title="Mabhas 9 Spiral End Anchorage (Extra Turns)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=468,
    printed_page=448,
    clause_or_equation="Clause 9-21-6-3-4 (Printed p. 448 / PDF p. 468)",
    symbolic_formula="spiral anchorage = 1.5 extra turns at each end",
    description=(
        "Clause 9-21-6-3-4: spiral anchorage at each end is provided by "
        "winding one and a half extra turns of the spiral. The provided "
        "number of extra turns at each end is a REQUIRED typed input; it "
        "must be at least 1.5. Visually re-verified 2026-10-06 (page-468 "
        "evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_SPIRAL_LAP_001 = RuleReference(
    rule_id="BG-TRANS-SPIRAL-LAP-001",
    title="Mabhas 9 Spiral Lap Splice Length (Table 9-21-7)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=469,
    printed_page=449,
    clause_or_equation=(
        "Clause 9-21-6-3-6 & Table 9-21-7 (Printed p. 449 / PDF p. 469)"
    ),
    symbolic_formula=(
        "lap = max(k*d_b, 300 mm); k = 48 or 72 per Table 9-21-7 "
        "(bar/wire type, coating, end condition)"
    ),
    description=(
        "Clause 9-21-6-3-6 and Table 9-21-7: the spiral lap splice length is "
        "determined from Table 9-21-7 and in any case must not be less than "
        "300 mm. Table 9-21-7 (verified verbatim): deformed bar, uncoated or "
        "galvanized, hook not needed -> 48*d_b; deformed bar, epoxy or "
        "dual-coated, hook not needed -> 72*d_b; deformed bar, epoxy or "
        "dual-coated, standard transverse hook -> 48*d_b; deformed wire, "
        "uncoated, hook not needed -> 48*d_b; deformed wire, epoxy, hook not "
        "needed -> 72*d_b; deformed wire, epoxy, standard transverse hook -> "
        "48*d_b; plain bar, uncoated or galvanized, hook not needed -> "
        "72*d_b; plain bar, uncoated or galvanized, standard transverse hook "
        "-> 48*d_b; plain wire, uncoated, hook not needed -> 72*d_b; plain "
        "wire, uncoated, standard transverse hook -> 48*d_b. Any (type, "
        "coating, end-condition) combination not printed in the table is "
        "deterministically BLOCKED (no interpretation). Splice bar type, "
        "coating class, end condition, and bar diameter are REQUIRED typed "
        "inputs. Visually re-verified 2026-10-06 (page-469 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_SEISMIC_HOOK_001 = RuleReference(
    rule_id="BG-TRANS-SEISMIC-HOOK-001",
    title="Mabhas 9 Seismic Hook Geometry",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=442,
    printed_page=422,
    clause_or_equation="Clause 9-21-2-2-4 (Printed p. 422 / PDF p. 442)",
    symbolic_formula=(
        "seismic hook: bend >= 135 deg (>= 90 deg for circular دورگیر); "
        "straight extension >= 6*d_b OR >= 75 mm"
    ),
    description=(
        "Clause 9-21-2-2-4: a seismic hook (قلاب لرزه‌ای) has a bend of at "
        "least 135 degrees and a straight extension after the bend of at "
        "least 6*d_b or 75 mm; in circular دورگیر (دورگیرهای دایروی) the bend "
        "may be at least 90 degrees. The geometry is stated inline; the "
        "terminological phrase 'مطابق تعریف فصل ۹-۲۰' is NOT a dependency on "
        "Chapter 9-20 and Chapter 9-20 is never imported. circular_dorgir, "
        "bend angle, straight extension, and bar diameter d_b are REQUIRED "
        "typed inputs (never assumed). This is the geometry anchor for the "
        "Clause 9-21-6-4 دورگیر and Clause 9-21-6-2-7-الف seismic-hook rules. "
        "Visually re-verified 2026-10-06 (page-442 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_DORGIR_001 = RuleReference(
    rule_id="BG-TRANS-DORGIR-001",
    title="Mabhas 9 Confinement Tie دورگیر (Closed / Continuous / Multi-Part)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=470,
    printed_page=450,
    clause_or_equation=(
        "Clauses 9-21-6-4-1, 9-21-6-4-2 & 9-21-6-4-3 (Printed p. 450 / PDF "
        "p. 470)"
    ),
    symbolic_formula=(
        "دorgir = closed ties OR wound continuous; multi-part -> each component "
        "seismic hook (9-21-2-2-4) at both ends enclosing a longitudinal bar; "
        "interconnected headed bars prohibited"
    ),
    description=(
        "Clause 9-21-6-4-1: دورگیر shall consist of closed ties or be wound "
        "continuously. Clause 9-21-6-4-2: دورگیر may be made of several parts, "
        "each anchored at both ends by a seismic hook per Clause 9-21-2-2-4. "
        "Clause 9-21-6-4-3: each part shall, by a seismic hook at both ends "
        "per Clause 9-21-2-2-4, engage one longitudinal bar; "
        "interconnected headed bars "
        "(میلگردهای سَر دار متصل به هم) are not permitted as دورگیر. The "
        "component hook geometry is delegated to BG-TRANS-SEISMIC-HOOK-001 "
        "(Clause 9-21-2-2-4). Construction class, headed-bar use, and (for "
        "multi-part) the per-component hook geometry and longitudinal-bar "
        "enclosure are REQUIRED typed inputs (never assumed). Visually "
        "re-verified 2026-10-06 (page-470 evidence JPG). (Stage H.7 metadata "
        "correction M3: the clause citation now includes 9-21-6-4-3, which "
        "carries the per-component hook-engagement and interconnected-headed-"
        "bar prohibition this rule implements; behaviour is unchanged.)"
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-TRANS-SEISMIC-HOOK-001",),
)

RULE_BG_TRANS_TWO_PIECE_TIE_001 = RuleReference(
    rule_id="BG-TRANS-TWO-PIECE-TIE-001",
    title="Mabhas 9 Two-Piece Torsion / Integrity Tie",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=465,
    printed_page=445,
    clause_or_equation="Clause 9-21-6-1-7 (Printed p. 445 / PDF p. 465)",
    symbolic_formula=(
        "two-piece tie: U-tie with 135-degree bends + member with 90-degree "
        "bend adjacent to the non-spalling member face"
    ),
    description=(
        "Clause 9-21-6-1-7: a tie for torsion/cracking may be made of two "
        "parts — a U-shaped tie with 135-degree bends, and a member (سنگراقی) "
        "whose 90-degree bend shall be adjacent to the member face where the "
        "concrete is not susceptible to deterioration from flange/slab "
        "confinement. Only these requirements are represented; no bend "
        "diameter, embedment length, or other geometry is invented. U-tie bend "
        "angle, second-member bend angle, and the non-spalling-face placement "
        "are REQUIRED typed inputs (never assumed). Visually re-verified "
        "2026-10-06 (page-465 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_TORSION_TIE_135HOOK_001 = RuleReference(
    rule_id="BG-TRANS-TORSION-TIE-135HOOK-001",
    title="Mabhas 9 Torsion / Integrity Tie 135-Degree Hook (Clause 9-21-6-1-6-الف)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=464,
    printed_page=444,
    clause_or_equation="Clause 9-21-6-1-6-الف (Printed p. 444 / PDF p. 464)",
    symbolic_formula=(
        "both tie ends terminate with a 135-degree hook around the "
        "longitudinal bar"
    ),
    description=(
        "Clause 9-21-6-1-6(الف): both ends of the tie shall be terminated with "
        "a 135-degree hook around the longitudinal bar. Only the deterministic "
        "(الف) branch is implemented here; this rule's scope is unchanged. The "
        "(ب) branch delegates to Clauses 9-21-6-1-3-الف/-ب OR Clause "
        "9-21-6-1-4: the 9-21-6-1-4 route is now executable (promoted in "
        "Stage H.7 to BG-TRANS-TORSION-TIE-WIRE-ROUTE-001, which delegates "
        "the U-tie geometry to BG-TRANS-WIRE-TIE-UTIE-001) while the "
        "9-21-6-1-3 route stays BLOCKED (fy/d_b boundary gap; kept under "
        "BG-TRANS-TORSION-TIE-PENDING), so the (ب) clause as a whole is NOT "
        "executed and is not claimed executable. (Stage H.7 metadata "
        "correction M2: the earlier wording said both 9-21-6-1-3 and "
        "9-21-6-1-4 were 'still-blocked'; 9-21-6-1-4 is no longer blocked.) "
        "Tie-end hook bend angle and longitudinal-bar engagement are REQUIRED "
        "typed inputs (never assumed). Visually re-verified 2026-10-06 "
        "(page-464 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_TORSION_TIE_SEISMIC_HOOK_001 = RuleReference(
    rule_id="BG-TRANS-TORSION-TIE-SEISMIC-HOOK-001",
    title="Mabhas 9 Torsion Tie Seismic-Hook Branch (Clause 9-21-6-2-7-الف)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=467,
    printed_page=447,
    clause_or_equation=(
        "Clause 9-21-6-2-7-الف seismic-hook option (Printed p. 447 / PDF p. 467); "
        "hook geometry per Clause 9-21-2-2-4 (PDF p. 442)"
    ),
    symbolic_formula=(
        "both torsion-tie ends terminate with a seismic hook (9-21-2-2-4) "
        "around the longitudinal bar; bend end anchored in core concrete"
    ),
    description=(
        "Clause 9-21-6-2-7(الف): both ends of a torsion tie shall be terminated "
        "with a seismic hook around the longitudinal bar, with the bend end "
        "anchored in the core concrete. Only the seismic-hook option is "
        "implemented; the standard 135-degree hook option is implemented "
        "separately as BG-TRANS-TORSION-TIE-STANDARD-HOOK-001 (geometry per "
        "Clause 9-21-2-2-2 / Table 9-21-2, PDF pp. 442-443) and the (ب) branch "
        "routes through the still-blocked Clause 9-21-6-1-3 — neither is "
        "executed here (kept under the blocked BG-TRANS-TORSION-TIE-PENDING "
        "sentinel). The seismic-hook geometry is "
        "delegated to BG-TRANS-SEISMIC-HOOK-001 (Clause 9-21-2-2-4). Seismic-"
        "hook geometry, longitudinal-bar engagement, and core-concrete "
        "anchorage are REQUIRED typed inputs (never assumed). Visually "
        "re-verified 2026-10-06 (page-467 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-TRANS-SEISMIC-HOOK-001",),
)

RULE_BG_TRANS_STANDARD_HOOK_001 = RuleReference(
    rule_id="BG-TRANS-STANDARD-HOOK-001",
    title="Mabhas 9 Standard Transverse-Bar Hook Geometry (Table 9-21-2)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=443,
    printed_page=423,
    clause_or_equation=(
        "Clause 9-21-2-2-2 & 9-21-2-2-3 (Printed p. 422 / PDF p. 442) with "
        "Table 9-21-2 (Printed p. 423 / PDF p. 443)"
    ),
    symbolic_formula=(
        "90 deg or 135 deg standard hook: d_b 10-16 mm -> inner bend dia >= "
        "4*d_b, straight extension >= max(6*d_b, 75 mm); d_b 18-25 mm -> inner "
        "bend dia >= 6*d_b, straight extension >= 12*d_b; hook encloses a "
        "longitudinal bar"
    ),
    description=(
        "Clause 9-21-2-2-2: standard hooks for transverse bars shall comply "
        "with Table 9-21-2, and the hook shall enclose a longitudinal bar. "
        "Clause 9-21-2-2-3: a standard hook in tension consists of one inward "
        "bend and one straight portion whose geometry is given by Tables "
        "9-21-1 and 9-21-2. Table 9-21-2 (verified verbatim, PDF p. 443): for "
        "both the 90-degree and 135-degree hooks, d_b 10-16 mm -> minimum "
        "inner bend diameter 4*d_b and straight extension max(6*d_b, 75 mm); "
        "d_b 18-25 mm -> minimum inner bend diameter 6*d_b and straight "
        "extension 12*d_b. Implemented for the 90-degree and 135-degree hooks "
        "only. The 180-degree hook (also printed in Table 9-21-2 with the "
        "same geometry) is a distinct configuration not exercised by any "
        "Clause 9-21-6 rule in this stage and is deterministically BLOCKED "
        "here (deferred, trivially promotable later). Unsupported diameter "
        "ranges are BLOCKED and never interpolated: d_b < 10 mm and d_b > 25 "
        "mm are outside the table, and d_b = 17 mm falls in the gap between "
        "the printed 10-16 mm and 18-25 mm rows. hook angle, bar diameter "
        "d_b, inner bend diameter, straight extension, and longitudinal-bar "
        "enclosure are REQUIRED typed inputs (never assumed). Visually "
        "re-verified 2026-10-06 (page-442 clause + page-443 Table 9-21-2 "
        "evidence JPGs)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_TORSION_TIE_STANDARD_HOOK_001 = RuleReference(
    rule_id="BG-TRANS-TORSION-TIE-STANDARD-HOOK-001",
    title="Mabhas 9 Torsion Tie Standard 135-Degree Hook Branch (Clause 9-21-6-2-7-الف)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=467,
    printed_page=447,
    clause_or_equation=(
        "Clause 9-21-6-2-7-الف standard 135-degree hook option (Printed p. 447 "
        "/ PDF p. 467); hook geometry per Clause 9-21-2-2-2 / Table 9-21-2 "
        "(PDF pp. 442-443)"
    ),
    symbolic_formula=(
        "both torsion-tie ends terminate with a standard 135-degree hook "
        "(Table 9-21-2) around the longitudinal bar; bend end anchored in "
        "core concrete"
    ),
    description=(
        "Clause 9-21-6-2-7(الف): both ends of a torsion tie shall be "
        "terminated with a standard 135-degree hook OR a seismic hook around "
        "the longitudinal bar. This rule implements ONLY the standard "
        "135-degree hook option; the seismic-hook option is implemented by "
        "BG-TRANS-TORSION-TIE-SEISMIC-HOOK-001 (delegating to "
        "BG-TRANS-SEISMIC-HOOK-001, Clause 9-21-2-2-4) and is NOT duplicated "
        "here. The standard-hook geometry is delegated to "
        "BG-TRANS-STANDARD-HOOK-001 (Clause 9-21-2-2-2 / Table 9-21-2) rather "
        "than re-implemented. The (ب) branch of Clause 9-21-6-2-7 remains "
        "BLOCKED (it delegates to Clause 9-21-6-1-3, which carries the "
        "fy/d_b boundary gap, and to Clause 9-21-6-1-4) and is NOT included "
        "in this rule. Bar diameter d_b, inner bend diameter, straight "
        "extension, longitudinal-bar engagement, and core-concrete anchorage "
        "of the bend end are REQUIRED typed inputs (never assumed). Visually "
        "re-verified 2026-10-06 (page-467 evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-TRANS-STANDARD-HOOK-001",),
)

RULE_BG_TRANS_WIRE_TIE_UTIE_001 = RuleReference(
    rule_id="BG-TRANS-WIRE-TIE-UTIE-001",
    title="Mabhas 9 Welded-Wire U-Tie Leg Anchorage (Clause 9-21-6-1-4)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=464,
    printed_page=444,
    clause_or_equation=(
        "Clause 9-21-6-1-4 (Printed p. 444 / PDF p. 464); Figure 9-21-1 "
        "(Printed p. 445 / PDF p. 465)"
    ),
    symbolic_formula=(
        "one-of anchorage of a welded-wire U-tie leg: (الف) two longitudinal "
        "wires at 50 mm spacing in the U-tie upper part; (ب) wire1 < "
        "0.25*effective_depth from compression face, wire2 closer to the "
        "compression face than wire1 and > 50 mm from wire1, wire2 on the leg "
        "or on a hook with bend dia >= 8*tie wire dia"
    ),
    description=(
        "Clause 9-21-6-1-4: the anchorage of one leg of a welded-wire-mesh "
        "U-stirrup shall satisfy one of the following (Figure 9-21-1). "
        "(الف) two longitudinal wires at 50 mm spacing in the upper part of "
        "the U-stirrup. (ب) one longitudinal wire within less than "
        "one-quarter of the effective depth from the compression face, and a "
        "second longitudinal wire closer to the compression face than the "
        "first and more than 50 mm from the first, where the second wire may "
        "be on the stirrup leg or on a hook with a minimum bend diameter of "
        "eight times the stirrup wire diameter. Only these numeric conditions "
        "are represented; no spacing, anchorage, or bend geometry is invented "
        "beyond them and no geometry is inferred from Figure 9-21-1. The "
        "caller selects which alternative (الف/ب) is relied upon; each is "
        "checked strictly. Wire spacings, effective depth, compression-face "
        "distances, wire2 placement, bend diameter, and tie wire diameter "
        "are REQUIRED typed inputs (never assumed). Clause 9-21-6-1-5 "
        "(single-leg welded-wire tie, ambiguous/relative wording) remains "
        "BLOCKED and is separate. Visually re-verified 2026-10-06 (page-464 "
        "evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=(),
)

RULE_BG_TRANS_SPIRAL_SPLICE_LAP_SEL_001 = RuleReference(
    rule_id="BG-TRANS-SPIRAL-SPLICE-LAP-SEL-001",
    title="Mabhas 9 Spiral Lap-Splice Method Selection (Clause 9-21-6-3-5-ب)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=469,
    printed_page=449,
    clause_or_equation=(
        "Clause 9-21-6-3-5-ب (Printed p. 448-449 / PDF pp. 468-469); lap "
        "length per Clause 9-21-6-3-6 / Table 9-21-7 (Printed p. 449 / PDF "
        "p. 469)"
    ),
    symbolic_formula=(
        "spiral lap-splice route permitted for f_y <= 420 MPa; lap length "
        "delegated to BG-TRANS-SPIRAL-LAP-001 = max(k*d_b, 300 mm)"
    ),
    description=(
        "Clause 9-21-6-3-5(ب): a spiral lap splice per Clause 9-21-6-3-6 is "
        "permitted for bars with yield stress f_y <= 420 MPa. This rule "
        "selects/validates the lap-splice route and delegates the actual lap "
        "length to the executable BG-TRANS-SPIRAL-LAP-001 (Clause 9-21-6-3-6 "
        "/ Table 9-21-7: max(k*d_b, 300 mm), k = 48 or 72); the length is "
        "NOT recomputed here. f_y > 420 MPa is not covered by the lap route "
        "(the only other route, welded/mechanical splice per Clause "
        "9-21-4-7, is BLOCKED via National Building Regulations Chapter 10) "
        "and is deterministically BLOCKED. The welded/mechanical-splice "
        "route of Clause 9-21-6-3-5(الف) is NOT implemented. Yield stress "
        "f_y plus the Table 9-21-7 selection inputs are REQUIRED typed "
        "inputs (never assumed). Visually re-verified 2026-10-06 (page-469 "
        "evidence JPG)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-TRANS-SPIRAL-LAP-001",),
)

RULE_BG_TRANS_TIE_ANCHOR_STD_HOOK_001 = RuleReference(
    rule_id="BG-TRANS-TIE-ANCHOR-STD-HOOK-001",
    title="Mabhas 9 Tie Deformed-Bar Standard-Hook Anchorage, Clause 9-21-6-1-3-الف",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=463,
    printed_page=443,
    clause_or_equation=(
        "Clause 9-21-6-1-3-الف (Printed p. 443 / PDF p. 463); hook geometry per "
        "Clause 9-21-2-2-2 / Table 9-21-2 (Printed p. 443 / PDF p. 443)"
    ),
    symbolic_formula=(
        "branch الف applicability: d_b <= 16 mm (any f_y) OR d_b 18-25 mm with "
        "f_y < 280 MPa -> standard hook around the longitudinal bar; geometry "
        "delegated to BG-TRANS-STANDARD-HOOK-001"
    ),
    description=(
        "Clause 9-21-6-1-3(الف), read verbatim from the PDF p. 463 JPG: the "
        "f_y < 280 MPa condition attaches to the 18-25 mm sub-condition only, "
        "so the executable Applicability of branch (الف) is d_b <= 16 mm (any "
        "f_y) OR d_b 18-25 mm with f_y < 280 MPa -> tie deformed-bar/wire "
        "anchorage by a standard hook around the longitudinal bar. Clause "
        "9-21-6-1-3 has three "
        "branches; ONLY (الف) is implemented here. Branch (ب) (d_b 18-25 mm "
        "with f_y > 280 MPa: standard hook plus an embedment length plus a "
        "minimum outer bend diameter 0.17*f_y/(lambda*sqrt(f'c))*d_b) and "
        "branch (پ) (in joists, d_b <= 12 mm) remain blocked under "
        "BG-TRANS-TIE-ANCHOR-PENDING. Genuine source gaps, deterministically "
        "BLOCKED and never interpolated: f_y = 280 MPa exactly (in neither "
        "(الف) nor (ب)), d_b = 17 mm (gap between the printed <= 16 mm and "
        "18-25 mm sub-conditions), d_b > 25 mm (assigned to neither branch), "
        "d_b 18-25 mm with f_y >= 280 MPa (belongs to branch (ب)), and any d_b "
        "the Table 9-21-2 delegate does not support (d_b < 10 mm). Clause "
        "9-21-6-1-3-الف requires a standard hook without naming a unique "
        "angle, so the hook angle is a caller-supplied typed input validated "
        "through BG-TRANS-STANDARD-HOOK-001 - no angle is silently chosen and "
        "no hook geometry is duplicated here. yield_stress_mpa, "
        "bar_diameter_mm, hook_angle_deg, inner_bend_diameter_mm, "
        "straight_extension_mm and encloses_longitudinal_bar are REQUIRED "
        "typed inputs (never assumed). Visually re-verified 2026-10-06 "
        "(page-463 clause + page-443 Table 9-21-2 evidence JPGs; branch "
        "letters read at high magnification)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-TRANS-STANDARD-HOOK-001",),
)

RULE_BG_TRANS_TORSION_TIE_WIRE_ROUTE_001 = RuleReference(
    rule_id="BG-TRANS-TORSION-TIE-WIRE-ROUTE-001",
    title="Mabhas 9 Torsion/Integrity Tie Welded-Wire Route, Clause 9-21-6-1-6-ب / 9-21-6-2-7-ب via 9-21-6-1-4",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=464,
    printed_page=444,
    clause_or_equation=(
        "Clause 9-21-6-1-6-ب (Printed p. 444 / PDF p. 464) and Clause "
        "9-21-6-2-7-ب (Printed p. 448 / PDF p. 468), Clause 9-21-6-1-4 route "
        "only; U-tie geometry per Clause 9-21-6-1-4 (Printed p. 444 / PDF "
        "p. 464)"
    ),
    symbolic_formula=(
        "precondition (concrete around the anchorage not liable to deteriorate "
        "from a flange/dal) AND Clause 9-21-6-1-4 anchorage satisfied; geometry "
        "delegated to BG-TRANS-WIRE-TIE-UTIE-001"
    ),
    description=(
        "Clause 9-21-6-1-6-ب (PDF p. 464) and Clause 9-21-6-2-7-ب (PDF p. 468) "
        "both state the same precondition (the concrete around the anchorage is "
        "not susceptible to deterioration from a flange/dal) followed by an OR "
        "of two routes: Clause 9-21-6-1-3-الف/ب OR Clause 9-21-6-1-4. Applicability: "
        "torsion/integrity-tie anchorage via the Clause 9-21-6-1-4 welded-wire "
        "U-tie route, and only where the concrete around the anchorage is not "
        "liable to spall from a flange or a slab. This rule "
        "implements ONLY the Clause 9-21-6-1-4 route; the U-tie anchorage "
        "geometry is delegated to BG-TRANS-WIRE-TIE-UTIE-001 and is not "
        "duplicated. The Clause 9-21-6-1-3 route remains blocked (it carries "
        "the f_y = 280 MPa / d_b = 17 mm / d_b > 25 mm boundary gap), and the "
        "(ب) clauses as a whole stay blocked under BG-TRANS-TORSION-TIE-PENDING "
        "- implementing one OR route does NOT make the whole clause "
        "executable. concrete_around_anchorage_not_liable_to_spall (the route "
        "precondition), alternative (WireTieUtieAlternative) and the selected "
        "alternative's geometry are REQUIRED typed inputs (never assumed). "
        "Missing route data -> BLOCKED; malformed -> INVALID_INPUT; a violated "
        "U-tie condition is re-raised with the delegate's own semantics; if "
        "the precondition is False the (ب) route is unavailable and the result "
        "is NOT_APPLICABLE. Visually re-verified 2026-10-06 (page-464 and "
        "page-468 evidence JPGs)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-TRANS-WIRE-TIE-UTIE-001",),
)

RULE_BG_TRANS_TIE_ANCHOR_JOIST_STD_HOOK_001 = RuleReference(
    rule_id="BG-TRANS-TIE-ANCHOR-JOIST-STD-HOOK-001",
    title=(
        "Mabhas 9 Tie Deformed-Bar Anchorage, Joist Standard-Hook Branch "
        "(Clause 9-21-6-1-3-Pe)"
    ),
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFIED,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=463,
    printed_page=443,
    clause_or_equation=(
        "Clause 9-21-6-1-3-پ (Printed p. 443 / PDF p. 463); hook geometry per "
        "Clause 9-21-2-2-2 / Table 9-21-2 (Printed p. 443 / PDF p. 443)"
    ),
    symbolic_formula=(
        "branch پ applicability: member is a joist (تیرچه) AND d_b <= 12 mm -> "
        "standard hook; geometry delegated to BG-TRANS-STANDARD-HOOK-001"
    ),
    description=(
        "Clause 9-21-6-1-3(پ), read verbatim from the PDF p. 463 JPG on "
        "2026-10-06: «پ- در تیرچه‌ها، برای میلگردها یا سیم‌های با قطر کوچکتر یا "
        "مساوی ۱۲ میلی‌متر، وجوب قلاب استاندارد.» i.e. \"(Pe) - In joists "
        "(تیرچه‌ها), for bars or wires with a diameter less than or equal to "
        "12 mm, a standard hook shall be provided.\" The branch-marker glyph "
        "was cropped at >=10x magnification and its three sub-bowl dots "
        "counted (ب carries one dot, پ carries three) before this branch was "
        "attributed to (پ). Applicability: the member is a joist AND d_b <= "
        "12 mm, exactly as printed. Branch (پ) carries NO f_y condition, NO "
        "embedment length and NO outer bend-diameter formula, so "
        "yield_stress_mpa is deliberately not an input - no condition is "
        "invented. The standard hook is the one of Clause 9-21-2-2-2 / Table "
        "9-21-2 and is DELEGATED to BG-TRANS-STANDARD-HOOK-001; the inner bend "
        "diameter, straight extension, angle table and the requirement that "
        "the hook enclose a longitudinal bar are not duplicated here. The "
        "clause names no unique hook angle, so hook_angle_deg is a "
        "caller-supplied typed input validated through the delegate. "
        "in_joist False -> NOT_APPLICABLE (branch (پ) does not govern the "
        "member; its anchorage follows branch (الف) or (ب) instead). "
        "in_joist True and d_b > 12 mm -> BLOCKED: the joist provision is "
        "printed only up to 12 mm and this rule never silently falls back to "
        "another branch or interpolates the limit. Branch (الف) "
        "(BG-TRANS-TIE-ANCHOR-STD-HOOK-001) and branch (ب) (still blocked "
        "under BG-TRANS-TIE-ANCHOR-PENDING) are not evaluated here; this rule "
        "is kept separate because its applicability differs. Required Inputs: "
        "in_joist (bool), bar_diameter_mm, hook_angle_deg, "
        "inner_bend_diameter_mm, straight_extension_mm, "
        "encloses_longitudinal_bar (bool) (missing -> BLOCKED; malformed / "
        "non-bool -> INVALID_INPUT; d_b > 12 mm -> BLOCKED; not enclosing / "
        "under-size delegated geometry -> FAIL). Visually re-verified "
        "2026-10-06 (page-463 clause + page-443 Table 9-21-2 evidence JPGs; "
        "branch letters read at >=10x magnification; clause number "
        "9-21-6-1-3 and the 12 mm figure each confirmed with a narrow "
        "high-magnification crop; printed page 443 read from the page "
        "footer)."
    ),
    execution_allowed=True,
    blocked_reason=None,
    dependencies=("BG-TRANS-STANDARD-HOOK-001",),
)

RULE_BG_TRANS_TIE_ANCHOR_PENDING = RuleReference(
    rule_id="BG-TRANS-TIE-ANCHOR-PENDING",
    title="Mabhas 9 Tie Deformed-Bar Anchorage (PENDING)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=463,
    printed_page=443,
    clause_or_equation=(
        "Clause 9-21-6-1-3-ب (Printed p. 443 / PDF p. 463)"
    ),
    symbolic_formula="UNAVAILABLE (execution blocked)",
    description=(
        "Remaining BLOCKED branch of Clause 9-21-6-1-3 after Stage H.7 "
        "promoted branch (الف) to BG-TRANS-TIE-ANCHOR-STD-HOOK-001 and Stage "
        "H.8 promoted branch (پ) to BG-TRANS-TIE-ANCHOR-JOIST-STD-HOOK-001. "
        "Branch (ب): bars with d_b 18-25 mm and f_y > 280 MPa -> standard "
        "hook around the longitudinal bar plus an embedment length plus a "
        "minimum outer bend diameter 0.17*f_y/(lambda*sqrt(f'c))*d_b. Also "
        "kept here: the genuine source gaps f_y = 280 MPa exactly, d_b = 17 "
        "mm and d_b > 25 mm, and any other unsupported combination. (Stage "
        "H.7 corrected the earlier 'bars 8-25 mm' wording: Clause 9-21-6-1-3 "
        "prints only 'd_b <= 16 mm' and 'd_b 18-25 mm'; no 8 mm lower bound "
        "appears in this clause.)"
    ),
    execution_allowed=False,
    blocked_reason=(
        "Execution BLOCKED: branch (ب) requires an embedment length whose "
        "datum wording is positional and a minimum outer bend diameter "
        "0.17*f_y/(lambda*sqrt(f'c))*d_b whose lambda is not defined anywhere "
        "in Clause 9-21-6; no interpolation and no outside-code substitution "
        "is permitted. Branches (الف) and (پ) of Clause 9-21-6-1-3 are now "
        "executable (BG-TRANS-TIE-ANCHOR-STD-HOOK-001 and "
        "BG-TRANS-TIE-ANCHOR-JOIST-STD-HOOK-001 respectively), so this "
        "sentinel keeps only branch (ب) plus the genuine source gaps: f_y = "
        "280 MPa exactly is in neither (الف) nor (ب); d_b = 17 mm falls in the "
        "gap between the printed <= 16 mm and 18-25 mm sub-conditions; d_b > "
        "25 mm is assigned to neither branch. These boundaries are recorded "
        "verbatim and are never interpolated or inferred; no formula/number "
        "is executed."
    ),
    dependencies=(),
)

RULE_BG_TRANS_WIRE_TIE_PENDING = RuleReference(
    rule_id="BG-TRANS-WIRE-TIE-PENDING",
    title="Mabhas 9 Welded-Wire Tie Anchorage (PENDING)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=464,
    printed_page=444,
    clause_or_equation=(
        "Clause 9-21-6-1-5 (Printed p. 444 / PDF p. 464)"
    ),
    symbolic_formula="UNAVAILABLE (execution blocked)",
    description=(
        "Anchorage of single-leg welded-wire tie ends (Clause 9-21-6-1-5). "
        "Clause 9-21-6-1-4 (welded-wire U-tie leg anchorage, one-of الف/ب) "
        "was promoted in Stage H.5 to the executable "
        "BG-TRANS-WIRE-TIE-UTIE-001 and is no longer covered by this "
        "sentinel. This sentinel now keeps only Clause 9-21-6-1-5, whose "
        "conditions remain uninterpreted."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Execution BLOCKED: the single-leg conditions of Clause 9-21-6-1-5 "
        "are not interpreted (per Stage G governance) — the 9-21-6-1-5-الف "
        "inner-wire distance wording (\"more than one-quarter of the "
        "effective depth AND 50 mm from half the effective depth, whichever "
        "is greater\") is ambiguous and the 9-21-6-1-5-ب outer-wire "
        "condition (\"closer to the tension face than the nearest main "
        "longitudinal bars\") carries no governing number. No formula/number "
        "is executed."
    ),
    dependencies=(),
)

RULE_BG_TRANS_TORSION_TIE_PENDING = RuleReference(
    rule_id="BG-TRANS-TORSION-TIE-PENDING",
    title="Mabhas 9 Torsion / Integrity Tie — Remaining Blocked Branches (PENDING)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=464,
    printed_page=444,
    clause_or_equation=(
        "Clause 9-21-6-1-6-ب & Clause 9-21-6-2-7-ب (Printed pp. 444-448 / "
        "PDF pp. 464-468)"
    ),
    symbolic_formula="UNAVAILABLE (execution blocked)",
    description=(
        "Remaining BLOCKED (ب) branches of the torsion / member-integrity "
        "tie clauses after Stages H.3/H.5/H.7/H.8 promoted the deterministic "
        "branches. Clause 9-21-6-1-6-ب and Clause 9-21-6-2-7-ب both delegate "
        "to Clause 9-21-6-1-3-الف/-ب OR Clause 9-21-6-1-4. Stage H.7 promoted "
        "the Clause 9-21-6-1-4 route to the executable "
        "BG-TRANS-TORSION-TIE-WIRE-ROUTE-001 (which delegates the U-tie "
        "geometry to BG-TRANS-WIRE-TIE-UTIE-001); that route is therefore NO "
        "LONGER blocked. The Clause 9-21-6-1-3 route stays BLOCKED here: its "
        "branch (ب) is unimplemented (lambda undefined, positional embedment "
        "datum) and it carries the f_y = 280 MPa / d_b = 17 mm / d_b > 25 mm "
        "boundary gap. Branches (الف) and (پ) of Clause 9-21-6-1-3 are now "
        "executable (BG-TRANS-TIE-ANCHOR-STD-HOOK-001 and "
        "BG-TRANS-TIE-ANCHOR-JOIST-STD-HOOK-001), but that does not resolve "
        "branch (ب) or the boundary gaps, so this sentinel is retained for "
        "the Clause 9-21-6-1-3 route. "
        "Clause 9-21-6-2-7-ب delegates to Clause 9-21-6-1-3-الف/-ب OR Clause "
        "9-21-6-1-4 - corrected in Stage H.5: the JPG, PDF p. 468, shows "
        "9-21-6-1-3-الف/-ب or 9-21-6-1-4, NOT 9-21-6-4-1. Implementing one OR "
        "route does NOT make the whole (ب) clause executable, so neither "
        "Clause 9-21-6-1-6-ب nor Clause 9-21-6-2-7-ب is globally executable. "
        "The executable branches are BG-TRANS-TORSION-TIE-135HOOK-001 "
        "(9-21-6-1-6-الف), BG-TRANS-TWO-PIECE-TIE-001 (9-21-6-1-7), "
        "BG-TRANS-TORSION-TIE-SEISMIC-HOOK-001 (9-21-6-2-7-الف seismic "
        "option), BG-TRANS-TORSION-TIE-STANDARD-HOOK-001 (9-21-6-2-7-الف "
        "standard 135-degree hook option, geometry per 9-21-2-2-2 / Table "
        "9-21-2) and BG-TRANS-TORSION-TIE-WIRE-ROUTE-001 (the 9-21-6-1-4 "
        "route of the (ب) branches); this sentinel keeps only the "
        "9-21-6-1-3 route of the (ب) branches."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Execution BLOCKED: the remaining (ب) branches delegate to Clause "
        "9-21-6-1-3, whose branch (ب) is unimplemented and which carries the "
        "unresolved fy=280 / d_b=17 / d_b>25 boundary gap. (Branches (الف) "
        "and (پ) of Clause 9-21-6-1-3 are executable as "
        "BG-TRANS-TIE-ANCHOR-STD-HOOK-001 and "
        "BG-TRANS-TIE-ANCHOR-JOIST-STD-HOOK-001 since Stages H.7/H.8, but "
        "that does not resolve branch (ب) or the boundary gaps.) The OR-"
        "alternative via Clause 9-21-6-1-4 is NO LONGER blocked - it was "
        "promoted in Stage H.7 to BG-TRANS-TORSION-TIE-WIRE-ROUTE-001 - but "
        "the 9-21-6-1-3 route stays blocked, so this sentinel is retained "
        "for that route and the (ب) clauses as a whole are not promoted "
        "(blocked OR-delegation semantics preserved). The Clause 9-21-6-2-7-"
        "الف standard-hook option is no longer blocked here (promoted to "
        "BG-TRANS-TORSION-TIE-STANDARD-HOOK-001, geometry per Clause "
        "9-21-2-2-2 / Table 9-21-2, PDF p. 443). The earlier 'geometry lives "
        "in Clause 9-20-6' reason was corrected in Stage H.1; no "
        "formula/number is executed here."
    ),
    dependencies=(),
)

RULE_BG_TRANS_WIRE_SUBST_PENDING = RuleReference(
    rule_id="BG-TRANS-WIRE-SUBST-PENDING",
    title="Mabhas 9 Welded-Wire Substitute for Deformed Tie (PENDING)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=466,
    printed_page=446,
    clause_or_equation="Clause 9-21-6-2-3 (Printed p. 446 / PDF p. 466)",
    symbolic_formula="UNAVAILABLE (execution blocked)",
    description=(
        "Clause 9-21-6-2-3: a deformed wire or a welded-wire mesh may "
        "substitute for a deformed tie of equal cross-sectional area, "
        "subject to Clauses 9-21-6-2-1 and 9-4-8. The verified source "
        "citation is 9-21-6-2-1 and 9-4-8 only; the earlier '9-21-6-2-2' "
        "citation was removed in Stage H.15 as not present in the print, "
        "and the earlier 'welded-wire steel' description of Clause 9-4-8 "
        "was corrected (9-4-8 is the general reinforcement specification "
        "clause). Clause 9-4-8-7 requires conformity to ISIRI 11558; that "
        "standard was obtained and verified in Stage H.16 and is retained "
        "as standalone evidence in phase2f-source-11558/ (it is a "
        "wire-product standard and is NOT part of the Mabhas 9 evidence "
        "packages). Compliance with it still cannot be evaluated by the "
        "engine (see blocked reason)."
    ),
    execution_allowed=False,
    blocked_reason=(
        "Execution BLOCKED: Clause 9-4-8 (Mabhas 9, printed pp. 66-69) is "
        "visually verified (Stage H.14), and the ISIRI 11558 standard it "
        "cites in Clause 9-4-8-7 was obtained and visually verified in full "
        "in Stage H.16 (phase2f-source-11558/, 19 pages, 1st edition). The "
        "dependency is nevertheless NOT deterministic: (1) ISIRI 11558 "
        "defines conformity only as third-party certification under "
        "ISO 10144:1991 or as statistical acceptance of 15 (or 60) tested "
        "specimens from a <=50 t consignment (m - 2.33s >= f_k), neither of "
        "which is representable as a design input; (2) the standard rates "
        "its product only at R_p0.2 = 500 MPa and provides no "
        "class-to-application mapping, while the Mabhas 9 Table 9-4-4 "
        "shear/tie row caps design yield at 420 MPa; (3) ISIRI 11558 "
        "contains no welded-fabric requirement at all ('welded' appears "
        "only in its title), so it cannot resolve the open Mabhas 9 "
        "mesh-vs-tie ambiguity in Table 9-4-4. A rule covering only the "
        "deterministic parts (area equivalence, deformed-only, 1.5-16 mm, "
        "420 MPa cap, spacing) would emit a FALSE PASS for material of "
        "unknown conformity, so no partial rule is provided and no "
        "formula/number is executed."
    ),
    dependencies=(),
)

RULE_BG_TRANS_SPIRAL_SPLICE_SEL_PENDING = RuleReference(
    rule_id="BG-TRANS-SPIRAL-SPLICE-SEL-PENDING",
    title="Mabhas 9 Spiral Splice Method Selection (PENDING)",
    category=RuleCategory.CODE_RULE,
    status=VerificationStatus.VERIFY_PENDING,
    jurisdiction=JurisdictionMode.MABHAS_9_COMPLIANCE,
    source_document=SOURCE_MABHAS_9,
    pdf_page=468,
    printed_page=448,
    clause_or_equation=(
        "Clause 9-21-6-3-5-الف (Printed p. 448 / PDF p. 468)"
    ),
    symbolic_formula="UNAVAILABLE (execution blocked)",
    description=(
        "Clause 9-21-6-3-5-الف: welded or mechanical splice per Clause "
        "9-21-4-7. The lap-splice route of Clause 9-21-6-3-5-ب (f_y <= 420 "
        "MPa) was promoted in Stage H.5 to the executable "
        "BG-TRANS-SPIRAL-SPLICE-LAP-SEL-001 (which delegates the lap length "
        "to BG-TRANS-SPIRAL-LAP-001, Clause 9-21-6-3-6 / Table 9-21-7); this "
        "sentinel now keeps only the welded/mechanical-splice route. "
        "(Stage H.7 metadata correction M1: the pdf_page/printed_page fields "
        "were 469/449 - the pages of Clause 9-21-6-3-5-ب and Table 9-21-7 - "
        "and are now 468/448, where Clause 9-21-6-3-5-الف is actually "
        "printed, matching this rule's clause_or_equation string.)"
    ),
    execution_allowed=False,
    blocked_reason=(
        "Execution BLOCKED: the (الف) welded/mechanical-splice branch "
        "depends on Clause 9-21-4-7, which is itself blocked via National "
        "Building Regulations Chapter 10 welding requirements (out of the "
        "verified window). No formula/number is executed."
    ),
    dependencies=("BG-DEV-SPLICE-WELDED-MECH-PENDING",),
)


_ALL_RULES_TUPLE: Tuple[RuleReference, ...] = (
    # Verified Mabhas 9 rules
    RULE_BG_FLEX_MIN_001,
    RULE_BG_FLEX_STRESS_BLOCK,
    RULE_BG_FLEX_STRAIN_LIMIT,
    RULE_BG_FLEX_PHI_FACTOR,
    RULE_BG_FLEX_RECT_SINGLY_001,
    RULE_BG_FLEX_TBEAM_B_EFF_001,
    RULE_BG_FLEX_RECT_REQ_AS_001,
    RULE_BG_DETAIL_TRANS_DIA_001,
    RULE_BG_DETAIL_COMP_LAT_001,
    RULE_BG_DETAIL_LONG_SPACING_001,
    RULE_BG_DETAIL_LAYER_SPACING_001,
    RULE_BG_DETAIL_COVER_001,
    RULE_BG_DETAIL_BUNDLE_001,
    RULE_BG_DETAIL_BUNDLE_002,
    RULE_BG_DETAIL_BUNDLE_003,
    RULE_BG_DETAIL_BUNDLE_004,
    RULE_BG_DETAIL_BUNDLE_005,
    RULE_BG_DETAIL_BUNDLE_006,
    RULE_BG_DETAIL_BUNDLE_007,
    RULE_BG_DETAIL_BUNDLE_008,
    RULE_BG_DEV_LENGTH_TENSION_001,
    RULE_BG_DEV_LENGTH_TENSION_TABLE_001,
    RULE_BG_DEV_LENGTH_HOOKED_001,
    RULE_BG_DEV_LENGTH_HEADED_001,
    RULE_BG_DEV_MECH_ANCHOR_001,
    RULE_BG_DEV_WIRE_DEFORMED_001,
    RULE_BG_DEV_WIRE_PLAIN_001,
    RULE_BG_DEV_COMPRESSION_001,
    RULE_BG_DEV_LAP_APPLIC_001,
    RULE_BG_DEV_LAP_SPACING_001,
    RULE_BG_DEV_LAP_TENSION_001,
    RULE_BG_DEV_LAP_TENSION_DIFFDIA_001,
    RULE_BG_DEV_LAP_COMPRESSION_001,
    RULE_BG_DEV_LAP_COMPRESSION_DIFFDIA_001,
    RULE_BG_DEV_SPLICE_BEARING_001,
    RULE_BG_SHEAR_PHI_001,
    RULE_BG_SHEAR_VC_001,
    RULE_BG_SHEAR_VS_001,
    RULE_BG_SHEAR_VS_MAX_001,
    RULE_BG_SHEAR_MIN_001,
    RULE_BG_SHEAR_SPACING_001,
    # Phase 2F Stage G — Clause 9-21-6 transverse reinforcement (executable)
    RULE_BG_TRANS_TIE_SHEAR_EXTENT_001,
    RULE_BG_TRANS_CLOSED_TIE_LAP_001,
    RULE_BG_TRANS_TIE_SPACING_001,
    RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001,
    RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001,
    RULE_BG_TRANS_TIE_DIA_001,
    RULE_BG_TRANS_RECT_TIE_001,
    RULE_BG_TRANS_CIRC_TIE_001,
    RULE_BG_TRANS_SPIRAL_SPACING_001,
    RULE_BG_TRANS_SPIRAL_DIA_001,
    RULE_BG_TRANS_SPIRAL_RATIO_001,
    RULE_BG_TRANS_SPIRAL_ANCHOR_001,
    RULE_BG_TRANS_SPIRAL_LAP_001,
    # Phase 2F Stage H.3 — verified seismic hook / دورگیر / torsion-tie rules
    RULE_BG_TRANS_SEISMIC_HOOK_001,
    RULE_BG_TRANS_DORGIR_001,
    RULE_BG_TRANS_TWO_PIECE_TIE_001,
    RULE_BG_TRANS_TORSION_TIE_135HOOK_001,
    RULE_BG_TRANS_TORSION_TIE_SEISMIC_HOOK_001,
    # Phase 2F Stage H.5 — verified standard hook / wire-tie / spiral-lap-split rules
    RULE_BG_TRANS_STANDARD_HOOK_001,
    RULE_BG_TRANS_TORSION_TIE_STANDARD_HOOK_001,
    RULE_BG_TRANS_WIRE_TIE_UTIE_001,
    RULE_BG_TRANS_SPIRAL_SPLICE_LAP_SEL_001,
    # Phase 2F Stage H.7 — tie-anchor الف split + torsion-tie welded-wire route
    RULE_BG_TRANS_TIE_ANCHOR_STD_HOOK_001,
    RULE_BG_TRANS_TORSION_TIE_WIRE_ROUTE_001,
    # Phase 2F Stage H.8 — tie-anchor joist (پ) branch split
    RULE_BG_TRANS_TIE_ANCHOR_JOIST_STD_HOOK_001,
    # Structural integrity — Clause 9-11-6-6-1 perimeter beams (verified)
    RULE_BG_INTEG_PERIMETER_001,
    # Support continuation — Clauses 9-11-6-3-1 / 9-11-6-3-2 (verified)
    RULE_BG_SUPPORT_POS_001,
    RULE_BG_ANCH_SUPPORT_001,
    # Flexural bar extension — Clause 9-11-6-2-4 (verified)
    RULE_BG_FLEX_EXT_001,
    # Isolated Mostofinejad reference rules
    RULE_BG_MOST_5_46,
    RULE_BG_MOST_5_47,
    RULE_BG_MOST_5_48A,
    RULE_BG_MOST_5_48B,
    RULE_BG_MOST_5_49,
    RULE_BG_MOST_5_50,
    RULE_BG_MOST_5_54,
    RULE_BG_MOST_5_55,
    RULE_BG_MOST_5_56,
    RULE_BG_MOST_5_61,
    RULE_BG_MOST_CSA_RHO_001,
    # Blocked Mostofinejad rules
    RULE_BG_MOST_5_44,
    RULE_BG_MOST_5_45,
    RULE_BG_MOST_5_51,
    RULE_BG_MOST_5_52,
    RULE_BG_MOST_5_53,
    RULE_BG_MOST_5_57,
    RULE_BG_MOST_5_58,
    RULE_BG_MOST_5_59,
    RULE_BG_MOST_5_60,
    RULE_BG_MOST_5_62,
    # Blocked Mabhas 9 & Ch. 7 workflows
    RULE_BG_FLEX_RECT_DOUBLY_001,
    RULE_BG_FLEX_TBEAM_CAP_001,
    RULE_BG_FLEX_LBEAM_CAP_001,
    RULE_BG_FLEX_STRESS_BLOCK_PENDING,
    RULE_BG_FLEX_PHI_FACTOR_PENDING,
    RULE_BG_FLEX_STRAIN_LIMIT_PENDING,
    RULE_BG_FLEX_DOUBLY_REINF_PENDING,
    RULE_BG_FLEX_FLANGE_WIDTH_PENDING,
    RULE_BG_MABHAS9_FLEX_CAP_BLOCKED,
    RULE_BG_SHEAR_CAP_BLOCKED,
    RULE_BG_SHEAR_VC_BLOCKED,
    RULE_BG_SHEAR_VS_DEMAND_BLOCKED,
    RULE_BG_SHEAR_VS_MAX_BLOCKED,
    RULE_BG_DETAIL_SPACING_BLOCKED,
    RULE_BG_DETAIL_LAYER_SPACING_BLOCKED,
    RULE_BG_DETAIL_COVER_BLOCKED,
    RULE_BG_DETAIL_TRANS_DIA_PENDING,
    RULE_BG_DETAIL_COMP_LAT_PENDING,
    RULE_BG_INTEG_REINF_PENDING,
    RULE_BG_INTEG_COL_PENDING,
    RULE_BG_INTEG_ANCHOR_PENDING,
    RULE_BG_FLEX_EXT_PENDING,
    RULE_BG_POS_SIMPLE_PENDING,
    RULE_BG_CUTOFF_COND_PENDING,
    RULE_BG_DEV_LENGTH_PENDING,
    RULE_BG_DEV_LAP_WIRE_DEFORMED_PENDING,
    RULE_BG_DEV_LAP_WIRE_PLAIN_PENDING,
    RULE_BG_DEV_SPLICE_WELDED_MECH_PENDING,
    # Phase 2F Stage G — Clause 9-21-6 blocked sentinels
    RULE_BG_TRANS_TIE_ANCHOR_PENDING,
    RULE_BG_TRANS_WIRE_TIE_PENDING,
    RULE_BG_TRANS_TORSION_TIE_PENDING,
    RULE_BG_TRANS_WIRE_SUBST_PENDING,
    RULE_BG_TRANS_SPIRAL_SPLICE_SEL_PENDING,
    RULE_BG_NEG_EXT_PENDING,
    RULE_BG_SKIN_REINF_PENDING,
    RULE_BG_BENT_ANCHOR_PENDING,
    RULE_BG_TORSION_PENDING,
    RULE_BG_TABLE_2_11_99_PENDING,
)

_REGISTRY_DICT: Dict[str, RuleReference] = {rule.rule_id: rule for rule in _ALL_RULES_TUPLE}
RULE_REGISTRY: Mapping[str, RuleReference] = MappingProxyType(_REGISTRY_DICT)


def get_rule(rule_id: str) -> Optional[RuleReference]:
    """Retrieve a RuleReference by ID, or None if not registered."""
    return RULE_REGISTRY.get(rule_id)


def require_rule(rule_id: str) -> RuleReference:
    """Retrieve a registered RuleReference by ID or raise KeyError."""
    if rule_id not in RULE_REGISTRY:
        raise KeyError(f"Rule '{rule_id}' is not registered in RULE_REGISTRY.")
    return RULE_REGISTRY[rule_id]


def list_all_rules() -> Tuple[RuleReference, ...]:
    """Return all registered rules in deterministic order."""
    return _ALL_RULES_TUPLE


def list_mabhas9_executable_rules() -> Tuple[RuleReference, ...]:
    """Return all rules permitted to execute in MABHAS_9_COMPLIANCE mode."""
    return tuple(
        rule
        for rule in _ALL_RULES_TUPLE
        if rule.jurisdiction == JurisdictionMode.MABHAS_9_COMPLIANCE
        and rule.status == VerificationStatus.VERIFIED
        and rule.category == RuleCategory.CODE_RULE
        and rule.execution_allowed
    )


def list_reference_executable_rules() -> Tuple[RuleReference, ...]:
    """Return all rules permitted to execute in MOSTOFINEJAD_METHODOLOGY_ONLY mode."""
    return tuple(
        rule
        for rule in _ALL_RULES_TUPLE
        if rule.jurisdiction == JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY
        and rule.status == VerificationStatus.VERIFIED_SOURCE
        and rule.execution_allowed
    )


def list_blocked_rules() -> Tuple[RuleReference, ...]:
    """Return all registered rules that are blocked from execution."""
    return tuple(rule for rule in _ALL_RULES_TUPLE if not rule.execution_allowed)
