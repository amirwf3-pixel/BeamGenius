# BeamGenius — Bar-Termination / Available-Embedment Source Map

**Date:** 2026-10-16
**Branch:** `arena/b9cd291a-beamgenius`
**HEAD:** `ec4d1c4` (unchanged — no commits made)
**Repository root:** `D:\BeamGenius\project`
**Author:** resumed session (source-verification and evidence-preparation task, no production-code change)
**Nature of this document:** a source map and evidence-preparation record. It reports *which* pages and clauses govern available embedment, what is or is not visually verified, and what remains blocked. It does **not** promote any rule and does **not** change any `execution_allowed` flag.

---

## 0. Scope and bottom line (read first)

The V1 rectangular-beams anchorage path needs, in order: (1) a verified **l_d** (exists — `BG-DEV-LENGTH-TENSION-001`, Phase 2F Stage C, executable); and (2) a verified **available-embedment / bar-termination model** that says how much straight embedded length actually exists at the member face for the bar to develop in, and what length of the remaining bars must extend past cutoff. That second model does **not** exist in verified form today. The exact governing clauses are geographically located below (PDF pp. 224–226 / Printed pp. 204–206, Mabhas 9 (1399, 5th ed.), ATNasr.ir PDF), but **they are NOT visually verified in this task** and the registry keeps them `VERIFY_PENDING / execution_allowed=False`.

**Must remain blocked:** `anchorage_verified` stays `None`, `is_finalizable` stays `False`. No equation, geometry, or default deducible "from general engineering knowledge" was or may be added until the clauses below are visually inspected and promoted through the normal Phase 2 gate.

---

## 1. Minimum source clauses required for the V1 scope

Only the clauses needed to decide **available embedment for a rectangular singly-reinforced beam at a support and at a cutoff** are listed. Torsion, skin, wire, splice, and integrity rules are excluded unless a documented dependency requires them (skin and integrity DO have dependencies — see §3).

