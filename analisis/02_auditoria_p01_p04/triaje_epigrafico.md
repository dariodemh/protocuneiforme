# Triaje Epigráfico y de Metadatos (Ronda 2b — Corpus Local CDLI)

> **Nota sobre triaje visual en navegador:** Al intentar abrir `cdli.earth` mediante Chrome DevTools se registró bloqueo de entorno (`DevToolsActivePort` no activo en Chrome). Para no quedar bloqueados y respetando la política de no eludir restricciones del navegador, se ejecutó un **triaje completo sobre el JSONL oficial ya descargado** (`data/raw/cdli_api/cdli_uruk_raw.jsonl`, SHA-256 `b279a04d...`): metadatos físicos (números de museo, excavación, cuadrícula y dimensiones en mm) + auditoría línea por línea de los **8 pares FDR de P04** y las **20 principales discrepancias Tier A de P01**. La inspección visual de fotos/lineart queda como verificación final en cuanto se active `chrome://inspect/#remote-debugging`.

---

## 1. Triaje físico y epigráfico de los 8 pares P04 (`q_FDR < 0.05`)

| # | Par | Museo / Colección | Excavación / Cuadrícula | Dimensiones (mm) | Diagnóstico de triaje |
|---|---|---|---|---|---|
| 1 | `P325217` (`CUSAS 01, 031`) ↔ `P325487` (`CUSAS 01, 032`) | `CUNES 50-11-001` vs. `CUNES 51-07-005` (Cornell) | — | **`58×46×11`** vs. **`61×44×22`** | **Dos tablillas físicas 100% distintas** (espesor doble: 11 mm vs. 22 mm, inventarios separados). Descarta duplicado de catálogo. Queda una dicotomía limpia para foto CDLI: **¿recibo gemelo real de ~3100 a.C. o error de copiar-pegar del ATF entre 031 y 032?** |
| 2 | `P003531` (`W 20274,033`) ↔ `P003587` (`W 20274,089`) | Iraq Museum (`IM —`) | **`W 20274`**, cuadrícula **`Nc XVII,1`** (ambas) | `96×69×21` vs. `86×62×19` | **Borrador/copia de archivo genuino** (`J_num=0.95`, `J_sign=0.73`). Excavadas juntas en la misma cuadrícula `Nc XVII,1` de Uruk; comparten la misma fórmula tripartita (`ZATU649`, `KU3~a ZABALAM~a AB2`, `SI4~a NE~a SZE~a GI`) que también aparece en `P003504 (W 20274,006)`. |
| 3–4 | `P005230` (`MSVO 1, 163`) ↔ `P005232` (`165`) ↔ `P005236` (`169`) | `Ashm 1926-0608` (Oxford) / `IM 055588` / `IM 055619` | `Ashm 1926, 608 / 607 / 648` (Jemdet Nasr) | `51×45×18` / `47×45×19` / `51×46×19` | **Clúster genuino de 3 tablillas "de bolsillo" (~50×45×19 mm)** con plantilla fija de frutales (`MA` higos, `HASZHUR` manzanas, colofón `|NI~a.RU|`). |
| 5 | `P006139` (`MS 2839`) ↔ `P006142` (`MS 2841`) | Schøyen Collection, Oslo | — | `103×75×20` vs. `102×78×22` | Dos grandes tablillas gemelas en formato (~102×76×21 mm) y extensión (21 vs. 20 líneas), cuentas paralelas del mismo lote de colección. |
| 6 | `P006376` (`CUSAS 01, 149`) ↔ `P325192` (`CUSAS 01, 153`) | `CUNES 51-01-100` vs. `CUNES 50-09-022` (Cornell) | — | `78×53×23` vs. `72×50×29` | Dos tablillas físicas distintas con cuentas paralelas de 12 vs. 9 líneas. |
| 7 | `P005163` (`MSVO 1, 096`) ↔ `P005164` (`MSVO 1, 097`) | `IM 055613` vs. `IM 055615` | `Ashm 1926,599` vs. `616+729` (Jemdet Nasr) | `94×60×17` vs. `64×61×18` | Par paralelo extenso en Jemdet Nasr (`J_sign = 0.62`, 38 vs. 27 líneas). |
| 8 | `P005438` (`MSVO 4, 36`) ↔ `P325759` (`CUSAS 01, 014`) | `IM 052557` (`Uq 2, 298`, Uqair) vs. `CUNES 51-10-025` | Distintas colecciones/sitios | `102×67×20` vs. `102×63×21` | **Falso positivo de listas de `1(N01)`:** signos casi disjuntos (`J_sign = 0.16`). Señal de ajuste para v2.1 (`J_sign >= 0.35`). |

---

## 2. Triaje línea por línea de las Top 20 Discrepancias Tier A (P01)

Al auditar el ATF completo de las 20 primeras discrepancias Tier A priorizadas por `outputs/errata_cdli.csv`, se separan limpiamente **8 errores aritméticos de escriba / posibles erratas CDLI de alta confianza**, **1 confirmación estructural exacta** y **11 estructuras no sumatorias**:

### A. Errores aritméticos de escriba / posibles erratas CDLI (alta prioridad visual)

