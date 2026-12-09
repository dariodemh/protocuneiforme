# Ronda 1 — Verificación empírica (y bibliográfica pendiente) de la metrología proto-cuneiforme

Script: `analisis/01_metrologia/verificar_metrologia.py` (determinista; semilla del nulo `20261209`).
Salidas: `tablas_verificadas.json` (tabla exacta + evidencia por signo), `resultados.json` (todas las cifras),
`anexo_controles.md` (cálculo exacto de cada control, generado). Snapshot: `cdli_uruk_raw.atf`
`cb27acd3…bf022a`, `cdli_uruk_cat.csv` `dd086d15…f15548` (idénticos a Ronda 0). **No se tocó `src/` ni `protocolos/`.**

> **Advertencia bibliográfica (honestidad).** En esta sesión WebSearch/WebFetch estaban denegados y no hay copia local
> de Damerow & Englund 1987 (ATU 2) ni de Englund 1998 (OBO 160/1). La hipótesis de partida **H0** se escribió *de memoria*
> y se trató como hipótesis a refutar. Ningún valor de este informe se apoya en una cita no leída; todo "verificado"
> significa *verificado contra el corpus CDLI*. El cotejo literal con las láminas de Englund queda **pendiente** (§9).

---

## 0. Resumen ejecutivo

1. **ŠE (capacidad) queda verificado con fuerza:** `N39~a = 1/5`, `N01 = 1`, `N14 = 6`, `N45 = 60`, `N34 = 180`, `N48 = 1800`
   (cadena ×5 ×6 ×10 ×3 ×10). `N14 = 6`: 133 ecuaciones cuadran frente a 90 con la mejor alternativa; `N45 = 60`: 30 frente a 1;
   `N34 = 180`: 34 frente a 24. **v0.1 está mal en ŠE:** pone `N48 = 180` (es 1800) y omite `N34` (= 180), justo lo que
   P005375/P005360 dejaban ver.
2. **ŠE′, ŠE″ y ŠE\* son la misma escala con otros signos y se totalizan 1:1 con ŠE.** Por ejemplo, N19 ≡ N14 y N46 ≡ N45:
   en P006064 el gran total `1(N34) 2(N45) 1(N14) 4(N01)` = 310 es exactamente 226 (ŠE) + 84 (ŠE′). La equivalencia aparece
   también en notaciones mixtas (`1(N45) 1(N46) 8(N14)`). Valores verificados: ŠE′ `N04=1, N19=6, N46=60, N36=180, N49=1800, N41=1/5`;
   ŠE″ `N05=1, N20=6, N47=60, N42~a=1/5, N25=1/10`; ŠE\* `N03=1, N18=6, N40=1/5, N24~a=1/10`. **v0.1 no tiene ninguno.**
3. **S: N48 = 600 y N45 = 3600 (v0.1 tenía razón; mi H0 "de Englund" estaba invertida).** En un duelo restringido a S/B,
   las ecuaciones exactas quedan **3 a 0** (P003199, P002821, P003499). Hay además tres casi-cuadres en los que solo la variante
   N48 = 600 se acerca: P006250 queda en 11 738 frente a 11 740, contra 20 738 frente a 5 740 con la otra. El orden de escritura
   apunta en la misma dirección (`1(N45) 4(N48) 2(N34)`, `5(N50) 5(N45) 2(N48)`). La relación clave es **N48 = 10 × N34 en todos
   los sistemas** (S: 600; ŠE: 1800). **`N50 = 36000` es el signo de 36 000 de S; v0.1 usaba `N54`, que es de B.**
4. **B: cadena `N01 ×10 N14 ×6 N34 ×2 N51 ×10 N54 ×6 N56`** (`N51=120, N54=1200, N56=7200`), fijada por orden de escritura y
   conteos máximos. **No hay ninguna tablilla B intacta con total**, así que B queda *sin verificación por sumas*. v0.1 está mal
   en B: `N56=1200`, `N46=7200` (N46 es ŠE′) y `N54` está asignado a S.
5. **GAN2 (área): cadena `N01 ×6 N22 ×3 N14 ×10 N50 ×6 N45`** (iku, eše, bur, bur′u, šar; en iku: 1, 6, 18, 180, 1080).
   Se apoya en tres ecuaciones intra-caso verificadas a mano (P006389 ×2, P004884) y en el orden y los conteos. Evidencia
   **débil**: ninguna tablilla GAN2 completa cuadra. **`N08` queda NO resuelto:** aparece con conteos de hasta 9, lo que es
   incompatible con `1/4` (v0.1). v0.1 usa `N14=6, N34=18, N48=180` en GAN2, todo incorrecto.
6. **Fracciones finas de ŠE (`N28, N29~a/b/c, N30~a/c, N26, N16, N27`) NO están verificadas:** en todas las ecuaciones donde
   aparecen se cancelan a ambos lados. Solo `N39~a/N41/N42~a/N40 = 1/5` y `N24/N25/N24~a = 1/10` tienen ecuaciones que las aíslan.
