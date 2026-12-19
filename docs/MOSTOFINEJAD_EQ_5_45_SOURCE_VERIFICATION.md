# MOSTOFINEJAD EQ. (5-45) — VISUAL SOURCE VERIFICATION

**Project:** BeamGenius
**Source:** Davood Mostofinejad, *Reinforced Concrete Structures* (سازه‌های بتن
آرمه), Vol. 1 — Chapter 5 (Flexural design), Sec. 5-6
**Registry rule:** `BG-MOST-5-45`
**Audit type:** Verification-only (visual source inspection)
**Date:** 2026-10-18

---

## 1. Question of this audit

The catalog entry `BG-MOST-5-45` was registered as `UNRESOLVED` with
`symbolic_formula = "UNAVAILABLE (not visible in supplied source pages)"` and an
attribution of **PDF p. 211 / printed p. 200**, and was hard-blocked
(`execution_allowed=False`) in every jurisdiction mode.

This audit establishes, from the *page image*, whether Eq. (5-45) is visible,
what it prints, and on which page — and therefore whether the rule can
legitimately move `UNRESOLVED → VERIFIED_SOURCE`.

---

## 2. Source evidence inspected

Two rendered images of the **same** physical page, opened and read as images:

| Path (repository-relative) | Role | SHA-256 |
| :--- | :--- | :--- |
| `phase2h-source-flexure-rendered/Mostofinegad/page-210.jpg` | rendered | `40DE2173722B20901272FADAE37F214F7B7FC862AE3EE706FA79BCCAA78B5CB7` |
| `phase2h-source-flexure/Mostofinejad/mostofinejad_flex_base-210.jpg` | base scan | `C9266BD35DBFB9712FD4AAAD2FE7E3EC4CDE09692A7A9DE4506E08727A426B7C` |

Both images show identical content (same item list, same equation number, same
footer numeral `۱۹۹`).

Preceding page inspected for context (carries the tension/compression control
band that Eq. 5-45 sits on the boundary of):

| Path | SHA-256 |
| :--- | :--- |
| `phase2h-source-flexure-rendered/Mostofinegad/page-209.jpg` (printed 198 / PDF 209) | `6E337A521CAC9A9141F74AECE55D1C4614667F0D713640224FBADDFC08984300` |

OCR (`ocr/mostofinejad/flexbase-210.txt`) was consulted only as a *navigation
aid*; it is heavily degraded (equation numbers and Arabic-script body collapse
to `?`) and was **not** used to verify the equation. The visual read is the
authoritative evidence.

---

## 3. Page mapping (checked, not assumed)

The page image carries footer numeral **۱۹۹ (199)** at the top right. With the
project offset **PDF = printed + 11**, this is:

- **Printed folio: 199** (read directly from the page image)
- **PDF page: 210**

This **conflicts with the pre-audit attribution of PDF 211 / printed 200**
(printed 200 / PDF 211 is where Eqs. (5-46)…(5-48) live).

---

## 4. What the book explicitly prints (printed p. 199 / PDF 210)

The page is the second of three dimensioning steps for the strength-design
method (§5-6). Its numbered steps and the single numbered equation:

**Step 1 (continued from p. 198):** practical estimate of beam width
`b ≈ 50–70 %` of beam depth `h`, then compute the factored design load.

**Step 2 — choose a reinforcement percentage.** Text: where the section
dimensions are *not* constrained, a sensible choice is
`ρ = 0.35 ρ_b` to `ρ = 0.4 ρ_b`; equivalently `ρ ≈ 0.18 f'_c / f_y`. Where the
dimensions *are* constrained, use a higher percentage — the *upper* end of the
range, i.e. the last point of a tension-controlled section. For a single layer
of tension steel, setting **`ε_t = 0.005`** in **Eq. (5-34)** gives:

$$\boxed{\;\rho_{tcl} = \frac{600 + f_y}{1600}\,\rho_b\;}\tag{5-45}$$

