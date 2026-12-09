# Ronda 5 — Protocolo v2.1: metrología sin valores, L2b, consolidación por partidas y predicción ciega

Protocolo v2.1 congelado en el commit `958d0d9` (SHA-256 `e91156ad…`, con el hash de cada archivo de código dentro). Antes de congelar lo auditó un revisor adversarial independiente: se incorporaron 7 bloqueantes y 9 puntos importantes, y se rechazó una sugerencia con motivo. Las predicciones de P08 se sellaron en `d680531` y su evaluador primario en `c52ed52`, ambos antes de leer ninguna foto.

## Resumen

| Protocolo | Veredicto | Resultado clave |
|---|---|---|
| **P07** Metrología sin valores | S: **control positivo superado**; objetivos: **ninguno resuelto** | Sin recibir ninguna tabla, la votación recupera en S **N14 = 10, N34 = 60 y N48 = 600** (49, 11 y 3 tablillas independientes; máximos del nulo 11, 5 y 2; p < 10⁻⁴; estables; mismos valores en Uruk III y IV). ŠE no se resuelve: con las reglas estrictas solo quedan 2 ecuaciones totalmente determinadas. GAN2, B y S′ no son evaluables (14, 8 y 1 ecuaciones; el control semi-sintético recupera < 2 %). El control negativo EN **falló** (ver abajo). |
| **P01b** Estructura L2b | **bien_apoyado** | 18 tablillas (7 A, 11 H, ninguna con signos provisionales) con una línea del reverso igual a Σ anverso junto a líneas que no suman, frente a una media de 3,1 (tablas aleatorias) y 3,4 (emparejamiento estructural); p = 0,001 en ambos nulos. |
| **P02b** Consolidación por partidas | **no_evaluable** (por regla pre-registrada) | El par Kushim no sale como candidato. Motivo: P005374 repite **los números** de P005375, pero en 2 de las 4 partidas cambia la etiqueta (KINGAL → GAL~a SA~c; BARA3 → E2~b) y una está dañada. En todo el corpus solo hay 4 pares de contención exacta. |
| **P08** Detector de erratas (piloto) | **H_detector no apoyada** (primario); **no concluyente** (secundario) | 5 tablillas con diferencias foto-ATF, 2 aciertos de locus (40 %) frente a una cobertura de azar del 46 %. Por token: OR = 8,75, p = 0,029, pero solo 3 unidades con diferencias (mínimo 8). **Una errata candidata: P387744.** |

## Lo que cambia respecto de rondas anteriores

1. **P006250 baja de "posible errata vista en la arcilla" a "sin resolver".** Un lector ciego cuenta **6** N01 en obv 1.3, lo mismo que el ATF. La lectura de 7–8 de la Ronda 4 la hizo un modelo que sabía que buscaba 8 (desviación D11).
2. **El relato de Kushim estaba sobreinterpretado.** No es "re-copia exacta de las mismas 4 partidas": coinciden los números, no las etiquetas. Es un eco numérico dentro del archivo, no una consolidación por re-copia demostrada.
3. **P003761 no era una errata de la síntesis sino ambigüedad de sistema** (Δ −10 en S, Δ −6 en ŠE). P01 v2.0 elegía el sistema de menor |Δ|, una regla sin justificar (D5).
4. **La validación externa de P04 es de 2/8, no del 100 %** (D3). Los p = 0 de P04 son un redondeo de p analíticas (D2), y la BH se aplicó a esas p y no a las empíricas (D9).
5. **9 de las 20 "ecuaciones" de P08 no eran sumas** (p. ej. 1(N01) = 1(N01) + 1(N01)). El registro las incluyó porque la regla de selección no filtraba la estructura.

## P07 en detalle