7. **U4 no es un sistema aritmético en este ATF.** Los 479 compuestos `|U4…(N..)|` (471 líneas) aparecen tras la coma salvo 4,
   y funcionan como calificadores (fecha o edad). Hay que sacar `U4` de `METROLOGY_SYSTEMS`. **EN (N07/N08/N09/N11/N12,
   Uruk IV):** el reverso *no es un total* (patrones `1(N07~a)→1(N08)` ×6 y `2(N07~a)→3(N07~a)` ×4), así que queda fuera de P01.
   **No hay sistema "E"** en el corpus más allá de este cúmulo EN.
8. **Magnitud global.** Con la tabla verificada cuadran **166 ecuaciones no triviales** (89 tablillas + 77 ecuaciones intra-caso;
   104 en nivel estricto A; 77 "informativas"). v0.1, evaluada con la misma maquinaria, cuadra **105**. **Ninguna ecuación
   cuadra con v0.1 y no con la tabla verificada.** Con 200 tablas aleatorias con el mismo orden de signos se obtienen
   30,8 ecuaciones de media (máximo 98), p ≤ 0,005.
9. **Errores reales de escriba** con estructura limpia: P231788 (`1.a` escribe 6 N14 por 7) y P257531 (`2.a` omite el acarreo
   `1(N05)`). Hay además tres candidatos fuertes a revisar visualmente: P006250, P325355 y P005446 (§6).

---

## 1. Método

### 1.1 Extractor limpio (temporal, independiente de `src/atf_parser.py`)

- Acepta **cualquier ID de línea** (`^(\S+?)\.`): `1.`, `1.a`, `1.b1`, `2'.a`, `1.b1.b01`, `a001`… (las 29 formas de Ronda 0 §b).
- **Cantidad = tokens antes de la primera `,` aislada.** Si no hay coma, cuenta el prefijo de numerales. Lo que va tras la coma
  es calificación: allí están 779 de los 1610 tokens `N57`, 101 de los 209 `N58` y casi todos los compuestos.
- Normaliza signos (`N29A~b → N29~b`, `N01@f → N01`+marca) y **conserva las variantes de fracciones** (`N24/N24~a/N24~b`,
  `N28/N28~c`, `N39~a/~b`, `N42~a/~b`, `N07~a/~b`), que marcan el subsistema.
- Compuestos `|…|` registrados aparte, nunca sumados.
- Daño: **duro** (`[ ]` con estado entre tokens, `?`, `n(…)`, `[...]`, `X`, `< >`) frente a **`#`** (dañado pero legible).
  Las lagunas `$ … broken/missing/effaced/defaced/traces` se registran por cara.
- Excluye géneros `Lexical`/`Vocabularies` y toda tablilla con `>>Q` (720 bloques).

### 1.2 Selección

| paso | tablillas |
|---|---|
| bloques ATF | 7417 |
| excluidas léxicas / `>>Q` | 720 |
| excluidas otro género (sellos, etc.) | 79 |
| administrativas | 6618 |
| con numerales en anverso **y** reverso | 1261 |
| con algún numeral ilegible (daño duro) en anv./rev. | 1015 |
| **intactas tier A** (ningún numeral dañado; texto dañado permitido) | **141** |
| **tier H** (algún numeral `#`, legible) | **105** |
| con lagunas `$` en anv./rev. y numerales legibles | 0 |
| no asignables (N57 en cantidad ×9; `N07~b+N24`; `N08+N34`) / sin asignación válida | 11 / 1 |
| **casos tablilla evaluados** | **234** (A 134, H 100) |
| **ecuaciones intra-caso** `X.a = Σ hojas X.b…` (≥2 componentes, grupo intacto) | **280** (A 197, H 83) |

### 1.3 Modelo de cuenta (lo que v0.1 y Ronda 0 no capturaban)

Mirar a mano las primeras tablillas mostró que **Σ anverso = Σ reverso es solo una de cuatro estructuras**:

| nivel | estructura | ejemplo |
|---|---|---|
| L1 | Σ anverso = Σ reverso (por sistema) | P005375, P005360 |
| L1c | igual, pero los sub-casos `X.a = Σ X.b…` son totales y se colapsan para no contar dos veces | P005353 |
| L2 | una línea del reverso = Σ anverso (subtotal) y otra = Σ del resto del reverso (gran total) | P005335, P006064, P005573 |
| L3 | gran total del reverso = Σ anverso + Σ demás líneas del reverso | P005325 |
| intra-caso | `X.a` = Σ hojas `X.b1, X.b2, …` (la línea `a` es el total del caso) | P005353, P231788, P325193 |

**Asignación a sistemas.**

- Una notación (una línea) pertenece a un solo sistema. Las familias de cálculo son `SB` (S y B, degeneradas en N01/N14/N34),
  `S′`, `B*`, `SE` (ŠE+ŠE′+ŠE″+ŠE\* agrupados, porque se totalizan juntos), `GAN2` y `EN`.
