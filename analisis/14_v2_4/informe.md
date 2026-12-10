# Ronda 8: protocolo v2.4 (P01d y P09)

Protocolo `protocolos/protocolos_v2_4.json`, sellado con SHA-256 `0286cf33…` en el commit `7f49e63`, antes de ejecutar nada sobre el corpus. Los resultados están en el commit `74c439b` sin modificar. `python -m src.verify --rerun` los reproduce byte a byte.

## En una línea

Corregir las fracciones de ŠE según Englund y la regla de colapso de subcasos **no cambia ninguna conclusión**:
- P01 sigue bien apoyado (274 ecuaciones frente a un máximo nulo de 226; p = 0,005).
- Las fracciones finas de ŠE **no se pueden verificar con la aritmética del corpus**: en 15 de las 16 ecuaciones donde aparecen, cualquier asignación de valores da el mismo resultado.

## P01d: recuento con las fracciones publicadas y sin colapsos espurios

| | P01c (v2.3) | P01d (v2.4) |
|---|---|---|
| Tablillas auditables / exactas / discrepancias | 201 / 127 / 74 | 201 / 129 / 72 |
| Grupos intra-caso auditables / exactos | 286 / 152 | 284 / 150 |
| Ecuaciones no triviales (A+H) | 274 | 274 |
| Nulo: media / máximo (200 tablas) | 146,3 / 225 | 147,3 / 226 |
| p | 0,004975 | 0,004975 (el mínimo posible) |
| Nivel A: observado / nulo medio / nulo máximo / p | — | 176 / 98,2 / 152 / 0,004975 |

**Veredicto pre-registrado: bien apoyado**, en el primario (A+H) y en el secundario de Nivel A.

Qué cambió y por qué:
- **D20 (pares de una sola hoja no colapsados).** Convierte en exactas exactamente las dos tablillas que v2.3 había señalado, y ninguna más.
  - P387747 (CUSAS 31, 059): anverso 7 × 1; reverso 3 + 2 + 2 y gran total 7.
  - P464156 (CUSAS 31, 070): anverso 11; reverso 5 + 5 + 1 y gran total 1(N14) 1(N01) = 11.
  - Las dos cierran como `L2g_sin_colapso_1hoja`. La predicción pre-registrada era «al menos P387747 y P464156».
- **D22 (fracciones de Englund).** No cambia el estado de ninguna tablilla completa. Hay 5 con fracciones finas: la única exacta (P005366) las cancela, y las 4 discrepancias no cierran ni con los valores del código ni con los publicados.
  - Dos grupos intra-caso que cerraban en v2.3 dejan de ser auditables, porque contienen signos sin valor publicado, que v2.4 retiró de la tabla:
    - P283918, anverso, caso 2: N16.
    - P325224, anverso, caso 1: N29~c.
  - Eso explica que las exactas suban en 2 (D20) y el total de ecuaciones no cambie (+2 tablillas, −2 grupos).
- **El nulo nuevo** impone el orden publicado de las fracciones con valores conmensurables. Su media sube un poco (146,3 → 147,3); el resultado no depende de él.

Descomposición sin nulo (`comparacion_v2_3.json`): D22 solo no mueve ninguna tablilla; D20 solo mueve las dos citadas.

## P09: ¿cierran mejor las cuentas con las fracciones publicadas?

**No evaluable por potencia, según la compuerta pre-registrada.**
- Hay 16 ecuaciones auditables que contienen alguna fracción fina: 5 tablillas completas y 11 grupos intra-caso. 3 cierran.
- **Solo una es sensible a los valores**, es decir, su cierre cambia según qué valor reciba cada signo: P325235, reverso, caso 1. La compuerta exigía al menos 5 ecuaciones sensibles en 3 tablillas.
- En las otras 15 el resultado no depende de los valores:
  - En 4 las fracciones aparecen igual en los dos lados y se cancelan (entre ellas, las 3 exactas: P005366, P325241 rev. caso 1, P325362 anv. col. 2 caso 11; y P006391 rev. caso 1, que no cierra).
  - Las 11 restantes son discrepancias que ninguna de las 360 asignaciones cierra (p. ej. P006396, anverso caso 1: la cabecera no lleva fracciones y las partidas sí, así que la diferencia es siempre −(N26 + N29)).
  - Una versión anterior de este informe decía que en las 15 las fracciones se cancelan; el verificador de hechos de la Ronda 8 mostró que no es así.

