# BeamGenius V1 — FROZEN

**Freeze date:** 2026-11-27
**Repository:** `D:\BeamGenius\project`
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD:** `ec4d1c4` (feat: tie-spacing dispatcher with SeismicFrameType routing (Step 1))
**Clean baseline:** `origin/main` = `df8067a750ffc7984c9dc5d80220ad9013503aa6` (untouched)

---

## 1. Freeze statement

BeamGenius V1 is **frozen as of 2026-11-27** at the working-tree state captured by this
document. V1 is a bounded, software-rule-verified design tool: it is **frozen, not
universally validated for construction**. No recommendation produced by V1 is an approval
for construction, execution drawings, or buildability. `constructability_verified` is
permanently `False` and `construction_readiness` is always `NOT_ESTABLISHED` in V1 output.
The final construction decision belongs to the engineer.

## 2. Latest verified baseline (as of freeze)

| Check | Result |
|---|---|
| `python -m pytest` | **2019 passed, 0 failures** (~23.5 s) |
| `python -m mypy --strict src` | **Clean — 32 source files, 0 errors** |
| `git diff --check` | **Passed** — no whitespace errors (one pre-existing git autocrlf notice on `tests/test_dispatcher_tie_spacing_by_frame_type.py`, LF→CRLF; not a diff-check error) |

All 42 modified tracked files and all untracked files (evidence, scratch scripts,
session outputs, docs) are preserved in the working tree; none were committed, pushed,
reset, cleaned, stashed, or removed.

## 3. Verified CLI workflows (actual results at freeze)

**Workflow B — documented supported workflow with manually supplied transverse layout
(Persian manual `docs/USER_MANUAL_FA.md` example 2, line 190):**

```cmd
python -m beamgenius.cli --bw 400 --h 500 --d 435 --clear-cover 40 --stirrup-dia 10 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --anchorage-length 600 --support SIMPLE --stirrup-legs 2 --stirrup-spacing 150 --tie-dia 10 --tie-clear-spacing 100
```

Actual result (captured in `v1stabil_cli_json.txt` / `v1stabil_cli_text.txt`, exit code 0):

| Field | Value |
|---|---|
| `overall_status` | `PASS` |
| `is_finalizable` | `True` (software-rule finalization, `finalization.blocker_count = 0`) |
| `recommended_candidate` | `5Φ16` |
| `recommendation_status` | `FINAL` (`is_provisional=False`), `construction_readiness=NOT_ESTABLISHED` |
| `check_verdict` / `check_verdict_reason` | `None` / `None` (DESIGN mode reports no run-level verdict) |
| `checks_summary` | PASS = 81, FAIL = 0, NOT_EVALUATED = 2, UNVERIFIED_RULE_BLOCKED = 0 |
| NOT_EVALUATED items | `rect_tie_unrestrained_bar_spacing` NOT_APPLICABLE for candidates 2Φ28 and 2Φ30 (may coexist with overall PASS by the documented escalation rule) |
| `as_design` (flexure) | As,req = 996.20 mm²; 5Φ16 provides 1005.31 mm² (excess 9.11 mm²) |
| `candidates` | 12 enumerated, `compliant_candidate_count = 12`; every candidate `constructability_verified=False` |
| `shear` | compliant = True (PASS); provided 2-leg Φ10 @ 150 mm; required Av/s 0.1255 ≥ …; min Av/s 0.3668; s_max 221 mm; `stirrup_selection=null` (manual layout) |
| `diagnostics` | 1 WARNING: `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` (see §7) |
| `warnings` | empty |
| Reproducibility | This run is **byte-identical** (SHA-256 `cba15439a72b35e3f9…`) to the previously captured evidence file `ex2_new.txt` |

**Workflow A — delivery-summary Quick Start (auto stirrup selection):**

```cmd
python -m beamgenius.cli --json --bw 400 --h 500 --d 435 --clear-cover 40 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --support SIMPLE --anchorage-length 600 --tie-dia 10 --tie-clear-spacing 100
```

Actual result (captured in `v1stabil_workflowA.json`, exit code 0): `PASS` / FINAL /
5Φ16; `stirrup_selection = SELECTED` → 2-leg Φ10 @ 221 mm via the deterministic project-level
ranking rule (Av/s ascending → diameter → legs → longitudinal spacing descending → leg
spacing → stable input order). Confirms the `docs/DELIVERY_SUMMARY_2026-11-25.md` claim
that V1 auto-selects shear stirrups when none are supplied.

