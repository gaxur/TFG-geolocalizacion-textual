# DQ-PILOT.49 — ¿Aparece el PSI de los STOP sin Qwen?

Comparación técnica en GB10. No se ha ejecutado Qwen, CT2L, DialogueVPR, GPU
ni carga sintética. No se han cambiado los procesos residentes, los
contenedores, el swap, el kernel ni las políticas A/B.

## Alineación y fuentes

Se leyeron íntegramente las trazas `runtime-telemetry.json` y los `stderr`
conservados de [DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md) y
[DQ48](DQ_PILOT48_QWEN_E0_RESULT.md). SHA-256 de las trazas, respectivamente:
`17580ed0f86bb54fdaa6ccd63f147fbb43b50328b8b3384e73b54873e5223ad9` y
`df3c752d922eddaefb9e96b1844eb018cca22ccc1371fa8c2e0cbb53e3d0736e`.
El segundo `stderr` está dentro de `operator-docker-logs.json`; los hashes
de los dos archivos de progreso son
`7b4787babfb569c4d69333ff780d58d3bb50c8d4c03de9b653d3da8cf784c15d` y
`369843fcc50122923127c4928cf118a2c9e7f76d862c6263a5869cc0f8911e57`.

Cada serie tiene su origen relativo en su primera muestra `container_running`
o en la primera muestra pasiva de host; UTC sirve para ubicar los registros,
y `monotonic_ns`, para medir intervalos dentro de cada captura. El incremento
entre dos muestras solo sitúa un evento **dentro** de ese intervalo. La
ventana reciente que motivó el STOP es distinta del intervalo entre muestras.
El progreso es el máximo publicado por la barra del worker, no un contador
sincronizado con las muestras ni un porcentaje de bytes leídos.

## Comparación DQ38 / DQ48

| Campo | DQ38 (20 nov., UTC) | DQ48 (22 nov., UTC) |
|---|---:|---:|
| Primer `container_running`: UTC; monotónico ns | 18:16:49.678132; `7471952381870254` | 18:13:44.332426; `7644567036165007` |
| STOP: UTC; monotónico ns; relativo a ese origen | 18:17:47.273588; `7472009977326129`; +57,595 s | 18:14:37.336373; `7644620040111328`; +53,004 s |
| Muestras en ejecución; cadencia mediana/máxima | 105; 0,550/0,793 s | 97; 0,551/0,607 s |
| Máximo registrado; tiempo de la barra | 155/399; 00:46 | 126/399; 00:43 |
| PSI global reciente some/full al STOP; duración | 0,574792/0,574752 %; 9,893319 s | 1,018599/1,017411 %; 9,931191 s |
| PSI global `avg10` some/full: STOP → postflight | 0/0 → 0,44/0,44 % | 0/0 → 0,90/0,90 % |
| PSI del cgroup del worker some/full, cambio en ejecución | 0/0 µs | 0/0 µs |
| `MemAvailable`: inicio / mínimo / STOP | 92,190 / 67,554 / 68,410 GiB | 90,363 / 68,002 / 68,002 GiB |
| `MemFree`: inicio / mínimo / STOP | 24,777 / 0,976 / 1,692 GiB | 23,297 / 0,952 / 1,279 GiB |
| RSS del worker / `memory.current` del cgroup, máximos | 8,553 / 8,307 GiB | 7,109 / 6,862 GiB |
| `SwapFree`; cambios de `pswpin`/`pswpout` y `oom_kill` | 2,70 MiB; 0/0 y 0 | 2,76 MiB; 0/0 y 0 |

Páginas escaneadas/recuperadas (`pgscan`/`pgsteal` por la vía indicada),
no bytes. Deltas PSI en µs para el intervalo de muestreo que termina en la hora
mostrada. Los intervalos con delta cero se omiten; no se interpola ni se
atribuye el postflight al worker.

