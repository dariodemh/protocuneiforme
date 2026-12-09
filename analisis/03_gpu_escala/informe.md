# Ronda 3 (Exploratorio a Escala Completa) — Escaneo Exacto de 22.05 Millones de Pares Administrativos

- **Script:** `analisis/03_gpu_escala/escaneo_gpu_pares.py` → `resultados_gpu_pares.json`.
- **Cómputo:** Matriz exacta TF-IDF coseno `6,642 × 6,642` (**22,054,761 pares**, `1,568` rasgos compartidos `df >= 2` entre signos, compuestos `|...|` y firmas numéricas) ejecutada en **`0.587 s`** con PyTorch (build CPU BLAS; RTX 5060 Laptop GPU de 8 GB detectada vía `nvidia-smi` y lista para kernels CUDA/PyTorch CUDA si se instala wheel `cu12x`).
- **Disciplina de protocolos:** Análisis exploratorio separado; **no modifica** los protocolos congelados v2.0 (`7d5959a1...`) ni `outputs/`.
- **Fondo estadístico (200,000 pares aleatorios con ≥ 4 signos):** `p50 = 0.0268`, `p99 = 0.2561`, `p99.9 = 0.4167`, `p99.99 = 0.6159`. Con umbral `cos_comb >= 0.72` y `cos_sign >= 0.65`, emergen **`54` pares** organizados en **`30` clústeres archivísticos**.

---

## Descubrimientos Principales (hallados a ciegas sin usar metadatos de excavación)

### 1. Posible duplicado de catálogo / proveniencia cruzada Kish ↔ Umma: `P005476` ↔ `P006429` (`cos_sign = 0.9742`, #2 de 22M)
- **`P005476 (MSVO 4, 74)`:** catalogada en **Kish (Tell Uhaimir)**, `IM 002011 ?`, `Ashm 1926, 56`.
- **`P006429 (CUSAS 31, 005)`:** catalogada en **Umma (Tell Jokha)**, `Anonymous 006429` (colección privada anónima).
- **Contenido ATF:** ambas tienen exactamente las mismas 5 líneas en las columnas 1–2 del anverso, incluyendo el rarísimo compuesto `|ZATU651xEN~a|` y la misma lectura dudosa `ZATU697~a?` en la misma posición (`col 2 line 1`).
- **Implicación:** o `P006429` (`CUSAS 31, 005`) es una **republicación / duplicado de catálogo CDLI** de la tablilla de Kish `IM 002011 ?` (cuya atribución a Umma sería errónea), o es una copia gemela exacta entre dos sitios. **Prioridad visual máxima en CDLI / CUSAS 31.**

### 2. Consolidación real *por partidas* en el archivo de Kushim: `P005375 (MSVO 3, 64)` → `P005374 (MSVO 3, 63)` (`cos_comb = 0.8582`, #8 de 22M)
- **`P005375`** (`Berlin 002`, `77×49×17 mm`, firmada `KU~b2 SZIM~a` = **Kushim**): suma 4 partidas (`324 + 49 + 42 + 198`) = **`613`** exacto en `SE`.
- **`P005374`** (`Berlin 043`, `87×55×17 mm`, misma firma `KU~b2 SZIM~a`): repite **las 4 partidas exactas de `P005375`** (`198 + 324 + 42 + 49 = 613`) en su columna 1, añade **4 partidas nuevas** en su columna 2 (`42 + 30 + 18 + 5 = 95`), y cierra en el reverso con el gran total **`3(N34) 2(N45) 8(N14) = 708` (`613 + 95 = 708` exacto)**.
- **Lección metodológica profunda para P02 v2.1:** explica por qué P02 v2.0 (que buscaba el total escalar `613` copiado como una sola línea en otra tablilla) dio negativo: en Uruk III, al menos en el archivo de Kushim, **la consolidación / ampliación de cuentas se hacía recopiando las partidas individuales más nuevas entradas**, no solo trasladando un total escalar.

### 3. Reconstrucción ciega de clústeres de excavación reales
Sin mostrarle nunca al algoritmo proveniencias ni números de excavación, las 4 mayores componentes conexas recuperaron lotes reales de excavación:
- **Clúster `W 13946` (Uruk, 5 tablillas):** `W 13946,a`, `W 13946,b` (`P001920`), `W 13946,d`, `W 13946,n1` (`P001931`) + `W 14265` — cuentas periódicas del mismo taller (`NAGAR~a`, `TUN3~a`, `KU3~a`, `SZELU`, `TAG~a1`) con distintas magnitudes.
- **Clúster `W 20274` (Uruk, 5 tablillas + el par `P003531/P003587`):** `P003504 (W 20274,006)`, `P003533 (035)`, `P003538 (40)`, `P003594 (96)` y `P003712 (W 20493,5)`.
- **Clúster `MSVO 1` (Jemdet Nasr, 5 tablillas):** `MSVO 1, 161 / 163 / 165 / 166 / 170` (expande de 3 a 5 el archivo de cuentas frutales `MA`/`HASZHUR`).
- **Vínculo de sellado sin proveniencia (`cos = 0.8847`):** `P274834 (CDLI Seals 001379)` enlaza directamente con `P002239 (W 15770,i)`, `P004679 (W 23968)` y `P004873 (W 24025)` (Uruk).