- Los signos exclusivos fijan el sistema. Las notaciones ambiguas se prueban en todas las familias compatibles.
- Una notación ambigua no puede crear un sistema de un solo lado.
- **GAN2 y EN solo se ofrecen** si la tablilla tiene un signo exclusivo de ellos, `GAN2` en el texto o `N08` sin signos EN. Esta
  compuerta existe porque, sin ella, una tabla GAN2 deformada (`N14=2`) "explicaba" 40 listas S/B por coincidencia de números
  pequeños. Fue un sobreajuste detectado y corregido en la segunda iteración.

### 1.4 Prueba de cada valor

- **Perfil por signo.** Se varía el valor del signo (múltiplos `v·k`, fracciones `1/k`, más los valores de v0.1) dejando el
  resto fijo, y se cuentan las ecuaciones no triviales que cuadran entre las que contienen el signo. Los ajustes se aceptan
  solo con un margen ≥ 3; **con H0 no hizo falta ninguno**.
- **Duelos cara a cara** de tablas alternativas completas (§2, §4).
- **Modelo nulo.** 200 tablas con los valores permutados entre signos (`perm`) y 200 con el mismo orden y factores sorteados
  en {2, 3, 4, 5, 6, 10, 12} y fracciones `1/k` (`factores`).
- **Especificidad por ecuación.** Una ecuación es *informativa* si también cuadra en ≤ 5 % de las tablas `factores`.
  Esto descuenta las coincidencias de números pequeños.
- **Evidencia independiente de las sumas.** (i) Orden de escritura: los signos se escriben de mayor a menor; se mide la
  precedencia por pares dentro de cada notación. (ii) Conteo máximo de cada signo en notaciones exclusivas: si el máximo
  es k, el factor hacia el siguiente signo es ≥ k + 1.

---

## 2. S (sexagesimal) — el dilema N45/N48, resuelto

| alternativa (solo familia S/B) | ecuaciones exactas |
|---|---|
| A: `N45=600, N48=3600` (H0, "recuerdo de Englund") | **0** de 25 |
| B: `N48=600, N45=3600, N50=36000` (v0.1 + orden de escritura) | **3** de 25 |

Ecuaciones exactas (todas comprobables a mano):

- **P003199** (IM 064830, Uruk IV, tier H): `5(N34)` + `5(N34)` = `1(N48)#` → 10 × N34 = N48. Con A: 600 frente a 3600.
- **P002821 `1.a`** (DARA4, animales): `5(N48) 5(N34)` = `4(N48) 8(N34)` + `5(N34)` + `2(N34)` → 3300 = 3300 con N48 = 600.
- **P003499 `1.a`** (UDU~a, ovejas): `2(N48) 3(N34)` = `1(N48) 4(N34)` + `9(N34)` → 1380 = 1380.

Casi-cuadres (anverso frente a reverso, Δ):

| P | N48=600 / N45=3600 | N45=600 / N48=3600 | lectura |
|---|---|---|---|
| P006250 (`ZATU837`, `SZE3`) | 11 738 / 11 740 (Δ −2; 0,02 %) | 20 738 / 5 740 | desliz de 2 unidades |
| P006198 (NUNUZ) | anv. 1360 = rev. l.2 `2(N48) 2(N34) 4(N14)` exacto (sobra la l.1 `1(N01) , ESZDA`) | 1360 / 7360 | total exacto + una entrada aparte |
| P325355 (KA2, con `N51`) | 1172 / 1162 (Δ +10 = 1 N14) | 1172 / 4162 | desliz de 1 N14 |
| P005339 | (es ŠE: cuadra en L2) | — | — |

**Orden de escritura** (notaciones sin daño). Hay 4 notaciones limpias con N45 delante de N48 frente a 1 con el
orden inverso. El orden inverso es el esperable en ŠE, donde N48 (1800) > N34 (180) > N45 (60); véase, aunque dañada,
`2(N48) 1(N34) 1(N45) [...] , SZE~a`. Ejemplos de S: `1(N45) 4(N48) 2(N34) 2(N14)`,
`2(N45) 3(N48)`, `5(N50) 5(N45) 2(N48)`. **Conteo máximo de N48 ≤ 5**, compatible con ×6 hasta N45.

**Veredicto:** S = `N01 ×10 N14 ×6 N34 ×10 N48 ×6 N45 ×10 N50` (1, 10, 60, 600, 3600, 36000). El valor de `N50` se apoya en el
orden de escritura (un solo casi-cuadre). El signo de 36 000 es `N50`, no `N54` como en v0.1. La evidencia es **cualitativamente
decisiva** (la alternativa A falla siempre, en algunos casos por un factor 6) pero **pequeña en número**: 3 ecuaciones exactas y
3 casi-cuadres. Se recomienda verificación visual (§9).

**Hallazgo estructural:** N48 = 10 × N34 en S y en ŠE. Por eso cualquier prueba que deje elegir libremente entre S y ŠE
"empata" (el puntaje conjunto dio 23/42 para ambas variantes) y hacía falta el duelo restringido.

