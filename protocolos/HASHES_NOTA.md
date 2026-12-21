# Nota sobre los hashes sellados

Los SHA-256 de `SHA256SUMS.json`, `SHA256SUMS_v2_1.json`, `code_sha256` (en `protocolos_v2_1.json`) y del registro de P08 (`d96629a5…`) se calcularon sobre los archivos tal como están en la máquina de trabajo: Windows con `core.autocrlf=true`, es decir, con finales de línea **CRLF**. Git guarda esos archivos con **LF** (`.gitattributes`: `* text=auto`).

**Desde el 2026-12-21 no hace falta convertir nada:** `.gitattributes` fija el final de línea de cada archivo sellado, así que un clon en Windows, Linux o macOS contiene los bytes exactos que se sellaron. Si tu copia es anterior, borra esos archivos y ejecuta `git checkout -- .`. El corpus descargado también se escribe siempre con CRLF (`src/cdli_ingest.py`), porque su hash se calculó así (D29).

La columna LF de la tabla da el hash de la misma información con finales de línea normalizados. Esta nota se escribió después del congelamiento de v2.1 (commit `958d0d9`) y no modifica ningún archivo sellado.

| Archivo | SHA-256 sellado (CRLF) | SHA-256 normalizado (LF) |
|---|---|---|
| `analisis/05_metrologia_ciega/metrologia_ciega.py` | `4f3ea5197a4e07e0…` | `4f3ea5197a4e07e0e5b44aeeae4f4473022dcfafbf83a558026a293d1eb4189c` |
| `analisis/06_consolidacion_items/p02b_consolidacion_items.py` | `dda75166b7744f36…` | `8b94b25ae3c3ad3b2ad8079a497854122f8a49a814dc03ef863deb10206d0e57` |
| `analisis/07_p01b_l2b/l2b.py` | `dc22bc5a0788cc0c…` | `28c4bd0e8b472e7002a3d37dc77dbc5edcd1ef4c511abcccb1ff22739820a4dd` |
| `analisis/04_prediccion_ciega/registrar_predicciones.py` | `9001d83df3d7421e…` | `9001d83df3d7421e024cca3418e81f6a51c4b3bc2dc33076518f558969df4725` |
| `analisis/04_prediccion_ciega/evaluar_lecturas.py` | `d6b892b8c11c1388…` | `d6b892b8c11c138887e06a801aa8a235e9dd0169b6307b5f13732679da7364c5` |
| `src/metrology.py` | `fb8a9ed423174df2…` | `fb8a9ed423174df25e015b062c2d7b9e5ebc135f8212f1632325250da9dd218a` |
| `src/arithmetic_audit.py` | `3bda411e645b786a…` | `3bda411e645b786a29e2a60dbc4e1899d15a47068ba23b4da463a4b1611780f7` |
| `src/atf_parser.py` | `3474cef8ae219848…` | `3474cef8ae219848dbf10378c74c61ddbaeaa4b91be94cd7e4a36997ca29cbb2` |
| `run_pipeline.py` | `e0b4b6b43f106e9b…` | `e0b4b6b43f106e9b794c1360eff7feef1804e182e2efc0717f7a47f6ec2b19dd` |
| `config.py` | `93d53b959ff6ff6c…` | `93d53b959ff6ff6cf7f26af64ae978a941bcedbd7ce2547e3c513a168e136611` |
| `protocolos/protocolos_v2_1.json` | `e91156ad605d0438…` | `a58128fa8e377cea9b7cd77c3e518b60bb09a744742fc051938cc9bfff503fef` |
| `protocolos/protocolos_congelados.json` | `7d5959a17be8dcfe…` | `7d5959a17be8dcfe2184a56778aa591c883078ad5162a0d4eee664037efa523a` |
| `analisis/04_prediccion_ciega/predicciones_registradas.json` | `d96629a539d9c232…` | `3fb7eb85a31dfedd0071d894ee241221d35791fd48ac7e189ba7506242fe7262` |

## Qué prueba un sello, y qué no

Un SHA-256 prueba que un archivo no ha cambiado desde que se calculó. No prueba *cuándo* se calculó. El orden de los commits tampoco basta: las fechas las pone la máquina local. Lo que un tercero puede comprobar es cuándo recibió GitHub cada push, y en v2.0–v2.4 el sello y los resultados llegaron juntos (`evidencia_externa.json`, D27). Desde v2.5 el sello se publica antes de ejecutar, y el código se niega a correr si no está en el remoto.
