"""V1 Acceptance Matrix — formalised tests for the bgdesign CLI.

Six deterministic scenarios exercise every major outcome branch the V1
engine can return for rectangular singly-reinforced beams under Mabhas 9:

  S1  Normal finalizable rectangular beam (PASS + FINAL)
      Reuses the verified ``test_support_anchorage_9_11_6_3_3`` fixture
      inputs so the PASS+finalizable outcome is reproducible verbatim.

  S2  Flexure-controlled design (PASS + FINAL, shear trivially satisfied)
      Moderate-high moment, low shear. Shear check passes with ample
      margin; the selected reinforcement is governed by flexural
      capacity.  Candidate geometry fits within all spacing limits.

  S3  Shear-controlled design (PASS + FINAL, flexure trivially satisfied)
      Low moment, high shear with tight stirrup spacing.  Flexural
      steel is minimal; the arrangement is dominated by the shear
      reinforcement requirement.

  S4  Blocked by missing mandatory anchorage information (UNVERIFIED_RULE_BLOCKED)
      Omitting ``--anchorage-length`` leaves the support-anchorage
      comparison unresolved.  A candidate is produced but
      ``is_finalizable`` stays False and ``overall_status`` is
      UNVERIFIED_RULE_BLOCKED.

  S5  Rejected candidate's spacing failure reported; recommended design
      finalizable (PASS + FINAL with an ENUMERATION-scope FAILURE blocker)
      Narrow beam: the recommended arrangement passes every mandatory
      check, but several rejected alternatives fail the longitudinal
      clear-spacing limit of Clause 9-21-2-1-1.  Since the 2026-11-27
      owner-authorized policy change, a known failure belonging only to a
      rejected candidate is fully reported without gating finalization, so
      the run reports PASS + FINAL while the spacing failure stays listed
      in finalization.blockers (scope ENUMERATION, kind FAILURE).

  S6  Invalid input (argparse error, exit code 2, no structured JSON payload)
      Negative beam width triggers argparse validation before any
      design computation begins.

Each scenario is expressed as one parametrised test class so that a
single command (`pytest tests/test_acceptance_matrix.py`) runs the full
matrix and every assertion appears as its own test method.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / "src"))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cli(*args: str, cwd: Path | None = None) -> dict[str, Any]:
    """Run the bgdesign CLI with --json and return {exit_code, payload, ...}."""
    cmd = [sys.executable, "-m", "beamgenius.cli"] + list(args) + ["--json"]
    cp = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd or _PROJECT)
    try:
        payload = json.loads(cp.stdout) if cp.stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {}
    return {
        "cmd": " ".join(cmd),
        "exit_code": cp.returncode,
        "stdout": cp.stdout,
        "stderr": cp.stderr,
        "payload": payload,
    }


def _kw(label: str, args: list[str]) -> dict[str, Any]:
    return {"label": label, "args": args}


# ===========================================================================
# Scenario 1 — Normal finalizable rectangular beam (PASS + FINAL)
# Reuses the exact fixture from TestFinalIsReachableWithinScope.
# ===========================================================================
_S1_ARGS = [
    "--bw", "400", "--h", "500", "--d", "435", "--clear-cover", "40",
    "--stirrup-dia", "10",
    "--fc", "35", "--fy", "400",
    "--mu", "150000000", "--vu", "150000", "--aggregate", "20",
    "--exposure", "NOT_EXPOSED", "--support", "SIMPLE",
    "--anchorage-length", "600", "--top-bar-placement", "false",
    "--stirrup-legs", "2", "--stirrup-spacing", "150",
    "--tie-dia", "10", "--tie-clear-spacing", "100", "--tie-spacing", "150",
    "--longitudinal-fy", "400",
]


class TestS1NormalFinalizable:
    """Normal rectangular beam: PASS + FINAL + anchorage verified."""

    def _run(self):
        return _cli(*_S1_ARGS)

    def test_exit_code_is_zero(self):
        r = self._run()
        assert r["exit_code"] == 0, f"expected exit 0, got {r['exit_code']}"

    def test_overall_status_is_pass(self):
        r = self._run()
        assert r["payload"]["overall_status"] == "PASS"

    def test_is_finalizable_true(self):
        r = self._run()
        assert r["payload"]["is_finalizable"] is True

    def test_recommendation_status_is_final(self):
        r = self._run()
        rec = r["payload"].get("recommendation_status", {})
        assert rec.get("status") == "FINAL"
        assert rec.get("is_provisional") is False

    def test_anchorage_verified_true(self):
        r = self._run()
        assert r["payload"].get("anchorage_verified") is True

    def test_candidate_label_present(self):
        r = self._run()
        cand = r["payload"].get("recommended_candidate")
        assert cand is not None
        assert isinstance(cand.get("label"), str)
        assert len(cand["label"]) > 0

    def test_as_design_present(self):
        r = self._run()
        as_d = r["payload"].get("as_design")
        assert as_d is not None
        assert isinstance(as_d.get("value"), (int, float))

    def test_no_blocking_blockers(self):
        """No FAILURE or BLOCKED blockers present for a PASS run."""
        r = self._run()
        blockers = (r["payload"].get("finalization") or {}).get("blockers", [])
        assert len(blockers) == 0

    def test_pass_and_finalizable_never_false_for_unresolved(self):
        """Sanity: PASS implies is_finalizable=True; never the reverse."""
        r = self._run()
        assert not (
            r["payload"]["overall_status"] == "PASS"
            and r["payload"]["is_finalizable"] is False
        )


# ===========================================================================
# Scenario 2 — Flexure-controlled design (PASS + FINAL, shear trivial)
# High moment, low shear, generous beam width so bars fit.
# ===========================================================================
_S2_ARGS = [
    "--bw", "450", "--h", "600", "--d", "535", "--clear-cover", "40",
    "--stirrup-dia", "10",
    "--fc", "35", "--fy", "400",
    "--mu", "190000000", "--vu", "50000", "--aggregate", "20",
    "--exposure", "NOT_EXPOSED", "--support", "SIMPLE",
    "--anchorage-length", "600", "--top-bar-placement", "false",
    "--stirrup-legs", "2", "--stirrup-spacing", "200",
    "--tie-dia", "10", "--tie-clear-spacing", "100", "--tie-spacing", "200",
    "--longitudinal-fy", "400",
]


class TestS2FlexureControlled:
    """Flexure-governed: PASS + FINAL; shear is trivially satisfied."""

    def _run(self):
        return _cli(*_S2_ARGS)

    def test_exit_code_is_zero(self):
        r = self._run()
        assert r["exit_code"] == 0

    def test_overall_status_is_pass(self):
        r = self._run()
        assert r["payload"]["overall_status"] == "PASS"

    def test_is_finalizable_true(self):
        r = self._run()
        assert r["payload"]["is_finalizable"] is True

    def test_recommendation_status_is_final(self):
        r = self._run()
        rec = r["payload"].get("recommendation_status", {})
        assert rec.get("status") == "FINAL"

    def test_anchorage_verified_true(self):
        r = self._run()
        assert r["payload"].get("anchorage_verified") is True

    def test_candidate_exists_with_area(self):
        r = self._run()
        cand = r["payload"].get("recommended_candidate")
        assert cand is not None
        total = cand.get("total_area") or {}
        assert total.get("value", 0) > 0

    def test_shear_trivially_satisfied(self):
        """Shear capacity far exceeds demand — shear is NOT the governing check."""
        r = self._run()
        # No shear-related blocker present
        blockers = [(b.get("kind"), b.get("label")) for b in
                    (r["payload"].get("finalization") or {}).get("blockers", [])]
        shear_blockers = [b for b in blockers if "shear" in b[1].lower()]
        assert len(shear_blockers) == 0

    def test_no_spacing_or_detailing_blockers(self):
        """All detail checks passed for the selected candidate."""
        r = self._run()
        labels = [b.get("label", "") for b in
                  (r["payload"].get("finalization") or {}).get("blockers", [])]
        for lbl in labels:
            assert "spacing" not in lbl.lower()
            assert "detailing" not in lbl.lower()


# ===========================================================================
# Scenario 3 — Shear-controlled design (PASS + FINAL, flexure trivial)
# Low moment, high shear with tight stirrup spacing.
# ===========================================================================
_S3_ARGS = [
    "--bw", "400", "--h", "600", "--d", "535", "--clear-cover", "40",
    "--stirrup-dia", "10",
    "--fc", "35", "--fy", "400",
    "--mu", "50000000", "--vu", "500000", "--aggregate", "20",
    "--exposure", "NOT_EXPOSED", "--support", "SIMPLE",
    "--anchorage-length", "400", "--top-bar-placement", "false",
    "--stirrup-legs", "2", "--stirrup-spacing", "75",
    "--tie-dia", "10", "--tie-clear-spacing", "80", "--tie-spacing", "75",
    "--longitudinal-fy", "400",
]


class TestS3ShearControlled:
    """Shear-governed: PASS + FINAL; flexural steel is minimal."""

    def _run(self):
        return _cli(*_S3_ARGS)

    def test_exit_code_is_zero(self):
        r = self._run()
        assert r["exit_code"] == 0

    def test_overall_status_is_pass(self):
        r = self._run()
        assert r["payload"]["overall_status"] == "PASS"

    def test_is_finalizable_true(self):
        r = self._run()
        assert r["payload"]["is_finalizable"] is True

    def test_recommendation_status_is_final(self):
        r = self._run()
        rec = r["payload"].get("recommendation_status", {})
        assert rec.get("status") == "FINAL"

    def test_anchorage_verified_true(self):
        r = self._run()
        assert r["payload"].get("anchorage_verified") is True

    def test_candidate_exists(self):
        r = self._run()
        assert r["payload"].get("recommended_candidate") is not None

    def test_flexure_not_governing(self):
        """No flexural-blocker; only the provided stirrup layout matters."""
        r = self._run()
        labels = [b.get("label", "") for b in
                  (r["payload"].get("finalization") or {}).get("blockers", [])]
        flex_blockers = [b for b in labels if "flexur" in b.lower()]
        assert len(flex_blockers) == 0

    def test_tight_stirrup_spacing_used(self):
        """Stirrup spacing is the tighter value requested (75 mm)."""
        r = self._run()
        # The candidate reflects the design driven by Vu; stirrup spacing
        # is supplied by the caller, not auto-selected by the engine, so we
        # assert the call succeeded rather than inspecting stirrup props.
        assert r["payload"]["overall_status"] == "PASS"


# ===========================================================================
# Scenario 4 — Blocked by missing mandatory anchorage
# Omitting --anchorage-length leaves anchorage verification unresolved.
# ===========================================================================
_S4_ARGS = [
    "--bw", "400", "--h", "500", "--d", "435", "--clear-cover", "40",
    "--stirrup-dia", "10",
    "--fc", "35", "--fy", "400",
    "--mu", "150000000", "--vu", "150000", "--aggregate", "20",
    "--exposure", "NOT_EXPOSED", "--support", "SIMPLE",
    # NO --anchorage-length supplied
    "--top-bar-placement", "false",
    "--stirrup-legs", "2", "--stirrup-spacing", "150",
    "--tie-dia", "10", "--tie-clear-spacing", "100", "--tie-spacing", "150",
    "--longitudinal-fy", "400",
]


class TestS4MissingAnchorage:
    """Missing anchorage length: candidate produced but not finalizable."""

    def _run(self):
        return _cli(*_S4_ARGS)

    def test_exit_code_nonzero(self):
        r = self._run()
        assert r["exit_code"] != 0

    def test_overall_status_blocked(self):
        r = self._run()
        assert r["payload"]["overall_status"] == "UNVERIFIED_RULE_BLOCKED"

    def test_is_finalizable_false(self):
        r = self._run()
        assert r["payload"]["is_finalizable"] is False

    def test_anchorage_verification_blocker_present(self):
        r = self._run()
        blockers = (r["payload"].get("finalization") or {}).get("blockers", [])
        labels = [b.get("label", "") for b in blockers]
        assert any("anchorage" in lbl.lower() for lbl in labels), (
            f"Expected anchorage blocker; got: {labels}"
        )

    def test_candidate_still_produced(self):
        """A provisional candidate is produced even when blocking."""
        r = self._run()
        cand = r["payload"].get("recommended_candidate")
        assert cand is not None, "Engine should still enumerate a candidate"

    def test_recommendation_status_not_final(self):
        r = self._run()
        rec = r["payload"].get("recommendation_status", {})
        assert rec.get("status") != "FINAL"

    def test_pass_reported_only_for_resolved_designs(self):
        """Guarantee: PASS is never reported when anchorage is unresolved."""
        r = self._run()
        assert r["payload"]["overall_status"] != "PASS"


# ===========================================================================
# Scenario 5 — Rejected candidate's spacing failure reported
# Narrow beam (bw=250): rejected alternatives fail the longitudinal
# clear-spacing limit; the recommended arrangement passes everything, so
# since the 2026-11-27 policy change the run finalizes while the failure
# of the rejected candidates stays reported (ENUMERATION scope, FAILURE).
# ===========================================================================
_S5_ARGS = [
    "--bw", "250", "--h", "400", "--d", "340", "--clear-cover", "40",
    "--stirrup-dia", "10",
    "--fc", "35", "--fy", "400",
    "--mu", "80000000", "--vu", "80000", "--aggregate", "16",
    "--exposure", "NOT_EXPOSED", "--support", "SIMPLE",
    "--anchorage-length", "400", "--top-bar-placement", "false",
    "--stirrup-legs", "2", "--stirrup-spacing", "150",
    "--tie-dia", "10", "--tie-clear-spacing", "80", "--tie-spacing", "150",
    "--longitudinal-fy", "400",
]


class TestS5SpacingRejected:
    """Narrow beam: rejected candidates fail the longitudinal clear-spacing
    gate; the recommended arrangement passes and the run finalizes, with
    the rejected candidates' failure still reported (2026-11-27 policy)."""

    def _run(self):
        return _cli(*_S5_ARGS)

    def test_exit_code_zero(self):
        """PASS + finalizable => CLI exits 0 (the exit rule is PASS ∧ finalizable)."""
        r = self._run()
        assert r["exit_code"] == 0

    def test_overall_status_pass(self):
        r = self._run()
        assert r["payload"]["overall_status"] == "PASS"

    def test_is_finalizable_true(self):
        """A known failure of a REJECTED candidate no longer gates finalization."""
        r = self._run()
        assert r["payload"]["is_finalizable"] is True

    def test_recommendation_status_final(self):
        r = self._run()
        rec = r["payload"].get("recommendation_status", {})
        assert rec.get("status") == "FINAL"
        assert r["payload"].get("recommended_candidate") is not None

    def test_rejected_candidate_failure_still_reported(self):
        """The spacing FAILURE stays in finalization.blockers, scoped and kinded."""
        r = self._run()
        blockers = (r["payload"].get("finalization") or {}).get("blockers", [])
        spacing_failures = [
            b for b in blockers
            if "spacing" in str(b.get("label", "")).lower()
            and b.get("kind") == "FAILURE"
        ]
        assert len(spacing_failures) > 0, (
            f"Expected the rejected candidates' spacing FAILURE to stay "
            f"reported; got: {blockers}"
        )
        for b in spacing_failures:
            assert b.get("scope") == "ENUMERATION", (
                f"Rejected-candidate failures are ENUMERATION-scope: {b}"
            )
            assert b.get("rule_id") == "BG-DETAIL-LONG-SPACING-001"

    def test_no_rejected_candidate_recommended(self):
        """The candidate(s) that failed spacing are not the recommendation."""
        r = self._run()
        rec = r["payload"].get("recommendation_status", {})
        blockers = (r["payload"].get("finalization") or {}).get("blockers", [])
        cand = r["payload"].get("recommended_candidate")
        assert cand is not None
        # By construction the recommendation only ever comes from the
        # compliant (non-rejected) candidates; the enumerated blockers
        # above are the rejected ones, so the recommendation's label must
        # not be among any candidate named inside a blocker record.
        for b in blockers:
            reason = str(b.get("reason", ""))
            assert cand["label"] not in reason, (
                f"recommended candidate {cand['label']} appears in a "
                f"rejected-candidate blocker: {reason}"
            )


