---
title: "Auditar la contabilidad más antigua: aritmética exacta, protocolos congelados y lectura ciega en el corpus proto-cuneiforme del CDLI"
subtitle: "Informe técnico · versión de trabajo"
lang: es
date: 2026-12-21
---

## Resumen

Auditamos con aritmética racional exacta las transliteraciones del CDLI de las 6.642 tablillas administrativas proto-cuneiformes de Uruk V–III (casi todas de Uruk IV–III, c. 3350–3000 a. C.), bajo protocolos congelados por SHA-256 antes de cada ejecución (con una excepción declarada), con modelos nulos y jueces externos. (1) La tabla metrológica publicada cierra 274 ecuaciones exactas no triviales, más que cualquiera de 10.000 tablas aleatorias con el mismo orden de signos (media 146, máximo 248; p = 0,0001). Sin las 116 que cierran con cualquier tabla, son 158 frente a unas 30. Las 72 tablillas que no cierran no se dejan explicar por errores de una cuña o de una línea más de lo que daría el azar. (2) Sin ninguna tabla de valores, la aritmética del corpus recupera el núcleo del sistema sexagesimal (N14 = 10, N34 = 60, N48 = 600), que coincide con los valores publicados por Englund; en otros sistemas el mismo método falla o no es evaluable. (3) Los escaneos de similitud entre pares recuperan sin supervisión dos parejas que el CDLI ya registra como duplicados, y muestran que una tablilla de colección privada (CUSAS 31, 005) reproduce signo por signo el anverso de la tablilla de Kish publicada en 1924, una posible señal de falsificación sobre la que no hemos encontrado publicación. (4) No podemos decir si hay cadenas de consolidación entre tablillas: la prueba que usamos no tenía potencia para verlas. Sí hay una cota: como mucho 12 cadenas del tipo buscado entre 664 pares compatibles. (5) Un experimento ciego confirmatorio con dos lectores automáticos aislados no superó su compuerta de validez (exactitud ~0,8 frente a 0,90): los lectores no fuerzan sumas, pero aún no sirven para distinguir erratas de errores de escriba. Una réplica en sala limpia detectó un error de implementación (la estructura L2) que ningún test había visto, y el cotejo bibliográfico, que las fracciones finas provisionales de ŠE no coinciden con las publicadas. Con las publicadas (protocolo v2.4) ningún resultado cambia, y una prueba exacta muestra que la aritmética del corpus no puede verificar esas fracciones: en 15 de las 16 ecuaciones donde aparecen, el resultado no depende de sus valores. La sección 6 recoge las correcciones. Ningún asiriólogo ha revisado el trabajo.

**Abstract.** We audit, with exact rational arithmetic, the CDLI transliterations of all 6,642 proto-cuneiform administrative tablets from Uruk V–III (almost all Uruk IV–III, c. 3350–3000 BCE), under protocols frozen by SHA-256 before each run (with one declared exception), with null models and external judges. (1) The published metrological table balances 274 exact non-trivial equations, more than any of 10,000 random tables with the same sign order (mean 146, max 248; p = 0.0001). Leaving out the 116 that balance under any table, the comparison is 158 versus about 30. The 72 tablets that do not balance fit one-impression or one-line errors no more often than chance would give. (2) With no value table at all, the corpus arithmetic recovers the core of the sexagesimal system (N14 = 10, N34 = 60, N48 = 600), matching Englund's published values; in other systems the same method fails or cannot be evaluated. (3) Pairwise similarity scans recover, unsupervised, two pairs already recorded as duplicates in the CDLI, and show that a privately held tablet (CUSAS 31, 005) reproduces the obverse of the Kish tablet published in 1924 sign for sign, a possible forgery signal for which we found no publication. (4) We cannot tell whether there are inter-tablet consolidation chains: our test lacked the power to detect them. There is an upper bound of 12 chains of the type sought among 664 compatible pairs. (5) A confirmatory blind experiment with two isolated AI vision readers failed its pre-registered validity gate (token accuracy ~0.8 vs 0.90): readers do not force sums, but cannot yet separate transliteration errors from scribal errors. A clean-room replication exposed an implementation error (the L2 account structure) that no test had caught, and the literature check showed that the provisional fine ŠE fractions differ from the published ones. With the published values (protocol v2.4) no result changes, and an exact test shows that the corpus arithmetic cannot verify those fractions: in 15 of the 16 equations where they occur, the outcome does not depend on their values. Section 6 lists our corrections. No Assyriologist has reviewed this work.

## 1. Introducción

Las tablillas proto-cuneiformes de Uruk IV–III (c. 3350–3000 a. C.) son el registro contable más antiguo que se conserva. Casi todas son administrativas: listas de cantidades de cereal, animales, personas o tierras, con totales en el reverso. Sus numerales no son una sola notación sino una familia de sistemas metrológicos, que dependen de lo que se cuenta (Damerow y Englund 1987; Nissen, Damerow y Englund 1993; Englund 1998). Las ~7.400 transliteraciones abiertas del Cuneiform Digital Library Initiative (CDLI) permiten algo que en papel era impracticable: comprobar con aritmética exacta **todas** las cuentas del corpus a la vez.

Este trabajo hace esa comprobación y la usa para cuatro preguntas: (1) ¿qué fracción de las cuentas cierra, y qué revelan las que no cierran: errores de escriba de hace 5.000 años o erratas de transliteración?; (2) ¿pueden los valores de los signos numéricos recuperarse a partir de la aritmética sola, sin tabla previa?; (3) ¿hay copias, borradores y duplicados detectables?; y (4) ¿hay cadenas de consolidación contable entre tablillas?

Cada protocolo se congeló con un hash SHA-256 antes de ejecutarlo (con una excepción, v2.2, sellada y ejecutada en el mismo commit; D12, y con los límites de la sección 7); cada resultado positivo se enfrentó a un modelo nulo. Varias afirmaciones de las primeras rondas se corrigieron después; la sección 6 las recoge.

## 2. Datos

- **Fuente.** Exportación JSON del CDLI para los periodos Uruk V, IV y III (`https://cdli.earth/search?period=…&format=json`), descargada el 2026-12-09 03:14 UTC. 8.026 artefactos, 7.417 con transliteración ATF (Uruk III 5.439; Uruk IV 1.836; Uruk V 142).
- **Integridad.** SHA-256 por archivo y un hash combinado del snapshot (`6d39080f…`) que citan todos los protocolos y que `python -m src.verify` recalcula. Una descarga nueva del 2026-12-21 dio exactamente el mismo hash.
- **Universo de análisis.** 6.642 tablillas administrativas con transliteración (4.677 de Uruk III, 1.823 de Uruk IV y 142 de Uruk V; se excluyen léxicas, vocabularios, sellos, literarias y de exhibición, y los enlaces compuestos `>>Q`). Los 7.417 textos ATF suman 42.109 líneas de contenido, de las cuales 29.334 llevan numerales.
- **Parser.** El parser inicial (v0.1) perdía el 20,2 % de las líneas por no reconocer subcasos, variantes de signo (`~a`, `@f`) ni compuestos. La versión 2.0 parsea las 42.109 líneas (0 % de pérdida, test de regresión sobre el corpus real) y separa el daño numérico del daño textual. La bandera "rota" de v0.1 marcaba el 84 % de las tablillas; el daño numérico real afecta al 55 %.

