# MOSTOFINEJAD EQ. (5-44) — VISUAL SOURCE VERIFICATION

**Project:** BeamGenius
**Source:** Davood Mostofinejad, *Reinforced Concrete Structures* (سازه‌های بتن
آرمه), Vol. 1 — Chapter 5 (Flexural design), Sec. 5-6
**Registry rule:** `BG-MOST-5-44`
**Audit type:** Verification-only (visual source inspection)
**Date:** 2026-10-18

---

## 1. Question of this audit

The catalog entry `BG-MOST-5-44` was registered as `UNRESOLVED` with
`symbolic_formula = "UNAVAILABLE (not visible in supplied source pages)"` and an
attribution of **PDF p. 211 / printed p. 200**. It was **hard-blocked**
(`execution_allowed=False`) in every jurisdiction mode.

This audit establishes, from the *actual page image* (not OCR, not inference),
whether Mostofinejad Eq. (5-44) is visible, what it prints, and on which page —
and therefore whether the rule can legitimately move
`UNRESOLVED → VERIFIED_SOURCE`.

---

## 2. Source evidence inspected

Rendered page images (JPEG) of the same physical page, inspected visually with
the image reader:

| Path (repository-relative) | Bytes (jpg) | SHA-256 |
| :--- | :--- | :--- |
| `phase2h-source-flexure-rendered/Mostofinegad/page-209.jpg` | rendered | `6E337A521CAC9A9141F74AECE55D1C4614667F0D713640224FBADDFC08984300` |
| `phase2h-source-flexure/Mostofinejad/mostofinejad_flex_base-209.jpg` | base scan | `C67AF83101AAF85AE6CCA4CC24834313BED828AA4110C309F5D94D926BFAB38E` |

Both images show the **same** page and identical content (same reasoning, same
equation numbers, same footer numeral). An identical third copy exists outside
the git tree at `D:\BeamGenius\working\mostofinejad_flex_base-209.jpg`.

Adjacent page inspected for neighbourhood confirmation only:

| Path (repository-relative) | SHA-256 |
| :--- | :--- |
| `phase2h-source-flexure/Mostofinejad/mostofinejad_flex_base-210.jpg` | `C9266BD35DBFB9712FD4AAAD2FE7E3EC4CDE09692A7A9DE4506E08727A426B7C` |

OCR reduction for the page (`ocr/mostofinejad/flexbase-209.txt`) was consulted
only as a *navigation aid*. It is heavily degraded — the equation numbers and
the Arabic-script body collapse to `?`, e.g. `R, =-= ?(??-?-???)` — and **cannot**
by itself be used to read, verify, or reproduce the equation. The visual image
read below is the authoritative evidence.

---

## 3. Page mapping (PDF offset confirmed, not assumed)

The project-established offset for this volume is **PDF = printed + 11**
(corroborated elsewhere in the catalog: Eq. (5-54) printed 208 = PDF 219;
Example 5-5 printed 201 = PDF 212).

The page image itself carries a printed footer numeral **۱۹۸ (198)** at the top
right. Therefore:

- **Printed folio: 198** (read directly from the page image)
- **PDF page: 209** (= 198 + 11, consistent with the offset)

This **conflicts with the pre-audit catalog attribution of PDF 211 / printed 200**,
which is where the *design sequence* Eqs. (5-46)…(5-48) live (confirmed
separately: Eq. (5-46) `k_n = f'_c ω(1 − 0.59ω)` is on printed 200 / PDF 211).
Eq. (5-44) is **not** on PDF 211; it is on PDF 209.

---

## 4. What the book explicitly prints (visually read, printed p. 198 / PDF 209)

Section heading (previous page, printed 197 / PDF 208 — footer numeral `۱۹۷`;
this preceding page exists only as an out-of-tree working copy
`D:\BeamGenius\working\mostofinejad_flex_base-208.jpg`, and is *context only*;
the (5-44) verification itself rests on the in-repo PDF 209 image):
**«۵-۶ طراحی مقطع مستطیلی تحت خمش به روش طرح مقاومت»**
("5-6 Design of a rectangular section under bending by the strength-design method").
That page also prints **Eq. (5-41)**
`M_n/(b d²) = ρ f_y (1 − ρ f_y /(2·0.85 f'_c))`, the relation into which (5-42) is
substituted to obtain (5-43).

On printed p. 198 the page prints, in order:

**(5-42-الف)**
$$R_n = \frac{M_n}{b\,d^2} = \frac{M_u}{\phi\,b\,d^2}$$

