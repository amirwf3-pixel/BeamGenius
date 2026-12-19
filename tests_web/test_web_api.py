"""Focused tests for the BeamGenius V1 Web API backend."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_SRC_DIR = _PROJECT_ROOT / "src"
for _path in (str(_PROJECT_ROOT), str(_SRC_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from beamgenius.report import SCHEMA_VERSION
from webapp.main import app

client = TestClient(app)


# Exact inputs from the README "Verified sample run" / CLI PASS fixture.
README_FIXTURE_ARGS = [
    "--bw", "400",
    "--h", "500",
    "--d", "435",
    "--clear-cover", "40",
    "--fc", "35",
    "--fy", "400",
    "--mu", "150000000",
    "--vu", "150000",
    "--aggregate", "20",
    "--exposure", "NOT_EXPOSED",
    "--member-class", "BEAM",
    "--reinforcement-type", "LONGITUDINAL",
    "--support", "SIMPLE",
    "--anchorage-length", "600",
    "--tie-dia", "10",
    "--tie-clear-spacing", "100",
]

README_FIXTURE_REQUEST: dict[str, Any] = {
    "bw_mm": 400,
    "h_mm": 500,
    "d_effective_mm": 435,
    "clear_cover_mm": 40,
    "fc_prime_mpa": 35,
    "fy_mpa": 400,
    "mu_nmm": 150000000,
    "vu_n": 150000,
    "aggregate_size_mm": 20,
    "exposure": "NOT_EXPOSED",
    "member_class": "BEAM",
    "reinforcement_type": "LONGITUDINAL",
    "support_type": "SIMPLE",
    "anchorage_length_mm": 600,
    "tie_diameter_mm": 10,
    "tie_clear_spacing_mm": 100,
}


def _manual_layout_request(**overrides: Any) -> dict[str, Any]:
    request = dict(README_FIXTURE_REQUEST)
    request.update(
        {
            "stirrup_diameter_mm": 10,
            "stirrup_legs": 2,
            "stirrup_spacing_mm": 150,
        }
    )
    request.update(overrides)
    return request


def _run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-B", "-m", "beamgenius.cli", *args],
        cwd=str(_PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=120,
    )


def _post_design(payload: dict[str, Any]) -> Any:
    response = client.post("/api/design", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "beamgenius-web"
    assert payload["report_schema_version"] == SCHEMA_VERSION


def test_landing_page_endpoint() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "BeamGenius" in response.text
    assert 'href="/app"' in response.text


def test_application_endpoint() -> None:
    response = client.get("/app")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "BeamGenius" in response.text
    assert 'src="/static/app.js"' in response.text


def test_both_html_pages_declare_inline_favicon() -> None:
    """Both pages must carry the inline SVG favicon, so the browser does
    not fall back to requesting /favicon.ico (404)."""
    marker = '<link rel="icon" href="data:image/svg+xml'
    for path in ("/", "/app"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert marker in response.text, f"{path} is missing the inline favicon link"
        assert 'rel="icon"' in response.text, path


def test_static_assets_and_docs_are_served() -> None:
    for path, content_type in (
        ("/static/styles.css", "text/css"),
        ("/static/app.js", "javascript"),
        ("/docs", "text/html"),
    ):
        response = client.get(path)
        assert response.status_code == 200, path
        assert content_type in response.headers["content-type"], path


def test_valid_design_request() -> None:
    payload = _post_design(README_FIXTURE_REQUEST)
    assert set(payload) == {"report", "text_report"}
    report = payload["report"]

    assert report["schema_version"] == SCHEMA_VERSION
    assert report["report_kind"] == "beam_design_orchestration"
    assert report["overall_status"] == "PASS"
    assert report["is_finalizable"] is True
    assert report["anchorage_verified"] is True
    assert report["recommendation_status"]["status"] == "FINAL"
    assert report["recommended_candidate"]["label"] == "5Φ16"

    assert "overall_status: PASS" in payload["text_report"]
    assert "is_finalizable: True" in payload["text_report"]
    assert "5Φ16" in payload["text_report"]


def test_p1_effective_depth_conflict_pinned() -> None:
    """P1: explicit d=435 vs the 5F16 candidate-resolved depth of 442.

    The mismatch surfaces as a single WARNING diagnostic and a report
    limitation; it never blocks the clean PASS (V1_FROZEN section 8).
    """
    report = _post_design(README_FIXTURE_REQUEST)["report"]
    assert report["overall_status"] == "PASS"
    assert report["is_finalizable"] is True
    assert report["recommendation_status"]["status"] == "FINAL"
    assert report["recommended_candidate"]["label"] == "5Φ16"
    assert report["as_design"]["value"] == pytest.approx(996.1972627437369)

    rationale = report["selection_rationale"]
    assert rationale["selected_effective_depth"]["value"] == 442.0
    assert rationale["selected_capacity"]["value"] == pytest.approx(
        153850029.41218084
    )
    assert rationale["selected_capacity_margin"]["value"] == pytest.approx(
        3850029.412180841
    )

    conflict = [
        d
        for d in report["diagnostics"]
        if d["code"] == "CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY"
    ]
    assert len(conflict) == 1
    assert conflict[0]["severity"] == "WARNING"
    for needle in ("435.000", "442.000", "EXPLICIT_D", "ACTUAL_REBAR_GEOMETRY"):
        assert needle in conflict[0]["message"]
    assert any("Effective-depth conflict" in item for item in report["limitations"])


def test_tie_spacing_rule_executes_and_is_reported() -> None:
    response = client.post("/api/design", json=README_FIXTURE_REQUEST)
    assert response.status_code == 200, response.text
    payload = response.json()
    assert set(payload) == {"report", "text_report"}

    report = payload["report"]
    assert report["overall_status"] == "PASS"
    assert report["recommended_candidate"]["label"] == "5Φ16"

    assert "shear" in report and "domain" in report["shear"]
    domain_steps = report["shear"]["domain"]["steps"]
    assert isinstance(domain_steps, list)

    matching_steps = [
        step
        for step in domain_steps
        if step.get("rule_id") == "BG-TRANS-TIE-SPACING-001"
    ]
    assert len(matching_steps) == 1
    tie_step = matching_steps[0]
    assert tie_step["status"] == "PASS"
    assert tie_step["normalized_inputs"]["provided_clear_spacing_mm"] == 100.0
    assert tie_step["normalized_inputs"]["transverse_bar_diameter_mm"] == 10.0

    assert "BG-TRANS-TIE-SPACING-001" in payload["text_report"]


def test_api_parity_with_documented_cli_pass_fixture() -> None:
    cli_json = _run_cli([*README_FIXTURE_ARGS, "--json"])
    assert cli_json.returncode == 0, cli_json.stderr
    cli_report = json.loads(cli_json.stdout)

    cli_text = _run_cli(README_FIXTURE_ARGS)
    assert cli_text.returncode == 0, cli_text.stderr

    api_payload = _post_design(README_FIXTURE_REQUEST)
    assert api_payload["report"] == cli_report
    # CLI ``print`` adds one newline after the already newline-terminated report.
    assert api_payload["text_report"].rstrip("\n") == cli_text.stdout.rstrip("\n")

    # Documented README expected result.
    assert api_payload["report"]["overall_status"] == "PASS"
    assert api_payload["report"]["is_finalizable"] is True
    assert api_payload["report"]["recommendation_status"]["status"] == "FINAL"
    assert api_payload["report"]["recommended_candidate"]["label"] == "5Φ16"


def test_blocked_or_provisional_engineering_result_is_normal_report_data() -> None:
    request = dict(README_FIXTURE_REQUEST)
    request.pop("anchorage_length_mm")

    response = client.post("/api/design", json=request)
    assert response.status_code == 200
    payload = response.json()
    report = payload["report"]

    assert report["overall_status"] == "UNVERIFIED_RULE_BLOCKED"
    assert report["is_finalizable"] is False
    assert report["anchorage_verified"] is None
    assert report["recommendation_status"]["status"] == "PROVISIONAL"
    assert report["recommendation_status"]["is_provisional"] is True
    assert "UNVERIFIED_RULE_BLOCKED" in payload["text_report"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("bw_mm", 0),
        ("bw_mm", -400),
        ("bw_mm", "400"),
        ("bw_mm", True),
        ("mu_nmm", -1),
        ("vu_n", "150000"),
        ("d_effective_mm", 500),
        ("d_effective_mm", 600),
        ("d_effective_mm", 0),
        ("d_effective_mm", -5),
        ("exposure", "INVALID_EXPOSURE"),
        ("support_type", "FIXED"),
        ("top_bar_placement", "false"),
        ("is_bundled", 1),
        ("unknown_field", "not allowed"),
    ],
)
def test_invalid_request_fields_rejected(field: str, value: Any) -> None:
    request = dict(README_FIXTURE_REQUEST)
    request[field] = value
    response = client.post("/api/design", json=request)
    assert response.status_code == 422, (field, response.text)
    assert "Traceback" not in response.text


def test_missing_required_field_rejected() -> None:
    request = dict(README_FIXTURE_REQUEST)
    request.pop("bw_mm")
    response = client.post("/api/design", json=request)
    assert response.status_code == 422


def test_non_finite_d_effective_mm_rejected_cleanly() -> None:
    """Raw NaN / Infinity / -Infinity literals.

    They are not strict JSON, but Python's server-side JSON parser accepts
    them, so they reach the schema as non-finite floats. The schema must
    reject the request, and the 422 payload must render without crashing
    (regression: the echoed non-finite input previously broke Starlette's
    strict ``json.dumps`` and the request degraded to an internal 500).
    """
    raw_template = json.dumps(dict(README_FIXTURE_REQUEST))
    for literal in ("NaN", "Infinity", "-Infinity"):
        raw = raw_template.replace(
            '"d_effective_mm": 435', f'"d_effective_mm": {literal}'
        )
        response = client.post(
            "/api/design",
            content=raw.encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422, (literal, response.text)
        assert "Traceback" not in response.text


def test_invalid_manual_stirrup_combination_rejected() -> None:
    request = dict(README_FIXTURE_REQUEST)
    request["stirrup_legs"] = 2
    request["stirrup_spacing_mm"] = 150
    # stirrup_diameter_mm intentionally omitted: never silently assumed.
    response = client.post("/api/design", json=request)
    assert response.status_code == 422


def test_auto_stirrup_design_without_tie_spacing_passes() -> None:
    assert "tie_spacing_mm" not in README_FIXTURE_REQUEST
    report = _post_design(README_FIXTURE_REQUEST)["report"]

    assert report["overall_status"] == "PASS"
    assert report["is_finalizable"] is True
    assert report["recommendation_status"]["status"] == "FINAL"
    assert report["recommended_candidate"]["label"] == "5Φ16"

    shear = report["shear"]
    selection = shear["stirrup_selection"]
    assert selection["status"] == "SELECTED"
    assert selection["selected"]["bar_diameter_mm"] == 10.0
    assert selection["selected"]["num_legs"] == 2
    assert selection["selected"]["longitudinal_spacing_s_mm"] == 221.0
    assert shear["provided_stirrups"]["longitudinal_spacing_s_mm"] == 221.0
    assert shear["effective_provided_tie_diameter_mm"] == {
        "value": 10.0,
        "unit": "mm",
    }
    assert shear["effective_provided_spacing_s_mm"] == {
        "value": 221.0,
        "unit": "mm",
    }


def test_tie_spacing_with_blank_manual_layout_rejected() -> None:
    # Exact reported combination: tie_spacing_mm=150 with blank manual
    # stirrup fields must be rejected as a contract violation, not silently
    # turned into an UNVERIFIED_RULE_BLOCKED/PROVISIONAL report.
    request = dict(README_FIXTURE_REQUEST, tie_spacing_mm=150)
    response = client.post("/api/design", json=request)
    assert response.status_code == 422, response.text
    messages = [item.get("msg", "") for item in response.json()["detail"]]
    assert any(
        "tie_spacing_mm requires a manual stirrup layout" in message
        for message in messages
    ), messages


def test_tie_spacing_mismatch_with_manual_layout_rejected() -> None:
    request = _manual_layout_request(tie_spacing_mm=200)
    response = client.post("/api/design", json=request)
    assert response.status_code == 422, response.text
    messages = [item.get("msg", "") for item in response.json()["detail"]]
    assert any(
        "tie_spacing_mm must equal stirrup_spacing_mm" in message
        for message in messages
    ), messages


def test_tie_diameter_mismatch_with_manual_layout_rejected() -> None:
    request = _manual_layout_request(tie_diameter_mm=12)
    response = client.post("/api/design", json=request)
    assert response.status_code == 422, response.text
    messages = [item.get("msg", "") for item in response.json()["detail"]]
    assert any(
        "tie_diameter_mm must equal stirrup_diameter_mm" in message
        for message in messages
    ), messages


@pytest.mark.parametrize(
    "extra",
    [
        {},
        {"tie_spacing_mm": 150},
        {"tie_spacing_mm": 150.0},
    ],
)
def test_valid_manual_stirrup_layout_passes(extra: dict[str, Any]) -> None:
    request = _manual_layout_request(**extra)
    payload = _post_design(request)
    report = payload["report"]

    assert report["overall_status"] == "PASS"
    assert report["is_finalizable"] is True
    assert report["recommendation_status"]["status"] == "FINAL"
    assert report["recommended_candidate"]["label"] == "5Φ16"

    shear = report["shear"]
    assert shear["stirrup_selection"] is None
    provided = shear["provided_stirrups"]
    assert provided["bar_diameter_mm"] == 10.0
    assert provided["num_legs"] == 2
    assert provided["longitudinal_spacing_s_mm"] == 150.0
    assert shear["effective_provided_spacing_s_mm"] == {
        "value": 150.0,
        "unit": "mm",
    }
    steps = {step["rule_id"]: step for step in shear["domain"]["steps"]}
    assert steps["BG-TRANS-TIE-DIA-001"]["status"] == "PASS"
    assert steps["BG-TRANS-TIE-SPACING-001"]["status"] == "PASS"


def test_auto_design_with_tie_diameter_and_clear_spacing_passes() -> None:
    request = dict(README_FIXTURE_REQUEST)
    assert request["tie_diameter_mm"] == 10
    assert request["tie_clear_spacing_mm"] == 100
    report = _post_design(request)["report"]

    assert report["overall_status"] == "PASS"
    assert report["is_finalizable"] is True
    assert report["recommendation_status"]["status"] == "FINAL"
    shear = report["shear"]
    assert shear["effective_provided_tie_diameter_mm"] == {
        "value": 10.0,
        "unit": "mm",
    }
    spacing_steps = [
        step
        for step in shear["domain"]["steps"]
        if step["rule_id"] == "BG-TRANS-TIE-SPACING-001"
    ]
    assert len(spacing_steps) == 1
    assert spacing_steps[0]["status"] == "PASS"
    assert spacing_steps[0]["normalized_inputs"]["provided_clear_spacing_mm"] == 100.0


def test_localized_stirrup_semantics_feedback_and_guidance_are_present() -> None:
    js_response = client.get("/static/app.js")
    assert js_response.status_code == 200
    js = js_response.text
    expected_messages = [
        (
            "tie_spacing_mm requires a manual stirrup layout",
            "فاصله مرکز‌به‌مرکز خاموت‌های عرضی فقط همراه با آرایش دستی کامل خاموت‌ها",
        ),
        (
            "tie_spacing_mm must equal stirrup_spacing_mm",
            "فاصله مرکز‌به‌مرکز خاموت‌های عرضی باید با فاصله طولی آرایش دستی خاموت‌ها برابر باشد.",
        ),
        (
            "tie_diameter_mm must equal stirrup_diameter_mm",
            "قطر خاموت عرضی تأمین‌شده باید با قطر آرایش دستی خاموت‌ها برابر باشد.",
        ),
    ]
    for needle, localized_message in expected_messages:
        assert needle in js
        assert localized_message in js
    assert "tie_spacing_mm" in js

    html_response = client.get("/app")
    assert html_response.status_code == 200
    html = html_response.text
    assert 'id="stirrup-mode-help"' in html
    assert "آرایش دستی" in html
    assert "طراحی خودکار" in html
    assert 'id="tie_spacing_mm-help"' in html
    assert "در طراحی خودکار خالی بگذارید" in html
    # The old misleading guidance is replaced, not merely hidden.
    assert (
        "در صورت خالی بودن، موتور بر اساس آرایش انتخاب‌شده تصمیم می‌گیرد."
        not in html
    )


def test_api_cli_parity_for_manual_stirrup_layout_with_matching_tie_spacing() -> None:
    cli_args = [
        *README_FIXTURE_ARGS,
        "--stirrup-dia",
        "10",
        "--stirrup-legs",
        "2",
        "--stirrup-spacing",
        "150",
        "--tie-spacing",
        "150",
    ]
    cli_json = _run_cli([*cli_args, "--json"])
    assert cli_json.returncode == 0, cli_json.stderr
    cli_report = json.loads(cli_json.stdout)

    cli_text = _run_cli(cli_args)
    assert cli_text.returncode == 0, cli_text.stderr

    api_payload = _post_design(_manual_layout_request(tie_spacing_mm=150))
    assert api_payload["report"] == cli_report
    assert api_payload["text_report"].rstrip("\n") == cli_text.stdout.rstrip("\n")

    report = api_payload["report"]
    assert report["overall_status"] == "PASS"
    assert report["is_finalizable"] is True
    assert report["recommendation_status"]["status"] == "FINAL"
    assert report["recommended_candidate"]["label"] == "5Φ16"
    assert report["shear"]["provided_stirrups"]["longitudinal_spacing_s_mm"] == 150.0
    assert report["shear"]["effective_provided_spacing_s_mm"] == {
        "value": 150.0,
        "unit": "mm",
    }


def test_boolean_values_are_preserved_as_real_booleans() -> None:
    request_false = dict(README_FIXTURE_REQUEST, top_bar_placement=False)
    request_true = dict(README_FIXTURE_REQUEST, top_bar_placement=True)

    report_false = _post_design(request_false)["report"]
    report_true = _post_design(request_true)["report"]

    step_false = report_false["development_length_steps"][0]
    step_true = report_true["development_length_steps"][0]
    assert step_false["normalized_inputs"]["top_bar_placement"] is False
    assert step_true["normalized_inputs"]["top_bar_placement"] is True
    assert step_false["final_result"] != step_true["final_result"]
    assert report_false != report_true

    # The default matches the CLI default (False), and a string is rejected.
    default_report = _post_design(README_FIXTURE_REQUEST)["report"]
    assert default_report == report_false
    bad = client.post(
        "/api/design",
        json=dict(README_FIXTURE_REQUEST, top_bar_placement="false"),
    )
    assert bad.status_code == 422


def test_report_schema_version_and_engineering_statuses_preserved() -> None:
    report = _post_design(README_FIXTURE_REQUEST)["report"]
    assert report["schema_version"] == SCHEMA_VERSION == "1.12"
    assert report["report_kind"] == "beam_design_orchestration"
    assert report["overall_status"] == "PASS"
    assert report["is_finalizable"] is True
    rec_status = report["recommendation_status"]
    assert rec_status["status"] == "FINAL"
    assert rec_status["finalization_scope"] == "SOFTWARE_RULE_FINALIZABILITY"
    assert rec_status["construction_readiness"] == "NOT_ESTABLISHED"
    assert report["recommended_candidate"]["constructability_verified"] is False


def test_no_unexpected_file_writes_during_api_execution() -> None:
    skipped_dirs = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}

    def snapshot() -> dict[str, tuple[int, int]]:
        items: dict[str, tuple[int, int]] = {}
        for path in _PROJECT_ROOT.rglob("*"):
            if any(part in skipped_dirs for part in path.parts):
                continue
            if path.is_file():
                stat = path.stat()
                items[path.relative_to(_PROJECT_ROOT).as_posix()] = (
                    stat.st_size,
                    stat.st_mtime_ns,
                )
        return items

    before = snapshot()
    response = client.post("/api/design", json=README_FIXTURE_REQUEST)
    assert response.status_code == 200
    after = snapshot()
    assert after == before
