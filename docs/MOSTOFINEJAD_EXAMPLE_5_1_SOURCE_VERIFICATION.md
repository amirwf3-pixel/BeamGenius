# Mostofinejad Volume 1, Example 5-1 — Source Verification Record

**Source document:** سازه‌های بتن‌آرمه — جلد اول (Reinforced Concrete Structures, Volume 1)
**Dr. Davoud Mostofinejad**
**Chapter:** فصل ۵ طراحی تیر تحت خمش — مفاهیم اساسی و مقاطع مستطیلی

**Example:** Example 5-1 (printed «مثال ۱-۵»)

**Printed pages:** the example statement is printed on **۱۹۲ (192)**, the solution on
**۱۹۳ (193)**, and the reported design resistance on **۱۹۴ (194)**.

**Branch:** `arena/b9cd291a-beamgenius` (HEAD `ec4d1c4`, unchanged — no commit made)
**Original record:** H.25 audit of 2026-10-12 (read-only)
**This revision:** 2026-10-21 — the original page images were inspected directly and
the record was corrected against them. See §7 for the complete list of corrections.

---

## 0. Summary

Example 5-1 was inspected visually from the original page images
(`phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-203.jpg`,
`-204.jpg`, `-205.jpg`; 2893 × 4094 px, 350 dpi A4). The printed folios
**۱۹۲ / ۱۹۳ / ۱۹۴** were read from the pages themselves.

**Result: the production calculation is CONCORDANT with the printed example.**
Every input, every intermediate and every reported outcome of the printed
solution was compared against the engine's own trace step by step.

Example 5-1 is a **forward capacity example** — the layout is given and the book
asks for the section's *design flexural resistance*. The corresponding production
workflow is `evaluate_mabhas9_flexural_capacity` → `BG-FLEX-RECT-SINGLY-001`.
It is **not** an As-required inverse-design example.

The one numerical difference — `Mₙ` 331.03 kN·m (book) vs 331.375 kN·m (engine),
**+0.1057 %** — is fully explained by two rounding choices in the book's own
printed substitution (its rounded `ρ = 0.0157` and the ACI coefficient `0.59`
instead of the exact `1/(2 × 0.85) = 0.588235…`). Both formulations are valid;
the engine's is exact. The difference is recorded, **not** reconciled.

Two defects were found — both **traceability**, neither a calculation defect:

1. the record placed the answer `φMₙ = 297.9 kN·m` on printed 193, when the page
   that carries it is printed **194** (§7, D1);
2. the engine's capacity trace reported the `c/dₜ` ratios but not the `a/dₜ`
   ratios that the book's *second* tension-controlled check prints, so that
   check could not be compared against the engine without re-deriving it in the
   test (§7, D3).

Both are corrected in this revision. **No production calculation was changed;
no rule status was changed; no rule was promoted.**

---

## 1. Source documents inspected

### 1.1 Mostofinejad Vol. 1 (methodology / worked-example reference)

| Item | Value |
| :-- | :-- |
| Package | `phase2g-source-flexure/Mostofinejad/` |
| Files | `mostofinejad_flex_base-203.jpg` (1 040 792 B), `-204.jpg` (1 284 751 B), `-205.jpg` (1 170 136 B) |
| Integrity | all three are listed in `phase2g-source-flexure/SHA256SUMS.txt` |
| Resolution | 2893 × 4094 px, 350 dpi A4, RGB |
| Offset | PDF page = printed page + 11 (already established by `docs/PHASE2G_H24_2_FLEXURAL_AS_VERIFICATION.md` §3.2 and confirmed here by reading the folios) |
| Annotation | the copy carries handwritten notes and a `Prozhefa.com` watermark; neither affects the printed text |
| OCR support | `ocr/mostofinejad/flexbase-203.txt`, `-204.txt` — **navigation aid only**; every value below was read from the page images |

**Note on the rendered PNG.** The H.25 record listed a "Rendered PNG
`mostofinejad_flex_base-204.png`" as the inspected artefact. No such file
exists in the repository, and `SHA256SUMS.txt` lists only the `.jpg` files, so
the package never contained one. The `.jpg` files above are the inspected
artefacts; this record no longer points at a non-existent file.

### 1.2 Mabhas 9 (governing code) — **inherited, not re-inspected in this session**

