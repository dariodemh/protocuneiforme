---
title: "Auditar la contabilidad más antigua: aritmética exacta, protocolos congelados y lectura ciega en el corpus proto-cuneiforme del CDLI"
subtitle: "Informe técnico · versión de trabajo"
lang: es
date: 2026-12-09
---

## Resumen

{{RESUMEN_ES}}

**Abstract.** {{ABSTRACT_EN}}

## 1. Introducción

Las tablillas proto-cuneiformes de Uruk IV–III (c. 3350–3000 a. C.) son el registro contable más antiguo que se conserva. Casi todas son administrativas: listas de cantidades de cereal, animales, personas o tierras, con totales en el reverso. Sus numerales no son una sola notación sino una familia de sistemas metrológicos, que dependen de lo que se cuenta (Damerow y Englund 1987; Nissen, Damerow y Englund 1993; Englund 1998). Las ~7.400 transliteraciones abiertas del Cuneiform Digital Library Initiative (CDLI) permiten algo que en papel era impracticable: comprobar con aritmética exacta **todas** las cuentas del corpus a la vez.

Este trabajo hace esa comprobación y la usa para cuatro preguntas: (1) ¿qué fracción de las cuentas cierra, y qué revelan las que no cierran: errores de escriba de hace 5.000 años o erratas de transliteración?; (2) ¿pueden los valores de los signos numéricos recuperarse a partir de la aritmética sola, sin tabla previa?; (3) ¿hay copias, borradores y duplicados detectables?; y (4) ¿hay cadenas de consolidación contable entre tablillas?

El aporte metodológico es tan importante como los resultados. Cada hipótesis se congeló con un hash SHA-256 antes de tocar el corpus; cada resultado positivo se enfrentó a un modelo nulo; los resultados negativos se informan con la misma prominencia que los positivos; y varias afirmaciones de rondas tempranas se corrigieron después, cuando una prueba ciega o una réplica independiente las contradijo. La sección 6 recoge esas correcciones en detalle, porque son parte del resultado.

## 2. Datos

- **Fuente.** Exportación JSON del CDLI para los periodos Uruk V, IV y III (`https://cdli.earth/search?period=…&format=json`), descargada el 2026-12-09 03:14 UTC. 8.026 artefactos, 7.417 con transliteración ATF (Uruk III 5.439; Uruk IV 1.836; Uruk V 142).
- **Integridad.** SHA-256 por archivo y un hash combinado del snapshot (`6d39080f…`) que citan todos los protocolos y que `python -m src.verify` recalcula.
- **Universo de análisis.** 6.642 tablillas administrativas (se excluyen léxicas, vocabularios, sellos, literarias y de exhibición, y los enlaces compuestos `>>Q`). 42.109 líneas de contenido, de las cuales 29.334 llevan numerales.
- **Parser.** El parser inicial (v0.1) perdía el 20,2 % de las líneas por no reconocer subcasos, variantes de signo (`~a`, `@f`) ni compuestos. La versión 2.0 parsea las 42.109 líneas (0 % de pérdida, test de regresión sobre el corpus real) y separa el daño numérico del daño textual. La bandera "rota" de v0.1 marcaba el 84 % de las tablillas; el daño numérico real afecta al 55 %.

## 3. Métodos

### 3.1 Disciplina de protocolos

Cada versión de protocolo (`protocolos/`) declara hipótesis, criterio de éxito, modelo nulo y, desde v2.1, el SHA-256 de cada script que lo ejecuta. Se congela antes de correr sobre el corpus. Cuando un resultado revela un defecto de diseño, el protocolo anterior no se edita: se documenta una desviación (D1–D19) y se congela una versión nueva. Hay cuatro versiones: v2.0 (P01–P04), v2.1 (P07, P01b, P02b, piloto P08), v2.2 (P07b, P04b, P08b) y v2.3 (P01c, P08c).

`python -m src.verify` comprueba, sin confiar en lo que el repositorio dice de sí mismo: los hashes del corpus; cada sello de protocolo; que el código sellado siga intacto o sea recuperable en el historial de git; que el commit que sella cada protocolo sea ancestro estricto del commit que produjo sus resultados; y, con `--rerun`, que los análisis sellados reproduzcan sus resultados byte a byte.

### 3.2 Metrología

Las tablas de valores se verificaron contra el propio corpus antes de congelar v2.0 (Ronda 1): cada valor propuesto debía hacer cerrar sumas reales anverso → reverso que no cerraban con la alternativa. La Ronda 1 se hizo sin bibliografía a mano, y la hipótesis inicial para el sistema S, escrita de memoria, resultó invertida (sección 6). En la Ronda 7b un revisor externo cotejó las tablas con las fuentes publicadas que se pudieron leer (Englund 2004a, figs. 4a–4b y 7; Englund 2011; la wiki metrológica del CDLI; Monaco 2005). **Todos los valores usados coinciden con lo publicado:**

