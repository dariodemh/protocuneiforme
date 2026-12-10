# Clean-room P01 replica: interpretive decisions

Code: `atfparse.py` (parser), `rules.py` (spec and metrology loading), `audit_p01.py` (audit plus sensitivity runs).
Outputs: `p01_replica.csv` (auditable tablets), `p01_replica_all.csv` (every administrative tablet and the stage where it left the pipeline), `replica_resumen.json`.

## D00 How clean the room was
I read only the files I was allowed to read. However, `tablas_verificadas.json` does more than give values. It also contains **their result summaries** (`tablillas_por_subsistema`: counts such as `evaluables_A` and `cuadran_A` per subsystem) and **their positive-control P-numbers** (`controles_positivos`). My first structure dump printed these, including the first three IDs of each list (P005573, P006268, P005138, P005335, P005372, P005360, P006064, P005353, P005379, P005325, P005326, P005331, P005366, P005283, P005314, P519296, P003199, P006053, P006374). I used only the `sistemas` section, and I did not tune any rule to those IDs or counts. After my rules were fixed, I looked at the status of 6 of those IDs: P005335 and P005314 do **not** match in my run (see D14 and D16). This file should be split so that values and results are kept apart.

## Corpus and inclusion
- **D01 Administrative.** I kept tablets whose catalog `genre == 'Administrative'`: 7,197 in the catalog, 6,619 with ATF. The other reading, "genre not in exclude_genres", would also admit '', Mathematical and Account (6,643 tablets). The result is identical (sensitivity run).
- **D02 >>Q.** A tablet is excluded if any line contains `>>Q` (including `#>>Q`). Only one administrative tablet was affected.
- **D03 Surfaces.** Only `@obverse` and `@reverse` are audited. Numerals on `@bottom`, `@top`, `@left`, `@seal` and `@surface` are ignored, even though an edge could hold a total. Tablets that have only `@object`/`@surface` (bullae, sealings) are never eligible. An `@obverse` without a preceding `@tablet` (for example Uruk V P009452) is accepted.

## Parsing
- **D04 Non-quantity numerals.** Numerals inside `|...|` compounds (for example `|U4x1(N57)|`, `|1(N58).BAD~a|`) and inside `( ... )a` name groupings are part of signs or names. They are never summed and never assessed for damage.
- **D05 Quantity field.** The quantity is the **first comma field** of the line. Numerals after the comma (`2(N01) , 1(N24)`, `1(N01) , U4 2(N08)`) are treated as qualifiers (rates, names, dates) and not summed. Exceptions:
  - If the first field is a plain undamaged sign with no metrological numeral (`ZATU773~a , 1(N34) 4(N14)...`, `1(N57) , 5(N34) 2(N14)`) and the second field starts with a numeral, the second field is used.
  - Lines with no comma use the leading run of numeral-like tokens, which stops at the first ordinary sign.
  - Consequence: multiplicative accounts such as P000734 ("2 jars × 1(N39~a)", with the reverse totalling the rates) come out as discrepancies.
- **D06 Bracket state.** `[ ]` and `< >` are tracked across tokens within a line, so `[1(N14) 2(N01)]` marks both numerals. Sign modifiers (`N01@f`, `N24'`, `N08~b`, `N30A~c`) are not normalised. A sign that is not in a table blocks that system. In practice this never decided an auditable tablet.

## Exclusions from sums
- **D07 Non-metrological counts.** N57, N58, N59 and `n(LAGAB~a)` numerals are dropped from the sums. The rest of the line still counts.
- **D08 EN cluster.** N07, N07~a, N07~b, N08, N09, N11 and N12 are dropped wherever they occur. **Conflict:** the GAN2 table gives N08 = 1/4, but the global rule wins, so N08 is never summed, even under GAN2. N08 variants (`N08~b`, `~c`, `~v`) are not in the list and were not dropped.
- **D09 U4.** The rule is a bare boolean, so its meaning is ambiguous.
  - Primary reading: U4-system *calendar notations* are not summed. In the ATF these are always written as compounds or dotted forms (`|U4x1(N01)|`, `U4.1(N08)`), so D04 already removes them.
  - Alternative reading: drop every line whose sign field contains a bare `U4` (day counts). This changes the results: exact A drops from 79 to 71, and auditable A from 120 to 117.
- **D10 Systems.** The JSON merges S and B into `SB`. I split them by each sign's `subsistema` tag:
  - S = {N01, N14, N34, N48, N45, N50}
  - B = {N01, N14, N34, N51, N54, N56}

  The other P01 systems:
  - SE: the full 37-sign table, all variants together, 1:1.
  - GAN2: as in the table.
  - S′ = {N02, N15, N35}.