| Muestra final UTC (relativo) | Intervalo | Δ PSI global some/full | Global directo; `kswapd` | Evidencia adicional |
|---|---:|---:|---|---|
| DQ38 18:17:43.979992 (+54,302 s) | 0,546937 s | 206/206 | 0/0; 0/0 | Cinco muestras siguientes sin Δ PSI antes del STOP |
| DQ38 18:17:47.273588 (+57,595 s), STOP | 0,544049 s | 56 660/56 656 | 67/67; 187 003/187 003 | +1 `allocstall_normal`; `pgscan_file` +187 070; cgroup 0/0 por ambas vías |
| DQ38 18:17:50.833972 (+61,156 s), postflight | 3,560386 s | 10 733/10 734 | 0/0; 0/0 | El intervalo incluye parada y comprobación; no localiza el pulso con respecto a la salida |
| DQ48 18:14:32.340814 (+48,008 s), primer WATCH | 0,551495 s | 358/347 | 2115/2115; 0/0 | +2 `allocstall_movable`; +4 `compact_stall` y +4 `compact_fail`; cgroup sin cambios |
| DQ48 18:14:32.889719 (+48,557 s) | 0,548905 s | 77/78 | 0/0; 0/0 | Siete muestras siguientes sin Δ PSI antes del STOP |
| DQ48 18:14:37.336373 (+53,004 s), STOP | 0,560476 s | 100 724/100 616 | 32/32; 94 842/92 510 | +1 `allocstall_movable`; `pgscan_file` +94 874; `kswapd` del cgroup +62/+62 y sin reclaim directo |
| DQ48 18:14:40.490685 (+56,158 s), postflight | 3,154313 s | 7149/7081 | 0/0; 96 838/94 087 | El intervalo incluye parada y comprobación |

En los dos STOP el pulso dominante coincidió con reclaim global de páginas
de archivo (`pgscan_anon` no avanzó en esos pares). No se observó reclaim
de `khugepaged` durante ninguno de los dos. En el par del STOP, `memory.current`
de Qwen subió unos 84 y 101 MiB, respectivamente; la actividad del cargador y
el reclaim global son simultáneos a la resolución del registro, no una
prueba causal. El reclaim de `kswapd` contabilizado en un cgroup indica dónde
se recuperaron páginas cargadas a ese grupo, no quién causó la presión.
Las trazas no incluyen PSI o reclaim de los demás cgroups en esas fechas.

## Ventana pasiva en GB10

El 22 de noviembre se observó el host de **18:17:30.555519 a 18:19:30.555640
UTC**, monotónico `7644793259256574` a `7644913259384221` ns (120,000128 s).
El [observador](../scripts/observe_dq_pilot49_memory.py) leyó `/proc` y
cgroup v2: 241 muestras de host (mediana/máximo 0,500001/0,500878 s), 121
barridos de cgroups (~1 s) y 61 de procesos (~2 s). Consumió 4,16 s de CPU
acumulados en 120 s de reloj. No se lanzaron modelos; los cgroups conocidos de
DQ38 y DQ48 no aparecen en los barridos. No se consultó GPU ni se identificó
qué modelo, si alguno, podía servir el proceso residente de Ollama.

| Señal | Resultado observado |
|---|---|
| PSI de host some/full | Δ total 0/0 µs; `avg10` 0/0 % en todas las muestras; 0 ventanas sobre el umbral existente de 0,10 % al calcular el PSI reciente solo como comparación |
| Reclaim global | Δ scan/steal 0/0 tanto directo como `kswapd` y `khugepaged`; Δ `allocstall_normal` 0 |
| Swap y OOM de host | 2,762 MiB libres de casi 16 GiB; Δ `pswpin`/`pswpout` 0/0 y Δ `oom_kill` 0 |
| Memoria global | `MemAvailable` 91,258–91,345 GiB; `MemFree` 24,049–24,134 GiB |
| Cgroups observados | 201 por barrido, sin intervalos con incremento de PSI some/full, reclaim ni swap I/O; sin cambio en OOM local |

