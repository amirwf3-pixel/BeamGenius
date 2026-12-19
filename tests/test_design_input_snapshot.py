"""Contract tests for the immutable orchestration input snapshot.

These tests cover the second V1 deliverable: a governed, immutable record of
the inputs actually consumed by ``run_design_orchestration``, its attachment to
``DesignOrchestrationResult``, and its projection into the design report.

They assert:

* every documented orchestration input is captured, with required and optional
  inputs distinguished,
* values are stored verbatim (no rounding, no unit conversion, no default
  substitution) and absent inputs stay absent,
* the snapshot is immutable and independent of later mutation of the caller's
  objects,
* the snapshot cannot mutate the caller's objects either,
* the report carries the snapshot, stays valid strict JSON, and keeps every
  pre-existing field and status mapping stable,
* legacy (manually constructed) results report a missing snapshot honestly,
* no rule status, execution gate or engineering result changed.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any, Dict, Tuple

import pytest

from beamgenius import design_report_json, design_report_text
from beamgenius.domain.enums import (
    ConcreteCoverExposureClass,
    ConcreteCoverMemberClass,
    CoverReinforcementType,
    FlangeCondition,
    JurisdictionMode,
    SectionType,
)
from beamgenius.engine.support_reinforcement_mabhas9 import (
    SupportContinuationType,
)
from beamgenius.domain.models import (
    BeamGeometry,
    ConcreteMaterial,
    RebarGroup,
    RebarMaterial,
    StirrupLayout,
)
from beamgenius.engine.design_orchestration import (
    INPUT_SNAPSHOT_SCHEMA_VERSION,
    SNAPSHOT_OPTIONAL_INPUT_DEFAULTS,
    SNAPSHOT_REQUIRED_INPUT_FIELDS,
    DesignInputSnapshot,
    DesignOrchestrationResult,
    InputOrigin,
    run_design_orchestration,
)
from beamgenius.registry import get_rule, list_all_rules, list_blocked_rules
from beamgenius.report import SCHEMA_VERSION, build_design_report

# ---------------------------------------------------------------------------
# Golden values captured before the snapshot was introduced. These pin the
# engineering behaviour of the representative design run so that adding the
# snapshot cannot silently change calculations, ordering or rule outcomes.
# ---------------------------------------------------------------------------

_GOLDEN_AS_DESIGN_MM2 = 662.6189315599512
_GOLDEN_CANDIDATE_LABELS = (
    "6Φ12",
    "2Φ22",
    "3Φ18",
    "5Φ14",
    "7Φ12",
    "4Φ16",
    "8Φ12",
    "6Φ14",
    "3Φ20",
    "2Φ25",
)
_GOLDEN_COMPLIANT_COUNT = 2
_GOLDEN_RECOMMENDED_LABEL = "5Φ14"
_GOLDEN_OUTCOMES = (
    ("FAIL", "PASS", "PASS", "PASS", "UNVERIFIED_RULE_BLOCKED", "PASS"),
    ("PASS", "FAIL", "PASS", "NOT_APPLICABLE", "UNVERIFIED_RULE_BLOCKED", "PASS"),
    ("PASS", "FAIL", "PASS", "PASS", "UNVERIFIED_RULE_BLOCKED", "PASS"),
    ("PASS", "PASS", "PASS", "PASS", "UNVERIFIED_RULE_BLOCKED", "PASS"),
    ("FAIL", "PASS", "PASS", "PASS", "UNVERIFIED_RULE_BLOCKED", "PASS"),
    ("PASS", "PASS", "PASS", "PASS", "UNVERIFIED_RULE_BLOCKED", "PASS"),
    ("FAIL", "PASS", "PASS", "PASS", "UNVERIFIED_RULE_BLOCKED", "EXEMPT"),
    ("FAIL", "PASS", "PASS", "PASS", "UNVERIFIED_RULE_BLOCKED", "EXEMPT"),
    ("PASS", "FAIL", "PASS", "PASS", "UNVERIFIED_RULE_BLOCKED", "EXEMPT"),
    ("PASS", "FAIL", "PASS", "NOT_APPLICABLE", "UNVERIFIED_RULE_BLOCKED", "EXEMPT"),
)
# The sixth column is the BG-FLEX-MIN-001 outcome added on 2026-10-21, when
# the minimum-reinforcement floor was re-evaluated per candidate at the
# candidate's own effective depth (it had previously been evaluated once, at
# the preliminary design depth, inside the As,design computation). The
# As,design value, the candidate labels, the compliant count, the
# recommended label and the outcomes of the five pre-existing checks are
# UNCHANGED by that correction - only the reported check tally grew, because
# a mandatory code rule is now reported per candidate.
#
# The tally was corrected again on 2026-10-21: `checks_summary` counts the
# DISTINCT evaluated step, and the candidate development-length evaluation -
# stored both as `results[*].ld_check` and in `ld_steps`, and projected in
# both `per_candidate_checks` and `development_length_steps` - is ONE
# evaluation. It had therefore been counted twice (10 candidates -> 10 extra
# UNVERIFIED_RULE_BLOCKED). The five pre-existing check outcomes per candidate,
# the As,design value, the candidate labels, the compliant count and the
# recommended label are unchanged.
_GOLDEN_CHECKS_SUMMARY = {
    "PASS": 40,
    "FAIL": 8,
    "NOT_EVALUATED": 2,
    "UNVERIFIED_RULE_BLOCKED": 10,
}

# Registry shape baseline. The blocked count rose from 48 to 50 on 2026-10-18 when
# BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001 / -HIGH-001 were demoted to VERIFY_PENDING
# (undefined effective-section-height term). The total rose from 125 to 126 when
# BG-INTEG-PERIMETER-001 (Clause 9-11-6-6-1, VERIFIED in docs/VERIFIED_RULES.md)
# was registered and implemented; no existing rule changed status or meaning. The
# total rose from 126 to 127 when BG-SUPPORT-POS-001 (Clauses 9-11-6-3-1 /
# 9-11-6-3-2, VERIFIED in docs/VERIFIED_RULES.md) was registered and implemented.
# The total rose from 127 to 128 when BG-FLEX-EXT-001 (Clause 9-11-6-2-4,
# VERIFIED in docs/VERIFIED_RULES.md) was registered and implemented; the
# BG-FLEX-EXT-PENDING sentinel stays blocked and unchanged.
# The total rose from 128 to 129 when BG-ANCH-SUPPORT-001 (Clause
# 9-11-6-3-3, VERIFIED in docs/VERIFIED_RULES.md on 2026-10-23 after the
# official errata item 20 resolved the printed comparison direction) was
# registered and implemented. No existing rule changed status or meaning.
_GOLDEN_TOTAL_RULES = 129
_GOLDEN_BLOCKED_RULES = 50


# ---------------------------------------------------------------------------
# Fixtures / builders
# ---------------------------------------------------------------------------


def _geometry(**overrides: Any) -> BeamGeometry:
    values: Dict[str, Any] = dict(
        bw_mm=300.0,
        h_mm=500.0,
        d_effective_mm=440.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0,
        stirrup_diameter_mm=10.0,
    )
    values.update(overrides)
    return BeamGeometry(**values)


def _concrete() -> ConcreteMaterial:
    return ConcreteMaterial(fc_prime_mpa=25.0, lambda_factor=1.0)


def _rebar() -> RebarMaterial:
    return RebarMaterial(fy_mpa=400.0, fyt_mpa=400.0, es_mpa=200000.0)


@pytest.fixture
def design_result() -> DesignOrchestrationResult:
    return run_design_orchestration(
        _geometry(), _concrete(), _rebar(), mu_nmm=100e6, aggregate_size_mm=20.0
    )


def _snapshot_input_field_names() -> Tuple[str, ...]:
    names = tuple(
        field.name
        for field in dataclasses.fields(DesignInputSnapshot)
        if field.name != "schema_version"
    )
    return names


# ---------------------------------------------------------------------------
# 1. Capture coverage
# ---------------------------------------------------------------------------


class TestCaptureCoverage:
    def test_snapshot_is_attached_on_the_success_path(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        assert design_result.inputs is not None
        assert isinstance(design_result.inputs, DesignInputSnapshot)

    def test_snapshot_is_attached_on_early_returns(self) -> None:
        """A run that cannot proceed still records the inputs it received."""
        result = run_design_orchestration(
            _geometry(), _concrete(), _rebar(), mu_nmm=100e6, aggregate_size_mm=None
        )
        assert result.inputs is not None
        assert result.inputs.aggregate_size_mm is None
        assert [d.code for d in result.diagnostics] == ["MISSING_AGGREGATE_SIZE"]
        assert result.inputs.input_origin("aggregate_size_mm") is InputOrigin.ABSENT

    def test_snapshot_is_attached_when_no_candidate_is_found(self) -> None:
        """The 'no candidate' early return also records the inputs used."""
        result = run_design_orchestration(
            _geometry(),
            _concrete(),
            _rebar(),
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
            max_bars=2,
            max_excess_ratio=0.0,
        )
        assert result.candidates == ()
        assert [d.code for d in result.diagnostics] == ["NO_CANDIDATES_FOUND"]
        assert result.inputs is not None
        assert result.inputs.min_bars == 2
        assert result.inputs.max_bars == 2
        assert result.inputs.max_excess_ratio == 0.0
        assert result.inputs.input_origin("max_bars") is InputOrigin.SUPPLIED

    def test_required_inputs_are_captured_verbatim(self) -> None:
        geometry = _geometry(
            d_effective_mm=437.5, tension_rebar_groups=(RebarGroup(25.0, 4, 1),)
        )
        concrete = ConcreteMaterial(fc_prime_mpa=30.0, lambda_factor=0.85)
        rebar = RebarMaterial(fy_mpa=420.0, fyt_mpa=300.0, es_mpa=210000.0)
        result = run_design_orchestration(
            geometry, concrete, rebar, mu_nmm=123456789.0, aggregate_size_mm=20.0
        )
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.mu_nmm == 123456789.0
        assert snapshot.geometry.bw_mm == geometry.bw_mm
        assert snapshot.geometry.tension_rebar_groups == geometry.tension_rebar_groups
        assert snapshot.concrete.fc_prime_mpa == 30.0
        assert snapshot.concrete.lambda_factor == 0.85
        assert snapshot.rebar.fy_mpa == 420.0
        assert snapshot.rebar.fyt_mpa == 300.0
        assert snapshot.rebar.es_mpa == 210000.0

    def test_every_documented_optional_input_is_captured(self) -> None:
        stirrups = StirrupLayout(12.0, 2, 200.0, 150.0)
        result = run_design_orchestration(
            _geometry(),
            _concrete(),
            _rebar(),
            mu_nmm=100e6,
            coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
            cover_member_class=ConcreteCoverMemberClass.COLUMN,
            cover_reinforcement_type=CoverReinforcementType.TRANSVERSE,
            aggregate_size_mm=25.0,
            max_excess_ratio=0.25,
            min_bars=3,
            max_bars=6,
            allow_mixed_two_sizes=True,
            vu_n=120e3,
            stirrups=stirrups,
            provided_tie_diameter_mm=12.0,
            provided_spacing_s_mm=200.0,
            longitudinal_yield_strength_mpa=400.0,
            provided_clear_spacing_mm=60.0,
            nu_n=25e3,
            has_minimum_shear_reinforcement=False,
            use_detailed_rho_w_equation=True,
            rho_w=0.012,
            ag_mm2=150000.0,
            support_type=SupportContinuationType.SIMPLE,
        )
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.coverage_exposure is ConcreteCoverExposureClass.NOT_EXPOSED
        assert snapshot.cover_member_class is ConcreteCoverMemberClass.COLUMN
        assert snapshot.cover_reinforcement_type is CoverReinforcementType.TRANSVERSE
        assert snapshot.aggregate_size_mm == 25.0
        assert snapshot.max_excess_ratio == 0.25
        assert snapshot.min_bars == 3
        assert snapshot.max_bars == 6
        assert snapshot.allow_mixed_two_sizes is True
        assert snapshot.vu_n == 120e3
        assert snapshot.stirrups == stirrups
        assert snapshot.provided_tie_diameter_mm == 12.0
        assert snapshot.provided_spacing_s_mm == 200.0
        assert snapshot.longitudinal_yield_strength_mpa == 400.0
        assert snapshot.provided_clear_spacing_mm == 60.0
        assert snapshot.nu_n == 25e3
        assert snapshot.has_minimum_shear_reinforcement is False
        assert snapshot.use_detailed_rho_w_equation is True
        assert snapshot.rho_w == 0.012
        assert snapshot.ag_mm2 == 150000.0
        assert snapshot.support_type is SupportContinuationType.SIMPLE
        # ...and each one is labelled as caller-supplied.
        for field_name in (
            "coverage_exposure",
            "cover_member_class",
            "cover_reinforcement_type",
            "aggregate_size_mm",
            "max_excess_ratio",
            "min_bars",
            "max_bars",
            "allow_mixed_two_sizes",
            "vu_n",
            "stirrups",
            "provided_tie_diameter_mm",
            "provided_spacing_s_mm",
            "longitudinal_yield_strength_mpa",
            "provided_clear_spacing_mm",
            "nu_n",
            "has_minimum_shear_reinforcement",
            "use_detailed_rho_w_equation",
            "rho_w",
            "ag_mm2",
            "support_type",
        ):
            assert snapshot.input_origin(field_name) is InputOrigin.SUPPLIED, field_name

    def test_jurisdiction_mode_is_captured_when_non_default(self) -> None:
        result = run_design_orchestration(
            _geometry(),
            _concrete(),
            _rebar(),
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
            jurisdiction_mode=JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY,
        )
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.jurisdiction_mode is (
            JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY
        )
        assert snapshot.input_origin("jurisdiction_mode") is InputOrigin.SUPPLIED
        # The blocked run still records inputs.
        assert result.as_design_mm2 is None

    def test_recorded_field_set_is_exhaustive(self) -> None:
        """Every snapshot data field is a recorded input; no extras, no gaps."""
        declared = set(_snapshot_input_field_names())
        assert declared == set(SNAPSHOT_REQUIRED_INPUT_FIELDS) | set(
            SNAPSHOT_OPTIONAL_INPUT_DEFAULTS
        )
        # And the constructor covers exactly those fields.
        # 32 since the two Clause 9-11-6-3-3 (BG-ANCH-SUPPORT-001) inputs
        # were recorded on 2026-10-23: the support placement length l_a and
        # the bar-end confinement state. Both are opt-in and default to None.
        # 33 since support_type was added on 2026-10-23 to gate applicability.
        assert len(declared) == 33

    def test_origins_cover_every_field_in_a_stable_order(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        snapshot = design_result.inputs
        assert snapshot is not None
        origins = snapshot.input_origins()
        assert list(origins) == list(SNAPSHOT_REQUIRED_INPUT_FIELDS) + list(
            SNAPSHOT_OPTIONAL_INPUT_DEFAULTS
        )

    def test_unknown_field_is_rejected(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        snapshot = design_result.inputs
        assert snapshot is not None
        with pytest.raises(KeyError):
            snapshot.input_origin("not_an_input")


# ---------------------------------------------------------------------------
# 2. Provenance, defaults and absence
# ---------------------------------------------------------------------------


class TestProvenanceAndAbsence:
    def test_required_inputs_are_labelled_required(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        snapshot = design_result.inputs
        assert snapshot is not None
        for field_name in SNAPSHOT_REQUIRED_INPUT_FIELDS:
            assert snapshot.input_origin(field_name) is InputOrigin.REQUIRED

    def test_omitted_optionals_use_the_documented_default(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        snapshot = design_result.inputs
        assert snapshot is not None
        # The run genuinely used these documented defaults.
        assert snapshot.max_excess_ratio == 0.50
        assert snapshot.min_bars == 2
        assert snapshot.max_bars == 8
        assert snapshot.allow_mixed_two_sizes is False
        assert snapshot.nu_n == 0.0
        assert snapshot.has_minimum_shear_reinforcement is True
        assert snapshot.use_detailed_rho_w_equation is False
        assert snapshot.jurisdiction_mode is JurisdictionMode.MABHAS_9_COMPLIANCE
        assert snapshot.input_origin("max_excess_ratio") is InputOrigin.DEFAULT
        assert snapshot.input_origin("nu_n") is InputOrigin.DEFAULT

    def test_absent_optionals_stay_absent(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        snapshot = design_result.inputs
        assert snapshot is not None
        for field_name in (
            "vu_n",
            "stirrups",
            "provided_tie_diameter_mm",
            "provided_spacing_s_mm",
            "longitudinal_yield_strength_mpa",
            "provided_clear_spacing_mm",
            "rho_w",
            "ag_mm2",
        ):
            assert getattr(snapshot, field_name) is None, field_name
            assert snapshot.input_origin(field_name) is InputOrigin.ABSENT, field_name

    def test_no_guessed_default_replaces_an_absent_value(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        """Absent optional inputs must not be back-filled with plausible values."""
        snapshot = design_result.inputs
        assert snapshot is not None
        assert snapshot.stirrups is None
        assert snapshot.provided_spacing_s_mm is None
        assert snapshot.rho_w is None
        assert snapshot.ag_mm2 is None
        report_inputs = build_design_report(design_result)["inputs"]
        assert report_inputs is not None
        assert report_inputs["shear"]["stirrups"] is None
        assert report_inputs["shear"]["provided_spacing_s_mm"] is None
        assert report_inputs["shear"]["rho_w"] is None
        assert report_inputs["shear"]["ag_mm2"] is None
        assert report_inputs["design_actions"]["vu_n"] is None


# ---------------------------------------------------------------------------
# 3. Immutability and independence
# ---------------------------------------------------------------------------


class TestImmutability:
    def test_snapshot_rejects_attribute_assignment(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        snapshot = design_result.inputs
        assert snapshot is not None
        with pytest.raises(dataclasses.FrozenInstanceError):
            snapshot.mu_nmm = 1.0  # type: ignore[misc]
        with pytest.raises(dataclasses.FrozenInstanceError):
            snapshot.min_bars = 99  # type: ignore[misc]

    def test_snapshot_is_independent_of_the_callers_geometry(self) -> None:
        geometry = _geometry(
            d_effective_mm=437.5, tension_rebar_groups=(RebarGroup(25.0, 4, 1),)
        )
        result = run_design_orchestration(
            geometry, _concrete(), _rebar(), mu_nmm=100e6, aggregate_size_mm=20.0
        )
        snapshot = result.inputs
        assert snapshot is not None
        assert snapshot.geometry is not geometry

        # Simulate later mutation of the caller-owned object (bypassing the
        # frozen guard, which is the only way a caller could mutate it).
        object.__setattr__(geometry, "bw_mm", 999.0)
        object.__setattr__(geometry, "clear_cover_mm", 5.0)
        object.__setattr__(geometry, "tension_rebar_groups", ())

        assert snapshot.geometry.bw_mm == 300.0
        assert snapshot.geometry.clear_cover_mm == 40.0
        assert snapshot.geometry.tension_rebar_groups == (RebarGroup(25.0, 4, 1),)

    def test_snapshot_is_independent_of_the_callers_materials_and_stirrups(
        self,
    ) -> None:
        concrete = _concrete()
        rebar = _rebar()
        stirrups = StirrupLayout(10.0, 2, 150.0)
        result = run_design_orchestration(
            _geometry(),
            concrete,
            rebar,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
            vu_n=100e3,
            stirrups=stirrups,
        )
        snapshot = result.inputs
        assert snapshot is not None

        object.__setattr__(concrete, "fc_prime_mpa", 1.0)
        object.__setattr__(rebar, "fy_mpa", 1.0)
        object.__setattr__(stirrups, "num_legs", 4)

        assert snapshot.concrete.fc_prime_mpa == 25.0
        assert snapshot.rebar.fy_mpa == 400.0
        assert snapshot.stirrups is not None
        assert snapshot.stirrups.num_legs == 2

    def test_orchestration_does_not_mutate_caller_inputs(self) -> None:
        geometry = _geometry(
            d_effective_mm=437.5,
            tension_rebar_groups=(RebarGroup(25.0, 4, 1),),
            is_bundled=False,
            top_bar_placement=False,
        )
        concrete = _concrete()
        rebar = _rebar()
        stirrups = StirrupLayout(10.0, 2, 150.0)
        before_geometry = dataclasses.replace(geometry)
        before_concrete = dataclasses.replace(concrete)
        before_rebar = dataclasses.replace(rebar)
        before_stirrups = dataclasses.replace(stirrups)

        run_design_orchestration(
            geometry,
            concrete,
            rebar,
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
            vu_n=100e3,
            stirrups=stirrups,
        )

        assert geometry == before_geometry
        assert concrete == before_concrete
        assert rebar == before_rebar
        assert stirrups == before_stirrups

    def test_snapshot_values_are_not_shared_between_runs(self) -> None:
        first = run_design_orchestration(
            _geometry(), _concrete(), _rebar(), mu_nmm=100e6, aggregate_size_mm=20.0
        )
        second = run_design_orchestration(
            _geometry(), _concrete(), _rebar(), mu_nmm=100e6, aggregate_size_mm=20.0
        )
        assert first.inputs is not None and second.inputs is not None
        assert first.inputs == second.inputs
        assert first.inputs.geometry is not second.inputs.geometry


# ---------------------------------------------------------------------------
# 4. Report integration
# ---------------------------------------------------------------------------


class TestReportIntegration:
    def test_report_carries_the_snapshot_and_is_valid_json(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        document = json.loads(design_report_json(design_result))
        snapshot_payload = document["inputs"]
        assert snapshot_payload is not None
        assert snapshot_payload["schema_version"] == INPUT_SNAPSHOT_SCHEMA_VERSION
        assert set(snapshot_payload["origins"]) == set(_snapshot_input_field_names())

    def test_report_schema_version_documents_the_additive_change(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        document = json.loads(design_report_json(design_result))
        # 1.11 is additive: new fields inside ``recommendation_status`` and a
        # finalization-scope / effective-depth-conflict limitation; 1.12
        # corrects the meaning of ``is_finalizable`` (gating predicate,
        # owner-authorized 2026-11-27) without adding, removing or retyping
        # any field — so every 1.0 top-level field is still present.
        assert SCHEMA_VERSION == "1.12"
        assert document["schema_version"] == "1.12"
        # Every 1.0 field is still present.
        assert set(document) >= {
            "report_kind",
            "mode",
            "overall_status",
            "is_finalizable",
            "check_verdict",
            "check_verdict_reason",
            "as_design",
            "candidates",
            "compliant_candidate_count",
            "recommended_candidate",
            "per_candidate_checks",
            "checks_summary",
            "shear",
            "development_length_steps",
            "flexural_extension",
            "selection_rationale",
            "diagnostics",
            "limitations",
            "warnings",
        }

    def test_snapshot_values_and_units_are_preserved_in_the_report(self) -> None:
        result = run_design_orchestration(
            _geometry(), _concrete(), _rebar(), mu_nmm=100e6, aggregate_size_mm=20.0
        )
        inputs = json.loads(design_report_json(result))["inputs"]
        assert inputs["design_actions"]["mu_nmm"] == {
            "value": 100000000.0,
            "unit": "N*mm",
        }
        assert inputs["detailing"]["aggregate_size_mm"] == {
            "value": 20.0,
            "unit": "mm",
        }
        assert inputs["geometry"]["bw_mm"] == {"value": 300.0, "unit": "mm"}
        assert inputs["concrete"]["fc_prime_mpa"] == {"value": 25.0, "unit": "MPa"}
        assert inputs["rebar"]["fy_mpa"] == {"value": 400.0, "unit": "MPa"}
        assert inputs["catalog_constraints"]["min_bars"] == {
            "value": 2,
            "unit": "count",
        }
        assert inputs["governance"]["jurisdiction_mode"] == "MABHAS_9_COMPLIANCE"

    def test_report_serialization_stays_deterministic(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        assert design_report_json(design_result) == design_report_json(design_result)

    def test_text_report_shows_input_values(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        text = design_report_text(design_result)
        assert "INPUTS" in text
        assert "snapshot_schema_version: 1.0" in text
        assert "bw=300.0 mm" in text
        assert "fc'=25.0 MPa" in text
        assert "Mu=100000000.0 N*mm" in text
        assert "aggregate_size=20.0 mm" in text
        assert "input provenance:" in text
        # Newly added development-length input fields should be absent (None)
        # when not supplied by the caller.
        for field in (
            "steel_grade",
            "concrete_weight_class",
            "coating_class",
            "top_bar_placement",
        ):
            assert field in text, f"Missing absent field: {field}"
        # Pre-existing absent fields should still appear.
        for field in (
            "ag_mm2",
            "flexural_extension_provided_mm",
            "flexural_extension_required_development_length_mm",
            "longitudinal_yield_strength_mpa",
        ):
            assert field in text, f"Missing absent field: {field}"

    def test_text_report_shows_check_mode_rebar_groups(self) -> None:
        geometry = _geometry(
            d_effective_mm=437.5,
            tension_rebar_groups=(RebarGroup(25.0, 4, 1),),
            is_bundled=False,
            top_bar_placement=False,
        )
        result = run_design_orchestration(
            geometry, _concrete(), _rebar(), mu_nmm=100e6, aggregate_size_mm=20.0
        )
        text = design_report_text(result)
        assert "4Φ25.0 (layer 1)" in text
        assert "mode: CHECK" in text

    def test_legacy_result_reports_a_missing_snapshot_honestly(self) -> None:
        """A manually constructed result has no inputs; the report says so."""
        legacy = DesignOrchestrationResult(
            as_design_mm2=None,
            candidates=(),
            results=(),
            compliant_candidates=(),
        )
        assert legacy.inputs is None
        document = json.loads(design_report_json(legacy))
        assert document["inputs"] is None
        assert any(
            "No input snapshot is attached" in limitation
            for limitation in document["limitations"]
        )
        text = design_report_text(legacy)
        assert "no input snapshot attached to this result" in text
        assert "No input snapshot is attached" in text

    def test_snapshot_does_not_change_any_other_report_field(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        """Removing the snapshot changes only `inputs` and `limitations`."""
        with_snapshot = json.loads(design_report_json(design_result))
        without_snapshot = json.loads(
            design_report_json(dataclasses.replace(design_result, inputs=None))
        )
        assert with_snapshot["inputs"] is not None
        assert without_snapshot["inputs"] is None
        for key in with_snapshot:
            if key in ("inputs", "limitations"):
                continue
            assert with_snapshot[key] == without_snapshot[key], key


# ---------------------------------------------------------------------------
# 5. Engineering behaviour is unchanged
# ---------------------------------------------------------------------------


class TestEngineeringUnchanged:
    def test_golden_design_values_are_unchanged(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        assert design_result.as_design_mm2 == _GOLDEN_AS_DESIGN_MM2
        assert tuple(c.label for c in design_result.candidates) == (
            _GOLDEN_CANDIDATE_LABELS
        )
        assert len(design_result.compliant_candidates) == _GOLDEN_COMPLIANT_COUNT
        assert design_result.recommended_candidate is not None
        assert design_result.recommended_candidate.label == _GOLDEN_RECOMMENDED_LABEL
        outcomes = tuple(
            (
                r.spacing_check.outcome.name,
                r.cover_check.outcome.name,
                r.capacity_check.outcome.name,
                (
                    r.rect_tie_unrestrained_check.outcome.name
                    if r.rect_tie_unrestrained_check is not None
                    else None
                ),
                r.ld_check.outcome.name if r.ld_check is not None else None,
                (
                    r.min_reinforcement_check.outcome.name
                    if r.min_reinforcement_check is not None
                    else None
                ),
            )
            for r in design_result.results
        )
        assert outcomes == _GOLDEN_OUTCOMES

    def test_golden_report_summary_is_unchanged(
        self, design_result: DesignOrchestrationResult
    ) -> None:
        document = json.loads(design_report_json(design_result))
        assert document["checks_summary"] == _GOLDEN_CHECKS_SUMMARY
        # The overall status distinguishes the four states: this design's
        # mandatory checks were evaluated but could not be judged (the
        # anchorage datum is not defined, the shear design was not requested
        # and the development length needs typed inputs), so the status is
        # UNVERIFIED_RULE_BLOCKED - not PASS, not FAIL, and not
        # NOT_EVALUATED (which is reserved for a run that evaluated nothing).
        assert document["overall_status"] == "UNVERIFIED_RULE_BLOCKED"
        assert document["is_finalizable"] is False

    def test_snapshot_does_not_change_shear_results(self) -> None:
        result = run_design_orchestration(
            _geometry(),
            _concrete(),
            _rebar(),
            mu_nmm=100e6,
            aggregate_size_mm=20.0,
            vu_n=100e3,
            stirrups=StirrupLayout(10.0, 2, 150.0),
            provided_tie_diameter_mm=10.0,
            provided_spacing_s_mm=150.0,
        )
        assert result.shear_required_mm2_per_mm == 0.11494544770504135
        assert result.shear_min_mm2_per_mm == 0.2625
        assert result.shear_s_max_mm == 221.5
        assert result.shear_compliant is True
        assert result.shear_domain is not None
        assert [
            (s.rule_id, s.outcome.name) for s in result.shear_domain.steps
        ] == [
            ("BG-TRANS-TIE-DIA-001", "UNVERIFIED_RULE_BLOCKED"),
            ("BG-TRANS-TIE-SPACING-001", "UNVERIFIED_RULE_BLOCKED"),
        ]

    def test_rule_registry_and_gates_are_unchanged(self) -> None:
        assert len(list_all_rules()) == _GOLDEN_TOTAL_RULES
        assert len(list_blocked_rules()) == _GOLDEN_BLOCKED_RULES
        doubly = get_rule("BG-FLEX-RECT-DOUBLY-001")
        assert doubly.execution_allowed is False
        assert doubly.status.name == "VERIFY_PENDING"
        pending = get_rule("BG-FLEX-DOUBLY-REINF-PENDING")
        assert pending.execution_allowed is False
        assert pending.status.name == "VERIFY_PENDING"
