# G1 GB10: diagnóstico y carga con búfer pinned


## Resultado G1 pinned v3 y cierre provisional

La única operación `88a376e7-bd45-4374-a2ef-3ce9fea654be` pasó el
preflight bajo StageLease. La traza confirmó los cuatro SHA-256 con
cero bytes H2D. Después inicializó CUDA y empezó la carga del primer
shard. DQ56 paró por `host_psi_stall_above_isolated_limit`. En el
intervalo de 1,029 s observó 129.565 µs de PSI global tanto `some`
como `full`, contadores que se solapan. PSI local, reclaim directo,
swap y OOM quedaron sin deltas en ese intervalo. El pulso ocurrió
durante la carga con la verificación SHA ya terminada. Por tanto,
intercalar el SHA con pesos residentes no es una condición necesaria
para reproducir un STOP. El origen del PSI queda indeterminado.

En la marca de la muestra STOP, el último evento del worker era
`stage_before` del tensor 54. Antes de la señal de terminación
alcanzó 58 parámetros asignados y 454 bloques sincronizados, por
**3.391.211.520 B**. La última confirmación fue el tensor 58
`model.layers.4.self_attn.q_proj.bias`, 7.168 B. El último
evento fue el inicio de staging del bloque `[0, 8.388.608)` del
tensor 59 `model.layers.4.self_attn.q_proj.weight`, 14,20 ms
después de la marca STOP. Cada H2D iniciada tuvo confirmación.
El bloque 59 quedó antes del marcador de inicio H2D.

| Métrica | Observación |
|---|---:|
| SHA por shard, en orden | 2,154 / 2,163 / 2,138 / 0,732 s |
| Fase previa completa | 7,188 s |
| Preparación CUDA e imports | 2,932 s |
| H2D sincronizadas, suma parcial | 0,212 s |
| Primer mapeo a última confirmación | 0,941 s |
| Primera muestra a STOP | 11,435 s |
| Aprobación a terminal inicial | 29,531 s |
| CUDA pico asignado / reservado observado | 3,19 / 3,21 GiB |
| RSS máximo observado, 28 muestras | 4,09 GiB |
| Cgroup `memory.current` máximo muestreado | 0,61 GiB |
| RAM disponible mínima | 87,32 GiB |

DQ56 registró 12 OK y un STOP. El worker salió por SIGTERM.
El postflight inicial observó PSI avg10 de 1,08 % y retuvo el
permiso. La reconciliación con PSI avg10 de 0,03 % acreditó la
retirada del cgroup y liberó StageLease. El terminal inicial
se conserva tal como se emitió. La carga completa, RoPE y el
contador CUDA final quedaron sin medir. Cero forwards, generaciones
y reintentos.

[Resumen y huellas](../.runtime/dq-gb10-g1-pinned-v3/summary.json) ·
[Traza H2D y SHA](../.runtime/dq-gb10-g1-pinned-v3/dq56-control/transfer.jsonl) ·
[Monitor DQ56](../.runtime/dq-gb10-g1-pinned-v3/dq56-control/monitor.jsonl) ·
[Terminal](../.runtime/dq-gb10-g1-pinned-v3/inbox/terminals/88a376e7-bd45-4374-a2ef-3ce9fea654be.json) ·
[Recibo de liberación](../.runtime/stagelease/95d4405b8c043b2803d96f447b98546de467dc8e14f410170df78cff34cb4600.release.json) ·
[Worker sellado](../.runtime/dq-gb10-g1-pinned-v3/source-at-launch/dq_gb10_g1_worker.py)

Se cierra provisionalmente esta familia de loaders GPU. La siguiente
validación propuesta es `FLEX-ES-CONCISE-01` en CPU sobre el panel E1
de cuatro JPEG, con los mismos parámetros del control y solo el
mensaje español ya sellado. Evaluar a ciegas idioma, novedad, orientación
y discriminación antes de ampliar a Top-10 × 1 con presupuesto visual
medido. Comparar después Flexible y Batch para escoger la integración
de frontend. La vía GPU solo se reabre con evidencia nueva para una
solución diferente. [Variante española](../.runtime/dq-gb10-qualification-e1-v1/spanish-prompt.proposal.json)

## G1 pinned v3 con verificación previa