La Ronda 1 había afirmado, sin probarlo, que las fracciones «siempre se cancelan». La conclusión práctica se sostiene con una prueba formal, aunque el motivo es otro (casi siempre, descuadres que las fracciones no explican): **las fracciones finas de ŠE no se pueden verificar ni refutar con la aritmética de este corpus**. Sus valores dependen por completo de la literatura (Englund 2004a), no de este proyecto.

La única ecuación sensible es descriptiva, no una prueba. P325235 dice:

> 1.a = 1(N01) 4(N39~a) 1(N24) 1(N30~a) = 1.b1 [4(N39~a) 1(N24) 1(N26)] + 1.b2 [4(N39~a) 1(N24) 1(N28)]

- Cierra si N26 + N28 = 1/10 + N30a.
- Con los valores publicados no cierra: 1/15 + 1/20 = 7/60 frente a 1/10 + 1/30 = 8/60.
- Con los provisionales de v2.3 tampoco.
- Cierra con 6 de las 360 asignaciones (p. ej. N26 = N28 = 1/15, N30a = 1/30). Que una sola ecuación favorezca otra asignación no dice nada sobre los valores; puede deberse a una lectura, a una convención contable (Monaco 2005) o a un error del escriba.

Secundarios (todos con p = 1,0): Nivel A, solo tablillas completas, solo intra-caso, y sin N28~b ni N29~b. La predicción «T(publicada) es el máximo» no se cumple: T = 3 frente a un máximo de 4, por esa única ecuación. Al no superarse la compuerta, no tiene valor inferencial.

## Una corrección a lo publicado en v2.3

El manuscrito, la síntesis y el preámbulo del protocolo v2.4 citaban, a partir del verificador de hechos de la Ronda 7, que las fracciones finas aparecían en «8 ecuaciones exactas y 22 discrepancias» de P01c. **Esa cifra no se reproduce.**
- Contando ecuaciones de P01c (tablillas e intra-caso) con algún signo fino (N16, N26–N30 y variantes), salen **5 exactas y 13 discrepancias**.
- Con todos los signos marcados como provisionales en ŠE (incluidos N24~b y N37), salen 6 y 15.
- No sabemos cómo se obtuvo la cifra de 8 y 22. El protocolo congelado la conserva como cita atribuida; los demás documentos se corrigen.

## Revisión adversarial y desviaciones

Dos rondas de revisión antes del sello, sin ejecutar nada sobre el corpus. La primera encontró 4 bloqueantes, todos incorporados:
1. La primera versión de la lectura sin colapso sumaba cabecera y partidas.
2. La compuerta de P09 no garantizaba que p ≤ 0,05 fuera alcanzable.
3. El criterio «Nivel A» de v2.0 no era lo que calculaba el código.
4. Un nulo con denominadores cualesquiera habría sido más fácil de superar.

La segunda ronda no encontró bloqueantes.

- **D23.** `src/verify.py` se modificó para registrar v2.4, y por eso da una advertencia en v2.3. El código sellado es recuperable; el verificador cita `37ec4c8`, primer commit con ese contenido, idéntico al de `f58438e`, que es el que cita el protocolo.
- **D24.** Todas las p de P01, P01c y P01d se calculan con los Niveles A y H juntos, aunque el texto de v2.0 decía «Nivel A». P01d añade el secundario de Nivel A con su propio nulo (176 frente a un máximo de 152): la conclusión no depende de esa diferencia.
- **D21** (espera entre reintentos de los lectores). No aplica a v2.4, que no hace lecturas. Es un requisito para cualquier lectura futura.

## Límites

- La L1 heredada de v2.0 se prueba sobre las entradas crudas y, en una cara con subcasos verdaderos, suma cabecera y partidas. Se conserva por comparabilidad; el nulo la paga igual.
- D20 supone que los pares X.a/X.b de una sola hoja pueden ser partidas paralelas. La lectura alternativa solo se usa si la principal no cierra.
- N28~b = 1/20 y N29~b = 1/25 no tienen respaldo explícito en Englund. Como P09 no es evaluable y D22 no mueve ninguna tablilla, ninguna conclusión depende de ellos.