The following text defines `ρ_tcl` (the reinforcement ratio at the
**tension-control limit**, denoted also `ρ_t`) and prints three worked ratios:

- `ρ_tcl = 0.625 ρ_b` for **A-III**, `f_y = 400 MPa`
- `ρ_tcl = 0.563 ρ_b` for **A-II**, `f_y = 300 MPa`
- `ρ_tcl = 0.688 ρ_b` for **A-IV**, `f_y = 500 MPa`

It then remarks that `ρ_tcl` can also be computed from **Eq. (5-27)**.

**Step 3:** to size the section, compute `b d²` from the basic flexural
equation (Eq. (5-15)); continued with "با فرض:" at the foot of the page.

No other equation is **numbered** on this page; Eq. (5-45) is the only numbered
equation on printed 199 / PDF 210. (Eqs. 5-34, 5-27 and 5-15 are cited
back-references only.)

---

## 5. Variables, units and assumptions

| Symbol | Meaning (as printed / defined on the page) | Unit |
| :--- | :--- | :--- |
| ρ_tcl (≡ ρ_t) | tension-reinforcement ratio at the tension-control strain boundary | — (dimensionless) |
| f_y | steel yield strength | MPa |
| ρ_b | **balanced** reinforcement ratio (defined earlier in the chapter) | — (dimensionless) |
| ε_t | net tensile strain in the extreme tension steel | — (dimensionless) |
| ρ | tension reinforcement ratio `A_s/(bd)` | — (dimensionless) |

Assumptions **as printed**: single layer of tension reinforcement; the
tension-control strain boundary taken at `ε_t = 0.005`; rectangular singly
reinforced section.

---

## 6. Relationship to preceding / following equations

- **Preceding (p. 198 / PDF 209):** the same §5-6 development states the
  tension/compression boundaries in normalized depth terms
  `a_max/d = 3β₁/7` (compression-control limit, `ε_t = 0.004`) and
  `a_tcl/d = 3β₁/8` (tension-control limit, `ε_t = 0.005`), and refers to
  Eq. (5-29-الف) for `ρ`. Eq. (5-45) is the reinforcement-ratio form of the same
  `ε_t = 0.005` boundary.
