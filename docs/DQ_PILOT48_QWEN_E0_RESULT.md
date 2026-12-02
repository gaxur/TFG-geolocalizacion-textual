# DQ-PILOT.48 — Ejecución condicionada de Qwen E0

**Resultado: `STOPPED_MEMORY`.** Preflight vivo `PASS`; la carga CUDA de
Qwen se detuvo por PSI reciente global. Último progreso en el log: **126/399
elementos (32 % redondeado por la barra), 00:43 de carga parcial**. No hubo
inferencia completada ni salida E0. No se ejecutó CT2L ni DialogueVPR.

## Identidad y alcance

Autorización exclusiva para el paquete `dq-pilot47-e0-20261122T180926Z`, sesión
`dq-iterative-11547e4a-8f2e-47d1-8122-9b9f02b1e172`, operación
`5891c2d5-929b-47d0-94da-fcbfff27c6f0`. Caducidad: `2026-11-23T18:09:26Z`.
Se usó el [lanzador y el paquete verificados en DQ47](DQ_PILOT47_QWEN_E0_PACKAGE.md),
sin modificar A/B, el cargador del worker ni la configuración de generación.
Una sola invocación, con política B explícita y 360 s de fase controlada.

| Vínculo | SHA-256 |
| --- | --- |
| Paquete (canónico) | `16a124ad0673ee992ba6c0269ffa4845a1aa8f11ef8caf93fc34bb04fb2ff7b2` |
| Entrada (canónica) | `b8fcffa4e1e9e88cb00e965d56a01e136531d66b43e96147093eea8413b92d6c` |
| Operación (canónica) | `7ceb4ebc534f3492e044ca087a6d78a11b1b2f64be93dc0ebec9b9a0166d2793` |
| Plan/configuración (bytes) | `c4ef5fbccb02bb3f966c98813001a4debbdffa8a59752ba309796ed4f4a78fd6` |
| Política B (bytes) | `df616dc79d3ddc2e77678d895902518cd0a3dfb68341739e4ef741624463b145` |
| Aprobación (bytes) | `3199efd4fb56acd230cbb9a97892b538e2c876ce72d85c7f603a10ace7f595f4` |

Se cotejaron sesión en espera, descripción original, hashes del paquete,
informe CPU, modelo/revisión e identidad de la aprobación. La consulta previa
identificó una NVIDIA GB10, ningún proceso CUDA de cómputo y ningún modelo
residente en Ollama. El inventario pasivo de procesos y contenedores no produjo
acciones sobre terceros. La decisión de arrancar corresponde al preflight vivo
del supervisor, no a estas observaciones previas.

## Preflight y secuencia observada

| Evento o métrica | Resultado UTC del 22-11-2026 |
| --- | --- |
| Preflight vivo | 3 muestras, 18:13:41.961326–18:13:44.043373; PASS. `MemAvailable` 90,381–90,393 GiB (dispersión 11,65 MiB), PSI `avg10` y deltas PSI a cero, sin deltas de swap/reclaim/OOM, ni CUDA compute, ni Ollama residente. |
| Swap desde preflight hasta postflight | 2.828 KiB libres (2,762 MiB) de 16.777.212 KiB; no se observó actividad `pswpin`/`pswpout`. |
| Gate de prestart y arranque | Punto prestart 18:13:44.109337, PASS; Docker arrancó 18:13:44.164127. |
| Primera muestra con CUDA del worker | 18:13:55.471528, PID 2970869. Ningún PID CUDA ajeno observado por el supervisor. |
| Episodio WATCH de B | 18:14:32.340814: primer reclaim directo global `pgscan_direct` y `pgsteal_direct` +2.115 cada uno. |
| Muestra STOP | 18:14:37.336373; fin de lectura 18:14:37.383685. Delta de reclaim en esa muestra +32 en cada contador, +2.147 acumulado por contador. |
| Fase supervisada | 98 muestras, incluido prestart y STOP; cgroup vivo en 97. Mínimo `MemAvailable` 68,002 GiB; máximo RSS del worker 7,109 GiB; máximo `memory.current` del cgroup 6,862 GiB. |
| Fin del contenedor | 18:14:40.385058; duración 56,221 s. No se agotaron los 360 s. Postflight `MemAvailable` 91,238 GiB. |