| # | Clause (suspect, OCR) | Readable title from OCR | Suspected PDF/Printed page | Registry rule | Governing dependency | Role in anchorage |
|---|---|---|---|---|---|---|
| 1 | `9-11-6-2-4` / OCR token `4-2-6-11-9` | Flexural bars no longer needed for flexure must extend a minimum clear extension (comparison with `d`, `12·d_b`, `l_d`) | **PDF 224 / Printed 204** (footer-numerals line ٢٠٤) | `BG-FLEX-EXT-PENDING` | depends on verified `l_d` (`BG-DEV-LENGTH-TENSION-001`) | Straight bars that terminate at a flexural cutoff must extend an unverified minimum length past the theoretical point; this is a component of the **available embedment** at the member end |
| 2 | `9-11-6-2-5` / OCR token `5-2-6-11-9` | Cutoff conditions: some exact shear/moment conditions must be met at bar cutoff locations; transverse reinforcement over `0.75·d` beyond the cutoff | **PDF 224 / Printed 204** (same page, sub-clauses الف/ب/پ) | `BG-CUTOFF-COND-PENDING` | none (geometric condition rule) | Optional-but-guarding: even when embedment is adequate, cutoff placement must satisfy shear conditions; **not strictly required** to compute available embedment, but governs whether a cutoff design is conformant at all |
| 3 | `9-11-6-3-1` / OCR token `6-3-1` | At simple supports, at least 1/3 of positive flexural steel must continue & 150 mm embedment | **PDF 225 / Printed 205** (OCR `متر امتداد يابند...١٥٠`) | — (part of `BG-SUPPORT-POS-001` family) | verified qualitative | **Directly defines available embedment at simple supports** (≥150 mm + 1/3 As continuation) |
| 4 | `9-11-6-3-2` / OCR token `2-3-6-11-9` | At interior/other supports, ≥ 1/4 of positive flexural steel, 150 mm embedment; primary lateral system → develop fy at support face | **PDF 225 / Printed 205** | `BG-SUPPORT-POS-001` (**VERIFIED** in `docs/VERIFIED_RULES.md`, not registered in catalog) | verified qualitative; quantitative `l_d`/`l_dh` still blocked | The **qualified** rule exists; the yield-anchorage clause requires the `l_d`/`l_dh` pair already executable at Stage C |
| 5 | `9-11-6-3-3` / OCR token `3-3` | In simple supports and inflection points, positive bars must have anchorage to develop flexural capacity; end-anchorage may be satisfied by standard hook / mechanical anchorage minima | **PDF 225 / Printed 205** (OCR: `در تکیه گاه های ساده و در نقاط عطف ... طول گیرایی`) | `BG-BENT-ANCHOR-PENDING` (hook) / `BG-DEV-MECH-ANCHOR-001` (mechanical, verified) | depends on verified hook length `l_dh` (`BG-DEV-LENGTH-HOOKED-001`) | The **anchorage formula that decides "is the embedment enough"** in the common straight-bar case; the associated standard-hook path exists (`BG-DEV-LENGTH-HOOKED-001`, verified) |
| 6 | `9-11-6-3-4` / OCR token `3-4` | Negative reinforcement at support: at least 1/3 of maximum negative flexural steel continues 1/4 of clear span (or `l_d`/`12d_b` at inflection points) beyond the inflection point (OCR numerals `124`/`1/3` fragments read on page 226) | **PDF 226 / Printed 206** | `BG-NEG-EXT-PENDING` | depends on `l_d` | The **negative (top) bar** embedment at the support face and termination extent — required when the design carries top steel |
| 7 | `9-11-6-5` | Transverse shear/bending/support-lateral reinforcement for compression bars (stirrups) | **PDF 226 / Printed 206** | `BG-TRANS-*` family (verified) | none | out of anchorage scope, listed for boundary-marking only |
| 8 | `9-11-6-6-4` / OCR token `11-6-6-4-9` | Non-continuous supports: structural-integrity bars anchored to develop fy at the support face | **PDF 230 / Printed 210** | `BG-INTEG-ANCHOR-PENDING` (`BG-INTEG-ANCHOR-001` documented VERIFIED in `VERIFIED_RULES.md`, not registered in catalog) | depends on `l_d`/`l_dh` | A separate qualification for non-continuous supports; **flags the multi-anchorage interaction** | 

**Excluded with reasoning:** `9-11-6-4` torsion longitudinal steel (not required for the V1 rectangular-beams scope); `9-11-6-2-6` varying-depth/podium beams (out of V1 scope); `9-21-4` splices (separate subsystem, already source-verified non-executable); welded-wire `9-21-3-6/-3-7` (out of scope). **Skin reinforcement is NOT excluded** — see §3.

---

## 2. Exact PDF and printed page references, with uncertainty stated

### Source document
- **Worked-from PDF:** `D:\BeamGenius\references\mabhas9\source\Mabhas9-v5.0-1399-ATNasr.ir.pdf` — **Mabhas 9, v5.0, 1399 (2020), 5th edition, ATNasr.ir scan**. 650 pages, **no text layer** (confirmed: PyMuPDF `get_text` returns empty on all probed pages incl. title pages).
- **Canonical offset (project-established):** **PDF = printed + 20** (30 consecutive footer pairs on PDF 442–471, Phase 2F; documented in `docs/PHASE2_SOURCE_VERIFICATION_MATRIX.md` §4B.1/B.5). For the 220s run this is **cross-checked by OCR footers** (OCR `٢٠٤` on PDF-page-224 → Printed 204 → PDF 224 = 204+20 ✓; OCR `٢٠٥` on PDF-page-225 → Printed 205 ✓; OCR `٢٠٦` on PDF-page-226 → Printed 206 ✓).

### Page map (confidence levels)