## 3. Métodos

### 3.1 Disciplina de protocolos

Cada versión de protocolo (`protocolos/`) declara hipótesis, criterio de éxito, modelo nulo y, desde v2.1, el SHA-256 de cada script que lo ejecuta. Se congela antes de correr sobre el corpus. Cuando un resultado revela un defecto de diseño, el protocolo anterior no se edita: se documenta una desviación (D1–D34) y se congela una versión nueva. Hay siete versiones: v2.0 (P01–P04), v2.1 (P07, P01b, P02b, piloto P08), v2.2 (P07b, P04b, P08b), v2.3 (P01c, P08c), v2.4 (P01d, P09), v2.5 (P01e, P02c) y v2.6 (P10, P08d). Las versiones v2.1, v2.3, v2.4, v2.5 y v2.6 pasaron antes del sello por una revisión adversarial independiente.

`python -m src.verify` comprueba, sin confiar en lo que el repositorio dice de sí mismo: los hashes del corpus; cada sello de protocolo; que el código sellado siga intacto o sea recuperable en el historial de git; que el commit que sella cada protocolo sea ancestro estricto del commit que produjo sus resultados; y, con `--rerun`, que los análisis sellados reproduzcan sus resultados byte a byte.

Ese orden descansa en commits locales, cuyas fechas pone la máquina que los crea. En v2.0–v2.4, además, el sello y los resultados llegaron a GitHub en el mismo push, así que un tercero no puede comprobarlo (D27). En v2.5 el sello se publicó antes (21:07:15 UTC frente a 21:15:10), y el código se niega a ejecutarse si no está publicado.

### 3.2 Metrología

Las tablas de valores se verificaron contra el propio corpus antes de congelar v2.0 (Ronda 1): cada valor propuesto debía hacer cerrar sumas reales anverso → reverso que no cerraban con la alternativa. La Ronda 1 se hizo sin bibliografía a mano, y la hipótesis inicial para el sistema S, escrita de memoria, resultó invertida (sección 6). En la Ronda 7b un revisor externo cotejó las tablas con las fuentes publicadas que se pudieron leer (Englund 2004a, figs. 4a–4b y 7; Englund 2011; la wiki metrológica del CDLI; Monaco 2005). **Los valores de los signos principales coinciden con lo publicado:**

| Sistema | Valores (en unidades del signo base) | Fuente |
|---|---|---|
| S (objetos discretos) | N01 = 1, N14 = 10, N34 = 60, **N48 = 600**, **N45 = 3 600**, N50 = 36 000 | Englund 2004a, fig. 4a; wiki CDLI |
| ŠE (capacidad de cereal) | N39~a = 1/5, N01 = 1, N14 = 6, N45 = 60, N34 = 180, N48 = 1 800 | Englund 2004a, fig. 4b |
| ŠE′, ŠE″, ŠE\* | misma escala que ŠE, totalizados 1:1 | Monaco 2005, n. 3 |
| B (bisexagesimal) | N51 = 120, N54 = 1 200, N56 = 7 200 ("probablemente") | Englund 2004a |
| GAN2 (superficie) | N01 = 1 iku, N22 = 6, N14 = 18, N50 = 180, N45 = 1 080 | Englund 2004a; wiki CDLI |

Dos cautelas de la literatura que el proyecto no modela: el mismo signo vale distinto según el sistema (N45 = 3 600 en S, 60 en ŠE, 1 080 iku en GAN2), de modo que toda asignación de valor exige saber el sistema; y hay convenciones contables que hacen que la suma ingenua no cierre sin que haya error (entradas BA KI y valores de referencia fraccionarios que quedan fuera del total; Monaco 2005). Las fracciones finas de ŠE, GAN2:N08 (publicado solo como factor dudoso, "10?") y los sistemas B\*, EN y S′ se tratan como provisionales. **Las fracciones finas provisionales de ŠE no coinciden con las publicadas** (D22): el código usa N26 = 1/60, N28 = 1/30, N29~a = 1/60 y N30~a = N30~c = 1/120, y Englund (2004a, fig. 7) da 1/15, 1/20, 1/25, 1/30 y 1/50 (N24 = 1/10 sí coincide; N16 no figura). Aparecen en 5 ecuaciones exactas y 13 discrepancias de P01c (una versión anterior de este texto decía 8 y 22, cifra que no se reproduce). P01d (v2.4) usa los valores publicados: N26 = N27 = 1/15, N28 = 1/20, N29~a = N29~b = 1/25, N30~a = 1/30, N30~c = 1/50; N16 y N29~c, sin valor publicado, se retiran de la tabla. N28~b = N28~c = 1/20 (Englund solo da N28 y, en ŠE*, "N28′") y N29~b = 1/25 (que Englund marca con "?") son analogías declaradas.

### 3.3 P01: auditoría aritmética interna

Para cada tablilla administrativa con numerales en anverso y reverso, y para cada sistema cuyos signos cubren todos sus numerales, se evalúan con aritmética racional exacta (`fractions.Fraction`) las estructuras contables observadas en la Ronda 1:

- **L1**: Σ anverso = Σ reverso.
- **L1c**: lo mismo, colapsando subcasos (el total de caso X.a sustituye a sus partidas X.b…).
- **L2**: el reverso contiene subtotales y un gran total.
- **L3**: un gran total del reverso = Σ anverso + resto del reverso.
- **Intra-caso**: X.a = Σ X.b… dentro de un caso.

Las tablillas se dividen en Nivel A (sin daño numérico ni lagunas en las caras auditadas) y Nivel H (daño marcado `#` pero legible); se excluye todo daño duro. El modelo nulo sustituye la tabla metrológica por 200 tablas aleatorias de factores crecientes que preservan el orden de los signos, y cuenta cuántas ecuaciones no triviales cerrarían por azar. El estadístico y el nulo usan los Niveles A y H juntos; el texto de v2.0 decía "Nivel A", y el código nunca lo hizo así (D24). Desde v2.4 se informa también el Nivel A con su propio nulo. Una ecuación es trivial si es una tautología 1 a 1.

**P01c (v2.3).** Una réplica independiente (sección 3.10) mostró que la implementación de L2 en v2.0 solo detectaba una variante (una línea del reverso = Σ anverso y otra = Σ del resto), no la forma canónica en que el gran total es a la vez Σ anverso y Σ de los subtotales (L2g). P01c añade L2g y aplica a ambas variantes la misma regla de trivialidad.

