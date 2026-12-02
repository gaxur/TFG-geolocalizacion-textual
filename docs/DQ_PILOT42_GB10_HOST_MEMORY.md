# DQ-PILOT.42 — Estado de memoria y swap del host GB10

**Fecha:** 2026-11-21. Auditoría pasiva, sin inferencia ni cargas sintéticas.
La diferencia verificable frente a la ejecución funcional del 4 de noviembre
es el **margen de swap**, no una falta de RAM disponible demostrada. Gran parte
de la ocupación actual corresponde a sesiones de usuario antiguas y detenidas;
no a modelos residentes ni al worker E0. Medir la ocupación no identifica quién
causó los eventos globales de los intentos fallidos.

## Memoria del host: ventana actual

91 muestras pasivas, una por segundo, de **11:03:43 a 11:05:13 UTC**
(90,056 s monotónicos). Se leyeron `/proc/meminfo`, `/proc/vmstat` y
`/proc/pressure/memory`, sin generar carga. Valores de memoria en KiB:

| Métrica | Primera muestra | Mínimo–máximo |
| --- | ---: | ---: |
| `MemTotal` | 127.534.336 | 127.534.336 |
| `MemFree` | 23.953.784 | 23.904.520–23.982.836 |
| `MemAvailable` | 94.985.472 | 94.936.744–95.014.616 |
| `Cached` | 66.544.848 | 66.544.848–66.545.584 |
| `Buffers` | 2.440.652 | 2.440.652–2.440.744 |
| `Slab` | 5.086.632 | 5.086.624–5.087.060 |
| `SReclaimable` | 4.114.796 | 4.114.796–4.114.852 |
| `SwapTotal` | 16.777.212 | 16.777.212 |
| `SwapFree` | 2.796 | 2.796 |
| `SwapCached` | 25.968 | 25.968 |

| Contador acumulativo del host | Inicial = final | Delta |
| --- | ---: | ---: |
| `pswpin` / `pswpout` | 3.781.722 / 16.050.737 | 0 / 0 |
| `pgscan_direct` / `pgsteal_direct` | 27.529.535 / 25.467.540 | 0 / 0 |
| `pgscan_kswapd` / `pgsteal_kswapd` | 306.947.457 / 289.092.948 | 0 / 0 |
| `allocstall_normal` / `oom_kill` | 74.057 / 0 | 0 / 0 |
| PSI `some` / `full`, totales (µs) | 262.244.770 / 261.840.367 | 0 / 0 |

PSI `avg10/60/300=0,00 %` para ambos durante toda la ventana. `/swap.img` era
el único swap activo visible, con ≈**99,983 % ocupado**. No se observó presión
sostenida **ni actividad de swap/reclaim en esta ventana**. En la misma secuencia
de arranque, desde el postflight de DQ38 hasta esta lectura, `pswpin` sí aumentó en
13 páginas (52 KiB), sin `pswpout` adicional ni nuevos deltas de reclaim directo
o `allocstall_normal` entre esos puntos; no hay resolución para fechar ni
atribuir esas lecturas. El journal consultado desde el 20 de noviembre no
mostró avisos de procesos matados por el OOM killer; sí hubo mensajes de
asignación `NV_ERR_NO_MEMORY` del driver a las 07:28 UTC del día 20, fuera de los
intentos aquí comparados. No son `oom_kill` de Linux ni se atribuyen a E0.

## Consumidores y atribución del swap

Inventario de `/proc` y cgroup v2 a las 11:03:58 UTC: 672 procesos visibles,
uno no legible o desaparecido durante la lectura y 260 con `VmSwap > 0`.
`memory.current` incluye caché atribuida al grupo; RSS no es memoria exclusiva.
No se suman un cgroup padre y sus hijos ni se intenta reconciliar `VmSwap` con
bytes físicos: las métricas tienen alcances distintos y no son lecturas atómicas.

