# Ronda 7a: replicación de P01 en sala limpia

**Fecha:** 2026-12-09. **Qué es:** un agente sin contexto (Claude Opus 5.5) reimplementó la auditoría aritmética P01 a partir de **solo** el texto del protocolo congelado v2.0, la tabla metrológica congelada y el ATF crudo del CDLI. No tenía acceso a `src/`, `outputs/`, los tests ni los informes. Su código, salidas y decisiones están en `replica/`; la comparación tablilla por tablilla, en `comparacion.json` (`python analisis/10_replicacion_sala_limpia/comparar.py`).

## Por qué

Hasta aquí, todos los controles de P01 los había escrito el mismo autor que el código: los tests compartían sus interpretaciones. Una réplica independiente es el único juez que puede detectar un error en el que el autor y sus tests están de acuerdo.

## Resultado

| | P01 v2.0 | Réplica |
|---|---|---|
| Tablillas auditables (A / H) | 201 (115 / 86) | 208 (120 / 88) |
| Exactas | 108 | 129 |
| Discrepancias | 93 | 79 |

- **Nivel de daño: 201/201 de acuerdo** en las tablillas que ambas auditan. El parser y la clasificación de daño (la parte más propensa a errores) se reproducen por completo.
- Coinciden 106 exactas y 70 discrepancias. La réplica añade 7 discrepancias que v2.0 no audita.
- **23 tablillas que v2.0 llama discrepancia cierran exactas en la réplica.** En 21 la réplica ve una estructura L2 completa; en 2, L1c.
- 2 tablillas que v2.0 da por exactas no cierran en la réplica (P005335, P005339): son la variante de L2 que v2.0 sí implementa y la réplica, leyendo el texto literalmente, no.

## El hallazgo: L2 estaba implementada a medias

En casi todas las 23, P01 v2.0 informaba **Σ reverso = 2 × Σ anverso** (72 frente a 144, 3 frente a 6, 7 frente a 14). Es la firma de un reverso que da subtotales **y** el gran total. Ejemplo, P005379 (MSVO 3, 68), sistema ŠE:

```
anverso   3(N14) SAG · 2(N19) · 2(N14) · 3(N14) · 2(N19)      = 72
reverso   col. 1: 8(N14) SZE~a = 48;  4(N19) = 24                (subtotales por tipo de cereal)
          col. 2: 1(N45) 2(N14) SZE~a GAL~a … = 72               (gran total = 48 + 24 = anverso)
```

El protocolo congelado define L2 como "subtotal + gran total en reverso". El código v2.0 (`src/arithmetic_audit.py`, `_check_tablet_structures`) solo implementa una variante: una línea del reverso igual a Σ anverso **y otra** igual a la suma del resto del reverso (P005335 tiene esa forma). La forma canónica, en que el gran total es a la vez Σ anverso y Σ de los subtotales, no se detectaba.

**Consecuencias.**
1. `outputs/errata_cdli.csv` (v2.0) contiene unas 20 "discrepancias" que son cuentas correctas. Casi todas tienen la categoría `missing_or_extra_entry`.
2. El veredicto de P01 no cambia de signo: el error hacía el recuento **conservador** (menos cuentas exactas).
3. Un experimento de lectura ciega construido sobre v2.0 habría buscado erratas en tablillas sin ningún error aritmético: de las 10 discrepancias "frescas" que P08c habría usado sin la corrección, 4 cierran en L2 (P005379, P006082, P387747, P387751). Una quinta (P325452) cierra en L1c como tablilla completa, aunque su discrepancia intra-caso persiste.
4. La variante de v2.0 también contaba como ecuación **no trivial** un anverso de una línea que el reverso repite dos veces (D19).

Corrección: **P01c** (`src/p01c.py`, protocolo v2.3, desviaciones D18 y D19), sin modificar el código sellado de v2.0/v2.1.

## Límites de la independencia

- La tabla metrológica que la réplica podía leer (`analisis/01_metrologia/tablas_verificadas.json`) contiene, además de los valores, resúmenes de resultados y los P-numbers de los controles positivos de la Ronda 1. El replicador lo declaró y dice no haber ajustado ninguna regla a ellos (`replica/DECISIONES.md`, D00). Para futuras réplicas, valores y resultados deben ir en archivos separados.
- La réplica no implementó la parte intra-caso (X.a = Σ X.b) ni el modelo nulo; solo la comparación de tablilla completa.
- Lo que la réplica identifica como mayor riesgo de desacuerdo, la definición de laguna de superficie, resultó no importar en este corpus: toda exclusión vino de daño numérico duro.