**P01d (v2.4).** Usa las fracciones de ŠE publicadas (sección 3.2) con un nulo que respeta su orden, y corrige D20: el colapso de subcasos de v2.0 tomaba `X.a` como total de `X.b` en cuanto coincidían, también cuando eran dos partidas paralelas que valían lo mismo (1 = 1). Si nada cierra, P01d repite las estructuras sin colapsar los pares de una sola hoja; los grupos de dos o más hojas siguen colapsados, de modo que ninguna lectura suma una cabecera con sus partidas.

**P01e (v2.5).** La misma prueba que P01d con 10.000 tablas nulas en lugar de 200 (las 200 primeras son las mismas) y una corrección del parser: un subcaso `b1` dejaba de contarse si existía un `b10` (D30).

**P09 (v2.4).** Prueba exacta de permutación: ¿cierran más ecuaciones con la asignación publicada de las seis fracciones finas (N26, N27, N28, N29, N30a, N30c) que con las otras 359 asignaciones de los mismos valores? La prueba solo es evaluable si al menos 5 ecuaciones, en 3 tablillas, dependen de los valores y si p ≤ 0,05 es alcanzable.

### 3.4 P07 / P07b: metrología sin valores

Se ocultan los valores y se intenta recuperarlos de la aritmética. Se conoce la asignación de cada signo a un sistema y la unidad de cada clase, no los factores. Cada ecuación exacta con un solo signo desconocido "vota" por un valor; los votos se cuentan por **unidad independiente** (clúster de copias de P04), no por tablilla. Un valor se acepta si supera un nulo condicional de 10.000 sorteos con BH (q ≤ 0,01) y es estable al remuestreo; un hold-out por clúster se informa como descriptivo. El sistema EN, cuyo reverso no es un total, sirve de control negativo. P07b (v2.2) excluye las sustituciones 1 X = 1 Y, que habían hecho fallar ese control en v2.1.

### 3.5 P04 / P04b: copias, borradores y duplicados

Similitud compuesta entre todas las parejas del mismo periodo con ≥ 3 líneas numéricas (803.266 pares entre 1.618 tablillas): Jaccard de líneas exactas, de numerales y de signos, y razón de secuencia. La significación se mide con un nulo emparejado por tamaño y una prueba hipergeométrica sobre el universo, con corrección BH. P04b exige además J_signos ≥ 0,35 (umbral fijado después de ver un falso positivo de v2.0; véase D13).

### 3.6 P02 / P02b: consolidación entre tablillas

P02 busca totales del reverso de una tablilla que reaparezcan como partidas en otra que comparte signos de institución o producto, contra 1.000 permutaciones con BH. P02b (v2.1) reformula la búsqueda por partidas (contención de varias partidas de una tablilla en otra). P02c (v2.5) no busca cadenas: mide cuántas habría podido detectar P02. Planta K cadenas verdaderas en el corpus con los reversos barajados (200 réplicas por K) y aplica el criterio congelado de P02 con sus 1.000 permutaciones.

### 3.7 P03: redes de signos

Grafo bipartito tablilla–signo e información mutua puntual (PMI) entre signos, con conjunto de entrenamiento y hold-out.

### 3.8 P08 / P08c: lectura ciega de fotografías

¿Son las discrepancias aritméticas errores del escriba o erratas de la transliteración moderna? La respuesta está en la arcilla, y la pregunta previa es si un lector automático puede verla sin sesgo.

**Piloto (P08, v2.1).** Se registraron las predicciones de 20 tablillas antes de mirar ninguna foto. Cinco lectores ciegos (modelos de visión) leyeron las fotos oficiales del CDLI. El piloto tuvo dos defectos propios: una regla de orientación falsa y 9 "ecuaciones" que no eran sumas.

**Confirmatorio (P08c, v2.3).** El diseño se rehízo tras una revisión adversarial que detectó, entre otros problemas, que un subagente lanzado desde el repositorio recibe automáticamente la documentación y la memoria del proyecto, con lo que no habría sido ciego. En el diseño congelado:

- *Lectores aislados.* Cada lectura es una invocación nueva de `claude -p`, en una carpeta vacía fuera del repositorio, sin herramientas, sin archivos de configuración, sin servidores MCP y con un prompt de sistema propio. La imagen va dentro del mensaje: una vista general, recortes deterministas a resolución nativa y el dibujo de referencia de cada código (lista de Englund). Dos modelos: Claude Opus 5.5 (A) y Claude Sonnet 5.5 (B). Cada transcripción registra que no hubo herramientas ni MCP.
- *Esqueleto sin cuentas.* Para cada línea de la ecuación, el lector recibe cara, columna, etiqueta, signos acompañantes y tipos de numeral, sin cuentas ni roles ("total", "partida"). No puede saber si la suma cierra.
- *Brazos.* Discrepancias frescas (toda la población de discrepancias limpias de P01c nunca inspeccionadas, con foto), 20 controles exactos, 12 tablillas sham (8 de tablilla completa y 4 intra-caso, exactas con una línea de 1–2 unidades oculta, para detectar lectores que fuerzan sumas) y las discrepancias inspeccionadas antes (solo descriptivo).
- *Ceguera y sellado.* Fotos re-codificadas sin metadatos y renombradas con una sal secreta. Antes del congelamiento, el orquestador vio una miniatura de la foto de P004248, sin contar numerales, para comprobar si las fotos llevaban rótulos; P004248 entró en el brazo fresco. La correspondencia código → tablilla y los tokens del ATF quedan fuera del repositorio, con su SHA-256 versionado antes de la primera lectura.
- *Compuerta de validez.* κ ≥ 0,6 entre lectores; exactitud ≥ 0,90 en los controles (los signos inventados cuentan como errores); cobertura evaluable ≥ 0,50 en los controles; como mucho 2 de 20 controles con desviación concordante; como mucho 1 de 12 sham con cierre forzado; aislamiento verificado.
- *Prueba primaria.* A nivel de tablilla y calibrada dos veces: una discrepancia fresca es positiva si sus desviaciones concordantes caen en un locus que cerraría la cuenta con la cuenta predicha (acierto) más veces que en la cuenta espejo del mismo token (anti-acierto); su tasa se compara con la de pseudo-discrepancias (controles con un descuadre ficticio, cuyos aciertos solo pueden ser errores del lector). Fisher exacta unilateral, α = 0,05.

### 3.9 P10 y P08d (v2.6)

P10 prueba seis explicaciones de las tablillas que no cierran: partidas `BA KI` y fracciones de referencia fuera del total, y niveles de desglose (las tres, de Monaco 2005); totales parciales por signo o por columna; una impresión de más o de menos; y una línea de más o de menos. Para las tres que dependen del tamaño del descuadre, el nulo intercambia los descuadres entre tablillas del mismo sistema, la misma clase de unidades y tamaño parecido (10.000 permutaciones). Para los totales parciales baraja los valores del anverso.