## 3. B (bisexagesimal), S′ y B\*

- **B.** El orden de escritura da N56 > N54 > N51 > N34 (`2(N56) 3(N54) 1(N51)`, `2(N54) 8(N51)`). Conteos máximos en notaciones B:
  N34 ≤ 1 (×2 hasta N51), N51 ≤ 8 (×10), N54 ≤ 5 (×6). De ahí **`N51=120, N54=1200, N56=7200`**. **No hay ninguna tablilla B
  intacta con total en el reverso**, así que B queda sin verificación por sumas; las 5 ecuaciones intra-caso con N51 (P003520)
  no son totales. P325355 (S+B, Δ = 1 N14 con N51 = 120) es coherente, pero no prueba nada.
  **v0.1:** `N56=1200` ✗, `N46=7200` ✗ (N46 es ŠE′ y nunca coocurre con N51), `N54` ausente de B y puesto en S como 36000 ✗.
- **S′** (`N02, N15, N35`; signos con trazos): orden N35 > N15 > N02 y conteos máximos N02 ≤ 9 y N15 ≤ 5, es decir ×10, ×6.
  Una sola tablilla cuadra (P006053, tier H: 21 = `2(N15) 1(N02)`), poco informativa (12,5 % en el nulo). **Apoyo débil.**
- **B\*** (`N21, N38, N52, N60`; etiqueta tentativa): orden N60 > N52 > N38 > N21, pero N21 llega a 6, lo que choca con la
  analogía con B. Hay 44 notaciones y **ningún total**. No evaluable; queda fuera de P01.

## 4. ŠE y derivados (capacidad)

Valores en unidades `N01` (ŠE); ŠE′, ŠE″ y ŠE\* usan su propia unidad 1:1.

| escalón | ŠE | ŠE′ | ŠE″ | ŠE\* | factor | estado |
|---|---|---|---|---|---|---|
| 1/10 | N24 | N24~b | N25 | N24~a | ×2 → 1/5 | N24, N25 verificados; N24~a apoyo (P005325); N24~b sin evidencia |
| 1/5 | N39~a (N39~b) | N41 | N42~a (N42~b) | N40 | ×5 → 1 | N39~a, N42~a, N40 verificados; N41 apoyo (P231788, P005116) |
| 1 | N01 | N04 | N05 | N03 | ×6 | verificado (N04, N05, N03 en ecuaciones cruzadas con ŠE) |
| 6 | N14 | N19 | N20 | N18 | ×10 | verificado (133/300; 22/40; 15/25; 7/13) |
| 60 | N45 | N46 | N47 | — | ×3 | verificado (30/54; 17/28; 4/7) |
| 180 | N34 | N36 | N37 | — | ×10 | N34, N36 verificados; N37 sin evidencia |
| 1800 | N48 | N49 | — | — | — | N48 (P005335, P325232), N49 (P005402, P325232) |

- **Duelos.** `ŠE: N34=60, N45=180` (orden invertido) baja de 166 a 136 ecuaciones; `N48=180` (v0.1) baja a 165; `ŠE′ con factor 10`
  baja a 146.
- **La equivalencia 1:1 entre subsistemas está probada por ecuaciones cruzadas:**
  - P005105: `2(N19) 3(N04)` + `5(N14)` = `7(N14) 3(N01)` → 45.
  - P005402: `1(N49) 1(N19)` + `8(N14) 4(N01)` = `1(N49) 9(N14) 4(N01)` → 1858.
  - P283919 `1.a`: 3 N20 = 3 N14.
  - P325193 `1.a`: `2(N20)` = 12 = `1(N14) 5(N01) 4(N39~a) 1(N24)` + `1(N24)`.
  - P005366: ŠE del anverso totalizado en signos ŠE″ en el reverso.
- **Fracciones finas sin verificar.** `N28`, `N29~a/b/c`, `N30~a/c`, `N26`, `N16`, `N27` y `N28~b` siempre aparecen con conteo 1 y
  **se cancelan** en todas las ecuaciones que cuadran (P283918, P325224, P005366). El orden de escritura sí es firme:
  N39~a > N24 > N28 > N29~a > {N30~a, N30~c, N26, N16}. Los valores H0 (1/30, 1/60, 1/120) **no tienen respaldo**, y tampoco los
  de v0.1 (`N29A=1/20`, `N30C=1/30`). Toda auditoría P01 que dependa de ellas debe marcarse *provisional*.

## 5. GAN2 (superficie), U4, EN y signos no cubiertos

**GAN2.** Orden N45 > N50 > N14 > N22 > N01 > N08. Conteos máximos: N01 ≤ 5, N22 ≤ 2, N14 ≤ 9, N50 ≤ 5, de donde
×6, ×3, ×10, ×6. Ecuaciones verificadas a mano:

- **P006389 `3.a`** (tier H): `5(N14) 2(N22) 8(N08)` = `1(N01) 8(N08)` + `1(N22) 3(N01)` + `5(N14) 2(N01)`. Se cancelan
  5 N14 y 8 N08 y queda **N22 = 6 N01**.
- **P006389 `2.a`**: `5(N14) 1(N22)` = 2+2+(3 N14 + 2)+1 N22, es decir 2 N14 = 6 N22 → **N14 = 3 N22**.
- **P004884 `1.a`** (tier A): `1(N50) , GAN2` = `5(N14)` + `5(N14)` → **N50 = 10 N14**.

Tabla en iku: N01 = 1 (iku), N22 = 6 (eše), N14 = 18 (bur), N50 = 180 (bur′u), N45 = 1080 (šar). Coincide con la metrología de
superficies sumeria posterior. **Ojo:** mi recuerdo "N45 = bur′u, N50 = šar" queda refutado por el orden `2(N45) 4(N50)`.
`N45 = 6 N50` solo tiene orden y conteo. **`N08`: no resuelto.** En GAN2 aparece con conteos de 1 a 9 (`2(N22) 1(N01) 9(N08)`),
incompatible con `1/4`; en listas S hay dos ecuaciones intra-caso (P004408, P411620) que sugieren N08 = ½ N01 (débil).
**Ninguna tablilla GAN2 completa cuadra** (P005077 enfrenta grano `2(N45) 5(N14)` con un área `1(N50)`: no es una suma).

**U4.** 479 compuestos en 471 líneas: `|U4xn(N57)|` 278, `|U4.n(N08)|` 80, `|U4xn(N01)|` 63, `|U4x(n(N14).n(N01))|` 17, etc.
Solo 4 están en posición de cantidad; el resto va tras la coma. En P005573 (Umma) funcionan como **clases** dentro de una
cuenta que cuadra en L2: `|U4x1(N57)| TUR` 3+4 = 7, `|U4x3(N57)| TUR` 9+13 = 22, y así. El número dentro del compuesto **no**
se suma. La interpretación habitual (días/meses/años o edad de los animales) es de memoria y no está verificada.
**Recomendación:** quitar `U4` de `METROLOGY_SYSTEMS` y parsear estos compuestos como metadatos `{tipo, n}`.

**EN (Uruk IV, N07~a/b, N08, N09, N11, N12).** Hay 19 tablillas evaluables y ninguna con un total. Patrones:
`1(N07~a)` → `1(N08)` (6 tablillas: P001302, P001304, P001308, P001337…), `2(N07~a)` → `3(N07~a)` (4: P001138, P001293…).
El reverso registra otra cantidad, no la suma. **El ajuste automático `N07~a = N08` de la primera iteración fue un artefacto y
se descartó.** EN queda fuera de P01. No existe un sistema "E" separado en el corpus.

**Auditoría de signos frecuentes no cubiertos por v0.1** (tokens en textos administrativos):

| signo | tokens | en cantidad / tras coma / en compuestos | dictamen |
|---|---|---|---|
| N57 | 1610 | 201 / 779 / 630 | **No metrológico.** En cantidad casi siempre va solo (`1(N57) , DU E2~b`: 151 notaciones) y es un contador de entradas o personas. Excluir de las sumas y registrar como `conteo_N57`. |
| N58 | 209 | 13 / 101 / 95 | Marcador (`1(N14) 1(N58) 6(N14)`; `|1(N58).BAD~a|`). Excluir. |
| N02, N15, N35 | 378 / 30 / 7 | — | S′ (§3). |
| N04, N19, N46, N36, N49, N41 | 332 / 365 / 142 / 67 / 17 / 88 | — | ŠE′ (§4). v0.1 ponía N46 en B (✗). |
| N05, N20, N47, N37, N42, N25, N27 | 269 / 186 / 28 / 7 / 294 / 149 / 13 | — | ŠE″ (§4). |
| N03, N18, N40 | 169 / 51 / 118 | — | ŠE\* (§4). |
| N22, N50 | 142 / 158 | — | GAN2 (§5); N50 también es el 36 000 de S. |
| N51, N54, N56 | 208 / 28 / 1 | — | B (§3). |
| N52, N21, N38, N60 | 44 / 21 / 29 / 4 | — | B\* tentativo, sin totales. |
| N28, N29, N30, N26, N16 | 130 / 70 / 111 / 45 / 10 | — | fracciones ŠE no verificadas (§4). |
| N07, N09, N11, N12 | 46 / 18 / 4 / 1 | — | EN, sin totales (§5). |
| N59 | 27 | sobre todo `3(N59)` tras N01/N14 | Desconocido; excluir. |
| LAGAB~a | 8 | `4(LAGAB~a) , GI6 AMA~a` | Contador no-N; excluir. |

## 6. Controles positivos reales (≥12) y errores de escriba

Todos los cálculos se pueden reproducir a mano (y están desglosados en `anexo_controles.md`).

