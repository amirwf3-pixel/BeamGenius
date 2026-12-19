"""Fail-closed tests for BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001.

Clause 9-20-5-2-3-2 (Printed p. 353 / PDF p. 373): tie spacing and diameter for
medium-ductility seismic moment frame beams.

Governance status (2026-10-18): VERIFY_PENDING, execution_allowed=False.

  The clause's first spacing limit is one-quarter of the source's *effective*
  section height («ارتفاع موثر مقطع»). Mabhas 9 does not define that quantity.
  Its own symbols/definitions section (9-2-2 علائم اختصاری, PDF pp. 36-37 /
  printed folios 16-17) defines h as the overall member height
  («ضخامت، ارتفاع یا عمق کلی یک عضو») and defines every effective section
  dimension as a depth («عمق موثر», e.g. d in the shear chapter), and contains
  no «ارتفاع موثر مقطع» entry. Because the implemented h/4 term is the more
  permissive of the plausible readings (h/4 > d/4 if the term means effective
  depth), the rule was demoted rather than guessed: executing it as verified
  could under-reinforce.

  The rule therefore deterministically returns UNVERIFIED_RULE_BLOCKED with
  diagnostic UNVERIFIED_STATUS_BLOCKED at the central gatekeeper, in every
  jurisdiction. It can never return PASS or FAIL.

Source-confirmed facts retained in the rule record (still valid, and still
needed if the rule is ever re-promoted):
  (الف) tie diameter >= 8 mm
  (ب) centre-to-centre spacing <= min(effective section height/4,
      8*d_b_long, 24*d_tie, 300 mm)

Verified source evidence (phase2f-source-442-472): the clause identity and the
300 mm limit were pixel-re-read on 2026-10-18 from the primary scan (PDF p. 373 /
printed folio 353). The clause token reads 9-20-5-2-3-2 (not 9-20-5-3) and the
limit reads ۳۰۰; the OCR's ۲۰۰ is the document's systematic Arabic-indic 3 -> 2
misread.

Legacy numeric expectations (kept for the record only — NOT reachable while the
rule is blocked; these were hand-verified against the visually re-verified clause
before the term was found to be undefined):

   h     d_b  d_tie  h/4  8*d_b  24*d_tie  300  min      provided          legacy
   600   30   12     150  240    288       300  150      150 / 100         PASS
   600   30   15     150  240    360       300  150      150               PASS
   1000  16   10     250  128    240       300  128      128               PASS
   800   25   8      200  200    192       300  192      192               PASS
   1600  40   15     400  320    360       300  300      250 / 300         PASS
   600   30   12     150  240    288       300  150      151               FAIL
   1600  40   15     400  320    360       300  300      301               FAIL
   600   30   7      150  240    168       300  150      (dia 7 < 8)       FAIL
"""

from __future__ import annotations

from typing import Any

from beamgenius.domain.enums import EvaluationOutcome, JurisdictionMode
from beamgenius.engine.transverse_reinforcement_mabhas9 import (
    BG_TRANS_SEISMIC_TIE_M_LONG_FACTOR,
    BG_TRANS_SEISMIC_TIE_M_MAX_SPACING_MM,
    BG_TRANS_SEISMIC_TIE_M_MIN_TIE_DIA_MM,
    BG_TRANS_SEISMIC_TIE_M_QUARTER_HEIGHT_DIVISOR,
    BG_TRANS_SEISMIC_TIE_M_TIE_FACTOR,
    evaluate_seismic_tie_spacing_medium,
)
from beamgenius.registry.catalog import (
    RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001,
    get_rule,
    list_blocked_rules,
    list_mabhas9_executable_rules,
)
from beamgenius.registry.gatekeeper import evaluate_rule_gate

MOST = JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY
RULE_ID = "BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001"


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
    assert rule.pdf_page == 373
    assert rule.printed_page == 353
    assert "9-20-5-2-3-2" in rule.clause_or_equation
    assert "373" in rule.clause_or_equation


