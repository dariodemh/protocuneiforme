# Ronda 2 — Ejecución de Protocolos Congelados v2.0 (`P01`–`P04`) sobre el Corpus CDLI Completo

- **Protocolo congelado:** `protocolos/protocolos_congelados.json` v2.0.0 — SHA-256 `7d5959a17be8dcfe2184a56778aa591c883078ad5162a0d4eee664037efa523a` (commit previo a corrida: `76b1178`, 11/11 pruebas calibradas en verde).
- **Snapshot CDLI:** `6d39080fff8e72365f5173e52d33603186da763b31e4bcb426b8a32a10416873` (`7,417` bloques ATF, `6,642` administrativas, `42,109/42,109` líneas parseadas = **0.000% pérdida**).
- **Regla de disciplina:** Ningún parámetro ni hipótesis de v2.0 se modificó tras observar los resultados. Todos los artefactos metodológicos detectados post-corrida se documentan abiertamente abajo y quedan en cola para una futura versión **v2.1** y para auditoría independiente de **Claude Opus (Abogado del Diablo)**.

---

## 0. Resumen Ejecutivo (Escala de Evidencia)

| Protocolo | Resultado | Escala | Métrica principal | Diagnóstico honesto |
|---|---|---|---|---|
| **P01** Auditoría Aritmética Interna | **PASA** | `bien_apoyado` | **255** ecuaciones exactas no triviales (168 Tier A) vs. nulo **140.03** (máx. 212), **p = 0.004975** | Señal aritmética robusta en L1/L1c/L2/L3 + intra-caso. Taxonomía explícita de 227 discrepancias (`outputs/errata_cdli.csv`). |
| **P02** Cadenas de Consolidación | **NO PASA** | `negativa` | **12** enlaces observados vs. nulo **21.96**; puntaje rareza **86.80** vs. **154.42** (**p = 0.991**); **0 pares FDR < 0.05** | **Resultado negativo claro.** Sin fallback de signos de tablilla, las cadenas escalares `reverso → anverso` no superan el azar. |
| **P03** Estructura de Signos | **PASA (con salvedad)** | `artefacto_metodologico` | **193** signos replicados (`193` post-numerales, **`0`** pre-numerales) | **Confundido por convención ATF (`numeral , signo`).** Además, los top PMI son tokens de paréntesis `(SIGN ... )a` partidos por espacio. Rediseñar en v2.1. |
| **P04** Copias, Borradores y Duplicados | **PASA** | `bien_apoyado` | **8** pares sobreviven BH FDR (`q < 0.05`) sobre `803,266` pares del mismo periodo | Descubre un par archivo real en Uruk lote `W 20274`, un gemelo idéntico `CUSAS 01, 031/032` y un trío de plantillas en Jemdet Nasr; 1 par (`P005438↔P325759`) es artefacto de listas de `1(N01)`. |

---

## 1. Protocolo P01 — Auditoría Aritmética Interna (`bien_apoyado`)

Salida completa: `outputs/arithmetic_audit.json` y `outputs/errata_cdli.csv`.

- **Cobertura administrativa:** `6,642` tablillas administrativas (`775` no administrativas/`>>Q` excluidas).
- **Tablillas con anverso y reverso auditables:** `201` (`115` Tier A limpias, `86` Tier H con `#` legible).
  - Exactas: **`108 / 201` (`53.7%`)** — `68` en Tier A (`59.1%`), `103` no triviales.
  - Discrepancias: `93`.
- **Ecuaciones intra-caso (`X.a = Σ X.b…`, ≥2 hojas):** `286` auditables → **`152` exactas (`53.1%`)** (`104` en Tier A), `134` discrepancias.
- **Desglose por estructura:** `L1: 101`, `L1c: 4`, `L2: 2`, `L3: 1`, `intra_case: 152`.
- **Desglose por sistema:** `SE: 174`, `S: 80`, `GAN2: 4`, `S': 2`, `B: 0` (confirma Ronda 1: B no tiene sumas intactas).
- **Nulo de especificidad (200 tablas aleatorias con orden estricto de signos):**
  - Observado: **`255`** ecuaciones no triviales (`33` estrictamente informativas con acierto nulo ≤ 5%).
  - Nulo: media **`140.03`**, máximo **`212`** → **`p = 0.004975`** (supera 200/200 tablas nulas).
- **Taxonomía de discrepancias (227 totales entre tablilla + intra-caso):**
  - `off_by_one_wedge`: `36`
  - `small_unit_error`: `12`
  - `missing_or_extra_entry`: `32`
  - `carry_or_base_error`: `3`
  - `multi_account_or_non_summing_reverse`: `40`
  - `unexplained_or_possible_cdli_erratum`: `104`

