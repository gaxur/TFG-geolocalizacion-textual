# Registro de experimentos

Conservar por separado el protocolo oficial de Nueva York, cuya galería de 100
vecinos se obtiene usando las coordenadas reales de cada consulta, y cualquier
evaluación sobre una galería que no utilice el ground truth para seleccionar
candidatos. Sus métricas no son directamente comparables si cambia la galería.

## Plantilla

Cada ejecución futura debe registrar objetivo, fecha, commits, hardware,
entorno, dataset, checkpoint y hash, configuración, comando, resultados,
métricas, tiempo, memoria, problemas y cambios realizados. Solo se sustituirán
valores pendientes por observaciones reales.

## 2026-12-02 — Replay offline de MemoryGuard

Se cotejó el puerto DQ56 instalado con el árbol nativo archivado. Se
inventariaron 98 trazas DQ56 únicas, 66 controles de contenedor y
cinco del monitor residente. El replay comparable contiene 87 trazas
y 6.315 muestras. La referencia reprodujo 25 vetos y nueve avisos.
La candidata produjo 24 vetos y diez avisos. El único cambio fue Q2
CPU, el caso de diseño. Se conservó la misma muestra de veto en
Qwen E0 y los otros 23 casos retrospectivos con STOP. Se reprodujeron
14 de 18 conjuntos de disparadores de contenedor con la revisión
actual de esa guarda. Cero inferencias, descargas o cambios
operativos. [Auditoría, política y pruebas offline](MEMORYGUARD_GB10_AUDIT.md).

## 2026-12-02 — Qwen E0 ordinario sintético en GB10

- Alcance `e0fbf3bf49e6f2bc3a82118ed6d2cf160d7bab0656b514a7c8fd6272a138a1fa`.
  Operación `7b357ebf-9ebe-4984-af70-85ac48009f0f`. Qwen3-8B original,
  entorno independiente, GB10 BF16 SDPA, 456 tokens de entrada, 256 de
  presupuesto de salida, watchdog 240 s y cgroup de 32 GiB.
- Preflight vivo conforme. MemoryGuard vetó durante prefill con PSI
  del host de 0,36 %. Quedaron el terminal `STOPPED_MEMORY`, la
  reconciliación y el recibo de liberación. La pared inicial fue
  30,359 s. La autorización del lanzamiento singular quedó consumida.
- El expediente corresponde a validación funcional sintética. La
  salida y la comparación semántica quedaron sin observación.
  [Terminal, evidencia y métricas](VALIDACION_FUNCIONAL_ORDINARIA.md#qwen-textual-e0-del-2-de-diciembre-de-2026).

## 2026-11-24 — Recuperación administrativa literal de Q2

- [Registro de recuperación](DQ_Q2_PSI_RECOVERY.md#recuperación-literal-aplicada-y-publicada):
  excepción idempotente, no reemisión ni nueva aceptación del resultado del
  modelo. Los 96 archivos de intentos y recibos comprobados no cambiaron.
- Implementación local en el worktree `feature/integrated-app`, base `3d409f7`.
  13 pruebas dirigidas Python y 6 frontend aprobadas; FastAPI y Firefox
  verificaron publicación literal y revisión perceptual pendiente. No se envió
  una revisión ni una respuesta en la sesión real.
- Cero inferencias nuevas, sin Q1/Q2 repetidas, cambios en DQ56, E2, GT, acceso a
  H38–H61 ni VLM. No es una medición de eficacia geográfica.

## 2026-11-24 — Q2 reemitida: generación completa y rechazo de formato

- Sesión `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`, operación
  `12c0bd04-9eb7-41b8-8b87-73b0b674d955`, plan SHA-256
  `ddabf532207e231d0b511cd0699bfaa9cf0f718ce4bfcde54b1510c001c432f2`.
  Preflight vivo conforme; una carga de 729/729 tensores y una generación
  oficial en CPU BF16/SDPA. Termina en EOS, 455 tokens y 503,396 s de
  generación. Worker 515,146 s; supervisor hasta decisión 532,401 s.
  Tiempo aislado de carga no persistido.
- La guarda `atlas-dq56-cpu-micro-psi-v1` toleró cinco intervalos globales
  de 1 µs cada uno; máximo acumulado de 2 µs en 10 s (presupuesto 100 µs).
  No hubo STOP de memoria ni timeout. En 486 muestras: PSI `avg10` 0,00 %
  global/local, PSI local acumulado sin cambios, sin swap I/O, reclaim
  directo ni OOM. Cgroup 2,56 GiB de 32 GiB, RSS agregado 17,44 GiB,
  `MemAvailable` mínimo 78,56 GiB.
- Resultado `FAILED` por `PUBLIC_OUTPUT_INVALID` / `question:not_single_complete`:
  el bloque `<question>` contenía dos signos de cierre `?` y terminaba
  en `?`; el contrato oficial exige un único signo final. No se extrajo,
  editó, tradujo ni publicó una pregunta. SHA-256 de la salida **privada**,
  no de una Q2: `32b3dfb0fbcdb12f7da39482a5e0ddd820fa6df350ca56d13d42216ef22e30c8`.
- Worker cerrado con salida 1, cgroup retirado, StageLease libre. Recibo
  SHA-256 `156552c7861814e4d53d370e601258b70d83570e6ccc2d6ca1c986869680e9c4`.
  Evidencia en el paquete privado reemitido: `execution/failure.json`,
  `execution/host-decision.json`, recibos, journal y `dq56-control/`.
  FastAPI y el proxy MapLibre reflejan `FAILED` / `DQ_E1` sin pregunta.
  Se conservó el progreso anterior; sin reintento, E2, Q3, GT ni VLM.

## 2026-11-24 — Q2 oficial en CPU: STOP durante la generación

- Un lanzamiento autorizado: `eae2a510-9e87-4839-a61a-8df0330c744d`, plan
  `59aea6fce3a6e028fb7544b6f21a294c38576c864825aa0324c2323cecca9330`.
  Preflight vivo conforme, cuatro shards verificados y 729/729 tensores cargados
  en CPU BF16/SDPA. El journal acredita el inicio de generación, no su fin.
  Sin texto ni hash de salida, reintentos, fallback o uso de GT.
- DQ56 v4 registró un aviso y, 60,72 s después, un STOP
  `host_psi_stall_repeated`: cada pulso global fue +1 µs en `some` y +1 µs en
  `full`, sin sumarlos. PSI `avg10` global/local máximo 0,00 %, sin PSI local
  acumulado, swap I/O, reclaim directo u OOM. Swap local 0 B. En 191 muestras,
  RSS agregado máximo 17,45 GiB, `memory.current` máximo 2,58 GiB de 32 GiB y
  `MemAvailable` mínimo 88,15 GiB. No se atribuye el PSI a un proceso concreto.
- Worker activo 200,98 s; unos 190,13 s en generación hasta el STOP. No hay
  tiempo de carga aislado ni de generación completa. Primer cierre del
  supervisor en unos 217,94 s desde el inicio registrado del intento;
  StageLease quedó retenido hasta reconciliar el cgroup vacío. Retirada y
  liberación verificadas a las 08:08:26 UTC, sin modificar la configuración
  global ni la swap.
- Paquete privado `.runtime/dq-integrated-e0/dialoguevpr-q2-eae2a510-9e87-4839-a61a-8df0330c744d/`:
  trazas `dq56-control/`, journal, decisión y `recovery-release.json`. Recibo
  StageLease SHA-256 `88a9fa6ae3e572de3e02a45ca2ca573eda7f8b926cf0acc161355dacc82cfc77`.
  FastAPI consumió el STOP (`FAILED` / `DQ_E1`); Q1 y rankings E0/E1 intactos.
  El proxy de MapLibre refleja ese estado. No se inició E2 ni Q3.

## 2026-11-23 — Cierre retrospectivo del bloqueo de DQ-Pilot en GB10

- [Tres rutas y cinco trazas](DQ_Q1_GB10_TECHNICAL_CLOSURE.md): PSI global
  con reclaim directo en ambas cargas directas; otras guardas globales
  en CPU→CUDA. Sin atribución a una asignación o proceso concreto ni
  corrección de bajo riesgo respaldada. Q1 no evaluable; no se ejecutó el
  modelo ni se modificaron guardas.

## 2026-11-23 — Q1 directa H27: STOP en 206/729 tensores

- Una ejecución real, autorización consumida. `host_psi_with_global_direct_reclaim`
  a 76,14 s: +117.494/+117.222 µs globales y reclaim directo (32 páginas
  escaneadas y 32 recuperadas). `MemAvailable` mínimo 64,41 GiB, cgroup
  máximo muestreado 9,98 GiB. No hubo Q1.
- El postflight inicial retuvo StageLease (PSI `avg10` 0,90 %); la
  reconciliación acreditó el cierre y liberó StageLease. FastAPI consumió
  el fallo conservando E0, ranking y panel. [Evidencia](DQ_Q1_DIAGNOSTIC.md#resultado-de-la-única-q1-con-carga-directa-h27).
  Sin reintento, nueva operación ni cambio de guardas.

## 2026-11-23 — Q1 con carga directa H27 sellada sin inferencia

- Operación `5a83a914-bfdb-434d-8f91-630f5c3962de`: `h27_direct_cuda`
  ligado al plan. Runtime idéntico a H27 y mismas entradas E0. Nueve
  pruebas CPU, cuatro shards y 729 cabeceras BF16 verificados; test del
  worker real con `--validate-only`, sin modelo ni generación.
- Preflight GB10 conforme: 90,30 GiB disponibles y PSI `avg10` 0,00 %.
  StageLease libre. [Plan, hashes y riesgos](DQ_Q1_DIAGNOSTIC.md#carga-directa-h27-sellada-para-q1--sin-autorización-de-ejecución).
  Sin autorización de ejecución ni inferencia.

## 2026-11-23 — Ejecución diagnóstica Q1: STOP por un segundo pulso PSI

- Una ejecución real autorizada de `81d263b4-0256-4c32-a2eb-11075271fd01`.
  Verificados los 729 pesos BF16 en CPU. El segundo pulso global causó
  `host_psi_stall_repeated` durante la transferencia a los 102,86 s desde
  la primera muestra; no hubo Q1. Mínimo disponible 71,14 GiB, máximo
  muestreado del cgroup 5,14 GiB, PSI `avg10` 0,00 % global/local.
- StageLease libre con postflight acreditado; FastAPI aplicó el fallo sin
  perder ranking ni panel. [Métricas, causa y trazas](DQ_Q1_DIAGNOSTIC.md#resultado-de-la-única-ejecución-autorizada-23-de-noviembre-de-2026).
  Sin reintentos ni cambios de guardas.
- Relectura de la misma traza: solo dos pulsos globales separados por
  84,28 s. No hay evidencia por asignación CUDA ni traza equivalente en H27.
  [Plan de carga directa](DQ_Q1_DIAGNOSTIC.md#lectura-focalizada-y-alternativa-propuesta),
  sin cambios de código ni nueva ejecución.

## 2026-11-23 — Diagnóstico Q1 sellado sin inferencia

- Se recuperó el supervisor histórico H27 y se preparó una [ruta diagnóstica
  separada](DQ_Q1_DIAGNOSTIC.md) en `feature/integrated-app`, sin cambiar
  DQ56 v4, StageLease, checkpoint, precisión ni generación. Se reemitió
  `81d263b4-0256-4c32-a2eb-11075271fd01` desde el cierre acreditado, con el
  mismo E0, ranking CT2L y panel.
- 22 pruebas CPU dirigidas y preflight GB10 conformes. En reposo:
  `MemAvailable` mínimo 90,75 GiB, PSI `avg10` 0,00 %, sin deltas bloqueantes
  ni procesos CUDA. El límite de 32 GiB se verificó en un cgroup CPU
  efímero. StageLease libre. Sin aprobación de ejecución, inferencia ni Q1.

## 2026-11-23 — DQ56 v4: STOP por swap durante la transferencia

- El STOP de v3 durante CPU→CUDA se disparó en un intervalo de 1,034 s:
  +1.055/+1.052 µs globales (máximo ~0,102 % del intervalo), sobre el límite
  de 100 µs. No hubo corroboración local ni deltas críticos. El postflight
  mostró estabilidad tras el cierre, no prueba de estabilidad con el worker
  activo. V4 reutiliza el aviso único con tope 2.000 µs y 0,20 % del intervalo
  de hasta 3 s. La muestra siguiente debe confirmar estabilidad en ≤3 s.
  **46 pruebas CPU dirigidas** incluyeron repetición, señal local, reclaim,
  swap, OOM y liberación. Replay de las tres trazas: el pulso de transferencia
  vira a aviso; los dos STOP anteriores de mayor magnitud se mantienen.
- Una ejecución autorizada `ef177d66-0e90-4ade-a31c-133d5423205c`, plan
  SHA-256 `f9e595f761562027dfa0026b8ef6fff37bdabbc45e451304c79634bfe52a2d2e`;
  solo cambió el código de `host_adapter` entre los ejecutables sellados
  (`deb21016153a60717d1d628f0223ae037a69cdbe2631f9d6dfc5805c80ecb6d1`).
  Preflight: 90,84 GiB de `MemAvailable`, PSI `avg10` 0,00 %. 729/729 pesos
  mapeados en CPU en menos de 1 s de barra, verificados antes de transferir.
- La transferencia no terminó. DQ56 detuvo a los 19,62 s desde la primera
  muestra (21 muestras), sin aviso previo. `host_swap_or_oom` por **+1 página
  de `pswpout` global**, no por OOM. En la misma ventana de 1,028 s, PSI
  global +2.933/+2.911 µs, también por encima del límite del aviso. Sin
  deltas de reclaim ni presión local. Mínimo de `MemAvailable` 86,52 GiB,
  máximo muestreado del cgroup 1,76 GiB y PSI `avg10` global/local 0,00 %.
  No hubo generación ni se puede atribuir el pulso o swap al worker.
- Postflight original conforme para liberar: 90,82 GiB disponibles, PSI
  `avg10` 0,00 %, worker terminado, cgroup retirado, cero procesos CUDA y
  StageLease libre. FastAPI admitió el STOP; sin pregunta, sin reintento y
  con E0, ranking y panel intactos. Evidencia privada en
  `.runtime/dq-integrated-e0/dialoguevpr-q1-ef177d66-0e90-4ade-a31c-133d5423205c/`;
  SHA-256 de `monitor.jsonl`:
  `c204eacd3c9bc68f47b068bf678d8fc1b048a6fd897b0e88f9fb2416ae82ea14`.

## 2026-11-23 — Q1 de CPU a CUDA: carga CPU completa, STOP en transferencia

- [Comparación H27 y variantes](DQ56_Q1_SEQUENTIAL_LOAD.md#h27-frente-a-la-ruta-de-q1-y-prueba-de-cpu-a-cuda).
  Implementación en el worktree `feature/integrated-app`: carga secuencial CPU
  BF16 con verificación de los mapeos safetensors y transferencia bloqueante
  a `cuda:0`. 44 pruebas CPU de loader y reemisión pasaron. La fixture confirmó
  pesos y configuración idénticos, restauración del entorno y rechazo de pesos
  no mapeados antes de transferir. El modelo `meta` y las cabeceras oficiales
  coincidieron en nombres tras renombrado oficial, formas y dtype de los 729
  tensores sin leer sus datos.
- Una sola ejecución DQ56 v3 autorizada por el propietario. E0, ranking y
  panel inalterados. Operación `a23e1f54-1524-4267-bc00-a6930923ec7e`, plan
  `3f62297d4536e859995d2e621b75541fac5846b95358c15b5ff8db5e48010281`, worker
  `9f428eb0eaa76516a7db88147f23d5b736c742c26aa0e4c2338cc36b1cbd772e`, runtime
  `4472b1d4de1548354c736ace020a676f4a9bfedc341afd46148c3091df413713`.
  Preflight conforme: 90,70 GiB de `MemAvailable` mínimo, PSI `avg10` 0,00 %.
- El cargador reportó 729/729 en CPU en menos de 1 s de barra; los 729 pesos
  pasaron la verificación de mapeo. `STOPPED_MEMORY` **en la transferencia**
  (no completada), a 18,61 s desde la primera muestra de DQ56, no desde el
  comienzo de la transferencia. No hubo salida de generación. Motivo:
  `host_psi_stall_above_isolated_limit`, con +1.055 µs `some` / +1.052 µs
  `full` globales, sin deltas locales, reclaim, swap ni OOM en el STOP.
  `MemAvailable` mínimo 86,44 GiB, máximo muestreado de cgroup 1,72 GiB y
  PSI `avg10` global/local 0,00 %. No son picos de una carga completa.
- Postflight original conforme para la liberación: 90,75 GiB disponibles,
  PSI `avg10` 0,00 %, worker terminado, cgroup retirado, cero procesos CUDA,
  StageLease libre con recibo. FastAPI admitió el STOP, sin pregunta y con
  ranking disponible. Sin reintentos ni reconciliación adicional. Evidencia
  privada en `.runtime/dq-integrated-e0/dialoguevpr-q1-a23e1f54-1524-4267-bc00-a6930923ec7e/`;
  `monitor.jsonl` SHA-256 `8fb2ac40b68b4167f4cf30118483fa754f2b9f63d7b9a791285097a14c880f1f`.

## 2026-11-23 — Auditoría del warmup de DQ-Pilot, sin lanzamiento

- Transformers 5.9.0, PyTorch 2.11.0 y safetensors 0.7.0 en el intérprete
  sellado. La llamada interna al warmup existe con el mapa CUDA de DQ-Pilot,
  pero no hay opción soportada que la desactive conservando ese mapa.
  [Código auditado, pruebas y alternativa](DQ56_Q1_SEQUENTIAL_LOAD.md#auditoría-del-warmup-del-allocator-en-transformers-590).
- Tres pruebas CPU dirigidas del cargador secuencial existente superadas.
  La comprobación focal confirmó la petición simulada de 15,45 GiB sin
  inicializar CUDA; el sello y el cierre del último intento seguían válidos.
  No se modificó el runtime ni se validó una variante nueva. No se reemitió ni
  se ejecutó Q1. StageLease libre. Lectura puntual en reposo: 90,84 GiB de
  `MemAvailable` y PSI `avg10` 0,00 % (`some` y `full`), sin nueva medición de
  carga o generación.

## 2026-11-23 — Viabilidad de una ruta directa para Q1

- Inspección local: DQ56 es código del proyecto y crea unidades transitorias
  de usuario. No se identificó un mandato externo de DQ56 en las unidades
  instaladas, los avisos o los límites locales consultados; no es una
  certificación general de las políticas del host. La ruta de éxito en FastAPI
  sí requiere un terminal válido y el recibo de StageLease/postflight
  vinculado a esa misma operación. No hay lanzador independiente validado
  que preserve ese contrato, la carga secuencial y las guardas de presión.
- Control pasivo en `dataai-pgx`: 21 muestras en 20,01 s; mínimo 90,87 GiB
  de `MemAvailable`, PSI `avg10` 0,00 % (`some` y `full`), sin aumento de sus
  acumulados, reclaim directo, swap-in/out u OOM. Quedaban 2.668 KiB de
  swap libre; la ocupación estable no implica intercambio activo. Sin
  procesos CUDA ni modelos Ollama residentes en las comprobaciones puntuales;
  StageLease libre. Serie local `dq-q1-direct-host-baseline-20261123T095403849288Z.jsonl`
  bajo `.runtime/dq-integrated-e0/`, SHA-256
  `1f9d69e09dbcd102f8107738f935bea7764997ce3d81d547b3092050ee99154b`.
- No se reemitió ni se lanzó Q1. La calma en reposo no acredita seguridad
  durante la carga, que ya registró presión global con reclaim y 0,90 % PSI
  en el postflight. Alternativa propuesta, no aplicada: evaluar primero en
  CPU una variante que omita la reserva anticipada del allocator de
  Transformers, manteniendo la materialización secuencial y verificando pesos
  y tokens; después, solo con autorización, medir en GB10 con las guardas
  intactas. La reserva es una fuente posible de presión, no una causa probada.

## 2026-11-23 — Q1 secuencial en GB10: STOP durante la carga

- Operación única `bb4c7e0d-f3ed-4641-b696-d4f46e8db1dd`, reemitida tras
  verificar el cierre acreditado de `4329faf1-8528-4f3f-9674-9a14fe87653c`.
  FastAPI solo cambió el ID de `expected`; E0, ranking, reserva y panel
  Mapillary se conservaron. Plan SHA-256
  `5269c29751b0faaccfb282cc904b5e0316398759afad8eac47654a699597146a`, con
  autorización directa del propietario ligada al sello: un lanzamiento,
  cero reintentos. Worktree operativo en `3d409f7` con cambios locales sellados:
  worker `112b119e279379590f2e956826408b611535da63537dd01b6e13a31b7d9d6560`,
  runtime `b1eaff0cfff2fa23e22dfd3b4c4235387ebc614e90026746465129c11ed033a5`.
  DQ56 v3 y StageLease, sin cambios.
- NVIDIA GB10, driver 580.173.02; PyTorch 2.11.0, Transformers 5.9.0.
  DQ-Pilot oficial `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, BF16,
  SDPA y `cuda:0`; parámetros de generación intactos. El preflight de
  `scripts.run_dq_pilot56_host run-authorized` bajo el lock pasó: mínimo
  90,80 GiB de `MemAvailable`, PSI `avg10` 0,00 %, sin procesos CUDA ajenos
  ni modelos Ollama residentes.
- `STOPPED_MEMORY` en `from_pretrained`: último progreso **148/729** a
  **~45 s** del cargador; 59 muestras en **58,68 s** desde la primera muestra
  DQ56. Sin carga completa, generación ni Q1. Motivo específico:
  `host_psi_with_global_direct_reclaim`, con PSI global acumulado
  +25.350 µs `some` / +25.211 µs `full` y +34 páginas tanto en
  `pgscan_direct` como en `pgsteal_direct`. Sin deltas locales de PSI,
  reclaim o eventos del cgroup, ni de swap u OOM en ese intervalo. El máximo
  muestreado de `memory.current` fue 8,14 GiB (no es un pico CUDA), el mínimo
  de `MemAvailable` fue 66,18 GiB y el PSI `avg10` global/local fue 0,00 %
  hasta el STOP. Frente al intento anterior: 132/729 a ~41 s, 7,44 GiB de
  cgroup, 66,81 GiB disponibles y pulso de +7.397/+7.283 µs sin reclaim
  directo en el STOP. No hay base para atribuir la presión al worker ni para
  afirmar una reducción del pico total.
- El postflight inicial alcanzó 0,90 % PSI `avg10` y retuvo StageLease.
  `reconcile`, sin volver a lanzar, acreditó cierre del worker, cgroup retirado,
  cero procesos CUDA y liberación con recibo (90,85 GiB disponibles;
  PSI `avg10` 0,03 %). FastAPI admitió el STOP: sesión `DQ_E0` fallida, ranking
  disponible y ninguna pregunta que presentar. Evidencia local privada en
  `.runtime/dq-integrated-e0/dialoguevpr-q1-bb4c7e0d-f3ed-4641-b696-d4f46e8db1dd/`:
  `dq56-control/{worker.log,monitor.jsonl}`, `state/` y `api-terminal-receipt.json`.
  SHA-256 de `monitor.jsonl`:
  `232d09facce9e724170eca703b9997e8c8a2fd9f25ecad9ae342c81f86925795`.

## 2026-11-23 — Carga secuencial DQ-Pilot: prueba CPU y diagnóstico

La traza v3 muestra una caída temprana de 15,93 GiB de `MemAvailable`, con solo
126 MiB adicionales en el cgroup, compatible con una reserva CUDA pero sin
atribución. El STOP posterior no coincide con un crecimiento anormal del
cgroup; el primer postflight sí registra reclaim y swap-out nuevos desde la
última muestra del STOP. Se instrumentó la materialización secuencial en DQ17
sin tocar DQ56, StageLease ni el host. **3 pruebas CPU** verificaron la ruta
sin futuros y los mismos pesos BF16 en una fixture Qwen2.5-VL, sin generación.
[Correlación, límites y procedimiento](DQ56_Q1_SEQUENTIAL_LOAD.md). No hubo
reemisión, carga en GB10 ni inferencia.

## 2026-11-23 — DQ56 v3: aviso PSI confirmado y STOP posterior

- **25 pruebas CPU dirigidas**; replay de las muestras v2 con +15 µs en PSI
  global clasificado `WARNING`. Operación nueva y única
  `4329faf1-8528-4f3f-9674-9a14fe87653c`, plan SHA-256
  `7a28d83fee117d7566a35b788c6f75f81bd58a06b82cf641d7ff4b35ddafea29`. Mismas
  entradas E0 y autorización directa ligada al sello; preflight 90,71 GiB
  mínimos, PSI `avg10` 0,00 %.
- La carga continuó después de un aviso de **+9 µs** de PSI global `some/full`
  confirmado al cabo de 1,027 s. Un pulso posterior de **+7.397 µs `some` y
  +7.283 µs `full`** detuvo la carga en **132/729 tensores**
  (`host_psi_stall_above_isolated_limit`). No se observó delta de PSI local,
  eventos del cgroup, reclaim directo, swap u OOM en ese intervalo. Hubo
  66,81 GiB disponibles, PSI `avg10` global/local 0,00 % y un máximo muestreado
  del cgroup de 7,44 GiB. Se tomaron 55 muestras en 54,55 s.
- El postflight inicial alcanzó PSI `avg10` 0,14 % y retuvo StageLease. La
  reconciliación oficial, sin relanzar, acreditó cgroup retirado, cero procesos
  CUDA, 90,87 GiB disponibles, PSI `avg10` 0,00 % y liberación con recibo. El
  postflight vincula `monitor.jsonl` por SHA-256
  `037d5abcbb1247c058580804cf9217f6d802066307b77c565f135662e4fe5a49`. FastAPI
  admitió el STOP. Sin pregunta, sin reintentos y sin recalcular E0 ni CT2L.

## 2026-11-23 — Q1 con telemetría DQ56 v2: parada por PSI global

- Ajuste aplicado en el worktree operativo `feature/integrated-app`. **33
  pruebas CPU dirigidas**: aviso único y confirmación, segundo pulso,
  telemetría ausente, presión local, umbrales y recibos. El reemisor verificó
  el postflight original tras un STOP, sin reconciliación redundante ni
  cambios en archivos históricos.
- Operación real única `b7298ab2-2c04-4f5d-8090-a5269b21ca11`, plan SHA-256
  `ca6062b795f37a42c3d3132d13873af3d17841ba0e833f5c556d2196c0a458cd`. Se
  conservaron E0, ranking y panel, y se registró autorización directa ligada
  al sello. Preflight válido: mínimo 90,84 GiB, PSI `avg10` 0,00 %.
- Carga detenida en **102/729** por `host_psi_stall`: subida de **15 µs** en
  cada serie PSI global `some` y `full`, sin sumar ambas. No hubo deltas de
  reclaim, swap, OOM, PSI local ni eventos del cgroup. En el STOP: 68,47 GiB
  disponibles, PSI global y local `avg10` 0,00 %, máximo muestreado 6,70 GiB
  en el cgroup. Monitor: 52 muestras en 51,69 s. Postflight: 90,73 GiB, PSI
  `avg10` 0,00 %, sin deltas bloqueantes.
- El recibo liga por hash el postflight y este la serie `monitor.jsonl`, SHA-256
  `f161eeb807b32e0c0b67fb9632e7c1fd96d0db96e481bf144e665a2a97761d4d`. Cgroup
  retirado y StageLease libre. FastAPI admitió `STOPPED_MEMORY`; ninguna
  pregunta ni reintento. Evidencia privada en `.runtime/dq-integrated-e0/dialoguevpr-q1-b7298ab2-2c04-4f5d-8090-a5269b21ca11/`.

## 2026-11-23 — Diagnóstico focalizado del STOP de Q1

- DQ56 detiene `wait` si `MemAvailable < 40 GiB`, PSI `avg10 ≥ 0,10 %` o si
  cambia cualquiera de los contadores globales de swap, reclaim directo u OOM
  entre muestras. La última Q1 paró solo por `pgscan_direct` y
  `pgsteal_direct`: +59 cada uno en 1,027 s, único intervalo con deltas
  bloqueantes en 52 muestras. En esa muestra: 68,41 GiB disponibles, PSI
  `avg10=0,00 %`, sin deltas de swap, OOM ni `pgmajfault`. El cgroup subió de
  7.087.419.392 a 7.241.314.304 B en `memory.current`; no se registraron
  `memory.stat`, `memory.events` ni `memory.pressure` locales. Los ceros RSS y
  swap del proceso son valores por defecto de la sonda sin PID, no mediciones.
- Control pasivo: 56 muestras en 55 s sin titular de StageLease ni cgroup de
  Q1. No cambiaron direct reclaim, reclaim de kswapd, `allocstall_normal`,
  swap, OOM ni los acumulados PSI; RAM disponible mínima ~90,87 GiB. Esto no
  descarta actividad global esporádica ni permite atribuir el pulso al worker.
- CPU: dos pruebas existentes aprobadas. Reproducir las dos últimas muestras
  en `GB10HostPort.wait` con un cierre simulado dio `STOPPED_MEMORY`; al
  neutralizar solo ambos deltas globales, aceptó el cierre simulado. No se
  modificó la política ni se lanzó Q1. El cierre real se contrastó en modo
  lectura: `reissue_dq_q1.py` rechaza el postflight original conforme porque
  para `STOPPED_MEMORY` solo contempla la liberación tras reconciliación.

## 2026-11-23 — Q1 real reemitida por autorización directa: `STOPPED_MEMORY`

- Sesión `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`, operación
  `af3bcdf1-db6b-4702-9cf7-f0a91681bf78`. Reemisión oficial: FastAPI confirmó
  la misma entrada y revisión DQ-Pilot `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`;
  solo cambió el identificador. No se repitieron E0 ni CT2L.
- Autorización directa del propietario del TFG, sin atribuir aprobación al
  administrador del host. Se conservó el contrato local de un solo uso;
  `approval.owner.json` y `approval.provenance.json` ligan el permiso y su
  origen al plan `39be055d33e7a501f896872f001c2126b4ed449e85265af75e7ae88948fcd83b`.
  Evidencia privada en `.runtime/dq-integrated-e0/dialoguevpr-q1-af3bcdf1-db6b-4702-9cf7-f0a91681bf78/`.
- Preflight oficial conforme: mínimo 90,80 GiB disponibles, PSI avg10 0,00 %,
  sin deltas bloqueantes ni concurrencia detectada. Un lanzamiento bajo
  StageLease. DQ56 paró la carga en 96/729 tensores al observar +59 páginas
  en `pgscan_direct` y +59 en `pgsteal_direct` globales. En la muestra del
  STOP había 68,41 GiB disponibles y PSI avg10 0,00 %; sin deltas de swap/OOM.
  El monitor cubrió 52,50 s y registró un máximo muestreado de 6,74 GiB en
  `memory.current`; desde la primera muestra de preflight hasta la última de
  postflight pasaron 71,21 s. No hay atribución causal por PID o cgroup.
- Cgroup retirado y StageLease liberado con recibo. FastAPI admitió el terminal
  `STOPPED_MEMORY` y dejó la sesión `FAILED` en `DQ_E0`, con motivo
  `supervised_dq_pilot_stopped_memory`.
  Sin Q1, respuesta humana, rondas posteriores ni ejecución VLM. Cero reintentos.

## 2026-11-23 — Sesión integral GB10: recuperación de E0 y estado operativo

- A las 09:10 UTC: GB10 sin procesos compute y Ollama sin modelos residentes.
  `MemAvailable` 95.346.684 KiB (~90,93 GiB); swap libre 2.976 KiB de
  16.777.212 KiB. PSI de memoria `some/full avg10=0,00 %`; en cinco segundos
  no aumentaron swap-in/out, reclaim directo ni OOM. StageLease canónico sin
  titular al comprobar el mutex, sin adquirir un permiso. La muestra no
  sustituye el preflight ni atribuye los STOP históricos a un proceso.
- La sesión `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51` conserva
  E0 real: Qwen textual BF16 en CPU del host (31,956 s de inferencia,
  63,76 s de pared y RSS máximo 15.744.332 KiB) y CT2L en GB10 (285,195 ms
  de consulta, 26,454 s de pared y pico del cgroup 4.939.935.744 B).
  Mediciones históricas, no repetidas. Ranking Madrid 50 m de 253 candidatos,
  reserva Top-20, hash `2e2493c05221de3584e118a4a30e3f89964530e93a40a4ac0f51866c2fca5ad3`.
  Fuentes: `ct2l-e0/result.json` y `sessions/` en `.runtime/dq-integrated-e0/`,
  y expedientes de ejecución E0 del worktree operativo.
- La sesión permanece `FAILED` en Q1: la última operación
  `0ff58a85-23ed-4e16-9d61-9ef02db19f92` se consumió con `STOPPED_MEMORY` y
  se liberó tras reconciliación. Sin pregunta, respuesta, ranking posterior
  ni veredicto VLM. No se inició una operación ni se repitieron pruebas.

## 2026-11-23 — Validación mínima en GB10: sin lanzamiento nuevo

- Observación pasiva hacia las 09:04 UTC: NVIDIA GB10, driver 580.173.02,
  CUDA 13.0 anunciada por `nvidia-smi`, sin procesos de cómputo ni modelos
  residentes en Ollama. `MemAvailable` ≈90,98 GiB; 2.968 KiB de swap libre de
  16.777.212 KiB. PSI `some/full avg10=0,00 %`; cinco intervalos de `vmstat`
  sin swap-in/out. La ocupación de swap no demuestra actividad por sí sola y
  esta observación no sustituye el preflight oficial ni verifica CUDA dentro
  de los workers.
- **Qwen3-VL-8B**, revisión `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`:
  [H11 histórico](PHASE_VLM_INTEGRATION_STAGE1_RESULTS.md#h11-con-pipeline-real)
  registró 432 llamadas reales y cero salidas inválidas, con 97,88 s de carga,
  18,08 GB de pico CUDA asignado y 18,51 GB de pico RSS. El paquete local
  `/tmp/opencode/dq-v4-h11-one-shot-20261123` fija un candidato, un JPEG
  Mapillary y el claim «intersección», con la imagen ARM64 local
  `qwen3-vl-dialogue-worker:lmfe-0.11.3-v4`. La solicitud tiene `approved: false`
  y no hay aprobación canónica para esta reutilización local, una carga y una
  generación (240 s, cero reintentos). No se produjo un veredicto nuevo.
- **DQ-Pilot oficial**, revisión `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`:
  DQ-PILOT.18 (`docs/DQ_PILOT18_GPU_PHASE_A_RESULT.md` del worktree operativo)
  registró una generación H27 real, con 93,82 s de carga, 42,46 s de generación
  y 17,49 GB de pico CUDA asignado. La pregunta pública («What specific feature
  can be seen on the building to the left of the witness?») pasó el formato;
  su utilidad discriminativa no quedó validada. Las dos últimas Q1 integradas
  pararon bajo DQ56 durante la carga por *reclaim* directo global (+114/+69
  páginas respectivamente), sin pregunta. El paquete aislado existente
  `/tmp/opencode/dq-pilot58-h27-a0-r0` está sellado hasta las 19:30 UTC,
  no trae aprobación y no habilita una Q1 en FastAPI.
- No se cargaron pesos, no se adquirió StageLease, no se crearon paquetes ni
  se abrieron datos sellados. La ejecución queda pendiente de una ventana
  exclusiva del operador y aprobaciones separadas ligadas a cada plan y
  operación. Pasar preflight y acreditar postflight y liberación antes de
  lanzar el segundo modelo. Sin reintento ante fallo.

## DQ-PILOT.42: observación pasiva del host GB10

2026-11-21: 91 muestras en 90,056 s sin cargas ni inferencia. Swap libre
2.796 KiB, sin deltas de swap I/O, PSI, reclaim u OOM. El inventario localizó
la mayor ocupación en `user.slice`, no en modelos residentes. Metodología,
comparativa histórica, hashes y siguiente acción en
[DQ-PILOT.42](DQ_PILOT42_GB10_HOST_MEMORY.md).

## P3-06: preparación de cohorte DialogueVPR development

El 9 de noviembre de 2026 se predeclararon ocho consultas de H26–H37 para una
campaña textual de desarrollo: H26, H27, H28, H29, H31, H33, H36 y H37. La
selección se basó en disponibilidad de descripción e imagen hashada, exterior,
diversidad de escena, redundancia y temporalidad; no usó rankings ni métricas de
DialogueVPR. H38–H61 permaneció sellado e I01–I20 no se inició.

Artefactos canónicos:

```text
cohort_id: dialogue-development-cohort-sha256-390f77625699274caa462143fd2bef672ff5f2d910c30d0efda4cc320e36c3fa
plan_id: dialogue-development-plan-sha256-5ea346a963d3ab841fd58b6359fe1e0a478a1341e7bdd599c03f3faccaa20405
consultas: 8
imágenes disponibles: 8
descripciones disponibles: 8
respuestas humanas: 0
autorizaciones aprobadas: 0/3
```

Se prepararon un formulario de un único turno, un runner que reutiliza la
integración adaptativa/pareada y un evaluador que abre la referencia solo tras el
freeze. El preflight produjo `PREPARED_NOT_EXECUTED`: no cargó Qwen3-8B o CT2L,
no ejecutó VLM y no obtuvo métricas. El directorio v1 queda superseded porque
serializaba rutas absolutas y aún no exponía el modo pareado. Procedimiento y
limitaciones: [DIALOGUE_DEVELOPMENT_COHORT.md](DIALOGUE_DEVELOPMENT_COHORT.md).

El directorio v2 también queda superseded: se generó antes de corregir rutas
absolutas en las solicitudes y su hash del runner quedó obsoleto. v3 usa rutas
relativas al proyecto y hashes actuales.

### Preflight exclusivo H26

Se derivó un plan de `start` limitado a H26, una carga y una llamada Qwen3-8B,
una carga y una llamada CT2L, cero reintentos y parada tras la primera pregunta.
Las solicitudes no permiten red, descargas, referencias, GT, coordenadas,
H38–H61 ni VLM.

El preflight de solo lectura verificó todos los hashes y el entorno CT2L en CPU.
El gate `stable-swap-v1` pasó con 0 procesos compute, Ollama vacío, al menos
109.317.996.544 bytes de RAM disponible y deltas cero de swap, major faults,
reclaim directo y OOM en cinco muestras. La swap tenía solo 2.453.504 bytes
libres antes de la ventana y mantiene riesgo residual.

No se ejecutó la inferencia porque el runner host actual pretende cargar ambos
modelos en un proceso. Transformers 4.44.2 del entorno CT2L no reconoce la
arquitectura `qwen3`; el entorno Transformers 5.9.0 sí la reconoce, pero no tiene
CLIP. La imagen unificada histórica `crosstext2loc-gb10:f511`, ID
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`,
queda como frontera preferente por adaptar. Resultado:
`BLOCKED_BEFORE_AUTHORIZATION`, cero cargas e inferencias.

### Runtime secuencial H26 v2

La causa raíz se corrigió sin modificar `crosstext2loc-gb10:f511`. La imagen
local, ID `sha256:0775ff...aff72`, contiene Python 3.12.3, Transformers 5.9.0,
registro `Qwen3Config`, PyTorch 2.11 NGC y OpenAI CLIP. Importa además los
adaptadores propios y accede por montajes read-only a CVG-Text, checkpoint, CLIP,
F3, galería y embeddings. El fallo Git `dubious ownership` se evita mediante una
excepción `safe.directory` limitada al proceso, igual que en Compose.

Se eligió reutilizar esta imagen mediante dos contenedores efímeros secuenciales,
no mediante coexistencia:

1. Qwen compila ES0 a EN0, publica un artefacto con hashes y termina.
2. CT2L valida EN0, ejecuta la recuperación, congela E0, selecciona pregunta 1
   mediante `AdaptiveEnCartographicDialogueOrchestrator` y termina.

Ambos usan `--network none`, raíz read-only, montajes read-only y cero reintentos.
El único volumen escribible es el directorio del run. El supervisor host no carga
Torch, Transformers o CLIP. Los entrypoints `--check-startup` pasaron en
contenedores distintos sin `--gpus`: no cargaron pesos ni inicializaron CUDA.

Artefactos:

```text
plan_id: dialogue-h26-start-plan-sha256-94036941e0e0ad54948aea7157426f63e41abab2a298786d20d957254811a68e
plan_sha256: 5559f30725e9966653f98b53129d1bd68950660107b387fb2b1bd3236edc06fa
preflight_sha256: 6e5e232dfc54426991c780832e3917f8e986a6b3c0656cbe0998560e4ac6d34d
qwen_request_sha256: f8c6761cf3b188501a13484d94411e56d0fa410d33ad092a503196070fb99c46
ct2l_request_sha256: bee9125e586c6e8af25593a15891be3da8fc9253a752bc2f5def7a0d41e78ce1
```

El preflight final devuelve `H26_RUNTIME_READY_AWAITING_AUTHORIZATION`. No se
ejecutaron inferencias reales. Las solicitudes v1 monoproceso se registran como
superseded mediante un sidecar; no se modificaron sus bytes.

### Intento H26 start 001 bloqueado

El operador aprobó explícitamente las dos autorizaciones v2 a las 09:13:48Z. El
runner repitió `stable-swap-v1` inmediatamente antes de inferencia y bloqueó con
`active_swap_fault_reclaim_or_oom`. No se inició el contenedor Qwen y, por tanto,
CT2L tampoco se ejecutó. El protocolo no permite retry automático.

La postcomprobación observó 108.461.584.384 B de RAM disponible y 0 B de swap
libre, sin procesos compute, modelos Ollama residentes, contenedores F5.11 ni
outputs bajo `run/`. Se registran 0 cargas y 0 llamadas de ambos modelos, 0 EN0,
0 E0 y 0 preguntas. Las autorizaciones aprobadas quedan consumidas por el intento
y no se reutilizarán. Evidencia:
`results/generated/dialogue-development-h26-start-v2/attempt-001-blocked.json`.

### Diagnóstico `stable-swap-v1` posterior a attempt-001

`stable-swap-v1` toma cinco muestras separadas dos segundos y resta el primer
valor acumulativo del último. Exige cero delta en `pswpin`, `pswpout`,
`pgmajfault`, `pgscan_direct`, `pgsteal_direct` y `oom_kill`; también exige RAM
disponible ≥40 GiB, oscilación ≤1 GiB, PSI `some/full avg10 < 0,10`, cero procesos
compute y Ollama sin modelo residente. La ocupación de swap no bloquea por sí
misma en esta política. Datos ausentes bloquean.

El registro de attempt-001 conservó la razón agrupada, pero no las cinco muestras
ni los deltas. Por ello no puede identificarse retrospectivamente qué contador
exacto cambió en esos ocho segundos. OOM sí queda descartado: `oom_kill` era y
sigue siendo 0 y no hubo entradas OOM accesibles en el journal del kernel. Entre
el último PASS persistido y una lectura posterior crecieron `pswpin +1`,
`pswpout +523`, `pgmajfault +558`, `pgscan_direct +19077` y
`pgsteal_direct +19054`; esta cota incluye tiempo posterior al intento.

La auditoría read-only final tomó diez muestras durante 18 s. Las primeras cinco
pasaron v1, pero la ventana completa observó `pgmajfault +1`. Además, como dato
diagnóstico fuera de los umbrales v1, `pgscan_kswapd` creció 229.671 y
`pgsteal_kswapd` 229.574. PSI avg10 permaneció 0 y no hubo swap I/O, reclaim
directo u OOM en esa ventana. Otra ventana anterior sí observó reclaim directo.
Esto demuestra actividad intermitente real, no un error por tratar la ocupación
histórica como actividad.

La swap observada tenía 17.179.860.992 de 17.179.865.088 B usados y 4 KiB libres.
Se encontraron 219 procesos con `VmSwap`; la suma por proceso no tiene por qué
coincidir exactamente con el global en una lectura no atómica. No se atribuye el
evento a un proceso concreto.

La lógica de rechazo se mantiene. La corrección implementada es solo de
trazabilidad: el gate informa `active_counters` y el runner H26 persistirá
atómicamente muestras/deltas antes de abortar o iniciar un worker. Tests específicos
pasaron sin cambiar umbrales. Artefactos:

```text
stable-swap-diagnostic-v1.json SHA-256: 7e79560c3022ffdc290bb8ce960ae407b031ddb725b127e3d47a2c60897d0370
stable-swap-diagnosis-v1.json
```

No se preparó attempt-002, no se emitieron autorizaciones y no se ejecutaron
modelos o CUDA.

### Ventana extendida H26 de 60 segundos

No existía otra duración extendida formal en el repositorio; `stable-swap-v1`
conserva cinco muestras en ocho segundos. Para este preflight se aplicó una
clasificación separada `extended-memory-window-v1`: 31 muestras con sleeps de dos
segundos, 60 s nominales y 74,877383 s reales entre timestamps por el coste de
consultar GPU y Ollama en cada muestra.

La ventana fue `MEMORY_WINDOW_UNSTABLE`. Valores iniciales/finales:

| Contador | Inicial | Final | Delta |
|---|---:|---:|---:|
| `pswpin` | 3.771.180 | 3.771.180 | 0 |
| `pswpout` | 15.870.533 | 15.870.533 | 0 |
| `pgmajfault` | 2.191.874 | 2.192.480 | +606 |
| `pgscan_direct` | 23.703.392 | 25.034.937 | +1.331.545 |
| `pgsteal_direct` | 21.850.393 | 23.165.787 | +1.315.394 |
| `oom_kill` | 0 | 0 | 0 |
| `pgscan_kswapd` | 245.038.601 | 256.707.220 | +11.668.619 |
| `pgsteal_kswapd` | 228.283.205 | 239.943.174 | +11.659.969 |

PSI some/full avg10 alcanzó 15,88. La RAM disponible osciló entre
53.611.757.568 y 108.772.904.960 B, una diferencia de 55.161.147.392 B. La swap
continuó prácticamente llena, pero su ocupación no fue por sí sola criterio de
fallo.

En la muestra 17 apareció un proceso compute ajeno
`/usr/lib/ollama/llama-server`; llegó a 50.590 MiB y permaneció hasta la muestra
31. `ollama ps` pasó a residente/no verificable desde la muestra 24. El proyecto
no inició, detuvo ni modificó esa carga. Fallaron seis condiciones independientes:
actividad de contadores obligatorios, reclaim de kswapd, PSI, estabilidad de RAM,
ausencia de compute y ausencia de modelo Ollama.

Artefacto principal:
`results/generated/dialogue-development-h26-start-v2/extended-memory-window-60s-v1.json`,
SHA-256 `c3ffb328814cbc7559c3a6b187fdca8e89607aac604cf8c14509df2321cf4865`.
No se preparó attempt-002 ni se emitieron autorizaciones.

### Plan operativo de ventana exclusiva H26

Una comprobación read-only posterior observó cero procesos GPU compute,
`ollama ps` vacío, PSI some/full avg10 0 y 108.497.776.640 B de RAM disponible.
La swap seguía prácticamente llena: 17.179.680.768/17.179.865.088 B usados.

El contenedor Ollama continúa activo con política `unless-stopped` y puerto 11434
publicado. Aunque no tenga un modelo residente en este instante, un cliente puede
volver a cargarlo durante el preflight. Por ello el estado instantáneo no acredita
estabilidad y no se repitió otra ventana en esta tarea.

Se propone coordinar una reserva exclusiva de 20 minutos. El responsable debe
garantizar que no habrá peticiones Ollama, cargas GPU ni trabajos intensivos de
memoria. El proyecto no detendrá servicios ni modificará swap. Durante la reserva
se ejecutará primero una única ventana extendida de 60 s; solo un PASS habilita
preparar attempt-002, regenerar hashes/solicitudes y pedir aprobación. El gate
`stable-swap-v1` se repetirá inmediatamente antes de Qwen.

Qwen requiere históricamente 82–89 s de carga y aproximadamente 16,4–16,5 GB de
pico CUDA; CT2L, ejecutado después y no simultáneamente, observó alrededor de
1,7 GB CUDA tras carga. Se reserva margen suficiente para auditoría, ambas cargas,
validación y parada tras pregunta 1. Procedimiento completo:
[H26_PGX_EXECUTION_WINDOW.md](H26_PGX_EXECUTION_WINDOW.md).

### Ventana reservada H26 v2

El responsable confirmó explícitamente una reserva exclusiva de 20 minutos a las
09:34:55Z, limitada a la auditoría read-only. Las comprobaciones iniciales
mostraron GPU vacía y `ollama ps` sin modelos. Se ejecutó una sola ventana de 31
muestras/60 s nominales; transcurrieron 66,540258 s entre timestamps.

La reserva eliminó la interferencia observada anteriormente: no apareció ningún
proceso compute ni modelo Ollama en las 31 muestras, PSI some/full avg10 permaneció
en 0, la RAM disponible se mantuvo entre 108.609.290.240 y 108.776.062.976 B
(oscilación 166.772.736 B), y los deltas de swap I/O, reclaim directo, reclaim de
kswapd y OOM fueron cero.

La ventana resultó no obstante `MEMORY_WINDOW_UNSTABLE` porque `pgmajfault`
aumentó de 2.193.141 a 2.193.155, delta +14. El protocolo exige delta cero y no
permite ignorar eventos transitorios. No se repitió la auditoría, no se preparó
attempt-002 y no se emitieron autorizaciones.

Artefacto:
`results/generated/dialogue-development-h26-start-v2/extended-memory-window-60s-v2.json`,
SHA-256 `fbde9aa2df65b4bd419a26a078d708e09623a714adf466d46e938e4a484a56f0`.

### Revisión mínima del gate y attempt-002

El responsable aprobó expresamente `stable-swap-v2` para H26. La revisión cambia
solo el tratamiento de `pgmajfault`: continúa registrado con delta y contador
activo, pero no bloquea por sí solo. Permanecen como bloqueos duros, con los mismos
umbrales, swap-in/out, reclaim directo, OOM, PSI, RAM mínima/estable, procesos GPU
ajenos y Ollama residente. `stable-swap-v1` conserva su comportamiento.

La decisión se justifica por la ventana reservada: 14 major faults globales en
66,54 s con cero swap I/O, reclaim directo/kswapd, OOM, PSI, GPU u Ollama; RAM
108,61–108,78 GB y oscilación 0,167 GB. Un fallo mayor global puede proceder de
una lectura normal de páginas de archivo de cualquier proceso y no demuestra por
sí solo presión peligrosa.

Se preparó attempt-002 sin inferencia ni aprobación:

```text
plan_id: dialogue-h26-start-plan-sha256-79e5768880f7bea0867a7aa9d13ed39be9c90d09752d18e9d005be1b1d047344
plan_sha256: f0b2d8e15ebc12f8cc6088fca59ec70333c8146b6e5658637b4c8f78b7969fa7
qwen_request_sha256: 79c0e6b8904fbbc0c31deee41d312128108c7f58077313a87ae6182138fdb15e
ct2l_request_sha256: cbd3808fe7d87f58d2782026b4cc8ff7f353490753b0240ba332e0977ae31e02
```

Ambas solicitudes declaran `PENDING_OPERATOR_AUTHORIZATION`, una carga/llamada,
cero retries, H26/start y `stable-swap-v2`. Treinta tests relevantes pasaron. No
se ejecutaron Qwen, CT2L, VLM o CUDA.

### H26 attempt-002: primera pregunta real

El operador aprobó separadamente Qwen y CT2L. El gate `stable-swap-v2` previo a
Qwen pasó con deltas cero, PSI 0 y 108,72–108,74 GB disponibles. Qwen3-8B realizó
una carga y una llamada, sin retry, y produjo EN0:

> I am at an intersection of narrow streets, surrounded by multi-story
> residential buildings with facades in reddish, yellow, and light tones. In
> front of me, slightly to the left, there is a corner building with a curved
> facade and numerous balconies with black railings. To my right, there is
> another corner building with an orange facade and a shop on the ground floor
> with a large green metal door. Above the shop, there is a black sign with the
> name "La Concha". From the intersection, several streets emerge, with parked
> vehicles alongside the sidewalks and closed commercial premises.

EN0 SHA-256: `ae631a5c60808d96b4ab31e311b5c96f5abb38b02daa3850ad1762822280fd80`.
El artefacto compilado tiene SHA-256
`f243eeb6cb4a2673dec90376effc02a0d8478cf697f89cce1c1c70d2ba6ed3b2`.

El supervisor no pudo leer inicialmente el artefacto porque el contenedor lo
publicó `0600 root:root`. Se cambió únicamente el modo a `0644` mediante un
contenedor offline sin GPU; los bytes no cambiaron y Qwen no se reejecutó. Un
nuevo gate v2 previo a CT2L pasó con todos los deltas a cero.

CT2L realizó una carga y una recuperación exhaustiva sobre 253 candidatos. El
ranking E0 quedó congelado con SHA-256
`00b79c9e8b09026629d1b58dc5074a47b95261ab83b1814acb8270081059f7fe`.
DialogueVPR seleccionó:

> Sin cambiar de posición, ¿puedes ver un monumento o elemento histórico?
> Responde sí, no o no puedo comprobarlo.

La sesión queda `awaiting_answer`, sin GT, referencia geográfica o VLM. La página
cegada está en
`results/generated/dialogue-development-h26-start-v3-attempt-002/turn-001/respond.html`.
El resultado canónico del intento es `result.json`. No se ejecutó H27 ni otra
ronda.

### H26 respuesta humana 1 y cierre de trayectoria

El responsable proporcionó literalmente:

> No, no veo ningún monumento o elemento histórico.

El JSON contractual quedó ligado al paquete H26/turno 1, con SHA-256 del literal
`c8e9d83e8cc0c3bcaa9a0f6613d6f443876f5b7ae09a71bf4f5e6ea25ceea4a6`.
`validate_response` confirmó paquete, consulta, turno y hash.

La implementación congelada de `interpret_answer` normaliza a
`no, no veo ningún monumento o elemento histórico`. La negación libre solo se
reconoce si comienza por `no ` sin coma; por ello el resultado observado fue:

```text
kind: ambiguous
informative: false
polarity: null
clarification: null
```

No se alteró el literal ni se ajustó el parser después de observar la respuesta.
No se creó claim, ES1, EN1 o E1 y no se cargaron modelos. El orquestador conservó
E0 y, al volver a seleccionar la familia ya usada `monument`, terminó con
`no_discriminative_question`. H26 queda como trayectoria terminal de una pregunta,
sin evidencia de mejora o empeoramiento geográfico.

Artefactos:

```text
response.json SHA-256: c69592cb11339e6c7bd24d07eb00fa3524520aa63d32aa6fee26006f795222f7
final state SHA-256: 1e1b9aedcd7ef42932db34c57229e2ad4ef2c526c524df59e24409cc975afb8c
```

La siguiente consulta predeclarada es H27. Requiere plan y autorizaciones nuevas;
no se inició en esta tarea.

### Corrección del parser y continuación H26

La causa del cierre prematuro fue una condición de prefijo: `interpret_answer`
reconocía `no `, pero el literal comenzaba `No, `. La corrección mínima acepta
`no` seguido de espacio o coma y mantiene las reglas de incertidumbre con mayor
prioridad. Las regresiones cubren `No`, `No.`, `No, no veo...`, `No veo...` y
`No puedo ver ninguno`, además de preservar como no informativas `No sé`,
`No puedo comprobarlo` y `No se distingue en la imagen`.

Los artefactos históricos no se modificaron. La reproducción CPU desde sesión E0,
pregunta y respuesta congeladas produjo:

```text
kind: partially_informative
polarity: negative
clarification: La persona indica que no puede ver un monumento o elemento histórico desde su posición.
ES1 SHA-256: 301031230e3aa42e65fd77a2c6943322fcc0f4085f05b2f7e2c859eb91e62fa4
```

Se autorizaron una carga/llamada Qwen y una CT2L para la continuación. El gate v2
pasó, pero Qwen EN1 fue rechazado por el validador estructural. No se publicó EN1
ni raw output, no hubo retry y CT2L no se inició. La continuación corregida queda
`BLOCKED_EN1_STRUCTURAL_VALIDATION`; no se ajusta prompt o validador con H26.

Artefactos:

```text
replay-after-answer-1.json SHA-256: a030ae1db5ec325c643b8738c12bd3ec7a5841b1035140c8f9cc0c36786142bf
round-1 plan SHA-256: 271494ad0265161e168dbd98a50b09e0ae9d8741551ef04a49f5f7d558704b5f
```

La cohorte continúa con H27, todavía no iniciado.

### Retoma H26 corregido: EN1, E1 y pregunta 2

Para retomar sin perder evidencia se añadió persistencia fail-closed del raw Qwen.
La nueva llamada produjo un texto semánticamente coherente que terminaba:

> I cannot see a monument or historical element from my position.

El validador lo rechazó inicialmente con `negation_changed`: `NEGATION_EN`
reconocía `no/not/without/never/none`, pero no `cannot`. Se añadió únicamente
`cannot` y una regresión ES/EN. El raw persistido se revalidó sin repetir Qwen y
se publicó EN1 SHA-256
`5e54a018e729e4e76c5521b15917834e1818eafb9d5dc4920b3139fc88f473bb`.

CT2L ejecutó una recuperación exhaustiva sobre 253 candidatos. E1 SHA-256:
`cd5b20b089f3ebbef24021130c85e707c6c0253dd981c75753a526132e076afb`.
DialogueVPR seleccionó la pregunta 2 sobre una iglesia o lugar de culto. La sesión
queda `awaiting_answer`, con dos rondas y una respuesta humana. Interfaz:
`results/generated/dialogue-development-h26-corrected-v1/turn-002/respond.html`.

No se usó GT, referencia geográfica o VLM y no se inició H27. Resultado canónico:
`round-1-execution-v3/result.json`.

### H26 respuesta humana 2

El responsable proporcionó literalmente:

> No, no veo ninguna iglesia ni lugar de culto.

El literal SHA-256 es
`2a65e6247adfc9eac8c516134af05e4ddf95ef8ab1dce6a6ee6875614a04ab2d`.
El contrato usa `answer_kind=negation`; `interpret_answer` produjo
`partially_informative`, polaridad negativa y la aclaración «La persona indica que
no puede ver una iglesia o lugar de culto desde su posición.».

ES2 conserva las aclaraciones válidas en orden cronológico:

1. No puede ver un monumento o elemento histórico.
2. No puede ver una iglesia o lugar de culto.

ES2 SHA-256: `88fe76cee809b4506c2f39db02458ef00b6b2185cb1ebae19b101c0cfd2b3d4e`.
La transición CPU se detuvo antes de EN2. Se prepararon solicitudes nuevas,
todavía pendientes, para una llamada Qwen y una CT2L; no se ejecutaron modelos.

### H26 EN2/E2 y pregunta 3

Qwen generó EN2 en una llamada efectiva y cero retries. EN2 conserva ambas
negaciones y tiene SHA-256
`e5e1a79cbeaaeb198191bd0e669b07bfd1cc63d2c5dc0149755163f39d1f961f`.

El primer worker CT2L cargó el modelo pero rechazó `round=2` antes de retrieval;
no consumió una llamada CT2L. Se corrigió el límite preflight, se regeneró y
aprobó una autorización CT2L-only y se reutilizó EN2 por hash. E2 se obtuvo sobre
253 candidatos, SHA-256
`beb80fe9c603761a855e1f75fa23c95bc35a2fc2dac15bf7a4798836927a5a08`.

DialogueVPR seleccionó la tercera pregunta sobre parque o jardín. La sesión queda
`awaiting_answer` con tres rondas y dos claims negativos. Interfaz cegada:
`results/generated/dialogue-development-h26-corrected-v1/turn-003/respond.html`.
No se utilizó GT/VLM ni se inició H27.

### Cierre H26 y preparación H27

La tercera respuesta humana fue «No, no veo ningún parque ni jardín.», SHA-256
`3bea99575a1562f29bd5fdc91aac0c25dc8658b64db2f17f1a60ed5777ac96f2`.
Se interpretó como negación informativa y añadió el tercer claim `park`.

La implementación intentaba compilar/retrieval antes de comprobar el máximo de
tres preguntas. Se corrigió el orden con una regresión: tras la tercera respuesta
se construye ES3 para trazabilidad y se cierra `max_questions_reached` sin Qwen ni
CT2L. No existen EN3 o E3.

Estado final H26: 3 rondas recuperadas E0–E2, 3 turnos, 3 respuestas y 3 claims
negativos. ES3 SHA-256
`bcb008404c6f1d755c8eec0468c031a46019dd640b4f6e0c9e6f46c50644b69d`;
estado final SHA-256
`4ada2986657d4646ed3f99c41ce953513c4a3c299ef1aaa9ffb62031d1ea59fb`.
No se evalúa geográficamente todavía.

H27 quedó preparado sin inferencia:

```text
plan_id: dialogue-h27-start-plan-sha256-355802a32aeaab1a45d2e0a8df280948000537a22ab91579ad0b68eb41b1d066
plan_sha256: 065e0046d925d679950118c120f93a6f8c9e96386bdf1ef5fe1e5bb479b99072
qwen_request_sha256: 2b6c4f1bdf43e096709c7a6957f28a0e5216799abef16aa72989d9854262dea4
ct2l_request_sha256: b992a7a6f162b53004de0fa08ff5b7d8d75ff8b269d1f8386a551935993ec19f
```

## F4.1b-B: galería visual OSM de Madrid

### Objetivo y resultado

Generar una galería pequeña de imágenes cartográficas reales para nueve
candidatos F1 de 50 m, sin cargar CrossText2Loc, calcular embeddings ni ejecutar
retrieval. La ejecución terminó el 15 de octubre de 2026 con nueve PNG válidos
y un bundle content-addressed:

```text
f4-madrid-visual-sha256-40ed367c74e29ab271308f1f2df0349b1fc423d8e64ba7dc19da60d7d40be915
```

### Entorno y entradas

- Equipo: Lenovo ThinkStation PGX, Linux ARM64.
- Imagen efectiva: `sha256:70e20b64458b562342c9c9534151e7a6bf7dceffba23326bbda87cbc42f4d5b7`.
- Mapnik 3.1.0; osm2pgsql 1.11.0; PostgreSQL 16.15; PostGIS 3.4.2.
- CartoCSS 1.2.0; Pillow 10.2.0.
- OpenStreetMap Carto v5.9.0, commit
  `491bd4a4675a94f3950ff45843d0c4696d8ae420`.
- Fuente: Geofabrik `madrid-261014.osm.pbf`, 85.306.514 bytes.
- Fuente SHA-256:
  `9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8`.
- Datos OSM: ODbL 1.0; estilo OSM Carto: CC0 1.0.

El estilo aplica el parche versionado de fallback emoji porque las faces
monocromas históricas `Noto Emoji Regular/Bold` ya no estaban disponibles en el
endpoint upstream. La sustitución por Noto Symbols está registrada y mantiene
el perfil como `experimental_unconfirmed`.

### Parámetros y comandos

- EPSG:3857, norte arriba, zoom 18.
- Crop nativo 256 x 256 centrado con precisión subpíxel.
- Footprint: 152,87405657035252 m proyectados por lado.
- Resize bicúbico a PNG RGB 512 x 512.

```bash
bash scripts/acquire_f4_render_inputs.sh
docker build --platform linux/arm64 \
  -f docker/f4-osm-carto-arm64/Dockerfile \
  -t tfg-f4-osm-carto-arm64:ubuntu24.04 .
bash scripts/run_f4_osm_render.sh
./.venv-geo/bin/python scripts/validate_f4_visual_bundle.py \
  --bundle data/processed/visual/f4-madrid-visual-sha256-40ed367c74e29ab271308f1f2df0349b1fc423d8e64ba7dc19da60d7d40be915
```

### Validación y límites

- 9/9 candidatos con estado `generated`.
- Todos los ficheros son PNG RGB 512 x 512, completamente decodificables y no
  uniformes.
- SHA-256 central (`R0008_C0008`):
  `3043d9982aa62a80cc9aae99006b61d8693843f88eb26fd7a03c884196034667`.
- Una segunda ejecución completa produjo el mismo ID y el publicador comprobó
  igualdad byte a byte del árbol.
- No se usó GPU, checkpoint, descripción textual ni ground truth.
- No se obtuvieron métricas de recuperación.
- D007 continúa abierta: la escala, el estilo y la generación exactos del
  entrenamiento original no están confirmados.
- La base Ubuntu está fijada por digest, pero APT resuelve paquetes al construir;
  una reconstrucción con otro ID deberá validarse como otro entorno.

## F4.1c: embeddings y retrieval exhaustivo de nueve candidatos

### Objetivo y entorno

Comprobar el recorrido completo texto-imagen con el checkpoint congelado, sin
entrenamiento, fine-tuning, preselección geográfica ni ground truth. Se utilizó
la NVIDIA GB10 mediante la imagen ARM64:

```text
sha256:4306f8b8596461c3e08ca3b809e370e4de0dbc978715c95b4421ab37ab70a2c4
```

Checkpoint y pesos base:

```text
checkpoint sha256: d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d
OpenAI CLIP sha256: 3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02
```

Entorno observado: Python 3.12.3, PyTorch
`2.11.0a0+eb65b36914.nv26.02`, torchvision
`0.25.0a0+1e53952f.nv26.02.44259020`, CUDA 13.1 e inferencia FP32.

### Artefacto offline

```text
f4-madrid-embeddings-sha256-9d721b9893e004b39a238c1b1e40ece8f865964e4555c82d2732ba9b066709eb
```

- Matriz: `(9, 768)`, `float32`, C-contiguous, little-endian.
- Valores finitos; normas de fila entre `0,99999994` y `1,0`.
- SHA-256 NPY:
  `19284f67dac2e3efa6e4e4ca212592ccce6db5e4a1d8bb5a3a5634c0fe54a223`.
- SHA-256 JSONL de filas:
  `6cdc68c6d5d33574d267fac1d805bc5650b56d954b503b46fd3185aa47bd7b44`.
- SHA-256 del `utils.py` de CVG-Text realmente importado:
  `18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597`.

### Consultas de desarrollo observadas

| Query | Top-1 | Score coseno |
|---|---|---:|
| `madrid-dev-es-001`: «Una plaza urbana rodeada de edificios y calles estrechas» | `...R0008_C0004` | 0,24788210 |
| `madrid-dev-en-001`: “A dense city block with narrow streets and many buildings” | `...R0008_C0004` | 0,18201816 |
| `madrid-dev-es-002`: «Veo una avenida amplia cerca de una zona verde» | `...R0004_C0008` | 0,23069473 |

Los JSON completos permanecen bajo `results/generated/f4/`, fuera de Git. La
consulta `madrid-dev-es-001` se repitió con los embeddings persistidos y produjo
el mismo ranking, scores y coordenadas; solo cambió la telemetría temporal.

Estos resultados demuestran ejecución y reutilización del índice exacto, no
acierto geográfico ni generalización. No existe ground truth para estas frases y
los scores no son probabilidades. D007, D013 y D016 permanecen abiertas.

## F4.2: galería completa F1 de 50 m

### Artefactos y ejecución

- Selección: `f4-full-50m-gallery-v1`, 253 candidatos en orden del manifest F1.
- Cobertura Geofabrik previa: 253 cubiertos, 0 sin cobertura.
- Bundle visual:
  `f4-madrid-visual-sha256-15310268e0fed30180085c7ec1f14fce696c4ba94e83bf9727970451cc82f564`.
- Manifest visual SHA-256:
  `a31724ab8a5f8f9beb30f81fe50a36489214f898ec25ac8ad93f839871b90996`.
- Imágenes: 253 PNG válidos, 52.222.622 bytes en total.
- Render limpio: 253 renders, 0 hits, 355,39 s.
- Reanudación: 0 renders, 253 hits, mismo ID, 164,67 s.
- Bundle de embeddings:
  `f4-madrid-embeddings-sha256-199dae0e3eb38b206004557f20fae0ef98f620621458fc64c2dfa3f7ef7f84c1`.
- Matriz: `(253, 768)`, `float32`, normalizada L2, 777.344 bytes.
- Extracción GPU observada: 16,52 s.

Las tres consultas se redactaron como sondas cualitativas en inglés; no se
derivan de un dataset con coordenada verdadera y no constituyen evaluación.

| Query | Top-1 | Score coseno | Coordenada WGS84 |
|---|---|---:|---|
| `A large urban square surrounded by buildings and narrow streets` | `...R0013_C0012` | 0,21134724 | 40,4180647717; -3,7016966714 |
| `A broad avenue next to a green park` | `...R0012_C0013` | 0,20875248 | 40,4176179232; -3,7011026735 |
| `A dense block with a major road intersection and many buildings` | `...R0002_C0003` | 0,21027139 | 40,4130778027; -3,7069487074 |

Los JSON canónicos permanecen fuera de Git en
`results/generated/f4/madrid-f42-final-en-001.json`,
`madrid-f42-final-en-002.json` y `madrid-f42-final-en-003.json`. Todos
referencian el bundle final `199dae0e...`, declaran `gallery_count: 253`,
`ranking_method: exhaustive_cosine` y el mismo checkpoint. El archivo
`madrid-f42-final-en-001-repeat.json` repite la primera consulta y conserva el
mismo ranking y scores. Las puntuaciones no son probabilidades ni prueban que el
candidato sea geográficamente correcto. D007, D013 y D016 permanecen abiertas.

## F4.3: infraestructura de evaluación

El borrador `madrid-f43-draft-v1` contiene tres sondas técnicas de F4.2 en la
partición `development`. Ninguna tiene coordenada de referencia verificada:

```text
consultas: 3
rankings reales disponibles: 3
referencias validadas: 0
referencias evaluables: 0
metrics_available: false
```

El evaluador produjo localmente:

```text
f4-madrid-evaluation-sha256-627b2b29155d2762b096771f895aaaaa5af88f298353c3babfd75d271eca7b79
```

Los tres rankings Top-5 quedan fijados por SHA-256, pero ninguno está preparado
para Recall@10. Recall@1/5/10, errores y GeoRecall permanecen `null`; no se
transformó ausencia de datos en ceros. Las pruebas sintéticas cubren posiciones exactas 1, 5 y 10,
ausencia de Top-K, Haversine, huecos F1, bordes, referencias pendientes y
contaminación entre particiones. Sus resultados validan software y no son
rendimiento de CrossText2Loc.

## F4.4: galería 25 m y comparación con 50 m

### Galería y embeddings

```text
selección: f4-full-25m-gallery-v1
candidatos: 1.115
visual: f4-madrid-visual-sha256-ebe6c91b8ed5600d65c3021a53c768d6e65545777efda92d7b171f705a0d42e9
embeddings: f4-madrid-embeddings-sha256-2874609b95005b65823ce6efb5b7888b9d1500b7ec2f6ba301dfc3083cb56c2a
```

- 1.115/1.115 footprints cubiertos y PNG validados.
- 231.485.372 bytes de PNG.
- Render limpio: 989,67 s; 1.115 renders y 0 hits.
- Repetición: 170,58 s; 0 renders y 1.115 hits.
- Embeddings: `(1115, 768)`, `float32`, finitos y L2.
- Generación GPU: 46,88 s; repetición con el mismo ID.

### Top-10 comparativo

| Consulta | Top-1 25 m | Score | Top-1 50 m | Score | Distancia entre Top-1 |
|---|---|---:|---|---:|---:|
| Plaza urbana y calles estrechas | `...R0027_C0026` | 0,21502331 | `...R0013_C0012` | 0,21134724 | 39,46 m |
| Avenida amplia junto a parque | `...R0012_C0028` | 0,20504767 | `...R0012_C0013` | 0,20875248 | 315,27 m |
| Bloque denso e intersección principal | `...R0004_C0007` | 0,19638419 | `...R0002_C0003` | 0,21027139 | 17,67 m |

Los ranking sets son `e83d1f82...` para 25 m y `d803e6f3...` para 50 m. Las
ejecuciones F4.3 son `4d9b2494...` y `0c947675...`, respectivamente, ambas con
tres Top-10 listos y cero referencias validadas. La comparación técnica es
`1fc6e96d...`. Ambas ramas usan los mismos textos,
checkpoint, encoder y perfil visual, pero galerías de tamaños distintos. F4.3
acepta los dos Top-10 y registra cero referencias validadas; por tanto Recall,
GeoRecall y errores empíricos continúan no disponibles. No se infiere mejora o
empeoramiento a partir de estos tres ejemplos.

## F4.5: estabilidad lingüística controlada

El query set `0f202067...` contiene tres anchors y 24 variantes técnicas:
paráfrasis, sinónimos, expansión, acortamiento, eliminación, ambigüedad,
contradicción y traducción al español. Se ejecutaron 27 Top-10 sobre cada
galería, sin ground truth.

```text
ranking set 50 m: 2f400901...
ranking set 25 m: 6d3bd2f0...
informe 50 m: 2421b0fc...
informe 25 m: 923677b8...
```

| Galería | Relación | n | Top-1 igual | Jaccard@10 | Distancia de salida Top-1 |
|---|---|---:|---:|---:|---:|
| 50 m | Equivalencia aproximada | 12 | 0,167 | 0,184 | 314,9 m |
| 50 m | Pérdida de información | 9 | 0,000 | 0,067 | 387,6 m |
| 50 m | Cambio semántico | 3 | 0,333 | 0,578 | 192,5 m |
| 25 m | Equivalencia aproximada | 12 | 0,000 | 0,085 | 434,5 m |
| 25 m | Pérdida de información | 9 | 0,000 | 0,006 | 484,6 m |
| 25 m | Cambio semántico | 3 | 0,667 | 0,356 | 37,2 m |

Las tres traducciones ES no conservaron Top-1. Su Jaccard@10 medio fue 0,055 en
50 m y 0,000 en 25 m. Esto no mide precisión del español: son tres sondas
controladas, sin ubicación verdadera y con checkpoint de Nueva York.

Los batches tardaron 8,29 s en 50 m y 10,28 s en 25 m, incluida una carga de
modelo por galería. `geographic_accuracy_available` permanece `false`.

## F4.6: runtime residente para el MVP

La prueba real cargó una instancia FP32 del checkpoint y ambas galerías dentro
del mismo proceso. La primera petición Top-10 multigalería codificó el texto una
vez y produjo exactamente los mismos candidatos y scores que F4.4.

```text
inicialización: 5.571,25 ms
primera consulta multigalería: 154,19 ms
CUDA asignada tras carga: 1.712.462.336 B
CUDA reservada tras carga: 1.772.093.440 B
pico de primera consulta tras reset post-carga, asignado: 1.741.103.104 B
pico de primera consulta tras reset post-carga, reservado: 1.803.550.720 B
```

Se confirmó repetición idéntica, tres codificaciones para tres peticiones
multigalería, consulta en español, dos matrices residentes y rechazo después de
cerrar el runtime. El informe local `results/generated/f4/f46-smoke-final.json`
permanece fuera de Git. Estas medidas no son un SLA ni métricas de precisión.

## MVP.1: smoke HTTP interno

La API FastAPI se ejecutó en la imagen ARM64/CUDA con un único worker Uvicorn.
El puerto 8000 estaba ocupado por un servicio ajeno y se utilizó temporalmente
`127.0.0.1:18000`, sin detenerlo.

El smoke de pila automatizado verificó un único proceso Uvicorn, liveness,
readiness, capabilities, consultas Top-10 de ambas galerías, multigalería,
repetición, paridad con F4.4, request ID y errores 422/404. La primera consulta
multigalería tardó 149,43 ms. SIGTERM cerró el lifespan y no quedó contenedor
residual.

## MVP.2: integración frontend real

Se ejecutó Vite en `127.0.0.1:5173` con proxy hacia MVP.1 en el puerto temporal
18000. Una petición española enviada por `/api/v1/retrievals` devolvió cinco
candidatos reales de 50 m; otra devolvió Top-3 de 25 m y su repetición produjo
exactamente los mismos candidatos y scores. La API mantuvo un único proceso
Uvicorn y ambos servicios se detuvieron sin residuos.

Los tests Node y la build Vite pasaron. El browser-check con API fake y Leaflet
no pudo ejecutarse porque la PGX no dispone de Chrome/Chromium ni `CHROME_PATH`;
no se presenta como validación visual superada.

## MVP.3: despliegue integrado y browser-check ARM64

El 19 de octubre de 2026 se desplegó la aplicación mediante
`compose.mvp.yaml`. Nginx sirvió la build estática y redirigió `/api` a FastAPI
en la red Compose; solo el frontend se publicó en loopback. La imagen API
`crosstext2loc-gb10:ngc26.02` cargó un único runtime y Uvicorn ejecutó un worker.

```bash
MVP_HTTP_PORT=18080 scripts/smoke_mvp3_stack.sh
```

El smoke verificó healthchecks, mismo origen, errores 422/404, repetibilidad,
shutdown y ausencia de contenedores residuales. Chromium 155 se instaló dentro
de una imagen Debian ARM64 aislada, sin modificar el sistema operativo host.
Pasaron tanto la prueba visual con API simulada como el recorrido real:

```text
Chromium → Nginx → FastAPI → CrossText2Loc GB10 → Top-K → Leaflet
```

Resultados técnicos de la consulta española utilizada por el smoke:

| Galería | K | Top-1 | Score coseno |
|---|---:|---|---:|
| 50 m | 5 | `...S050_L050_R0013_C0009` | 0,2834689915 |
| 25 m | 3 | `...S025_L025_R0019_C0013` | 0,2912742496 |

La repetición conservó exactamente IDs, orden, scores y coordenadas. Esto
demuestra integración y determinismo, no precisión geográfica: la consulta no
dispone de una posición real validada. El informe local se conserva en
`results/generated/mvp3/stack-smoke.json`, fuera de Git. La operación completa
se documenta en [MVP.md](MVP.md).

El check HTTP bilingüe histórico reutilizó los tres pares inglés-español de
F4.5 sobre ambas galerías. Las 12 peticiones finalizaron y ninguna de las seis
comparaciones conservó Top-1. El solapamiento Top-10 fue 0 en cuatro casos, 1 en
parque/50 m y 2 en intersección/50 m. El informe local
`results/generated/mvp3/bilingual-check.json` registra estabilidad de salida,
no accuracy ni superioridad de un idioma. Procedimiento e interpretación:
[PHASE4_LINGUISTIC_ROBUSTNESS.md](PHASE4_LINGUISTIC_ROBUSTNESS.md#check-http-histórico-del-mvp).

## F5.1: contrato y plantilla de variantes textuales

F5.1 añadió un sidecar content-addressed ligado al dataset F4.3 para registrar
topónimos, orientación opcional y cuatro variantes textuales. La ejecución de
validación utilizó:

```bash
.venv-geo/bin/python scripts/validate_f5_textual_variants.py \
  --dataset config/madrid_f51_textual_variants_template.json \
  --source-query-dataset config/madrid_f43_query_dataset_draft.json
```

Resultado observado de la plantilla:

```text
observaciones F5.1: 0
ground truths validados: 0
comparaciones emparejadas listas: 0
precision_metrics_available: false
osm_preselection_status: standby_pending_tutor_decision
```

Esto valida contrato, identidad, referencia F4.3 y herramientas; no constituye
un dataset recogido, no ejecuta CrossText2Loc y no aporta métricas. No se
generaron traducciones ni descripciones cartográficas artificiales.

La suite específica F5.1 completó 14 tests y la regresión Python completa 308
tests. También pasaron el JSON Schema Draft 2020-12, el CLI de plantilla, los 8
tests Node y la build Vite. Checkpoint y manifests de embeddings conservaron sus
hashes. El MVP alcanzó readiness sin cambios de API, runtime o Compose.

## F5.2: transformación textual y comparación exploratoria

La inspección inicial no encontró un snapshot Hugging Face de `Qwen/Qwen3-8B`.
Se observaron modelos distintos (`Qwen3.8-27B`, Qwen2.5-7B-AWQ y un artefacto
Ollama `qwen3.8`), que no se usaron como sustitutos. En ese incremento inicial no
se descargaron pesos ni se ejecutó inferencia Qwen real; F5.2b, documentada a
continuación, resolvió posteriormente ese bloqueo con autorización expresa.

La ficha pública consultada declaró revisión
`b968826d9c46dd6066d109eabc6255188de91218`, 8,2B parámetros, licencia
Apache-2.0 y soporte non-thinking. Estos metadatos no sustituyen los hashes del
snapshot que finalmente se autorice.

El smoke técnico se ejecutó con dobles deterministas:

```bash
.venv-geo/bin/python scripts/smoke_f52_fake.py
```

Resultado:

```text
technical_fake_only: true
real_qwen_inference: false
rankings independientes: 8
comparaciones emparejadas: 6
geographic_accuracy_available: false
```

El smoke valida prompts, placeholders, artefactos, rankings inyectados y métricas
descriptivas. No valida Qwen, CrossText2Loc real ni precisión geográfica.

La suite F5.2 completó 11 tests específicos y la regresión Python completa 319
tests. También pasaron los tres JSON Schema F5, los 8 tests Node, la build Vite y
readiness del MVP. Checkpoint y manifests de embeddings conservaron sus hashes.

## F5.2b: Qwen3-8B real en PGX GB10

Se descargó exclusivamente `Qwen/Qwen3-8B` en la revisión
`b968826d9c46dd6066d109eabc6255188de91218` fuera de Git. Los cinco shards BF16
suman 16.381.470.720 bytes y sus SHA-256 coinciden con los OIDs publicados.

Dos ejecuciones completas en GB10 produjeron 18/18 textos y hashes idénticos. Los
tiempos de carga fueron 82,04 s y 89,28 s; la generación media fue 1,27 s por
variante y el pico CUDA asignado 16.425.854.976 B. Tras cerrar, la memoria CUDA
asignada quedó en 8.519.680 B y la reservada en 20.971.520 B.

Una revisión humana explícita aprobó las 18 variantes técnicas. CrossText2Loc
generó 48 rankings Top-10 y 36 comparaciones emparejadas sobre ambas galerías.
El informe declara `geographic_accuracy_available: false`; no se calculó Recall
ni error geográfico. Los artefactos completos permanecen en
`results/generated/f5/f52/`, fuera de Git. Véase
[PHASE5_TEXT_TRANSFORMATION.md](PHASE5_TEXT_TRANSFORMATION.md).

## F5.3: extracción geográfica estructurada real

Se implementaron schemas, extractor desacoplado, parser JSON, validación de
evidencia/semántica, provenance, identidad y comparación entre variantes. El
smoke fake cubrió diez casos y produjo 10/10 extracciones válidas.

Qwen3-8B real se ejecutó en tres campañas de diez sondas técnicas sin ground
truth. La campaña inicial produjo 1/10 válida; el reintento explícito 0/10; y el
prompt con mapa índice-caracter 0/10. Los errores principales fueron spans
incorrectos, formato de negaciones/ambigüedades, referencias inexistentes y
frames incompatibles. No se repararon salidas ni se relajó el contrato.

Una muestra se repitió dos veces: raw JSON y SHA-256 idénticos, pero ambas salidas
fueron rechazadas. La inferencia es reproducible para esa muestra, aunque la
calidad contractual sigue siendo insuficiente. Accuracy permanece no disponible.
Detalles: [PHASE5_GEOGRAPHIC_EXTRACTION.md](PHASE5_GEOGRAPHIC_EXTRACTION.md).

## F5.3b: generación guiada y variante inglesa cartográfica

Se diagnosticaron de forma reproducible las tres campañas F5.3 históricas. Sus
30 records acumularon 16 issues estructurales y 42 semánticos; 39 fueron spans
incorrectos. Los artefactos históricos se conservaron sin cambios.

Se compararon tres estrategias reales con `Qwen/Qwen3-8B`, revisión
`b968826d9c46dd6066d109eabc6255188de91218`, un intento, 512 tokens, seed 0 y
non-thinking:

| Estrategia | JSON válido | Estructura válida | Contrato final | Media por caso |
|---|---:|---:|---:|---:|
| Baseline F5.3 | 10/10 | 6/10 | 1/10 | 15.881,92 ms |
| Evidencia literal y offset determinista | 10/10 | 5/10 | 4/10 | 11.575,19 ms |
| LM Format Enforcer 0.11.3 + evidencia literal | 8/10 | 6/10 | 5/10 | 18.493,57 ms |

Dos salidas guiadas quedaron truncadas al alcanzar 512 tokens. Persistieron
errores semánticos y de referencias; la integración automática continúa
bloqueada.

El contrato textual v2 añadió `en_cartographic` sin modificar v1. CrossText2Loc
produjo 60 rankings Top-10. `en_cartographic` obtuvo acuerdo Top-1 0,000,
Jaccard@10 0,079 y distancia Top-1 media 328,2 m frente a `es_original`. Son
métricas de estabilidad sin ground truth. La extracción guiada sobre las cinco
variantes produjo 15/30 records válidos, 3/6 para cada tipo; no se observó ventaja
de `en_cartographic`. El resumen permanece fuera de Git en
`results/generated/f5/f53b/`.

## F5.4: auditoría de Ground Truth y plantilla

La auditoría de F4.3/F5 no encontró observaciones `human_in_situ` ni referencias
geográficas `validated`. Los únicos textos disponibles son tres sondas técnicas
F4.3 y fixtures de desarrollo sin GT. No se ejecutó una evaluación de precisión
ni se publicaron Recall/error de Madrid.

Se materializó la plantilla F5.4 contra los catálogos reales:

```bash
.venv-geo/bin/python scripts/prepare_f54_ground_truth_template.py \
  --output results/generated/f5/f54/ground-truth-template.json
```

Resultado:

```text
observation_count: 0
validated_count: 0
pending_count: 0
geographic_evaluation_ready: false
```

El artefacto permanece fuera de Git. Los manifests auditados contienen 1.115
candidatos de 25 m y 253 de 50 m. La infraestructura y métricas se verificaron
con fixtures sintéticos identificados exclusivamente como tests de software.
Procedimiento: [PHASE5_GEOGRAPHIC_EVALUATION.md](PHASE5_GEOGRAPHIC_EVALUATION.md).

## F5.5: snapshot Panoramax y cola piloto — vía sustituida

Se consultó el catálogo federado Panoramax sobre D004 y se congelaron los bytes
reales de la respuesta:

> Registro histórico: F5.6 eliminó el script de adquisición y esta orden ya no
> forma parte del flujo activo reproducible desde `main`.

El procedimiento quedó fijado en el commit histórico `ec1f4ae`; F5.6 retiró el
script de adquisición del flujo activo.

Resultado:

```text
items: 10
colecciones: 2
thumbnails descargados: 5
pending: 5
approved: 0
rejected: 0
```

Asignación geométrica: 25 m produjo 6 `accuracy_insufficient` y 4
`accuracy_unavailable`; 50 m produjo 1 `assigned`, 3
`accuracy_insufficient`, 2 `outside_catalog_coverage` y 4
`accuracy_unavailable`. No se ejecutó CrossText2Loc ni se generaron descripciones
o variantes. El snapshot de 456 KiB y la galería HTML permanecen fuera de Git.
El snapshot válido es
`f55-panoramax-inventory-sha256-0664a7bdcb06c84d46dc81b03f8ea9f468da2bab7ac695b3f7b9ce523ca19e89`,
con raw SHA-256
`67882b891ac6a6523ea93ba1d8a3e99a047b4cbf7a4c6354a87483b7187b2d1a`.
Un intento anterior quedó invalidado por identidad tras detectar aliasing y no se
usa como resultado.
La migración y las limitaciones vigentes se documentan en
[PHASE56_STREETVIEW_DOCUMENTARY.md](PHASE56_STREETVIEW_DOCUMENTARY.md).

## F5.5b: revisión visual y cola complementaria — vía sustituida

La revisión manual comunicada por el responsable se materializó en un contrato
Panoramax v2 sin modificar la aprobación GT:

> Registro histórico: los contratos y scripts Panoramax fueron retirados del
> flujo activo por D073; no ejecutar esta vía en nuevas campañas.

```text
suitable: 1
limited: 2
unsuitable: 2
GT pending: 5
GT approved: 0
GT rejected: 0
```

La única imagen `suitable` conserva una descripción española propuesta pendiente
de revisión final y asignaciones `accuracy_insufficient` en 25 m/50 m. Una imagen
`unsuitable` tiene celda 50 m `assigned`, demostrando que calidad visual y
asignación geométrica son dimensiones independientes.

Los cinco items restantes se publicaron como segunda cola, con cinco thumbnails
y estado visual/GT `pending`. Ninguno mejora automáticamente la cobertura exacta:
tres tienen precisión declarada pero asignaciones insuficientes o fuera de
cobertura y dos no declaran precisión. Los artefactos permanecen fuera de Git en
`results/generated/f5/f55b/`. El procedimiento histórico está en `85fd35b`; la
vía vigente se documenta en
[PHASE56_STREETVIEW_DOCUMENTARY.md](PHASE56_STREETVIEW_DOCUMENTARY.md).

## F5.5c: benchmark `synthetic_osm`

La segunda cola Panoramax quedó revisada con 1 `suitable`, 3 `limited` y 1
`unsuitable`. El total de diez imágenes es 2/5/3 respectivamente; los diez GT
siguen `pending` y no se importaron a F5.4.

F5.6 retiró posteriormente Panoramax del flujo activo; estos resultados se
conservan solo como historial experimental.

Se materializó un benchmark OSM separado:

```bash
.venv-geo/bin/python scripts/build_f55c_synthetic_osm_benchmark.py \
  --count 40 --seed 55 --minimum-spacing-m 70 \
  --output-root results/generated/f5/f55c-final
```

Resultado:

```text
observaciones: 35
development: 24
evaluation: 11
bloques espaciales: 23
separación mínima: 70,69 m
media de entidades/relaciones: 3,77
review pending: 35
```

Las 35 posiciones están `assigned` en 25 m y 50 m por construcción sintética.
Las evidencias se revalidaron contra F3. Se solicitaron 40, pero con 80 m solo se
obtuvieron 25; se adoptó 70 m, el mayor umbral ensayado que superó el mínimo de
30. No se rellenó la muestra. Benchmark final:
`f55c-synthetic-osm-sha256-bf7aea13116cda8e027343535f0a6d2de3bd6582aa09c6a65d1f14e9b24873c2`.

Esta era la situación al congelar el benchmark. Posteriormente se ejecutó una
campaña exploratoria separada, sin aprobar las 35 observaciones: Qwen3-8B generó
140/140 derivados, la auditoría admitió 175/175 textos y CrossText2Loc produjo
350/350 rankings exhaustivos. El resultado
`f55c-exploratory-evaluation-sha256-ad492e0d6d33e1edd1db092303470aff59685de600d71fb6eb8f2bf2e22b2fe8`
declara `synthetic_osm`, `real_ground_truth=false`, cero casos oficiales y no se
agrega con F5.4 o F5.7. Detalles y métricas:
[PHASE5_SYNTHETIC_OSM_BENCHMARK.md](PHASE5_SYNTHETIC_OSM_BENCHMARK.md#evaluación-exploratoria-provisional-posterior).

## F5.6: Street View documental local

Se verificaron inicialmente cinco PNG locales. SV-02 se confirmó fuera de D004 y
de ambas coberturas, por lo que se retiró del dataset activo y se eliminó su PNG;
URL, panorama y coordenadas permanecen como `SV-EXCLUDED-01`. Las antiguas
SV-03/04/05 se renumeraron de forma continua a SV-02/03/04 conservando IDs
históricos. Se materializó:

```text
f56-streetview-documentary-sha256-575695ca55793d6077f9a464cfb53b61366871c7e721d9b0a3fe60e3d253be9a
```

Resultado:

```text
observaciones: 4
dentro de D004 por coordenada de enlace: 4
excluidas antes del dataset: 1 (SV-02)
descripciones formalmente revisadas: 0
Recall exacto elegible: 0
variantes generadas: 0
rankings: 0
```

SV-01/03/04/05 tienen asignación puntual `assigned` en ambas galerías, pero la
incertidumbre posicional es desconocida; no se presenta como celda GT validada.
SV-02 excedía D004 en 16,22 m, la cobertura 25 m en 29,29 m y la cobertura
50 m en 54,33 m. No se ejecutaron Qwen ni CrossText2Loc. Procedimiento:
[PHASE56_STREETVIEW_DOCUMENTARY.md](PHASE56_STREETVIEW_DOCUMENTARY.md).

Tras completar F5.9 H01–H10 se retiraron las cuatro capturas PNG locales y el
HTML de revisión que dependía de ellas. No participan en H01–H10 ni eran
necesarias para reproducir los rankings ya congelados. Se conservan el dataset
F5.6, hashes, URLs, panorama IDs, asignaciones y artefactos F5.7 para interpretar
los resultados históricos sin afirmar que las imágenes continúan disponibles.

## F5.7: Qwen y evaluación aproximada Street View

Se adaptó el dataset F5.6 canónico `575695ca...` a F4.3/F5 v2 sin incluir
coordenadas en las entradas. Qwen3-8B real, revisión `b968826d...`, produjo 16/16
derivados; los controles automáticos admitieron las 20 variantes. CrossText2Loc
con pesos congelados generó 40/40 Top-10 sobre las galerías 25 m y 50 m.

El Recall@1/5/10 de celda aproximada fue 0 en todas las combinaciones. El
GeoRecall@10 a 100 m estuvo entre 0,50 y 0,75, y el error Top-1 medio entre
276,43 m y 420,02 m. Son cuatro coordenadas de enlace con incertidumbre
desconocida, no métricas oficiales F5.4 ni evidencia de superioridad. Detalles:
[PHASE57_EXPERIMENTAL_EVALUATION.md](PHASE57_EXPERIMENTAL_EVALUATION.md).

Una segunda ejecución CrossText2Loc conservó Top-10 y scores idénticos y añadió
latencias por fila. La mediana de retrieval quedó entre 6,37 y 8,13 ms; la media
de `es_original` incluye calentamiento inicial. El informe final con manifest v2
está en `results/generated/f5/f57-final-v3/`.

## F5.9: H01/H02 con referencias Street View

Se materializaron dos descripciones humanas, sus traducciones inglesas aportadas
por el responsable y ocho transformaciones Qwen3-8B reales. Marcador y panorama
se conservaron por separado; el panorama se utilizó como referencia experimental
de incertidumbre desconocida y nunca entró en Qwen o retrieval.

Ambas coordenadas están dentro de D004. H01 queda fuera de la cobertura efectiva
de las celdas completas en ambas galerías, por lo que solo admite Haversine y
GeoRecall. H02 queda `assigned` en 25 m y 50 m. CrossText2Loc produjo 24/24
rankings para seis controles por caso y dos galerías.

El inglés humano mejoró H01, pero empeoró H02 frente al español. Qwen reprodujo
solo parte de esas tendencias y no mostró una mejora inglesa consistente. La
evaluación se identifica como
`f59-exploratory-evaluation-sha256-3dabf819cfa2ba78e3b8b859683c4e70d060a462f888addf3178261d15a5e8ac`.
Detalles: [PHASE59_HUMAN_STREETVIEW_EXPERIMENT.md](PHASE59_HUMAN_STREETVIEW_EXPERIMENT.md).

La ampliación H03–H10 añadió ocho descripciones orientadas, 32 transformaciones
Qwen y 80 rankings. Todas las relaciones y los nombres protegidos superaron la
auditoría; la traducción convencional modificó un nombre, registrado aparte. En
el agregado común H01–H10, `es_original` lideró o empató GeoRecall@10 a 50 m en
ambas galerías. Las variantes inglesas alcanzaron 0,60 a 100 m solo en la galería
de 50 m y empeoraron en 25 m. No se seleccionó variante definitiva.

## F5.10: consolidación post hoc

Sin ejecutar modelos se recalcularon métricas H03–H10 y H01–H10 desde candidatas
individuales, incluyendo numeradores, denominadores, GeoRecall@1, Recall@1,
rangos y transiciones pareadas. La auditoría detectó que SV-02/H10 reutilizan el
mismo panorama y que SV-03/H03 pertenecen al mismo entorno inmediato; F5.7 no se
trata como muestra independiente.

`es_original` lideró o empató GeoRecall@10 a 50 m. `en_cartographic` quedó como
candidata Qwen para una futura validación, no como default aprobado. Resultado:
`f510-consolidation-sha256-c4be6f6577be7403f419396a8f1953d25315a6afb3945a049c2d2ff9c4e81a22`.
Detalles: [PHASE510_METRIC_CONSOLIDATION.md](PHASE510_METRIC_CONSOLIDATION.md).

## Evaluación independiente H11–H25

Se congelaron 15 descripciones humanas nuevas con reparto aleatorio 5/5/5 en
sencilla, intermedia y compleja. H16 se identificó como fotografía interior. Las
15 referencias están dentro de D004 y asignadas en ambas galerías, sin
solapamientos ≤25 m ni panoramas repetidos respecto de F5.7/H01–H10.

Qwen produjo 15/15 `en_cartographic` y CrossText2Loc generó 60/60 rankings. En
exteriores, GeoRecall@10 a 50 m pasó de 3/14 a 5/14 en 25 m y de 3/14 a 8/14 en
50 m. H16 empeoró con Qwen en ambas galerías. El resultado
`h11-h25-evaluation-sha256-952d33d7312f5e418bf43ccbdba4277800653b36a77f5bd026e22b85473502bf`
aporta evidencia favorable pero no resuelve D076 por incertidumbre de referencia,
revisión visual pendiente y regresiones individuales. Detalles:
[PHASE_H11_H25_EVALUATION.md](PHASE_H11_H25_EVALUATION.md).

## F5.11: MVP experimental 2 × 2

Se implementó un contrato Atlas v2 que exige exactamente una galería 25/50 m y
un modo Sin LLM/Con LLM. Sin LLM no invoca Qwen; Con LLM ejecuta una única
transformación `en_cartographic`, valida su salida y realiza un único ranking
Top-10. No existe fallback, fusión ni ejecución multigalería.

Los cuatro caminos pasan tests con dobles y el frontend Vite compila. El smoke
host inicial no pudo arrancar por entornos separados, por lo que se construyó la
imagen unificada `crosstext2loc-gb10:f511` con Transformers 5.9.0. El smoke
conjunto cargó ambos modelos y alcanzó un pico CUDA asignado de 18.141.917.696 B.
Después, el smoke integrado real validó las cuatro combinaciones mediante
Nginx/FastAPI/GPU/Leaflet y Chromium ARM64. D076 permanece pendiente porque esta
validación es funcional, no evidencia de superioridad científica.

## Smoke aislado Qwen3-VL-2B con Mapillary

El 23 de octubre de 2026 se ejecutó un smoke local, sin servidor, GT, reranking
ni CrossText2Loc residente. Se usó `Qwen/Qwen3-VL-2B-Instruct` en la revisión
autorizada `89644892e4d85e24eaac8bacfd4f463576704203`; no se descargó el 4B. El
peso `model.safetensors` mide 4.255.140.312 B y tiene SHA-256
`7de1838c87a5349b016c26a1c3f7d2bc400a3d485f95ef39a7059ffd734977a0`.

La muestra se fijó antes de inferencia con tres fotografías ya anotadas: una
`useful`, una `partially_useful` y una `not_useful`. El request recibió solo la
descripción española, un `candidate_id` opaco y la imagen. Las anotaciones
humanas se unieron después para la comparación.

| Medida | Resultado |
|---|---:|
| JSON contractuales | 3/3 |
| Acuerdo ordinal con utilidad humana | 1/3 |
| Carga del modelo | 26,57 s |
| Ejecución total | 34,83 s |
| Inferencia por imagen | 3,99 / 2,63 / 1,51 s |
| Pico CUDA asignado | 4.479.027.712 B |
| Pico CUDA reservado | 4.513.071.104 B |
| Pico RSS | 5.357.838.336 B |
| Espacio libre posterior | 9.297.989.632 B |

El contrato técnico fue viable, pero la revisión cualitativa detectó
sobreafirmaciones. El modelo declaró visibles una inmobiliaria y una tienda que
la anotación humana marcó como no verificables, y clasificó como
`partial_match` una fotografía humana `not_useful`. Por tanto, el smoke no
autoriza Fase 3, reranking ni integración. El resultado local está en
`results/generated/mapillary/qwen3-vl-2b-isolated-smoke/result.json`, SHA-256
`7d1d12b9cc3e0556cd8d834c4c0dd4b9fa781fa1616677260f41aa2f7b0e1bdb`.

La evaluación de desarrollo posterior aplicó un prompt conservador distinto a
las 24 imágenes. Obtuvo 19/24 JSON válidos, 14/24 acuerdos con un proxy ordinal
explícito, 11/24 imágenes con coincidencias sobreafirmadas y 11/24 con
contradicciones injustificadas. Cinco salidas se truncaron por repetición. Se
adopta la categoría B: apoyo exploratorio con revisión humana, sin integración ni
reranking. Detalles:
[PHASE_QWEN3_VL_2B_CONSERVATIVE_EVALUATION.md](PHASE_QWEN3_VL_2B_CONSERVATIVE_EVALUATION.md).

## CrossText2Loc NewYork-mixed OSM en GB10

### Objetivo y resultado

Reproducir la evaluación oficial de CrossText2Loc con el checkpoint
NewYork-mixed OSM y los datos originales, exclusivamente en inferencia. La
secuencia D0-D5 terminó el 5 de octubre de 2026 con estado **REPRODUCIDO**.

| Etapa | Estado | Comprobación |
|---|---|---|
| D0 | PASS | Runtime NVIDIA, driver y GB10 visibles dentro del contenedor. |
| D1 | PASS | PyTorch NGC 26.02 ejecutó CUDA en GB10 `sm_121`. |
| D2 | PASS | Modelo, checkpoint y 1200 muestras validados en CPU. |
| D3 | PASS | Modelo FP32 completo transferido una vez a `cuda:0`. |
| D4 intento 1 | FAIL operacional | Git rechazó el mount por `dubious ownership`; no se construyó el modelo ni se ejecutó CUDA. |
| D4 retry | PASS | Una pareja real produjo embeddings finitos y normalizados. |
| D5 | PASS | Evaluación oficial completa, 1200/1200 muestras y exit code 0. |

El primer intento D4 se conserva localmente como evidencia de un fallo de
infraestructura, no de CUDA, modelo, checkpoint o preprocessing. El retry usó
una excepción `safe.directory` limitada al proceso Git del contenedor.

### Entorno de referencia v1

- Equipo: Lenovo ThinkStation PGX.
- GPU: NVIDIA GB10, compute capability 12.1.
- Imagen: `crosstext2loc-gb10:ngc26.02`.
- ID: `sha256:9df10d06a947b32d3c4f95601e9f1125073cbc067d76ee9da6f762d7eb254fc2`.
- Base: `nvcr.io/nvidia/pytorch@sha256:8014e4ffc674ae9cc9aecad04b64b29c3d311ed738e54ac3042d2d45690d19e9`.
- Python: 3.12.3.
- PyTorch: `2.11.0a0+eb65b36914.nv26.02`.
- torchvision: `0.25.0a0+1e53952f.nv26.02.44259020`.
- CUDA de PyTorch: 13.1; `CUDA_VERSION=13.1.1.006`.
- CVG-Text: `6910d2747a94fbe985309bde60cd4732bcbbf50f`.
- OpenAI CLIP: `dcba3cb2e2827b402d2701e7e1c7d9fed8a20ef1`.
- Modelo: CLIP ViT-L/14@336, FP32, contexto 300.
- Checkpoint: `long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth`.
- SHA-256: `d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d`.
- Parámetros: 428.115.457; `missing_keys=[]`; `unexpected_keys=[]`.

Esta combinación queda congelada como **REFERENCE ENVIRONMENT v1**. Un cambio
posterior de NGC, CUDA, PyTorch, torchvision o dependencias debe crear una nueva
versión del entorno y no sobrescribir silenciosamente esta referencia.

### Dataset y comando

- `annotation/NewYork/test.json`: 1000 muestras.
- `annotation/NewYork-photos/test.json`: 200 muestras.
- Total: 1200; imágenes ausentes: 0.
- No se utilizó `query.zip`.
- `batch_size=4`, `num_workers=4`, `shuffle=False`.

```bash
python zeroshot.py \
  --version NewYork-mixed \
  --img_type osm \
  --model CLIP-L/14@336 \
  --expand \
  --checkpoint long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth
```

### Resultados D5

Duración total observada: 49,538392479 segundos. Código de salida: 0.

| Subconjunto | Muestras | R@1 | R@5 | R@10 | L@50 | L@100 | L@150 | Desviación media |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Global | 1200 | 59,08 % | 82,75 % | 90,00 % | 62,00 % | 66,75 % | 69,67 % | 0,18 km |
| Panorama | 1000 | 59,30 % | 82,90 % | 90,10 % | 62,40 % | 67,80 % | 70,90 % | 0,17 km |
| Single-view | 200 | 58,00 % | 82,00 % | 89,50 % | 60,00 % | 61,50 % | 63,50 % | 0,23 km |

El R@1 global observado coincide con el 59,08 documentado para este checkpoint
en New York OSM. Los demás valores se registran como resultados observados de
esta ejecución y no se extrapolan a Madrid.

### Protocolo y limitación

`evaluate.py` extrae la coordenada ground truth de cada consulta, calcula las
distancias a la galería, selecciona los 100 candidatos más cercanos y solo
entonces los ordena mediante CrossText2Loc. Por tanto, esta reproducción oficial
no es una búsqueda global independiente del ground truth.

Los experimentos futuros se separarán en:

- A: reproducción oficial, GT → 100 vecinos → CrossText2Loc;
- B: baseline Madrid sobre un catálogo fijado, sin GT en consulta;
- C: propuesta con intención geográfica LLM, preselección OSM determinista,
  `candidate_id`, CrossText2Loc y Top-K, sin GT en consulta.

No se mezclarán las métricas de A, B y C. La documentación completa está en
[CROSSTEXT2LOC.md](CROSSTEXT2LOC.md#resultado-de-la-reproducción-oficial) y el resumen
saneado en
[`results/reproductions/crosstext2loc-newyork-osm-gb10-v1/`](../results/reproductions/crosstext2loc-newyork-osm-gb10-v1/).

## Materialización F3 de Madrid

### Objetivo y entorno

El 14 de octubre de 2026 se materializaron los bundles geométricos F3 para los
manifests F1 de 50 m y 25 m, sin red, imágenes, embeddings ni datos de
evaluación. El código efectivo cubierto por D052 correspondía al commit
`425ac494cf50b26ca14037d4d238550a91ab42f7`, con Python 3.12.3, NumPy 2.5.4,
Shapely 2.1.2 y GEOS 3.13.1 sobre Linux/ext4. El entrypoint F3.8 todavía no
estaba versionado y el worktree contenía cambios locales; por tanto, ese commit
no identifica por sí solo el script operativo usado. No se conserva un hash
histórico verificable de aquellos bytes del entrypoint.

Inputs comunes:

- snapshot F2: `osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141`;
- raw F2: 8.420.815 B, 25.537 nodes, 4.240 ways y 498 relations;
- reglas D049: `way_is_area-v1`, SHA-256
  `cf81018ba820557c59c2c27de7ea6b314009abed040cd11249e94ed1a3a10583`.

### Comandos

Las primeras publicaciones se ejecutaron primero para 50 m y después para 25 m.
Cada comando se repitió después para verificar cache hit. Las rutas históricas
`madrid-*-first.json` fueron reutilizadas accidentalmente y ahora contienen
informes de cache hit, no la evidencia de publicación inicial. Los tiempos de
primera publicación de la tabla proceden de la salida JSON capturada durante
BUILD; esta limitación se conserva explícitamente y esos informes no se
reconstruyen de forma artificial.

El entrypoint corregido exige nombres independientes y publicación no-replace
bajo `results/generated/f3/`, por ejemplo `*-publish.json` y
`*-cache-hit.json`. La raíz operativa queda fijada mediante un descriptor abierto
sin seguir symlinks y debe existir previamente; cada informe se escribe en un
inode anónimo `O_TMPFILE` y
se enlaza sin reemplazo desde su descriptor. La trazabilidad se captura al
inicio. Un error posterior al hard link distingue un informe no publicado de
uno visible cuya durabilidad no ha podido confirmarse. Los comandos de
verificación conservados son:

```bash
.venv-geo/bin/python -B scripts/materialize_f3_bundle.py \
  --manifest data/processed/catalog/manifest-50m.json \
  --snapshot-dir data/raw/osm/snapshots/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141 \
  --report-json results/generated/f3/madrid-50m-cache-hit.json

.venv-geo/bin/python -B scripts/materialize_f3_bundle.py \
  --manifest data/processed/catalog/manifest-25m.json \
  --snapshot-dir data/raw/osm/snapshots/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141 \
  --report-json results/generated/f3/madrid-25m-cache-hit.json
```

### Resultados observados

| Medida | 50 m | 25 m |
|---|---:|---:|
| Manifest SHA-256 | `ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa` | `a23d3f3b54958661db76914dff9ff40a3f01a133ee86499fb9e4ddf706a49f11` |
| Candidatos | 253 | 1.115 |
| Objetos indexados | 26.546 | 26.546 |
| Asociaciones | 23.808 | 30.118 |
| Objetos multi-cell | 1.349 | 2.235 |
| Relations emitidas | 196 | 210 |
| Members asociados | 945 | 1.058 |
| Apariciones de `candidate_id` en relations | 2.122 | 3.918 |
| Tamaño total | 18.744.138 B | 20.917.604 B |
| Tiempo total, primera publicación | 8,362 s | 10,980 s |
| Pico RSS del proceso | 1.385.760 KiB | 1.385.760 KiB |
| Segunda ejecución | cache hit | cache hit |

IDs publicados:

- 50 m: `f3-madrid-pilot-associations-sha256-5f4af89b9349de792d3a60752a15f227d49b96cdb688a671504e4cf30bf68453`;
- 25 m: `f3-madrid-pilot-associations-sha256-902e8edcd7892c4b9f6a686a6573fb5c15bf19858ecf2ce14d09fb687e9e0ffa`.

Hashes de outputs 50 m:

| Archivo | SHA-256 | Bytes |
|---|---|---:|
| `osm_objects.jsonl` | `c928a1b9a1b43d89d3376395043aca6fe37803f17941823af966ac0049a3e94f` | 10.583.015 |
| `candidate_osm_associations.jsonl` | `6a43797300c40628c55c64e0fd72bde6a86ccebc6614a7883dfcfea637144b20` | 7.810.063 |
| `relation_context.jsonl` | `2e91a080b6da1be95913ad1a630bf14be7194d10fb4225ea348c0ecbb5618897` | 346.556 |
| `provenance.json` | `d637f6ef3f2168f7cdcf52412cd04c94bd0adb199e584f65b34841a4e9fbc7ea` | 4.150 |
| `sha256.txt` | `99982cd5d0357f83ad6c02cec24745fd69e8b93e01eefe1215b53c8e94029f0f` | 354 |

Hashes de outputs 25 m:

| Archivo | SHA-256 | Bytes |
|---|---|---:|
| `osm_objects.jsonl` | `c928a1b9a1b43d89d3376395043aca6fe37803f17941823af966ac0049a3e94f` | 10.583.015 |
| `candidate_osm_associations.jsonl` | `e6073f04ec36e565b972c1bb687273547c855b08c3a26c135f1dcbe2068ae4d3` | 9.852.406 |
| `relation_context.jsonl` | `463061b5273632354a846c0ff053fe940c00a5c67a3be6db9298254dc120fee2` | 477.679 |
| `provenance.json` | `528e2cee3388e6e1f889dd2ab19387ffe5b1e6c5a3e4f4ebc4f3d5c31d5a2da8` | 4.150 |
| `sha256.txt` | `0a898420116658d9983222ac94f823db2a688487e859c1fbd49299f5f51d6ba9` | 354 |

Los cinco archivos de cada bundle superaron la validación integral posterior.
La repetición conservó hashes, tamaños y mtimes. Los informes operativos están
bajo `results/generated/f3/`, fuera del bundle canónico e ignorados por Git. Los
informes históricos conservados registran `git_commit`, pero no el estado sucio
ni el hash del entrypoint; el formato corregido añade ambos campos y su propia
versión, capturados antes de cargar los inputs. El pico RSS es acumulado para el
proceso y no una medición independiente por etapa. Las verificaciones de cache
hit de 50 m y 25 m realizadas después de la publicación se solaparon
temporalmente; esto no alteró los bundles ni sus locks independientes por ID.

## Comparación real A/B H16–H23

El 29 de octubre de 2026 se completó la adquisición e inferencia de la
comparación pareada entre selección adaptativa por cobertura y selección
adaptativa geométrica. Se conservaron los manifests, claims, prompts, pesos,
generación determinista y reranking simétrico congelados. El ground truth se
cargó únicamente después de publicar el ranking final.

- Se descargaron 474 miniaturas Mapillary nuevas y se reutilizaron 37 assets
  históricos: 511 assets físicos, 65.479.795 B y hashes SHA-256 verificados.
- La identidad definitiva por bytes detectó alias entre `image_id`: el plan pasó
  de 9.613 identidades provisionales a 9.594 tareas físicas por modelo. Las
  llamadas nuevas permanecieron en 6.956 por modelo.
- Por modelo se reutilizaron 826 tareas históricas, se ejecutaron 6.956 y 1.812
  se resolvieron como abstenciones de política; no hubo outputs inválidos.
- 2B registró 3.230,96 s de ejecución del plan y 8B 6.108,42 s en su sesión de
  cierre. Estos tiempos no representan todo el tiempo de pared acumulado de 8B,
  porque hubo una sesión anterior interrumpida.
- El ranking congelado tiene ID
  `h16-h23-selector-ranking-set-sha256-5c153de633ed8338c9026d7702991e90bd55fcc50a0dc6551fe9b98845d36eb9`
  y SHA-256
  `598df3d8a62fc7ee3f6f07c8fa0281bebd3ec9f4b9543ef1ec30bf0573275b3f`.
- Ninguna combinación modelo/selector cambió Top-1 ni cruzó la frontera Top-10.
  GeoRecall@1/5/10 fue 0/2 tanto a 50 m como a 100 m antes y después. La
  distancia Top-1 fue 407,42 m para H16 y 196,80 m para H23; media 302,11 m.

La primera sesión 8B fue terminada por el límite temporal de la herramienta, no
por un error del modelo. Durante una reanudación posterior coexistieron dos
procesos sobre el mismo JSONL: el checkpoint conserva 2.616 índices duplicados.
No existen conflictos semánticos: 708 duplicados son idénticos y 1.908 conservan
la misma identidad, estado y veredicto con tiempos distintos. El resultado final
atómico contiene exactamente 9.594 identidades únicas y coincide con la última
versión de cada índice. El JSONL se conserva sin modificar como evidencia, pero
no debe reutilizarse para otra reanudación; el pipeline necesita exclusión mutua
antes de una campaña futura.

Artefactos principales:

| Archivo | SHA-256 |
|---|---|
| `physical-assets.json` | `96abfe5582cb261e6b5bc3e424bfdaaa62c44fb55b2add970da10f924a4940ff` |
| `physical-task-plan.json` | `577f7b5f94e19ea71fa80634fa1d72586a219e8d2da7370441a0d3263202c399` |
| `qwen3-vl-2b-physical-results.json` | `c3f506ccce757d4e1838d583eac9748bfe86a603ca76d5eb010f94b40f5ff209` |
| `qwen3-vl-8b-physical-results.json` | `10bbbe9b07b7a0f5f94899876674a8e3c232ea393169f63e39f6b2a53bae9ff4` |
| `frozen-rankings.json` | `598df3d8a62fc7ee3f6f07c8fa0281bebd3ec9f4b9543ef1ec30bf0573275b3f` |
| `geographic-evaluation.json` | `1c15c6110a873049d8378cdfac98d98dfe414827477a2edf41a03f8b2f7fd7de` |
| `final-report.json` | `7c88871e63c52770253f58536049d5a450384eaaf7c41ec15aeecde7e5f964ed` |

El resultado no apoya promover ninguno de los dos selectores como mejora
geográfica. Solo cubre dos consultas development seleccionadas
retrospectivamente, con referencias de incertidumbre desconocida y desajuste
interior/exterior en H16; no permite una conclusión de generalización.

## Diagnóstico causal y piloto sin nuevas inferencias

El 30 de octubre de 2026 se reutilizaron los outputs congelados H16–H23 para
auditar la fórmula y ejecutar un barrido predefinido de peso positivo
`0/0,1/0,2/0,5/1/2`, sin ground truth. Los pesos altos producen cruces Top-10 y
cambios Top-1, pero su comportamiento varía por consulta, modelo y selector; no se
elige ningún peso con estas consultas development.

Se implementó una variante discriminativa experimental que descuenta soporte
imagen-claim compartido, pondera compatibilidad espacial y combina secuencias
independientes. Con peso 0,2 no cambia Top-1; solo H23 geométrico produce una
entrada Top-10 para 2B y 8B. No se evalúa ese cruce como mejora geográfica ni se
acepta la política hasta calibrarla en H26–H37.

Artefacto:

- `results/generated/mapillary/h16-h23-reranking-diagnostics-v1/diagnostic.json`;
- SHA-256: `27f6487090e1d63c9d70baa7a6d53cd59c6f5ec291ac6d6cc9d7f6a3dcf5608e`;
- inferencias nuevas: 0.

También se añadió exclusión mutua de escritor a los checkpoints JSONL y pruebas
de concurrencia/recuperación. Los checkpoints históricos no se modificaron.

## Fase C H26–H37: preparación y bloqueo previo a VLM

El 30 de octubre de 2026 se aisló H26–H37 sin deserializar registros H38–H61. El
contenedor compartido reservado quedó sellado por SHA-256. Se adquirieron 24
activos de referencia/verificación (13 nuevos, 11 reutilizados), y posteriormente
105 vistas candidate-neutral Top-50 (56 nuevas, 49 reutilizadas). Las imágenes y
secuencias de referencia se excluyeron globalmente del plan VLM.

Las 12 anotaciones proporcionadas por `marcos` se importaron sin rankings ni
salidas VLM: 12 aprobadas y 194 claims aceptados. La fecha humana de revisión se
conserva `null` porque no fue proporcionada. El freeze técnico posterior tiene
SHA-256 `da6ffbd65297fe36812fcd4d9826c836124a5d6998ece2f29e2a7091fdb351ed`.

CrossText2Loc Top-100 `es_original` se congeló antes de abrir referencias:

- ranking ID `h26-h37-top100-sha256-36234fdb3ebc533207bfe89d8da4ad62dc4b1398ce7daac51276306c0f7642b5`;
- SHA-256 `f4afafec2e1820da0d6bb3ba4cb695de9be86802252eeeda4f2cf433f9f771c9`.

Techo de recuperabilidad sobre 12 consultas development:

| Profundidad | Oracle <50 m | Oracle <100 m | Distancia mínima media |
|---|---:|---:|---:|
| Top-50 | 6/12 | 10/12 | 60,77 m |
| Top-100 | 10/12 | 11/12 | 37,35 m |

Top-100 mejora claramente el techo, pero se conserva como variante de
recuperación separada. H33 no tiene candidato <100 m ni siquiera en Top-100.

El piloto Top-50 candidate-neutral contiene 105 assets y 582/600 slots cubiertos.
Su presupuesto provisional 2B es 8.151 tareas físicas, 7.073 llamadas reales y
1.078 abstenciones, unos 3.263 s según la latencia H16–H23. La auditoría IA de
494 pares referencia-candidato produjo 176 escenas diferentes, 318 ambiguas y
cero iguales bajo umbrales conservadores. Su SHA-256 es
`707abd1ffb022db15ce55686c1be4cd6469c26dc66561837720615f6cf07a868`.

El protocolo exige revisión humana de solapamiento. La auditoría IA no la
sustituye y deja `pilot_2b_unblocked=false`; por ello se ejecutaron cero
inferencias VLM, no se calibraron pesos, no se seleccionó política y no se abrió
H38–H61.

## Fase D H26–H37: Qwen3-VL-8B y calibración final

Una directriz posterior fijó Qwen3-VL-8B como único VLM del sistema. La campaña
2B de solapamiento se detuvo tras 276 frames y no se reutilizó. La auditoría
automática alternativa `automated_conservative_overlap_gate_v1` se declaró
explícitamente experimental y no equivalente a revisión humana.

La auditoría de solapamiento Top-50 combinó CLIP, histogramas RGB, dHash y una
comparación pareada Qwen3-VL-8B cerrada. Sobre 494 pares, el 8B clasificó 493
como escenas diferentes y uno como la misma escena. El consenso final retuvo 491
y excluyó tres: una misma escena y dos casos con elementos distintivos
coincidentes. La cobertura pasó de 582/600 a 579/600 slots.

El piloto Top-50 8B completó 8.103 tareas físicas:

- 7.034 inferencias reales;
- 1.069 abstenciones de orientación;
- 0 outputs inválidos;
- 2.413 `supported`, 332 `contradicted` y 5.358 `unverifiable`;
- 10.168,32 s y 18.523.566.080 B de pico RSS.

Antes de abrir referencias se congelaron baseline y ocho políticas, combinando
fórmula original/discriminativa con β `0,1/0,2/0,35/0,5`. La regla global
predefinida seleccionó `original_beta_0.1`: no perdió ninguna consulta, mejoró
Top-1 en H26 por 4,49 m y redujo la media de 382,76 m a 382,39 m. No ganó ningún
hit GeoRecall; la mejora media de 0,37 m es real pero pequeña y solo development.

La variante Top-100 se ejecutó separadamente por su mayor techo oracle. Tras
adquirir 29 imágenes adicionales y reutilizar 105, la auditoría automática
retuvo 931/934 pares. El plan físico tuvo 15.420 tareas: 5.479 reutilizadas del
Top-50, 8.600 inferencias nuevas y 1.341 abstenciones. La ejecución incremental
duró 12.485,37 s y alcanzó 18.554.589.184 B de pico RSS.

Top-100 seleccionó igualmente β=0,1 original y reprodujo exactamente las métricas
Top-50. Ningún candidato cuyo rank CT2L inicial fuera mayor que 50 entró en el
Top-10. Por igual rendimiento y coste superior, Top-100 se descarta como política
final, aunque permanece como ablación reproducible.

La política congelada es Top-50 `original_beta_0.1`, Qwen3-VL-8B, reserva
interna Top-50, salida Top-10 y fallback CT2L exacto. ID:
`h26-h37-selected-policy-sha256-7e533420de0f4629296b3f88e0edeeac483d2904dac52bac0c7066939ebae9b4`.
El bundle Atlas v3 contiene solo las 12 consultas exactas H26–H37; cualquier
consulta incompatible activa fallback. H38–H61 continúa sellado y no abierto.
## Linaje exploratorio posterior a Atlas v3

Se abrió un linaje development nuevo sin modificar la política Atlas v3
congelada. El diagnóstico Top-100 mostró que el candidato más próximo tiene rank
medio 50,3 y que el problema no es cobertura nominal, sino evidencia poco
discriminativa: 66,7 % de veredictos físicos son `unverifiable`, 44,6 % de vistas
son espacialmente ambiguas, solo existe una vista por candidato, todos los claims
pesan como distintivos y no hay OCR literal.

Una reponderación offline por rareza IDF, tipo semántico y contradicción no añadió
GeoRecall y reprodujo la mejora mínima de 0,37 m. Se descartó por criterio de
parada.

El piloto pairwise Qwen3-VL-8B comparó 355 pares lógicos mediante 294 llamadas
físicas. El contrato compacto registró 58 salidas válidas y 236 inválidas,
tratadas como `unverifiable` sin reparación JSON: 27 challengers, 2 incumbentes y
265 abstenciones. Ninguna política pairwise superó el baseline.

El prior OSM/F3 aislado con γ=0,35 redujo la distancia Top-1 media en 40,17 m y
mejoró dos consultas sin degradar Top-1, pero perdió un hit GeoRecall@10 a 50 m.
Una fusión visual-OSM correctamente escalada volvió a seleccionar γ=0,01 y
reprodujo exactamente la mejora visual histórica, sin ganancias adicionales.

La siguiente hipótesis propuesta es multivista + claims atómicos + OCR sobre
ranks 1–20. El plan content-neutral requiere hasta 103 descargas nuevas, 7.112
llamadas estructuradas 8B y unas 3,8 horas. Permanece no autorizado y no se ha
ejecutado. H38–H61 sigue sellado.
## H26-H37 exploratory-v4: reranking OSM/F3 estructurado

- **Estado:** completado sin sustitución de política.
- **Lineage:** `results/generated/mapillary/h26-h37-exploratory-v4/`.
- **Objetivo:** reordenar el Top-100 CrossText2Loc mediante nombres, categorías,
  rareza, topología y distancia F3, sin GT durante inferencia.
- **Recursos:** CPU local; sin GPU, red, descargas, APIs ni nuevas imágenes.
- **Resultado:** el ranking estructurado mejoró GeoRecall@10 de 3/12 a 6/12 a
  50 m y de 5/12 a 7/12 a 100 m, pero degradó dos Top-1. RRF degradó una
  consulta. La promoción Top-5 conservó Top-1 y añadió un hit @5 a 50 m, pero no
  justifica reemplazar Atlas v3.
- **Decisión:** conservar Atlas v3; siguiente experimento mínimo propuesto:
  promoción Top-5 con unicidad global, agrupación de evidencia correlacionada y
  dos familias independientes.
- **Informe:** [H26_H37_EXPLORATORY_V4_STRUCTURED_OSM.md](H26_H37_EXPLORATORY_V4_STRUCTURED_OSM.md).

## H26-H37 exploratory-v5: reranking fiable OSM/F3 y visual

- **Estado:** completado sin sustitución de política.
- **Lineage:** `results/generated/mapillary/h26-h37-exploratory-v5/`.
- **Objetivo:** explicar las degradaciones v4 y limitar promociones mediante
  unicidad global, independencia de objetos/familias, coherencia nominal, acuerdo
  CT2L y evidencia visual existente.
- **Recursos:** CPU local; sin GPU, red, descargas, imágenes o inferencia nueva.
- **Resultado:** Top-1 protegido añade un hit @5 a 50 m; Top-1 condicionado añade
  un hit @1 a 50 m; ninguna política v5 degrada Top-1 frente a Atlas. Todo el
  beneficio procede de H36 y se pierde la mejora @10 de v4.
- **Decisión:** conservar Atlas v3, no abrir evaluación independiente y detener
  nuevas iteraciones de reglas sobre las mismas doce consultas.
- **Informe:** [H26_H37_EXPLORATORY_V5_RELIABLE_RERANKING.md](H26_H37_EXPLORATORY_V5_RELIABLE_RERANKING.md).

## Auditoría post-v5 de complementariedad y validación independiente

- **Estado:** auditoría completada; experimentos bloqueados pendientes de
  autorización y datos elegibles.
- **Lineage:** `results/generated/post-v5-complementarity-audit/`.
- **Resultado:** F3 y F4 usan snapshots distintos; no puede atribuirse
  causalmente la señal F3 al formato estructurado. El inventario local contiene
  cero observaciones humanas confirmadas como independientes y elegibles.
- **Prioridad:** construir un conjunto `I01–I20` y ejecutar una validación
  one-shot de políticas congeladas. La ablación cartográfica alineada de 50 m es
  secundaria y requiere 1.012 renders y embeddings nuevos.
- **Recursos consumidos:** CPU de auditoría; sin red, GPU, renders, embeddings,
  descargas o inferencias.
- **Informe:** [POST_V5_COMPLEMENTARITY_AND_INDEPENDENT_VALIDATION.md](POST_V5_COMPLEMENTARITY_AND_INDEPENDENT_VALIDATION.md).

## Preparación I01–I20

- **Estado:** preparada técnicamente, sin recogida ni evaluación.
- **Lineage:** `results/generated/i01-i20-preparation-v1/`.
- **Freeze:** `i20-policy-freeze-sha256-d3d255310369a00d30669216a7d26bad46ca44ca3632946a10d3e26f009dc55b`.
- **Fuente recomendada:** campaña manual en Madrid con múltiples lecturas GNSS;
  Mapillary queda como fallback remoto separado.
- **Ledger:** frontera tri-state por lotes (`CLEAR/EXCLUDE/REVIEW`) operada por
  custodio independiente, sin razones, scores, distancias o IDs del holdout.
- **Transferibilidad:** CT2L es ejecutable; Atlas requiere evidencia visual
  I-específica y su fallback no cuenta como Atlas; v4/v5 son diagnósticos.
- **Ejecución:** 0 observaciones, 0 adquisiciones, 0 anotaciones, 0 modelos,
  0 GPU, 0 red y 0 evaluaciones.
- **Informe:** [I01_I20_INDEPENDENT_PREPARATION.md](I01_I20_INDEPENDENT_PREPARATION.md).

## Adquisición remota I01–I20

- **Estado:** 20 referencias adquiridas y técnicamente válidas; 0 elegibles.
- **Lineage:** `results/generated/i01-i20-remote-acquisition-v1/`.
- **Fuente:** Mapillary API v4, miniaturas 1.024 px, CC BY-SA 4.0.
- **Selección:** 60 IDs congelados, 20 slots, 12 bloques, dos reservas por slot,
  sin rankings, OSM, GT o píxeles durante selección.
- **Adquisición:** 60/60, 53 nuevas, 7 cacheadas, 7.704.672 bytes, 0 fallos.
- **Independencia accesible:** 3 assets exactos y 8 assets near-duplicate en el
  shortlist; reservas dejan 0 duplicados marcados entre las 20 referencias.
- **Bloqueos:** 20 `PENDING_BLIND_EXCLUSION`, 20 pendientes de anotación y
  revisión humana, 9 pares a menos de 75 m, 15 secuencias, GT de precisión
  desconocida.
- **Recursos:** red limitada autorizada; 0 GPU, modelos, embeddings o evaluación.
- **Informe:** [I01_I20_REMOTE_ACQUISITION.md](I01_I20_REMOTE_ACQUISITION.md).

## Interfaces humanas I01–I20

- **Estado:** interfaces listas; 0 outputs humanos y freeze bloqueado.
- **Lineage:** `results/generated/i01-i20-annotation-workflow-v1/`.
- **Interfaces:** anotación, auditoría de 12 pares de escena, revisores A/B y
  adjudicación, en carpetas físicamente separadas.
- **Privacidad:** archivos opacos, sin coordenadas, IDs de proveedor, OSM,
  rankings, GT o predicciones.
- **Gate:** escena, dos revisiones, adjudicación, ledger Ed25519 auténtico y
  geografía congelada son obligatorios; el navegador no puede marcar elegible.
- **Estado real:** `ready=false`, 0 anotaciones/revisiones/adjudicaciones.
- **Informe:** [I01_I20_ANNOTATION_WORKFLOW.md](I01_I20_ANNOTATION_WORKFLOW.md).

## I01–I20-assisted-annotation-v1

- **Estado:** workflow semiautomático preparado; 0 propuestas VLM reales.
- **Lineage:** `results/generated/i01-i20-assisted-annotation-v1/`.
- **Plan:** 12 comparaciones y 20 borradores, Qwen3-VL-8B local, JSON guiado,
  dos checkpoints reanudables.
- **Interfaces:** original IA read-only y versión humana editable; estado inicial
  `pending`; ausencia de cambios no equivale a aceptación.
- **Modelos:** 8B recomendado por calidad; 2B disponible para desarrollo; no hay
  otro VLM local completo y no se descargan modelos.
- **Trazabilidad:** propuestas y decisiones humanas en sidecars; contratos humanos
  originales no cambian.
- **Ejecución:** 0 GPU, modelos, VLM, red, descargas, CT2L o reranking.
- **Informe:** [I01_I20_ASSISTED_ANNOTATION.md](I01_I20_ASSISTED_ANNOTATION.md).

## Quality gate visual Mapillary

- **Estado:** implementación técnica completada; ejecución real bloqueada.
- **Lineage:** `results/generated/visual-quality-gate-v1/`.
- **Objetivo:** filtrar calidad técnica `ACCEPT/REVIEW/REJECT` antes de claims y
  sustituir mediante reservas metadata-only precongeladas.
- **Integración:** nueva implementación de `VisualPostprocessor`; CT2L y la
  fórmula de reranking permanecen inalterados.
- **Fixture:** 3 candidatos, 6 imágenes, 3 rechazos, 1 review, 2 accepts,
  2 sustituciones, 1 abstención; solo ACCEPT llegó a claims.
- **Ejecución real:** 0 imágenes, 0 red, 0 GPU, 0 modelos, 0 VLM, 0 claims,
  0 rerankings y 0 evaluación.
- **Autorización recomendada siguiente:** smoke de 5 candidatos, máximo 15
  llamadas 8B de calidad, sin claims ni reranking.
- **Informe:** [VISUAL_QUALITY_GATE_PIPELINE.md](VISUAL_QUALITY_GATE_PIPELINE.md).

## Preparación de validación multimodal posterior

- **Estado:** smoke 8B y diagnóstico preparados; GPU no autorizada.
- **Smoke:** 5 candidatos H11 de desarrollo, 15 assets locales, 1,95 MB,
  15 llamadas máximas, 0 red/claims/reranking/GT/evaluación.
- **Plan:** `visual-quality-reserve-plan-sha256-fd21be1e129012d135eb13416f4a7b0634ad421dc7499890bcaa41a89b958967`.
- **Quality gate:** runner real disponible offline, pero no conectado aún al
  backend HTTP por incompatibilidad de factory/contrato/timings.
- **I01–I20:** 20/20 referencias decodifican; 0 avisos CPU extremos; 0 elegibles
  y revisión humana todavía obligatoria.
- **Ejecución:** 0 GPU, red, modelos, VLM, descargas, claims, rerankings o
  evaluación.
- **Informe:** [NEXT_MULTIMODAL_VALIDATION_PLAN.md](NEXT_MULTIMODAL_VALIDATION_PLAN.md).
# Validación CPU del diálogo adaptativo v2

**Fecha:** 2026-11-04
**Tipo:** comprobación técnica con dobles CPU, sin modelos reales ni GT.

- Se implementó `interactive-dialogue-session-v2` con hasta tres preguntas.
- La selección de cada turno consume el ranking canónico posterior anterior.
- Las recuperaciones fake cubren siempre el universo completo.
- Se comprobaron desconocimiento, ambigüedad, negación, corrección, conflicto,
  finalización voluntaria, familias repetidas, fallos Qwen y 300 tokens.
- Qwen real, CT2L real y Qwen3-VL no se cargaron; no hubo acceso a GPU, red,
  fotografías, H26–H37 ni H38–H61.
- Comando focal: `python -m pytest tests/test_interactive_dialogue.py
  tests/test_interactive_dialogue_multiturn.py tests/test_crosstext2loc_runtime.py
  tests/test_phase5_text_transform.py`.
- El resultado describe integridad de software, no precisión geográfica.

## Smoke real del diálogo adaptativo v2

**Fecha:** 2026-11-04
**Tipo:** integración técnica real, sin GT, VLM, red, descargas o reintentos.

### Protocolo congelado

- Descripción técnica: «Estoy en una calle urbana con varios edificios y
  comercios».
- Respuestas ordinales prefijadas: `Sí`, `No`, `No puedo comprobarlo`.
- Configuración: `interactive_dialogue_multiturn.json`, máximo tres preguntas.
- Galería exhaustiva `madrid-50m`, 253 candidatos; F3 físico compatible.
- Una carga compartida CT2L y una carga compartida Qwen3-8B.
- Qwen3-VL-8B no se cargó.

El preflight encontró una NVIDIA GB10 sin procesos compute. Ollama estaba activo
como servicio, pero no existía `llama-server` ni modelo residente. La RAM
disponible era 101.467.189.248 B; NVML no expuso memoria total/libre de la memoria
unificada. Se ejecutó un único intento en `crosstext2loc-gb10:f511`, imagen
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`.

### Resultado

- Estado: `PASS`; tres preguntas; parada `max_questions_reached`.
- Familias adaptativas: `monument`, `church`, `square`, sin repetición.
- Recuperaciones CT2L: tres, todas exhaustivas con 253 candidatos. La respuesta
  desconocida del tercer turno no produjo recuperación.
- Los hashes prueban que el ranking posterior del turno 1 alimentó el turno 2 y
  el posterior del turno 2 alimentó el turno 3.
- Llamadas Qwen: tres redacciones y dos reescrituras; cero llamadas VLM.
- Las tres redacciones fallaron cerradas: `intent_changed` una vez y
  `missing_abstention_option` dos veces. Se mostraron plantillas deterministas.
- Reescrituras: primera rechazada por `clarification_lost`; segunda aceptada,
  pero ninguna alimentó la política adaptativa.
- Tokenizer CT2L real verificado post hoc sobre las consultas exactas: 25, 51 y
  75 tokens. No hubo omisiones ni truncamiento. El registro de sesión conserva el
  conteo fallback 14/27/43 debido a una limitación de instrumentación corregida
  después del único intento; la sesión no se reescribió.
- Carga CT2L: 5.743 ms; F3: 266 ms; Qwen: 91.551 ms; sesión: 11.026 ms; total:
  108.643 ms.
- CUDA tras CT2L: 1.712.462.336 B asignados; tras Qwen: 18.093.952.512 B;
  pico propio: 18.140.423.680 B asignados y 18.196.987.904 B reservados.
- Tras cerrar, CUDA asignada bajó a 9.568.256 B; el allocator seguía informando
  16.324.231.168 B reservados dentro del proceso justo antes de terminar el
  contenedor. Fuera del contenedor no quedaron procesos compute.
- Schema v2, validador Python, eventos, hashes, rankings, consultas, ausencia de
  GT y VLM: `PASS`.

Los rankings cambiaron técnicamente, incluido Top-1, pero no se evaluó ni se
afirma mejora geográfica. Los artefactos locales están en
`results/generated/interactive-dialogue-multiturn-real-smoke-v1/` y permanecen
fuera de Git conforme a la política de resultados generados.

## Caracterización aislada Qwen3-VL-8B: intento v1

**Fecha:** 2026-11-04
**Estado:** `PARTIAL_PERSISTENCE_FAILURE_NO_RETRY`

Se fijó antes de cargar el modelo una imagen sintética RGB de 384×384, generada
localmente con Pillow, con un rectángulo rojo, un círculo azul, un triángulo verde
y el texto «FORMAS Y COLORES». El prompt fue: «Describe brevemente los elementos
visuales que aparecen en la imagen. No inventes información que no puedas
observar». La configuración fue BF16, SDPA, `do_sample=false` y máximo 64 tokens.

El snapshot local `Qwen/Qwen3-VL-8B-Instruct`, revisión
`0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, coincidió con los cuatro hashes
documentados. El preflight encontró una GB10 sin procesos compute y Ollama sin
modelo residente. Se ejecutó un único intento aislado, sin CT2L, Qwen textual,
DialogueVPR, red, GT o conjuntos reservados.

La salida de consola acredita que la carga alcanzó 750/750 tensores. El proceso
falló al serializar el informe final porque `processor.image_processor.size` era
un `SizeDict` de Transformers y no un tipo JSON nativo. El fallo ocurrió en el
`finally`; por ello no es científicamente seguro recuperar de memoria la salida
ni afirmar qué etapas posteriores a la carga concluyeron. M0–M3, latencias y
salida se clasifican `NOT VERIFIED`. Tras terminar el contenedor no quedaron
procesos compute propios; la RAM disponible observada fue 100.033.617.920 B y el
swap usado 15.104.573.440 B.

No se realizó un segundo intento, no se cambió precisión, imagen, modelo ni
configuración. Se corrigió únicamente la serialización de objetos de configuración
Transformers y se añadieron tests CPU. Los artefactos persistidos locales son:

- `protocol.json`, SHA-256
  `0b01e96f978be06ca3330d3d177148e08969e2f40b912ee8d87b38062f4025fc`;
- `synthetic-visual-fixture.png`, SHA-256
  `b9468994d5ce0a1ae6a6c7ecd37430926064d6088dfc123b2e2388fb22a033fb`.

La medición histórica de 17,83 GB de pico CUDA asignado en otro smoke 8B se
mantiene como antecedente y no se presenta como medición nueva. Este intento no
permite decidir coexistencia triple.

## Caracterización aislada Qwen3-VL-8B: repetición v2

**Fecha:** 2026-11-04
**Estado:** `VLM_ISOLATED_SMOKE_PASS`

Se reutilizaron byte a byte la imagen sintética v1, SHA-256
`b9468994d5ce0a1ae6a6c7ecd37430926064d6088dfc123b2e2388fb22a033fb`,
el prompt, BF16, SDPA, `do_sample=false` y el límite de 64 tokens. Antes de cargar
pesos se validaron en CPU `SizeDict`, NumPy, escalares/vectores PyTorch, tuplas,
listas, diccionarios y opcionales mediante escritura atómica y relectura.

El preflight encontró cero procesos compute, Ollama sin `llama-server`,
98.061.754.368 B de RAM disponible y 15.104.557.056 B de swap usada. NVML no
expuso memoria total/libre en la GB10. No se ejecutaron CT2L, Qwen textual,
DialogueVPR, red, GT ni conjuntos reservados.

### Inferencia y recursos

- Salida real: descripción de tres formas geométricas, fondo blanco y título
  «FORMAS Y COLORES»; terminó truncada al alcanzar exactamente 64 tokens.
- Entrada: 180 tokens totales, 144 tokens visuales, grid `[1, 24, 24]` y tensor
  visual `[576, 1536]`.
- M0 CUDA: 0 B asignados/reservados.
- M1 tras carga: 17.534.319.104 B asignados y 17.536.385.024 B reservados.
- M2 tras preprocessing: 17.537.863.168 B asignados y 17.557.356.544 B
  reservados.
- M3: 17.547.433.984 B asignados; pico 17.601.585.664 B asignados y
  17.632.854.016 B reservados.
- M4 tras eliminar referencias y vaciar caché: 9.568.768 B asignados y
  16.777.216 B reservados. Tras terminar el contenedor, el host observó cero
  procesos compute.
- Pico RSS: 18.498.625.536 B.

Latencias monotónicas con sincronización CUDA: processor 250 ms; carga y
transferencia 93.999 ms; preprocessing 24,8 ms; generación 6.651 ms;
decodificación 0,17 ms; liberación 308 ms; runtime total 101.757 ms. No incluyen
la inicialización externa del contenedor.

Los checkpoints `m0.json`–`m4.json`, salida, métricas y manifiesto se escribieron
atómicamente y se releyeron antes de avanzar. El manifiesto validó hashes y
tamaños de todos los artefactos. Los resultados locales están en
`results/generated/qwen3-vl-8b-memory-smoke-v2/`, fuera de Git.

La suma orientativa del pico histórico CT2L + Qwen textual (18.140.423.680 B) y
el pico aislado VLM (17.601.585.664 B) es 35.742.009.344 B y se etiqueta
`ESTIMATE_NOT_VALIDATED`: no mide coexistencia, activaciones simultáneas,
fragmentación ni presión de memoria unificada. La siguiente fase puede preparar
una prueba específica de coexistencia, pero todavía no autoriza residencia triple.

## Coexistencia real CT2L + Qwen3-8B + Qwen3-VL-8B

**Fecha:** 2026-11-04
**Estado:** `TRIPLE_COEXISTENCE_PASS`

Se cargaron en un único proceso, sin cuantización u *offloading*, CT2L float32,
Qwen3-8B BF16 y Qwen3-VL-8B BF16/SDPA. El preflight registró cero procesos
compute ajenos, Ollama sin `llama-server`, 98.512.576.512 B de RAM disponible y
15.104.536.576 B de swap usada. NVML no expuso memoria total/libre de la GB10.

Un gate fijado antes del experimento exigió al menos 40 GiB de RAM disponible,
crecimiento de swap no superior a 1 GiB entre C0 y C2 y ausencia de procesos
compute ajenos. Pasó con 78.368.870.400 B disponibles y crecimiento de swap 0 B.

### Carga conjunta

| Etapa | CUDA asignada | CUDA reservada | RAM disponible | Swap usada | Carga |
|---|---:|---:|---:|---:|---:|
| C0 | 0 B | 0 B | 97.673.990.144 B | 15.104.532.480 B | — |
| C1 CT2L | 1.712.462.336 B | 1.772.093.440 B | 94.444.007.424 B | 15.104.532.480 B | 5.069 ms |
| C2 + Qwen texto | 18.093.952.512 B | 18.161.336.320 B | 78.368.870.400 B | 15.104.528.384 B | 84.259 ms |
| C3 + Qwen VL | 35.629.484.032 B | 35.689.332.736 B | 63.599.046.656 B | 17.179.426.816 B | 94.992 ms |

Los tres objetos de modelo seguían referenciados en C3. La carga VLM produjo
presión PSI baja pero observable (`avg10=0,05`) y ocupó prácticamente toda la
swap disponible. No hubo OOM.

### Inferencias secuenciales

- CT2L: ranking exhaustivo de 253 candidatos en 291 ms.
- Qwen3-8B: 26 tokens de entrada y 24 de salida en 2.745 ms; salida truncada por
  el límite técnico fijado.
- Qwen3-VL-8B: misma imagen sintética y prompt del smoke aislado, 180 tokens de
  entrada y 64 de salida en 6.653 ms; salida idéntica y truncada al límite.
- Pico conjunto observado durante VLM: 35.707.285.504 B CUDA asignados y
  35.758.538.752 B reservados.

Tras liberar VLM, Qwen textual y CT2L en ese orden, quedaron 9.568.256 B CUDA
asignados y 23.068.672 B reservados dentro del proceso. Tras terminar el
contenedor, el host confirmó cero procesos compute y 101.333.602.304 B de RAM
disponible. La swap permaneció casi llena; este hecho puede reflejar páginas
inactivas persistentes y no se interpreta como memoria CUDA asignada.

Los 14 artefactos del manifiesto pasaron hashes y tamaños. Los resultados están
en `results/generated/triple-model-coexistence-smoke-v1/`, fuera de Git. La
coexistencia técnica queda demostrada para una única secuencia mínima, pero la
swap agotada y la presión de memoria desaconsejan residencia triple como política
operativa inicial. Se recomienda mantener CT2L + Qwen textual residentes y cargar
el VLM bajo demanda con reserva exclusiva de recursos, hasta evaluar sesiones
prolongadas y concurrencia en un protocolo separado.

## Integración CPU-first de evidencia visual en DialogueVPR

**Fecha:** 2026-11-04
**Estado:** `VISUAL_INTEGRATION_CPU_PASS`

Se añadió el contrato `dialogue-visual-evidence-v1` y la sesión aditiva
`interactive-dialogue-session-v3`. La configuración v2 continúa desactivando VLM
por defecto. El orquestador v3 consulta como máximo una imagen para una intención
ya seleccionada por CT2L/F3, verifica autorización, procedencia, SHA-256 y relación
`observer_view`, y registra `supported`, `contradicted` o `unverifiable`.

Las evidencias visuales permanecen separadas de claims humanos y asociaciones
F3. No se incorporan a `literal_concatenation`, no ejecutan retrieval, no alteran
scores/rankings y no eliminan candidatos. Los conflictos humano–VLM conservan
ambas fuentes y declaran `query_changed=false` y `ranking_changed=false`.

La ruta real Qwen3-VL solo prepara identidad, prompt, schema, imagen y presupuesto
de una futura petición. No carga modelos ni ejecuta callables en proceso; sin
runtime aislado se abstiene. La salida futura exige evidencia observada explícita,
límites y vocabulario acotados; la mera ausencia nunca produce contradicción.

La validación CPU cubrió proveedor desactivado, estados, autorización, fichero,
hash, procedencia, relación observador, salida inválida, timeout/excepción fake,
conflictos, manipulación de claim/productor, eventos, schemas, hashes,
compatibilidad v1/v2, máximo de tres preguntas, retrieval exhaustivo e
invariancia de consulta/ranking. El smoke CLI v3 con manifiesto local autorizado
produjo una evidencia, un conflicto trazable y no importó `torch`.

La integración valida software y seguridad fail-closed, no calidad visual,
Recall@K o precisión geográfica. No se cargó ningún modelo ni GPU y no se accedió
a conjuntos reservados.

## Primer intento de worker real y sesión visual v3

**Fecha:** 2026-11-04
**Estado:** `BLOCKED_BY_GPU` y `BLOCKED_BY_IMAGE_ELIGIBILITY`

Se implementó un worker Qwen3-VL aislado con petición cerrada, allowlist de mount,
doble comprobación SHA-256, BF16/SDPA, JSON guiado, una sola inferencia, alarmas de
carga/inferencia y supervisor con timeout total efectivo sobre un grupo de
proceso propio. Las pruebas CPU cubrieron schema, permisos, hashes, traversal,
request ID, timeout, terminación y error CUDA simulado. El supervisor
`--validate-only` completó correctamente sin importar modelos.

El gate prefijado exigía cero procesos compute ajenos, al menos 40 GiB de RAM y
PSI `some/full avg10 < 0,10`. El preflight encontró un `llama-server` de Ollama
ajeno, PID 3.640.702, con 18.523 MiB, y 17.172.344.832 B de swap usada de
17.179.865.088 B. Aunque había 81.874.685.952 B de RAM disponible y PSI actual
era cero, la competencia GPU/material de memoria bloqueó el worker. No se detuvo
Ollama, no se cargó ningún modelo y no hubo reintento.

Además, el único fixture autorizado disponible para este smoke es sintético y se
clasifica `synthetic_transport_only`: no es una fotografía desde el observador y
no puede declararse `observer_view`. No se buscaron imágenes en conjuntos
reservados ni se relajó el schema. Por ello no se creó una sesión v3 real. Los
diagnósticos locales están en
`results/generated/dialogue-v3-real-visual-smoke-v1/`, fuera de Git.

## Desbloqueo del worker visual: segundo preflight

**Fecha:** 2026-11-04
**Estado:** `BLOCKED_BY_GPU`

El worker y supervisor se ampliaron con allowlist de mount, doble hash, petición
content-addressed, alarmas separadas de carga/inferencia y timeout total efectivo
que termina únicamente el grupo de proceso propio. La validación CPU y el modo
`--validate-only` pasaron. Se añadió una plantilla de fotografía `observer_view`
que permanece explícitamente incompleta y no autorizada.

Los umbrales se fijaron antes del preflight: cero procesos compute ajenos, al
menos 40 GiB de RAM, swap usada como máximo al 95 % y PSI `some/full avg10 <
0,10`. El host tenía 81.746.046.976 B de RAM disponible y PSI cero, pero mantenía
el `llama-server` de Ollama PID 3.640.702 con 18.523 MiB y 17.172.221.952 B de
swap usada de 17.179.865.088 B. El supervisor devolvió
`foreign_compute_process_present` y `swap_fraction_above_limit` antes de crear el
worker. No hubo carga, inferencia, reintento, modificación de procesos ajenos ni
sesión v3.

El fixture sintético conservó el rol `synthetic_transport_only`; no se falsificó
`observer_view`. El diagnóstico local está en
`results/generated/qwen3-vl-dialogue-worker-real-smoke-v1/`, fuera de Git.
## Revalidación del desbloqueo del worker visual

**Fecha:** 2026-11-04
**Estado:** `BLOCKED_BY_GPU`

La infraestructura del worker se completó con schema de petición cerrado,
request ID content-addressed, allowlist `/authorized-images/<nombre>`, doble
verificación SHA-256, ejecución Docker sin red, alarmas de carga/inferencia y
timeout total efectivo del supervisor. Los tests CPU y `--validate-only`
finalizaron correctamente.

El preflight fijó antes de observar recursos: cero procesos compute ajenos, RAM
disponible ≥40 GiB, swap usada ≤95 % y PSI `some/full avg10 <0,10`. Se observaron
62.946.177.024 B de RAM disponible y PSI cero, pero Ollama mantenía el
`llama-server` PID 3.640.702 con 36.267 MiB y la swap estaba usada al 99,96 %
(17.172.221.952 de 17.179.865.088 B). El supervisor persistió
`foreign_compute_process_present` y `swap_fraction_above_limit`, no creó el
worker y realizó cero inferencias o reintentos.

La imagen sintética conservó `synthetic_transport_only`; no existe aún una
imagen real autorizada con relación `observer_view`. La plantilla
`dialogue_observer_image_manifest.template.json` permanece incompleta y no
autorizada, sin inventar fuente, autor, licencia, perspectiva, sesión o intención.

## Reanudación del worker visual pendiente

**Fecha:** 2026-11-04
**Estado:** `BLOCKED_BY_MEMORY_POLICY`

Se reanudó únicamente desde el preflight. `ollama ps` estaba vacío, `nvidia-smi`
no mostraba procesos compute y no existía `llama-server`. Había
105.100.926.976 B de RAM disponible y PSI `some/full avg10=0`, pero la swap seguía
usada al 99,97 %: 17.175.097.344 de 17.179.865.088 B. El gate fijo del 95 %
bloqueó antes de crear el worker.

El supervisor persistió petición, preflight y reporte en
`results/generated/qwen3-vl-dialogue-worker-real-smoke-v2/`. No cargó pesos, no
ejecutó inferencia, no creó procesos propios y no reintentó. La clasificación se
ajustó a `BLOCKED_BY_MEMORY_POLICY`, ya que la GPU estaba libre y el único fallo
era el umbral de swap. El gate no se modificó.

La plantilla `config/dialogue_observer_image_manifest.template.json` permanece
`template_incomplete`, `authorized=false` y sin datos inventados; la preparación
de una fotografía real `observer_view` continúa pendiente e independiente.
# DialogueVPR v3: `literal_concatenation` frente a `en_cartographic`

El 6 de noviembre de 2026 se cerró una comparación exploratoria de una consulta
DialogueVPR sobre `madrid-50m`. Las cuatro consultas `en_cartographic` fueron
generadas con Qwen3-8B en dos segmentos (dos cargas, cuatro llamadas, cero
reintentos), revisadas humanamente y tokenizadas con OpenAI CLIP sin truncamiento:
15, 28, 40 y 48 tokens incluyendo SOT/EOT.

CT2L se cargó una vez y produjo cuatro rankings exhaustivos de 253 candidatos,
con el mismo checkpoint, pesos CLIP, embeddings y galería del brazo literal. Los
rankings se congelaron antes de abrir la referencia exploratoria de cámara
Mapillary. Frente a R0–R3, el error Top-1 de E0–E3 fue respectivamente 669,98,
669,98, 213,15 y 213,15 m. Las diferencias E−R fueron +201,28, +357,30, 0 y
0 m. La celda proxy mejoró de rank en las cuatro comparaciones, pero nunca entró
en Top-10. No se observó una mejora uniforme de `en_cartographic`.

Este resultado es descriptivo, no ciego y no F5.4: corresponde a una sola
consulta y una cámara Mapillary, no a GT humano del observador. No justifica
seleccionar retrospectivamente prompt o política. Artefactos locales:
`results/generated/dialogue-v3-en-cartographic-queries-reviewed-v2.json`,
`dialogue-v3-en-cartographic-clip-audit-v1.json`,
`dialogue-v3-en-cartographic-retrieval-v1.json`,
`dialogue-v3-en-cartographic-evaluation-v1.json` y
`dialogue-v3-en-cartographic-experiment-report-v1.md`.
# Preparación DialogueVPR multi-consulta independiente

El 6 de noviembre de 2026 se auditó, sin abrir H38–H61 ni ejecutar modelos, la
disponibilidad de un conjunto independiente para comparar DialogueVPR literal y
`en_cartographic`. No existe actualmente ninguna consulta que combine referencia
evaluable independiente y respuestas humanas DialogueVPR revisadas. F5.4 tiene
cero observaciones; H01–H37 ya son development/calibración; el piloto DialogueVPR
es un único caso no ciego; I01–I20 tiene 20 referencias técnicas adquiridas pero
cero observaciones elegibles, cero anotaciones humanas y cero diálogos.

Se añadieron contratos CPU `dialogue-multiquery-dataset-v1`,
`dialogue-multiquery-human-package-v1` y
`dialogue-multiquery-protocol-freeze-v1`, además de plantillas vacías y un
protocolo draft A0–A3. Los gates exigen al menos 12 consultas elegibles, respuestas
humanas atestadas/revisadas, cegado, splits y referencias congelados antes de
inferir. El estado es `DIALOGUE_V3_MULTIQUERY_READY_AWAITING_HUMAN_INPUT`; se
ejecutaron cero inferencias Qwen, CT2L o VLM. Artefactos locales:
`results/generated/dialogue-v3-multiquery-preparation-v1/`.
# Paquete humano DialogueVPR I01–I20

El 6 de noviembre de 2026 se preparó un paquete local y ciego para completar las
decisiones humanas pendientes de I01–I20. Reutiliza exclusivamente las fixtures e
imágenes opacas del workflow I20: 20 slots, 12 pares de escena y un índice
metadata-only de 12 bloques. Incluye interfaces separadas para descripciones,
respuestas DialogueVPR, revisión de pares/bloques, revisores A/B y adjudicación.

La interfaz de diálogo no inventa preguntas: permanece bloqueada hasta cargar un
paquete de preguntas deterministas `frozen`. El ledger se entrega como candidatos
opacos más checklist; no se falsifican firmas ni respuestas del custodio. El
paquete contiene cero outputs humanos, cero casos elegibles y no autoriza
inferencia. No se abrió geografía, provider IDs ni H38–H61. Artefacto local:
`results/generated/dialogue-v3-multiquery-human-package-v3/`. La v2 se conserva
como intento superseded: el check Node detectó un escape de nueva línea inválido
en el helper de descarga. V3 corrige el generador de forma general y valida los
siete scripts HTML con `node --check`.
# Auditoría de acumulación española DialogueVPR

El 6 de noviembre de 2026 se auditó la entrada textual real de la comparación
DialogueVPR literal frente a `en_cartographic`. La sesión histórica literal usa
la política `literal-clarifications-newest-first-300-v1`: aclaraciones canónicas
en orden reciente→antigua y descripción original al final. Las fuentes Qwen
históricas usan descripción primero y aclaraciones canónicas en orden cronológico.
Qwen no encadenó outputs ingleses: cada ronda se reconstruyó desde su fuente
española completa. Por tanto, el piloto histórico compara pipelines que difieren
en idioma/reformulación y también en orden/encabezados; se conserva sin
reinterpretarlo.

Para la futura campaña multi-consulta se implementó el contrato separado
`dialogue-spanish-accumulation-v1`: `ES(q,0)=D` y
`ES(q,t)=D+C1+...+Ct`, con aclaraciones cronológicas en primera persona. Las
respuestas no informativas se trazan y se omiten de la descripción factual. El
adaptador solo consume paquetes de preguntas frozen y respuestas humanas
revisadas/cegadas; no ejecuta modelos ni rankings. I01–I20 sigue bloqueado porque
no existen submissions humanas ni paquetes de preguntas. Artefactos locales:
`results/generated/dialogue-v3-spanish-accumulation-audit-v1/`.
# Integración DialogueVPR adaptativa con `en_cartographic`

El 6 de noviembre de 2026 se implementó en CPU una capa explícita
`ES -> en_cartographic -> CT2L -> pregunta`. Mantiene por separado fuente
española, consulta inglesa y ranking, con hashes enlazados y prohibición de
chaining inglés o GT. Se definieron dos protocolos que no deben mezclarse:

- `paired_frozen`: mismas preguntas/respuestas y mismo ES por ronda para el brazo
  español y el brazo inglés/cartográfico;
- `adaptive_en_ranking`: el ranking inglés E selecciona la pregunta siguiente y
  ES se reconstruye desde español tras cada respuesta.

La auditoría histórica confirmó que el piloto previo no aislaba solo el LLM:
`literal_concatenation` usó aclaraciones newest-first y descripción al final,
mientras las fuentes Qwen usaron descripción primero y orden cronológico. El
piloto se conserva sin reinterpretarlo. La nueva integración no se ejecutó con
modelos: 42 tests CPU con fakes pasaron. Casos formalmente evaluables: 0; existe
un piloto retrospectivo n=1 y 37 descripciones development H01–H37 sin respuestas
DialogueVPR. Artefactos locales:
`results/generated/dialogue-v3-en-cartographic-integration-preparation-v1/`.

## 2026-11-23 — DQ-Pilot `cpu_resident`: preflight y sonda, sin Q1 real

En GB10 ARM64 con Transformers 5.9.0 y Torch 2.11.0+cu130 se verificaron
cuatro shards oficiales por SHA-256, configuración auxiliar y processor con
el panel E0 ya autorizado. Una sonda con pesos aleatorios y cuatro imágenes
sintéticas ejecutó tres generaciones en una instancia BF16/SDPA, con caché
KV en CPU y sin CUDA inicializada. La sonda no es inferencia oficial ni
reproducción de escala, y no añade ninguna pregunta evaluable.

76 pruebas Python (1 omitida), 72 frontend (1 omitida), build Vite y cierre
de un cgroup sintético. Q1 quedó reemitida sin inferencia ni aprobación:
operación `24102f5d-20d6-4ed7-b5d7-a7a821d0c847`, preflight en reposo con
≥90,83 GiB disponibles, PSI `avg10` 0,00 % y sin actividad bloqueante. Se
compararon byte a byte petición, ranking, reserva, panel y linaje. El
contrato actual exige cierre tras Q1; no se acredita residencia operativa.
Identidades, comando, limitaciones y siguiente paso: [informe CPU](DQ_CPU_RESIDENT.md).

## 2026-11-23 — Primera Q1 oficial DQ-Pilot en CPU GB10

La operación `24102f5d-20d6-4ed7-b5d7-a7a821d0c847` terminó en `SUCCEEDED`
en ARM64, Torch 2.11.0+cu130 y Transformers 5.9.0, desde el worktree
integrado con HEAD `3d409f7ffd528e7cb7e55c95bf8f9c57629fcb44` y los archivos
CPU sellados en el plan. Con el checkpoint oficial `graysonggg/dlgpr` en
`cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, se verificaron 729/729 tensores en
CPU BF16/SDPA. Una carga y una llamada con parámetros originales, sin CUDA,
reintentos ni fallback; se reutilizaron E0, ranking y panel.

Carga 3,400 s; generación 502,862 s y 438 tokens. Pico RSS muestreado 17,44
GiB, máximo `memory.current` muestreado 2,59 GiB, mínimo `MemAvailable`
88,10 GiB. PSI sin incremento, swap local 0 B, sin I/O global de swap,
reclaim directo global ni OOM. StageLease liberado tras cierre acreditado.
FastAPI/SSE admitió Q1 nativa en español para revisión; sin respuesta ni
turno posterior. [Pregunta, metodología, artefactos y límites](DQ_CPU_RESIDENT.md#resultado-del-único-intento-autorizado).

## 2026-11-23 — Interpretación Qwen E1 real tras respuesta humana

Sesión `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`, operación
`d089b287-1faa-4376-9e8d-343206341307`, worktree integrado en
`3d409f7ffd528e7cb7e55c95bf8f9c57629fcb44` con identidades de código del plan.
Se utilizó el prompt congelado con E0 y el turno Q1/respuesta de FastAPI,
sin GT. El plan `6e33e67f20deadc4f3e76c3cad633606a5c794621f64039526ea0b110add74c9`
tuvo una aprobación de un solo uso. Qwen3-8B CPU BF16: una carga y una llamada,
315 tokens de entrada, 0,359 s de carga, 48,132 s de generación y 79,60 s de
pared de supervisor. Sin reintentos, fallback ni CUDA.

`SUCCEEDED` y terminal admitido por FastAPI. En una lectura durante la
ejecución, `VmHWM` 15,026 GiB y `memory.peak` del cgroup 0,806 GiB hasta
ese instante; son magnitudes diferentes. 95 decisiones sin STOP, avisos,
I/O de swap ni OOM. Contenedor con salida 0, cgroup retirado y StageLease
liberado. No se ejecutaron CT2L ni Q2 y no se mide mejora geográfica.
[Resultados, hashes y artefactos](DQ_CPU_RESIDENT.md#interpretación-qwen-e1-completada-y-ct2l-pendiente).

## 2026-11-23 — CrossText2Loc E1 real y publicación del ranking

Operación `f730b0ec-18bd-444a-9701-993c0250134b`, plan SHA-256
`470ad20c34b81ad0fd960cf7bb05c6294882c0a54345b8fac40a1feef633dcd4`, imagen
ARM64 fijada en el paquete, worktree integrado `3d409f7ffd528e7cb7e55c95bf8f9c57629fcb44`.
Se consumió una autorización. Mismo checkpoint, CLIP y universo de candidatos
que E0; consulta Qwen E1 enlazada por SHA-256. Una recuperación sin GT,
reintentos ni fallback; resultado `SUCCEEDED`.

281,36 ms de recuperación y 26,46 s de pared del supervisor. Las muestras
registraron hasta 4.736,38 MiB de `VmHWM` por proceso y 4.613,66 MiB de
`memory.peak` del cgroup hasta la última medición. FastAPI admitió el
ranking completo y la reserva Top-20 tras cierre y liberación acreditados.
Jaccard@10 de 0,3333, distancia entre centros Top-1 de 354,13 m, sin evaluación
geográfica. El panel E1 está en revisión humana; Q2 no se generó.
[Resultados y trazabilidad](DQ_CPU_RESIDENT.md#ranking-ct2l-e1-publicado-y-panel-q2-en-revisión).

## 2026-11-23 — Preflight CPU de Q2 sin inferencia

Se comprobó y registró la aprobación humana del panel E1 en la sesión real.
El plan one-shot de Q2 quedó sellado en el worktree integrado
`3d409f7ffd528e7cb7e55c95bf8f9c57629fcb44` con el lanzador local hashado. CPU
BF16 y SDPA previstos, 32 GiB de límite comprobado, `PASS_NO_INFERENCE`.
No se cargaron pesos ni se generaron tokens. No se ejecutaron Qwen, CT2L ni
VLM, ni se usó GT. Falta autorización ligada al UUID y al hash del plan.
[Identidades y evidencias](DQ_CPU_RESIDENT.md#panel-e1-aceptado-y-plan-q2-sellado-sin-inferencia).


## 2026-11-24 — Q2 asistida y E2 bloqueado en CT2L

Aprobación explícita y respuesta IA persistidas por FastAPI; formulario recuperable
sin fragmento corregido. Qwen E2 SUCCEEDED (52,412 s); CT2L E2 STOPPED_MEMORY
(23,542 s), sin ranking. Cierre reconciliado, StageLease liberado, E0/E1 intactos.
[Informe, comparación, procedencia y evidencias](DQ_E2_FUNCTIONAL_VALIDATION.md).
Siguiente paso bloqueado: nueva operación CT2L E2 y autorización independiente
tras revisar el STOP; Q3 no tiene UUID/plan y no se ha generado. No repetir Qwen.


## 2026-11-24 — Recuperación administrativa CT2L E2

Única reemisión autorizada: preflight conforme y segundo STOP de memoria,
sin ranking ni Q3. Cierre reconciliado, StageLease libre y terminal admitido
por FastAPI. [Diagnóstico y recibos](DQ_E2_FUNCTIONAL_VALIDATION.md#reemisión-autorizada-de-ct2l-e2).


## 2026-11-24 — CT2L E2 instrumentado, pendiente de autorización

Instrumentación validada offline y preflight real sin inferencia conforme.
[Diagnóstico, UUID, SHA-256 y siguiente paso](DQ_E2_FUNCTIONAL_VALIDATION.md#instrumentación-ct2l-y-preflight-sin-inferencia).


## 2026-11-24 — STOP instrumentado de CT2L E2

STOP por reclaim directo global durante la carga CLIP en CPU. Cierre
reconciliado y recibo admitido. E2 sin ranking y Q3 pendiente.
[Traza y propuesta para revisión](DQ_E2_FUNCTIONAL_VALIDATION.md#resultado-de-la-única-ejecución-instrumentada).


## 2026-11-24 — Guarda de reclaim CT2L validada offline

Replay reproducido y nuevo plan con preflight sin inferencia conforme.
[Política, plan y autorización pendiente](DQ_E2_FUNCTIONAL_VALIDATION.md#política-acotada-de-reclaim-para-ct2l).


## 2026-11-24 — CT2L E2 detenido con la guarda revisada

La primera muestra con reclaim superó los límites durante la carga CLIP
en CPU, con PSI global y local por encima de umbral. Cierre reconciliado
y StageLease libre. [Mediciones y siguiente paso](DQ_E2_FUNCTIONAL_VALIDATION.md#ejecución-única-con-la-guarda-ct2l-revisada).


## 2026-11-24 — Carga CT2L directa preparada para validar

Checkpoint completo verificado y fixture equivalente. Plan de validación
aislado y preflight sin inferencia conforme. [Datos y autorización](DQ_E2_FUNCTIONAL_VALIDATION.md#carga-directa-del-checkpoint-ct2l).


## 2026-11-24 — Carga directa CT2L validada en GB10

253 cosenos y posiciones idénticos a E1, cierre conforme y nuevo E2
preparado sin inferencia. [Mediciones y plan](DQ_E2_FUNCTIONAL_VALIDATION.md#validación-gb10-superada-y-plan-e2-con-carga-directa).


## 2026-11-24 — Ranking CT2L E2 y panel visual Q3

E2 publicado con carga directa validada, 253 candidatos y reserva Top-20.
Panel E2 verificado y pendiente de revisión humana para emitir Q3.
[Ranking, comparación y panel](DQ_E2_RANKING_AND_Q3.md).


## 2026-11-24 — Q3 sellada sin inferencia

Panel E2 autorizado administrativamente para uso funcional. Q3 CPU BF16/SDPA
lista con preflight conforme, pendiente autorización de generación.
[Identificadores y evidencias](DQ_E2_RANKING_AND_Q3.md#autorización-administrativa-y-plan-cpu-de-q3).


## 2026-11-24 — Q3 generada y rechazada por referencia interna

Salida nativa preservada, cierre acreditado y E0/E1/E2 íntegros. FastAPI
no publicó Q3. [Texto, mediciones y bloqueo de E3](DQ_E2_RANKING_AND_Q3.md#generación-q3-y-rechazo-por-referencia-interna).


## 2026-11-24 — Q3 administrativa y Qwen E3 preparado

Reformulación aprobada y respuesta IA persistidas en FastAPI; E0/E1/E2
conservados. [Qwen E3 pendiente de autorización](DQ_E2_RANKING_AND_Q3.md#q3-reformulada-y-qwen-e3-pendiente).


## 2026-11-24 — Qwen E3 persistido y CT2L E3 sellado

Interpretación CPU admitida, cierre acreditado, carga directa y preflight
sin inferencia conformes. [Métricas y plan](DQ_E2_RANKING_AND_Q3.md#qwen-e3-completado-y-ct2l-e3-pendiente).


## 2026-11-24 — Piloto funcional DialogueVPR cerrado en E3

CT2L E3 publicado y sesión completada mediante FastAPI. Firefox verificó
las cuatro etapas en vista local 2D. [Cierre y métricas](DQ_E3_FUNCTIONAL_CLOSURE.md).
[Plan B y experimento inicial](DIALOGUEVPR_OPTIMIZATION_PLAN.md#diseño-de-optimización-tras-el-primer-cierre-e0e3), sin ejecución.

## 2026-11-24 — FLEX-CPU-CONCISE-01 en preparación offline

El tokenizer fijado reconstruyó las tres entradas y retokenizó las salidas
privadas. Flexible admite Q2 para revisión dirigida y conserva el rechazo de
Q3 por referencia interna. Se prepararon tres pares históricos por panel y
un mensaje de sistema conciso. Cero cargas de pesos e inferencias nuevas.
[Auditoría y expediente](DQ_FLEXIBLE_OFFLINE.md).

## 2026-11-24 — FLEX-CPU-CONCISE-01 preflights conformes

Tres operaciones aisladas selladas. Los tres workers validaron identidad,
recursos y aislamiento con cero cargas e inferencias. Se propone autorizar
solo E1 en la primera ventana. [UUID, huellas y criterios](DQ_FLEX_CPU_CONCISE_01.md).

## 2026-11-24 — FLEX-CPU-CONCISE-01 E1 ejecutado

Una generación aislada, 172,206 s frente a 503,396 s archivados. El TTFT
fue 129,471 s y la salida tuvo 55 tokens. StageLease liberado. Revisión
ciega pendiente. Se midió el processor CPU sobre el Top-10 E1 con 39 JPEG
únicos y brazos de resolución reducida. [Resultado y límites](DQ_FLEX_E1_MULTIVISUAL.md).

## 2026-11-24 — DQ-GB10-QUAL-E1-01 y perfiles A–E

Preflight offline conforme. Verificadas formas, renombrado del
checkpoint y buffers RoPE en meta. Cinco perfiles de processor E1
sellados sin inferencia. [Plan y resultados](DQ_GB10_QUALIFICATION_E1.md).

## 2026-11-24 — Preflight del ejecutable G0

Worker G0 validado en aislamiento DQ56 sin inicializar CUDA. Las pruebas de
supervisión cubrieron cierre, parada y retención de StageLease. El plan
ejecutable tiene una huella nueva. Pendiente autorización.
[Identidad y recibo](DQ_GB10_QUALIFICATION_E1.md#g0-ejecutable-pendiente-de-autorización).

## 2026-11-24 — G0 GPU real y preflight G1

G0 ejecutó SDPA BF16 en GB10 en 4,03 ms de evento CUDA. StageLease
confirmó la liberación. G1 pasó preflight sin CUDA y quedó pendiente
de autorización. [Resultado y evidencias](DQ_GB10_QUALIFICATION_E1.md#g0-ejecutada-y-g1-preparada).

## 2026-11-24 — G1 carga progresiva detenida por PSI

G1 alcanzó 32/729 como último hito confirmado y DQ56 detuvo la copia
por PSI global. Cgroup retirado y StageLease liberado en reconciliación.
[Resumen y recibos](DQ_GB10_QUALIFICATION_E1.md#g1-detenida-por-dq56).

## 2026-11-24 — Preflight de G1 con búfer pinned

Comparación dirigida de H2D pageable y staging pinned serial acotado.
Cabe el diagnóstico por tensor y bloque sin alterar DQ56. Cero
cargas reales en la preparación. [Detalle y plan](DQ_G1_PINNED_DIAGNOSIS.md).

## 2026-11-24 — G1 pinned v2 en GB10

Una ejecución. Los dos primeros shards cargaron 590 tensores.
DQ56 detuvo el intento al comienzo de la verificación del tercero.
Cgroup retirado y StageLease liberado. [Resultado y trazas](DQ_G1_PINNED_DIAGNOSIS.md#resultado-del-intento-autorizado-g1-pinned-v2).

## 2026-11-24 — Preflight G1 pinned v3

Cuatro read leases acreditados en aislamiento y plan v3 sellado.
Los fixtures verificaron adquisición, identidad, orden y cierre.
Cero cargas reales. [Plan y pruebas](DQ_G1_PINNED_DIAGNOSIS.md#g1-pinned-v3-con-verificación-previa).

## 2026-11-24 — Ejecución G1 pinned v3

SHA de cuatro shards antes de CUDA. STOP por PSI global tras 58 tensores
y 454 bloques confirmados. Cierre acreditado mediante reconciliación.
[Resultado y artefactos](DQ_G1_PINNED_DIAGNOSIS.md#resultado-g1-pinned-v3-y-cierre-provisional).

## 2026-11-24 — FLEX-ES-CONCISE-01 E1 preparado

Ensayo aislado CPU BF16/SDPA con los cuatro JPEG de E1 y mensaje de
sistema español. Procesador y worker `--validate-only` conformes.
Cero cargas de pesos y generaciones. Autorización pendiente.
[Plan, identidad, recibo y revisión ciega](DQ_FLEX_ES_CONCISE_01.md).

## 2026-11-24 — FLEX-ES-CONCISE-01 E1 ejecutado

Una carga y una generación CPU autorizadas. 264,43 s de generación,
130,94 s de TTFT y 169 tokens de salida. Pregunta en español seguida
de un bloque de respuesta, con rechazo estructural y terminal `FAILED`.
Salida nativa conservada, cgroup retirado y StageLease liberado.
[Análisis, telemetría y ficha ciega](DQ_FLEX_ES_E1_RESULTADO.md).

## 2026-11-24 — FLEX-ES-CONCISE-STOP-01 E1 sellado

Preflight CPU y pruebas offline del criterio de parada conformes. Replay
del control español con 29 tokens de texto evitables y 23,04 s estimados.
Cero inferencias. [Plan y evidencia](DQ_FLEX_ES_CONCISE_STOP_01.md).

## 2026-11-24 — FLEX-ES-CONCISE-STOP-01 E1 ejecutado y B sellado

Una generación CPU de 239,52 s y 139 tokens. Parada de bloque confirmada
y forma aceptada. Terminal FAILED por cgroup todavía presente en el
primer postflight. Cgroup retirado y StageLease liberado por
reconciliación. B pasó el preflight sin inferir.
[Resultado y siguiente plan](DQ_FLEX_ES_STOP_E1_RESULTADO.md).

## 2026-11-24 — B Top-10 × 1 conforme y C sellado

B generó en 182,66 s y verificó el postflight en el mismo intento.
Diez entradas, 2.720 tokens visuales, parada de bloque y pregunta
idéntica a A. C conserva 39 JPEG únicos, 6.928 tokens visuales y
preflight conforme. [Resultado y plan C](DQ_MULTIVISUAL_B_RESULTADO_C_PLAN.md).

## 2026-11-24 — C Top-10 × hasta 4 detenido por DQ56

39 JPEG agrupados y una llamada iniciada tras la carga CPU.
STOPPED_MEMORY por aumento global de pswpin de una página.
Sin salida nativa. Cgroup retirado y StageLease liberado.
[Resultado y comparación A/B/C](DQ_MULTIVISUAL_C_RESULTADO.md).

## 2026-11-24 — Par development H33 Flexible–Batch sellado

E0 exhaustivo archivado y panel B común de diez JPEG. Paradas y
proyección de ambos brazos verificadas offline. Dos preflights CPU
sin inferencia, permisos pendientes. [Plan pareado](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md).

## 2026-11-24 — C2 E1 sellado sin inferencia

Último ensayo multivisual pendiente de autorización. Veinte JPEG
únicos a 448 px y 3.552 tokens visuales de 3.949 totales.
[Plan C2 y preflight](DQ_MULTIVISUAL_C2_PLAN.md).

## 2026-11-24 — C2 detenido y experimentación visual cerrada

C2 cargó el checkpoint en CPU e inició una generación con veinte
JPEG. DQ56 detuvo el intento por dos lecturas globales de swap.
Cgroup retirado, StageLease liberado y salida sin producir.
Comparación final A/B/C2 y archivo de los cuatro intentos.
[Resultados](DQ_MULTIVISUAL_CIERRE.md).

## 2026-11-24 — H33 Flexible E0 con testigo único

Perfil B, preflight bajo StageLease y terminal `SUCCEEDED`.
Una pregunta principal y cero aclaraciones. Carga 3,37 s,
TTFT 80,78 s y generación 195,95 s, con 150 tokens y parada
`question_block_closed`. DQ56 registró 198 muestras OK.
Cgroup retirado y StageLease liberado. La evaluación humana y el
refinamiento quedan pendientes de la respuesta literal. Se conserva
la revisión técnica del panel fuera de la sesión del testigo.
[Recibo del intento](../.runtime/dq-flex-batch-development/flexible/analysis.initial.json).

## 2026-11-24 — Qwen textual E1 H33 archivado con rechazo semántico

Una llamada CPU de 75,38 s tras 0,36 s de carga, con guardas y cierre
verificados. Se preservó la salida literal. La revisión previa a
CT2L detectó omisiones de la descripción y de la respuesta literal.
[Resultado](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#resultado-de-qwen-e1).


## 2026-11-25 — H33 Qwen E1 fidelidad v2 en CPU

Una carga de 0,340 s y una generación de 100,081 s. Entrada real de
480 tokens sin truncamiento. Texto visible de 150 tokens al
retokenizarlo. La telemetría sellada carece de tokens generados y
motivo de parada. CLIP contabilizó 153 de 300 posiciones. El cierre
y las guardas se verificaron. Se archivó la salida con rechazo por
pérdida del color de los ornamentos.
[Comparación y recibos](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#resultado-de-qwen-e1-fidelidad-v2).

## 2026-11-25 — H33 E1 recuperación administrativa por bloques

Cotejo offline del original y Q1, con cero cargas y generaciones.
Las salidas Qwen v1 y v2 quedan como evidencia de cobertura. La
auditoría CLIP verificó 120 posiciones de la traducción inicial, 35
de Q1 por separado y 153 al concatenarlas. CT2L E1 pasó el preflight
de preparación y espera autorización de recuperación.
[Recuperación y preflight](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#recuperación-administrativa-de-h33-e1).


## 2026-11-25 — H33 E1 revisión previa de variante

Revisión offline del texto sellado, con 153 posiciones CLIP y
preflight vivo conforme. La procedencia y el contenido se
clasificaron como traducción administrativa literal al inglés.
La falta de revisión `en_cartographic` bloqueó la ejecución.
Cero cargas y recuperaciones.
[Recibo y limitaciones](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#comprobación-de-variante-antes-de-ct2l-e1).


## 2026-11-25 — H33 preparación Qwen en_cartographic por bloques

Preflight offline de 666 tokens de entrada con
`enable_thinking=False` y preflight de host conforme. La única
generación pendiente solicitará dos bloques separados. La
preparación produjo cero cargas y cero inferencias de modelo.
Veinticinco pruebas específicas pasaron.
[Expediente H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#h33-e1-pendiente-de-qwen-nativo).

## 2026-11-25 — H33 Qwen cartográfico con STOP de memoria

El preflight vivo fue conforme. La guarda detuvo el único intento
al detectar un segundo episodio de reclaim directo global en
3,503 s. El total supervisado fue de 69,799 s. Se verificó el
cierre de recursos. El worker no publicó texto ni telemetría nativa,
por lo que no hay resultado semántico ni comprobación CLIP nueva.
[Recibo y alcance](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#parada-de-memoria-de-qwen-cartográfico-en-h33).

## 2026-11-25 — H33 reemisión CPU detenida por reclaim local

El único arranque autorizado se detuvo con `STOPPED_MEMORY`.
La muestra detectó 598 páginas de reclaim directo en el cgroup, sin
swap ni OOM. El total supervisado fue de 50,735 s. Se verificó el
cierre y no se publicaron bloques.
[Telemetría y limitaciones](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#parada-de-la-reemisión-cpu-de-h33).


## 2026-11-25 — Prueba offline del diálogo Flexible en el MVP

Flujo E0–E3 simulado con verificación de contrato, revisión de un terminal
de memoria archivado y prueba en Chromium sobre FastAPI y Nginx.
El tokenizador CLIP auditó los textos sintéticos sin cargar el encoder.
[Configuración, comprobaciones y artefactos](MVP_DIALOGUEVPR.md#verificación).

## 2026-11-26 — Recuperación asistida del texto E1 del MVP

Sesión sintética sin GT, destinada a validar el pipeline. El segundo Qwen E1
produjo un texto fiel a las siete observaciones nuevas y propuso sustituir
la unidad `0.1`. La revisión rechazó la sustitución porque la respuesta
humana amplía E0. El operador aplicó el recibo autorizado y reutilizó el
texto sin cambios con `replaces: []`. El expediente registra recuperación
asistida, cero nuevas inferencias Qwen y actualización textual no autónoma.

CLIP confirmó 84 tokens de contenido y dos especiales, sin truncamiento.
El preflight de CT2L E1 validó el plan CUDA FP32 con `direct_mmap` para los
253 candidatos. La sesión espera la autorización de un único lanzamiento
con cero reintentos. La recuperación conserva la puntuación coseno original
como criterio del ranking y los tamaños Top-50 y Top-10 de la salida prevista.

## 2026-11-26 — Primer ciclo interactivo E0–E1 del MVP

CT2L E1 `f6ec16b8-18e5-4d78-9523-d39480693c75` completó la búsqueda
exhaustiva autorizada en CUDA FP32 y con `direct_mmap`. Se conservaron E0,
la respuesta literal y la procedencia asistida de E1. El ciclo supervisado
desde la transición a recuperación hasta el panel duró 33,72 s. El
postflight confirmó salida 0, cgroup retirado y liberación de StageLease.
Jaccard@10 fue 7/13 y Jaccard@50 fue 43/57. Los cambios describen el
comportamiento del pipeline en una sesión sintética sin GT, excluida
de la evaluación de precisión.

Chromium reprodujo el SSE real desde la revisión 39 a la 44 y comprobó que
el ranking y el mapa cambian a E1 sin recargar la vista. Q2
`ba746935-a8aa-4dcf-b582-a64e10640d54` quedó preparada con 10/10 vistas y
preflight conforme. Cero nuevas inferencias Qwen y cero reintentos.

## 2026-11-26 — DQ-Pilot Q2 en el MVP

Sesión sintética sin GT. La única ejecución Q2 usó CPU BF16/SDPA y las
diez fotografías independientes del Top-10 de E1. El prompt sellado
incluyó la descripción inicial, Q1, su respuesta literal y la descripción
acumulada E1. Se observaron 3.399 tokens de entrada, 2.820 visuales y
147 generados. TTFT de 86,24 s, generación de 199,74 s y 229,59 s desde
la entrada a la etapa hasta la transición SSE a espera de respuesta.

El operador aceptó y publicó la pregunta nativa. La revisión manual
encontró solapamiento parcial con las calles estrechas que ya constaban
como salidas de la plaza. Los tipos y la posición concreta de las bocas
respecto a los edificios pueden añadir información si el testigo los
distingue. El postflight confirmó liberación. Se conservó la pregunta
literal en el frontend y no se introdujo ninguna respuesta.

## 2026-11-26 — Recepción de la respuesta a Q2 y sellado de E2

Respuesta literal recibida desde el navegador en la sesión sintética
`0a05bd4d-a25d-43d4-90c6-1b0f1b3aa826`, sin GT y excluida de la
evaluación de precisión geográfica. Consta una sola vez, asociada a Q2.
SHA-256 del literal
`e8365d4725c4c2fea51f039823eaf972a333f867c107e438624562667430754d`.

El operador selló Qwen E2 `5a980260-4de9-4723-bbd6-5c5361416621` con
Flexible v3. Las revisiones SSE 48–50 registran la recepción, la etapa
textual y la espera de autorización. El preflight original y su
reverificación dieron `PASS_NO_INFERENCE`. Los rankings y reservas de
E0 y E1 se conservaron íntegros. La salida esperada añade unidades con
`replaces: []`. La autonomía queda pendiente de la ejecución autorizada.

## 2026-11-26 — Qwen E2 y protección de las unidades anteriores

Único lanzamiento real de Qwen E2 en la sesión sintética sin GT
`0a05bd4d-a25d-43d4-90c6-1b0f1b3aa826`. Operación
`5a980260-4de9-4723-bbd6-5c5361416621`. La unidad nativa conservó las siete
observaciones nuevas, pero propuso sustituir `0.1` y `1.1` sin corrección
humana. El operador rechazó la propuesta y la sesión quedó en
`INVALID_TEXT`. La salida y la revisión se conservan en su expediente.

El preflight y postflight fueron conformes, con salida 0 y liberación de
StageLease. La inferencia usó 399 tokens de entrada y 85 de salida.
Se conservaron las unidades y rankings válidos hasta E1 y su procedencia
asistida. No se aplicó una recuperación, no se auditó una consulta E2 y no
se preparó CT2L E2. Cero reintentos.

## 2026-11-26 — Recuperación asistida E2 y validación offline de Flexible v4

Las propuestas injustificadas de sustitución de E1 y E2 se conservaron
junto con sus revisiones. La recuperación autorizada de E2 reutilizó
literalmente el texto nativo, retiró las dos sustituciones y mantuvo las
unidades anteriores. E1 y E2 son actualizaciones asistidas de una sesión
sintética sin GT, excluida de la evaluación de precisión.

El tokenizador CLIP contó 144 tokens de contenido y dos especiales, sin
truncamiento. Pasaron 65 pruebas localizadas y las regresiones con los
expedientes reales E1 y E2. Flexible v4 queda pendiente de validación real
en E3. Durante esta recuperación no se efectuó ninguna inferencia Qwen.

## 2026-11-26 — CT2L E2 y preparación de Q3 en el MVP

CT2L E2 completó el único lanzamiento autorizado en CUDA FP32 y
`direct_mmap`. Se guardaron los 253 candidatos, el Top-50 y el Top-10
con similitudes coseno originales y se conservaron los rankings anteriores.
El postflight confirmó código 0, retirada del cgroup y liberación de
StageLease. Jaccard@10 y @50 fueron 5/15 y 42/58 frente a E0, y 7/13
y 45/55 frente a E1. La sesión es sintética, sin GT y con recuperaciones
asistidas en E1 y E2.

Chromium verificó la actualización por SSE, el historial y la selección
sincronizada con el mapa. El panel B_adaptive obtuvo 9/10. Q3 quedó sellada
y pendiente de autorización. Cero nuevas inferencias Qwen y cero reintentos.

## 2026-11-26 — DQ-Pilot Q3 en el MVP

El único lanzamiento de Q3 completó la generación con CPU BF16/SDPA
y nueve fotos del Top-10 de E2. El candidato del puesto 5 conservó su
posición con ausencia explícita de evidencia visual. El modelo utilizó
3.284 tokens de entrada, 2.540 visuales y 125 generados. TTFT de 80,98 s,
generación de 177,20 s y tiempo supervisado de 207,09 s.

El operador aceptó y publicó la pregunta nativa sobre árboles y su
distribución en la plaza. El rasgo es nuevo respecto a Q1, Q2 y la
descripción acumulada E2. El postflight acreditó código 0, retirada del
cgroup y liberación de StageLease. Se conservaron los tres rankings,
las tres reservas y el historial de la sesión sintética sin GT.

## 2026-11-26 — Recepción de la respuesta a Q3 y sellado de E3

La última respuesta literal se recibió desde el navegador una sola vez,
asociada a Q3 en la sesión sintética
`0a05bd4d-a25d-43d4-90c6-1b0f1b3aa826`, sin GT y excluida de la
evaluación de precisión geográfica. SHA-256 del literal
`03bd5637789ad2ec5714cb193bb17dfbfc8c5fe36c0b878dc52f1c716ef092b1`.

Las revisiones SSE 67–69 registran la recepción, el paso textual y la
espera de autorización. E3 `7a98eca9-e158-4bae-b0be-24ebf6051760` se
preparó automáticamente con Flexible v4 y preflight conforme. El prompt
incluye las tres unidades activas, Q3 y la respuesta literal. Se
conservaron los tres rankings y reservas. La validación real de v4
requiere la autorización de E3.

## 2026-11-26 — Validación real de la salida ordinaria Flexible v4

Qwen E3 `7a98eca9-e158-4bae-b0be-24ebf6051760` completó su único
lanzamiento con 436 tokens de entrada y 60 de salida. El JSON nativo
contiene una unidad con el único campo `text`. Conserva los cuantificadores,
la negación y la distribución del arbolado. Se archivó la salida literal
y el postflight verificó la liberación de recursos.

La revisión operativa del MVP sigue siendo obligatoria para incorporar
una adición. La sesión quedó en `awaiting_text_review`, sin aprobación
manual ni recuperación asistida en E3. La auditoría diagnóstica del
candidato contó 200 de 300 posiciones sin truncamiento y no materializó
una consulta oficial. E2 sigue siendo el último estado válido. CT2L E3
no se preparó. Cero reintentos.

## 2026-11-26 — Incorporación literal de E3 mediante aprobación explícita

Flexible v4 produjo en inferencia real una unidad de texto sin
sustituciones. La revisión observó fidelidad a la respuesta sobre
arbolado, con menor precisión terminológica de «planters» para
«alcorques». La sesión se detuvo en la espera normal de revisión.

El usuario autorizó expresamente incorporar la unidad literal. El
recibo vincula los hashes de autorización, propuesta y salida nativa.
La unidad E3 se incorporó sin cambiar el texto ni las unidades E0–E2.
Es una incorporación aprobada manualmente, con procedencia nativa y
sin recuperación administrativa de E3. La sesión es sintética, sin GT,
con recuperaciones asistidas en E1 y E2. CT2L E3 requiere su propia
autorización y queda pendiente la validación de una sesión autónoma.

## 2026-11-26 — CT2L E3 y cierre real de DialogueVPR

CT2L E3 `a4f389ea-c6d0-4ee5-a7b6-8cc998b46f95` completó el único
lanzamiento sobre 253 candidatos en CUDA FP32 con `direct_mmap`.
El postflight confirmó salida 0, cgroup retirado y StageLease liberado.
Jaccard@10 frente a E0/E1/E2 fue 4/16, 6/14 y 9/11. Jaccard@50
fue 38/62, 41/59 y 44/56. La sesión cerró con tres preguntas, cuatro
rankings y sus reservas Top-50. Chromium verificó el resultado E3
y el historial mediante SSE. La sesión sintética sin GT conserva
las recuperaciones asistidas de E1/E2 y la aprobación manual de E3.

## 2026-11-26 — Preparación offline de autonomía y abstención

La sesión cerrada se conservó byte a byte. Sus propuestas E1 y E2
siguen requiriendo la vía de revisión. La propuesta archivada de E3
queda fuera de la gramática acotada y conserva su aprobación manual.
El diagnóstico CLIP oficial se reprodujo con 200 de 300 posiciones.

La proyección offline a `refinement_result/v1` verificó los 253
candidatos y la reserva de 50, vinculados a los manifiestos F1/F4.
Se verificaron el CRS del catálogo, el hash del snapshot F2 y su
correspondencia con la procedencia F3. F2 y la fuente visual F4
tienen identidades distintas. No se ejecutó el verificador OSM.
El piloto H36 quedó predeclarado sin ejecución ni inferencias.

## 2026-11-26 — Admisión general offline y preflight de una sesión nueva

La regresión leyó los terminales nativos E1, E2 y E3. E1 y E2 conservan
su ruta de revisión por las sustituciones de v2/v3. Flexible v4 admitió
E3 en memoria con política general, las mismas cuatro unidades activas
y 200 de 300 posiciones de CLIP. Se comprobaron 314 JSON históricos
por SHA-256. Pasaron 103 pruebas localizadas de Python y 10 de frontend.

La sesión sintética `e5bbb00a-4823-4e6e-9ae8-8815488ea881` se preparó con
Flexible v4, admisión general, abstención automática, B_adaptive (mínimo
9/10), hasta tres preguntas y Top-50 dinámico de CT2L exhaustivo. El
preflight de Qwen E0 `6edbb6b4-feed-4c99-a107-9dfdfd7c2d68` registró
`PASS_NO_INFERENCE` y 188,53 MiB libres. El plan admite un solo
lanzamiento con cero reintentos. Chromium reabrió la sesión nueva y
mostró el estado de espera junto con el literal en el historial. Cero
nuevas inferencias.

## 2026-11-26 — CrossText2Loc E0 y preflight de DQ-Pilot Q1

La sesión sintética `e5bbb00a-4823-4e6e-9ae8-8815488ea881` completó CT2L E0
`c696c71a-69d5-421e-91f8-8a1fb9d41df1` con un lanzamiento real y cero
reintentos. Se conservó la consulta nativa de 60 posiciones CLIP con su
admisión operativa general. CUDA FP32 con `direct_mmap` puntuó los 253
candidatos y persistió el ranking exhaustivo y la reserva Top-50 con las
similitudes coseno originales. La sesión se excluye de la evaluación de
precisión geográfica.

El runtime midió 276,66 ms, con 275,36 ms de codificación y 0,56 ms de
ranking. El pico RSS del worker fue de 2,32 GiB. El preflight en vivo
superó las guardas. El postflight registró salida 0, ausencia de OOM,
cgroup eliminado, ausencia de procesos CUDA y liberación de StageLease.
El endpoint del frontend reprodujo las transiciones SSE 13–15. Firefox
mostró las mismas diez celdas en la API, la lista y el mapa, y confirmó
la selección en ambos sentidos.

Q1 `876700fa-84a5-438b-8b9c-087a59afb1b3` quedó pendiente de autorización
con `PASS_NO_INFERENCE`, panel B_adaptive de 10/10 fotos independientes
de hasta 560 px y abstención automática activa. Hubo cero inferencias
Qwen nuevas. Sigue pendiente la validación real de Q1 y, si se genera
una pregunta, la incorporación de una respuesta libre.

## 2026-11-27 — Intento autónomo de DQ-Pilot Q1

El supervisor lanzó una vez Q1 `876700fa-84a5-438b-8b9c-087a59afb1b3`
en la sesión sintética `e5bbb00a-4823-4e6e-9ae8-8815488ea881`, tras
verificar los tres SHA-256 autorizados y obtener `PASS_NO_INFERENCE`
en vivo. El panel sellado cubrió 10/10 candidatos. Se mantuvieron CPU
BF16, SDPA, abstención automática y un límite de cgroup de 32 GiB.

El monitor detuvo la etapa `MODEL_LOADING` con `cgroup_memory_pressure`. El PSI del cgroup
aumentó 7.871 µs. La misma muestra registró 64 páginas adicionales
en cada contador global
`pgscan_direct` y `pgsteal_direct`. El preflight midió 87,41 GiB de
RAM disponible, 16 GiB de swap ocupada sin intercambio durante la
muestra, PSI avg10 de 0 y 158,88 GiB libres. El pico del cgroup
registrado por systemd fue 14,30 GiB y el RSS máximo observado por la
sonda del worker, 45,10 MiB. La unidad recibió SIGTERM unos 16 s después
de empezar. La transición SSE a `STOPPED_MEMORY` se publicó unos 41 s
después de pasar a la etapa de pregunta. La carga quedó incompleta y
no hubo TTFT, generación, salida nativa, pregunta ni abstención.

El postflight acreditó salida 15 sin OOM, cgroup eliminado, worker
liberado, ausencia de procesos CUDA y StageLease liberado.
SHA-256 del postflight:
`8ae04585b4b64f7e46d6153808af25107503c7b3875fd0285de00e278aec8f8f`.
Se preservaron E0 y el panel inicial. El histórico conservó 253
candidatos y Top-50 por etapa de E0 a E3, tres preguntas y tres respuestas.
La API sirvió 28 JPEG cuyos hashes coinciden con los del expediente.
Los 314 JSON históricos y los 28 JPEG mantuvieron su SHA-256 entre la
comprobación inicial y final. Chromium comprobó ambas URL, el historial,
las diez geometrías de cada Top-10 en MapLibre y la selección sincronizada
en ambos sentidos. La sesión autónoma mostró la parada por memoria sin
campo de respuesta y el endpoint SSE reprodujo `STOPPED_MEMORY` como
evento 18. Cero reintentos e inferencias adicionales.

## 2026-11-27 — Verificación SHA-256 de Q1 con retención reducida de caché

El checkout autónomo verifica los shards por bloques de 1 MiB con un
búfer reutilizable y `RWF_DONTCACHE`. El recibo de hashes permanece
compatible. La verificación, la carga de pesos, el preprocesado visual
y la generación tienen eventos separados y vinculados por tiempo
monotónico a las muestras de memoria.

Diez pruebas offline pasaron. La reproducción de Q1, Q2 y Q3 históricas
comparó los 132, 200 y 179 veredictos sellados y obtuvo `OK` en todos.
Q1 autónoma conservó `STOP/cgroup_memory_pressure` en la muestra 17.
El archivo de `MemoryGuard` conserva el SHA-256 archivado.

En ext4 de la PGX, tres mediciones por método y estado usaron archivos
sintéticos de 4 MiB más 123 bytes. Todos produjeron el mismo SHA-256.
Con 0 páginas residentes al inicio, la lectura anterior dejó 1.025
páginas residentes y la nueva dejó 0 en las tres mediciones. Con 1.025
páginas al inicio, ambas conservaron las 1.025. Las medianas en frío
fueron 2,91 y 3,36 ms respectivamente. La residencia se midió al
principio y al final. El ensayo carece de información sobre el pico
transitorio y el comportamiento de los shards reales.

La operación independiente `e3058b44-55b3-4627-aae3-24ab12c7150f`
pasó el preflight vivo con cinco muestras, 89,07 GiB de RAM disponible,
158,68 GiB libres y cero bytes de shards leídos. El plan requiere
verificar 16.600.357.324 bytes en 17 archivos, incluidos cuatro shards,
bajo StageLease y el cgroup de 32 GiB. Los cinco auxiliares adicionales
coinciden con los identificadores de blob y revisión de su metadata
local y quedaron sellados por SHA-256. La validación real sigue pendiente
de autorización específica. Cero cargas, inferencias y reintentos.

## 2026-11-27 — Verificación real de shards y preparación de Q1

El preflight vivo del único lanzamiento autorizado pasó con cinco
muestras, 89,05 GiB de RAM disponible, 158,68 GiB libres, PSI avg10 de
cero y sin deltas bloqueantes. La operación
`e3058b44-55b3-4627-aae3-24ab12c7150f` verificó los 17 SHA-256 y
16.600.357.324 bytes en 8,920 s (1,73 GiB/s). Se empleó
`RWF_DONTCACHE` con bloques de 1 MiB. Los cuatro shards tardaron
2,568, 2,284, 2,284 y 1,245 s de lectura respectivamente.

La residencia observada antes de leer cada shard y la observación
posterior al postflight sumaron 3.740.637 de 4.048.931 páginas en ambos
casos. Las cuatro cuentas individuales coincidieron. El ensayo acredita
la verificación con esa residencia inicial, parcialmente caliente.
El pico del cgroup fue 41,98 MiB según systemd y el RSS agregado
muestreado, 46,86 MiB. El máximo muestreado de memoria anónima fue
29,98 MiB y el de caché de archivos, 452 KiB. Las 11 muestras
registraron cero deltas de PSI, reclaim directo, swap y OOM.
Los contadores locales registraron 11.239 fallos de página, cero mayores,
sin incremento de `memory.events` ni reclaim de fondo. El postflight
confirmó código 0, cgroup retirado y StageLease liberado.

La nueva Q1 `8f0ce5bb-c07c-4e00-91bf-94f78db806e8` tiene preflight
`PASS_NO_INFERENCE` y espera autorización. Los JPEG y el recibo de
preprocesado se reutilizaron por hash. La operación detenida conserva su
expediente. Ambas sesiones siguen accesibles con los mismos resultados
y fotos verificados. Cero cargas de pesos, procesamiento de fotografías,
llamadas a generación, inferencias y reintentos.

## 2026-11-27 — Q1 bloqueada en el preflight vivo por la raíz del runtime

La autorización del plan `8f0ce5bb-c07c-4e00-91bf-94f78db806e8`
coincidió con los hashes sellados. El preflight vivo del servicio de
18088 rechazó la comprobación de archivos antes del muestreo de recursos.
El servicio resuelve el código nativo bajo `.runtime/mvp-native` y
el plan está sellado con `.runtime/mvp-general-development/native`.
Discrepan `run_dq_cpu_resident.py`, `run_dq_cpu_worker.py` y
`dq_pilot_gb10_runtime_v1.py`. El servicio publicó
`WORKER_INTERRUPTED` en SSE con la causa interna
`archivos del plan divergentes`.

No consta claim, unidad, arranque de worker, carga de modelo ni
postflight. La sesión autónoma conserva E0, 253 candidatos, Top-50,
Top-10 y panel 10/10. La demostración de 8080 y los expedientes sellados
conservaron sus hashes. El siguiente paso es vincular solo el servicio
autónomo al runtime del plan y verificar la vinculación antes de una
nueva autorización. Cero reintentos e inferencias.

## 2026-11-27 — Q1 superó la carga y terminó con abstención inválida

El único lanzamiento de `00d51485-9df7-4adb-88b3-93c7cab170a6` pasó
el preflight vivo con 90,01 GiB de RAM disponible, 158,67 GiB libres
y cgroup de 32 GiB. Verificó los cuatro shards y 16.584.414.544 bytes
con `RWF_DONTCACHE` en 8,939 s. La residencia inicial fue de 3.740.637
páginas de los shards (92,38 %). Cargó el modelo en 3,961 s y preparó
las diez imágenes en 43,64 ms. La entrada tuvo 3.566 tokens, incluidos
3.000 visuales. TTFT de 92,804 s, generación de 97,474 s, siete tokens
generados y 113,278 s de vida del worker. El SSE publicó la parada
130,990 s después de entrar en la etapa de pregunta.

La salida completa fue `<no_useful_question>`. La generación registró
`eos_or_stop_token`. La validación rechazó el bloque incompleto por
`native_output:invalid_flexible_decision`. La sesión quedó en
`stopped/INVALID_ABSTENTION`, sin pregunta ni cierre por abstención.
E0 conserva el ranking de 253 candidatos, reserva Top-50 y panel 10/10.

Picos de memoria de 17,24 GiB de RSS agregado y 3,70 GiB de cgroup.
La memoria anónima y la caché de archivos alcanzaron 2.497,20 y
1.167,90 MiB respectivamente. Las 108 muestras quedaron en `OK`,
con cero incrementos de PSI local o global, reclaim, intercambio y
`memory.events`. El cgroup registró 3.050.801 fallos de página, 2.495
mayores. El postflight confirmó salida 1 por rechazo de la salida,
sin OOM, cgroup retirado y StageLease liberado. Una carga y una
generación autorizadas. Cero reintentos e inferencias adicionales.

## 2026-11-27 — Diagnóstico de EOS y abstención compacta v2

En Q1 `00d51485-9df7-4adb-88b3-93c7cab170a6`, el código asignó
`eos_or_stop_token` porque el último ID generado pertenecía a
`[151645, 151643]`. La parada estructural requería un bloque íntegro
en el sufijo generado y se excluía al recibir EOS. No se archivaron
los siete IDs exactos. La retokenización de la salida visible produce
seis tokens y cualquiera de los dos EOS da la misma cadena al omitir
especiales. El ID exacto sigue indeterminado. La métrica registra siete
tokens sobre un límite de 1.024. El fallo ocurrió al validar una salida
incompleta. Las métricas de ejecución técnica se conservan en la
entrada anterior, con 566 tokens de entrada restantes tras los 3.000
visuales.

El original de DQ-Pilot y las tres preguntas históricas se centran en
la salida `<think>…</think><question>…</question>`. La extensión v1
exigía una segunda estructura XML, un motivo y un bloque de razonamiento
también para abstenerse. La versión `dq-flexible-abstention-v2` mantiene
la rama histórica de pregunta. La rama de abstención admite una única
línea `ABSTENER: <motivo>` con vocabulario cerrado y fin por EOS.
Una etiqueta, un motivo parcial, una salida mixta o una secuencia
truncada se rechazan. La nueva telemetría privada conserva los IDs,
sus decodificaciones, el último ID, EOS y PAD efectivos y la decisión
del criterio estructural.

Cincuenta pruebas focalizadas pasaron. Las tres preguntas archivadas
se volvieron a proyectar con el mismo texto público. La Q1
`e73490e2-a600-421a-b29f-68e81065af40` conserva E0 y panel 10/10 y
pasó el preflight de preparación desde 18088. Las pruebas offline
acreditan el contrato. El comportamiento del modelo con el prompt
v2 queda pendiente de la ejecución autorizada. Cero inferencias,
cargas de pesos y reintentos.

## 2026-11-27 — Q1 compacta v2 detenida por referencia a la imagen

Q1 `e73490e2-a600-421a-b29f-68e81065af40` pasó el preflight vivo bajo
StageLease con el runtime sellado, cinco muestras, 89,97 GiB de RAM
disponible, PSI de memoria avg10 de 0,00 % y cgroup de 32 GiB. La
verificación SHA-256 del propio lanzamiento cubrió los cuatro shards
(16.584.414.544 bytes) en 8,314 s con `RWF_DONTCACHE` y búfer de 1 MiB.

DQ-Pilot generó un bloque de pregunta completo. El criterio estructural
`question_block_closed` coincidió en el token 98 (ID 397). El validador
operativo rechazó la referencia «en la imagen» con
`question:internal_or_ambiguous_reference`. El SSE 36 publicó
`stopped/INVALID_QUESTION`. Firefox confirmó el aviso de rechazo y los
diez candidatos visibles, sin formulario de respuesta. La sesión
conservó E0, el ranking exhaustivo de 253 candidatos, el Top-50 y el
panel 10/10. Quedan pendientes la abstención válida en ejecución real,
la publicación de una pregunta válida en este perfil y las respuestas
libres autónomas.

La carga duró 3,229 s, la preparación visual 46,710 ms y el TTFT
92,640 s. De los 3.592 tokens de entrada, 3.000 fueron visuales. La
generación de 98 tokens duró 169,286 s. Transcurrieron 200,479 s desde
la entrada en la etapa de pregunta hasta el SSE de parada. Picos
observados de 17,19 GiB de RSS y 2,50 GiB de cgroup. El MemoryGuard
registró 173 muestras en cada monitor, todas en `OK`, sin incrementos
observados de PSI global o local, reclaim, swap ni `memory.events`.
El postflight acreditó salida 1 por rechazo de validación, sin OOM,
cgroup retirado y StageLease liberado.

El expediente nuevo está en
`.runtime/mvp-general-development/operations/e73490e2-a600-421a-b29f-68e81065af40/`.
`execution/private/native-output.json` conserva la salida y
`execution/private/generation-metadata.json` los IDs y decodificaciones.
`execution/host-decision.json` registra el rechazo. Los monitores
están en `dq56-control/` y el preflight vivo y el postflight en
`state/<sha256-operación>/intent.json` y `decision.json`, respectivamente.
Un lanzamiento, una carga, una generación y cero reintentos.

## 2026-11-27 — Q1 preparada con instrucciones dirigidas al testigo

El panel sellado tiene contrastes potenciales entre calles estrechas, plazas
abiertas, soportales, fachadas y vegetación. Varios encuadres muestran solo
un tramo de calle, por lo que la visibilidad desde el punto de vista del
testigo sigue siendo incierta. El prompt anterior pedía contraste y aludía
a imágenes internas, pero dejaba implícito que toda pregunta debía referirse
al lugar físico y evitar solicitudes generales o repetidas.

`dq-flexible-observer-v1` agrega una instrucción de sistema para elegir un
contraste visible y concreto, pedir información aún desconocida y dirigir la
pregunta al testigo. Mantiene el formato histórico y `dq-flexible-abstention-v2`.
Las tres preguntas archivadas conservan su proyección. Las comprobaciones
offline confirmaron el rechazo histórico, los duplicados exactos y la
admisión de preguntas que profundizan en un atributo conocido. El validador
operativo se conserva. Puede dejar pasar formulaciones genéricas y menciones
como «el panel». La novedad y la capacidad discriminativa siguen sujetas a
valoración semántica.

Q1 `32058224-cfae-4555-b171-436c21fe318c` obtuvo `PASS_NO_INFERENCE` desde
la API de 18088 en la sesión `e5bbb00a-4823-4e6e-9ae8-8815488ea881`. E0,
el ranking exhaustivo, la reserva Top-50 y las diez fotos conservan sus
identidades. El expediente de `INVALID_QUESTION` queda archivado. La nueva
operación espera autorización específica. Cero arranques de worker de
inferencia, cargas de pesos e inferencias.

## 2026-11-27 — Q1 con instrucciones al testigo vuelve a ser rechazada

Q1 `32058224-cfae-4555-b171-436c21fe318c` pasó el preflight vivo con
`dq-flexible-observer-v1` y `dq-flexible-abstention-v2`. StageLease estaba
libre. El servicio acreditó el runtime sellado, cinco muestras, 89,98 GiB
de RAM disponible, PSI avg10 de 0,00 % y cgroup de 32 GiB.

El modelo generó un bloque de pregunta completo y terminó por
`question_block_closed` en el token 112 (ID 397). Volvió a preguntar cómo
estaba pavimentada la plaza «en la imagen» y añadió una aclaración abierta.
El validador rechazó la referencia interna con
`question:internal_or_ambiguous_reference`. El SSE 43 publicó
`stopped/INVALID_QUESTION` a las 17:55:03 CET. Se conservaron E0,
los 253 candidatos, el Top-50, el Top-10, el panel y los expedientes previos.

El worker verificó los cuatro shards en 8,323 s con `RWF_DONTCACHE` y
búfer de 1 MiB. Carga de pesos de 3,235 s, preprocesamiento visual de
50,884 ms, entrada de 3.857 tokens con 3.000 visuales, TTFT de 104,066 s
y generación de 191,959 s. Ventana monitorizada de 205,691 s y
222,801 s desde la etapa Q1 al SSE final. Picos muestreados de 17,31 GiB
de RSS y 2,61 GiB de cgroup. Los dos monitores registraron 194 muestras
cada uno en `OK`, con cero incrementos de PSI local o global, reclaim,
swap y `memory.events`. El postflight acreditó salida 1 por validación,
sin OOM, con cgroup retirado y StageLease liberado.

La salida completa, los IDs, las decodificaciones, el rechazo y las trazas
quedan en `.runtime/mvp-general-development/operations/32058224-cfae-4555-b171-436c21fe318c/`.
Un lanzamiento, una carga, una generación y cero reintentos. La
configuración histórica de generación queda como alternativa de cierre
pendiente de autorización. La validación de abstención puede continuar
por separado en el piloto previsto.

## 2026-11-27 — Q1 de respaldo con generación histórica preparada

Los tres expedientes de pregunta de la sesión
`0a05bd4d-a25d-43d4-90c6-1b0f1b3aa826` coinciden en el prompt Flexible
en español, el mensaje de tarea, el índice 2, la semilla 42, el perfil
B_adaptive y los parámetros de generación. El SHA-256 del prompt de
sistema es `15c9c1acc75d72117ae81686abc41ae073a18e047a1b6488b70224fd72042ff3`.
Las tres preguntas mantienen su proyección pública bajo el validador actual.
La operación nueva conserva el contexto literal y las fotos de la sesión
autónoma.

La política `historical-question-fallback-v1` queda ligada al snapshot
previo mediante un recibo de linaje. Se desactivó la abstención en la
sesión y en el servicio de 18088 con una configuración temporal del servicio.
La rama de pregunta sigue usando el criterio histórico de cierre y registra
IDs de tokens y decodificaciones en el expediente privado. Se mantienen
Flexible v4, admisión general, runtime CPU y guardas.

Una pregunta inválida con liberación acreditada finaliza la continuación
como `completed/INVALID_QUESTION` conservando el último ranking, la reserva
y las rondas efectivamente completadas. El rechazo se conserva en su
expediente. Los fallos de recursos, de ejecución y de liberación conservan
sus estados propios. Se mantiene el cierre voluntario y el máximo de tres
rondas. La proyección offline `refinement_result/v1` con los manifiestos
sellados de E0 entregó 253 candidatos y un Top-50 con cero turnos.

Q1 `a7f18b26-bccd-45b3-beb8-9c9af06d417b` obtuvo
`PASS_NO_INFERENCE` desde 18088 y espera autorización específica en la
misma sesión autónoma. El expediente nuevo conserva el snapshot previo
y la comprobación offline de handoff. Cero inferencias, cargas de pesos
y reintentos.

## 2026-11-27 — Q1 histórica interrumpida por MemoryGuard

La operación `a7f18b26-bccd-45b3-beb8-9c9af06d417b` superó el
preflight vivo con 89,90 GiB de RAM disponible, PSI avg10 de 0,00 %,
StageLease libre y cgroup de 32 GiB. El runtime sellado usó la rama
histórica de preguntas con abstención desactivada. Verificó 16.584.414.544
bytes de cuatro shards en 8,320 s con `RWF_DONTCACHE` y búfer de 1 MiB.
La carga duró 3,191 s y la ventana de preprocesamiento visual hasta
generación, 530,776 ms. La entrada sellada era de 3.480 tokens, 3.000
visuales.

MemoryGuard detuvo la ejecución 3,782 s después de entrar en generación
por `cgroup_memory_pressure`. El supervisor registró
`host_resource_guard`. La muestra final registró PSI local de 5.891 µs
en `some` y `full`, PSI global de 5.916 y 5.872 µs, y reclaim directo
global de 30.327 páginas escaneadas y 30.318 recuperadas. El reclaim
directo local y todos los contadores de `memory.events` quedaron en
cero. Los dos monitores registraron 17 muestras cada uno. Los picos
muestreados fueron 2,32 GiB de RSS y 1,72 GiB de cgroup. El worker usó
0 B de swap y el swap del host se mantuvo estable.

El journal quedó en `GENERATE_STARTED` sin salida nativa ni decisión
del validador archivada. El postflight acreditó cierre, cgroup retirado,
código de salida 15, ausencia de OOM y StageLease liberado. El SSE 50
publicó `stopped/STOPPED_MEMORY` 41,283 s después de entrar en Q1. E0,
los 253 candidatos, el Top-50, el Top-10 y el panel 10/10 se
conservaron. Este fallo de recursos conserva su estado específico.
El cierre técnico por pregunta inválida, el handoff y la preparación
condicional de otra sesión no se activaron. Hubo una carga, una
generación iniciada, cero reintentos y cero inferencias adicionales.

## 2026-11-27 — Última Q1 histórica preparada tras presión transitoria

La revisión se limitó al intervalo de parada de
`a7f18b26-bccd-45b3-beb8-9c9af06d417b` y a los primeros segundos de
generación de `e73490e2-a600-421a-b29f-68e81065af40` y
`32058224-cfae-4555-b171-436c21fe318c`. En los 1,056 s entre la última
muestra estable y el STOP, MemAvailable pasó de 88,213 a 88,369 GiB.
El cgroup subió de 1,689 a 1,721 GiB y el RSS de 2,219 a 2,322 GiB.
La memoria anónima pasó de 1,668 a 1,698 GiB y la caché de archivos
se mantuvo en 1,848 MiB.

El STOP ocurrió a +3,782 s de GENERATION y concentró los incrementos
de PSI local (5.891 µs en some y full), PSI global (5.916 y
5.872 µs) y reclaim directo global (30.327 páginas escaneadas,
30.318 recuperadas). El reclaim directo y kswapd del cgroup,
la actividad de swap y memory.events permanecieron en cero. El
monitor global no capturaba los contadores kswapd. El primer
postflight llegó 8,251 s tras el STOP, con el cgroup retirado.
Las cinco muestras posteriores conservaron los contadores globales
de reclaim y MemAvailable entre 89,889 y 89,985 GiB.

En la misma ventana, los dos controles alcanzaron cerca de 2,51–2,53
GiB de RSS y 1,90–1,91 GiB de cgroup, sin incremento de PSI o reclaim.
Los contadores acreditan un episodio breve a escala del host y espera
dentro del cgroup. No permiten atribuir el reclaim global a un PID.
El journal quedó en GENERATE_STARTED y no acredita el primer token.
La evidencia no justifica cambios de código o guardas.

La Q1 `e6f9c94e-8aec-4eeb-8e18-1c0bcafd9e50` conserva el prompt
histórico, la abstención desactivada, el panel sellado y E0. Se
vinculó el recibo de preprocesado ya existente al nuevo identificador
y la API activa de 18088 publicó `PASS_NO_INFERENCE`. La operación
espera autorización. Cero inferencias, cargas de modelos y reintentos.

## 2026-11-27 — Cierre del experimento de abstención automática

Se investigó si una decisión explícita de no preguntar podía evitar
rondas de escaso valor con el ranking intacto. Se exploraron
`dq-flexible-abstention-v1` con bloques XML y la variante compacta v2
`ABSTENER: <motivo>`, con vocabulario cerrado. Las pruebas offline
acreditaron el procesamiento de formatos y transiciones. En la sesión
autónoma la variante XML produjo una etiqueta incompleta
(`00d51485-9df7-4adb-88b3-93c7cab170a6`). La v2 y la revisión de
instrucciones al testigo produjeron dos preguntas inválidas por referencia
interna (`e73490e2-a600-421a-b29f-68e81065af40` y
`32058224-cfae-4555-b171-436c21fe318c`). Estos expedientes no permiten
estimar la calidad de la abstención, las falsas abstenciones ni su ahorro.

El posterior `STOPPED_MEMORY` de
`a7f18b26-bccd-45b3-beb8-9c9af06d417b` ocurrió con abstención desactivada
durante la generación histórica. La telemetría acreditó presión
transitoria y el origen exacto queda indeterminado. El piloto de abstención
H36 se cancela en estado de protocolo, sin operación sellada ni lanzamiento.
El código y la evidencia se conservan como antecedentes experimentales.
[Decisión de alcance](DECISIONS.md#2026-11-27--exclusión-definitiva-de-la-abstención-automática-de-dialoguevpr).

## 2026-11-27 — Última Q1 histórica y cierre de la campaña autónoma

La operación `e6f9c94e-8aec-4eeb-8e18-1c0bcafd9e50` superó el preflight
vivo con 89,95 GiB disponibles, PSI avg10 de 0,00 %, StageLease libre
y cgroup de 32 GiB. Usó el prompt histórico con abstención desactivada.
Verificó cuatro shards con `RWF_DONTCACHE` y búfer de 1 MiB en 8,427 s.
La carga duró 3,442 s y la ventana visual hasta generación, 503,003 ms.
La entrada sellada era de 3.480 tokens, 3.000 visuales.

A +14,148 s de GENERATION, MemoryGuard registró `host_swap_or_oom`
por un incremento global de dos páginas en `pswpin`. Los indicadores
de OOM, PSI y reclaim permanecieron sin incrementos. El worker tenía
0 B de swap. El origen exacto del incremento global queda indeterminado.
La parada anterior también ocurrió con la abstención desactivada, con
una señal de presión distinta. No hay inferencia causal sobre el prompt.

Cada monitor registró 27 muestras y el máximo muestreado fue de
2,71 GiB de RSS y 1,86 GiB de cgroup. El journal quedó en
GENERATE_STARTED, sin salida nativa ni validación. El postflight
acreditó cierre, código 15, cgroup retirado y StageLease liberado.
El SSE 57 publicó `stopped/STOPPED_MEMORY` a las 18:15:14 CET,
52,007 s después de entrar en Q1. La sesión conserva E0, el ranking
exhaustivo de 253 candidatos, Top-50, Top-10 y panel 10/10.
Cero rondas completadas, un lanzamiento y cero reintentos.

La campaña sobre esta descripción queda cerrada y la sesión conserva
su estado de recursos. Se preparó el arranque de una única sesión de
desarrollo para respuestas libres con H26, primer caso del orden
predeclarado. Su UUID es `7ba87f0f-d712-4e4b-8b3b-dc0f9f589224`. La
selección usó la descripción congelada sin consultar resultados ni GT.
La sesión nueva quedó sin iniciar y sin autorización.

## 2026-11-27 — H26 iniciada y detenida en el preflight de Qwen E0

La API activa de 18088 creó la única sesión independiente de desarrollo
`7ba87f0f-d712-4e4b-8b3b-dc0f9f589224` con el literal congelado de H26,
el primer caso de la cohorte predeclarada. Se mantuvieron admisión
general, B_adaptive con mínimo 9/10, reserva de 50 y abstención
desactivada. La sesión anterior conserva `stopped/STOPPED_MEMORY`.

La operación Qwen E0 `f9a0f248-b9bc-443e-9a97-2d21f3cc607a` se selló
con SHA-256 de operación
`dc2ceb52ebc9da247d8da47eefce24a2a2010fc1d9263df785d19247c23a8192`
y de plan
`8848bf69b5d12b4593911cb9953c192cb05f7c4c6ac04bcf4a023740a46402fc`.
El preflight del servicio devolvió «PSI excedido». Quedó
`stopped/PREFLIGHT_FAILED`, con recibo de error y sin recibo conforme
ni solicitud de autorización. StageLease quedó libre. Cero arranques,
cargas de modelos, inferencias y reintentos. La validación real de
respuestas libres queda pendiente.

## 2026-11-27 — H26 recupera el preflight de Qwen E0

El primer recibo solo registra «PSI excedido». La comprobación de Qwen
exige que el máximo global de some y full avg10 sea inferior a 0,10 %.
El recibo fallido carece de la muestra individual y de los contadores
contemporáneos. En la inspección de lectura de 18:26 CET, siete muestras
en 12 s registraron PSI 0,00 %, swap sin actividad y reclaim directo y
kswapd sin incrementos. MemAvailable estuvo entre 89,84 y 89,89 GiB.
StageLease estaba libre y los cgroups históricos del proyecto estaban
vacíos. La atribución del fallo a un proceso queda indeterminada.

Se preparó una única operación nueva, `148e180f-8dce-44f0-92a9-4c8b99f17337`,
en la misma sesión H26 `7ba87f0f-d712-4e4b-8b3b-dc0f9f589224`. Conserva
el literal, el plan de recursos y la configuración funcional. La API
de 18088 emitió `PASS_NO_INFERENCE`, con PSI 0,00 %, StageLease libre
y mínimos de 89,88 GiB disponibles en la ventana de host y 89,79 GiB
en la política A. El expediente fallido se conserva. Qwen E0 espera
autorización específica. Cero arranques, cargas e inferencias.

## 2026-11-27 — Qwen E0 de H26 detenido durante prefill

La operación `148e180f-8dce-44f0-92a9-4c8b99f17337` pasó el preflight
vivo en 18088, con StageLease libre, PSI global de 0,00 % y mínimos
de RAM disponible de 88,97 GiB en la ventana del host y 89,04 GiB
en la política A. El único lanzamiento preparó 606 tokens Qwen,
terminó `from_pretrained` e inició prefill.

A 0,126 s del inicio de prefill, la política B detuvo la operación
por «swap global». El host registró `pswpout` de +15 páginas (60 KiB)
con tolerancia de cero y `pswpin` sin incremento. La misma muestra
registró 74.714 páginas escaneadas y 74.556 recuperadas por reclaim
directo del host. El worker tenía 944,29 MiB de RSS y el cgroup
867,75 MiB y 0 B de swap, con contadores locales de swap y OOM a
cero. No se atribuye el swap global al worker. Quedaron sin registrar
el primer token, la salida nativa, la admisión y la auditoría CLIP.

El postflight confirmó cierre con código 143, cgroup retirado y
recursos liberados. El SSE 10 publicó `stopped/STOPPED_MEMORY` a las
18:30:41 CET. CrossText2Loc E0 quedó sin preparar. Se conservan el
literal congelado, los expedientes y el alcance acordado. Cero
reintentos e inferencias adicionales.

## 2026-11-27 — Revisión del bloqueo recurrente de recursos

La comparación reutiliza los expedientes de PSI local y swap-in de
DQ-Pilot, el preflight H26 rechazado por PSI y el STOP de Qwen E0
durante prefill por 15 páginas de swap-out global. Las guardas actuaron
según su configuración y el postflight acreditó las liberaciones
correspondientes. El consumo muestreado y los contadores no demuestran
agotamiento de memoria del worker ni permiten atribuir los pulsos
globales a un proceso. Los cuatro episodios ocurrieron con abstención
automática desactivada.

H26 conserva `stopped/STOPPED_MEMORY` y sus expedientes. DialogueVPR
cuenta con un recorrido histórico de tres rondas y la incorporación
autónoma de una respuesta libre sigue pendiente. Se propone una reserva
coordinada y una comprobación acotada antes del gate vigente. Cero
preparaciones de inferencia, cargas, lanzamientos y cambios de guardas.
[Comparación y propuesta](DIALOGUEVPR_TECHNICAL_REPORT.md#bloqueo-recurrente-en-la-pgx-compartida).

## 2026-11-27 — Verificación comparada del checkpoint Qwen3-8B

La operación de solo lectura `a06d3943-6466-4892-8112-fd5b562ba9fb` verificó
los **16.397.459.696 B de 14 archivos** del snapshot de Qwen3-8B con ambos
lectores. Los SHA-256 individuales y el manifiesto
`d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570`
coincidieron. Se ejecutó primero `RWF_DONTCACHE`. Al empezar cada lectura
había 3.890.267 de 3.999.397 páginas residentes, con igualdad también por
shard. El lector convencional dejó 109.130 páginas adicionales en caché.

El tiempo fue 7,96 s con el lector convencional y 7,89 s con el optimizado.
El pico del cgroup fue 459,8 frente a 30,5 MiB y su caché final, 426,8 MiB
frente a 72 KiB. Los deltas de PSI global y local, reclaim directo, swap
y eventos de límite u OOM fueron cero en ambos casos. El postflight
confirmó salida 0, cgroup retirado y StageLease libre. La comparación
registró cero cargas de modelos y cero inferencias. Su alcance fue la
verificación SHA-256. La incidencia sobre prefill se evalúa por separado.
[Recibo convencional](../.runtime/mvp-general-development/qwen-checkpoint-verification/a06d3943-6466-4892-8112-fd5b562ba9fb/dq56-control/A-receipt.json) ·
[Recibo optimizado](../.runtime/mvp-general-development/qwen-checkpoint-verification/a06d3943-6466-4892-8112-fd5b562ba9fb/dq56-control/B-receipt.json) ·
[Terminal](../.runtime/mvp-general-development/qwen-checkpoint-verification/a06d3943-6466-4892-8112-fd5b562ba9fb/terminal.json).

## 2026-11-27 — H26 con el verificador optimizado

El único lanzamiento autorizado, `34167168-5306-4b04-aa1f-06c32a79329b`,
verificó el snapshot en el preflight vivo con `RWF_DONTCACHE`, en 7,56 s,
sin incrementos de PSI, swap ni reclaim directo. Las 3.999.397 páginas
de los shards ya estaban residentes y seguían residentes al terminar la
carga del modelo. Qwen entró en prefill con 606 tokens y se detuvo 2,392 s
después por «PSI reciente excedido». No se registró un primer token.

La muestra de parada registró 33.971 µs de PSI global `some`, 33.331 µs
`full` y reclaim directo global de 17.649 páginas escaneadas y 17.643
recuperadas. El cgroup acumuló 33.944 µs de PSI `some` desde la entrada
a prefill, con cero fallos mayores, reclaim directo, swap y eventos de
límite u OOM. La atribución del reclaim global queda indeterminada.
El postflight inicial retuvo StageLease con PSI avg10 de 0,18 %. La
reconciliación acreditó salida 143, cgroup retirado y StageLease libre
sin modificar el terminal inicial. Cero reintentos.
[Expediente](../.runtime/mvp-general-development/operations/34167168-5306-4b04-aa1f-06c32a79329b).

## 2026-11-27 — Qwen E0 de H26 completado con CPU 8/1

La operación `5b873480-704b-4d6c-8a99-7708e887eef5` de la sesión H26
`7ba87f0f-d712-4e4b-8b3b-dc0f9f589224` completó una generación Qwen3-8B
CPU BF16. Usó 8 hilos intra-op, 1 inter-op, OpenMP limitado a 8, verificación
de checkpoint con `RWF_DONTCACHE` e instrumentación de fases y CPU. Se
verificaron los recibos del expediente y se conservó la descripción original.

| Medida observada | Valor |
|---|---:|
| Tokens de entrada y salida | 606 y 138 |
| Terminación | EOS |
| Carga `from_pretrained` | 355 ms |
| Tiempo al primer token (TTFT) | 112,69 s |
| Generación completa, incluido el prefill | 153,12 s |
| RSS al primer token | 15,09 GiB |
| PSS de archivo al primer token | 14,39 GiB |
| PSS anónima al primer token | 719 MiB |
| Hilos con actividad CPU | 8 en cada uno de los 89 intervalos comparables |
| Admisión general | Satisfactoria |
| Auditoría CLIP | `READY_FOR_CT2L`, 125/300 posiciones ocupadas |
| Postflight | Conforme, proceso cerrado, cgroup retirado y StageLease liberado |

El resultado demuestra viabilidad operativa en esta sesión y en las
condiciones observadas. La contribución causal del paralelismo o del lector
de checkpoint queda pendiente de un experimento controlado. El TTFT y los
153,12 s de generación quedan como referencias de latencia para la fase de
optimización. [Expediente de Qwen E0](../.runtime/mvp-general-development/operations/5b873480-704b-4d6c-8a99-7708e887eef5/)
· [Recibo CLIP E0](../.runtime/mvp-general-development/text-audits/7ba87f0f-d712-4e4b-8b3b-dc0f9f589224/509faee6-0a58-4c0c-8ed2-573259b29875.json).

## 2026-11-28 — Preflight de reanudación manual de CrossText2Loc E0 en H26

El intento `b320eccf-9573-4cce-8b33-d90b5559e53e` quedó en
`PREFLIGHT_FAILED`. El expediente conservó «Preflight no conforme» y el plan
sellado. El criterio exacto, su valor y la muestra quedan indeterminados.
Se verificaron los expedientes anteriores y la liberación de Qwen, StageLease
y el recibo CLIP. La reanudación reutilizó la consulta admitida en la misma
sesión, con búsqueda exhaustiva sobre 253 candidatos, cosenos con
normalización L2, reserva 50 y ambos cortes de 10 según D099, sin GT.

El único preflight nuevo fue `PASS_NO_INFERENCE` a las 15:35:07 CET.
Las cinco muestras registraron PSI avg10 máximo de 0,00 %, un mínimo de
90,12 GiB de RAM disponible, cero deltas bloqueantes y ausencia de procesos
CUDA y modelos residentes en Ollama. La operación
`6e01d4ef-0781-4552-8b35-5a5ce897f32a` quedó en `awaiting_authorization`.
Cero arranques, cargas de modelos e inferencias nuevas. La autorización
exclusiva previa de PGX venció el 27 de noviembre a las 23:59 CET.
[Petición específica y hashes](../.runtime/mvp-general-development/operations/6e01d4ef-0781-4552-8b35-5a5ce897f32a/authorization.request.json).

## 2026-11-28 — CrossText2Loc E0 de H26 detenido por MemoryGuard

**VALIDACIÓN FUNCIONAL AUTÓNOMA CON RESPUESTAS SIMULADAS.** Se reutilizó
la interpretación E0 admitida en `7ba87f0f-d712-4e4b-8b3b-dc0f9f589224`.
La validación offline cotejó el terminal de Qwen E0, la admisión general,
la consulta CT2L y las 125/300 posiciones ocupadas según el recibo CLIP.
Se emitió un permiso delegado de un solo uso para
`6e01d4ef-0781-4552-8b35-5a5ce897f32a` en PGX compartida. El preflight vivo
verificó las huellas, StageLease y el runtime CT2L CUDA FP32 con carga
directa. El plan conservó D004 exhaustivo (253 candidatos), cosenos con
normalización L2, reserva 50 y cortes de 10.

| Medida o comprobación | Resultado |
|---|---|
| Preflight vivo | 90,12 GiB mínimos disponibles, PSI avg10 de 0,00 %, deltas bloqueantes vacíos |
| Aviso a 9,37 s de monitor | +53 páginas escaneadas y +53 recuperadas por reclaim directo global |
| STOP a 11,44 s de monitor | `reclaim_without_budget` durante `transfer_model_to_device`, +238 páginas escaneadas y +238 recuperadas tras una muestra intermedia limpia |
| Recursos en la muestra de STOP | 86,24 GiB disponibles, PSI avg10 de 0,00 %, 2.146.148.352 B de memoria del cgroup y 661.659.648 B de RSS pico del worker. Deltas locales de reclaim, swap global y OOM iguales a cero |
| Postflight | Contenedor terminado con código 143, cgroup retirado, CUDA liberada y StageLease libre |
| Chromium en 8080 | MapLibre listo, estado recuperado al recargar y reproducción SSE de 36 (`retrieval`) y 37 (`stopped`) |
| Pruebas offline focalizadas | 12 superadas, incluidos contratos de recuperación, parada supervisada y handoff |

Se reprodujo el disparo de la guarda con las muestras registradas. La
coincidencia temporal identifica la fase del worker. La procedencia
del reclaim global queda indeterminada. El expediente conserva un
lanzamiento, cero reintentos, ningún ranking ni reserva publicada y
cero preguntas y respuestas. El handoff `refinement_result/v1` sigue
pendiente. La campaña es funcional y no aporta métricas de precisión.
[Autorización delegada y telemetría](../.runtime/mvp-general-development/operations/6e01d4ef-0781-4552-8b35-5a5ce897f32a/)
· [Recibo de validación](../.runtime/mvp-general-development/operations/6e01d4ef-0781-4552-8b35-5a5ce897f32a/functional-validation.json).

## 2026-11-28 — Recuperación de H26 con transferencia textual

**VALIDACIÓN FUNCIONAL AUTÓNOMA CON RESPUESTAS SIMULADAS.** En la sesión
`7ba87f0f-d712-4e4b-8b3b-dc0f9f589224` se reanudó CT2L E0 desde Qwen
admitido y CLIP 125/300. Se seleccionó una intervención en CUDA FP32
porque `CLIP.encode_text` solo usa la torre visual para consultar su dtype.
Se mantienen el checkpoint y su SHA-256 completo, la arquitectura meta,
el mmap y la asignación estricta. Los pesos visuales quedan mapeados en
CPU. Los embeddings cartográficos se reutilizan y se puntúan las 253
celdas con normalización L2.

La fixture offline comparó el cargador anterior con el nuevo y obtuvo
embeddings, cosenos y orden idénticos en tres consultas sobre 253
vectores. Se observó la selección de parámetros mediante un destino meta.
Los metadatos reales contabilizan 1.217.175.552 B de pesos visuales que
ya no se transfieren. Este contraste no mide equivalencia numérica entre
CPU y CUDA con el checkpoint completo.

La operación `15f44e5e-613f-45a0-bb2d-0ca2850aff4c` pasó el preflight
vivo y terminó `SUCCEEDED` con postflight conforme. La transferencia de
pesos textuales duró 2,259 s y terminó con 495.286.272 B asignados y
553.648.128 B reservados en CUDA. Pico RSS registrado de 1.594.232.832 B.
Se verificaron los 253 cosenos ordenados, el Top-50 persistente y el
corte Top-10 de la sesión. DQ-Pilot seleccionó nueve fotografías.
[Carga textual](../scripts/dialogue_ct2l_text_only.patch) ·
[Recibo offline](../.runtime/mvp-general-development/ct2l-text-loader-validation.json) ·
[Expediente E0](../.runtime/mvp-general-development/operations/15f44e5e-613f-45a0-bb2d-0ca2850aff4c/).

En Q1, la operación `e3c473ad-a623-43ed-8aca-01101e707399` completó la
verificación SHA-256 de cuatro shards, la carga y el preprocesado. En
generación, MemoryGuard registró `cgroup_memory_pressure`, con +61
páginas de reclaim directo local, ~22,86 ms de PSI local acumulado y
un aumento simultáneo de `anon_thp` de 817.889.280 B. La relación causal
queda abierta. El postflight verificó cgroup retirado y StageLease libre.
El ajuste de recuperación desactiva THP solo en el worker H26. Una
prueba local con una región de 8 MiB y `MADV_HUGEPAGE` observó 8 MiB de
THP antes del ajuste y 0 después. El preflight real verificó el ajuste
con el mismo panel, modelo y parámetros de generación.
[Ajuste THP](../scripts/dialogue_h26_dq_thp.patch) ·
[Expediente del primer Q1](../.runtime/mvp-general-development/operations/e3c473ad-a623-43ed-8aca-01101e707399/).

### Parada de Q1 con THP desactivado en el worker

La nueva Q1 `f4a23a73-5696-4e1b-bc0c-97edb202c513` conservó el
ranking, las nueve vistas, el prompt y los parámetros de generación
del primer expediente. El preflight dentro del sandbox y la traza del
worker acreditaron THP desactivado. En las 45 muestras del monitor
`anon_thp` se mantuvo en 0 B. A los 31,486 s de generación se observó
`cgroup_memory_pressure` con +64 páginas de reclaim directo local y
+138 µs de PSI local acumulado. El pico RSS muestreado fue 5.839.720.448 B.
El postflight acreditó la retirada del cgroup y la liberación de StageLease.
La operación terminó `STOPPED_MEMORY` antes de producir una pregunta.

Chromium recargó la misma sesión, mostró diez candidatos de E0 sobre
MapLibre y reprodujo por SSE `question` (53) y `stopped` (54).
La reserva completa conserva 50 filas. Pasaron cuatro pruebas focalizadas
de reanudación y contratos de sesión. La campaña sigue pendiente desde Q1.
[Expediente de Q1 recuperada](../.runtime/mvp-general-development/operations/f4a23a73-5696-4e1b-bc0c-97edb202c513/) ·
[Recibo Chromium](../.runtime/mvp-general-development/operations/f4a23a73-5696-4e1b-bc0c-97edb202c513/browser-e0-validation.json).

### DQ-Pilot Q1 de H26 con paralelismo 8/1

La sonda en el sandbox de DQ-Pilot, sin cargar el modelo, reprodujo
20 hilos intra-op, 20 inter-op y OpenMP sin límite explícito.
Las ejecuciones previas de Q1 no registraron actividad por hilo.
H26 usa 2.580 tokens visuales y 3.236 totales. H33 completó Q1 con
2.800 y 3.235, respectivamente. Las observaciones no aíslan el
paralelismo como causa de las paradas anteriores.

Se conservó THP desactivado dentro del worker y se limitó PyTorch a
8/1 y OpenMP a ocho. El parche reutiliza la configuración y el muestreo
ligero de Qwen. Una fixture BF16 en el sandbox confirmó configuración,
igualdad de la salida al instrumentar y orden de las marcas. Pasaron
tres pruebas focalizadas de reanudación. La operación
`54254255-b212-42aa-b0d9-8b7e407bf27d` verificó en el preflight los
activos sellados y la identidad de las nueve vistas, el modelo, el
prompt y los parámetros de generación. El worker confirmó 8/1 antes
de cargar los pesos.

| Medida | Resultado |
|---|---|
| Carga del modelo | 2,665 s |
| Encoder visual | 16,901 s, ocho hilos con actividad en las ocho muestras de esa fase |
| Prefill textual observado | 48,402 s, ocho hilos activos en 21 muestras y nueve en 3 |
| Pico RSS muestreado | 11.008.823.296 B |
| Muestra de la parada | 1.755.963.392 B anónimos, 530.513.920 B de archivo, 0 B `anon_thp` |
| MemoryGuard | `host_psi_with_global_direct_reclaim`. +1.041 páginas escaneadas y recuperadas globalmente, +57/+58 µs de PSI global some/full. Deltas de reclaim, PSI y eventos locales iguales a cero en esa muestra |
| Postflight | Retirada del cgroup y liberación de StageLease verificadas |
| Chromium | Estado detenido recuperado en revisión 60. Top-10 de E0 visible tras recarga y SSE 59–60 reproducido |

El prefill quedó censurado antes del primer token. La evidencia no
atribuye el reclaim global al worker ni respalda reducir las vistas.
El expediente conserva el único lanzamiento y los dos terminales
anteriores de Q1. B-11 permanece activo.
[Parche 8/1](../scripts/dialogue_h26_dq_parallelism.patch) ·
[Validación](../.runtime/mvp-general-development/dq-h26-parallel-validation.json) ·
[Resumen por fases y postflight](../.runtime/mvp-general-development/operations/54254255-b212-42aa-b0d9-8b7e407bf27d/phase-summary.json) ·
[Recibo Chromium](../.runtime/mvp-general-development/operations/54254255-b212-42aa-b0d9-8b7e407bf27d/browser-e0-validation.json).


## 2026-11-28 — OSM y VLM independientes sobre E0

Validación técnica con DialogueVPR desactivado y sin GT. Expediente
`f8d3fd7a-efa6-4f25-b56b-219fa1557744`. La interpretación de Qwen E0 y la
recuperación exhaustiva CT2L provienen de la sesión H26
`7ba87f0f-d712-4e4b-8b3b-dc0f9f589224`. Se verificaron manifiestos, 253
cosenos, reserva Top-50 y Top-10. SHA-256 del archivo H26 antes y después
`efffe180285eb86e524795c4940efcc79dca02867ec1cd8deaee1abb390f5540`.
Se mantuvieron su panel de nueve vistas, auditoría CLIP 125/300 y estado
`STOPPED_MEMORY` en Q1.
[Expediente derivado](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/).

### Extracción y verificación OSM

El primer arranque `f06c7f85-fd71-4af8-93c2-3bb1297ae113` terminó en
`FAILED` antes de cargar el modelo. La ruta del script montado no tenía
el segundo directorio padre esperado. Se corrigió y se comprobó el
bootstrap con la ruta interna. El postflight del primer arranque verificó
el cierre. El paquete corregido tuvo un sello y autorización propios
y el supervisor lanzó una vez la operación
`cfbb2a53-3d95-40c8-85c1-4e5c76ebe613`.
Confirmó Qwen3-8B CPU BF16 8/1 en la carga. MemoryGuard detuvo la
generación. En la muestra de parada, el cgroup registró +48 páginas
escaneadas y +46 recuperadas por reclaim directo. En todo el host
se observaron +7.235 y +7.233, respectivamente. Los deltas de swap y OOM
fueron cero. El cierre se acreditó mediante reconciliación, con cgroup
retirado y StageLease libre. La latencia de carga observada fue 0,394 s.
La operación no produjo hechos para admisión. El índice OSM se
construyó en 1,13 s y la etapa de verificación de fallback empleó 0,003 s
en este expediente. El orden y los cosenos de los 50 candidatos
se conservaron exactamente. Los pesos del piloto son provisionales.
[Resultado](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/osm-validation.json) ·
[Recibo StageLease](../.runtime/stagelease/f41b7e764cffe00ee80584589dd9ae9e083a11cf2359c13dc4180ba98e93fc4c.release.json).

### Reutilización visual y OCR

La política sellada `original_beta_0.1` se aplicó al Top-50 CT2L de E0 con
min-max y lambda 0. La descripción coincide literalmente con la del archivo
visual de desarrollo. La reserva histórica coincide en 17 candidatos con
la de E0. Se reutilizaron tareas con idénticos candidato, hash JPEG, claim
literal único, modelo y prompt. El gate conservador, la compatibilidad
espacial, la atribución, el tamaño y la decodificación se verificaron sobre
12 JPEG. Cuatro claims dieron 48 veredictos válidos, 22 `supported` y 26
`unverifiable`. Once candidatos recibieron ajuste positivo, nueve
cambiaron de posición y el Top-10 conservó el orden exacto. La prueba
sin evidencias conservó las 50 filas CT2L. Los veredictos reutilizados
sumaron 66,89 s de latencia histórica. El pico RSS de 18.523.566.080 bytes
corresponde a la campaña visual archivada completa. El replay cubre
integridad y elegibilidad de las fotografías. El gate de calidad visual
con modelo sigue pendiente.

La prueba OCR con el worker V4 sellado reutilizó un JPEG ya local en la
reserva y el rótulo literal de la descripción. La primera y única operación
`5ded4ace578e44ca8b67db49e5a80bec8d74891534c142ccb7de74625c923833`
terminó en `STOPPED_MEMORY` sin veredicto. A 3,355 s desde el arranque,
el monitor observó PSI local reciente de 50.752 µs frente a 50.000 µs
de límite, con 1.737.457.664 bytes de `memory.current`. El registro no
identifica la fase exacta. El postflight reconciliado verificó la
retirada del cgroup y liberó StageLease. Se conservó el resultado del
replay. La validación OCR y una medición completa de recursos siguen
pendientes. El flujo real OSM → VLM queda pendiente hasta validar ambos
módulos. La política combinada continúa abierta.
[Replay y puntuaciones](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/vlm-replay.json) ·
[Recibo StageLease](../.runtime/stagelease/838eca989e4cda12d2c7b1d7a65ba6675687228e04d82537d7e9b1fe07b4f346.release.json).

## 2026-11-28 — Estabilización operativa de modelos en GB10

La comparación se circunscribe a las últimas operaciones interrumpidas de
DQ-Pilot, F5.3 y OCR. Los éxitos archivados sirven como referencias de
viabilidad bajo sus propias condiciones.

| Operación | Fase y runtime | Señales y memoria en el tramo observado |
|---|---|---|
| DQ-Pilot Q1 H26 | CPU BF16/SDPA con materialización secuencial, lectura con `RWF_DONTCACHE`, PyTorch 8/1 y THP desactivado por proceso. Encoder de nueve fotos completado. STOP a los 48,402 s de prefill textual, antes del primer token. | RSS pico muestreado 10,25 GiB. Anónima 1.755.963.392 B, caché de archivos 530.513.920 B y `anon_thp` 0 B en el cgroup. Reclaim directo global +1.041 páginas y PSI global +57/+58 µs. Deltas locales de PSI, reclaim y eventos en cero. |
| F5.3 | Qwen3-8B CPU BF16 8/1. Mismo lector de preflight, búfer de 1 MiB, revisión de pesos, imagen y `from_pretrained` en CPU que Qwen E0. STOP después de iniciar generación y antes de persistir salida. El intento anterior carece de marca de primer forward y de primer token. | RSS 1.044.108 KiB en la parada. Anónima 657.182.720 B y caché de archivos 151.269.376 B en el cgroup. En esa muestra, `anon_thp` subió 4 MiB y hubo +48/+46 páginas de reclaim directo local, junto con +7.235/+7.233 páginas globales y +10,34 ms de PSI global acumulada. Deltas de swap y OOM en cero. |
| OCR V4 | Qwen3-VL-8B GPU BF16/SDPA en el plan, con verificación de pesos mediante lecturas con búfer de 8 MiB antes de importar Torch y cargar el modelo. STOP a los 3,355 s, con fase y paralelismo efectivos indeterminados. | `memory.current` de 1.737.457.664 B, +50.752 µs de PSI local y +2.370 páginas de reclaim local por `kswapd`. Reclaim directo local y eventos de memoria en cero, swap del cgroup 0 B. Reclaim directo global +483/+477 páginas desde la primera muestra. Sin RSS, PSS ni reparto anónimo/archivo en la traza. |

El PSS de la muestra exacta de parada de Q1 y F5.3 no está archivado. En
F5.3 el proceso había cargado el modelo en 0,394 s y preparó 660 tokens.
Qwen E0 completó con 606 tokens, carga de 0,355 s y TTFT de 112,69 s.
Al primer token de E0 se midieron 15,09 GiB de RSS, 14,39 GiB de PSS de
archivo y 719 MiB de PSS anónima. DQ-Pilot ya completó históricamente una
Q1 CPU de cuatro fotos con 17,44 GiB de RSS. La referencia visual
Qwen3-VL-8B V4 completó otras tareas con 97,88 s de carga, pico CUDA de
18,08 GB y pico RSS de 18,51 GB. En GB10 estos últimos picos no se suman
como consumo físico de memoria unificada.

El patrón compartido es presión de memoria con cantidades y ámbitos
distintos. El monitor explica cada parada. La procedencia del reclaim
global en Q1 y la asignación responsable de la presión en cada caso
siguen indeterminadas. Los metadatos de los checkpoints permiten estimar
la KV BF16 de entrada en unos 177 MiB para los 3.236 tokens de Q1 y
93 MiB para los 660 de F5.3. Esas estimaciones excluyen activaciones,
temporales y coste del allocator. El OCR anterior carece de conteo de
tokens visuales efectivo.

La estrategia secuencial conserva un worker por StageLease y acredita
su cierre antes de la siguiente carga. Qwen E0 y F5.3 comparten
checkpoint y runtime CPU, con prompts y estados de atención distintos.
Una instancia residente podría amortizar cargas futuras tras validar
identidad, memoria y aislamiento, con KV nueva por solicitud. La
materialización inicial y el prefill seguirían siendo necesarios.
Se reutilizan los resultados e imágenes compatibles ya archivados.
DQ-Pilot ya tiene el ajuste THP, el lector eficiente y la separación
entre visión y prefill. La última parada global ocurrió con deltas locales
en cero, de modo que las optimizaciones de F5.3 y OCR no aportan una
intervención nueva respaldada para Q1.

### Operaciones de estabilización

**F5.3.** Se reutilizó el ajuste THP por proceso previamente comprobado
en DQ-Pilot. El preflight selló Qwen3-8B CPU BF16 8/1 y la lectura de
1 MiB con `RWF_DONTCACHE`. La operación
`7c505b1e-e9d1-42cb-b089-670a2ef112af` conservó los 660 tokens de
entrada y el prompt de extracción. Todas sus marcas de fase registraron
`anon_thp` de 0 B. La carga duró 0,343 s. El primer token llegó a los
122,30 s, con RSS de 15.797.112 KiB, PSS total de 15.796.356 KiB,
PSS anónima de 766.792 KiB y PSS de archivo de 15.029.560 KiB.
El worker pasó a decodificación y quedó en `TIMED_OUT` con
`supervisor_deadline` de 360 s. El plazo agotado limita la inferencia
completa y la admisión. Se verificaron el cgroup retirado y la liberación
de StageLease. El resultado amplía la evidencia operativa hasta la
decodificación. La causalidad del ajuste THP queda sin aislar.

**OCR.** La operación
`0e9dd01f50694f0f9c13ed044b4da44c1292c19b1afa4f728b4c8acc87854daf`
aplicó el lector de 1 MiB con `RWF_DONTCACHE` a los cuatro shards
del mismo VLM. Durante la verificación se observaron aproximadamente
113 MB de `memory.current` y PSI local acumulada en cero.
Tras la comprobación de los hashes, entró en importación del runtime
y preparación del procesador. La última marca fue `processor_loading`.
A los 21,21 s desde el arranque el monitor registró
88.637.440 B de reclaim directo global frente a un límite de
8.388.608 B, con reclaim consecutivo. En el cgroup se observaron
6 páginas de reclaim directo acumuladas y 16.721 µs de PSI local.
Swap del cgroup y eventos de límites u OOM permanecieron en cero.
En la última marca se midieron 813.752 KiB de RSS, 810.840 KiB
de PSS, 522.280 KiB de PSS anónima y 288.560 KiB de PSS de archivo.
La etapa de carga del modelo no llegó a registrarse. El terminal
`STOPPED_MEMORY` conserva la distinción entre verificación de pesos,
procesador e inferencia. Se acreditó la retirada del cgroup y la
liberación de StageLease.

Se verificó la identidad del archivo H26 y se conservaron los resultados
previos de OSM y VLM. Pasaron 32 pruebas focalizadas y comprobaciones
sin modelo del ajuste THP y del SHA-256 del lector de 1 MiB. La
estabilización queda abierta. Las dos operaciones preservaron las
guardas y el requisito de un único lanzamiento.
[Expediente F5.3](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/f53-thp/) ·
[Recibo F5.3](../.runtime/stagelease/294b628c44c7cb20d66904927f0e022c8db80ae546ac578016936d0ddcd81d50.release.json) ·
[Expediente OCR](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/ocr-rwf/) ·
[Recibo OCR](../.runtime/stagelease/1a82911d172660806517c4f3ec4d97cb51e97ca00cc240e9fb57b8df74dce0fb.release.json).

## 2026-11-28 — F5.3 con 480 s y seguimiento de OCR

### F5.3 alcanza el límite de tokens

La operación `fc4dafbc-fc5c-412e-9981-ae73b67894cb` selló 480 s
en el watchdog de Docker y en el supervisor. El preflight vivo confirmó
ese valor en ambos niveles. El mismo perfil CPU BF16 8/1, los 660 tokens
de entrada, el prompt, los 768 tokens máximos de salida, THP desactivado
por proceso, el checkpoint y la lectura `RWF_DONTCACHE` con búfer de
1 MiB se cotejaron con la operación de 360 s. Se mantuvieron las guardas.

| Medida | Resultado |
|---|---|
| Carga | 0,353 s |
| Primer token | 69,599 s |
| Decodificación desde el primer token | 216,198 s y 3,55 tokens/s |
| Generación total | 285,797 s |
| Terminación nativa | 768 tokens, `token_limit`, sin EOS |
| Validación JSON | Truncado dentro de una cadena |
| RSS / PSS al retornar `generate` | 15.877.632 / 15.876.870 KiB |
| PSS anónima / de archivo en esa marca | 789.808 / 15.087.058 KiB |
| Memoria del cgroup al retorno / pico registrado | 913.424.384 / 946.892.800 B |
| Memoria y cierre | 518 decisiones `CONTINUE`; deltas globales de reclaim directo, swap y OOM en cero en el monitor; cgroup retirado y StageLease libre |

El worker archivó la evidencia nativa y el recibo de terminación. El
supervisor publicó `FAILED` para bloquear la admisión de salidas
incompletas. Se conservan los artefactos previos de OSM y el fallback exacto
CT2L. El plazo ya cubría la generación con el límite vigente. Aumentar el
plazo conservaría el punto de corte en 768 tokens. No se considera
validación funcional OSM ni calibración.
[Expediente F5.3](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/f53-480/) ·
[Recibo StageLease](../.runtime/stagelease/e89b8b5d3dbbcf7238fa7193091ac6b526cd214543442eea62ea35d32e70909e.release.json).

### Separación de la preparación del procesador y CUDA

La operación visual precedente alcanzó `processor_loading` antes de
cargar pesos y preparar el JPEG para inferencia. La última marca registró
534.917.120 B de memoria anónima, 34.414.592 B de caché de archivo y 40
hilos del proceso. El reclaim local comenzó durante la importación
del runtime. El reseteo de estadísticas CUDA sin dispositivo explícito
resuelve el dispositivo mediante `current_device`, que inicializa CUDA.
En la secuencia anterior esa inicialización precedía a `AutoProcessor`.
Se decidió aplazar la importación del modelo y la inicialización
CUDA hasta completar el procesador CPU. Los constructores, la foto y
el claim OCR se conservaron. La telemetría registra por separado
carga del procesador, estado CUDA, importaciones y carga del modelo.

La operación
`c354a8a78cb24370a16d6de0062f86e847d6fcfb3ef04f9892e49d81f8525a88`
verificó los cuatro shards y completó `AutoProcessor` en 0,230 s.
La traza registró `cuda_initialized: true` antes y después de
`AutoProcessor`. Aplazar la llamada explícita a CUDA no aisló
su inicialización. Las importaciones aún precedían a la marca y la
traza no atribuye la inicialización a un módulo concreto. PyTorch
informó 20/20 hilos. Entre las marcas `processor_loading` y
`processor_ready` la memoria anónima del cgroup pasó de 533.725.184 a
647.725.056 B. La caché de archivos pasó de 344.064 a 360.448 B.
El procesamiento del JPEG para la entrada al modelo seguía pendiente.

El monitor detuvo el worker a los 24,30 s desde el arranque, con
última fase `model_loading`. Registró 157.405.184 B de reclaim
directo global, PSI avg10 global de 3,98 %, PSI avg10 local de 1,81 %
y 213.852 µs en la ventana local. El cgroup tenía 766.074.880 B
en uso, 25 páginas recuperadas mediante `kswapd`, cero reclaim local
directo, cero swap y cero eventos de límites u OOM. La latencia de
inferencia, los tokens visuales y el veredicto quedaron sin observar.
El postflight inicial retuvo StageLease con PSI avg10 de 4,71 %.
La reconciliación posterior acreditó el cgroup retirado y liberó el
lease. El terminal permanece `STOPPED_MEMORY`.

El SHA-256 de H26, el handoff E0 y las 48 tareas físicas del replay
siguen idénticos. Las diferencias observadas en F5.3 y VLM no
aportan evidencia para modificar la materialización o la KV del
prefill DQ-Pilot. B-11 sigue abierto. Pasaron 79 pruebas focalizadas.
[Expediente OCR](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/ocr-cpu-processor/) ·
[Recibo StageLease](../.runtime/stagelease/34a1786a90d3acf33a0da408eb59741efc4a7301083280f7c948a0904afc9eb7.release.json).

## 2026-11-28 — F5.3 compacto y carga visual sin reserva anticipada

### Evidencia de truncamiento y validación sin modelo

Se retokenizó exclusivamente la salida nativa del intento de 480 s con el
tokenizer del checkpoint. Se recuperaron los 768 tokens. La clasificación
por solapamiento de caracteres aproxima la distribución.

| Función | Tokens |
|---|---:|
| Estructura, claves y formato con espacios | 417 |
| Identificadores y metadatos | 39 |
| Tipos, relaciones y valores de referencia | 26 |
| Primeras apariciones de citas | 181 |
| Citas repetidas | 105 |
| Razonamiento explícito y explicaciones externas | 0 |

La salida llegó a seis entidades, dos relaciones cerradas y el comienzo
de una tercera. El JSON se cortó dentro de la cita de esa relación. Las
entidades repetían su texto en otro campo de evidencia y los objetos de
soporte divergían del esquema. Se conservó el archivo original.

El formato compacto emite entidades y relaciones con claves breves,
referencias ordinales y una cita por hecho. Conserva los vocabularios de
entidades, relaciones, atributos, negaciones y orientación. El adaptador
reconstruye identificadores, referencias y valores por defecto. La
expansión pasa por el esquema literal y los validadores F5.3 existentes.
La admisión automática exige que la cita de contención identifique al
observador, y el modo compacto rechaza nombres ajenos a su cita,
referencias inexistentes, claves repetidas, JSON truncado y citas
inventadas. Se preservó el presupuesto de 768 tokens y el plazo de 480 s.
En cinco ejemplos históricos de desarrollo, el caso con una relación
pasó de 136 a 50 tokens. Los otros cuatro, con listas vacías, pasaron de
51 a 7. El prompt real pasó de 660 a 824 tokens por la explicación del
formato. El modo sin razonamiento explícito se conservó.
[Mediciones offline](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/f53-compact/offline-format-evidence.json).

### Intervención de carga VLM

La imagen exacta del OCR contiene el `modeling_utils.py` auditado,
con SHA-256 `5a01834350dedc53fbf56b01055441837bde7c5d79543b38765627cc64205231`.
`from_pretrained` con un mapa CUDA llama antes de cargar los shards
a una reserva temporal mediante `torch.empty`. El índice del VLM declara
17.534.247.392 B de tensores. La reserva anticipada depende del estado
del allocator y de la memoria disponible. La traza anterior, que se
detuvo durante `model_loading`, no permite atribuirle la presión observada.

Se preparó una sustitución limitada a ese helper y a la carga CUDA del
modelo verificado. Se conserva la carga BF16, SDPA, la verificación de
los cuatro shards y el mapa de destino. El código restituye el helper
al salir, también si falla el cargador. La sustitución y su reconexión
se comprobaron sin cargar pesos. Se mantienen intactos el monitor y el
supervisor. DQ-Pilot sigue en CPU y su última Q1 superó la carga de pesos,
por lo que esa reserva CUDA no explica B-11.

### Resultado real de F5.3 y OSM

La operación `e09556ed-0914-475c-98fc-9d7847b9c9a5` terminó
`SUCCEEDED` con 824 tokens de entrada y 395 de salida, incluido EOS.
El presupuesto seguía en 768. El worker registró cero tokens de
razonamiento explícito, carga de 0,394 s, TTFT de 87,742 s, decodificación
de 111,446 s a 3,54 tokens/s y generación total de 199,189 s.
Al retornar se midieron 15.912.144 KiB de RSS y 15.911.382 KiB de PSS
(824.344 KiB anónimos y 15.087.034 KiB de archivo).
El pico de memoria del cgroup fue de 1.038.802.944 B.
El monitor registró 366 decisiones `CONTINUE`, con deltas globales de
reclaim directo, swap y OOM en cero. El postflight acreditó la retirada
del cgroup y la liberación de StageLease.

El JSON compacto y la expansión F5.3 superaron la validación estructural
y semántica automática. Se extrajeron cinco entidades y cinco relaciones.
Las cinco relaciones quedaron pendientes de revisión semántica y ninguna
se admitió para puntuación automática. El verificador produjo 250
resultados indeterminados, cero soportes y cero contradicciones sobre 50
candidatos. La geometría en EPSG:25830 con STRtree, el contrato
`refinement_result/v1` y las puntuaciones separadas se verificaron.
El fallback `no_eligible_osm_claim` conservó exactamente los cosenos y
el orden del Top-50 y del Top-10. El recorrido independiente
Qwen → CT2L → OSM queda validado funcionalmente para este caso con
DialogueVPR desactivado. Pesos y cobertura siguen pendientes de
calibración.
[Validación OSM](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/f53-compact/osm-validation.json) ·
[Recibo StageLease](../.runtime/stagelease/286dda1cbdd45acd7931608f102af7324b6d1caea19e1d03767a426db36450e8.release.json).

### Consolidación de F5.3 y revisión de las cinco relaciones

Se conserva el perfil provisional de Qwen3-8B CPU BF16, PyTorch 8/1,
OpenMP limitado a ocho, verificación con `RWF_DONTCACHE` y THP
desactivado dentro del worker. El formato compacto y su adaptador
determinista mantienen 768 tokens máximos y un plazo de 480 s.
La generación duró 199,19 s. Los 395 tokens con EOS redujeron en
48,57 % los 768 tokens de la salida truncada. El preflight vivo,
MemoryGuard, StageLease y el postflight acreditaron la ejecución y
la liberación de recursos.

| Relación | Motivo por el que queda fuera de la admisión automática |
|---|---|
| r1, proximidad | La cita sitúa al observador en una intersección y describe el entorno. La extracción la proyectó como cercanía a la intersección. El contrato de proximidad carece de una banda métrica y la regla automática de contención cubre plazas y parques. |
| r2, izquierda | La cita sí aporta izquierda egocéntrica. Para verificarla faltan el rumbo del observador y un referente cartográfico inequívoco. El tipo de balcón y la fachada son indicios visuales cuya cobertura en OSM queda por establecer. |
| r3, derecha | La cita sí aporta derecha egocéntrica. Faltan el rumbo y el enlace a un edificio inequívoco. El color de la fachada y el cierre son indicios visuales. |
| r4, dentro | La extracción tipó el cartel como edificio y lo convirtió en una relación de contención del observador. La cita ubica el cartel sobre el local y aporta un rótulo para OCR. |
| r5, intersección | La cita menciona calles que salen del cruce. La extracción enlazó al observador con la intersección. Al contrato de conectividad le faltan vías identificables o los nodos topológicos que les corresponden. |

Las citas están presentes y tienen offsets válidos. La evidencia literal
resultó insuficiente para algunas relaciones o para sus referentes.
Las cinco decisiones archivadas son `semantic_review_required` y la
geometría devolvió `uncertain_textual_evidence` en los 250 pares.
La cobertura real de esas clases de objeto no llegó a evaluarse en
este caso y no explica por sí sola los rechazos. El cotejo de archivos
confirmó los 253 cosenos de CT2L y la identidad del orden y los cosenos
en el Top-50 y su prefijo Top-10. El caso acredita admisión conservadora
y fallback. El efecto de OSM sobre la calidad del ranking sigue pendiente
de evaluación científica.

El dossier revisado tiene SHA-256
`8bdc6ebf8cabb8ccb1d30c2926d08483bb8a00c1b5bbcee9986907fbe7d99caa`.
[Validación OSM](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/f53-compact/osm-validation.json).

### Carga real del VLM sin el warmup

La operación OCR
`6c8f581d94de4518ad1f239462d250b91b7217ef659d4adb94266d95196feb28`
completó el procesador en 0,210 s. La marca
`allocator_warmup_skipped` acreditó la omisión en el mapa de 750
tensores. La carga CUDA progresó hasta 138/750 tensores observados
en el log. A los 68,730 s desde el inicio del contenedor la guarda
registró 68.091.904 B de reclaim directo global frente al límite de
8.388.608 B, con 8.702.316.544 B en `memory.current`.
Los contadores locales de reclaim, los eventos y el swap local
estaban en cero. La atribución del reclaim global queda abierta.
La carga no terminó y no hubo veredicto. El postflight reconciliado
acreditó la retirada del cgroup y liberó StageLease.

La ruta CPU BF16 de Qwen textual y Qwen2.5-VL acredita sus propios
operadores. Qwen3-VL-8B requiere verificar la equivalencia de su
ruta CPU antes de emplearla en una prueba real. Para DQ-Pilot, la
reserva visual CUDA omitida no se aplica al prefill CPU de Q1.
Se conservaron los 48 resultados visuales previos y el SHA-256 de H26.
[Expediente OCR](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/ocr-no-warmup/) ·
[Recibo de StageLease](../.runtime/stagelease/6f06439bc2577f168d88001a3c2696090acca2864fa1ec52aa7cf6a06681602a.release.json).

## 2026-11-28 — Carga CPU BF16 y OCR real de Qwen3-VL-8B

Se auditó la imagen ARM64 del OCR y se leyeron las cabeceras de los
cuatro shards. Contienen 750 tensores BF16 y 17.534.247.392 B de
pesos. Tanto la referencia CUDA que terminó como el intento detenido
usan `from_pretrained`, BF16, SDPA y destino CUDA explícito. En
Transformers 5.9.0 el cargador construye el modelo en meta, abre
los shards safetensors en CPU con mmap, guarda referencias a slices y
al materializar cada parámetro ejecuta `.to(device, dtype)`. La ruta con
CUDA hace esa transferencia aunque el dtype del shard ya sea BF16.
El loader solapa hasta cuatro trabajos y conserva los pesos asignados.
La reserva anticipada del allocator es una asignación adicional omitida
en el intento anterior. La auditoría no identificó un state dict CPU
completo copiado una segunda vez ni una segunda transferencia completa.
`low_cpu_mem_usage` no aporta otra ruta de materialización en la
versión auditada. En GB10, los mapeos de origen, pesos del destino y
temporales consumen memoria física compartida. El RSS y las métricas
CUDA se interpretan por separado.

Se eligió CPU BF16/SDPA para esta prueba. Los pesos quedan en mmap,
la materialización es secuencial por `HF_DEACTIVATE_ASYNC_LOAD`, el
contenedor no solicita dispositivos GPU y la inicialización CUDA queda
desactivada. Se reutilizaron la verificación `RWF_DONTCACHE` de 1 MiB,
la observación de residencia de los shards, PyTorch 8/1, OpenMP a
ocho y THP desactivado por proceso. El lector acredita bytes y hashes
antes de cargar. La residencia observada al abrir cada shard describe
la caché de archivos de ese momento. El prefill toca esas páginas y
puede producir reclaim aun en CPU. El preflight vivo y el monitor
original se conservaron. Se descartó por ahora otra modificación
CUDA porque suprimir el solapamiento deja la transferencia por tensor y
la evidencia global disponible no aísla una copia eliminable.

La fixture ARM64 usó el tokenizer y el procesador del snapshot con
99 parámetros distribuidos en tres shards reducidos. Se verificó que
los 99 conservaban mapeo de archivo, así como encoder, prefill, BF16,
SDPA y ausencia de CUDA. Una salida de pesos aleatorios se rechazó por
espacios externos. Con tokens controlados en la fixture, el contrato
V4 validó el veredicto nativo. La fixture comprueba operadores y
contrato. La precisión OCR y el rendimiento del checkpoint completo se
miden con el ensayo real.
[Fixture reproducible](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/ocr-cpu-bf16/offline/check.py).

| Operación OCR CPU BF16 | Evidencia |
|---|---|
| UUID | `236405b6-69f1-45d4-ba14-705b90b02ff7` |
| SHA-256 de operación | `bdd62190e96ce70a66f1c54b33de9f0e0af149a9bdc3065ba2dd954f42bc9282` |
| SHA-256 de plan | `7cfb47cf676f71593c1e14635ecdadeeb0b5f1e7edeae98fe87868115bca49bf` |
| SHA-256 de preflight del paquete | `29d247599057114b013b427411b6f654e0c0f63dd35a545f5dce13b905d7777d` |
| Preflight vivo | 94.936.059.904 B disponibles como mínimo, dispersión 35.024.896 B, PSI avg10 0 y ningún delta bloqueante. Sin procesos CUDA ajenos ni modelos Ollama residentes. |
| Identidad | Mismo checkpoint, cuatro hashes, foto, prompt OCR, contrato V4 y presupuesto de 24 tokens. Una carga y una llamada, sin reintentos. |
| Tiempos | 0,290 s de carga de pesos, 38,45 s de encoder, 166,60 s de prefill textual, 208,90 s de inferencia y 231,30 s desde el inicio del contenedor hasta la última muestra. |
| Memoria | Pico RSS de 17.627.766.784 B. Pico de cgroup de 11.269.709.824 B. En el retorno del prefill, PSS anónima de 1.052.912 KiB y PSS de archivo de 14.968.070 KiB. CUDA 0 B. |
| Resultado | `SUCCEEDED`, JSON V4 válido y veredicto OCR `unverifiable` sobre el rótulo literal. |
| Cierre | Cgroup retirado, proceso con código 0 y StageLease liberado con postflight conforme. |

La ejecución acredita una carga de los cuatro shards originales y una
inferencia multimodal completa en CPU BF16. El veredicto no confirma el
rótulo ni establece equivalencia de precisión entre dispositivos. Los
48 veredictos históricos siguen ligados a CUDA. La comprobación de
calidad, la compatibilidad entre runtimes y el ranking real se registran
por etapas.
[Preflight vivo](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/ocr-cpu-bf16/state/bdd62190e96ce70a66f1c54b33de9f0e0af149a9bdc3065ba2dd954f42bc9282/intent.json) ·
[Salida nativa](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/ocr-cpu-bf16/out/run.json) ·
[Recibo de cierre](../.runtime/stagelease/bdd62190e96ce70a66f1c54b33de9f0e0af149a9bdc3065ba2dd954f42bc9282.release.json).

### Gate de calidad real y fallback visual

En una operación independiente se evaluó la misma fotografía con la
ruta CPU BF16, el prompt técnico y la política de calidad existentes.
El modelo solo recibió los píxeles y el prompt técnico. La fixture
reducida había acreditado el recorrido válido de aceptación con un
veredicto controlado. La operación real
`3d79b66b-5374-4be6-8830-422c6be13f2a` pasó el preflight vivo con
95.847.931.904 B disponibles como mínimo y PSI avg10 de cero. Se hizo
una llamada con un plazo sellado de 600 s, el techo de la política de
calidad. Operación SHA-256
`80f1a32c325a657207f20a61129534211759e133244f14b3f1a30cfcb9dd2e35`,
plan SHA-256
`36d153499b3fc6d092ee6e739158ee1be897a6f24a56c7073c9227cbbb88bc83`
y preflight de paquete SHA-256
`f086015ac5a2a67499e908773f91efadbeed7bff49987df249d8bb99ed054d2a`.

La generación duró 157,45 s y el pico RSS fue de 17.654.444.032 B.
El JSON nativo pidió `ACCEPT` con `reason_codes: []`. La lista vacía
pasó la gramática de generación. El validador semántico exige
`USABLE_SCENE` como motivo único para `ACCEPT`. Por ello el resultado
del gate fue `REVIEW/AMBIGUOUS_QUALITY`, con cero imágenes admitidas,
cero llamadas de claims y terminal `FAILED` por contrato. El worker
salió con código 0 y el postflight verificó la retirada del cgroup y
StageLease libre. El monitor registró un aviso aislado global de
1.028 páginas, sin reclaim local en esa muestra ni parada.
[Salida nativa y decisión](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/quality-cpu-bf16/out/run.json) ·
[Postflight](../.runtime/stagelease/80f1a32c325a657207f20a61129534211759e133244f14b3f1a30cfcb9dd2e35.release.json).

El ensayo de calidad ejercita la ruta real y el rechazo conservador.
Queda pendiente una aceptación conforme y la validación de cobertura
antes de reordenar con evidencia visual. El archivo CUDA y la ruta CPU
coinciden en checkpoint, foto, preprocesamiento, BF16, SDPA,
enforcement de JSON y parámetros de generación para veredictos V4.
La única prueba CPU usa un claim OCR distinto de los 48 archivados.
La equivalencia de los veredictos en tareas emparejadas sigue
pendiente. Los 48 se preservaron en su expediente CUDA y se
excluyeron de la evaluación CPU.

Se aplicó `original_beta_0.1` a los 50 candidatos con β = 0,1,
λ = 0 y min-max del coseno sobre toda la reserva. El fallback
`no_accepted_visual_quality` conservó los cosenos y el orden
original. La falta de fotos aprobadas quedó neutral. Se verificó
también la composición Qwen → CT2L → OSM → VLM sobre los
artefactos reales cerrados, con DialogueVPR desactivado. Ambos
módulos hicieron fallback con los mismos 50 IDs, puntuaciones
separadas y `refinement_result/v1`. Cero contribuciones habían
superado admisión y no hubo evidencias contadas dos veces. Se
cotejaron los recibos de liberación. La composición fue offline,
sin repetir las inferencias ni ejercitar el brazo combinado
con dos señales positivas.
[Fallback VLM](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/vlm-real-fallback.json) ·
[Composición derivada](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/osm-vlm-derived-fallback.json).

### B-11 y presión en el prefill textual

DQ-Pilot ya verifica el respaldo por mmap de sus 729 pesos BF16,
carga secuencial, usa SDPA y termina visión con el perfil 8/1.
La ruta CPU del VLM reutiliza esos mecanismos. La última parada de
Q1 ocurrió después y no identifica la tarea que reclamó memoria.
Transformers 5.9.0 ya pide solo los logits finales en `generate`.
Su opción de prefill por bloques llama a la preparación de
Qwen2.5-VL sin marcar la primera iteración. Esa preparación omite
los píxeles con caché activa. Por tanto, activar el parámetro
directamente no conserva el flujo multimodal histórico. La
instrumentación por fases y el desglose de memoria del VLM son
transferibles. Antes de otra Q1 falta evidencia de que una
intervención reduzca los temporales locales del prefill conservando
la fusión de imágenes y texto, posiciones, logits y tokens.

Una sonda ARM64 aislada midió la capa MLP textual Qwen2.5-VL con
los 3.236 tokens y las dimensiones 3.584 × 18.944 de Q1. Usó
pesos y activaciones sintéticos, BF16 y 8/1. Las tres salidas
coincidieron bit a bit.

| MLP de la sonda | Pico RSS del proceso | Tiempo de una capa |
|---|---|---|
| Original | 1.558.482.944 B | 9,65 s |
| Bloques de 512 tokens | 1.273.032.704 B | 17,04 s |
| Reutilización del búfer de SiLU y producto | 1.434.763.264 B | 17,19 s |

Los ahorros de 285.450.240 B y 123.719.680 B muestran un efecto
local y la prueba de una capa no estima la duración de la Q1.
El resultado sigue sin vincular la asignación a la señal global
determinante. El aumento de la latencia observado y la ausencia
de una prueba de equivalencia de toda la generación dejan ambas
intervenciones fuera de Q1. La sesión H26 conserva el SHA-256
`efffe180285eb86e524795c4940efcc79dca02867ec1cd8deaee1abb390f5540`.
El frontend y la consulta del estado en loopback siguen disponibles.
[Medición original](../.runtime/mvp-general-development/dq-prefill-mlp-offline/full.json) ·
[Medición por bloques](../.runtime/mvp-general-development/dq-prefill-mlp-offline/blocks.json) ·
[Medición con búfer reutilizado](../.runtime/mvp-general-development/dq-prefill-mlp-offline/inplace.json).

### Q1 de H26 con la MLP textual por bloques

Se seleccionaron bloques de 512 tokens para la MLP del primer forward
textual. Con 3.236 tokens y proyecciones de 3.584 × 18.944, un
intermedio BF16 pasa de 122.605.568 B a un máximo de 19.398.656 B.
La sonda original observó un ahorro de 285.450.240 B de pico RSS
frente a 123.719.680 B con reutilización de búfer, a 17,04 y 17,19 s
por capa sintética. El coste medido frente a 9,65 s de referencia
justifica tratar el bloque como intervención de memoria.

En Qwen2.5-VL reducido con el runtime de H26, BF16/SDPA y un
prefill multimodal de 3.236 tokens, coincidieron encoder, máscara,
posiciones, delta RoPE, KV, logits y cuatro tokens greedy. La prueba
ejercitó el borde de un bloque y la restauración de la MLP para
decodificar. Se verificó la igualdad de las entradas reales de Q1,
incluidos prompt, nueve fotografías, 253 cosenos, Top-50 y Top-10.
[Parche](../scripts/dialogue_h26_dq_prefill_mlp.patch) ·
[Sonda multimodal](../.runtime/mvp-general-development/dq-prefill-mlp512-e2e/equivalence.json).

La operación `7c8184bf-d553-444e-b339-4da178ad4ff4` consumió un
permiso delegado y pasó preflight vivo. SHA-256 de operación
`0958229b6b4f37fa98718bdb8c95690bd3652491c86e8213754133bce977db59`,
plan `4a2781cbcb8c71cc1a56250c8eedf94f4e4ebcd61b7b5139c712062c798353b2`
y preflight de paquete
`fedc940d31f7527f5b8eba510a10bdf6fda4f9a7657be2f0a62e4b431441d320`.
Terminó el encoder en 17,25 s. MemoryGuard detuvo el prefill a los
40,27 s por `host_psi_stall_repeated`. La muestra de parada
registró +11/+10 μs de PSI global, cero deltas de PSI y reclaim
local y 4.406.681.600 B en el cgroup. El prefill real quedó
censurado antes del primer token, por lo que la prueba carece de
medición de su pico completo y de su latencia total. El postflight
acreditó retirada del cgroup y StageLease libre. H26 sigue en E0
con B-11 abierto y sin respuestas simuladas.
[Recibo de fase](../.runtime/mvp-general-development/operations/7c8184bf-d553-444e-b339-4da178ad4ff4/phase-summary.json) ·
[Recibo de liberación](../.runtime/stagelease/0958229b6b4f37fa98718bdb8c95690bd3652491c86e8213754133bce977db59.release.json).

## 2026-11-28 — Evidencia geométrica positiva OSM en H33 de desarrollo

Se seleccionó H33-A00 por la contención explícita en el literal «Me
encuentro en una plaza», antes de examinar su ranking para el piloto.
Se verificó el ranking E0 archivado de 253 candidatos contra el
catálogo de 50 m, la petición original y los manifiestos F4. Se
ejecutó la ruta existente de anotación manual de desarrollo con
offsets ligados al literal. No se cambió la admisión automática F5.3.
El claim verifica contención compatible con un área `place=square`.
La anchura, el pavimento y la orientación quedan fuera de la puntuación.

En EPSG:25830, 12 celdas tuvieron soporte geométrico y 38 quedaron
indeterminadas. El brazo positivo de desarrollo con β OSM de 0,1 y
cobertura mínima de 0,5 mantuvo los 50 IDs y los cosenos, cambió
45 posiciones e incorporó una celda al Top-10. El control de
anotación vacía devolvió `no_effective_osm_signal` y conservó
exactamente reserva, cosenos y prefijo visible. La anotación manual
acredita el recorrido desde evidencia admisible hasta la puntuación.
La extracción automática, calibración y mejora geográfica siguen
pendientes. Cero inferencias nuevas y cero GT.
[Anotación](../.runtime/independent-refinement/osm-development-h33-6546eec3-b3b6-498e-91d5-9c762f600c04/annotation.json) ·
[Resultado positivo](../.runtime/independent-refinement/osm-development-h33-6546eec3-b3b6-498e-91d5-9c762f600c04/positive-result.json) ·
[Control de fallback](../.runtime/independent-refinement/osm-development-h33-6546eec3-b3b6-498e-91d5-9c762f600c04/fallback-result.json).

### Extracción automática F5.3 de H33

La operación `85ac0687-2e33-46ec-bcdb-9823d9661e83` usó el
perfil compacto CPU BF16 8/1 y el literal H33-A00. La anotación
manual quedó fuera del prompt y de la admisión. Con 817 tokens
de entrada, F5.3 produjo 537 tokens con EOS en 317,22 s.
Extrajo seis entidades y cinco relaciones con citas y offsets
resueltos. Las relaciones proyectaron un edificio a la izquierda,
dos fachadas a la derecha, una calle delante y una torre mediante
`behind`. «Al fondo» no establece por sí solo `behind`.

La plaza apareció como entidad. La salida omitió la relación
entre el observador y la plaza que había sustentado los 12
soportes manuales. La admisión compacta exige además un
fragmento de contención del tipo «dentro de» o «en el interior
de». «Me encuentro en una plaza» queda fuera de esa regla
aunque un revisor pueda anotarlo como contención. Las cinco
relaciones quedaron pendientes de revisión semántica y los 250
pares se conservaron como indeterminados. El fallback
`no_eligible_osm_claim` preservó el Top-50, su Top-10 y los
253 cosenos de origen. Se verificó la liberación.
[Extracción y comparación](../.runtime/independent-refinement/h33-f53-compact-08984967-3d2d-4240-b3a4-b6370daa9161/osm-validation.json) ·
[Recibo](../.runtime/stagelease/2bce6b967afca52b19ee3e8fd13f6613059e3c982bb49f6a63fc2cc86c7ddd08.release.json).

### Formato del gate visual y prueba CPU/CUDA acotada

El JSON anterior cerró el objeto y la lista vacía. El esquema
de generación permitía cero motivos y el validador semántico
rechazó correctamente esa combinación. Con los datos conservados
se puede identificar la discrepancia de formato. La salida no
acredita un corte por el límite de 48 tokens ni incapacidad del
modelo. Se añadió `minItems: 1` al esquema de generación.
LM Format Enforcer 0.11.3 impidió cerrar una lista vacía y
aceptó ejemplos de las tres decisiones. Se preservaron el
prompt y las exigencias semánticas. El backend sigue evaluando
los motivos emitidos por el modelo.

Se predeclararon dos tareas sobre una misma foto cacheada, una
históricamente `supported` y otra `unverifiable`. Ambas requieren
aceptación técnica con la política vigente. El criterio es
coincidencia de ambos veredictos, puntuaciones y orden sobre los
mismos 50 candidatos, manteniendo el denominador de claims
histórico. Se conserva el OCR V4 CPU ya validado. El OCR CUDA
disponible tiene otro prompt, esquema detallado y 128 tokens,
por lo que queda fuera del emparejamiento. Los 48 veredictos
CUDA siguen separados ante cualquier resultado de la muestra.

El piloto acotado prevé una foto, una evaluación de calidad y
dos inferencias de claims. El OCR CPU de 208,90 s y el gate
anterior de 157,45 s orientan un presupuesto de unos 10 min
más preflight y cierre, con picos de referencia de 17,65 GB
RSS y 11,27 GB en cgroup. Para las doce fotos y los 48
veredictos del archivo, sin reutilización, la estimación
indicativa es 2 h 47 min de claims más 31 min de calidad.
Se mantiene neutralidad para candidatos sin fotos admitidas.
[Criterios y presupuesto predeclarados](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/vlm-cpu-cuda-pair-plan.json).

La operación de calidad `f7e5f4da-95bb-4b38-b523-57f217972d0f`
completó la generación en 228,15 s. Emitió `ACCEPT` con dos
`SCENE_NOT_OBSERVABLE`. La lista ya no estaba vacía, pero la
gramática no impidió repetir el código. El motivo resultaría
incompatible con `ACCEPT` incluso una sola vez. El resultado
del worker fue `REVIEW`, sin fotos admitidas. Al consultar el
cgroup después de `worker_references_dropped`, el supervisor
observó el contenedor como `running` y no pudo leer métricas
locales. Aplicó `telemetry_incomplete` y emitió `STOPPED_MEMORY`.
El postflight posterior acreditó la retirada del cgroup y el
lease libre. Operación SHA-256
`3906eb1ea22114c4eb93f8054ed5debecbe0c4f7d211448697b44395523fd84c`,
plan `c61df68aa4e7f2f963e49e53c17453f53cbfd76a82dabedcfd55394835fee7d4`
y preflight de paquete
`ceecba1e0d35e740eb98ab8aa2c22ddccc20182274acc1fc863f1409022e543b`.

El plan emparejado exigía una foto admitida y un terminal
verificable. Se ejecutaron cero claims CPU del par. En la
referencia CUDA offline, ambos veredictos se agregaron sobre la
reserva Top-50 con `original_beta_0.1`. El candidato quedó
en el puesto 11. El control sin evidencia conservó el ranking
exacto. El replay de 48 veredictos sigue en su expediente CUDA.
La validación combinada con evidencia admitida queda pendiente.
[Gate y salida nativa](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/quality-nonempty-bf16/out/run.json) ·
[Liberación](../.runtime/stagelease/3906eb1ea22114c4eb93f8054ed5debecbe0c4f7d211448697b44395523fd84c.release.json) ·
[Referencia y fallback](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/paired-cpu-cuda-offline-reference.json).

## 2026-11-28 — Prefill incremental, F5.3 semántico y calidad visual coherente

### B-11 — Prefill incremental

La sonda reutiliza la arquitectura Qwen2.5-VL del runtime de H26 con
pesos sintéticos, BF16/SDPA y 3.236 tokens. El encoder se ejecuta una
vez y entrega al modelo textual los mismos embeddings fusionados y
las mismas cuatro filas de posiciones que en el prefill completo.
Dos tramos visuales atraviesan fronteras de bloques. Las porciones
textuales comparten una caché dinámica. Conservan la máscara de
padding acumulada y el desplazamiento físico de cada capa, del que
deriva la máscara causal. En Transformers 5.9, `cache_position` es
un argumento obsoleto de la utilidad de máscaras. Se verificaron los
offsets físicos y las posiciones multimodales por separado.

Los criterios registrados antes de medir exigían paridad semántica,
tolerancia BF16 de 0,015625 absoluta y 0,01 relativa en logits y KV,
un descenso de al menos 20 % del pico incremental RSS en ambos casos
y un prefill de hasta 2× el tiempo de referencia. Coincidieron visión,
embeddings fusionados, máscaras causales en consultas válidas,
posiciones y delta RoPE, KV, logits y los cuatro tokens greedy de
ambas entradas. KV y logits coincidieron bit a bit.

| Entrada sintética | RSS incremental completo → bloques | Prefill textual completo → bloques | Mayor máscara materializada |
|---|---|---|---|
| Sin padding | 44.668 → 45.284 KiB (+1,38 %) | 148 → 264 ms | 0 → 1.572.864 B |
| Cuatro tokens de padding izquierdo | 79.944 → 45.364 KiB (−43,26 %) | 274 → 257 ms | 10.471.696 → 1.572.864 B |

El RSS proviene de procesos frescos sin instrumentación de comparación
de máscaras. La medición incluye el framework y el recorrido sintético
de generación. La caché de tamaño final sigue siendo necesaria y
`DynamicCache` concatena el prefijo KV en cada bloque. La opción
genérica `prefill_chunk_size` de este runtime corta IDs antes de fusionar
visión, carece de `is_first_iteration` en cada llamada y trocea
`position_ids` por el eje equivocado para Qwen2.5-VL. La sonda divide
después de fusionar y conserva las posiciones del prompt completo.

**Decisión.** Mantener el código como sonda offline. La entrada sin
padding incumplió el objetivo de RSS y el ensayo reducido carece de
una ventaja demostrada sobre la MLP de 512 a escala real. La MLP de
512 queda como opción experimental archivada. Ahorró unos 285 MB de
RSS en la capa sintética y tomó 17,04 s frente a 9,65 s. En H26
faltaron el pico completo y el primer token.

| Alternativa de dispositivo | Evidencia y coste determinante |
|---|---|
| CPU BF16 | La carga completa y la visión de H26 ya funcionan. La presión del prefill persiste. |
| GPU directa mediante el cargador existente | El mapa directo evita un segundo modelo CPU. Los intentos aislados pararon durante materialización, incluso con carga secuencial. |
| CPU→CUDA o reparto CPU/GPU | La transferencia de DQ-Pilot se detuvo tras verificar 729 tensores en CPU. Las páginas mapeadas y las asignaciones CUDA pueden coexistir en la DRAM compartida. El éxito de la torre textual CT2L mide otro modelo. |
| Reutilizar embeddings o KV | Exige equivalencia de imágenes, prefijo, máscara y RoPE. La primera Q1 aún necesita generar esos estados. |

H26 conserva el E0 admitido, CLIP 125/300, los 253 cosenos, Top-50,
Top-10 y nueve fotografías. Se verificó E0 en el endpoint vivo y
en el expediente. Cero nuevas Q1 y cero respuestas simuladas en
esta sesión. [Sonda](../scripts/probe_dq_incremental_prefill.py) ·
[Criterios](../.runtime/mvp-general-development/dq-incremental-prefill.vjanxYFK/criteria.json) ·
[Comparación](../.runtime/mvp-general-development/dq-incremental-prefill.vjanxYFK/comparison.json) ·
[Rutas GPU archivadas](DQ_Q1_GB10_TECHNICAL_CLOSURE.md).

### F5.3 — Extracción semántica compacta

Los expedientes compactos de H26 y H33 contienen cinco relaciones
pendientes de revisión cada uno. Las citas son literales. Su adecuación
semántica depende también del referente, el predicado y la geometría.

| Relación | H26 compacto | H33 compacto anterior |
|---|---|---|
| R1 | `near` pierde la localización declarada en la intersección. La admisión automática requiere un área de plaza o parque. | Izquierda explícita respecto al observador, con un edificio genérico y sin rumbo. |
| R2 | La izquierda es explícita y el índice apunta al conjunto de edificios, en vez del edificio de esquina individualizado. | Derecha explícita respecto al observador, con un edificio genérico y sin rumbo. |
| R3 | La derecha es explícita y el índice apunta al edificio descrito a la izquierda. | El «extremo derecho» de la escena y una fachada genérica ofrecen una referencia geométrica débil. |
| R4 | El literal sitúa un cartel sobre el local. `inside` atribuye al observador una contención ajena a la cita. | La apertura describe a la plaza y la calle. El predicado egocéntrico pierde esa relación y el vocabulario carece de un predicado específico de conexión. |
| R5 | Las calles que salen de una intersección quedan sin identificar. El índice apunta al cartel y la cita no sostiene esa intersección. | «Al fondo» expresa profundidad visual. `behind` exige una relación distinta. |

H33 omitió la localización del observador en la plaza. Su literal
es más amplio que la regla automática vigente de «dentro de» y
«en el interior de».

La variante `f53-compact-spatial-v2` añadió instrucciones sintéticas
para distinguir contención, cercanía y visibilidad, y conservar
intersección, conectividad y marcos de orientación. Las pruebas
offline verificaron expansión, citas, referentes, negación y
admisión conservadora. La comprobación real predeclaró H33-A00
con su descripción original en un expediente nuevo. Qwen3-8B CPU
BF16 8/1, `RWF_DONTCACHE`, 768 tokens y 480 s. El worker
`ade96678-8d6e-4def-840d-d27831acfd46` produjo 424 tokens con EOS
en 278,82 s y completó postflight.

La salida volvió a omitir la contención y conservó la inferencia
incorrecta de `behind`. Usó nombres comunes como nombres propios
y desplazó los cinco índices de objeto respecto al referente
literal. El esquema y la validación literal pasaron. Las cinco
relaciones quedaron como `semantic_review_required` y la geometría
careció de nuevos soportes. El Top-50, Top-10 y los 253 cosenos
coincidieron con E0. La prueba no permite medir mejora científica.
La variante queda disponible por versión explícita de desarrollo.
El perfil compacto anterior sigue siendo el predeterminado.
[Predeclaración](../.runtime/independent-refinement/f53-spatial-dev.F7da5b0M/development-check.json) ·
[Validación geométrica](../.runtime/independent-refinement/f53-spatial-dev.F7da5b0M/osm-validation.json) ·
[Liberación](../.runtime/stagelease/0e5cd6030bfd6f26500ee1a13504f1cbcc9cb938fffdb47ac5604ad6d38bedc5.release.json).

### VLM — Calidad visual coherente

La generación guiada emite el mismo JSON con un motivo principal
compatible y exige EOS. El gate y su fallback conservador mantienen
la política existente. La validación del tokenizer local admitió
11 combinaciones de decisión y motivo, de 13 a 18 tokens con EOS en
su tokenización canónica. Bloqueó combinaciones contradictorias,
duplicadas, vacías e incompletas. El presupuesto siguió en 48.

Se tomó el primer ID ciego entre fotografías no panorámicas de
calidad humana aceptable. La imagen `Q0919365AC09B` es de
1.024 × 768 y su selección usó solo la revisión técnica ciega y el
manifiesto de imagen. Una única inferencia CPU BF16/SDPA 8/1
devolvió `ACCEPT/USABLE_SCENE`, 13 tokens y EOS. El expediente
registró 187,09 s de pared y 17,70 GB de pico RSS, cero claims,
cero descargas y retirada del cgroup. La aceptación corresponde a
esta fotografía. El hash difiere del del par CPU/CUDA, que exige
`ACCEPT` para su propia fotografía. El OCR real CPU V4 y los 48
veredictos CUDA conservan sus perfiles. Se mantiene el plan
emparejado y `original_beta_0.1`, β = 0,1 y λ = 0.
[Selección ciega](../.runtime/independent-refinement/vlm-coherent-dev.QbObgOmX/quality-photo.json) ·
[Resultado](../.runtime/independent-refinement/vlm-coherent-dev.QbObgOmX/quality/out/run.json) ·
[Liberación](../.runtime/stagelease/5c5962157352c638c6d96148144104be834d6cf89bd94a990cb5ba479bf28f6f.release.json).

### Preparación geográfica y factorial

La auditoría offline usa delimitaciones provisionales de 3,030 y
1,535 km². Resultaron 1.120 y 551 celdas de 50 m. A 25 m son
4.680 y 2.318. El estimador D004 proyecta 345 MB de PNG de 50 m,
5,3 MB de embeddings y unos 39 min de render. Con ambas mallas
resultan 1,80 GB de PNG, 27,4 MB de embeddings, 143 min de render
y 7 min de embeddings. El XML F2 extrapolado suma 51,0 MB.
Estas cifras son proyecciones. Los nuevos catálogos tendrían IDs
distintos. Se conserva D004.

El PBF de F4 declara extensión suficiente, incluso con el margen
de 100 m. El snapshot F2 no cubre las áreas propuestas. El
inventario Mapillary de 5.337 metadatos aporta una cota inferior
de 490/1.120 centros urbanos con alguna toma observada a 100 m.
El Retiro queda fuera de su huella. Falta medir en ambas áreas
la cobertura efectiva de geometrías, vistas, secuencias y calidad.

Se verificaron 40 pruebas focalizadas y cuatro subpruebas. Se
incluyeron el contrato de refinamiento, la planificación de 160
filas ficticias, el agrupamiento GeoJSON del Top-10 y las
protecciones de las sesiones y de su caché. El agrupamiento se
mantuvo offline con un radio de prueba de 75 m. No se lanzaron
brazos experimentales ni se amplió la región activa.
[Código de auditoría](../scripts/audit_madrid_expansion_offline.py) ·
[Cifras y huellas](../.runtime/independent-refinement/f53-spatial-dev.F7da5b0M/madrid-expansion-audit.json).

## 2026-11-28 — Extracción híbrida, par visual y auditoría de ampliación

### OSM — Extracción híbrida

El piloto combina el resultado F5.3 compacto con una gramática cerrada
para una afirmación original del observador sobre una plaza, parque o
jardín. Los resultados deterministas pasan el mismo formato, resolución
de spans y validadores. El rastro conserva fuente, turno, hash de la
unidad literal y los spans de entidad y relación. Las citas ambiguas,
las correcciones sin resolver y los conflictos se mantienen neutrales.
Un hecho duplicado aporta una sola evidencia y una salida F5.3 inválida
conserva el fallback. La proximidad recuperada queda indeterminada
hasta disponer de un intervalo calibrado.

La fixture predeclaró seis positivos y catorce controles iniciales sobre omisión
simulada del modelo. La regla y la composición recuperaron los seis
positivos, con cero omisiones y falsos positivos en esa fixture. También
pasaron dos casos de duplicidad, un control de JSON incompleto y un
control adicional de cita con comillas simples. El
resultado mide la gramática frente a esas entradas sintéticas y al
resultado F5.3 archivado que se detalla a continuación.

| H33 de desarrollo | Relaciones admitidas | Soportes geométricos | Pares indeterminados | Cambios de posición | Entradas nuevas en Top-10 |
|---|---:|---:|---:|---:|---:|
| F5.3 con salida archivada | 0 | 0 | 250 | 0 | 0 |
| Determinista | 1 | 12 | 38 | 45 | 1 |
| Híbrido | 1 | 12 | 288 | 45 | 1 |

La reserva, los cosenos y la política de puntuación son los mismos.
La diferencia de tiempo entre validaciones offline fue de unos 0,6 ms
en esta muestra. El índice compartido reutilizó EPSG:25830 y STRtree.
El resultado acredita soporte geométrico y efecto sobre ranking.
La medición de precisión queda pendiente. El uso híbrido es optativo
en el validador de desarrollo. Cero inferencias nuevas y cero GT.
[Comparación](../.runtime/independent-refinement/osm-hybrid-dev.F8N9oJV8/h33-comparison.json).

### VLM — Nuevo par sobre la fotografía admitida

El plan original permanece pendiente de admisión para su fotografía.
El nuevo plan selló la foto ciega ya admitida, un claim de presencia
y un control OCR condicionado, con los mismos prompts V4, JPEG,
preprocesamiento, BF16/SDPA y top de prueba de 50 filas. Se
predeclararon dos concordancias y paridad de puntuación y orden con
`original_beta_0.1`, β = 0,1 y λ = 0. V4 devuelve un veredicto para el
control OCR. Una comparación de transcripción requeriría otro
contrato. La decisión `ACCEPT/USABLE_SCENE` proviene del gate ya
ejecutado sobre esa foto.

La única ejecución CUDA verificó el checkpoint y llegó a carga con
warmup omitido. MemoryGuard aplicó `STOPPED_MEMORY` por PSI avg10 de
0,54 frente al umbral de 0,10 en torno a 13,56 s de monitorización.
El pico muestreado de cgroup previo al STOP fue de 901 MB. La
ejecución quedó censurada antes de completar carga y carece de
veredictos, puntuaciones y mediciones comparables. La reconciliación
acreditó cgroup retirado y StageLease libre. El brazo CPU de este par
quedó sin lanzar. CPU sigue disponible como perfil provisional
con su OCR y gate anteriores. Los 48 veredictos CUDA conservan
su expediente. [Plan nuevo](../.runtime/independent-refinement/vlm-pair-dev.ONBkqfzq/pair-plan.json) ·
[Monitor](../.runtime/independent-refinement/vlm-pair-dev.ONBkqfzq/cuda/out/monitor.json) ·
[Liberación](../.runtime/stagelease/cc52219e859771501d5151611fb3a25aa763b1b044d4c304d7d06c28b06d9bd8.release.json).

### Centro y Retiro — Cobertura y coste

Se emitieron ocho peticiones a la API oficial de Mapillary, una
primera página de hasta 250 filas por cada cuadrante, con margen
de 100 m. El proveedor respondió en los ocho cuadrantes. La
muestra confirma disponibilidad en el Retiro, fuera del inventario
local anterior.

| Malla de 50 m | Candidatos | Fotos únicas | Secuencias | Celdas con toma observada ≤50 m | Celdas con toma observada ≤100 m |
|---|---:|---:|---:|---:|---:|
| Centro | 1.120 | 858 | 55 | 112 | 284 |
| Retiro | 551 | 534 | 60 | 86 | 226 |

Todas las fotos muestreadas tenían ángulo y `quality_score`; las
bandas del proveedor fueron 0,079–0,943 y 0,054–0,874.
El Centro aportó 174 panorámicas de 858. El Retiro aportó dos de
534. No se repitieron IDs dentro de cada zona. El presupuesto
indicativo para descargar las 1.392 filas a 133 kB por imagen
sería de 185 MB. Hubo cero descargas de fotografías. Las cifras
de proximidad son cotas inferiores de observación. La orientación
frente a la celda, la separación interior/exterior, la calidad de
píxeles y la duplicación perceptual requieren validación específica.
La cobertura efectiva de DialogueVPR y VLM sigue pendiente.
[Auditoría reproducible](../scripts/audit_madrid_mapillary_metadata.py) ·
[Resultados de metadatos](../.runtime/madrid-expansion-metadata.gHxeXuX5/mapillary.json).

Los recortes locales del PBF Geofabrik y su margen exportaron
39.362 geometrías en Centro y 8.530 en Retiro. Incluyen 51 y
cero áreas `place=square`, 33 y 10 áreas `leisure=park`, y
229 y 82 áreas `leisure=garden`, respectivamente. El recorte
de inventario es una comprobación cartográfica. Los nuevos
manifiestos F2/F3 y sus cierres geométricos quedan pendientes.
Se comprobó la cabecera y la tesela central z16 de cinco PMTiles.
Contexto, patrimonio y vegetación dieron presencia en ambas
regiones. El mapa base D004 y la ortofoto HD requieren ampliar
cobertura. Los embeddings actuales de 768 dimensiones corresponden
a sus galerías D004. El cálculo de 1.671 candidatos de 50 m
proyecta 345 MB de PNG, 5,3 MB de embeddings, 39 min de render
y 1,8 min de embeddings. Queda pendiente regenerar esos activos
tras cerrar la auditoría, con las dos regiones en un espacio
lógico común. [Recorte OSM](../scripts/audit_expansion_osm.sh) ·
[PMTiles](../.runtime/madrid-expansion-metadata.gHxeXuX5/pmtiles.json).

### Perfil interactivo, agrupamiento y B-11

El perfil ordinario permite sellar la elección de módulos por
sesión. En la prueba aislada, diálogo desactivado produjo E0
con Qwen y CT2L simulados para el test, persistió Top-50 y
reprodujo SSE desde el último evento. OSM y VLM se presentan
como pendientes cuando están seleccionados. La capa MapLibre
admite grupos de polígonos ligados al orden del Top-10 vigente.
Los casos sintéticos cubren adyacencia, componentes múltiples,
dispersión, Top-1 y ausencia de agrupamientos. El radio sigue
siendo un parámetro de desarrollo. Se conserva el servidor 8080.

La ventana de ejecución de PGX documentada exige coordinación real
de cargas ajenas, además de las comprobaciones existentes. Los
cargadores GPU e híbrido archivados carecen de una alternativa aún
apta para Q1. La residencia podría ahorrar cargas posteriores,
con el coste de mantener StageLease durante la vida del worker.
El primer prefill seguiría siendo necesario. En los runtimes locales
revisados falta otro entorno DQ-Pilot con equivalencia y peso de
memoria acreditados para esta entrada. Las pruebas por bloques se
conservan como experimentales. B-11 quedó en pausa y H26 permanece
en E0. La región ampliada y las 160 ejecuciones siguen sin activar.
[Ventana PGX](H26_PGX_EXECUTION_WINDOW.md) ·
[Agrupamiento](../src/tfg_phase0/spatial_top10.py).

## 2026-11-28 — Consolidación OSM, reranking CPU y staging geográfico

### OSM y composición

Diez entradas nuevas se fijaron antes de ejecutar la prueba. La
fixture de omisión F5.3 recuperó tres contenciones elegibles y una
proximidad indeterminada. Seis controles quedaron neutrales con
correferencias sin resolver, correcciones, negaciones, ambigüedad
y menciones sin relación. No aparecieron falsos positivos en este
conjunto acotado. Se conservaron las comprobaciones anteriores de
duplicidad y la evidencia de desarrollo de H33.

Identificar un hecho literal acredita extracción. Encontrar 12
intersecciones compatibles en H33 acredita soporte geométrico.
Los 45 cambios de posición y la entrada al Top-10 acreditan efecto
sobre el ranking. La mejora de precisión geográfica requiere una
evaluación independiente.

La fixture de composición `refinement_result/v1` ejercitó un E0
Qwen/CT2L y ambos adaptadores activos con DialogueVPR desactivado.
Conservó reserva y cosenos, suprimió el claim visual de la plaza ya
puntuado por OSM, registró ajustes separados y reprodujo el orden OSM
exacto cuando el VLM quedó neutral. El E0 archivado de H33 procede de
una consulta literal y la foto admitida de la campaña CPU procede de
una selección ciega independiente. Hace falta alinear una foto
aprobada y la señal OSM con un mismo E0 Qwen/CT2L para el ensayo
combinado real. [Fixture combinada](../../TFG-geolocalizacion-textual-maplibre-pgx/tests/test_dialogue_visual_refinement.py).

### Reranking CPU independiente

Una nueva autorización selló dos verificaciones, una foto ya
admitida y un candidato de una fixture Top-50. Los controles fueron
presencia de edificio y el literal OCR «Salida». El plan fijó 600 s,
un solo worker y cero reintentos. Qwen3-VL-8B-Instruct, checkpoint
original y CPU BF16/SDPA 8/1. Reutilizó el gate
`ACCEPT/USABLE_SCENE` sobre los mismos bytes.

El claim visual obtuvo `supported` en 220,22 s y el control OCR
`unverifiable` en 206,79 s. El OCR previo sigue conservado en su
propio expediente. El V4 actual expresa un veredicto condicionado
al literal, sin transcripción. La generación conjunta empleó
427,49 s y alcanzó 17,70 GB RSS, con 1,19 GB de pico muestreado
en cgroup y cero CUDA inicializada. Se verificaron cgroup
retirado y StageLease libre.

Con `original_beta_0.1`, β = 0,1, λ = 0 y min-max sobre las
50 filas, el modificador del único candidato con foto fue
0,0333. Pasó de 11 a 10. Los otros 49 conservaron ajuste visual
cero y se preservaron los cosenos de la fixture. El control
sin evidencia reprodujo exactamente las 50 posiciones.
Los resultados nativos son inferencia real. La asociación con el
candidato y la reserva fueron declaradas como fixture funcional,
sin cobertura visual completa ni conclusión geográfica.
Los planes CPU/CUDA y los 48 veredictos CUDA permanecen archivados.
[Plan CPU](../.runtime/independent-refinement/vlm-cpu-rerank.jyl8rbFv/campaign-plan.json) ·
[Validación y métricas](../.runtime/independent-refinement/vlm-cpu-rerank.jyl8rbFv/reranking.json).

### Aptitud fotográfica y activos de staging

La consulta anterior usó páginas de 250 filas y hubo un cuadrante
con 250 resultados. La pasada con inventario persistido solicitó
una página de hasta 1.000 por cuadrante, con las mismas dos
delimitaciones y margen de 100 m. Los ocho cuadrantes devolvieron
entre 810 y 993 filas sin cursor adicional ni alcanzar el límite
pedido. Se cubrió la extensión de las dos consultas. La
exhaustividad aparente se limita a la respuesta del proveedor y
al momento de adquisición.

| Región | Fotos únicas | Celdas con toma próxima a la superficie ≤100 m | Celdas compatibles | Celdas con ≥2 secuencias compatibles |
|---|---:|---:|---:|---:|
| Centro | 3.686 | 824/1.120 | 710/1.120 | 476/1.120 |
| Retiro | 3.520 | 488/551 | 444/551 | 378/551 |

El índice EPSG:25830 conservó las distancias mínimas por celda,
bandas de orientación y la relación interior, de borde o exterior
respecto al polígono. Se exigió intersección del cono estable
para vistas perspectivas exteriores. Una toma compatible informa
la posibilidad de construir paneles DialogueVPR. Dos secuencias
compatibles informan la disponibilidad potencial multivista del VLM.
La utilidad exige además contenido observable y cobertura real
en los candidatos que devuelve el ranking.

El presupuesto predeclarado fue de 14 consultas Graph, seis
miniaturas y 3,6 MB como máximo. Se descargaron seis miniaturas
1024 × 768, una por región y estrato y de secuencias distintas.
Ocuparon 819.588 B. Cero duplicados de píxeles o pares perceptuales
en la muestra. Cuatro vistas fueron técnicamente útiles, una
limitada y una inutilizable por movimiento. Todas muestran
exteriores urbanos o de parque. Una cámara interior a una celda
describe su relación con el polígono y permite escenas exteriores.
La inspección de seis fotos carece de alcance para estimar una
tasa de aceptación global. [Datos](../.runtime/madrid-expansion-staging.thUqch5y/photos/audit.json) ·
[Revisión de píxeles](../.runtime/madrid-expansion-staging.thUqch5y/photos/visual-review.json).

En staging se materializaron dos manifiestos F1, un manifiesto
lógico de 1.671 candidatos y ambas selecciones F4. Los recortes
OSM y el inventario de geometrías permiten reconstruir el STRtree.
El índice comprobó 3.701 geometrías en Centro y 1.905 en Retiro.
La fuente PBF y el PMTiles de contexto comparten la misma fecha
e identidad, 2026-10-14. El PNOA HD corresponde a 2023 y sirve
de mapa de fondo. Ninguna de las huellas nuevas coincide con una
huella D004, por lo que sus embeddings quedan vinculados a su
galería original. El manifiesto de activación resume cobertura,
coste de raster y embeddings y las dependencias. [Staging](../.runtime/madrid-expansion-staging.thUqch5y/activation-assets.json).

### Perfil ordinario y agrupamiento

El montaje optativo mediante factory probó creación, cierre E0
con diálogo desactivado, configuración persistida y replay SSE.
El API entrega el resumen del Top-10 en el perfil que configura
polígonos y radio. La interfaz permite activar o desactivar el
área prioritaria y filtra los grupos por rango e ID actuales.
La caché evita la reutilización de vistas caducadas si están
libres y conserva metadatos tras limpiar los bytes. El perfil
real, los adaptadores OSM y VLM y la capa calibrada siguen
pendientes del montaje supervisado. El 8080 y H26 siguen en su
configuración operativa anterior.

## 2026-11-28 — Factorial de 400 filas, composición real y ampliación material

La matriz sintética se regeneró offline con 50 IDs y ocho variantes. Cada
variante contiene los mismos 50 IDs y cumple 8/9/8 por región. Qwen textual
y CrossText2Loc están presentes en todas las filas. VLM está habilitado en
200. Faltan la confirmación del reparto, la cohorte independiente y la
autorización de campaña. [Protocolo](PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo).

### E0 real compartido por OSM y VLM

E0 de origen `0a05bd4d-a25d-43d4-90c6-1b0f1b3aa826`. Se utilizó el texto
sintético de desarrollo con contención literal en plaza, Qwen3-8B
`en_cartographic` admitido y 253 candidatos reales ordenados por CT2L.
Se reconstruyó E0 desde su propuesta y recibo originales y se verificaron
los hashes de estado, F1 y F4. El expediente conserva la sesión histórica,
descarta turnos posteriores para esta proyección y desactiva DialogueVPR.
La selección quedó fijada antes de puntuar en este expediente y sin GT.

OSM usó una anotación manual ligada a offsets y la política positiva de
desarrollo con β = 0,1. Dio cinco pares con soporte en la reserva real y
45 indeterminados. VLM verificó una sola vista Mapillary del panel E0, con
hash de los bytes, clasificación geométrica recalculada, procedencia y
control de calidad `ACCEPT/USABLE_SCENE`. La revisión corrigió la
asociación del compilador que atribuía el ladrillo a la plaza. El claim
literal revisado se limitó a la fachada. Su resultado `unverifiable`
acreditó una señal neutral. Con la foto y el gate ya admitidos se hizo
una única segunda verificación de presencia, con resultado `supported`.
Ambas usaron CPU BF16/SDPA y los pesos originales de Qwen3-VL-8B-Instruct.

Se filtró la presencia de plaza como duplicada de la contención OSM antes
de planificar las tareas visuales. OSM cambió 13 posiciones. El ajuste
visual de 0,0333 movió una celda del 10 al 9 e intercambió dos posiciones.
Los 50 IDs y los 253 cosenos se conservaron. Se verificó la reproducción
exacta del ranking OSM con VLM neutral y el conjunto de Top-10 permaneció
igual tras VLM. El resultado conserva los dos módulos y los recibos de
StageLease con cgroups retirados. El análisis es funcional. La política
combinada permanece provisional y la precisión geográfica sigue pendiente.
[Selección](../.runtime/independent-refinement/shared-e0.7ASR6HJ8/selection.json) ·
[Composición](../.runtime/independent-refinement/shared-e0.7ASR6HJ8/combined-result.json).

### Material de ampliación y aptitud fotográfica

El catálogo lógico validado contiene 1.671 celdas de 50 m, con 5.606
geometrías OSM proyectadas y las selecciones F4 vinculadas por SHA-256.
La construcción y verificación local de catálogo e índices empleó 0,434 s.
La auditoría de clausura PBF comprobó todas las referencias de vías por
lectura en flujo. Quedaron miembros de relaciones sin resolver. La
comprobación previa de `osmium check-refs -r` terminó con código 137 bajo
el límite de 1 GiB del contenedor. El cierre F2/F3 de ejecución sigue pendiente.

Se generaron dos PMTiles de PNOA 2023 HD mediante ocho bloques WMS
del IGN. Se validaron 360 teselas de Centro y 193 del Retiro en z14–18.
El conjunto ocupa 34.068.682 B, tardó 51,57 s y alcanzó un RSS máximo de
279.224 KiB. La auditoría comprobó todas las teselas del mapa vectorial
base para ambas zonas. Los recursos se guardaron en staging.

La muestra amplió la inspección a tres vistas por región y estrato. Se
decodificaron 18 imágenes, con cinco reutilizadas y 13 nuevas. Ocupan
2.293.863 B, de los cuales 1.641.515 B son nuevas descargas. La auditoría
duró 12,06 s con RSS máximo de 72.808 KiB. No hubo duplicados exactos ni
pares con distancia dHash ≤ 5. Una cámara situada en una celda del Retiro
estaba en un túnel y la toma era inutilizable para el escenario superficial.
La otra vista inutilizable tenía desenfoque por movimiento. La cobertura
geométrica potencial se mantuvo en 1.154 celdas y 854 disponían de dos
secuencias geométricamente compatibles. La inspección no estima la
proporción útil del inventario ni una métrica de precisión de modelo.
Al tamaño medio muestral, 7.206 miniaturas ocuparían aproximadamente
0,92 GB más metadatos e índices. La adquisición completa no se inició.
[Recursos](../.runtime/madrid-expansion-preparation.EaJ8Sk8i/assets.json) ·
[Revisión](../.runtime/madrid-expansion-preparation.EaJ8Sk8i/photos/visual-review.json).

## 2026-11-28 — Cierre local F2/F3 de Centro y Retiro

Se usó el PBF Geofabrik Madrid del 14 de octubre de 2026 a las
20:21:12 UTC, con SHA-256
`9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8`.
Los recortes F2 conservan coordenadas WGS84, los IDs del snapshot y
todos los nodos referenciados por las vías. La clausura geométrica
recuperó 374 vías y 9.104 nodos en Centro y 108 vías y 2.136 nodos en
Retiro. El filtro conservó las geometrías completas de las vías que
cruzan los límites. El XML final ocupa 24.447.063 B y 7.666.960 B,
respectivamente. La selección y las membresías fuera del recorte
se registraron por relación y por tipo de referencia.

| Región | Nodos | Vías | Relaciones | Geometrías F3 | Asociaciones F3 | Multipolígonos válidos |
|---|---:|---:|---:|---:|---:|---:|
| Centro | 104.728 | 15.140 | 1.894 | 85.090 | 88.216 | 9.448 |
| Retiro | 31.716 | 3.979 | 443 | 22.372 | 21.872 | 1.827 |

Centro conserva 644 miembros geométricos ausentes de los límites
administrativos `r349055`, `r6426653` y `r1311341`. La auditoría
espacial excluyó esos tres multipolígonos incompletos. Retiro cerró
todas las membresías geométricas. Las referencias contextuales
pendientes se registran por separado. Expandir sus relaciones de
forma transitiva excedió el presupuesto histórico de 50 MiB y el
alcance de contexto de F3. El primer extractor de IDs agotó su
cgroup de 2 GiB. La extracción en flujo cerró las geometrías
locales en 123,2 y 124,1 s sin pedir otro snapshot.

F3 conserva D049, las asociaciones por intersección y el contexto de
miembros asociados en un salto. La materialización y reconstrucción
del índice STRtree verificaron las 1.671 celdas en EPSG:25830. Los
bundles ocuparon 85.700.397 B y 23.522.020 B y tardaron 8,84 y
2,56 s. Se comprobó por separado la validez Shapely de los
multipolígonos exportados por Osmium. F3 sigue usando sus tipos de
objeto y reglas originales para las asociaciones operativas.
[F2](../.runtime/madrid-expansion-final.QfBK57hW/f2-geometry) ·
[F3](../.runtime/madrid-expansion-final.QfBK57hW/f3) ·
[Multipolígonos](../.runtime/madrid-expansion-final.QfBK57hW/multipolygons/audit.json).

### Raster F4 verificados

Mapnik 3.1.0 y OSM Carto 5.9.0 produjeron 1.120 PNG de Centro y
551 de Retiro a 512 × 512 RGB. Cada PNG corresponde a una celda de
50 m y está ligado por SHA-256 al candidato, selección, mosaic y
estilo. El mapa fuente se renderizó en EPSG:3857 y las operaciones
métricas de F3 permanecieron en EPSG:25830. Se generaron los 1.671
PNG y se reutilizaron cero de D004. El tamaño suma 299.535.025 B.
El control detectó cero PNG duplicados dentro de cada región y
cero celdas sin imagen. Centro empleó 234 s de render y Retiro 108 s.
La revisión de ocho imágenes incluyó plazas, manzanas y bordes
urbanos, caminos, jardines y agua. Mapnik registró una advertencia de
soporte SVG `clip-path` durante Retiro y completó los PNG.
[Muestra](../.runtime/madrid-expansion-final.QfBK57hW/raster-qa/muestra-centro-retiro.png) ·
[Auditoría](../.runtime/madrid-expansion-final.QfBK57hW/raster-qa/verification.json).

El presupuesto consideró 1.448.238.986 B descomprimidos para los ZIP
Carto, PostGIS y los PNG. La importación global tuvo varias paradas por
reclaim global y liberó contenedores y StageLease. Una señal OOM global
se atribuyó mediante eventos Docker a un extractor Osmium propio que
se retiró antes de continuar. En otro intento la importación se completó
y el render no arrancó por la ausencia de `/usr/bin/time` en la imagen.
Centro se selló completo después de sustituir ese medidor. La guarda
detuvo Retiro y se conservaron los 1.120 PNG de Centro.

Retiro continuó a partir de las cuatro tablas OSM ya importadas en su
PostGIS temporal propio. OGR seleccionó geometrías completas en la
envolvente EPSG:3857 del PBF regional más 20 km por lado. Los ocho
controles distribuidos de Centro reprodujeron los PNG originales
byte a byte antes de admitir Retiro. Esta comprobación es muestral.
El expediente final registró 128,65 s, 4.466.445.925 B de pico
conjunto de almacenamiento en Retiro y 1.653.915.648 B de pico de
memoria del cgroup. La primera importación completa registró un pico
de almacenamiento de 5,69 GB. El último terminal certificó ambos
manifiestos y la retirada del cgroup. Todas las operaciones se
autorizaron individualmente y conservaron cero reintentos automáticos.
[Control](../.runtime/madrid-expansion-final.QfBK57hW/carto-retiro-resume/out/carto-regional-equivalence.json) ·
[Recursos](../.runtime/madrid-expansion-final.QfBK57hW/carto-retiro-resume/out/worker-resources.json).

### Embeddings F4 en CUDA

El lote selló 1.120 embeddings de Centro y 551 de Retiro, con un
vector FP32 normalizado L2 de 768 componentes por PNG. Se mantuvieron
el checkpoint original `long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth`,
CLIP ViT-L/14 a 336 px y su preprocesado oficial. Los manifiestos
consignan CUDA 13.1, Python 3.12.3 y las revisiones de PyTorch y
torchvision NGC 26.02. El contenedor local tiene un digest propio.
Se codificaron los PNG nuevos con la torre visual intacta y se usó
una sola carga mmap. Los pesos de las capas textuales quedaron
mapeados en CPU durante la codificación visual.

La primera ejecución paró durante la carga con PSI global y local.
El supervisor acreditó la liberación mediante reconciliación. La
segunda paró durante la transferencia del modelo completo por reclaim
global. La tercera completó la transferencia de la torre visual y
los dos lotes con el mismo método `encode_image` y las mismas guardas.
La carga empleó 8,52 s. La codificación y el sellado emplearon 37,68 s
en Centro y 17,62 s en Retiro. El tiempo total fue de 64,01 s. El
cgroup alcanzó 2.408.292.352 B y CUDA reservó hasta 1.283.457.024 B.
El postflight acreditó ambos manifiestos y la liberación del worker.
[Embeddings](../.runtime/madrid-expansion-final.QfBK57hW/embed-visual-only/out/embeddings) ·
[Fases](../.runtime/madrid-expansion-final.QfBK57hW/embed-visual-only/out/visual-phases.tsv) ·
[Recursos](../.runtime/madrid-expansion-final.QfBK57hW/embed-visual-only/out/worker-resources.json).

### Recuperación conjunta y pruebas de staging

Se verificaron los manifiestos, PNG, IDs y SHA-256 antes de concatenar
las matrices regionales. La matriz conjunta tiene 1.671 × 768 valores
FP32 finitos, 1.671 IDs únicos y cero vectores idénticos. Las normas
L2 van de 0,99999982 a 1,00000012. Los ficheros NPY ocupan 5.133.568 B
y los bundles con IDs y manifiestos, 5.296.718 B.

Una consulta inglesa sintética de desarrollo produjo un único vector
textual con el cargador mmap ya validado para la torre textual. Una
operación matricial puntuó las 1.671 celdas de las dos regiones. Top-50
y Top-10 conservaron el orden global, con 10 y 2 candidatos de Centro
respectivamente. La verificación de assets tardó 2,829 s, la carga
4,802 s, la codificación 0,268 s y el ranking 0,022 s. CUDA reservó
587.202.560 B como máximo. El postflight liberó StageLease. Esta
consulta carece de referencia geográfica y su objetivo es funcional.
[Ranking](../.runtime/madrid-expansion-final.QfBK57hW/rank/out/expanded-ranking.json) ·
[Recursos](../.runtime/madrid-expansion-final.QfBK57hW/rank/out/worker-resources.json).

Con el mismo ranking, el verificador geométrico volvió a construir los
dos índices F3. Los controles utilizaron intersecciones reales en
EPSG:25830, con un claim sintético por región y las 50 celdas de la
reserva diferenciadas por procedencia. Hubo 41 soportes y nueve
resultados no verificables. Se conservó el orden y se omitió el scoring.
Para el Top-10, el resumen de polígonos dio dos componentes conexas,
tres aislados, Top-1 agrupado y 2.797,35 m de dispersión máxima.
[Verificador](../.runtime/madrid-expansion-final.QfBK57hW/osm-verifier-final.json) ·
[Sesión](../.runtime/madrid-expansion-final.QfBK57hW/session-final/verification.json).

La auditoría Mapillary empleó 7.206 metadatos únicos y las 18
miniaturas ya disponibles. Se conservó el criterio geométrico, de
rumbo, dimensión y deduplicación. El Top-10 real ofreció cuatro
asignaciones por metadatos y cero vistas de esas celdas en la caché.
Los seis controles con celdas reales dieron de dos a cinco opciones
por metadatos. La cobertura potencial de 1.154 celdas y el recuento
10/6/2 de la muestra siguen siendo descriptivos. No hubo descargas
nuevas ni cambio del mínimo B_adaptive.
[Paneles](../.runtime/madrid-expansion-final.QfBK57hW/panel-final/panel-audit.json).

Chromium pintó ambas ortofotos HD y la base vectorial con PMTiles
locales. El Top-10 y los grupos procedían del mismo ranking. En el
primer control, el estado de cámara permitía capturar el fotograma de
transición antes de pintar Retiro. Se corrigió la actualización del
estado al mover la cámara y se verificaron las dos capturas finales.
FastAPI aislado persistió el ranking real con Qwen simulado. Tras
reabrir la sesión conservó área, identidad, orden y reserva. SSE
reprodujo una transición. La batería focalizada pasó 33 tests Python,
cuatro subtests y 11 pruebas de frontend.
[Navegador](../.runtime/madrid-expansion-final.QfBK57hW/browser-final/verification.json) ·
[Configuración](../.runtime/madrid-expansion-final.QfBK57hW/activation-profile/profile.json).

## 2026-11-29 — Recuperación visual, F5.3 restringido y calibración

La sesión ordinaria completó su tramo visual con una operación sucesora
de gate y un worker de dos claims. Los tramos admitidos sumaron 1.082,20 s
con fotografía persistida. Se registraron un `supported`, un
`unverifiable`, fallback OSM exacto, 50 IDs finales y una sola vista
puntuada. Chromium y SSE reprodujeron el ranking persistido.
[Recibos](../.runtime/mvp-general-development/expanded-interactive/fase-04-reanudacion-visual-20261129/baseline-completed.json).

El ensayo F5.3 aislado sobre E0 archivado ejecutó una generación CPU
con restricciones de tokens por esquema compacto. Terminó por EOS con
161 tokens, validez automática y revisión de hechos conservadora.
La reutilización de características visuales pasó una comparación
sintética de logits en BF16 y redujo 58,22 s en dos claims reales
con las salidas nativas idénticas. El estudio de cobertura local encontró
32 y 20 celdas con una opción de metadatos en dos reservas reales.
[F5.3](../.runtime/mvp-general-development/expanded-interactive/fase-04-f53-restringido-20261129/validated-result.json) ·
[Reutilización del encoder](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/real-feature-reuse-verified-mount/comparison.json) ·
[Cobertura](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/coverage.json).

Una única Q1 DQ-Pilot CPU BF16 con seis vistas verificó la entrada de
1.680 tokens visuales. El preflight permitió la ejecución y MemoryGuard
detuvo la generación antes del primer token por presión local del
cgroup. Se verificó el cierre completo con el expediente H26 intacto.
[Q1 experimental](../.runtime/mvp-general-development/fase-04-q1-seis-20261129/validated-result.json).

## 2026-11-29 — Reproducción offline de la consolidación OSM, VLM y DialogueVPR

La ruta OSM reprodujo cuatro soportes sobre la misma reserva Top-50
con la salida restringida válida y la salida histórica inválida. En
la primera reproducción unió dos procedencias del mismo literal en
una sola puntuación. En la segunda solo puntuó el hecho determinista.
El tiempo de geometría fue de 5,11–5,13 s. El control sin evidencias
conservó el fallback exacto. La fixture Qwen3-VL BF16 conservó logits
y tokens, reutilizó una codificación y volvió a calcularla al cambiar
los píxeles. La traza CPU de DialogueVPR registró el final normal y
la parada censurada, ambos offline. Sin modelos de producción, GT o
peticiones externas durante la reproducción. [Comprobaciones](../.runtime/mvp-general-development/expanded-interactive/fase-04-consolidacion-20261129/offline-verification.json).


## 2026-11-29 — Gate y claims en un worker

El expediente de Fase 4 usó una operación delegada, una foto de desarrollo
archivada y dos claims V4 ya revisados. Conservó Qwen3-VL-8B-Instruct,
los cuatro shards originales, CPU BF16/SDPA 8/1, los prompts y los
presupuestos de 48 tokens para gate y 24 por claim. StageLease, cgroup,
MemoryGuard, preflight vivo y postflight cubrieron el worker completo.
Cero reintentos, llamadas a Data&AI e inferencias durante la comprobación
posterior del procesador.

| Control | Resultado real |
|---|---|
| Admisión | `ACCEPT/USABLE_SCENE`. Salida nativa idéntica al archivo CPU. |
| Presencia y OCR «Salida» | `supported` y `unverifiable`. Ambos JSON nativos idénticos. |
| Residencia | Una carga y una codificación visual. Dos reutilizaciones. |
| Latencia | 645,17 s de operación supervisada. 604,11 s en el tramo del worker que comprende gate y claims. |
| Memoria | Pico RSS 17,94 GB, máximo muestreado de cgroup 1,40 GB y cero CUDA. |
| Postflight | Conforme. Proceso cerrado, cgroup retirado y liberación de StageLease verificada. |

La prueba real hizo tres preprocesamientos. El procesador entrega
`[[imagen]]` al preprocesador. El ajuste posterior incluyó ese formato
en la caché de una sola foto. Al pasar el mismo JPEG y los tres prompts
por el procesador local, se reprodujeron todos los tensores bit a bit
con una preparación y dos reutilizaciones, sin cargar los pesos ni
hacer otra generación.

El perfil evita una verificación de pesos, carga y ciclo de supervisión
por foto frente a dos workers separados. Conserva el gate y el prefill
textual de cada claim. Un lote de varias fotos podría amortizar más costes
si procesa las fotos secuencialmente y libera las referencias visuales
entre ellas. Aumentaría la duración del StageLease y el coste de una
parada. La comparación mide una sola foto y no estima el rendimiento
ni la memoria de un lote. El preset de 8080 mantiene sus opciones
vigentes y el camino experimental se activa con
`ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS=true`.

[Comparación real](../.runtime/mvp-general-development/fase-04-vlm-gate-claims-20261129/comparison.json) ·
[Equivalencia del preprocesador](../.runtime/mvp-general-development/fase-04-vlm-gate-claims-20261129/processor-only-equivalence.json) ·
[Calibración offline de Fase 5](PHASE5_GEOGRAPHIC_EVALUATION.md#calibración-offline-y-ejecutor-factorial).


### Comparación temporal con los dos workers archivados

Se comparó la misma foto, el mismo gate y los mismos dos claims CPU
BF16 sobre los recibos conformes. La ventana homogénea empieza en
la primera muestra archivada del preflight y termina en la última
muestra del postflight, con reloj monotónico del host. Se suman las
dos ventanas independientes y se deja fuera el intervalo entre ellas.

| Medida | Gate y claims independientes | Worker conjunto |
|---|---:|---:|
| Ventana supervisada | 696,79 s | 644,95 s |
| Antes de la primera traza y después de liberar referencias | 56,62 s | 28,33 s |
| Verificación de pesos | 16,86 s | 8,44 s |
| Carga de procesador y modelo | 0,97 s | 0,43 s |
| Generación del gate | 186,96 s | 245,07 s |
| Tramos de generación de claims | 426,93 s | 355,99 s |
| Pico RSS | 17,70 GB | 17,94 GB |
| Máximo muestreado en cgroup | 1,20 GB | 1,40 GB |

El conjunto redujo la ventana observada en **51,84 s (7,4 %)**.
Los intervalos externos al worker y la verificación de pesos explican
36,71 s de la reducción. El gate tardó más y los claims menos. El
postflight de las tres operaciones fue conforme, sin disparos ni
avisos de memoria. El ahorro es una comparación histórica emparejada
de una foto. La variación entre ventanas de la PGX impide generalizar
la magnitud a otras fotos o presupuestos.

Para la combinación validada de una foto, un gate y dos claims, el
worker conjunto es el candidato de optimización mejor respaldado.
El perfil ordinario de la PGX conserva temporalmente dos workers
por su evidencia de estabilidad en más casos y su menor pico. La
congelación requiere la integración continua tras B-11 y la decisión
sobre el presupuesto visual. Cero inferencias nuevas en esta
comparación.
[Tabla con hashes y trazas](../.runtime/mvp-general-development/fase-04-vlm-gate-claims-20261129/archived-timing-comparison.json).

## 2026-11-29 — Rendimiento de la PGX GB10

### Fase 4 · Hardware, carga y diagnóstico

La consulta pasiva local confirmó `aarch64`, NVIDIA GB10, driver
`580.173.02`, capacidad CUDA `12.1` y cgroups v2. La RAM visible para
Linux fue 127.534.336 KiB y había 95.182.544 KiB disponibles en la
muestra. El perfil GB10 de 128 GB usa LPDDR5x unificada de 273 GB/s,
CPU Arm de 20 núcleos y GPU Blackwell. El pico anunciado de 1 PFLOP
corresponde a FP4 con dispersión. El rendimiento BF16 del TFG se
establece por medición. PyTorch 2.11.0+cu130, Transformers 5.9.0,
safetensors 0.7.0 y BF16/SDPA están acreditados en expedientes ARM64.
El valor `N/A` de framebuffer en `nvidia-smi` es esperado en ese
sistema. [NVIDIA GB10](https://docs.nvidia.com/dgx/dgx-spark/hardware.html) ·
[Capacidad CUDA](https://developer.nvidia.com/cuda/gpus) ·
[Contabilidad UMA](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html).

| Causa investigada | Evidencia y consecuencia |
|---|---|
| Compatibilidad de software e aislamiento | Las campañas CUDA de Qwen textual, VLM y una pregunta H27 acreditan compatibilidad de sus binarios con la GB10. Las operaciones recientes son de otro alcance y tienen supervisión continua. También hubo un montaje OCI fallido antes del worker y una carrera de observación del cgroup al cierre, identificados por sus recibos. |
| Materialización y transferencias | El loader con mapa CUDA explícito construye el modelo en meta y usa vistas de safetensors abiertas en CPU. Materializar en destino implica copiar los bytes BF16. No se observó un segundo modelo CPU completo ni un segundo pase completo H2D. Las páginas del archivo, los destinos CUDA y los temporales comparten DRAM. La carga secuencial, CPU→CUDA, el staging pinned y la omisión del warmup ya tienen antecedentes censurados. |
| Allocator CUDA | La reserva anticipada de Transformers añade una asignación. Omitirla en el VLM avanzó hasta 138/750 tensores en un intento y dejó otro censurado por PSI en carga. `expandable_segments` puede ayudar ante fragmentación demostrada. Faltan diferencias sostenidas entre asignado y reservado y un perfil por fase que justifiquen cambiar el allocator. `low_cpu_mem_usage` es legado en el runtime sellado 5.9.0. |
| Presión, reclaim y cgroups | `memory.current` es cargo local y `MemAvailable` expresa margen global recuperable. RSS cuenta mapeos y PSS reparte páginas compartidas. Los picos CUDA de PyTorch cubren su allocator. Se registran las cuatro perspectivas con `memory.stat`, `memory.events`, rollup de RSS/PSS, deltas PSI y reclaim. Sus valores tienen alcances distintos y los picos de RAM y CUDA carecen de suma física válida en UMA. |
| Prefill y KV | Q1 H26 completó visión con nueve fotos y paró en prefill textual con 3.236 tokens. Su KV BF16 de entrada se estimó en 177 MiB y la de F5.3 de 660 tokens en 93 MiB. Son estimaciones sin activaciones. Reducir la MLP y trocear el prefill ya se estudió. La sonda troceada sin padding no redujo RSS y el ensayo real de MLP no llegó al primer token. El backend concreto que elige SDPA depende de dispositivo, forma y máscara. |
| Procesamiento visual y cargas repetidas | Encoder y preprocesador de una misma foto son reutilizables con identidad comprobada. El lote visual archivado empleó el 85,9 % de su ventana en inferencia. Qwen y VLM CPU cargaron en menos de 1 s en la ruta ordinaria, con coste posterior en prefill y verificación. Quitar únicamente el loader CPU apenas cambia la pared. Verificar pesos y realizar dos ciclos de supervisión cuesta tiempo incluso cuando la carga es breve. |

[Carga Transformers](https://github.com/huggingface/transformers/blob/v5.9.0/src/transformers/modeling_utils.py) ·
[Safetensors](https://huggingface.co/docs/safetensors/en/metadata_parsing) ·
[Allocator y estadísticas de PyTorch](https://docs.pytorch.org/docs/stable/notes/cuda.html#memory-management) ·
[SDPA](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html) ·
[KV cache](https://huggingface.co/docs/transformers/main/kv_cache) ·
[Kernel cgroups v2](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory-interface-files) ·
[PSI](https://docs.kernel.org/accounting/psi.html) ·
[Cierre GB10 de Q1](DQ_Q1_GB10_TECHNICAL_CLOSURE.md) ·
[Prefill incremental](#b-11--prefill-incremental).

#### Materialización experimental con lectura acotada en Qwen3

Los expedientes aplicaban `RWF_DONTCACHE` a la pasada de SHA y
mapeaban los pesos al materializarlos. La intervención probada ahora
aplica la lectura posicional con ese modo al payload de safetensors
en bloques reutilizables de 1 MiB. En la fixture de Qwen3 sintético
BF16/SDPA sobre ext4, 25 tensores repartidos en tres shards sumaron
8.979.968 B. Ambos brazos partieron de cero páginas residentes en
sus archivos temporales. Después de tocar todos los pesos, el brazo
mmap dejó 2.195 páginas residentes y la lectura acotada dejó 12,
un descenso del 99,45 % en esa métrica. Pesos, logits y cuatro
tokens greedy coincidieron bit a bit. CUDA no se inicializó.
Las recomendaciones de descarte se limitaron a los archivos
temporales de la sonda, propiedad del proceso. [Sonda CPU](../scripts/probe_qwen3_safetensors_dropbehind.py) ·
[Recibo](../.runtime/mvp-general-development/fase-04-gb10-rendimiento-20261129/dropbehind-probe.json) ·
[Semántica Linux de RWF_DONTCACHE](https://www.kernel.org/pub/linux/docs/man-pages/book/man-pages-6.16.pdf).

Reproducción con PyTorch 2.11.0+cu130 y Transformers 5.9.0 en el
kernel local 6.17.0-1031-nvidia. El SHA-256 de la sonda es
`e8f06a0628a496f4381085ea55898444f06af5abbf1910d275bd0b81824fde3a`
y el del recibo es
`464c3e1eff3e2455642a7ca5694332515fcf76e53831ceb86eb8a829e270c10d`.

```bash
python scripts/probe_qwen3_safetensors_dropbehind.py --workspace .runtime
```

Se acredita un mecanismo para limitar las páginas nuevas retenidas
en la lectura del payload. Según el kernel, las páginas que ya se
encontraban en caché pueden permanecer. El siguiente gate técnico
es materializar en destino CUDA con un búfer fijo, verificar bytes,
mapeo y buffers propios de Qwen3, y medir el cargo y el reclaim
durante la carga real. La sonda mide residencia al final de cada
lectura, con copia CPU. Faltan pico durante la transferencia, coste
de H2D y prueba con el checkpoint completo. El lanzador ordinario
de texto sella Qwen CPU. Los lanzadores CUDA archivados o bien
ligan otro contrato de inferencia, o bien corresponden a otros
modelos y planes. No existe un paquete de esta intervención que
haya pasado el preflight específico con MemoryGuard, StageLease,
cgroup, DQ56, autorización delegada y postflight verificable. No
se ejecutó un worker CUDA ni se consumió la Q1 autorizable.

#### Dispositivos y secuencia

```mermaid
flowchart TD
  A["Descripción"] --> E["Qwen3-8B · CPU operativo"]
  E --> R["CrossText2Loc · CUDA FP32"]
  R --> D{"Diálogo activo y Q1 habilitada"}
  D -->|Ronda admitida| Q["DQ-Pilot · B-11"]
  Q --> W["Respuesta registrada y Qwen E1–E3"]
  W --> R
  D -->|Cierre u OFF| O["Qwen3-8B F5.3 y verificador OSM · CPU"]
  O --> V["Qwen3-VL-8B · CPU BF16"]
  V --> F["Ranking, persistencia, SSE y MapLibre"]
```

Los módulos opcionales se omiten según el brazo. El relevo mantiene
un worker bajo StageLease y exige acreditar la liberación antes de
cargar el siguiente modelo. Qwen E0, actualizaciones y F5.3 comparten
checkpoint, pero tienen prompts, KV y contratos diferentes. En la
ruta completa CT2L y DialogueVPR se intercalan. Retener Qwen entre
ambos ocuparía memoria unificada mientras ejecutan otro modelo.
Puede amortizar carga en un lote consecutivo con el mismo perfil y
KV por entrada, sujeto a su propio plan, aislamiento y equivalencia.
El worker conjunto VLM ya acreditó un gate, OCR condicionado y
claims de una foto con una carga. Conviene probar su sucesor
multivista de forma secuencial bajo una sola operación, con filtro
geométrico previo, identidad de recibos y caché acotada a la foto
vigente. Conserva el presupuesto de cinco tramos como calibración,
Top-50, neutralidad por falta de foto y `original_beta_0.1`.

### Fase 5 · Comparación CPU/CUDA y reloj del recorrido

Las mediciones de cada columna están verificadas en su expediente.
La aceleración CPU/CUDA requiere el mismo prompt, entrada, esquema
y trabajo. Los ensayos archivados de los dos dispositivos no
proporcionan ese emparejamiento para los tres modelos generativos.

| Componente | Tiempo CPU | Tiempo CUDA | Aceleración CPU/CUDA | Memoria observada | Equivalencia y estado |
|---|---:|---:|---|---|---|
| Qwen3-8B inicial | 118,17 s supervisados. Carga 0,34 s y generación 63,15 s con 45,90 s de TTFT, 48 tokens y 2,73 tok/s decode | F5.2b cargó en 82,04–89,28 s. Media de generación 1,266–1,270 s, lote de 18 | Pendiente | CUDA histórico 16,43 GB asignados en el pico | CPU operativo. CUDA experimental con otros textos y prompts. [F5.2b](QWEN.md#91-f52b-transformación) |
| CrossText2Loc | Sin par FP32 en la galería conjunta | 35,03 s supervisados. Carga 4,819 s, codificación 0,298 s y cosenos de 1.671 candidatos en 0,003 s | Pendiente | 524 MB CUDA asignados y hasta 1,12 GB en `memory.current` | CUDA FP32 operativo con la torre textual directa. [Recorrido parcial](TFG_COMPLETION_ROADMAP.md#fase-oficial-4--línea-base-observada-y-presupuesto-visual-provisional) |
| DialogueVPR Q1 | Cuatro fotos históricas. Carga 3,40 s, generación 502,86 s, TTFT 150,80 s, 438 tokens. Panel operativo de nueve censurado | H27 histórico. Carga 93,82 s y generación 42,46 s. Intentos secuenciales recientes censurados | Pendiente | Histórico CPU 17,44 GiB RSS y 2,59 GiB cgroup. H27 CUDA 17,49 GB asignados | B-11. Paneles y supervisión distintos, utilidad discriminativa sin acreditar. [CPU](DQ_CPU_RESIDENT.md#resultado-del-único-intento-autorizado) · [H27](#2026-11-23--validación-mínima-en-gb10-sin-lanzamiento-nuevo) |
| Qwen3-8B F5.3 | 277,39 s de etapa histórica con OSM. JSON Schema actual 204,02 s de generación, TTFT 154,94 s y decode 49,07 s para 161 tokens con EOS | Extracción histórica 15,88 s de media con formato anterior, 87,42 s de carga y 1/10 válidas en la primera campaña | Pendiente | Histórico CPU 15,11 GB RSS, PSS muestreado 8,05 GB y cgroup hasta 1,13 GB. CUDA histórico 16,54 GB asignados | CPU restringido operativo. CUDA actual sin calificar. [Extracción histórica](QWEN.md#93-f53) · [JSON Schema](TFG_COMPLETION_ROADMAP.md#fase-oficial-4--vocabulario-f53-y-fuentes-independientes) |
| Geometría OSM | 0,001 s en fallback y 5,11–5,13 s con claim admitido | — | — | Sin pico aislado | CPU operativo, con sensibilidad a claims y geometrías. [Medidas](PHASE5_GEOGRAPHIC_EVALUATION.md#presupuesto-temporal-por-variante) |
| Qwen3-VL-8B | Gate y dos claims en la comparación emparejada CPU, 696,79 s separados y 644,95 s conjuntos supervisados. Cargas 0,97 y 0,43 s, respectivamente | H11, carga 97,88 s y lote de 432 llamadas en 595,27 s. OCR y par actuales censurados | Pendiente | Worker conjunto CPU 17,94 GB RSS y 1,40 GB cgroup. H11 CUDA 18,08 GB asignados y 18,51 GB RSS | CPU operativo. CUDA experimental. Equivalencia de V4, gate, OCR, admisión y ranking CPU/CUDA pendiente. [VLM CUDA](PHASE_VLM_INTEGRATION_STAGE1_RESULTS.md#h11-con-pipeline-real) · [Par CPU](#comparación-temporal-con-los-dos-workers-archivados) |

En el par visual CPU, el conjunto ahorró **51,84 s (7,44 %, 1,080×)**
de reloj supervisado por una foto. En otro par, reutilizar el encoder
ahorró **58,23 s (17,85 %, 1,217×)** de inferencia de dos claims.
Ambas cifras tienen referencias distintas y no se suman. Los 532,75 s
del filtro geométrico son un ahorro potencial por replay de una reserva,
con la misma evidencia admitida. [Recibo de encoder](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/real-feature-reuse-verified-mount/comparison.json) ·
[Replay del filtro](../.runtime/mvp-general-development/fase-04-retiro-3d-20261129/geometry-replay.json).

| Tramo de 8080 | Reloj disponible |
|---|---|
| Interpretación inicial y recuperación | 118,17 s + 35,03 s |
| Adquisición Mapillary | 10,04 s y diez descargas, medidos en la consulta original |
| Q1/E1/recuperación E1, Q2/E2/recuperación E2, Q3/E3/recuperación E3 | Pendientes en el perfil de 1.671 candidatos con diálogo. Tiempo de espera de la respuesta humana o simulada también pendiente |
| Extracción F5.3 y geometría | 277,39 s de etapa histórica. El fallback geométrico tomó 0,001 s. El ensayo posterior restringido y la geometría con claims son observaciones separadas |
| Gate visual | 258,47 s de ventana supervisada en la reanudación |
| OCR | 206,79 s de generación para el literal condicionado «Salida» en otra fixture CPU. La consulta de 8080 carecía de un OCR equivalente |
| Claims | 342,68 s de ventana del worker. Veredictos de 162,15 y 164,05 s dentro de ella |
| Reranking, persistencia y visualización | Incluidos en la pared, sin desglose en la sesión histórica. El sucesor visual hasta persistencia y SSE tomó 651,51 s |

La línea base válida de 8080 acumuló **1.092,24 s (18 min 12 s)** con
la adquisición original y los tramos admitidos tras reanudación,
DialogueVPR desactivado. El reloj de calendario fue 2.337,92 s con
detención, pausa y gate previo. El parcial histórico fue **659,10 s
(10 min 59 s)** en API y 659,27 s en navegador. El VLM y la adquisición
representan aproximadamente el 61 % del acumulado válido, F5.3/OSM
el 25 %, Qwen inicial el 11 % y CT2L el 3 %.
[Recibo del recorrido](../.runtime/mvp-general-development/expanded-interactive/fase-04-reanudacion-visual-20261129/baseline-completed.json) ·
[OCR independiente](#reranking-cpu-independiente).

El adaptador ordinario registra ahora pared de F5.3, geometría y
scoring de OSM, selección fotográfica con indicador de reutilización,
filtro previo, gate o worker conjunto, veredictos restantes y
reranking. La pared de los workers incluye supervisión. El recibo de
fase desglosa carga, paso de prefill/primer token y generación cuando
existen marcadores. Una futura medición continua debe correlacionar
los tiempos monotónicos y los eventos SSE de admisión y persistencia
con el reloj del navegador. En una comparación CUDA, sincronizar
antes de leer fronteras de fase, registrar TTFT desde generación y
prefill por separado, y publicar RSS/PSS, CUDA asignada/reservada,
cgroup, PSI, reclaim y postflight. Comparar estructura, fidelidad,
gate, OCR condicionado, claims, scores y ranking de los mismos 50
IDs. El acuerdo funcional de un par deja pendiente la equivalencia
científica. **15 pruebas focalizadas** del refinamiento y adaptador
factorial pasaron sin modelos. La telemetría se verificó en fixtures.
La consulta de solo lectura en 8080 confirmó el catálogo de 1.671
candidatos. [Adaptador](../backend/atlas_api/dialogue_refinement.py).

#### Viabilidad de los objetivos

| Objetivo | Estado con la evidencia disponible |
|---|---|
| Qwen inicial y cada actualización, 5–15 s | Inferencia CUDA histórica de texto corto dentro del rango, con cargas frías por encima. Faltan los prompts actuales y el coste bajo guardas en CUDA. |
| CT2L, 1–5 s | Inferencia de 0,301 s validada. Carga más inferencia 5,120 s y pared 35,03 s. El objetivo de pared requiere amortizar carga y supervisión de manera acreditable. |
| DialogueVPR, 10–30 s por pregunta | H27 CUDA tomó 42,46 s de generación y el panel operativo sigue censurado. El rango no está acreditado. |
| F5.3, 5–20 s | CUDA histórico alcanzó 15,88 s de media con admisión insuficiente. El caso restringido útil tiene 161 tokens. Un cálculo ideal de decode que lea 16,38 GB por token a 273 GB/s da unos 17 tok/s, unos 10 s solo de decode. Prefill, restricciones JSON, carga y supervisión se añaden. |
| Geometría OSM, 1–5 s | Aproximado en CPU. El caso con claim admitido quedó en 5,11–5,13 s. |
| VLM, 30–90 s | El lote CUDA histórico acredita potencial de throughput. El perfil operativo CPU con gate, OCR/claims y varias vistas excede el objetivo. Falta una carga CUDA admisible y un lote comparable con esas etapas. |
| Flujo completo <10 min y 3–6 min. Media 2–4 min | Pendientes de medición. El escenario favorable de la PGX con etapas operativas y presupuesto por tramos proyecta 47,21 min para el brazo completo y 24,88 min de media, todavía sin preguntas ni espera humana. B-11 impide medir esos objetivos. |

La prioridad por impacto de pared es el VLM multivista, F5.3 y Qwen
textual. Qwen textual es la primera calificación CUDA por su entrada
sin visión. B-11 es el bloqueo funcional y exige prueba específica
de prefill con nueve fotos como mínimo, aun si Qwen completa carga
e inferencia. Los casos de H26 y H27 tienen paneles distintos. Se
mantienen DQ-Pilot original BF16/SDPA, pregunta histórica,
`B_adaptive`, `K_dialogue=10` y la abstención automática excluida.
[Presupuesto factorial actualizado](PHASE5_GEOGRAPHIC_EVALUATION.md#escenarios-gb10-con-presupuesto-visual-por-tramos).

## 2026-11-29 — Calificación supervisada de la carga acotada de Qwen3-8B

### Fase 4 · Configuración y ejecución

El plan `a249cc1be6ac774bc6bb7489417936550b39b0eeea349c36bd4241acab731d45`
ligó la operación `ae5dcf64-f2ff-41f5-813f-32184f3d98e0` a
Qwen/Qwen3-8B revisión `b968826d9c46dd6066d109eabc6255188de91218`,
una carga BF16 y cero forwards, generaciones y reintentos. Reutilizó
StageLease, el supervisor y MemoryGuard DQ56, el aislamiento local,
el ciclo de armado y un cgroup con `memory.max` de 32 GiB. La
operación se autorizó mediante el permiso delegado para este plan.
El preflight vivo pasó con PSI avg10 de 0,00 %, 97.380.765.696 B
disponibles como mínimo y cinco shards abiertos con read lease.
Se cotejaron 399 entradas de cabecera contra el índice dentro
del sandbox y, en una comprobación separada sin inicializar CUDA,
las 399 formas contra la arquitectura construida en meta.

El worker aplica el lector `preadv` con `RWF_DONTCACHE` también
al payload. La variante nueva construye parámetros en meta,
asigna el destino BF16 directamente y reutiliza un único búfer
pinned de 1 MiB. Mantiene los descriptores en solo lectura
con leases, verifica el manifiesto del checkpoint completo antes
de inicializar CUDA, coteja el orden y la cobertura del índice
y prevé lecturas de control en los extremos de los tensores.
El plan conserva SDPA, un mapa CUDA explícito y RoPE FP32.
Se evita el buffer anticipado del allocator de Transformers.
El recibo final de integridad en destino exige completar
las cinco transferencias y la comprobación de liberación.
[Plan sellado](../.runtime/mvp-general-development/fase-04-qwen3-cuda-acotada-20261129/plan.json) ·
[Fuentes exactas del lanzamiento](../.runtime/mvp-general-development/fase-04-qwen3-cuda-acotada-20261129/source-at-launch/) ·
[Lanzador](../scripts/run_qwen3_gb10_qualification.py).

### Fase 5 · Resultado censurado y liberación

| Comprobación | Resultado |
|---|---|
| Verificación del checkpoint original | SHA-256 de manifiesto conforme. La pasada de lectura registró 7,957 s |
| Compatibilidad | `cuda_ready` en GB10 SM 12.1 con BF16 nativo y PyTorch 2.11.0+cu130. No se ejercitó el forward SDPA |
| Último hito | `shard_start` del primero de cinco shards, sin marca `shard_done`. Los bytes transferidos antes de la parada quedan indeterminados |
| Parada | 13,496 s desde la primera muestra DQ56. `STOPPED_MEMORY / host_psi_high`. PSI global some/full avg10 de 0,36 % frente al umbral de 0,10 % |
| Presión y memoria | +15.236 páginas de reclaim directo global en el intervalo final, sin variaciones de swap ni OOM en ese intervalo. Cgroup máximo muestreado de 630.804.480 B. Última marca del worker con RSS 972.720 KiB y PSS 958.789 KiB. Sin pico completo de CUDA ni de materialización |
| Postflight | Proceso propio terminado con SIGTERM. El primer postflight retuvo StageLease con PSI avg10 de 1,20 %. La reconciliación posterior acreditó 0,00 %, cgroup retirado, CUDA sin procesos y lease liberado. Se conservó el terminal original |

Se observaron 27.251 µs de presión local acumulada al STOP,
con `memory.events` y reclaim directo local sin aumentos. El
pulso global no permite atribuir la presión a una copia o a otro
proceso. El efecto de la técnica sobre el pico real, la
residencia de páginas del checkpoint completo y la equivalencia
de salida quedan pendientes. No se inició la inferencia pareada.
Se añadió después una comprobación de correspondencia entre el
hash de autorización y el claim del lease en el código de
trabajo. El intento sigue ligado a sus fuentes archivadas.
[Monitor DQ56](../.runtime/mvp-general-development/fase-04-qwen3-cuda-acotada-20261129/dq56-control/monitor.jsonl) ·
[Traza del worker](../.runtime/mvp-general-development/fase-04-qwen3-cuda-acotada-20261129/execution/phases.jsonl) ·
[Terminal](../.runtime/mvp-general-development/fase-04-qwen3-cuda-acotada-20261129/inbox/terminals/ae5dcf64-f2ff-41f5-813f-32184f3d98e0.json) ·
[Recibo de liberación](../.runtime/stagelease/37aa10d1c98679d01520fe040b351164922a08fe7c53379d4d7390935688aa2d.release.json).

### Fase 4 · Dependencias de F5.3, VLM y B-11

La admisión de E0/E1–E3 y F5.3 restringido sigue en el perfil
CPU. En CUDA falta acreditar la carga antes del par con el
mismo prompt, vocabulario, límites de generación, JSON Schema
y validación literal. El coste de mantener el runtime depende
de poder acreditar liberación entre etapas. La política OSM
operativa conserva admisión conservadora y deduplicación.

El principio de lectura posicional es aplicable al formato
safetensors multimodal. El cargador ejecutado está sellado
para 399 parámetros de Qwen3 textual y dos buffers RoPE.
Qwen3-VL-8B usa otra arquitectura y un índice comprobado de
750 tensores. Requiere verificar su cobertura de claves,
incluidas visión y fusión, y dejar margen para procesamiento,
encoder y prefill visual bajo las mismas guardas. La prueba
de Qwen confirma BF16 nativo y verifica el manifiesto, con
la materialización aún censurada. El resultado carece de
evidencia de margen para justificar una nueva prueba visual.
Queda disponible el par archivado de una foto y los mismos
claims, incluido OCR condicionado, cuando llegue una
intervención con margen demostrado. La comparación conserva
`original_beta_0.1`, Top-50, filtro geométrico y reutilización.

El único resultado nuevo se limita a la carga textual. No
acredita margen para el encoder y prefill de DQ-Pilot, ni
equivalencia con el panel H26 de nueve vistas. B-11 permanece
abierto. Q1, Q2, Q3 y el recorrido continuo dependen de una
intervención nueva y admisible bajo DQ56. La ficha de CUDA
dedicada sigue como alternativa pendiente. La prueba de
Qwen no altera el presupuesto factorial, dado que no produjo
una latencia de carga completa ni inferencia comparable.

### Fase 5 · Cotejo acotado de referencias

El cotejo autorizado verificó siete observaciones de desarrollo
y la proyección nominal de sus cámaras al catálogo activo.
Los siete JPEG corresponden a las descripciones congeladas.
Cada punto cae en una celda de Centro. Las siete precisiones
son desconocidas y los rankings por observación pertenecen a
D004. Recall y GeoRecall tienen cero casos elegibles en el
catálogo ampliado. Se conservan los análisis descriptivos
OSM, VLM y de agrupamiento. Cero consultas a Data&AI para
el cotejo. [Identidades, asignaciones y elegibilidad](PHASE5_GEOGRAPHIC_EVALUATION.md#referencias-compatibles-para-calibración).

## 2026-11-29 — Validación acotada del observador simulado

**Fase oficial 5, desarrollo.** Los tests del adaptador cubren Q1–Q3 en la
sesión ordinaria con dobles de Qwen, CT2L y DQ-Pilot. Se interrumpió la prueba
después de guardar Q1 y antes de entregarla a la API. La reanudación entregó el
literal persistido y completó E1–E3. Una segunda variante idéntica en preguntas
y contexto sirvió tres respuestas desde la caché. Cambiar una aclaración o la
respuesta de un turno previo invalidó la reutilización. Se probaron el socket
Unix, el rechazo de campos extra, de una referencia fuera de partición, de
enunciados con coordenadas y de respuestas sin soporte. Se comprobó también
que el terminal inválido y el intento reservado sin resultado quedan sin
relanzamiento automático.

**Sonda Codex no interactiva.** Una invocación con CLI 0.172.0,
`gpt-6.2-sol`, login ChatGPT, una imagen sintética de 160 × 160 y dos
preguntas eligió el enunciado sobre la puerta verde y declaró la segunda
pregunta sin confirmar. Codex informó 13.072 tokens de entrada, cero en caché
y 22 de salida. Una segunda escena sintética (banco azul y orientación
desconocida) pasó por el socket Unix y guardó un único intento. La respuesta
literal y la indicación de incertidumbre se recuperaron después desde la
caché con la misma huella. La llamada tardó 3,60 s y registró 13.112 tokens
de entrada y 22 de salida. Huella del recibo sintético
`56256d88a071ba3809653bb9f3208c56d115b0d1f26ce125f2eed138e8f2d74f`.
La campaña definitiva queda pendiente. Cero llamadas a la API Data&AI. [Configuración, coste y limitaciones](FACTORIAL_SIMULATED_OBSERVER.md).

**Fase oficial 4, recursos.** Una lectura de la PGX compartida mostró
93.045 MiB disponibles, 16.383 MiB de swap ocupados, cero procesos de
cómputo GPU y promedios de PSI global en cero. No se cargaron modelos.
La lectura puntual no califica la materialización ni el prefill. B-11
sigue abierto y el runtime ampliado conserva la parada
`DIALOGUE_RESOURCES_UNQUALIFIED`.

## 2026-11-29 — Carga ATS y calificación supervisada en GB10

La GB10 respondió `INTEGRATED=1`, `UNIFIED_ADDRESSING=1`,
`PAGEABLE_MEMORY_ACCESS=1` y `PAGEABLE_MEMORY_ACCESS_USES_HOST_PAGE_TABLES=1`.
La intervención mapea los shards BF16 de solo lectura y expone sus direcciones
a PyTorch CUDA mediante DLPack. Conserva los pesos, la precisión y SDPA.
Las pruebas se ejecutaron secuencialmente, con operación y StageLease
propios, cgroup, preflight vivo, DQ56 y postflight. Cada plan admitió
un lanzamiento y cero reintentos. [Portabilidad DGX Spark](https://docs.nvidia.com/dgx/dgx-spark-porting-guide/latest/porting/cuda.html) ·
[Memoria paginable en CUDA](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/understanding-memory.html).

| Operación | Trabajo observado | Resultado |
|---|---|---|
| Fixture ATS | Tensor BF16 de 1.179.648 B, diferencial del allocator CUDA cero. Coincidieron proyección lineal y SDPA con una copia CUDA convencional | La aserción final exigía allocator cero dentro del proceso y no se emitió el recibo principal. El terminal quedó `FAILED`. DQ56 sí verificó cgroup retirado y liberación. |
| Qwen3-8B | SHA de los pesos verificado en 9,03 s. 399 tensores originales, 16.381.470.720 B, cero bytes CUDA de pesos. Tras verificación, mapeo y buffers en 0,308 s. Prefill sincronizado de 22 tokens en 3,576 s | `SUCCEEDED`. Pico del allocator CUDA 10.875.904 B y máximo muestreado del cgroup 1.551.462.400 B. Quedaban 8.519.680 B del allocator dentro del proceso después de desmontar. La liberación externa fue conforme. Es una calificación, con un forward y cero generaciones. |
| Qwen3-8B E0 emparejado | Mismo prompt `en_cartographic` de 472 tokens y parámetros de generación que la referencia CPU. 399 pesos, mapeo 0,269 s, TTFT 5,09 s y generación 10,16 s para los mismos 48 tokens | `SUCCEEDED`. Salida nativa idéntica byte a byte y cierre conforme. La CPU archivada midió TTFT 45,90 s y generación 63,15 s. El par acredita E0, con F5.3 y los turnos siguientes pendientes. |
| DQ-Pilot Q1 | 729 tensores BF16 originales, 9,724 s entre la verificación de pesos y el mapeo con buffers, 9 fotografías, prompt histórico, B_adaptive, Top-10, 3.236 tokens de entrada. Hooks de fin de encoder y prefill a 1,655 s y 3,435 s de sus respectivos inicios | `STOPPED_MEMORY` antes del primer token observado. El pulso global de PSI añadió 4.681/4.669 µs `some/full`. PSI y reclaim directos locales sin incremento en esa muestra. El cgroup alcanzó 1.964.474.368 B muestreados. El postflight inicial conservó el lease. Una reconciliación acreditó cgroup retirado, GPU libre y StageLease liberado. |
| Qwen3-VL-8B, gate emparejado | Misma foto, prompt, regla de esquema y límite de 48 tokens del gate archivado. 750 pesos originales mapeados con incremento cero de allocator, 1.070 tokens de entrada. Carga 0,630 s tras verificar pesos. Hooks encoder 0,796 s y prefill textual 2,074 s. TTFT 5,35 s y generación completa 6,75 s con 13 tokens | `SUCCEEDED`, `ACCEPT/USABLE_SCENE` igual que en la referencia CPU. 1,93 tokens/s incluido TTFT y 8,59 tokens/s de decode estimados como 13 menos el primer token, divididos por el tramo posterior al TTFT. Pico del allocator CUDA 346.327.040 B y máximo muestreado del cgroup 2.168.508.416 B. Postflight conforme. |

Los hooks registran el comienzo y retorno de los módulos. Las cifras del
encoder y del prefill obtenidas con hooks pueden incluir ejecución CUDA
asíncrona. El prefill textual aislado de Qwen3-8B y el final de generación
del gate se sincronizaron explícitamente. El máximo del allocator excluye
páginas de archivo y memoria ajena gestionada fuera de PyTorch.

El gate individual CPU archivado empleó 186,96 s de generación frente
a 6,75 s del par CUDA ATS de la misma foto. El resultado acredita la
decisión y el tiempo de esa tarea. El par E0 acredita que la reformulación inicial conserva los 48 tokens y
el texto nativo. Los claims, OCR, lotes multivista, F5.3 y un flujo completo
siguen pendientes de pares conformes. Esta medida no altera el presupuesto
base de 400 filas.

La parada Q1 conserva el expediente H26 en E0. Al faltar una pregunta
pública válida, la sesión no tuvo respuesta Codex ni E1–E3. Los pesos
mapeados y el avance hasta prefill cambian el diagnóstico de la GB10.
Un segundo intento con el mismo método no aportaría una intervención
nueva. La comparación de presupuestos por variante mantiene la
incertidumbre debida a adquisición, cobertura y memoria compartida.
[Fixture ATS](../.runtime/mvp-general-development/fase-04-gb10-ats-fixture-20261129/execution/phases.jsonl) ·
[Qwen3-8B](../.runtime/mvp-general-development/fase-04-qwen3-gb10-ats-20261129/execution/receipt.json) ·
[Par Qwen E0](../.runtime/mvp-general-development/fase-04-qwen3-e0-ats-20261129/execution/receipt.json) ·
[Q1: fases](../.runtime/mvp-general-development/fase-04-dq-q1-gb10-ats-20261129/execution/phase-resources.jsonl) ·
[Q1: liberación](../.runtime/stagelease/84ff83a7ba3493e6f7b678b0ffba76968339786c62cc90e0314caf9da44250cf.release.json) ·
[Gate CUDA](../.runtime/mvp-general-development/fase-04-qwen3-vl-ats-real-20261129/execution/receipt.json) ·
[Gate CPU archivado](#comparación-temporal-con-los-dos-workers-archivados).

## 2026-11-29 — Ventana de ejecución nocturna y admisión de la cohorte

Se comprobó con fixtures nuevas el corte tras una etapa persistida y su
reanudación sin relanzarla. Otro caso conservó el fallo técnico y el
recibo de liberación al vencer el corte con una etapa propia activa. La
comprobación entre filas cerró con cero filas iniciadas. Pasó también la
regresión de la API ordinaria para DialogueVPR OFF. Los 26 tests y las
sondas Codex previas conservan sus recibos.

El procedimiento de cohorte fija marco, semilla, separación, longitudes,
custodia, reservas y asignación del GT. Hay 50 plazas y quedan pendientes
50 expedientes reales. La cuenta interactiva de la PGX es la única
cuenta de usuario identificada en esta comprobación. El par de cuentas
definitivas del observador y el ejecutor sigue sin provisionar. Su prueba
de acceso y la cuota disponible quedan pendientes. Cero nuevos consumos
de Data&AI o Codex en esta intervención.
[Ventanas y cuentas](FACTORIAL_SIMULATED_OBSERVER.md) ·
[Selección y presupuesto](PHASE5_GEOGRAPHIC_EVALUATION.md#procedimiento-de-selección-y-recepción-de-la-cohorte-definitiva).


### Marco OSM y plazas de adquisición

El marco sellado con semilla `20261129` usa los XML activos y las bboxes
de las dos regiones. El filtro de vías y cruces peatonales y el orden por
hash producen 6.604 nodos en Centro y 3.376 en Retiro. La criba preliminar
de 100 m en EPSG:25830 deja 166 y 93 puntos, respectivamente. El resultado
contiene las 50 plazas sin asignación definitiva. La revisión de campo, la
independencia respecto a desarrollo, los permisos de imagen y la
verificación del punto real del observador siguen pendientes. Los nodos
son puntos de visita para adquirir evidencia y quedan fuera del recuperador.
[Preparador](../scripts/prepare_factorial_sampling_frame.py) ·
[Marco privado](../.runtime/mvp-general-development/fase-05-marco-factorial-20261129/marco-osm.json).

## 2026-11-29 — Pares F53 y visuales en GB10

Las ventanas supervisadas van desde la primera muestra del preflight vivo
hasta la última del postflight. La pared del puerto ordinario incluye
también autorización y preflight de preparación. Los modelos conservaron
checkpoints originales y BF16/SDPA. Cada operación CUDA tuvo un StageLease
y un cgroup propios, DQ56, preflight vivo, postflight y un lanzamiento autorizado.

| Comparación | CPU | CUDA | Alcance |
|---|---:|---:|---|
| Qwen3-8B E0, generación archivada | 63,15 s | 10,16 s | 6,22× y 83,9 % menos. Misma salida byte a byte. Ventana viva CUDA de 42,40 s. |
| Qwen3-VL-8B, generación del gate archivado | 186,96 s | 6,75 s | 27,70× y 96,4 % menos. Misma decisión y motivo. Ventana viva CUDA de 39,22 s. |
| F5.3 restringida, generación | 204,02 s | 22,92 s | Mismo prompt, esquema, 1.371 tokens de entrada, 161 de salida y EOS. Diagnóstico CUDA de una operación detenida. |
| F5.3 restringida, ventana supervisada | 230,28 s | 56,15 s | CPU conforme. CUDA STOPPED_MEMORY por indisponibilidad de telemetría al salir. |
| VLM conjunto, una foto y dos claims, ventana supervisada | 644,95 s | 46,49 s | 13,87× frente al conjunto. Frente a 696,79 s de los dos workers CPU, 14,99×. |
| VLM residente, cuatro vistas admisibles, ventana supervisada | — | 78,79 s | Cuatro gates y ocho claims, una verificación y una carga de pesos. Cinco tramos de reserva examinados mediante el filtro previo. |

**Qwen E1–E3 en el puerto ordinario.** Se usaron tres entradas CPU
archivadas de Flexible v2, v3 y v4. Las operaciones aisladas verificaron
la misma entrada sellada, autorización, fases persistidas, resultado
y liberación. E1 tardó 12,06 s de generación y 52,88 s de pared. E2 tardó
13,70 s y 54,01 s. E3 tardó 10,44 s y 50,78 s. E1 y E3 coincidieron
byte a byte. En E2 la fórmula inglesa cambió de «originate from» a «exit
from». Las dos salidas solicitaron reemplazar las mismas unidades y
quedaron sujetas a revisión. E3 se admitió por la política general.
Las entradas se reprodujeron de forma independiente. El diálogo
completo depende de B‑11. [Operaciones y recibos](../.runtime/mvp-general-development/fase-04-qwen-cuda-turnos-20261129).

**F5.3.** La salida CUDA pasó JSON Schema y el análisis del formato
compacto. Cambió el objeto de una relación de proximidad que quedó
sujeta a revisión. La reproducción offline aplicó la admisión ordinaria
a ambos resultados y obtuvo las mismas decisiones y el mismo claim
elegible. DQ56 registró *memory_telemetry_unavailable* (*FileNotFoundError*)
tras el fin de la generación y la liberación de referencias. Se
acreditaron cgroup retirado y StageLease liberado. El terminal sigue
detenido y la extracción operativa sigue en CPU. [Prueba CUDA](../.runtime/mvp-general-development/fase-04-f53-cuda-20261129) ·
[Admisión offline](../.runtime/mvp-general-development/fase-04-f53-cuda-20261129/admission-offline.json).

**Worker conjunto.** El primer lanzamiento terminó antes de cargar pesos
por una incompatibilidad en las variables de paralelismo. El lanzamiento
corregido se hizo con autorización expresa y conservó la foto, el gate,
el claim de presencia y la comprobación OCR «Salida». Coincidieron
ACCEPT/USABLE_SCENE, *supported* y *unverifiable*. Los dos JSON de
veredicto coincidieron byte a byte. El gate tomó 6,86 s y los claims
1,60 s y 1,80 s. Los pesos se verificaron en 8,09 s y el mapeo tomó
0,31 s. Se computaron el preprocesamiento y el encoder una vez y se
reutilizaron dos veces. El máximo muestreado del cgroup fue 2,16 GB,
el pico del allocator CUDA 366 MB y el RSS máximo 18,96 GB. Postflight
conforme. Se reprodujeron admisión, puntuaciones y orden en la
fixture Top-50 *original_beta_0.1*. El OCR de este par es un
veredicto condicionado al literal archivado. [Fallo inicial](../.runtime/mvp-general-development/fase-04-vlm-worker-conjunto-cuda-20261129) ·
[Par corregido](../.runtime/mvp-general-development/fase-04-vlm-worker-conjunto-cuda-corregido-20261129) ·
[Ranking](../.runtime/mvp-general-development/fase-04-vlm-worker-conjunto-cuda-corregido-20261129/ranking-offline.json).

**Multivista.** Se examinaron las cinco vistas archivadas por tramos de
la misma reserva de desarrollo. La vista del rango 30 quedó fuera por
124,65 m al centro de la celda bajo el filtro ordinario de 100 m.
Las cuatro restantes cubrieron Centro y Retiro. Una sola carga atendió
rangos 1, 19, 35 y 41. En cada foto se hizo una codificación y un
preprocesamiento con dos reutilizaciones de cada uno. Coincidieron
los cuatro gates, los ocho veredictos nativos y las puntuaciones y
el orden de los 50 candidatos, incluido el Top-10. Los claims de esta
reserva son de presencia. El OCR se comprobó en el par anterior. El
máximo muestreado del cgroup fue 2,22 GB, el pico CUDA asignado 366 MB
y reservado 453 MB. La verificación tomó 7,98 s y el mapeo 0,39 s.
Las vistas calientes consumieron entre 11,04 s y 11,24 s por vista
en el proceso. Postflight conforme, con cgroup retirado y StageLease
liberado. La adquisición reutilizó evidencia local. [Recibo multivista](../.runtime/mvp-general-development/fase-04-vlm-multivista-cuda-20261129/execution/receipt.json) ·
[Ranking ordinario reproducido](../.runtime/mvp-general-development/fase-04-vlm-multivista-cuda-20261129/ranking-offline.json).

**B‑11.** La última Q1 ATS cargó 729 tensores y nueve fotos. Después
del retorno de encoder y prefill y antes del primer token observado,
DQ56 registró 4.681 µs de PSI global *some* y 4.669 µs de *full*.
En esa muestra, los incrementos de PSI local, reclaim directo y
eventos de memoria del cgroup fueron cero. Había 93,90 GB disponibles
en el host y 17,18 GB de swap ocupado. El muestreo acredita presión
global y carece de atribución a una intervención en el worker.
La reconciliación retiró el cgroup y liberó StageLease. Se mantiene
B‑11 bloqueado en GB10 y la siguiente prueba usa un equipo autorizado
con GPU CUDA dedicada de 48 GiB, 32 GiB libres y 96 GiB de RAM
recomendados. [Telemetría de la última Q1](../.runtime/mvp-general-development/fase-04-dq-q1-gb10-ats-20261129/dq56-control/monitor.jsonl) ·
[Reconciliación](../.runtime/mvp-general-development/fase-04-dq-q1-gb10-ats-20261129/state/84ff83a7ba3493e6f7b678b0ffba76968339786c62cc90e0314caf9da44250cf/recovery-release.json).

**Cohorte y observador.** Las 50 plazas conservan sus estratos, semilla
y configuración. Se cotejaron 7.206 registros del inventario de cámaras
y el recibo de las 18 fotos de desarrollo decodificadas. El inventario
aporta orientación de cámara y carece de precisión acreditada de la
posición del observador. Quedan 0/50 expedientes admitidos. El host
mostró una cuenta interactiva y el archivo privado definitivo sigue
sin verificar. El observador valida ahora un recibo privado de cuota
y créditos en el preflight y antes de cada llamada nueva. La calificación
definitiva requiere la pareja de cuentas y el saldo de Codex. Cero
llamadas nuevas a Data&AI y Codex. [Estado de recepción](../.runtime/mvp-general-development/fase-05-marco-factorial-20261129/recepcion-expedientes.json) ·
[Proyección por variante](PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-factorial-con-los-pares-cuda-de-desarrollo).

## 2026-11-29 — Consulta ordinaria con los perfiles CUDA

La consulta empleó la descripción humana revisada de H33, del conjunto de
desarrollo. Permite ejercitar los módulos OSM y VLM con referencias
observables como plaza, edificios y reloj. Se envió una sola vez desde
Chromium a 8080 con DialogueVPR desactivado, CT2L CUDA FP32, F5.3 restringido
en CPU, OSM CPU, Qwen3-8B CUDA y VLM CUDA conjunto. El ensayo usó un máximo
provisional de cuatro vistas. La solicitud devolvió HTTP 202.
SSE devolvió las transiciones de entrada en Qwen y de parada, con IDs
duraderos 2 y 3. El navegador recuperó el estado detenido tras restaurar
CPU, con cero envíos nuevos. El aviso de supervisión de memoria se
ajustó en el código fuente y se compiló como artefacto local. Su
activación en el frontend servido queda pendiente de autorización.
[Resumen de la consulta](../.runtime/mvp-general-development/fase-04-pipeline-cuda-ordinario-20261129/summary.json).

| Reloj observado | Tiempo |
|---|---:|
| POST en Chromium hasta detectar el terminal persistido | 58,50 s |
| Verificación del checkpoint Qwen | 9,05 s |
| Carga de Qwen, según el recibo del worker | 0,29 s |
| Generación Qwen CUDA, 134 tokens y EOS | 18,74 s |
| Cierre de referencias del worker tras generar | 0,54 s |

El reloj de 58,50 s incluye preparación, supervisión, persistencia y
liberación observadas conjuntamente. El postflight acredita cgroup retirado,
proceso terminado con código 0 y StageLease liberado. CT2L, F5.3, OSM,
adquisición fotográfica, VLM y presentación del ranking final quedaron
sin alcanzar. El terminal permanece `STOPPED_MEMORY`. Se conservaron
los ficheros de ejecución subyacentes y se hicieron cero reintentos.

### Diagnóstico del cierre de F5.3 CUDA

El par archivado conserva generación CPU de **204,02 s**, CUDA de
**22,92 s** y **8,90×**. El JSON fue válido. Cambió un referente y la
revisión conservó la evidencia admitida. La ventana CUDA supervisada
duró **56,15 s** y cerró en `STOPPED_MEMORY` con liberación acreditada.
La última muestra completa tuvo cgroup y guardas estables. Poco después
se registró la liberación de referencias del worker. La muestra siguiente
falló con `FileNotFoundError`. El postflight observó código 0, cgroup
retirado y ausencia de OOM o procesos CUDA. El log del fallo registró
el tipo de excepción y carece del nombre del archivo. La secuencia
respalda la carrera entre la salida de systemd y la lectura del cgroup
como explicación más probable. La consulta ordinaria de Qwen textual
presentó el mismo patrón. El resultado de reconciliación de ambos
expedientes acredita la liberación.
[Telemetría archivada de F5.3](../.runtime/mvp-general-development/fase-04-f53-cuda-20261129/dq56-control/monitor.jsonl).

La corrección vuelve a consultar la misma unidad solo cuando falta un
archivo del cgroup propio y el grupo ya no existe. Exige cierre limpio
y una nueva muestra global conforme junto con el historial previo de
MemoryGuard. La pérdida de una sonda del host, el grupo todavía vivo o
un terminal no conforme conservan la parada. Se validó offline. Una
calificación futura de F5.3 CUDA requiere autorización delegada válida
y las mismas entradas archivadas. El perfil ordinario sigue en CPU
restringido. [Monitor de cierre](../scripts/dq56_host_close.py).

### Contrato de admisión del VLM CUDA

El supervisor aceptó offline los recibos existentes de una vista aislada
y cuatro vistas de un lote. Comprobó gate, identidad de foto y claims,
veredictos, BF16/SDPA y reutilización del encoder y del preprocesador.
Las mediciones originales se mantienen en **644,95 s** para CPU conjunto,
**696,79 s** para CPU separado, **46,49 s** para CUDA conjunto y **78,79 s**
para las cuatro vistas CUDA. La mejora frente al conjunto CPU fue **13,87×**
y la reducción fue **92,8 %**. Los ensayos archivados conservaron gate,
presencia, OCR, admisión, puntuaciones, Top-50 y Top-10, con postflight
conforme. La consulta ordinaria quedó detenida antes de ejecutar el
perfil visual.

## 2026-11-30 — Corrección de cierre DQ56 y calificación CUDA ordinaria

El frontend de 8080 sirve la compilación corregida, con el módulo de sesión
de carga diferida y los demás activos verificados por SHA-256. Se guardó
una copia del frontend anterior. Chromium recuperó el `STOPPED_MEMORY`
histórico y mostró «La supervisión de memoria detuvo el procesamiento.»
en la primera carga y después de recargar. La consulta del terminal
persistido coincidió antes y después. SSE reanudó desde el ID 2 y devolvió
el ID 3. Se comprobó también en una sesión completada archivada que
el título y las diez filas del ranking se conservan tras recargar y que
el orden coincide con la API. Ambos chequeos hicieron cero POST.
[Despliegue](../.runtime/mvp-general-development/fase-04-calificacion-cuda-20261130/frontend-deployment.json) ·
[Aviso y SSE](../.runtime/mvp-general-development/fase-04-calificacion-cuda-20261130/browser-restored-stopped.json) ·
[Ranking archivado](../.runtime/mvp-general-development/fase-04-calificacion-cuda-20261130/browser-readonly-results.json).

### F5.3 CUDA con el paquete archivado

La prueba delegada de una sola ejecución fijó el checkpoint original
Qwen3-8B, CUDA ATS, BF16, SDPA, el decodificador restringido, el esquema y
el vocabulario del par archivado. El plan selló el código del monitor de
cierre, la entrada y los recibos de referencia. Completó la verificación
del checkpoint en 9,184 s, el mapeo de pesos y el prefill hasta el primer
token en 4,909 s. Después de 15,607 s desde ese token, la guarda detuvo
la generación por `host_psi_stall_repeated`. Las dos últimas muestras
registraron 239 y 592 µs de PSI global, con incrementos locales de PSI,
reclaim directo y eventos de cgroup iguales a cero. Las 36 muestras
conservaron la telemetría. Desde la primera muestra del monitor hasta
la última del postflight pasaron 44,477 s, con la generación interrumpida.

El postflight vinculó la misma unidad y el mismo cgroup al terminal
`STOPPED_MEMORY`. Registró código 15 al terminar el proceso propio,
cero OOM y cero procesos CUDA, cgroup retirado y StageLease liberado.
Se verificaron las huellas del monitor, del terminal y del recibo de
liberación. La generación quedó sin EOS ni JSON final. Referentes,
admisión, puntuaciones OSM y ranking de este intento quedan sin
medición. Se mantienen como referencias archivadas 204,02 s de
generación CPU, 22,92 s de generación CUDA y 56,15 s de ventana
supervisada del ensayo CUDA anterior. La admisión offline del par
anterior conserva el referente que cambió sujeto a revisión y el
mismo claim elegible. Los dos terminales históricos conservan
`STOPPED_MEMORY`. F5.3 ordinario conserva CPU restringido.
[Intento y postflight](../.runtime/mvp-general-development/fase-04-calificacion-cuda-20261130/f53) ·
[Admisión histórica](../.runtime/mvp-general-development/fase-04-f53-cuda-20261129/admission-offline.json).

Las pruebas offline con MemoryGuard verificaron salida limpia, retirada
durante el muestreo de la unidad propia, pérdida de una sonda del host,
archivo local ausente con el grupo presente, proceso vivo, OOM, presión
con telemetría disponible y presión durante la retirada. Un fallo del
worker con telemetría disponible da `FAILED`. Ante una desaparición
simultánea del cgroup y una salida no acreditada como limpia, el monitor
mantiene la parada por falta de telemetría y el postflight conserva el
estado del proceso. La prueba en vivo acreditó la rama de presión y la
liberación posterior. La recuperación de una salida limpia durante la
retirada sigue acreditada offline. [Pruebas](../tests/test_dq56_host_close.py).

### Consulta H33 en 8080

Se envió una vez el mismo literal humano de desarrollo y la misma
activación de módulos que en el intento anterior. Se seleccionaron
Qwen3-8B CUDA ATS, CrossText2Loc CUDA FP32, F5.3 CPU restringido,
verificador OSM CPU y Qwen3-VL-8B CUDA conjunto. El perfil aplicó
DialogueVPR desactivado, máximo provisional de cuatro vistas, Top-50
de reserva, Top-10 de salida y el catálogo de 1.671 candidatos.
Se exigió terminal de worker satisfactorio para el refinamiento.

| Hito | Resultado observado |
|---|---|
| POST desde Chromium a detección del terminal | 8,385 s, HTTP 202 y `PREFLIGHT_FAILED` en Qwen |
| Verificación de activos, carga y generación de Qwen | El preflight rechazó el entorno antes del lanzamiento ML |
| Recuperación, adquisición fotográfica, F5.3, OSM y gate | Etapas sin alcanzar |
| OCR, claims y reranking | Etapas sin alcanzar |
| Persistencia y SSE | Terminal recuperado tras restaurar CPU, replay SSE con IDs 1, 2 y 3 |
| Supervisión y liberación del worker | Sin claim de StageLease, unidad propia, autorización de lanzamiento ni recursos del worker que reconciliar |
| Ranking, celdas y tiempo percibido hasta resultados | Sin ranking para H33 en este intento |

Los artefactos conservan el plan sellado y «Preflight no conforme». Ese
recibo carece del criterio concreto. Quedó preparado localmente el registro
de criterios y muestras de rechazo para la futura admisión interactiva,
con la decisión y los umbrales existentes. La modificación es posterior
al ensayo. Chromium recuperó el aviso «El entorno no superó las
comprobaciones previas.» en solo lectura. Se restauraron los perfiles
previos de 8080 y se cotejaron las sesiones persistidas. Cero reintentos.
[Resumen y huellas](../.runtime/mvp-general-development/fase-04-calificacion-cuda-20261130/summary.json) ·
[Terminal SSE](../.runtime/mvp-general-development/fase-04-calificacion-cuda-20261130/h33/replay.txt).

#### Validación offline del diagnóstico de preflight

La admisión interactiva registra el criterio, el valor observado, el
umbral, el motivo y su marca UTC. El recibo privado guarda las muestras
disponibles, memoria y PSI al rechazo, StageLease y estado observado del
cgroup. Se verificaron con dobles la presión y falta de memoria, una
sonda interrumpida, StageLease ocupado y el rechazo en la sonda viva
del puerto. El veredicto del supervisor se conserva. Cero workers ML y
cero consultas a H33 durante la validación.
[Pruebas](../tests/test_interactive_preflight_diagnostics.py).

### 2026-11-30 — H33 integral autorizado en 8080

El usuario aceptó la validación funcional de este recorrido con
DialogueVPR deshabilitado. Transcurrieron aproximadamente **9 min 48 s**
desde el POST hasta la disponibilidad del ranking en la API y la
comprobación del orden de las diez filas en Chromium.

Se desplegó el diagnóstico y la sonda aislada de entrada dio
`PASS_NO_INFERENCE`. Chromium envió un solo POST. La ruta completó
Qwen3-8B CUDA BF16/SDPA, CT2L CUDA FP32, F5.3 CPU restringido,
verificador OSM CPU y Qwen3-VL-8B CUDA conjunto BF16/SDPA. Activó
OSM y VLM con DialogueVPR deshabilitado. Se usaron el catálogo de
1.671 candidatos, una reserva de 50 y diez resultados de salida.
El VLM procesó cuatro vistas, con 16 veredictos físicos, y la
adquisición registró diez descargas de miniaturas. Las cuatro
etapas concluyeron con postflight conforme y liberación acreditada.
El terminal fue `completed/DIALOGUE_DISABLED`, con cero reintentos.

| Medida | Resultado |
|---|---:|
| POST a terminal persistido en servidor | 587,717 s |
| POST a detección del terminal desde el cliente de prueba | 587,908 s |
| POST a comprobación de la lista ordenada en Chromium | ≤588,48 s |
| Qwen E0 y admisión textual | 60,900 s |
| Recuperación CT2L E0 | 35,183 s |
| F5.3 restringido y OSM | 375,844 s |
| Adquisición y reranking VLM conjunto | 115,783 s |

El script inicial comprobó el título, las diez filas, el canvas y el
orden de la API. El límite superior procede de la salida del
contenedor de Chromium después de ese cotejo. La aserción posterior
leyó un atributo antiguo del mapa y quedó indeterminado el tiempo de
presentación inicial de las diez celdas. La reapertura de solo lectura
confirmó el orden, las diez celdas de MapLibre y el replay SSE de los
eventos 5 y 6, con cero POST adicionales. El script de medición se
corrigió localmente para usar `data-map-cell-count` y esperar a que
los datos del mapa y las filas estén disponibles. La comprobación
offline usó el ranking archivado y estados simulados del DOM.
El recibo de H33 conserva sus tiempos originales. Se restauró el perfil ordinario CPU
de 8080 con el diagnóstico desplegado y el resultado persistido.
[Tiempos y postflight](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/tiempos-h33.json) ·
[Reapertura de Chromium](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/browser-readonly.json) ·
[Script corregido](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/run-browser.mjs) ·
[Restauración de 8080](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/restauracion-perfiles.json).

### 2026-11-30 — Q1 GB10 con codificación visual secuencial

La sonda CPU usó PyTorch 2.11.0+cu130 y Transformers 5.9.0,
pesos sintéticos BF16/SDPA, las nueve cuadrículas y los 3.236 tokens
del tamaño de entrada de H26. Coincidieron los nueve embeddings
por posición, los embeddings fusionados, mRoPE, logits, KV y los
cuatro tokens generados. El máximo de filas que vio una llamada al
encoder bajó de 10.320 a 1.200. Se conservaron el orden y la
generación conjunta. [Sonda reproducible](../.runtime/mvp-general-development/fase-04-dq-q1-vision-secuencial-cierre-20261130/offline-vision-equivalence.py) ·
[Comparación](../.runtime/mvp-general-development/fase-04-dq-q1-vision-secuencial-cierre-20261130/offline-vision-equivalence.json).

En GB10, dos operaciones de desarrollo separadas conservaron el
checkpoint original, 729 tensores, BF16/SDPA, Top-10 y las nueve
fotos del panel H26. Ambas conservaron DQ56, cgroup, StageLease,
preflight, postflight y cero reintentos automáticos. En la primera,
el worker alcanzó el primer token y falló al registrar el cierre por
una incompatibilidad del objeto de parada con el recibo. Conservó
el terminal fallido y liberó los recursos. Se corrigió el registro,
con 22 pruebas del contrato conformes, antes de sellar la segunda.

El plan corregido acreditó una pregunta BF16/SDPA con
`question_block_closed`, TTFT **5,99 s**, **48,89 s** de generación
y **438 tokens**. La reserva del allocator pasó de 186.646.528 a
121.634.816 B al soltar bloques libres entre encoder y prefill. La
reducción observada corresponde a la reserva del proceso. Queda por
caracterizar el pico global y la variación entre turnos. Se verificaron
la huella de la pregunta, la retirada del cgroup y la liberación.
La calificación se limita a la Q1 de desarrollo. La ruta ampliada
ordinaria conserva su guarda de preguntas a la espera de la integración.
[Primer intento](../.runtime/mvp-general-development/fase-04-dq-q1-vision-secuencial-20261130/dq56-control/worker.log) ·
[Recibo conforme](../.runtime/mvp-general-development/fase-04-dq-q1-vision-secuencial-cierre-20261130/execution/receipt.json) ·
[Traza](../.runtime/mvp-general-development/fase-04-dq-q1-vision-secuencial-cierre-20261130/execution/phase-resources.jsonl).

### 2026-11-30 — DQ-Pilot secuencial en la ruta ordinaria

El perfil `gb10_ats_sequential` prepara la solicitud visual desde el ranking
exhaustivo de Centro y Retiro y conserva el orden del Top-10. Antes del
lanzamiento, el worker y el supervisor comprueban la huella del plan, el
checkpoint, el procesador, la solicitud y el panel con sus imágenes. Una
prueba offline preparó Q1–Q3 con material de fixture, ranking de 1.671 filas
e historial simulado. `--validate-only` confirmó los tres paquetes, la
relectura del plan persistido y cero cargas o generaciones. El procesador
midió 3.225, 3.245 y 3.265 tokens en esos paquetes. La equivalencia sintética
histórica de embeddings, posiciones, logits y KV queda documentada.
[Recibo de contratos](../.runtime/mvp-general-development/fase-04-dialoguevpr-ordinario-20261130/offline-contract-check.json) ·
[Ensayo de Q1 precedente](#2026-11-30--q1-gb10-con-codificación-visual-secuencial).

En una sola consulta funcional, nueva paráfrasis de la escena histórica H26,
se abrió el flujo ordinario con las opciones DialogueVPR, OSM y VLM. Se preparó
una respuesta simulada por pregunta, a partir de enunciados predeclarados de
la escena y sin acceso del respondedor a rankings o fotos candidatas. No se
usaron expedientes privados ni llamadas de Codex o de Data&AI. Los trabajadores
autorizados consumieron un solo lanzamiento cada uno con cero reintentos.

| Etapa | Tiempo observado | Resultado |
|---|---:|---|
| Qwen3-8B CUDA E0 | 55,52 s de etapa | 97 tokens. TTFT 3,90 s. Generación 14,14 s. Verificación de checkpoint 9,14 s y mapeo de pesos 0,29 s. |
| CrossText2Loc CUDA FP32 E0 | 34,86 s de etapa | 1.671 candidatos. Carga 4,74 s, codificación 0,31 s y cosenos 0,007 s. |
| Panel `B_adaptive` | 9,91 s de etapa | Diez vistas, ocho descargas Mapillary de 913.000 B en total y dos aciertos de caché. |
| Preparación y ejecución de Q1 | 75,14 s de etapa | Carga 9,20 s, encoder secuencial 1,30 s, prefill 4,10 s, TTFT 6,04 s, generación 22,43 s y 167 tokens. |
| Espera de autorización Q1 | 41,45 s | Incluye la reanudación del proceso externo de seguimiento de la misma sesión. |
| Petición a terminal | **216,96 s** | `INVALID_QUESTION` en E0. |

Q1 cerró con `question_block_closed`. El validador retuvo la salida privada
con el código `question:temporary`. El [cotejo semántico posterior](#2026-11-30--falso-positivo-en-la-pregunta-de-señalización)
identificó una señal fija como referente. Se preservan el rechazo original
y el historial SSE. El
postflight verificó la retirada del cgroup y la liberación de recursos,
incluida StageLease. En los muestreos de fase Q1 se observaron RSS 18.000.109.568 B,
PSS 17.819.984.896 B, pico CUDA asignado 781.655.552 B y reservado 1.080.033.280 B.
El máximo muestreado de `memory.current` fue 2.013.487.104 B y PSI global `avg10`
fue 0,00. Durante la supervisión se midieron deltas de reclaim directo, swap
y OOM iguales a cero. El cierre dentro del proceso tardó 0,14 s, con
asignaciones CUDA residuales que desaparecieron al terminar el worker.
El recibo conserva contadores y huellas por etapa.

En Chromium se reabrió el estado detenido usando la aplicación servida por
8080. Las lecturas de la sesión y la configuración se redirigieron desde el
navegador al socket aislado de cualificación. SSE reanudó los eventos 5–9 y
entregó `INVALID_QUESTION`. El backend compartido de 8080 mantuvo su perfil
operativo anterior durante el ensayo. No hubo respuesta simulada, E1–E3,
refinamiento ni Top-10 final de la consulta.

H33 produjo 10 filas visibles con OSM y VLM en unos 9 min 48 s. En esta
consulta, 216,96 s cubren trabajo parcial hasta el rechazo antes de E1. Los
literales, el panel y el trabajo realizado difieren. La comparación queda
como referencia descriptiva. El total de las ocho variantes mantiene la
proyección previa hasta medir una sesión integral con DialogueVPR.
[Recibo de cualificación](../.runtime/mvp-general-development/fase-04-dialoguevpr-ordinario-20261130/qualification-summary.json) ·
[Chromium y SSE](../.runtime/mvp-general-development/fase-04-dialoguevpr-ordinario-20261130/browser-stopped.json) ·
[Referencia H33](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/tiempos-h33.json).

## 2026-12-01 — Auditoría del cierre F5.3 CPU sin inferencia

La operación archivada de E3 conserva su terminal `STOPPED_MEMORY`.
El auditor cotejó plan, bytes, 404 tokens, EOS, salida Docker 0, JSON
nativo y liberación. La falta de `VmRSS` aparece después de persistir
el resultado. Docker acredita su salida 63,121 ms tras la muestra.
El cgroup presenta cero eventos OOM, reclaim y swap en la muestra
disponible. Los contadores del host siguen estables en postflight.

Se probó offline el cierre con pérdida de RSS y terminación confirmada,
incluida la transición con PID zombi y el watchdog del plan. Pérdida
activa, OOM, RSS excedido, swap y falta de cierre conservan el rechazo.
El anclaje por turno recuperó el span literal de Q2. La comprobación
completa rechazó por `negation_lost`. El diagnóstico OSM/VLM conserva los
50 candidatos con las mismas puntuaciones y cero inferencias de modelos.
E3 permanece sin Top-10 operativo de refinamiento. Pasaron 110 pruebas
dirigidas de Python, incluidos cierre CPU, trazabilidad textual, runtime
factorial, contexto compacto y agrupamiento.
[Auditoría y recibos](F53_E3_REFINEMENT_CLOSURE.md#auditoría-posterior-del-cierre-cpu-y-de-la-salida-archivada).

## 2026-12-01 — Continuación E3 F5.3 CPU con polaridad v4

El alcance `2503d2b4bee4` consumió un único lanzamiento sobre el
checkpoint existente. La fixture de la misma E3 pasó polaridad y
anclaje antes del preflight vivo. El worker produjo 423 tokens con
EOS en 351,926 s de generación. Docker registró salida 0 y el
postflight de memoria acreditó cgroup y StageLease liberados.

El JSON real omitió `n` y `a` y produjo una cita abreviada. La
reparación literal verificable dejó visible `negation_lost`. El
terminal operativo es `INVALID_F53_EVIDENCE`, con cero ejecuciones
de OSM o VLM. El GET, el SSE vivo y su replay reprodujeron el terminal.
Chromium de escritorio y móvil confirmó las diez celdas MapLibre y
el ranking E3 preservado. Pasaron 131 pruebas dirigidas de Python.
[Expediente y comprobaciones](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-operación-v4).

## 2026-12-01 — Regresión de polaridad v5 y paquete GB10 pendiente

La gramática real y el tokenizer original aceptaron el control de
147 tokens JSON más EOS. Bloquearon claves obligatorias omitidas,
listas vacías incompatibles con E3, JSON incompleto y el cierre de
la salida histórica de 423 tokens. La caché estática de 1.509
posiciones pasó los controles de máscara y posición en CPU con
CUDA oculta. Pasaron 196 pruebas dirigidas, incluidas correcciones
contradictorias y deduplicación del verificador vigente.

El auditor reprodujo los hashes del archivo de 423 tokens y sus
recibos. Conservó los spans literales de negación e incertidumbre
sin asignarles puntuación. La recuperación global quedó descartada.
El plan independiente `47aa5926d757` quedó reconstruido offline y
pendiente de autorización, con cero lanzamientos de modelo y cero
descargas. [Contrato y calificación candidata](F53_E3_REFINEMENT_CLOSURE.md#contrato-de-polaridad-v5-y-candidato-gb10-sobre-e3).


### 2026-11-30 — Falso positivo en la pregunta de señalización

Se revisaron la solicitud exacta, las diez vistas `I1`–`I10`, la salida
nativa privada y la decisión del host de la Q1 ordinaria. El prompt de
sistema pide un rasgo visible, discriminativo y aún sin responder. La
instrucción nativa solicita la siguiente pregunta lógica, seguida de las
imágenes y el historial. E0 contiene la descripción española y su versión
cartográfica inglesa, sin turnos previos. Describe el cruce, las fachadas,
el rótulo y los vehículos estacionados. Deja sin aclarar la señalización
vial. Se verificaron los hashes del prompt y los bytes del paquete.

> ¿Qué tipo de señales de tráfico se pueden ver en esta calle? ¿Son de peatones, de entrada, de salida o de otro tipo?

La extracción del bloque `<question>` entregó una principal y una
aclaración sobre el tipo de señal. La revisión visual encontró una señal
fija de entrada prohibida en `I1` y `I10` y una de paso de peatones en
`I9`. Se distinguen señales y marcas de paso en la calzada. El contraste
es visible entre vistas y añade una clase de detalle ausente del texto
E0. Queda por probar la respuesta desde la ubicación de desarrollo y el
efecto sobre la recuperación. Las opciones abiertas de la pregunta
permiten al testigo describir otra señal. El literal no publica los alias
internos. El razonamiento del modelo se conservó en el archivo privado.

El veto `TEMPORARY.search` aplicado por `split_interrogatives` encontró
`peatones` en «¿Son de peatones…?». En esa aclaración, «son» remite a las
señales de tráfico de la principal. La regla trató la mención del tipo de
señal como presencia de personas. El fallo es un falso positivo léxico.
La pregunta archivada ofrece evidencia suficiente para corregirlo sin
cambiar el prompt ni atribuir el rechazo a una limitación de generación.

La intervención acota el veto en Flexible a expresiones cuyo referente
es infraestructura fija. Reconoce una señal o un paso «de/para
peatones» y la aclaración «¿Es/Son de peatones…?» cuando la principal
habla explícitamente de señalización vial. El veto sigue evaluando el
resto del texto, incluida una segunda mención de peatones presentes.
Se conserva la decisión original del host y se registra la reproyección
como validación offline. La huella `flexible_contract` cambia en el plan
nuevo. El preflight estático conservó el mismo prompt, historial,
10 fotos, 3.452 tokens, orden, cuadrículas y configuración generativa.
No se cargaron modelos, no se generaron tokens y no se reemitió Q1.

Se reproyectaron cinco salidas archivadas. La pregunta de señalización
pasa con una sola respuesta conjunta. Tres salidas antes válidas
mantienen su literal y admisión. La Q3 histórica con referencia a una
imagen sigue rechazada. Las 14 pruebas dirigidas cubren además presencia
de peatones, vehículos, menciones temporales, repetición de pregunta,
alias, coordenadas decimales y afirmación de candidato correcto.
La revisión de contenido sigue dependiendo del contexto y el panel. La
cualificación E0–E3 del observador aislado queda pendiente de evidencia
admitida, comprobación de permisos y autorización de ejecución.
[Cotejo E0](../.runtime/mvp-general-development/fase-04-dq-pregunta-senalizacion-20261130/cotejo-e0.json) ·
[Reproyección histórica](../.runtime/mvp-general-development/fase-04-dq-pregunta-senalizacion-20261130/historico-sequential-signage-v1.json) ·
[Pruebas](../tests/test_dialogue_fixed_pedestrian_signs.py).

#### Liberación y posibilidad de continuación

El worker escribió `HOST_REJECTED` y salió con código 2 tras el
veto léxico. El supervisor acredita liberación por cgroup retirado,
proceso terminado, CUDA libre y postflight independiente. Para marcar
`policy_compliant=true` exige además veredicto `SUCCEEDED`, monitor
verificado, salida 0 y ausencia de STOP u OOM. Por eso el recibo
histórico conserva liberación auténtica y `policy_compliant=false`.
El terminal no tiene un resultado supervisado publicable.

La [auditoría de solo lectura](../scripts/audit_dq_q1_archive.py) liga el
snapshot, el plan, el panel, sus JPEG, el prompt, el rechazo y el
commit de la salida privada a sus hashes. Valida la procedencia y
reproyecta únicamente el literal con el validador corregido. La
continuación desde la Q1 archivada exigiría un contrato de recuperación
asistida aprobado por separado y una traza de estado derivado. La ruta
ordinaria requiere el terminal conforme. El nuevo piloto de desarrollo
utiliza otra descripción y su propio expediente.

### 2026-11-30 — Piloto funcional del perfil secuencial hasta E1

Se ejecutó una sola sesión autorizada en la NVIDIA GB10,
`56acf0b2-6b9e-45d9-bbae-6d2dca44f2cf`, con una descripción nueva
derivada de la observación humana de H33 de desarrollo. El preflight
general midió 86,24 GiB de memoria disponible como mínimo, PSI avg10
0,00 %, cero procesos CUDA y StageLease libre. Se conservaron Qwen
textual CUDA BF16, CT2L CUDA FP32 sobre 1.671 candidatos, DQ-Pilot
`gb10_ats_sequential` con checkpoint original, BF16/SDPA y
`B_adaptive`, F5.3 CPU y VLM CUDA conjunto. El plano de inferencia
siguió a cargo de DQ56, MemoryGuard y StageLease.

El primer preflight específico de Q1 se detuvo porque el proceso que
prepara el panel requería `CUDA_VISIBLE_DEVICES=""`. El terminal de
preparación y su snapshot se conservaron. Se corrigió el entorno del
servicio privado, se volvió a comprobar el host y se reanudó manualmente
la misma operación antes de su primer lanzamiento. Se reutilizaron E0,
su ranking y panel, con un solo POST de consulta. El perfil de los
workers supervisados conserva acceso a CUDA.
[Preflight](../.runtime/mvp-general-development/dq-int-20261130/preflight-session.json) ·
[Recuperación anterior al primer lanzamiento](../.runtime/mvp-general-development/dq-int-20261130/manual-prelaunch-recovery.json).

| Etapa | Pared (s) | Medición interna |
|---|---:|---|
| E0 Qwen | 55,77 | Carga 0,30 s, TTFT 5,08 s, generación 13,54 s y 80 tokens. |
| E0 CT2L | 34,88 | Carga 4,88 s, codificación 0,303 s y ranking 0,004 s. |
| Panel Q1 | 12,13 | Diez fotos, adquisición 11,91 s con diez descargas. |
| DQ-Pilot Q1 | 74,65 | Carga 9,46 s, visión 1,50 s, TTFT 6,46 s y generación 20,98 s para 148 tokens. Pared acumulada de la etapa, incluida la preparación inicial fallida. |
| E1 Qwen | 49,36 | Carga 0,29 s, TTFT 4,24 s, generación 7,44 s y 30 tokens. |
| E1 CT2L | 35,05 | Carga 4,48 s, codificación 0,259 s y ranking 0,003 s. |
| Panel Q2 | 2,92 | Diez fotos, adquisición 2,62 s, siete aciertos de caché y tres descargas. |
| DQ-Pilot Q2 | 73,51 | Carga 9,26 s, visión 1,39 s, TTFT 6,12 s y generación 23,74 s para 180 tokens. |

Q1 fue admitida con `policy_compliant=true`. La respuesta funcional
se redactó a partir del testimonio archivado y añadió los ornamentos de
piedra clara del edificio rojizo. E1 aceptó la actualización y produjo
el ranking exhaustivo. Q2 propuso «¿Qué tipo de edificio se encuentra
en el extremo opuesto de la plaza? ¿Es un edificio moderno, de ladrillo
rojizo, o de otro tipo?». Su aclaración coincide literalmente con Q1.
El veto compara cada interrogativa normalizada con todo el historial y
devolvió `question:redundant`. «El extremo opuesto» deja impreciso
el nuevo referente. Se conservó el rechazo, el exit 2 y la liberación
acreditada. Quedaron pendientes Q2 y su respuesta, E2, Q3, E3,
OSM, VLM y el ranking final.

En los cuatro workers Qwen/DQ-Pilot, el máximo muestreado de cgroup
fue 1,91 GiB. El pico muestreado de PSS en DQ-Pilot fue 16,59 GiB y
el pico asignado CUDA 741 MiB. CT2L alcanzó 500 MiB asignados CUDA
en ambas rondas. Son relojes y contadores de ámbitos distintos, con
pesos ATS en memoria del host. Los seis workers de modelo acreditaron
cgroup retirado y CUDA libre. Q2 terminó a los **499,49 s** desde el
POST, incluidas esperas por recuperación, autorización y respuesta.
Chromium abrió el terminal persistido a través de los activos de 8080 y
el socket de cualificación, reprodujo SSE IDs 5–21 y mostró el aviso en
363 ms. Cero POST adicionales en el navegador, cero reintentos
automáticos, cero llamadas al observador Codex y cero API Data&AI.
La prueba funcional queda parcial y B-11 sigue abierto.
[Recibo por etapa](../.runtime/mvp-general-development/dq-int-20261130/qualification-summary.json) ·
[Respuesta de Q1](../.runtime/mvp-general-development/dq-int-20261130/q1-answer-evidence.json) ·
[Chromium](../.runtime/mvp-general-development/dq-int-20261130/browser-stopped.json) ·
[64 pruebas de regresión](../.runtime/mvp-general-development/dq-int-20261130/pruebas-64.log) ·
[Cotejo de la Q1 histórica](../.runtime/mvp-general-development/dq-int-20261130/historical-q1-audit.json) ·
[Tres pruebas adicionales de redundancia y exclusión](../.runtime/mvp-general-development/dq-int-20261130/pruebas-redundancia-exclusion.log).

### 2026-11-30 — Historial iterativo de Q2 comprobado offline

La petición archivada entregó las dos interrogativas de Q1, su
respuesta, E1 y el panel actualizado. La instrucción de novedad y el
historial en una sola línea dejaban implícita la revisión de cada
aclaración. Q2 repitió literalmente las opciones de Q1. El nuevo
contexto presenta la pregunta principal, sus aclaraciones y la
respuesta literal por separado. Añade la instrucción de comprobar
cada interrogativa y elegir otro rasgo observable y aún desconocido.

Una preparación en frío de Q2 con las diez fotos archivadas comprobó
los hashes, el mismo orden de vistas y los tensores CPU con CUDA oculta.
Registró 3.558 tokens frente a 3.432 históricos. Q1 se proyectó con el
literal admitido y Q2 mantuvo `question:redundant` con ambos contextos.
La prueba dirigida rechazó la paráfrasis semántica mediante el contrato
de revisión existente. B-11 continúa abierto a la espera de la
prueba real con el nuevo prompt y del observador aislado.
[Reconstrucción y operación pendiente](DQ_ITERATIVE_CONTEXT_VALIDATION.md) ·
[Recibo de preparación offline](../.runtime/mvp-general-development/dq-history-offline-20261130/offline-q2-audit.json).

### 2026-11-30 — Sesión nueva con historial revisado detenida en Q1

La sesión autorizada reprodujo E0 y los 1.671 cosenos con un único
POST. La primera operación CT2L se vetó antes de arrancar por
variación de memoria disponible. Una reanudación manual desde
el E0 persistido ejecutó el único worker CT2L. DQ-Pilot codificó
las diez vistas y MemoryGuard lo detuvo en prefill antes del
primer token, con 9.905 µs de incremento PSI global y cero
incremento PSI local. Se comprobaron tres liberaciones, ausencia
de procesos CUDA y StageLease libre. Chromium presentó las diez
celdas de E0 y el terminal. La eficacia de Q2 y Q3 con el contexto
revisado sigue pendiente de validación real. [Expediente y métricas](DQ_ITERATIVE_CONTEXT_VALIDATION.md#resultado-de-la-operación-autorizada).

### 2026-11-30 — Comparación de prefill y admisión pasiva en GB10

Se cotejaron cuatro operaciones ordinarias con diez JPEG y la
generación de referencia con nueve fotos. Las tres operaciones
ordinarias que generaron tuvieron entre 84,38 y 86,87 GiB
disponibles en preflight frente a 88,73 GiB en la detención.
Al entrar en prefill, RSS/PSS y memoria CUDA después del encoder
estaban en rangos similares. El último veto fue un pulso PSI
global de 9.905 µs, con deltas nulos de PSI local, reclaim directo,
swap y eventos de memoria en el intervalo decisivo. Carece de
atribución por proceso. Los picos CUDA de las generaciones y
la última observación CUDA anterior a la detención corresponden
a fases distintas. [Comparación y alcance](DIALOGUEVPR_TECHNICAL_REPORT.md#21-transición-del-encoder-al-prefill-en-gb10).

Una observación pasiva de 30,28 s en la GB10 registró 11 muestras,
89,990–90,096 GiB disponibles, PSI global sin incremento, sin
reclaim directo ni swap y StageLease libre. La ventana no
inició inferencia. Para la siguiente sesión se propone observar
60 s inmediatamente antes del permiso de cada ronda visual,
además de la observación inicial y de los preflights vigentes.
Se verificaron los hashes de los snapshots E0 y CT2L y la
igualdad de las 1.671 filas. Las rutas ordinaria e histórica de
recuperación se cotejaron en memoria con el snapshot detenido,
sin escribirlo ni encolar trabajo.
[Plan posteriormente autorizado](DQ_ITERATIVE_CONTEXT_VALIDATION.md#plan-supervisado-aplicado).

Con CUDA oculta y el runtime existente pasaron 37 pruebas de
`test_factorial_runtime_adapter`, `test_private_photo_exclusion`,
`test_dq_iterative_context`, `test_interactive_preflight_diagnostics`
y `test_expanded_refinement`. Se verificaron caché del observador
ligada a la petición y al historial, respuestas guardadas,
corte y reanudación, exclusión fotográfica, conservación de
Top-50, interacción OSM/VLM, fallback y preflights simulados.
Las pruebas son de fixture y dejan pendientes equivalencia y
ahorro de inferencia entre variantes.

### 2026-11-30 — Sesión funcional vetada antes del lanzamiento de Q1

Una sesión GB10 en almacén nuevo completó E0, CT2L y el panel de
diez vistas con un POST y cero reintentos. Se reprodujeron el
literal, los tokens efectivos y los 1.671 candidatos con sus
scores. La primera ventana de 60 s pasó. La ventana previa a
Q1 tuvo 21 muestras y ΔPSI global `some` de 1 µs con
`full`, reclaim directo y swap en cero. El criterio de ventana
vetó el permiso. DQ-Pilot registró cero lanzamientos. La API
mostró la cancelación a los 217,42 s del POST. Chromium comprobó
el estado parcial, el Top-10 de E0, diez celdas y SSE 5–7.
Se verificó la liberación de los dos workers. Los tiempos de
prefill de esta sesión y del recorrido integral quedan pendientes.
[Resultado y comparativa](DQ_ITERATIVE_CONTEXT_VALIDATION.md#resultado-de-la-sesión-con-ventana-pasiva-de-60-segundos).

### 2026-11-30 — Pruebas offline de admisión y reutilización de E0

Se compararon cuatro preflights de preparación y sus monitores
de inferencia. Pasaron 21 escenarios sintéticos para la
propuesta de ventana con confirmación. Se verificaron los
artefactos E0 y CT2L, se reempaquetó Q1 para un UUID de prueba
y se comprobó el contrato del siguiente turno. Cero inferencias
nuevas. Dos paneles de desarrollo presentaron un cambio con
respecto al piloto de E1 pese a E0 y CT2L idénticos. El plan
supervisado espera autorización.
[Propuesta, pruebas y alcances](DQ_ITERATIVE_CONTEXT_VALIDATION.md#propuesta-de-admisión-previa-y-sesión-desde-e0-persistido).

## 2026-11-30 — F5.3 CUDA con caché KV estática acotada

El titular autorizó una única operación de desarrollo con el plan
`844081b76e8fd110e21939a91b89378666b6fbaf39b4ca71ab37a15a09e69675`.
Se mantuvieron Qwen3-8B original, BF16/SDPA, ATS, generación
restringida, EOS y el esquema. La única condición experimental
modificada fue una caché KV local de 2.139 posiciones sin compilación.
La preparación comprobó el contrato con tensores CPU sin cargar el
modelo. El caso usó 1.371 tokens de entrada y terminó con 161 de salida.

La generación supervisada tardó 25,074 s (TTFT 4,946 s), frente a
204,015 s CPU. Ambos JSON coinciden byte a byte y tras expandirlos.
El handoff archivado y la política de admisión ordinaria reprodujeron
offline las cinco decisiones de CPU, el mismo claim elegible y el mismo
fallback. La ventana del monitor abarcó 42,651 s. El asignador CUDA alcanzó
473.918.464 bytes y el cgroup 1,79 GiB. La ejecución cerró en
SUCCEEDED, con salida 0, sin OOM, sin procesos CUDA y con StageLease
y cgroup liberados. Hubo un lanzamiento y cero reintentos.
La alternativa dinámica de 22,92 s conserva su terminal detenido.
La mejora de 8,14× compara tiempos de generación del mismo caso.
El perfil ordinario sigue en CPU restringido.
[Plan y recibos](../.runtime/mvp-general-development/fase-04-f53-cache-estatica-20261130) ·
[Alcance y límites](TFG_TRABAJO_INDEPENDIENTE.md#f53-en-gb10).


## 2026-11-30 — Calificación acotada del puerto ordinario F5.3 CUDA

El titular autorizó una operación ordinaria sobre el expediente
archivado. Se usó el puerto de extracción del refinamiento OSM,
Qwen3-8B original, BF16/SDPA y 2.139 posiciones de caché con
compilación deshabilitada. El worker registró 1.371 tokens de
entrada, 161 de salida y EOS. La generación tomó **25,30 s** y
el reloj de la etapa, incluidos preflight, supervisor y OSM, tomó
**76,16 s**. Se mantuvieron el JSON, las cinco decisiones, las
50 puntuaciones y los órdenes Top-50 y Top-10. El cgroup se retiró
y StageLease quedó libre tras un lanzamiento sin reintentos. Se
conserva el caso original de 25,07 s como evidencia separada. La
equivalencia se refiere al expediente de desarrollo y los límites
sellados. [Sello y resultado ordinario](../.runtime/mvp-general-development/f53-ordinario-offline-20261130/qualification/qualification.json).

En el venv independiente se comprobó Torch 2.11.0 con CUDA 13.0,
arquitectura AArch64 y operación BF16 en GB10. El primer cierre
marcó memoria del asignador tras eliminar los tensores. La segunda
comprobación acotada atribuyó 8.519.680 bytes al workspace de cuBLAS
y registró cero bytes tras retirarlo. El monitor exterior registró
cero procesos CUDA al terminar cada sonda. Cero cargas de modelo
y cero inferencias en este venv. [Recibo de diagnóstico](../.runtime/mvp-general-development/python-dq56-f53-independiente-20261130/cuda-workspace-diagnostic.json).

### 2026-11-30 — F5.3 independiente y cotejo offline de Commons

El lanzamiento autorizado de F5.3 con Python propio terminó en
25,08 s de generación, con un terminal conforme, cgroup retirado,
StageLease liberado y cero reintentos. La salida se cotejó con el
entorno geoespacial tras detectar una incompatibilidad de NumPy en
el proceso padre. Coincidieron ambos JSON, las cinco decisiones,
las 50 puntuaciones y los rankings Top-50 y Top-10. El total
integrado queda pendiente de medición. La ampliación pública
registró 85 JPEG y 78 celdas con cobertura individual. El mismo
selector construyó y releyó un panel de control de diez fotos.
Cero de 144 grupos de cobertura alcanzaron nueve. Se mantienen los
requisitos de custodia y la autorización del piloto.
[Calificación, mediciones y auditoría](TFG_TRABAJO_INDEPENDIENTE.md#calificación-supervisada-de-f53-con-python-independiente).

## 2026-11-30 — Sesión ordinaria Mapillary detenida en Q1

Validación funcional autorizada en la PGX con una descripción nueva
del titular, un POST de inicio y cero reintentos de sesión o inferencia.
La configuración mantuvo 1.671 candidatos, Top-50, Top-10,
`B_adaptive` con mínimo nueve, DQ-Pilot BF16/SDPA en GB10 con
encoder secuencial y generación conjunta, Python independiente,
MemoryGuard, StageLease y DQ56. El arranque del API requirió usar la
ruta relativa del socket privado antes del POST. El preflight de
sesión pasó en 8,22 s.

| Etapa | Pared de la etapa | Resultado |
|---|---:|---|
| Qwen textual E0 | 55,10 s | Traducción aceptada tras revisión semántica. |
| CrossText2Loc E0 | 34,97 s | Ranking exhaustivo de 1.671 candidatos y reserva Top-50 persistidos. |
| Panel Mapillary | 15,92 s | Diez vistas admitidas, diez descargas, cero aciertos de caché. La adquisición tomó 15,68 s. |
| Q1 | 133,93 s | Generación de 73,39 s, 670 tokens y salida rechazada. |

El tiempo desde el POST hasta el terminal fue **347,60 s**, incluidos
239,92 s en estados de procesamiento y 106,19 s en espera de revisión
y autorización. El validador rechazó «se ve en la imagen» con
`question:internal_or_ambiguous_reference`. El literal de la
pregunta queda en el informe. La API conservó el Top-10 de E0 y
reprodujo SSE. Chromium mostró el mismo orden y diez celdas MapLibre.
Q1 quedó sin respuesta. E1–E3, Q2, Q3, F5.3, OSM, VLM y el ranking
final quedaron pendientes. El ensayo carece de métricas geográficas.

Los tres workers acreditaron cierre y retirada de sus cgroups. El
cotejo final registró cero procesos CUDA, StageLease libre, CT2L
en estado `exited` con PID 0 y el cierre del API privado. Se
conserva el expediente para reproducir el diagnóstico.
[Informe funcional](../.runtime/mvp-general-development/mapillary-ordinary-20261130/functional-report.json) ·
[Verificación en Chromium](../.runtime/mvp-general-development/mapillary-ordinary-20261130/browser-stopped.json).

## 2026-11-30 — Prompt del observador físico y continuación desde Q1

El literal rechazado fue «¿Qué tipo de edificio se ve en la imagen:
un edificio moderno de oficinas, una iglesia histórica, un bloque de
apartamentos residenciales o un centro comercial?». El recibo conserva
`question:internal_or_ambiguous_reference`. La comparación con una Q1
histórica admitida encontró el mismo mensaje de sistema, instrucción
inicial, semilla, orden conversacional y alternancia de rótulos e
imágenes I1–I10. Coincidieron la plantilla del procesador, el formato
`<think>` y `<question>`, greedy, penalización 1,05, límite de 1.024
tokens, EOS 151645/151643 y padding 151643. Cambiaron la descripción,
las fotos y sus rejillas. La Q1 admitida usó 3.341 tokens de entrada y
la rechazada 3.461. La comparación identifica una ambigüedad corregible
en la instrucción y deja indeterminada la causa exacta de la salida.

La instrucción inicial revisada dirige la pregunta al testigo del lugar.
El sistema explicita que el modelo usa las fotografías como evidencia
interna y que el testigo sólo observa el entorno físico. Se pide un
rasgo nuevo y discriminativo, todavía sin aclarar. El cambio conserva
las instrucciones Flexible, el contexto estructurado de Q2 y Q3,
la plantilla, los tokens especiales, el orden multimodal y el validador.
Las 80 regresiones dirigidas pasaron.

El importador existente proyectó un expediente ordinario nuevo desde
el E0 persistido. Cotejó la autorización y el terminal del expediente
de origen, el texto aceptado y los tokens efectivos, las 1.671
puntuaciones ordenadas, la reserva Top-50 y el Top-10. Las diez
miniaturas Mapillary copiadas conservaron sus hashes y su orden.
El procesador oficial en CPU midió **3.586 tokens de entrada** y
reprodujo las rejillas y la forma de los tensores visuales. El
importador vetó una huella de plan divergente. El almacén de custodia
sigue exigiendo su manifiesto de exclusión.

El nuevo plan tiene UUID propio, un lanzamiento por operación y cero
reintentos. La preparación terminó con cero sesiones creadas o encoladas,
cero inferencias y cero descargas. Los hashes de la sesión detenida y
de sus evidencias coincidieron antes y después. Falta la autorización
del titular, el preflight vivo y la ejecución del plan desde Q1.
[Plan pendiente](../.runtime/mvp-general-development/mapillary-q1-observer-20261130/authorization-q1.pending.json) ·
[Verificación offline](../.runtime/mvp-general-development/mapillary-q1-observer-20261130/offline-q1-verification.json).

## 2026-11-30 — Continuación Mapillary desde Q1 detenida por falta de novedad

El titular autorizó una continuación con el plan `4b7a924d7546`.
Se cotejaron los 33 archivos del plan, los 3.586 tokens de entrada
de Q1 y el orden y SHA-256 de los diez JPEG. El preflight de sesión
tomó 8,36 s. Se importaron el E0 aceptado, sus tokens efectivos,
las 1.671 puntuaciones y los cortes Top-50 y Top-10. El expediente
de origen conservó sus hashes. Hubo un lanzamiento DQ-Pilot, cero
reintentos, cero ejecuciones de E0 o CT2L y cero descargas.

DQ-Pilot en GB10, BF16/SDPA y encoder secuencial produjo estos
literales, con terminal nativo `SUCCEEDED` y decisión `ACCEPT`.

- ¿Qué tipo de estructura se encuentra en la planta baja de los edificios?
- ¿Es un portico con arcos o algo diferente?

Las dos interrogativas se refieren al entorno físico. La revisión
funcional detectó que E0 ya decía «En la planta baja de los edificios
hay soportales con arcos y varios establecimientos». Las interrogativas
repiten el mismo dato y dejan pendiente el criterio de novedad.
Se preservó la respuesta de la API anterior al cierre. El operador
cerró mediante `/cancel` y registró `Q1_NO_NOVELTY` en la revisión.
Quedaron pendientes la respuesta, E1–E3, Q2, Q3, F5.3, OSM, VLM
y el ranking final. El orden y las puntuaciones de E0 permanecieron
idénticos durante el recorrido.

La pared de la etapa Q1 sumó 123,34 s, con 73,57 s de generación,
682 tokens de salida y 1,38 s en el encoder visual. La pared entre
la importación y el cierre fue 255,01 s, incluidas las esperas
de supervisión y revisión. La API y SSE conservaron el Top-10 de E0.
Chromium mostró esos diez candidatos en el mismo orden y diez celdas
en MapLibre. El worker liberó su cgroup y StageLease. El cotejo final
registró cero procesos CUDA y el cierre del API privado.
[Informe funcional](../.runtime/mvp-general-development/mapillary-q1-observer-20261130/functional-report.json) ·
[Verificación en Chromium](../.runtime/mvp-general-development/mapillary-q1-observer-20261130/browser-stopped.json).

## 2026-11-30 — Novedad de las interrogativas desde Q1

`project_flexible_round` separa la principal y las aclaraciones. Comprueba
formato, límites, referencias internas, temporalidad y repetición mediante
secuencias de palabras normalizadas. La comparación incluye las principales
y aclaraciones previas y las interrogativas ya leídas del mismo turno.
En Q1 el historial de preguntas está vacío. El validador automático carece
de comparación con el literal inicial, el texto acumulado y las respuestas.
El prompt anterior sí contenía el literal de E0 y su descripción acumulada.
El terminal automático `SUCCEEDED` acreditó la forma. La revisión de la
información solicitada encontró que tanto la principal como la aclaración
ya se respondían en E0 con «soportales con arcos».

El prompt del observador físico v2 pide leer las dos descripciones y todo el
diálogo antes de redactar Q1, Q2 o Q3. Pide verificar el dato concreto de cada
interrogativa. Permite preguntar por una propiedad abierta de un elemento
conocido y usar diferencias visibles para elegir entre detalles pendientes.

La continuación supervisada aplica `confirm_flexible_review` después del
postflight de DQ-Pilot y antes de `awaiting_answer`. La revisión recibe E0,
la descripción acumulada, las preguntas, las aclaraciones y las respuestas
literales anteriores. El operador registra el dato solicitado, su novedad y
una justificación por interrogativa. El recibo queda ligado por hash al
contexto, la proyección y la generación. Un rechazo mantiene el terminal
nativo y el último ranking válido y detiene la sesión con `INVALID_QUESTION`.
Se mantienen el límite de tres rondas y nueve interrogativas, la finalización
por el usuario y el veto de reintentos. La novedad depende del juicio del
revisor en casos de paráfrasis, correferencia, inferencias y respuestas de
duda. El prefiltrado automático tiene alcance léxico. El expediente activa
la pausa de revisión para la continuación supervisada desde E0.

Pasaron 41 pruebas dirigidas de backend y 13 de frontend. Se cubrieron
redundancia explícita y parafraseada, historial y respuestas, ampliación de
un rasgo, elementos nuevos, aclaraciones, referencias indebidas y literales
históricos admitidos. Una reproducción offline con el terminal archivado pasó
por `awaiting_question_review` y terminó en `INVALID_QUESTION`, con `SUCCEEDED`
nativo, el ranking preservado y cero lanzamientos.

El procesador nativo en CPU midió **3.609 tokens efectivos** de entrada de Q1,
23 más que los 3.586 archivados. Reprodujo las diez rejillas y la forma
`[11680, 1176]` de los tensores visuales. Se cotejaron 33 archivos del plan y
215 históricos. Coincidieron E0 y su hash de tokens efectivos, las 1.671
puntuaciones ordenadas, la reserva Top-50, el Top-10 y los diez JPEG Mapillary
en orden I1–I10. Preparación con cero sesiones encoladas, cero lanzamientos y
cero descargas. El plan `81963908dca7` espera la autorización del titular
para la importación y un único lanzamiento supervisado de Q1, condicionado al
preflight vivo. [Plan pendiente](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/authorization-q1.pending.json) ·
[Verificación offline](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/offline-q1-verification.json).

## 2026-11-30 — Q1 de la continuación con novedad admitida

El titular autorizó el plan `81963908dca7`. El preflight cotejó sus 33
archivos, recompuso los 3.609 tokens efectivos con el procesador oficial
y comprobó los diez JPEG Mapillary en orden I1–I10. Se importaron E0,
su huella de tokens efectivos, las 1.671 puntuaciones de CrossText2Loc,
la reserva Top-50 y el Top-10. El cotejo posterior confirmó 215 archivos
históricos intactos. Se registraron cero repeticiones de E0 y CT2L y
cero descargas iniciales.

El resultado nativo en GB10, BF16 y SDPA con encoder visual secuencial
fue `SUCCEEDED`. La validación automática registró `ACCEPT`. El único
literal, sin aclaraciones, fue «¿Qué tipo de edificio destaca por su
diseño o material en esta zona?». La etapa duró 94,03 s de pared, con
52,32 s de generación, 466 tokens de salida y 1,35 s de encoder visual.
Hubo un lanzamiento y cero reintentos. El postflight acreditó cgroup
retirado, StageLease liberado y cero procesos CUDA.

La revisión semántica se registró por separado como `ACCEPTED`. E0
describe rasgos comunes de los edificios y deja abierta la identificación
de un tipo de edificio que destaque por su diseño o material. El panel
aporta contrastes de aspecto entre fachadas y portadas. La API publicó
el literal en `awaiting_answer` y conservó el Top-10 de E0. La respuesta
del titular es el siguiente insumo para E1.
[Informe de Q1](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/q1-functional-report.json) ·
[Estado de la API](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/q1-awaiting-answer-api.json).

## 2026-11-30 — E1 y preparación supervisada de Q2

El titular respondió a Q1. E1 conservó el contexto acumulado e incorporó el
edificio de fachada rojiza con adornos de piedra clara en las ventanas y
balcones y el contraste de ornamentación con los edificios contiguos.
Qwen textual y CrossText2Loc terminaron con `SUCCEEDED`, en 51,45 s y
34,91 s de pared, con cierre verificado. La auditoría registró 300 posiciones
efectivas de CLIP. CT2L puntuó los 1.671 candidatos del catálogo y conservó
la reserva de 50. Cinco candidatos del Top-10 de E0 siguieron en el Top-10
de E1. El cotejo preservó E0, Q1 y los 215 archivos históricos.

El API inicial se había iniciado sin la credencial Mapillary de la
configuración local. La selección de E1 quedó en `INCOMPLETE_PANEL` con
cuatro vistas de caché y cero descargas. Una recuperación manual de ese
panel cargó la configuración habitual, conservó el primer terminal y
completó nueve vistas Mapillary con dos aciertos de caché y siete descargas.
E0, Q1, E1 y CT2L conservaron sus terminales. El expediente mantuvo cero
reintentos automáticos.

Q2 contiene el literal de Q1, su respuesta y la descripción acumulada de E1.
El plan `d70f7e40a191` cuenta 3.465 tokens efectivos y pasó el preflight.
Se verificaron los 33 archivos y los nueve JPEG en el orden de la solicitud.
La operación queda pendiente de la autorización específica del titular
para un lanzamiento. [Informe de E1 y plan de Q2](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/e1-q2-preparation.json).

## 2026-11-30 — Q2 rechazada por formato y falta de novedad

El titular autorizó el plan `d70f7e40a191` para un lanzamiento. Se
cotejaron los 33 archivos sellados, los nueve JPEG Mapillary y los
3.465 tokens medidos de nuevo con el procesador oficial. El supervisor
aprobó el preflight vivo y DQ-Pilot generó 224 tokens en 28,74 s, con
1,29 s de encoder visual y 66,92 s de pared de la etapa. Hubo un
lanzamiento y cero reintentos.

El worker produjo un bloque con una interrogativa y cuatro opciones
declarativas después de su signo de cierre. El validador automático
registró `question:incomplete` y terminal nativo `HOST_REJECTED`.
El supervisor registró `STOPPED_MEMORY` porque MemoryGuard encontró un
`FileNotFoundError` al muestrear telemetría durante el cierre. El
postflight verificó el cierre del worker, la retirada del cgroup, la
liberación de StageLease y cero procesos CUDA. El proceso salió con
código 2 y su diagnóstico de cierre informa `oom_killed=false`.

Codex cotejó la salida privada con E0, Q1, la respuesta literal y E1.
La interrogativa volvió a pedir una descripción general de las fachadas
y los adornos. E0 ya daba el ladrillo rojizo y los balcones de hierro.
La respuesta de Q1 y E1 especificaban la piedra clara alrededor de
ventanas y balcones y el contraste de ornamentación con los edificios
contiguos. Las opciones tampoco pedían una propiedad adicional concreta.
La revisión se registró por separado como `REJECTED_INDEPENDENT`, pues
el bloqueo automático impidió llegar a la revisión dirigida del flujo.

La sesión quedó detenida antes de publicar Q2. El cotejo preservó E0,
Q1 y su respuesta, E1, los 1.671 resultados, la reserva Top-50, el Top-10
de E1 y las nueve fotos. Quedan pendientes E2 y las etapas siguientes.
[Informe de Q2](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/q2-functional-report.json) ·
[Revisión de novedad](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/q2-semantic-diagnostic.json).

## 2026-11-30 — Continuación concisa de Q2, regeneración y E2

El plan v3 `72561fffc498` redujo la entrada de Q2 de 3.465 a 3.124
tokens con los mismos nueve JPEG y orden, E0, Q1, su respuesta, E1
y 1.671 puntuaciones. El terminal nativo fue `SUCCEEDED` y la
decodificación produjo 124 tokens en 18,63 s. Codex rechazó el anclaje
de la pregunta a una calle más ancha y a la visibilidad de una entrada
desde ella. La pregunta cumplía el formato y solicitaba un dato nuevo.
El postflight y StageLease acreditaron el cierre conforme.

El titular autorizó una regeneración semántica. El plan v4
`e49a3699f587` añadió una instrucción sobre referentes identificables.
El resto del mensaje, el panel, la decodificación y el perfil fueron
iguales. Generó 72 tokens en 13,52 s. Codex admitió y la API y SSE
publicaron el literal «¿Cómo describirías la intersección de las calles
en esta zona?». El usuario respondió y autorizó la continuación.

Qwen E2 produjo una unidad que preserva la geometría descrita, la
ausencia de un cruce convencional y los accesos bajo arcos. Codex la
admitió literalmente como adición. La negación describe un nuevo dato
y deja activas las unidades anteriores. E2 ocupa 163 de 300 posiciones
CLIP y CrossText2Loc volvió a puntuar los 1.671 candidatos. Se corrigió
la copia privada de la caché restituyendo su archivo de bloqueo. Se
conservaron el primer terminal de selección y el ranking de E2. La
selección recuperada entregó nueve vistas Mapillary sin volver a
ejecutar Qwen ni CT2L.
[Comparación e inventario](DQ_CIERRE_FLEXIBLE.md) ·
[Resultado v3](../.runtime/mvp-general-development/mapillary-q2-concise-20261130/q2-functional-report.json) ·
[Resultado v4](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/q2-functional-report.json) ·
[Recuperación de la caché](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/q3-panel-recovery.json).

## 2026-11-30 — Primera generación de Q3 sobre E2 acreditado

El único lanzamiento de Q3 `42d1176acb38` usó 3.337 tokens de entrada
y generó 97 en 16,53 s. Terminó por cierre del bloque y pasó el
postflight. La revisión de Codex detectó repetición temática de Q1 y
una referencia ambigua a «la vista de la ciudad». La propia explicación
del modelo volvió a enumerar fachadas, plantas, balcones y soportales
descritos en E0. La API y SSE conservaron E2 y su Top-10 en
`INVALID_QUESTION`. El titular recibió la propuesta de una sola
regeneración semántica con el prompt v4 sobre ese mismo panel.
[Resultado](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/q3-functional-report.json).

## 2026-11-30 — Regeneración de Q3 y conservación de E2

El titular autorizó un lanzamiento v4 sobre E2. Con el plan
`3e12da89808f`, el procesador contó 3.372 tokens de entrada. Las
nueve fotos, su orden, los turnos, la descripción y la decodificación
coincidieron con la Q3 v3. El worker produjo 123 tokens en 18,93 s y
cerró el bloque. La interrogativa sufrió `question:redundant`, pues
repite literalmente Q1. El supervisor verificó el cierre, la
ausencia de procesos CUDA y la liberación de StageLease. El
postflight registra `policy_compliant=false` para la ejecución
rechazada y `stop_reason=null`.

La sesión conserva el terminal `INVALID_QUESTION` y dos rondas
respondidas. Chromium recuperó los diez candidatos de E2 en el mismo
orden y dibujó diez celdas en MapLibre. La verificación usó GET, SSE y
el socket privado, con cero POST. Quedan pendientes la tercera
pregunta y el refinamiento final.
[Resultado](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/q3-regeneration-functional-report.json) ·
[Chromium](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/browser-e2-retained.json) ·
[Ensayo de exclusión literal](DQ_CIERRE_FLEXIBLE.md#ensayo-de-exclusión-literal-de-q3).

## 2026-11-30 — Validación operativa común al frontend y al factorial

Se verificó offline que las sesiones ordinarias avanzan sin recibos
de revisión externa de preguntas o texto. La regresión de
reanudación recuperó una pregunta con terminal válido desde una
pausa ordinaria anterior. Publicó el mismo literal y conservó
los registros de los workers sin volver a ejecutarlos. Una
reproducción con expedientes textuales archivados comprobó la
admisión local de una adición y el rechazo explícito de una que
quedó fuera de los criterios, incluso con un recibo externo presente.

Pasaron 109 comprobaciones de Python, 13 de frontend y la
compilación Vite. La comprobación de la campaña usó dobles y el
socket del observador en pruebas. La separación del frontend y el
observador no añade ejecuciones reales de desarrollo ni resultados
del factorial.
[Arquitectura](DIALOGUEVPR_TECHNICAL_REPORT.md#22-modos-de-ejecución-y-validación).

## 2026-12-01 — Exclusión literal de Q3 con DQ-Pilot CUDA

El plan `9ce7646994c126540258ab5cdb8c4f574724aaa2c0ebddb6bb8d9819f8f6b86c`
ejecutó una generación sobre E2 y los nueve JPEG ya sellados. El replay
CPU con el tokenizer original detectó que el token 26055 `?</` completa
la Q1 archivada y que los EOS conservan su tratamiento. El worker
secuencial BF16/SDPA acreditó NVIDIA GB10 efectiva. Registró
3.372 tokens de entrada, 126 generados, 19,043 s de generación,
6,730 s al primer token y 760.561.152 B de pico CUDA asignado, con
un paso enmascarado. DQ56 registró un lanzamiento y cero reintentos.

La pregunta pasó el validador local y el control semántico de desarrollo
la rechazó por redundancia con Q1. Se conservaron el literal, la salida
nativa, los resultados previos, E0–E2, las 1.671 puntuaciones E2,
Top-50, Top-10 y JPEG. El postflight acreditó conformidad, cgroup
retirado y StageLease libre. API y SSE devolvieron
`stopped/INVALID_QUESTION` y Chromium comprobó diez filas en orden
y diez celdas MapLibre. La prueba tuvo cero descargas, cero respuestas
adicionales y cero ejecuciones de E3 o refinamiento. El API privado
se cerró después de las comprobaciones.
[Informe funcional](../.runtime/mvp-general-development/mapillary-q3-exact-repeat-20261201/q3-functional-report.json) ·
[Diseño y límites](DQ_CIERRE_FLEXIBLE.md#ensayo-de-exclusión-literal-de-q3).

## 2026-12-01 — Q3 válida y E3 con historial compacto

El plan privado v5 `0e5f5c44960b` preservó E0–E2, el sistema
v4, las nueve fotos, el orden y la decodificación. La proyección
compacta de observaciones y consultas anteriores consumió
3.250 tokens. En la NVIDIA GB10, la generación de Q3 produjo
105 tokens en 16,407 s. El validador local y la auditoría de
desarrollo admitieron la interrogativa nueva sobre arbolado.
El postflight acreditó liberación de recursos.

La respuesta sintética conservó la falta de confirmación de
presencia y tipo de árbol. Qwen textual E3 produjo la actualización
con EOS en 7,742 s de generación CUDA. Se mantuvo la incertidumbre
y se repitió la observación preexistente de poca vegetación.
CrossText2Loc puntuó los 1.671 candidatos y conservó su reserva
Top-50. La fase de cálculo de los cosenos duró 0,0066 s, después
de carga y codificación. Qwen y CT2L terminaron con liberación.

F5.3 CUDA usó 1.635 posiciones de entrada y 504 de salida,
con caché de 2.139. Alcanzó el primer token y el worker rechazó la
terminación antes de publicar un JSON nativo admisible. El recibo
registra salida 1, cgroup retirado y ningún proceso CUDA.
`POSTFLIGHT_FAILED` quedó en la sesión original. Se conservaron
E3, su Top-50 y su Top-10. Chromium comprobó el ranking y las
diez celdas MapLibre después de la detención. El titular autorizó
por separado una extracción CPU restringida sobre la misma E3.
[Q3 y respuesta](DQ_CIERRE_FLEXIBLE.md#historial-compacto-y-admisión-de-q3) ·
[Auditoría geométrica y de embeddings](PHASE3_GEOMETRIC_ASSOCIATIONS.md#auditoría-de-la-resolución-activa) ·
[Expediente CUDA y E3 conservada](../.runtime/mvp-general-development/mapillary-q3-compact-history-20261201/) ·
[Alcance CPU](../.runtime/mvp-general-development/mapillary-q3-cpu-close-20261201/cpu-user-authorization.json).

La operación CPU restringida `8635c07c-3837-4746-9a0e-f7d59612af83`
pasó el preflight y consumió un lanzamiento. Se detuvo tras unos
369 s desde el armado, con `STOPPED_MEMORY` y motivo documentado
`timeout E0`. La política heredada del worker CPU toma 360 s de
`LIMITS`, mientras el watchdog del plan F5.3 fija 480 s. La
clasificación de la API agrupa este vencimiento en el código de
política. El recibo no acredita OOM ni una parada por falta de RAM.
El proceso terminó con código 143, el cgroup quedó retirado y
StageLease se liberó. La operación no publicó un JSON de extracción
admitido. OSM geométrico y Qwen3-VL no llegaron a ejecutarse.

El Top-10 visible proviene de CT2L E3. El estado terminal se
verificó por API, SSE y Chromium, con las diez celdas MapLibre
en orden. Se conservaron todos los checkpoints E0–E3, los nueve
JPEG, el ranking exhaustivo y los 50 candidatos de E3. El expediente
separado conserva el fallo CUDA, la parada CPU y los recibos de
ambos. Cada plan tuvo un lanzamiento y cero reintentos.
[Recibo final y dispositivos](../.runtime/mvp-general-development/mapillary-q3-cpu-close-20261201/final-functional-report.json) ·
[Lista y mapa](../.runtime/mvp-general-development/mapillary-q3-cpu-close-20261201/browser-final.json) ·
[Puerto CPU de F5.3](../backend/atlas_api/dialogue_refinement_native.py).

## 2026-12-01 — Diagnóstico offline de F5.3 y continuación E3 preparada

La excepción CUDA ocurrió después de generar y antes de validar
JSON. La traza confirma el primer token y conserva la condición de
rechazo, pero la salida y el estado de cierre quedaron sin recibo.
El tokenizer original y la gramática aceptaron el JSON positivo
archivado. Los controles sintéticos distinguieron un límite de
504 tokens con JSON abierto y un token prohibido dentro de un
JSON que cumple el esquema. Se añadió el recibo de cierre previo
al rechazo para futuras calificaciones.

La ruta CPU vincula su plazo al watchdog sellado de 480 s.
La simulación admitió una operación de 400 s y distinguió
vencimiento y cancelación, con postflight, cgroup y StageLease.
Una reproducción con la E3 archivada, OSM simulado y el fallback VLM
ordinario mantuvo la reserva y publicó una salida de prueba por API
y SSE. La política visual detectó cero claims admisibles para la
entrada real. El plan de continuación se reconstruyó offline y
espera autorización del titular. El expediente real conserva el
estado y ranking CT2L E3.
[Diagnóstico, tiempos y plan](F53_E3_REFINEMENT_CLOSURE.md).

## 2026-12-01 — Única continuación CPU sobre la E3 archivada

El plan `259d4c1396cc` tuvo un lanzamiento, cero reintentos
y cero descargas. F5.3 CPU restringido produjo 404 tokens con EOS
en 319,499 s de generación. La guarda detuvo la operación por una
lectura RSS ausente tras el cierre del worker. El postflight
verificó la liberación de recursos. La salida archivada superó
el esquema nativo offline y falló la admisión literal.

La reproducción diagnóstica aplicó OSM neutro y
`no_admitted_visual_claim` con cero inferencias de Qwen3-VL.
Conservó el orden de los 50 candidatos. La sesión operativa
conserva el checkpoint E3, verificado por API, SSE y Chromium.
El diagnóstico CUDA histórico permanece indeterminado dentro de
las condiciones de rechazo documentadas.
[Expediente, métricas y recibos](F53_E3_REFINEMENT_CLOSURE.md#ejecución-supervisada-del-plan-e3).

## 2026-12-01 — Comparación geométrica del agrupamiento final

El barrido comparó borde y vértice y límites de 50, 100 y 150 m
con H33, E3 y controles de Centro y Retiro. H33 y E3 no alcanzaron
el mínimo de cinco. El control de dos grupos obtuvo dos áreas
de 12.500 m² y Chromium verificó la capa, sus metadatos y las
diez celdas 2D y 3D en escritorio y móvil. Identificadores,
orden, puntuaciones y posiciones permanecieron idénticos.
El barrido usó cero inferencias y cero GT.
[Comparaciones y comprobación del visor](MVP_DIALOGUEVPR.md#comparación-offline-y-verificación).


## 2026-12-01 — F5.3 v5 CUDA GB10 sobre E3

El alcance autorizado `47aa5926d757` produjo un lanzamiento en GB10
con checkpoint original, BF16, SDPA, `gb10_ats_static` y entorno
independiente. El preflight vivo fue conforme. El proceso generó
768 tokens de una entrada de 741 en 100,917214 s. Agotó el presupuesto
dentro de `r`, con EOS ausente, cero vetos, parser no aceptante y JSON
incompleto. El worker salió con código 1 y el terminal API fue
`POSTFLIGHT_FAILED`. OSM y VLM quedaron sin ejecutar.

MemoryGuard registró 115 muestras `OK`. El postflight acreditó
liberación física del worker, cgroup retirado, cero PID CUDA y
StageLease libre. Se preservaron los rankings E0–E3 y todos los
intentos anteriores. Cero reintentos y descargas.
[Diagnóstico, comparación CPU y recibos](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-calificación-cuda-v5).


## 2026-12-01 — Auditoría de v5 y prueba de presupuesto F5.3 v6

Los 768 IDs CUDA v5 contienen 353 tokens de entidades, 406 de relaciones
y nueve de raíz. Se midieron 204 tokens de citas completas repetidas en
las relaciones. El sucesor pasó cinco controles con el tokenizer original
y LMFE, incluida la trayectoria E3 de 135 tokens con EOS y dos pruebas de
desbordamiento con cierre reservado. Pasaron 97 pruebas de regresión.
Se verificaron el entorno independiente y la caché estática con CUDA
oculta y cero inferencias. El plan `0ccf314a7ef1` fija 1.058 tokens de
entrada, máximo de 768 de salida y 1.826 posiciones KV. Sigue pendiente
de autorización para una operación GB10.
[Informe, métricas y recibos](F53_E3_REFINEMENT_CLOSURE.md#contrato-v6-y-plan-cuda-sellado).

## 2026-12-01 — F5.3 v6 CUDA GB10 sobre E3

El alcance autorizado `0ccf314a7ef1` tuvo un lanzamiento con
el checkpoint original, GB10, BF16, SDPA, `gb10_ats_static`
y el Python independiente. Se midieron 1.058 tokens de entrada,
115 de salida incluido EOS, 17,873 s de generación y 58,213 s
de pared API. El parser admitió el cierre con `z="c"` y ambas
listas obligatorias. La expansión rechazó `t[0]` con
`unknown_reference` al referir la entidad 117 de una lista con
un elemento. Una revisión literal detectó además una negación
sin apoyo y un predicado `behind` sin base en el tramo.

El worker salió con código 1 y la API registró
`stopped/POSTFLIGHT_FAILED`. MemoryGuard registró 33 muestras
`OK`. El postflight acreditó cgroup retirado, PID 0, cero
procesos CUDA y liberación de StageLease. API y SSE coincidieron
con la persistencia. Se conservó la E3 archivada con sus 50
candidatos de reserva. Cero reintentos, descargas e inferencias
VLM. El cierre operativo y el cálculo de campaña siguen
condicionados por mediciones admitidas.
[Informe completo y recibos](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-calificación-cuda-v6).

## 2026-12-01 — Cotejo offline de referencias y polaridad F5.3 v7

Se verificó un contrato que enumera las referencias según las filas
declaradas y acota las negaciones a sus tramos explícitos, con reserva
de presupuesto para negación, duda, JSON y EOS. LMFE vetó la extensión
del índice 1 a 117 con una sola entidad. La validación posterior rechazó
anclajes incorrectos incluso con IDs existentes. Se obtuvieron siete
testigos admitidos, 22 controles de rechazo de la gramática, 28 salidas
rechazadas en validación y 133 regresiones superadas. Cero cargas de
modelo, inferencias y descargas.

El alcance `7ec0645766c7` fija 1.021 tokens de entrada, 768 de salida
máxima, 1.789 de caché estática y watchdog de 480 s. El testigo E3
usa 135 tokens con EOS. La inferencia GB10 y el cierre de E3 están
pendientes de autorización. [Pruebas, comparación y alcance](F53_E3_REFINEMENT_CLOSURE.md#referencias-declaradas-y-anclas-de-polaridad-f53-v7).

## 2026-12-01 — F5.3 CUDA v7 sobre E3

El alcance autorizado `7ec0645766c7` se consumió con un
lanzamiento GB10, Qwen3-8B original, BF16, SDPA,
`gb10_ats_static` y Python independiente. Se midieron 1.021
tokens de entrada, 43 de salida con EOS válido, 9,292 s de
generación y 50,622 s de pared API. El JSON cerró con `z="c"`.
La negación se ancló al tramo correcto sin diana y la expansión
registró `unresolved_negation`. El terminal API fue
`F53_EXPANSION_FAILED` y la admisión global quedó sin ejecutar.

MemoryGuard registró 26 muestras `OK`. Se cotejaron los
recibos de liberación, API, SSE y persistencia. Los rankings
históricos y la reserva E3 se conservaron. Cero reintentos,
descargas e inferencias VLM. Queda abierta la admisión
operativa de F5.3 sobre E3.
[Resultado, métricas y propuesta](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-calificación-cuda-v7).

## 2026-12-01 — Cotejo offline de filas autocontenidas F5.3

Se verificaron diez testigos con el tokenizer original y el decodificador
LMFE del Python independiente, veinte rechazos de expansión o admisión y
133 regresiones. La geometría ordinaria, las puntuaciones y el orden
coincidieron en dos reservas históricas. El testigo E3 ocupa 124 tokens
incluido EOS. Su plan fija entrada de 976 tokens, salida máxima de 768,
caché de 1.744 posiciones y watchdog de 480 s. Cero inferencias y
descargas. El alcance `68ffadd9ca9c` sigue sin consumir y el cierre E3
requiere una extracción operativa admitida.
[Pruebas, comparación y alcance](F53_E3_REFINEMENT_CLOSURE.md#filas-autocontenidas-f53-verificadas-offline).

## 2026-12-01 — Filas autocontenidas F5.3 CUDA sobre E3

El alcance `68ffadd9ca9c` se consumió en un lanzamiento conforme
al preflight en GB10. El JSON y EOS fueron completos en 61
tokens, con 11,854 s de generación y 52,966 s de pared API.
La fila de negación y la de entidad etiquetaron el mismo tramo
literal como iglesia y puente. Se rechazó
`conflicting_entity_anchor` antes de la admisión semántica global.
La incertidumbre sobre árboles quedó citada de forma literal.

MemoryGuard registró 28 muestras `OK`. El postflight quedó fuera
de conformidad con salida 1 y acreditó la retirada del cgroup y
la liberación de CUDA y StageLease. API y SSE coincidieron con
el terminal histórico conservado de esta operación. Cero
reintentos, descargas e inferencias VLM. Las métricas se conservan
como medición de un intento rechazado.
[Informe y recibos](F53_E3_REFINEMENT_CLOSURE.md#resultado-en-gb10-con-filas-autocontenidas).

## 2026-12-01 — Comparación arquitectónica offline de F5.3

Se evaluaron 17 testimonios autorizados y se cotejaron resultados
contra diez testigos anotados. Las reglas estrictas reprodujeron
nueve grafos completos y 21 de 25 filas. El selector híbrido incluyó
la relación negada correcta para E3. La elección manual de ese
control dejó diez cláusulas pendientes. Coincidieron las puntuaciones
y el ranking en dos reproducciones OSM con evidencias puntuables
equivalentes. Cero descargas e inferencias nuevas. El cambio
metodológico y el cierre E3 siguen pendientes.
[Resultados y pruebas](F53_E3_REFINEMENT_CLOSURE.md#revisión-arquitectónica-offline-de-f53).

## 2026-12-01 — Control de cobertura F5.3 híbrido condicionado

El candidato offline cotejó 17 testigos autorizados y 19 sintéticos.
Reprodujo las 25 filas anotadas, incluidas las cuatro ausentes de E3.
Hubo 20 admisiones deterministas, tres catálogos, 12 bloqueos y un
rechazo por el validador común. E3 quedó bloqueado por cinco tramos
abiertos. Se comprobaron camino y estanque bajo el tipo `other` y la
neutralidad del verificador cuando falta una restricción elegible.
Las reproducciones de OSM conservaron geometrías, puntuaciones,
Top-50, Top-10 y fallback para evidencias equivalentes. Tokenizer y
LMFE reales comprobaron los menús y la abstención sin cargar pesos.
Cero inferencias y descargas. El candidato queda pendiente de
calificación antes de activación.
[Resultados por caso, trazabilidad E3 y coste](F53_E3_REFINEMENT_CLOSURE.md#f53-híbrido-condicionado-aprobado-para-validación-offline).

## 2026-12-01 — Admisión offline completa de E3 con F5.3 condicionado v2

Se revisaron las cinco cláusulas abiertas con reglas de contexto y
proyección al contrato vigente. E3 pasó la validación común, con
las cinco filas anotadas y tres filas adicionales comprobadas. La
ambigüedad de accesos conserva dos lecturas de igual proyección. La
ruta determinista cubre las doce cláusulas y deja cero
restricciones elegibles y cero afirmaciones visuales admitidas.

En 40 testigos hubo 22 admisiones deterministas, tres catálogos,
14 bloqueos y un rechazo común. Dos bloqueos previos se resolvieron.
Cuatro certificados indebidos de v1 quedaron bloqueados en los
controles nuevos. La reproducción de acceso con contención
equivalente conservó geometrías, puntuaciones, Top-50, Top-10 y
fallback. Cero inferencias y descargas. El alcance privado de
cierre quedó sellado y pendiente de autorización.
[Análisis y artefactos](F53_E3_REFINEMENT_CLOSURE.md#cobertura-completa-offline-de-e3-con-f53-condicionado-v2).

## 2026-12-01 — Cierre operativo determinista de E3

La continuación única desde E3 terminó en `completed/MAX_ROUNDS`
y `valid_without_refinement`. F5.3 v2 admitió las doce cláusulas.
OSM y la política visual aplicaron sus fallbacks de neutralidad
sobre los mismos 50 candidatos. Se verificaron Top-10 y cero
agrupamientos, API, SSE en vivo y replay, persistencia y Chromium
con MapLibre en escritorio y móvil. Cero inferencias, descargas
y reintentos.

La extracción tomó 3,120 ms y la validación común 6,710 ms.
Se midieron 20,121 s hasta verificar API y SSE y 24,643 s hasta
el cierre de los servicios privados. MemoryGuard registró tres
muestras `OK`. El postflight acreditó salida 0, cgroup retirado
y StageLease libre. Se cotejó la custodia del recorrido histórico.
[Informe, métricas e inventario](F53_E3_OPERATIONAL_CLOSURE.md).

## 2026-12-01 — Preparación offline de la equivalencia CT2L independiente

Se instaló un venv AArch64 por ruedas locales y contenido de instalación
auditado. `pip check` y los orígenes de importación pasaron. El catálogo
Centro–Retiro, la matriz FP32 de `1671 × 768`, el checkpoint y la tokenización
E3 conservaron sus identidades. El cotejo de control reprodujo exactamente
los 1.671 scores archivados y rechazó una perturbación de una puntuación.
El bootstrap DQ56 verificó su aislamiento CPU. Cero inferencias, cargas de
modelo y descargas. La prueba real queda pendiente de autorización expresa.
[Evidencia, criterios y alcance](CT2L_INDEPENDENT_QUALIFICATION.md).

## 2026-12-01 — Intento autorizado CT2L independiente en GB10 FP32

Un arranque con preflight vivo conforme terminó en `STOPPED_MEMORY`.
MemoryGuard DQ56 pasó de `WARNING` a `STOP` por PSI global repetido
en dos muestras separadas por 1,032 s. PSI y eventos locales en cero.
Se observaron 30,018 s de pared y 940,42 MiB de pico en el cgroup.
Sin salida persistida de runtime, tensor o ranking. El postflight
confirmó SIGTERM sin OOM, cgroup retirado, cero procesos CUDA restantes
y StageLease libre. 8080 respondió 200 antes y después. Cero reintentos,
respaldo CPU y descargas. Se mantuvo el SHA-256 del alcance y se archivó
el diagnóstico a partir de los recibos. [Tiempos, telemetría y límites](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-lanzamiento-autorizado).

## 2026-12-01 — Pruebas offline del diario CT2L por fase

El replay de 12 muestras reprodujo el veto DQ56. La prueba offline
ejercitó el cierre normal, ocho interrupciones de procesos sintéticos,
la recuperación de una cola parcial y el rechazo de daño e identidad
divergente. El terminal comprobó tres casos sintéticos de publicación.
Un cotejo FP32 de 1.671 filas sintéticas conservó exactamente los
scores y el orden con empates. La observación pasiva registró 61
muestras en 60,034 s con deltas de PSI, reclaim, swap y OOM en cero.
Cero cargas de modelo, inferencias y descargas. El alcance sucesor
está verificado y pendiente de autorización singular.
[Pruebas, diagnóstico y SHA-256](CT2L_INDEPENDENT_QUALIFICATION.md#alcance-sucesor-con-trazas-por-fase).

## 2026-12-01 — CT2L GB10 instrumentado y auditoría offline Qwen ATS

Un worker realizó una carga y una codificación en GB10 FP32 con
el venv independiente. Se cotejaron las 1.671 similitudes con error
absoluto máximo `1,5731 × 10⁻⁴`, medio `3,0865 × 10⁻⁵` y 405 inversiones.
Se archivó el vector textual nuevo y el cotejo determinista offline
reprodujo sus cosenos exactamente. El terminal `STOPPED_MEMORY` dejó
la salida diagnóstica inadmitida pese al cierre del proceso con código 0.
Se acreditó la liberación. La pared aislada fue 30,020 s y la codificación
CUDA 293,768 ms. Se verificaron los cuatro recibos CUDA históricos de
Qwen textual en DQ56 y se reconstruyeron offline sus propuestas, planes
del puerto y longitudes de tokenización. Esta segunda tarea cargó solo
el tokenizer y tuvo cero inferencias de Qwen.
[Trazas, métricas e inventario](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-lanzamiento-trazado-en-gb10).

## 2026-12-01 — Cotejo de CT2L, memoria unificada y dos montajes Qwen

Se leyó el contenedor exacto de CT2L histórico detenido. Se acreditó
su override de TF32 de cuBLAS y la diferencia de builds de PyTorch,
CUDA y cuBLAS frente al independiente. CLIP, BPE, pesos, cargador
y entradas coinciden por evidencia de custodia. La configuración
identifica un contraste concreto y la causa sigue por aislar.
El fallback neutro E3 conservó Top-10 y miembros de Top-50,
intercambió los pares 16/17 y 43/44, y cambió 48 scores
combinados. La diferencia máxima fue 0,0021494894.

El reclaim global se observó en el intervalo que cruza la salida
0 y produjo `missing_live_confirmation` con el cgroup retirado.
El autor del evento queda indeterminado. Hubo 31 muestras
posteriores con cero reclaim directo adicional, swap I/O, OOM
y procesos CUDA compute observados.

Se cotejaron los montajes FastAPI ordinario y factorial de Qwen ATS
con los cuatro recibos CUDA E0–E3 de DQ56. E0 y E2 requieren sus
revisiones históricas, E1 y E3 pasan la puerta general. El manifiesto
factorial ahora vincula el entorno Qwen por ruta y SHA-256. Los
recibos de DQ-Pilot Q1–Q3 vinculan DQ56, mientras que el control
VLM conjunto H33 conserva su cierre histórico. Pasaron 62 pruebas.
Hubo cero inferencias, descargas y filas factoriales nuevas.
[Resultados por caso y alcance propuesto](CT2L_INDEPENDENT_QUALIFICATION.md#diagnóstico-offline-de-la-divergencia-y-continuidad-de-modelos).

## 2026-12-01 — Alcance ejecutable TF32 y montajes DQ-Pilot y VLM

Se verificaron los activos y guardas del control CT2L previo.
Cuatro sondas CPU midieron los getters `highest` y `high`
y sus relaciones con los overrides. El comando simulado conservó
los parámetros fuera del permiso TF32 y la ruta del worker.
El lanzamiento sin autorización se rechazó antes de crear estado.
El alcance sucesor quedó pendiente de autorización sobre
`25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e`.

Ocho controles de admisión estudiaron modalidad, negación y
referentes. En FastAPI ordinario y factorial se prepararon tres
peticiones DQ-Pilot y el paquete visual independiente de cuatro
vistas de H33. Se revalidaron las preguntas y los 16 veredictos
históricos. Q3 reproduce la petición v5 y Q1–Q2 cambian a v3 por
defecto. La sensibilidad H33 se estimó con márgenes archivados y
evidencia activa fija. Pasaron 47 pruebas. Cero inferencias y
descargas. [Recibos e informe](CT2L_INDEPENDENT_QUALIFICATION.md#alcance-ejecutable-tf32-y-continuidad-offline-de-dq56).

## 2026-12-01 — Contraste TF32 admitido y cotejos offline DQ56

Se ejecutó una carga y una codificación supervisadas de CT2L
en GB10 FP32 con permiso TF32 de cuBLAS, sobre el alcance
`25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e`.
Las 1.671 similitudes fueron exactas en FP32 y el orden histórico
coincidió completo. El perfil desactivado conserva 405 inversiones
y un error máximo de `1,5731156 × 10⁻⁴`. El terminal DQ56
`SUCCEEDED` admitió la publicación con traza completa y liberación.
El intervalo entre recibos de autorización y fases fue 28,258 s.
El recibo acredita el permiso TF32 y deja indeterminado su uso por
kernels. El embedding histórico original sigue sin archivo.

Se cotejaron offline las proposiciones de E0–E3. Se resolvieron
las dos construcciones lingüísticas que activaron los marcadores
léxicos de E0 y E2, con cobertura todavía parcial del expediente
y del historial. Los dos montajes probaron peticiones completas
idénticas para el candidato DQ-Pilot v2/v4/v5. Pasaron 105 pruebas.
Hubo cero reintentos de CT2L, respaldo CPU, descargas, inferencias
de otros modelos y filas factoriales nuevas.
[Resultados y custodia](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-contraste-tf32-autorizado).

## 2026-12-01 — Revisión offline de latencia, cobertura y procedencia

Se cotejó el SHA-256 de la matriz visual con copia y vista de
buffer sobre los mismos 1.671 × 768 valores FP32. Los 23 pares
reprodujeron la huella y se confirmó el orden. Se conservaron
los tiempos originales de CT2L y el alcance calificado.

La reconstrucción Qwen por proposiciones obtuvo 12, 17, 22 y 25
hechos activos de E0 a E3. Las peticiones archivadas del
frontend y factorial produjeron recibos idénticos. Se
comprobaron adiciones, corrección con contenido colateral,
rechazo y reanudación. Los tres recibos DQ-Pilot confirmaron
procedencia, perfil, paneles y liberación. Los planes VLM
reprodujeron 167 activos por montaje y conservaron los 16
veredictos históricos de H33. Pasaron 156 pruebas, con cero
cargas de modelos, inferencias y descargas.
[Evidencias](CT2L_INDEPENDENT_QUALIFICATION.md#comparador-de-historial-y-preparación-de-calificaciones).

## 2026-12-01 — Preparación offline de dos escenas nuevas de desarrollo

Se sellaron dos escenas fotográficas en el catálogo de 1.671 candidatos.
Se verificaron 99 archivos, 64 JPEG Mapillary, cuatro controles de lectura
por rol, siete decisiones de admisión con referencias separadas y 54
regresiones localizadas. El control geométrico del caché seleccionó tres
vistas con el filtro activo y cero descargas. Centro cubre cinco
proposiciones de origen y tiene un plan nativo E0. Retiro conserva dos
cláusulas fuera de cobertura, con el veto reproducido por una traducción
fiel de control. El observador automático pasó la comprobación de
contrato con backend simulado. Cero cargas de modelo, inferencias y
lanzamientos reales. El alcance E0 Centro sigue condicionado a custodia
efectiva, preflight y autorización singular.
[Escenas y alcances](ESCENAS_DESARROLLO_CALIFICACION.md).

## 2026-12-02 — Único lanzamiento F5.3 condicionado v2

El alcance `5ec14ca284bd` pasó preflight vivo y medió un solo
lanzamiento GB10 BF16 SDPA. 215 tokens y 238 posiciones de caché
estática. DQ56 registró `STOPPED_MEMORY / host_psi_high` a 0,964 s
de la marca de prefill, con 0,18 % global, +7.210 µs locales y +136
páginas de reclaim directo global. Sin selección ni calificación
semántica observable. Ambas guardas registraron 15 OK y un STOP en
replay del mismo monitor. La reconciliación acreditó cgroup retirado,
CUDA sin procesos y StageLease libre. Un lanzamiento, cero intentos
adicionales, descargas y respaldo CPU.
[Resultado y evidencias](VALIDACION_FUNCIONAL_ORDINARIA.md#calificación-f53-del-2-de-diciembre-de-2026).

## 2026-12-02 — Sucesor Qwen E0 textual y controles offline

El alcance `a2400b998fe0` conservó el caso sintético, los 456 tokens y
el puerto GB10 BF16 SDPA. La ventana pasiva de 31 muestras y los
preflights pasaron. El único worker produjo 33 tokens y EOS, con
7,729 s de generación, terminal `SUCCEEDED` y liberación verificada.
Las 22 muestras DQ56 coinciden con el replay en sombra. V1 admitió
la salida y el cotejo independiente señaló la relación añadida
entre el puente y los dos arcos. Se conservó la salida cruda y se
probó la candidata offline con casos independientes. Hubo un
lanzamiento, cero reintentos, descargas o fallback a CPU.
[Evidencias](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-del-lanzamiento-autorizado).

La comparación por fase de los dos vetos y el sucesor se contrastó
con los controles ATS históricos. F5.3 condicionado v2 quedó
preparado en una identidad sucesora con la misma entrada, menú y
referencia. La trayectoria ordinaria y 64 JPEG volvieron a pasar
el cotejo offline. F5.3, DialogueVPR, VLM y Atlas siguieron en
preparación, con cero inferencias adicionales.
[Diagnóstico de GB10](MEMORYGUARD_GB10_AUDIT.md#contraste-de-los-dos-vetos-y-el-sucesor-ordinario).

## 2026-12-02 — Sucesor F5.3 y fidelidad textual offline

El sucesor `6413d6fdc12a` superó una ventana pasiva de 31 muestras y
dos preflights. Ejecutó una vez el selector GB10 BF16 SDPA con 215
tokens y caché de 238. La salida `{"p32":"?"}` empleó 11 tokens y
EOS. DQ56 dio 22 OK y la liberación se acreditó. La anotación
esperaba `2`. La expansión quedó con cobertura incompleta y se
bloqueó antes del validador común. El control offline con `2` pasó
el validador. Cero reintentos, descargas y respaldo CPU.
[Resultado y latencias](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-real-del-sucesor-f53).

Se preparó un prompt general de fidelidad de Qwen y un comparador
offline compartido. En 23 controles sintéticos distintos del caso de
diseño, v3 admitió 10 de 12 paráfrasis fieles, retuvo la ambigüedad y
rechazó las 10 traducciones incorrectas. Pasaron 112 pruebas, con las
86 previas incluidas. Dos E0 independientes quedaron sellados para
autorización futura y con referencias separadas de las entradas.
Cero inferencias Qwen, DialogueVPR, VLM y Atlas.
[Controles y sucesor](VALIDACION_FUNCIONAL_ORDINARIA.md#alcance-sucesor-qwen-para-casos-independientes).

## 2026-12-02 — Dos Qwen E0 sellados y replay del selector F5.3

Dos lanzamientos Qwen3-8B original en GB10 BF16 SDPA con alcance
`705c9446a1e79c6ea15bb712e3490b5f61cc759634f2a8528d62136dbcf9ede8`.
La ejecución fue secuencial con dos ventanas limpias de 31 muestras,
preflights y postflights conformes. Hubo 393/153 y 400/161 tokens de
entrada y salida, respectivamente, con EOS en ambas propuestas. DQ56
dio 35 y 36 `OK`, con replay en sombra concordante. La lectura de
liberación acreditó PID 0, cgroup retirado, cero procesos CUDA y
StageLease libre antes del segundo lanzamiento y al cierre. El contrato
común rechazó ambos objetos JSON. El cotejo con las referencias previas
identificó falta de visibilidad directa del pabellón y pérdida de
precisión referencial del muro. Hubo dos inferencias, cero reintentos,
cero fallback CPU y cero descargas. Se registraron resultados y
latencias por caso.
[Evidencias](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-de-qwen-en-los-dos-casos-independientes).

El replay del F5.3 histórico comprobó que la anotación `2` es la lectura
mejor respaldada. Su unicidad queda abierta. El validador común admitió
offline `1` y `2` y bloqueó por cobertura con `?`. El candidato mantiene
las alternativas y el esquema y añade instrucciones generales. Se
reprodujeron LMFE, tokens y caché del alcance nuevo con CUDA oculta.
La prueba conjunta de selectores y comparador pasó 253 pruebas. El
comparador v4 conservó 10/10 rechazos y elevó a 12/12 la admisión de
traducciones fieles en los 23 controles. Cero nuevas inferencias
F5.3, DialogueVPR y VLM durante esta preparación.
[Auditoría y alcance F5.3](VALIDACION_FUNCIONAL_ORDINARIA.md#auditoría-de-la-abstención-f53-y-alcance-candidato).