| P-number | Designación / Sitio | Sistema | Cálculo verificado en ATF | Δ | Diagnóstico epigráfico |
|---|---|---|---|---|---|
| **`P006279`** | `MS 3887` (Umma, `76×48×17 mm`) | `S` | Anverso: col. 1 (`8×1`) + col. 2 (`10×1`) + **col. 3 (`1×1`)** = **19** vs. rev. `1(N14) 8(N01)` = **18** | `-1` | **Hallazgo cognitivo notable:** `col 1 + col 2 = 18`; el escriba literalmente omitió sumar la única línea solitaria de la columna 3. Todos los numerales limpios (Tier A). |
| **`P003706`** | `W 20423` (Uruk, `67×40 mm`) | `S`/`SE` | Anverso: col. 1 (`2+2+1+1+1 = 7`) + **col. 2 (`1`)** = **8** vs. rev. `7(N01)` = **7** | `-1` | **Exactamente el mismo patrón cognitivo que `P006279`:** `col 1` suma `7`, y la única entrada de `col 2` (`AN \|SZU2.EN~a\|`) quedó fuera del total. |
| **`P006395`** | `CUSAS 31, 118` (Umma) | `S` | Reverso: `1.a` exacto (`10 = 8+2`), `2.a` exacto (`10 = 5+5`), **`3.a` escribe `3(N14)=30` para `18+13 = 31`** | `-1` | Análogo a `P231788`: dos sub-casos hermanos cuadran al 100% y el tercero falla en `-1`. Fuerte candidato a error real de escriba (o `2(N01)` por `3(N01)` en `3.b2`). |
| **`P387736`** | `CUSAS 31, 022` (`76×48×16 mm`) | `S` | Anverso: `col 1` (`1.a..5.a = 5`, **`6.a` sin numeral!**) + `col 2` (`2+2 = 4`) = **9** vs. rev. `1(N14)` = **10** | `+1` | **`6.a` tiene signos (`UKKIN~a DA~a`) pero carece de `1(N01)`.** O el escriba olvidó imprimir el `1(N01)` en `6.a` al contar 6 casillas (`6+4=10`), o es una omisión en el ATF del CDLI. |
| **`P464165`** | `CUSAS 31, 082` | `S` | Intra-caso `4.a`: escribe `2(N14) 1(N01) = 21` vs. `4.b1..b5 = 5+2+1+6+6 = 20` (`Δ = +1`) | `+1` | **Doble anomalía:** además del `+1` en `4.a`, el propio editor del CDLI dejó nota `# expect 4.0.1.5 ?` en el reverso (`2405` escrito vs. `2415` esperado). |
| **`P003761`** | `W 20494,01` (Uruk, `108×82×25 mm`) | `S` | `col 2 1.a` exacto en `S` (`84 = 35+25+20+4`); **`col 3 1.a` escribe `3(N14) 5(N01) = 35` vs. `30+15 = 45`** | `-10` | Error exacto de `-1(N14)` en `S` (`35` en lugar de `45`). (P01 eligió `SE` por menor `|Δ|=-6`, pero `col 2` prueba que el sistema de la tablilla es `S`.) |
| **`P005422`** | `MSVO 4, 20` (Tell Uqair, `VAT 05299`) | `S` | Anverso: `5+2 + 2+2+2+2+2 = 17` vs. rev. `1(N14) 6(N01) = 16` | `-1` | Suma limpia de 7 partidas pequeñas que falla en exactamente `-1`. |
| **`P003504`** | `W 20274,006` (Uruk, lote `W 20274`) | `S` | Anverso: `7+1 + 4+1 + 5 = 18` vs. rev. `1(N14) 7(N01) = 17` | `-1` | Pertenece al **mismo archivo `W 20274`** que `P003531` y `P003587` (`ZATU649`, `KU3~a ZABALAM~a AB2`, `SI4~a NE~a GI SZE~a`). Revisar si `KU3~a` entra en el total o si hay `-1` real. |
| **`P257531`** | `CUSAS 01, 117` (`CUNES 50-08-073`) | `SE` | `rev 2.a`: `42 3/5` vs. `43 3/5` (falta acarreo `1(N05)`) | `-1` | Confirmado de Ronda 1. |

*(Nota: **`P231788`** de Ronda 1 (`rev 1.a` `6(N14)` por `7(N14)`, `Δ = -6`) está en el mismo bloque `off_by_one_wedge` Tier A de `errata_cdli.csv`, inmediatamente después del top 20 por orden de `|Δ|`.)*

### B. Confirmación exacta y estructuras no sumatorias (no son errores)

- **`P006198 (MS 2868)` (Umma):** **NO es error.** `rev c1 2` (`2(N48) 2(N34) 4(N14)`) suma **`3,984` exacto** igual al anverso (`22 N34 + 4 N14 = 3,984`), mientras `rev c1 1` (`1(N01) , ESZDA`) es una entrada independiente. Confirma `1(N48) = 10(N34)` en `SE`.
- **`P004430 (IM 074345)` (Uruk):** **Tabla de doble entrada (ledger cruzado):** las líneas `X.a..X.e` NO suman dentro del caso; el reverso totaliza cada categoría (`U4`, `NE~a`, `GUN3~a`, `GI6 GI`, `ZATU749~c`) a través de todos los casos del anverso.
- **`P003623`, `P004381`, `P004394`, `P004439`, `P006291`, `P005279`:** Casos donde `X.a` tiene `1(N01)` como cabecera de ítem/recipiente y `X.b/X.c` son partidas paralelas o clasificadores (no sumandos de `X.a`).
- **`P001391`, `P005481`, `P009452`:** Cuentas muy breves (1–2 líneas) donde el reverso probablemente registra una transacción distinta y no un total.
