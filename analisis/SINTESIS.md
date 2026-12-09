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