El timeout no se alcanzó ni se superaron los gates de 40 GiB disponibles o
32 GiB de RSS. **No se midieron** el tiempo de carga completa, la duración de
inferencia o el pico del allocator CUDA: el worker no emitió su telemetría
interna. RSS y cgroup no son medidas de memoria CUDA. El progreso de Docker
puede estar en búfer; `00:43` no es el tiempo total del contenedor.

## Criterio exacto de STOP

Ventana reciente original de B: referencia a las `18:14:27.405183`, duración
`9,931191 s`. Umbral: **≥0,10 %**.

| Señal | Δ PSI total | PSI reciente en el STOP |
| --- | ---: | ---: |
| Host some | 101.159 µs | **1,018599 %** |
| Host full | 101.041 µs | **1,017411 %** |
| Cgroup some/full | 0/0 µs | 0/0 % |

El `avg10` global seguía en 0 en la muestra de STOP (0,90 % en postflight).
El motivo registrado fue `PSI reciente excedido`: esa comprobación precede
a la del segundo reclaim. El segundo incremento también fue observable unos
5 s después del primero, pero no fue el motivo primario. El episodio WATCH
quedó `STOPPED_POLICY`. No hubo deltas globales de intercambio ni OOM, ni
señales de reclaim, swap u OOM en el cgroup. Los contadores globales no
identifican al proceso causante; no se atribuye el pulso al swap ocupado ni
se descarta presión asociada a memoria unificada por ausencia de señal local.

## Postflight y FastAPI

- Contenedor propio `ffd86bfbe3e5e3b42f2d3ee709cc9fb082a3a026620d443b869473a834495871`:
  `ExitCode=137`, `OOMKilled=false`, PID 0, sin reinicio. Se confirmó aparte
  ausencia del PID 2970869 y consulta CUDA compute vacía tras cerrar.
- `container_termination_verified=true`, `cuda_release_observed=true`.
  No existe `worker-release.json`; la liberación interna de Torch y el
  postflight integral quedaron **sin verificar**. El testigo de CUDA libre
  no sustituye esa evidencia. No existe salida `qwen-e0.json` ni hash de salida.
- El commit nativo quedó `FAILED`; el terminal supervisado `STOPPED_MEMORY`
  se incorporó una vez (`applied=true`) como **fallo**, no como inferencia.
  GET HTTP en el controlador sobre la sesión aislada: `failed`, sin ranking
  ni pregunta; operación esperada `409`, cero artefactos de sesión y un recibo.
  Los eventos persistidos `E0_qwen` y `E0` registran `STOPPED_MEMORY`.
  El campo público `gpu_used=null` tras fallo no contradice la evidencia
  independiente de carga CUDA. No se reconfiguró el MVP desplegado.

Los registros permanecen fuera de Git en `execution/`, bajo el directorio
privado del paquete DQ47. No se reintentó ni se tocó swap, kernel o terceros.

| Evidencia | SHA-256 de bytes, salvo indicación |
| --- | --- |
| `bound-inputs/claim.json` | `a19bb935a69cb3a485070c7c91a1e6f0c59a3157c28766489153c82b3998f8da` |
| `runtime-telemetry.json` | `df3c752d922eddaefb9e96b1844eb018cca22ccc1371fa8c2e0cbb53e3d0736e` |
| `operator-docker-logs.json` | `369843fcc50122923127c4928cf118a2c9e7f76d862c6263a5869cc0f8911e57` |
| `postflight.json` | `c82b741bb0f32f0b611e1ed48eb1a901c51b92142c852fb88a2053f8d6bb1966` |
| `terminal-commit.json` | `c2d32feac4b0bf9af24b9f1ebd9069814337cc36108b3873922b0be9f0bc4819` |
| `supervised-terminal.json` | `d9e49a71025ce729a697e65eab725094772dcc46281dba3727ecb03ac988c816` |
| Terminal canónico del recibo FastAPI | `41cc6e83cefa9752057c74d635df5d946ba8c1ada9d1f15437c98457ca8c6678` |

## Siguiente paso recomendado

No repetir el mismo ensayo. Tanto [DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md)
como DQ48 pasaron preflight y pararon por PSI global durante la carga. Antes
de pedir otra ejecución, contrastar ambas trazas con una ventana pasiva del
host en condiciones comparables para determinar si se reproduce la presión
fuera de la carga. Eso puede acotar hipótesis; no autoriza limpiar procesos
ajenos, relajar B ni ejecutar CT2L.
