"""Focused CLI regression tests for bgdesign entry point.

Tests cover:
- Successful PASS+finalizable invocation reproducing the verified
  ``test_support_anchorage_9_11_6_3_3.TestFinalIsReachableWithinScope``
  fixture inputs.
- JSON vs text output parity (same structured fields).
- Non-zero exit code for blocked/incomplete input.
- Equivalence between CLI-invoked orchestration and direct
  ``run_design_orchestration`` for the same inputs.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

# Go up two levels from this file to reach project/ so the package is importable.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT / "src"))

from beamgenius.domain.enums import (
    BarCoatingClass,
    ConcreteCoverExposureClass,
    ConcreteCoverMemberClass,
    ConcreteWeightClass,
    CoverReinforcementType,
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
from beamgenius.engine.design_orchestration import run_design_orchestration
from beamgenius.engine.support_reinforcement_mabhas9 import SupportContinuationType
from beamgenius.report import build_design_report


# ---------------------------------------------------------------------------
# Shared fixture-like command / kwargs
# ---------------------------------------------------------------------------

# Inputs match ``TestFinalIsReachableWithinScope._final_run`` with the one
# explicit ``d_effective_mm=435.0`` carried through so the fixture's PASS +
# finalizable outcome is reproduced verbatim via CLI.
_FIXTURE_CMD_BASE = [
    sys.executable, "-m", "beamgenius.cli",
    "--bw", "400",
    "--h", "500",
    "--d", "435",
    "--clear-cover", "40",
    "--stirrup-dia", "10",
    "--fc", "35",
    "--fy", "400",
    "--mu", "150000000",
    "--vu", "150000",
    "--aggregate", "20",
    "--exposure", "NOT_EXPOSED",
    "--support", "SIMPLE",
    "--anchorage-length", "600",
    "--top-bar-placement", "false",
    "--stirrup-legs", "2",
    "--stirrup-spacing", "150",
    "--tie-dia", "10",
    "--tie-clear-spacing", "100",
    "--tie-spacing", "150",
    "--longitudinal-fy", "400",
]


def _cli_run(*, json_out: bool = False, extra_args: list[str] | None = None) -> subprocess.CompletedProcess[str]:
    cmd = list(_FIXTURE_CMD_BASE)
    if json_out:
        cmd.append("--json")
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(_PROJECT_ROOT))


def _kwargs() -> dict[str, Any]:
    """Keyword arguments equivalent to the CLI fixture invocation."""
    return dict(
        mu_nmm=150.0e6,
        vu_n=150.0e3,
        aggregate_size_mm=20.0,
        coverage_exposure=ConcreteCoverExposureClass.NOT_EXPOSED,
        cover_member_class=ConcreteCoverMemberClass.BEAM,
        cover_reinforcement_type=CoverReinforcementType.LONGITUDINAL,
        jurisdiction_mode=JurisdictionMode.MABHAS_9_COMPLIANCE,
        stirrups=StirrupLayout(bar_diameter_mm=10.0, num_legs=2, longitudinal_spacing_s_mm=150.0),
        provided_tie_diameter_mm=10.0,
        provided_spacing_s_mm=150.0,
        provided_clear_spacing_mm=100.0,
        longitudinal_yield_strength_mpa=400.0,
        support_anchorage_placement_length_mm=600.0,
        support_anchorage_bar_ends_confined=False,
        support_type=SupportContinuationType.SIMPLE,
        top_bar_placement=False,
    )


def _direct_result() -> Any:
    from beamgenius.domain.enums import SectionType, FlangeCondition
    geom = BeamGeometry(
        bw_mm=400.0, h_mm=500.0, d_effective_mm=435.0,
        section_type=SectionType.RECTANGULAR,
        flange_condition=FlangeCondition.NO_FLANGE,
        clear_cover_mm=40.0, stirrup_diameter_mm=10.0, is_bundled=False,
    )
    conc = ConcreteMaterial(
        fc_prime_mpa=35.0, concrete_weight_class=ConcreteWeightClass.NORMAL_WEIGHT,
    )
    rebar = RebarMaterial(
        fy_mpa=400.0,
        steel_grade=SteelGradeClass.S400,
        coating_class=BarCoatingClass.UNCOATED_OR_GALVANIZED,
    )
    return run_design_orchestration(geom, conc, rebar, **_kwargs())


# ===========================================================================
# Tests
# ===========================================================================


class TestCliPassFinalizable:
    """CLI reproduces the PASS+finalizable fixture output."""

    def test_exit_code_is_zero(self) -> None:
        cp = _cli_run()
        assert cp.returncode == 0, f"CLI exited {cp.returncode}; stderr={cp.stderr}"

    def test_text_report_contains_pass_and_finalizable(self) -> None:
        cp = _cli_run()
        assert "overall_status: PASS" in cp.stdout
        assert "is_finalizable: True" in cp.stdout

    def test_anchorage_verified_in_text(self) -> None:
        cp = _cli_run()
        assert "support anchorage: VERIFIED" in cp.stdout

    def test_recommendation_status_is_final(self) -> None:
        cp = _cli_run()
        assert "recommendation status: FINAL" in cp.stdout


class TestCliJsonOutput:
    """JSON mode outputs parseable JSON with the same high-level fields."""

    def test_json_is_parseable(self) -> None:
        cp = _cli_run(json_out=True)
        assert cp.returncode == 0
        payload = json.loads(cp.stdout)
        assert isinstance(payload, dict)

    def test_json_has_required_top_level_fields(self) -> None:
        cp = _cli_run(json_out=True)
        payload = json.loads(cp.stdout)
        assert payload["overall_status"] == "PASS"
        assert payload["is_finalizable"] is True
        assert payload["anchorage_verified"] is True
        assert payload["recommendation_status"]["status"] == "FINAL"


class TestCliExitCodes:
    """CLI exits non-zero when design cannot complete."""

    def test_missing_required_geometry_exits_nonzero(self) -> None:
        cmd = [sys.executable, "-m", "beamgenius.cli", "--h", "500"]
        cp = subprocess.run(cmd, capture_output=True, text=True, cwd=str(_PROJECT_ROOT))
        assert cp.returncode != 0

    def test_missing_mu_exits_nonzero(self) -> None:
        cmd = list(_FIXTURE_CMD_BASE[:5]) + ["--mu"]  # incomplete
        # This is intentionally malformed to trigger argparse error
        cp = subprocess.run(
            [sys.executable, "-m", "beamgenius.cli", "--bw", "400"],
            capture_output=True, text=True, cwd=str(_PROJECT_ROOT),
        )
        assert cp.returncode != 0


class TestCliVsDirectApiEquivalence:
    """CLI output matches direct ``run_design_orchestration`` for identical inputs."""

    def test_overall_status_matches(self) -> None:
        cp = _cli_run(json_out=True)
        cli_payload = json.loads(cp.stdout)
        direct = _direct_result()
        direct_payload = build_design_report(direct)
        assert cli_payload["overall_status"] == direct_payload["overall_status"]

    def test_is_finalizable_matches(self) -> None:
        cp = _cli_run(json_out=True)
        cli_payload = json.loads(cp.stdout)
        direct = _direct_result()
        direct_payload = build_design_report(direct)
        assert cli_payload["is_finalizable"] == direct_payload["is_finalizable"]

    def test_anchorage_verified_matches(self) -> None:
        cp = _cli_run(json_out=True)
        cli_payload = json.loads(cp.stdout)
        direct = _direct_result()
        direct_payload = build_design_report(direct)
        assert cli_payload["anchorage_verified"] == direct_payload["anchorage_verified"]

    def test_recommendation_label_matches(self) -> None:
        cp = _cli_run(json_out=True)
        cli_payload = json.loads(cp.stdout)
        direct = _direct_result()
        direct_payload = build_design_report(direct)
        cli_label = cli_payload["recommended_candidate"]["label"]
        direct_label = direct_payload["recommended_candidate"]["label"]
        assert cli_label == direct_label

    def test_as_design_value_matches(self) -> None:
        cp = _cli_run(json_out=True)
        cli_payload = json.loads(cp.stdout)
        direct = _direct_result()
        direct_payload = build_design_report(direct)
        cli_as = cli_payload["as_design"]["value"]
        direct_as = direct_payload["as_design"]["value"]
        assert abs(cli_as - direct_as) < 1e-6


class TestEffectiveDepthDerivationWhenFlagOmitted:
    """When ``--d`` is omitted, the CLI derives the design-assumption depth
    itself: ``d = h - clear_cover - stirrup_dia / 2`` (cli.py main).

    That value lands in the report snapshot as an EXPLICIT design input
    (``inputs.geometry.d_effective_mm``) and governs the As,req target,
    while each candidate's capacity is checked against the candidate's own
    resolved depth (ACTUAL_REBAR_GEOMETRY).  Pinning the derivation here
    keeps the source of the design-assumption depth from being changed
    silently: it is CLI-derived, not user-supplied.
    """

    def test_omitted_d_flag_derives_h_minus_cover_minus_half_stirrup(self) -> None:
        # The fixture args with the explicit "--d 435" pair removed:
        # d = 500 - 40 - 10 / 2 = 455 mm.
        cmd = [
            part
            for part in _FIXTURE_CMD_BASE
            if part not in ("--d", "435")
        ]
        cmd.append("--json")
        cp = subprocess.run(cmd, capture_output=True, text=True, cwd=str(_PROJECT_ROOT))
        payload = json.loads(cp.stdout)
        assert payload["inputs"]["geometry"]["d_effective_mm"]["value"] == pytest.approx(455.0)
        assert payload["inputs"]["geometry"]["h_mm"]["value"] == pytest.approx(500.0)
        assert payload["inputs"]["geometry"]["clear_cover_mm"]["value"] == pytest.approx(40.0)


class TestCliTopBarPlacementBooleanParsing:
    """``--top-bar-placement`` maps explicitly to a Boolean and drives l_d.

    For the documented fixture, ``top_bar_placement=False`` gives
    ``psi_t = 1.0`` and ``l_d = 351.05088953591024 mm``; ``True`` gives
    ``psi_t = 1.3`` and ``l_d = 456.3661563966833 mm``.
    """

    @staticmethod
    def _run_json(top_bar_placement: str | None) -> dict[str, Any]:
        cmd = list(_FIXTURE_CMD_BASE)
        flag_index = cmd.index("--top-bar-placement")
        del cmd[flag_index:flag_index + 2]
        if top_bar_placement is not None:
            cmd.extend(["--top-bar-placement", top_bar_placement])
        cmd.append("--json")
        cp = subprocess.run(
            cmd, capture_output=True, text=True, cwd=str(_PROJECT_ROOT)
        )
        assert cp.returncode == 0, f"CLI exited {cp.returncode}; stderr={cp.stderr}"
        return json.loads(cp.stdout)

    @staticmethod
    def _recommended_ld_step(payload: dict[str, Any]) -> dict[str, Any]:
        recommended_label = payload["recommended_candidate"]["label"]
        index = next(
            item["index"]
            for item in payload["candidates"]["items"]
            if item["label"] == recommended_label
        )
        return payload["development_length_steps"][index]

    def _assert_boolean_effect(
        self,
        payload: dict[str, Any],
        expected_boolean: bool,
        expected_psi_t: float,
        expected_ld_mm: float,
    ) -> None:
        for step in payload["development_length_steps"]:
            assert step["normalized_inputs"]["top_bar_placement"] is expected_boolean
            assert step["intermediate_values"]["psi_t"] == pytest.approx(expected_psi_t)
        step = self._recommended_ld_step(payload)
        assert step["intermediate_values"]["ld_final_mm"] == pytest.approx(expected_ld_mm)
        assert step["final_result"] == pytest.approx(expected_ld_mm)

    def test_omitted_flag_defaults_to_false(self) -> None:
        payload = self._run_json(None)
        self._assert_boolean_effect(
            payload,
            expected_boolean=False,
            expected_psi_t=1.0,
            expected_ld_mm=351.05088953591024,
        )

    def test_explicit_false_parses_as_false(self) -> None:
        payload = self._run_json("false")
        self._assert_boolean_effect(
            payload,
            expected_boolean=False,
            expected_psi_t=1.0,
            expected_ld_mm=351.05088953591024,
        )

    def test_explicit_true_parses_as_true(self) -> None:
        payload = self._run_json("true")
        self._assert_boolean_effect(
            payload,
            expected_boolean=True,
            expected_psi_t=1.3,
            expected_ld_mm=456.3661563966833,
        )
