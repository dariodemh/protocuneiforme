# Dossier de colación — P006250 (MS 2964)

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

{{EVIDENCIA}}

## 5. Lo que pedimos

Que alguien con acceso a la foto de alta resolución o al RTI del CDLI cuente las cuñas N01 de **obv 1.3 y obv 2.1** y diga cuál de estas tres es la situación:

1. Una de las dos líneas tiene 2 N01 más de lo transliterado → errata de transliteración; la cuenta cierra.
2. Ambas coinciden con la transliteración → error aritmético del escriba (de +2) en el total del reverso.
3. No se puede decidir con las imágenes disponibles.

## 6. Cómo se encontró

Auditoría aritmética automática de las 6 642 tablillas administrativas del CDLI (Uruk V–III), con protocolo pre-registrado (v2.0, SHA-256 `7d5959a1…`): 255 ecuaciones exactas frente a una media de 140 bajo tablas de factores aleatorias (p ≤ 0,005). Esta tablilla es uno de los casi-cuadres de esa auditoría. Repositorio: `analisis/01_metrologia/informe.md` y `analisis/02_auditoria_p01_p04/triaje_visual.md`.
