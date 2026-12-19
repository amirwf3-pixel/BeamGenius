"""Owner-authorized finalization policy change (2026-11-27) — regression tests.

Policy (recorded in ``docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md``;
schema 1.12 changelog entry in ``report.py``):

* A known **ENUMERATION**-scope **FAILURE** — a rejected candidate whose
  mandatory check was evaluated and FAILED (for example a candidate whose own
  effective depth gives it insufficient flexural capacity) — is fully
  reported but does NOT, by itself, keep an otherwise fully verified
  recommended design from being finalizable.
* **DESIGN**-scope failures and blocked conditions, and **ENUMERATION**-scope
  BLOCKED conditions (an unevaluated check on a rejected arrangement is an
  unknown outcome and fails closed), continue to gate finalization.
* No rejected candidate is ever recommended, and the complete
  finalization-blocker list is preserved: nothing is removed, suppressed or
  re-labelled.

Scenario map (A-F of the owner's authorization):

* A: a rejected candidate's known failure + a fully verified selection
      -> ``is_finalizable = True``, status ``FINAL``, ``PASS``, and the
      failure is still present in the report, correctly scoped.
* B: a known failure belonging to the SELECTED design — the beam-level
      shear check evaluated and FAILED (DESIGN-scope FAILURE) ->
      ``is_finalizable = False``, ``FAIL``. (At Run B scale the 9-11-6-3-3
      support-anchorage comparison cannot fail: its ``M_n / V_u`` term
      already exceeds the development length, so even a 50 mm placement
      length passes — pinned as a documentation test.)
* C: the selected candidate's required checks are BLOCKED / not evaluated
      (no shear / transverse / anchorage inputs supplied) -> still blocked.
* D: a BLOCKED condition in the ENUMERATION scope still gates
      ``is_finalizable`` (synthetic composition test of the gate).
* E: the C24 reporting contract: every enumeration-scope blocker is visible
      in the report, with its scope, kind, rule and count intact.
* F: no rejected candidate is ever recommended.

A "genuine selected-candidate failure" cannot be a capacity or spacing FAIL
of the *selected* arrangement: the compliance gate pre-filters that
(structurally, a selected candidate passed its own checks). The genuine
known-negative outcome of the selected design exercised here is instead a
DESIGN-scope FAILURE of a beam-level check (the shear check in scenario B).
"""

from __future__ import annotations

from typing import Dict, List, Mapping

import pytest

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteWeightClass,
    FlangeCondition,
    JurisdictionMode,
    SectionType,
    SteelGradeClass,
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
    FinalizationScope,
    _blocker_gates_finalization,
    run_design_orchestration,
)
from beamgenius.engine.support_reinforcement_mabhas9 import (
    SupportContinuationType,
)
from beamgenius.report import build_design_report


# ---------------------------------------------------------------------------
# Fixtures — the exact Run B shape (bw=400, h=500, d-assumed=455)
# ---------------------------------------------------------------------------


def _beam_geometry(d_mm: float) -> BeamGeometry:
    return BeamGeometry(
        bw_mm=400.0,
        h_mm=500.0,
        d_effective_mm=d_mm,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        is_bundled=False,
    )


def _concrete() -> ConcreteMaterial:
    return ConcreteMaterial(
        fc_prime_mpa=35.0,
        lambda_factor=1.0,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    )


def _rebar() -> RebarMaterial:
    return RebarMaterial(
        fy_mpa=400.0,
        fyt_mpa=400.0,
        es_mpa=200000.0,
        steel_grade=SteelGradeClass.S400,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    )


#: The transverse (shear / tie) arrangement that makes the Clause 9-11-6-3-3
#: support-anchorage comparison formable (Run B: 10 mm, 2-leg stirrups at
#: 150 mm; tie diameter 10, tie clear spacing 100).
_SHEAR_KWARGS: Dict[str, object] = {
    "stirrups": StirrupLayout(
        bar_diameter_mm=10.0, num_legs=2, longitudinal_spacing_s_mm=150.0
    ),
    "provided_tie_diameter_mm": 10.0,
    "provided_spacing_s_mm": 150.0,
    "provided_clear_spacing_mm": 100.0,
    "longitudinal_yield_strength_mpa": 400.0,
}


#: The Clause 9-11-6-3-3 support-anchorage inputs (simple support,
#: unconfined bar ends, 600 mm caller-declared placement length).
_ANCHORAGE_KWARGS: Dict[str, object] = {
    "top_bar_placement": False,
    "support_type": SupportContinuationType.SIMPLE,
    "support_anchorage_placement_length_mm": 600.0,
    "support_anchorage_bar_ends_confined": False,
}


