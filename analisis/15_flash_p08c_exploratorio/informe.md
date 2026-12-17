# Benchmark exploratorio post-revelación: DeepSeek V4.1 Flash (`opencode-go`) sobre P08c

**Estado:** exploratorio (post-revelación de `verdad_sellada.json` en `a9ea175`). No forma parte de los protocolos congelados v2.3/v2.4 y no modifica ningún archivo sellado.

## Configuración de aislamiento

- **Modelo:** `opencode-go/deepseek-v4.1-flash` vía `opencode serve` único local (carpeta temporal vacía, los 4 MCPs deshabilitados y `permission: {"*": "deny"}` vía `OPENCODE_CONFIG_CONTENT`, `stdin=DEVNULL`, `--archived`).
- **Entradas:** los mismos paquetes anónimos de `protocuneiforme_p08c_privado` (esqueleto JSON sin cuentas, vista general, recortes a resolución nativa y glifos CC BY de Englund).
- **Cobertura de corrida:** **43 de 53 tablillas completadas** con salida JSON válida y `tool_uses = 0` (`cost = 0` en plan OpenCode Go); 6 fallaron por superar el límite de 480 s y 4 quedaron interrumpidas al reiniciarse el servidor.

## Resultados frente a Claude Opus 5.5 y Sonnet 5.5 (`evaluacion_flash.json`)

| Lector | Controles leídos | Exactitud (E1) | IC 95 % (Wilson) | Cobertura | Controles con desviación |
|---|---:|---:|---:|---:|---:|
| **DeepSeek V4.1 Flash (F)** | 17 / 20 | **0,541** (79/146) | 0,460–0,620 | **0,861** | 17 / 17 |
| Claude Opus 5.5 (A) | 20 / 20 | 0,820 (105/128) | 0,745–0,877 | 0,615 | 13 / 20 |
| Claude Sonnet 5.5 (B) | 20 / 20 | 0,789 (56/71) | 0,680–0,868 | 0,346 | 10 / 20 |

### Tres observaciones clave

1. **Sobreconfianza y menor exactitud visual:** Flash declara confianza `alta` o `media` en el **86,1 %** de los tokens de control (frente a 61,5 % de Opus y 34,6 % de Sonnet), pero solo acierta el **54,1 %**. En el resto de brazos la tendencia es idéntica (`sham`: 0,604; discrepancias previas: 0,453; discrepancias frescas: 0,364).
2. **El brazo *sham* atrapó cierres forzados:** evaluado por sí solo, Flash produjo **3 cierres forzados en 11 tablillas trampa** (`P003507`, `P006059`, `P325745`), y en `P006279` (donde la arcilla prístina tiene 19 líneas de `1(N01)` y un reverso de `1(N14) 8(N01) = 18`) leyó `9(N01)` en el reverso cerrando artificialmente `19 = 19`. Al exigir concordancia entre dos familias (`F + Opus` o `F + Sonnet`), los cierres forzados en *sham* bajan a **0/11**, lo que valida el diseño de doble lector de P08c.
3. **Acuerdo inter-familia y casos individuales:** `κ` global es **0,596** con Opus (165 tokens comunes; 6 controles con desviación concordante) y **0,586** con Sonnet (94 tokens comunes; 2 controles con DC). En **P387744**, Flash también leyó `1(N45)` con confianza `alta` en `obv 2` (coincidiendo con los tres pares de Claude), pero cometió errores en el reverso (`N34 = 6, N01 = 1` frente al ATF `1, 5`).

## Conclusión operativa

`opencode-go/deepseek-v4.1-flash` **no es apto como lector visual epigráfico** para P08c (ni como sustituto ni como pareja de Claude: su exactitud de 0,54 y sus 3/11 cierres forzados en *sham* están muy lejos de la compuerta de 0,90). Su utilidad real en este flujo queda para tareas de texto, código, verificación o triaje masivo a costo marginal \$0, no para conteo fino sobre fotografías de arcilla.
