# DQ-PILOT.35 — Resultado real del segundo intento Qwen E0

## Resultado: FAILED durante la carga

El usuario autorizó exclusivamente el intento
`qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01` de la sesión
`dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97`. Se verificaron los tres
SHA-256 autorizados y se ejecutó el lanzador **una sola vez**. No hubo retry,
fallback, descarga, red, GT, CT2L ni DQ-Pilot. No se cambiaron código ni umbrales.

El preflight vivo pasó. La carga real de `Qwen/Qwen3-8B`, revisión
`b968826d9c46dd6066d109eabc6255188de91218`, comenzó en CUDA, pero el gate detuvo
el contenedor por incremento de reclaim directo **global del host**. El último
progreso de Transformers registra `142/399` elementos (36 %, tiempo parcial
`00:45`); no representa un porcentaje de memoria. No existe salida E0 ni evidencia
de carga completada/inferencia completada. No se declara `REAL_QWEN_E0_EXECUTED`.

## Secuencia y métricas reales

Todas las fechas siguientes son UTC del **2026-11-20**. Las muestras originales
incluyen también timestamps monotónicos y final de lectura; los contadores no
se leen atómicamente. El timestamp Docker del log de progreso corresponde al
volcado del buffer, no a cada actualización del cargador.

| Evento / medida | Evidencia |
| --- | --- |
| Preflight vivo | 3 muestras, 17:03:34.281766–17:03:36.357996; PASS |
| Memoria disponible en preflight | 92,221–92,230 GiB; contadores estables, CUDA compute vacío y Ollama sin modelos |
| Inicio Docker | 17:03:36.542665580 |
| Primera muestra con CUDA del worker | 17:03:47.285328, PID 2478431 |
| Última muestra sin divergencia | 17:04:31.557004 |
| Primera muestra que incumple el gate | 17:04:32.109347 |
| Incrementos desde baseline | `pgscan_direct=+67`, `pgsteal_direct=+67`; `pswpin=0`, `pswpout=0`, `oom_kill=0` |
| Intervalo entre muestras del incremento | 0,552343 s |
| PSI global | `avg10=0`; deltas de total some/full: 2.083/2.066 µs |
| Fin Docker | 17:04:35.220621572, exited, código 137, OOMKilled=false |
| Duración del contenedor | 58,678 s |
| Duración total del lanzador | 68,802 s, incluida validación/preflight/parada |
| Timeout | 360 s; no alcanzado |
| Muestras durante ejecución | 102 |
| Memoria disponible mínima observada | 68,113 GiB |
| Pico muestreado RSS del worker | 8,002 GiB |
| Pico muestreado `memory.current` del cgroup | 7,757 GiB |
| Memoria disponible en postflight | 92,093 GiB |

Los 67 incrementos de scan y steal son dos contadores distintos: **no se suman**
como 134 páginas. En las muestras disponibles del cgroup del worker, swap
ocupado, contadores de swap/reclaim directo y eventos OOM permanecieron en cero.
El incremento global no identifica por sí solo al proceso responsable. No se
atribuye causalidad al worker ni se deduce ausencia absoluta de presión a partir
de PSI avg10 redondeado a cero.

RSS, contabilidad del cgroup y `MemAvailable` son métricas distintas, no un pico
del allocator CUDA. Los tiempos definitivos de carga/inferencia, pico Torch y
liberación interna Torch **no están disponibles**: la interrupción ocurrió antes
de persistir `worker-telemetry.json` y `worker-release.json`. Se conservó toda la
telemetría del host y el postflight; no se fabricó una salida del modelo.

## Terminación, autorización y sesión

Contenedor exclusivo: `dq-pilot35-qwen-e0-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01`,
ID `0ddbdbde070d6a71d7e264e87ce3679d669cc818745f978ac68bb6f6e9b01d4c`.
Red `none`, restart policy `no`. Postflight y comprobación posterior a
17:07:30 verifican `Running=false`, PID Docker 0, PID 2478431 ausente y ningún
proceso CUDA de cómputo.

`container_termination_verified=true` y `cuda_release_observed=true`.
El `verified=false` global de release **se conserva** porque los contadores del
host siguen divergiendo del baseline. No significa que el contenedor continúe
ejecutándose ni acredita una liberación interna Torch que no se registró.

La reserva de ejecución, claim y terminal `FAILED` cierran el intento. La
autorización no es reutilizable aunque los documentos históricos inmutables
conserven flags de preparación/sin consumo. No se creó otra autorización ni se
preparó un tercer intento después del fallo.

La sesión durable permanece byte por byte igual, `waiting_authorization/QWEN_E0`,
sin rankings y con la descripción original. SHA-256 de sus bytes:
`6e5987ca08037f4e2022a33b9b3da2e740741897dc42f07178f8028927811188`.
SHA-256 de la descripción:
`09b0c8ab0d08093de96fe1c5fa657afac0b6c915b18f6fb439edca04d21c879b`.
Su campo histórico `gpu_used=false` **no describe este intento**, que sí inició
CUDA/carga; el estado real está en el ledger separado. No se avanzó la sesión
ni se alteraron otras sesiones o contenedores ajenos.

## Artefactos y hashes

Paquete original intacto:
`/tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/pending/`.

| Archivo | SHA-256 |
| --- | --- |
| `request.json` | `d1b617458df6aa738da26d95c5f25cd26d81af6313467f7985c9a7b47f09d400` |
| `plan.json` | `602ffff45587e887e56b3ff4341a3b3433549bf8bc09ee6f5e50915a9b5646c9` |
| `authorization.pending.json` | `48105ef1e30dfab1900a99b47dc3d6e66817180a69b5dec3db3e9b5be9197a84` |
| `execution-result-audit.json` | `1cb55db8ec1050073b9a2ae5ec475e8d05c07d3ea81c609a52ca68681ff81ce2` |
| `execution-evidence.hashes.json` | `c9be16fa2dbe54d4d0b4a161bb9083251bb3e9c05882555dc3c1ed9015df6a93` |

Los dos últimos archivos están fuera de `pending/`, en su directorio padre.
Allí se conservan aprobación explícita, activación única, tiempos/stderr del
lanzador, postflight del operador, logs Docker y verificación posterior. El
índice de ejecución verifica 42 archivos, sin sobrescribir el índice histórico
de preparación. Se comprobaron también los hashes de todo el código vinculado,
paquete completo y nueve artefactos del primer intento: todos intactos.

Salida técnica del intento:
`/tmp/opencode/dq-pilot35-state/dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97/attempts/qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01/`.
Contiene entradas vinculadas, marcador del worker, runtime telemetry, release,
postflight y terminal FAILED; no `qwen-e0.json`.

## Siguiente paso, no iniciado

Antes de plantear otra ejecución: diagnóstico pasivo **focalizado en el reclaim
directo observado**, con decisión explícita del usuario sobre cualquier cambio
operativo o de política. No se propone como hecho una causa subyacente ni se
relajan gates. Un futuro intento necesitará identidad/paquete/autorización nuevos;
no puede reutilizarse este.

CrossText2Loc E0 sigue pendiente de una salida Qwen E0 válida y autorización
separada. No se abrió H33, H38–H61 ni GT; no se realizaron commits, push o PR.

Antecedente de preparación, no resultado GPU:
[DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md](DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md).
