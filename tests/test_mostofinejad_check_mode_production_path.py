"""End-to-end validation of the production **check-mode** workflow against the
visually verified Mostofinejad Vol. 1 Example 5-6 pages.

Example 5-6 (printed pp. 202-205) is the only Mostofinejad Chapter 5 worked
example that supplies a complete, source-verified as-built arrangement: the
main case sizes ``b = 350 mm``, ``h = 600 mm``, ``d = 535 mm``, ``f'c = 28 MPa``,
``f_y = 350 MPa``, ``M_max = 401.6 kN·m`` and selects ``4Φ30 = 2827 mm²``.

That arrangement is used here twice, through the two real production entry
points, and the two runs are compared with each other:

* **design mode** — no caller layout: the engine solves ``A_s,req``, enumerates
  the catalog and checks every enumerated arrangement at its *own* effective
  depth and its *own* provided steel area;
* **check mode** — the caller supplies the as-installed layout: the engine
  verifies that layout against every mandatory check.

Both runs must agree about the same arrangement (same depth, same provided
area, same verified ``φM_n``), because they are two views of one production
workflow.

Source evidence: ``docs/MOSTOFINEJAD_EXAMPLE_5_6_SOURCE_VERIFICATION.md``
(printed folios ۲۰۳ / ۲۰۴ / ۲۰۵ read from the page images on 2026-10-21).
The book's own numbers for the main case are ``R_n = 4.454 MPa``,
``m = 14.71``, ``ρ = 0.0142``, ``A_s = 2659 mm²`` and the selection
``USE 4Φ30 = 2827 mm²``.

Nothing here re-implements a calculation: every expected value is read from
the engine's own trace step, and the only independently reproduced quantity is
the book's printed selection, which is a *bar arrangement*, not an area
formula.
"""

from __future__ import annotations

import math

import pytest

from beamgenius.domain.enums import (
    ConcreteCoverExposureClass,
    EvaluationOutcome,
    FlangeCondition,
    JurisdictionMode,
    SectionType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
)
from beamgenius.engine.design_orchestration import run_design_orchestration
from beamgenius.report import build_design_report

# ---------------------------------------------------------------------------
# The Example 5-6 main case, as printed (printed pp. 202-205)
# ---------------------------------------------------------------------------

BOOK_B_MM = 350.0
BOOK_H_MM = 600.0
BOOK_D_MM = 535.0
BOOK_FC_MPA = 28.0
BOOK_FY_MPA = 350.0
BOOK_MU_NMM = 401.6e6  # M_max = 401.6 kN.m
BOOK_SELECTION_LABEL = "4Φ30"  # "USE 4Φ30 = 2827 mm²"
BOOK_SELECTION_AREA_MM2 = 2827.0  # the book prints 2827 mm² (rounded)

#: The caller's as-installed layout: 4 bars of 30 mm in one layer.
CALLER_GROUPS = (RebarGroup(bar_diameter_mm=30.0, bar_count=4, layer_index=1),)


def _materials() -> tuple[ConcreteMaterial, RebarMaterial]:
    return (
        ConcreteMaterial(fc_prime_mpa=BOOK_FC_MPA),
        RebarMaterial(fy_mpa=BOOK_FY_MPA, fyt_mpa=BOOK_FY_MPA, es_mpa=200_000.0),
    )


def _geometry(*, with_caller_layout: bool, groups=None):
    return BeamGeometry(
        bw_mm=BOOK_B_MM,
        h_mm=BOOK_H_MM,
        d_effective_mm=BOOK_D_MM,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        is_bundled=False,
        tension_rebar_groups=(
            CALLER_GROUPS if with_caller_layout else ()
        ) if groups is None else groups,
    )


def _run(*, with_caller_layout: bool, groups=None):
    geometry = _geometry(with_caller_layout=with_caller_layout, groups=groups)
    concrete, rebar = _materials()
    return run_design_orchestration(
        geometry,
        concrete,
        rebar,
        mu_nmm=BOOK_MU_NMM,
        aggregate_size_mm=20.0,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
    )


# ===========================================================================
# 1. The checked arrangement is the caller's layout, and only that layout
# ===========================================================================