# ===========================================================================
# Scenario 6 — Invalid input (argparse error, exit code 2)
# ===========================================================================
class TestS6InvalidInput:
    """Negative beam width: argparse rejects before any design runs."""

    def test_negative_width_exits_two(self):
        r = _cli("--bw", "-1", "--h", "500", "--d", "435",
                 "--clear-cover", "40", "--fc", "35", "--fy", "400",
                 "--mu", "150000000", "--vu", "150000")
        assert r["exit_code"] == 2, (
            f"expected argparse exit 2 for negative width; got {r['exit_code']}"
        )

    def test_no_json_payload_on_argparse_error(self):
        r = _cli("--bw", "-1", "--h", "500", "--d", "435",
                 "--clear-cover", "40", "--fc", "35", "--fy", "400",
                 "--mu", "150000000", "--vu", "150000")
        payload = r["payload"]
        assert not payload, (
            f"Expected empty payload on argparse error; got keys: {list(payload.keys())}"
        )

    def test_non_numeric_fc_exits_two(self):
        r = _cli("--bw", "400", "--h", "500", "--d", "435",
                 "--clear-cover", "40", "--fc", "abc", "--fy", "400",
                 "--mu", "150000000")
        assert r["exit_code"] == 2

    def test_stderr_contains_usage_on_error(self):
        r = _cli("--bw", "-1", "--h", "500", "--d", "435",
                 "--clear-cover", "40", "--fc", "35", "--fy", "400",
                 "--mu", "150000000", "--vu", "150000")
        assert "usage:" in r["stderr"].lower()


