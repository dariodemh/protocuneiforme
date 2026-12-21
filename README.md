# proto_cuneiforme

[English summary](README.en.md)

**Auditoría computacional de la contabilidad más antigua que se conserva**: las 6.642 tablillas administrativas proto-cuneiformes de Uruk V–III (casi todas de Uruk IV–III, c. 3350–3000 a. C.) transliteradas en el [CDLI](https://cdli.earth), comprobadas con aritmética racional exacta, protocolos congelados por SHA-256, modelos nulos, lectura ciega de fotografías y una réplica independiente en sala limpia.

> Este repositorio informa sus resultados negativos y sus propias correcciones con la misma prominencia que sus hallazgos. Ver [Lo que salió mal](#lo-que-salió-mal-y-cómo-se-corrigió).

## Resultados en una página

| Pregunta | Protocolo | Resultado | Nivel |
|---|---|---|---|
| ¿Cierra la tabla metrológica publicada más cuentas que otras tablas? | P01 → P01c → P01d → **P01e** (v2.5) | **274** ecuaciones exactas no triviales; ninguna de 10.000 tablas aleatorias llega (media 146, máx. 248; p = 0,0001). Sin las 116 que cierran con cualquier tabla: **158 frente a unas 30**, cinco veces más. Solo Nivel A: 176 frente a máx. 159 | bien apoyado |
| ¿Confirma la aritmética las fracciones de ŠE publicadas? | **P09** (v2.4) | **No se puede saber**: en 15 de las 16 ecuaciones donde aparecen, el resultado no depende de sus valores (en 4 se cancelan; 11 son descuadres que ninguna asignación de esos valores cierra). Sus valores dependen solo de la literatura | no evaluable |
| ¿Se recuperan los valores de los numerales sin tabla? | P07b | **N14 = 10, N34 = 60, N48 = 600** en el sistema S, idénticos a los publicados por Englund. Fuera de S falla: en GAN2 propone N14 = 10 (publicado: 18); ŠE no se recupera | S: bien apoyado (N48 con margen estrecho); fuera de S: no fiable |
| ¿Hay copias y duplicados? | P04b | 4 pares; 2 ya registrados como duplicados en el CDLI. Exploratorio: **CUSAS 31, 005 copia signo por signo el anverso de la tablilla de Kish** (posible réplica moderna, copia antigua o error de datos; sin publicación que conozcamos; [esquema](paper/figuras/fig5_P006429_Kish.svg)) | apoyado |
| ¿Hay cadenas de consolidación entre tablillas? | P02 / P02b → **P02c** (v2.5) | **No se puede saber con esta prueba**: 12 enlaces frente a 22 esperados, pero haría falta plantar 14 cadenas para detectarlas con potencia 0,80, y la prueba por pares no podía dar positivo. Sí hay una cota: como mucho 12 cadenas de este tipo entre 664 pares | no evaluable |
| ¿Subtotales que igualan el anverso junto a líneas que no suman? | P01b | 18 tablillas frente a ~3 esperadas (p = 0,001), pero 15 son cuentas L2g que P01c ya cuenta como exactas | subsumido en P01c |
| ¿Redes de signos "antes/después del numeral"? | P03 | Artefacto de la convención del ATF | retirado |
| ¿Pueden lectores automáticos ciegos separar erratas de errores de escriba? | **P08c** (v2.3) | **No todavía**: compuerta de validez no superada (exactitud 0,82 y 0,79 frente a 0,90). No fuerzan sumas (0/12 sham) y sin foto se abstienen; κ = 0,81 entre ellos | negativo informativo |
| ¿Errata candidata? | P08 piloto + 5c + P08c | **P387744** (CUSAS 31, 111): tres pares de lectores ciegos leen 1(N45) donde el ATF da 2(N45); con ello la cuenta cierra ([esquema](paper/figuras/fig4_P387744_errata.svg)) | exploratorio (lectores Claude) |

El ensayo interactivo largo (*Lo que suman las tablillas*) está en [`docs/ensayo.html`](docs/ensayo.html), y el informe técnico completo (con métodos, resultados y límites) en [`docs/articulo.html`](docs/articulo.html) (fuente: `paper/manuscrito.md`).

## Cómo creerle a este repositorio (o no)

Todo lo que sigue se puede comprobar sin confiar en el texto:

```bash
pip install -r requirements.lock   # versiones exactas verificadas (Python 3.13)
python -m pytest -q                # 60 tests: controles sintéticos positivos y negativos de cada protocolo
python run_pipeline.py --step fetch && python run_pipeline.py --step parse   # descarga el corpus del CDLI (~60 MB)
python -m src.verify               # sellos SHA-256, código congelado, orden congelar → ejecutar en git
python -m src.verify --rerun       # re-ejecuta los análisis sellados y compara byte a byte (requiere el corpus)
```

1. **Pre-registro.** Cada hipótesis se congela en `protocolos/` antes de ejecutarla sobre el corpus. Desde v2.1 el sello incluye el SHA-256 de cada script. `src/verify.py` comprueba que el commit del sello sea anterior al de los resultados. La única excepción, v2.2 (sellada y ejecutada en el mismo commit), está declarada (D12), y sus resultados se reproducen byte a byte. **Límite (D27):** en v2.0–v2.4 el sello y los resultados llegaron a GitHub en el mismo push, así que su orden descansa en commits locales. En v2.5 el sello se publicó ocho minutos antes que los resultados, y el código se niega a ejecutarse si no está publicado (`protocolos/evidencia_externa.json`). Además, las tablas de P01 se habían ajustado con este mismo corpus en la Ronda 1 (D28): lo que las respalda es que coinciden con Englund.
2. **Modelos nulos.** Ningún positivo se informa sin compararlo con un nulo: tablas metrológicas aleatorias que preservan el orden de los signos, permutaciones, nulos emparejados por tamaño y BH.
3. **Jueces externos.** Una **réplica en sala limpia** reimplementó P01 a partir del texto del protocolo y encontró un error de implementación que ningún test había visto (`analisis/10_replicacion_sala_limpia/`). Un **cotejo bibliográfico** confirmó los valores principales con Englund 2004a y mostró que las fracciones finas provisionales de ŠE no coinciden (D22) (`analisis/13_literatura/`). Un **verificador de hechos** contrastó cada cifra del manuscrito con los archivos. **Revisiones adversariales** precedieron a los congelamientos de v2.1, v2.3, v2.4 y v2.5 (`analisis/11_p08c_confirmatorio/revision_adversarial.md`; v2.4 y v2.5: campo `revision_adversarial` de su protocolo).
4. **Lectura ciega.** Las afirmaciones sobre la arcilla se someten a lectores aislados (sin herramientas, sin contexto, sin la transliteración) con la verdad sellada por hash antes de leer.

## Lo que salió mal, y cómo se corrigió

| Afirmación original | Qué pasó |
|---|---|
| Tabla del sistema S "de Englund" escrita de memoria (N45 = 600) | Los datos la contradijeron; la literatura confirma N48 = 600, N45 = 3 600 |
| "Validación externa del 100 %" de P04 | Era 2 de 8 pares (D3) |
| P03 "bien apoyado" | Artefacto de la convención del ATF (`numeral , signo`) |
| P006250: "8 cuñas vistas en la arcilla" | Lectura no ciega; un lector ciego contó 6 = ATF (D11) |
| Kushim: "re-copia exacta de 4 partidas" | Coinciden los números, no las etiquetas: eco numérico |
| v2.2: sello, umbral, BH y experimento "ciego" | Mismo commit (D12), umbral post hoc (D13), BH sobre 19 pares preseleccionados (D14), manifiesto con P-numbers (D15–D17) |
| P01: estructura L2 | Implementada a medias desde v2.0; la réplica en sala limpia lo detectó (D18). El colapso de subcasos se dispara con igualdades casuales (D20; corregido en P01d) |
| "Todos los valores metrológicos coinciden con lo publicado" | Falso para las fracciones finas provisionales de ŠE (D22); lo detectó el verificador de hechos. Corregidas en v2.4: no cambian ninguna tablilla completa |
| P08c: 18 lecturas | Cortadas por un límite de uso sin salida del modelo; completadas con una enmienda previa a la revelación (D21); misma conclusión sin ellas |
| Cifras del verificador de hechos ("8 exactas y 22 discrepancias" con fracciones; "32" ecuaciones informativas) | No se reproducen: 5 y 13; 38. Las detectó el recálculo de v2.4 |
| Criterio de P01 "en Nivel A" | El código siempre calculó Niveles A y H juntos (D24). Solo Nivel A, la conclusión es la misma |
| P02: "no hay cadenas; 0 pares tras BH" | La prueba por pares exigía 309 pares significativos a la vez: no podía dar otra cosa (D26). P02c mide la potencia global y tampoco alcanza. Pasa a no evaluable |
| Ensayo, figura 2: "200 tablas nulas" | Era una campana simulada, no los datos (D25). El nulo real tiene dos jorobas: las tablas que aciertan N14 = 10 y las que no |
| "Se reproduce byte a byte" | Solo en Windows: los sellos dependían de los finales de línea (D29). Corregido y comprobado en Linux con una descarga nueva |

Detalle en `analisis/SINTESIS.md` y en la sección 6 del manuscrito (`paper/manuscrito.md`).

## Estructura

| Ruta | Contenido |
|---|---|
| `protocolos/` | Protocolos v2.0–v2.5, sus sellos SHA-256 y cuándo los recibió GitHub (`HASHES_NOTA.md`, `evidencia_externa.json`) |
| `src/` | Parser ATF, metrología, P01 (`arithmetic_audit.py`), P01c (`p01c.py`), P01d (`p01d.py`), P01e (`p01e.py`), P09 (`p09.py`), P02c (`p02c.py`), P02–P04, verificador (`verify.py`) |
| `analisis/` | Una carpeta por ronda, con su script, resultados e informe; `SINTESIS.md` es la bitácora |
| `paper/` | Manuscrito (`manuscrito.md`), figuras (`figuras.py`) y esquemas de tablillas dibujados desde el ATF (`tablillas.py`) |
| `docs/` | Lector web sin servidor (`index.html`), desplegable tal cual |
| `tests/` | Controles sintéticos y de regresión |

## Datos

El corpus no se redistribuye. `python run_pipeline.py --step fetch` lo descarga del CDLI en `data/raw/`. `python -m src.verify` comprueba que sea el mismo snapshot (SHA-256 combinado `6d39080f…`, descargado el 2026-12-09; una descarga del 2026-12-21 dio el mismo hash). Si el CDLI edita alguna transliteración, el hash dejará de coincidir. Los dibujos de signos de `analisis/11_p08c_confirmatorio/clave_signos/` y de los esquemas de tablillas (`paper/figuras/fig3`–`fig5`) son de la lista de signos de R. K. Englund ([cdli-gh/proto-cuneiform_signs](https://github.com/cdli-gh/proto-cuneiform_signs), CC BY).

## Lector web

`docs/index.html` funciona sin servidor: `python -m http.server 8080 -d docs`. Incluye la tabla de resultados, el lector de tablillas, las copias y duplicados, los enlaces de P02 y un conversor metrológico. `python deploy_hostinger.py` sube solo `docs/`.

## Orquestación

`AGENTS.md` describe el reparto de tareas entre modelos que se usó para operar el proyecto.

## Citar

`CITATION.cff` (GitHub muestra el botón «Cite this repository»).

## Licencia

Código bajo licencia MIT (`LICENSE`). Datos del CDLI y dibujos de signos bajo sus licencias respectivas.