| Dominio / servicio | `memory.current` (GiB) | `memory.swap.current` (GiB) | Observación |
| --- | ---: | ---: | --- |
| `user.slice` | 58,30 | 13,22 | ≈83 % de la swap total ocupada. |
| └ `user-1000.slice` (`dataai`) | 57,98 | 13,05 | ≈82 % de la swap; el grupo presenta ≈34 GiB de memoria de fichero en la lectura de `memory.stat`, no todo es RSS de aplicaciones. |
| `system.slice` | 16,68 | 2,78 | Incluye Docker y servicios del sistema. |
| └ `timeseries-backend` | 0,08 | 1,52 | Principal consumidor de swap entre los contenedores; proceso `pt_main_thread` UID 0. |
| └ `anythingllm` | 0,67 | 1,11 | `node` UID 1000 dentro del contenedor; no implica que sea una sesión personal. |
| └ `litellm` / `timeseries-update-backend` | 1,97 / 1,68 | 0,002 / 0,013 | Cgroups Docker con mayor memoria actual del inventario. |
| └ `ollama` / `open-webui` | 1,08 / 1,03 | 0,003 / 0,034 | En Ollama predominaba memoria de fichero (≈1,06 GiB), no un modelo reportado residente. |
| └ `atlas-mvp-api` / `atlas-mvp-frontend` | 0,043 / 0,017 | 0 / 0 | Presentes también en el inventario del 20 de noviembre; sin petición GPU en su Docker inspect actual. |

- **Por RSS individual**, el mayor era `timeseries-update-backend` (`pt_main_thread`,
  1,67 GiB). Le seguían varios procesos `opencode` de `dataai` entre 1,16 y 1,44 GiB;
  `open-webui` (`python3`) rondaba 1,00 GiB. El cgroup más grande de sesión era
  `session-17018.scope` (10,17 GiB), principalmente fichero en la muestra de
  `memory.stat` (≈8,74 GiB), no un proceso de 10 GiB.
- **Por swap individual**, 29 de los 31 `opencode` de `dataai` estaban en estado
  `T` (detenidos, no terminados) y tenían PPID 1. Sumaban **13,01 GiB de `VmSwap`**
  y **17,13 GiB de RSS sumado** (no exclusivo). No se afirma que las sesiones
  sean prescindibles ni que sus buffers o trabajos pendientes estén guardados.
- `session-7754.scope` es el caso de revisión más claro: sesión SSH de `dataai`
  marcada `closing` por logind, contiene dos `opencode` en `T` y contabiliza
  **1,64 GiB de swap** frente a **21 MiB de memoria actual**. `session-7939.scope`,
  también `closing`, contiene el mayor `VmSwap` individual de `opencode` (1,24 GiB).
- **Persistencia comprobada:** 11 de los 12 mayores procesos del inventario
  DQ-PILOT.33 conservaron el mismo PID, nombre y `VmSwap` entre el 20 a las
  16:27 UTC y el 21 a las 11:03 UTC: ≈**11,06 GiB** de ocupación coincidente
  en esas dos fotos, separadas 18 h 36 min. El restante, `timeseries-backend`,
  cambió solo 4 KiB. Los principales procesos existen desde septiembre/octubre;
  no conocemos la edad exacta de cada página ni cuánto swap tenían el 4 de
  noviembre. Es evidencia de ocupación persistente, no de que cada página siga
  siendo la misma ni de que el host no tenga episodios breves de presión.
- Dos consultas de inventario CUDA devolvieron cero procesos compute; no se
  arrancó CUDA de cómputo. Ollama estaba activo, `/api/ps` devolvió `models: []`
  y no se observó `llama-server`. No equivale a ausencia de actividad gráfica.

## Comparación histórica