No hay episodio pasivo para correlacionar con procesos. Hubo CPU, fallos
menores y cambios de RSS en procesos residentes (entre ellos, OpenCode), pero
sin PSI ni reclaim coincidentes; no son sospechosos por ese solo hecho. El
swap contabilizado en `session-7754.scope` se mantuvo en 1,638 GiB de principio
a fin, sin I/O de intercambio observado: ocupación no es actividad ni prueba
que esa sesión provocara los STOP. No se sumaron cgroups ancestros y
descendientes. La raíz de cgroup v2 no expuso `memory.current`; se excluyó
del barrido de cgroups y se usó `/proc/pressure/memory` para el host. Hubo
28 lecturas de proceso no completadas en 61 barridos; no se puede excluir
actividad de procesos fugaces ni inferencia ajena no identificable con `/proc`.

## Interpretación y decisión

- **Respaldado:** presión de host **transitoria** en las dos cargas observadas;
  la mayor parte del PSI reciente se contabilizó en un solo intervalo corto
  en cada caso, coincidiendo con `kswapd` y reclaim de páginas de archivo.
  No se observó presión de fondo en los 120 s pasivos, ni evidencia de presión
  sostenida, swap activo u OOM en los intervalos de ejecución estudiados.
- **No resuelto:** si las asignaciones de Qwen desencadenaron reclaim global,
  si influyó un actor externo o si fue una combinación. PSI cero en el
  cgroup no exculpa al cargador; las 62 páginas imputadas allí en DQ48 tampoco
  lo identifican como causa. El control pasivo se parece al inicio de las
  cargas, pero no al punto de STOP: ~24 GiB libres en vez de ~1–2 GiB. Una
  ventana limpia en ese estado no prueba que el pulso sea exclusivo de Qwen.
  El swap casi lleno es una restricción de margen, no una explicación causal
  documentada de los STOP.

| Alternativa | Evaluación |
|---|---|
| A. Mantener worker y política B | Se conservan como referencia, sin cambios. Repetir exactamente la carga no aportaría atribución nueva. |
| B. Carga secuencial experimental | [DQ40](DQ_PILOT40_QWEN_E0_LOAD_REVIEW.md) acredita equivalencia funcional en CPU, no menos presión de host en GB10. Puede aumentar la latencia; no justifica cambiar ahora. |
| C. Observación pasiva dirigida | Permite buscar pulsos durante actividad normal y distinguir reclaim de archivo, compacción y proximidad a los umbrales de memoria libre por zona, alineados con cgroups. No garantiza capturar un episodio. |
| D. Posponer nuevas cargas | Evita consumir otra autorización sin evidencia. Por sí sola no mejora el diagnóstico. |

**Única siguiente acción recomendada: C.** En una ventana pasiva acotada de
actividad normal, alinear PSI, `pgscan_file/anon`, `allocstall_*`, compacción,
umbrales por zona (`/proc/zoneinfo`) y actividad de `kswapd` con el reclaim
por cgroup, para comprobar si reaparece el patrón al reducirse naturalmente
`MemFree`. Si no se observa un episodio comparable, la causa seguirá sin
atribuirse. No se inicia esa observación adicional ni se prepara otro E0.

## Artefactos locales y comprobaciones

En `/tmp/opencode/dq-pilot49-memory.IMLUoh/` (privado, no versionado):

| Archivo | SHA-256 |
|---|---|
| `passive.jsonl` — host, cgroups y procesos | `8ce37e2249904b8d699a4916c02397b521925d615233692258437388582c0bb3` |
| `timeline.csv` — series alineadas, PSI, `vmstat`, memoria y decisiones | `faa6ae20ca14657b5741b0a70ba6a1c6fce146b0b30d2eef917d5a3a8d5a960b` |
| `passive-summary.txt` — resumen de la captura | `ad63a52be0503e2189e07d3b162ef2be18d44e084753c12f7d0454d20429051f` |

El progreso máximo procede de los logs históricos, no del CSV. Las celdas
vacías indican campos no medidos o no aplicables, no ceros. Se comprobaron
las 241 muestras pasivas en orden monotónico y se reprodujeron los dos
valores de PSI reciente a partir de las referencias de cada serie. La
política B conserva SHA-256
`df616dc79d3ddc2e77678d895902518cd0a3dfb68341739e4ef741624463b145`.
Pasaron 25 pruebas CPU de telemetría y 22 de política B con las rutas
históricas de fixtures indicadas en [DQ37](DQ_PILOT37_POLICY_B_CPU_IMPLEMENTATION.md).
