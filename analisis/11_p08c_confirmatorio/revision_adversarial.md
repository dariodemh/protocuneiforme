# Revisión adversarial del borrador v2.3 y respuestas

**Revisor:** agente independiente (Claude Opus 5.5) con acceso de lectura al repositorio, encargado de encontrar fallos antes del congelamiento. **Fecha:** 2026-12-09. **Veredicto del revisor sobre el borrador:** 7 bloqueantes; "en este estado v2.3 no debe congelarse".

Cada punto con su respuesta. "Aceptado" significa que el diseño congelado lo incorpora.

## Bloqueantes

1. **Los lectores reciben el contexto del proyecto.** Un subagente lanzado desde el repositorio recibe AGENTS.md (con la hipótesis), el índice de memoria y el estado de git. El propio revisor era la prueba. → **Aceptado, rediseño completo.** Los lectores ya no son subagentes: cada lectura es una invocación nueva de `claude -p` en una carpeta vacía fuera del repositorio, con `--setting-sources ""`, `--tools ""`, `--strict-mcp-config`, `--no-session-persistence` y un prompt de sistema propio. Las imágenes van dentro del mensaje. Prueba empírica previa (con un glifo, no con una tablilla del estudio): el modelo declaró no tener herramientas ni conocer ningún CLAUDE.md, AGENTS.md, repositorio o memoria, y el evento `init` registró `tools: []`, `mcp_servers: []`.
2. **La verdad sellada está al alcance de los lectores, y la auditoría de fuga es una lista negra con huecos.** → **Aceptado, y resuelto de raíz:** sin herramientas no hay acceso a ningún archivo ni a la web. La lista negra se sustituye por una auditoría de aislamiento sobre cada transcripción completa: `init` con `tools` ⊆ {StructuredOutput} y `mcp_servers` = [], y ningún uso de otra herramienta. Las transcripciones completas se versionan con las lecturas.
3. **Los lectores pueden forzar las cuentas para que cierren**, y ese sesgo (correlacionado entre dos modelos Claude) imitaría una errata. → **Aceptado.** (a) Brazo **sham**: 8 tablillas exactas con una línea del anverso oculta; si las desviaciones concordantes hacen cerrar la ecuación reducida en más de 1 de 8, la compuerta falla. (b) El esqueleto ya no lleva roles ("total", "partida"). (c) Las instrucciones dicen explícitamente que no hay que intentar que sumen. (d) Sensibilidad con solo confianza `alta`.
4. **E3 confunde errata con dificultad de lectura y con el número de tokens.** → **Aceptado.** La prueba primaria pasa a ser **intra-tablilla y específica de locus**: en las discrepancias frescas, aciertos (desviación concordante con la cuenta predicha) en los tokens predichos por P01c frente a desviaciones concordantes en los demás tokens. La comparación entre brazos queda como descriptiva.
5. **La definición de token es incoherente.** → **Aceptado.** Los extras (`otros_numerales`) cuentan como errores en E1. Un signo dado dos veces con cuentas distintas no es evaluable. Los tokens ATF repetidos en una línea se suman. La sustitución reemplaza el total de ese signo en la línea.
6. **"Error de escriba respaldado" no exigía leer el token crítico.** → **Aceptado.** La clase pasa a llamarse `ATF_confirmado_por_foto` y exige que todos los tokens de loci predichos sean evaluables por ambos e iguales al ATF, que ningún lector vea un signo ausente predicho y que no haya ninguna desviación concordante. Se declara que la foto no distingue un error del escriba de un supuesto estructural o metrológico equivocado.
7. **Nada estaba sellado.** → **Aceptado.** `code_sha256` incluye los 13 archivos de código e instrucciones, más el directorio de glifos. `inputs_sha256` incluye `outputs/parsed_tablets.json`. El preparador y el evaluador comprueban el sello, y el evaluador comprueba el hash de la verdad sellada.

## P01c

