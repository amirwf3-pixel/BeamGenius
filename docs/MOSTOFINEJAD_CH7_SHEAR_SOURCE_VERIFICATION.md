# MOSTOFINEJAD CHAPTER 7 SHEAR — SOURCE VERIFICATION

**Project:** BeamGenius
**Source:** Davood Mostofinejad, *Reinforced Concrete Structures*, Vol. 1
(«سازه‌های بتن آرمه – جلد اول»), Chapter 7 «طراحی تیر تحت برش»
(Design of Beams under Shear).
**Governing code:** Iranian National Building Regulations — Mabhas 9
(1399, 5th Edition).
**Verification date:** 2026-10-18
**Scope:** Visual source-page verification of Mostofinejad Chapter 7
equations **(7-21-a) through (7-36)** (plus the immediately-preceding
Eqs. (7-18)–(7-20) used as dependencies), and their mapping to the
already-verified Mabhas 9 shear rules.

> **This is a methodology audit, not a code adoption.** Verifying a
> Mostofinejad equation does **not** authorise it as an Iranian code rule.
> Under `JurisdictionMode.MABHAS_9_COMPLIANCE`, Mabhas 9 governs; the
> Chapter 7 equations remain **non-executable reference methodology** and
> must **never** be copied into `src/beamgenius/engine/shear_mabhas9.py`.

---

## 1. Method

1. The local image-only PDF
   `references/mostofinejad/source/sazehaye beton arme v2 dr mostofinejad Prozhefa.com.pdf`
   (725 pages, no text layer) was rendered page-by-page with PyMuPDF at
   200 dpi; each page image was inspected visually.
2. OCR was used **only to locate** the candidate page range
   (`ocr/mostofinejad/shearch7-*.txt`). OCR text was **not** used as an
   engineering source and no equation was promoted from OCR alone.
3. The printed folio at the page footer was read **directly from each
   rendered image**; the PDF page index was **not** copied from any
   registry value.
4. Adjacent pages were inspected to resolve equation numbering,
   definitions, symbol meanings, assumptions, and continuation.
5. Each promoted equation was mapped against the corresponding Mabhas 9
   clause, whose own pages were re-inspected visually (see §5).

### Page-offset determination (read from the footers)

| Source | Offset | Verification |
| :--- | :--- | :--- |
| Mostofinejad Vol. 1 | printed = (1-based PDF page) − 11 | footer `۳۴۲` on 1-based PDF 353; footer `۳۴۹` on 1-based PDF 360; footer `۳۵۷` on 1-based PDF 368 |
| Mabhas 9 (1399) | printed = (1-based PDF page) − 20 | footer `۱۰۸` on 1-based PDF 128; footer `۱۲۰` on 1-based PDF 140; footer `۲۰۱` on 1-based PDF 221; footer `۴۴۲` on 1-based PDF 462 |

**Evidence directory:** `phase2i-source-shear/`
(34 rendered PNGs; hashes in `phase2i-source-shear/SHA256SUMS.txt`).

---

## 2. Chapter 7 equation inventory (visually verified)

Chapter 7's shear equations in the audited range live on printed folios
**347–358** = 1-based PDF pages **358–369**.