V2 alternaba SHA y carga dentro del bucle de shards. Verificó el
primer shard y copió 4.968.193.024 B. Después verificó el segundo
y alcanzó 9.959.673.856 B. Los 1.727 bloques iniciados quedaron
sincronizados antes de `verify_shard_before` del tercero. Ese marcador
quedó 137,583 µs antes de la muestra STOP y dentro de una ventana
de PSI de 1,032 s. La ventana abarca la transferencia anterior. El
marcador acredita el inicio de fase y deja indeterminada la actividad
que originó la presión. [Resumen v2](../.runtime/dq-gb10-g1-pinned-v2/summary.json) ·
[Traza original](../.runtime/dq-gb10-g1-pinned-v2/dq56-control/transfer.jsonl)

El SHA se calcula con lectura secuencial del descriptor. El búfer
de lectura de `hashlib.file_digest` en el runtime fijado es de
256 KiB reutilizables. La lectura y el readahead pueden ocupar
caché de páginas del sistema. V2 mantenía el destino CUDA de los
shards anteriores residente mientras verificaba el siguiente.
`safe_open` mapeaba el descriptor ya verificado mediante
`/proc/self/fd`. Las vistas se soltaron tras cada tensor. El
mapeado y la lectura desde el búfer pinned pueden materializar
páginas según su residencia, independientemente del SHA. Esta
diferencia de fases es la hipótesis que se aísla. El uso de caché
de páginas puede persistir en v3. [Hash de archivos en Python](https://docs.python.org/3.12/library/hashlib.html#hashlib.file_digest)

V3 abre los cuatro shards con acceso de solo lectura y `O_NOFOLLOW`.
Antes de leer payloads adquiere un read lease Linux en cada
descriptor. Un escritor abierto impide adquirirlo. Un intento
posterior de escritura o truncado inicia la ruptura y el worker
aborta al detectarla. La identidad de cada archivo se verifica
por dispositivo, inode, tamaño, mtime y ctime contra descriptor
y ruta. El mapeo se hace sobre el descriptor ya verificado, con
comprobación antes y después de su uso. El read lease se verifica
también en los hitos por bloque. Los descriptores se cierran tras
cada shard y el cierre por error libera todos los pendientes.
El preflight no toca el contenido de los pesos. [Read leases de Linux](https://man7.org/linux/man-pages/man2/F_SETLEASE.2const.html)

Dentro del mismo intento bajo DQ56 y StageLease, se completan los
cuatro SHA-256 oficiales y la comprobación de cabeceras antes
de inicializar CUDA. Se lee y verifica la configuración sellada
antes de construir el modelo en meta. `all_shards_preverified`
marca el límite en la traza. La segunda fase reutiliza los cuatro
descriptores, transfiere progresivamente BF16 con el búfer pinned
de 8 MiB y sincroniza cada bloque. Verifica 729 tensores, 728
renombrados y reconstruye tres RoPE FP32. Registra y comprueba el
cierre final. El plazo común de 300 s cubre ambas fases. DQ56
permanece activa durante toda la operación. La verificación previa
evita repetir lecturas SHA completas con parámetros residentes,
aunque la lectura mediante mmap y el uso de DRAM unificada
sigan siendo parte de la carga.

### Identidad, preflight y decisión

- UUID `88a376e7-bd45-4374-a2ef-3ce9fea654be`.
- SHA-256 canónico `89edd8c60028ebcffc3cf6b92e72638d2b8fd8758070ae75cd18c672a4f01f0e`.
- `PASS_OFFLINE` y `PASS_NO_CUDA` en aislamiento real, con los cuatro
  read leases adquiridos y liberados. RAM mínima 91,22 GiB, PSI avg10
  0,00 % y cero deltas bloqueantes; sin lectura completa de payload.
- Ocho fixtures del loader y 49 pruebas de supervisión y lease
  superadas. Los fixtures cubren SHA divergente, sustitución,
  escritor abierto, ruptura SIGIO, orden, ausencia de segundo
  SHA, cierre por error, sincronización y contabilidad. La
  comprobación de arquitectura verificó las 729 formas en meta,
  el renombrado fijado y los tres RoPE reconstruidos en CPU.
- Una carga y liberación de hasta 300 s, cero forwards, generaciones
  y reintentos. Requiere autorización con los identificadores y una
  caducidad. El supervisor repetirá el preflight bajo StageLease.

[Plan v3](../.runtime/dq-gb10-g1-pinned-v3/packet/plan.json) ·
[Preflight v3](../.runtime/dq-gb10-g1-pinned-v3/preflight.json) ·
[Fuentes selladas de v2](../.runtime/dq-gb10-g1-pinned-v2/source-at-launch/dq_gb10_g1_worker.py)

V3 es el último intento de esta familia salvo evidencia nueva. Si
falla o el enfoque resulta inviable, priorizar CPU y validar
FLEX-ES-CONCISE-01, comparar Flexible con Batch, medir el panel
multivisual con presupuesto acotado y escoger una configuración
para el frontend. vLLM y SGLang quedan como opciones condicionadas
a demostrar compatibilidad con el checkpoint exacto sin una
investigación desproporcionada.



## Resultado del intento autorizado G1 pinned v2

Una ejecución, UUID `3d06b79a-6b69-412b-8e23-fca78c4c9d56` y plan
`5b071d3353b412cfb835f00c5943bcc8ee87bb2f528d5c1ed2763e17a7106abf`.
El preflight de lanzamiento pasó bajo StageLease. El terminal quedó en
`STOPPED_MEMORY` **11,436 s** después de la primera muestra de supervisión
y **29,559 s** desde la escritura de la aprobación. DQ56 registró 11 OK,
un aviso global aislado de 165 µs `some` y un STOP por
`cgroup_memory_pressure` en la muestra siguiente.

Se confirmaron **590 parámetros**, **1.727 bloques sincronizados** y
**9.959.673.856 B** en los dos primeros shards. El último bloque fue el
tensor 590 `model.layers.9.self_attn.v_proj.weight` del segundo shard,
rango `[0, 3.670.016)` B. Su copia y sincronización duraron 0,664 ms
según la traza. El último evento fue `verify_shard_before` del tercer
shard, **137,583 µs** antes de la muestra STOP. Todas las copias H2D
iniciadas tienen confirmación. El tercer shard no llegó a verificarse.
El intervalo PSI abarca más de un segundo anterior, por lo que la
proximidad de los eventos deja indeterminado el origen de la presión.

| Métrica | Observación |
|---|---:|
| Inicialización CUDA e imports hasta traza lista | 3,162 s |
| SHA del primer y segundo shard | 2,177 s y 2,190 s |
| CUDA asignada / reservada, pico registrado | 9.993.122.304 B / 10.141.827.072 B |
| RSS máximo observado, 22 muestras del PID | 5.850.744 KiB |
| `memory.current` máximo muestreado | 674.103.296 B |
| RAM disponible mínima durante el intento | 86.929.084.416 B |
| PSI local STOP `some` / `full` | +3.554 / +3.554 µs |
| PSI global STOP `some` / `full` | +26.718 / +26.614 µs |
| Reclaim directo global, páginas escaneadas / recuperadas | +1.748 / +1.702 |
| Reclaim directo local, swap u OOM | Sin incrementos registrados |

El worker salió por SIGTERM. El postflight acreditó retirada del cgroup,
PSI avg10 de 0,00 % y liberación de StageLease. La parada precedió a
RoPE y al recibo final del asignador. Cero forwards, generaciones y
reintentos. La [traza correlacionada por bloque](../.runtime/dq-gb10-g1-pinned-v2/blocks-correlated.jsonl)
incluye ventanas DQ56 y RSS cuando hay una muestra reciente. La ventana
de supervisión aporta contexto temporal y sus deltas no se asignan a
un bloque individual.

El staging pinned permitió avanzar más que la operación anterior bajo
las mismas guardas. Dos ejecuciones con condiciones de host distintas
no establecen causalidad ni una carga estable. Repetir este plan tal
cual no queda justificado. Se prioriza la vía CPU comprobada para
continuar DialogueVPR y una calificación independiente del backend GPU
o de la fase de verificación con pesos residentes, si se autoriza.
G2–G4 quedan pendientes de una carga estable.

[Resumen con huellas](../.runtime/dq-gb10-g1-pinned-v2/summary.json) ·
[Traza de transferencia](../.runtime/dq-gb10-g1-pinned-v2/dq56-control/transfer.jsonl) ·
[Monitor DQ56](../.runtime/dq-gb10-g1-pinned-v2/dq56-control/monitor.jsonl) ·
[Terminal](../.runtime/dq-gb10-g1-pinned-v2/inbox/terminals/3d06b79a-6b69-412b-8e23-fca78c4c9d56.json) ·
[Recibo StageLease](../.runtime/stagelease/f5d64479fdf84fb24e9806d3040f5b067fc901e52e6854edabb208b89ef92e38.release.json)


El intento anterior se detuvo durante la copia del primer shard
`model-00001-of-00004.safetensors`. La verificación SHA-256 del shard
había terminado. El log acredita 32 de 729 parámetros y la reconciliación
acredita retirada del cgroup y liberación de StageLease. Se conservaron
las [fuentes selladas del intento](../.runtime/dq-gb10-g1-executable-v1/source-at-launch/dq_gb10_g1_worker.py),
el [terminal original](../.runtime/dq-gb10-g1-executable-v1/inbox/terminals/a9a11a6f-6bdf-4175-976b-872e6037938a.json)
y su [recibo de liberación](../.runtime/stagelease/f1328e80d7bbd23682ad674d22858a757e3b52ec9980ab8279fa450ad33032eb.release.json).

## Qué estaba transfiriéndose

Se reconstruyó el orden exacto del índice y se leyeron las cabeceras
safetensors. La suma confirmada al hito 32 es **2.433.283.072 B**
(2,266 GiB). Completar el ordinal 64 habría elevado la suma a
**3.560.034.304 B** (3,315 GiB), que es el techo de los 32 candidatos
al STOP. La cantidad real dentro de ese intervalo sigue indeterminada.
El rango 33–64 suma **1.126.751.232 B**.

| Bytes BF16 por tensor | Tensores dentro de 33–64 | Bloques por tensor antes, 64 MiB | Bloques por tensor nuevos, 8 MiB |
|---:|---:|---:|---:|
| 1.024 | 6 | 1 | 1 |
| 7.168 | 7 | 1 | 1 |
| 3.670.016 | 6 | 1 | 1 |
| 25.690.112 | 6 | 1 | 4 |
| 135.790.592 | 7 | 3 | 17 |

Un peso MLP de 135.790.592 B recibía una asignación CUDA completa
y luego dos copias de 64 MiB y una cola de 1,5 MiB. El bloqueo podría
haber ocurrido al reservar destino, tocar páginas o esperar una copia.
La tabla por ordinal y el acumulado exacto están en el
[desglose de los 32 tensores](../.runtime/dq-gb10-g1-pinned-v2/historical-transfer-diagnosis.json).

El worker anterior verificaba el shard con lectura secuencial, abría
el descriptor con safetensors mapeado y creaba una vista CPU por tensor.
La lectura de verificación puede calentar la caché de archivos. La primera
lectura útil de una vista puede necesitar materializar páginas o
establecer tablas de páginas. `copy_` con `non_blocking=False` esperaba
la copia desde memoria pageable. Cualquier staging interno o coste
del driver queda sin telemetría. Los pesos se copiaron BF16→BF16 y
se registraron como parámetros sobre el mismo almacenamiento de destino.
Las vistas no copiaban el tensor completo. RoPE FP32 se reconstruye
al final y queda fuera de la fase observada.

CT2L usó `torch.load(mmap=True)`, asignó en CPU con `assign=True` y
movió el módulo FP32 mediante `.to(device)`. El checkpoint era
materialmente menor y la carga de pesos usa un formato distinto.
DQ-Pilot ya usaba meta, una vista mapeada por peso y asignación directa
en destino. El éxito de CT2L acredita esas técnicas en su contexto.
No aísla el coste de page faults, el allocator o el camino de copia
de DQ-Pilot en GB10.

El episodio coincide con la fase de copia. Entre las hipótesis observables
están las esperas al preparar páginas pageable, al obtener almacenamiento
CUDA en DRAM unificada o por actividad global concurrente. La traza
carece de una observación del asignador CUDA, del número exacto de
bloque y del origen del PSI global. La ausencia de PSI local deja abierta
la presión en el resto del host o en memoria compartida fuera de la
contabilidad del cgroup. [Memoria unificada y pageable en CUDA](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/understanding-memory.html)

## Variante seleccionada y guardas

Se conserva PyTorch, BF16, meta, las 729 formas, el renombrado fijado
y la reconstrucción de tres buffers RoPE FP32. Se usa **un único
búfer host pinned reutilizable de 8 MiB**. Cada bloque toca el origen
mapeado durante una copia CPU explícita al búfer. Después se copia
por un stream CUDA dedicado directamente a la región del parámetro
final. Se sincroniza ese stream antes de reutilizar el búfer. La ruta
separa lectura pageable y DMA. Añade una copia CPU acotada y evita
crear un búfer pinned por tensor o almacenar una copia CPU de todos
los pesos. Cada parámetro conserva su asignación completa en CUDA.
Se mantiene abierto un shard a la vez y se sueltan las vistas
después de cada tensor.

El registro JSONL alineado por reloj monotónico escribe shard, ordinal,
clave, rango de bytes y acumulado antes de acceder al tensor,
reservar destino y preparar el bloque. Registra el asignador CUDA
antes y después de cada bloque y confirma los bytes al sincronizar.
Si el worker se corta, se distingue el último bloque confirmado de
la operación activa. Esta variante prueba si un staging explícito
y acotado mejora la estabilidad. El resultado y coste reales se
miden en la operación autorizada. La DRAM compartida no convierte
una vista safetensors CPU en un parámetro CUDA. Un camino zero-copy
necesitaría validar acceso y semántica de PyTorch en este entorno.

La excepción GPU para pulsos aislados se introdujo como tolerancia
operativa conservadora. Admite un solo aviso hasta
`min(2.000 µs, 0,20 % del intervalo)` con sonda reciente y
confirmación limpia. Un segundo pulso, señales locales o evidencia
de swap/OOM siguen las reglas de parada. Para G1 el máximo observado
fue 25.410 µs `some` y 25.378 µs `full` en 1,026 s, aproximadamente
el 2,48 % del intervalo. El replay con la guardia vigente reprodujo
24 muestras OK y el mismo STOP. Los 84,49 GiB disponibles reflejan
margen observado. PSI cuantifica tiempo de espera y se interpreta
por separado de un agotamiento de memoria. La política distingue
la corroboración local de un pulso global y un aviso aislado de uno
repetido. La tolerancia GPU no diferencia carga e inferencia.
No existe calibración suficiente para ampliar el umbral a partir
de este episodio. Se mantienen las guardas y se separan las fases
mediante la nueva traza. [PSI de Linux](https://docs.kernel.org/accounting/psi.html) ·
[Justificación vigente de DQ56](DECISIONS.md#dq56--tratamiento-del-reclaim-global-durante-la-carga-de-q1)

## Backends alternativos

vLLM documenta `Qwen2_5_VLForConditionalGeneration` y NVIDIA muestra
una ruta ARM64/GB10 para Qwen2.5-VL-7B-Instruct cuantizado en NVFP4.
Es evidencia para el modelo base y para la plataforma. DQ-Pilot BF16
requiere comprobar su renombrado de claves, plantilla, rejillas
visuales y cierre bajo las guardas. FP8 o NVFP4 serían artefactos
derivados con validación de calidad propia. AWQ y GPTQ requieren
verificar el formato y los kernels de la compilación GB10, además
de compatibilidad multimodal. SGLang documenta Qwen2.5-VL y DGX Spark.
Su combinación exacta con este checkpoint y con el aislamiento
vigente queda pendiente. Se prioriza el loader actual. Los backends
alternativos quedan en revisión documental. [Modelos vLLM](https://docs.vllm.ai/en/stable/models/supported_models/) ·
[Playbook vLLM para GB10](https://github.com/NVIDIA/dgx-spark-playbooks/blob/main/nvidia/vllm/README.md) ·
[SGLang multimodal](https://github.com/sgl-project/sglang/blob/main/docs/docs/supported-models/multimodal_language_models.mdx) ·
[SGLang en GB10](https://github.com/NVIDIA/dgx-spark-playbooks/blob/main/nvidia/playbook-sglang/README.md)

## Plan y preflight de la operación ejecutada

- UUID `3d06b79a-6b69-412b-8e23-fca78c4c9d56`.
- SHA-256 canónico `5b071d3353b412cfb835f00c5943bcc8ee87bb2f528d5c1ed2763e17a7106abf`.
- 300 segundos. Una carga y liberación, cero forwards, cero generaciones,
  cero reintentos. DQ56 y StageLease vigentes.
- Preflight `PASS_OFFLINE`, worker aislado `PASS_NO_CUDA`, RAM mínima
  90,79 GiB, PSI avg10 0,00 % y sin deltas bloqueantes. Cinco fixtures
  del loader y 49 pruebas de guardas, supervisión y lease conformes.
  La sincronización CUDA y la memoria pinned se comprobaron con un doble
  offline. La prueba real sigue pendiente.

[Plan ejecutable](../.runtime/dq-gb10-g1-pinned-v2/packet/plan.json) ·
[Recibo de preflight](../.runtime/dq-gb10-g1-pinned-v2/preflight.json)

Se requiere autorización que identifique UUID, SHA-256 y caducidad.
El supervisor repite el preflight al reclamar StageLease. Si se detiene,
la traza permitirá localizar el primer bloque incompleto y la etapa.
G2–G4 siguen condicionadas a una carga estable.
