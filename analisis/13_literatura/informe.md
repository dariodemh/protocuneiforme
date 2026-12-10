# Informe de literatura: hallazgos de proto_cuneiforme frente a la literatura asiriológica publicada

> **Ronda 7b.** Informe de un agente revisor externo (Claude Opus 5.5, sin acceso a los resultados del proyecto más allá de las afirmaciones que se le pidió verificar). Se reproduce sin cambios salvo esta nota.
>
> **Nota del orquestador (verificada el 2026-12-09):** §8a dice que P325217 no tiene foto en CDLI. La foto principal (`/dl/photo/P325217.jpg`) da 404, pero existe una **foto de detalle**, `https://cdli.earth/dl/photo/P325217_d.jpg` (HTTP 200), que es la que usó el triaje de la Ronda 4. Los números de museo son distintos (CUNES 50-11-001 frente a 51-07-005). Lo que sigue sin resolver es la diferencia de grosor registrada (11 frente a 22 mm) junto con un ATF idéntico byte a byte.

Fecha: 2026-12-09. Revisor: juez externo de literatura (adversarial).
Alcance: solo fuentes que se leyeron de verdad en esta sesión (texto del PDF extraído o imagen de página renderizada). Todo lo demás se marca **NOT VERIFIED**.

## 0. Fuentes leídas y cómo se obtuvieron

| Clave | Fuente | Cómo se obtuvo |
|---|---|---|
| **E2004a** | R. K. Englund, "Proto-Cuneiform Account-Books and Journals", en M. Hudson & C. Wunsch (eds.), *Creating Economic Order: Record-keeping, Standardization and the Development of Accounting in the Ancient Near East*, CDL Press, Bethesda 2004, pp. 23–46. | PDF del autor, `http://cdli.ucla.edu/staff/englund/publications/englund2004a.pdf` (vía Wayback `web.archive.org/web/2015id_/…`; cdli.ucla.edu ya no resuelve). Las figuras 4a/4b (pp. 32–33) y el cálculo de la p. 35 se **renderizaron como imagen y se leyeron visualmente**. |
| **E2011** | R. K. Englund, "Accounting in Proto-Cuneiform", en K. Radner & E. Robson (eds.), *The Oxford Handbook of Cuneiform Culture*, OUP 2011, pp. 32–50. DOI 10.1093/oxfordhb/9780199557301.013.0002 (DOI confirmado en Crossref). | PDF del autor `englund2011a.pdf` vía Wayback. |
| **E2004c** | R. K. Englund, "The state of decipherment of proto-Elamite", cap. 5, pp. 100–149 (volumen contenedor no impreso en el PDF; probablemente S. D. Houston (ed.), *The First Writing*, CUP 2004, **contenedor NOT VERIFIED**). | `https://cdli.earth/files-up/publications/englund2004c.pdf` |
| **E2006** | R. K. Englund, "An Examination of the 'Textual' Witnesses to Late Uruk World Systems" (2006). | `englund2006a.pdf` vía Wayback |
| **WIKI** | CDLI Wiki, "Uruk IV/III metrological systems" (última modificación 2018-01-24, por dahl). | La página en vivo `https://cdli.ox.ac.uk/wiki/uruk_metrological_systems` está detrás de un muro anti-bots ("BotStopper"); se leyó la copia de Wayback del 2022-09-20 (`http://web.archive.org/web/20220920041610/https://cdli.ox.ac.uk/wiki/uruk_metrological_systems`). |
| **M2005** | S. F. Monaco, "Unusual Accounting Practices in Archaic Mesopotamian Tablets", *CDLJ* 2005:1. | `https://cdli.mpiwg-berlin.mpg.de/articles/cdlj/2005-1.pdf` |
| **M2004** | S. F. Monaco, "Revisiting Jemdet Nasr Texts: IM 55580+", *CDLB* 2004:3. | `https://cdli.earth/articles/cdlb/2004-3` (leído con WebFetch, citas devueltas por el extractor) |
| **BK2021** | L. Born & K. Kelley, "A Quantitative Analysis of Proto-Cuneiform Sign Use in Archaic Tribute", *CDLB* 2021:6. | `https://cdli.mpiwg-berlin.mpg.de/articles/cdlb/2021-6.pdf` |
| **B2023** | L. Born, M. W. Monroe, K. Kelley, A. Sarkar, "Disambiguating Numeral Sequences to Decipher Ancient Accounting Corpora", *Proc. CAWL 2023*, Toronto, ACL, pp. 71–81, DOI 10.18653/v1/2023.cawl-1.9. | arXiv 2502.00090v2 (corregido, 25 abr 2025) + BibTeX de la ACL Anthology |
| **UNI** | A. Pandey, "Revised proposal to encode Proto-Cuneiform in Unicode", L2/23-190 (2023-07-11). | `https://www.unicode.org/L2/L2023/23190-proto-cuneiform.pdf` |
| **SIGNS** | GitHub `cdli-gh/proto-cuneiform_signs` (lista de signos de Englund, CC BY), imágenes `archsigns/1(N34).jpg`, `1(N45).jpg`, `1(N48).jpg`, `1(N50).jpg`, `1(N57).jpg`, `1(N58).jpg`. | descargadas de raw.githubusercontent.com y revisadas visualmente |
| **CDLI-API** | Metadatos/ATF de CDLI para P005476, P006429, P325217, P325487, P003531, P003587, P005374, P005375. | `https://cdli.earth/artifacts/<id>.json` (+ fotos `https://cdli.earth/dl/photo/<P>.jpg`) |

