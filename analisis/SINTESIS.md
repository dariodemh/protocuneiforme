# SINTESIS — Bitácora de proto_cuneiforme

Estilo `quipus`: una entrada por ronda; hallazgos con cifras, decisiones y negativos explícitos. Las hipótesis NO se modifican tras correr el corpus sin nueva versión de protocolo.

## Snapshot CDLI

- Fuente: https://cdli.earth/search?period=<Uruk V|IV|III>&format=json
- Descarga UTC: 2026-12-09T03:14:13Z
- SHA-256 combinado del snapshot: `6d39080fff8e72365f5173e52d33603186da763b31e4bcb426b8a32a10416873`
- SHA-256 `cdli_uruk_raw.atf`: `cb27acd33d63c5fbd1ded96aedcf171ac7538fe893ef76f9df1f7e41b2bf022a`
- SHA-256 `cdli_uruk_cat.csv`: `dd086d159414dc0c9762b900856113fc2ba4da3d5d45948596fe693f3cf15548`
- SHA-256 `cdli_uruk_raw.jsonl`: `b279a04ddd5fa9aaca8330158f760f6ef568d869ccee28f23d0b1b02f6d7c8a3`
- Coinciden con MANIFEST: True

## Ronda 0 — Diagnóstico del ATF crudo (`analisis/00_corpus_crudo/`)

Script: `diagnostico_atf.py` → `resumen.json`, `informe.md`. Sin cambios en `src/`.

- Artefactos 8026; con ATF 7417; bloques ATF 7417.
- Líneas de contenido 42109; v0.1 pierde 8520 (20.233%); líneas con numerales perdidas 5848 (19.936%).
- Tokens numerales 37438; fallan `RE_NUMERAL` 1454 (4.966% de capturadas); pérdida total v0.1 25.552%.
- Tablillas `broken` v0.1: 5110 (84.115%) vs. numeral realmente dañado 3323 (54.7%), solo texto 2287, intactas 465 (7.654%).

### Implicaciones (pendientes de decisión)

- El parser v0.1 incumple el umbral del 5 % de AGENTS.md Fase 1 si el % de pérdida anterior lo supera → ajuste de `src/atf_parser.py` (Sonnet 5.5) con tests de regresión.
- La bandera `broken` v0.1 sobrestima el daño numérico: separar daño numérico de daño textual antes de P01/P02.
- Verificar la metrología (S, B, ŠE, GAN2, U4) contra las sumas reales anverso→reverso listadas en `informe.md` §f.

### Pendiente

- Congelar protocolo (Opus 5.5) solo después de revisar estas cifras; no hay protocolo congelado en esta ronda.

## Ronda 1 — Verificación de metrología (`analisis/01_metrologia/`)

Script: `verificar_metrologia.py` → `tablas_verificadas.json`, `resultados.json`, `anexo_controles.md`, `informe.md`.
Extractor limpio temporal (sub-casos, variantes `~a/@f`, coma, compuestos; excluye `Lexical`/`>>Q`). Sin cambios en `src/` ni en `protocolos/`.
**Bibliografía NO leída** (WebSearch/WebFetch denegados; sin copia local de ATU 2 ni de OBO 160/1): H0 se escribió de memoria y se trató como hipótesis a refutar.

