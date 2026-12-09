# Dossier de colación

Dos tablillas cuya aritmética no cierra y para las que pedimos colación. Ambas son propuestas, no correcciones confirmadas.

---

# A. P006250 (MS 2964) — sin resolver

**Para:** curaduría del CDLI (cdli.earth) y especialistas en textos proto-cuneiformes.
**Estado:** propuesta de colación; no es una corrección confirmada. Requiere examen sobre la foto de alta resolución o el RTI oficial del CDLI, o sobre la tablilla.

## 1. Objeto

| Campo | Valor |
|---|---|
| CDLI | [P006250](https://cdli.earth/artifacts/6250) |
| Número de museo | MS 2964 (Colección Schøyen) |
| Periodo | Uruk III (ca. 3200–3000 a. C.) |
| Procedencia (catálogo) | Umma (mod. Tell Jokha) |
| Género | Administrativo |

## 2. Transliteración actual en el CDLI (snapshot del 2026-12-09)

```
obverse
column 1
1. 1(N45) 5(N34) , SZE3
2. 1(N45) 3(N48) 3(N34) 5(N14) , ZATU837~a
3. 1(N48) 8(N34) 3(N14) 6(N01) , ZATU837~b
column 2
1. 1(N48) 8(N34) 1(N14) 2(N01) , SZE3
reverse
column 1
1. 3(N45) 1(N48) 5(N34) 4(N14) ,
```

## 3. Aritmética

Sistema sexagesimal S (N01 = 1, N14 = 10, N34 = 60, N48 = 600, N45 = 3 600):

| Línea | Notación | Valor |
|---|---|---|
| obv 1.1 | 1(N45) 5(N34) | 3 900 |
| obv 1.2 | 1(N45) 3(N48) 3(N34) 5(N14) | 5 630 |
| obv 1.3 | 1(N48) 8(N34) 3(N14) **6(N01)** | 1 116 |
| obv 2.1 | 1(N48) 8(N34) 1(N14) **2(N01)** | 1 092 |
| **Σ anverso** | | **11 738** |
| rev 1.1 | 3(N45) 1(N48) 5(N34) 4(N14) | **11 740** |

Δ = reverso − anverso = **+2**. Con la otra asignación posible de N48/N45 (N48 = 3 600, N45 = 600) la diferencia sería de miles; esta tablilla apoya el orden N48 = 600, N45 = 3 600.

Hay exactamente **dos** ediciones de un solo signo que cierran la cuenta con +2 N01:

- (a) obv 1.3: `6(N01)` → `8(N01)`
- (b) obv 2.1: `2(N01)` → `4(N01)`

Cualquier otra corrección de un solo signo exige cambiar un valor de 10 o más.

## 4. Evidencia fotográfica

Dos inspecciones, con resultados distintos:

| Inspección | ¿Sabía el lector qué buscaba? | obv 1.3, N01 | obv 2.1, N01 |
|---|---|---|---|
| Ronda 4 (modelo de visión, foto 1480×3041) | Sí: buscaba si había 8 | «7 claras + una 8.ª somera» | no examinada |
| Ronda 5 (lector ciego, sin cuentas ni hipótesis) | No | **6** (media; «la de arriba es dudosa, podrían ser 5 o 7») | ilegible: no ve N01 en la cara del anverso; hay una impresión redonda y dos depresiones someras en la foto del canto derecho |

El lector ciego coincide con la transliteración en todas las demás cuentas que leyó con confianza alta (obv 1.2: 1 N45, 3 N48, 3 N34, 5 N14), lo que habla a favor de su fiabilidad en esta foto.

**Segunda lectura ciega independiente** (otro modelo, Sonnet; imagen re-codificada y renombrada sin número P): obv 1.3, **5 N01** (baja); obv 2.1, N01 no visibles en la cara; «el canto derecho tiene un hoyuelo redondo y marcas borrosas, posiblemente continuación de obv col 2 línea 1». Ninguno de los dos lectores ciegos ve 8 N01 en obv 1.3, y **los dos** señalan marcas en el canto derecho junto a obv 2.1.

**Conclusión:** la lectura de la Ronda 4 no se sostiene con lectura ciega. La evidencia fotográfica disponible **no permite decidir** entre errata y error del escriba. El lugar más prometedor ya no es obv 1.3 sino **obv 2.1**, cuyos N01 podrían estar escritos en el canto, fuera de la cara fotografiada.

## 5. Lo que pedimos

Que alguien con acceso a la foto de alta resolución o al RTI del CDLI cuente las cuñas N01 de **obv 1.3 y obv 2.1** y diga cuál de estas tres es la situación:

1. Una de las dos líneas tiene 2 N01 más de lo transliterado → errata de transliteración; la cuenta cierra.
2. Ambas coinciden con la transliteración → error aritmético del escriba (de +2) en el total del reverso.
3. No se puede decidir con las imágenes disponibles.

## 6. Cómo se encontró

Auditoría aritmética automática de las 6 642 tablillas administrativas del CDLI (Uruk V–III), con protocolo pre-registrado (v2.0, SHA-256 `7d5959a1…`): 255 ecuaciones exactas frente a una media de 140 bajo tablas de factores aleatorias (p ≤ 0,005). Esta tablilla es uno de los casi-cuadres de esa auditoría. Repositorio: `analisis/01_metrologia/informe.md` y `analisis/02_auditoria_p01_p04/triaje_visual.md`.

---

# B. P387744 (CUSAS 31, 111) — errata de transliteración candidata

**Hallada en el experimento pre-registrado de la Ronda 5:** se predijo el lugar antes de mirar la foto (commit `d680531`) y lo leyó a ciegas un lector que no conocía ni las cuentas ni la predicción.

## Transliteración actual

```
obverse
1. 2(N45) 1(N14) 3(N01) , 2(N57) SZU EN~a SZE~a
2. 2(N45) 4(N14) , SZE~a EN~a PAP~a PAP~a@t
3. 2(N14) 2(N01) , SZE~a 3(N57)
reverse
1. 1(N34) 7(N14) 5(N01) , SZE~a SAL E~a
```

## Aritmética (capacidad ŠE: N01 = 1, N14 = 6, N45 = 60, N34 = 180)

| Línea | Notación | Valor |
|---|---|---|
| obv 1 | 2(N45) 1(N14) 3(N01) | 129 |
| obv 2 | **2(N45)** 4(N14) | **144** |
| obv 3 | 2(N14) 2(N01) | 14 |
| Σ anverso | | **287** |
| rev 1 | 1(N34) 7(N14) 5(N01) | **227** |

Δ = −60, exactamente un N45. Con **1(N45)** en obv 2, el anverso suma 129 + 84 + 14 = **227 = reverso**.

## Evidencia fotográfica (lector ciego, foto CDLI 900×2625)

| Línea | Lectura ciega | Confianza | ATF |
|---|---|---|---|
| obv 1 | 2 N45, 1 N14, 3 N01 | alta, alta, baja | 2, 1, 3 |
| obv 2 | **1 N45**, 4 N14 — «1 círculo grande + 4 pequeños en 2×2. Muy claro» | **alta**, alta | **2**, 4 |
| obv 3 | 2 N14, 2 N01 | alta, baja | 2, 2 |
| rev 1 | 1 N34, 7 N14, 5 N01 | alta | 1, 7, 5 |

**Segunda lectura ciega independiente** (otro modelo, Sonnet; imagen re-codificada y renombrada, sin número P ni designación): obv 2 → **1 N45 (alta)**, 4 N14 (alta), «no N01 seen». Coincide con el primer lector en el punto decisivo. Discrepan, en cambio, en los N01 pequeños de obv 1 (2 frente a 3) y obv 3 (1 frente a 2), ambos con confianza media o baja y junto a marcas N57 que pueden confundirse. Con las cuentas N01 del segundo lector la suma no cerraría exacta, así que la colación debe contar también esos N01.

La línea 2 está bien identificada: sus N14 (4) la distinguen de las líneas 1 (1 N14) y 3 (2 N14), y todas las cuentas de N14 coinciden con el ATF. La única diferencia entre lectura y transliteración es justo la que cierra la cuenta.

## Lo que pedimos

Contar los N45 (círculos grandes) de obv 2 sobre la foto de alta resolución o sobre la tablilla. Si es 1, la transliteración debería pasar a `1(N45) 4(N14)` y la cuenta cierra. Si son 2, es un error del escriba de exactamente un N45.

## Límites

Lecturas hechas por dos modelos de visión independientes (con imágenes re-codificadas y renombradas en el segundo lector), dentro de un experimento piloto cuya hipótesis general (`H_detector`) no quedó apoyada. Ambos lectores coinciden con confianza alta en `obv 2` (`1 N45`), pero discrepan en los `N01` pequeños de `obv 1` y `obv 3` (confianza media/baja). Esta tablilla es la única diferencia foto-ATF del piloto que cierra la cuenta. Tómese como señal para colación humana sobre foto de alta resolución o RTI, no como corrección confirmada.