def test_rule_clause_identifier_is_9_20_5_2_3_2() -> None:
    """Regression guard: the medium tie clause is 9-20-5-2-3-2, not 9-20-5-3.

    Pixel re-read of the primary scan, PDF p. 373 / printed folio 353, token
    line at y~584.6: the visual glyph groups (left to right) are ۲ ۳ ۲ ۵ ۲۰ ۹,
    which read right-to-left as clause 9-20-5-2-3-2. The earlier identifier
    9-20-5-3 (three groups) was wrong.
    """
    rule = RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001
    assert "9-20-5-2-3-2" in rule.clause_or_equation
    assert "9-20-5-3" not in rule.clause_or_equation


def test_max_spacing_constant_is_300mm_not_200mm() -> None:
    """Regression guard: the source prints ۳۰۰ (300 mm), not 200 mm.

    The 200 mm value came from the OCR navigation aid, which misreads the
    document's Arabic-indic ۳ as ۲ throughout. The primary-scan pixel re-read
    of PDF p. 373 / printed folio 353 settles the 4th spacing limit as 300 mm.
    """
    assert BG_TRANS_SEISMIC_TIE_M_MAX_SPACING_MM == 300.0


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

    h=600 with a 150 mm spacing previously PASSed because h/4 = 150 governed.
    That is exactly the outcome that would silently accept the unresolved
    quantity, so it must now be blocked. This test fails if the rule is
    re-promoted to executable without resolving the effective-height term.
    """
    step = evaluate_seismic_tie_spacing_medium(
        section_height_mm=600.0,
        longitudinal_bar_diameter_mm=30.0,
        tie_diameter_mm=15.0,
        provided_spacing_mm=150.0,
    )
    _assert_fail_closed(step)
    assert step.intermediate_values == {}


def test_spacing_250mm_is_blocked_not_passed() -> None:
    """Under the old OCR-derived 200 mm limit a 250 mm spacing FAILed; the
    source limit is 300 mm, so it PASSed — and now it must be blocked."""
    step = evaluate_seismic_tie_spacing_medium(
        section_height_mm=1600.0,
        longitudinal_bar_diameter_mm=40.0,
        tie_diameter_mm=15.0,
        provided_spacing_mm=250.0,
    )
    _assert_fail_closed(step)


def test_all_legacy_pass_cases_are_blocked() -> None:
    """Every formerly-PASSing branch (h/4, 8*d_b, 24*d_tie, 300 mm) is blocked."""
    legacy_pass_cases = (
        # (h, d_b, d_tie, provided) — formerly exercising each governing term.
        (600.0, 30.0, 15.0, 150.0),   # h/4 governs (150)
        (1000.0, 16.0, 10.0, 128.0),  # 8*d_b governs (128)
        (800.0, 25.0, 8.0, 192.0),    # 24*d_tie governs (192)
        (1600.0, 40.0, 15.0, 300.0),  # 300 mm governs
        (600.0, 30.0, 12.0, 100.0),   # well below limit
    )
    for h, d_b, d_tie, provided in legacy_pass_cases:
        step = evaluate_seismic_tie_spacing_medium(
            section_height_mm=h,
            longitudinal_bar_diameter_mm=d_b,
            tie_diameter_mm=d_tie,
            provided_spacing_mm=provided,
        )
        _assert_fail_closed(step)
        assert step.outcome is not EvaluationOutcome.PASS


def test_all_legacy_fail_cases_are_blocked() -> None:
    """Formerly-FAILing cases are blocked too (blocked is never restated as FAIL)."""
    legacy_fail_cases = (
        (600.0, 30.0, 12.0, 151.0),   # spacing exceeded h/4 limit
        (1600.0, 40.0, 15.0, 301.0),  # spacing exceeded 300 mm limit
        (600.0, 30.0, 7.0, 150.0),    # tie diameter below 8 mm
        (600.0, 30.0, 7.99, 150.0),   # tie diameter just below minimum
    )
    for h, d_b, d_tie, provided in legacy_fail_cases:
        step = evaluate_seismic_tie_spacing_medium(
            section_height_mm=h,
            longitudinal_bar_diameter_mm=d_b,
            tie_diameter_mm=d_tie,
            provided_spacing_mm=provided,
        )
        _assert_fail_closed(step)
        assert step.outcome is not EvaluationOutcome.FAIL


def test_missing_and_invalid_inputs_are_blocked_at_the_gate() -> None:
    """Input-level guards are unreachable while the rule is blocked.

    Missing inputs used to give MISSING_* diagnostics and malformed inputs used
    to give INVALID_INPUT. The status gate now fires first, so all of these are
    UNVERIFIED_RULE_BLOCKED — the guard never sees the values.
    """
    cases = (
        dict(longitudinal_bar_diameter_mm=30.0, tie_diameter_mm=12.0,
             provided_spacing_mm=150.0),                      # missing h
        dict(section_height_mm=600.0, tie_diameter_mm=12.0,
             provided_spacing_mm=150.0),                      # missing d_b
        dict(section_height_mm=600.0, longitudinal_bar_diameter_mm=30.0,
             provided_spacing_mm=150.0),                      # missing d_tie
        dict(section_height_mm=600.0, longitudinal_bar_diameter_mm=30.0,
             tie_diameter_mm=12.0),                           # missing spacing
        dict(),                                               # everything missing
        dict(section_height_mm=-1.0, longitudinal_bar_diameter_mm=30.0,
             tie_diameter_mm=12.0, provided_spacing_mm=150.0),  # malformed
        dict(section_height_mm=float("inf"), longitudinal_bar_diameter_mm=30.0,
             tie_diameter_mm=12.0, provided_spacing_mm=150.0),  # malformed
        dict(section_height_mm=600.0, longitudinal_bar_diameter_mm=30.0,
             tie_diameter_mm=12.0, provided_spacing_mm=float("nan")),  # malformed
    )
    for kwargs in cases:
        step = evaluate_seismic_tie_spacing_medium(**kwargs)
        _assert_fail_closed(step)


def test_mostofinejad_jurisdiction_also_blocked() -> None:
    step = evaluate_seismic_tie_spacing_medium(
        section_height_mm=600.0,
        longitudinal_bar_diameter_mm=30.0,
        tie_diameter_mm=12.0,
        provided_spacing_mm=150.0,
        jurisdiction_mode=MOST,
    )
    _assert_fail_closed(step)


# ============================================================================
# Metadata / documentation sanity
# ============================================================================


def test_rule_description_records_source_clause_page_and_block() -> None:
    rule = RULE_BG_TRANS_SEISMIC_TIE_SPACING_MEDIUM_001
    assert "9-20-5-2-3-2" in rule.clause_or_equation
    assert "373" in rule.clause_or_equation
    assert "8" in rule.description  # min tie diameter
    assert "300" in rule.description  # max spacing
    assert "VERIFY_PENDING" in rule.description
    assert "effective" in rule.description.lower()


def test_engine_module_docstring_mentions_clause_and_block() -> None:
    """The engine module docstring should reference the clause and its block."""
    import beamgenius.engine.transverse_reinforcement_mabhas9 as mod

    assert mod.__doc__ is not None
    assert "BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001" in mod.__doc__
    assert "VERIFY_PENDING" in mod.__doc__


def test_engine_constants_retained_for_reverification() -> None:
    """The source-confirmed numeric factors stay in place for re-promotion."""
    assert BG_TRANS_SEISMIC_TIE_M_MIN_TIE_DIA_MM == 8.0
    assert BG_TRANS_SEISMIC_TIE_M_QUARTER_HEIGHT_DIVISOR == 4.0
    assert BG_TRANS_SEISMIC_TIE_M_LONG_FACTOR == 8.0
    assert BG_TRANS_SEISMIC_TIE_M_TIE_FACTOR == 24.0


def test_evaluator_docstring_states_blocked() -> None:
    doc = evaluate_seismic_tie_spacing_medium.__doc__ or ""
    assert "BLOCKED" in doc
    assert "VERIFY_PENDING" in doc


# ============================================================================
# Regression — general (non-seismic) tie spacing rule still works
# ============================================================================


def test_general_tie_spacing_rule_still_executable() -> None:
    """Ensure the non-seismic rule BG-TRANS-TIE-SPACING-001 is unaffected."""
    from beamgenius.engine.transverse_reinforcement_mabhas9 import evaluate_tie_spacing

    step = evaluate_tie_spacing(
        provided_center_to_center_spacing_mm=100.0,
        provided_clear_spacing_mm=80.0,
        aggregate_size_mm=19.0,
        longitudinal_bar_diameter_mm=16.0,
        transverse_bar_diameter_mm=10.0,
        smallest_member_dimension_mm=200.0,
    )
    assert step.outcome in (
        EvaluationOutcome.PASS,
        EvaluationOutcome.FAIL,
    )