**(5-42-ب)**
$$m = \frac{f_y}{0.85\,f'_c}$$

Intervening text: «با قرار دادن روابط (۵-۴۲) در رابطه‌ی (۵-۴۱) خواهیم داشت:»
("Substituting relations (5-42) into relation (5-41), we obtain:")

**(5-43)** — the second-degree equation:
$$\rho^2 - \frac{2}{m}\,\rho + \frac{2 R_n}{m f_y} = 0$$

Intervening text: «جواب این معادله‌ی درجه‌ی دوم به صورت زیر است:»
("The solution of this second-degree equation is as follows:")

**(5-44)** — the equation under audit:
$$\boxed{\;\rho = \frac{1}{m}\left\{1 - \sqrt{1 - \frac{2\,m\,R_n}{f_y}}\right\}\;}$$

Immediately after (5-44) the page continues the design discussion: the two
classes of design problems (sections with known dimensions vs. sections to be
sized), the check `ρ < ρ_min` (with `A_s,min = ρ_min b d` and the
`A_s = 1.33 ρ b d < A_s,min` note), the check `ρ > ρ_max` (with the
`ε_t < 0.004` / `a/d > a_max/d` discussion), the transition band
`0.004 < ε_t < 0.005` with `a_max/d = 3β₁/7` and `a_tcl/d = 3β₁/8`, and a
reference to Eq. (5-29-الف) for `ρ`. None of this changes the form of (5-44).

### 4.1 Variables and their printed meaning (from the same page)

| Symbol | Printed meaning | Unit |
| :--- | :--- | :--- |
| ρ | tension reinforcement ratio, `A_s / (b d)` (defined earlier, p. 197) | — |
| m | `f_y / (0.85 f'_c)` (Eq. 5-42-ب) | — |
| R_n | `M_n / (b d²) = M_u / (φ b d²)` (Eq. 5-42-الف) | MPa (N/mm²) |
| M_n, M_u | nominal / factored bending moment | N·mm |
| b, d | section width / effective depth | mm |
| f_y | steel yield strength | MPa |
| f'_c | concrete compressive strength | MPa |
| φ | strength reduction factor | — |

### 4.2 Stated / inherited assumptions

- Rectangular, **singly reinforced** section in bending.
- **Tension-controlled** regime assumed (φ applied in (5-42-الف); the same page's
  later text ties φ to the `ε_t` limits above, i.e. φ = 0.90 only in the
  tension-controlled branch).
- Equivalent rectangular stress block with the **0.85 `f'_c`** intensity
  (Eq. 5-42-ب); i.e. the ACI/`0.85` form — this is the engine's Mabhas 9
  α₀ = 0.85 only for `f'_c ≤ 55 MPa`.
- Eq. (5-44) is the real positive root of (5-43): the radical argument must be
  non-negative (`1 − 2 m R_n / f_y ≥ 0`).

---

## 5. Comparison with the current project documentation

| Item | Project record **before** this audit | Book, as visually read | Verdict |
| :--- | :--- | :--- | :--- |
| Equation form | `UNAVAILABLE (not visible in supplied source pages)` (`catalog.py`); "The equation itself is not visible" (`MOSTOFINEJAD_FORMULA_REGISTRY.md`) | `ρ = (1/m){1 − √(1 − 2mR_n/f_y)}` | **Registry was stale** — the equation *is* visible on a rendered page and is now recorded |
| Page | PDF 211 / printed 200 | **PDF 209 / printed 198** (footer ۱۹۸) | **Catalog attribution was wrong** — corrected |
| Status | `UNRESOLVED` | (equation exists and is legible) | Promotion justified |
| Variable meaning | `m`, `R_n`, `ρ` documented in Ex 5-5 audit only by *shape* | Exactly as printed above (5-42-الف/ب) | **Agree** |
| Engine relation | Production `BG-FLEX-RECT-REQ-AS-001` derives its quadratic from **Mabhas 9 Eq. (9-8-1-الف)**, not from (5-44) | — | **No change** — engine path unaffected |

**Agreements.** The book's notation `(m, R_n, ρ)` and the closed-form structure
match what the project had already documented as the "shape" of Eq. (5-44) in
`MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md` §5.1. The printed `2·0.85 f'_c`
denominator equals the project's `1/(2·0.85)` ACI-form reasoning; the engine's
exact Mabhas 9 α₀ form is algebraically the same expression with α₀ replacing
0.85.

**Conflicts / discrepancies — reported, not silently reconciled:**

1. **Page attribution.** The pre-audit catalog (`pdf_page=211, printed_page=200`)
   was incorrect for Eq. (5-44). The Ex 5-5 audit's own prose
   ("appears earlier … around printed p. 197–198, per the catalog's
   `pdf_page=211, printed_page=200`") was internally inconsistent. This audit
   resolves it: **printed 198 / PDF 209**.
2. **OCR discrepancy.** The OCR text for this page is unreadable for the
   equations; it was never usable as verification evidence. This is documented
   here so no future reader mistakes `flexbase-209.txt` for proof.
3. No book-internal numeric conflict arises on this page (the `ρ_cl` 0.0223/0.0227
   discrepancy belongs to printed p. 202 / Ex 5-5 and is out of scope).

Nothing on the page is ambiguous about (5-44) itself: the equation number `(۴۴-۵)`
is printed in the right margin directly beside the formula.

---

## 6. Status decision

**Decision: promote `BG-MOST-5-44` from `UNRESOLVED` to `VERIFIED_SOURCE`.**

Rationale against the project's own criteria:

1. The project's `VERIFIED_SOURCE` status means **"visually verified against
   supplied Mostofinejad page images"** (`MOSTOFINEJAD_FORMULA_REGISTRY.md`,
   Source Policy). That condition is met: the equation is legible on two
   independent rendered images of the same page, with the footer folio `۱۹۸`
   read directly from the page.
2. The evidence is recorded here (the appropriate source-verification document)
   and referenced from the registry.
3. The promotion was **not** made because the formula "looks plausible": the
   exact printed form and its companions (5-42, 5-43) were read from the page.

**`execution_allowed` remains `False`** and the rule stays **hard-blocked in all
modes** (`evaluate_mostofinejad_blocked_equation` →
`UNVERIFIED_RULE_BLOCKED`). Source-verification of a *reference* equation does
**not** grant execution permission; Eq. (5-44) is the ACI/0.85 form and has not
been reconciled with Mabhas 9. This matches the existing pattern of
`BG-MOST-5-51`…`5-53`, `5-57`…`5-60` (verified source, still
`execution_allowed=False`).

The status promotion is therefore **documentation-grade**: it records a source
fact and changes no calculation, no gate, no ranking, and no report schema.

---

## 7. Related observation — Eq. (5-45)

The adjacent page (printed 199 / PDF 210, footer `۱۹۹`) prints **Eq. (5-45)**:
$$\rho_{tcl} = \frac{600 + f_y}{1600}\,\rho_b$$
with the worked ratios `0.625 ρ_b` (f_y = 400, A-III), `0.563 ρ_b`
(f_y = 300, A-II), `0.688 ρ_b` (f_y = 500, A-IV).

This (5-44)-scoped audit did **not** promote `BG-MOST-5-45`. The equation was
subsequently audited on its own terms and promoted to `VERIFIED_SOURCE` (with
`execution_allowed=False` unchanged) — see
`docs/MOSTOFINEJAD_EQ_5_45_SOURCE_VERIFICATION.md`. The "stale attribution"
note this section previously carried is now resolved: the catalog entry reads
printed p. 199 / PDF p. 210.

---

## 8. Files changed by this audit

| File | Change |
| :--- | :--- |
| `docs/MOSTOFINEJAD_EQ_5_44_SOURCE_VERIFICATION.md` | **New** — this record |
| `docs/MOSTOFINEJAD_FORMULA_REGISTRY.md` | Eq. (5-44) recorded as a verified `VERIFIED_SOURCE` entry (correct form + page); non-implementation list and classification table updated. (The `BG-MOST-5-45` record was handled separately by the follow-up audit — see §7) |
| `docs/MOSTOFINEJAD_EXAMPLE_5_5_SOURCE_VERIFICATION.md` | §5.1 and "recommended next action" updated to record that the catalog gap is closed |
| `src/beamgenius/registry/catalog.py` | `RULE_BG_MOST_5_44`: `status` `UNRESOLVED → VERIFIED_SOURCE`; `pdf_page` 211→209; `printed_page` 200→198; `symbolic_formula` populated; description/blocked_reason updated. **`execution_allowed` unchanged (`False`).** No calculation, gate, ranking or schema code touched |

**No production behaviour changed.** Verified with the full suite and strict
type-check (§9). `BG-MOST-5-44` still returns `UNVERIFIED_RULE_BLOCKED` in every
mode.

---

## 9. Verification commands and results

```
cd D:\BeamGenius\project
pytest -p no:cacheprovider      # 1181 passed in ~2.2 s
mypy --strict src               # Success: no issues found in 25 source files
```

The status-only promotion leaves both golden registry counts unchanged
(`tests/test_design_input_snapshot.py`: 125 total rules, 48 blocked — `blocked`
is derived from `execution_allowed`, which did not change), and the
all-modes block test (`tests/test_blocked_workflows.py`) still passes for
`BG-MOST-5-44`.

---

## 10. Remaining source gaps

- `BG-MOST-5-45` — **resolved by the follow-up audit** (promoted to
  `VERIFIED_SOURCE`, `execution_allowed=False`); see
  `docs/MOSTOFINEJAD_EQ_5_45_SOURCE_VERIFICATION.md` and §7 above.
- The Chapter-7 shear candidates (Eqs. 7-21-a … 7-36) remain source-unverified.
- `BG-MOST-5-44`/`5-45` remain **non-implementable** as Iranian rules regardless
  of source verification; the production As-required path is Mabhas 9-sourced.

**Recommended next action:** leave the Chapter-7 shear set blocked until its
pages are rendered and inspected. No Chapter-5 Mostofinejad equation remains
unresolved.
