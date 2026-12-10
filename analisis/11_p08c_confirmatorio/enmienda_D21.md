# Enmienda D21 a la ejecución de P08c (v2.3): lecturas perdidas por el límite de uso

**Fecha:** 2026-12-10, antes de revelar la verdad sellada y antes de cualquier evaluación. El protocolo v2.3 y su código sellado no cambian.

## Qué pasó

Durante la pasada de lectura (`p08c_lectores.py --run`), a las 05:26:48 UTC el plan de uso alcanzó su límite de sesión. A partir de ese momento, cada invocación devolvió `api_error_status: 429`, `api_error: usage_limit_reached` ("resets 4:20am America/Lima") **antes de que el modelo produjera nada**: cero tokens de salida del lector en los 54 intentos fallidos (comprobado en sus transcripciones). El ejecutor sellado reintenta sin esperar, así que los 3 intentos de cada una de esas lecturas se agotaron en unos 4 segundos. Resultado: 88 de 106 lecturas válidas; faltan 10 del lector A y 8 del lector B. El estado se versionó tal cual en el commit `f778a72`.

## Por qué no es un re-sorteo

La política pre-registrada ("una lectura válida no se repite jamás; solo se reintentan fallos de infraestructura, hasta 3 intentos") existe para impedir que se descarte una lectura por su contenido. Aquí no hay contenido que descartar: ninguno de los 54 intentos llegó al modelo. La política no previó un fallo de infraestructura que dure horas, y un reintento sin espera no es un reintento.

## Regla de la enmienda (fijada antes de ejecutarla)

1. Solo se completan las lecturas (lector, código) que no tienen lectura válida y cuyos **3** intentos terminaron todos con `api_error_status: 429` y cero tokens de salida del lector. Son exactamente las 18 que lista `f778a72`.
2. Sus transcripciones fallidas se renombran de `<código>.intentoK.jsonl` a `<código>.intentoK.429.jsonl`: siguen en el repositorio y en la auditoría de aislamiento, y la nueva pasada no las sobrescribe.
3. Se ejecuta **una** pasada con el mismo código sellado (`p08c_lectores.py --run`), los mismos paquetes y las mismas imágenes, después del reinicio de la cuota. Las lecturas ya válidas no se tocan (el ejecutor las salta). Si alguna vuelve a fallar por 429, se repite la pasada tras el siguiente reinicio, con la misma regla; cualquier otro fallo sigue la política original.
4. El orquestador no abre la verdad sellada ni ejecuta el evaluador hasta que la pasada termine.
5. Análisis de sensibilidad declarado: el evaluador se ejecuta también **solo con las 88 lecturas de la primera pasada** (marcando como no evaluables las 18 completadas después), y se informan ambas versiones. El orden de las lecturas fue aleatorio (barajado determinista), así que las 18 perdidas no dependen del brazo.

## Desviación

**D21 (ejecución de P08c):** el ejecutor sellado no espera entre reintentos, y un límite de uso de varias horas agotó los 3 intentos de 18 lecturas sin que el modelo produjera salida. Se completan tras el reinicio de cuota según la regla anterior.
