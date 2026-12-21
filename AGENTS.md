# AGENTS.md — Orquestación Multiagente (Google Antigravity + Claude Code CLI)

Guía operativa para ejecutar `proto_cuneiforme` en **Laptop RTX 5060 + 24 GB RAM** siguiendo el estándar de protocolos congelados, modelos nulos y reporte honesto de resultados negativos.

## 1. Matriz de Modelos (Eficiencia y Rigor)

| Rol / Fase | Motor asignado | Interfaz | Responsabilidad exacta |
| :--- | :--- | :--- | :--- |
| **Cómputo de permutaciones y grafos** | **CPU en paralelo + 24 GB RAM (o PyTorch CUDA)** | Python local | 100% de los modelos nulos (P01e: 10.000 tablas; P02: 1.000 permutaciones), parsing ATF y grafos bipartitos a costo \$0 en tokens. |
| **Orquestación, descargas y navegador** | **Gemini 4 Hydrogen** | Antigravity | Descarga el corpus de la API de cdli.earth (`run_pipeline.py --step fetch`), corre `run_pipeline.py`, verifica `pytest` y prueba `docs/index.html` en navegador local. |
| **Ingeniería Python / Parsers / UI** | **Claude Sonnet 5.5** | Claude Code CLI | Extiende `atf_parser.py` (casos raros de ATF/sub-casos), añade análisis nuevos en módulos propios (el código sellado no se edita) y pule el lector web `docs/index.html`. |
| **Triaje masivo de erratas y candidatos** | **Claude Haiku 5.5** | Claude Code CLI | Clasifica en lote posibles erratas de transliteración del CDLI vs. errores aritméticos reales (`src/claude_redteam.py`). |
| **Revisión visual de tablillas/lineart** | **Gemini 4 Neon** | Antigravity | Cuando una tablilla aparece en una cadena de consolidación o error aritmético, inspecciona su fotografía/lineart oficial en `cdli.earth` para verificar que el signo en la arcilla coincida con el ATF. |
| **Diseño estadístico y Red-Team ("Abogado del Diablo")** | **Claude Opus 5.5** | Antigravity / Claude CLI | (1) Revisa y aprueba `protocolos/protocolos_congelados.json` antes de congelar el SHA-256; (2) audita los hallazgos intentando destruirlos con explicaciones alternativas (sesgo de colección, signos genéricos, falsos positivos por colisión de números pequeños). |

## 2. Prompt Maestro para Google Antigravity (Agent Manager — Hydrogen)