| Sistema | Valores (en unidades del signo base) | Fuente |
|---|---|---|
| S (objetos discretos) | N01 = 1, N14 = 10, N34 = 60, **N48 = 600**, **N45 = 3 600**, N50 = 36 000 | Englund 2004a, fig. 4a; wiki CDLI |
| ŠE (capacidad de cereal) | N39~a = 1/5, N01 = 1, N14 = 6, N45 = 60, N34 = 180, N48 = 1 800 | Englund 2004a, fig. 4b |
| ŠE′, ŠE″, ŠE\* | misma escala que ŠE, totalizados 1:1 | Monaco 2005, n. 3 |
| B (bisexagesimal) | N51 = 120, N54 = 1 200, N56 = 7 200 ("probablemente") | Englund 2004a |
| GAN2 (superficie) | N01 = 1 iku, N22 = 6, N14 = 18, N50 = 180, N45 = 1 080 | Englund 2004a; wiki CDLI |

Dos cautelas de la literatura que el proyecto no modela: el mismo signo vale distinto según el sistema (N45 = 3 600 en S, 60 en ŠE, 1 080 iku en GAN2), de modo que toda asignación de valor exige saber el sistema; y hay convenciones contables que hacen que la suma ingenua no cierre sin que haya error (entradas BA KI y valores de referencia fraccionarios que quedan fuera del total; Monaco 2005). Las fracciones finas de ŠE, GAN2:N08 (publicado solo como factor dudoso, "10?") y los sistemas B\*, EN y S′ se tratan como provisionales.

### 3.3 P01: auditoría aritmética interna

Para cada tablilla administrativa con numerales en anverso y reverso, y para cada sistema cuyos signos cubren todos sus numerales, se evalúan con aritmética racional exacta (`fractions.Fraction`) las estructuras contables observadas en la Ronda 1:

- **L1**: Σ anverso = Σ reverso.
- **L1c**: lo mismo, colapsando subcasos (el total de caso X.a sustituye a sus partidas X.b…).
- **L2**: el reverso contiene subtotales y un gran total.
- **L3**: un gran total del reverso = Σ anverso + resto del reverso.
- **Intra-caso**: X.a = Σ X.b… dentro de un caso.

Las tablillas se dividen en Nivel A (sin daño numérico ni lagunas en las caras auditadas) y Nivel H (daño marcado `#` pero legible); se excluye todo daño duro. El modelo nulo sustituye la tabla metrológica por 200 tablas aleatorias de factores crecientes que preservan el orden de los signos, y cuenta cuántas ecuaciones no triviales cerrarían por azar. Una ecuación es trivial si es una tautología 1 a 1.

**P01c (v2.3).** Una réplica independiente (sección 3.9) mostró que la implementación de L2 en v2.0 solo detectaba una variante (una línea del reverso = Σ anverso y otra = Σ del resto), no la forma canónica en que el gran total es a la vez Σ anverso y Σ de los subtotales (L2g). P01c añade L2g y aplica a ambas variantes la misma regla de trivialidad.

### 3.4 P07 / P07b: metrología sin valores

Se ocultan los valores y se intenta recuperarlos de la aritmética. Se conoce la asignación de cada signo a un sistema y la unidad de cada clase, no los factores. Cada ecuación exacta con un solo signo desconocido "vota" por un valor; los votos se cuentan por **unidad independiente** (clúster de copias de P04), no por tablilla. Un valor se acepta si supera un nulo condicional de 10.000 sorteos con BH (q ≤ 0,01), es estable al remuestreo y se sostiene en un hold-out por clúster. El sistema EN, cuyo reverso no es un total, sirve de control negativo. P07b (v2.2) excluye las sustituciones 1 X = 1 Y, que habían hecho fallar ese control en v2.1.

### 3.5 P04 / P04b: copias, borradores y duplicados

Similitud compuesta entre todas las parejas del mismo periodo con ≥ 3 líneas numéricas (803.266 pares entre 1.618 tablillas): Jaccard de líneas exactas, de numerales y de signos, y razón de secuencia. La significación se mide con un nulo emparejado por tamaño y una prueba hipergeométrica sobre el universo, con corrección BH. P04b exige además J_signos ≥ 0,35 (umbral fijado después de ver un falso positivo de v2.0; véase D13).

### 3.6 P02 / P02b: consolidación entre tablillas

P02 busca totales del reverso de una tablilla que reaparezcan como partidas en otra que comparte signos de institución o producto, contra 1.000 permutaciones con BH. P02b (v2.1) reformula la búsqueda por partidas (contención de varias partidas de una tablilla en otra).