P08d repite P08c con personas en lugar de modelos. La página muestra la foto y los tipos de numeral de cada casilla, sin cuentas y sin decir que hay controles ni trampas. Como la verdad de P08c ya es pública, la ceguera depende de la buena fe de quien lee. Todavía no hay lecturas.

### 3.10 Replicación en sala limpia

Un agente sin contexto reimplementó P01 a partir de solo el texto del protocolo congelado, la tabla metrológica y el ATF crudo, sin acceso al código, los resultados ni los tests. Se compararon ambas implementaciones tablilla por tablilla. La réplica cubre la comparación de tablilla completa, no la parte intra-caso ni el modelo nulo.

## 4. Resultados

### 4.1 Ninguna tabla aleatoria cierra tantas cuentas como la publicada (P01, P01c, P01d, P01e)

De las 6.642 tablillas administrativas, 201 permiten comparar el anverso con el reverso sin daño numérico duro (115 en Nivel A). Con la estructura L2 completa, las fracciones publicadas y la corrección del colapso (P01d), **129 cierran exactas** (78 en Nivel A) y 72 no. Contando también las ecuaciones intra-caso (total de caso = Σ partidas; 150 exactas), hay **274 ecuaciones exactas no triviales**. Con 200 tablas metrológicas aleatorias que preservan el orden de los signos, la media es 147 y el máximo 226 (p ≤ 0,005, el mínimo alcanzable con 200 tablas). Solo en Nivel A: 176 frente a una media de 98 y un máximo de 152 (p ≤ 0,005). **Con 10.000 tablas (P01e), ninguna alcanza lo observado**: media 146, máximo 248 y p = 0,0001; en Nivel A, media 98, máximo 159 y la misma p. La cifra hay que leerla con su composición: 116 de las 274 ecuaciones cierran con *todas* las tablas aleatorias (por ejemplo, sumas de solo N01), y solo 38 cierran en un 5 % de las tablas o menos; la evidencia metrológica la aportan sobre todo estas últimas. Como las 116 suman lo mismo a los dos lados, el recuento bruto esconde el tamaño del efecto: sin ellas son **158 ecuaciones frente a una media de unas 30** (máximo 132), cinco veces más. El nulo, además, no tiene forma de campana sino dos grupos separados: en las 200 tablas de P01d, las 56 que sortean N14 = 10 en S o en ŠE cierran entre 190 y 226 ecuaciones, y las otras 144, entre 116 y 160. Las tablas que más se acercan a lo observado son las que más se parecen a la publicada: la más alta de las 10.000 (248) acierta cinco de sus factores (ambas lecturas son descriptivas). El resultado ya era positivo con la implementación incompleta de v2.0 (255 frente a 140) y con P01c (274 frente a 146, máximo 225). De P01c a P01d cambian solo cuatro ecuaciones: dos tablillas que ocultaba un colapso espurio pasan a exactas (P387747 y P464156, ambas con gran total en el reverso), y dos grupos intra-caso dejan de ser auditables porque contienen signos sin valor publicado (N16, N29~c). La figura 1 muestra la estructura que la implementación de v2.0 no veía.

```{=html}
<figure class="tablet-fig">
<div class="tablet-grid">
<div class="tablet-photo-card">
<a href="https://cdli.earth/artifacts/5379" target="_blank" rel="noopener"><img src="https://cdli.earth/dl/photo/P005379.jpg" alt="Fotografía CDLI de P005379 (MSVO 3, 68)" loading="lazy" /></a>
<span>Fotografía oficial en <a href="https://cdli.earth/artifacts/5379" target="_blank" rel="noopener">CDLI P005379</a></span>
</div>
<div class="tablet-schema-card">
<a href="figuras/fig3_P005379_L2g.svg" target="_blank" rel="noopener"><img src="figuras/fig3_P005379_L2g.svg" alt="Esquema ATF de P005379 (MSVO 3, 68)" /></a>
<span><a href="figuras/fig3_P005379_L2g.svg" target="_blank" rel="noopener">Abrir esquema a tamaño completo ↗</a></span>
</div>
</div>
<figcaption><strong>Figura 1.</strong> P005379 (MSVO 3, 68): el reverso da dos subtotales (48 y 24) y un gran total (72) que es a la vez la suma del anverso y la de los subtotales (L2g). v2.0 lo contaba como discrepancia (Σ reverso = 2 × Σ anverso). Izquierda: fotografía cargada directamente desde el <a href="https://cdli.earth/artifacts/5379" target="_blank" rel="noopener">CDLI</a> (no redistribuida). Derecha: esquema dibujado a partir del ATF con los signos de Englund (CC BY); no es un facsímil.</figcaption>
</figure>
```

Las 72 tablillas que no cierran no son necesariamente 72 errores: muchas pueden tener un reverso que no totaliza el anverso. Hasta v2.5 las repartíamos en categorías («una cuña», «una partida omitida»…) sin calcular a cuántas les correspondería cada una por azar. P10 (v2.6) hace ese cálculo intercambiando los descuadres entre tablillas parecidas:

| Explicación | Encajan | Esperadas por azar | p |
|---|---|---|---|
| Una cuña de más o de menos | 17 | 15,7 | 0,26 |
| Una línea de más o de menos | 15 | 13,7 | 0,34 |
| Niveles de desglose (X.a, X.b…) | 2 | 0,7 | 0,13 |
| Totales parciales por signo o columna | 2 | 0,9 | 0,13 (no evaluable) |

Ninguna supera al azar, y 48 tablillas no encajan con ninguna. En simulaciones hechas antes del sello, la prueba detectaba el 90 % de las veces diez líneas omitidas de verdad, pero no detectaba errores de una cuña ni con veinte casos. Por tanto, las sumas no permiten estimar cuántos errores cometieron los escribas. Dentro de los casos, 134 subcasos no cuadran con su total.

### 4.2 Los valores de los numerales se recuperan sin tabla (P07, P07b)

Ocultando los valores, la aritmética del corpus basta para recuperar el núcleo del sistema S: **N14 = 10, N34 = 60 y N48 = 600** (figura 2), con 56, 15 y 3 unidades independientes (clústeres de tablillas) respectivamente, frente a máximos nulos de 11, 6 y 2 (p < 10⁻⁴ en los tres; estables al remuestreo). Por periodos, Uruk III y Uruk IV recuperan cada uno N14 y N34, pero N48 solo aparece con ambos juntos. Son exactamente los valores publicados (Englund 2004a). El margen de N48 es estrecho, y el hold-out por clúster es solo descriptivo (19 ecuaciones de prueba cierran, igual que el máximo del nulo; p = 0,03). El control negativo (sistema EN) queda limpio en P07b. **Fuera de S el método no es fiable:** en GAN2 propone N14 = 10 (q = 0,003), pero el valor publicado es 18 (el sistema quedó como no evaluable porque su control semi-sintético no pudo evaluarse); en ŠE no acepta ningún valor, y los pocos votos para N14 favorecen 10 (2 unidades) frente al 6 publicado (1). La recuperación sin tabla solo merece confianza donde un control la valida.

