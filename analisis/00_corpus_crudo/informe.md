# Ronda 0 — Diagnóstico empírico del ATF crudo (CDLI, Uruk V/IV/III)

Snapshot SHA-256 (combinado): `6d39080fff8e72365f5173e52d33603186da763b31e4bcb426b8a32a10416873`

| archivo | bytes | sha256 | coincide MANIFEST |
|---|---|---|---|
| cdli_uruk_raw.jsonl | 59249493 | `b279a04ddd5fa9aaca8330158f760f6ef568d869ccee28f23d0b1b02f6d7c8a3` | True |
| cdli_uruk_raw.atf | 2097333 | `cb27acd33d63c5fbd1ded96aedcf171ac7538fe893ef76f9df1f7e41b2bf022a` | True |
| cdli_uruk_cat.csv | 1613231 | `dd086d159414dc0c9762b900856113fc2ba4da3d5d45948596fe693f3cf15548` | True |

## a) Artefactos

- Artefactos en catálogo: **8026**; con ATF (catálogo): **7417**; bloques `&P` en ATF: **7417** (con ≥1 línea de contenido: 6075).

### Periodo

| periodo | artefactos | con ATF |
|---|---|---|
| Uruk III | 5934 | 5439 |
| Uruk IV | 1892 | 1836 |
| Uruk V | 200 | 142 |

### Proveniencia (top 15)

| proveniencia | artefactos |
|---|---|
| Uruk (mod. Warka) | 4982 |
| uncertain (mod. uncertain) | 1443 |
| Umma (mod. Tell Jokha) | 400 |
| uncertain (mod. Jemdet Nasr) | 305 |
| Tutub (mod. Khafaje) | 297 |
| Unknown | 106 |
| uncertain (mod. Tell Agrab) | 68 |
| Kish (mod. Tell Ingharra) | 54 |
| Susa (mod. Shush) | 51 |
| Girsu (mod. Tello) | 45 |
| uncertain (mod. Tell Uqair) | 42 |
| Ur (mod. Tell Muqayyar) | 42 |
| uncertain (mod. Godin Tepe) | 39 |
| Nagar (mod. Tell Brak) | 29 |
| Larsa (mod. Tell as-Senkereh) | 28 |

### Género

| género | artefactos | con ATF |
|---|---|---|
| Administrative | 7197 | 6619 |
| Lexical | 710 | 708 |
| Seals and sealings | 58 | 53 |
|  | 40 | 19 |
| Vocabularies | 11 | 11 |
| Official or display | 4 | 1 |
| Mathematical | 3 | 3 |
| Account | 2 | 2 |
| Literary | 1 | 1 |

## b) Sintaxis de IDs de línea y pérdida del parser v0.1

- Líneas de contenido: **42109**; con numeral: **29334**.
- Perdidas por `RE_LINE_ENTRY` v0.1: **8520 (20.233%)** de las líneas de contenido; **5848 (19.936%)** de las líneas con numerales.
- Verificación cruzada con el parser real: entradas v0.1 = 33589, capturadas por regex = 33589 → consistente: **True**.
- Líneas sin ID reconocible: 0.

