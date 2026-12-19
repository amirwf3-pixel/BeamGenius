# Mostofinejad Volume 1, Example 5-6 — Source Verification Record

**Source document:** سازهای بتن‌آرمه - جلد اول (Reinforced Concrete Structures, Volume 1)
**Dr. Davoud Mostofinejad**

**Example number:** Example 5-6 (transcription header reads "مثال ۶-۵" = Example 6-5; content matches Example 5-6 per test docstring)

**Printed pages:** 240–243 (per transcription header); test docstring references PDF pp. 213–216 / Printed pp. 202–205 (pagination may differ between editions)

**Evidence files (in `docs/source_evidence/mostofinejad/example_5_6/`):**
- `5-6.png` — Example 5-6 part a (167,494 bytes)
- `5-6 ب.png` — Example 5-6 part b (399,097 bytes)
- `5-6 ج.png` — Example 5-6 part c (303,968 bytes)
- `5-6 د.png` — Example 5-6 part d (343,707 bytes)
- `5-6.txt` — Transcription of source pages (14,321 bytes)

## Source-Verified Values

The following values from the transcription match the existing test expectations
(`test_mostofinejad_example_5_6_main_and_alternative_regression`):

### Main case (printed p. 240–241 area)

| Quantity | Test value | Source value (transcription) | Match? |
|---|---|---|---|
| `b` | 350 mm | 350 mm | Yes |
| `d` | 535 mm | 535 mm | Yes |
| `h` | — | 600 mm | Yes |
| `M_max` | 401.6 kN·m | 401.6 kN·m | Yes |
| `f'_c` | 28 MPa | 28 MPa | Yes |
| `f_y` | 350 MPa | 350 MPa | Yes |
| `phi` | 0.90 | 0.90 | Yes |
| `A_s` (computed) | ≈ 2659 mm² | 2659 mm² | Yes |
| Selection | 4Φ30 = 2827 mm² | 4Φ30 = 2827 mm² | Yes |
| `rho` | 0.0142 (override) | 0.0142 | Yes |
| `R_n` | — | 4.454 MPa | Yes |
| `m` | — | 14.71 | Yes |
| `k_n` | — | 4.394 MPa (rho-based) | Yes |

### Alternative case (printed p. 242–243 area)

| Quantity | Test value | Source value (transcription) | Match? |
|---|---|---|---|
| `b` | 300 mm | 300 mm | Yes |
| `d` | 485 mm | 485 mm | Yes |
| `h` | — | 550 mm | Yes |
| `M_max` | 395.8 kN·m | 395.8 kN·m | Yes |
| `A_s` (computed) | ≈ 3056 mm² | 3056 mm² | Yes |
| Selection 1 | 4Φ32 = 3217 mm² | 4Φ32 = 3217 mm² | Yes |
| Selection 2 | 3Φ36 = 3054 mm² | 3Φ36 = 3054 mm² | Yes |
| `rho` | 0.0210 (override) | 0.021 | Yes |
| `R_n` | — | 6.23 MPa | Yes |

## Inverse Solver Path Audited

The existing test exercises `solve_mostofinejad_flexural_steel_from_kn()` (inverse solver):

1. `kn = Mu / (phi * b * d^2)` — BG-MOST-5-47
2. Solve `kn = f'c * omega * (1 - 0.59 * omega)` for omega — BG-MOST-5-46 (minus root)
3. `rho = omega * f'c / fy`
4. `As = rho * b * d`

The solver uses the **minus root** of the quadratic (smaller omega/rho), consistent with
the tension-controlled regime. With `rho_override`, the solver uses the supplied rho value
directly, bypassing the quadratic solve.

## Visual Inspection of the Original Pages (added 2026-10-21)