![Figura 2. Valores del sistema S recuperados sin tabla de valores (P07b), frente al nulo condicional.](figuras/fig1_p07_metrologia_sin_valores.png)

### 4.3 Copias y duplicados (P04, P04b)

Entre 803.266 pares del mismo periodo, 4 sobreviven al filtro de J_signos y a la guarda hipergeométrica sobre el universo (log₁₀ q de −4,6 a −1,8): P325217/P325487 (texto idéntico; registrado como duplicado en los comentarios de publicación del CDLI para CUSAS 1, que no consultamos; los grosores registrados difieren, 11 frente a 22 mm), P003531/P003587 (figuradas juntas en Englund 1998, fig. 57, según los metadatos del CDLI) y dos pares de un trío de plantillas de Jemdet Nasr (MSVO 1, 163/165/169). Que el método recupere sin supervisión dos relaciones ya registradas es una validación. Que no encuentre más sugiere que los duplicados textuales son raros. El escaneo exhaustivo de los 22 millones de pares (Ronda 3, exploratorio: sin protocolo ni nulo propio) encontró además que **P006429 (CUSAS 31, 005), de colección privada y procedencia incierta, reproduce signo por signo el anverso de la tablilla de Kish (MSVO 4, 74; Langdon 1924)**. (mismos signos y numerales en cada casilla; el ATF solo cambia el orden de dos signos dentro de una casilla, col. 2, l. 2, y en el proto-cuneiforme ese orden no está fijado) No hemos encontrado ninguna publicación que lo señale (no pudimos leer la reseña de CUSAS 31 de Lecompte 2023). Una tablilla sin procedencia que copia el texto de una pieza célebre es un indicador clásico de réplica moderna; las alternativas son una copia antigua o un error de datos. Merece examen experto.

```{=html}
<figure class="tablet-fig">
<div class="tablet-photos">
<div class="tablet-photo-card">
<a href="https://cdli.earth/artifacts/5476" target="_blank" rel="noopener"><img src="https://cdli.earth/dl/photo/P005476.jpg" alt="Fotografía CDLI de la tablilla de Kish (P005476, MSVO 4, 74)" loading="lazy" /></a>
<span>Tablilla de Kish: <a href="https://cdli.earth/artifacts/5476" target="_blank" rel="noopener">CDLI P005476</a> (MSVO 4, 74)</span>
</div>
<div class="tablet-photo-card">
<a href="https://cdli.earth/artifacts/6429" target="_blank" rel="noopener"><img src="https://cdli.earth/dl/photo/P006429.jpg" alt="Fotografía CDLI de P006429 (CUSAS 31, 005)" loading="lazy" /></a>
<span>Colección privada: <a href="https://cdli.earth/artifacts/6429" target="_blank" rel="noopener">CDLI P006429</a> (CUSAS 31, 005)</span>
</div>
</div>
<div class="tablet-schema-card centered">
<a href="figuras/fig5_P006429_Kish.svg" target="_blank" rel="noopener"><img src="figuras/fig5_P006429_Kish.svg" alt="Esquema ATF comparado de P005476 y P006429" /></a>
<span><a href="figuras/fig5_P006429_Kish.svg" target="_blank" rel="noopener">Abrir esquema a tamaño completo ↗</a></span>
</div>
<figcaption><strong>Figura 3.</strong> Anverso de la tablilla de Kish (P005476) y de P006429 (CUSAS 31, 005). Arriba: fotografías cargadas directamente desde el CDLI (no redistribuidas), que muestran dos soportes físicos distintos (superficie pulida frente a arcilla clara agrietada). Abajo: esquemas dibujados a partir del ATF con los signos de Englund (CC BY): mismos signos y numerales en cada casilla; la única diferencia en el ATF es el orden de dos signos en la col. 2, l. 2, y P006429 marca además daños (trama) y una restitución (tenue).</figcaption>
</figure>
```

### 4.4 Cadenas de consolidación entre tablillas (P02, P02b, P02c)

Con signos compartidos a nivel de entrada, 664 pares compatibles producen 12 enlaces "total → partida" frente a 21,96 esperados por azar (puntaje ponderado p = 0,99); ningún par sobrevive a BH. Hasta v2.4 lo informamos como un negativo. P02c mostró que la prueba no podía responder:

- **Por pares, la prueba no podía dar positivo.** El suelo que P02 impone a la p de cada par (1/50 en el mejor estrato) obligaba a BH a reunir 309 pares significativos a la vez, de 664 (D26).
- **La prueba global tampoco tenía potencia suficiente.** Hacen falta 14 cadenas plantadas para detectarlas con potencia 0,80. Con 12, la potencia es 0,685 (IC 0,62–0,75). El umbral fijado antes de ejecutar era 12, y el veredicto es `no_evaluable_potencia`, por poco margen. La tasa de falsos positivos es correcta (0,045).
- **Lo que sí se puede afirmar es una cota.** Toda cadena con total idéntico y signo compartido sería uno de los 12 enlaces, luego hay como mucho 12. Decidir cuáles lo son, si alguna, exige leer las tablillas.

Por qué hay menos enlaces que los que predice el nulo sigue sin explicación: una asociación entre el valor y el número de partidas compatibles no lo explica (p = 0,68).

 La reformulación por partidas (P02b) no es evaluable: el único candidato conocido (el par de Kushim, MSVO 3, 63/64) comparte números pero no etiquetas. Englund (2004a, n. 23; 2011) escribe que las cuentas con evidencia de documentos primarios "no son comunes en el corpus arcaico", pero bastan para afirmar que la consolidación era "una técnica de uso regular" (p. ej. MSVO 1, 212–214). Nuestra cota es compatible con esa descripción, pero no la confirma.

### 4.5 Estructuras contables (P01b) y redes de signos (P03)

La estructura L2b (una línea del reverso igual al anverso junto a otras líneas) aparece en 18 tablillas frente a ~3 esperadas en dos nulos distintos (p = 0,001). Pero 15 de esas 18 son cuentas L2g que P01c ya cuenta como exactas (sus demás líneas sí suman): P01b queda subsumido en P01c y no es un resultado independiente. P03 se retiró por completo: la asimetría "antes/después del numeral" es un artefacto de la convención del ATF.

### 4.6 Jueces externos

- **Réplica en sala limpia.** Coincidencia total en el nivel de daño (201/201). Destapó el error de implementación de L2 (D18). Tras P01c quedan 6 desacuerdos de clasificación entre las 201 tablillas comunes, todos explicados, y la réplica audita 7 tablillas más. No replicó la parte intra-caso (152 de las 274 ecuaciones) ni el nulo.
- **Literatura.** Los valores de los signos principales coinciden con los publicados; las fracciones finas provisionales de ŠE, no (D22). Corregidas en v2.4, no cambian ninguna tablilla completa (sección 4.8).
- **Reproducción.** Los once análisis sellados re-ejecutables (de v2.1 a v2.6) reproducen sus resultados byte a byte, en Windows y en Linux, a partir de una descarga nueva del corpus. Hasta v2.4 cinco de ellos solo se podían ejecutar en Windows, porque sus sellos dependían de los finales de línea (D29).

