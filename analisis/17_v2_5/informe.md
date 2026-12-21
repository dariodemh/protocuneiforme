# Ronda 9: protocolo v2.5 (P01e y P02c)

Protocolo `protocolos/protocolos_v2_5.json`, sellado con SHA-256 `fefd2e2b…` en el commit `60c5953`. **GitHub recibió el sello el 2026-12-21 a las 21:07:15 UTC y los resultados (commit `c001f41`, sin modificar) a las 21:15:10.** Es la primera versión del proyecto cuyo orden puede comprobar un tercero (D27).

Esta ronda no busca hallazgos nuevos: mide lo que las pruebas anteriores podían ver.

## En una línea

- **P01 queda más firme:** ninguna de 10.000 tablas aleatorias alcanza las 274 ecuaciones (máximo 248; p = 0,0001).
- **P02 queda más débil:** deja de ser un «negativo» y pasa a **no evaluable por potencia**. No había forma de que los pares salieran significativos, y la prueba global tampoco tenía potencia suficiente. Lo que sí se puede afirmar es una cota: hay como mucho 12 cadenas del tipo buscado.

## P01e: 10.000 tablas nulas

| | Niveles A + H | Solo Nivel A |
|---|---|---|
| Observado | 274 | 176 |
| Nulo: media / mínimo / máximo | 146,1 / 116 / 248 | 97,5 / 79 / 159 |
| Tablas que alcanzan lo observado | 0 de 10.000 | 0 de 10.000 |
| p | 0,0001 (el mínimo posible) | 0,0001 (el mínimo posible) |

- **Predicciones.** (1) D30 no cambia nada: se cumple, y más allá de lo predicho, porque la corrección no altera ningún grupo de ninguna tablilla del corpus. (2) p ≤ 0,005: se cumple. (3) Se dijo que algunas tablas podían alcanzar lo observado por parecerse a la publicada: ninguna lo hizo.
- **Las tablas nulas que más se acercan son las que más se parecen a la publicada.** De las veinte más altas, las veinte tienen N14 = 10 en S, 17 tienen además N14 = 6 en ŠE y 12 tienen N45 = 60 en ŠE. La más alta (248) acierta cinco factores publicados: N14 y N34 en S; N14, N45 y N34 en ŠE. Esta lectura es descriptiva.
- **Límite.** Es la misma comparación que P01d sobre el mismo corpus: afina la p, no la confirma de forma independiente.

### Tamaño del efecto

116 de las 274 ecuaciones cierran con las 200 tablas de P01d, así que suman lo mismo a los dos lados. Sin ellas quedan **158 frente a una media nula de unas 30** (máximo 132 en 10.000 tablas): unas cinco veces más. El recuento bruto (274 frente a 146) hacía parecer el efecto mucho menor. La distribución completa está en `nulo_10000.json`, y la de las 200 tablas originales, con el motivo de sus dos jorobas, en `analisis/16_nulo_p01d/`.

## P02c: qué podía detectar P02

**A. Pares.** Con el suelo de p que P02 impone a cada par, BH necesitaba 309 pares significativos a la vez, de 664. Hubo 12 enlaces. «0 pares tras BH» no informa de nada: **no evaluable por potencia** (D26). Era una deducción y se conocía antes del sello.

**B. Prueba global.** Se plantaron K cadenas verdaderas en el corpus barajado y se aplicó el P02 congelado, con sus 1.000 permutaciones:

| K cadenas plantadas | 0 | 2 | 5 | 8 | 10 | 12 | 14 | 16 | 20 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|
| Potencia (base nula) | 0,045 | 0,1 | 0,265 | 0,455 | 0,57 | 0,685 | 0,805 | 0,85 | 0,965 | 1,0 |

- La tasa de falsos positivos es correcta: 0,045 (IC 0,024–0,083).
- **K80 = 14.** El criterio fijado exigía 12 o menos, así que el veredicto es **`no_evaluable_potencia`**, por poco margen y como se esperaba. Con 12 cadenas la potencia es 0,685 (IC 0,618–0,745).
- En ninguna de las 4.800 réplicas, ni siquiera con 60 cadenas plantadas, salió significativo un solo par.
- Sobre el corpus tal cual (descriptivo) harían falta 30 cadenas añadidas.

**Lo que sí se sostiene es la cota por recuento.** Toda cadena con total idéntico y signo compartido es, por definición, un enlace de P02. Hay 12 enlaces, luego hay **como mucho 12 cadenas de ese tipo entre 664 pares compatibles**. Cuáles de esos 12, si alguno, son cadenas de verdad es algo que esta estadística no puede decir: tendría que decirlo un especialista leyendo las tablillas.

**C. ¿Por qué hay menos enlaces que en el nulo?** Sigue **sin explicación**. El déficit es real como dato (12 frente a 21,8; p inferior = 0,013), pero la asociación entre valor y conectividad no lo explica (p = 0,68 frente a permutaciones con los mismos 12 enlaces). Tampoco lo explicaba la otra hipótesis probada antes del sello, que los reversos repitan partidas de su propio anverso.

## Desviaciones de v2.4

| | Qué se encontró | Consecuencia |
|---|---|---|
| D25 | La figura 2 del ensayo dibujaba una campana simulada, no el nulo de P01d; en la figura 4, dos cifras de GAN2 no eran las del archivo | Figuras con los valores reales |
| D26 | «0 pares tras BH» de P02 era prácticamente el único resultado posible | Pasa a no evaluable |
| D27 | En v2.0–v2.4, sello y resultados llegaron a GitHub en el mismo push | Declarado; desde v2.5 el código exige publicar el sello antes |
| D28 | La Ronda 1 ya había comparado las tablas con un nulo sobre el mismo corpus antes de congelar P01 | Declarado en los límites |
| D29 | El snapshot y cinco análisis solo se verificaban en Windows, por los finales de línea | Corregido; una descarga nueva da el mismo hash |
| D30 | `b1` se confundía con el padre de `b10` | Corregido en P01e; no afecta a ninguna tablilla |
| D31 | Registrar v2.5 obliga a modificar el verificador | Advertencia declarada |

## Revisión adversarial

Dos rondas antes del sello, solo con datos sintéticos. Cuatro bloqueantes, todos en las reglas de lectura de P02c y no en el cálculo. Los más graves: la primera regla para la parte C habría declarado «explicado» un déficit puramente casual en 57 de 92 simulaciones, y la segunda versión, en el 73 %. La regla final lo hace en el 4,7 %. Detalle en el campo `revision_adversarial` del protocolo.