def _run_b(
    *,
    l_a_mm: float = 600.0,
    vu_n: float = 150.0e3,
    with_shear_and_anchorage: bool = True,
):
    """Run B: mu=150 kN.m, vu=150 kN, fc=35, fy=400, d-assumed=455 mm.

    12 catalog candidates are enumerated; 11 are compliant. The 2F25
    arrangement (own effective depth 437.5 mm) develops phi*Mn = 148.79 kN.m
    < Mu = 150.0 kN.m and is REJECTED; 5F16 (own depth 442 mm, phi*Mn =
    153.85 kN.m) is recommended.
    """
    kwargs: Dict[str, object] = {
        "mu_nmm": 150.0e6,
        "vu_n": vu_n,
        "aggregate_size_mm": 20.0,
        "coverage_exposure": ConcreteCoverExposureClass.NOT_EXPOSED,
        "jurisdiction_mode": JurisdictionMode.MABHAS_9_COMPLIANCE,
    }
    if with_shear_and_anchorage:
        kwargs.update(_SHEAR_KWARGS)
        kwargs.update(_ANCHORAGE_KWARGS)
        kwargs["support_anchorage_placement_length_mm"] = l_a_mm
    return run_design_orchestration(_beam_geometry(455.0), _concrete(), _rebar(), **kwargs)  # type: ignore[arg-type]


def _capacities_by_label(result) -> Dict[str, object]:
    """final_result of the flexural-capacity step, per candidate label."""
    out: Dict[str, object] = {}
    for cr in result.results:
        step = cr.capacity_check
        if step is not None:
            out[cr.candidate.label] = step.final_result
    return out


# ---------------------------------------------------------------------------
# A — rejected candidate's known FAILURE + fully verified selection
# ---------------------------------------------------------------------------


class TestScenarioARejectedFailureDoesNotGate:
    """Run B post-policy: the 2F25 capacity FAIL is reported, not gating."""

    def test_finalizable_and_final_and_pass(self) -> None:
        result = _run_b()
        assert result.is_finalizable is True, [
            (b.kind, b.scope, b.label) for b in result.finalization_blockers
        ]
        assert result.recommended_candidate is not None
        assert result.recommended_candidate.label == "5Φ16"
        payload = build_design_report(result)
        assert payload["overall_status"] == "PASS"
        assert payload["is_finalizable"] is True
        assert payload["recommendation_status"]["status"] == "FINAL"

    def test_rejected_failure_still_in_report_correctly_scoped(self) -> None:
        result = _run_b()
        blockers = result.finalization_blockers
        assert len(blockers) == 1
        b = blockers[0]
        assert b.kind is FinalizationBlockerKind.FAILURE
        assert b.scope is FinalizationScope.ENUMERATION
        assert b.label == "flexural capacity"
        assert b.rule_id == "BG-FLEX-RECT-SINGLY-001"
        payload = build_design_report(result)
        serialized = payload["finalization"]["blockers"]
        assert len(serialized) == 1
        assert serialized[0]["kind"] == "FAILURE"
        assert serialized[0]["scope"] == "ENUMERATION"
        assert serialized[0]["count"] == 1
        # The rejected candidate's own numbers remain visible: 2F25 develops
        # 148.79 kN.m < the 150.0 kN.m demand; 5F16 develops 153.85 kN.m.
        caps = _capacities_by_label(result)
        assert caps["2Φ25"] == pytest.approx(148793695.69, abs=1.0)
        assert caps["5Φ16"] == pytest.approx(153850029.41, abs=1.0)

    def test_depth_conflict_warning_not_suppressed(self) -> None:
        result = _run_b()
        conflict = [
            d
            for d in result.diagnostics
            if d.code == "CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY"
        ]
        assert len(conflict) == 1
        assert conflict[0].severity.value == "WARNING"

    def test_construction_readiness_unchanged(self) -> None:
        result = _run_b()
        payload = build_design_report(result)
        rs = payload["recommendation_status"]
        assert rs["construction_readiness"] == "NOT_ESTABLISHED"
        assert rs["finalization_scope"] == "SOFTWARE_RULE_FINALIZABILITY"
        # The recommendation remains a mathematical-area match.
        assert result.recommended_candidate.constructability_verified is False


# ---------------------------------------------------------------------------
# B — a genuine failure of the SELECTED design still gates (DESIGN scope)
# ---------------------------------------------------------------------------