The four retained page images were **inspected directly with an image reader**
on 2026-10-21. The earlier status ("no vision-capable tool available; images
not directly inspected") was a tooling limitation, not an evidence limit, and
it is now closed.

| Image (repository-relative) | Bytes | Printed folio read from the page | Content read |
| :-- | --: | :-- | :-- |
| `docs/source_evidence/mostofinejad/example_5_6/5-6.png` | 167 494 | footer not legible in this image | Example statement: «مثال ۶-۵» (Example 5-6), simply supported beam, `l = 6.0 m`, `DL = 40 kN/m²`, `LL = 22 kN/m²`, `f'_c = 28 MPa`, `f_y = 350 MPa` |
| `docs/source_evidence/mostofinejad/example_5_6/5-6 ب.png` | 399 097 | **۲۰۳ (203)** | Loads and the preliminary sizing step |
| `docs/source_evidence/mostofinejad/example_5_6/5-6 ج.png` | 303 968 | **۲۰۴ (204)** | Final design of the main case (b = 350, d = 535) |
| `docs/source_evidence/mostofinejad/example_5_6/5-6 د.png` | 343 707 | **۲۰۵ (205)** | Alternative case (b = 300, d = 485) and its conclusion |

The printed folios 203/204/205 confirm the pagination used by the engine's
regression (printed pp. 202–205 / PDF pp. 213–216). The transcription file
`5-6.txt` in the same folder was used only as a *navigation aid*; the values
below were read from the page images.

### What the pages print (visually read, and checked against the engine)

**Part (ب), printed 203 — loads and preliminary sizing**

| Quantity | Read from the page | Engine / transcription |
| :-- | :-- | :-- |
| Factored load | `q_u = 1.2(40 + 5.5) + 1.6(22) = 89.8 kN/m` (the assumed self-weight term is 5.5 at this stage) | identical in the transcription |
| Preliminary moment | `M_max = q_u l²/8 = 404.1 kN·m` | identical |
| Balanced ratio | `ρ_b = 0.85β1 (f'_c/f_y)(600/(600+f_y)) = (0.85)(0.85)(28/350)(600/950) = 0.0365` | identical (β1 = 0.85 at f'_c = 28) |
| Preliminary ratio | `ρ ≈ 0.4ρ_b → USE ρ = 0.014` | identical |
| `ω`, `k_n` | `ω = ρf_y/f'_c = 0.175`; `k_n = f'_c ω(1 − 0.59ω) = 4.394 MPa` | identical |
| Section sizing | `b d² = M_u/(φ k_n) = 102.2×10⁶ mm³`; `d/b = 1.5 → b = 357, d = 535`; `USE b = 350, d = 535, h = d + 65 = 600 mm` | identical |

**Part (ج), printed 204 — final design of the main case**

| Quantity | Read from the page | Engine (production path) |
| :-- | :-- | :-- |
| Refined dead load | `q_g = 24(0.35)(0.6) = 5.04 kN/m`; `q_u = 1.2(40 + 5.04) + 1.6(22) = 89.25 kN/m`; `M_max = 401.6 kN·m` | the regression uses `M_u = 401.6 kN·m` |
| `R_n` | `R_n = M_u/(φ b d²) = 401.6×10⁶/(0.9×350×535²) = 4.454 MPa` | **4.454260 MPa** ✓ (engine trace `rn_mpa`) |
| `m` | `m = f_y/(0.85 f'_c) = 350/(0.85×28) = 14.71` | **14.705882** ✓ (engine trace `m_ratio`) |
| `ρ` | `ρ = (1/m){1 − √(1 − 2mR_n/f_y)} = 0.0142` | **0.01421151** ✓ (engine trace `rho_required`) |
| Tension-controlled check | `ρ = 0.0142 < ρ_et = 0.319β1(f'_c/f_y) = 0.0217 → TC` | the engine applies the **Mabhas 9** strain criterion (ε_t ≥ ε_ty + 0.003) as the gate and *reports* the ratio limit as `as_max_tc_mm2`; see the note below |
| `A_s` | `A_s = ρ b d = (0.0142)(350)(535) = 2659 mm²` | **2661.1051 mm²** (unrounded ρ) ✓ |
| Selection | `USE 4Φ30 = 2827 mm²` | the engine's recommendation is **4Φ30** ✓ |
| Clear spacing | `(1/3)[350 − 2(40+10) − 4(30)] = 43.3 mm > max(d_b, 25) = 30 mm → O.K.` | the engine's spacing rule returns PASS at 43.33 mm ✓ |

**Part (د), printed 205 — alternative case**

| Quantity | Read from the page | Engine (production path) |
| :-- | :-- | :-- |
| Section | `USE b = 300, d = 485, h = d + 65 = 550 mm`; `M_max = 395.8 kN·m` | the regression uses the same values |
| `R_n` | `R_n = M_u/(φ b d²) = 6.23 MPa` | **6.229…** ✓ (engine trace `rn_mpa`) |
| `ρ` | `ρ = (1/m){1 − √(1 − 2mR_n/f_y)} = 0.021 < ρ_et = 0.0217 → O.K.` | **0.0210693** ✓ (engine trace `rho_required`) |
| `A_s` | `A_s = ρ b d = (0.021)(300)(485) = 3056 mm²` | **3065.6977 mm²** (unrounded ρ) ✓ |
| Selection 1 | `USE 4Φ32 = 3217 mm²`; spacing `(1/3)[300 − 2(40+10) − 4(32)] = 24 mm < max(25 mm, d_b) = 32 mm → N.G.` | the engine rejects 4Φ32 on the clear-spacing rule ✓ |
| Selection 2 | `USE 3Φ36 = 3054 mm²`; spacing `(1/2)[300 − 2(50) − 3(36)] = 46 mm > max(25 mm, d_b) = 36 mm → O.K.` — but 3054 mm² < the required 3056 mm², so the book moves to the 350×600 section | the engine does not enumerate 3Φ36 (3053.63 mm² < 3065.70 mm² required) ✓ and reports no compliant candidate ✓ |

### Note on the two tension-controlled criteria (a documented difference, not a defect)

The page's `ρ_et` is the **ratio** limit of Mostofinejad Eq. (5-45),
`ρ_et = 0.319 β1 f'_c/f_y` (equivalently `ρ_tcl = (600+f_y)/1600 · ρ_b`), which
corresponds to a *fixed* strain limit ε_t ≥ 0.005. The engine's gate is the
**Mabhas 9 Clause 9-11-2-3** strain criterion, ε_t ≥ ε_ty + 0.003, and it
*reports* the ratio limit as `as_max_tc_mm2` / `ρ_max_tc`.

The two criteria coincide numerically for f_y = 400 MPa (where ε_ty + 0.003 =
0.005) — which is why the printed `ρ_cl = 0.0223` of Example 5-5 matches the
engine's `ρ_max_tc = 0.02231` — and differ by about 3 % for f_y = 350 MPa
(engine `ρ_max_tc = 0.022374` against the book's `ρ_et = 0.0217` in Example
5-6). **Mabhas 9 governs**, so the engine's gate is correct; the
correspondence in Example 5-5 is a consequence of f_y = 400, not of an
implemented equivalence. This is recorded here so that no reader infers that
the engine implements the book's ratio limit.

## Source-Verification Status

| Aspect | Status | Basis |
| :-- | :-- | :-- |
| Source images exist in repo | ✅ Present | 4 PNG files in `docs/source_evidence/mostofinejad/example_5_6/` |
| Transcription available | ✅ Present | `5-6.txt` in the same folder |
| Transcription values match test | ✅ Confirmed | All input, intermediate, and output values match |
| **Visual inspection of original pages** | ✅ **Performed 2026-10-21** | The four page images were inspected with an image reader; the printed folios ۲۰۳ / ۲۰۴ / ۲۰۵ were read from the pages, and every value in the tables above was read from the images (see the section above) |
| **Transcription formally reviewed** | ✅ **Reviewed 2026-10-21** | The transcription agrees with the images in every value checked; no transcription error was found, so the transcription is unchanged |
| Production path validated against the page sequence | ✅ **Validated 2026-10-21** | `R_n`, `m`, `ρ` are now reported by the As-required trace and compared with the printed values; the forward round trip, the tension-controlled boundary and the over-reinforced failure case are regression-tested in `tests/test_mabhas9_as_required_source_validation.py` |

## Known Source Inconsistencies (from transcription section G — both confirmed on the page images)

1. **Page 240 data inconsistency:** the text states "q_g = 6.2 kN/m" but the
   formula on the page reads `1.2(40 + 5.5) + 1.6(22) = 89.8 kN/m`, i.e. it
   uses 5.5, not 6.2. **Confirmed on the image (printed 203).** The
   inconsistency is the book's own; the engine uses the final refined value
   `1.2(40 + 5.04) + 1.6(22) = 89.25 kN/m` from printed 204, which is the
   value that produces the verified `M_max = 401.6 kN·m`.
2. **Page 241 ambiguity:** the transcriber's note about the ρ-versus-ρ_et
   wording. On the image (printed 204) the line reads
   `ρ = 0.0142 < ρ_et = 0.319β1(f'_c/f_y) = 0.0217 → TC`, so the
   comparison the book makes is the **ratio** one — see the note above.

## Test Coverage Assessment

The existing test (`test_mostofinejad_example_5_6_main_and_alternative_regression`) exercises the
**inverse solver path** (not the forward capacity evaluator). It verifies:

- `evaluate_mostofinejad_eq_5_48a_d_estimate` (d = h - 65 deduction)
- `solve_mostofinejad_flexural_steel_from_kn` with computed rho
- `solve_mostofinejad_flexural_steel_from_kn` with rho_override
- `evaluate_rebar_combination` (bar selection against target area)
- `evaluate_longitudinal_bar_clear_spacing` (returns UNVERIFIED_RULE_BLOCKED — expected)

**Added on 2026-10-21** (`tests/test_mabhas9_as_required_source_validation.py`),
against the **production** As-required rule and the **production** capacity rule:

- the printed design sequence (`R_n`, `m`, `ρ`) compared with the engine's own
  trace for both 5-6 cases;
- the **forward round trip**: `A_s,req` → `BG-FLEX-RECT-SINGLY-001` → φ·M_n ≥ M_u
  (and ≈ M_u, because the design was solved from M_u);
- the **boundary case**: the tension-controlled limit `A_s,max` and the strain
  criterion just inside and just outside it;
- the **failure case**: a demand beyond the tension-controlled capacity
  (`MAX_REINFORCEMENT_EXCEEDS_TENSION_CONTROLLED`);
- the **invalid / missing input** cases.

## Recommendation

**Closed on 2026-10-21.** The source images have now been visually inspected
and the transcription formally reviewed; the production As-required path has
been validated against the printed calculation sequence, the forward round
trip, the tension-controlled boundary and the over-reinforced failure case.
The remaining source gap named here — "source acquisition for
`BG-FLEX-RECT-REQ-AS-001` substrate pages" — is **not** required: the
substrate equations of that rule (Eq. 9-8-1-الف, the stress block, the strain
limit and φ) are Mabhas 9 code rules that are independently VERIFIED in
`docs/VERIFIED_RULES.md`, and the *reference* equation that the production
closed form coincides with (Mostofinejad Eq. 5-44) is separately
`VERIFIED_SOURCE` with its own page evidence
(`docs/MOSTOFINEJAD_EQ_5_44_SOURCE_VERIFICATION.md`, printed 198 / PDF 209).