| # | P (publicación) | sistema / estructura | cálculo exacto |
|---|---|---|---|
| 1 | **P005375** (MSVO 3, 64) | ŠE, L1 | 324 + 49 + 42 + 198 = **613** = `3(N34) 1(N45) 2(N14) 1(N01)` = 540+60+12+1 |
| 2 | **P005360** (MSVO 3, 49) | ŠE, L1 | `1(N34)3(N14)` 198 + `1(N45)` 60 + `7(N14)3(N01)` 45 + `1(N45)` 60 = **363** = `2(N34) 3(N01)` |
| 3 | **P005372** (MSVO 3, 61) | ŠE + N39~a, L1 | Σ anverso = **1171 1/5** = `6(N34) 1(N45) 5(N14) 1(N01) 1(N39~a)`; 6 N39~a del anverso = 1 N01 + 1 N39~a → **N01 = 5 N39~a** |
| 4 | **P005335** (MSVO 3, 24) | ŠE, L2 + N48 | anverso 1146 = rev. `6(N34) 1(N45) 1(N14)` (GU7); `4(N34) 2(N45) 2(N14) 3(N01) 3(N39~a)` = 855 3/5; gran total `1(N48) 1(N34) 3(N14) 3(N01) 3(N39~a)` = **2001 3/5** = 1146 + 855 3/5 → **N48 = 1800** |
| 5 | **P006064** (MS 2497) | ŠE + ŠE′, L2 agrupado | ŠE 37 N14 + 4 N01 = 226 = rev. `1(N34) 7(N14) 4(N01)`; ŠE′ `1(N46) 4(N19)` = 84 = 84; gran total `1(N34) 2(N45) 1(N14) 4(N01)` = **310** = 226 + 84 |
| 6 | **P005353** (MSVO 3, 42) | ŠE + ŠE′, sub-casos (L1c) | `1.a 6(N14) 3(N19)` = 54 = 36 + 18; `2.a 1(N46)` = 60 = `5(N14)` + `5(N19)`; anverso = 54+60+30+24 = **168** = rev. `1.a 1(N45) 1(N46) 8(N14)` = `1.b1 2(N45)` + `1.b2 8(N19)` |
| 7 | **P005105** (MSVO 1, 038) | ŠE′ → ŠE | `2(N19) 3(N04)` 15 + `5(N14)` 30 = **45** = `7(N14) 3(N01)` |
| 8 | **P005402** (BSOAS 62, 116) | ŠE′ + ŠE, N49 | 1806 + 52 = **1858** = `1(N49) 9(N14) 4(N01)` |
| 9 | **P005314** (MSVO 3, 03) | ŠE″ con fracciones; multi-producto (B sin total) | `4(N05)4(N42~a)` + `3(N05)` + `2(N20)` + `1(N05)2(N42~a)1(N25)` = **21 3/10** = `3(N20) 3(N05) 1(N42~a) 1(N25)`; el anverso también lleva `2(N51)`, `5(N51)` (B) y S/B sin total |
| 10 | **P519296** (inédita) | ŠE″ | 22 N20 = **132** = `2(N47) 2(N20)` → **N47 = 10 N20** |
| 11 | **P005325** (MSVO 3, 14) | ŠE\* con N24~a, L3 | anverso 12 N40 + 4 N24~a + 13 N03 = 15 4/5; + rev. 3/5 + 2 2/5 = **18 4/5** = gran total `3(N18) 4(N40)` |
| 12 | **P005326** (MSVO 3, 15) | ŠE\* | `1(N18)` + 15 N03 = **21** = `3(N18) 3(N03)` → **N18 = 6 N03** |
| 13 | **P005366** (MSVO 3, 55) | ŠE\* + ŠE→ŠE″, multi-sistema | ŠE\* 12 + 4 1/5 = **16 1/5** = `2(N18) 4(N03) 1(N40)`; ŠE 18 + N28 = `3(N20) 1(N28~c)` (N28 ≡ N28~c) |
| 14 | **P325193** `1.a` (intra-caso) | ŠE″ ≡ ŠE, N24 | `2(N20)` = **12** = (6 + 5 + 4/5 + 1/10) + 1/10 → **N24 = 1/10** |
| 15 | **P003199** (IM 064830, Uruk IV) | S | 10 N34 = **600** = `1(N48)` |
| 16 | **P002821 / P003499** `1.a` (intra-caso) | S (animales, ovejas) | 3300 = 2880+300+120; 1380 = 840+540 → **N48 = 10 N34** |
| 17 | **P006389 / P004884** (intra-caso) | GAN2 | N22 = 6 N01; N14 = 3 N22; `1(N50)` = 10 N14 |
| 18 | **P005573** (MRAH O.4995, Umma) | S/B, L2 por categorías U4 | 32 + 42 = **74** = rev. c1 (36+8+7+1+22) = gran total `1(N34) 1(N14) 4(N01)` |

**Errores aritméticos reales (escriba o transliteración):**