def test_check_mode_evaluates_only_the_callers_layout() -> None:
    """Check mode must verify the as-installed layout, not a design proposal.

    Before the correction the orchestration looped over the enumerated
    *catalog proposals* while every check inside it evaluated the caller's
    layout, so the result carried 11 arrangements of which 10 named a bar
    arrangement that was never built and never checked.
    """
    result = _run(with_caller_layout=True)

    assert result.is_check_mode is True

    # Exactly one arrangement is evaluated, and it is the caller's layout.
    assert len(result.results) == 1
    assert len(result.candidates) == 1

    checked = result.results[0].candidate
    assert checked.label == BOOK_SELECTION_LABEL
    assert len(checked.groups) == 1
    assert checked.groups[0].bar_diameter_mm == 30.0
    assert checked.groups[0].bar_count == 4

    # The arrangement the result names must be the arrangement the checks
    # actually evaluated.
    capacity = result.results[0].capacity_check
    assert capacity.normalized_inputs["as_provided_mm2"] == pytest.approx(
        checked.total_area_mm2
    )
    assert capacity.intermediate_values["as_provided_mm2"] == pytest.approx(
        checked.total_area_mm2
    )

    # The book's own selection area (printed 2827 mm²) is the arrangement area.
    assert checked.total_area_mm2 == pytest.approx(BOOK_SELECTION_AREA_MM2, abs=1.0)
    assert checked.total_area_mm2 == pytest.approx(
        4.0 * math.pi * (30.0 / 2.0) ** 2, rel=1e-12
    )

    # Check mode advertises no design proposal.
    assert result.compliant_candidates == ()
    assert result.recommended_candidate is None


def test_check_mode_report_labels_only_the_checked_arrangement() -> None:
    """The report must not present unbuilt design proposals as verified."""
    result = _run(with_caller_layout=True)
    payload = build_design_report(result)

    assert payload["mode"] == "CHECK"
    assert payload["candidates"]["count"] == 1
    assert payload["candidates"]["items"][0]["label"] == BOOK_SELECTION_LABEL

    per_candidate = payload["per_candidate_checks"]
    assert len(per_candidate) == 1
    entry = per_candidate[0]
    assert entry["candidate_label"] == BOOK_SELECTION_LABEL
    assert entry["candidate"]["groups"] == [
        {
            "bar_diameter_mm": 30.0,
            "bar_count": 4,
            "layer_index": 1,
            "centroid_from_tension_face_mm": None,
            "total_area_mm2": pytest.approx(
                4.0 * math.pi * (30.0 / 2.0) ** 2, rel=1e-12
            ),
        }
    ]

    # The reported capacity step belongs to that same arrangement.
    capacity_step = next(
        c for c in entry["checks"] if c["name"] == "flexural_capacity"
    )["step"]
    assert capacity_step is not None
    assert capacity_step["normalized_inputs"]["as_provided_mm2"] == pytest.approx(
        4.0 * math.pi * (30.0 / 2.0) ** 2, rel=1e-12
    )
    assert capacity_step["intermediate_values"]["d_effective_mm"] == pytest.approx(
        BOOK_D_MM
    )

    # The layout that was checked is reported once: exactly one forward
    # capacity check, evaluated at the caller's area and depth. Before the
    # correction the same layout was evaluated once per catalog proposal, so
    # the report carried eleven capacity results under eleven different
    # arrangement labels.
    capacity_entries = [
        c
        for c in entry["checks"]
        if c["name"] == "flexural_capacity" and c["step"] is not None
    ]
    assert len(capacity_entries) == 1
    assert capacity_entries[0]["step"] is capacity_step

    # Every reported per-candidate check belongs to the same arrangement.
    for check in entry["checks"]:
        if check["step"] is None:
            continue
        reported_area = check["step"]["normalized_inputs"].get("as_provided_mm2")
        if reported_area is not None:
            assert reported_area == pytest.approx(
                4.0 * math.pi * (30.0 / 2.0) ** 2, rel=1e-9
            )


# ===========================================================================
# 2. The two production modes agree about the same arrangement
# ===========================================================================


def test_check_mode_and_design_mode_agree_on_the_same_arrangement() -> None:
    """A real integration cross-check between the two production workflows.

    Design mode checks the enumerated ``4Φ30`` at *its own* effective depth
    and *its own* provided steel area; check mode checks the caller's as-built
    ``4Φ30``. They are the same arrangement, so the verified resistance must be
    identical — and equal to the value the design-mode run reports for that
    candidate.
    """
    design = _run(with_caller_layout=False)
    check = _run(with_caller_layout=True)

    # Design mode: the book's own selection is the recommendation.
    assert design.recommended_candidate is not None
    assert design.recommended_candidate.label == BOOK_SELECTION_LABEL

    design_capacity = None
    for candidate_result in design.results:
        if candidate_result.candidate.label == BOOK_SELECTION_LABEL:
            design_capacity = candidate_result.capacity_check
            break
    assert design_capacity is not None, "4Φ30 must be enumerated in design mode"

    check_capacity = check.results[0].capacity_check

    assert (
        check_capacity.intermediate_values["d_effective_mm"]
        == design_capacity.intermediate_values["d_effective_mm"]
    )
    assert (
        check_capacity.intermediate_values["as_provided_mm2"]
        == design_capacity.intermediate_values["as_provided_mm2"]
    )
    assert (
        check_capacity.intermediate_values["phi_mn_nmm"]
        == design_capacity.intermediate_values["phi_mn_nmm"]
    )
    assert (
        check_capacity.intermediate_values["epsilon_t"]
        == design_capacity.intermediate_values["epsilon_t"]
    )

    # The verified resistance exceeds the book's own M_max = 401.6 kN·m.
    assert check_capacity.intermediate_values["phi_mn_nmm"] > BOOK_MU_NMM
    assert check_capacity.outcome is EvaluationOutcome.PASS


