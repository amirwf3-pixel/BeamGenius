# BeamGenius — CLI `--top-bar-placement` parsing correction (2026-12-16)

**Date:** 2026-12-16
**Branch:** `arena/b9cd291a-beamgenius` · **HEAD:** `ec4d1c4` (unchanged — no commit made)
**Status:** Owner-authorized, narrowly scoped post-freeze V1 correction
**Authorization:** The project owner authorized the correction of `--top-bar-placement false`
handling in `src/beamgenius/cli.py`. This decision is recorded as of 2026-12-16 and closes
governance gap **G2** of the final integrated V1 release-readiness audit of 2026-12-16
(the correction had been applied to the working tree without an in-repo authorization record).

---

## 1. Decision

Retain the existing `--top-bar-placement` parsing correction in `src/beamgenius/cli.py`
without further source changes. The correction is approved strictly because the previous
code did not honor the value the user supplied on the command line.

This is a separately authorized post-freeze V1 correction. It does **not** retroactively
alter the historical 2026-11-27 freeze record, the 2026-11-27 finalization-policy
authorization, or the 2026-12-16 bounded-search reporting authorization. `docs/V1_FROZEN.md`
§10 is updated by dated addendum only; its historical text is preserved.

**Scope: CLI input parsing only.** No engineering formula, rule, registry entry, engine
module, or `design_orchestration` code path was touched by this correction.

## 2. Root cause

`--top-bar-placement` is declared as a string-valued argparse option, not a Boolean flag
(`src/beamgenius/cli.py`, lines 104–105):

```python
parser.add_argument("--top-bar-placement", choices=["true", "false"],
                    help="Top reinforcement placement condition (true/false)")
```

The frozen (2026-11-27) mapping in `main()` tested the parsed value for Python truthiness:

```python
# Add top bar placement
if args.top_bar_placement:
    kwargs["top_bar_placement"] = True
else:
    kwargs["top_bar_placement"] = False
```

In Python the string `"false"` is **truthy** — only `None`/empty values are falsy. Passing
`--top-bar-placement false` therefore reached the engine as `top_bar_placement=True`.

Observable consequence (documented CLI fixture, `400 × 500`, `d = 435`, `fc' = 35`,
`fy = 400`, `Mu = 150 kN·m`, `Vu = 150 kN`, manual transverse layout):

| Supplied value | Intended | Frozen behaviour | ψt applied | `l_d` reported |
|---|---|---|---|---|
| omitted | `False` | `False` (correct — `None` is falsy) | 1.0 | 351.05088953591024 mm |
| `false` | `False` | **`True` (defect)** | 1.3 | 456.3661563966833 mm |
| `true` | `True` | `True` (correct) | 1.3 | 456.3661563966833 mm |

The `false` row shows the *true*-case values because the non-empty string `"false"` was truthy;
it is the consequence of the frozen code path applied to the separately verified `true` case,
not a separately re-measured pre-fix run.

The defect was an **input-fidelity** failure in the CLI boundary, not a calculation error:
the verified Clause 9-21-3 top-bar factor itself (ψt = 1.3 for bars placed such that more
than 300 mm of fresh concrete lies beneath them, 1.0 otherwise) and the development-length
computation were applied correctly to whatever Boolean they received. Because the inflated
`l_d` is the *more demanding* comparison, the failure mode was a spurious/over-conservative
anchorage result for users who explicitly requested the non-top-bar case — never an
unsafe under-estimate.

## 3. Exact fix retained

Only the following lines are covered by this decision (`src/beamgenius/cli.py`,
lines 187–191):

```python
# Add top bar placement. argparse supplies the strings "true"/"false" (or
# None when omitted); compare explicitly so "false" is not truthy.
kwargs["top_bar_placement"] = args.top_bar_placement == "true"
```

The explicit comparison against the literal `"true"` means:

* omitted → `None == "true"` → `False`
* `false` → `False`
* `true` → `True`

No other argparse option, validation branch, exit-code rule, or report field was changed.
Unknown values remain rejected by `choices=["true", "false"]` (argparse exits `2` with
`invalid choice`) — unchanged behavior, re-verified empirically in the 2026-12-16 audit. The
argparse exit-2 contract itself is test-pinned by
`tests/test_acceptance_matrix.py::TestS6InvalidInput` (negative `--bw`); there is no dedicated
test for an invalid `--top-bar-placement` value.

## 4. Verified cases

| # | Invocation | `normalized_inputs.top_bar_placement` | ψt | `l_d` (mm) | Exit |
|---|---|---|---|---|---|
| 1 | flag omitted | `False` | 1.0 | 351.05088953591024 | 0 |
| 2 | `--top-bar-placement false` | `False` | 1.0 | 351.05088953591024 | 0 |
| 3 | `--top-bar-placement true` | `True` | 1.3 | 456.3661563966833 | 0 |
| 4 | `--top-bar-placement yes` | n/a — argparse rejects | n/a | n/a | 2 |

Cases 1–3 were re-verified empirically during the 2026-12-16 final integrated audit; case 4
was verified in the same session's CLI probing.

## 5. Regression evidence

* `tests/test_cli_bgdesign.py::TestCliTopBarPlacementBooleanParsing` — **3 focused tests**:
  * `test_omitted_flag_defaults_to_false` (line 309)
  * `test_explicit_false_parses_as_false` (line 318)
  * `test_explicit_true_parses_as_true` (line 327)
  Each asserts `normalized_inputs.top_bar_placement` is the exact expected Boolean, the
  `psi_t` intermediate value in every development-length step, and `ld_final_mm` /
  `final_result` for the recommended candidate.
* Final integrated audit (2026-12-16) full-suite results with the fix present:
  `python -m pytest tests -q -p no:cacheprovider` → **2065 passed, 0 failed, 0 warnings**,
  exit 0; `python -m pytest tests_web -q` → **25 passed**, exit 0;
  `mypy --strict src` → **Success**, 32 source files, exit 0.
* Frozen evidence comparison under the exact frozen argument set: 4,536 shared report
  leaves, **zero numeric differences**; the only changes were reporting text plus the schema
  version. No engineering value moved as a result of this correction.

## 6. Engineering impact

* **Corrected:** the ψt branch selection and therefore the reported development length for
  runs that explicitly supply `--top-bar-placement false`, plus the `top_bar_placement`
  value echoed in `development_length_steps[*].normalized_inputs`.
* **Unchanged:** every engineering formula, registry rule, jurisdiction gate, enumeration,
  ranking rule, selection rule, finalization rule, and diagnostic. `src/beamgenius/engine/**`
  was not touched by this correction.
* The correction does not change the CLI exit-code contract (exit `0` only when
  `overall_status == "PASS"` **and** `is_finalizable == True`).
* Nothing in this record establishes construction readiness:
  `constructability_verified` remains permanently `False` and `construction_readiness`
  remains `NOT_ESTABLISHED`.

## 7. Status

This record authorizes retaining one narrowly scoped post-freeze V1 CLI-parsing correction.
It does not reopen V1 feature development, does not authorize any other post-freeze change,
and does not assert production readiness or construction verification. Related handover
limitations, including the non-finite JSON web-API robustness issue, are recorded in
`docs/V1_HANDOVER_KNOWN_LIMITATIONS_2026-12-16.md`.