| forma (N=dígitos, a=letras) | líneas | perdidas v0.1 | % perdidas | ejemplo |
|---|---|---|---|---|
| N | 28981 | 3 | 0.01 | `P000001 1. [N] , [...]` |
| N.a | 5427 | 5427 | 100.0 | `P000735 1.a. 2(N39~a) , HI@g~a EN~a SZIM~a` |
| N' | 4610 | 0 | 0.0 | `P000001 1'. 1(N01) , [...]` |
| N.aN | 2590 | 2590 | 100.0 | `P000742 1.a1. [1(N01)] , HI@g~a` |
| N.aNA | 98 | 98 | 100.0 | `P002413 1.b1A. [...] 2(N01) , |U4x1(N57)| TUR` |
| N.aNB | 79 | 79 | 100.0 | `P002413 1.b1B. , EN~a AB~a#?` |
| N.a' | 62 | 62 | 100.0 | `P000062 3.a'. 1(N01) , NAR#` |
| N.aNBN | 60 | 60 | 100.0 | `P002694 3.b1B1. , [...]` |
| N.aN.aN | 40 | 40 | 100.0 | `P387752 1.b1.b01. , NIN NAB DI` |
| aN | 34 | 34 | 100.0 | `P464118 a001. [...]` |
| N.aNa | 26 | 26 | 100.0 | `P006378 1.b2a. 2(N42~a) , BA KU~b2 SZIM~a#` |
| N'.a | 15 | 15 | 100.0 | `P325744 2'.a. 1(N38)` |
| AN | 12 | 12 | 100.0 | `P471683 A1. UDU~a SZU MUSZEN` |
| DN | 12 | 12 | 100.0 | `P471687 D1. [...] AB2?` |
| N.aNAN | 8 | 8 | 100.0 | `P003529 3.b1A1. 1(N01) , DUG~c` |
| N.aN.a | 8 | 8 | 100.0 | `P006414 1.c2.a. 2(N05)# 2(N42~a) , SZE~a# X` |
| N.aNC | 7 | 7 | 100.0 | `P002413 1.b1C. , [...]` |
| N.aNaN | 7 | 7 | 100.0 | `P218054 1.a1a1. [...] 5(N01)# , [...] UDU~a#?` |
| CN | 7 | 7 | 100.0 | `P471687 C1. |DUG~b+X|?` |
| BN | 5 | 5 | 100.0 | `P471687 B1. [...]` |
| N.a.N | 4 | 4 | 100.0 | `P006363 1.b.3. 1(N01) , GURUSZDA~a` |
| NaNaN | 4 | 4 | 100.0 | `P411608 1b2a1. 1(N01) , GAL~a` |
| N.aN' | 4 | 4 | 100.0 | `P471695 2.b3'. , (EN~a AN EZINU~d)a` |
| EN | 3 | 3 | 100.0 | `P471687 E1. DARA3~c SIG2~b` |
| N.aBN | 2 | 2 | 100.0 | `P006254 1.aB1. 2(N01) , SI4~f#` |
| N-N | 2 | 2 | 100.0 | `P006275 6-7. 1(N01) , SANGA~a UMUN2` |
| Na | 1 | 0 | 0.0 | `P002113 1a. 8(N01)# , SZITA~a1 EN~a [...] SAG` |
| N.' | 1 | 1 | 100.0 | `P411614 1.'. [...]` |

## c) Tokens numéricos

- Tokens numerales: **37438** (familia N: 37430; cantidades: {'entero': 37438}). Signos N distintos: 61; con variante: 98.
- Otras familias (no N): {'LAGAB~a': 8}.
- En líneas capturadas: 29282; **fallan `RE_NUMERAL`: 1454 (4.966% de las capturadas)**.
- En líneas perdidas (inalcanzables): 8112. **Pérdida total v0.1 de tokens numéricos: 25.552%.**
- Cantidad `n` (aceptada por regex pero marcada rota): 0.

### Razones de fallo de `RE_NUMERAL`

| razón | tokens | ejemplos |
|---|---|---|
| otro | 771 | `P000006 10: |GURUSZ~ax2(N14)|`; `P000006 1: |AB2x2(N14)|`; `P000007 4': |1(N58).BAD~b|` |
| variante_~minuscula | 659 | `P000148 1': 1(N29~a)`; `P000734 1: 1(N39~a)`; `P000734 1: 4(N39~a)` |
| modificador_@ | 24 | `P000409 1: [1(N01@f)]`; `P000409 1: 1(N01@f)`; `P000409 2: 1(N01@f)` |

### Top 20 formas fallidas