### Hallazgo puntual en inspección de discrepancias: `P006198 (MS 2868)` (Umma)
P01 clasificó `P006198` como `off_by_one_wedge` (`obv = 3984`, `rev = 3985`, `Δ = +1`). Al inspeccionar el ATF línea por línea:
- Anverso: `8+8+3+2+1 = 22(N34)` + `4(N14)` = **`3,984`** en `SE`.
- Reverso: `c1 1: 1(N01) , ESZDA` (`= 1`, entrada independiente/vasija) + `c1 2: 2(N48) 2(N34) 4(N14) , NUNUZ~a1 NE~a` = `2×1800 + 2×180 + 4×6` = **`3,984` exacto**.
- **Conclusión:** No es un error de escriba ni una errata CDLI, sino una estructura `subtotal_parcial_en_reverso` (`rev_line == Σ obv` junto a una línea no sumatoria en el reverso) que además aporta una confirmación independiente adicional de `1(N48) = 10(N34) = 1800` en `SE`. Candidata a modelarse como `L2b` en v2.1.

---

## 2. Protocolo P02 — Cadenas de Consolidación Entre Tablillas (`negativa`)

> **Nota de v2.5 (D26):** esta lectura está superada. La prueba por pares no podía dar positivo y la global no tenía potencia suficiente: P02 es `no_evaluable_potencia`. Ver `analisis/17_v2_5/informe.md`.

Salida completa: `outputs/consolidation_chains.json`.

- **Universo probado:** `664` pares compatibles de tablillas `(fuente → destino)` dentro del mismo estrato `(proveniencia, periodo, sistema)` con magnitud ≥ 10 y ≥ 1 signo compartido a **nivel de entrada** (sin fallback de tablilla).
- **Resultados globales frente a 1,000 permutaciones intra-estrato:**
  - Enlaces escalares observados: **`12`** vs. media nula **`21.96`** (`p = 0.994`).
  - Puntaje ponderado por rareza (`-log2 P(v) + IDF`): **`86.804`** vs. media nula **`154.420`** (**`p = 0.991`**).
  - Pares multi-entrada (≥ 2 magnitudes): **`1`** (`P464182 → P006064`, valores `18` y `30` con `SZE~a`) vs. media nula **`0.16`** (`p = 0.152`, no significativo).
  - **Pares individuales con BH FDR `q < 0.05`:** **`0`** (el mejor par, `P006144 → P006377`, valor `24` con `GAL~a, SANGA~a`, tiene `p_exact = 0.02`, que tras corregir por `664` pares compatibles da `q = 1.0`).

### Diagnóstico del resultado negativo (¿por qué observado < nulo?)
1. **Asimetría de magnitud y signo entre caras:** En todos los estratos principales la mediana del reverso supera a la del anverso (Uruk III Warka: `48 vs 36`; Jemdet Nasr: `71 vs 52`; Larsa: `251 vs 90`). Las líneas de reverso de ciertos productos (p.ej. `SZE~a`) concentran totales grandes; al permutar valores de reverso entre todos los signos del estrato, totales más pequeños de otras entradas caen sobre `SZE~a` y generan *más* coincidencias fortuitas con el anverso que en los datos reales.
2. **Escasez de reversos intactos firmados:** Solo sobreviven `43` nodos de reverso intactos ≥ 10 con signos en Uruk III Warka, `50` en `uncertain`, `29` en Uruk IV Warka y `29` en Umma. Con esa densidad archivística fragmentaria, los pares madre-hija escalares (si existieron) son estadísticamente indetectables por coincidencia de totales simples.
3. **Conclusión honesta:** Bajo el protocolo congelado v2.0, la hipótesis P02 **no se sostiene (`negativa`)**.

---

## 3. Protocolo P03 — Diferenciación Estructural de Signos (`artefacto_metodologico` / Rediseñar en v2.1)

Salida completa: `outputs/sign_networks.json`.

- **Cifra bruta:** Sobre `6,642` administrativas (excluyendo `775` léxicas/`>>Q`/sellos), `193` signos (incluidos `8` compuestos `|...|`) superan `|z| > 3.0`, `q_FDR < 0.05` en train (80%) y replican dirección + `p < 0.05` en held-out (20%).
- **Autocrítica crítica (Abogado del Diablo interno):**
  1. **Artefacto de serialización ATF:** Los `193` signos replicados son **100% post-numerales (`193 post`, `0 pre`)**. En el formato ATF del CDLI para proto-cuneiforme, la regla editorial escribe casi universalmente `<NUMERALES> , <SIGNOS>` (`EN~a`: 0 antes, 732 después; `SZE~a`: 0 antes, 703 después). Por tanto, la prueba "antes vs. después del numeral" **no separa cabeceras de productos**, sino que mide la convención de transcripción del CDLI.
  2. **Artefacto de paréntesis en PMI:** Los top pares PMI (`('EN~a)a', 'SZUBUR)a')`, `('(BU~a', 'A)a')`, `('(3(N57)', 'DA~a)a')`) son fragmentos de agrupaciones parentéticas `(SIGN1 SIGN2)a` del ATF partidas por espacio en `parse_case_tokens`.
