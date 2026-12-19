"""Phase B integration tests for development-length evaluation in orchestration.

These tests verify the contract between design_orchestration.py and the
verified evaluator BG-DEV-LENGTH-TENSION-001 (evaluate_dev_length_tension):

- Single-diameter candidates produce a trace step in ld_check and ld_steps.
- Mixed-diameter candidates produce an explicit blocked trace (SINGLE_DIAMETER_REQUIRED_PHASE_B).
- Missing required inputs propagate the evaluator's BLOCKED outcome verbatim.
- Development length does NOT affect is_compliant, candidate ordering, or selection.
- The 720 mm reference value from test_mabhas9_development_length.py is reproduced
  through the real V1 model pipeline.

Phase B scope boundary: no available-length comparison, no bar cutoff, no
spatial anchorage geometry, no filtering/ranking/selection by l_d.
"""

from __future__ import annotations

import pytest

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteCoverMemberClass,
    ConcreteWeightClass,
    CoverReinforcementType,
    EvaluationOutcome,
    FlangeCondition,
    JurisdictionMode,
    SectionType,
    SteelGradeClass,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
    StirrupLayout,
)
from beamgenius.engine.design_orchestration import (
    CandidateComplianceResult,
    run_design_orchestration,
)
from beamgenius.rebar.catalog import RebarCatalogCandidate


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def base_geometry() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
    )


@pytest.fixture
def base_concrete() -> ConcreteMaterial:
    return ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)


@pytest.fixture
def base_rebar() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0)


@pytest.fixture
def stirrups() -> StirrupLayout:
    return StirrupLayout(
        bar_diameter_mm=10.0,
        num_legs=2,
        longitudinal_spacing_s_mm=150.0,
    )


# ---------------------------------------------------------------------------
# Phase B specific fixtures with full dev-length inputs
# ---------------------------------------------------------------------------

@pytest.fixture
def geometry_top_bar_false() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        top_bar_placement=False,
        # The layout development length fails closed on an unknown bundling
        # state: the caller must declare the arrangement unbundled.
        is_bundled=False,
    )


@pytest.fixture
def geometry_top_bar_true() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        top_bar_placement=True,
        is_bundled=False,
    )


@pytest.fixture
def geometry_top_bar_none() -> BeamGeometry:
    return BeamGeometry(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
        top_bar_placement=None,
        is_bundled=False,
    )


@pytest.fixture
def rebar_with_all_classifications() -> RebarMaterial:
    return RebarMaterial(
        fy_mpa=400.0,
        fyt_mpa=400.0,
        steel_grade=SteelGradeClass.S400,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    )


@pytest.fixture
def concrete_with_weight_class() -> ConcreteMaterial:
    return ConcreteMaterial(
        fc_prime_mpa=25.0,
        lambda_factor=1.0,
        concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    )


@pytest.fixture
def rebar_missing_steel_grade() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, steel_grade=None)


@pytest.fixture
def concrete_missing_weight_class() -> ConcreteMaterial:
    return ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0, concrete_weight_class=None)


@pytest.fixture
def rebar_missing_coating() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, coating_class=None)


# ---------------------------------------------------------------------------
# Helper: build a minimal orchestration input
# ---------------------------------------------------------------------------

def _run_orchestration(
    geometry: BeamGeometry,
    concrete: ConcreteMaterial,
    rebar: RebarMaterial,
    stirrups: StirrupLayout | None = None,
    mu_nmm: float = 100e6,
    allow_mixed: bool = False,
) -> dict:
    """Run the orchestration and return a dict with results for test inspection."""
    result = run_design_orchestration(
        geometry=geometry,
        concrete=concrete,
        rebar=rebar,
        mu_nmm=mu_nmm,
        stirrups=stirrups,
        vu_n=None,  # no shear design
        aggregate_size_mm=20.0,
        coverage_exposure=ConcreteCoverExposureClass.WEATHER_OR_EARTH_CONTACT,
        cover_member_class=ConcreteCoverMemberClass.BEAM,
        cover_reinforcement_type=CoverReinforcementType.LONGITUDINAL,
        has_minimum_shear_reinforcement=True,
        use_detailed_rho_w_equation=False,
        rho_w=None,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        allow_mixed_two_sizes=allow_mixed,
    )
    return {
        "results": result.results,
        "ld_steps": result.ld_steps,
        "compliant_candidates": result.compliant_candidates,
        "is_compliant_values": [r.is_compliant for r in result.results],
    }