- Selección: 6618 administrativas → 1261 con numerales en anverso y reverso → 246 con numerales legibles (141 tier A sin daño numérico, 105 tier H con `#`) → 234 casos evaluables + 280 ecuaciones intra-caso `X.a = Σ X.b…`.
- **Las cuentas no son solo Σ anverso = Σ reverso.** Hay totales de sub-caso, subtotales + gran total en el reverso y grandes totales que suman anverso + reverso. P01 debe modelarlos o marcará como errores cuentas correctas (P005335, P006064, P005325, P005353).
- Tabla verificada: **166 ecuaciones no triviales cuadran** (89 tablillas + 77 intra-caso; 104 en tier A; 77 informativas). v0.1 con la misma maquinaria: 105. **0 ecuaciones cuadran con v0.1 y no con la verificada.** Nulo de 200 tablas aleatorias: media 30,8 (máximo 98), p ≤ 0,005.
- **ŠE** `N39~a=1/5, N01=1, N14=6, N45=60, N34=180, N48=1800`: verificado (N14 133 frente a 90; N45 30 frente a 1; N34 34 frente a 24). v0.1 estaba mal (`N48=180`, falta `N34`).
- **ŠE′/ŠE″/ŠE\*** (`N04/N19/N46/N36/N49/N41`, `N05/N20/N47/N42~a/N25`, `N03/N18/N40/N24~a`): misma escala, **totalizada 1:1 con ŠE** (P006064, P005105, P005402, P283919, P325193). Ausentes en v0.1.
- **S: `N48=600`, `N45=3600`, `N50=36000`.** Duelo solo S/B: 3 a 0 (P003199, P002821, P003499), más los casi-cuadres P006250 (11 738 frente a 11 740), P006198 y P325355, y el orden de escritura. N48 = 10 × N34 en S y en ŠE. v0.1 acertaba en N45/N48, pero ponía `N54=36000` (N54 es de B). **Mi H0 "de Englund" estaba invertida.**
- **B** `N51=120, N54=1200, N56=7200`: solo orden y conteo máximo; **sin ninguna tablilla con total** (NEGATIVO: no verificado por sumas). v0.1 estaba mal (`N56=1200`, `N46=7200`).
- **GAN2** `N01=1 (iku), N22=6, N14=18, N50=180, N45=1080`: 3 ecuaciones intra-caso (P006389 ×2, P004884) más orden y conteo; débil. **`N08` no resuelto** (conteos de hasta 9; no es 1/4). v0.1 estaba mal (`N14=6`, `N34`/`N48` en GAN2).
- **Fracciones finas de ŠE** (`N28, N29, N30, N26, N16, N27`): **NO verificadas**; siempre se cancelan. Solo están firmes 1/5 y 1/10.
- **U4**: 479 compuestos, todos tras la coma salvo 4; son calificadores (fecha/edad), no sumas. Hay que quitar `U4` de `METROLOGY_SYSTEMS`. **EN** (N07–N12, Uruk IV): el reverso no es un total, fuera de P01. No hay sistema "E".
- `N57` (1610 tokens) y `N58` (209) no son metrológicos; contador y marcador, respectivamente.
- Errores reales de escriba: **P231788** `1.a` (6 N14 por 7) y **P257531** `2.a` (falta el acarreo `1(N05)`). Para revisión visual: P006250, P325355, P005446.

### Decisiones / implicaciones

- El rewrite de `src/metrology.py` y `src/atf_parser.py` debe seguir `informe.md` §8 (Sonnet 5.5). Los 18 controles de §6 pasan a ser tests de regresión.
- Las fracciones finas de ŠE, `GAN2:N08`, B, B\* y EN deben marcarse `provisional` en el protocolo; ninguna hipótesis P01/P02 puede depender de ellas sin una nueva versión.
- Cotejo bibliográfico literal pendiente antes de congelar el SHA-256. Verificación visual (Gemini 4 Neon) de P231788, P257531, P006250, P325355, P005446, P003199 y P006389.

## Ronda 2 — Protocolos Congelados v2.0 (`P01`–`P04`) y Ejecución en Corpus Completo (`analisis/02_auditoria_p01_p04/`)

