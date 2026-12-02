# DQ-PILOT.50 — Presión transitoria de memoria y decisión sobre Qwen E0

**Decisión: A. Mantener el worker y la política B y no iniciar otra carga.**
Los STOP coinciden con recuperación de caché de archivos y con esperas
globales reales. La captura histórica termina tras la intervención del
supervisor: no demuestra que continuar hubiera sido inocuo ni que el host
estuviera a punto de quedar inestable. No hay una modificación con beneficio
demostrado que justifique otro intento. Gate B real sigue `BLOCKED`.

## Hipótesis y método

Hipótesis contrastada: si el reclaim de archivo cerca de los watermarks
aparece de forma natural sin Qwen, se puede comprobar si va acompañado de
un PSI del orden observado y si remite sin intervención. No se fuerza una
caída de memoria libre ni se extiende la captura para esperar un pulso.

Se usó el [observador de solo lectura](../scripts/observe_dq_pilot50_memory.py)
durante 180 s, unas tres veces la duración de cada intento anterior. Se leyó
host y zonas cada 0,5 s para aproximar la cadencia histórica (~0,55 s), y cgroup
v2 cada 1 s para reducir el coste del barrido. Los deltas de contadores
acumulados conservan la señal entre muestras; el orden dentro de cada
intervalo no se puede resolver. Se registró UTC y monotónico, con marcas
separadas para `zoneinfo` y para cada cgroup. Las lecturas no son atómicas.
Se comparan solo pares sucesivos del mismo scope/identidad y no se suman
cgroups ancestros y descendientes. Las zonas sin páginas gestionadas no
entran en la comparación de watermarks.

Criterio de interpretación: recuperar páginas de
archivo sin PSI apreciable apoyaría reclaim de fondo sin espera detectada;
un pulso comparable sin Qwen y con recuperación espontánea mostraría que
puede ocurrir durante otra actividad, sin probar que esa sea la causa de
los STOP. PSI persistente, reclaim directo repetido o intercambio/OOM serían
señales de mayor riesgo. Si no se alcanza un estado de memoria comparable,
la ausencia de PSI solo caracteriza el estado realmente observado.

## Resultado de la observación pasiva

El 22 de noviembre de 2026 se observó el host de **18:23:08.246678 a
18:26:08.246743 UTC**, monotónico `7645130950413621` → `7645310950487435` ns.
Se obtuvieron 361 muestras de host y zonas (intervalo máximo 0,501 s) y
181 barridos de 201 cgroups (máximo 1,001 s entre comienzos de barrido).
El inicio de lectura de zonas quedó a como máximo 0,497 ms de la marca
de host; el barrido de cgroups completo tardó como máximo 25,14 ms. El
observador consumió 4,66 s de CPU, sin cargas artificiales, consultas a GPU
ni cambios del sistema. No se observaron los cgroups históricos de Qwen.
La raíz cgroup v2 no expone `memory.current`; el PSI global se leyó en
`/proc/pressure/memory`. No hubo otros fallos de lectura.

| Señal | DQ49: control de 120 s | DQ50: control dirigido de 180 s |
|---|---:|---:|
| `MemFree` (GiB) | 24,049–24,134 | 23,989–24,105 |
| `MemAvailable` (GiB) | 91,258–91,345 | 91,216–91,337 |
| `Cached` (GiB) | 61,988–62,006 | 62,007–62,026 |
| `Active(file)` / `Inactive(file)` (GiB) | 38,185 / 26,215–26,234 | 38,185 / 26,235–26,254 |
| PSI global `some/full`: Δ total y máximo reciente | 0/0 µs y 0/0 % | 0/0 µs y 0/0 % |
| Reclaim global directo/`kswapd`; cgroups | Sin Δ | Sin Δ |
| Compacción (`compact_*`) y `allocstall_*` globales | Compacción no registrada | Sin Δ en todos los contadores leídos |
| `SwapFree`; swap-in/out y OOM | 2,762 MiB; sin Δ | 2,762 MiB; sin Δ |

