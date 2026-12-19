# MOSTOFINEJAD_FORMULA_REGISTRY

**Project:** BeamGenius\
**Source:** Davood Mostofinejad, *Reinforced Concrete Structures*, Vol.
1\
**Purpose:** Source-verified formula registry for the BeamGenius
engineering calculation engine.

## Source Policy

-   Mostofinejad Vol. 1 = primary source for engineering methodology,
    formulas, calculation logic, and worked examples.
-   Mabhas 9 = governing Iranian code for mandatory requirements and
    compliance checks.
-   A formula here is not automatically an Iranian code rule.
-   Source-specific factors, limits, load combinations, and detailing
    requirements require Mabhas 9 reconciliation before becoming
    executable Iranian rules.
-   Unresolved equations must not be implemented.

## Status

-   `VERIFIED_SOURCE` --- visually verified against supplied
    Mostofinejad page images.
-   `UNRESOLVED` --- referenced/incomplete and not verified.
-   `CODE_REVIEW_REQUIRED` --- source formula verified, but Iranian-code
    applicability requires Mabhas 9 reconciliation.

------------------------------------------------------------------------

## BG-MOST-5-44

**Equation:** (5-44)\
**PDF page:** 209 \| **Printed page:** 198\
**Status:** `VERIFIED_SOURCE` \| **Category:** `METHODOLOGY`\
(Visually verified 2026-10-18; `execution_allowed=False` — hard-blocked in ALL modes)

\[ \rho = \frac{1}{m}\left\{1-\sqrt{1-\frac{2mR_n}{f_y}}\right\} \]

Where:

-   (`\rho`{=tex}): tension reinforcement ratio, `A_s/(bd)`
-   (`m`): `f_y/(0.85 f'_c)` (Eq. 5-42-ب, printed p. 198)
-   (`R_n`): `M_n/(bd^2) = M_u/(\phi b d^2)` (Eq. 5-42-الف, printed p. 198)
-   (`f_y`): steel yield strength, MPa
-   (`\phi`{=tex}): strength reduction factor

**Context:** Closed-form positive root of the stress-block second-degree
equation (5-43), printed in §5-6 (strength-design method). Footer numeral
`۱۹۸` read directly from the page image. Full audit:
`docs/MOSTOFINEJAD_EQ_5_44_SOURCE_VERIFICATION.md`.

**Restriction:** ACI/`0.85` stress-block form; not reconciled with Mabhas 9.
Remains a hard-blocked textbook reference equation (no execution in any mode).

------------------------------------------------------------------------

## BG-MOST-5-45

**Equation:** (5-45)\
**PDF page:** 210 \| **Printed page:** 199\
**Status:** `VERIFIED_SOURCE` \| **Category:** `METHODOLOGY`\
(Visually verified 2026-10-18; `execution_allowed=False` — hard-blocked in ALL modes)

\[ \rho_{tcl} = \frac{600+f_y}{1600}\,\rho_b \]

Where:

-   (`\rho_{tcl}`{=tex}): tension-reinforcement ratio at the tension-control
    strain boundary (`\epsilon_t = 0.005`); also written (`\rho_t`{=tex}) on the
    page. Dimensionless.
-   (`f_y`): steel yield strength, MPa
-   (`\rho_b`): balanced reinforcement ratio (dimensionless)

**Context:** Obtained, per the printed text, by substituting
(`\epsilon_t = 0.005`) into Eq. (5-34), for a single tension-steel layer. The
page also states it can be computed from Eq. (5-27). Printed worked ratios:
`0.625 \rho_b` (f_y = 400 MPa, A-III), `0.563 \rho_b` (f_y = 300 MPa, A-II),
`0.688 \rho_b` (f_y = 500 MPa, A-IV). Footer numeral `۱۹۹` read directly from
the page image. Full audit: `docs/MOSTOFINEJAD_EQ_5_45_SOURCE_VERIFICATION.md`.