# ---------------------------------------------------------------------------
# Test 1: top_bar_placement=False with all inputs → COMPUTED, l_d matches 720 mm
# ---------------------------------------------------------------------------

class TestComputedTopBarFalse:
    def test_ld_computed_when_all_inputs_known(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Explicit False → COMPUTED with ψ_t=1.0."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        assert len(res["ld_steps"]) > 0
        # All single-diameter candidates should be COMPUTED
        for ld_step in res["ld_steps"]:
            assert ld_step.outcome is EvaluationOutcome.COMPUTED
            assert ld_step.final_result is not None
            assert ld_step.final_result > 0.0

    def test_ld_reference_value_matches_unit_test_720mm(self) -> None:
        """Cross-check: direct evaluator call reproduces the unit-test 720 mm result.

        This is a direct evaluator/model-mapping test, NOT an orchestration
        integration test. The orchestrator computes clear spacing from geometry;
        for the default fixture the generated candidate with db=20 gets
        clear_spacing=70, yielding l_d=640 mm. The genuine orchestration
        integration test is ``test_orchestration_path_uses_actual_spacing``.
        """
        from beamgenius.engine.development_length_mabhas9 import (
            evaluate_dev_length_tension,
        )

        # Unit-test reference inputs (same as _tension_base())
        step_direct = evaluate_dev_length_tension(
            steel_grade=SteelGradeClass.S400,
            bar_diameter_mm=20.0,
            yield_stress_mpa=400.0,
            concrete_strength_mpa=25.0,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
            top_bar_placement=False,
            concrete_cover_mm=40.0,
            clear_spacing_mm=60.0,
            apply_k_tr=False,
            apply_excess_reinforcement_reduction=False,
        )
        assert step_direct.outcome is EvaluationOutcome.COMPUTED
        assert step_direct.final_result == pytest.approx(720.0)

        # Integration-path inputs (same values via V1 models)
        geom = BeamGeometry(
            bw_mm=300.0, h_mm=500.0, d_effective_mm=440.0,
            section_type=SectionType.RECTANGULAR,
            clear_cover_mm=40.0, stirrup_diameter_mm=10.0,
            top_bar_placement=False,
        )
        conc = ConcreteMaterial(
            fc_prime_mpa=25.0, lambda_factor=1.0,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
        )
        reb = RebarMaterial(
            fy_mpa=400.0, fyt_mpa=400.0,
            steel_grade=SteelGradeClass.S400,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
        )
        # Simulate what the orchestrator passes for a candidate with db=20
        step_integration = evaluate_dev_length_tension(
            steel_grade=reb.steel_grade,
            bar_diameter_mm=20.0,
            yield_stress_mpa=reb.fy_mpa,
            concrete_strength_mpa=conc.fc_prime_mpa,
            concrete_weight_class=conc.concrete_weight_class,
            coating_class=reb.coating_class,
            top_bar_placement=geom.top_bar_placement,
            concrete_cover_mm=geom.clear_cover_mm,
            clear_spacing_mm=60.0,
            apply_k_tr=False,
            apply_excess_reinforcement_reduction=False,
        )
        assert step_integration.outcome is EvaluationOutcome.COMPUTED
        assert step_integration.final_result == pytest.approx(720.0)
        # Values must match the direct call
        assert step_direct.final_result == pytest.approx(step_integration.final_result)

    def test_orchestration_path_uses_actual_spacing(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Independent orchestration-integration test.

        Verifies the geometry → clear-spacing mapping is correct (not just
        that the evaluator deterministically reproduces its own input).

        Independent calculation (geometry inputs):
          (bw_mm - 2·clear_cover_mm - 2·stirrup_diameter_mm - n_bars·db)
          / (n_bars - 1)
          = (300 - 2·40 - 2·10 - 3·20) / (3 - 1)
          = (300 - 80 - 20 - 60) / 2 = 70.0 mm.

        With top_bar_placement=False (ψ_t=1.0), S400, fc'=25, UNCOATED,
        clear_spacing=70 → evaluate_dev_length_tension yields 640.0 mm.
        """
        from beamgenius.engine.development_length_mabhas9 import (
            evaluate_dev_length_tension,
        )

        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        # Pin the exact candidate: db=20 AND n_bars=3, not just first db=20 match.
        expected_db = 20.0
        expected_n_bars = 3
        expected_spacing = (
            (geometry_top_bar_false.bw_mm
             - 2.0 * geometry_top_bar_false.clear_cover_mm
             - 2.0 * geometry_top_bar_false.stirrup_diameter_mm
             - expected_n_bars * expected_db)
            / (expected_n_bars - 1)
        )
        assert expected_spacing == pytest.approx(70.0), (
            f"Independent spacing calculation disagrees with documented value: "
            f"expected {expected_spacing}"
        )
        db20_step = None
        match_count = 0
        for ld_step in res["ld_steps"]:
            if ld_step.outcome is not EvaluationOutcome.COMPUTED:
                continue
            bar_db = ld_step.normalized_inputs.get("bar_diameter_mm")
            if bar_db is None or bar_db != expected_db:
                continue
            # Match the number of bars from the same trace entry.
            n_bars_from_trace = sum(
                grp.bar_count
                for grp in res["results"][
                    res["ld_steps"].index(ld_step)
                ].candidate.groups
            )
            if n_bars_from_trace != expected_n_bars:
                continue
            db20_step = ld_step
            match_count += 1
        assert match_count == 1, (
            f"Expected exactly one candidate with bar_diameter={expected_db} "
            f"and bar count={expected_n_bars}; found {match_count} matches"
        )
        # Primary assertions: spacing mapping and l_d result are independently checked.
        assert db20_step.normalized_inputs["clear_spacing_mm"] == pytest.approx(
            expected_spacing
        ), (
            f"Orchestrator spacing mapping is wrong: "
            f"got {db20_step.normalized_inputs['clear_spacing_mm']}, "
            f"expected {expected_spacing}"
        )
        assert db20_step.final_result == pytest.approx(640.0), (
            f"Development length result mismatch: "
            f"got {db20_step.final_result}, expected 640.0"
        )
        # Additional check: re-call evaluator with the same inputs; should agree.
        direct = evaluate_dev_length_tension(
            steel_grade=SteelGradeClass.S400,
            bar_diameter_mm=expected_db,
            yield_stress_mpa=400.0,
            concrete_strength_mpa=25.0,
            concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
            coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
            top_bar_placement=False,
            concrete_cover_mm=40.0,
            clear_spacing_mm=expected_spacing,
            apply_k_tr=False,
            apply_excess_reinforcement_reduction=False,
        )
        assert direct.outcome is EvaluationOutcome.COMPUTED
        assert db20_step.final_result == pytest.approx(direct.final_result)


# ---------------------------------------------------------------------------
# Test 2: top_bar_placement=True → COMPUTED with ψ_t=1.3
# ---------------------------------------------------------------------------

class TestComputedTopBarTrue:
    def test_ld_computed_with_top_bar_true(
        self,
        geometry_top_bar_true: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Explicit True → COMPUTED; ψ_t=1.3 applied."""
        res = _run_orchestration(
            geometry=geometry_top_bar_true,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        assert len(res["ld_steps"]) > 0
        for ld_step in res["ld_steps"]:
            assert ld_step.outcome is EvaluationOutcome.COMPUTED
            # ψ_t should be 1.3 when top_bar_placement=True
            assert ld_step.intermediate_values["psi_t"] == pytest.approx(1.3)


# ---------------------------------------------------------------------------
# Test 3: top_bar_placement=None → BLOCKED with MISSING_TOP_BAR_PLACEMENT
# ---------------------------------------------------------------------------

class TestBlockedTopBarNone:
    def test_ld_blocked_when_top_bar_placement_none(
        self,
        geometry_top_bar_none: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """None → UNVERIFIED_RULE_BLOCKED with MISSING_TOP_BAR_PLACEMENT diagnostic."""
        res = _run_orchestration(
            geometry=geometry_top_bar_none,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        assert len(res["ld_steps"]) > 0
        for ld_step in res["ld_steps"]:
            assert ld_step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
            codes = {d.code for d in ld_step.diagnostics}
            assert "MISSING_TOP_BAR_PLACEMENT" in codes
            assert ld_step.final_result is None

    def test_is_compliant_unchanged_when_ld_blocked(
        self,
        geometry_top_bar_none: BeamGeometry,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Blocked ld does NOT affect is_compliant."""
        res_none = _run_orchestration(
            geometry=geometry_top_bar_none,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        res_false = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        # Compliance should be identical (both depend on spacing/cover/capacity only)
        assert res_none["is_compliant_values"] == res_false["is_compliant_values"]


# ---------------------------------------------------------------------------
# Test 4: Missing material classifications → BLOCKED
# ---------------------------------------------------------------------------

class TestBlockedMissingMaterials:
    def test_blocked_when_steel_grade_none(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_missing_steel_grade: RebarMaterial,
    ) -> None:
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_missing_steel_grade,
        )
        for ld_step in res["ld_steps"]:
            assert ld_step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
            codes = {d.code for d in ld_step.diagnostics}
            assert "MISSING_STEEL_GRADE" in codes

    def test_blocked_when_weight_class_none(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_missing_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_missing_weight_class,
            rebar=rebar_with_all_classifications,
        )
        for ld_step in res["ld_steps"]:
            assert ld_step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
            codes = {d.code for d in ld_step.diagnostics}
            assert "MISSING_CONCRETE_WEIGHT_CLASS" in codes

    def test_blocked_when_coating_class_none(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_missing_coating: RebarMaterial,
    ) -> None:
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_missing_coating,
        )
        for ld_step in res["ld_steps"]:
            assert ld_step.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED
            codes = {d.code for d in ld_step.diagnostics}
            assert "MISSING_COATING_CLASS" in codes


# ---------------------------------------------------------------------------
# Test 5: ld_check recorded in CandidateComplianceResult
# ---------------------------------------------------------------------------

class TestLdCheckInResult:
    def test_ld_check_populated_for_supported_candidates(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Every candidate has a non-None ld_check."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        for cr in res["results"]:
            assert cr.ld_check is not None
            assert cr.ld_check.rule_id == "BG-DEV-LENGTH-TENSION-001"

    def test_ld_check_present_for_blocked_candidates(
        self,
        geometry_top_bar_none: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Blocked candidates also have ld_check (not None)."""
        res = _run_orchestration(
            geometry=geometry_top_bar_none,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        for cr in res["results"]:
            assert cr.ld_check is not None
            assert cr.ld_check.outcome is EvaluationOutcome.UNVERIFIED_RULE_BLOCKED


# ---------------------------------------------------------------------------
# Test 6: ld_steps collected in DesignOrchestrationResult
# ---------------------------------------------------------------------------

class TestLdStepsCollection:
    def test_ld_steps_count_matches_candidates(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """ld_steps has exactly one entry per candidate, in order."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        assert len(res["ld_steps"]) == len(res["results"])

    def test_ld_steps_order_matches_results_order(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """ld_steps[i] corresponds to results[i]."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        for i, (cr, ld_step) in enumerate(zip(res["results"], res["ld_steps"])):
            assert cr.ld_check is ld_step
            # Structural match: the ld_step's bar_diameter_mm must equal the
            # candidate's single bar diameter
            assert ld_step.normalized_inputs["bar_diameter_mm"] == (
                cr.candidate.groups[0].bar_diameter_mm
            )


# ---------------------------------------------------------------------------
# Test 7: Mixed-diameter candidates -> layout-level development length
# ---------------------------------------------------------------------------

class TestMixedDiameterLayoutDevelopmentLength:
    """A mixed-diameter layout now receives a COMPUTED development length.

    Before 2026-10-21 it was blocked with SINGLE_DIAMETER_REQUIRED_PHASE_B,
    because the verified per-bar evaluator (Eq. 9-21-1) could only be applied
    to a single diameter. The layout-level composition
    (``engine.development_length_layout_mabhas9``) applies the verified rule
    once per distinct diameter and combines the results as the largest
    per-diameter value, in the manner of Clauses 9-21-4-2 and 9-21-4-5-2.
    """

    def test_mixed_diameter_candidate_is_computed(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """A two-size candidate gets a COMPUTED layout development length."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
            allow_mixed=True,
        )
        # Identify mixed-diameter candidates by inspecting the results
        mixed_indices = [
            i for i, cr in enumerate(res["results"])
            if len(cr.candidate.groups) > 1
        ]
        assert len(mixed_indices) > 0, "Expected at least one mixed-diameter candidate"
        for i in mixed_indices:
            cr = res["results"][i]
            ld = res["ld_steps"][i]
            assert cr.ld_check is ld
            assert ld.outcome is EvaluationOutcome.COMPUTED
            assert ld.final_result is not None
            assert ld.final_result > 0.0
            codes = {d.code for d in ld.diagnostics}
            assert "SINGLE_DIAMETER_REQUIRED_PHASE_B" not in codes
            # The per-diameter composition is reported, so the layout value is
            # auditable rather than a single opaque number.
            intermediates = ld.intermediate_values
            assert intermediates["number_of_distinct_diameters"] == 2.0
            assert intermediates["ld_layout_mm"] == pytest.approx(
                ld.final_result, rel=1e-12
            )

    def test_mixed_diameter_layout_length_is_the_largest_per_diameter_value(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """The layout length is the largest per-diameter value, and it is NOT
        a representative-diameter value computed with the layout's own gap:
        the larger diameter is evaluated with the conservative equivalent
        clear spacing, which can only increase its development length."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
            allow_mixed=True,
        )
        checked = 0
        for i, cr in enumerate(res["results"]):
            if len(cr.candidate.groups) <= 1:
                continue
            ld = res["ld_steps"][i]
            assert ld.outcome is EvaluationOutcome.COMPUTED
            intermediates = ld.intermediate_values
            per_diameter = [
                value
                for key, value in intermediates.items()
                if key.startswith("ld_diameter_")
            ]
            assert len(per_diameter) == 2
            assert ld.final_result == pytest.approx(max(per_diameter), rel=1e-12)
            # The governing diameter is the one that produced the layout value.
            governing = intermediates["governing_diameter_mm"]
            assert governing == max(
                float(g.bar_diameter_mm) for g in cr.candidate.groups
            )
            checked += 1
        assert checked > 0


# ---------------------------------------------------------------------------
# Test 8: is_compliant unaffected by ld outcomes
# ---------------------------------------------------------------------------

class TestComplianceUnaffected:
    def test_compliance_unchanged_by_ld_blocked(
        self,
        geometry_top_bar_none: BeamGeometry,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """is_compliant is the same whether ld is BLOCKED or COMPUTED."""
        res_blocked = _run_orchestration(
            geometry=geometry_top_bar_none,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        res_computed = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        assert res_blocked["is_compliant_values"] == res_computed["is_compliant_values"]

    def test_compliance_only_from_spacing_cover_capacity(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """is_compliant depends only on the three existing checks."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        for cr in res["results"]:
            expected = (
                cr.spacing_check.outcome == EvaluationOutcome.PASS
                and cr.cover_check.outcome == EvaluationOutcome.PASS
                and cr.capacity_check.outcome == EvaluationOutcome.PASS
            )
            assert cr.is_compliant == expected


# ---------------------------------------------------------------------------
# Test 9: Candidate ordering unchanged
# ---------------------------------------------------------------------------

class TestCandidateOrderingUnchanged:
    def test_order_same_with_and_without_ld(
        self,
        geometry_top_bar_none: BeamGeometry,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Candidate labels appear in identical order regardless of ld outcome."""
        res_blocked = _run_orchestration(
            geometry=geometry_top_bar_none,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        res_computed = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        labels_blocked = [r.candidate.label for r in res_blocked["results"]]
        labels_computed = [r.candidate.label for r in res_computed["results"]]
        assert labels_blocked == labels_computed

    def test_compliant_subset_same(
        self,
        geometry_top_bar_none: BeamGeometry,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Compliant candidate set is identical whether ld is blocked or computed."""
        res_blocked = _run_orchestration(
            geometry=geometry_top_bar_none,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        res_computed = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        labels_blocked = {c.label for c in res_blocked["compliant_candidates"]}
        labels_computed = {c.label for c in res_computed["compliant_candidates"]}
        assert labels_blocked == labels_computed


# ---------------------------------------------------------------------------
# Test 10: Existing behavior unchanged
# ---------------------------------------------------------------------------

class TestExistingBehaviorUnchanged:
    def test_existing_spacing_cover_capacity_checks_still_run(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """Spacing, cover, and capacity traces are still present."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        for cr in res["results"]:
            assert cr.spacing_check is not None
            assert cr.cover_check is not None
            assert cr.capacity_check is not None

    def test_no_development_length_filtering_added(
        self,
        geometry_top_bar_false: BeamGeometry,
        concrete_with_weight_class: ConcreteMaterial,
        rebar_with_all_classifications: RebarMaterial,
    ) -> None:
        """The orchestrator does not filter candidates by l_d."""
        res = _run_orchestration(
            geometry=geometry_top_bar_false,
            concrete=concrete_with_weight_class,
            rebar=rebar_with_all_classifications,
        )
        # All candidates should be present in results, regardless of l_d outcome
        assert len(res["results"]) > 0
        # ld_check values may vary but should not remove candidates
        for cr in res["results"]:
            assert cr.ld_check is not None