En DQ50 tampoco cambiaron PSI, reclaim, intercambio ni OOM en los cgroups
observados. Un `pgmajfault` de un cgroup se reflejó también en sus dos
ancestros; no se sumó y no acredita intercambio (`pswpin` sin delta).

| Zona con memoria gestionada | Páginas libres, mínimo–máximo | Watermarks `min/low/high`, páginas | `boost` |
|---|---:|---:|---:|
| Nodo 0 `DMA` | 125 520–125 520 | 56 / 214 / 372 | 0 |
| Nodo 0 `Normal` | 6 163 070–6 193 531 | 11 231 / 42 932 / 74 633 | 0 |

La zona `Normal` estuvo muy por encima de su `high` nominal. `DMA` también
estuvo por encima del valor bruto, pero eso no acredita elegibilidad para
otra zona: la captura incluye `protection` y páginas CMA. `DMA32`,
`Movable` y `Device` no tenían páginas gestionadas. **No hubo un episodio
comparable** a los STOP: ni cayó `MemFree` al nivel histórico ni se observó
reclaim. El control caracteriza el estado sin carga del proyecto, no el
comportamiento cuando la memoria libre se acerca a la de los STOP.

## DQ38 y DQ48: comportamiento observado durante el STOP

Fuentes: [DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md),
[DQ48](DQ_PILOT48_QWEN_E0_RESULT.md) y
[alineación DQ49](DQ_PILOT49_PASSIVE_MEMORY_COMPARISON.md).
«Antes» es la última muestra previa al pulso dominante, no el preflight.

| Métrica | DQ38 | DQ48 |
|---|---:|---:|
| Antes → STOP (UTC, fechas 20/22 nov.) | 18:17:46.729540 → 18:17:47.273588 | 18:14:36.775895 → 18:14:37.336373 |
| `MemFree`: inicio → antes → STOP → postflight (GiB) | 24,777 → 0,976 → 1,692 → 25,508 | 23,297 → 0,952 → 1,279 → 24,039 |
| `MemAvailable`: inicio → antes → STOP → postflight (GiB) | 92,190 → 67,554 → 68,410 → 91,355 | 90,363 → 68,028 → 68,002 → 91,238 |
| `Cached`: antes → STOP → postflight (GiB) | 62,441 → 61,728 → 61,687 | 62,720 → 62,371 → 61,982 |
| `Active(file)`: antes → STOP → postflight (GiB) | 36,445 → 36,444 → 36,444 | 37,103 → 37,300 → 38,184 |
| `Inactive(file)`: antes → STOP → postflight (GiB) | 28,202 → 27,489 → 27,489 | 28,002 → 27,453 → 26,210 |
| Global `kswapd`, escaneadas/recuperadas en el pulso | 187 003/187 003 | 94 842/92 510 |
| Global directo, escaneadas/recuperadas en el pulso | 67/67 | 32/32 |
| Global archivo, escaneadas/recuperadas en el pulso; anónimas escaneadas | 187 070/187 070 (~731 MiB recuperados); 0 | 94 874/92 542 (~361 MiB recuperados); 0 |
| PSI reciente global `some/full` | 0,574792/0,574752 % (9,893 s) | 1,018599/1,017411 % (9,931 s) |
| Cgroup Qwen en el pulso | PSI y reclaim sin delta; `memory.current` +84 MiB | PSI y reclaim directo sin delta; `kswapd` +62/+62 páginas; `memory.current` +101 MiB |
| Compacción y asignaciones | Sin `compact_stall`/`compact_fail` en el pulso; +4 despertares del daemon, +1 `allocstall_normal` | Sin `compact_stall`/`compact_fail` en el pulso; +1 `allocstall_movable`. ~5 s antes: +4 `compact_stall`, +4 `compact_fail`, +2 `allocstall_movable` |
| Swap I/O / OOM global | Sin delta | Sin delta |
| Páginas libres por zona y watermarks al STOP | No registrados | No registrados |

