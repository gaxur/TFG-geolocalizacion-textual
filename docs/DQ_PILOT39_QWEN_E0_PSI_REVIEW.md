# DQ-PILOT.39 — Diagnóstico PSI del tercer intento Qwen E0

**Decisión técnica propuesta: mantener B intacta.** El STOP fue correcto. La
traza no justifica una política C que permita atravesar el episodio observado.
No se implementó ni activó C; E0 sigue bloqueada para una nueva ejecución.

## Qué disparó el STOP

Durante la carga (último progreso registrado: 155/399), B rechazó `PSI reciente
excedido`. **Solo B en la clasificación del disparador**: tanto `some` como
`full` recientes del **host** superaron 0,10 %; todos los `avg10` de host y
cgroup eran `0.00` en esa muestra. El chequeo reciente precede la vigilancia de
reclaim en [PolicyB](../scripts/dq_pilot37_memory_policy.py); por eso no se abrió
un episodio `WATCH_GLOBAL_RECLAIM`. No fue un OOM (Docker `OOMKilled=false`),
swap, timeout ni exceso de RSS. No confundir los disparadores A/B de PSI con las
dos políticas homónimas: **la política A** habría parado en esa misma muestra
por divergencia de los contadores de reclaim, no por `avg10`.

### Reconstrucción desde `/proc/pressure/memory`

La traza conserva los valores parseados, no el texto literal. Reconstrucción
`avg10 / avg60 / avg300 ; total en µs`. UTC, 2026-11-20; los índices de `during`
son base cero, con `0` correspondiente a prestart.

| Muestra | UTC | Host `some` | Host `full` | Δ total vs. fila anterior (`some/full`, µs) |
|---|---|---|---|---:|
| 87, referencia | 18:17:37.380265 | `0.00 / 0.00 / 0.00 ; 262177163` | `0.00 / 0.00 / 0.00 ; 261772763` | — |
| 99, pulso previo | 18:17:43.979992 | `0.00 / 0.00 / 0.00 ; 262177369` | `0.00 / 0.00 / 0.00 ; 261772969` | +206/+206 |
| 104, última aceptada | 18:17:46.729540 | `0.00 / 0.00 / 0.00 ; 262177369` | `0.00 / 0.00 / 0.00 ; 261772969` | 0/0 |
| 105, STOP | 18:17:47.273588 | `0.00 / 0.00 / 0.00 ; 262234029` | `0.00 / 0.00 / 0.00 ; 261829625` | +56660/+56656 |
| Postflight, sin worker | 18:17:50.833972 | `0.44 / 0.09 / 0.02 ; 262244762` | `0.44 / 0.09 / 0.02 ; 261840359` | +10733/+10734 |
| Postflight del operador | 18:18:52.245584 | `0.00 / 0.02 / 0.00 ; 262244762` | `0.00 / 0.02 / 0.00 ; 261840359` | 0/0 |

**Ventana del gate.** B toma la muestra anterior más antigua aún dentro de
10 s. La 86 queda a 10,453472409 s del STOP y se excluye. Los inicios monotónicos
de 87 y 105 fueron `7472000084007498` y `7472009977326129` ns: diferencia exacta
`9 893 318 631 ns = 9 893 318,631 µs`. Así:

- `some`: `100 × 56 866 / 9 893 318,631 = 0,574791959311 %`.
- `full`: `100 × 56 862 / 9 893 318,631 = 0,574751527984 %`.

Se compara porcentaje con porcentaje y la igualdad también produce STOP. El
límite equivale a 9 893,319 µs de stall para ese intervalo, unas 5,75 veces menos
que lo observado. No se divide por el intervalo adyacente, se interpola ni se
usa un denominador nominal de 10 s. Incluso con 10 s exactos `some` sería
0,56866 %. Los timestamps son de inicio de muestra; la lectura PSI no tiene
timestamp propio. Los registros de referencia y STOP tardaron 31,634 y 33,286 ms
en leerse; esa imprecisión no puede cambiar la decisión.

**Duración y recurrencia.** Entre muestras en vivo, mediana 0,550470 s
(rango 0,543209–0,792761 s). El pulso pequeño se registró en un intervalo de
0,546936997 s; luego hubo cinco intervalos consecutivos sin incremento. El pulso
grande añadió **56,660/56,656 ms acumulados de stall** en el último intervalo
de 0,544048898 s. No son dos intervalos consecutivos en vivo con stall nuevo, ni
9,89 s de presión sostenida, ni un único pulso en toda la traza. La duración
continua del episodio no es observable. El primer postflight, 3,560386471 s
después del STOP, añade stall y cruza `avg10`; no permite situar el incremento
antes o después de la terminación efectiva ni saber qué habría ocurrido si el
worker seguía cargando. El postflight posterior ya no suma stall y `avg10=0`.

### Memoria, reclaim y cgroup

| Muestra | `MemAvailable` (KiB) | `MemFree` (KiB) | `Cached` (KiB) |
|---|---:|---:|---:|
| 87 | 73 506 880 | 2 799 088 | 65 474 512 |
| 104 | 70 835 420 | 1 023 136 | 65 474 588 |
| 105 | 71 733 376 | 1 773 796 | 64 726 340 |
| Postflight, sin worker | 95 792 488 | 26 747 272 | 64 683 028 |

