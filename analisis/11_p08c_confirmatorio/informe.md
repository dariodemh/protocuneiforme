# P08c (protocolo v2.3): lectura ciega confirmatoria — informe

**Pregunta.** ¿Pueden dos lectores automáticos aislados distinguir, en las fotos del CDLI, las erratas de transliteración de los errores del escriba?
**Respuesta pre-registrada.** No todavía: **la compuerta de validez no se superó, así que la prueba primaria es `no_interpretable`.**

## Cadena de custodia (comprobada por `python -m src.verify`)

| Paso | Commit |
|---|---|
| Borrador, revisión adversarial (3 rondas) | `e2a3848`, `37ec4c8` |
| Congelamiento v2.3 (`790bb74b…`, 14 archivos sellados) | `f58438e` |
| P01c sobre el corpus | `3ae2351` |
| Selección y hash de la verdad sellada (`d0cc5024…`) | `fe6c15c` |
| Lecturas (88 + enmienda D21) | `f778a72`, `1eda049`, `7847d2d` |
| Revelación y evaluación | `a9ea175` |

## Diseño en una línea

53 tablillas (6 discrepancias frescas, 15 previas, 20 controles, 12 sham), dos lectores `claude -p` aislados (Opus 5.5, Sonnet 5.5) sin herramientas ni contexto, una invocación por tablilla, con esqueletos sin cuentas, recortes a resolución nativa y glifos de Englund. Detalles en `protocolos/protocolos_v2_3.json` y en `revision_adversarial.md`.

## Resultados

| Criterio de la compuerta | Umbral | Resultado |
|---|---|---|
| Aislamiento | 0 violaciones | 0 ✔ |
| κ entre lectores | ≥ 0,6 | 0,81 (IC 0,73–0,87) ✔ |
| Exactitud en controles | ≥ 0,90 | A 0,82 (0,74–0,88); B 0,79 (0,68–0,87) ✘ |
| Cobertura en controles | ≥ 0,50 | A 0,61; B 0,35 ✘ |
| Controles con desviación concordante | ≤ 2/20 | 3/20 ✘ |
| Sham con cierre forzado | ≤ 1/12 | 0/12 ✔ |

- **E3 (primaria):** 0/5 discrepancias frescas positivas frente a 0/17 pseudo-discrepancias. `no_interpretable` por la compuerta.
- **E4:** frescas 6 indeterminadas; previas 14 indeterminadas y **1 errata candidata (P387744)**; controles 17 fieles y 3 con desviación concordante.
- **Sham:** ninguna de las 12 tablillas con una línea oculta de 1–2 unidades recibió desviaciones concordantes. Los lectores no fuerzan sumas.
- **Memoria:** sin foto, el lector A no dio ninguna cuenta con confianza alta o media. La prueba es poco informativa (abstención); B no se probó.
- **Declaración:** antes del congelamiento, el orquestador vio una miniatura de la foto de P004248 (sin contar numerales) para comprobar si las fotos llevaban rótulos. P004248 entró en el brazo fresco.
- **Sensibilidades:** solo confianza `alta`, sin las 29 fotos con escritura moderna y solo la primera pasada (D21): mismas conclusiones.

## Lectura exploratoria

- **P387744:** ambos lectores leen `1(N45)` en anverso 2 (ATF `2(N45)`), con lo que la cuenta cierra. Es la tercera pareja de lecturas ciegas que lo ve.
- **P004248** (fresca): los lectores evalúan 12 y 10 de 13 tokens y coinciden con el ATF salvo en una cuenta de B. El descuadre (Δ = −2) parece estar en la arcilla.
- **P006250:** sigue sin resolver (N01 dudosos en anverso 1.3 y 2.1).

## Coste

106 lecturas, 53 pases de etiquetas y 53 lecturas sin foto: ≈ 10,6 USD en el plan de Claude. 54 intentos perdidos por el límite de uso (HTTP 429, sin salida), documentados en `enmienda_D21.md`.