The following table is carried over unchanged from the H.25 audit and from
`docs/PHASE2G_H24_2_FLEXURAL_AS_VERIFICATION.md`. **These pages were not
re-opened in the 2026-10-21 session**: opening a new Mabhas 9 page-verification
workstream is explicitly out of scope for this task, and no Mabhas 9 rule
status was touched.

| Source page | Printed | Content | Status |
| :-- | :-- | :-- | :-- |
| `phase2g-source-flexure/Mabhas9/page-132.jpg` | 112 | §9-8-1-4, Eq. (9-8-1-الف) `φMₙ ≥ Mᵤ` | Verified by the H.24.2 audit |
| `phase2h-source-flexure/Mabhas9/page-127.jpg` | 107 | §9-7-4-2 tension-controlled definition (`εₜ ≥ ε_y + 0.003`) | Verified by the H.24.2 audit |
| `phase2h-source-flexure/Mabhas9/page-128.jpg` | 108 | Table 9-7-2, φ factors by failure mode | Verified by the H.25 audit |
| `phase2h-source-flexure/Mabhas9/page-133.jpg` | 113 | §9-8-2-1 strain compatibility | Verified by the H.24.2 audit |
| `phase2h-source-flexure/Mabhas9/page-134.jpg` | 114 | Eq. (9-8-2) α₀, Eq. (9-8-3-ب) β₁, Eq. (9-8-4) | Verified by the H.25 audit |
| `phase2h-source-flexure/Mabhas9/page-220.jpg` | 200 | §9-11-5-1 minimum steel, Eq. (9-11-5-الف) | Verified by the H.25 audit |

Mabhas 9 governs. Mostofinejad's `0.85` stress-block coefficient, `0.59` moment
coefficient and `εₜ > 0.005` tension-controlled threshold are the *textbook's
ACI-based* methodology and are used here only as the source of the worked
example, never as an acceptance criterion.

---

## 2. Visual inspection of the original pages (performed 2026-10-21)

Each page image was rendered into horizontal bands (1500–2200 px wide, LANCZOS)
and read directly. The printed folios were read from the pages, not inferred.

| Image (repository-relative) | Bytes | Printed folio read from the page | Folio position | Content read |
| :-- | --: | :-- | :-- | :-- |
| `phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-203.jpg` | 1 040 792 | **۱۹۲ (192)** | top-right | §5-ب minimum steel (Eqs. 5-39, 5-40) and the **Example 5-1 statement** |
| `phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-204.jpg` | 1 284 751 | **۱۹۳ (193)** | **top-left** | Example 5-1 solution: `ρ_b`, `Mₙ`, `a`, `c`, `εₜ`, the three tension-controlled checks, `φ = 0.9` |
| `phase2g-source-flexure/Mostofinejad/mostofinejad_flex_base-205.jpg` | 1 170 136 | **۱۹۴ (194)** | top-right | **the reported design resistance `φMₙ = 297.9 kN·m`**, then the Example 5-2 statement |

**Folio position.** The folio of printed 193 is at the **top-left** of its page;
the chapter running head «فصل ۵ طراحی تیر تحت خمش — مفاهیم اساسی و مقاطع مستطیلی»
is at the top-right. Printed 192 and printed 194 carry their folios at the
top-right. This alternation is consistent with the Persian recto/verso
convention (even printed pages on the right). The H.25 record's phrase
"verified by top-right folio" for printed 193 was therefore incorrect (§7, D2).

---

## 3. What the pages print

### 3.1 Printed 192 (PDF 203) — the statement, verbatim

> «مثال ۱-۵: مقطع مستطیلی با ابعاد b = 300 mm و d = 450 mm با فولاد گذاری 3Φ30
> را در نظر بگیرید (شکل ۴-۲-الف)، و فرض کنید f′c = 28 MPa و fy = 400 MPa باشد.
> مقاومت خمشی طراحی این مقطع را بر اساس روش طرح مقاومت محاسبه کنید.»

> "Example 5-1: Consider a rectangular section with dimensions b = 300 mm and
> d = 450 mm with 3Φ30 reinforcement (Fig. 4-2-a), and assume f′c = 28 MPa and
> fy = 400 MPa. Compute the **design flexural resistance** of this section by
> the strength design method."

The statement fixes the layout and the materials and asks for a **resistance**;
it does not ask for a required steel area. The first solution lines follow on
the same page:

> «حل: چون فولادهای کششی در یک ردیف قرار گرفته‌اند: d = d_t = 450 mm»
> "Solution: because the tension bars are in one row: d = d_t = 450 mm"
>
> «A_s = 2121 mm² , ρ = A_s/(b d_t) = 0.0157»

### 3.2 Printed 193 (PDF 204) — the solution, verbatim

| # | Printed line | Read from the page |
| :-- | :-- | :-- |
| 1 | `ρ_b = 0.85β₁ (f′c/f_y)(600/(600+f_y))` | `= (0.85)(0.85)(28/400)·(600/(600+400)) = 0.0303` |
| 2 | `ρ < ρ_b → UR` | «(مقطع تحت مسلح است)» — under-reinforced |
| 3 | `Mₙ = ρ b d² f_y (1 − 0.59 ρ f_y/f′c)` | `= (0.0157)(300)(450)²(400)(1 − 0.59×0.0157×(400/28))` `= 331.03×10⁶ N·mm ≡ 331.03 kN·m` |
| 4 | `A_s f_y = 0.85 f′c a b` | equilibrium statement |
| 5 | `a = A_s f_y/(0.85 f′c b)` | `= (2121)(400)/((0.85)(28)(300)) = 118.8 mm` |
| 6 | `c = a/β₁` | `= 118.8/0.85 = 139.8 mm` |
| 7 | `ε_s = ε_t = ε_cu((d_t − c)/c)` | `= (0.003)((450 − 139.8)/139.8) = 0.0067` |
| 8 | `ε_t = 0.0067 > 0.005 ∴ TC` | «(مقطع با رفتار کشش-کنترل است)» — tension-controlled |
| 9 | `a/d_t = 118.8/450 = 0.264 < a_tcl/d_t = 0.375β₁ = 0.319 ∴ TC` | **geometric** tension-controlled check |
| 10 | `ρ_tcl = 0.319β₁ (d_t/d)(f′c/f_y)` | `= 0.319×0.85×(450/450)×(28/400) = 0.0190` |
| 11 | `ρ = 0.0157 < ρ_tcl = 0.0190 ∴ TC` | **ratio** tension-controlled check |
| 12 | closing line | «بنابراین این مقطع کنترل شده با کشش تلقی می‌شود و φ = 0.9 خواهد بود.» — "therefore this section is considered tension-controlled and φ = 0.9" |

**Printed 193 ends there.** It does **not** print the design resistance.

### 3.3 Printed 194 (PDF 205) — the reported answer, verbatim

The first line of printed 194, immediately above the paragraph that introduces
Example 5-2, is:

> «مقاومت طراحی = φM_n = 0.9×331.03 = 297.9 kN.m»
>
> "Design resistance = φMₙ = 0.9 × 331.03 = 297.9 kN·m"

This is the answer to the question asked on printed 192, and it is printed on
**printed 194**. The H.25 record attributed it to printed 193 (§7, D1).

---

## 4. Source / record comparison — every discrepancy found

| ID | What the record said | What the page prints | Material? | Resolution |
| :-- | :-- | :-- | :-- | :-- |
| D1 | `φMₙ = 297.9 kN·m` on printed 193 (§1.1, §2.2 step 8) | printed **194** (PDF 205), first line: «مقاومت طراحی = φMₙ = 0.9×331.03 = 297.9 kN·m». Printed 193 ends with «…و φ = 0.9 خواهد بود» | **Yes** — wrong evidence page for the example's reported outcome | Corrected (§3.3, §7) |
| D2 | "Printed page ۱۹۳ (verified by top-right folio)" | the folio ۱۹۳ is at the **top-left**; the chapter running head is top-right | Yes (provenance) | Corrected (§2) |
| D3 | the record documented only the **strain** tension-controlled check | printed 193 also prints the **geometric** check (`a/d_t = 0.264 < 0.375β₁ = 0.319`) and the **ratio** check (`ρ = 0.0157 < ρ_tcl = 0.0190`) | Yes — two of the book's three checks were unrecorded | Recorded (§3.2 rows 9–11) and now regression-tested |
| D4 | the statement quoted as a paraphrase, on "printed 192–193" | printed **192** prints a different, longer statement: it names the bar set **3Φ30**, the strengths **f′c = 28 MPa / fy = 400 MPa**, the figure (شکل ۴-۲-الف) and the **question** (compute the design flexural resistance) | Yes — the recorded input set was incomplete and the asked quantity was not recorded | Corrected (§3.1) |
| D5 | `Mₙ` recalculated as `= 381,585,000 × (1 − 0.1323) = 381,585,000 × 0.8677 = 331,030,000 N·mm` | the correct product is `0.0157×300×450²×400 = 381,510,000`; `381,510,000 × 0.867671 = 331,025,327 N·mm → 331.03×10⁶ N·mm`. The old intermediate (381,585,000) was internally inconsistent (× 0.8677 = 331.07×10⁶) | Yes — an arithmetic slip inside the record's own recalculation | Corrected (§5.2) |
| D6 | "No test currently asserts the exact Example 5-1 numerical values" (§4.4, §5.1) | `tests/test_reference_mostofinejad_examples.py::test_mostofinejad_example_5_1_exact_values` and `tests/test_flexure_as_required.py::TestMostofinejadExample5_1` do assert them | Yes — the record's gap list was stale | Corrected (§8) |
| D7 | evidence table listed a "Rendered PNG `mostofinejad_flex_base-204.png`" | the package contains only the `.jpg` files listed in its `SHA256SUMS.txt`; no PNG exists | Yes — the record pointed at a file that is not in the repository | Corrected (§1.1) |