- **Acción para v2.1:** (a) Parsear agrupaciones `( ... )a` como unidades sin romperlas por espacio; (b) reemplazar la prueba "antes vs. después del numeral" por métricas no triviales de rol estructural: **orden relativo tras la coma**, **cabecera de sub-caso `X.a` vs. hoja `X.b`**, y **colofón/reverso vs. anverso**.

---

## 4. Protocolo P04 — Copias, Borradores Paralelos y Duplicados (`bien_apoyado`)

Salida completa: `outputs/copies_audit.json`.

Sobre `1,618` tablillas administrativas con ≥ 3 entradas numéricas (`803,266` pares del mismo periodo probados), **`8` pares sobreviven BH FDR (`q < 0.05`)**:

| Par | Designaciones | Periodo | Categoría | `J_line / J_num / J_sign` | `q (FDR)` | Evaluación preliminar |
|---|---|---|---|---|---|---|
| `P325217` ↔ `P325487` | `CUSAS 01, 031` / `032` | Uruk III | `exact_duplicate_candidate` | `1.00 / 1.00 / 1.00` | `0.0000` | **Reverso 100% idéntico carácter por carácter.** Prioridad visual #1 en CDLI: ¿gemelo administrativo o duplicado/copy-paste de catálogo? |
| `P003531` ↔ `P003587` | `W 20274,033` / `089` | Uruk III | `near_copy_or_draft` | `0.37 / 0.95 / 0.73` | `0.00037` | **Hallazgo genuino de archivo:** ambas del mismo lote de excavación `W 20274` (Uruk), 19 vs. 18 entradas, mismos subcasos (`5 = 1+1+3`) y secuencias (`KU3~a ZABALAM~a AB2`, `SI4~a NE~a SZE~a GI`). |
| `P005232` ↔ `P005236` | `MSVO 1, 165` / `169` | Uruk III | `shared_template_parallel` | `0.60 / 0.60 / 0.67` | `0.0031` | **Plantilla paralela de Jemdet Nasr** (`Ashm 1926`): misma secuencia frutal (`MA`, `HASZHUR`, `MA ZATU735~b`) y colofón `|NI~a.RU|`. |
| `P005230` ↔ `P005232` | `MSVO 1, 163` / `165` | Uruk III | `shared_template_parallel` | `0.50 / 0.50 / 0.67` | `0.0090` | Completa un **clúster de 3 tablillas** (`MSVO 1, 163 / 165 / 169`) en Jemdet Nasr. |
| `P006139` ↔ `P006142` | `MS 2839` / `2841` | Uruk III | `partial_numerical_echo` | `0.37 / 0.46 / 0.57` | `0.0000` | Cuentas paralelas extensas (21 vs. 20 líneas) en colección Schøyen; revisar en detalle. |
| `P006376` ↔ `P325192` | `CUSAS 01, 149` / `153` | Uruk III | `partial_numerical_echo` | `0.31 / 0.50 / 0.53` | `0.0000` | Cuentas paralelas en `CUSAS 01` (12 vs. 9 líneas). |
| `P005163` ↔ `P005164` | `MSVO 1, 096` / `097` | Uruk III | `partial_numerical_echo` | `0.23 / 0.38 / 0.62` | `0.0228` | Par consecutivo de Jemdet Nasr (38 vs. 27 líneas, `J_sign = 0.62`). |
| `P005438` ↔ `P325759` | `MSVO 4, 36` / `CUSAS 01, 014` | Uruk III | `partial_numerical_echo` | `0.07 / 0.84 / 0.16` | `0.0000` | **Falso positivo de lista `1(N01)`:** ambas tienen ~30 líneas de `1(N01)` con signos casi disjuntos (`J_sign = 0.16`). En v2.1 exigir `J_sign >= 0.35` o ponderar `p_num` por entropía de numerales. |

---

## 5. Pendientes inmediatos (post-reseteo de Claude CLI y triaje visual)

1. **Red-Teaming independiente con Claude CLI** (disponible tras el reseteo de sesión a las 02:40 America/Lima):
   - Ejecutar `python -m src.claude_redteam --step all` (Haiku clasifica las 20 principales discrepancias Tier A de P01 → Opus audita como Abogado del Diablo `P01`, `P02` y `P04`).
2. **Triaje visual en `cdli.earth`** (señal de priorización, nunca prueba epigráfica definitiva):
   - Lista de Ronda 1: `P231788`, `P257531`, `P006250`, `P325355`, `P005446`, `P003199`, `P006389`.
   - Añadidos de Ronda 2: **`P325217` + `P325487`** (gemelo exacto `CUSAS 01, 031/032`), **`P003531` + `P003587`** (borrador paralelo `W 20274`), y **`P006198`** (`MS 2868`, `3984 vs 3985`).
3. **Diseño de Protocolos v2.1** (solo tras el Red-Team de Opus):
   - Corregir parser de paréntesis `( ... )a`, rediseñar P03 (orden tras la coma / `X.a` vs `X.b` / reverso vs anverso), añadir estructura `L2b` en P01 y filtro `J_sign` en P04; evaluar apertura de `P05` y `P06` (comparación con `quipus`).
