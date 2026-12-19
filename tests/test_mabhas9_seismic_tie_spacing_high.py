"""Fail-closed tests for BG-TRANS-SEISMIC-TIE-SPACING-HIGH-001.

Clause 9-20-6-2-3-2-ب (Printed p. 363 / PDF p. 383): centre-to-centre tie spacing
in high-ductility (special) moment frame beams must not exceed the least of:
  1. effective section height / 4
  2. 6 * d_b_long   for f_y <= 420 MPa
  3. 5 * d_b_long   for f_y = 520 MPa (non-bundled bars only)
  4. 150 mm

Governance status (2026-10-18): VERIFY_PENDING, execution_allowed=False.

  The first limit term is one-quarter of the source's *effective* section height
  («یک چهارم ارتفاع موثر مقطع»). Mabhas 9 does not define that quantity. Its own
  symbols/definitions section (9-2-2 علائم اختصاری, PDF pp. 36-37 / printed
  folios 16-17) defines h as the overall member height («ضخامت، ارتفاع یا عمق
  کلی یک عضو») and defines every effective section dimension as a depth («عمق
  موثر», e.g. d in the shear chapter), and contains no «ارتفاع موثر مقطع» entry.
  Because the implemented h/4 term is the more permissive of the plausible
  readings (h/4 > d/4 if the term means effective depth), the rule was demoted
  rather than guessed: executing it as verified could under-reinforce.

  The rule therefore deterministically returns UNVERIFIED_RULE_BLOCKED with
  diagnostic UNVERIFIED_STATUS_BLOCKED at the central gatekeeper, in every
  jurisdiction. It can never return PASS or FAIL.

Source-confirmed facts retained in the rule record (still valid, and still needed
if the rule is ever re-promoted): the 6*d_b (f_y <= 420 MPa), 5*d_b (f_y = 520
MPa, non-bundled) and 150 mm limits, and the fact that 420 < f_y < 520 MPa and
bundled 520 MPa bars sit in no verified branch.

Verified source evidence (committed in phase2f-source-442-472 @ df8067a):
  - h13-ocr383-20-6-3-14x.png (OCR page-383, printed p. 363)
  - h13-p383-20-6-3-b-tie-16x.png (PDF p. 383, footer-confirmed)

Legacy numeric expectations (kept for the record only — NOT reachable while the
rule is blocked; these were hand-verified against the visually re-verified clause
before the term was found to be undefined):

   h     d_b   f_y   bundled  h/4  6or5*d_b  150  min    provided  legacy
   600   100   420   False    150  600       150  150    150       PASS (h/4)
   800   20    420   False    200  120       150  120    120       PASS (6*d_b)
   800   25    420   False    200  150       150  150    150       PASS (150 mm)
   500   20    520   False    125  100       150  100    100       PASS (5*d_b)
   500   20    420   False    125  120       150  120    120       PASS
   500   20    420   False    125  120       150  120    130       FAIL
   500   20    520   False    125  100       150  100    101       FAIL
"""

from __future__ import annotations

from typing import Any

from beamgenius.domain.enums import EvaluationOutcome, JurisdictionMode
from beamgenius.engine.transverse_reinforcement_mabhas9 import (
    BG_TRANS_SEISMIC_TIE_H_FY_HIGH_MPA,
    BG_TRANS_SEISMIC_TIE_H_FY_LOW_MPA,
    BG_TRANS_SEISMIC_TIE_H_LONG_FACTOR_HIGH_FY,
    BG_TRANS_SEISMIC_TIE_H_LONG_FACTOR_LOW_FY,
    BG_TRANS_SEISMIC_TIE_H_MAX_SPACING_MM,
    BG_TRANS_SEISMIC_TIE_H_QUARTER_HEIGHT_DIVISOR,
    evaluate_seismic_tie_spacing_high,
)
from beamgenius.registry.catalog import (
    RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001,
    get_rule,
    list_blocked_rules,
    list_mabhas9_executable_rules,
)
from beamgenius.registry.gatekeeper import evaluate_rule_gate

MOST = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY
RULE_ID = "BG-TRANS-SEISMIC-TIE-SPACING-HIGH-001"


def _assert_fail_closed(step: Any) -> None:
    """The blocked rule must never yield PASS/FAIL, whatever the inputs."""
    assert step.rule_id == RULE_ID
    assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
    assert step.final_result is None
    assert any(d.code == "UNVERIFIED_STATUS_BLOCKED" for d in step.diagnostics)


# ============================================================================
# Registry / gatekeeper governance state
# ============================================================================