| PDF page | Printed (PDF−20) | Content (navigated via OCR) | Confidence in page-content mapping |
|---|---|---|---|
| 224 | 204 | `9-11-6-2-4` bar extension; `9-11-6-2-5` cutoff conditions incl. `0.75d` transverse reinf band | **MEDIUM-HIGH.** OCR tokens are unambiguous (`٩-١١-٦-٢-٤`, `٩-١١-٦-٢-٥`); footer OCR ٢٠٤. Glyph-level text NOT visually confirmed in this task. |
| 225 | 205 | `9-11-6-2-7` hook anchorage; `9-11-6-3-1` simple-supports 1/3+150 mm; `9-11-6-3-2` other supports 1/4+150 mm; `9-11-6-3-3` anchorage at supports/inflection; OCR footer ٢٠٥ | **MEDIUM-HIGH.** Same reasoning. |
| 226 | 206 | `9-11-6-3-4` negative reinforcement extension incl. `12·d`/`l_d`-type reference (OCR `124` glyph read on this page); `9-11-6-4` torsion longitudinal; `9-11-6-5` transverse; OCR footer ٢٠٦ | **MEDIUM.** The negative-extension clause is definitely on 226 per OCR `٩-١١-٦-٣-٤`, but the exact numeric content (`12d_b` etc.) is from fragmented OCR and **not verified**. |
| 230 | 210 | `9-11-6-6-4` non-continuous-support integrity anchorage | **MEDIUM-HIGH.** `BG-INTEG-ANCHOR-001` is marked VERIFIED in `VERIFIED_RULES.md` (Phase 2A) with "Actual source page review (Mabhas 9, PDF Page 230)". |

**Uncertainty statement.** All of the above are **PDF/printed page numbers** — the **PDF-page identity of the clause content is OCR-located, not visually confirmed in this task**. The one thing that IS solid: the **dev-length rules themselves** (§4A below) were visually verified 2026-10-05 on `phase2f-source-442-472 @ df8067a`. The 224/225/226/230 clauses remain `NOT VISUALLY VERIFIED` from *this* session.

---

## 3. Existing evidence files and whether they were visually inspected in this task

### Evidence located
- **`docs/source_evidence/mabhas9/` — page-224/225/230 evidence package (136 files).** Includes: full-page / column crops of PDF pages 224, 225, 226, 230 (`page-0224.png`, `p224_b0..b2.png`, `crop224_top/right/ultra.png`, `crop225_top.png`, `crop230_mid.png`, `band224_0..3.png`, `strip224_0..7.png`, `z224_s1..4.png`, `z230_s1..3.png`, …), plus OCR text extracts (`ocr-page-0224..0231.txt`, `ocr-crop224_*.txt`, `ocr-hi-224/225/230.txt`).
- **`phase2f-source-442-472/`** — the dev-length / rect-tie / tie families' committed visual evidence (page-445..472 JPGs). Not part of the 224-range map, but contains the verified `l_d` and `l_dh` basis.
- **`ocr/mabhas9/`** — page JPGs and OCR `.txt` for the whole scan (navigation aid only; not engineering evidence).
- **`references/mabhas9/source/Mabhas9-v5.0-1399-ATNasr.ir.pdf`** — the working PDF (image-only).

### What was visually inspected in THIS task
- **NOT visually verified:** pages 224, 225, 226, 230 clause content and printed footers. The images (page-224 full page, top crop, `crop224_top/ultra/right`, `crop225_top`, `p224_b0`, footer strips from PyMuPDF at 200/400 dpi) were **rendered and read**, but in this text-only environment the Persian glyph-level clause headings, equation numerals, and footer numerals could not be read with the confidence required to claim visual verification. Per project policy, OCR/filenames/checksums alone are navigation, not verification.
- **Re-verified programmatically in this task (non-visual):** presence and path of the PDF; absence of text layer; footer OCR ٢٠٤/٢٠٥/٢٠٦; OCR clause tokens; `BG-INTEG-ANCHOR-001`/`BG-SUPPORT-POS-001` absence from the registry.

