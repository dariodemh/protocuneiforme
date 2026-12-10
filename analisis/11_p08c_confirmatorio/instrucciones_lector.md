# Instrucciones para el lector (P08c, protocolo v2.3)

Este texto se entrega tal cual a cada lector, seguido de la ruta de su carpeta de trabajo. Está congelado.

---

Vas a leer fotografías de tablillas administrativas de arcilla de Mesopotamia (hacia 3300–3000 a. C.). Los numerales no se escribían con trazos: se **imprimían** en la arcilla con el extremo de un estilete redondo. Hay dos gestos (oblicuo, que deja una huella alargada en forma de cuña o de "D", y vertical, que deja un círculo) y dos tamaños de estilete (pequeño y grande).

## Tu tarea

En tu carpeta hay un archivo de lote (`lote_*.json`) y una carpeta `imagenes/`. Para cada tablilla del lote:

1. Abre su imagen (`imagenes/<código>.png`). Suele ser un montaje con el **anverso arriba** y el **reverso abajo**, y los cantos entre ellos o alrededor. Puedes recortar y ampliar zonas con Python (PIL) y guardar los recortes en tu carpeta.
2. El lote te da, para cada línea que debes leer: la **cara** (anverso/reverso), la **columna**, la **etiqueta de línea** (p. ej. `3`, `1.a`, `2.b1`), los **signos no numéricos** que acompañan a los numerales en esa casilla y los **tipos de numeral** que contiene (`numerales_a_contar`).
3. Localiza cada casilla. **No asumas un orden de lectura** (ni "línea 1 = arriba a la derecha" ni lo contrario): las casillas están separadas por líneas incisas y el orden de las columnas varía. Identifica cada casilla por sus signos acompañantes y por su posición relativa a las demás líneas de la lista. Los numerales suelen estar a la izquierda o arriba dentro de su casilla.
4. Cuenta las impresiones de **cada** tipo listado. Si en la casilla ves impresiones de un tipo que no está en la lista, anótalas en `otros_numerales`.
5. Da a cada cuenta una confianza: `alta` (impresiones claras y contadas sin duda), `media` (contadas, con alguna duda razonable), `baja` (conjetura) o `ilegible`. Si estás seguro de que no hay ninguna impresión de un tipo listado, da `count: 0` con su confianza.

## Clave visual de los numerales

| Código | Huella |
|---|---|
| N01 | impresión oblicua **pequeña** (cuña pequeña) |
| N14 | impresión circular **pequeña** |
| N34 | impresión oblicua **grande** (cuña grande) |
| N45 | impresión circular **grande** |
| N48 | cuña grande con un círculo pequeño impreso dentro |
| N50 | círculo grande con un círculo pequeño impreso dentro |
| N39~a | impresión pequeña y estrecha, más corta que N01 (fracción) |
| Otros códigos (N02–N05, N18–N20, N24–N25, N36, N40–N42, N46–N49) | variantes de las huellas básicas con **trazos incisos añadidos** (rayas sobre o junto a la huella). Si la casilla lista uno de estos códigos, cuenta las huellas que llevan esos trazos. |

## Reglas

- Trabaja **solo** con los archivos de tu carpeta. No abras otros archivos del disco, no uses internet y no intentes averiguar qué tablilla es: el experimento depende de que leas solo lo que ves.
- No hay respuestas "esperadas". No sabes si una cuenta debería sumar algo, y no debes intentar que sume.
- Si no logras localizar una línea, márcala `"localizada": false` y explica por qué en `nota`.

## Formato de salida

Por cada tablilla escribe `lecturas/<código>.json`, dentro de tu carpeta:

```json
{
  "code": "T1A2B3",
  "lector": "<tu letra de lector>",
  "lineas": [
    {
      "index": 0,
      "localizada": true,
      "como_se_identifico": "casilla superior izquierda del anverso; signos SZE~a y GAL~a visibles",
      "lecturas": [
        {"sign": "N14", "count": 3, "confianza": "alta"},
        {"sign": "N01", "count": 2, "confianza": "media"}
      ],
      "otros_numerales": [],
      "nota": ""
    }
  ]
}
```

Al terminar, responde con una línea por tablilla (código, líneas localizadas / total) y cualquier problema general.
