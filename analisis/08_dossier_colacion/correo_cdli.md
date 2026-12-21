# Borrador de correo para la curaduría del CDLI

**Para:** `cdli@ames.ox.ac.uk` (CC: `cdli-support@ames.ox.ac.uk`)  
**Asunto:** Collation & curation note for three proto-cuneiform tablets (P006429 / Kish, P387744, P006250)  
**Adjunto sugerido:** `analisis/08_dossier_colacion/dossier.md` (o enlace al repositorio / `docs/articulo.html`)

---

Dear CDLI Editorial and Curation Team,

In the course of a systematic computational arithmetic audit of the 6,642 proto-cuneiform administrative tablets from Uruk V–III in the CDLI (snapshot of 2026-12-09), three specific cases surfaced that appear to warrant expert collation or curatorial review. All three are offered strictly as working notes rather than confirmed corrections.

**Please note that the "blind readings" mentioned below were made by AI vision models (Claude, by Anthropic), not by people.** No Assyriologist has examined these photographs for us. In a controlled test, the same kind of model matched the CDLI transliteration on only about 80% of numeral tokens, below the 90% we had required in advance, so these readings are a reason to look, not evidence of an error:

1. **P006429 (CUSAS 31, 005) vs. P005476 (MSVO 4, 74 — the Kish tablet):**  
   An exhaustive pairwise similarity scan across all 22M tablet pairs ranked P005476 and P006429 #2 overall (sign cosine 0.974). The ATF obverse of P006429 (private collection "Anonymous", uncertain provenance "Umma") reproduces the complete obverse of the well-known Kish tablet published by Langdon (1924) sign for sign—including rare signs (`|ZATU651xEN~a|`, `ZATU697~a?`) and identical numerals in every case (differing only in the within-case order of two signs in col. 2, l. 2, plus editorial damage/restoration marks). Visually, however, the CDLI photographs show two distinct physical objects (polished surface vs. cracked light clay, obverse only, coarser incisions). We have not found a published note linking the two pieces; given the private-collection provenance, we wanted to flag the pair for curatorial assessment (possible modern replica, ancient copy, or cataloguing/data issue).
   - https://cdli.earth/artifacts/5476
   - https://cdli.earth/artifacts/6429

2. **P387744 (CUSAS 31, 111) — candidate transliteration erratum:**  
   In ŠE capacity notation (`N01=1, N14=6, N45=60, N34=180`), the obverse sums to 287 while the reverse total (`1(N34) 7(N14) 5(N01)`) is 227 (`Δ = −60`, i.e., exactly `1(N45)`). Three pairs of AI readers (all Claude models, so their errors may be correlated; they were not told the arithmetic) consistently read `1(N45)` in `obv. 2` where the current ATF has `2(N45) 4(N14)`. With `1(N45)`, the account balances exactly (`129 + 84 + 14 = 227`). We note that small `N01` impressions in `obv. 1` and `obv. 3` were less certain on the web photograph, so collation on high-resolution imagery or RTI would resolve both `obv. 2` and the `N01` counts.
   - https://cdli.earth/artifacts/387744

3. **P006250 (MS 2964) — unresolved `Δ = +2` discrepancy (RTI check):**  
   In sexagesimal system S (`N48=600, N45=3600`), the obverse totals 11,738 against `3(N45) 1(N48) 5(N34) 4(N14) = 11,740` on the reverse (`Δ = +2`). Single-sign closure requires `+2(N01)` either in `obv. 1.3` (`6(N01) → 8(N01)`) or `obv. 2.1` (`2(N01) → 4(N01)`). Blind AI readings of the web photograph could not resolve `obv. 2.1`, whose `N01` impressions appear to wrap onto the right edge. A quick check on the CDLI RTI or high-resolution image would determine whether this is a `+2` scribal error or an edge-wrapped reading.
   - https://cdli.earth/artifacts/6250

Full details, ATF excerpts, and schematics are collected in the attached collation dossier (`dossier.md`). Thank you for maintaining the open CDLI corpus and tools that make this kind of audit possible.

Best regards,  
[Tu nombre / afiliación]  
[Enlace al repositorio / artículo web]