class TestScenarioBSelectedCandidateFailureGates:
    """A known engineering failure belonging to the selected design itself:
    the beam-level shear check evaluated and FAILED (DESIGN-scope FAILURE).
    -> is_finalizable False, overall status FAIL.

    Why not the 9-11-6-3-3 anchorage comparison? The comparison's
    available-embedment term is ``k * M_n / V_u + l_a``: at Run B scale
    ``M_n / V_u`` (about 1.1 m) already exceeds the development length
    (about 0.35 m for 5F16), so even a 50 mm placement length still PASSES
    the comparison (pinned below). A capacity/spacing FAIL of the selected
    arrangement is structurally impossible (the compliance gate
    pre-filters it), so the genuine selected-design FAILURE exercised here
    is the beam-level shear check — exactly the class of DESIGN-scope
    FAILURE the gate must keep closing."""

    def test_selected_design_shear_failure_fails_and_gates(self) -> None:
        result = _run_b(vu_n=400.0e3)
        assert result.is_finalizable is False
        design_failures = [
            b
            for b in result.finalization_blockers
            if b.scope is FinalizationScope.DESIGN
            and b.kind is FinalizationBlockerKind.FAILURE
        ]
        assert any(b.label == "shear verification" for b in design_failures)
        payload = build_design_report(result)
        assert payload["overall_status"] == "FAIL"
        assert payload["recommendation_status"]["status"] != "FINAL"
        # The DESIGN-scope failure gates even though the rejected-candidate
        # capacity failure (ENUMERATION/FAILURE) is non-gating.
        assert any(_blocker_gates_finalization(b) for b in result.finalization_blockers)

    def test_tiny_placement_length_still_passes_the_anchorage_comparison(self) -> None:
        """Documents the composition of the 9-11-6-3-3 check: at Run B
        scale ``M_n / V_u`` dominates, so even ``l_a = 50 mm`` keeps the
        support-anchorage comparison PAssing; finalization therefore
        still reaches True with only the non-gating ENUMERATION failure
        remaining."""
        result = _run_b(l_a_mm=50.0)
        anchorage = [
            b
            for b in result.finalization_blockers
            if b.label == "anchorage verification"
        ]
        assert not any(b.kind is FinalizationBlockerKind.FAILURE for b in anchorage)
        assert result.is_finalizable is True
        payload = build_design_report(result)
        assert payload["overall_status"] == "PASS"


# ---------------------------------------------------------------------------
# C — selected candidate's required checks BLOCKED / not evaluated: still blocked
# ---------------------------------------------------------------------------


class TestScenarioCSelectedCandidateBlockedStillBlocks:
    """No shear / transverse / anchorage inputs supplied: the beam-level
    checks are DESIGN-scope BLOCKED conditions and the run stays blocked."""

    def test_omitted_beam_level_inputs_block_finalization(self) -> None:
        result = _run_b(with_shear_and_anchorage=False)
        assert result.recommended_candidate is not None
        assert result.is_finalizable is False
        blocked = [
            b
            for b in result.finalization_blockers
            if b.scope is FinalizationScope.DESIGN
            and b.kind is FinalizationBlockerKind.BLOCKED
        ]
        labels = {b.label for b in blocked}
        assert "transverse reinforcement" in labels
        assert "anchorage verification" in labels
        assert "shear verification" in labels
        payload = build_design_report(result)
        assert payload["overall_status"] == "UNVERIFIED_RULE_BLOCKED"
        assert payload["is_finalizable"] is False
        assert payload["recommendation_status"]["status"] != "FINAL"


# ---------------------------------------------------------------------------
# D — an ENUMERATION-scope BLOCKED condition still gates (synthetic)
# ---------------------------------------------------------------------------