def test_rule_is_verify_pending_and_not_executable() -> None:
    rule = get_rule(RULE_ID)
    assert rule is not None
    assert rule.status.value == "VERIFY_PENDING"
    assert rule.category.value == "CODE_RULE"
    assert rule.jurisdiction is JurisdictionMode.MABHAS_9_COMPLIANCE
    assert rule.execution_allowed is False
    assert rule.blocked_reason
    assert "ارتفاع موثر" in rule.blocked_reason or "effective" in rule.blocked_reason
    assert rule.pdf_page == 383
    assert rule.printed_page == 363
    assert "9-20-6-2-3-2" in rule.clause_or_equation
    assert "383" in rule.clause_or_equation


def test_rule_not_in_executable_rules_list() -> None:
    executable_ids = {r.rule_id for r in list_mabhas9_executable_rules()}
    assert RULE_ID not in executable_ids


def test_rule_is_in_blocked_rules_list() -> None:
    blocked_ids = {r.rule_id for r in list_blocked_rules()}
    assert RULE_ID in blocked_ids


def test_gatekeeper_blocks_in_every_jurisdiction() -> None:
    """The status gate fires first; jurisdiction never even matters."""
    for mode in (JurisdictionMode.MABHAS_9_COMPLIANCE, MOST):
        decision = evaluate_rule_gate(RULE_ID, active_jurisdiction=mode)
        assert not decision.allowed
        assert decision.blocked_outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert any(d.code == "UNVERIFIED_STATUS_BLOCKED" for d in decision.diagnostics)


def test_rule_dependencies_empty() -> None:
    rule = get_rule(RULE_ID)
    assert rule is not None
    assert rule.dependencies == ()


# ============================================================================
# The unresolved effective-height term must never be reportable as satisfied
# ============================================================================


def test_unresolved_effective_height_term_is_never_satisfied() -> None:
    """Core guard: inputs where h/4 would govern cannot yield PASS.

    h=600, d_b=100, f_y=420 previously PASSed because h/4 = 150 was the least
    limit. That is exactly the outcome that would silently accept the unresolved
    quantity, so it must now be blocked. This test fails if the rule is
    re-promoted to executable without resolving the effective-height term.
    """
    step = evaluate_seismic_tie_spacing_high(
        section_height_mm=600.0,
        smallest_longitudinal_bar_diameter_mm=100.0,
        longitudinal_yield_strength_mpa=420.0,
        is_bundled=False,
        provided_center_to_center_spacing_mm=150.0,
    )
    _assert_fail_closed(step)
    assert step.intermediate_values == {}


def test_all_legacy_pass_cases_are_blocked() -> None:
    """Every formerly-PASSing branch (h/4, 6*d_b, 5*d_b, 150 mm) is blocked."""
    legacy_pass_cases = (
        # (h, d_b, f_y, bundled, provided) — formerly exercising each term.
        (600.0, 100.0, 420.0, False, 150.0),  # h/4 governs (150)
        (800.0, 20.0, 420.0, False, 120.0),   # 6*d_b governs (120)
        (800.0, 25.0, 420.0, False, 150.0),   # 150 mm governs
        (500.0, 20.0, 520.0, False, 100.0),   # 5*d_b governs (100)
        (500.0, 20.0, 420.0, False, 100.0),   # well below limit
    )
    for h, d_b, fy, bundled, provided in legacy_pass_cases:
        step = evaluate_seismic_tie_spacing_high(
            section_height_mm=h,
            smallest_longitudinal_bar_diameter_mm=d_b,
            longitudinal_yield_strength_mpa=fy,
            is_bundled=bundled,
            provided_center_to_center_spacing_mm=provided,
        )
        _assert_fail_closed(step)
        assert step.outcome is not EvaluationOutcome.PASS


def test_all_legacy_fail_cases_are_blocked() -> None:
    """Formerly-FAILing cases are blocked too (blocked is never restated as FAIL)."""
    legacy_fail_cases = (
        (500.0, 20.0, 420.0, False, 130.0),
        (500.0, 20.0, 520.0, False, 101.0),
    )
    for h, d_b, fy, bundled, provided in legacy_fail_cases:
        step = evaluate_seismic_tie_spacing_high(
            section_height_mm=h,
            smallest_longitudinal_bar_diameter_mm=d_b,
            longitudinal_yield_strength_mpa=fy,
            is_bundled=bundled,
            provided_center_to_center_spacing_mm=provided,
        )
        _assert_fail_closed(step)
        assert step.outcome is not EvaluationOutcome.FAIL