| token limpio | n |
|---|---|
| 1(N39~a) | 137 |
| 2(N39~a) | 107 |
| |U4x1(N57)| | 86 |
| |1(N58).BAD~a| | 67 |
| 3(N39~a) | 53 |
| 1(N42~a) | 52 |
| |DUG~cx1(N57)| | 41 |
| |U4.1(N08)| | 41 |
| 2(N42~a) | 37 |
| |U4x2(N57)| | 36 |
| |1(N57).SZUBUR| | 34 |
| |E2~ax1(N57)@t| | 31 |
| 1(N29~a) | 27 |
| 4(N39~a) | 27 |
| |U4x3(N57)| | 25 |
| |U4x1(N01)| | 25 |
| |3(N57).PIRIG~b1| | 24 |
| 1(N30~a) | 22 |
| 3(N42~a) | 22 |
| 1(N30~c) | 20 |

### Top 50 signos N

| signo | frecuencia |
|---|---|
| N01 | 21625 |
| N14 | 5930 |
| N57 | 1830 |
| N34 | 1819 |
| N39 | 578 |
| N45 | 484 |
| N08 | 430 |
| N24 | 409 |
| N02 | 388 |
| N19 | 365 |
| N04 | 339 |
| N42 | 294 |
| N05 | 271 |
| N58 | 257 |
| N51 | 209 |
| N20 | 189 |
| N48 | 176 |
| N03 | 169 |
| N50 | 167 |
| N25 | 149 |
| N22 | 145 |
| N46 | 142 |
| N28 | 131 |
| N40 | 118 |
| N30 | 111 |
| N41 | 88 |
| N29 | 72 |
| N36 | 67 |
| N18 | 51 |
| N07 | 46 |
| N26 | 45 |
| N52 | 44 |
| N38 | 30 |
| N15 | 30 |
| N47 | 28 |
| N54 | 28 |
| N59 | 27 |
| N21 | 21 |
| N06 | 20 |
| N09 | 18 |
| N49 | 17 |
| N27 | 13 |
| N16 | 10 |
| N35 | 7 |
| N37 | 7 |
| N23 | 6 |
| N11 | 4 |
| N43 | 4 |
| N60 | 4 |
| N31 | 3 |

## d) Compuestos, comas, reglas, léxicas

- Clases de token: {'sign': 48559, 'comma': 39913, 'numeral': 37394, 'ellipsis': 29718, 'unknown_sign': 6656, 'compound': 2609, 'numeral_unknown': 717}.
- Compuestos `|...|`: **2609** (604 distintos); descartados silenciosamente por v0.1 en líneas capturadas: **2147**.
- Coma `,`: **39913** (descartada por v0.1 en 31841).
- Líneas `$`: 5153 (single ruling: **0**, double ruling: **13**, blank: **658**).
- Líneas `>>Q...`: **6939** en 563 tablillas.

### Top `$`