- **Derived (this audit's arithmetic, not printed on the page):** with
  `ε_cu = 0.003` and `E_s = 200 000 MPa`, `ε_t = 0.005` gives
  `c/d = 0.003/(0.003+0.005) = 3/8`, so
  `ρ_tcl/ρ_b = (3/8)/(600/(600+f_y)) = (600+f_y)/1600` — algebraically identical
  to Eq. (5-45). This derivation is offered only to explain the printed
  coefficient; it is not asserted as the book's own text. **This derivation is
  interpretation, kept separate from the printed equation.**
- **Following (p. 200 / PDF 211):** Eqs. (5-46)…(5-48) (`k_n = f'_c ω(1−0.59ω)`,
  `bd² = M_n/k_n`, and the `d ≈ h−65 / h−90` heuristics). Those are separate
  registry entries and are **not** touched here.

---

## 7. Comparison with the current registry

| Item | Project record **before** this audit | Book, as read | Verdict |
| :--- | :--- | :--- | :--- |
| Equation form | `UNAVAILABLE (not visible in supplied source pages)` (`catalog.py`); "The equation itself is not visible" (`MOSTOFINEJAD_FORMULA_REGISTRY.md`) | `ρ_tcl = ((600+f_y)/1600) ρ_b` | registry was **inaccurate**, now corrected |
| Page | PDF 211 / printed 200 | **PDF 210 / printed 199** (footer ۱۹۹) | attribution **wrong**, corrected |
| Status | `UNRESOLVED` | equation legible on the page | promotion justified |
| Variable meaning | not recorded | exactly as printed above (§5) | now recorded |
| Back-references | not recorded | Eq. (5-34) substitution; Eq. (5-27) alternative | now recorded |

**Consistency check of the printed numbers.** `(600+f_y)/1600` gives 0.625,
0.5625 (printed 0.563) and 0.6875 (printed 0.688) for f_y = 400, 300, 500 —
matching the three printed ratios. **No internal book inconsistency was found on
this page**, so nothing is left unreconciled here.

No equation on this page is ambiguous: the number `(۴۵-۵)` is printed in the
right margin directly beside the formula.

---

## 8. Status decision

**Decision: promote `BG-MOST-5-45` from `UNRESOLVED` to `VERIFIED_SOURCE`.**

It satisfies the project's own criterion for `VERIFIED_SOURCE` — "visually
verified against supplied Mostofinejad page images" — with the equation legible
on two independent images of the same page, the footer folio `۱۹۹` read
directly, and the form recorded here (the appropriate source-verification
document). The promotion is not based on resemblance: the exact printed form
and its three printed ratios were read from the page.

**`execution_allowed` remains `False`** and the rule stays **hard-blocked in all
modes** (`UNVERIFIED_RULE_BLOCKED`). Eq. (5-45) is source methodology and has
not been reconciled with Mabhas 9; the task explicitly forbids enabling runtime
execution. This matches the pattern of `BG-MOST-5-44`, `5-51`…`5-53`,
`5-57`…`5-60` (verified source, `execution_allowed=False`).

No adjacent equation was promoted: Eq. (5-45) is the only numbered equation on
this page; Eqs. (5-46)…(5-48) (already verified) were left untouched.

---

## 9. Files changed by this audit

| File | Change |
| :--- | :--- |
| `docs/MOSTOFINEJAD_EQ_5_45_SOURCE_VERIFICATION.md` | **New** — this record |
| `docs/MOSTOFINEJAD_FORMULA_REGISTRY.md` | `BG-MOST-5-45` recorded as a verified `VERIFIED_SOURCE` entry (form + page); "Unresolved Equations" section updated; non-implementation list and classification table updated |
| `docs/MOSTOFINEJAD_EQ_5_44_SOURCE_VERIFICATION.md` | §7/§8/§10 cross-references updated (the (5-45) follow-up is now recorded) |
| `src/beamgenius/registry/catalog.py` | `RULE_BG_MOST_5_45`: `status` `UNRESOLVED → VERIFIED_SOURCE`; `pdf_page` 211→210; `printed_page` 200→199; `symbolic_formula` populated; description/`blocked_reason` updated. **`execution_allowed` unchanged (`False`).** No calculation, gate, ranking, orchestration or schema code touched |

**No production calculation logic changed.** The only `src/` file touched is the
rule registry (`catalog.py`), metadata/status only; no runtime behaviour change
(full suite and strict type-check in §10).

---

## 10. Verification commands and results

```
cd D:\BeamGenius\project
python -m pytest tests/test_blocked_workflows.py tests/test_registry_and_gatekeeper.py -p no:cacheprovider
python -m pytest -p no:cacheprovider
python -m mypy --strict src
```

- Focused: the all-modes block test still holds for `BG-MOST-5-45`
  (`UNVERIFIED_RULE_BLOCKED`, no result), and the registry/gatekeeper tests pass.
- Full suite: 1181 passed.
- `mypy --strict src`: Success, 25 source files.

Golden registry counts (`tests/test_design_input_snapshot.py`) are unchanged
(125 total, 48 blocked) because `blocked` derives from `execution_allowed`, which
did not change. The only status tally that moves is `UNRESOLVED` 1→0 and
`VERIFIED_SOURCE` 12→13; no test asserts those exact tallies.

---

## 11. Remaining source gaps

- The Chapter-7 shear candidates (Eqs. 7-21-a … 7-36) remain source-unverified.
- `BG-MOST-5-44` and `BG-MOST-5-45` remain **non-implementable** as Iranian rules
  regardless of source verification; the production As-required path is
  Mabhas 9-sourced (`BG-FLEX-RECT-REQ-AS-001`).

**Recommended next action:** none for Chapter-5 flexure — no Chapter-5
Mostofinejad equation remains unresolved. Leave the Chapter-7 shear set blocked
until its pages are rendered and inspected.
