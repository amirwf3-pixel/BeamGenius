# Clarification search — Mabhas 9 Clause 9-11-6-3-3 (printed inequalities)

**Date recorded:** 2026-10-19
**Record type:** authority/clarification search result. This is **not** a rule
promotion, **not** an interpretation, and **not** an engineering decision. No
registry status, `execution_allowed` flag, or calculation changes as a result of
this record — the clause remains non-executable.

---

## 1. The ambiguity under investigation

Mabhas 9 (1399, fifth edition, `references/mabhas9/source/Mabhas9-v5.0-1399-ATNasr.ir.pdf`),
Clause **9-11-6-3-3**, PDF p. 225 / printed folio 205, notation on PDF p. 226 /
printed folio 206. The clause preamble requires positive flexural bar diameters
such that their development length satisfies items **(الف)** and **(ب)**:

| Item | Printed relation | Printed condition |
|---|---|---|
| (الف) | `l_d <= (1.3 M_n / V_u + l_a)` | bar ends confined by the compressive reaction at the support |
| (ب) | `l_d >= (M_n / V_u + l_a)` | bar ends not so confined |

The two required items therefore bound `l_d` from **opposite** directions, while
the preamble requires both. Two readings are possible:

1. a single **upper bound** with a 1.3 relaxation for bars confined by the
   compressive reaction (item (الف) as the relaxed form of item (ب)); or
2. a genuine **two-sided interval** formed by the two printed inequalities.

Nothing in the clause as printed selects between them.

Evidence crops (visually confirmed, 430 dpi):

- `docs/source_evidence/mabhas9/termination/visual_2026-10-19/p225_clause_9-11-6-3-3_items.png`
- `docs/source_evidence/mabhas9/termination/visual_2026-10-19/p226_clause_9-11-6-3-3_la_definition.png`
- full-page renders: `verification/page_224_226_verified/p225_4x_full.png`, `p226_4x_full.png`

The glyph directions were checked at high zoom: the `≤` of item (الف) and the
`≥` of item (ب) are distinct and are not a rendering or OCR artefact. Persian
mathematical relations retain their glyph direction in this source, so the
difference is in the printed page.

---

## 2. Sources searched

### 2.1 Local record (searched first, 2026-10-19)

| Searched | Result |
|---|---|
| `references/mabhas9/` (all files) | Only `Mabhas9-v5.0-1399-ATNasr.ir.pdf` (the source itself) and `BeamGenius-H13-Mabhas9-9-4-8-evidence.pdf` (Clause 9-4-8 evidence, unrelated). **No errata/corrigenda document exists in the local record.** |
| Whole-workspace search for `اصلاحیه` / `errata` / `corrigenda` | Only **PDF page-offset** corrigenda (pagination offsets +20 / +21 used for printed-folio mapping). **No clause-content errata.** |
| `docs/source_evidence/mabhas9/**` | `SYMBOL_L_A_VERIFIED.md` (2026-10-17) records the `l_a` symbol definition and already lists the item (ب) operator direction as **UNRESOLVED** and not adjudicable from the local record. `termination/HUMAN_REVIEW_CHECKLIST.md` is OCR-derived review metadata; it adds no authoritative content. |
| `docs/VERIFIED_RULES.md`, `docs/DESIGN_RULES.md`, `docs/PHASE2_SOURCE_VERIFICATION_MATRIX.md` | No entry for 9-11-6-3-3; the clause appears only as a `VERIFY_PENDING` gap. |
| `references/mostofinejad/` | Methodology/worked examples only. **Not** an authority for a Mabhas 9 clause and carries no erratum. |

### 2.2 External sources (attempted 2026-10-19)

Web search and direct retrieval of the issuing authority's site were attempted
and **could not be completed in this environment** (search cancelled; HTTP
retrieval timed out). No external document was read, so nothing external is
asserted here — in particular this record does **not** claim that no official
errata exists.

---

## 3. Outcome

**No authoritative clarification was found.** Status: **UNRESOLVED**.

- The printed fifth edition remains internally inconsistent for this clause.
- No interpretation was selected. Neither reading 1 nor reading 2 may be
  implemented on the basis of plausibility, foreign-code wording, OCR, or
  majority repetition.
- Clause 9-11-6-3-3 stays non-executable; `BG-BENT-ANCHOR-PENDING` remains
  `VERIFY_PENDING` with `execution_allowed=False`; `anchorage_verified` stays
  `None`.

The machine-readable record is
`beamgenius.engine.anchorage_mabhas9` (`AnchorageCase.AT_POINT_OF_INFLECTION`,
`AnchorageBlockerKind.CLAUSE_UNRESOLVED_IN_PRINT`).

## 4. What would resolve it

Any **one** of the following, recorded with a verifiable citation:

1. An official errata/corrigenda sheet for Mabhas 9 (1399, fifth edition)
   restating Clause 9-11-6-3-3 items (الف)/(ب), issued by the Office of National
   Building Regulations (دفتر مقررات ملی ساختمان), Ministry of Roads and Urban
   Development.
2. An authoritative written interpretation of the clause from the same issuing
   authority.
3. A corrected printing of the fifth edition in which the two items are stated
   consistently.

A secondary commentary or a foreign-code clause is **not** sufficient to change
the registry status; it could at most be recorded as commentary.

---

## 5. Addendum 2026-10-23 — RESOLVED by condition 1

**This section is an addendum; §§1–4 above are the 2026-10-19 record and are
left unchanged as historical evidence.**

Condition 1 of §4 is now satisfied. The official errata sheet was retrieved and
retained on 2026-10-19 (recorded in `errata_2026-10-19/`, but not cross-
referenced from this document at the time):

- document: «غلط نامه ویرایش پنجم (1399) مبحث نهم», دفتر مقررات ملی و کنترل
  ساختمان, date 99/12/26 (2021-03-16), 5 pages, SHA-256
  `2896f997582c3a0e25954b6baa2314ee020c285628dfb4ba352084d4abde46e0`;
- **item 20** (page 205 / clause 9-11-6-3-3): «متن اصلی» =
  `l_d ≥ (M_n/V_u + l_a)`, «اصلاحیه» = `l_d ≤ (M_n/V_u + l_a)`;
- read from the rendered page image
  `errata_p2_item20_page205_600dpi.png` (OCR used for navigation only), and
  confirmed against the column headers on `errata_p2_full_300dpi.png`.

**Consequence.** Item (ب) is an upper bound, like item (الف). A two-sided
interval (reading 2 of §1) is therefore impossible, and each item is
conditioned on a mutually exclusive state (confined / not confined), so the two
items are alternatives. Reading 1 of §1 is the only reading consistent with the
corrected text, and it does not rest on plausibility or on a foreign code: it is
what the issuing authority's own errata produces.

Clause 9-11-6-3-3's **support branch** is therefore promoted to `VERIFIED` and
implemented as `BG-ANCH-SUPPORT-001`; the datum and its derivation are recorded
in `docs/VERIFIED_RULES.md`. The **point-of-inflection branch** remains
unimplemented for a different reason — the model carries no input that locates
the point of inflection — and that gap is recorded in the same entry.

This addendum changes no dated statement above; it records that the resolution
condition the 2026-10-19 record itself named has been met.