**Checked and found concordant (no discrepancy):**

* every input — `b = 300 mm`, `d = d_t = 450 mm`, `A_s = 2121 mm²` (3Φ30),
  `f′c = 28 MPa`, `f_y = 400 MPa`, `β₁ = 0.85`, `ε_cu = 0.003`;
* every printed intermediate — `ρ = 0.0157`, `ρ_b = 0.0303`, `Mₙ = 331.03 kN·m`,
  `a = 118.8 mm`, `c = 139.8 mm`, `ε_t = 0.0067`, `a/d_t = 0.264`,
  `0.375β₁ = 0.319`, `ρ_tcl = 0.0190`, `φ = 0.9`;
* the reported outcome `φMₙ = 297.9 kN·m`;
* the solution **order**: `ρ_b` → under-reinforced → `Mₙ` → `a` → `c` → `ε_t` → regime
  → `φ` → `φMₙ`. The engine's execution order is
  `α₀, β₁` → limits → `a` (equilibrium) → `c` → `ε_t` → regime/φ → `Mₙ` → `φMₙ`;
  the engine computes `Mₙ` after the regime, the book before it — a reporting
  order difference only, with identical values.

### 4.1 A notation slip in the book itself (recorded, not "corrected")

Printed 193 writes the tension-controlled ratio limit as

> `ρ_tcl = 0.319β₁ (d_t/d)(f′c/f_y) = 0.319×0.85×(450/450)×(28/400) = 0.0190`

The constant `0.319` is already `0.375β₁ = 0.31875` (the book's own line above
it: `a_tcl/d_t = 0.375β₁ = 0.319`), so the symbolic form would double-count `β₁`;
and the numeric substitution supplies a single `0.85`, which in this expression
is **α₀**, not `β₁`. Read literally the symbolic form is inconsistent with its
own substitution.

**Only the printed number is used here.** The engine's equivalent limit
`ρ_max_tc = 0.0189656` uses `α₀·β₁·(c_tcl/d_t)·(d_t/d)·(f′c/f_y)` and agrees with
the book's `0.0190` to the printed precision. This is the **book's** notation
slip; the engine is not required to reproduce it, and Mabhas 9 governs.

---

## 5. Independent recalculation

### 5.1 Inputs (printed 192)

| Parameter | Symbol | Value | Unit |
| :-- | :-- | --: | :-- |
| Web width | b | 300 | mm |
| Effective depth (= d_t, single row of bars) | d | 450 | mm |
| Tensile reinforcement | A_s | 2121 (= 3Φ30) | mm² |
| Steel yield strength | f_y | 400 | MPa |
| Concrete compressive strength | f′c | 28 | MPa |
| Concrete strain at crushing | ε_cu | 0.003 | — |
| Steel modulus of elasticity | E_s | 200 000 | MPa |

### 5.2 The book's printed substitution, reproduced

```
ρ   = 2121/(300×450)                     = 0.0157111…  → printed 0.0157
ρ_b = 0.85·0.85·(28/400)·(600/1000)      = 0.0303450   → printed 0.0303
a   = (2121)(400)/((0.85)(28)(300))      = 118.82353   → printed 118.8
c   = a/0.85                             = 139.79239   → printed 139.8
ε_t = 0.003·(450−139.79239)/139.79239   = 0.0066572   → printed 0.0067
Mₙ  = 0.0157·300·450²·400·(1 − 0.59·0.0157·400/28)
    = 381,510,000 × 0.86767143
    = 331,025,327 N·mm                   = 331.03 kN·m → printed 331.03
φMₙ = 0.9 × 331.025327                  = 297.92 kN·m → printed 297.9
```