**Therefore all clauses in §1 are labeled `NOT VISUALLY VERIFIED` and must not be promoted.**

---

## 4. Dependencies that block available-embedment modeling

```
available embedment at a support face  = f(  9-11-6-3-1 / 9-11-6-3-2   )   [VERIFIED qualitative only: 1/3-1/4 continuation + ≥150 mm]
                                          ∩  9-11-6-3-3  anchorage adequacy   [NOT VERIFIED]
                                          ∩  straight-bar l_d ≤ available    [l_d VERIFIED (9-21-3); comparison NOT modeled]
   bar that terminates at a cutoff      = f(  9-11-6-2-4  extension          [NOT VERIFIED]
                                          ∩  9-11-6-2-5  cutoff conditions    [NOT VERIFIED])
   negative (top) bars                  = f(  9-11-6-3-4  extension beyond inflection  [NOT VERIFIED])
   non-continuous supports              = f(  9-11-6-6-4  fy-at-face anchorage          [VERIFIED qualitative; l_d integration NOT built])
   skin reinforcement (deep webs)       = f(  skin-reinf clause, SOURCE_PAGE_REQUIRED   [NOT LOCATED — see below])
```

**Blocking dependencies, concretely:**

1. **`BG-FLEX-EXT-PENDING` (9-11-6-2-4) and `BG-CUTOFF-COND-PENDING` (9-11-6-2-5)** — `VERIFY_PENDING`, `execution_allowed=False`, `blocked_reason` = "listed in DESIGN_RULES only; not visually verified". **These are the two rules whose absence means "how long is the straight available embedment past the flexural cutoff" cannot be computed.**
2. **`BG-NEG-EXT-PENDING` (9-11-6-3-4)** — same status; governs top-bar extension.
3. **`BG-BENT-ANCHOR-PENDING`** — legacy sentinel for hook-placement/detailing zones not computed by the verified `BG-DEV-LENGTH-HOOKED-001` length rule. The length itself IS verified; the placement geometry is not.
4. **Skin reinforcement (`BG-SKIN-REINF-PENDING`)** — **SOURCE_PAGE_REQUIRED**: the governing clause has **no located page**. Search of OCR 224–231 found no clear "پوست"/depth-web skin clause. A skin clause is a dependency only for deep webs (side-face extra reinforcement); for V1 typical beams it does not gate available embedment, but must still be located before any deep-web path can claim completeness.
5. **`BG-INTEG-ANCHOR-PENDING`** — documented VERIFIED in `VERIFIED_RULES.md` (Clause 9-11-6-6-4, PDF p. 230) but **absent from the registry** (see §4A gap); the yield-at-face integration with verified `l_d` is not implemented.
6. **`BG-SUPPORT-POS-001`** — **also absent from the registry** despite VERIFIED documentation (Clause 9-11-6-3-2, PDF p. 225). Present in `VERIFIED_RULES.md:1483`, absent from `catalog.py` (grep: no `rule_id="BG-SUPPORT-POS-001"`), no engine evaluator, no test in `tests/`. **This is the single most important unregistered rule for the available-embedment model** — it directly gives the 1/3-1/4+150 mm rule.

### §4A. Verified-status ledger (source of truth, unchanged this task)