**No accesibles** (se buscaron pero no se encontraron gratis, o estaban caídos): Englund 1998 OBO 160/1 (no hay PDF abierto: ni zora.uzh.ch ni el sitio de Englund en CDLI tenían copia; `englund1998a.pdf` de su sitio resultó ser el artículo "Elam iii. Proto-Elamite" de la Encyclopaedia Iranica, no OBO); Damerow & Englund 1987 (ATU 2); Nissen–Damerow–Englund 1993 *Archaic Bookkeeping*; CUSAS 1 / 21 / 31; MSVO 3; Friberg 1999 JCS 51 (DOI 10.2307/1359734, de pago); la reseña de CUSAS 31 de Lecompte (2023). Todo lo que dependa de esas obras queda NOT VERIFIED.

---

## Afirmación 1: valores del sistema sexagesimal S (N45 vs N48). **CONFIRMED** (la corrección guiada por datos que hizo el proyecto es correcta; el "recuerdo" original estaba mal)

El proyecto dice: N01=1, N14=10, N34=60, **N48=600, N45=3600**, N50=36000.

**E2004a, Fig. 4a, p. 32** (imagen renderizada y leída): fila "Sexagesimal System" de izquierda a derecha:
`N50 ←10— N45 ←6— N48 ←10— N34 ←6— N14 ←10— N1 ←"2 or 10?"— N8`, con etiquetas de valor **"36,000" "3,600" "600" "60" "10" "1"** y N8 = **"1/2" or "1/10"**.

**WIKI** (Wayback 2022): "Sexagesimal System S. Used to count discrete inanimate objects. N 8a ↓ ×2 or ×10 N 1 ↓ ×10 N 14 ↓ ×6 N 34 ↓ ×10 **N 48** ↓ ×6 **N 45** ↓ ×10 N 50". Da lo mismo: N48 = 600, N45 = 3600, N50 = 36000.

**E2004c, pp. 144–145, n. 13**: "N23 in the examples listed above should not be followed by N34 ("60" in the sexagesimal system) or **N48 ("600")**". También p. 110: el proto-elamita "Vallat (1973:103 no. 1) with rev. i 2 **5N45 3N48 4N34** 5!?N14 8N1 … evidence of large sexagesimal notations" (orden descendente N45 > N48 > N34).

**E2004a, p. 31, n. 13**: "šar2, '3600'" (N45 es el signo del šar2).

**B2023, §2**: "would be transliterated as 1(N45) 2(N14) 7(N01) … Using the readings from the S system, this notation encodes a value of **3627** × N01 = (1 × 3600 + 2 × 10 + 7 × 1)". (Corpus proto-elamita de CDLI, mismos nombres de signo.)