| Momento | `MemAvailable` | `SwapFree` | Señales y concurrencia |
| --- | ---: | ---: | --- |
| 4 nov., host antes del smoke | 91,75 GiB | 1,93 GiB | Sin CUDA ajena ni modelo Ollama; servicios de fondo como Ollama, Open WebUI, Timeseries y AnythingLLM ya existían. Sin RSS/swap histórico por proceso o grupo. |
| 4 nov., antes/después de Qwen (C1→C2) | 87,96 → 72,99 GiB | ≈1,93 GiB en ambos | CT2L y Qwen en un proceso; no cambian los totales PSI. Sin contadores de reclaim ni swap I/O por fase. |
| 4 nov., VLM posterior y postflight | 59,23 → 94,33 GiB | 0,42 → 2,35 MiB | La swap ya quedó casi llena después del smoke triple; PSI vuelve a `avg10=0` después de terminar. No hay continuidad de medición hasta hoy. |
| 20 nov., intento 1 (DQ32) | ≈92,35 GiB en preflight | ≈2,68 MiB en la ventana pasiva inmediatamente posterior (DQ33) | Un `pswpin +1` global antes de alcanzar carga; sin OOM ni atribución. DQ33 observó 60 s sin swap I/O ni deltas PSI/reclaim. |
| 20 nov., intento 2 (DQ35) | 92,22–92,23 GiB en preflight; mínimo 68,11 GiB | 2.752 KiB en preflight | Qwen solo; reclaim directo global, sin swap I/O ni OOM. Sin indicador equivalente en el cgroup del worker. |
| 20 nov., intento 3 (DQ38) | 92,22–92,24 GiB en preflight; mínimo 67,55 GiB | 2.760 KiB durante la carga | Qwen solo; PSI/reclaim globales. Sin swap I/O, OOM ni señal equivalente en su cgroup. |
| 21 nov., DQ42 (reposo) | 90,54–90,61 GiB | 2.796 KiB (2,73 MiB) | Sin CUDA compute ni modelos Ollama; 90 s sin deltas de PSI, reclaim, swap I/O u OOM. |

El [informe DQ-PILOT.41](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md) conserva los
comandos: misma imagen de carga, sin límite Docker de RAM/swap explícito en el
smoke de noviembre ni efectivo en DQ38. El histórico usó IPC del host y
montaje de proyecto RW; los intentos E0 usaron contenedor dedicado, IPC privado,
montajes de entrada RO y supervisión externa. DQ38 no tenía procesos compute
ajenos ni modelos Ollama en preflight. El inventario Docker ya incluía los
principales servicios de hoy el día de los intentos. No hay inventarios
históricos de todos los procesos CPU ni medición por cgroup del smoke funcional
para atribuir la diferencia a la aparición de un servicio o cambio específico.

## Decisión y única acción siguiente

**Pedir al propietario `dataai` que revise `session-7754.scope`**, empezando por
confirmar si sus dos procesos detenidos conservan trabajo o estado que aún
necesite. Es un candidato concreto para recuperar margen de swap sin tocar
contenedores, y la acción propuesta aquí es **solo la revisión**, no cerrarlo.
Cualquier cierre posterior requeriría confirmación del propietario sobre impacto
y autorización explícita. La ocupación medida no garantiza cuánto se recuperaría
ni que ello evite el STOP de E0.

La swap casi llena reduce el margen ante un aumento de presión y permite que
una lectura ocasional de páginas antiguas influya en las señales del host. La
ocupación persistente y los procesos detenidos son corregibles, si se confirma
que no se necesitan; **no demuestran** el origen de los pulsos en DQ35/DQ38.
Se mantiene E0 bloqueada: sin cargas, GPU de cómputo, cambios de políticas,
swap/kernel, procesos/contenedores ni cuarto intento.

## Evidencia

- `/tmp/opencode/dq-pilot42-passive-qqv5mwk5/memory-window.jsonl`, SHA-256
  `13cb9b19cd65cb5ac20f72902509bf31e0101c3475716c0f25b4c0d75ec2baa8`.
- `/tmp/opencode/dq-pilot42-inventory-d9em20a_/inventory.json`, SHA-256
  `2f26449d07ecd65e8a7d7f4ee31363775b55c30d79b9c0333f830b817dc98bb6`;
  `details.json`, SHA-256
  `e3228e6b91cb94a1ca087281fcf6a1f9f2938b520d144cf7cc3f720e0cd5ac5b`.
- Histórico: `results/generated/triple-model-coexistence-smoke-v1/`, inventario
  `prt_1a644e5760010jIpI5Fdujna2w`, y artefactos locales de DQ32/33/35/38
  (`runtime-telemetry.json`, `summary.json`, `process-swap-observation.json`,
  `final-preflight.json` y `execution-operator-postflight.json`, según el caso).
