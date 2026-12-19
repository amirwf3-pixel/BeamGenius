# BeamGenius V1 Delivery Summary

**Date:** 2026-11-25  
**Verdict:** DELIVERY COMPLETE WITH DOCUMENTED LIMITATIONS

---

## Final Project Status

All quality gates pass:
- **pytest**: 2019 passed, 0 failures (confirmed 2026-11-27 baseline)
- **mypy --strict src**: Clean — 32 source files, 0 errors
- **git diff --check**: Passes (LF→CRLF metadata warning only, not an error)

---

## Installation Instructions (Windows)

### Prerequisites
- Python 3.11 or later
- pip package manager

### One-time Installation
```bash
cd D:\BeamGenius\project
pip install -e .
```

This installs BeamGenius in editable mode, making the `bgdesign` CLI entry point available system-wide.

### Daily Use — Two Options

**Option A: Windows Launcher (Recommended)**
```cmd
cd D:\BeamGenius\project
run_beamgenius.bat <args...>
```

**Option B: Direct Python Command**
```bash
python -m beamgenius.cli <args...>
```

Full argument list:
```bash
python -m beamgenius.cli --help
```

---

## Quick Start — Verified Example

This command runs a complete rectangular singly-reinforced beam design and produces a **FINAL** recommendation:

```cmd
run_beamgenius.bat --bw 400 --h 500 --d 435 --clear-cover 40 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --support SIMPLE --anchorage-length 600 --tie-dia 10 --tie-clear-spacing 100
```

**Expected output summary:**
```
overall_status: PASS
is_finalizable: True
recommendation_status: FINAL
check_verdict: None
```

The engine will recommend longitudinal reinforcement (in this example, `5Φ16`) and automatically select shear stirrups if not explicitly provided.

---

## Auto-Proposal Workflow

When you omit `--stirrup-dia`, BeamGenius proposes a stirrup arrangement:

```cmd
run_beamgenius.bat --bw 300 --h 600 --d 537.5 --fc 35 --fy 400 --mu 180000000 --vu 250000 --aggregate 20 --exposure WEATHER_OR_EARTH_CONTACT --member-class BEAM --reinforcement-type LONGITUDINAL --clear-cover 40 --tie-dia 10 --tie-clear-spacing 100
```

Output includes:
- Recommended stirrup diameter (auto-selected from catalog)
- Shear compliance status (`shear_compliant: PASS/FAIL`)
- Required tie inputs flagged as blockers if missing

---

## Understanding Results

| Field | Meaning |
|-------|---------|
| `overall_status: PASS` | Design meets all executable Mabhas 9 requirements |
| `overall_status: UNVERIFIED_RULE_BLOCKED` | Some checks could not be evaluated (see below) |
| `is_finalizable: True` | All modeled mandatory checks are resolved within the declared scope — i.e. **software-rule finalization** (`finalization_scope = SOFTWARE_RULE_FINALIZABILITY`). This is **not** a construction-readiness confirmation: `construction_readiness` is always `NOT_ESTABLISHED` and `constructability_verified` is always `False`; buildability is the engineer's decision (see docs/USER_MANUAL_FA.md L84-87 / L345). |
| `is_finalizable: False` | Additional verification required before build |
| `check_verdict: None` | All mandatory checks passed |
| `check_verdict: None` | In DESIGN mode the run-level verdict is `None`; failed/blocked check outcomes are reported in `per_candidate_checks` and the `checks_summary` counts, with blocker reasons in `finalization.blockers` |
| `recommendation_status: FINAL` | Completed design proposal |
| `recommendation_status: PROVISIONAL` | Flexural design only; anchorage unchecked |

---

## Known Limitations (Not Bugs)

These are intentional V1 scope boundaries, documented in every run:

| Limitation | Impact | Status |
|------------|--------|--------|
| Anchorage scope | The Clause 9-11-6-3-3 simple-support development-length comparison IS verified (runnable when the caller declares embedment/anchorage inputs); the remaining anchorage cases (cutoff, point-of-inflection, support-face, tension-zone) are not and report `BLOCKED/DESIGN` | Fail-closed by design |
| Doubly-reinforced flexure | Returns `UNVERIFIED_RULE_BLOCKED` | Phase 2 scope |
| Torsion | Returns `BG-TORSION_PENDING` | Phase 2 scope |
| Flanged (T/L) beams | Returns `UNVERIFIED_RULE_BLOCKED` | Phase 2 scope |
| Wide-beam spacing gate | Reports FAIL/BLOCKED per Clause 9-21-6-2-4-ب | Correct enforcement |
| Mixed-diameter search | Opt-in only (`allow_mixed_two_sizes=False`) | Owner decision recorded |

Blocked conditions appear in `finalization.blockers` (JSON key `finalization` with `blockers` and `blocker_count`) with explicit reason strings. There is no top-level `finalization_blockers` key in the output.

---

## Persian User Manual

Complete user guide in Persian: **[docs/USER_MANUAL_FA.md](docs/USER_MANUAL_FA.md)**

---

## Output Locations

The text report prints to stdout. To save a report:

```bash
run_beamgenius.bat <args...> > C:\path\to\report.txt
```

To get the structured JSON instead of the text report, add the `--json` flag (it prints the JSON document to stdout; `inputs` is a top-level JSON object within it). Exit code: `0` only when `overall_status=PASS` **and** `is_finalizable=True`; otherwise `1` (fail-closed — any blocked, failed or non-finalizable run exits non-zero).

---

## Files Changed (Uncommitted)

| File | Change |
|------|--------|
| `docs/V1_RELEASE_CLOSEOUT_2026-11-25.md` | Created — closeout report |
| `docs/V1_BLOCKER_REPORT_2026-11-25.md` | Appended §11 fix log |
| `docs/USER_MANUAL_FA.md` | Created — Persian user manual |
| `run_beamgenius.bat` | Created — Windows launcher script |
| `README.md` | Updated — added installation & usage instructions |

No commits made. No pushes. No modifications to existing code logic.

---

## Final Verification

**Test Run:**
```
D:\BeamGenius\project> run_beamgenius.bat --bw 400 --h 500 --d 435 --clear-cover 40 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --support SIMPLE --anchorage-length 600 --tie-dia 10 --tie-clear-spacing 100
```

**Result:**
```
overall_status: PASS
is_finalizable: True
recommendation_status: FINAL
```

---

## Next Steps for Owner

1. **Run the launcher** on your machine to confirm it works
2. **Review the Persian manual** at `docs/USER_MANUAL_FA.md`
3. **Adjust the example commands** to match your actual beam dimensions
4. **Save outputs** using: `run_beamgenius.bat <args...> > my_design.txt`
5. **Commit when ready** — push to arena branch only (`arena/b9cd291a-beamgenius`)

---

## Verdict

**DELIVERY COMPLETE WITH DOCUMENTED LIMITATIONS**

BeamGenius V1 is ready for use. It can:
- Accept beam geometry, material properties, and load inputs
- Compute required longitudinal steel area (As,req)
- Enumerate candidate bar layouts from the standard rebar catalog
- Filter candidates against mandatory Mabhas 9 rules
- Recommend the optimal layout per project selection policy (BG-PROJ-SEL-001)
- Propose automatic stirrup selection when inputs omitted
- Report clear pass/fail/block status with diagnostic traceability
- Produce Persian-language documentation

Limitations are bounded, documented, and preserved — they do not prevent core V1 workflows from reaching defensible recommendations.

End of delivery.