- **Lo que se usa como dato previo:** la asignación de signos a sistemas (Englund/Damerow) y la unidad de cada clase. No se usa ninguna tabla de valores. Por eso se habla de "metrología sin valores" y no de "metrología ciega".
- **S**: 148 ecuaciones de 123 unidades independientes (clústeres de copias de P04). Ronda 1: N14 = 10 (49 unidades), N34 = 60 (11) y N48 = 600 (3). N45 se queda sin resolver (votos 96, 100, 3 598, 92: dispersos). La tasa de cierre de las ecuaciones totalmente determinadas es del 51 %. En el hold-out por clúster, la tabla de entrenamiento cierra 18 de 43 ecuaciones de prueba, frente a una media de 2,1 de 1 000 tablas aleatorias (máximo 18; p = 0,021). Es informativo: ese nulo preserva el orden de los signos.
- **Por qué importa N48 = 600:** es el valor que la Ronda 1 decidió por "duelo" entre dos hipótesis. Aquí sale sin proponer ninguna, con 3 tablillas independientes, aunque con un margen estrecho frente al nulo (máximo 2).
- **El control negativo EN falló por una razón diagnosticable.** Aceptó N08 = 1 × N07~a (8 unidades, q = 0,001). No es una suma, es una fórmula: 8 tablillas de Uruk IV del mismo lote (W 9578/9579/9655, ATU 5) escriben **1 N07~a en el anverso y 1 N08 en el reverso**. P07 cuenta una sustitución de signo 1:1 como evidencia de valor 1. No afecta a los valores aceptados en S (10, 60 y 600 exigen acarreo), pero sí afectaría a objetivos de valor 1. Por la regla pre-registrada, ningún objetivo puede declararse resuelto; en la práctica no se aceptó ninguno. **Para v2.2:** excluir ecuaciones "1 X = 1 Y" con un solo token por lado.
- **ŠE:** el negativo es estructural. Las tablillas de cebada usan subtotales (L2/L3/L2b), que la regla estricta "reverso de una sola línea" excluye. La Ronda 1 verificó ŠE con esas estructuras y conociendo el orden de los signos. El corpus **no** permite reconstruir ŠE sin valores con ecuaciones simples.

## P08 en detalle (piloto)

- **Lectura:** 5 lectores ciegos (modelos de visión), uno por lote, sin acceso al ATF con cuentas, a las predicciones ni al repositorio. Leyeron en las fotos oficiales del CDLI, con recortes y ampliación.
- **Fallo de diseño propio:** las instrucciones decían "la línea 1 de la columna 1 es la casilla de arriba a la derecha". Los cinco lectores encontraron que en estas fotos los numerales están a la izquierda de cada casilla y el orden de columnas no cuadra; varios ubicaron las líneas por el contenido de los signos. Por eso 8 de 20 tablillas no fueron evaluables.
- **Evaluables:** 7 tablillas que son ecuaciones reales y con al menos un 50 % de tokens legibles.
- **Errata candidata P387744 (CUSAS 31, 111):** obv 2 `2(N45) 4(N14)`; el lector ve «1 círculo grande + 4 pequeños en 2×2. Muy claro». Con 1 N45 la cuenta cierra exacta (227 = 227). El locus estaba pre-registrado. Ver `08_dossier_colacion/dossier.md`.
- **Diseño confirmatorio para v2.2:** dos lectores de modelos distintos, regla de orientación corregida, imágenes renombradas, 20 tablillas de control que sí cierran intercaladas a ciegas, κ ≥ 0,6.

## Archivos

- `04_prediccion_ciega/`: registro (`predicciones_registradas.json`), evaluadores (`evaluar_lecturas.py`, primario; `evaluar_lecturas_v2_1.py`, secundario declarado post hoc), lecturas ciegas (`lecturas_ciegas/`) y resultado (`evaluacion.json`). Las fotos no se versionan (son del CDLI).
- `05_metrologia_ciega/`: `metrologia_ciega.py`, `resultados.json`, `run.log`.
- `06_consolidacion_items/`: `p02b_consolidacion_items.py`, `resultados.json`, `run.log`.
- `07_p01b_l2b/`: `l2b.py`, `resultados.json`, `run.log`.
- `08_dossier_colacion/dossier.md`: P006250 (sin resolver) y P387744 (errata candidata).
- `../protocolos/protocolos_v2_1.json`, `SHA256SUMS_v2_1.json`, `HASHES_NOTA.md` (hashes CRLF frente a LF).