### 4.7 Lectura ciega de la arcilla (P08c)

El protocolo se congeló (`790bb74b…`) antes de ejecutar nada sobre el corpus; la verdad sellada (`d0cc5024…`) se versionó antes de la primera lectura y se reveló después de la última. `src/verify.py` comprueba esa cadena commit a commit. Participaron 53 tablillas: las 6 discrepancias limpias nunca inspeccionadas que tienen foto (toda la población; una séptima candidata, P387747, se excluyó porque cierra con una lectura estructural alternativa, D20), 15 discrepancias inspeccionadas antes, 20 controles exactos y 12 tablillas sham. Las 106 lecturas son válidas. 18 se completaron tras un corte por límite de uso que no produjo ninguna salida del modelo (enmienda D21, fijada antes de revelar la verdad); la sensibilidad sin ellas da las mismas conclusiones.

**La compuerta de validez no se superó, así que la prueba primaria es `no_interpretable`.**

| Criterio pre-registrado | Umbral | Resultado |
|---|---|---|
| Aislamiento de los lectores | sin violaciones | 0 violaciones en todas las transcripciones ✔ |
| Acuerdo entre lectores (κ) | ≥ 0,6 | 0,81 (IC 0,73–0,87) ✔ |
| Exactitud frente al ATF en controles | ≥ 0,90 | A (Opus) 0,82 (0,74–0,88); B (Sonnet) 0,79 (0,68–0,87) ✘ |
| Cobertura evaluable en controles | ≥ 0,50 | A 0,61; B 0,35 ✘ |
| Controles con desviación concordante | ≤ 2 de 20 | 3 de 20 ✘ |
| Sham con cierre forzado | ≤ 1 de 12 | 0 de 12 ✔ |

![Figura 4. Exactitud de los lectores en los controles frente a la compuerta pre-registrada.](figuras/fig2_p08c_exactitud_lectores.png)

De todos modos, ninguna discrepancia fresca ni pseudo-discrepancia tuvo aciertos (0/5 frente a 0/17). Las observaciones que siguen son **exploratorias**:

- **Los lectores no fuerzan las sumas.** En las 12 tablillas sham, con una línea de 1–2 unidades oculta, no hubo ninguna desviación concordante. Era el sesgo más plausible de un lector que "sabe" que las cuentas suman, y no aparece.
- **Control de memoria poco informativo.** Sin foto, el lector A (Opus) se abstuvo: no dio ninguna cuenta con confianza alta o media. No muestra memoria de ediciones, pero tampoco la descarta; el lector B no se probó.
- **Los dos lectores se equivocan juntos.** Acuerdan mucho entre sí (κ = 0,81) pero no con el ATF. Sus desviaciones concordantes en controles (P006060, P235786, P006268) son errores compartidos o, menos probablemente, restauraciones del ATF guiadas por la aritmética.
- **P387744 (CUSAS 31, 111).** Por tercera vez, y ahora con lectores aislados de dos modelos, ambos leen `1(N45)` en anverso 2, donde el ATF da `2(N45)`. Con esa lectura la cuenta cierra (227 = 227). Sigue siendo una errata *candidata*: los tres pares de lectores son modelos Claude y el locus ya se conocía.
- **P004248**, la discrepancia fresca más legible: los lectores evalúan 12 y 10 de 13 tokens sin ninguna desviación concordante. La foto parece reproducir el descuadre del ATF, que estaría entonces en la arcilla (error de escriba o convención contable).
- En las demás discrepancias frescas (sistemas ŠE derivados y subcasos), los lectores casi no dieron cuentas con confianza.

```{=html}
<figure class="tablet-fig">
<div class="tablet-grid">
<div class="tablet-photo-card">
<a href="https://cdli.earth/artifacts/387744" target="_blank" rel="noopener"><img src="https://cdli.earth/dl/photo/P387744.jpg" alt="Fotografía CDLI de P387744 (CUSAS 31, 111)" loading="lazy" /></a>
<span>Fotografía oficial en <a href="https://cdli.earth/artifacts/387744" target="_blank" rel="noopener">CDLI P387744</a></span>
</div>
<div class="tablet-schema-card">
<a href="figuras/fig4_P387744_errata.svg" target="_blank" rel="noopener"><img src="figuras/fig4_P387744_errata.svg" alt="Esquema ATF de P387744 (CUSAS 31, 111)" /></a>
<span><a href="figuras/fig4_P387744_errata.svg" target="_blank" rel="noopener">Abrir esquema a tamaño completo ↗</a></span>
</div>
</div>
<figcaption><strong>Figura 5.</strong> P387744 (CUSAS 31, 111): con el ATF, el anverso suma 287 y el reverso 227; la diferencia es exactamente un N45 (60). Tres pares de lectores ciegos leen 1(N45) en la línea 2, y con esa lectura la cuenta cierra. Exploratorio; requiere colación. Izquierda: fotografía cargada directamente desde el <a href="https://cdli.earth/artifacts/387744" target="_blank" rel="noopener">CDLI</a> (no redistribuida). Derecha: esquema dibujado a partir del ATF con los signos de Englund (CC BY).</figcaption>
</figure>
```

### 4.8 Las fracciones finas de ŠE no son verificables con este corpus (P09)

P09 no superó su compuerta de potencia y es **no evaluable**. Solo 16 ecuaciones auditables contienen una fracción fina (5 tablillas completas y 11 grupos intra-caso), y en 15 de ellas el resultado no depende de los valores. En 4, las fracciones aparecen igual en los dos lados y se cancelan (entre ellas están las 3 que cierran exactas). Las otras 11 son discrepancias que ninguna de las 360 asignaciones de esos valores cierra. Queda una sola ecuación sensible (P325235, reverso, caso 1), que no cierra ni con los valores publicados ni con los provisionales del código. La primera ronda había afirmado, sin probarlo, que las fracciones "siempre se cancelan". No es exacto, pero la conclusión práctica se sostiene: los valores de las fracciones finas de ŠE dependen por completo de la literatura (Englund 2004a), y la aritmética del corpus no puede verificarlos ni refutarlos. Un resultado ilustra lo poco que pesan: sustituir los valores provisionales por los publicados no cambió el estado de ninguna tablilla completa.

## 5. Discusión

Que las cuentas proto-cuneiformes sumen no sorprenderá a ningún asiriólogo. Sumarlas todas a la vez sirve para tres cosas: comprobar los valores de los signos, localizar las cuentas donde el escriba o la transliteración se apartan del total y encontrar tablillas repetidas. En el sistema S las sumas bastan para deducir N14 = 10, N34 = 60 y N48 = 600. En GAN2 y en ŠE no bastan, y en GAN2 el método llegó a dar un valor falso con una q pequeña. Sin un control que lo valide, un valor deducido así no es fiable.