**Exit-code rule (fail-closed, verified):** the CLI exits 0 only when
`overall_status == "PASS"` **and** `is_finalizable == True`; every blocked or failed run
(weather-exposure variant, omitted tie inputs, overstirrup spacing) exits 1.

## 4. Software-rule finalization vs construction readiness

- `is_finalizable = True` means **software-rule finalization only**
  (`finalization_scope = SOFTWARE_RULES`): every mandatory check this engine models and
  that applies to the declared design scope was evaluated and passed.
- It is **not** construction-ready, not execution-drawing approval, and not an
  economic or constructability statement. All rebar candidates are mathematical area
  matches only (`constructability_verified` permanently `False`).
- A `PROVISIONAL` recommendation is a flexural design proposal, never a finalized or
  buildable design.

## 5. Verified anchorage scope (Clause 9-11-6-3-3 only)

- Executable: **Clause 9-11-6-3-3, support branch only** (`BG-ANCH-SUPPORT-001`). Runs
  only when the caller supplies the explicit placement inputs; at freeze the verified
  comparison for the recommended 5Φ16 arrangement is `l_d = 351.05 mm ≤ available
  embedment 1739.63 mm` (k·Mn/Vu + l_a). This verifies the support-length comparison
  **only** — not hook, mechanical, or cutoff anchorage.
- Also executable: flexural bar extension at the candidate development length
  (`BG-FLEX-EXT-001`, Clause 9-11-6-2-4, reported in `flexural_extension`).
- The text report states this scope explicitly next to the recommendation.

## 6. Remaining anchorage limitations (blocked, fail-closed)

7 of the 8 anchorage cases remain blocked in V1 (`anchorage_evidence.is_blocked = true`,
`blocked_case_count = 7`); they are reported in `finalization.blockers` /
`anchorage_evidence.cases` with exact governing clauses and source pages:

| Blocked case | Governing clause(s) |
|---|---|
| `CONTINUED_AT_SUPPORT_FACE` | 9-11-6-3-1 / 9-11-6-3-2 |
| `CONTINUED_AT_FLEXURAL_CUTOFF` | 9-11-6-2-4 (comparison needs placement input) |
| `CUTOFF_IN_TENSION_ZONE` | 9-11-6-2-5 |
| `AT_POINT_OF_INFLECTION` | 9-11-6-3-3 — **inflection branch not wired** (the model carries no input that locates the point of inflection) |
| `PRIMARY_LATERAL_SYSTEM_SUPPORT_FACE` | 9-11-6-3-2 (third sentence) |
| `STANDARD_HOOK` | 9-11-6-3-3 (escape) / 9-21-3-3 |
| `MECHANICAL_ANCHORAGE` | 9-21-3-5-1 / 9-11-6-3-3 (escape) |

## 7. Bounded candidate-search limitation

The recommendation is the **best of the arrangements that were searched**, not the best
of all possible arrangements. The search is bounded (2–8 bars, maximum excess ratio 0.5,
`allow_mixed_two_sizes=False` by default) and mixed-diameter search remains an explicit
opt-in. Every recommendation is reported with these bounds and with
`recommendation_status` + `construction_readiness` explicitly stated.

## 8. Effective-depth diagnostic limitation

When the caller supplies an explicit design assumption `--d` that differs from the
effective depth resolved from the recommended candidate's actual bar geometry, V1 emits
diagnostic `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` (severity WARNING): at
freeze, design `d_effective_mm = 435 mm` (EXPLICIT_D) vs resolved candidate depth
`442 mm` (ACTUAL_REBAR_GEOMETRY). `As,req` is computed at the supplied design depth;
the conflict is reported in `diagnostics` and `limitations` and does not block an
otherwise clean PASS.

## 9. Unsupported V1 scope (out of scope, not started)

- Doubly-reinforced flexural capacity — `UNVERIFIED_RULE_BLOCKED` (Phase 2).
- Flanged (T/L) section flexural capacity — `UNVERIFIED_RULE_BLOCKED` (Phase 2).
- Torsion (`BG-TORSION-PENDING`) — blocked.
- Bar cutoff / negative bar extension / skin reinforcement / compression wire-tie ψ_r —
  legacy sentinel `BG-DEV-LENGTH-PENDING` blocked (the executable development-length
  rules of Clause 9-21-3, `BG-DEV-LENGTH-*`/`BG-DEV-*`, are in scope and PASS).
- Bundled-bar equivalent diameter in the detailing spacing/cover rules — blocked.
- Corrosive/unusual-environment cover (Appendix 9-پ1) — blocked.
- Mostofinejad non-executable reference equations (per the registry) — blocked.