- **D11 Systems left out.** B* and EN are not in P01's list, so they are not used. Adding B* changes nothing.
- **D12 GAN2 gate.** The GAN2 system is used only if the tablet text (any surface) contains a numeral `n(N22...)` or the word-sign `GAN2` (inside compounds too, but not GAN2-plus-digit).

## Damage tiers
- **D13a Hard damage.** A line is hard-damaged if any of the following holds in the quantity field:
  - a summed numeral is bracketed, inside `< >`, flagged `?`, or written `n(...)`;
  - the field contains `[...]`, `...`, `N`, `X`, or a bracketed non-numeral sign.

  Damage on dropped numerals (N57, EN) or in the sign field is ignored. `!` and `*` count as no damage. `#` on a summed numeral (without `?`) counts as hash-legible.
- **D13b Surface lacuna.** On obverse or reverse, a lacuna is either of these:
  - a `$` line mentioning broken/break/destroyed/missing/lost/defaced/"not given"/`[...]`;
  - a primed line label (`1'.`).

  `[...]` inside a *sign* field (for example a broken personal name) does **not** count as a surface lacuna. A stricter reading (any `[...]` anywhere on the audited surfaces) cuts auditable tablets from 208 to 144 and exact A from 79 to 59. **This is probably the single biggest risk of disagreement.** In this corpus every exclusion actually came from hard numeral damage: `$`-lacunae always occurred together with it.

## Structures
Notation: O = obverse value. R entries = the reverse values per case, where a case is a (column, case number) pair and its value is collapsed as described in D13.
- **D13 Collapsing (L1c).** A case line that carries its own numerals is the case total, and its sub-cases are ignored. Otherwise, if the numeral-bearing children are exactly one `a` group and one `b` group (`b`, `b1`, `b02`, ...), the `a` group is taken as the total (X.a = ΣX.b). In all other cases the children are summed, so parallel a/b/c/d items are added. This is applied recursively. L1c holds if any (plain or collapsed obverse, plain or collapsed reverse) combination other than plain = plain is equal.
- **L1.** Σ all obverse numerals = Σ all reverse numerals.
- **L2.** For some reverse entry g: g = O (plain or collapsed), there are at least 2 other entries, and Σ others = g. I enforced the subtotal check. Dropping it raises exact A to 80 and H to 53.
- **D14 L3, read literally.** For some reverse entry g: g = O + Σ(all other reverse entries), with at least 1 other entry. A pattern I found but did not count is the reverse **restating** the obverse sum as one entry, with a grand total equal to that entry plus the rest (P005335 has exactly this shape: 1146 + 855.6 = 2001.6). This is neither L2 nor the literal L3. I report it as the non-spec `L2b`/`Lsub` in the `nonspec_structures` column (2 discrepancies satisfy L2b). It would count as exact if their L3 means "grand total = obverse total + other reverse items", ignoring the restatement.
- **D15 Exact match.** A tablet is an exact match if any structure holds under any evaluable system. Every matching system is listed. Since N01/N14/N34 exist in S, B and SE (where N14 = 6), many tablets are evaluable under several systems.
- **D16 Evaluable system.** A system is evaluable only if *every* summed numeral sign on both sides has a value in it (as the brief says). 15 tier A/H tablets (for example P005314, which has B-system counts on X.a and ŠE″ grain on X.b) have no covering system and are **not auditable**. In a sensitivity run that partitions lines by system, 1 A and 4 H of these would match. They are reported but not counted.
- **D17 Trivial.** A tablet is trivial if it has exactly one numeral-bearing entry on each side and the two notations are identical (the same multiset of (count, sign)). A strict single-token version gives the same 5 tablets. Same value in different notation (10(N01) vs 1(N14)) is **not** trivial.
- **D18 Reported sums.** `obverse_sum`/`reverse_total` are exact fractions, shown for the first matching system in the order S, B, SE, GAN2, S′ (see `sums_shown_under`). For discrepancies they are the plain L1 sums under the first evaluable system.
- **D19 What "discrepancy" means.** Most discrepancies are reverses that *continue* the list rather than total it (for example P006057 and P001391). The spec's binary exact/discrepancy treats these the same as real arithmetic errors, so the discrepancy count is **not** a count of scribal errors.

## Not implemented
- The intra-case X.a = ΣX.b audit (skipped as instructed).
- The null model.
- Any per-commodity split inside a tablet (only the D16 sensitivity).
- Reading edge surfaces.