8. **El docstring decía "con y sin colapso", pero v2.0 usa solo la variante colapsada; probar las dos cuenta dos veces cabecera y partidas.** → **Aceptado.** L2g usa las mismas entradas efectivas que L2/L3 de v2.0 (colapsadas si hubo colapso, si no crudas). Corregidos el código y el docstring.
9. **D19 ignoraba la notación y usaba longitudes sin colapsar.** → **Aceptado.** Trivial = una línea de anverso y dos de reverso con notación idéntica, sobre entradas efectivas. `6(N01) = 1(N14) = 1(N14)` sí informa. La comparación con v2.0 informa también los cambios de no trivial a trivial.
10. **L2g con números pequeños pasa en el 100 % de las tablas nulas.** → **Aceptado.** La comparación informa la tasa de acierto nula de cada tablilla que cambia de clase.

## Integridad

11. **El orquestador puede leer la verdad sellada en cualquier momento.** → **Parcial.** Cifrarla con una clave que solo tenga el humano requiere su presencia, y esta ejecución es autónoma. Mitigación: la verdad vive fuera del repositorio y su hash se versiona antes de la primera lectura; la política de ejecución está pre-registrada (una lectura por lector y tablilla, nunca se repite una lectura válida, solo se reintentan fallos de infraestructura, hasta 3 intentos, todos registrados en `intentos.jsonl`); y el evaluador es automático. **Límite declarado:** el orquestador podría haberla abierto; el registro de intentos y la cronología de git son la evidencia de que no hubo ejecuciones selectivas. La comprobación de fotos distingue 404 de errores de red, reintenta y aborta si no puede decidir. Una sola preparación por carpeta.
12. **`verify.py` no comprobaba el orden interno de v2.3 ni re-ejecutaba P01c.** → **Aceptado.** Orden exigido: P01c → selección → hash de la verdad → lecturas → revelación. P01c está en `--rerun`.

## Mejoras

13. **La compuerta era débil.** → **Aceptado en parte.** Exactitud ≥ 0,90 (no 0,95: con ~5 tokens por tablilla, 0,90 ya exige menos de un error cada dos tablillas, y la cifra operativa es otra). Se añade la compuerta que de verdad importa: tablillas control con desviación concordante ≤ 2 de 20. κ con IC por bootstrap de tablillas. Cobertura por brazo.
14. **Puede haber números de excavación en tinta en las fotos.** → **Aceptado.** Un pase aislado de un tercer modelo detecta escritura moderna en cada foto, sin contar numerales, y hay un análisis de sensibilidad que excluye esas fotos. (Sin herramientas ni web, un número de excavación no da acceso a la transliteración.)
15. **Los controles pueden tener restauraciones guiadas por la aritmética.** → **Aceptado como límite.** E1 mide el acuerdo con transliteraciones que cierran, no con la arcilla. Una desviación concordante en un control podría ser una errata real.
16. **Detalles.** → **Aceptado.** El cierre se evalúa en el sistema primario de P01c. Cifra corregida: 3/10 frente a 2/20 da p = 0,19. Con menos de 3 discrepancias frescas, E3 = `no_evaluable`.
17. **E5 no puede ser "réplica".** → **Aceptado.** Las afirmaciones previas se informan como observación descriptiva de lo que leen ambos lectores, sin veredicto de réplica.

## Segunda ronda (sobre el rediseño)

El mismo revisor, con el contexto de la primera ronda: de los 7 bloqueantes originales, 3 resueltos (1, 5, 6), 3 parciales (2, 3, 7) y 1 no resuelto (4), más un bloqueante nuevo. Respuestas:

- **4 no resuelto: E3 confundido a nivel de token.** Los loci predichos son ±1/±2 en los signos pequeños de cuenta alta, los más difíciles de contar, y contar de menos es direccional. La tabla agregaba tokens de todas las tablillas (no era intra-tablilla). → **Aceptado.** E3 pasa a nivel de tablilla y se calibra con **pseudo-discrepancias**: cada control L1 recibe el Δ de una discrepancia fresca y sus loci se calculan con la misma regla. Como su ATF es correcto, todo acierto en ellas es error del lector. El selftest incluye un lector con sobreconteo direccional, que debe dar no apoyado.
- **Nuevo bloqueante: los loci de signo ausente favorecían la hipótesis** (un extra inventado por ambos contaba como acierto). → **Aceptado.** Los signos ausentes ya no cuentan como aciertos.
- **3 parcial: el sham ocultaba una línea entera** (hueco grande que un empujón de ±1 nunca cierra), con solo 8 tablillas L1 y una compuerta laxa. → **Aceptado.** El sham oculta la línea o partida de menor valor entre las que valen 1–2 unidades: 8 L1 + 4 intra-caso. Con forzado al 30 %, la compuerta (≤ 1 de 12) pasa en el 8,5 % de los casos, frente al 26 % antes.
- **2 parcial: las transcripciones de los intentos fallidos se descartaban; nada exigía que cada lectura tuviera su transcripción.** → **Aceptado.** Se guardan todos los intentos y todos se auditan. Cada lectura debe coincidir con la salida estructurada de su transcripción.
- **7 parcial: `code_sha256` vacío; el ejecutor no comprobaba el sello; las salidas de P01c no se verificaban.** → **Aceptado.** El sellado se hace con `python -m src.protocol_lock freeze-v2.3` (14 archivos y directorios + `parsed_tablets.json`). El ejecutor llama a `verify_lock`. El preparador exige que `analisis/12_p01c` esté versionado y sin cambios, y registra sus hashes.
- **Importantes.** Registro de solo-añadir `ejecuciones.log` con el hash de la sal; el preparador se niega a correr si ya existe un hash sellado (aceptado). Reintentos que descartaban contenido: ahora se guarda todo (aceptado). Líneas mal ubicadas: una línea con todos sus tokens desviados se descarta para ese lector y se informa (aceptado).
- **Menores.** `sign` restringido a los códigos metrológicos (aceptado). Siempre se envían los glifos de los seis numerales básicos (aceptado). Control de memoria sin foto (aceptado, descriptivo). El hueco visible del sham queda declarado como límite.

## Tercera ronda (acotada a E3 y a las correcciones de la segunda)

Veredicto del revisor: no congelar hasta hacer dos cambios; después, congelar con los límites declarados.

- **Bloqueante: regla de loci distinta para cada grupo.** Las frescas tomaban sus loci de todas las estructuras de P01c (un superconjunto); las pseudo, de una regla lineal. Eso inclinaba la prueba hacia el positivo. → **Aceptado.** Ambos grupos usan la misma regla lineal. Mapeo de lados de intra-caso corregido según la convención de P01: Δ = total − Σ partidas, así que partida +1 y total −1 (comprobado con P005313: total 5, partidas 3, Δ = 2, locus N01 → 3). Los loci de P01c quedan solo para la clasificación E4.
- **Importante: la dificultad de las tablillas frescas seguía sin controlarse.** → **Aceptado.** Control de espejo dentro del mismo token: anti-acierto = desviación concordante con la cuenta ATF − d. Una tablilla es positiva si aciertos > anti-aciertos. Un error simétrico produce ambos por igual; el selftest lo comprueba.
- **Límite: Δ, sistema y estructura no coinciden entre frescas y pseudo.** → **Declarado.** Se informan la composición y una sensibilidad restringida a S y tablilla completa.
- **Importante: las líneas mal ubicadas inflaban E1.** → **Aceptado.** Sus tokens cuentan como errores en E1.
- **Menor: el enum de signos podía bloquear variantes literales** (p. ej. N39~t). → **Aceptado.** El enum de cada llamada añade las variantes del esqueleto.
- **Menor: las transcripciones del control de memoria no entran en la compuerta.** → Se mantiene así, porque el control de memoria es descriptivo. Se informan aparte.