## 10. Freeze rules (governing after 2026-11-27)

1. **No further V1 feature development.** V1 is closed; its behavior is fixed at this
   working-tree state.
2. **No changes to engineering formulas or design logic under the V1 label.** Any fix
   that would alter results is a Phase 2 deliverable, not a V1 patch.
3. **Any future engineering development must be assigned to a separate Phase 2 scope**
   (see `docs/NEXT_ENGINEERING_SUBSYSTEM_READINESS.md` for scope and blockers).
4. **Existing modified and untracked files remain preserved.** They are the V1
   working-tree truth and are covered by the freeze backup (§11).
5. **No destructive Git operations** — no commit, push, reset, clean, stash, checkout,
   branch switch, or rebase against `main`/`origin/main` (`df8067a7`) as part of the
   freeze. The arena branch continues to hold the uncommitted V1 work by design.

**Post-freeze authorized correction (2026-12-16):** One narrowly scoped reporting
correction is explicitly authorized and retained in the frozen working tree: the
`bounded_labels` exclusion in `_bounded_search_sensitivity` and its call site in
`src/beamgenius/engine/design_orchestration.py`, which prevents already-enumerated
and evaluated candidates from being falsely reported as hidden bounded-search
arrangements. It changes only bounded-search sensitivity disclosure fields and
derived report text; engineering calculations, enumeration, ranking, selection,
finalization and engineering diagnostics are unchanged. This exception does not alter
the freeze date, backup record or construction-readiness status. Full record:
`docs/ENGINEERING_BOUNDED_SEARCH_REPORTING_CORRECTION_2026-12-16.md`.

**Addendum to this exception list (2026-12-16, documentation closeout):** two further
post-freeze changes are now recorded here so the list is complete. (i) A narrowly scoped
**CLI input-parsing correction** in `src/beamgenius/cli.py` — `--top-bar-placement` is now
compared explicitly against `"true"` instead of tested for Python truthiness, so an explicit
`false` no longer reaches the engine as `True`. Scope is CLI argument mapping only; no
engineering formula, registry rule or engine module was changed. Full record:
`docs/ENGINEERING_CLI_TOP_BAR_PLACEMENT_CORRECTION_2026-12-16.md`. (ii) The **schema and
reporting-text addenda** already implied by the 2026-11-27 finalization-policy change are made
explicit: `SCHEMA_VERSION` `1.11` → `1.12` in `src/beamgenius/report.py`, the `finalization_scope`
terminology `SOFTWARE_RULES` → `SOFTWARE_RULE_FINALIZABILITY`, and dated explanatory text in
`finalization.note`, `recommendation_status.note`, `recommendation_status.status_meaning` and
`limitations[5]`. These are reporting text only — a leaf-level comparison of the frozen and
live CLI JSON under the identical frozen argument set found zero numeric and zero structural
differences.

Neither addendum alters the freeze date, the backup record, the construction-readiness status
or the Phase 2 boundary. The complete register of authorized post-freeze changes, together with
the known issues carried into handover, is
`docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md`. See also §12.

## 11. Preservation record

- **Complete verified backup:** `D:\BeamGenius\Backup_V1_2026-11-27_full` — 3,222 files,
  584.0 MB, bit-exact (SHA-256) copy of the live workspace including all modified tracked
  files, all untracked evidence/scratch/docs, and the `.git` directory (branch state and
  full history). Metadata (mtime) preserved.
- **Manifest:** `Backup_V1_2026-11-27_full/MANIFEST_live_2026-11-27.txt`
  (per-file `<relpath> | <bytes> | <sha256>`, 3,222 entries).
- **Verification:** `Backup_V1_2026-11-27_full/VERIFICATION_report.txt` —
  VERDICT: PASS (3,222 verified, 0 missing, 0 mismatches, 0 extra).
- **Pre-existing backup `D:\BeamGenius\Backup_V1_2026-11-27`** was left untouched; it is
  an earlier snapshot and is **incomplete** (missing the 52 files created during the
  2026-11-25 → 2026-11-27 documentation/freeze cycle: `ex*_new.txt` evidence files,
  `out_json*.txt`, `v1stabil_*`, `final_report.md`, probe/fix/parse scripts, etc.).
  All of those are contained in the complete `_full` backup.
- `docs/V1_FROZEN.md` (this document) was created after the backup snapshot; it is part
  of the frozen live tree, and the `_full` backup contains every other live file
  byte-exactly.
- AGENTS.md was not modified by the freeze procedure (known-staleness of its counts
  remains a deferred owner decision, I16).