| # | Registry ID | Equation | Printed folio | PDF page (1-based) | Evidence image |
| :-- | :--- | :--- | :-- | :-- | :--- |
| 1 | `BG-MOST-7-21A` | (7-21-a) | 349 | 360 | `mostofinejad-pdf360-printed349.png` |
| 2 | `BG-MOST-7-21B` | (7-21-b) | 349 | 360 | `mostofinejad-pdf360-printed349.png` |
| 3 | `BG-MOST-7-21C` | (7-21-c) | 349 | 360 | `mostofinejad-pdf360-printed349.png` |
| 4 | `BG-MOST-7-22` | (7-22) | 350 | 361 | `mostofinejad-pdf361-printed350.png` |
| 5 | `BG-MOST-7-23` | (7-23) | 350 | 361 | `mostofinejad-pdf361-printed350.png` |
| 6 | `BG-MOST-7-24` | (7-24) | 350 | 361 | `mostofinejad-pdf361-printed350.png` |
| 7 | `BG-MOST-7-25` | (7-25) | 350 | 361 | `mostofinejad-pdf361-printed350.png` |
| 8 | `BG-MOST-7-26` | (7-26) | 350 | 361 | `mostofinejad-pdf361-printed350.png` |
| 9 | `BG-MOST-7-27` | (7-27) | 351 | 362 | `mostofinejad-pdf362-printed351.png` |
| 10 | `BG-MOST-7-28` | (7-28) | 353 | 364 | `mostofinejad-pdf364-printed353.png` |
| 11 | `BG-MOST-7-29` | (7-29) | 355 | 366 | `mostofinejad-pdf366-printed355.png` |
| 12 | `BG-MOST-7-30` | (7-30) | 355 | 366 | `mostofinejad-pdf366-printed355.png` |
| 13 | `BG-MOST-7-31` | (7-31) | 356 | 367 | `mostofinejad-pdf367-printed356.png` |
| 14 | `BG-MOST-7-32` | (7-32) | 356 | 367 | `mostofinejad-pdf367-printed356.png` |
| 15 | `BG-MOST-7-33` | (7-33) | 357 | 368 | `mostofinejad-pdf368-printed357.png` |
| 16 | `BG-MOST-7-34` | (7-34) | 357 | 368 | `mostofinejad-pdf368-printed357.png` |
| 17 | `BG-MOST-7-35` | (7-35) | 357 | 368 | `mostofinejad-pdf368-printed357.png` |
| 18 | `BG-MOST-7-36` | (7-36) | 357 | 368 | `mostofinejad-pdf368-printed357.png` |

Dependency context (not part of the promoted set):

| Equation | Printed folio | PDF page | Evidence image |
| :--- | :-- | :-- | :--- |
| (7-18) | 347 | 358 | `mostofinejad-pdf358-printed347.png` |
| (7-19) | 347 | 358 | `mostofinejad-pdf358-printed347.png` |
| (7-20) | 348 | 359 | `mostofinejad-pdf359-printed348.png` |

Pages with **no numbered equation** inspected for context/assumptions:
printed 352 (Fig. 7-11 §7-7-4), printed 354 (Fig. 7-12, force
decomposition), printed 358 (§7-7-6 code limitations).

---

## 3. Exact equation text, symbols, and assumptions

All equations below were read from the page images. Persian notation has
been transliterated; subscripts are preserved.

### 3.1 Concrete shear capacity — simplified (dependency, (7-20))

Printed folio 348 (PDF 359), §7-7-2 «ظرفیت برشی عضو بتنی در آیین‌نامه»:

    V_c = (1/6) λ √f'_c · b_w d  ≈ 0.17 λ √f'_c · b_w d        (7-20)

- `V_c` : nominal concrete shear resistance, N
- `b_w`, `d` : web width and effective depth, mm
- `f'_c` : concrete compressive strength, MPa
- `λ` : lightweight-concrete factor; `0.75` all-lightweight,
  `0.85` sand-lightweight, `1.0` normal weight.
- Stated code limits: ACI 318-14; circular sections `b_w = diameter`,
  `d = 0.8 × diameter`; `f'_c ≤ 70 MPa`; `√f'_c` capped at **25 %**
  unless minimum shear steel is provided per eq. (7-38).

### 3.2 Concrete shear capacity — detailed, no axial force ((7-21))