(The book's own printed substitution is reproduced exactly: `(0.0157)(300)(450)²(400)(1 − 0.59×0.0157×(400/28))` → `331.03×10⁶ N·mm`.)

### 5.3 The two causes of the residual difference, isolated

| Form | ρ | coefficient | Mₙ (kN·m) |
| :-- | :-- | :-- | --: |
| book, exactly as printed | 0.0157 | 0.59 | **331.0253** → printed 331.03 |
| book's formula with the exact ρ | 0.0157111 | 0.59 | 331.2238 |
| book's formula with the exact ρ and the exact coefficient `1/(2×0.85)` | 0.0157111 | 0.588235… | **331.3751** |
| engine (`Mₙ = A_s f_y (d − a/2)`, α₀ = 0.85) | — | — | **331.3751** |

The book's form with the exact ρ and the exact coefficient collapses onto the
engine's exact Mabhas 9 equilibrium form, as it must: expanding
`A_s f_y(d − a/2)` with `a = A_s f_y/(α₀f′cb)` gives
`ρ b d² f_y (1 − ρ f_y/(2α₀ f′c))`.

---

## 6. The production calculation path

### 6.1 What the example demonstrates

Example 5-1 is a **forward capacity evaluation**: the section is given
(`b`, `d`, `3Φ30`, `f′c`, `f_y`) and the requested result is the section's
**design flexural resistance** `φMₙ`. It contains no demand moment, no
required-steel-area solve and no bar-selection step.

**It is therefore not an As-required inverse-design example**, and it must not
be validated through `BG-FLEX-RECT-REQ-AS-001` / `solve_as_required_quadratic`
(which is the path Examples 5-5 and 5-6 exercise).

### 6.2 The corresponding production workflow

| Layer | Function / rule |
| :-- | :-- |
| Engine entry point | `beamgenius.engine.flexure_mabhas9.evaluate_mabhas9_flexural_capacity` |
| Rule | `BG-FLEX-RECT-SINGLY-001` — Rectangular Singly-Reinforced Beam Flexural Resistance (Mabhas 9 Clauses 9-8-1-4, 9-8-2-2, 9-11-2-3) |
| Governance | `registry/gatekeeper.evaluate_rule_gate` → `MABHAS_9_COMPLIANCE` only; any other jurisdiction returns `JURISDICTION_BLOCKED` |
| Reached in production from | `beamgenius.engine.beam_checker.run_mabhas9_beam_check` (calls it with `require_design_inputs=True`) and from `design_orchestration.run_design_orchestration` in check mode |
| Calculated | `α₀, β₁` (Eqs. 9-8-2 / 9-8-3-ب) → tension-controlled limits (`c_tcl/d_t`, `a_max,tc`, `A_s,max,tc`, `ρ_max,tc`) → equilibrium `a = A_s f_y/(α₀f′c b)` → `c = a/β₁` → `ε_t = ε_cu(d_t − c)/c` → regime and `φ` (Table 9-7-2, Clause 9-7-4-2) → `Mₙ = A_s f_y (d − a/2)` → `φMₙ` |

### 6.3 Intermediate-value comparison, engine trace vs printed page

| Quantity | Printed page | Engine trace | Agreement |
| :-- | :-- | :-- | :-- |
| `α₀` | 0.85 (in `0.85 f′c b`) | 0.85 | exact |
| `β₁` | 0.85 | 0.85 | exact |
| `ε_cu` | 0.003 | 0.003 | exact |
| `ε_ty` | (0.002, implicit: `0.005` limit) | 0.002 | exact |
| `ε_t` limit | 0.005 | `epsilon_t_min_beam` = 0.005 | exact |
| `ρ` | 0.0157 | `rho_provided` = 0.0157111 | rounding |
| `ρ_b` | 0.0303 | *not an engine quantity* (book-only, not a gate) | n/a — §4.1 |
| `a` | 118.8 mm | `a_mm` = 118.82353 | 0.024 mm |
| `c` | 139.8 mm | `c_mm` = 139.79239 | 0.008 mm |
| `a/d_t` | 0.264 | `a_over_dt` = 0.264052 | 0.00005 |
| `a_tcl/d_t` | 0.319 | `a_over_dt_max_tc` = 0.31875 | 0.00025 |
| `c_tcl/d_t` | 0.375 | `c_over_dt_max_tc` = 0.375 | exact |
| `ρ_tcl` | 0.0190 | `rho_max_tc` = 0.0189656 | 0.18 % |
| `ε_t` | 0.0067 | `epsilon_t` = 0.00665718 | rounding (4 s.f.) |
| regime | TC | `TENSION_CONTROLLED` | exact |
| `φ` | 0.9 | `phi` = 0.90 | exact |
| `Mₙ` | 331.03 kN·m | `mn_nmm` = 331 375 058.8 | **+0.1057 %** |
| `φMₙ` | 297.9 kN·m | `phi_mn_nmm` = 298 237 552.9 | **+0.1057 %** |
| `A_s,max,tc` | (not printed) | `as_max_tc_mm2` = 2560.3594 | — |

---

## 7. Corrections applied to this record (2026-10-21)

| ID | Correction | Surface changed |
| :-- | :-- | :-- |
| D1 | `φMₙ = 297.9 kN·m` re-attributed from printed 193 to **printed 194 (PDF 205)** | this document (§0, §3.3, §4) |
| D2 | folio position corrected to **top-left** for printed 193 | this document (§2) |
| D3 | the book's **geometric** and **ratio** tension-controlled checks added to the record; the engine's trace now **reports** `a_over_dt` and `a_over_dt_max_tc` so the geometric check can be compared with the engine's own numbers instead of being re-derived in the test | this document (§3.2, §4) and `src/beamgenius/engine/flexure_mabhas9.py` (2 reported scalars; **no computed value changed**) |
| D4 | the statement is now quoted verbatim from printed 192, with the bar set, the material strengths and the asked quantity | this document (§3.1) |
| D5 | the `Mₙ` recalculation corrected (`381,510,000`, not `381,585,000`) | this document (§5.2) |
| D6 | the stale "no test asserts Example 5-1" claims replaced by the actual coverage assessment | this document (§8) |
| D7 | the non-existent rendered-PNG reference replaced by the hash-listed `.jpg` evidence | this document (§1.1) |

**Not changed:** the underlying production calculation (it is correct), every rule
status, every acceptance gate, `is_finalizable`, `anchorage_verified`, the
candidate-selection policy and the search bounds.

---

## 8. Test coverage assessment

### 8.1 Coverage that already existed (before 2026-10-21)

| Test | What it pins |
| :-- | :-- |
| `tests/test_reference_mostofinejad_examples.py::test_mostofinejad_example_5_1_exact_values` | the production capacity path (`BG-FLEX-RECT-SINGLY-001`) with `a`, `c`, `ε_t`, `φ`, `ρ`, `Mₙ`, `φMₙ` asserted against the printed values (book values at the book's precision, engine values at 4 s.f.) |
| `tests/test_flexure_as_required.py::TestMostofinejadExample5_1` | the book's own printed arithmetic (ρ, ρ_b, a, c, ε_t, φ, Mₙ, φMₙ) and the engine's corresponding intermediates |

### 8.2 Coverage added on 2026-10-21 — `tests/test_mostofinejad_example_5_1_source_validation.py`

| Test | What it adds |
| :-- | :-- |
| `test_example_5_1_printed_inputs_reach_the_engine_trace` | every printed input reaches the trace; `d = d_t = 450 mm`; `3Φ30 = 2121 mm²`; α₀ = β₁ = 0.85 |
| `test_example_5_1_strain_criterion_matches_the_book` | printed `ε_t = 0.0067 > 0.005 → TC`, `φ = 0.9`, `ε_ty + 0.003 = 0.005` |
| `test_example_5_1_geometric_tension_controlled_check_matches_the_book` | printed `a/d_t = 0.264 < 0.375β₁ = 0.319` against the engine's own `a_over_dt` / `a_over_dt_max_tc` / `c_over_dt_max_tc` |
| `test_example_5_1_ratio_tension_controlled_check_matches_the_book` | printed `ρ = 0.0157 < ρ_tcl = 0.0190` against the engine's own `rho_provided` / `rho_max_tc` |
| `test_example_5_1_under_reinforced_check_uses_the_books_own_rho_b` | the book's `ρ_b = 0.0303` reproduced from the printed equation and shown to be a **different** quantity from the engine's `ρ_max_tc` |
| `test_example_5_1_design_resistance_matches_the_printed_answer` | the printed `φMₙ = 297.9 kN·m` (printed 194) reproduced from the book's own printed substitution; the engine's exact values; the residual gap bounded at ~0.11 % with both causes isolated |
| `test_example_5_1_tension_controlled_boundary_is_inclusive` | at exactly `A_s,max,tc` the section is still TC (`ε_t = 0.005`, `φ = 0.90`); one step above it fails with `MAX_REINFORCEMENT_DUCTILITY_LIMIT_EXCEEDED` |
| `test_example_5_1_missing_provided_reinforcement_is_invalid_input` | missing `A_s` → `INVALID_INPUT` / `MISSING_PROVIDED_TENSILE_REINFORCEMENT`, no numeric result |
| `test_example_5_1_non_positive_provided_reinforcement_is_invalid_input` | `A_s = 0` → `INVALID_INPUT` / `INVALID_AS_PROVIDED` |
| `test_example_5_1_design_mode_without_demand_is_invalid_input` | `require_design_inputs=True` without `M_u` → `INVALID_INPUT` / `MISSING_FACTORED_MOMENT_MU` |
| `test_example_5_1_capacity_path_stays_jurisdiction_blocked` | the capacity rule still refuses to execute outside `MABHAS_9_COMPLIANCE` |

**Mutation checks performed** (the new suite was confirmed to fail against
deliberately broken behaviour, then the engine was restored):

| Injected defect | New tests that failed |
| :-- | :-- |
| `c_tcl/d_t` computed with `+0.002` instead of `+0.003` | geometric check, ratio check, boundary |
| `ε_ty + 0.003` limit replaced by `ε_ty + 0.0029` | strain criterion, boundary |

The inclusive/exclusive edge of the Clause 9-11-2-3 limit (`>=` vs `>`) is
*not* observable, because the engine's `_STRAIN_TOLERANCE` already makes the
boundary robust against float noise; this was checked and confirmed, and the
engine was left unchanged.

---

## 9. Remaining limitations

1. **The anchorage blocker is unchanged.** `DesignOrchestrationResult.anchorage_verified`
   is `None` on every return path, so `is_finalizable` is `False` for every run.
   This work neither weakens nor strengthens that gate.
2. **The ~0.11 % difference is not reconciled.** The book and the engine use two
   individually valid formulations; the book is asserted at the book's printed
   precision and the engine at its own, separately. Nothing is forced equal.
3. **`ρ_b` has no engine counterpart.** The balanced ratio is the textbook's
   ACI-based quantity and is not a Mabhas 9 acceptance gate; the engine gates on
   the tension-controlled strain limit instead. The two are deliberately kept
   apart in the tests.
4. **The book's `ρ_tcl` symbolic form has a notation slip** (§4.1). Only its
   printed numeric value was verified; the symbolic form was not reproduced.
5. **The Mabhas 9 substrate pages were not re-inspected** in this session (§1.2)
   and no new Mabhas 9 verification workstream was opened.
6. **Example 5-1 does not exercise the orchestration path** (enumeration →
   recommendation → finalization). It is a capacity example with a given
   layout; the orchestration path is exercised by Examples 5-5 and 5-6.
7. **One worked example is not a proof of general correctness.** Matching a
   single textbook example on a single section establishes conformance for that
   example only.

---

## 10. Conclusion

Example 5-1 is **source-faithfully implemented**. The production path
(`evaluate_mabhas9_flexural_capacity` → `BG-FLEX-RECT-SINGLY-001`) reproduces
every printed input, every printed intermediate and the printed reported
outcome, within the rounding differences inherent in the book's own displayed
values.

The example's answer, `φMₙ = 297.9 kN·m`, is printed on **printed 194**
(PDF 205) — the H.25 record's attribution to printed 193 was a traceability
error and is corrected here. The two remaining discrepancies in the original
record (the paraphrased statement and the arithmetic slip) are corrected, and
the two tension-controlled checks the record had omitted are now recorded and
regression-tested.

**Verdict for this example: source-verified and production-validated.**
The standing finalization/anchorage blocker is untouched.

---

*All values in this record were read from the original page images or from the
engine's own trace; nothing is stated as expected rather than observed.*