```text
Actúa como orquestador principal de `proto_cuneiforme` (hardware: Laptop RTX 5060 + 24 GB RAM).
Lee `AGENTS.md` y `README.md`. Respeta estrictamente la disciplina de protocolos congelados: NINGÚN archivo sellado se edita y NINGUNA hipótesis puede modificarse después de correr el corpus principal sin documentar una versión nueva del protocolo.

FASE 0 — VERIFICACIÓN Y CONGELAMIENTO (Hydrogen + Claude Opus 5.5):
1. Instala `requirements.txt` y corre `pytest -v`. No avances si falla algún test.
2. Invoca a **Claude Opus 5.5** vía CLI para auditar `protocolos/protocolos_congelados.json`, `src/metrology.py` y el modelo nulo de `src/consolidation.py` (asegurando que no haya fugas estadísticas ni colisiones triviales con números pequeños como 1, 2, 10).
3. v2.0–v2.6 ya están congelados: no vuelvas a ejecutar `freeze`. Una versión nueva lleva su propio archivo de protocolo, su `freeze-vX.Y` en `src/protocol_lock.py` y su registro en `src/verify.py`.
4. Sube el sello a GitHub (`git push`) ANTES de ejecutar nada sobre el corpus. Así la fecha del servidor prueba el orden (D27).

FASE 1 — INGESTA DEL CORPUS CDLI (Hydrogen):
1. Ejecuta `python run_pipeline.py --step fetch` y después `--step parse`. No uses `cdli-gh/data`: superó su cuota de Git LFS. `python -m src.verify` dice si la descarga es el snapshot sellado (`6d39080f…`).
2. Verifica cuántas tablillas de `Uruk IV` y `Uruk III` se parsearon correctamente en `outputs/parsed_tablets.json` y cuántas líneas fallaron el parser ATF.
3. Si más del 5% de las líneas numéricas válidas no parsean, delega a **Claude Sonnet 5.5** (`claude -p ... --model claude-sonnet-5-5`) el ajuste de `src/atf_parser.py` y agrega tests de regresión en `tests/test_core.py`.

FASE 2 — AUDITORÍA ARITMÉTICA Y CONSOLIDACIÓN (Hydrogen + Local Compute):
1. Corre `python run_pipeline.py --step audit` (P01: aritmética interna anverso vs. reverso + `outputs/errata_cdli.csv`).
2. Corre `python run_pipeline.py --step consolidation` (P02: búsqueda de cadenas entre tablillas + 1,000 permutaciones nulas con corrección Benjamini-Hochberg FDR).
3. Corre `python run_pipeline.py --step networks` (P03: grafos bipartitos y PMI de signos).

FASE 3 — RED-TEAMING Y VERIFICACIÓN VISUAL (Haiku 5.5 -> Opus 5.5 -> Gemini 4 Neon):
1. Ejecuta `python -m src.claude_redteam` (Haiku 5.5 filtra lotes -> Opus 5.5 audita como Abogado del Diablo los top 20 candidatos de consolidación y las top 20 posibles erratas del CDLI).
2. Para las top 10 tablillas sobrevivientes, usa **Gemini 4 Neon** + el navegador de Antigravity para abrir `https://cdli.earth/artifacts/<P_NUMBER>` y contrastar el lineart/foto de arcilla contra la transliteración ATF.
3. Ejecuta `python run_pipeline.py --step web`, levanta `python -m http.server 8080 -d docs` para verificar el lector interactivo y deja todo listo para `python deploy_hostinger.py`.

REGLA DE HONESTIDAD CIENTÍFICA: Si P02 (cadenas entre tablillas) no supera el modelo nulo tras corrección FDR, reporta el resultado negativo con total prominencia —un resultado nulo bien probado vale tanto como uno positivo.
```

## 3. Estado del proyecto (leer antes que las fases)

Las fases de la sección 2 describen cómo se operó el proyecto y ya se ejecutaron. Para trabajo nuevo:

- Lo vigente está en `README.md`; la bitácora, en `analisis/SINTESIS.md`.
- `python -m src.verify --rerun` comprueba sellos y reproduce los análisis (varios minutos; requiere el corpus).
- Un lector ciego nunca se lanza desde este repositorio: recibiría este archivo y dejaría de ser ciego (P08c).
- Las cifras de la web salen de archivos versionados: `python run_pipeline.py --step web`, `python -m src.build_reader_v23` y `python paper/build.py`. No se escriben a mano.
- Las lecturas humanas de P08d se guardan en `analisis/18_v2_6/p08d/lecturas/` con permiso de quien las hizo y se evalúan con `python -m src.p08d --evaluar`.
- Textos públicos: frases cortas y directas, sin rayas largas ni frases de efecto, y sin negritas en medio del párrafo.
- Una figura que diga mostrar un nulo muestra los valores del nulo, nunca una simulación de aspecto parecido (D25).

## 4. Sub-Prompt para Claude Opus 5.5 (Auditoría Pre-Congelamiento de Fase 0)

```bash
claude -p "Revisa protocolos/protocolos_congelados.json, src/metrology.py y src/consolidation.py antes de congelar el SHA-256. Verifica: (1) si las conversiones de Englund para S, B, ŠE y GAN2 tienen algún caso borde peligroso; (2) si el modelo nulo de consolidación controla adecuadamente la frecuencia de números redondos (10, 60, 120) y signos ultra-frecuentes; (3) qué controles positivos y negativos sintéticos debemos añadir a tests/test_core.py." --model claude-opus-5-5
```