Printed folio 349 (PDF 360), §7-7-2-ب:

    V_c = ( 0.16 λ √f'_c + 17 ρ_w · (V_u d / M_u) ) · b_w d        (7-21-الف)

    V_c = ( 0.16 λ √f'_c + 17 ρ_w ) · b_w d                        (7-21-ب)

    V_c = 0.29 √f'_c · b_w d                                       (7-21-ج)

- `V_u` : factored shear at the section, N
- `M_u` : factored moment occurring simultaneously with `V_u`, N·mm
- `ρ_w = A_s / (b_w d)` expressed **in percent** on the printed page
- The page states (7-21-ب) is (7-21-الف) under the applied limit
  `V_u d / M_u ≤ 1.0`, i.e. (7-21-الف) is capped by capping that ratio.
- The page notes experimental studies show (7-21) may over- or
  under-estimate `V_c`; increasing section depth reduces `V_c`.

**Printed inconsistency (recorded, not reconciled):** (7-21-ج) is printed
**without** the `λ` lightweight factor, whereas (7-22)/(7-24)/(7-26)
carry `λ`. The value `0.29 √f'_c b_w d` also differs from the ACI
upper-bound coefficient. Not reconciled here.

### 3.3 Concrete shear capacity — axial compression ((7-22), (7-23), (7-24), (7-25))

Printed folio 350 (PDF 361):

    V_c = 0.17 ( 1 + N_u / (14 A_g) ) λ √f'_c · b_w d             (7-22)

    V_c = ( 0.16 λ √f'_c + 17 ρ_w · (V_u d / M_m) ) · b_w d       (7-23)

    V_c = 0.29 λ √f'_c · b_w d · √( 1 + (0.29 N_u) / A_g )        (7-24)

    M_m = M_u − N_u · ( (4h − d) / 8 )                            (7-25)

- `N_u` : factored axial force, N; **positive in compression**.
- `A_g` : gross section area, mm².
- `M_m` : modified moment (N·mm); (7-23) shall **not** be used when
  `M_m ≤ 0`.
- `h` : overall member depth, mm.

### 3.4 Concrete shear capacity — axial tension ((7-26))

Printed folio 350 (PDF 361), §7-7-2-ه:

    V_c = 0.17 ( 1 + N_u / (3.5 A_g) ) λ √f'_c · b_w d  ≥ 0       (7-26)

- `N_u` is **negative** for tension. The page advises taking `V_c = 0` if
  the tension magnitude is doubtful, with all shear then carried by steel.

### 3.5 Shear without shear reinforcement ((7-27))

Printed folio 351 (PDF 362), §7-7-3:

    V_u ≤ φ V_c                                                  (7-27)

- `φ = 0.75` "based on the code" (post-2002); `φ = 0.85` in pre-2002 ACI.
- Minimum shear reinforcement is required when
  `φ V_c / 2 < V_u ≤ φ V_c`, **except** (per following page):
  - (الف) one-way slabs and footings;
  - (ب) beams with `h ≤ 250 mm`;
  - (ج) beams integral with a slab: `h ≤ max(2.5 h_f, 0.5 b_w)` and
    `h ≤ 600 mm`;
  - (د) normal-weight-concrete beams with `h ≤ 600 mm`.
  - Steel-fibre option (printed folio 352): fibres 50–100 mm,
    ≥ 60 kg/m³, and `f'_c ≤ 40 MPa`.

### 3.6 Nominal shear resistance with shear steel ((7-28)–(7-30))

Printed folio 353 (PDF 364), §7-7-4:

    V_n = V_ay + V_d + V_cz + V_s                                (7-28)

- `V_ay` : aggregate-interlock (dowel) contribution;
- `V_d`  : dowel action of longitudinal bars;
- `V_cz` : concrete contribution in the flexural-compression zone;
- `V_s`  : contribution of shear reinforcement.

Printed folio 355 (PDF 366):

    V_n = V_c + V_s                                              (7-29)

    V_s = n A_v f_s = (P / s) A_v f_s          (unnumbered)

    V_s = A_v f_yt d / s                                         (7-30)

- `V_c` "may be computed from relations (7-20) to (7-26)".
- `n = P / s` : number of stirrups crossing the crack; `P ≈ d`.
- Limitation: `f_yt ≤ 420 MPa`; for welded deformed-wire mesh
  `f_yt ≤ 550 MPa`. Circular hoops: `A_v = 2 × wire area`, `d = 0.8 ×
  diameter`.

### 3.7 Inclined shear reinforcement ((7-31), (7-32))

Printed folio 356 (PDF 367), §7-7-4-ب:

    F = A_v f_yt · [ (d / s) (1 + cot α) ]                       (7-31)

    V_s = ( A_v f_yt d / s ) · ( sin α + cos α )                 (7-32)

- `α` : angle of inclined stirrups to the longitudinal axis.
- (7-31) is the resultant tension force in the inclined stirrup; (7-32)
  is its component resisting shear.

### 3.8 Bent longitudinal bars ((7-33), (7-34))

Printed folio 357 (PDF 368), §7-7-4-ج / -د:

    V_s = A_v f_y sin α ≤ (1/4) √f'_c · b_w d                    (7-33)

    V_s = ( A_v f_yt d / s ) · sin β                             (7-34)

- (7-33): bent-up longitudinal bars; only the central three-quarters of
  each bent bar is considered effective. Upper bound `¼ √f'_c b_w d`.
- (7-34): stirrups/hoops inclined in a truss-like (triangular) arrangement
  at angle `β` to the horizontal.

### 3.9 Nominal resistance, design check, and required steel ((7-35), (7-36))

Printed folio 357 (PDF 368), §7-7-5:

    φ V_n = φ ( V_c + V_s ) ≥ V_u                                (7-35)

    ( A_v / s )_req = ( V_u / φ − V_c ) / ( f_yt d )              (7-36)

- (7-35) is the factored shear adequacy check; (7-36) gives the required
  vertical-stirrup steel once a bar diameter is chosen.

---

## 4. Registry status after verification

All 18 equations are recorded in
`docs/MOSTOFINEJAD_FORMULA_REGISTRY.md` as:

- **Status:** `VERIFIED_SOURCE` (equation text, symbols, and page numbers
  visually verified);
- **Category:** `METHODOLOGY`;
- **Execution:** **not permitted in any mode** (`execution_allowed`
  not applicable — no executable rule is created);
- **Mabhas 9 applicability:** NOT established for the `V_c` family
  (see §5). Methodology-only.

**No `RuleReference` catalog entries were added.** The Chapter 7 equations
are unreferenced by any engine code or test; promoting them into
`src/beamgenius/registry/catalog.py` would change the registry counts
(125 rules / 48 blocked) and the golden snapshot, which is out of scope
for a source-verification audit. They therefore remain a documentation
registry, distinct from the executable Mabhas 9 code rules.

---

## 5. Mabhas 9 mapping (code governance)

Mabhas 9 pages were re-inspected visually for this mapping.

| Mabhas 9 clause / Eq. | Printed folio | PDF page | Evidence image |
| :--- | :-- | :-- | :--- |
| Table 9-7-2 (row 2, shear) — φ = 0.75 | 108 | 128 | `mabhas9-pdf128.png` |
| 9-8-4-1 / Eqs. (9-8-8), (9-8-9) | 117 | 137 | `mabhas9-pdf137.png` |
| 9-8-4-2 limitations (√f'_c ≤ 8.3; f_yt limits) | 118 | 138 | `mabhas9-pdf138.png` |
| 9-8-4-4 (start) | 119 | 139 | `mabhas9-pdf139.png` |
| Eqs. (9-8-12-الف), (9-8-12-ب), (9-8-13), (9-8-14) | 120 | 140 | `mabhas9-pdf140.png` |
| 9-8-4-5-1 Eq. (9-8-15); 9-8-4-5-3 Eq. (9-8-16) | 121 | 141 | `mabhas9-pdf141.png` |
| 9-8-4-5-4 Eq. (9-8-17) | 122 | 142 | `mabhas9-pdf142.png` |
| Table 9-11-2; 9-11-5-3 Eqs. (9-11-2-الف/ب) | 201 | 221 | `mabhas9-pdf221.png` |
| 9-11-6-5-3 maximum stirrup spacing | 207 | 227 | `mabhas9-pdf227.png` |

| Chapter 7 (methodology) | Mabhas 9 (governing code) | Relationship |
| :--- | :--- | :--- |
| (7-20) `V_c = 0.17 λ √f'_c b_w d` | Eq. (9-8-12-الف) with `N_u = 0` | **matches** for the no-axial case |
| (7-21-الف/ب) `0.16 λ √f'_c + 17 ρ_w (V_u d / M_u)` | Eq. (9-8-12-ب) `0.66 λ ρ_w^{1/3} √f'_c` | **different equation generation** — no `V_u d / M_u` term in Mabhas 9 |
| (7-21-ج) `0.29 √f'_c b_w d` | upper bound `0.42 λ √f'_c b_w d` | **different coefficient / missing λ** |
| (7-22) `1 + N_u/(14 A_g)` | Eq. (9-8-12) modifier `N_u/(6 A_g)`, capped `≤ 0.05 f'_c` | **different** |
| (7-23) `M_m` form | none | **no Mabhas 9 counterpart** |
| (7-24) `√(1 + 0.29 N_u/A_g)` | none | **no Mabhas 9 counterpart** |
| (7-25) `M_m = M_u − N_u(4h−d)/8` | none | **no Mabhas 9 counterpart** |
| (7-26) `1 + N_u/(3.5 A_g) ≥ 0` | tension via sign of `N_u/(6 A_g)` | **different** |
| (7-27) `φ = 0.75` | Table 9-7-2 row 2 | **matches** |
| (7-29) `V_n = V_c + V_s` | Eq. (9-8-8) | **matches** |
| (7-30) `V_s = A_v f_yt d / s` | Eq. (9-8-16) | **matches** |
| (7-31) `F = A_v f_yt (d/s)(1 + cot α)` | — | intermediate force; no separate Mabhas 9 equation |
| (7-32) `V_s = (A_v f_yt d/s)(sin α + cos α)` | Eq. (9-8-17) | **matches** |
| (7-33) `V_s = A_v f_y sin α ≤ ¼ √f'_c b_w d` | 9-8-4-5-4 (bent bars, Eqs. 9-8-18) | **partial** — bent-bar branch remains UNVERIFIED in the engine |
| (7-34) `V_s = (A_v f_yt d/s) sin β` | 9-8-4-5-4 | **partial** — not an executed engine branch |
| (7-35) `φ V_n = φ(V_c + V_s) ≥ V_u` | Eq. (9-8-1-ب) | **matches** |
| (7-36) `(A_v/s)_req = (V_u/φ − V_c)/(f_yt d)` | Eq. (9-8-15) | **matches** |

**Conclusion:** the Chapter 7 **transverse-reinforcement** methodology
(§7-7-4/§7-7-5, Eqs. 7-29 to 7-36) is arithmetically consistent with the
Mabhas 9 rules already implemented. The Chapter 7 **concrete** capacity
equations ((7-20)–(7-26)) belong to an **older ACI generation** and differ
materially from the Mabhas 9 (1399) `ρ_w^{1/3}` formulation; they must not
be used to satisfy or override Mabhas 9.

### 5.1 Page-mapping discrepancy found in the registry (NOT modified)

Reading footers directly from the Mabhas 9 PDF shows the canonical offset
is `printed = PDF(1-based) − 20` (also stated in
`docs/VERIFIED_RULES.md`, line ~1565: "canonical offset PDF = printed + 20").
However, all six `BG-SHEAR-*` catalog entries — and their `VERIFIED_RULES.md`
page records — use an offset of **21**, and `BG-SHEAR-VS-MAX-001` cites
Eq. (9-8-9), which is actually on printed **117** / PDF **137**:

| Rule | Recorded (pdf / printed) | Visually verified (pdf / printed) |
| :--- | :--- | :--- |
| `BG-SHEAR-PHI-001` | 128 / 107 | 128 / **108** |
| `BG-SHEAR-VC-001` | 141 / 120 | **140** / 120 |
| `BG-SHEAR-VS-001` | 142 / 121 | **141** / 121 (Eq. 9-8-17 on 142 / 122) |
| `BG-SHEAR-VS-MAX-001` | 140 / 119 | **137** / **117** |
| `BG-SHEAR-MIN-001` | 221 / 200 | 221 / **201** |
| `BG-SHEAR-SPACING-001` | 227 / 206 | 227 / **207** |

The same `+1` page-pair error affects 12 further non-shear entries —
`BG-DETAIL-BUNDLE-001`…`-008`, `BG-DETAIL-COVER-001`,
`BG-DETAIL-LAYER-SPACING-001`, `BG-DETAIL-LONG-SPACING-001`, and
`BG-FLEX-MIN-001` — and a few more entries carry independently
inconsistent pairs (e.g. `BG-TRANS-SEISMIC-TIE-SPACING-MEDIUM-001` is
recorded as `pdf = printed = 373`, whereas PDF 373 is printed 353;
`BG-FLEX-TBEAM-CAP-001` records `pdf 12 / printed 103`). **No page
metadata was modified in this task**: the discrepancy spans rules outside
the shear scope and the authoritative `VERIFIED_RULES.md` records, and
several tests currently encode the recorded values. This is reported as a
documentation defect requiring a separate, metadata-only correction pass.

---

## 6. Implementation-readiness findings

**A. Does the implemented shear code agree with the verified source?**
Yes. `src/beamgenius/engine/shear_mabhas9.py` implements exactly the
Mabhas 9 equations cited above:

- `BG-SHEAR-VC-001` — Eqs. (9-8-12-الف/ب), (9-8-13), (9-8-14);
  `N_u/(6A_g)` capped at `0.05 f'_c`; `0 ≤ V_c ≤ 0.42 λ √f'_c b_w d`;
  `√f'_c` capped at 8.3 MPa unless `A_v ≥ A_v,min`. ✔
- `BG-SHEAR-PHI-001` — `φ = 0.75`; `φV_n ≥ V_u`; seismic φ branches
  (0.60 / 0.85) BLOCKED on Chapter 9-20 verification. ✔
- `BG-SHEAR-VS-001` — Eqs. (9-8-15), (9-8-16), (9-8-17); `f_yt ≤ 420 MPa`;
  `45° ≤ α ≤ 90°`. ✔
- `BG-SHEAR-VS-MAX-001` — Eq. (9-8-9); torsion interaction BLOCKED. ✔
- `BG-SHEAR-MIN-001` — Eqs. (9-11-2-الف/ب) plus Table 9-11-2 exceptions. ✔
- `BG-SHEAR-SPACING-001` — Clause 9-11-6-5-3 two-condition spacing. ✔

No formula, coefficient, φ value, or limit in the code disagrees with the
visually verified Mabhas 9 source. No change was required.

**B. Unit / domain / invalid-input handling.** Inputs are validated
(non-negative forces, finite φ ∈ (0, 1], `f_yt ≤ 420`, α ∈ [45, 90],
geometry/material checks); invalid inputs return `INVALID_INPUT` rather
than a guess. ✔

**C. Computed vs code-acceptance vs blocked distinctions.** Preserved:
`COMPUTED` (informational), `PASS`/`FAIL`, `UNVERIFIED_RULE_BLOCKED`
(seismic φ, torsion), `JURISDICTION_BLOCKED`. ✔

**D. Can a shear result make a candidate "fully compliant" or "finalized"?**
**No.**
- `CandidateComplianceResult.is_compliant` is a flexural-detailing +
  capacity + rectangular-tie verdict and **excludes** shear; shear is
  reported separately as `shear_compliant` (design_orchestration.py:113-116).
- `shear_compliant is False` (or a definitive transverse-tie FAIL) **withdraws**
  the recommendation and empties `compliant_candidates`
  (design_orchestration.py:2482-2492).
- `is_finalizable` requires `anchorage_verified is True`, which is
  hard-wired `None`, so design-mode `overall_status` is never `PASS`. ✔

**E. Gap — transverse-reinforcement design is not implemented.**
`StirrupLayout` is caller-supplied (or absent); the engine *verifies* a
given stirrup arrangement but does not *select* tie diameter/spacing. In
non-seismic design (`seismic_frame_type is None`) the general tie rules
(`BG-TRANS-TIE-DIA-001`, `BG-TRANS-TIE-SPACING-001`) are evaluated on the
continuous shear domain and typically return `UNVERIFIED_RULE_BLOCKED`
(missing provided-tie inputs), so `shear_compliant is True` can coexist
with **unverified** tie diameter/spacing. This is surfaced explicitly as
the `TRANVERSE_RULES_NOT_EVALUATED_NONE_FRAME` warning
(design_orchestration.py:2290-2318) and `is_finalizable` returns `False`
for that state. Not a defect in the verified checks, but a **documented
limitation**: the workflow verifies provided stirrups; it does not design
them.

**F. Gap — bent-up longitudinal bars and circular hoops.**
Chapter 7 (7-33)/(7-34) correspond to Mabhas 9 bent-bar clauses that remain
`UNVERIFIED_RULE_BLOCKED` in the engine
(`BG-SHEAR-VS-001` exceptions). Correctly blocked; not implemented.

**G. Shear is evaluated once, for the recommended candidate's `A_s`.**
`_evaluate_shear_design_checks` is called with
`as_longitudinal_tension_mm2 = as_recommended_mm2`, so `ρ_w` (and hence
`V_c`) derives from the recommended candidate only. This is a deliberate
design-mode simplification; the per-candidate `is_compliant` verdict does
not depend on shear, so no candidate is mislabelled.

**Safety-relevant defects found: none.** The two findings (D/F gaps) are
documented limitations, not incorrect behaviour; the page-mapping
discrepancy (§5.1) is a citation/quality defect with no effect on
calculation.

---

## 7. Files changed by this task

| File | Change |
| :--- | :--- |
| `docs/MOSTOFINEJAD_CH7_SHEAR_SOURCE_VERIFICATION.md` | **new** — this document |
| `docs/MOSTOFINEJAD_FORMULA_REGISTRY.md` | Chapter 7 candidate rows promoted `UNRESOLVED`/`CODE_REVIEW_REQUIRED` → `VERIFIED_SOURCE` (methodology-only), with verified printed/PDF pages and equation text; non-implementation note updated |
| `phase2i-source-shear/*.png` | **new** — 34 rendered source-page images (evidence) |
| `phase2i-source-shear/README.md` | **new** — evidence index |
| `phase2i-source-shear/SHA256SUMS.txt` | **new** — image hashes |

No source code, no test, no production formula, and no page metadata in
the rule catalog were modified.

---

## 8. What remains blocked / unresolved

- **Executable**: the six `BG-SHEAR-*` Mabhas 9 rules (already VERIFIED and
  executable before this task).
- **Source-verified but not executable**: the 18 Chapter 7 methodology
  equations (this task). They are reference-only.
- **Code-review-required**: Chapter 7 `V_c` equations against Mabhas 9 —
  the two formulations differ; Mabhas 9 governs and Chapter 7 must not be
  adopted.
- **Unresolved / pending visual verification (do not implement):**
  doubly reinforced & flanged flexure, development length & anchorage
  comparison, torsion, bundled/multi-layer detailing integration,
  corrosive-environment cover, seismic shear φ (Chapter 9-20), bent-up bar
  and circular-hoop shear branches, transverse-reinforcement *selection*.
- **Open metadata defect:** Mabhas 9 page-mapping off-by-one in the shear
  (and ~12 other) registry entries (§5.1).
- **Not claimed:** shear design is **not** complete merely because
  Chapter 7 is transcribed and its source pages verified. Actual
  Iranian-code shear acceptance rests on the Mabhas 9 `BG-SHEAR-*` rules,
  and a *finalized* design remains unreachable (`anchorage_verified` is
  `None`).