## 12. Dated clarification (2026-12-16) — historical record vs current tree

**Date:** 2026-12-16 · documentation closeout after the final integrated V1 release-readiness
audit. **Nothing in §1–§11 has been rewritten and no historical date has been changed.** This
section only states which statements describe the original frozen snapshot and where the
current authoritative description lives.

**12.1 Statements that describe the 2026-11-27 snapshot (historical, not current-tree claims):**

* §2 — `python -m pytest` **2019 passed** and "all 42 modified tracked files". At the
  2026-12-16 audit the working tree measured **41 modified tracked / 166 untracked** entries
  (`git status --porcelain` = 207 entries; 209 after this documentation closeout added the two
  2026-12-16 records), and the suite had grown to **2065 core tests passed** plus
  **25 web tests passed**, `mypy --strict src` clean over 32 source files. §2 is correct as a
  statement about the freeze date.
* §3 — "Verified CLI workflows (**actual results at freeze**)", including the reproducibility
  line "`v1stabil_cli_json.txt` … **byte-identical** (SHA-256 `cba15439a72b35e3f9…`) to
  `ex2_new.txt`". The captured evidence artifacts themselves remain intact and untampered
  (SHA-256 prefix verified 2026-12-16). The byte-identity statement holds for those historical
  artifacts; a **live** run of the current tree with the identical frozen argument set is no
  longer byte-identical to them because of the reporting-only addenda in §10's addendum.
  Re-verified live 2026-12-16: 4,536 shared report leaves, exactly **5 changed — all of them
  text** (`finalization.note`, `limitations[5]`, `recommendation_status.note`,
  `recommendation_status.status_meaning`, and `schema_version` `1.11` → `1.12`);
  **zero numeric and zero structural differences**; `overall_status = PASS`,
  `checks_summary` PASS = 81 / FAIL = 0 /
  NOT_EVALUATED = 2, `finalization.blocker_count = 0`, 12 enumerated candidates with
  `compliant_candidate_count = 12`.
* §4 — `finalization_scope = SOFTWARE_RULES` is the label used at freeze. The current code
  emits the same meaning under the clearer name `SOFTWARE_RULE_FINALIZABILITY`
  (`src/beamgenius/report.py`).
* §5 — `l_d = 351.05 mm` for the recommended `5Φ16` arrangement is the
  `top_bar_placement = False` result; it remains accurate, and is now what an explicit
  `--top-bar-placement false` actually produces (see §10 addendum and
  `docs/ENGINEERING_CLI_TOP_BAR_PLACEMENT_CORRECTION_2026-12-16.md`).

**12.2 Authorized post-freeze changes that account for the current schema and terminology:**
the changes named in §10 and §10's addendum, fully enumerated as P1–P4 in
`docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md` §2 — the finalization-policy change of
2026-11-27 (P1); the `bounded_labels` reporting correction (P2); the `--top-bar-placement` CLI
parsing correction (P3); and the schema/`finalization_scope` reporting-text addenda (P4).
In addition,
the local FastAPI web subsystem (`webapp/`, `tests_web/`, the `[web]` extra) was added after
this freeze as a new interface over the unchanged engine; it has no separate calculation path
and is documented in `README.md`, not in this historical record.

**12.3 Where the current authoritative material lives:**

* Current behavior and engineering scope: the source tree plus `docs/VERIFIED_RULES.md`,
  `README.md` and `docs/USER_MANUAL_FA.md`.
* Web installation and usage: `README.md` §Web Application (Local) (document of record).
* Complete post-freeze change register, known issues (including the open non-finite JSON
  web-API robustness defect) and verification gaps:
  `docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md`.
* Per-change authorization records: `docs/ENGINEERING_FINALIZATION_POLICY_CHANGE_2026-11-27.md`,
  `docs/ENGINEERING_BOUNDED_SEARCH_REPORTING_CORRECTION_2026-12-16.md`,
  `docs/ENGINEERING_CLI_TOP_BAR_PLACEMENT_CORRECTION_2026-12-16.md`.

**12.4 Dated supplement (2026-12-17):** the open non-finite JSON web-API robustness
defect named in 12.3 (KI-1) was subsequently remediated the same day by the P1
post-acceptance cycle and closed at the P1 final verification gate: a minimal
`webapp/main.py` fix (clean strict-JSON 422 for raw `NaN` / `Infinity` / `−Infinity`
literals; no engine change), regression-pinned and re-verified in a real browser.
Records: `docs/P1_EFFECTIVE_DEPTH_REPORT_2026-12-17.md` §5.2 and §10,
`docs/V1_FINAL_QA_REPORT_2026-12-17.md` §10,
`docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md` §8. Everything in §1–§11 and in
§12.1–§12.3 of this document stands as written.