**Restriction:** Mostofinejad source methodology; not reconciled with Mabhas 9.
Remains a hard-blocked textbook reference equation (no execution in any mode).

------------------------------------------------------------------------

## BG-MOST-5-46

**Equation:** (5-46)\
**PDF page:** 211 \| **Printed page:** 200\
**Status:** `VERIFIED_SOURCE` \| **Category:** `METHODOLOGY`

\[ k_n=f'\_c`\omega`{=tex}(1-0.59`\omega`{=tex}) \]

Where:

-   (k_n): flexural resistance factor, MPa
-   (f'\_c): concrete compressive strength, MPa
-   (`\omega`{=tex}): mechanical reinforcement ratio
-   (`\omega`{=tex}=ho f_y/f'\_c)

**Context:** Calculates the nominal flexural capacity coefficient for a
rectangular section.

------------------------------------------------------------------------

## BG-MOST-5-47

**Equation:** (5-47)\
**PDF page:** 211 \| **Printed page:** 200\
**Status:** `VERIFIED_SOURCE` \| **Category:** `METHODOLOGY`

\[ bd\^2=rac{M_n}{k_n}=rac{M_u}{`\phi `{=tex}k_n} \]

Where (b,d) are section width/effective depth, (M_n,M_u) are
nominal/factored moments, and (`\phi`{=tex}) is the strength reduction
factor.

**Context:** Determines the section-size parameter (bd\^2).

------------------------------------------------------------------------

## BG-MOST-5-48A

**Equation:** (5-48-a)\
**PDF page:** 211 \| **Printed page:** 200\
**Status:** `VERIFIED_SOURCE` \| **Category:** `PRACTICAL_ESTIMATION`

\[ dpprox h-65 ext{ mm} \]

**Context:** Practical estimate for one layer of tension reinforcement.

**Implementation:** Initial estimate only; final (d) must be
recalculated from actual detailing.

------------------------------------------------------------------------

## BG-MOST-5-48B

**Equation:** (5-48-b)\
**PDF page:** 211 \| **Printed page:** 200\
**Status:** `VERIFIED_SOURCE` \| **Category:** `PRACTICAL_ESTIMATION`

\[ dpprox h-90 ext{ mm} \]

**Context:** Practical estimate for two layers of tension reinforcement.

**Implementation:** Initial estimate only; final (d) must be
recalculated from actual detailing.

------------------------------------------------------------------------

## BG-MOST-5-49

**Equation:** (5-49)\
**PDF page:** 218 \| **Printed page:** 207\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ lpha_1=0.85-0.0015f'\_c`\ge0.67`{=tex} \]

**Context:** CSA A23.3-14 equivalent rectangular stress-block parameter.

**Restriction:** Not an Iranian code rule.

------------------------------------------------------------------------

## BG-MOST-5-50

**Equation:** (5-50)\
**PDF page:** 218 \| **Printed page:** 207\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ eta_1=0.97-0.0025f'\_c`\ge0.67`{=tex} \]

**Context:** CSA A23.3-14 equivalent rectangular stress-block parameter.

**Restriction:** Not an Iranian code rule.

------------------------------------------------------------------------

## BG-MOST-5-51

**Equation:** (5-51)\
**PDF page:** 218 \| **Printed page:** 207\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`\
**Review flag:** `SOURCE_NOTE_REQUIRES_REVIEW`

\[
c_b=rac{`\epsilon`{=tex}*{cu}}{`\epsilon`{=tex}*{cu}+`\epsilon`{=tex}\_y}d
=rac{700}{700+f_y}d \]

**Context:** Balanced-condition neutral-axis depth.

**Review note:** The supplied verification reports the source's
(700/(700+f_y)) form while also describing
(`\epsilon`{=tex}\_{cu}=0.003). The origin of the numerical factor 700
should be checked against the surrounding source text before independent
implementation.

------------------------------------------------------------------------

## BG-MOST-5-52

**Equation:** (5-52)\
**PDF page:** 218 \| **Printed page:** 207\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ A\_{sb}=lpha_1eta_1bd rac{`\phi`{=tex}\_c}{`\phi`{=tex}\_s}
rac{f'\_c}{f_y} rac{700}{700+f_y} \]

Reported source factors:

-   (`\phi`{=tex}\_c=0.65) for precast
-   (`\phi`{=tex}\_c=0.70) for cast-in-place
-   (`\phi`{=tex}\_s=0.85)

**Restriction:** These are source-methodology values, not Mabhas 9
rules.

------------------------------------------------------------------------

## BG-MOST-5-53

**Equation:** (5-53)\
**PDF page:** 218 \| **Printed page:** 207\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ ho_b=lpha_1eta_1 rac{`\phi`{=tex}\_c}{`\phi`{=tex}\_s}
rac{f'\_c}{f_y} rac{700}{700+f_y} \]

**Context:** Balanced reinforcement ratio. The supplied source
verification describes (ho\<ho_b) as tension-controlled and (ho\>ho_b)
as compression-controlled.

------------------------------------------------------------------------

## BG-MOST-5-54

**Equation:** (5-54)\
**PDF page:** 219 \| **Printed page:** 208\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ a=rac{A_s`\phi`{=tex}\_s f_y}{lpha_1`\phi`{=tex}\_c f'\_c b} \]

**Context:** Stress-block depth for the source's tension-controlled
path.

------------------------------------------------------------------------

## BG-MOST-5-55

**Equation:** (5-55)\
**PDF page:** 219 \| **Printed page:** 208\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ M_r=Tz=A_s`\phi`{=tex}\_s f_y`\left`{=tex}(d-rac a2ight) \]

**Context:** Resisting moment for the source's tension-controlled path.

------------------------------------------------------------------------

## BG-MOST-5-56

**Equation:** (5-56)\
**PDF page:** 219 \| **Printed page:** 208\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ M_r=ho`\phi`{=tex}\_s f_ybd\^2 `\left`{=tex}(1-rac{ho`\phi`{=tex}\_s
f_y}{2lpha_1`\phi`{=tex}\_cf'\_c}ight) \]

**Context:** Alternative form of Eq. (5-55) using reinforcement ratio.

------------------------------------------------------------------------

## BG-MOST-5-57

**Equation:** (5-57)\
**PDF page:** 219 \| **Printed page:** 208\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ a\^2+ rac{700`\phi`{=tex}\_sho}{lpha_1`\phi`{=tex}\_cf'\_c}d,a
-rac{700`\phi`{=tex}\_sho}{lpha_1`\phi`{=tex}\_cf'\_c}eta_1d\^2=0 \]

**Context:** Quadratic formulation for the source's
over-reinforced/compression-controlled path.

------------------------------------------------------------------------

## BG-MOST-5-58

**Equation:** (5-58)\
**PDF page:** 220 \| **Printed page:** 209\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ lpha=rac{700`\phi`{=tex}\_sho d}{lpha_1`\phi`{=tex}\_cf'\_c} \]

**Context:** Temporary variable used to solve Eq. (5-57).

------------------------------------------------------------------------

## BG-MOST-5-59

**Equation:** (5-59)\
**PDF page:** 220 \| **Printed page:** 209\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ a=rac12`\left`{=tex}(`\sqrt{lpha^2+4eta_1dlpha}`{=tex}-lphaight) \]

**Context:** Positive solution of the quadratic in Eq. (5-57).

------------------------------------------------------------------------

## BG-MOST-5-60

**Equation:** (5-60)\
**PDF page:** 220 \| **Printed page:** 209\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ M_r=lpha_1`\phi`{=tex}\_cf'\_c ab`\left`{=tex}(d-rac a2ight) \]

**Context:** Resisting moment for the source's
over-reinforced/compression-controlled path.

------------------------------------------------------------------------

## BG-MOST-5-61

**Equation:** (5-61)\
**PDF page:** 220 \| **Printed page:** 209\
**Status:** `VERIFIED_SOURCE` \| **Category:** `DESIGN_CHECK`

\[ M_f`\le `{=tex}M_r \]

**Context:** Source limit-state flexural resistance check.

**Restriction:** The final Iranian-code resistance framework must come
from Mabhas 9.

------------------------------------------------------------------------

## BG-MOST-5-62

**Equation:** (5-62)\
**PDF page:** 220 \| **Printed page:** 209\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY`

\[ M_f=1.25M_D+1.5M_L`\ge`{=tex}1.4M_D \]

**Restriction:** Record as source methodology only. Do not hard-code as
an Iranian load combination.

------------------------------------------------------------------------

## BG-MOST-CSA-RHO-001

**Equation:** Example 5-9 worked-solution form (CSA limit-states form), derived from Eq. (5-54) and Eq. (5-55)\
**PDF page:** 224 (Eq. (5-54)/(5-55): 219) \| **Printed page:** 213 (Eq. (5-54)/(5-55): 208)\
**Status:** `VERIFIED_SOURCE` \| **Category:** `CSA_LSD_METHODOLOGY` \| **Jurisdiction:** `MOSTOFINEJAD_METHODOLOGY_ONLY` (not Mabhas 9)

\[ m_f = \frac{\phi_f f_y}{\alpha_1 \phi_c f'_c}, \quad R_f = \frac{M_f}{b d^2}, \quad \rho = \frac{1}{m_f}\left(1-\sqrt{1-\frac{2 m_f R_f}{\phi_f f_y}}\right), \quad A_s = \rho b d \]

Where:

-   `b` = section width (mm)
-   `d` = effective depth (mm)
-   `M_f` = factored moment in the source's limit-states notation (N·mm; source labels it `M_f`, not `M_u`)
-   `f'_c` = concrete compressive strength (MPa)
-   `f_y` = steel yield strength (MPa)
-   `\phi_f` (solver argument `phi_s`), `\phi_c` = steel and concrete material
    reduction factors (dimensionless, in (0, 1)); the source prints `\phi_f` for
    the steel factor
-   `\alpha_1` = equivalent stress-block coefficient (dimensionless; from `BG-MOST-5-49`; Example 5-9 uses 0.798)
-   `m_f`, discriminant, `\rho` dimensionless; `R_f` MPa; `A_s` mm²

**Context / Book numeric comparison (Example 5-9, printed p. 213):**
Inputs b = 400 mm, h = 500 mm, d = 500 − 65 = 435 mm, M_f = 240 kN·m,
f'c = 35 MPa, f_y = 400 MPa, phi_f = 0.85 (solver `phi_s`), phi_c = 0.65,
alpha_1 = 0.798. The book displays m_f = 18.73, R_f = 3.17 MPa, rho = 0.0103 (rounded),
A_s = 1792 mm², selection 3Φ28 = 1847 mm². Full-precision implementation:
m_f = 18.728139, R_f = 3.170828 MPa, discriminant = 0.650684,
rho = 0.010324043, A_s = 1796.3835 mm². The book's A_s = 1792 mm² comes from
its displayed four-significant-figure rho = 0.0103 (0.0103 × 400 × 435 =
1792.2 mm²); the full-precision result differs by ≈ 0.24 % (rounding, not an
error). Negative discriminant / beyond the single-reinforcement limit returns
`INVALID_INPUT` (`SECTION_OVERSTRESSED_FOR_SINGLE_REINFORCEMENT`) without
clamping or substitution.

**Source evidence (visually inspected 2026-12-19):** supplied images
`references/mostofinejad/مثال ها/فصل 5/5-9.png` and `5-9 ب.png` (outside the
repo working tree; not part of the release manifest); the formula and displayed
numbers above were read directly from those images.

**Restriction / jurisdiction:** Isolated Mostofinejad reference methodology
only. NOT a Mabhas 9 requirement and never executable under
`MABHAS_9_COMPLIANCE` (gatekeeper returns `JURISDICTION_BLOCKED`); executable
only in `MOSTOFINEJAD_METHODOLOGY_ONLY` via
`beamgenius.reference.mostofinejad_ch5.solve_mostofinejad_cs_form_rho`.
Intentionally excludes rho_min, rho_max / Eq. (5-53) (remains blocked), bar
selection, and depth-selection policy. Dependencies: `BG-MOST-5-49`,
`BG-MOST-5-54`, `BG-MOST-5-55`. Regression:
`tests/test_reference_mostofinejad_examples.py::TestMostofinejadExample5_9`,
`tests/test_registry_and_gatekeeper.py`.

------------------------------------------------------------------------

# Unresolved Equations

## Equation (5-44)

**Verified:** printed p. 198 / PDF p. 209\
**Status:** `VERIFIED_SOURCE` (promoted 2026-10-18; `execution_allowed=False`)

Eq. (5-44) is no longer unresolved: the equation is visible on the rendered
page and is recorded under `BG-MOST-5-44` above. It stays non-executable as
closed ACI-form reference methodology.

## Equation (5-45)

**Verified:** printed p. 199 / PDF p. 210 (footer numeral `۱۹۹`)\
**Status:** `VERIFIED_SOURCE` (promoted 2026-10-18; `execution_allowed=False`)

Eq. (5-45) is no longer unresolved: the equation is visible on the rendered
page and is recorded under `BG-MOST-5-45` above. It stays non-executable as
source reference methodology. Full audit:
`docs/MOSTOFINEJAD_EQ_5_45_SOURCE_VERIFICATION.md`.

> Both Chapter-5 Mostofinejad equations previously listed here — (5-44) and
> (5-45) — are now source-verified and recorded above. No Chapter-5 Mostofinejad
> equation remains unresolved; all remain `execution_allowed=False`.
>
> Exception (2026-12-19): `BG-MOST-CSA-RHO-001` is the worked-solution form
> of Example 5-9 (derived from Eq. (5-54)/(5-55)), registered separately above
> as `VERIFIED_SOURCE` / `CSA_LSD_METHODOLOGY` with `execution_allowed=True`
> only under `MOSTOFINEJAD_METHODOLOGY_ONLY`; it is `JURISDICTION_BLOCKED`
> under `MABHAS_9_COMPLIANCE`. Every numbered Chapter-5 Mostofinejad equation
> remains `execution_allowed=False`.

------------------------------------------------------------------------

# Registry Classification

  ------------------------------------------------------------------------
  ID                                 Eq. Category         BeamGenius use
  ---------------- --------------------- ---------------- ----------------
  BG-MOST-5-44                      5-44 Methodology      Source formula

  BG-MOST-5-45                      5-45 Methodology      Source formula

  BG-MOST-5-46                      5-46 Methodology      Source formula

  BG-MOST-5-47                      5-47 Methodology      Source formula

  BG-MOST-5-48A                   5-48-a Practical        Initial
                                         estimation       dimensioning
                                                          heuristic

  BG-MOST-5-48B                   5-48-b Practical        Initial
                                         estimation       dimensioning
                                                          heuristic

  BG-MOST-5-49                      5-49 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-50                      5-50 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-51                      5-51 CSA LSD          Review required

  BG-MOST-5-52                      5-52 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-53                      5-53 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-54                      5-54 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-55                      5-55 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-56                      5-56 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-57                      5-57 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-58                      5-58 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-59                      5-59 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-60                      5-60 CSA LSD          Separate
                                                          methodology only

  BG-MOST-5-61                      5-61 Design check     Methodology only

  BG-MOST-5-62                      5-62 CSA LSD          Not as Iranian
                                                          load combination
  ------------------------------------------------------------------------

**Registration note (2026-12-19):** `BG-MOST-CSA-RHO-001` (Example 5-9
CSA-form worked-solution form, derived from Eq. (5-54)/(5-55)) is additionally
registered in `CSA_LSD_METHODOLOGY` as an isolated reference rule: executable
only in `MOSTOFINEJAD_METHODOLOGY_ONLY` and `JURISDICTION_BLOCKED` under
`MABHAS_9_COMPLIANCE`. It is not a Mabhas 9 rule and is not a separately
numbered equation, so it is recorded above rather than as another numbered
Eq. row.

------------------------------------------------------------------------

# Validation References

## Example 5-5

**PDF pages:** 212--213 \| **Printed:** 201--202

-   (b=400) mm
-   (h=500) mm
-   (M_u=240) kN·m
-   (f'\_c=35) MPa
-   (f_y=400) MPa
-   single reinforcement layer
-   source estimate (d=435) mm
-   reported (A_spprox1636) mm²
-   reported selection: (2`\Phi25`{=tex}+1`\Phi30`{=tex}pprox1689) mm²
-   reported alternative: (3`\Phi28`{=tex}pprox1847) mm²

Use as a regression/reference case for the Mostofinejad flexural
methodology.

## Example 5-6

**PDF pages:** 213--216 \| **Printed:** 202--205

-   (l=6.0) m
-   (DL=40) kN/m excluding self-weight
-   (LL=22) kN/m
-   (f'\_c=28) MPa
-   (f_y=350) MPa
-   refined (q_g=5.04) kN/m
-   refined (q_u=89.25) kN/m
-   refined (M\_{max}=401.6) kN·m
-   refined (A_s=2659) mm²
-   reported selection: (4`\Phi30`{=tex}=2827) mm²

Alternative case:

-   (b=300) mm
-   (h=550) mm
-   (d=485) mm
-   (A_spprox3056) mm²
-   (4`\Phi32`{=tex}=3217) mm²: reported spacing failure
-   (3`\Phi36`{=tex}=3054) mm²: reported spacing acceptance

Use as a regression/reference case for iterative section sizing and
reinforcement selection.

**Visual inspection of the printed pages: performed 2026-10-21.** The four
retained page images (`docs/source_evidence/mostofinejad/example_5_6/`) were
inspected directly; the printed folios 203, 204 and 205 were read from the
pages and every value listed above was confirmed against them. The
transcription was formally reviewed and is unchanged. The production
As-required path is now validated against the printed calculation sequence
(`R_n`, `m`, `rho`, `A_s`) and against the forward capacity rule; see
`docs/MOSTOFINEJAD_EXAMPLE_5_6_SOURCE_VERIFICATION.md` and
`tests/test_mabhas9_as_required_source_validation.py`.

## Example 5-9

**PDF page:** 224 \| **Printed page:** 213 (derived from Eq. (5-54)/(5-55):
PDF 219 / printed 208)

-   b = 400 mm, h = 500 mm, d = 500 − 65 = 435 mm
-   M_f = 240 kN·m (source labels the moment M_f)
-   f'c = 35 MPa, f_y = 400 MPa
-   phi_f = 0.85 (solver argument `phi_s`), phi_c = 0.65, alpha_1 = 0.798
-   book displayed: m_f = 18.73, R_f = 3.17 MPa, rho = 0.0103 (rounded),
    A_s = 1792 mm², selection 3Φ28 = 1847 mm²
-   full-precision solver: m_f = 18.728139, R_f = 3.170828 MPa,
    discriminant = 0.650684, rho = 0.010324043, A_s = 1796.3835 mm²

Registered as `BG-MOST-CSA-RHO-001` (reference methodology only; see above).
Regression: `tests/test_reference_mostofinejad_examples.py::TestMostofinejadExample5_9`.

------------------------------------------------------------------------

# Explicit Non-Implementation List

Do not treat the following as finalized Iranian BeamGenius rules from
this registry alone:

1.  Equations (5-44) and (5-45) — both now source-verified `VERIFIED_SOURCE`, but
    deliberately kept `execution_allowed=False` as closed reference methodology
    (ACI/`0.85` stress-block form and tensile-control limit ratio respectively)
2.  CSA A23.3-specific parameters in Equations (5-49)--(5-60)
    (Exception, 2026-12-19: `BG-MOST-CSA-RHO-001` is registered as an isolated
    CSA-form worked-solution reference solver, executable only under
    `MOSTOFINEJAD_METHODOLOGY_ONLY`, never under `MABHAS_9_COMPLIANCE`, and
    is never an Iranian code rule.)
3.  Source-specific (`\phi`{=tex}) factors
4.  Equation (5-62) load combination
5.  Source-specific reinforcement limits
6.  Source-specific cover/detailing requirements
7.  Practical heuristics as mandatory constraints
8.  Chapter 7 shear equations (7-21-a through 7-36) as Iranian design
    rules — their source pages are now visually verified and they are
    recorded below as `VERIFIED_SOURCE`, but they remain methodology-only,
    unreconciled with Mabhas 9, and non-executable in every mode

------------------------------------------------------------------------

# Chapter 7 Shear Methodology Equations (Source-Verified, Not Executable)

The Mostofinejad Vol. 1 Chapter 7 equations **(7-21-a) through (7-36)** were
visually verified on 2026-10-18 against the supplied source page images
(printed folios 347–358; full audit and image evidence in
`docs/MOSTOFINEJAD_CH7_SHEAR_SOURCE_VERIFICATION.md` and
`phase2i-source-shear/`). All are now `VERIFIED_SOURCE` / `METHODOLOGY`.

They are **not** executable in any mode and **must never** be copied into
`src/beamgenius/engine/shear_mabhas9.py`. Verification of a Mostofinejad
equation is not Iranian-code acceptance. Under `MABHAS_9_COMPLIANCE`
Mabhas 9 governs; the Chapter 7 concrete-capacity equations belong to an
older ACI generation and **differ** from the Mabhas 9 (1399)
`ρ_w^(1/3)` formulation (see the "Mabhas 9 relationship" column). No rule
catalog entry is created for any of them.

Both page numbers below were read from the page footers
(Mostofinejad offset: `printed = (1-based PDF) − 11`).

| Registry ID | Source Equation | Printed page | PDF page | Symbolic form | Mabhas 9 relationship | Status |
| :--- | :--- | :-- | :-- | :--- | :--- | :--- |
| `BG-MOST-7-21A` | (7-21-a) | 349 | 360 | `V_c = (0.16 λ √f'_c + 17 ρ_w (V_u d / M_u)) b_w d` | differs from Eq. (9-8-12-ب); no `V_u d/M_u` term in Mabhas 9 | `VERIFIED_SOURCE` |
| `BG-MOST-7-21B` | (7-21-b) | 349 | 360 | `V_c = (0.16 λ √f'_c + 17 ρ_w) b_w d` | differs from Eq. (9-8-12-ب) | `VERIFIED_SOURCE` |
| `BG-MOST-7-21C` | (7-21-c) | 349 | 360 | `V_c = 0.29 √f'_c b_w d` (λ omitted on page) | differs from upper bound `0.42 λ √f'_c b_w d` | `VERIFIED_SOURCE` |
| `BG-MOST-7-22` | (7-22) | 350 | 361 | `V_c = 0.17 (1 + N_u / (14 A_g)) λ √f'_c b_w d` | differs; Mabhas 9 uses `N_u/(6 A_g)`, capped `0.05 f'_c` | `VERIFIED_SOURCE` |
| `BG-MOST-7-23` | (7-23) | 350 | 361 | `V_c = (0.16 λ √f'_c + 17 ρ_w (V_u d / M_m)) b_w d` | no Mabhas 9 counterpart | `VERIFIED_SOURCE` |
| `BG-MOST-7-24` | (7-24) | 350 | 361 | `V_c = 0.29 λ √f'_c b_w d √(1 + 0.29 N_u / A_g)` | no Mabhas 9 counterpart | `VERIFIED_SOURCE` |
| `BG-MOST-7-25` | (7-25) | 350 | 361 | `M_m = M_u − N_u (4h − d)/8` | no Mabhas 9 counterpart | `VERIFIED_SOURCE` |
| `BG-MOST-7-26` | (7-26) | 350 | 361 | `V_c = 0.17 (1 + N_u / (3.5 A_g)) λ √f'_c b_w d ≥ 0` | differs; tension handled via sign of `N_u/(6 A_g)` | `VERIFIED_SOURCE` |
| `BG-MOST-7-27` | (7-27) | 351 | 362 | `V_u ≤ φ V_c`; `φ = 0.75` (0.85 pre-2002) | matches Table 9-7-2 row 2 (`φ = 0.75`) | `VERIFIED_SOURCE` |
| `BG-MOST-7-28` | (7-28) | 353 | 364 | `V_n = V_ay + V_d + V_cz + V_s` | reduces to Eq. (9-8-8) | `VERIFIED_SOURCE` |
| `BG-MOST-7-29` | (7-29) | 355 | 366 | `V_n = V_c + V_s` | matches Eq. (9-8-8) | `VERIFIED_SOURCE` |
| `BG-MOST-7-30` | (7-30) | 355 | 366 | `V_s = A_v f_yt d / s` | matches Eq. (9-8-16) | `VERIFIED_SOURCE` |
| `BG-MOST-7-31` | (7-31) | 356 | 367 | `F = A_v f_yt [(d/s)(1 + cot α)]` | intermediate force; no separate Mabhas 9 equation | `VERIFIED_SOURCE` |
| `BG-MOST-7-32` | (7-32) | 356 | 367 | `V_s = (A_v f_yt d / s)(sin α + cos α)` | matches Eq. (9-8-17) | `VERIFIED_SOURCE` |
| `BG-MOST-7-33` | (7-33) | 357 | 368 | `V_s = A_v f_y sin α ≤ ¼ √f'_c b_w d` | partial; bent-bar branch remains UNVERIFIED in engine | `VERIFIED_SOURCE` |
| `BG-MOST-7-34` | (7-34) | 357 | 368 | `V_s = (A_v f_yt d / s) sin β` | partial; not an executed engine branch | `VERIFIED_SOURCE` |
| `BG-MOST-7-35` | (7-35) | 357 | 368 | `φ V_n = φ (V_c + V_s) ≥ V_u` | matches Eq. (9-8-1-ب) | `VERIFIED_SOURCE` |
| `BG-MOST-7-36` | (7-36) | 357 | 368 | `(A_v / s)_req = (V_u / φ − V_c) / (f_yt d)` | matches Eq. (9-8-15) | `VERIFIED_SOURCE` |

**Mabhas 9 governing rules for shear** (already `VERIFIED` and executable,
independent of the Chapter 7 methodology): `BG-SHEAR-PHI-001`,
`BG-SHEAR-VC-001`, `BG-SHEAR-VS-001`, `BG-SHEAR-VS-MAX-001`,
`BG-SHEAR-MIN-001`, `BG-SHEAR-SPACING-001` (see
`docs/VERIFIED_RULES.md`).

------------------------------------------------------------------------

# Integration Architecture

``` text
Mostofinejad Formula Registry
          ↓
Methodology Layer
          ↓
Engineering Calculation Engine
          ↓
Mabhas 9 Code Constraints
          ↓
Constructability / Detailing
          ↓
Feasible Design
```

A formula becomes an executable Iranian design rule only after the
required Mabhas 9 reconciliation and verification record has been
completed.