# ===========================================================================
# 3. Failure and blocked states are not represented as successes
# ===========================================================================


def test_check_mode_capacity_failure_is_reported_as_a_failure() -> None:
    """A layout that cannot carry the book's M_max must not be reported as
    compliant, and the failing check must name the capacity rule."""
    failing_groups = (RebarGroup(bar_diameter_mm=30.0, bar_count=2, layer_index=1),)
    result = _run(with_caller_layout=True, groups=failing_groups)

    assert result.is_check_mode is True
    assert len(result.results) == 1

    candidate_result = result.results[0]
    assert candidate_result.candidate.label == "2Φ30"

    capacity = candidate_result.capacity_check
    assert capacity.outcome is EvaluationOutcome.FAIL
    assert "INSUFFICIENT_FLEXURAL_CAPACITY" in {
        d.code for d in capacity.diagnostics
    }
    assert capacity.intermediate_values["phi_mn_nmm"] < BOOK_MU_NMM

    assert candidate_result.is_compliant is False
    assert candidate_result.block_reason is not None
    assert candidate_result.block_reason.startswith("capacity:")

    payload = build_design_report(result)
    entry = payload["per_candidate_checks"][0]
    assert entry["is_compliant"] is False
    capacity_step = next(
        c for c in entry["checks"] if c["name"] == "flexural_capacity"
    )["step"]
    assert capacity_step is not None
    assert capacity_step["status"] == "FAIL"
    assert payload["compliant_candidate_count"] == 0
    assert payload["recommended_candidate"] is None


def test_check_mode_blocked_mandatory_check_is_not_reported_as_a_pass() -> None:
    """The unresolved development-length check stays blocked and visible.

    The typed development-length inputs are deliberately not supplied, so the
    rule is BLOCKED. A blocked mandatory check must block the check verdict
    and must be reported with its blocked status — never as a PASS.
    """
    result = _run(with_caller_layout=True)
    assert result.is_check_mode is True

    # No typed classifications were supplied -> development length is blocked.
    ld_step = result.results[0].ld_check
    assert ld_step is not None
    assert ld_step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED

    # Fail closed: the verdict is not True while a mandatory check is blocked.
    assert result.check_verdict is False
    assert result.check_verdict_reason is not None
    assert "development length" in result.check_verdict_reason

    payload = build_design_report(result)
    ld_projection = next(
        c
        for c in payload["per_candidate_checks"][0]["checks"]
        if c["name"] == "development_length"
    )["step"]
    assert ld_projection is not None
    assert ld_projection["status"] == "UNVERIFIED_RULE_BLOCKED"
    assert payload["overall_status"] != "PASS"


def test_check_mode_never_makes_a_design_finalizable() -> None:
    """Check mode is a verification, not a design certificate."""
    result = _run(with_caller_layout=True)
    assert result.is_finalizable is False
    assert result.anchorage_verified is None

    payload = build_design_report(result)
    assert payload["is_finalizable"] is False
    assert any(
        "anchorage" in limitation.lower() for limitation in payload["limitations"]
    )


# ===========================================================================
# 4. Design mode is untouched by the check-mode correction
# ===========================================================================


def test_design_mode_enumeration_and_recommendation_are_unchanged() -> None:
    """The correction is check-mode only: design mode still enumerates the
    catalog, checks every arrangement at its own depth and recommends."""
    result = _run(with_caller_layout=False)

    assert result.is_check_mode is False
    assert len(result.candidates) > 1
    assert len(result.results) == len(result.candidates)
    assert result.recommended_candidate is not None
    assert result.recommended_candidate.label == BOOK_SELECTION_LABEL
    assert result.recommended_candidate in result.compliant_candidates
    assert result.selection_rationale is not None
    assert result.selection_rationale.policy_id == "BG-PROJ-SEL-001"

    # Every design-mode arrangement is checked at its OWN area and depth.
    for candidate_result in result.results:
        capacity = candidate_result.capacity_check
        assert capacity.normalized_inputs["as_provided_mm2"] == pytest.approx(
            candidate_result.candidate.total_area_mm2
        )