class TestScenarioDEnumerationBlockedStillGates:
    """Composition of the gate over synthetic blocker records: the gate
    fails closed on unknown outcomes, including ENUMERATION-scope BLOCKED
    conditions (an unevaluated check on a rejected arrangement)."""

    def test_gate_matrix(self) -> None:
        def mk(kind: FinalizationBlockerKind, scope: FinalizationScope) -> FinalizationBlocker:
            return FinalizationBlocker(
                kind=kind,
                scope=scope,
                label="synthetic",
                reason="synthetic blocker for gate-matrix regression",
            )

        assert _blocker_gates_finalization(
            mk(FinalizationBlockerKind.FAILURE, FinalizationScope.DESIGN)
        ) is True
        assert _blocker_gates_finalization(
            mk(FinalizationBlockerKind.BLOCKED, FinalizationScope.DESIGN)
        ) is True
        # The single policy exception: a known failure of a rejected
        # enumerated candidate.
        assert _blocker_gates_finalization(
            mk(FinalizationBlockerKind.FAILURE, FinalizationScope.ENUMERATION)
        ) is False
        # Unknown outcomes fail closed, in either scope.
        assert _blocker_gates_finalization(
            mk(FinalizationBlockerKind.BLOCKED, FinalizationScope.ENUMERATION)
        ) is True

    def test_enumeration_blocked_composition_yields_not_finalizable(self) -> None:
        blocked = FinalizationBlocker(
            kind=FinalizationBlockerKind.BLOCKED,
            scope=FinalizationScope.ENUMERATION,
            label="development length",
            reason=(
                "development length was never evaluated for arrangement 3F20, "
                "so it cannot be satisfied."
            ),
        )
        # The boolean is the composition of the gate over the complete list:
        # an ENUMERATION-scope BLOCKED condition gates (unknown outcome),
        # so the composition yields not-finalizable.
        assert any(_blocker_gates_finalization(b) for b in (blocked,))
        # A known enumeration failure alone would NOT gate:
        known_failure = FinalizationBlocker(
            kind=FinalizationBlockerKind.FAILURE,
            scope=FinalizationScope.ENUMERATION,
            label="flexural capacity",
            reason="FAIL: phi*Mn < Mu for the rejected arrangement.",
        )
        assert not any(_blocker_gates_finalization(b) for b in (known_failure,))
        # ...but the same failure plus one BLOCKED condition does gate:
        assert any(_blocker_gates_finalization(b) for b in (known_failure, blocked))


# ---------------------------------------------------------------------------
# E — C24 reporting contract: every enumeration blocker is visible, scoped
# ---------------------------------------------------------------------------


class TestScenarioEReportingContract:
    """When the design IS finalizable the complete blocker list is preserved:
    the rejected candidate's failure stays in the report at its scope, and
    the recommendation record carries both scopes explicitly."""

    def test_all_enumeration_blockers_visible_and_scoped(self) -> None:
        result = _run_b()
        payload = build_design_report(result)
        rs = payload["recommendation_status"]
        # Both scopes are always carried, even when one side is empty.
        by_scope: Mapping[str, List[str]] = rs["run_unresolved_checks_by_scope"]
        assert set(by_scope) == {"DESIGN", "ENUMERATION"}
        assert by_scope["DESIGN"] == []
        assert "flexural capacity" in by_scope["ENUMERATION"]
        # The enumeration blockers are reported verbatim (kind + rule intact);
        # their scope is ENUMERATION by definition of the record (see the
        # report's scope_note) and is not repeated per entry.
        enum_blockers = rs.get("enumeration_blockers") or []
        assert len(enum_blockers) == 1
        eb = enum_blockers[0]
        assert eb["kind"] == "FAILURE"
        assert eb["rule_id"] == "BG-FLEX-RECT-SINGLY-001"
        assert eb["count"] == 1
        # Nothing was dropped from the machine-readable list either.
        assert [
            (b["kind"], b["scope"], b["label"]) for b in payload["finalization"]["blockers"]
        ] == [("FAILURE", "ENUMERATION", "flexural capacity")]

    def test_rejected_candidate_stays_listed_as_failed_alternative(self) -> None:
        result = _run_b()
        payload = build_design_report(result)
        entries = [e for e in payload["per_candidate_checks"] if e["candidate_label"] == "2Φ25"]
        assert len(entries) == 1
        entry = entries[0]
        assert entry["is_compliant"] is False
        assert "phi*Mn" in str(entry.get("block_reason") or "")


# ---------------------------------------------------------------------------
# F — no rejected candidate is ever recommended
# ---------------------------------------------------------------------------


class TestScenarioFNoRejectedCandidateRecommended:
    """The recommendation is drawn from the compliant candidates only; a
    rejected arrangement (a known failure of its own mandatory check) can
    never be the recommendation."""

    def test_recommendation_excludes_rejected_candidates(self) -> None:
        result = _run_b()
        rec = result.recommended_candidate
        assert rec is not None
        compliant_labels = {c.label for c in result.compliant_candidates}
        rejected_labels = {
            cr.candidate.label for cr in result.results if not cr.is_compliant
        }
        assert "2Φ25" in rejected_labels
        assert "5Φ16" in compliant_labels
        assert rec.label in compliant_labels
        assert rec.label not in rejected_labels
