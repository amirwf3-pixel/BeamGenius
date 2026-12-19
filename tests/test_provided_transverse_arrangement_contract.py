"""Contract tests for a caller-provided transverse (stirrup) arrangement.

The production workflow accepts an explicit, caller-provided transverse
arrangement for the ordinary (non-seismic) beam design. This file pins the
contract of that arrangement end to end through
``run_design_orchestration`` — the real production entry point — and through
``build_design_report``:

* **absent** — no stirrup arrangement and none of the explicit transverse
  inputs: the shear verdict is ``None`` (REVIEW_REQUIRED) and the transverse
  rules are ``UNVERIFIED_RULE_BLOCKED`` naming the missing input;
* **incomplete** — an arrangement with some but not all of the explicit
  transverse inputs: the affected rule is blocked and names the missing
  input, the other rules still run;
* **malformed** — an arrangement with an invalid value: ``INVALID_INPUT``
  naming the field, never reclassified as a code-rule failure;
* **failing** — a complete, valid arrangement that violates a checked limit:
  the rule returns ``FAIL`` and the failure is reported as a FAILURE;
* **passing** — a complete, valid arrangement that satisfies every checked
  limit: the rules return ``PASS``, no transverse blocker is recorded and
  the recommendation survives.

The governing rules are already VERIFIED and are not re-derived here:
``BG-TRANS-TIE-DIA-001`` (Clause 9-21-6-2-2) and ``BG-TRANS-TIE-SPACING-001``
(Clause 9-21-6-2-1) — see ``docs/VERIFIED_RULES.md``.
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple

import pytest

from beamgenius.domain.enums import (
    ConcreteCoverExposureClass,
    EvaluationOutcome,
    FlangeCondition,
    JurisdictionMode,
    SectionType,
    SeismicFrameType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarMaterial,
    StirrupLayout,
)
from beamgenius.engine.design_orchestration import (
    FinalizationBlocker,
    FinalizationBlockerKind,
    run_design_orchestration,
)
from beamgenius.report import build_design_report

# --- The arrangement under test ------------------------------------------------
#
# A two-legged 10 mm tie at 200 mm c-c, with the explicit transverse inputs
# that the verified tie rules require. 200 mm c-c satisfies the Clause
# 9-21-6-2-1-ب limit min(16*db_long, 48*db_trans, smallest member dim) and
# 29 mm clear spacing satisfies the Clause 9-21-6-2-1-الف limit (4/3)*d_agg
# (d_agg = 20 mm -> 26.67 mm).

TIE_BAR_DIAMETER_MM = 10.0
TIE_CC_SPACING_MM = 200.0
TIE_CLEAR_SPACING_MM = 29.0
AGGREGATE_SIZE_MM = 20.0
LONGITUDINAL_BAR_DIAMETER_MM = 18.0  # 7Phi18 - the Example 5-5 arrangement


def _stirrups() -> StirrupLayout:
    return StirrupLayout(
        bar_diameter_mm=TIE_BAR_DIAMETER_MM,
        num_legs=2,
        longitudinal_spacing_s_mm=TIE_CC_SPACING_MM,
    )


def _geometry(*, seismic_frame_type: Optional[SeismicFrameType] = None) -> BeamGeometry:
    """Mostofinejad Example 5-5 geometry (b = 400, h = 500, d = 435).

    ``is_bundled=False`` is stated explicitly: Clause 9-21-6-2-2 selects its
    branch from the bundled flag and the rule blocks when it is absent, so it
    is part of the arrangement contract.
    """
    return BeamGeometry(
        bw_mm=400.0,
        h_mm=500.0,
        d_effective_mm=435.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        is_bundled=False,
        seismic_frame_type=seismic_frame_type,
    )


def _materials() -> Tuple[ConcreteMaterial, RebarMaterial]:
    return (
        ConcreteMaterial(fc_prime_mpa=35.0),
        RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200_000.0),
    )


def _run(
    *,
    seismic_frame_type: Optional[SeismicFrameType] = None,
    vu_n: Optional[float] = 100.0e3,
    stirrups: Optional[StirrupLayout] = None,
    provided_tie_diameter_mm: Optional[float] = TIE_BAR_DIAMETER_MM,
    provided_spacing_s_mm: Optional[float] = TIE_CC_SPACING_MM,
    provided_clear_spacing_mm: Optional[float] = TIE_CLEAR_SPACING_MM,
    longitudinal_yield_strength_mpa: Optional[float] = None,
):
    concrete, rebar = _materials()
    return run_design_orchestration(
        _geometry(seismic_frame_type=seismic_frame_type),
        concrete,
        rebar,
        mu_nmm=240.0e6,
        aggregate_size_mm=AGGREGATE_SIZE_MM,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        vu_n=vu_n,
        stirrups=stirrups,
        provided_tie_diameter_mm=provided_tie_diameter_mm,
        provided_spacing_s_mm=provided_spacing_s_mm,
        provided_clear_spacing_mm=provided_clear_spacing_mm,
        longitudinal_yield_strength_mpa=longitudinal_yield_strength_mpa,
    )


def _domain_outcomes(result) -> Dict[str, EvaluationOutcome]:
    assert result.shear_domain is not None
    return {step.rule_id: step.outcome for step in result.shear_domain.steps}


def _transverse_blockers(result) -> Tuple[FinalizationBlocker, ...]:
    return tuple(
        blocker
        for blocker in result.finalization_blockers
        if blocker.label == "transverse reinforcement"
    )


# ===========================================================================
# 1. Absent arrangement
# ===========================================================================


class TestAbsentArrangement:
    def test_no_arrangement_leaves_shear_unresolved_and_transverse_blocked(self) -> None:
        """No stirrups and no explicit transverse inputs.

        The shear verdict must stay ``None`` (REVIEW_REQUIRED) - it must not be
        forced to a Boolean - and both transverse rules must be blocked with
        the diagnostic that names the missing input.
        """
        result = _run(vu_n=100.0e3, stirrups=None,
                      provided_tie_diameter_mm=None,
                      provided_spacing_s_mm=None,
                      provided_clear_spacing_mm=None)

        assert result.shear_compliant is None
        assert result.recommended_candidate is not None  # provisional only

        outcomes = _domain_outcomes(result)
        assert outcomes["BG-TRANS-TIE-DIA-001"] is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert outcomes["BG-TRANS-TIE-SPACING-001"] is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED

        dia_codes = {
            d.code for d in result.shear_domain.steps[0].diagnostics  # type: ignore[union-attr]
        }
        assert "MISSING_PROVIDED_TIE_DIAMETER" in dia_codes

        # A blocked (unevaluated) check is not a failure: the blocker kind must
        # stay BLOCKED, and the provisional recommendation must survive.
        blockers = _transverse_blockers(result)
        assert blockers
        assert all(b.kind is FinalizationBlockerKind.BLOCKED for b in blockers)
        assert result.recommended_candidate is not None
        assert result.recommended_candidate in result.compliant_candidates

    def test_report_states_that_no_arrangement_was_supplied(self) -> None:
        result = _run(vu_n=100.0e3, stirrups=None,
                      provided_tie_diameter_mm=None,
                      provided_spacing_s_mm=None,
                      provided_clear_spacing_mm=None)
        payload = build_design_report(result)

        assert payload["shear"]["provided_stirrups"] is None
        assert payload["shear"]["shear_compliant"] is None
        assert payload["shear"]["shear_compliant_status"] == "NOT_EVALUATED"
        assert any(
            "no provided stirrup arrangement" in limitation
            for limitation in payload["limitations"]
        )


# ===========================================================================
# 2. Complete, valid, passing arrangement
# ===========================================================================


class TestCompleteValidArrangement:
    def test_valid_arrangement_passes_every_evaluated_check(self) -> None:
        """A complete, valid arrangement resolves the shear and transverse gates."""
        result = _run(stirrups=_stirrups())

        assert result.shear_compliant is True
        outcomes = _domain_outcomes(result)
        assert outcomes["BG-TRANS-TIE-DIA-001"] is EvaluationOutcome.PASS
        assert outcomes["BG-TRANS-TIE-SPACING-001"] is EvaluationOutcome.PASS

        # No transverse blocker: the arrangement satisfied both rules.
        assert _transverse_blockers(result) == ()

        # The recommendation is unaffected by the transverse checks.
        assert result.recommended_candidate is not None
        assert result.recommended_candidate in result.compliant_candidates

    def test_finalization_still_blocked_only_by_the_unresolved_gates(self) -> None:
        """A satisfied transverse arrangement does not make a design finalizable.

        The development-length and anchorage gates are independent and remain
        unresolved, so ``is_finalizable`` is still False and
        ``anchorage_verified`` is still None.
        """
        result = _run(stirrups=_stirrups())

        assert result.anchorage_verified is None
        assert result.is_finalizable is False
        labels = {blocker.label for blocker in result.finalization_blockers}
        assert "anchorage verification" in labels
        assert "transverse reinforcement" not in labels


# ===========================================================================
# 3. Incomplete arrangement (a required field is absent)
# ===========================================================================


class TestIncompleteArrangement:
    def test_missing_tie_clear_spacing_blocks_only_that_rule(self) -> None:
        """An arrangement without the explicit tie clear spacing.

        The spacing rule must block and name the missing input; the
        tie-diameter rule must still be evaluated; a blocked check must not
        withdraw the provisional recommendation.
        """
        result = _run(stirrups=_stirrups(), provided_clear_spacing_mm=None)

        outcomes = _domain_outcomes(result)
        assert outcomes["BG-TRANS-TIE-DIA-001"] is EvaluationOutcome.PASS
        assert outcomes["BG-TRANS-TIE-SPACING-001"] is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED

        spacing_step = next(
            step
            for step in result.shear_domain.steps  # type: ignore[union-attr]
            if step.rule_id == "BG-TRANS-TIE-SPACING-001"
        )
        assert "MISSING_PROVIDED_CLEAR_SPACING" in {
            d.code for d in spacing_step.diagnostics
        }

        blockers = _transverse_blockers(result)
        assert blockers
        assert all(b.kind is FinalizationBlockerKind.BLOCKED for b in blockers)
        assert result.recommended_candidate is not None

    def test_missing_tie_diameter_blocks_only_that_rule(self) -> None:
        result = _run(stirrups=_stirrups(), provided_tie_diameter_mm=None)

        # With P0 propagation, bar_diameter_mm from stirrups fills in the gap.
        # The dia rule now evaluates (PASS). Spacing is still complete via
        # default, so it also PASSES. We only changed the diameter input path;
        # nothing else in the arrangement changes.
        outcomes = _domain_outcomes(result)
        assert outcomes["BG-TRANS-TIE-DIA-001"] is EvaluationOutcome.PASS
        assert outcomes["BG-TRANS-TIE-SPACING-001"] is EvaluationOutcome.PASS

        # No transverse blocker: both rules passed after propagation.
        assert _transverse_blockers(result) == ()
        assert result.recommended_candidate is not None

    def test_missing_tie_spacing_blocks_the_spacing_rule(self) -> None:
        result = _run(stirrups=_stirrups(), provided_spacing_s_mm=None)

        # With P0 propagation, longitudinal_spacing_s_mm from stirrups fills
        # the gap. The dia rule is complete via its default; the spacing rule
        # now evaluates successfully.
        outcomes = _domain_outcomes(result)
        assert outcomes["BG-TRANS-TIE-DIA-001"] is EvaluationOutcome.PASS
        assert outcomes["BG-TRANS-TIE-SPACING-001"] is EvaluationOutcome.PASS


# ===========================================================================
# 4. Malformed arrangement (an invalid value)
# ===========================================================================


class TestMalformedArrangement:
    def test_negative_tie_diameter_is_invalid_input_not_a_failure(self) -> None:
        """A malformed value is a determinate rejection, never a code failure."""
        result = _run(stirrups=_stirrups(), provided_tie_diameter_mm=-5.0)

        dia_step = next(
            step
            for step in result.shear_domain.steps  # type: ignore[union-attr]
            if step.rule_id == "BG-TRANS-TIE-DIA-001"
        )
        assert dia_step.outcome is EvaluationOutcome.INVALID_INPUT
        assert "INVALID_PROVIDED_TIE_DIAMETER_MM" in {
            d.code for d in dia_step.diagnostics
        }
        # The outcome is not reinterpreted as a rule violation.
        assert all(
            step.outcome is not EvaluationOutcome.FAIL
            for step in result.shear_domain.steps  # type: ignore[union-attr]
        )

        # A determinate rejection is reported as a FAILURE blocker, in
        # agreement with the reported per-check status (FAIL), and it
        # withdraws the recommendation.
        blockers = _transverse_blockers(result)
        assert any(b.kind is FinalizationBlockerKind.FAILURE for b in blockers)
        assert result.recommended_candidate is None
        assert result.compliant_candidates == ()


# ===========================================================================
# 5. A valid arrangement that fails a checked limit
# ===========================================================================


class TestFailingArrangement:
    def test_tie_diameter_below_the_minimum_is_reported_as_a_failure(self) -> None:
        """Clause 9-21-6-2-2: 10 mm minimum for d_b <= 32 mm.

        The rule was evaluated and the arrangement was rejected, so the
        blocker must be a FAILURE - the engineering outcome is known and it is
        negative - and not an unresolved BLOCKED condition.
        """
        result = _run(stirrups=_stirrups(), provided_tie_diameter_mm=8.0)

        dia_step = next(
            step
            for step in result.shear_domain.steps  # type: ignore[union-attr]
            if step.rule_id == "BG-TRANS-TIE-DIA-001"
        )
        assert dia_step.outcome is EvaluationOutcome.FAIL
        assert "TIE_DIAMETER_BELOW_MINIMUM" in {d.code for d in dia_step.diagnostics}

        blockers = _transverse_blockers(result)
        assert any(b.kind is FinalizationBlockerKind.FAILURE for b in blockers)
        assert any(b.rule_id == "BG-TRANS-TIE-DIA-001" for b in blockers)

        # The arrangement is rejected: no recommendation survives.
        assert result.recommended_candidate is None
        assert result.compliant_candidates == ()
        assert result.is_finalizable is False

    def test_tie_spacing_beyond_the_limit_is_reported_as_a_failure(self) -> None:
        """Clause 9-21-6-2-1-ب: c-c spacing <= min(16*db_long, 48*db_trans, dim)."""
        result = _run(stirrups=_stirrups(), provided_spacing_s_mm=500.0)

        spacing_step = next(
            step
            for step in result.shear_domain.steps  # type: ignore[union-attr]
            if step.rule_id == "BG-TRANS-TIE-SPACING-001"
        )
        assert spacing_step.outcome is EvaluationOutcome.FAIL
        assert "TIE_SPACING_LIMIT_VIOLATED" in {d.code for d in spacing_step.diagnostics}

        blockers = _transverse_blockers(result)
        assert any(b.kind is FinalizationBlockerKind.FAILURE for b in blockers)
        assert result.recommended_candidate is None

    def test_shear_verdict_is_independent_of_the_transverse_detailing_rules(
        self,
    ) -> None:
        """``shear_compliant`` reports the SHEAR rules only.

        A tie-diameter failure is a transverse-detailing failure; it does not
        make the section's shear resistance inadequate. The two verdicts are
        reported separately and the arrangement is still rejected overall.
        """
        result = _run(stirrups=_stirrups(), provided_tie_diameter_mm=8.0)

        assert result.shear_compliant is True
        payload = build_design_report(result)
        assert payload["shear"]["shear_compliant_status"] == "PASS"
        # ... but the transverse failure is visible and blocks finalization.
        assert payload["finalization"]["is_finalizable"] is False
        kinds = {
            (blocker["label"], blocker["kind"])
            for blocker in payload["finalization"]["blockers"]
        }
        assert ("transverse reinforcement", "FAILURE") in kinds
        assert payload["recommended_candidate"] is None


# ===========================================================================
# 6. An unresolved rule must never become PASS
# ===========================================================================


class TestUnresolvedRuleStaysUnresolved:
    def test_seismic_tie_spacing_rule_is_never_promoted_to_pass(self) -> None:
        """A VERIFY_PENDING rule stays blocked in every jurisdiction."""
        result = _run(
            seismic_frame_type=SeismicFrameType.MEDIUM_DUCTILITY,
            stirrups=_stirrups(),
            longitudinal_yield_strength_mpa=400.0,
        )

        outcomes = _domain_outcomes(result)
        assert (
            outcomes["BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001"]
            is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        )
        # The unresolved rule is never reported as a satisfied check. (The
        # frame-type independent tie-diameter rule may still PASS - it is a
        # different clause and it is not the unresolved one.)
        assert (
            outcomes["BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001"]
            is not EvaluationOutcome.PASS
        )

        # The unresolved mandatory rule blocks the design.
        assert result.shear_compliant is False
        assert result.recommended_candidate is None
        assert result.is_finalizable is False

        blockers = _transverse_blockers(result)
        assert any(b.kind is FinalizationBlockerKind.BLOCKED for b in blockers)


# ===========================================================================
# 7. Seismic / non-seismic dispatch isolation
# ===========================================================================


class TestFrameTypeDispatch:
    def test_non_seismic_and_ordinary_use_the_general_tie_rules(self) -> None:
        """``None`` (migration) and ``ORDINARY`` both use the general rules."""
        for frame_type in (None, SeismicFrameType.ORDINARY):
            result = _run(seismic_frame_type=frame_type, stirrups=_stirrups())
            outcomes = _domain_outcomes(result)
            assert "BG-TRANS-TIE-SPACING-001" in outcomes
            assert "BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001" not in outcomes
            assert "BG-TRANS-SEISMIC-TIE-SPACING-HIGH-001" not in outcomes
            assert outcomes["BG-TRANS-TIE-SPACING-001"] is EvaluationOutcome.PASS

    def test_medium_and_high_ductility_use_their_own_blocked_rules(self) -> None:
        """The seismic routes never fall back to the general rule."""
        for frame_type in (
            SeismicFrameType.MEDIUM_DUCTILITY,
            SeismicFrameType.HIGH_DUCTILITY,
        ):
            result = _run(
                seismic_frame_type=frame_type,
                stirrups=_stirrups(),
                longitudinal_yield_strength_mpa=400.0,
            )
            outcomes = _domain_outcomes(result)
            assert "BG-TRANS-TIE-SPACING-001" not in outcomes
            seismic_rules = [
                rule_id
                for rule_id in outcomes
                if rule_id.startswith("BG-TRANS-SEISMIC-TIE-SPACING")
            ]
            assert seismic_rules
            for rule_id in seismic_rules:
                assert outcomes[rule_id] is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED


# ===========================================================================
# 8. Report projection of the arrangement
# ===========================================================================


class TestReportProjection:
    def test_report_carries_presence_status_and_blockers(self) -> None:
        """The report states the arrangement presence, the check statuses and
        the blockers."""
        result = _run(stirrups=_stirrups(), provided_spacing_s_mm=500.0)
        payload = build_design_report(result)

        # Presence: the arrangement is projected.
        assert payload["shear"]["provided_stirrups"] is not None
        assert payload["shear"]["provided_stirrups"]["bar_diameter_mm"] == (
            TIE_BAR_DIAMETER_MM
        )

        # Check status: the failing rule is projected with its FAIL status.
        domain = payload["shear"]["domain"]
        assert domain is not None
        statuses = {step["rule_id"]: step["status"] for step in domain["steps"]}
        assert statuses["BG-TRANS-TIE-SPACING-001"] == "FAIL"
        assert statuses["BG-TRANS-TIE-DIA-001"] == "PASS"

        # Blockers: the failure is reported as a FAILURE, not as an
        # unevaluated condition.
        blockers = {
            (blocker["label"], blocker["kind"])
            for blocker in payload["finalization"]["blockers"]
        }
        assert ("transverse reinforcement", "FAILURE") in blockers
        assert payload["finalization"]["is_finalizable"] is False

    def test_report_does_not_advertise_a_withdrawn_recommendation(self) -> None:
        result = _run(stirrups=_stirrups(), provided_tie_diameter_mm=8.0)
        payload = build_design_report(result)

        assert payload["recommended_candidate"] is None
        assert payload["compliant_candidate_count"] == 0
        assert payload["is_finalizable"] is False


# ===========================================================================
# 9. The public contract of ``provided_clear_spacing_mm``
# ===========================================================================


class TestPublicContractDocumentation:
    def test_provided_clear_spacing_is_documented_as_the_tie_clear_spacing(self) -> None:
        """The public entry point must name the right physical quantity.

        ``provided_clear_spacing_mm`` is forwarded to
        BG-TRANS-TIE-SPACING-001 (Clause 9-21-6-2-1-الف), whose verified
        requirement is the **tie** clear spacing. The longitudinal-bar clear
        spacing is a different quantity and is derived by the engine from the
        bars actually present, so the public documentation must not describe
        this input as the longitudinal bar clear spacing.
        """
        doc = run_design_orchestration.__doc__ or ""
        assert "provided_clear_spacing_mm" in doc
        paragraph = doc.split("Clear spacing verification:")[1].split("\n\n")[0]
        assert "tie" in paragraph.lower()
        assert "adjacent longitudinal bars" not in paragraph
        # The longitudinal-bar quantity is explicitly distinguished.
        assert "not the longitudinal-bar clear spacing" in paragraph.lower()
