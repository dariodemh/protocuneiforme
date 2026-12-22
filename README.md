# proto_cuneiforme

[English summary](README.en.md) · DOI [10.5281/zenodo.25510442](https://doi.org/10.5281/zenodo.25510442)

Comprobamos las sumas de las 6.642 tablillas administrativas proto-cuneiformes (Uruk V–III, c. 3350–3000 a. C.) que tiene transliteradas el [CDLI](https://cdli.earth). El trabajo lo hicieron en gran parte agentes de IA y todavía no lo ha revisado ningún asiriólogo.

Para leer: el [ensayo](https://dariodemh.github.io/protocuneiforme/ensayo.html), el [informe técnico](https://dariodemh.github.io/protocuneiforme/articulo.html) y el [lector de tablillas](https://dariodemh.github.io/protocuneiforme/).

**¿Lees proto-cuneiforme?** Nos falta una lectura humana de varias fotos. La [página de lectura](https://dariodemh.github.io/protocuneiforme/lector/) empieza con diez tablillas. Es mejor usarla antes de seguir leyendo, porque aquí abajo se habla de algunas de ellas.

## Resultados

| Pregunta | Análisis | Respuesta |
|---|---|---|
| ¿Los valores publicados cierran más cuentas que otros? | P01e | Sí. 274 ecuaciones exactas; ninguna de 10.000 tablas de valores al azar pasa de 248 (p = 0,0001). 116 cierran con cualquier tabla; sin ellas, 158 frente a unas 30 |
| ¿Qué explica las 72 cuentas que no cierran? | P10 | Nada que se vea en las sumas. 17 encajan con «una cuña de más o de menos», pero por azar serían 16; 48 no encajan con ninguna explicación |
| ¿Se pueden deducir los valores solo de las sumas? | P07b | En el sistema S, sí: N14 = 10, N34 = 60 y N48 = 600, como en Englund. En los demás sistemas, no |
| ¿Se comprueban las fracciones pequeñas de cebada? | P09 | No se puede. En 15 de las 16 ecuaciones que las contienen, el resultado no depende de su valor |
| ¿Hay copias y duplicados? | P04b | Cuatro pares; el CDLI ya tenía anotados dos. En una búsqueda exploratoria, CUSAS 31, 005 repite el anverso de la tablilla de Kish. Puede ser una réplica moderna, una copia antigua o un error de datos ([esquema](paper/figuras/fig5_P006429_Kish.svg)) |
| ¿Unas tablillas resumen a otras? | P02c | No lo sabemos. La prueba necesitaría 14 casos para detectarlos y hay 12 posibles como mucho |
| ¿Pueden los modelos de IA leer las fotos? | P08c | Todavía no. Aciertan el 82 % y el 79 % en los controles y pedíamos el 90 % |
| ¿Hay algún error en la transliteración? | P08 | Quizá en P387744 (CUSAS 31, 111). Los lectores de IA ven 1(N45) donde el ATF da 2(N45), y así la cuenta cierra ([esquema](paper/figuras/fig4_P387744_errata.svg)). Falta una lectura humana |

P01b quedó incluido en P01c, y P03 se retiró porque medía la forma de escribir las transliteraciones.

## Cómo comprobarlo

```bash
pip install -r requirements.lock
python -m pytest -q
python run_pipeline.py --step fetch    # descarga el corpus del CDLI (~60 MB)
python run_pipeline.py --step parse
python -m src.verify                   # sellos y orden de los commits
python -m src.verify --rerun           # repite los análisis y compara byte a byte (unos diez minutos)
```

- Cada análisis tiene un protocolo en `protocolos/`, escrito y sellado con SHA-256 antes de ejecutarlo. La v2.2 se selló y se ejecutó en el mismo commit (D12).
- Hasta la v2.4, el sello y los resultados llegaron a GitHub en el mismo push, así que el orden solo consta en commits locales (D27). Desde la v2.5 el sello se publica antes y el programa no se ejecuta si no lo está. Las fechas están en `protocolos/evidencia_externa.json`.
- Las tablas de valores de P01 se ajustaron con este mismo corpus antes del primer protocolo (D28). Las respalda que coinciden con las de Englund (2004a).
- Un agente que no vio nuestro código programó P01 por su cuenta (`analisis/10_replicacion_sala_limpia/`) y encontró un error en el nuestro. Otro cotejó los valores con la bibliografía (`analisis/13_literatura/`).

## Correcciones

| Lo que dijimos | Lo que pasó |
|---|---|
| N45 = 600 y N48 = 3 600 en el sistema S | Era al revés. La tabla se escribió de memoria |
| Los duplicados de P04 estaban todos publicados | Lo estaban 2 de 8 (D3) |
| Hay signos que van siempre después del numeral (P03) | Es la forma en que el CDLI escribe el ATF |
| En P006250 se ven 8 cuñas | Quien lo leyó sabía lo que buscaba. A ciegas se leyeron 6 y 5 (D11) |
| Una cuenta de Kushim copia cuatro partidas de otra | Coinciden los números, pero en dos cambian los signos |
| La prueba ciega de la v2.2 era ciega | La lista llevaba el número de cada tablilla. No se llegó a hacer (D13–D17) |
| 23 cuentas no cerraban | El programa no reconocía los reversos con subtotales y total (D18, D20) |
| Todos los valores coincidían con los publicados | Las fracciones pequeñas de cebada, no (D22). Corregirlas no cambió ninguna tablilla completa |
| El criterio de P01 usaba solo tablillas intactas | Incluía las que tienen daños leves (D24). Solo con las intactas sale lo mismo |
| No hay cadenas entre tablillas (P02) | La prueba no podía detectarlas (D26) |
| 25 de las 72 cuentas que no cierran tienen un error pequeño | Por azar saldrían casi las mismas (D33) |
| La figura 2 del ensayo mostraba las 200 tablas al azar | Los datos de la figura eran simulados (D25) |
| Todo se reproduce byte a byte | Solo en Windows (D29). Ya funciona también en Linux |

La lista completa, con sus fechas, está en `analisis/SINTESIS.md`.

## Estructura

| Ruta | Contenido |
|---|---|
| `protocolos/` | Protocolos v2.0–v2.6, sus sellos SHA-256 y cuándo los recibió GitHub (`HASHES_NOTA.md`, `evidencia_externa.json`) |
| `src/` | Parser ATF, metrología, P01 (`arithmetic_audit.py`), P01c (`p01c.py`), P01d (`p01d.py`), P01e (`p01e.py`), P09 (`p09.py`), P02c (`p02c.py`), P08d (`p08d.py`), P10 (`p10.py`), P02–P04, verificador (`verify.py`) |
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

Morales, Dario. 2026. *proto_cuneiforme: auditoría computacional de la contabilidad proto-cuneiforme*. Zenodo. https://doi.org/10.5281/zenodo.25510442

Ese DOI lleva siempre a la versión más reciente. Para citar exactamente la 2.6.0: https://doi.org/10.5281/zenodo.25510443. Los datos están también en `CITATION.cff`.

## Licencia

Código bajo licencia MIT (`LICENSE`). Datos del CDLI y dibujos de signos bajo sus licencias respectivas.