| línea normalizada | n |
|---|---|
| $ beginning broken | 1433 |
| $ (no linguistic content) | 1379 |
| $ rest broken | 1239 |
| $ blank space | 545 |
| $ broken | 251 |
| $ blank | 110 |
| $ (not given) | 82 |
| $ n lines broken | 31 |
| $ (colophon) | 20 |
| $ double ruling | 11 |
| $ (defaced) | 8 |
| $ rest of column broken | 8 |
| $ beginning of column broken | 5 |
| $ (colophon ?) | 4 |
| $ (no legend) | 3 |
| $ (not imaged) | 3 |
| $ ( no linguistic content) | 3 |
| $blank space | 2 |
| $ double ruling vertical | 2 |
| $ several lines broken | 2 |
| $ (design, colophon) | 1 |
| $ (design) | 1 |
| $ (human design) | 1 |
| $ (unknown fit of following in vessels e | 1 |
| $ ([...]) | 1 |

### Top 20 compuestos

| compuesto | n |
|---|---|
| |DUG~bxX| | 128 |
| |SZE~a.NAM2| | 105 |
| |GA~a.ZATU753| | 85 |
| |GI&GI| | 80 |
| |NI~a.RU| | 78 |
| |SAL.KUR~a| | 49 |
| |BU~a+DU6~a| | 44 |
| |GISZxSZU2~a| | 38 |
| |SZU2.EN~a| | 37 |
| |TUG2~a.(BAD&BAD)| | 35 |
| |ZATU714xHI@g~a| | 34 |
| |ZATU737xSAL| | 33 |
| |NUN~a+EN~a| | 33 |
| |ZATU759xKU6~a| | 31 |
| |ZATU651xEN~a| | 28 |
| |GISZ.TE| | 27 |
| |ZATU737xDI| | 26 |
| |SZE~a&SZE~a| | 26 |
| |SAR~axSZE~a| | 24 |
| |SZU&SZU| | 22 |

## e) Rotura: v0.1 vs. daño real

| categoría | tablillas | % |
|---|---|---|
| con líneas | 6075 | 100 |
| `broken` v0.1 (cualquier `[`,`]`,`...`,x,n) | 5110 | 84.115 |
| numeral realmente dañado | 3323 | 54.7 |
| solo signo textual dañado | 2287 | 37.646 |
| intactas | 465 | 7.654 |

- `broken` v0.1 pero numerales sanos: **2057** (solo texto: 2057; totalmente intactas: 0).
- Numeral dañado no marcado por v0.1: 270. Tablillas con `[`/`]` en cualquier parte: 5111.

## f) Ejemplos

### Administrativas intactas con anverso+reverso numéricos: 40 (top 15 por variedad de signos)

| P | periodo | signos | anverso | reverso |
|---|---|---|---|---|
| P005314 | Uruk III | N05 N14 N20 N25 N28 N30 N34 N42 N51 | {'N51': 7, 'N30': 2, 'N05': 8, 'N42': 6, 'N34': 1, 'N28': 2, 'N20': 2, 'N14': 3, 'N25': 1} | {'N20': 3, 'N05': 3, 'N42': 1, 'N25': 1} |
| P005335 | Uruk III | N01 N14 N34 N39 N45 N48 N58 | {'N45': 5, 'N14': 20, 'N01': 6, 'N34': 4} | {'N34': 11, 'N45': 3, 'N14': 6, 'N01': 6, 'N39': 6, 'N48': 1, 'N58': 1} |
| P464182 | Uruk III | N01 N04 N14 N19 N45 N46 N57 | {'N14': 13, 'N01': 6, 'N57': 3, 'N19': 10, 'N04': 12} | {'N14': 26, 'N01': 5, 'N57': 4, 'N45': 5, 'N19': 21, 'N04': 13, 'N46': 1} |
| P006064 | Uruk III | N01 N14 N19 N34 N45 N46 | {'N14': 37, 'N46': 1, 'N19': 4, 'N01': 4} | {'N34': 2, 'N14': 8, 'N01': 8, 'N46': 1, 'N19': 4, 'N45': 2} |
| P001319 | Uruk IV | N01 N07 N09 N11 N12 | {'N07': 1, 'N11': 1} | {'N01': 1, 'N07': 3, 'N09': 1, 'N12': 1} |
| P005372 | Uruk III | N01 N14 N34 N39 N45 | {'N34': 4, 'N14': 24, 'N01': 6, 'N39': 6, 'N45': 5} | {'N34': 6, 'N45': 1, 'N14': 5, 'N01': 1, 'N39': 1} |
| P006250 | Uruk III | N01 N14 N34 N45 N48 | {'N45': 2, 'N34': 24, 'N48': 5, 'N14': 9, 'N01': 8} | {'N45': 3, 'N48': 1, 'N34': 5, 'N14': 4} |
| P387744 | Uruk III | N01 N14 N34 N45 N57 | {'N45': 4, 'N14': 7, 'N01': 5, 'N57': 5} | {'N34': 1, 'N14': 7, 'N01': 5} |
| P005094 | Uruk III | N01 N06 N14 N45 | {'N45': 1, 'N14': 11, 'N06': 1, 'N01': 6} | {'N45': 2, 'N14': 2} |
| P005105 | Uruk III | N01 N04 N14 N19 | {'N19': 2, 'N04': 3, 'N14': 5} | {'N14': 7, 'N01': 3} |
| P005353 | Uruk III | N14 N19 N45 N46 | {'N14': 26, 'N19': 11, 'N46': 1} | {'N45': 3, 'N46': 1, 'N14': 8, 'N19': 8} |
| P005360 | Uruk III | N01 N14 N34 N45 | {'N34': 1, 'N14': 10, 'N45': 2, 'N01': 3} | {'N34': 2, 'N01': 3} |
| P005375 | Uruk III | N01 N14 N34 N45 | {'N34': 2, 'N45': 2, 'N14': 22, 'N01': 1} | {'N34': 3, 'N45': 1, 'N14': 2, 'N01': 1} |
| P001248 | Uruk IV | N07 N08 N57 | {'N08': 1, 'N57': 1} | {'N07': 1} |
| P001308 | Uruk IV | N07 N08 N14 | {'N07': 1, 'N14': 2} | {'N08': 1} |

### Sub-casos (`1.a`, `1.b1`...): 981 tablillas (top 10)

| P | n IDs | IDs |
|---|---|---|
| P006054 | 116 | 1.a 1.b 2.a 2.b 3.a 3.b |
| P006140 | 113 | 1.a 1.b 3.a 3.b 4.a 4.b |
| P006268 | 95 | 1.a 1.b01 1.b02 1.b03 1.b04 1.b05 |
| P005573 | 83 | 1.a 1.b01 1.b02 1.b03 1.b04 1.b05 |
| P003808 | 79 | 1.a 1.b 2.a 2.b 3.a 3.b |
| P005279 | 73 | 1.a 1.b1 1.b2 2.a 2.b1 2.b2 |
| P387752 | 59 | 1.a 1.b1.a 1.b1.b01 1.b1.b02 1.b1.b03 1.b1.b04 |
| P003654 | 58 | 1.a 1.b 2.a 2.b 3.a 3.b |
| P006271 | 58 | 1.a 1.b 2.a 2.b 3.a 3.b |
| P411610 | 58 | 1.a 1.b1 1.b2 2.a 2.b 3.a |

### Sumas anverso→reverso con signos de metrología (tablillas sin numeral dañado)

| signo | tablillas con el signo en ambas caras | con suma directa idéntica |
|---|---|---|
| N45 | 6 | 1 |
| N48 | 5 | 1 |
| N50 | 3 | 2 |
| N51 | 0 | 0 |
| N54 | 0 | 0 |
| N56 | 0 | 0 |

**N45**

| P | género | Σ anverso | Σ reverso | coincide |
|---|---|---|---|---|
| P325232 | Administrative | 2 | 2 | True |
| P005094 | Administrative | 1 | 2 | False |
| P005335 | Administrative | 5 | 3 | False |
| P005372 | Administrative | 5 | 1 | False |
| P005375 | Administrative | 2 | 1 | False |
| P006250 | Administrative | 2 | 3 | False |

**N48**

| P | género | Σ anverso | Σ reverso | coincide |
|---|---|---|---|---|
| P464163 | Administrative | 4 | 4 | True |
| P004338 | Administrative | 1 | 4 | False |
| P004430 | Administrative | 1 | 8 | False |
| P004431 | Administrative | 4 | 3 | False |
| P006250 | Administrative | 5 | 1 | False |

**N50**

| P | género | Σ anverso | Σ reverso | coincide |
|---|---|---|---|---|
| P004660 | Administrative | 1 | 1 | True |
| P325495 | Administrative | 1 | 1 | True |
| P004730 | Administrative | 4 | 2 | False |

## Advertencias metodológicas

- Daño numérico = [..] sobre el numeral, # o ? en el token, n(N..) o N desnudo; heurística por línea (no cruza líneas).
- Sumas anverso->reverso: solo cantidades enteras en signos N sin convertir (sin metrología); 'coincide' = igualdad directa de conteos por signo base.
- Tablillas 'intactas' excluyen cualquier X, [...], [], # o ? en signos o numerales.
