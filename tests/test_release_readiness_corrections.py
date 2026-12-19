"""Regression tests for the V1 release-readiness corrections (2026-10-23).

Each test in this module closes one confirmed defect from the independent
audit of the mixed-diameter / release-readiness work, and each is written so
that reverting the correction makes it fail.

Covered findings
----------------
**P0 — misleading development-length results**
(``engine.development_length_layout_mabhas9``)

* An **unknown bundling state** (``is_bundled=None``) must never produce a
  numeric development length, directly or through the public orchestration,
  for a uniform or a mixed-diameter layout. Only an explicit
  ``is_bundled=False`` unlocks the unbundled path.
* A **zero-count reinforcement group** is not a physical bar group: it must be
  rejected as ``INVALID_INPUT`` before its diameter can reach the layout
  description, the per-diameter evaluation or the governing-diameter choice.
* ``apply_k_tr=True`` must produce a **capability-specific** blocked
  diagnostic, not a set of unrelated missing-input diagnostics.
* **Malformed physical clear spacing** (non-finite, zero or negative) must be
  rejected as ``INVALID_INPUT`` consistently before the uniform/mixed
  delegation, and must not be confused with a valid-but-unsupported geometry.

**P1 — recommendation eligibility and finalization reporting**
(``report.py``, ``engine.design_orchestration``)

* ``unresolved_checks`` must not omit ``ENUMERATION``-scope blockers, and the
  report must never say that no unresolved condition remains while
  ``is_finalizable`` is ``False``.
* ``recommendation_status == "NONE"`` must not attribute run-level conditions
  to a recommendation that does not exist.
* The text report must not print ``is_finalizable`` twice.
* The mixed-layout development-length assumptions must be visible in the
  human-facing report.

**P1 — policy and technical disclosure**

* The multi-layer model-capability gate is documented against the *present*
  boundary: the current candidate enumerator produces single-layer candidates
  only, so the gate is not reachable as a selection-stage withholding
  mechanism today, while remaining functional for a multi-layer arrangement
  offered to it.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Optional, Sequence, Tuple

import pytest

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteWeightClass,
    EvaluationOutcome,
    SteelGradeClass,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.engine.design_orchestration import (
    candidate_recommendation_ineligibility_reason,
    run_design_orchestration,
)
from beamgenius.engine.development_length_layout_mabhas9 import (
    LAYOUT_BUNDLED_UNSUPPORTED,
    LAYOUT_BUNDLING_STATE_UNKNOWN,
    LAYOUT_INVALID_BUNDLING_STATE,
    LAYOUT_INVALID_CLEAR_SPACING,
    LAYOUT_INVALID_REBAR_GROUP,
    LAYOUT_K_TR_NOT_SUPPORTED,
    LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED,
    evaluate_layout_development_length,
)
from beamgenius.rebar.catalog import RebarCatalogCandidate
from beamgenius.report import (
    RECOMMENDATION_STATUS_NONE,
    RECOMMENDATION_STATUS_PROVISIONAL,
    build_design_report,
    design_report_text,
)


# ---------------------------------------------------------------------------
# Shared inputs
# ---------------------------------------------------------------------------

FY_MPA = 400.0
FC_MPA = 35.0
COVER_MM = 40.0
GAP_MM = 60.0

UNIFORM: Tuple[RebarGroup, ...] = (RebarGroup(bar_diameter_mm=20.0, bar_count=4),)
MIXED: Tuple[RebarGroup, ...] = (
    RebarGroup(bar_diameter_mm=16.0, bar_count=2),
    RebarGroup(bar_diameter_mm=25.0, bar_count=2),
)

_CLASSIFICATIONS = dict(
    steel_grade=SteelGradeClass.S400,
    concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    top_bar_placement=False,
)


def _evaluate(
    groups: Sequence[RebarGroup],
    *,
    is_bundled: Optional[bool] = False,
    clear_spacing_mm: Optional[float] = GAP_MM,
    apply_k_tr: bool = False,
):
    return evaluate_layout_development_length(
        groups=tuple(groups),
        clear_spacing_mm=clear_spacing_mm,
        concrete_cover_mm=COVER_MM,
        yield_stress_mpa=FY_MPA,
        concrete_strength_mpa=FC_MPA,
        **_CLASSIFICATIONS,
        apply_k_tr=apply_k_tr,
        is_bundled=is_bundled,
    )


def _geometry(**kwargs: object) -> BeamGeometry:
    base = dict(
        bw_mm=400.0,
        h_mm=500.0,
        d_effective_mm=435.0,
        clear_cover_mm=COVER_MM,
        stirrup_diameter_mm=10.0,
    )
    base.update(kwargs)
    return BeamGeometry(**base)  # type: ignore[arg-type]


def _run(geometry: BeamGeometry, **kwargs: object):
    return run_design_orchestration(
        geometry,
        ConcreteMaterial(fc_prime_mpa=FC_MPA),
        RebarMaterial(fy_mpa=FY_MPA),
        mu_nmm=240.0e6,
        aggregate_size_mm=20.0,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        **_CLASSIFICATIONS,  # type: ignore[arg-type]
        **kwargs,  # type: ignore[arg-type]
    )


def _codes(step) -> set:
    return {diagnostic.code for diagnostic in step.diagnostics}


@pytest.fixture(scope="module")
def both_scope_payload() -> dict:
    """A design run whose blockers span both scopes (DESIGN and ENUMERATION)."""
    result = _run(_geometry(is_bundled=False))
    assert result.recommended_candidate is not None
    return build_design_report(result)


@pytest.fixture(scope="module")
def mixed_layout_text() -> str:
    """The text report of a mixed-diameter search."""
    result = _run(_geometry(is_bundled=False), allow_mixed_two_sizes=True)
    assert any(len(candidate.groups) > 1 for candidate in result.candidates)
    return design_report_text(result)


# ===========================================================================
# P0-1 — an unknown bundling state fails closed
# ===========================================================================


class TestUnknownBundlingStateFailsClosed:
    """``is_bundled=None`` must never yield a numeric development length."""

    @pytest.mark.parametrize(
        "label,groups",
        [("uniform", UNIFORM), ("mixed", MIXED)],
        ids=["uniform", "mixed"],
    )
    def test_an_undeclared_bundling_state_blocks_with_no_numeric_result(
        self, label: str, groups: Tuple[RebarGroup, ...]
    ) -> None:
        step = _evaluate(groups, is_bundled=None)
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None
        assert LAYOUT_BUNDLING_STATE_UNKNOWN in _codes(step)
        # The diagnostic must name the missing/unknown state, not a geometry
        # limitation and not a missing material classification.
        message = step.diagnostics[0].message
        assert "is_bundled is None" in message
        assert "unknown or missing" in message

    @pytest.mark.parametrize(
        "label,groups",
        [("uniform", UNIFORM), ("mixed", MIXED)],
        ids=["uniform", "mixed"],
    )
    def test_an_explicitly_unbundled_layout_still_computes(
        self, label: str, groups: Tuple[RebarGroup, ...]
    ) -> None:
        """Negative control: the guard must not block a declared layout."""
        step = _evaluate(groups, is_bundled=False)
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.final_result is not None
        assert step.final_result > 0.0
        assert step.diagnostics == ()

    @pytest.mark.parametrize(
        "label,groups",
        [("uniform", UNIFORM), ("mixed", MIXED)],
        ids=["uniform", "mixed"],
    )
    def test_a_bundled_layout_keeps_its_existing_block(
        self, label: str, groups: Tuple[RebarGroup, ...]
    ) -> None:
        """``is_bundled=True`` keeps the pre-existing behaviour unchanged."""
        step = _evaluate(groups, is_bundled=True)
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None
        assert LAYOUT_BUNDLED_UNSUPPORTED in _codes(step)

    def test_the_unknown_state_outranks_nothing_that_would_compute(self) -> None:
        """The guard is not a warning attached to a computed result.

        A computed result must be impossible for an unknown bundling state:
        the step carries no numeric result at all, so no caller can read a
        value out of it.
        """
        step = _evaluate(UNIFORM, is_bundled=None)
        assert step.final_result is None
        assert "ld_layout_mm" not in step.intermediate_values

    def test_a_non_boolean_bundling_flag_is_malformed_input(self) -> None:
        step = _evaluate(UNIFORM, is_bundled="yes")  # type: ignore[arg-type]
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.final_result is None
        assert LAYOUT_INVALID_BUNDLING_STATE in _codes(step)

    def test_check_mode_orchestration_blocks_an_undeclared_layout(self) -> None:
        """The public check-mode path must not compute an undeclared layout."""
        result = _run(
            _geometry(tension_rebar_groups=(RebarGroup(18.0, 7),))
        )
        step = result.results[0].ld_check
        assert step is not None
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None
        assert LAYOUT_BUNDLING_STATE_UNKNOWN in _codes(step)

    def test_check_mode_orchestration_computes_a_declared_layout(self) -> None:
        """Negative control on the same public path."""
        result = _run(
            _geometry(
                tension_rebar_groups=(RebarGroup(18.0, 7),), is_bundled=False
            )
        )
        step = result.results[0].ld_check
        assert step is not None
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.final_result is not None

    def test_design_mode_orchestration_blocks_an_undeclared_layout(self) -> None:
        """In design mode the candidate geometry inherits the declaration."""
        result = _run(_geometry())
        assert result.results
        for cr in result.results:
            step = cr.ld_check
            assert step is not None
            assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
            assert step.final_result is None
            assert LAYOUT_BUNDLING_STATE_UNKNOWN in _codes(step)

    def test_design_mode_orchestration_computes_a_declared_layout(self) -> None:
        """Negative control: the recommendation is not suppressed by the guard."""
        result = _run(_geometry(is_bundled=False))
        assert result.recommended_candidate is not None
        recommended = next(
            cr for cr in result.results if cr.candidate is result.recommended_candidate
        )
        step = recommended.ld_check
        assert step is not None
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.final_result is not None


# ===========================================================================
# P0-2 — an invalid zero-count reinforcement group is rejected
# ===========================================================================


class TestInvalidZeroCountGroupIsRejected:
    """A zero-count group must not introduce a phantom diameter."""

    def test_a_zero_count_group_is_invalid_input(self) -> None:
        step = _evaluate(
            (RebarGroup(20.0, 4), RebarGroup(40.0, 0))
        )
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.final_result is None
        assert LAYOUT_INVALID_REBAR_GROUP in _codes(step)
        # The domain validator's own code is carried through.
        assert "INVALID_REBAR_COUNT" in _codes(step)

    def test_the_phantom_diameter_never_reaches_the_layout(self) -> None:
        """The rejected group cannot appear as a governing diameter.

        Nothing in the step may describe the layout as if the 40 mm group
        were a physical bar group: no per-diameter development length and no
        governing diameter is produced at all.
        """
        step = _evaluate((RebarGroup(20.0, 4), RebarGroup(40.0, 0)))
        assert step.final_result is None
        assert "governing_diameter_mm" not in step.intermediate_values
        assert not any(
            key.startswith("ld_diameter_") for key in step.intermediate_values
        )
        # The declared groups are recorded verbatim for diagnosis, including
        # the invalid one, so the rejection is auditable.
        assert "0x40mm" in str(step.normalized_inputs["declared_groups"])

    def test_a_negative_count_is_also_invalid_input(self) -> None:
        step = _evaluate((RebarGroup(20.0, -2),))
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert LAYOUT_INVALID_REBAR_GROUP in _codes(step)

    def test_public_check_mode_path_rejects_a_zero_count_group(self) -> None:
        result = _run(
            _geometry(
                tension_rebar_groups=(
                    RebarGroup(18.0, 7),
                    RebarGroup(40.0, 0),
                ),
                is_bundled=False,
            )
        )
        step = result.results[0].ld_check
        assert step is not None
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.final_result is None
        assert LAYOUT_INVALID_REBAR_GROUP in _codes(step)

    def test_public_path_does_not_let_a_zero_count_group_change_the_result(
        self,
    ) -> None:
        """Negative control: removing the phantom group is a no-op.

        The valid layout and the layout with the extra zero-count group must
        not both produce a number: only the valid one may, and the rejected
        one must be refused outright rather than silently normalised to the
        valid one.
        """
        valid = _run(
            _geometry(
                tension_rebar_groups=(RebarGroup(18.0, 7),), is_bundled=False
            )
        )
        with_phantom = _run(
            _geometry(
                tension_rebar_groups=(
                    RebarGroup(18.0, 7),
                    RebarGroup(40.0, 0),
                ),
                is_bundled=False,
            )
        )
        assert valid.results[0].ld_check.outcome is EvaluationOutcome.COMPUTED
        assert (
            with_phantom.results[0].ld_check.outcome
            is EvaluationOutcome.INVALID_INPUT
        )
        assert with_phantom.results[0].ld_check.final_result is None


# ===========================================================================
# P0-3 — unsupported K_tr behaviour is explicit
# ===========================================================================


class TestUnsupportedKTrIsExplicit:
    """``apply_k_tr=True`` is a capability limitation, not a missing input."""

    @pytest.mark.parametrize(
        "label,groups",
        [("uniform", UNIFORM), ("mixed", MIXED)],
        ids=["uniform", "mixed"],
    )
    def test_requesting_k_tr_blocks_with_its_own_code(
        self, label: str, groups: Tuple[RebarGroup, ...]
    ) -> None:
        step = _evaluate(groups, apply_k_tr=True)
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None
        assert LAYOUT_K_TR_NOT_SUPPORTED in _codes(step)

    @pytest.mark.parametrize(
        "label,groups",
        [("uniform", UNIFORM), ("mixed", MIXED)],
        ids=["uniform", "mixed"],
    )
    def test_the_k_tr_block_is_not_a_missing_input_report(
        self, label: str, groups: Tuple[RebarGroup, ...]
    ) -> None:
        """The diagnostic must name the capability, not absent transverse data."""
        step = _evaluate(groups, apply_k_tr=True)
        codes = _codes(step)
        assert not {code for code in codes if code.startswith("MISSING_")}
        message = " ".join(d.message for d in step.diagnostics)
        assert "does not implement K_tr" in message
        assert "capability limitation" in message

    @pytest.mark.parametrize(
        "label,groups",
        [("uniform", UNIFORM), ("mixed", MIXED)],
        ids=["uniform", "mixed"],
    )
    def test_the_supported_k_tr_zero_path_is_unchanged(
        self, label: str, groups: Tuple[RebarGroup, ...]
    ) -> None:
        """Negative control: the conservative K_tr = 0 path still computes."""
        step = _evaluate(groups, apply_k_tr=False)
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.final_result is not None

    def test_the_uniform_k_tr_zero_result_equals_the_per_bar_result(self) -> None:
        """K_tr = 0 is the verified per-bar path, unchanged bit for bit."""
        from beamgenius.engine.development_length_mabhas9 import (
            evaluate_dev_length_tension,
        )

        per_bar = evaluate_dev_length_tension(
            bar_diameter_mm=20.0,
            yield_stress_mpa=FY_MPA,
            concrete_strength_mpa=FC_MPA,
            concrete_cover_mm=COVER_MM,
            clear_spacing_mm=GAP_MM,
            apply_k_tr=False,
            apply_excess_reinforcement_reduction=False,
            **_CLASSIFICATIONS,
        )
        layout = _evaluate(UNIFORM, apply_k_tr=False)
        assert layout.final_result == pytest.approx(per_bar.final_result)


# ===========================================================================
# P0-4 — malformed physical clear spacing is normalised
# ===========================================================================


class TestMalformedClearSpacingIsNormalised:
    """Non-finite, zero or negative spacing is INVALID_INPUT, not a geometry."""

    @pytest.mark.parametrize("bad", [0.0, -5.0, float("nan"), float("inf")])
    @pytest.mark.parametrize(
        "label,groups",
        [("uniform", UNIFORM), ("mixed", MIXED)],
        ids=["uniform", "mixed"],
    )
    def test_malformed_spacing_is_invalid_input(
        self, bad: float, label: str, groups: Tuple[RebarGroup, ...]
    ) -> None:
        step = _evaluate(groups, clear_spacing_mm=bad)
        assert step.outcome is EvaluationOutcome.INVALID_INPUT
        assert step.final_result is None
        assert LAYOUT_INVALID_CLEAR_SPACING in _codes(step)

    def test_the_uniform_and_mixed_paths_agree(self) -> None:
        """The rejection happens before the delegation, so it is identical."""
        uniform = _evaluate(UNIFORM, clear_spacing_mm=-1.0)
        mixed = _evaluate(MIXED, clear_spacing_mm=-1.0)
        assert uniform.outcome is mixed.outcome
        assert _codes(uniform) == _codes(mixed)

    def test_a_missing_spacing_is_not_malformed(self) -> None:
        """``None`` stays a missing input, which blocks rather than errors."""
        step = _evaluate(UNIFORM, clear_spacing_mm=None)
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert LAYOUT_INVALID_CLEAR_SPACING not in _codes(step)
        assert "MISSING_CLEAR_SPACING_MM" in _codes(step)

    def test_a_valid_spacing_is_numerically_unchanged(self) -> None:
        """Negative control: the guard does not perturb valid arithmetic."""
        step = _evaluate(UNIFORM, clear_spacing_mm=GAP_MM)
        assert step.outcome is EvaluationOutcome.COMPUTED
        assert step.normalized_inputs["clear_spacing_mm"] == GAP_MM


# ===========================================================================
# Existing unsupported-geometry guards are not weakened
# ===========================================================================


class TestExistingGuardsAreNotWeakened:
    """The multi-layer and bundle guards keep their codes and precedence."""

    def test_a_multi_layer_layout_still_blocks_with_its_own_code(self) -> None:
        step = _evaluate(
            (
                RebarGroup(20.0, 4, layer_index=1),
                RebarGroup(20.0, 4, layer_index=2),
            )
        )
        assert step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
        assert step.final_result is None
        assert LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED in _codes(step)

    def test_the_multi_layer_guard_runs_before_the_bundling_guard(self) -> None:
        """Precedence is unchanged: geometry is reported before metadata."""
        step = _evaluate(
            (
                RebarGroup(20.0, 4, layer_index=1),
                RebarGroup(20.0, 4, layer_index=2),
            ),
            is_bundled=True,
        )
        assert LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED in _codes(step)


# ===========================================================================
# P1-1 / P1-2 — the recommendation status reports both scopes coherently
# ===========================================================================


class TestRecommendationStatusReportsBothScopes:
    """``unresolved_checks`` may not omit ENUMERATION-scope blockers."""

    def test_the_run_really_has_blockers_in_both_scopes(self, both_scope_payload: dict) -> None:
        """Precondition: the fixture exercises the defect."""
        by_scope = both_scope_payload["recommendation_status"][
            "run_unresolved_checks_by_scope"
        ]
        assert by_scope["DESIGN"]
        assert by_scope["ENUMERATION"]

    def test_each_scope_matches_the_authoritative_finalization_record(
        self, both_scope_payload: dict
    ) -> None:
        """The status record may not re-scope a blocker.

        ``finalization.blockers`` carries the scope the engine assigned; the
        status projection must group the *same* blockers under the *same*
        scopes. This is what makes "the enumeration scope is reported" a
        meaningful statement rather than a non-empty list.
        """
        status = both_scope_payload["recommendation_status"]
        for scope in ("DESIGN", "ENUMERATION"):
            expected = {
                blocker["label"]
                for blocker in both_scope_payload["finalization"]["blockers"]
                if blocker["scope"] == scope
            }
            assert (
                set(status["run_unresolved_checks_by_scope"][scope]) == expected
            ), scope
        # And the fixture genuinely contains a rejected-arrangement blocker,
        # so the assertion above is not vacuous.
        assert status["run_unresolved_checks_by_scope"]["ENUMERATION"]

    def test_the_status_is_provisional_and_not_finalizable(self, both_scope_payload: dict) -> None:
        status = both_scope_payload["recommendation_status"]
        assert status["status"] == RECOMMENDATION_STATUS_PROVISIONAL
        assert status["is_provisional"] is True
        assert status["is_finalizable"] is False

    def test_the_recommendation_specific_list_carries_the_design_scope(
        self, both_scope_payload: dict
    ) -> None:
        status = both_scope_payload["recommendation_status"]
        assert status["unresolved_checks"] == status[
            "run_unresolved_checks_by_scope"
        ]["DESIGN"]

    def test_the_enumeration_scope_is_reported_with_detail(self, both_scope_payload: dict) -> None:
        status = both_scope_payload["recommendation_status"]
        assert status["enumeration_blocker_count"] >= 1
        assert status["enumeration_blockers"]
        for blocker in status["enumeration_blockers"]:
            assert blocker["kind"] in {"FAILURE", "BLOCKED"}
            assert blocker["label"]
            assert blocker["count"] >= 1
            assert blocker["reason"]
        # Stable rule identifiers are preserved where the contract has them.
        assert any(blocker["rule_id"] for blocker in status["enumeration_blockers"])

    def test_no_unresolved_condition_is_ever_hidden(self, both_scope_payload: dict) -> None:
        """The invariant: not finalizable ⇒ at least one reported condition."""
        status = both_scope_payload["recommendation_status"]
        assert status["is_finalizable"] is False
        reported = (
            status["run_unresolved_checks_by_scope"]["DESIGN"]
            + status["run_unresolved_checks_by_scope"]["ENUMERATION"]
        )
        assert reported

    def test_the_reason_explains_the_enumeration_contribution(
        self, both_scope_payload: dict
    ) -> None:
        # Schema 1.12 (2026-11-27 policy change): the reason names only the
        # GATING ENUMERATION-scope conditions. In this fixture the only
        # enumeration-scope blocker is a non-gating FAILURE of a rejected
        # arrangement, so the reason must NOT claim enumeration conditions
        # gate finalization; the blocker remains fully visible in the
        # machine-readable fields instead.
        status = both_scope_payload["recommendation_status"]
        reason = status["reason"]
        assert reason is not None
        assert "in the ENUMERATION scope" not in reason
        assert status["enumeration_blockers"], "non-gating failure still reported"
        for blocker in status["enumeration_blockers"]:
            assert blocker["kind"] in {"FAILURE", "BLOCKED"}
            assert blocker["label"]
            assert blocker["count"] >= 1
            assert blocker["reason"]

    def test_the_reason_explains_the_gating_enumeration_contribution(
        self,
    ) -> None:
        # With an unresolved (BLOCKED) ENUMERATION-scope condition the
        # reason does name the gating contribution (schema 1.12 wording):
        # omit top_bar_placement so per-arrangement development length
        # cannot be evaluated.
        result = run_design_orchestration(
            _geometry(is_bundled=False),
            ConcreteMaterial(fc_prime_mpa=FC_MPA),
            RebarMaterial(fy_mpa=FY_MPA),
            mu_nmm=240.0e6,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
            steel_grade=SteelGradeClass.S400,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
            top_bar_placement=None,
        )
        status = build_design_report(result)["recommendation_status"]
        assert status["status"] == RECOMMENDATION_STATUS_PROVISIONAL
        assert "in the ENUMERATION scope" in status["reason"]
        assert "development length" in status["reason"]

    def test_json_and_text_agree_on_the_two_scopes(self, both_scope_payload: dict) -> None:
        result = _run(_geometry(is_bundled=False))
        text = design_report_text(result)
        status = both_scope_payload["recommendation_status"]
        for label in status["run_unresolved_checks_by_scope"]["DESIGN"]:
            assert label in text
        for label in status["run_unresolved_checks_by_scope"]["ENUMERATION"]:
            assert label in text
        assert "scope ENUMERATION" in text
        json.dumps(both_scope_payload)

    def test_the_text_report_prints_is_finalizable_once(self) -> None:
        """The duplicated ``is_finalizable`` line is gone."""
        text = design_report_text(_run(_geometry(is_bundled=False)))
        occurrences = [
            line for line in text.splitlines() if line.startswith("is_finalizable:")
        ]
        assert len(occurrences) == 1


class TestNoRecommendationIsCoherent:
    """``status == NONE`` must not attribute conditions to a recommendation."""

    def test_check_mode_has_no_recommendation_specific_conditions(self) -> None:
        result = _run(
            _geometry(tension_rebar_groups=(RebarGroup(18.0, 7),), is_bundled=False)
        )
        assert result.recommended_candidate is None
        status = build_design_report(result)["recommendation_status"]
        assert status["status"] == RECOMMENDATION_STATUS_NONE
        assert status["unresolved_checks"] == []

    def test_check_mode_still_reports_the_run_level_conditions(self) -> None:
        """The run-level failures are retained elsewhere, not dropped."""
        result = _run(
            _geometry(tension_rebar_groups=(RebarGroup(18.0, 7),), is_bundled=False)
        )
        payload = build_design_report(result)
        status = payload["recommendation_status"]
        assert status["is_finalizable"] is False
        assert status["run_unresolved_checks_by_scope"]["DESIGN"]
        assert payload["finalization"]["blockers"]

    def test_a_design_run_with_no_compliant_candidate_is_coherent(self) -> None:
        """A design run whose every candidate is rejected still reports NONE
        with no recommendation-specific conditions, and keeps the run-level
        conditions visible."""
        # 40 mm cover with the default (air/earth contact) exposure requires
        # 50 mm, so every enumerated arrangement fails the cover check.
        result = run_design_orchestration(
            _geometry(),
            ConcreteMaterial(fc_prime_mpa=FC_MPA),
            RebarMaterial(fy_mpa=FY_MPA),
            mu_nmm=240.0e6,
            aggregate_size_mm=20.0,
            **_CLASSIFICATIONS,  # type: ignore[arg-type]
        )
        assert result.recommended_candidate is None
        payload = build_design_report(result)
        status = payload["recommendation_status"]
        assert status["status"] == RECOMMENDATION_STATUS_NONE
        assert status["unresolved_checks"] == []
        assert status["is_finalizable"] is False
        assert payload["finalization"]["blockers"]
        assert status["reason"] == "this run made no recommendation"

    def test_a_run_that_stops_before_enumeration_names_its_condition(self) -> None:
        """A missing required input is a reason, never an empty blocker list."""
        result = run_design_orchestration(
            _geometry(),
            ConcreteMaterial(fc_prime_mpa=FC_MPA),
            RebarMaterial(fy_mpa=FY_MPA),
            mu_nmm=240.0e6,
            aggregate_size_mm=None,
            **_CLASSIFICATIONS,  # type: ignore[arg-type]
        )
        payload = build_design_report(result)
        assert payload["is_finalizable"] is False
        assert payload["finalization"]["blockers"]
        assert payload["recommendation_status"]["run_unresolved_checks_by_scope"][
            "DESIGN"
        ]


# ===========================================================================
# P1-4 — the mixed-layout assumptions are visible in the report
# ===========================================================================


class TestMixedLayoutAssumptionsAreVisible:
    """A mixed-layout development length must not be read as a code equation."""

    def test_the_conservative_group_bound_is_stated(self, mixed_layout_text: str) -> None:
        assert "g/2 + d_min/2" in mixed_layout_text
        assert "clear_eq(d) = g + d_min - d" in mixed_layout_text

    def test_the_longer_required_length_is_disclosed(self, mixed_layout_text: str) -> None:
        assert "LONGER development length" in mixed_layout_text

    def test_the_single_layer_equal_gap_assumption_is_stated(
        self, mixed_layout_text: str
    ) -> None:
        assert "SINGLE horizontal layer with equal clear" in mixed_layout_text

    def test_the_value_is_a_required_length_not_proof_of_embankment(
        self, mixed_layout_text: str
    ) -> None:
        assert "REQUIRED length, not proof that the available embedment" in mixed_layout_text

    def test_a_uniform_only_run_does_not_claim_a_composition(self) -> None:
        """Negative control: the disclosure is tied to a mixed layout."""
        text = design_report_text(_run(_geometry(is_bundled=False)))
        assert "MIXED-DIAMETER arrangement" not in text


# ===========================================================================
# P1-4.2 — the multi-layer gate boundary
# ===========================================================================


class TestMultiLayerGateBoundary:
    """The gate is functional, but the current enumerator cannot reach it.

    The test states the **present** boundary rather than asserting that the
    architecture must stay that way: it checks that the gate still withholds a
    multi-layer arrangement when one is offered to it, so expanding the
    enumerator later does not require changing the gate.
    """

    def test_the_current_enumerator_offers_only_single_layer_candidates(
        self,
    ) -> None:
        result = _run(_geometry(is_bundled=False), allow_mixed_two_sizes=True)
        assert result.candidates
        multi_layer = [
            candidate
            for candidate in result.candidates
            if any(group.layer_index != 1 for group in candidate.groups)
        ]
        # Documented boundary: none today, so the gate is not a
        # selection-stage withholding mechanism under the current search.
        assert multi_layer == []

    def test_the_gate_still_withholds_a_multi_layer_arrangement(self) -> None:
        """The gate is functional and would withhold such an arrangement."""
        candidate = RebarCatalogCandidate(
            groups=(
                RebarGroup(20.0, 4, layer_index=1),
                RebarGroup(20.0, 4, layer_index=2),
            ),
            total_area_mm2=2 * 4 * 3.141592653589793 * 100.0,
            target_area_mm2=2000.0,
            excess_area_mm2=500.0,
        )
        reason = candidate_recommendation_ineligibility_reason(candidate)
        assert reason is not None
        assert "more than one bar layer" in reason

    def test_the_gate_does_not_withhold_a_single_layer_arrangement(self) -> None:
        candidate = RebarCatalogCandidate(
            groups=(RebarGroup(20.0, 4, layer_index=1),),
            total_area_mm2=1256.6370614359173,
            target_area_mm2=1000.0,
            excess_area_mm2=256.0,
        )
        assert candidate_recommendation_ineligibility_reason(candidate) is None


# ===========================================================================
# The engineering core is untouched
# ===========================================================================


class TestTheEngineeringCoreIsUntouched:
    """The approved policy and the validated example results are unchanged."""

    def test_the_mixed_search_is_still_opt_in(self) -> None:
        import inspect

        signature = inspect.signature(run_design_orchestration)
        assert signature.parameters["allow_mixed_two_sizes"].default is False

    def test_the_policy_identifier_is_unchanged(self) -> None:
        from beamgenius.engine.design_orchestration import (
            CANDIDATE_SELECTION_POLICY_ID,
        )

        assert CANDIDATE_SELECTION_POLICY_ID == "BG-PROJ-SEL-001"

    def test_example_5_5_default_recommendation_is_unchanged(self) -> None:
        result = _run(_geometry(is_bundled=False))
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "7Φ18"

    def test_example_5_6_default_recommendation_is_unchanged(self) -> None:
        result = run_design_orchestration(
            BeamGeometry(
                bw_mm=350.0,
                h_mm=600.0,
                d_effective_mm=535.0,
                clear_cover_mm=COVER_MM,
                stirrup_diameter_mm=10.0,
                is_bundled=False,
            ),
            ConcreteMaterial(fc_prime_mpa=28.0),
            RebarMaterial(fy_mpa=350.0),
            mu_nmm=401.6e6,
            aggregate_size_mm=20.0,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
            steel_grade=SteelGradeClass.S350,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
            top_bar_placement=False,
        )
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "4Φ30"