### 3.7 P03: redes de signos

Grafo bipartito tablilla–signo e información mutua puntual (PMI) entre signos, con conjunto de entrenamiento y hold-out.

### 3.8 P08 / P08c: lectura ciega de fotografías

¿Son las discrepancias aritméticas errores del escriba o erratas de la transliteración moderna? La respuesta está en la arcilla, y la pregunta previa es si un lector automático puede verla sin sesgo.

**Piloto (P08, v2.1).** Se registraron las predicciones de 20 tablillas antes de mirar ninguna foto. Cinco lectores ciegos (modelos de visión) leyeron las fotos oficiales del CDLI. El piloto tuvo dos defectos propios: una regla de orientación falsa y 9 "ecuaciones" que no eran sumas.

**Confirmatorio (P08c, v2.3).** El diseño se rehízo tras una revisión adversarial que detectó, entre otros problemas, que un subagente lanzado desde el repositorio recibe automáticamente la documentación y la memoria del proyecto, con lo que no habría sido ciego. En el diseño congelado:

- *Lectores aislados.* Cada lectura es una invocación nueva de `claude -p`, en una carpeta vacía fuera del repositorio, sin herramientas, sin archivos de configuración, sin servidores MCP y con un prompt de sistema propio. La imagen va dentro del mensaje: una vista general, recortes deterministas a resolución nativa y el dibujo de referencia de cada código (lista de Englund). Dos modelos: Claude Opus 5.5 (A) y Claude Sonnet 5.5 (B). Cada transcripción registra que no hubo herramientas ni MCP.
- *Esqueleto sin cuentas.* Para cada línea de la ecuación, el lector recibe cara, columna, etiqueta, signos acompañantes y tipos de numeral, sin cuentas ni roles ("total", "partida"). No puede saber si la suma cierra.
- *Brazos.* Discrepancias frescas (toda la población de discrepancias limpias de P01c nunca inspeccionadas, con foto), 20 controles exactos, 8 tablillas sham (exactas con una línea oculta, para detectar lectores que fuerzan sumas) y las discrepancias inspeccionadas antes (solo descriptivo).
- *Ceguera y sellado.* Fotos re-codificadas sin metadatos y renombradas con una sal secreta. La correspondencia código → tablilla y los tokens del ATF quedan fuera del repositorio, con su SHA-256 versionado antes de la primera lectura.
- *Compuerta de validez.* κ ≥ 0,6 entre lectores; exactitud ≥ 0,90 en los controles (los signos inventados cuentan como errores); como mucho 2 de 20 controles con desviación concordante; como mucho 1 de 8 sham con cierre forzado; aislamiento verificado.
- *Prueba primaria.* Intra-tablilla y específica de locus: en las discrepancias frescas, ¿caen las desviaciones concordantes de ambos lectores en los tokens que P01c predice (y con la cuenta predicha) más que en los demás? Fisher exacta unilateral, α = 0,05.

### 3.9 Replicación en sala limpia

Un agente sin contexto reimplementó P01 a partir de solo el texto del protocolo congelado, la tabla metrológica y el ATF crudo, sin acceso al código, los resultados ni los tests. Se compararon ambas implementaciones tablilla por tablilla.

## 4. Resultados

{{RESULTADOS}}

## 5. Discusión

{{DISCUSION}}

## 6. Lo que salió mal, y cómo se corrigió

Un proyecto que solo informa sus aciertos no permite calibrar cuánto creerle. Estas son las afirmaciones que el propio proyecto hizo y después tuvo que retirar o rebajar, en orden cronológico.