| Rule ID | Status (registry / VERIFIED_RULES) | PDF / Printed | Clause | Visual verification |
|---|---|---|---|---|
| `BG-DEV-LENGTH-TENSION-001` | `VERIFIED` / executable | PDF 445 (spans 445–447; floors 455–456) / Printed 425 | 9-21-3-1-3..6, 9-21-3-2-1, Eq.(9-21-1)/(9-21-2), Table 9-21-3, 9-21-3-9 | **YES — 2026-10-05, `phase2f-source-442-472 @ df8067a` (page-445/446/447/455/456 JPGs)** |
| `BG-DEV-LENGTH-HOOKED-001` | `VERIFIED` / executable | PDF 448 (Table 450; defs 449) / Printed 428 | 9-21-3-3, Eq.(9-21-3), Table 9-21-5 | **YES — 2026-10-05 (# same scan)** |
| `BG-DEV-MECH-ANCHOR-001` | `VERIFIED` / executable | PDF 453 / Printed 433 | 9-21-3-5-1 | YES — 2026-10-05 |
| `BG-SUPPORT-POS-001` | `VERIFIED` in `VERIFIED_RULES.md:1483` — **NOT registered in catalog** | PDF 225 | 9-11-6-3-2 | Documented "Actual source page review", date lineage (Phase 2A). **NOT re-inspected this task.** |
| `BG-INTEG-ANCHOR-001` | `VERIFIED` in `VERIFIED_RULES.md:1447` — **NOT registered in catalog** | PDF 230 | 9-11-6-6-4 | Documented (Phase 2A). **NOT re-inspected this task.** |
| `BG-FLEX-EXT-PENDING` | `VERIFY_PENDING`, `execution_allowed=False` | PDF 224 | 9-11-6-2-4 (OCR 4-2-6-11-9) | **NOT VISUALLY VERIFIED** |
| `BG-CUTOFF-COND-PENDING` | `VERIFY_PENDING`, `execution_allowed=False` | PDF 224 | 9-11-6-2-5 (OCR 5-2-6-11-9) | **NOT VISUALLY VERIFIED** |
| `BG-NEG-EXT-PENDING` | `VERIFY_PENDING`, `execution_allowed=False` | PDF 226 (suspected) | 9-11-6-3-4 | **NOT VISUALLY VERIFIED** |
| `BG-SKIN-REINF-PENDING` | `VERIFY_PENDING`, `execution_allowed=False` | **not located** | **SOURCE_PAGE_REQUIRED** | **NO PAGE** |
| `BG-BENT-ANCHOR-PENDING` | `VERIFY_PENDING`, `execution_allowed=False` | (hook-placement geometry, not length) | 9-11-6-2-7 / hook placement | length verified (HOOKED-001); placement zones NOT |

---

## 5. The smallest next source-verification task

**Visually verify the two clauses on PDF page 224: `9-11-6-2-4` (bar extension) and `9-11-6-2-5` (cutoff conditions), PLUS the already-documented `9-11-6-3-2` (support continuation) and `9-11-6-3-3` (anchorage adequacy) on PDF page 225.**

Rationale: page 224 is the single page whose two clauses (`BG-FLEX-EXT-PENDING`, `BG-CUTOFF-COND-PENDING`) are the *only* missing pieces preventing the straight-bar available-embedment value from being computed; page 225 gives the support-face continuation and anchorage-adequacy clauses that translate "available length" into a conformant termination layout. Pages 226/230 can follow once 224/225 are done.

Concretely: for each clause read at high zoom (400+ dpi crops exist or can be re-rendered from the working PDF): extract (a) exact numeric regime (extension vs `d`/`12·d_b`/`l_d`; cutoff moment/shear exponents — OCR fragments `(2/3)V`, `(3/4)V` come from exactly these); (b) printed-page footer; (c) figure/table references. Record the JPG evidence path, footer text, and verified values in `VERIFIED_RULES.md` and the matrix (§4C-style), then promote `BG-FLEX-EXT-PENDING`/`BG-CUTOFF-COND-PENDING` → VERIFIED **only if the visual inspection confirms the OCR reading**.

**Housekeeping prerequisite (no verification involved, but required before implementation):** register `BG-SUPPORT-POS-001` and `BG-INTEG-ANCHOR-001` in `src/beamgenius/registry/catalog.py` (they are VERIFIED per `VERIFIED_RULES.md` but are currently absent — grep-verified). This is a registry-only addition reproducing the documented VERIFIED content; it changes no execution semantics.

---

## 6. What remains blocked (unchanged by this task)

1. **`anchorage_verified` = `None`** (hard-coded at `design_orchestration.py:2212/2248/2254`) and **`is_finalizable` = `False`** — structural and correct; no bypass.
2. **Mixed-diameter `ld_check`** — explicitly BLOCKED (`SINGLE_DIAMETER_REQUIRED_PHASE_B`, orchestration).
3. **`BG-FLEX-EXT-PENDING`, `BG-CUTOFF-COND-PENDING`, `BG-NEG-EXT-PENDING`, `BG-SKIN-REINF-PENDING`, `BG-BENT-ANCHOR-PENDING`, integrally related `*_PENDING` rules** — all `VERIFY_PENDING / execution_allowed=False`.
4. **Skin reinforcement** — clause page not located (`SOURCE_PAGE_REQUIRED`).
5. **Available-embedment comparison (`l_d ≤ L_available`)** — **not implementable** until the §1 clause set is visually verified. No equation may be added "from general engineering knowledge."

---

## 7. Tests and exact results

| Check | Command (from `project/`) | Exit | Result |
|---|---|---|---|
| Dev-length integration (focused) | `python -m pytest tests/test_development_length_integration.py -q` | 0 | 21 passed |
| Registry/gatekeeper governance (focused) | `python -m pytest tests/test_registry_and_gatekeeper.py -q` | 0 | 27 passed |
| Strict typing | `python -m mypy --strict src` | 0 | `Success: no issues found in 24 source files` |
| Whitespace | `git diff --check` | 0 | 1 CRLF/LF notice for `design_orchestration.py` (pre-existing), **no whitespace errors** |
| Full suite | `python -m pytest` (run this session, earlier in the day) | 0 | 1077 passed |

No source file was changed by this task; only the new documentation file above was created. Full-suite re-run is unnecessary for a docs-only change but the suite state (1077 passed) is the current baseline.

---

## 8. Git status

| Item | Value |
|---|---|
| Branch | `arena/b9cd291a-beamgenius` |
| HEAD | `ec4d1c4 feat: tie-spacing dispatcher with SeismicFrameType routing (Step 1)` (unchanged — no commits) |
| Staged | none |
| **Modified (8, pre-existing from prior tasks — untouched by this task)** | `src/beamgenius/domain/models.py`, `src/beamgenius/engine/design_orchestration.py`, `src/beamgenius/engine/flexure_mabhas9.py`, `src/beamgenius/engine/shear_mabhas9.py`, `src/beamgenius/registry/catalog.py`, `tests/test_design_orchestration.py`, `tests/test_flexure_as_required.py`, `tests/test_mabhas9_shear_capacity.py` |
| **Untracked (created by this task)** | `docs/ENGINEERING_BAR_TERMINATION_SOURCE_MAP_2026-10-16.md` |
| Untracked (pre-existing) | `AGENTS.md`, prior audit/verification docs, `phase2f-source-*`, `phase2h-source-*`, `src/beamgenius.egg-info/`, seismic-tie test modules, etc. |
| `origin/main` | untouched |

No commits, no resets, no destructive git operations were performed.

---

## 9. Next action (single highest-priority)

**Visually verify `9-11-6-2-4` and `9-11-6-2-5` on PDF page 224 (Printed 204), and `9-11-6-3-1..3-3` on PDF page 225 (Printed 205), at readable zoom from `Mabhas9-v5.0-1399-ATNasr.ir.pdf`, and record footer-confirmed page numbers, exact extension/cutoff numeric regimes, and an evidence JPG set — then promote `BG-FLEX-EXT-PENDING` and `BG-CUTOFF-COND-PENDING` accordingly.** Parallel prerequisite: register the already-documented VERIFIED rules `BG-SUPPORT-POS-001` and `BG-INTEG-ANCHOR-001` in the catalog so the available-embedment model, once its source clauses are verified, has its continuational anchors in place.

*End of document. This is a source-map and evidence-preparation deliverable; it promotes no rule and changes no execution permission.*