# BeamGenius

[![CI](https://github.com/amirwf3-pixel/BeamGenius/actions/workflows/ci.yml/badge.svg)](https://github.com/amirwf3-pixel/BeamGenius/actions/workflows/ci.yml)

> **Live Demo:** [Open BeamGenius](https://beamgenius.amir-wf3.workers.dev)

The public V1 web demo is hosted on Cloudflare Workers. The demo exposes the deterministic BeamGenius V1 engine through a browser interface. See the engineering scope and limitations below before relying on any result.


Deterministic reinforced-concrete beam engineering core governed by the **Iranian National Building Regulations (Mabhas 9)**.

---

## Source Hierarchy

1. **Davood Mostofinejad, *Reinforced Concrete Structures*, Vol. 1**
   - Primary engineering reference for methodology, calculation logic, design procedures, and worked benchmark examples.
2. **Iranian National Building Regulations — Mabhas 9**
   - Governing authority for mandatory Iranian code requirements, limits, applicability conditions, exceptions, and detailing rules.
3. **Conflict & Authority Policy**
   - Where Mostofinejad Vol. 1 and Mabhas 9 differ on a mandatory Iranian code requirement, **Mabhas 9 governs**.
   - `docs/VERIFIED_RULES.md` is authoritative over `docs/DESIGN_RULES.md`.
   - OCR text is a search/navigation aid only and never an executable engineering source by itself.

---

## Phase 1 Scope

Phase 1 implements the deterministic engineering core, rule registry, central gatekeeper, traceability layer, mathematical rebar catalog utility, and isolated textbook reference regression suite.

### V1 Release Status: FROZEN — SOFTWARE-RULE FINALIZATION ONLY (2026-11-27)

BeamGenius V1 can automatically design rectangular singly-reinforced concrete beams. It computes required steel area, proposes a layout, verifies shear reinforcement, and checks detailing rules (cover, spacing, anchorage). A clean run reports **PASS** with `is_finalizable=True` and `recommendation_status=FINAL`; any blocked or failed run reports its explicit blockers and the CLI exits non-zero.

**Read this before using any result** (full text in `docs/USER_MANUAL_FA.md` and `docs/V1_FROZEN.md`):

- `is_finalizable=True` / `FINAL` means **software-rule finalization only** (`finalization_scope = SOFTWARE_RULE_FINALIZABILITY`): every mandatory check this engine models, that applies to the declared design scope, was evaluated and passed. It is **not** construction-readiness, not execution-drawing approval, and not an engineering certification — `construction_readiness` is always `NOT_ESTABLISHED`.
- `constructability_verified` is permanently `False`: every rebar candidate is a mathematical area match. Buildability, congestion, and placement are the engineer's responsibility.
- `NOT_EVALUATED` is **not** a PASS: the check was not evaluated (missing input, not applicable to this design, or outside the implemented V1 scope).
- The candidate search is **bounded, not globally exhaustive** (2–8 bars, maximum excess ratio 0.5, mixed-diameter search opt-in): the recommendation is the best of the arrangements searched, and the bounds are reported with it.
- If the `--d` you supply differs from the depth resolved from the recommended candidate's actual bar geometry, the report carries `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` (WARNING) — resolve the discrepancy before treating the result as final.
- Support anchorage verification covers **Clause 9-11-6-3-3 (simple-support development-length comparison) only**; it does not establish complete anchorage compliance — hooks, bar cutoff, point-of-inflection, and mechanical anchorage remain blocked and are reported as such.

Engineering known limitations are documented in `docs/USER_MANUAL_FA.md` — they are outside V1 scope, not bugs.

**Handover register (read at handover / before relying on any result):** `docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md` — the complete register of owner-authorized post-freeze changes, the web-API robustness issue KI-1 (recorded open at handover; closed 2026-12-17 — see that document's §8 dated addendum), and the verification gaps that were not independently tested. Verdict carried there: **READY WITH DOCUMENTED LIMITATIONS**. The freeze record `docs/V1_FROZEN.md` is a dated historical snapshot; read its §12 clarification alongside it.

---

## Quick Start (Windows, PowerShell 5.1)

**Prerequisite:** Python 3.11 or later on `PATH` (verified with Python 3.14; check with `python --version`).

**1 — One-time install** (from the project folder; `python -m pip` avoids stale `pip` aliases):

```powershell
cd D:\BeamGenius\project
python -m pip install -e .
```

This makes both `python -m beamgenius.cli` and the `bgdesign` command available.

**2 — See the arguments:**

```powershell
python -m beamgenius.cli --help
```

**3 — Verified sample run** (rectangular beam; no manual stirrup layout — stirrups are auto-selected):

```powershell
python -m beamgenius.cli --bw 400 --h 500 --d 435 --clear-cover 40 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --support SIMPLE --anchorage-length 600 --tie-dia 10 --tie-clear-spacing 100
```

Expected (verified 2026-11-27): a text design report on the terminal, `overall_status: PASS`, `is_finalizable: True`, `recommendation status: FINAL`, recommended `5Φ16`, exit code `0`. The exit code is `0` only when `PASS` **and** finalizable; every blocked or failed run exits `1`.

**4 — Where the report is stored:** the CLI prints the report to the terminal and **creates no file itself**. To preserve the report with the `Φ` bar labels intact, redirect at the command level through `cmd` (verified 2026-11-27 — the file is UTF-8 with correct `Φ`):

```powershell
# from PowerShell, saving the text report (same command as step 3)
cmd /c "python -m beamgenius.cli --bw 400 --h 500 --d 435 --clear-cover 40 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --support SIMPLE --anchorage-length 600 --tie-dia 10 --tie-clear-spacing 100 > design_report.txt"

# the same command with --json inserted after "python -m beamgenius.cli" saves the structured JSON report to design_report.json
```

`cmd`'s `>` copies the process's raw UTF-8 bytes straight into the file, and `cmd /c` propagates the inner exit code (`0` = PASS and finalizable, `1` otherwise).

Do **not** use PowerShell's `>` or `| Out-File -Encoding utf8` for this: PowerShell 5.1's `>` writes UTF-16, and even `Out-File` first decodes the program output with the console code page, which stores the `Φ` as mojibake (verified by byte-level test on 2026-11-27). For on-screen display in PowerShell, run `chcp 65001` first, or use `run_beamgenius.bat`, which sets `chcp 65001`/`PYTHONUTF8=1` for you and hardcodes `D:\BeamGenius\project` — edit its `cd /d` line if you keep the project elsewhere.

Full argument reference: `python -m beamgenius.cli --help`

Detailed user manual (فارسی): **[docs/USER_MANUAL_FA.md](docs/USER_MANUAL_FA.md)**

---

## Distribution Installation (Wheel / Sdist)

The following instructions apply to installing from a **built distribution artifact**
(`.whl` or `.tar.gz`), not from the source checkout. The source-checkout workflow
is described in the [Quick Start](#quick-start-windows-powershell-51) above.

### Install the engine + CLI (core only)

```powershell
python -m pip install beamgenius-0.1.0-py3-none-any.whl
```

This installs the `beamgenius` package (engine, CLI, rule registry, rebar
catalog) and registers the `bgdesign` console entry point. No external
dependencies are required.

### Install with the web application

```powershell
python -m pip install "beamgenius-0.1.0-py3-none-any.whl[web]"
```

This additionally installs `fastapi`, `uvicorn`, and `pydantic`, and places the
`webapp` package (FastAPI application + static assets) in your environment.

> **Note:** For an sdist (`.tar.gz`), the same extras syntax works:
> `python -m pip install "beamgenius-0.1.0.tar.gz[web]"`

### Verify the installation

```powershell
# CLI entry point (installed console script)
bgdesign --help

# Equivalent module invocation
python -m beamgenius.cli --help

# Run the verified sample (same arguments as the Quick Start step 3)
bgdesign --bw 400 --h 500 --d 435 --clear-cover 40 --fc 35 --fy 400 `
    --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED `
    --member-class BEAM --reinforcement-type LONGITUDINAL --support SIMPLE `
    --anchorage-length 600 --tie-dia 10 --tie-clear-spacing 100
```

Expected: `overall_status: PASS`, `is_finalizable: True`, `recommendation
status: FINAL`, recommended `5Φ16`, exit code `0`.

### Launch the installed web application

When installed with the `[web]` extra, the `webapp` package is available in
`site-packages`. Start the server from **any** working directory:

```powershell
python -m uvicorn webapp.main:app --host 127.0.0.1 --port 8000
```

Access URLs (same as the source-checkout web application):

- Landing page: `http://127.0.0.1:8000/`
- Design application: `http://127.0.0.1:8000/app`
- API health: `http://127.0.0.1:8000/api/health`
- API documentation: `http://127.0.0.1:8000/docs`

Stop the server with `Ctrl+C` in the terminal running Uvicorn.

### Key differences: wheel installation vs. source checkout

| Aspect | Wheel / Sdist install | Source checkout (`pip install -e .`) |
|---|---|---|
| Location | `site-packages/` (isolated) | Project directory (editable) |
| Updates | Reinstall new wheel | Automatic (editable) |
| Static assets | Shipped inside the package | Served from `webapp/static/` in the repo |
| `bgdesign` command | Available on `PATH` | Available on `PATH` (after install) |
| Web app launch | `python -m uvicorn webapp.main:app` from anywhere | Same command; must have installed with `[web]` |
| Test suite | Not shipped (sdist includes `tests/` for reference) | Run with `pytest` / `pytest tests_web` |

---

## Web Application (Source Checkout)

The following applies when running the web application **from the project
source tree** (editable install or direct execution). For the installed
distribution workflow, see [Distribution Installation](#distribution-installation-wheel--sdist) above.

BeamGenius includes a local FastAPI web interface over the existing deterministic
Python engineering engine. It is not a deployed public service.

### Requirements

- Python 3.11 or later (`requires-python = ">=3.11"` in `pyproject.toml`).
- Optional web dependencies from the `web` extra: FastAPI (`>=0.115`), Uvicorn (`>=0.30`), and Pydantic (`>=2.0`).

### Install the web dependencies

From the project folder (`D:\BeamGenius\project`):

```powershell
cd D:\BeamGenius\project
python -m pip install -e ".[web]"
```

The plain `python -m pip install -e .` installation in the Quick Start above is sufficient for the CLI only; install the `[web]` extra to run the web application.

### Start the local server

```powershell
cd D:\BeamGenius\project
python -m uvicorn webapp.main:app --host 127.0.0.1 --port 8000
```

Keep this terminal open while using the web application.

### Access URLs

- Landing page: `http://127.0.0.1:8000/`
- Design application: `http://127.0.0.1:8000/app`
- API health: `http://127.0.0.1:8000/api/health`
- API documentation: `http://127.0.0.1:8000/docs`

The design page submits requests to `/api/design` and displays the canonical engineering report and text report. It can download JSON/text reports and print the report through the browser; it does not generate PDF files.

To stop the local server, return to the terminal running Uvicorn and press `Ctrl+C`.

### Test the web application

Run the web tests from the project folder:

```powershell
cd D:\BeamGenius\project
python -B -m pytest tests_web -q -p no:cacheprovider
```

The default `pytest` configuration (`testpaths = ["tests"]`) runs the core suite only. The web suite lives in `tests_web` and must be invoked with the explicit path shown above.

### Scope and limitations

- The web application is a local interface to the existing deterministic Python engineering engine; it does not implement a separate calculation path.
- It is a local web interface, not a deployed public service.
- `PASS` / `is_finalizable=True` / `FINAL` means software-rule finalizability only; it does not establish construction readiness or engineering approval (`construction_readiness` remains `NOT_ESTABLISHED` and `constructability_verified` remains `False`).
- Existing engine limitations and blocked checks remain applicable, including `UNVERIFIED_RULE_BLOCKED` outcomes and the V1 scope described in `docs/USER_MANUAL_FA.md` and `docs/V1_FROZEN.md`.
- **Known issue KI-1 (recorded open at the 2026-12-16 handover; closed 2026-12-17):** a hand-crafted request body containing the non-standard JSON literals `NaN`, `Infinity` or `-Infinity` previously failed 422-response serialization (HTTP `500` instead of `422`). Fixed post-V1 in `webapp/main.py` (recursive `_json_safe` sanitizer + `RequestValidationError` handler): all three literals now return a clean strict-JSON `422`, pinned by `tests_web/test_web_api.py::test_non_finite_d_effective_mm_rejected_cleanly` and re-verified in a real browser at the P1 final verification gate. Records: `docs/P1_EFFECTIVE_DEPTH_REPORT_2026-12-17.md` §5.2 and §10; `docs/V1_FINAL_QA_REPORT_2026-12-17.md` §10; `docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md` §8. The browser UI cannot produce such a payload anyway (its `JSON.stringify` path normalizes non-finite numbers to `null`, which returns a clean `422`). Malformed-input handling is **not** claimed to be universally safe: robustness beyond the tested input classes remains unverified.
- No automatic PDF generation or other unsupported export capability is provided.

---

### Production Mabhas 9 Compliance Rules (`JurisdictionMode.MABHAS_9_COMPLIANCE`)

Only rules with `Status = VERIFIED` and `Type = CODE_RULE` in `docs/VERIFIED_RULES.md` execute in `MABHAS_9_COMPLIANCE`:

| Rule ID | Title | Mabhas 9 Clause & Page |
| :--- | :--- | :--- |
| `BG-FLEX-MIN-001` | Minimum Flexural Reinforcement | Clause 9-11-5-1-1 / 9-11-5-1-2 (Waiver: 9-11-5-1-3), PDF p. 220, Printed p. 200 |
| `BG-FLEX-STRESS-BLOCK` | Equivalent Rectangular Compression Stress-Block Parameters ($\alpha_0$, $\beta_1$, $a = \beta_1 c$) | Clause 9-8-2-2-6, PDF pp. 22–23, Printed pp. 113–114 |
| `BG-FLEX-STRAIN-LIMIT` | Flexural Strain Compatibility & Tension-Controlled Beam Ductility Limit ($\varepsilon_{cu} = 0.003$, $\varepsilon_t \ge \varepsilon_{ty} + 0.003$) | Clauses 9-8-2-1-1, 9-8-2-2-3, 9-11-2-3, 9-7-4-2, PDF pp. 16–22, 209 |
| `BG-FLEX-PHI-FACTOR` | Flexural Strength Reduction Factor $\phi$ | Clause 9-7-4-2..9-7-4-4 & Table 9-7-2, PDF pp. 16–18, Printed pp. 107–109 |
| `BG-FLEX-RECT-SINGLY-001` | Rectangular Singly-Reinforced Beam Flexural Resistance ($\phi M_n \ge M_u$) | Clauses 9-8-1-4, 9-8-2-2, 9-7-4, 9-11-2-3, PDF pp. 16–23, 209 |
| `BG-FLEX-TBEAM-B-EFF-001` | Non-Prestressed T-Beam and L-Beam Effective Compression Flange Width ($b_f$) | Clauses 9-6-3-3-1, 9-6-3-3-2, 9-11-2-5 & Table 9-6-1, Printed p. 91 |
| `BG-DETAIL-TRANS-DIA-001` | Minimum Transverse Reinforcement Diameter ($d_b \le 32 \Rightarrow 10$ mm; $d_b \ge 36$ or bundled $\Rightarrow 12$ mm; $32 < d_b < 36$ blocked) | Clause 9-11-6-5-11, PDF p. 228 |
| `BG-DETAIL-COMP-LAT-001` | Compression Reinforcement Lateral Support Spacing ($s_c \le \min(16 d_b, 48 d_{bt}, b_{\min})$) | Clause 9-11-6-5-12, PDF p. 229 |
| `BG-DETAIL-LONG-SPACING-001` | Longitudinal Bar Minimum Clear Spacing in a Horizontal Layer ($s_{clear} \ge \max(25\text{ mm}, d_{b,\max}, \tfrac{4}{3} d_{\text{agg}})$; bundled bars blocked) | Clause 9-21-2-1-1, Printed p. 420, PDF p. 440 |
| `BG-DETAIL-LAYER-SPACING-001` | Multi-Layer Vertical Clear Spacing & Alignment (clear $\ge 25$ mm; stacked alignment; bundled bars blocked) | Clause 9-21-2-1-2, Printed p. 420, PDF p. 440 |
| `BG-DETAIL-COVER-001` | Minimum Concrete Cover (Normal Environment) — Table 9-4-6 by exposure, member type (beam/column/pedestal/tension member/slab/joist/wall), reinforcement type; corrosive Appendix 9-پ1 blocked | Clauses 9-4-9-4, 9-4-9-5-1..3 + Table 9-4-6, Printed pp. 71–72, PDF pp. 91–92 |
| `BG-SHEAR-PHI-001` | Shear Strength Reduction Factor $\phi = 0.75$ and $\phi V_n \ge V_u$ | Clause 9-7-4-1, Table 9-7-2 (Row 2), Eq. (9-8-1-ب), Eq. (9-8-8), PDF pp. 128–131, 140, Printed pp. 108–113, 120 |
| `BG-SHEAR-VC-001` | Concrete One-Way Shear Resistance $V_c$ | Clauses 9-8-4-4-1..9-8-4-4-5, Eqs. (9-8-12-الف/ب), (9-8-13), (9-8-14), 9-8-4-2-2, Tables 9-3-1 & 9-3-2, PDF pp. 76–77, 140–142, Printed pp. 56–57, 120–122 |
| `BG-SHEAR-VS-001` | Transverse Reinforcement Shear Resistance $V_s$ (Vertical & Inclined Stirrups) | Clauses 9-8-4-2-3, 9-4-8-5, 9-8-4-5-1/3/4, Eqs. (9-8-15), (9-8-16), (9-8-17), PDF pp. 89–90, 140–144, Printed pp. 69–70, 120, 122–124 |
| `BG-SHEAR-VS-MAX-001` | Maximum Shear / Web-Crushing Limit ($V_{s,\max}$, $V_{u,\max}$) | Clause 9-8-4-1-3, Eq. (9-8-9), PDF p. 137, Printed p. 117 |
| `BG-SHEAR-MIN-001` | Minimum Shear Reinforcement & Table 9-11-2 Exceptions | Clause 9-11-5-2 & Table 9-11-2, PDF p. 221 |
| `BG-SHEAR-SPACING-001` | Maximum Stirrup Spacing ($s$ and $s_t$) | Clause 9-11-6-5-3, PDF p. 227 |

### Isolated Reference / Textbook Methodology (`JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY`)

Permitted verified equations from `docs/MOSTOFINEJAD_FORMULA_REGISTRY.md` (`BG-MOST-5-46`, `5-47`, `5-48A`, `5-48B`, `5-49`, `5-50`, `5-54`, `5-55`, `5-56`, `5-61`) are isolated in `beamgenius.reference` solely for reproducing Mostofinejad Vol. 1 methodology and worked examples (`Example 5-5` and `Example 5-6`). Calling any reference equation under `MABHAS_9_COMPLIANCE` returns `JURISDICTION_BLOCKED`.

---

## Jurisdiction Modes

- `JurisdictionMode.MABHAS_9_COMPLIANCE`: Production Iranian code compliance mode. Executes only verified `CODE_RULE`s (`BG-FLEX-MIN-001`, `BG-FLEX-STRESS-BLOCK`, `BG-FLEX-STRAIN-LIMIT`, `BG-FLEX-PHI-FACTOR`, `BG-FLEX-RECT-SINGLY-001`, `BG-FLEX-TBEAM-B-EFF-001`, `BG-DETAIL-TRANS-DIA-001`, `BG-DETAIL-COMP-LAT-001`, `BG-DETAIL-LONG-SPACING-001`, `BG-DETAIL-LAYER-SPACING-001`, `BG-DETAIL-COVER-001`, `BG-DETAIL-BUNDLE-001`..`BG-DETAIL-BUNDLE-008`, `BG-SHEAR-PHI-001`, `BG-SHEAR-VC-001`, `BG-SHEAR-VS-001`, `BG-SHEAR-VS-MAX-001`, `BG-SHEAR-MIN-001`, and `BG-SHEAR-SPACING-001`).
- `JurisdictionMode.MOSTOFINEJAD_METHODOLOGY_ONLY`: Isolated reference methodology mode for textbook verification. Never implies Iranian Mabhas 9 code compliance.

---

## Blocked Workflows & Current Limitations

Until primary source pages are visually verified and promoted to `docs/VERIFIED_RULES.md`, the following workflows deterministically return `EvaluationOutcome.UNVERIFIED_RULE_BLOCKED` with full diagnostic trace steps:

- **Doubly-Reinforced & Flanged (T/L) Flexural Resistance** (`BG-FLEX-RECT-DOUBLY-001`, `BG-FLEX-TBEAM-CAP-001`, `BG-FLEX-LBEAM-CAP-001`, `BG-MABHAS9-FLEX-CAP-BLOCKED`)
- **Unverified Special Shear Branches**: bent-up longitudinal bars (Eqs. 9-8-18), circular hoops/spirals, web openings, variable-depth haunches, one-way joists (Table 9-11-2 Ex. 4), seismic capacity-design shear (φ = 0.60 / 0.85, Chapter 9-20), shear-torsion interaction, and torsion
- **Legacy Full Shear Capacity Sentinels** (`BG-SHEAR-CAP-BLOCKED`, `BG-SHEAR-VC-BLOCKED`, `BG-SHEAR-VS-DEMAND-BLOCKED`, `BG-SHEAR-VS-MAX-BLOCKED`) — retained as explicit blocked sentinels; Phase 2C production one-way shear capacity runs through the verified rules `BG-SHEAR-PHI-001`, `BG-SHEAR-VC-001`, `BG-SHEAR-VS-001`, and `BG-SHEAR-VS-MAX-001`
- **T/L Section Flange-in-Tension Effective Width** (under `BG-FLEX-MIN-001`)
- **Table 9-11-2 Steel-Fiber RC Exception without Explicit $\phi$** and **One-Way Joist Exception** (under `BG-SHEAR-MIN-001`)
- **Non-Bundled Transverse Diameter Interval $32 < d_b < 36$ mm** (under `BG-DETAIL-TRANS-DIA-001`) — no source-verified interpolation; returns `UNVERIFIED_RULE_BLOCKED` (`UNSUPPORTED_CONFIGURATION`)
- **Bar Cutoff, Negative-Bar Extension, Skin Reinforcement, Column Continuity, Remaining Anchorage Cases, and Torsion** — single-bar development length (Clause 9-21-3, `BG-DEV-LENGTH-*`) and simple-support positive-bar anchorage (Clause 9-11-6-3-3, `BG-ANCH-SUPPORT-001`) are now VERIFIED and executable; the branches listed above still deterministically return `UNVERIFIED_RULE_BLOCKED` until promoted
- **Integration of the VERIFIED Bundled-Bar Equivalent Diameter (Clause 9-21-5-6, implemented as `BG-DETAIL-BUNDLE-006`; the eight bundle rules `BG-DETAIL-BUNDLE-001`..`008` for Clauses 9-21-5-1..8 are VERIFIED and executable) into the bundled branches of `BG-DETAIL-LONG-SPACING-001` / `BG-DETAIL-LAYER-SPACING-001` / `BG-DETAIL-COVER-001`** — a separate pending integration stage; those bundled branches deterministically return `UNVERIFIED_RULE_BLOCKED` (`UNVERIFIED_BUNDLE_RULE`). **Corrosive/Unusual-Environment Cover (Appendix 9-پ1)** and uncovered diameter classes return `UNVERIFIED_RULE_BLOCKED` (`CORROSIVE_EXPOSURE_BLOCKED_APPENDIX_9P1` / `UNVERIFIED_COVER_DIAMETER_CLASS`) — Tables 9-پ1-2..4 and 9-پ1-6 remain VERIFY_PENDING. The underlying single-bar development length (Clause 9-21-3) and lap rules (Clause 9-21-4) are NOT computed: `BG-DETAIL-BUNDLE-007/008` consume a caller-provided verified ld and return `BLOCKED` (`MISSING_SINGLE_BAR_DEVELOPMENT_LENGTH`) when it is missing. Mixed-diameter bundles return `BLOCKED` (`UNSUPPORTED_CONFIGURATION`) under `BG-DETAIL-BUNDLE-006`
- **Mostofinejad Blocked Equations**: `BG-MOST-5-44`, `BG-MOST-5-45`, `BG-MOST-5-51` (`700`-vs-`600` review flag), `BG-MOST-5-52`, `BG-MOST-5-53`, `BG-MOST-5-57`, `BG-MOST-5-58`, `BG-MOST-5-59`, `BG-MOST-5-60`, and `BG-MOST-5-62`
- **Rebar Catalog Utility (`beamgenius.rebar`)**: Computes mathematical bar areas ($A_b = \pi d_b^2 / 4$) and enumerates area-matching combinations only; every candidate exposes `constructability_verified = False`.

---

## Running Tests & Static Type Checks

Run the core test suite (default `testpaths = ["tests"]`):

```bash
pytest
```

Run the web application tests using the command in [Web Application (Source Checkout)](#web-application-source-checkout) above.

Run strict static type checking:

```bash
mypy --strict src
```