La caída neta de `Cached`, el descenso de `Inactive(file)` y el reclaim
de archivo son compatibles con expulsión de caché. Los tamaños LRU son
medidas netas, no flujos: en DQ48 también aumentó `Active(file)`. No se
atribuye la caché a un archivo o proceso específico. El pulso dominante
de `full` acumuló unos 57/101 ms, respectivamente, en un único intervalo
de muestreo; eso es espera medida, no solo actividad asíncrona de `kswapd`.
La compacción directa registrada antes del STOP de DQ48 no se repitió en
el pulso dominante de ninguno. `compact_fail` no implica por sí solo que
fallara la asignación final. La memoria se recuperó en el primer
postflight (unos 3,56/3,15 s tras el STOP), no en una continuación observada
de la carga. Aún se contabilizó algo de PSI entre las dos lecturas; en DQ48
se recuperaron además 94 087 páginas vía `kswapd`. No se infiere en qué
momento exacto del intervalo ocurrió, ni que la liberación interna de Torch
quedara verificada. No hay evidencia de OOM o presión sostenida, ni una
medición de impacto sobre la latencia de otros servicios durante el pulso.

## Qué aporta GB10 y qué no puede probarse

- [NVIDIA, guía DGX Spark](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html#guidance-for-reporting-memory-resources-with-unified-memory-architecture): CPU y GPU comparten DRAM; `cudaMemGetInfo()` y
  las cifras Linux no son dos reservas físicas independientes. `MemFree`
  refleja memoria libre, mientras [`MemAvailable`](https://docs.kernel.org/filesystems/proc.html#meminfo) estima memoria disponible
  teniendo en cuenta cachés recuperables y reservas. Ninguna cifra por sí sola
  acredita margen para una asignación CUDA concreta. Mucho `MemAvailable`
  puede coexistir con esperas de asignación y escaso margen de swap.
- El [worker](../scripts/run_dq_pilot32_qwen_e0_worker.py) usa
  `from_pretrained(..., torch_dtype='auto', device_map='cuda')`. La
  [revisión del código y dependencias exactas](DQ_PILOT40_QWEN_E0_LOAD_REVIEW.md)
  documenta vistas de `safetensors` respaldadas por archivo, materialización
  de tensores y destino CUDA, además de una reserva previa del allocator.
  DRAM compartida no implica copia cero ni acredita llamadas a
  `cudaMallocManaged`; no se suma RSS, `memory.current` y CUDA para estimar
  un pico físico. El worker registra el pico Torch solo si llega a generar;
  no lo informó en estos intentos. Tampoco hay medida del staging CUDA ni
  atribución de la caída global de ~22–23 GiB de `MemFree`.
- [Linux, memoria física y watermarks](https://docs.kernel.org/mm/physical_memory.html#zone-structure): por debajo de `low` se puede activar `kswapd`; el reclaim
  directo y la compacción dependen de las restricciones de la asignación y
  de las zonas elegibles. `pages_free` frente a `min/low/high` es orientativo:
  no recoge por sí solo orden, fragmentación ni reservas. En particular, no
  se extrapolan los watermarks actuales a DQ38 o DQ48.
- [Linux, PSI](https://docs.kernel.org/accounting/psi.html#pressure-interface):
  `some` cuenta tiempo con alguna tarea esperando; `full`, tiempo con todas
  las no ociosas del ámbito esperando. El PSI global cuantifica esperas, no
  identifica la asignación iniciadora. El cgroup del worker puede mostrar
  PSI cero mientras el host recupera páginas; que en DQ48 se recuperasen 62
  páginas cargadas al cgroup no atribuye el episodio al contenedor. El papel
  de las asignaciones CUDA, de tareas ajenas y de las zonas exactas sigue
  abierto. Ausencia de OOM no equivale a ausencia de riesgo.

## Alternativas

| Opción | Beneficio y evidencia | Riesgo y coste | Información que aportaría |
|---|---|---|---|
| **A. Mantener y posponer** | Conserva la configuración y las guardas; las trazas no identifican un cambio eficaz. | Coste inmediato bajo; E0 sigue bloqueada. | Nada nuevo por sí sola; fija una condición explícita para reabrir. |
| B. Prueba instrumentada con B intacta | Puede separar fases del cargador de las señales del host que faltan. Ya hay señales coincidentes, no una causa identificada. | Medio: instrumentación, revisión y autorización; puede terminar en el mismo STOP; medir puede perturbar los tiempos. | Cronología de reservas CUDA/Torch, transferencias, zonas y reclaim/cgroups antes del STOP. No demuestra por sí sola que continuar sea seguro. |
| C. Investigar otro mecanismo de carga | La variante secuencial DQ40 redujo el solapamiento en CPU, no la presión medida en GB10; no cambia pesos ni reserva previa. | Medio/alto: verificación del runtime y de resultados, posible mayor latencia/timeout. | Si se acredita primero una reducción relevante en el camino del pulso, permitiría aislar si importaban los temporales simultáneos. Hoy no justifica un experimento GPU. |
| D. Ejecutar por etapas | Evita solapar modelos en el pipeline futuro. DQ38 y DQ48 ya se detuvieron con Qwen como único worker del pipeline. | Medio/alto: orquestación, comprobaciones de liberación y latencia de recargas. | Presupuesto por etapa y coste de residencia; no explica ni desbloquea este E0 aislado. |

## Condición para reconsiderar E0

**No programar otra carga ni otra auditoría general.** Reabrir solo si aparece
evidencia independiente de un factor corregible y material: por ejemplo, una
traza de actividad normal que relacione el mismo patrón a una carga de fondo
identificada y evitable por coordinación con su propietario, o una medición
relevante de que un cambio acotado reduce el pico aguas arriba del pulso. Una
ventana tranquila o una prueba de equivalencia funcional en CPU no bastan.

Si se alcanzara esa condición, lo distinto respecto de DQ48 sería **un solo
factor respaldado por evidencia** y medición alineada de zonas y reclaim
por cgroup, con marcas de fase del worker y memoria Torch/CUDA si es viable,
sin sincronizaciones adicionales ni cambios del allocator. Se mantendrían
el modelo congelado, la política B, timeout de 360 s, pre/postflight,
criterios STOP y una sola ejecución sin CT2L ni DialogueVPR. Primero haría
falta autorización explícita para preparar y verificar el paquete nuevo en
CPU; después, autorización independiente para una única ejecución GPU,
ligada a paquete, sesión, operación, hashes, factor evaluado y caducidad.
No se prepara el paquete ni se solicita autorización de GPU ahora.

## Artefactos y comprobaciones

Captura privada no versionada en `/tmp/opencode/dq-pilot50-memory.jbmQdd/`:

| Archivo | SHA-256 |
|---|---|
| `passive.jsonl` | `f62f5a49850d957452787e855ca2b23688b22675108dd48452ba3ddbc3a4210e` |
| `passive-summary.txt` | `1ff5ff454e27f254a4237abb768e349e58797950b2ea2d8843d725b84df7e83d` |

Kernel observado `6.17.0-1031-nvidia`, páginas de 4096 B. Se verificaron
secuencia y monotonicidad, cobertura por cgroup y continuidad de contadores.
Pasaron 25 tests CPU de telemetría y cuatro comprobaciones del parser de
`zoneinfo`. SHA-256 de [política B](../scripts/dq_pilot37_memory_policy.py)
sin cambios: `df616dc79d3ddc2e77678d895902518cd0a3dfb68341739e4ef741624463b145`.