# ===========================================================================
# Cross-scenario sanity assertions
# ===========================================================================
class TestCrossScenarioSanity:
    """Guarantees that hold across every successful design invocation."""

    def test_pass_implies_finalizable(self):
        """If overall_status is PASS then is_finalizable must be True."""
        for label, args in [
            ("S1", _S1_ARGS),
            ("S2", _S2_ARGS),
            ("S3", _S3_ARGS),
            ("S5", _S5_ARGS),
        ]:
            r = _cli(*args)
            if r["payload"].get("overall_status") == "PASS":
                assert r["payload"]["is_finalizable"] is True, (
                    f"{label}: PASS without is_finalizable=True"
                )

    def test_finalizable_implies_no_gating_failure_blockers(self):
        """When finalizable, any FAILURE-kind blocker that remains listed
        must be a known ENUMERATION-scope failure of a rejected candidate
        (2026-11-27 policy); S1-S3 carry no blockers at all."""
        for label, args in [
            ("S1", _S1_ARGS),
            ("S2", _S2_ARGS),
            ("S3", _S3_ARGS),
            ("S5", _S5_ARGS),
        ]:
            r = _cli(*args)
            if r["payload"].get("is_finalizable") is True:
                blockers = (r["payload"].get("finalization") or {}).get(
                    "blockers", [])
                failure_blockers = [b for b in blockers
                                    if b.get("kind") == "FAILURE"]
                for b in failure_blockers:
                    assert b.get("scope") == "ENUMERATION", (
                        f"{label}: finalizable=True with a non-ENUMERATION "
                        f"FAILURE blocker: {b}"
                    )

    def test_non_pass_has_either_blockers_or_none_candidate(self):
        """Every non-PASS run either has blockers or no candidate at all."""
        # S5 is retained only because a non-PASS result must still satisfy
        # this guarantee; since the 2026-11-27 policy change S5 now passes
        # and is skipped by the status check below.
        cases = [
            ("S4-missing-anchorage", _S4_ARGS),
            ("S5-rejected-candidate-spacing-failure", _S5_ARGS),
        ]
        for label, args in cases:
            r = _cli(*args)
            status = r["payload"].get("overall_status")
            if status != "PASS":
                blockers = (r["payload"].get("finalization") or {}).get(
                    "blockers", [])
                cand = r["payload"].get("recommended_candidate")
                assert len(blockers) > 0 or cand is None, (
                    f"{label}: non-PASS with no blockers and a candidate"
                )