**Resultados negativos.** P02 figuró como negativo en cuatro versiones del protocolo sin que nadie calculara su potencia, aunque P09 ya hacía ese cálculo. Cuando se hizo (P02c), resultó que la prueba no podía responder. Las redes de signos de P03 reflejaban la forma de escribir el ATF.

**Lectura de fotografías.** Los modelos de P08c aciertan alrededor del 80 % de las cuentas y se equivocan juntos, así que hoy no sirven para decidir si un descuadre es del escriba o de la transliteración. No ajustaron los números en las tablillas trampa y sin foto se abstuvieron. Lo que falta es una lectura humana. P08d (v2.6) la prepara con las mismas tablillas, controles y trampas, en una página web (`docs/lector/`).

**Trabajo relacionado.** No conocemos otra auditoría aritmética de todo el corpus proto-cuneiforme. Lo más cercano es el análisis de *subset-sum* de Born et al. (2023) sobre líneas de resumen proto-elamitas. Para las redes de signos, el precedente es Born y Kelley (2021).

**Quién encontró los errores.** Cerca de la mitad de las correcciones de la sección 6 vinieron de alguien que no había hecho el análisis: un lector ciego, la réplica de P01, un revisor, la bibliografía. Los tests no encontraron ninguna, porque repetían las suposiciones del código. Una revisión completa posterior a v2.4, hecha por otro agente de IA, encontró seis defectos más (D25–D30), entre ellos una figura del ensayo que mostraba datos simulados.

## 6. Correcciones

Afirmaciones que hicimos y después retiramos o rebajamos, en orden cronológico.

1. **La tabla "de Englund" de memoria estaba invertida (Ronda 1).** La hipótesis inicial para el sistema S (N45 = 600, N48 = 3.600) se escribió de memoria, sin bibliografía. Tres sumas exactas la contradijeron y P07 recuperó después N48 = 600 sin tabla. El cotejo posterior con Englund (2004a, fig. 4a) confirma los valores que los datos impusieron: N48 = 600 y N45 = 3 600. El error estaba en la memoria, no en las tablas publicadas, y los datos lo corrigieron antes de leerlas.
2. **"Validación externa del 100 % de P04" (Ronda 4).** Solo 2 de los 8 pares significativos tenían validación publicada (D3). Las p = 0 de P04 eran un redondeo de p analíticas (D2), y la BH se había aplicado a esas p (D9).
3. **P03 "bien apoyado" era un artefacto.** Los 193 signos "post-numerales" replicados reflejan la convención del ATF (`numeral , signo`), no la escritura; los pares de mayor PMI eran grupos parentéticos `( … )a` partidos por el tokenizador.
4. **P006250, "errata vista en la arcilla" (Ronda 4).** Un modelo que sabía que buscaba 8 cuñas vio 8. Un lector ciego contó 6, como el ATF. Bajó a "sin resolver" (D11).
5. **Kushim, "re-copia exacta de las 4 partidas" (Ronda 3).** Coinciden los números, no las etiquetas: 2 de las 4 partidas cambian de signo. Es un eco numérico, no una consolidación demostrada.
6. **El piloto de lectura ciega (P08) tenía una regla de orientación falsa** ("línea 1 = arriba a la derecha") y 9 de sus 20 "ecuaciones" no eran sumas.
7. **v2.2 se selló y ejecutó en el mismo commit (D12)**, su umbral J_signos fue post hoc (D13), su BH "empírica" se aplicó a 19 pares preseleccionados (D14), y su experimento "ciego" P08b entregaba el P-number de cada tablilla (D15), incluía una tablilla sin foto y 16 ya inspeccionadas en el piloto P08 o en el triaje visual de la Ronda 4 (D16; el texto congelado de v2.3 dice 11, cifra que no incluye el triaje). P08b nunca se ejecutó.
8. **La implementación de L2 en P01 estaba incompleta (D18)**, y la regla de colapso de subcasos se dispara con igualdades casuales (D20). Ningún test lo detectó, porque los tests compartían la interpretación del autor. Lo detectó la réplica en sala limpia.
9. **"Todos los valores coinciden con lo publicado" (borrador de este manuscrito).** Otro agente contrastó cada cifra con los archivos y encontró que las fracciones finas provisionales de ŠE no coinciden con Englund (D22), que 15 de los 18 casos de P01b son L2g, que la recuperación sin tabla falla fuera de S y que el control de memoria era poco informativo. Este texto ya está corregido.
10. **Un límite de uso cortó 18 lecturas de P08c (D21).** El ejecutor sellado reintentaba sin esperar. Las lecturas perdidas no habían producido ninguna salida; se completaron con una enmienda fijada antes de revelar la verdad, y la sensibilidad sin ellas da las mismas conclusiones.
11. **El verificador también se equivocó.** Dos cifras que introdujo el verificador de hechos de la Ronda 7 no se reproducen: las fracciones finas aparecían en 5 ecuaciones exactas y 13 discrepancias de P01c, no en 8 y 22; y 38 ecuaciones (no 32) cierran en un 5 % de las tablas nulas o menos. Las detectó el cotejo de v2.4 al recalcularlas desde los archivos. A su vez, un segundo verificador, al que se exigió el cálculo que reproduce cada corrección, encontró en el primer borrador de la sección 4.8 una afirmación falsa (que las fracciones "se cancelan" en 15 de las 16 ecuaciones; se cancelan en 4) y otra cifra de D16 (16 tablillas ya inspeccionadas en P08b, no 11).
12. **"Nivel A" (D24).** Desde v2.0, el texto del protocolo decía que el criterio de P01 se calcula en Nivel A, y el código siempre lo calculó con los Niveles A y H juntos. Lo detectó la revisión adversarial de v2.4. La conclusión no cambia: en Nivel A solo, 176 ecuaciones frente a un máximo nulo de 152.
13. **«No hay cadenas entre tablillas; 0 pares tras BH» (P02, D26).** La prueba por pares no podía dar otra cosa y la global no tenía potencia suficiente. P02 pasa a no evaluable (sección 4.4).
14. **La figura del nulo en el ensayo web era una simulación (D25).** Dibujaba una campana con la media y el máximo publicados y una desviación inventada, con un botón para «resimular». La distribución real tiene dos grupos separados. En otra figura, dos cifras de GAN2 (4 y 1) no eran las del archivo de resultados (3 y 2). El conversor web, además, seguía usando las fracciones de ŠE anteriores a D22, y el lector daba como discrepancia 21 tablillas que P01c y P01d ya habían resuelto.
15. **El orden «sello → resultado» no era comprobable desde fuera (D27).** En v2.0–v2.4 los dos llegaron a GitHub en el mismo push.
16. **La reproducción byte a byte solo funcionaba en Windows (D29).** Los hashes del corpus y de varios sellos se calcularon con finales de línea CRLF.
17. **«Solo 25 tienen la forma de un error pequeño» (D33).** Se publicó sin comparar con el azar. P10 muestra que saldrían casi las mismas por casualidad. También señalábamos las partidas `BA KI` como causa posible, y ninguna de las 72 las tiene (D32).