En el mismo intervalo 104→105: `pgscan_direct` 27 529 468→27 529 535 (+67),
`pgsteal_direct` 25 467 473→25 467 540 (+67), `allocstall_normal`
74 056→74 057 (+1) y `pgscan_kswapd/pgsteal_kswapd` +187 003/+187 003. No
cambiaron en el pulso pequeño ni entre STOP y los postflight. En 104→105 subió
la memoria libre (+750 660 KiB) y cayó la caché (`Cached`, −748 248 KiB),
compatible con recuperación de páginas, pese a un mínimo muestreado de
`MemAvailable` de 67,554 GiB, superior al suelo de 40 GiB. No hay orden causal
fino entre señales: `meminfo`, `vmstat` y PSI se leyeron secuencialmente.

`pswpin/pswpout/oom_kill` globales no cambiaron; `SwapFree` fue 2 760 KiB
durante la carga. En las 105 muestras con cgroup vivo, `memory.pressure`
some/full (incluidos los totales), reclaim directo, swap y `memory.events` y
`.local` fueron cero. `memory.current` pasó de 8 831 569 920 a 8 919 834 624 B
en 104→105 y `memory.max=max` en ese cgroup. Postflight sin cgroup vivo no es
una lectura de cero. No hay evidencia para atribuir al worker el stall global;
el cgroup tampoco cubre necesariamente toda la memoria CUDA/unificada. Swap
casi llena, presión posible entre muestras y pico CUDA de carga no medido
impiden tomar el margen de `MemAvailable` como prueba de seguridad.

## Comparación A/B/C y decisión de desbloqueo

| Intento | Política A, replay | Política B, replay | C conservadora, evaluación de diseño (no ejecución) |
|---|---|---|---|
| 1, DQ32 | STOP: `pswpin +1` | El mismo `+1` obliga a parar; traza antigua sin tiempo/totales/cgroup para un replay íntegro B | STOP por swap; no se excusa como pulso transitorio |
| 2, DQ35 | STOP: directo +67/+67, a 142/399 | WATCH: reciente some/full 0,020955/0,020784 %, cgroup sin señal; el prefijo acaba ahí | WATCH solo bajo las mismas protecciones de B; no prueba que la carga hubiese terminado |
| 3, DQ38 | STOP: directo +67/+67, a 155/399 | STOP: PSI reciente some/full, antes de vigilar reclaim | No se justifica diferir STOP: `full` reciente junto a reclaim/`allocstall`, otro pulso menor previo y postflight intervenido |

Una C que solo espere dos muestras adyacentes sobre el umbral podría dejar
continuar justo en la muestra 105, sin saber si esa demora es segura. Dos
ventanas móviles consecutivas tampoco prueban nuevos stalls: comparten casi
todos sus datos. Para separar un transitorio de la presión sostenida harían
falta **deltas nuevos en intervalos no solapados**, no contar dos veces un
pulso. C tendría que mantener STOP inmediato por swap, OOM/señales del cgroup,
memoria insuficiente, telemetría inválida y `avg10` elevado, además de un veto por
PSI `full` reciente corroborado con reclaim; no se propone relajar ese veto
en el caso observado. No cambia el umbral ni se elimina el control de reclaim.

**Siguiente decisión:** mantener E0 bloqueada o aprobar una única observación
focalizada, no otro preflight general. Para reabrir C, capturar un episodio
comparable con un sustituto CPU acotado de asignación/lectura de caché, sin CUDA
ni cambios de swap: timestamp monotónico en cada lectura PSI, deltas adyacentes,
VM/cgroup y memoria antes, durante y durante al menos una ventana de 10 s
posterior. Registrar por separado continuidad de la carga, parada de seguridad
y recuperación posterior, sin sobrepasar los límites de seguridad del sustituto
para prolongar la observación. Una traza que solo se recupera tras detener la
carga no acredita recuperación bajo carga. Si no se consigue evidencia comparable
de recuperación bajo carga sin swap/OOM/cgroup/reclaim recurrente, no admitir
la excepción. Incluso una prueba CPU favorable no mide la memoria CUDA unificada
ni autoriza activar C. No se ha iniciado esa observación ni preparado un intento.

## Validación CPU y fuentes

- Replay de solo lectura de A en las tres trazas y B en 2/3, usando el código
  existente sin invocar lanzadores. Comprobación independiente de la ventana
  y porcentajes mediante aritmética racional; también se comprobaron índices de
  los incrementos, cgroup y postflight del intento 3.
- **8 pruebas CPU OK** (`tests.test_dq_pilot37_memory_policy.PolicyTests`, con
  `DQ_PILOT36_TELEMETRY` apuntando a la traza del intento 2). Incluyen casos
  sintéticos de swap, OOM, PSI del host/cgroup, reclaim repetido, memoria
  insuficiente, telemetría inválida, timeout y STOP irreversible. Validan B, no C.
- Trazas originales `runtime-telemetry.json` bajo `/tmp/opencode/`:

| Raíz local | Intento | SHA-256 de la traza |
|---|---:|---|
| `dq-pilot32-state` | 1 | `25ef10390a684541634f735970b0039737fb3248f754bfff0bc9f970fc2dbcc6` |
| `dq-pilot35-state` | 2 | `df74ed299f8a39593eb64262c4a101503c0b07fa3b5788bd14e2aeb5234d2e09` |
| `dq-pilot38-state` | 3 | `17580ed0f86bb54fdaa6ccd63f147fbb43b50328b8b3384e73b54873e5223ad9` |

Postflight del operador: `execution-operator-postflight.json` de
`dq-pilot38-qwen-e0-20261120T180859Z`. Véanse el [resultado del intento 2](DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md)
y el [resultado del intento 3](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md).
Sin GPU, CT2L, DQ-Pilot, autorizaciones, cambios de contenedor ni cambios en A/B.