1. **La tabla "de Englund" de memoria estaba invertida (Ronda 1).** La hipótesis inicial para el sistema S (N45 = 600, N48 = 3.600) se escribió de memoria, sin bibliografía. Tres sumas exactas la contradijeron y P07 recuperó después N48 = 600 sin tabla. El cotejo posterior con Englund (2004a, fig. 4a) confirma los valores que los datos impusieron: N48 = 600 y N45 = 3 600. El error estaba en la memoria, no en las tablas publicadas, y los datos lo corrigieron antes de leerlas.
2. **"Validación externa del 100 % de P04" (Ronda 4).** Solo 2 de los 8 pares significativos tenían validación publicada (D3). Las p = 0 de P04 eran un redondeo de p analíticas (D2), y la BH se había aplicado a esas p (D9).
3. **P03 "bien apoyado" era un artefacto.** Los 193 signos "post-numerales" replicados reflejan la convención del ATF (`numeral , signo`), no la escritura; los pares de mayor PMI eran grupos parentéticos `( … )a` partidos por el tokenizador.
4. **P006250, "errata vista en la arcilla" (Ronda 4).** Un modelo que sabía que buscaba 8 cuñas vio 8. Un lector ciego contó 6, como el ATF. Bajó a "sin resolver" (D11).
5. **Kushim, "re-copia exacta de las 4 partidas" (Ronda 3).** Coinciden los números, no las etiquetas: 2 de las 4 partidas cambian de signo. Es un eco numérico, no una consolidación demostrada.
6. **El piloto de lectura ciega (P08) tenía una regla de orientación falsa** ("línea 1 = arriba a la derecha") y 9 de sus 20 "ecuaciones" no eran sumas.
7. **v2.2 se selló y ejecutó en el mismo commit (D12)**, su umbral J_signos fue post hoc (D13), su BH "empírica" se aplicó a 19 pares preseleccionados (D14), y su experimento "ciego" P08b entregaba el P-number de cada tablilla (D15), incluía una tablilla sin foto y 11 ya inspeccionadas (D16). P08b nunca se ejecutó.
8. **La implementación de L2 en P01 estaba incompleta (D18).** Ningún test lo detectó, porque los tests compartían la interpretación del autor. Lo detectó la réplica en sala limpia.

## 7. Límites

{{LIMITES}}

## 8. Disponibilidad y reproducción

Código, protocolos sellados, resultados y este manuscrito: repositorio `proto_cuneiforme`. El corpus no se redistribuye. Se descarga del CDLI y se verifica contra los hashes publicados. Pasos:

```
pip install -r requirements.txt
pytest -q
python -m src.verify            # sellos, código congelado, cronología
python -m src.verify --rerun    # re-ejecuta los análisis sellados (requiere el corpus)
```

## Referencias

Leídas en el cotejo de la Ronda 7b (`analisis/13_literatura/informe.md`):

- Born, L., y K. Kelley. 2021. "A Quantitative Analysis of Proto-Cuneiform Sign Use in Archaic Tribute." *Cuneiform Digital Library Bulletin* 2021:6.
- Born, L., M. W. Monroe, K. Kelley y A. Sarkar. 2023. "Disambiguating Numeral Sequences to Decipher Ancient Accounting Corpora." En *Proceedings of the Workshop on Computation and Written Language (CAWL 2023)*, 71–81. ACL. doi:10.18653/v1/2023.cawl-1.9.
- Born, L., K. Kelley, N. Kambhatla, C. Chen y A. Sarkar. 2019. "Sign Clustering and Topic Extraction in Proto-Elamite." En *Proceedings of LaTeCH-CLfL 2019*, 122–132. ACL. doi:10.18653/v1/W19-2516.
- CDLI Wiki. "Uruk IV/III metrological systems" (copia de 2022-09-20 en el Internet Archive).
- Englund, R. K. 2004a. "Proto-Cuneiform Account-Books and Journals." En M. Hudson y C. Wunsch (eds.), *Creating Economic Order*, 23–46. Bethesda: CDL Press.
- Englund, R. K. 2011. "Accounting in Proto-Cuneiform." En K. Radner y E. Robson (eds.), *The Oxford Handbook of Cuneiform Culture*, 32–50. Oxford University Press. doi:10.1093/oxfordhb/9780199557301.013.0002.
- Monaco, S. F. 2004. "Revisiting Jemdet Nasr Texts: IM 55580+." *Cuneiform Digital Library Bulletin* 2004:3.
- Monaco, S. F. 2005. "Unusual Accounting Practices in Archaic Mesopotamian Tablets." *Cuneiform Digital Library Journal* 2005:1.

Citadas, no leídas por este proyecto (sin acceso abierto):

- Damerow, P., y R. K. Englund. 1987. "Die Zahlzeichensysteme der Archaischen Texte aus Uruk." En M. W. Green y H. J. Nissen, *Zeichenliste der Archaischen Texte aus Uruk* (ATU 2). Berlín.
- Englund, R. K. 1998. "Texts from the Late Uruk Period." En J. Bauer, R. K. Englund y M. Krebernik, *Mesopotamien: Späturuk-Zeit und Frühdynastische Zeit* (OBO 160/1). Friburgo / Gotinga.
- Friberg, J. 1999. "Counting and Accounting in the Proto-Literate Middle East." *Journal of Cuneiform Studies* 51. doi:10.2307/1359734.
- Nissen, H. J., P. Damerow y R. K. Englund. 1993. *Archaic Bookkeeping*. University of Chicago Press.

Datos: Cuneiform Digital Library Initiative (https://cdli.earth); lista de signos proto-cuneiformes de R. K. Englund (https://github.com/cdli-gh/proto-cuneiform_signs, CC BY).