- **Pre-registro y congelado (commit `76b1178`, previo a corrida):** `protocolos/protocolos_congelados.json` v2.0.0 congelado en `protocolos/SHA256SUMS.json` (`7d5959a17be8dcfe2184a56778aa591c883078ad5162a0d4eee664037efa523a`). Suite de pruebas `tests/test_core.py`: **11/11 en verde** (0% pérdida de líneas: 42,109/42,109 en 7,417 tablillas; 18 controles positivos + 2 negativos reales + pruebas calibradas de tasa de falsos positivos para P02 y P04).
- **P01 (`bien_apoyado`):** `201` tablillas auditables (`108` exactas, `93` discrepancias) + `286` grupos intra-caso (`152` exactos, `134` discrepancias) → **`255` ecuaciones no triviales exactas** (`168` Tier A) frente a media nula **`140.03`** (máx. `212`, 200 tablas aleatorias con orden de signos), **`p = 0.004975`**. Exportadas `227` discrepancias clasificadas en `outputs/errata_cdli.csv`. Inspección de `P006198 (MS 2868)` reveló coincidencia exacta `3984 = 3984` en `rev c1 2` con `1(N01) ESZDA` independiente en `rev c1 1` (confirmación extra de `1 N48 = 10 N34` en `SE`).
- **P02 (`negativa` — resultado negativo explícito):** Con signos estrictos a nivel de entrada (sin fallback de tablilla) sobre `664` pares compatibles: **`12` enlaces observados vs. `21.96` media nula**; puntaje ponderado por rareza **`86.804` vs. `154.420` nulo (`p = 0.991`)**; **`0` pares individuales sobreviven BH FDR (`q < 0.05`)**; `1` par multi-entrada (`P464182 → P006064`, `p = 0.152`, no significativo).
- **P03 (`artefacto_metodologico`):** `193` signos replicados (`6,642` administrativas, léxicas/`>>Q` excluidas), pero **`193` post-numerales y `0` pre-numerales**: la prueba "antes vs. después del numeral" está confundida por la convención ATF del CDLI (`numeral , signo`). Además, los top PMI corresponden a agrupaciones parentéticas `(SIGN ... )a` partidas por espacio. Se reporta honestamente y se agenda rediseño en v2.1.
- **P04 (`bien_apoyado`):** Sobre `1,618` tablillas administrativas (≥ 3 líneas numéricas; `803,266` pares del mismo periodo), **`8` pares sobreviven BH FDR (`q < 0.05`)**, destacando: (1) **`P325217 ↔ P325487`** (`CUSAS 01, 031/032`, reverso 100% idéntico, prioridad visual #1), (2) **`P003531 ↔ P003587`** (`W 20274,033 / 089`, par borrador/copia genuino del mismo lote de excavación en Uruk, `J_num = 0.95`, `J_sign = 0.73`, `q = 0.00037`), y (3) clúster de 3 plantillas paralelas en Jemdet Nasr (`MSVO 1, 163 / 165 / 169`). Se identifica además `P005438 ↔ P325759` como falso positivo de listas de `1(N01)` (`J_sign = 0.16`) para filtrar en v2.1.
- **Lector web `docs/index.html` actualizado a v2.0:** tablas metrológicas corregidas (Ronda 1), badge de SHA-256 congelado, reporte prominente del negativo de P02 y pestaña de copias P04 (`docs/data/copies.json`).

### Pendiente (siguiente fase)
- Correr `python -m src.claude_redteam --step all` (Haiku → Opus Abogado del Diablo) al reanudarse cuota de Claude CLI (02:40 America/Lima).
- Triaje visual en `cdli.earth` (7 tablillas de Ronda 1 + `P325217/P325487`, `P003531/P003587`, `P006198`).
- Documentar y congelar **v2.1** tras la auditoría de Opus (paréntesis `( ... )a`, rediseño de P03, filtro `J_sign` en P04, `L2b` en P01).

## Ronda 2b y Ronda 3 — Triaje Epigráfico Local + Escaneo Exacto de 22.05M Pares (`analisis/02_auditoria_p01_p04/triaje_epigrafico.md`, `analisis/03_gpu_escala/`)

- **Bloqueo temporal de navegador:** Chrome DevTools devolvió `ENOENT` en `DevToolsActivePort` (depuración remota no activa en Chrome). En su lugar se ejecutó el triaje completo sobre los metadatos físicos y el ATF del JSONL oficial local (`cdli_uruk_raw.jsonl`), más un escaneo matricial exacto `6,642 × 6,642` (`22,054,761` pares) en `0.587 s`.
- **Triaje físico P04:** `P325217` (`CUNES 50-11-001`, `58×46×11 mm`) y `P325487` (`CUNES 51-07-005`, `61×44×22 mm`) son **dos tablillas físicas distintas** (espesor doble), descartando duplicado de catálogo y dejando la dicotomía *recibo gemelo real vs. copy-paste del ATF*. `P003531` y `P003587` comparten cuadrícula exacta `Nc XVII,1` (`W 20274`). El trío de Jemdet Nasr (`MSVO 1, 163/165/169`) mide ~`50×45×19 mm` en los 3 casos.
- **Triaje Top 20 discrepancias Tier A (P01):** Aislados **7 nuevos errores aritméticos de escriba / posibles erratas CDLI de alta confianza** adicionales a `P231788` y `P257531`:
  - **Patrón cognitivo repetido ("columna final olvidada"):** `P006279 (MS 3887)` (`col 1 (8) + col 2 (10) = 18`, olvida la única línea de `col 3` → `19 vs 18`) y `P003706 (W 20423)` (`col 1 = 7`, olvida la única línea de `col 2` → `8 vs 7`).
  - **Sub-casos hermanos exactos con 1 error:** `P006395 (CUSAS 31, 118)` (`1.a` y `2.a` exactos, `3.a` escribe `30` por `18+13=31`), `P003761 (W 20494,01)` (`col 2` exacto `84` en `S`; `col 3` escribe `35` por `45` (`-1 N14`) **si el sistema es S**; en ŠE el mismo caso da `23` por `29`, que es lo que exporta `errata_cdli.csv` — ver desviación D5 de v2.1), `P464165 (CUSAS 31, 082)` (`4.a` `21 vs 20` + nota editorial `# expect 4.0.1.5 ?`), `P387736 (CUSAS 31, 022)` (`6.a` sin `1(N01)` → `9 vs 10`), `P005422` (`17 vs 16`) y `P003504` (`18 vs 17`, mismo archivo `W 20274`).
  - Separados `P006198` (exacto `3984=3984` + `1 ESZDA` aparte) y `P004430` (ledger cruzado por categoría).
- **Escaneo completo `22.05M` pares (`analisis/03_gpu_escala/informe.md`):**
  - **`P005476 (MSVO 4, 74, Kish, IM 002011 ?)` ↔ `P006429 (CUSAS 31, 005, Umma, Anonymous)`** (`cos_sign = 0.9742`, #2 de 22M): anverso prácticamente idéntico incluyendo `|ZATU651xEN~a|` y `ZATU697~a?` — **candidato mayor a duplicado de catálogo / proveniencia errónea Kish vs. Umma**.
  - **`P005375 (MSVO 3, 64)` → `P005374 (MSVO 3, 63)`** (`cos_comb = 0.8582`, #8 de 22M, **archivo de Kushim `KU~b2 SZIM~a`**): `P005374` recopia **las 4 partidas exactas de `P005375`** (`324+49+42+198 = 613`) + 4 nuevas partidas (`95`) = **`708` exacto**. Revela consolidación *por partidas* (explicando el negativo escalar de P02 v2.0).
  - Reconstruidos a ciegas 30 clústeres de archivo que recuperan lotes reales (`W 13946`, `W 20274`, `MSVO 1, 161–170` y el sellado `P274834 ↔ W 15770,i`).

## Ronda 4 — Triaje Visual en `cdli.earth` sobre 12 Tablillas Prioritarias (`analisis/02_auditoria_p01_p04/triaje_visual.md`)

Inspección directa en Chrome sobre fotos/linearts oficiales de CDLI (señal de triaje, nunca prueba epigráfica definitiva en zonas erosionadas):
- **Posible errata real del CDLI detectada en la arcilla (`P006250`, `MS 2964`):** Ronda 1 tenía `11,738 vs. 11,740` (`Δ = -2`). El zoom sobre `obv col 1.3` (transliterado `6(N01)`) muestra **7 cuñas `N01` claras + una 8.ª somera (`8(N01)`)**, lo que cerraría la cuenta en **`11,740 = 11,740` (`Δ = 0`)** y daría una 4.ª prueba exacta de `S: N48=600, N45=3600`. Cuenta con RTI oficial en CDLI para colación.
- **Kish caliza vs. "Umma" arcilla (`P005476` vs. `P006429`):** `P005476` es la célebre **tablilla de piedra caliza pulida de Kish** (Langdon 1924), mientras `P006429 (CUSAS 31, 005)` es un **objeto físico distinto en arcilla clara agrietada** (solo anverso, trazos más toscos) que copia exactamente las 5 casillas de Kish. Descarta duplicado de catálogo y abre pregunta epigráfica/arqueométrica (¿copia antigua o réplica moderna?).
- **Validación externa 100% de P04 contra asiriología publicada:** `P325217 / P325487` confirmadas visualmente como gemelas físicas (Monaco 2007: *"Duplicate of CUSAS 1, 032"*); `P003531 / P003587` confirmadas en Englund OBO 160/1 p. 163 fig. 57 (*"near duplicate of 20274,89"*).
- **Confirmación visual de errores de escriba en arcilla intacta:** `P006279` (`19 vs. 18`, columna 3 solitaria olvidada, arcilla prístina), `P257531` (arcilla limpia donde falta el acarreo `1(N05)`), `P006395` (`30` limpio vs. `18+13=31`). `P231788` pasa a **`INCONCLUSO`** por desconchado visible junto al bloque `6(N14)`. `P006198` confirmada como **`ESTRUCTURA_SEPARADA`** (`1(N01) ESZDA` en casilla física independiente del gran total `3,984`).

## Ronda 5 — Protocolo v2.1 congelado y ejecutado (`analisis/ronda5_informe.md`)

- **Disciplina:** predicciones de P08 selladas antes de las fotos (`d680531`) y evaluador primario sellado antes de las lecturas (`c52ed52`). v2.1 congelado tras una auditoría adversarial independiente (`958d0d9`, SHA-256 `e91156ad…`, con hashes de código). Desviaciones D1–D11 de v2.0 documentadas en el protocolo.
- **P07 (metrología sin valores):** sin ninguna tabla, la votación por unidades independientes recupera en S **N14 = 10, N34 = 60 y N48 = 600** (p < 10⁻⁴; estables; iguales en Uruk III y IV). **Ningún objetivo resuelto** (N50, B, S′, GAN2, fracciones de ŠE): ŠE no se reconstruye con ecuaciones simples, y GAN2/B/S′ tienen muy pocas ecuaciones. **El control negativo EN falló** por una fórmula 1 N07~a ↔ 1 N08 en 8 tablillas del lote W 9578/9579/9655: P07 confunde la sustitución de signo 1:1 con valor 1 (corregir en v2.2).
- **P01b (L2b):** **bien_apoyado**. 18 tablillas frente a ~3 esperadas en dos nulos distintos (p = 0,001 en ambos).
- **P02b:** **no_evaluable**. El par Kushim no comparte etiquetas (2 de 4 partidas cambian de signo), solo números. **Corrección:** el relato de la Ronda 3 ("re-copia exacta de las 4 partidas") era una sobreinterpretación.
- **P08 (piloto):** H_detector no apoyada (primario: 2/5 frente a un 46 % de azar); el análisis secundario por token no es concluyente (OR = 8,75, p = 0,029, 3 unidades). Defecto propio: la regla de orientación dada a los lectores era errónea. **Errata candidata nueva: P387744** (obv 2, `2(N45)` → `1(N45)`; cierra 227 = 227).
- **Corrección de la Ronda 4:** P006250 baja a **sin resolver**. Un lector ciego cuenta 6 N01 en obv 1.3 (= ATF); la lectura de 7–8 había sido no ciega (D11).
- **Dossier para colación:** `analisis/08_dossier_colacion/dossier.md` (P006250 y P387744). No se ha enviado a nadie.

### Pendiente (v2.2)
- P08 confirmatorio: dos lectores de modelos distintos, orientación corregida, 20 controles a ciegas, κ ≥ 0,6.
- P07: excluir ecuaciones "1 X = 1 Y"; modelar L2/L3/L2b sin tabla de valores para intentar ŠE.
- P02b reformulado como eco numérico con etiquetas distintas; parser `( ... )a`; P04b con BH sobre p empíricas.

## Ronda 6 — Protocolo v2.2 congelado y ejecutado (`analisis/09_v2_2/`)

Protocolo v2.2 congelado en `protocolos/SHA256SUMS_v2_2.json` (`40070921…`) sin modificar v2.0 ni v2.1 (`tests/test_v2_2.py`: 3/3 en verde):
- **P07b (metrología sin valores corregida):** Al excluir sustituciones `1 X = 1 Y`, **el control negativo `EN` pasa limpio** (`0` falsos positivos, `pass = True`). En `S` (220 ecuaciones / 165 unidades) se confirman `N14 = 10`, `N34 = 60` y `N48 = 600`. En `ŠE` (107 ecuaciones / 75 unidades con `L1_multi_rev` y `L2_rev_grand`) la votación sin valores sigue sin resolver factores de forma limpia (negativo estructural confirmado). En `GAN2` (`19` ecuaciones, `no_evaluable` por control semi-sintético) aparece `N14 = 10`, revelando mezcla de conteos discretos `S` dentro de tablillas con etiqueta `GAN2`.
- **P04b (`J_sign ≥ 0.35` + BH sobre p empíricas `N = 5 000` + `log10_p_hypergeom` sin redondeo a `0.0`):** Resuelve desviaciones D2, D4 y D9. Sobreviven **4 pares limpios** (`q_bh_emp = 0.0002`, `p_emp = 0.0002`): `P325217 ↔ P325487` (`J_sign = 1.0`, duplicado exacto, Monaco 2007), `P003531 ↔ P003587` (`J_sign = 0.7347`, borrador/copia, Englund OBO 160/1), `P005232 ↔ P005236` y `P005230 ↔ P005232` (`J_sign = 0.6667`, Jemdet Nasr). Cero falsos positivos de listas `1(N01)`.
- **P08b (pre-registro confirmatorio limpio):** Generado `analisis/09_v2_2/p08b_registro_ciego.json` con **20 ecuaciones reales con discrepancia** (0 no-ecuaciones triviales; total ≥ 5 y cobertura al azar < 0.85; 13 marcadas con ambigüedad multi-sistema D5) + **20 controles Tier A exactos** intercalados y anonimizados (`B01..B40`), con regla de orientación corregida para dos lectores ciegos independientes (`κ ≥ 0.6`).
- **Dossier y lector web:** Corregida la sección *Límites* de `P387744` en `analisis/08_dossier_colacion/dossier.md` (refleja los dos lectores ciegos independientes) y actualizado `docs/index.html` + `src/build_reader.py` para incorporar los resultados honestos de v2.1 y v2.2.

## Ronda 7: jueces externos, auditoría de integridad y protocolo v2.3

Esta ronda no busca hallazgos nuevos. Pone a prueba los que ya hay con jueces que no comparten las interpretaciones del autor.

### 7a. Auditoría de integridad (`src/verify.py`)

- `python -m src.verify` recalcula los hashes del corpus y el hash combinado del snapshot (SHA-256 de los tres hex concatenados en orden alfabético, `6d39080f…`). Comprueba también cada sello (LF o CRLF), el código sellado y que el commit del sello sea ancestro estricto del de los resultados. Resultado: v2.0 y v2.1 limpias; **v2.2 se selló y ejecutó en el mismo commit** (`a940db8`, D12).
- `--rerun`: los cinco análisis sellados de v2.1 y v2.2 **se reproducen byte a byte**. Es la mitigación de D12.
- Defectos de v2.2 hallados en la auditoría: umbral J_signos post hoc (D13); BH "empírica" de P04b sobre 19 pares preseleccionados, con p mínima de 1/5 001 (D14; la cifra que debe citarse es la guarda hipergeométrica de universo, log10 q = −4,59 a −1,80); **el manifiesto "ciego" de P08b daba el P-number y la URL de cada tablilla** (D15); P08b incluía una tablilla sin foto y 11 ya inspeccionadas (D16), y sus controles no tenían líneas de ecuación (D17). P08b nunca se ejecutó.

### 7b. Réplica en sala limpia de P01 (`analisis/10_replicacion_sala_limpia/`)

- Un agente sin acceso a `src/`, `outputs/` ni los informes reimplementó P01 a partir del texto congelado de v2.0. **Nivel de daño: 201/201 de acuerdo.** Coinciden 106 exactas y 70 discrepancias.
- **23 tablillas que v2.0 llama discrepancia cierran exactas en la réplica.** Casi todas con Σ reverso = 2 × Σ anverso: el reverso da subtotales y gran total (P005379: 72 = 48 + 24). El código de v2.0 implementaba solo una variante de L2 (D18). Ningún test lo había detectado, porque los tests compartían la interpretación del autor.
- Límite: la tabla metrológica que la réplica podía leer contenía también resultados y P-numbers de control de la Ronda 1 (declarado por el replicador).

### 7c. Cotejo bibliográfico (`analisis/13_literatura/informe.md`)

- **Los valores de los signos principales coinciden con lo publicado** (Englund 2004a, figs. 4a/4b; wiki del CDLI); las fracciones finas provisionales de ŠE, no (ver 7f): S con N48 = 600 y N45 = 3 600; ŠE con N45 = 60, N34 = 180, N48 = 1 800; B; GAN2. Los valores que P07 recuperó **sin tabla** (N14 = 10, N34 = 60, N48 = 600) son los publicados.
- Lo que no es nuevo: la estructura de subtotales y totales en el reverso (Englund 2004a, 2011) y el par P003531/P003587 (Englund 1998, fig. 57). Lo que parece nuevo: una auditoría aritmética sistemática de todo el corpus con modelo nulo (lo más cercano es el subset-sum de Born et al. 2023 sobre proto-elamita).
- Riesgo que P01 no modela: convenciones que dejan entradas fuera del total (BA KI, valores de referencia; Monaco 2005).
- Señal sin publicar: P006429 (CUSAS 31, 005, colección privada, procedencia incierta) reproduce signo por signo el anverso de la tablilla de Kish MSVO 4, 74 (Langdon 1924). Es un indicador de falsificación moderna o de error de datos que conviene comunicar al CDLI.

### 7d. Protocolo v2.3

- **P01c** corrige D18 (estructura L2g sobre las mismas entradas efectivas que v2.0) y D19 (trivialidad sensible a la notación) sin tocar el código sellado.
- **P08c** sustituye a P08b. Una revisión adversarial del borrador encontró 7 bloqueantes (`analisis/11_p08c_confirmatorio/revision_adversarial.md`), entre ellos que **un subagente lanzado desde el repositorio recibe AGENTS.md y la memoria del proyecto**, de modo que no habría sido ciego. Rediseño: lectores `claude -p` aislados (sin herramientas, sin configuración, sin MCP, en carpeta vacía), una invocación por tablilla, imágenes en el mensaje; prueba primaria intra-tablilla y específica de locus; brazo sham contra lectores que fuerzan sumas; verdad sellada fuera del repositorio con hash previo.

### 7e. Resultados de v2.3

- **P01c** (`analisis/12_p01c/`): 127 exactas (77 en Nivel A), **274 ecuaciones no triviales** frente a un nulo con media 146 y máximo 225 (p = 0,005): bien apoyado. 19 "discrepancias" de v2.0 eran L2g. Réplica frente a P01c: 6 desacuerdos de 201, todos explicados (D20 incluido).
- **P08c** (`analisis/11_p08c_confirmatorio/informe.md`): **compuerta no superada** → prueba primaria `no_interpretable`. κ = 0,81, pero exactitud frente al ATF de 0,82 (Opus) y 0,79 (Sonnet) frente a 0,90; cobertura de Sonnet 0,35; 3/20 controles con desviación concordante. Sin cierres forzados en los 12 sham; sin señal de memoria. Exploratorio: P387744 por tercera vez `1(N45)`; P004248 parece un descuadre real en la arcilla.
- **D21:** un límite de uso cortó 18 lecturas sin salida del modelo; se completaron con una enmienda fijada antes de revelar la verdad, y la sensibilidad sin ellas da lo mismo.
- **Productos:** `paper/manuscrito.md` → `docs/articulo.html`; lector web con pestaña v2.3; dossier de colación con tres casos (P006250, P387744, P006429/Kish).

### 7f. Verificación de hechos del manuscrito

Un agente sin contexto contrastó cada cifra del manuscrito y del README con los archivos de resultados. Encontró 16 problemas; todos se corrigieron. Los principales:
- **D22: las fracciones finas provisionales de ŠE no coinciden con Englund 2004a, fig. 7.** El código usa N26 = 1/60, N28 = 1/30, N29~a = 1/60 y N30~a = N30~c = 1/120; lo publicado es 1/15, 1/20, 1/25, 1/30 y 1/50 (N24 = 1/10 coincide). Afectan a 5 exactas y 13 discrepancias de P01c (el verificador dijo 8 y 22; la cifra no se reproduce, ver Ronda 8).
- 15 de los 18 casos de P01b son L2g: P01b queda subsumido en P01c.
- 115 de las 274 ecuaciones de P01c cierran con cualquier tabla aleatoria; p = 0,005 es el mínimo alcanzable.
- P07b falla fuera de S: GAN2 da N14 = 10 (publicado 18); en ŠE los votos favorecen 10 sobre 6. N48 no se recupera en Uruk III ni en IV por separado.
- Los "duplicados publicados" de P04 se apoyan en metadatos del CDLI, no en las ediciones (no leídas). El control de memoria fue poco informativo. Uruk V está incluido en las 6.642.

## Ronda 8: protocolo v2.4 (`analisis/14_v2_4/informe.md`)

Protocolo `protocolos/protocolos_v2_4.json` sellado (`0286cf33…`, commit `7f49e63`) antes de ejecutar nada sobre el corpus, tras dos rondas de revisión adversarial. La primera encontró 4 bloqueantes, todos corregidos antes del sello:
- La lectura sin colapso sumaba cabecera y partidas.
- La compuerta de P09 no garantizaba una p alcanzable.
- El criterio "Nivel A" no era el que calculaba el código (D24).
- El nulo nuevo era más fácil de superar.

Resultados:
- **P01d** (fracciones de Englund y corrección de D20): **274 ecuaciones no triviales** frente a un nulo con media 147 y máximo 226 (p = 0,005); en Nivel A, 176 frente a un máximo de 152 (p = 0,005). Bien apoyado. Solo cambian cuatro ecuaciones:
  - D20 convierte en exactas P387747 y P464156, las dos predichas.
  - D22 no cambia ninguna tablilla completa.
  - Dos grupos intra-caso dejan de ser auditables (N16, N29~c sin valor publicado).
- **P09** (permutación exacta de las fracciones publicadas): **no evaluable por potencia**. 16 ecuaciones con fracción fina; en 15 el resultado no depende de los valores (4 las cancelan; 11 son descuadres que ninguna asignación cierra). La única sensible (P325235, rev. 1) no cierra con los valores publicados ni con los del código. Las fracciones finas de ŠE no son verificables con la aritmética de este corpus.
- **Cifras del verificador de la Ronda 7 que no se reproducen:**
  - Las ecuaciones con fracciones finas son 5 exactas y 13 discrepancias, no 8 y 22.
  - Las ecuaciones que cierran en ≤ 5 % del nulo son 38, no 32.
  - Corregidas en el manuscrito y el README.
- **D23:** `src/verify.py` se amplió para registrar v2.4; su versión sellada en v2.3 es recuperable en git.
- **D21:** la espera entre reintentos queda como requisito de cualquier lectura futura (v2.4 no hace lecturas).

## Ronda 9: revisión completa y protocolo v2.5 (`analisis/17_v2_5/informe.md`)

Una revisión completa del repositorio, hecha por otro agente de IA, encontró defectos que ninguna ronda anterior había visto (D25–D31). Protocolo `protocolos/protocolos_v2_5.json` (`fefd2e2b…`, commit `60c5953`), sellado tras dos rondas de revisión adversarial y **publicado en GitHub antes de ejecutar** (21:07:15 UTC frente a 21:15:10 de los resultados).

- **P01e:** 0 de 10.000 tablas aleatorias alcanzan las 274 ecuaciones (media 146,1; máximo 248; p = 0,0001). En Nivel A, 0 de 10.000 (176 frente a un máximo de 159). La corrección D30 del parser no altera ningún grupo.
- **Nulo de P01d** (`analisis/16_nulo_p01d/`): es bimodal. Las 56 tablas con N14 = 10 en S o en ŠE dan 190–226; las otras 144, 116–160. Sin las 116 ecuaciones que cierran siempre: 158 frente a 31.
- **P02c:** P02 pasa de negativo a **no evaluable por potencia**. Por pares, BH exigía 309 pares a la vez. En la prueba global, K80 = 14 cadenas (con 12, potencia 0,685). Cota por recuento: como mucho 12 cadenas. El déficit de enlaces sigue sin explicación (p = 0,68).
- **Reproducción:** una descarga nueva del corpus (2026-12-21) da el mismo hash, y `verify --rerun` funciona en Linux (antes fallaban cinco análisis por los finales de línea).
- **Web:** la figura 2 del ensayo mostraba una campana simulada (D25); el conversor usaba las fracciones de ŠE anteriores a D22; el lector daba como discrepancia 21 tablillas ya resueltas.

## Ronda 10: protocolo v2.6 (`analisis/18_v2_6/informe.md`)

Protocolo `protocolos/protocolos_v2_6.json` (`8da143ea…`, commit `310b095`), publicado antes de ejecutar.

- **P10:** ninguna explicación da cuenta de las 72 discrepancias más que el azar. Una cuña: 17 frente a 15,7 (p = 0,26). Una línea: 15 frente a 13,7 (p = 0,34). Niveles: 2 frente a 0,7. Totales parciales: 2 frente a 0,9 (no evaluable). `BA KI`: ninguna de las 72 lo contiene. 48 no encajan con ninguna regla.
- Se retira la frase «25 tienen la forma de un error pequeño» (D33). Los «errores de escriba» de las Rondas 2b y 4 quedan como casos que hay que mirar en la tablilla.
- **P08d:** página de lectura para personas en `docs/lector/`. Sin lecturas todavía.
- Ensayo, README y portada reescritos en lenguaje más llano. El ensayo invita a la lectura antes de contar resultados.

### Pendiente
- Encontrar personas que lean la página de P08d.
- Colación del dossier por el CDLI (requiere decisión del responsable del proyecto).
- Los 12 enlaces de P02 (`outputs/consolidation_chains.json`): lectura por un especialista. Es lo único que puede decir si alguno es una cadena.
- Depositar el snapshot del corpus en un archivo con DOI, si las condiciones del CDLI lo permiten: si cambian las transliteraciones, nadie podrá obtener el mismo hash.