| P | dónde | cálculo | diagnóstico |
|---|---|---|---|
| **P231788** (CUSAS 31, 151) | rev. `1.a` | `1(N34) 1(N45) 6(N14) 4(N01)` = 280; `1.b1` + `1.b2` = 246 1/5 + 39 4/5 = **286** (Δ = −6) | En la misma tablilla `2.a` (152 4/5) y `3.a` (134, con N41) cuadran exactamente. El acarreo de fracciones (5 N39~a → 1 N01) está bien, pero el escriba escribió **6 N14 en lugar de 7**. |
| **P257531** (CUSAS 01, 117) | rev. `2.a` | `7(N20) 3(N42~a)` = 42 3/5; `2.b1` + `2.b2` = 33 7/10 + 9 9/10 = **43 3/5** (Δ = −1) | Fracciones 7 N42~a + 2 N25 = 1 3/5, es decir 1 N05 + 3 N42~a. Falta el **acarreo `1(N05)`**. |
| P006250 | S | 11 738 frente a 11 740 (Δ −2) | Desliz de 2 N01 o error de lectura. |
| P325355 (CUSAS 01, 015) | S+B | 1172 frente a 1162 (Δ +10 = 1 N14) | Desliz de 1 N14. |
| P005446 (MSVO 4, 44) | ŠE+ŠE′ | 912 frente a 852 (Δ = 60 = 1 N45/N46) | Cuadraría sin `3.b 1(N46)`: falta en el total o es otro ítem. |

Hay 17 candidatos en total (`resultados.json → errores_candidatos`). Los de números pequeños (P003065: 10 frente a 12,
P000834…) no son concluyentes.

## 7. Verificada frente a v0.1

Las mismas ecuaciones con la misma maquinaria (L1/L1c/L2/L3, intra-caso); solo cambia la tabla:

| | verificada | v0.1 |
|---|---|---|
| ecuaciones no triviales que cuadran | **166** (89 tablillas + 77 intra-caso) | **105** (65 + 40) |
| casos evaluables (todos sus signos en la tabla) | 234 | 163 |
| cuadran con v0.1 y no con la verificada | — | **0** |

Tablillas que cuadran (no triviales, tier A/H) por subsistema, verificada frente a v0.1:

| (sub)sistema | tablillas verificada A/H | v0.1 A/H | intra-caso verificada A/H | comentario |
|---|---|---|---|---|
| S | 0/1 | 0/1 | 2/0 | v0.1 tiene N45/N48 bien |
| S/B (solo N01/N14/N34) | 25/30 | 25/30 | 24/11 | idénticas (mismos valores); solo 8 son informativas |
| B | 0/0 | 0/0 | 0/0 | sin totales intactos |
| S′ | 0/1 | 0/0 | 0/0 | v0.1 sin S′ |
| ŠE | 10/6 | 6/3 | 7/1 | v0.1 falla por N34/N48 |
| ŠE+ŠE′ | 5/3 | 0/0 | 10/1 | v0.1 sin ŠE′ ni agrupación |
| ŠE′ solo | 0/0 | 0/0 | 2/1 | |
| ŠE″ (+ŠE) | 2/1 | 0/0 | 7/1 | |
| ŠE\* (+ŠE″+ŠE) | 4/1 | 0/0 | 4/1 | |
| ŠE′+ŠE″ | 0/0 | 0/0 | 1/1 | |
| GAN2 | 0/0 | 0/0 | 1/2 | ninguna tablilla completa |
| EN | 0/0 | — | 0/0 | no son totales |

Un aviso al leer la tabla: la comparación favorece a v0.1, porque usa *mi* extractor limpio. Con el parser v0.1 real
(25,5 % de tokens numéricos perdidos y `N39~a`, `N42~a` y compuestos rechazados) v0.1 cuadraría bastante menos.

## 8. Recomendaciones precisas para el rewrite

### `src/atf_parser.py`

1. ID de línea: `^(\S+?)\.\s` con cualquier forma. Guardar `(caso, sub_id)` jerárquico (`1.b1` → caso `1`, sub `b1`) y la columna.
   Hace falta para detectar `X.a = Σ X.b…` y para no contar dos veces.
2. Separar **cantidad / calificación en la primera `,` aislada**; sin coma, usar el prefijo de numerales. Los numerales tras
   la coma (`3(N57)`, `1(N04)` en texto) nunca son cantidades.
3. Regex de numeral `^(\d+|n)\((N\d+)([A-Za-z])?('*)(~[a-z]\d*)?('*)(@[a-z])?\)$` sobre el token limpio, con estado de corchetes
   entre tokens y marcas `# ? ! *` por token. Normalizar `N29A~b → N29~b` y `N30c' → N30~c'`.
   **Conservar las variantes de fracciones y de N07** (identifican el subsistema).
4. Tres niveles de daño: ninguno / `#` legible / duro (`[ ]`, `?`, `n`, `[...]`, `X`, `< >`). **Nunca** marcar la tablilla
   entera como rota por daño solo textual (los 2057 falsos `broken` de Ronda 0).