def test_previously_blocked_branches_still_blocked_at_the_gate() -> None:
    """The unverified f_y gap and bundled-520 branches are blocked either way.

    These used to return their own SEISMIC_TIE_H_* diagnostics; the status gate
    now fires first, so the specific branch diagnostics are unreachable. The
    fail-closed outcome is unchanged.
    """
    cases = (
        # f_y = 450 MPa: between the 420 and 520 MPa verified branches
        dict(section_height_mm=500.0, smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=450.0, is_bundled=False,
             provided_center_to_center_spacing_mm=100.0),
        # f_y = 480 MPa: same gap
        dict(section_height_mm=500.0, smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=480.0, is_bundled=False,
             provided_center_to_center_spacing_mm=100.0),
        # bundled bars at f_y = 520 MPa: excluded from the 5*d_b branch
        dict(section_height_mm=500.0, smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=520.0, is_bundled=True,
             provided_center_to_center_spacing_mm=100.0),
    )
    for kwargs in cases:
        step = evaluate_seismic_tie_spacing_high(**kwargs)
        _assert_fail_closed(step)


def test_missing_and_invalid_inputs_are_blocked_at_the_gate() -> None:
    """Input-level guards are unreachable while the rule is blocked."""
    cases: tuple[dict[str, Any], ...] = (
        dict(smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=420.0, is_bundled=False,
             provided_center_to_center_spacing_mm=100.0),            # missing h
        dict(section_height_mm=500.0, longitudinal_yield_strength_mpa=420.0,
             is_bundled=False, provided_center_to_center_spacing_mm=100.0),  # missing d_b
        dict(section_height_mm=500.0, smallest_longitudinal_bar_diameter_mm=20.0,
             is_bundled=False, provided_center_to_center_spacing_mm=100.0),  # missing f_y
        dict(section_height_mm=500.0, smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=420.0,
             provided_center_to_center_spacing_mm=100.0),            # missing is_bundled
        dict(section_height_mm=500.0, smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=420.0, is_bundled=False),  # missing spacing
        dict(),                                                      # everything missing
        dict(section_height_mm=-1.0, smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=420.0, is_bundled=False,
             provided_center_to_center_spacing_mm=100.0),            # malformed
        dict(section_height_mm=float("inf"),
             smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=420.0, is_bundled=False,
             provided_center_to_center_spacing_mm=100.0),            # malformed
        dict(section_height_mm=500.0, smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=420.0, is_bundled=False,
             provided_center_to_center_spacing_mm=float("nan")),     # malformed
        dict(section_height_mm=500.0, smallest_longitudinal_bar_diameter_mm=20.0,
             longitudinal_yield_strength_mpa=420.0, is_bundled="yes",
             provided_center_to_center_spacing_mm=100.0),            # malformed
    )
    for kwargs in cases:
        step = evaluate_seismic_tie_spacing_high(**kwargs)
        _assert_fail_closed(step)


def test_mostofinejad_jurisdiction_also_blocked() -> None:
    step = evaluate_seismic_tie_spacing_high(
        section_height_mm=500.0,
        smallest_longitudinal_bar_diameter_mm=20.0,
        longitudinal_yield_strength_mpa=420.0,
        is_bundled=False,
        provided_center_to_center_spacing_mm=100.0,
        jurisdiction_mode=MOST,
    )
    _assert_fail_closed(step)


# ============================================================================
# Rule metadata and description sanity checks
# ============================================================================


def test_rule_description_records_source_clause_page_and_block() -> None:
    rule = RULE_BG_TRANS_SEISMIC_TIE_SPACING_HIGH_001
    assert "9-20-6-2-3-2" in rule.clause_or_equation
    assert "383" in rule.clause_or_equation
    assert "420" in rule.description
    assert "520" in rule.description
    assert "150" in rule.description
    assert "VERIFY_PENDING" in rule.description
    assert "BLOCKED" in rule.description
    assert "effective" in rule.description.lower()


def test_engine_module_docstring_mentions_clause_and_block() -> None:
    import beamgenius.engine.transverse_reinforcement_mabhas9 as mod

    assert mod.__doc__ is not None
    assert "BG-TRANS-SEISMIC-TIE-SPACING-HIGH-001" in mod.__doc__
    assert "VERIFY_PENDING" in mod.__doc__


def test_engine_constants_retained_for_reverification() -> None:
    """The source-confirmed numeric factors stay in place for re-promotion."""
    assert BG_TRANS_SEISMIC_TIE_H_QUARTER_HEIGHT_DIVISOR == 4.0
    assert BG_TRANS_SEISMIC_TIE_H_LONG_FACTOR_LOW_FY == 6.0
    assert BG_TRANS_SEISMIC_TIE_H_LONG_FACTOR_HIGH_FY == 5.0
    assert BG_TRANS_SEISMIC_TIE_H_FY_LOW_MPA == 420.0
    assert BG_TRANS_SEISMIC_TIE_H_FY_HIGH_MPA == 520.0
    assert BG_TRANS_SEISMIC_TIE_H_MAX_SPACING_MM == 150.0


def test_evaluator_docstring_states_blocked() -> None:
    doc = evaluate_seismic_tie_spacing_high.__doc__ or ""
    assert "BLOCKED" in doc
    assert "VERIFY_PENDING" in doc