The freeze still governs: no V1 feature development, no change to engineering formulas or
design logic under the V1 label, `constructability_verified` permanently `False`,
`construction_readiness` always `NOT_ESTABLISHED`.

**12.5 Dated supplement (2026-12-19): final release-candidate closure record.** This
addendum is appended to the historical freeze record; it does not rewrite §1–§12.4
(including the historical 2026-11-27 freeze HEAD `ec4d1c4`, the 2019-test snapshot and the
42 modified tracked files preserved above).

- **Current release-candidate HEAD:** `4a617d75b69aa443b2ddcbb3a74eadeca909fb63` (working
  tree; no commit, stage or push was made in the closure pass). `origin/main` remains
  `df8067a750ffc7984c9dc5d80220ad9013503aa6`, untouched. Historical freeze HEAD `ec4d1c4`
  remains a historical fact; it is not the final release-candidate HEAD.
- **Final test baseline (actual re-run, 2026-12-19):** `2079` engine tests + `41` web tests
  = `2120` tests passed; `mypy --strict src` clean (32 source files); newly built wheel and
  sdist; fresh wheel and sdist installs; CLI and web-API smoke checks passed. (Historical
  freeze count: `2019 passed`, preserved in §2.)
- **KI-1 status: CLOSED.** The open non-finite JSON web-API robustness defect recorded in
  §12.3 and in handover §3 was remediated (first recorded in §12.4) in `webapp/main.py`:
  the recursive `_json_safe` sanitizer and `_request_validation_exception_handler` return
  a clean strict-JSON `422` for raw `NaN` / `Infinity` / `-Infinity` literals, with no 500
  and no server wedge. Regression pin:
  `tests_web/test_web_api.py::test_non_finite_d_effective_mm_rejected_cleanly` (line 300;
  all three literals). Full record: `docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md` §8
  and §9, `docs/P1_EFFECTIVE_DEPTH_REPORT_2026-12-17.md` §5.2 and §10.
- **Documentation and packaging closure:** `BG-MOST-CSA-RHO-001` now has traceable entries
  in `docs/VERIFIED_RULES.md` and `docs/MOSTOFINEJAD_FORMULA_REGISTRY.md`; the shear errata
  item 18 correction is documented in `docs/VERIFIED_RULES.md` (`Vu > 0.083 φ λ √f'c bw d`
  replacing the superseded `0.08 φ λ √f'c bw d_c` print), and the unused pre-existing
  `BG_SHEAR_VC_001_MIN_TRANSVERSE_COEFF = 0.08` constant is recorded as deferred cleanup
  (engineering source unchanged). A new `MANIFEST.in` includes only the exact docs/evidence
  required by included sdist tests; wheel scope is unchanged. No engineering calculation
  source file was changed by the closure pass.
- **Selection tie-break role:** `_stirrup_rank_key` in
  `src/beamgenius/engine/design_orchestration.py:2934` is an explicit deterministic
  project-level software preference for ranking candidates that already pass every
  mandatory check, ordered `(Av/s ascending, bar diameter ascending, number of legs
  ascending, longitudinal spacing s descending, transverse leg spacing ascending with None
  last)` and stable input order for exact ties (documented in
  `_STIRRUP_SELECTION_RANKING_RULE`, lines 2880–2892; regression-pinned in
  `tests/test_stirrup_selection.py::TestDeterministicRanking`). It is not a Mabhas 9
  requirement and never admits a failing candidate.
- **Final scope / limitations / construction readiness:** V1 remains a bounded
  software-rule-verified design tool. `constructability_verified` is permanently `False`;
  construction capability is not established; `construction_readiness` is always
  `NOT_ESTABLISHED`; `is_finalizable` means software-rule finalization only, not
  construction approval or execution drawings. `BG-MOST-CSA-RHO-001` is Mostofinejad-only
  reference methodology and is `JURISDICTION_BLOCKED` under `MABHAS_9_COMPLIANCE`;
  mixed-diameter search remains opt-in (`allow_mixed_two_sizes=False` by default); blocked
  engineering workflows and source gaps remain blocked; no economic-optimality or
  exhaustive-search claim is made.

---

*Frozen state: software-rule V1. Construction readiness is deliberately not established,
and this document is a scope-and-evidence record, not a construction approval.*