**Nombres de signo en CDLI ATF = números N de Englund.** UNI p. 3: la lista de signos de CDLI "was created and curated by the late Robert Englund"; los signos numéricos se escriben n(Nxx), p. ej. `1(N45)`, `1(N48)`, `1(N50)` (UNI, entradas 71, 77, 80). Las imágenes de SIGNS (lista de Englund) muestran: `1(N48)` = la impresión oblonga N34 **con una N14 circular pequeña adentro** (60×10 = 600, el posterior geš'u); `1(N45)` = el círculo grande lleno (šar, 3600); `1(N50)` = el círculo grande con un círculo pequeño adentro (3600×10). Así que en ATF de CDLI N45=3600 y N48=600 en S, igual que en las tablas de Englund.

Veredicto: la asignación correcta es **N48 = 600, N45 = 3600, N50 = 36 000**. La versión "recordada" (N45=600, N48=3600) está **contradicha** por Englund 2004a, Englund 2004c, el CDLI wiki y Born et al. 2023. La recuperación sin tabla N48=600 que hizo el proyecto coincide con lo publicado.

Advertencia (adversarial): N45 **no** vale 3600 en todos los sistemas. Vale **60** en ŠE, **1080 iku** en GAN2 y es el tope de S′ en el wiki. Cualquier código que asigne valores por nombre de signo sin determinar primero el sistema dará resultados erróneos.

### Tabla publicada completa (E2004a Figs. 4a/4b pp. 32–33, contrastada con WIKI)

Notación: factor = cuántas unidades del signo inferior hay en el signo superior. Valores expresados en la unidad base del sistema.

| Sistema | Cadena (de menor a mayor) | Valores implícitos |
|---|---|---|
| **S** | N8 –(2 o 10?)– N1 –10– N14 –6– N34 –10– N48 –6– N45 –10– N50 | N8=1/2 o 1/10; N1=1; N14=10; N34=60; N48=600; N45=3600; N50=36000 |
| **S′** (E2004a) | N2 –10– N15 –6– N35 | N2=1, N15=10, N35=60. **El WIKI dice otra cosa**: N3 –10– N18 –6– N45 (parece un error de copia del wiki tomado de ŠE′; las dos fuentes **no concuerdan**). |
| **B** | N8 –2– N1 –10– N14 –6– N34 –2– N51 –10– N54 –6– N56 | N51=120, N54=1200, N56=7200 (E2004a p. 37: "units representing 120, 1200, and, **probably**, 7200"). El WIKI se detiene en N54. |
| **B\*** | N6 –10– N21 –6– N38 –2– N52 –10– N60 | 1, 10, 60, 120, 1200 |
| **GAN2** | N8 –10?– N1 (IKU) –6– N22 (EŠE3) –3– N14 (BUR3) –10– N50 (BUR'U) –6– N45 (ŠAR2) | N1=1 iku; N22=6; N14=18; N50=180; N45=1080 |
| **EN** | {N9, N10, N11, N12} –?– N7 –4– N8 –2– N24 –2– N1 –10– N14 | WIKI: "The field of application for this system is unknown." |
| **U4** | U4+N8 (1 día) –10– U4+N14 (10 días) –3– U4+N1 (1 mes); 10 U4+N1 → U4+N14 "10 months"; 12 meses → **N57+U4 "1 year"** | |
| **ŠE (Š)** | fracciones → N39 –5– N1 –6– N14 –10– N45 –3– N34 –10– N48 | N39=1/5; N1=1; N14=6; N45=60; N34=180; N48=1800 (el WIKI añade "×6 N46" encima de N48; E2004a no lo tiene) |
| **ŠE′** | N24′ –2– N40 –5– N3 –6– N18 –10– N45′ | N40=1/5, N24′=1/10, N3=1, N18=6, N45′=60 |
| **ŠE″** | N41 –5– N4 –6– N19 –10– N46 –3– N36 –10– N49 –6?– N46 | N41=1/5, N4=1, N19=6, N46=60, N36=180, N49=1800, N46(sic)=10800 |
| **ŠE\*** | {N25 ×2, N27 ×3, N28′ ×4} → N42 –5– N5 –6– N20 –10– N47 –3– N37 | N42=1/5, N5=1, N20=6, N47=60, N37=180; N25=1/10, N27=1/15, N28′=1/20 |
| DUGb / DUGc | N1.SILA3a –10– N1.DUGb; N2 –5– N1.KU3a –2– N1.DUGc | |

---

## Afirmación 2: ŠE (capacidad de grano) y sistemas ŠE derivados. **CONFIRMED** en los signos principales; **PARTIAL** en las fracciones (N16 sin verificar)

- Signos principales: el valor del proyecto N39~a=1/5, N01=1, N14=6, N45=60, N34=180, N48=1800 coincide exactamente con E2004a Fig. 4b (p. 33) y con el WIKI.
- Fracciones (E2004a Fig. 7, pp. 38–39, rótulos explícitos): "N39a (=1/5 N1)", "N39b (=1/5 N1)", "**N24 (=1/2 N39)**", "**N26 (=1/3 N39)**", "**N28 (=1/4 N39)**", "**N29a (=1/5 N39)**", "N29b (=1/5 N39 ?)", "**N30a (=1/6 N39)**", "**N30c (=1/10 N39)**". Por lo tanto, en unidades N1: N24=1/10, N26=1/15, N28=1/20, N29a=1/25, N30a=1/30, N30c=1/50. E2004a p. 40: N30a "represents a measure of grain 1/30 the size of the basic unit". El cálculo de MSVO 4, 66 (p. 35) usa 1/5, 1/10, 1/15, 1/20, 1/25 y 1/30 N1.
- **N27** solo aparece en **ŠE\*** (=1/3 de N42, es decir, 1/15 N5) en E2004a; no aparece en Š. **N16**: no está en ninguna tabla que haya leído → **NOT VERIFIED**.
- **¿Misma escala?** En lo esencial sí, con una salvedad:
  - E2004a p. 31 n. 13: "the basic units N4 of emmer wheat (**N4 corresponds to N1 in the basic grain capacity system**, see fig. 4)".
  - E2004a p. 35 (MSVO 4, 66): "60 × 1/5 N1 = 12 × N5" (el N5 de ŠE\* se trata como equivalente a N1).
  - M2005 n. 3: "MSVO 3, 1, 68 and 73, are accounts of grain and emmer measured and **sub-totaled in the numerical Š and Š″ systems, and then combined in a numerical Š system notation**. Tablet MSVO 1, 38 … combined in a numerical Š system notation". En la tabla de MSVO 3, 51 (M2005 §6), Š\* 55 3/5 + Š′ 58 4/5 = Š 114 2/5 (1N45 9N14 2N39a): se suman 1:1, todo expresado en "barig".
  - **Salvedad**: E2004a p. 35, "Grand total of malt used: 1N47 4N20 3N5 1N42a (rev. i 3) **× 3/5** ≈ 8×N18 4×N3 1×N40". Pasar de ŠE\* a ŠE′ implica en ese texto una conversión de mercancía (3/5). No es un cambio de escala, pero los totales cruzados entre sistemas **no siempre** son sumas 1:1.
  - Ambigüedad conocida: E2004a p. 31 n. 13 y W 19726,a: "the ambiguous use of the sign **N46 to represent both 60 and 10,800**" unidades N4.

---

## Afirmación 3: sistema bisexagesimal B. **CONFIRMED** (N56=7200 es "probable" en la propia fuente)

E2004a Fig. 4a: N8 (1/2) –2– N1 –10– N14 –6– N34 –2– **N51 "120"** –10– **N54 "1,200"** –6– **N56 "7,200"**. E2004a p. 37: el sistema continúa "into units representing 120, 1200, and, **probably**, 7200 units". El WIKI muestra la cadena hasta N54. B\*: N6, N21, N38, N52 (120), N60 (1200). Uso (E2004a p. 34): productos de grano secos contados en el sistema bisexagesimal; los líquidos, en el sexagesimal.

---

## Afirmación 4: GAN2 (superficie). **CONFIRMED** en los signos principales; N08 **PARTIAL**, y la propia fuente lo marca como dudoso

E2004a Fig. 4a y WIKI: N1 (IKU) –6– N22 (EŠE3) –3– N14 (BUR3) –10– N50 (BUR'U) –6– N45 (ŠAR2) ⇒ N22=6, N14=18, N50=180, N45=1080 iku. Coincide con el proyecto.

**N08 en GAN2**: tanto E2004a (factor "10?") como el WIKI ("N 8 ↓ ×10? N 1") dan **N8 = 1/10 iku, con signo de interrogación**. Ninguna fuente leída da 1/4. Que el proyecto no logre resolverlo y que 1/4 falle es coherente con que la literatura publicada tampoco tenga un valor firme. NOT VERIFIED más allá de ese "10?" tentativo (la discusión de OBO 160/1 pp. 111–122 no estuvo disponible; E2006 la cita como el lugar donde Englund describe los sistemas: "see Englund 1998: 111-122").

---

## Afirmación 5: los compuestos U4 son calificadores de fecha o edad; las líneas EN del reverso no son totales. U4: **CONFIRMED (fecha/duración)**, edad **PARTIAL**; EN: **NOT VERIFIED**

- U4: E2004a Fig. 4a: U4+N8 = "1 day", U4+N14 = "10 days", U4+N1 = "1 month", "10 months", N57+U4 = "1 year". E2004a p. 40: "Notations for days and years alike employed derivative numerical signs (N8 and N57, respectively)". M2004 §6/§8: "a period of four (U4+4N57) and six years (U4+6N57)"; "1N57 to 8N57 used as ordinals in the time-notation U4+nN57"; "8N57 used as cardinal in the same time-notation". Los compuestos U4 son notaciones de tiempo y duración (fechas u ordinales de año), no cantidades sumables. Esto respalda que el proyecto los excluya de la aritmética.
- "Edad": E2011 (p. ~46): "Uruk accounts record young animals and young 'slaves' with the same derived numerical sign **N8**" (según Vaiman 1991). Es decir, la literatura documenta la edad marcada con N8, no con compuestos U4. Que los compuestos U4 marquen edad → NOT VERIFIED.
- EN: el WIKI solo dice "The field of application for this system is unknown". Ninguna fuente leída habla de si las líneas EN del reverso son o no totales → **NOT VERIFIED** (no hay contradicción, pero tampoco respaldo).

---

## Afirmación 6: N57 y N58. N57 **CONFIRMED** (contador de años / ordinal, calificador en compuestos); N58 **NOT VERIFIED**

- SIGNS: `1(N57)` es un **trazo inciso horizontal**; `1(N58)` es un trazo inciso **vertical** (no son impresiones de punzón).
- N57: E2004a p. 40 (años con N57); M2004 (ordinal en U4+nN57; también cardinal "when no ambiguity arises"); aparece dentro de compuestos ideográficos: "GAR+6N57" (E2004a p. 35), "GAR+3-6N57" (Fig. 7), "PIRIGb1+3N57" (M2005), "|3(N57).PIRIG~b1|" (en P003531/P003587). E2004c p. ~117 compara "KURa and 3N57" en contextos proto-cuneiformes. UNI corrige algunos nombres CDLI: `|E2~ax1(N57)@t|` → `|E2~ax1(N58@t)|` (Pandey; **todavía no adoptado por CDLI**). Consecuencia para el proyecto: N57/N58 **no** deben sumarse como cantidades.
- N58: no se encontró ninguna interpretación publicada → **NOT VERIFIED**.

---

## Afirmación 7: estructura de totales en anverso y reverso (totales de subcasos, subtotales + gran total, gran total = anverso + reverso). **CONFIRMED, y ya se conoce bien** (es redescubrimiento, no novedad)

- E2004a p. 37 / E2011 p. ~44: "**As is usually the case with proto-cuneiform accounts, eventual subtotals and totals are inscribed on the reverse face.** … with a full tally of products in a first sub-case of the right column. The second sub-case was used here to tally all grain products with grain equivalencies … thus alone included in the grand total of the left column."
- E2004c p. 106: "Particular entries, of a higher order which we call totals, contain summations of numerical notations from all or some entries together with collective ideographic notations."
- E2004a p. 40 n. 23 / E2011 p. ~46 (**consolidación entre tablillas**, relevante para P02): "The Jemdet Nasr accounts MSVO 1, 212-214, belong together in a relationship of secondary and primary documents and represent an accounting transfer without any gaps … 213 obv. ii 2-4 into 212 rev. i 3-5 … complex tablet rotation … to continue low-level individual entries, but then on its horizontal axis to inscribe subtotals and totals. **Comparable accounts with complex rotations and/or evidence of primary document entries are not common in the archaic corpus, but are well enough attested to justify the claim that account consolidation was a regularly used technique** by the time of the Uruk III period … (see for instance the accounts MSVO 3, nos. 11 and 6; Nissen, Damerow and Englund [1993]:43-46)."
- E2011 p. ~36: la división en documentos **primarios y secundarios**; los secundarios son "twice or three times as large … surfaces often divided into a complex format".
- M2005 §1.2: los productos "are normally totaled … or combined for a grand total on the reverse … **In some instances, the total may precede the list**". §6.1 (MSVO 3, 51): "this tablet records first the total quantity, then the sub-totals, and finally the single entries".
- **Advertencias adversariales para P01/errata**: M2005 documenta convenciones legítimas que hacen que la suma ingenua de entradas **no** cuadre con el total sin que haya error:
  (a) las entradas **BA KI** ("raciones suministradas localmente") se excluyen a propósito del total (§7.4, MSVO 3, 67; W 20274,89);
  (b) los **valores fraccionarios de referencia** no se suman (MSVO 3, 75: la suma del anverso 140 2/5 supera el total 138 "by 2 2/5 … exactly the total of the fractional values, which evidently are not part of the provisions");
  (c) hay entradas que se suman entre sistemas;
  (d) errores escribales reales: "105 N1 … which I interpret to be a scribal mistake due to the 'dragging effect' of the adjacent case" (MSVO 3, 67 rev. i 1c1); "4N42a … best disregarded as a scribal mistake due to the 'dragging effect'" (MSVO 3, 51).
  Un detector de erratas que no modele (a) y (b) va a producir falsos positivos.

---

## Afirmación 8: tablillas concretas

### 8a. P325217 (CUSAS 1, 031; CUNES 50-11-001) vs P325487 (CUSAS 1, 032; CUNES 51-07-005). **NOT VERIFIED en la literatura; posible artefacto de datos**
El ATF de CDLI de ambas es **idéntico byte a byte** (anverso `[...] , [...]`; reverso `1(N34) 4(N14) 9(N01) , KISZ EN~a UR~a / 5(N01) , AMAR EN~a / 2(N01) , EN~a PAP~a DU SANGA~a`), pero los metadatos físicos difieren: 58×46×**11** mm frente a 61×44×**22** mm. CDLI tiene foto solo de P325487 (su cara inscrita muestra ~4 impresiones circulares y una columna de trazos que concuerdan a simple vista con 4(N14) + N01; la otra cara se ve erosionada). P325217 **no tiene foto** en CDLI. Esto puede ser una transliteración CDLI copiada por error de un registro a otro, o dos duplicados reales; sin CUSAS 1 (Monaco 2007) no se puede decidir. Recomendación: no presentar el par como "duplicado escribal" mientras no se compare la copia de CUSAS 1.

### 8b. P003531 (W 20274,33) vs P003587 (W 20274,89). **Ya se conoce: publicadas juntas**
Los metadatos de CDLI de ambas citan "**Englund, OBO 160/1, p. 163 fig. 57**". Englund ya figuró las dos tablillas lado a lado en 1998 (no se pudo leer el comentario). M2005 n. 17 cita "OBO 160/1 (1998) 163, fig. 57, W 20274,89" y transcribe W 20274,89 para aclarar el término BA KI. Ambas cierran con `1(N14) 3(N01) … |GI&GI| BA` (13). Atención: en W 20274,89, "3(N01) , BA KI" está **fuera** del total según M2005. Que sean casi duplicadas = **redescubrimiento** de algo publicado. Lo que Englund dice exactamente en la p. 163 → NOT VERIFIED.

### 8c. P005476 (MSVO 4, 74; Kish; Langdon 1924, *Excavations at Kish* I 99–101 + pl. 31,1–2) vs P006429 (CUSAS 31, 005). **NOT VERIFIED en la literatura; señal de alerta**
El ATF de CDLI de P006429 reproduce, signo por signo, todo el **anverso** de MSVO 4, 74 (`SAG GURUSZ~a USZ~a / SAG URUDU~a / USZ~a DA~a ZATU697~a? / EZEN~b |ZATU651xEN~a| / DU`, con `DU!` en CUSAS 31). P006429 está registrada como "Anonymous" (colección privada), con procedencia "Umma" e `is_provenience_uncertain: true`. No encontré ninguna publicación que señale el paralelo (búsquedas de reseñas de CUSAS 31 sin resultado; existe una reseña de C. Lecompte (2023), que no pude leer). Lectura adversarial: una tablilla sin procedencia, del mercado, que copia exactamente el texto de una tablilla famosa publicada en 1924 es un **indicador clásico de falsificación moderna**, o bien de un error de entrada de datos en CDLI. La comparación visual de las fotos de CDLI no fue concluyente con la resolución disponible. Nota marginal: CDLI registra P005476 como de arcilla; Wikipedia ("Kish tablet") la llama "limestone tablet" y dice que el original está en el Iraq Museum y que el Ashmolean tiene un vaciado. Las fuentes no concuerdan en el material.

### 8d. MSVO 3, 63/64 (P005374/P005375; archivo "Kushim"). **PARTIAL**
Publicadas (según CDLI) en Nissen–Damerow–Englund, *Frühe Schrift* Nr. 4.63/4.64 (MSVO 3, 64 también en OBO 160/1 p. 186 fig. 72). M2005 n. 1: MSVO 3 "will be published by P. Damerow and R. K. Englund" (no lo pude leer). Comprobación aritmética propia con valores ŠE (fuente de los valores: E2004a): MSVO 3, 63, anverso 198+324+42+49+42+30+18+5 = **708** = reverso 3N34 2N45 8N14 (540+120+48) ✔; MSVO 3, 64, anverso 324+49+42+198 = **613** = reverso 3N34 1N45 2N14 1N01 ✔. Las entradas de MSVO 3, 64 reaparecen en MSVO 3, 63, lo que encaja con documentos primarios y secundarios. Que esto esté publicado como relación de consolidación → NOT VERIFIED (*Archaic Bookkeeping* no está disponible).

### 8e. Frecuencia de errores escribales. **NOT VERIFIED** (no se encontró ninguna estadística)
No encontré ninguna tasa publicada de errores aritméticos en cuentas proto-cuneiformes. Hay casos individuales en M2005 (MSVO 3, 51 y 67, por "dragging effect"). E2006 (pp. ~22–23, tablillas numéricas de Jebel Aruda/Habuba Kabira) contempla "a simple scribal mistake, or possibly an innovation in a periphery grain notation system". B2023 (proto-elamita) encuentra 27/8011 numerales sin lectura válida en ningún sistema y corrige "a number of transliteration errors in the proto-Elamite corpus". Middeke-Conlin (2020), "Errors, Mistakes and Evidence for a Counting Device", en *The Making of a Scribe* (Springer), pp. 121–138, DOI 10.1007/978-3-030-35951-5_6 (metadatos de Crossref; trata de escribas posteriores, no del proto-cuneiforme; contenido no leído). Una estadística del proyecto sería **nueva**, siempre que excluya las convenciones (BA KI, valores de referencia).

---

## Afirmación 9: trabajos computacionales y estadísticos previos (trabajo relacionado). Solo trabajos realmente encontrados

1. Born, L., Monroe, M. W., Kelley, K., Sarkar, A. (2023). "Disambiguating Numeral Sequences to Decipher Ancient Accounting Corpora." *Proceedings of the Workshop on Computation and Written Language (CAWL 2023)*, Toronto, ACL, pp. 71–81. DOI 10.18653/v1/2023.cawl-1.9. Versión corregida: arXiv:2502.00090v2 (2025). **Lo más cercano a P01**: un análisis de **subset-sum** sobre líneas de resumen del reverso ("identifies 24 texts which … can be fully or partially disambiguated based on their summary line(s)"), en proto-elamita y no en proto-cuneiforme. Su trabajo relacionado dice: "Nissen et al. (1994) perform what is possibly the earliest computer-assisted analysis of bookkeeping practices in proto-cuneiform".
2. Born, L., Kelley, K. (2021). "A Quantitative Analysis of Proto-Cuneiform Sign Use in Archaic Tribute." *Cuneiform Digital Library Bulletin* 2021:6. Frecuencias de signos de todo el corpus proto-cuneiforme de CDLI (6 726 artefactos al 19-may-2020; 52 943 tokens no numéricos legibles) y **coocurrencias de signos** dentro de casos ("Figure 2: The 50 most common sign co-occurrences in proto-cuneiform cases"), con pruebas t de Welch. **Precedente directo de P03 (redes/PMI de signos).**
3. Born, L., Kelley, K., Kambhatla, N., Chen, C., Sarkar, A. (2019). "Sign Clustering and Topic Extraction in Proto-Elamite." *Proc. 3rd Joint SIGHUM Workshop (LaTeCH-CLfL)*, Minneapolis, ACL, pp. 122–132. DOI 10.18653/v1/W19-2516.
4. Born, L., Kelley, K., Monroe, M. W., Sarkar, A. (2021). "Compositionality of Complex Graphemes in the Undeciphered Proto-Elamite Script using Image and Text Embedding Models." *Findings of ACL-IJCNLP 2021*, pp. 4136–4146. DOI 10.18653/v1/2021.findings-acl.362.
5. Born, L., Monroe, M., Kelley, K., Sarkar, A. (2022). "Sequence Models for Document Structure Identification in an Undeciphered Script." *Proc. EMNLP 2022*, Abu Dhabi, pp. 9111–9121. DOI 10.18653/v1/2022.emnlp-main.620. (Solo título y metadatos; contenido no leído.)
6. Born, L., Monroe, M. W., Kelley, K., Sarkar, A. (2023). "Learning the Character Inventories of Undeciphered Scripts Using Unsupervised Deep Clustering." *Proc. CAWL 2023*, pp. 92–104. DOI 10.18653/v1/2023.cawl-1.11. (Solo metadatos.)
7. Born, L. (2023). *Applications of Natural Language Processing to Archaeological Decipherment: A Survey of Proto-Elamite.* Tesis doctoral, Simon Fraser University. https://summit.sfu.ca/_flysystem/fedora/2023-12/etd22782.pdf (solo el índice, vía resultado de búsqueda).
8. Englund, R. K. (2004a), (2011), (2004c): ver §0 (base asiriológica; no computacional).
9. Monaco, S. F. (2005), *CDLJ* 2005:1; (2004), *CDLB* 2004:3: ver §0.
10. Friberg, J. (1999). "Counting and Accounting in the Proto-Literate Middle East: Examples from Two New Volumes of Proto-Cuneiform Texts." *Journal of Cuneiform Studies* 51. DOI 10.2307/1359734 (metadatos de Crossref; **no leído**, aunque es muy probablemente relevante: reseña volúmenes MSVO).
11. Pandey, A. (2023). "Revised proposal to encode Proto-Cuneiform in Unicode." Unicode L2/23-190.
12. Kelley, K. (2018). *Gender, Age, and Labour Organization in the Earliest Texts from Mesopotamia and Iran (c. 3300–2900 BC).* Tesis DPhil, University of Oxford (citada en B2023; no leída).
13. Nissen, H. J., Damerow, P., Englund, R. K. (1993). *Archaic Bookkeeping.* University of Chicago Press (citada en todas partes; no leída).
14. Damerow, P., Englund, R. K. (1987). "Die Zahlzeichensysteme der Archaischen Texte aus Uruk", en M. W. Green & H. J. Nissen, *Zeichenliste der Archaischen Texte aus Uruk* (ATU 2), Berlin, pp. 117–166 (rango de páginas **no verificado**; M2005 cita pp. 153–154 n. 60). No leída.

No encontré ningún trabajo previo que haga una auditoría **sistemática de la consistencia aritmética de todo el corpus proto-cuneiforme** (P01), ni una búsqueda estadística de **cadenas de consolidación entre tablillas** con modelo nulo (P02). Englund afirma cualitativamente que la consolidación era "a regularly used technique", y Born et al. hacen subset-sum, pero solo en proto-elamita. El aporte del proyecto parece nuevo en método, no en concepto.

---

## Resumen de veredictos

| # | Afirmación | Veredicto |
|---|---|---|
| 1 | S: N48=600, N45=3600, N50=36000 (rechazar el "recuerdo" N45=600) | **CONFIRMED** (E2004a Fig. 4a; WIKI; E2004c n. 13; B2023; imágenes de la lista de Englund) |
| 2 | Signos principales ŠE; fracciones; escala de los ŠE derivados | **CONFIRMED** (principales y N24/26/28/29/30); N16 NOT VERIFIED; misma escala CONFIRMED con la salvedad de conversión de mercancía 3/5 en malta |
| 3 | B: N51=120, N54=1200, N56=7200 | **CONFIRMED** (N56 "probably") |
| 4 | GAN2 N22=6, N14=18, N50=180, N45=1080; N08 | **CONFIRMED**; N08 = "10?" (1/10 iku, tentativo) → PARTIAL |
| 5 | U4 = calificadores de fecha; EN no son totales | U4 **CONFIRMED** (fecha/duración); edad PARTIAL (la edad se marca con N8); EN **NOT VERIFIED** (uso desconocido) |
| 6 | N57 / N58 | N57 **CONFIRMED** (año/ordinal, calificador); N58 **NOT VERIFIED** |
| 7 | Subtotales y gran total en el reverso; consolidación | **CONFIRMED, y ya conocido** (Englund 2004/2011; Monaco 2005) |
| 8 | Pares de tablillas | P003531/P003587 **ya publicadas juntas** (OBO 160/1 fig. 57); P325217/P325487 ATF idéntico pero distinto grosor → probable artefacto de datos, NOT VERIFIED; P006429 copia el anverso de la tablilla de Kish → señal de falsificación o error de datos, NOT VERIFIED; MSVO 3, 63/64 aritmética ✔, contexto de publicación PARTIAL; tasa de errores **NOT VERIFIED** (no existe estadística) |
| 9 | Trabajo relacionado | Se encontraron 7 trabajos computacionales (Born/Kelley et al. 2019–2023, CDLB 2021:6); ninguno hace P01 ni P02 sobre proto-cuneiforme |