5. Compuestos `|…|`: tokenizarlos, no descartarlos. `|U4…(N..)|` se convierte en metadato de fecha/edad; `|DUG~cx1(N57)|`, etc.,
   en signos de texto.
6. Contadores no metrológicos en cantidad (`N57`, `N58`, `N59`, `LAGAB~a`) van en un campo separado.
7. Lagunas `$ … broken|missing|effaced|defaced|traces` por cara. Excluir `>>Q` y los géneros `Lexical`/`Vocabularies`.
8. Tests de regresión con las líneas reales: `P000735 1.a. 2(N39~a)`, `P002413 1.b1A.`, `P387752 1.b1.b01.`,
   `P006275 6-7.`, `P006389 2.a. 5(N14)# 1(N22)`, `P005339` (`#` legible), `P212396 |U4x(1(N14).2(N01))|`.

### `src/metrology.py`

1. Reemplazar las tablas por `tablas_verificadas.json`, con `estado` por signo. **ŠE como un solo sistema de capacidad** con
   etiqueta de subsistema (ŠE/ŠE′/ŠE″/ŠE\*, 1:1). **S y B comparten N01/N14/N34**; S lleva `N48=600, N45=3600, N50=36000`
   y B `N51=120, N54=1200, N56=7200`.
2. Quitar `U4` (no aritmético), `B:N46`, `S:N54` y los `GAN2:N34/N48`. **No** incluir `GAN2:N08` ni las fracciones finas de ŠE
   en sumas "verificadas": marcarlas `provisional` y propagar la bandera al resultado.
3. Evaluar **por notación**, no por tablilla. Inferir el sistema por signos exclusivos; lo ambiguo solo entre S/B y ŠE, y GAN2
   únicamente con respaldo (signo exclusivo o `GAN2` en el texto).
4. **P01 (`arithmetic_audit.py`) tiene que implementar L1/L1c/L2/L3 e intra-caso.** Con Σ anverso = Σ reverso a secas,
   P005335, P006064, P005339, P005325 y P005353 (cuentas correctas) saldrían como "errores".
5. Pre-registrar en el protocolo el modelo nulo de especificidad (tablas `factores`, umbral 5 %). Sin él, las listas S/B de
   números pequeños inflan los "cuadres" (solo 8 de 55 son informativos).

### `tests/test_core.py`

- **Controles positivos:** los 18 de §6 (incluidos L2, L3, L1c, intra-caso y ŠE′/ŠE″/ŠE\*).
- **Negativos:** P231788 `1.a` y P257531 `2.a` deben marcarse como error con Δ = 1 N14 y Δ = 1 N05.
- **Sintéticos:**
  - `1(N34)` ≠ `6(N14)` en S, pero `1(N34)` = `3(N45)` en ŠE.
  - `1(N48)` = `10(N34)` en S y en ŠE.
  - `5(N39~a)` = `1(N01)`.
  - Mezcla `1(N46)` + `1(N45)` = `2(N45)`.
  - Un total U4 no debe sumarse.

## 9. Amenazas a la validez (abogado del diablo) y pendientes

- **Bibliografía no leída.** La tabla es empírica. Antes de congelar el protocolo, alguien con acceso debe cotejar
  ATU 2 (Damerow & Englund 1987) y OBO 160/1 (Englund 1998, sección de sistemas numéricos) signo por signo, sobre todo
  N45/N48 en S, la cadena GAN2, B\*, EN y las fracciones de ŠE. Mis dos "recuerdos" contrastables (S y el orden GAN2)
  **fallaron contra el corpus**, lo que justifica no fiarse de memoria alguna, incluida la mía.
- **Tamaños pequeños** en S (3 exactas + 3 casi-cuadres), GAN2 (3 intra-caso, 2 en tier H) y B (0). ŠE y sus derivados
  sí tienen decenas de ecuaciones informativas.
- **Flexibilidad del modelo de cuenta** (L2/L3, colapso, asignación ambigua). Queda acotada por el nulo (30,8 de media frente
  a 166) y por la especificidad. Las conclusiones por signo usan ecuaciones informativas
  (`ejemplos_P_informativos` en el JSON).
- **Sesgo de colección.** La evidencia ŠE viene sobre todo de Uruk III (MSVO 1/3/4: Jemdet Nasr, Uruk; CUSAS 1/31; MS).
  Uruk IV apenas aporta (P003199 y EN). No hay que extrapolar los factores a Uruk IV sin más pruebas.
- **Errores de escriba frente a errores de transliteración.** Son indistinguibles sin la imagen. **Verificación visual
  (Gemini 4 Neon) prioritaria:** P231788, P257531, P006250, P325355, P005446, P003199 (`1(N48)#`) y P006389 (`#`).

## 10. Reproducir

```
python analisis/01_metrologia/verificar_metrologia.py   # ~35 s; reescribe tablas_verificadas.json, resultados.json, anexo_controles.md
```