## 7. Límites

- **P01 no fue una prueba a ciegas (D28).** Las tablas de valores se ajustaron en la Ronda 1 con este mismo corpus, y ya entonces se compararon con 200 tablas aleatorias (166 ecuaciones frente a una media de 31). P01 repite esa comparación con otras reglas. Lo que la respalda es que la tabla de P01d y P01e coincide con la de Englund (2004a) en los signos principales, una fuente independiente de nuestro ajuste, aunque no de estas tablillas.
- **Qué mide el nulo de P01.** Si la tabla publicada cierra más cuentas que otras tablas, no si las cuentas de este corpus suman «más que el azar» en general.
- **Cronología.** El orden de sello y resultados solo tiene prueba externa desde v2.5 (D27).
- **El ATF no es la arcilla.** Todo P01–P07 opera sobre transliteraciones modernas, con sus convenciones y restauraciones. Los controles exactos de P08c pueden contener restauraciones guiadas por la propia aritmética.
- **Discrepancia no es error.** P01 cuenta como discrepancia cualquier reverso que no iguala al anverso, también los que no son un total. Las convenciones de Monaco (2005) que pudimos formalizar no explican ninguna de las 72: ninguna contiene `BA KI` y la regla de la fracción de referencia no cierra ninguna (P10).
- **Estructuras.** La regla de colapso de subcasos de v2.0 se dispara también ante igualdades casuales (D20). P01d lo corrige suponiendo que los pares `X.a`/`X.b` de una sola hoja pueden ser partidas paralelas. La L1 heredada de v2.0 se prueba sobre las entradas sin colapsar, de modo que en una cara con subcasos verdaderos suma cabecera y partidas; se conserva por comparabilidad, y el nulo la paga igual.
- **Metrología provisional.** Las fracciones finas de ŠE, GAN2:N08 y los sistemas B\*, EN y S′ no están verificados por sumas. Las fracciones finas de ŠE se tomaron de Englund (2004a) en v2.4 (D22), y P09 muestra que el corpus no puede verificarlas.
- **Lectores automáticos.** Ambos lectores de P08c son modelos Claude, con errores posiblemente correlacionados; el brazo sham y la compuerta de controles lo acotan, no lo eliminan. 29 de las 53 fotos llevan números de inventario modernos. Sin herramientas ni web no permiten consultar la transliteración; aun así, hay un análisis de sensibilidad sin ellas.
- **Potencia.** El corpus abierto contiene solo 6 discrepancias limpias nunca inspeccionadas con fotografía; cualquier prueba sobre ellas solo detecta efectos grandes.
- **Bibliografía.** Las obras de referencia sin acceso abierto (ATU 2, *Archaic Bookkeeping*, OBO 160/1, CUSAS) no se leyeron; lo que depende de ellas queda sin verificar.
- **Autonomía.** El proyecto lo ejecutaron en gran parte agentes de IA bajo supervisión humana. El orquestador tuvo acceso técnico a la verdad sellada de P08c; el registro de intentos y la cronología de git son la evidencia de que no hubo ejecuciones selectivas.

## 8. Disponibilidad y reproducción

Código, protocolos sellados, resultados y este manuscrito: <https://github.com/dariodemh/protocuneiforme>, con copia en Zenodo (<https://doi.org/10.5281/zenodo.25510442>). El corpus no se redistribuye. Se descarga del CDLI y se verifica contra los hashes publicados. Pasos:

```
pip install -r requirements.lock
python -m pytest -q
python run_pipeline.py --step fetch
python run_pipeline.py --step parse
python -m src.verify            # sellos, código congelado, cronología
python -m src.verify --rerun    # re-ejecuta los análisis sellados (requiere el corpus)
```

## Referencias

Leídas en el cotejo de la Ronda 7b (`analisis/13_literatura/informe.md`):

- Born, L., y K. Kelley. 2021. "A Quantitative Analysis of Proto-Cuneiform Sign Use in Archaic Tribute." *Cuneiform Digital Library Bulletin* 2021:6.
- Born, L., M. W. Monroe, K. Kelley y A. Sarkar. 2023. "Disambiguating Numeral Sequences to Decipher Ancient Accounting Corpora." En *Proceedings of the Workshop on Computation and Written Language (CAWL 2023)*, 71–81. ACL. doi:10.18653/v1/2023.cawl-1.9.
- CDLI Wiki. "Uruk IV/III metrological systems" (copia de 2022-09-20 en el Internet Archive).
- Englund, R. K. 2004a. "Proto-Cuneiform Account-Books and Journals." En M. Hudson y C. Wunsch (eds.), *Creating Economic Order*, 23–46. Bethesda: CDL Press.
- Englund, R. K. 2011. "Accounting in Proto-Cuneiform." En K. Radner y E. Robson (eds.), *The Oxford Handbook of Cuneiform Culture*, 32–50. Oxford University Press. doi:10.1093/oxfordhb/9780199557301.013.0002.
- Monaco, S. F. 2004. "Revisiting Jemdet Nasr Texts: IM 55580+." *Cuneiform Digital Library Bulletin* 2004:3.
- Monaco, S. F. 2005. "Unusual Accounting Practices in Archaic Mesopotamian Tablets." *Cuneiform Digital Library Journal* 2005:1.

Citadas, no leídas por este proyecto (sin acceso abierto):

- Damerow, P., y R. K. Englund. 1987. "Die Zahlzeichensysteme der Archaischen Texte aus Uruk." En M. W. Green y H. J. Nissen, *Zeichenliste der Archaischen Texte aus Uruk* (ATU 2). Berlín.
- Englund, R. K. 1998. "Texts from the Late Uruk Period." En J. Bauer, R. K. Englund y M. Krebernik, *Mesopotamien: Späturuk-Zeit und Frühdynastische Zeit* (OBO 160/1). Friburgo / Gotinga.
- Langdon, S. 1924. *Excavations at Kish* I. París: Geuthner.
- Lecompte, C. 2023. Reseña de CUSAS 31.
- Friberg, J. 1999. "Counting and Accounting in the Proto-Literate Middle East." *Journal of Cuneiform Studies* 51. doi:10.2307/1359734.
- Nissen, H. J., P. Damerow y R. K. Englund. 1993. *Archaic Bookkeeping*. University of Chicago Press.

Datos: Cuneiform Digital Library Initiative (https://cdli.earth); lista de signos proto-cuneiformes de R. K. Englund (https://github.com/cdli-gh/proto-cuneiform_signs, CC BY).
