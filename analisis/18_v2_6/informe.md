# Ronda 10: protocolo v2.6 (P10 y P08d)

Protocolo `protocolos/protocolos_v2_6.json`, sellado con SHA-256 `8da143ea…` en el commit `310b095`. GitHub recibió el sello el 2026-12-21 a las 22:01:30 UTC y los resultados de P10 (commit `610f3cb`) a las 22:01:45. P10 tarda seis segundos en ejecutarse.

## P10: las 72 cuentas que no cierran

Hasta la v2.5 decíamos que 25 de las 72 tenían «la forma de un error pequeño»: una cuña de más, una línea omitida. Nunca habíamos calculado cuántas tendrían esa forma por casualidad.

| Explicación | Cuentas que encajan | Esperadas por azar | p | Veredicto |
|---|---|---|---|---|
| Una cuña de más o de menos | 17 | 15,7 | 0,26 | sin exceso |
| Una línea de más o de menos | 15 | 13,7 | 0,34 | sin exceso |
| Totales parciales por signo o columna | 2 | 0,9 | 0,13 | no evaluable |
| Niveles de desglose | 2 | 0,7 | 0,13 | sin exceso |
| Fracción de referencia (Monaco 2005) | 0 | 0 | — | recuento |
| Partida `BA KI` fuera del total (Monaco 2005) | 0 | — | — | recuento |

- **48 de las 72 no encajan con ninguna.**
- Ninguna de las 72 contiene `BA KI`. Los textos anteriores señalaban esa convención como una causa pendiente de estudiar (D32).
- La regla de la fracción no explica ni la tablilla de la que Monaco la dedujo (P005386). Él deja fuera también un 1(N04) y nuestra regla no lo hace; estaba avisado en el protocolo.
- Sin las cinco tablillas que habíamos inspeccionado antes, los recuentos son 13 (13,7 esperadas) para una cuña y 12 (12,0) para una línea.

**Qué se puede concluir.** Con las sumas no se distingue un error del escriba de un reverso que simplemente no es el total del anverso. En las simulaciones previas, la prueba detectaba nueve de cada diez veces que hubiera diez líneas omitidas de verdad, así que probablemente hay menos. Sobre los errores de una cuña no dice casi nada: no los detectaba ni con veinte casos reales.

**Qué deja de poder decirse.** Que 25 de las 72 son errores pequeños. Que una cuenta concreta sea un error sigue siendo posible, pero hay que verlo en la tablilla.

## P08d: lectura por personas

La página está en `docs/lector/` ([en línea](https://dariodemh.github.io/protocuneiforme/lector/)), en español y en inglés. Usa las 53 tablillas de P08c en cuatro bloques. El primero tiene diez y lleva las tres que más interesan: P387744, P006250 y P004248. No envía nada: quien lee descarga un archivo y lo manda.

Cuando llegue una lectura:

1. Pedir permiso para publicarla y borrar el alias si la persona lo prefiere.
2. Guardarla en `analisis/18_v2_6/p08d/lecturas/`.
3. Ejecutar `python -m src.p08d --evaluar` y subir el resultado.

Todavía no hay ninguna.

## Desviaciones de v2.5

- **D32.** Los textos daban `BA KI` como causa posible de las discrepancias. Ninguna de las 72 lo tiene.
- **D33.** Las categorías de error de P01 se publicaron sin compararlas con el azar. P10 hace esa comparación.
- **D34.** Registrar la v2.6 obliga a modificar el verificador.

## Revisión antes del sello

Un revisor independiente encontró cinco fallos graves, trabajando solo con datos sintéticos. El primero: tal como estaba escrita, la prueba habría dado «una cuña de más» como hallazgo en más del 70 % de los corpus simulados sin que hubiera ninguna causa. Otro: el ensayo contaba la respuesta de P387744 justo antes de enlazar la página de lectura. Están corregidos; el detalle está en el campo `revision_adversarial` del protocolo.
