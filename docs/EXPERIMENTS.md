# Registro de experimentos

## 2026-11-22 — Cierre DialogueVPR → VLM (fixtures CPU)

[`tests/test_final_visual_ranking.py`](../tests/test_final_visual_ranking.py)
usa 253 candidatos ficticios y terminales supervisados simulados. Tras una
respuesta, E1 reemplaza a E0 como fuente; el Top-50 cambia de C001–C050 a
C002–C051 y C012 entra al Top-10 solo con soporte de la fixture. Se prueban
abstenciones, fallback exacto, relectura, rechazo de GT y de artefactos ligados
a otra ronda. DQ52 prueba además los tres turnos y las cuatro recuperaciones.
[`frontend/tests/final-visual-ranking.test.js`](../frontend/tests/final-visual-ranking.test.js)
verifica el contrato que alimenta MapLibre. No se cargaron pesos ni se usó
ninguna consulta o imagen real; no son métricas de precisión.

## Sesión integral — Panel Mapillary E0

- Selección sin GT sobre el Top-20 real: puestos 1, 2, 3 y 16, JPEG
  `2830720580478641`, `193161839298580`, `511149953394106` y
  `521821832514685`. Evidencias y procedencia en el checkout principal,
  `.runtime/dq-integrated-e0/dq-e0-panel-review`; SHA-256 de `SHA256SUMS`:
  `59277734fcfbf214bbf01200d653b3597305ea8ce2bf88ea746ed5c713942fb7`.
- El processor oficial en CPU obtuvo 4.340 tokens y `pixel_values`
  `16576 × 1176`; la solicitud preliminar pasó el validador nativo. No se
  cargaron pesos ni se ejecutó inferencia. El panel no fue admitido: el
  selector omite `candidate_rank` y `within_round` al proyectar las
  asociaciones, pero `panel_rows` exige ambos. La sesión y el ranking
  permanecen intactos; no hay operación DQ17 ni aprobación humana registrada.

## Sesión integral — Admisión del panel E0

- La proyección conserva `candidate_rank` del ranking CT2L E0 y `within_round`
  de la asociación geométrica. Quitando solo esos dos campos, el panel coincide
  exactamente con el preliminar. Se verificaron los puestos 1, 2, 3 y 16, IDs,
  atribución, licencia, fuentes Mapillary y SHA-256 de los cuatro JPEG.
- Artefacto privado: `.runtime/dq-integrated-e0/inbox/panels/` del checkout
  principal. SHA-256 del panel: `51817ca9268b3637525dd2619bd264b560859565a8795d6aaf24322226c84f45`.
  El ranking de 253 candidatos y su reserva conservan sus hashes anteriores.
- 19 pruebas pertinentes superadas. FastAPI admitió el paquete real (HTTP 200),
  sirvió los cuatro JPEG con los hashes originales y mantuvo
  `AWAITING_PANEL_REVIEW`. Firefox decodificó las cuatro imágenes y mostró los
  puestos correctos. No se registró ninguna decisión humana ni se preparó o
  ejecutó DialogueVPR; tampoco se ejecutaron de nuevo Qwen ni CT2L.

## Sesión integral — Q1 oficial pendiente de autorización

- FastAPI registró la aprobación humana explícita de I1–I4 mediante
  `panel-reviews`, con reservas no excluyentes para I3 (contraluz y panorama)
  e I4 (distorsión panorámica). Estado `DQ_SUPERVISED_PENDING`, etapa `DQ_E0`.
  Descripción, interpretación Qwen E0, ranking CT2L E0 y recibos sin cambios.
- Operación `0de6e547-0865-4ccf-847e-78e5a53b7cd6`, adaptador oficial de cuatro
  imágenes `graysonggg/dlgpr@cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`.
  Paquete privado de solo lectura en `.runtime/dq-integrated-e0/dialoguevpr-q1-0de6e547-0865-4ccf-847e-78e5a53b7cd6/packet`
  del checkout principal. SHA-256 del plan: `96e4aa9d05da93c8bdfeee8b4df5ddfec854fa70b3892509b7473839414dfd12`;
  SHA-256 de `SHA256SUMS`: `9aafd812233065442ae93630ba6731547dd70a6c7fafd2b75378697276f24f3d`.
  Solicitud de autorización pendiente hasta `2026-11-23T20:25:39Z`.
- Se verificaron en CPU la solicitud nativa, el preprocesado y sus dimensiones,
  el manifiesto y los auxiliares del checkpoint, la presencia y tamaños de
  sus cuatro fragmentos y los bytes de los cuatro JPEG. StageLease libre en la
  comprobación puntual. No se cargaron pesos ni se emitió permiso de ejecución.
- Límites: un lanzamiento, una carga y una generación; 300 s, hasta 1.024
  tokens nuevos, sin reintentos, alternativas, red, descargas ni GT. Pendiente
  preflight vivo bajo StageLease y postflight obligatorio tras una eventual
  ejecución autorizada. No se ejecutaron modelos.

## Sesión integral — Q1 r2: aislamiento y cierre

- Sonda CPU en systemd de usuario: el filtro seccomp devolvió `EPERM` al
  crear sockets IPv4, IPv6 y Unix; el control sin filtro fue rechazado por el
  gate. La sonda salió con código cero y su cgroup se retiró. El worker lee
  la observación Ollama reciente del supervisor, sin consultar por red. Las
  pruebas CPU comprueban que un cgroup vacío o poblado conserva StageLease y
  deja `host_cgroup_not_removed` en el postflight.
- Paquete sellado `.runtime/dq-integrated-e0/dialoguevpr-q1-0de6e547-0865-4ccf-847e-78e5a53b7cd6-r2/packet`
  del checkout principal. SHA-256 del plan: `ec342bca68de8cb696dfb0ff4f7f89f40f900cac42db88e4389dcb5314ccd47a`;
  SHA-256 de `SHA256SUMS`: `287dd92a44bd4adc7063cf53ccae0f5bdfffc7cbd67347187b5f1336fbcb4799`.
  Caduca `2026-11-23T20:31:13Z`. Misma operación FastAPI pendiente, misma
  solicitud nativa, modelo, cuatro JPEG y ranking; nueva identidad del plan.
- Sin cargas de pesos, uso de GPU ni inferencias. Pendientes autorización
  explícita del plan r2 y preflight en vivo bajo StageLease.

## Sesión integral — Q1 r2 detenida antes del arranque

- Tras verificar identidad, JPEG, ranking y vigencia se registró la
  autorización explícita en `approval.operator.json` junto al paquete r2.
  La herramienta de ejecución tenía un timeout de 1 s y envió `SIGTERM`
  antes de completar el preflight del supervisor. No es un STOP del modelo.
- Solo se observó `supervisor.lock`; no hay claim, intent, identidad del
  worker, unidad systemd, cgroup, terminal ni recibo de liberación. StageLease
  sigue libre. FastAPI permanece `DQ_SUPERVISED_PENDING` (`DQ_E0`), sin
  pregunta ni métricas de inferencia. No hubo reintento.

## Sesión integral — Q1 r2: fallo de inicialización CUDA

- Tras la nueva autorización, el preflight vivo bajo el bloqueo de StageLease
  pasó y se lanzó una vez el worker DQ17 con el plan r2. `cudaGetDeviceCount()`
  devolvió error 304; el worker terminó con código 2, `BACKEND_LOAD_FAILED`
  (`runtime_identity`). El registro acredita cero cargas y cero generaciones.
- Pared del supervisor: 29,422 s, incluido preflight y postflight. Pico de
  memoria del cgroup: 530,2 MiB (systemd), sin pico de swap; PSI de memoria
  avg10 máximo 0,00 % y ningún delta bloqueante observado. Sin timeout u OOM.
- Postflight físico verificado: worker terminado, cgroup retirado, cero
  procesos CUDA en la comprobación y StageLease liberado con recibo. FastAPI
  admitió el terminal `FAILED` (`supervised_dq_pilot_failed`), SHA-256 canónico
  `952f08951327a6c1f9a856b922caf37a14301f2b4f6094fc0a8a5315b4028276`.
- Artefactos privados en el directorio r2: `execution/failure.json`,
  `dq56-control/monitor.jsonl`, `supervisor-timing.json` y `state/`.
  No hubo reintento, Q2, traducción, ni cambios al ranking o las fotografías.

## Sesión integral — Diagnóstico CUDA 304 y seccomp

- El registro del worker sitúa el fallo en `torch.cuda.is_available()` →
  `_cuda_getDeviceCount()`, antes de abrir pesos. En GB10 ARM64, dos unidades
  de diagnóstico con el mismo entorno y dispositivos, sin contenedor ni
  carga de modelo, compararon el filtro r2 con un control sin ese filtro.
  Driver 580.173.02, PyTorch 2.11.0+cu130 y runtime CUDA 13.0 en ambos casos.
- Control: `cuInit(0)` y `cudaGetDeviceCount()` devuelven 0 y se detecta una
  GPU. Con r2: ambas llamadas devuelven 304. `strace` muestra `EPERM` al
  crear un socket `AF_UNIX` de tipo `SOCK_SEQPACKET` con `~@network-io`;
  en el control, el driver puede usarlo para el socket abstracto `cuda-uvmfd-*`.
  Evidencia local privada: `/tmp/opencode/dq-cuda304-z7b11fff/`.
- No se cambió el aislamiento del supervisor ni se reabrió la sesión.
  Cero cargas y generaciones. Antes de cambiar seccomp, solicitar autorización
  para una prueba desechable que habilite solo el IPC indispensable y demuestre
  que siguen bloqueados la red y el acceso a servicios del host.

## Sesión integral — Seccomp experimental con CUDA en GB10

- Una unidad transitoria de usuario aplicó `NoNewPrivileges`, sin capacidades
  ni descriptores de socket heredados, y namespaces privados de red e IPC.
  `PrivateNetwork=yes` solo no cambió el namespace en este gestor de usuario;
  se usó `unshare` con el perfil `rootlesskit` ya instalado, sin editarlo.
- Diferencia respecto a r2: del grupo `@network-io` solo se exceptuaron
  `socket(AF_UNIX, SOCK_SEQPACKET|SOCK_CLOEXEC, 0)`, `setsockopt` limitado a
  `SOL_SOCKET/SO_PASSCRED`, `bind` y `listen`. Landlock `MAKE_SOCK` (ABI 7)
  bloqueó `bind` por ruta. Se mantuvieron los bloqueos de `connect`, `accept`,
  envío, recepción de mensajes y `io_uring`, entre otros; también se bloqueó
  `pidfd_getfd` y el cambio de namespaces desde la sonda.
- Primero se verificó el bloqueo de IPv4/IPv6 TCP y UDP, otras familias y
  conexiones a dos sockets de control del host (ruta y abstracto). Desde el
  host tampoco se pudo contactar el listener abstracto privado ni crear una
  conexión por ruta. Después, `cuInit(0)` y `cudaGetDeviceCount()` devolvieron
  0 con una GB10 detectada; PyTorch calculó y verificó `40 + 2 = 42` en CUDA.
  La traza GPU solo muestra el socket UVM esperado y el intento MPS denegado;
  no hubo IPC de sockets no previsto ni carga de pesos.
- Unidad `dq-seccomp-test-1abcf02d605e4e.service` recogida; PID, cgroup,
  namespaces y socket temporal ausentes. Sin cómputo CUDA residual ni titular
  de StageLease. FastAPI, supervisor y paquete r2 sin cambios. Sondas, logs
  y traza privados: `/tmp/opencode/dq-seccomp-gb10-hLdCUbav/`.
  La prueba no cubre el modelo ni el aislamiento general del sistema de archivos.

## Sesión integral — Aislamiento CUDA integrado en DQ56

- DQ56 sella el código del bootstrap en el plan y usa el mismo aislamiento
  en el preflight y antes del `exec` del worker. Verifica namespaces privados,
  capacidades nulas, ausencia de sockets heredados, Landlock y denegaciones
  de kernel antes del gate. No se modificó la lógica de cierre ni StageLease.
- CPU: 30 pruebas superadas y 7 omitidas. La primera invocación diagnóstica
  carecía de un argumento del arnés y terminó antes de crear la unidad. Tras
  corregir solo el arnés, se ejecutó **una** sonda CUDA con `GB10HostPort` y
  `VisualSupervisor`, operación privada y carga útil sin modelos. IPv4/IPv6
  y sockets Unix del host bloqueados; `cuInit=0`, `cudaGetDeviceCount=0`
  (una GB10), PyTorch `40 + 2 = 42`. Worker y cgroup ausentes; postflight
  conforme y recibo durable de liberación en el StageLease diagnóstico.
  Evidencia privada: `/tmp/opencode/dq-gb10-integrated-6Dc7Go9W/`.
- Los cuatro JPEG, ranking, revisión del checkpoint y archivos sellados r2
  se verificaron. FastAPI sigue `FAILED`, sin pregunta y sin operación
  vigente (`expected`: HTTP 409); StageLease canónico libre. No hubo cargas
  de pesos ni generaciones.
- Candidato técnico `dialoguevpr-q1-0de6e547-0865-4ccf-847e-78e5a53b7cd6-r3-candidate`,
  plan SHA-256 `173db347383286ca730a48bd262dd25c2653b547d4d679c6e140a23e04e3188d`,
  caducidad `2026-11-23T20:48:15Z`. Tiene manifiesto e inventario de hashes;
  no tiene `plan.pending.json` ni autorización. La operación r2 está consumida:
  hace falta una nueva operación emitida por FastAPI y un nuevo sello ejecutable.

## Sesión integral — Q1 r4 detenida por la guarda de memoria

- Único lanzamiento de `ea2c6690-79c4-48eb-a2cf-2cd1a777dd18`, preflight
  bajo StageLease superado. Comenzó la carga CUDA del checkpoint oficial en
  GB10; última línea visible: 104/729 a los 39 s. No terminó la carga ni
  hubo generación. La guarda detuvo la operación por deltas de reclaim
  directo (`pgscan_direct` y `pgsteal_direct`: +114 páginas cada uno).
- Pared total: 70,704 s. Pico cgroup: 7.353.724.928 bytes (6,85 GiB),
  swap 0; mínimo de RAM disponible en monitor: 67,64 GiB. PSI de memoria
  avg10 máximo 0,00 % durante el monitor y 0,54 % en postflight (límite
  <0,10 %). Sin OOM ni timeout; no se emitió telemetría CUDA nativa.
- Worker y cgroup ausentes, pero postflight no conforme por PSI. StageLease
  retenido, sin recibo de liberación. FastAPI consumió `STOPPED_MEMORY`,
  queda `FAILED` sin pregunta, terminal SHA-256
  `b6588901c5a7abf097cf6a60b002b1be952f81c3312f61e566162cd69c42977a`.
  Evidencias privadas en r4: `state/`, `dq56-control/`,
  `operator-supervisor-timing.json` y `operator-fastapi-receipt.json`.
  No se reintentó la inferencia.
- Reconciliación posterior, sin relanzar: el comando oficial repitió el
  postflight y verificó 90,97–91,01 GiB disponibles, cinco muestras de PSI
  avg10 al 0,00 %, ningún delta bloqueante y cgroup retirado. StageLease
  liberado con recibo SHA-256
  `a32d15729e30e85af47377d5ffc2b187d3ea6b4e9d49e27888b6ac8e368cb95b`.
  Terminal, postflight inicial y sesión FastAPI intactos. Los contadores de
  reclaim son globales; no identifican el proceso que solicitó memoria.

## Sesión integral — Validación pasiva del observador Q1

- 2026-11-22 21:10:15–21:10:26 UTC. `--period 1 --duration 12`, ruta
  histórica del cgroup r4 ausente, sin lanzar procesos de modelo ni ejecutar
  CUDA. 12 muestras JSONL válidas con permisos `0600`, UTC/monotónico
  consistentes, 3 lecturas de zonas y `ENOENT` solo en el cgroup/log ausentes.
  PSI avg10 0,00 %; deltas de reclaim directo, swap I/O y OOM iguales a cero.
- 1,00005–1,00054 s entre muestras, ≤0,54 ms por lectura, 6,43 ms de CPU de
  muestreo en 11,00 s (~0,06 % de un núcleo); 12.792 KiB de RSS máximo y
  24.615 B de JSONL. Medición sin worker; con cgroup activo el coste sube.
- Cinco pruebas CPU superadas; la nueva fixture verifica ausencia, aparición,
  retirada y nueva identidad sin tocar cgroups reales. Artefacto privado
  `/tmp/opencode/dq56-q1-protocol.SflJJBzv/idle.jsonl`, SHA-256
  `a7409636fab0e204779401ebff033aca0f2909e4d1935c4dbe77359894536e72`;
  `sources.sha256` al lado. [Protocolo](DQ56_Q1_MEMORY_OBSERVATION.md).

## Sesión integral — Reemisión tras STOP de memoria validada en CPU

- Con sesiones ficticias: STOP por política de memoria, postflight original
  no satisfactorio y reconciliación por el supervisor oficial con un worker
  simulado y recibo StageLease de prueba. Se conservan terminal, postflight,
  recibos y entradas científicas. Se verificó rechazo de evidencias ausentes,
  alteradas o ajenas, presión residual, StageLease retenido y permisos antiguos;
  también atomicidad, concurrencia y compatibilidad con `FAILED`.
- Suites dirigidas al reemisor, DQ53 y DQ56: 67 aprobadas, una omitida (requiere
  artefactos locales H27). No se ejecutó el reemisor real, ni CUDA, ni modelos.

## Sesión integral — Identidad del modelo en r4

- Auditoría estática: el plan sellado, el worker DQ17, DQ56, el prompt nativo
  y el manifiesto de r4 coinciden con [DQ-Pilot oficial en la revisión fijada](https://huggingface.co/graysonggg/dlgpr/tree/cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40).
  Es Qwen2.5-VL-7B-Instruct ajustado para preguntar, arquitectura
  `Qwen2_5_VLForConditionalGeneration`, 8.292.166.656 parámetros BF16. Los cuatro
  tamaños locales y SHA-256 registrados coinciden con los metadatos publicados;
  no se releyeron los pesos. El log llegó a 104/729 durante la carga, sin generación.
- `Qwen/Qwen3-VL-8B-Instruct` queda reservado al reranking final (D093), no al
  generador de preguntas. Los ensayos de questioners Qwen3-VL no forman parte de r4.

## Sesión integral — Reemisión administrativa real de Q1

- Una invocación autorizada creó `0ff58a85-23ed-4e16-9d61-9ef02db19f92`.
  Solicitud administrativa `2d08f899-9e99-4508-b74e-982df97d6ab7`, conservada
  en `/tmp/opencode/dq-q1-reissue-r4.m0JL4KjI/request-id` y en el historial.
  FastAPI acreditó `DQ_SUPERVISED_PENDING` (`DQ_E0`), sin pregunta ni turnos.
- StageLease libre; los 32 archivos verificados conservan sus hashes. Sin
  cambios en el ranking CT2L, reserva, cuatro JPEG, descripciones, DQ-Pilot ni
  terminal y postflights de r4. No se creó paquete ni autorización, ni se
  cargaron pesos. Evidencia privada en el mismo directorio de la solicitud.

## Sesión integral — Nuevo paquete Q1 sellado

- `dialoguevpr-q1-0ff58a85-23ed-4e16-9d61-9ef02db19f92`, en
  `.runtime/dq-integrated-e0/` del checkout principal. Plan SHA-256
  `3bdd5053497a2aa715a6d62b5cc26fda460c926362173200d1e74054613fb49d`;
  inventario de 18 archivos, SHA-256 de `SHA256SUMS`
  `4967c1d59c2b98ff214a0c25ed4e8e1e15d2526bb6111173b324a0ac7108c351`.
  Sello pendiente hasta `2026-11-23T21:22:01Z`; no es una autorización.
- Preprocesado oficial CPU: 4.340 tokens; manifest del checkpoint DQ-Pilot,
  cuatro shards por inventario/tamaño y auxiliares validados sin cargar pesos.
  Plan y aislamiento verificados estáticamente. Inputs de FastAPI vigentes;
  panel, ranking, reserva y JPEG iguales a los aprobados. Sin launch, sondas
  CUDA, permisos heredados ni cambios de sesión/StageLease. Evidencia privada:
  `/tmp/opencode/dq-q1-seal.YC3iA0EP/seal-verification.json`.

## Sesión integral — Q1 observada: STOP de memoria durante la carga

- `0ff58a85-23ed-4e16-9d61-9ef02db19f92`: un lanzamiento autorizado, sin retries.
  Línea base sin deltas bloqueantes; DQ-Pilot oficial llegó a 69/729 (`00:40` en
  el log), sin completar carga ni generar. Pared DQ56: 74,68 s. Pico observado
  `memory.peak`: 7.982.194.688 B. FastAPI recibió `STOPPED_MEMORY` y quedó
  `FAILED (DQ_E0)`, sin pregunta ni turnos.
- 125 muestras pasivas. En la muestra 85 (21:25:25,969 UTC), el host acumuló
  +69 páginas de `pgscan_direct` y `pgsteal_direct` (276 KiB cada uno),
  +190.730/+186.871 de `kswapd` y una página de swap-out. El cgroup registró
  +0/+0 directos y +1/+1 de `kswapd`, sin swap ni OOM. El último progreso
  ya constaba en la muestra 82; el cgroup dejó de verse en la 86. No hubo
  CUDA ajena ni modelos Ollama en el monitor; no se atribuye el disparo a un PID.
- PSI acumulado host some/full +84.547/+84.287 µs en la ventana (cgroup +0/+0).
  Zona Normal: de 6.199.290 páginas libres en la primera lectura a un mínimo
  observado de 272.652 (low: 154.881 en esa lectura); no se observó cruce de low.
  Las lecturas son discretas y no excluyen un mínimo intermedio.
- PSI avg10 0,72 % en el postflight inicial; StageLease retenido aunque el
  worker y cgroup habían desaparecido. Tras la cola de observación, una
  reconciliación oficial sin relanzamiento dio PSI 0,00 % y emitió recibo
  `a05372a4f2b1d50bd64071646f24831c5ae790e56a7acad592231a6c6b5c0d83`.
  Terminal y postflight original se conservaron. Evidencia privada:
  `/tmp/opencode/dq56-q1-execution.xhJmNJzn/`.

### Diagnóstico comparativo de los dos STOP de Q1 en GB10

- El 22 de noviembre, r4 llegó a 104/729 (`00:39`), con pico de 6,85 GiB y
  +114/+114 páginas `pgscan_direct`/`pgsteal_direct` globales. El segundo intento
  llegó a 69/729 (`00:40`), con pico de 7,43 GiB y +69/+69 páginas. En ambos,
  `MemAvailable` superaba 66 GiB y PSI avg10 era 0,00 % en la muestra del STOP;
  el postflight original registró 0,54 % y 0,72 %, respectivamente. Solo el
  segundo tiene serie local de reclaim y PSI acumulado: +0/+0 en ambos pares.
- DQ56 para por cualquier delta consecutivo no nulo en `pgscan_direct`,
  `pgsteal_direct`, `pswpin`, `pswpout` u `oom_kill` globales, por `MemAvailable`
  inferior a 40 GiB o por PSI avg10 ≥0,10 %. Aquí solo disparó el reclaim directo
  global. `memory.current` es diagnóstico, no predicado de ese STOP.
- En el segundo intento, la muestra 80 registró el mínimo de Normal (272.652
  páginas), con `boost=111.949` y `min/low/high=123.180/154.881/186.582`. No
  hubo cruce de `low` muestreado. En la 85, unos tres segundos después del
  último progreso registrado, subieron `allocstall_normal` (+1) y el reclaim
  global de `kswapd`; el cgroup seguía visible, pero sin PID observado, y en la
  86 ya no se veía. La coincidencia muestra presión del host, no identifica
  el hilo que inició reclaim ni descarta contribución de la carga de DQ-Pilot.
- Para GB10: correlacionar telemetría existente de servicios, memoria y driver
  en 21:02:21–31 y 21:25:20–36 UTC; contrastar listas de bloques libres por
  orden, reservas y watermarks. Si no basta, valorar trazas breves por PID y
  cgroup de inicio/fin de reclaim directo (con orden y GFP), solo con aval del
  administrador. Sirven para identificar el solicitante, no la causa única.
  Una ventana reservada de CPU, E/S y GPU reduce interferencias; no garantiza
  éxito. No se recomienda ajustar protecciones ni se prepara un nuevo intento.

## Q1 — Contraste con Docker F5.11 y regresión CPU

- F5.11 usó `gpus: all` / `--gpus all` y Compose fijó
  `CUDA_VISIBLE_DEVICES=0`. `docker image inspect` confirmó que la imagen
  histórica ARM64 `sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`
  sigue local. El contenedor CT2L integrado conservado muestra `runc`,
  `DeviceRequests.Count=-1`, sin dispositivos manuales, red `none` y raíz RO.
  No se arrancó ningún contenedor ni se repitieron los smokes del MVP.
- Q1 r2 usó un venv del host y una unidad `systemd --user` en cgroup dedicado,
  sin Docker DeviceRequest. Los nodos NVIDIA estaban presentes en el contraste
  r2/control; con `~@network-io`, el socket Unix de UVM recibió `EPERM` y CUDA
  devolvió 304. El bootstrap actual ya permite el IPC mínimo bajo aislamiento;
  su sonda archivada registró una GB10 y denegó la red y sockets del host.
  Los dos intentos posteriores llegaron a carga CUDA y pararon por reclaim
  directo global, no por falta de GPU. No se cambió el lanzador, DQ56,
  StageLease ni la política de memoria.
- [`test_dq_q1_gpu_failure_cpu.py`](../tests/test_dq_q1_gpu_failure_cpu.py)
  ejercita `GB10HostPort.wait`: exit 2 sin presión → `FAILED`; reclaim directo
  → `STOPPED_MEMORY`. Junto a DQ53, DQ56, reemisión y el observador: **74
  pasadas, 1 omitida**. Sin abrir pesos, inferencias ni Q1. La siguiente Q1
  requiere ventana coordinada, nueva operación sellada y autorización; no se
  preparó ni reemitió aquí.

## 2026-11-23 — H11 V4 privado: preparación supervisada en CPU

- [Protocolo, recursos y solicitud GB10](FINAL_VISUAL_V4_H11_ONE_SHOT.md).
  Paquete `/tmp/opencode/dq-v4-h11-one-shot-20261123`, plan SHA-256
  `52768ed78aa76a152cc2f89607ca7e1bea48b5a9b290d516d2e7a43dac2e67b5`, pendiente.
- Fuente: ranking H11 congelado, una foto existente con atribución y un claim
  revisado. Cotejo de hashes y arranque `--help` de la imagen LMFE ARM64 en
  contenedor CPU, sin nodos NVIDIA ni montajes de pesos. 49 pruebas pasaron y
  una se omitió; excluyen V4 y DQ-Pilot simultáneos y rechazan aprobación
  pendiente/operación consumida. StageLease canónico libre al comprobar bajo
  lock oficial; sin titular ni claim de esta operación.
- No se cargaron pesos, no hubo inferencia, no se descargó evidencia ni se
  publicó a la sesión. Falta confirmar ventana y emitir aprobación nueva.

## Sesión integral — CT2L E0 pendiente

- Operación `2f622f04-6ec9-4c37-a611-5b9021382acd`. Paquete privado en
  `.runtime/dq-integrated-e0/ct2l-e0-packet`, SHA-256 de `SHA256SUMS`:
  `dfc2e2c365353bdd72a3f6b560edc0791727f84339d7032078e17eccc0153c41`.
  Caducidad `2026-11-23T20:08:27Z`; sin aprobación emitida.
- FastAPI confirmó la operación enlazada al terminal auténtico Qwen, a su
  recibo y al hash de la interpretación exacta. Configuración, política,
  checkpoint, CLIP, manifiestos, recursos de galería y embeddings 253 × 768
  verificados. El contrato conserva puntuaciones, ranking 253, reserva 20 y
  Top-10; ningún ranking fue producido en esta preparación.
- Preflight preliminar bajo el lock, sin titular: 91,03 GiB MemAvailable
  mínimo, PSI avg10 0,00 %, imagen ARM64 y cgroup v2. Límite 240 s, ≥40 GiB
  disponibles, PSI <0,10 %, exclusión CUDA/Ollama, sin reintentos. Exigir
  preflight y postflight en vivo. Sin inicio de contenedores ni inferencias.
- Ejecución posterior autorizada, única: `SUCCEEDED`. Tiempo del supervisor
  26,454 s; consulta CT2L 285,195 ms, incluidos 283,856 ms de codificación y
  0,617 ms de ranking. MemAvailable mínimo observado 89.927.460 KiB; pico
  del cgroup 4.939.935.744 bytes en 40 muestras; PSI avg10 0,00 % en host y
  cgroup. Exit 0, sin STOP, cgroup retirado y lease liberado con recibo.
  FastAPI conserva las 253 puntuaciones originales, reserva Top-20 y Top-10
  visible. Hash del ranking: `2e2493c05221de3584e118a4a30e3f89964530e93a40a4ac0f51866c2fca5ad3`.
  Estado `waiting_review`; no se preparó la etapa visual.

## Sesión integral — Preparación de Qwen E0

- Sesión `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`; operación Qwen
  `e822460b-bfb8-403d-9a98-7849adb36acf`. Paquete pendiente en el checkout
  principal, `.runtime/dq-integrated-e0/qwen-e0-packet`. SHA-256 de
  `SHA256SUMS`: `79ea8147708a15cdfcc46559eb9c4ebf7f0a7e9a298edda5f1679d0a0e5cbddc`;
  caduca `2026-11-23T20:03:58Z`. FastAPI confirmó E0 tras reinicio; no se
  generaron terminales ni se modificó la sesión aislada.
- La galería local `madrid-50m` coincide con D098 en runtime, utilidades e
  identidades de datasets. Verificados catálogo, selección, recursos visuales,
  embeddings `253 × 768` (`float32`), checkpoint CT2L y CLIP por hash. Sin GT.
- DQ17: runtime ARM64, manifiesto y configuración auxiliar comprobados sin
  cargar el modelo. Inventario Mapillary D004 100 m: 649 JPEG en caché con
  hash y metadatos concordantes. Cuatro fotos y su expectativa de processor
  solo se fijarán sobre el Top-20 vivo. El contrato preserva Top-10 visible y
  acumula respuestas sin modificar el original. No se validaron transiciones
  reales más allá de la admisión E0. Siguiente paso: autorizar solo Qwen E0.
- Ejecución autorizada posterior: una carga BF16 CPU (0,339 s) y una inferencia
  E0 (31,956 s); 63,76 s de pared del supervisor. RSS máximo observado:
  15.744.332 KiB (183 muestras); PSI avg10 0,00 % en host y cgroup. Sin STOP;
  exit 0, cgroup retirado y lease liberado con recibo. FastAPI admitió el
  terminal y confirmó la consulta exacta en CT2L E0
  `2f622f04-6ec9-4c37-a611-5b9021382acd`, pendiente. No se ejecutaron CT2L,
  DialogueVPR ni traducción.

## Qwen_CPU — Validación E0 pendiente de autorización

- Operación `836dc392-4037-4ce2-a5be-b45e28da5297`; paquete privado en
  `.runtime/qwen-cpu-e0-final/packet` del checkout principal. SHA-256 de
  `SHA256SUMS`: `fbbf84261807c014e4282aad932c5ee7205aa683812af9eccfa476d971d9cab2`.
  Caduca `2026-11-23T19:55:38Z`. Aprobación pendiente, sin titular de StageLease.
- Preflight preliminar `PASS`: hash por lectura de archivos del snapshot,
  FastAPI vigente, imagen ARM64, cgroup v2, y aislamiento CPU comprobado en el
  comando. MemAvailable mínimo 91,08 GiB y PSI avg10 máximo 0,00 %. 11 tests
  CPU dirigidos; cierre, cgroup y postflight probados con dobles explícitos.
  Sin arranque del worker ni inferencia. Exigir aprobación explícita y repetir
  el preflight bajo lock antes del único arranque permitido.
- Ejecución posterior autorizada, única: `SUCCEEDED`, Qwen BF16 en CPU,
  237 tokens de entrada. Carga reportada: 0,345 s; generación: 33,932 s;
  pared del supervisor: 65,76 s. RSS máximo observado: 15.735.760 KiB
  (193 muestras); PSI avg10 y reciente: 0,00 % en host y cgroup. Sin STOP
  ni avisos de memoria; exit 0, cgroup retirado y lease liberado con recibo.
  La interpretación inglesa conservó las pistas, la cantidad y la negación.
  No se ejecutaron traducción, CT2L ni DialogueVPR.

## StageLease — Raíz persistente en el repositorio

- `git --git-common-dir` vincula todos los worktrees con el checkout principal.
  En la GB10, `.runtime/stagelease` reside en el volumen raíz ext4 de NVMe
  configurado en `fstab`. `dataai:0700`; excluido por `.gitignore` y por la
  exclusión Git local compartida, que cubre el checkout principal sin editar su
  rama. No existía la raíz anterior ni se migraron recibos o permisos.
- 39 pruebas CPU dirigidas: ruta idéntica desde otro directorio para los tres
  supervisores, competencia y caída de procesos, cierre de cgroup y recibos
  obligatorios. El Compose renderizado apunta a la misma raíz en solo lectura.
  Sin arranque de contenedores. El paquete E0 anterior queda intacto y no se usa.

## Qwen_CPU — Preparación de una E0 aislada

- Operación `bc52b976-2399-4e12-a525-790efe7a0b75`, sesión
  `dq-iterative-641d1cd1-c382-4043-aca4-dd3fc965758c`. Paquete privado en
  `/tmp/opencode/qwen-cpu-e0-validation/packet`. SHA-256 de `SHA256SUMS`:
  `1fa6a54b8a296d0949d0972a4a57dc2e123f086bfb1911329635256970f2b5d1`.
  Caduca `2026-11-23T19:46:46Z`. Solo contiene solicitud de aprobación pendiente.
- FastAPI de loopback recuperó la misma operación tras reiniciar. Imagen
  ARM64 y cgroup v2 comprobados sin iniciar contenedores; cinco pruebas con
  dobles pasaron. Falta `/var/lib/atlas-dq/gpu`: no se sustituyó ni se ejecutó
  preflight vivo, hash completo del snapshot, carga o generación.
- Se fijaron rúbricas de interpretación y traducción, y medición de carga,
  generación, máximo RSS observado y PSI. Una carga/una generación por plan:
  EN→ES solo es un caso documentado, no una segunda operación. La sesión no
  habilita CT2L ni DialogueVPR.

## Qwen_CPU — Supervisión opcional en CPU

- [Selector DQ47](../scripts/run_dq_pilot47_qwen_e0.py): `qwen_cpu` es explícito
  y no es fallback de CUDA. En un registro nuevo, fijar `qwen` y, si se desea
  traducción, `qwen_translation` a `QWEN_CPU_CONFIG_SHA256` y `POLICY_B_SHA256`
  del [contrato](../research/dq_pilot_supervised_v1.py). Conserva sesión, ronda,
  operación, hashes, prompts y snapshot BF16. FastAPI exige el recibo real del
  StageLease y no contabiliza una interpretación CPU como uso de GPU.
- [Pruebas](../tests/test_dq_supervised_qwen_cpu.py) con dobles explícitos de
  Docker, telemetría y modelo; StageLease, política B, diario y admisión FastAPI
  reales en los tests. Cubren selección, dispositivo, ambos contratos, hashes,
  STOP, timeout, competencia, reconciliación y entrega idempotente. 8 casos
  nuevos; regresión dirigida total: 33 aprobados, 1 omitido. Sin Docker
  en ejecución, carga de pesos ni inferencia. A antes del arranque y B durante
  la operación. El postflight exige proceso terminado y cgroup cerrado; si
  falta identidad durable, el permiso queda retenido.
- Sin paquete ni autorización emitidos. Pendientes pico de RSS/PSI, latencia
  frente al límite existente de 360 s y calidad de salida en ARM64. Para una
  futura prueba: sesión/operación vigentes, imagen y snapshot locales fijados,
  aprobación externa de un solo uso ligada al plan y caducidad, StageLease,
  preflight A/B y postflight. Sin reintentos ni arranque del siguiente worker.

## CT2L — Integración del supervisor en CPU

- [Pruebas dirigidas](../tests/test_dq_supervised_ct2l.py): Docker, cgroup,
  sondas y modelos simulados explícitamente. StageLease, diario y FastAPI
  verifican competencia, timeout, caída/reconciliación, rechazo de entrada o
  resultado cruzado y entrega idempotente con 253 candidatos, Top-20 y Top-10.
  41 aprobadas y 1 omitida. No se arrancó un contenedor ni se cargó un modelo.
- El [lanzador](../scripts/run_dq_supervised_ct2l.py) toma la operación vigente
  por loopback en `prepare`, crea un paquete pendiente y exige aprobación
  externa con hash y caducidad en `run-authorized`. El registro nuevo debe
  fijar `configuration_sha256` al SHA-256 de `config/madrid_f46_retriever.json`
  y `policy_sha256` a `POLICY_SHA256` de DQ53 (guardas de host DQ56). No se
  edita el registro DQ47 histórico. `reconcile` nunca relanza.
- Tras publicación, el operador notifica el terminal mediante
  `POST /internal/dq-supervised/sessions/{sesión}/terminals/{operación}` en
  loopback. Mantener imagen fija, buzón y lease separados; el contenedor no
  monta ninguno de estos dos últimos. Qwen E0 sigue bloqueado.

## TFG-INTEGRACIÓN-FINAL — Exclusión y admisión en CPU

- Worktree `feature/integrated-app`, base `def1435`, cambios sin commit.
  42 tests Python dirigidos aprobados, 7 omitidos; 3 tests Node aprobados.
  `docker compose -f compose.mvp.yaml -f compose.dq-supervised.yaml config --quiet`
  pasó sin arrancar contenedores. Sin GPU, descargas, inferencias ni nueva
  reproducción histórica.
- [Lease](../tests/test_dq_host_gpu_lease.py): hijo Linux trivial, caída real
  del supervisor por SIGKILL y reconciliación; cgroup y CUDA explícitamente
  simulados. [Admisión](../tests/test_dq_pilot46_supervised_sessions.py): rechazo
  de terminal real sintético sin recibo, o con hash de terminal divergente.
  [E0–E3](../tests/test_dq_pilot52_supervised_visual.py): 253 candidatos por
  ronda y tres traducciones supervisadas de fixture; se conserva el original
  y se termina tras el ranking E3. No es una sesión real del navegador.

## DQ-PILOT.58 — Validación histórica aislada H27

- Paquete privado `dq-pilot58-h27-a0-r0`, operación
  `2c679455-d1ad-4fb3-a6ea-0e8d6c291eca`. SHA-256 canónico del plan:
  `034919c0674753d5ef29ddc33fae9c28e0054c86f7b704ad7ca917e78953d1d8`;
  fichero `plan.pending.json`: `9f2d616056b1fe268d2d72e16661ce8d90f815bced723fa4190470ee2eb7d964`.
  Caduca `2026-11-23T19:30:00Z`; no contiene autorización ni resultado.
- Ranking, Top-20 y cuatro JPEG enlazados a H27 A0/R0, sin GT. Solicitud DQ17
  byte a byte; processor oficial CPU: 3.967 tokens y tensor `[14652,1176]`.
- Nueve pruebas CPU dirigidas: 409 de replay, integridad, aislamiento del
  formato/destino, rechazo sin aprobación válida, permiso ocupado, STOP,
  timeout, postflight y persistencia. Evidencia futura solo en
  `evidence/validation-result.json`. No se comprobó CUDA ni se cargaron pesos.

## DQ-PILOT.56 — Supervisión DQ17 en el host (CPU)

- [`check-cpu`](../scripts/run_dq_pilot56_host.py) confirmó Python ARM64 3.12.3,
  Torch `2.11.0+cu130`, Transformers 5.9.0 y Ollama local con `models: []` en
  esa observación. Se repite en vivo, no acredita CUDA ni recursos futuros.
- 26 pruebas CPU afectadas: preparación de un paquete de forma real con
  fixture, sin autorización; validación nativa de H27 sin inferencia; STOP,
  timeout, Ollama inaccesible, permiso ocupado y liberación no acreditada.
  Una unidad propia con un proceso CPU trivial confirmó `InvocationID`, PID y
  salida del cgroup. No se ejecutó DQ17 en modo generación.
- `prepare` usa el intérprete histórico, `CUDA_VISIBLE_DEVICES=''` y los modos
  offline para el processor. No crea `authorization.json` ni abre el gate.
  La futura ejecución usa un *lease* privado común y un `expected` confirmado
  por FastAPI en loopback; `reconcile` nunca lanza. La exclusividad frente a
  lanzadores externos no cooperantes depende además de las comprobaciones en vivo.

## DQ-PILOT.53 — Validación CPU del worker oficial (2026-11-22)

- H27 A0/R0: cuatro JPEG en orden I1–I4, 3.967 tokens y tensor `[14652,1176]`;
  CLI oficial `--validate-only` sin carga ni generación.
- Contrato post-exit, STOP/timeout y recuperación del permiso verificados con
  dobles CPU. 75 pruebas Python; Firefox con fixtures DQ52, 70 tests frontend
  (uno omitido); Compose estático. No se valida el lanzamiento GPU.
- [Hashes, configuración y evidencias](DQ_PILOT53_SUPERVISED_WORKER_CPU.md).

## DQ-PILOT.52 — Bucle visual supervisado CPU (2026-11-22)

- Validación de solicitud nativa del worker y del puente terminal, revisión y
  bucle E0–E3; negativo para STOP, timeout, hashes, release o panel cruzados.
- Firefox: cuatro rankings y tres preguntas con fixtures declaradas, revisión,
  respuesta, recarga y final E3. Sin WebGL, modelos ni nueva evidencia científica.
- [Implementación y evidencia](DQ_PILOT52_SUPERVISED_DIALOGUE.md).

## DQ-PILOT.51 — Reproducción de artefactos H27 (2026-11-22)

- Caso `h27-a0-r0-dq18`: DQ-DEV.60 → panel/solicitud DQ17 → resultado público
  oficial DQ18. Reserva Top-20 de un ranking que conserva 253 filas originales;
  panel con los puestos 1, 2, 3 y 12. Sin nuevos datos ni inferencia.
- CPU/Firefox: se verificaron procedencia, integridad, aislamiento, idempotencia,
  persistencia, SSE y recarga. El recorrido usa JPEG históricos y acciones
  humanas de fixture; mapa de respaldo, sin WebGL/PMTiles reales en esta prueba.
- [Hashes, configuración y resultados](DQ_PILOT51_HISTORICAL_REPLAY.md).
  Gate B real sigue bloqueado; esta prueba no mide calidad de la pregunta.

## DQ-PILOT.50 — Memoria por zona y decisión E0 sin GPU (2026-11-22)

- Relectura de DQ38/DQ48: se recuperaron 187 070 y 92 542 páginas de archivo
  en los intervalos del STOP, respectivamente; sin cambios en swap I/O ni
  OOM. No se registraron zonas ni watermarks en esos intentos.
- Control de 180 s: `MemFree` 23,989–24,105 GiB, zona `Normal` lejos del
  `high` nominal; no hubo PSI, reclaim, compacción, intercambio ni OOM.
- [Decisión y evidencia pasiva acotada](DQ_PILOT50_E0_MEMORY_DECISION.md):
  no se justifica otro intento ni una modificación del cargador o de B.

## DQ-PILOT.49 — Contraste pasivo de PSI global (2026-11-22)

- DQ38 y DQ48: pulsos breves de PSI global coincidentes con reclaim de archivo;
  sin Δ PSI del worker, swap I/O ni OOM. DQ48 sí contabilizó 62 páginas de
  `kswapd` en su cgroup durante el pulso del STOP.
- Control GB10: 120 s, 241 muestras de host, sin Δ PSI, reclaim, swap I/O ni
  OOM. Los 201 cgroups observados tampoco mostraron incremento de PSI o
  reclaim. `MemFree` fue mayor que en las cargas al STOP. La atribución sigue
  abierta. [Método, fuentes y artefactos](DQ_PILOT49_PASSIVE_MEMORY_COMPARISON.md).

## DQ-PILOT.48 — Qwen E0 autorizado: `STOPPED_MEMORY` (2026-11-22)

- Una invocación con los hashes y política B del paquete DQ47. Preflight vivo
  PASS; carga parcial a 126/399 elementos. STOP por PSI reciente global
  1,018599/1,017411 % some/full, sin deltas de intercambio u OOM.
- Cierre Docker/PID/CUDA verificado; sin evidencia interna de liberación Torch,
  sin inferencia completada. FastAPI incorporó el fallo una vez, sin CT2L.
  [Telemetría, hashes y límites de las conclusiones](DQ_PILOT48_QWEN_E0_RESULT.md).

## DQ-PILOT.47 — Paquete Qwen E0, preparación CPU (2026-11-22)

- [Paquete, hashes y separación de autorizaciones](DQ_PILOT47_QWEN_E0_PACKAGE.md).
  La lectura de archivos acreditó el snapshot; el tokenizer exacto en ARM64
  produjo 203 tokens, sin carga de pesos ni acceso a GPU. FastAPI leyó la sesión
  durable nueva; las pruebas terminales usaron únicamente fixtures aisladas.
- Dos ventanas pasivas durante la preparación: 90,35–90,36 GiB disponibles en
  sus últimas muestras; 2,75 MiB de swap libre, sin deltas de intercambio, PSI
  o reclaim observados dentro de ellas. No equivale a un preflight GPU ni
  demuestra capacidad suficiente durante la carga. No se ejecutó E0.

## DQ-PILOT.46 — Incorporación supervisada con fixtures CPU (2026-11-21)

- [Contrato, pruebas y especificación no ejecutable](DQ_PILOT46_SUPERVISED_RESULTS.md).
  FastAPI consumió terminales de formato nativo con postflight simulado, no
  inferencias reales. Verificó cierre sin salida por PSI, aplicación única tras
  reenvío, aislamiento, recuperación tras reinicio y SSE persistido.
- Firefox CPU observó los diez candidatos y la recuperación tras recargar sin
  lanzar DialogueVPR. Gate A E0–E3 conserva su prueba; Gate B real sigue bloqueado.

## DQ-PILOT.40 — Loader secuencial de Qwen E0, solo CPU (2026-11-20)

- Fuentes: worker histórico cotejado, cabeceras del snapshot, fuentes y versiones
  de la imagen exacta; [informe y hashes](DQ_PILOT40_QWEN_E0_LOAD_REVIEW.md).
- Intervención: `HF_DEACTIVATE_ASYNC_LOAD=1` en módulo aislado, sin modificar
  el worker ni A/B. Conserva dtype BF16, dispositivo y warmup.
- 4/4 pruebas CPU: ruta real del loader con GPT-2 sintético sharded, igualdad de
  pesos y tokens en la fixture, tokenizer y contrato E0 reales sin pesos Qwen.
  Sin medida de pico GB10, GPU, carga Qwen, autorización o nuevo intento.

## DQ-PILOT.39 — Replay CPU del STOP PSI (2026-11-20)

- Fuentes: tres trazas persistidas (SHA-256 en el [informe](DQ_PILOT39_QWEN_E0_PSI_REVIEW.md)); código A/B sin cambios.
- Resultado: A para por swap/reclaim/reclaim; B exige STOP por swap en 1 (traza
  parcial), da WATCH en 2 y STOP PSI reciente en 3 (0,574792/0,574752 %).
  El postflight del 3 supera `avg10` después de la intervención, no en el STOP.
- Verificación: cálculo racional independiente, replay íntegro donde permite el
  formato y 8 tests CPU de B. Sin evidencia suficiente para implementar/activar C;
  pendiente decisión sobre observación focalizada. Sin GPU ni nuevo intento.

## DQ-PILOT.38 — Intento 3 autorizado, FAILED por PSI reciente (2026-11-20)

- Sesión/identidad/paquete y tres hashes exclusivamente autorizados; una invocación.
  Sin modificaciones de código/parámetros/umbral, retry, fallback, red, descarga o GT.
- Preflight vivo PASS; carga CUDA Qwen3-8B real iniciada, último progreso 155/399
  elementos. No carga completa, inferencia completada ni salida Qwen E0.
- STOP host PSI reciente some/full 0,574792/0,574752 % en 9,893 s (umbral 0,10 %).
  avg10 0, reclaim global scan/steal +67, swap/OOM sin delta, cgroup sin señales.
  No se atribuye causalidad; 0 episodios por gate PSI anterior a vigilancia.
- Contenedor 61,226 s; lanzador 71,503 s. MemAvailable mínima 67,554 GiB;
  RSS máximo muestreado 8,553 GiB, no pico CUDA. Carga/inferencia/Torch no disponibles.
- Docker terminado/PID 0, CUDA compute vacío y PID worker ausente verificados.
  Postflight/release persistidos, liberación interna/integral no acreditada.
- Reserva/claim/terminal FAILED cierran la autorización; no reutilizable. Sesión
  original, ambos FAILED anteriores, paquete y código intactos.
- No cuarto intento, CT2L/DQ-Pilot, H33/H38–H61, cambios swap/Compose/frontend
  ni contenedores ajenos; sin commit/push/PR.
- Evidencia: [resultado real DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md).
  Siguiente decisión pendiente del usuario, no iniciada automáticamente.

## DQ-PILOT.38 — Intento 3 preparado con B, sin inferencia (2026-11-20)

- Misma sesión/entrada durable; nueva identidad manual
  `qwen-e0-attempt-3-e22638ec-a5e1-42c2-8750-674e16f1f974`.
- Paquete: `/tmp/opencode/dq-pilot38-qwen-e0-20261120T180859Z/pending/`.
  Política `dq-pilot37-qwen-e0-memory-policy-b-v1` vinculada por hash; A default intacta.
- 122 tests CPU OK; replay real intento 2: A STOP / B vigilancia +67.
- Worker ARM64 real validó código/paquete/manifiesto/tokenizer en CPU, 203 tokens,
  Transformers 5.9.0, sin thinking, carga de modelo o acceso CUDA/red.
- Preflights: 10 muestras/9,392 s y 3/2,080 s; 92,17–92,32 GiB disponibles,
  PSI y deltas swap/reclaim/OOM cero; CUDA compute vacío/Ollama sin modelos.
- Swap libre 2,695 MiB: riesgo persistente, no se modificó ni se presume presión activa.
- Ambos FAILED/artefactos/autorizaciones anteriores y sesión original intactos.
  Nueva autorización solo pendiente; cero aprobación/consumo/reserva GPU.
- Sin Qwen E0 real, CT2L, DQ-Pilot, GT o acceso a H33/H38–H61. Sin cambios frontend.
- Evidencia y SHA-256: [informe DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_AUTHORIZATION.md).
  Siguiente operación pendiente: aprobación expresa Qwen E0 intento 3, no iniciada.

## Cancelación de sesión preparada `4871bc5c` (2026-11-20)

- Cancelada oficialmente antes de autorización/inferencia.
- GPU, búsqueda y rankings: false; autorizaciones invalidadas: 0.
- Registro durable conservado; otras sesiones intactas.
- Chromium: `CANCELLED_SESSION_RECOVERY_PASS`.

## DQ-PILOT.28 — Auditoría viva de mapa (2026-11-20)

- Build usuario observado previamente: `main-DHNQF8WO.js`.
- Build auditado: `dq-pilot28-20261120-v1`, bundle `main-DiLVT2zf.js`.
- HTML no-store; service worker responses 0.
- Chromium: `DQ_PILOT28_LIVE_MAP_AUDIT_PASS`.
- 253 celdas, 19.318 edificios, 5.326 extrusiones, 10.012 calles, 87 agua,
  1.145 landuse; consola/excepciones 0.
- Cero GPU/modelos. Traducción formal sigue false; modo piloto por pregunta
  preparado, no ejecutado.

## DQ-PILOT.27 — Readiness de primera interacción (2026-11-20)

- Dos formularios offline hash-bound preparados; cero inferencia.
- Tests focalizados: 11 passed; frontend: 67 passed, 1 skipped.
- Chromium Compose principal: `DQ_PILOT27_PREPARE_SESSION_BROWSER_PASS`.
- Sesión CPU durable y recuperable, `gpu_used=false`, rankings 0.
- Ninguna sesión técnica se considera piloto humano ni está autorizada para GPU.

## DQ-PILOT.26 — Declaración humana positiva de traducción (2026-11-20)

- El usuario/autor declaró correctas, comprensibles y fieles las 12 traducciones.
- Declaración ligada a reporte/resultados/12 artefactos; outputs inmutables.
- Cuenta como evidencia holística, no como revisión dimensional completa ni
  independiente.
- Revisión formal completa: 0/2. Segunda revisión y suplemento preparados.
- `TRANSLATION_UNAVAILABLE`; promoción no realizada; cero nuevas inferencias.

## DQ-PILOT.26 — Restauración cartográfica y UX (2026-11-20)

- Sin GPU ni inferencias nuevas.
- Assets originales montados read-only; hashes coincidentes.
- Range PMTiles: 206, 64 bytes, total 12.068.745 B.
- Chromium principal: `DQ_PILOT26_MAP_BROWSER_PASS`.
- 253 celdas; 19.318 edificios fuente; 5.326 extrusiones renderizadas; 10.012
  calles; 87 features de agua; 1.145 de landuse.
- Fixture aislado de diálogo: `DQ_PILOT24_BROWSER_PASS`; no evidencia científica.
- Captura SHA-256: `f592998341b60c3e1ed3f9ca174bfe4b4668ffc5115187d67b732513c0cf85e6`.
- Qwen/CT2L/DQ-Pilot no cargados; H33 y H38-H61 sellados.

## DQ-PILOT.25 — Validación GPU Qwen EN-ES (2026-11-20)

- Autorización expresa single-use: una carga, máximo 12 inferencias.
- Modelo: `Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`.
- Dispositivo: NVIDIA GB10; proceso local, offline, sin descargas.
- Resultado: `COMPLETED_PENDING_BILINGUAL_REVIEW`.
- Carga: `87.054,649 ms`; ejecución total: `118.736,067 ms`.
- Inferencias: 12/12; retries 0; fallbacks 0.
- CUDA tras carga: `16.381.490.176 / 16.385.048.576 B`
  allocated/reserved; pico allocated `16.412.408.832 B`.
- Tras `close`: `8.519.680 / 20.971.520 B`; tras exit, cero procesos CUDA.
- Postflight: Ollama vacío, PSI avg10 0, cero swap I/O y OOM; se observaron
  deltas de reclaim directo (`pgscan_direct +8305`, `pgsteal_direct +8215`).
- Output: `/tmp/opencode/dq-pilot25-qwen-translation-validation-v1`.
- Report SHA-256:
  `0290ac53b5e5646485d660601db2deee8618138dfc16849d00e2cfcaa0cbb494`.
- Las 12 salidas pasan inspección estructural preliminar, pero T07, T10 y T12
  requieren especial atención bilingüe. No se promovió el traductor.
- Autorización consumida y no reutilizable. No se ejecutaron CT2L, DQ-Pilot,
  H33 o H38-H61.

## DQ-PILOT.25 — Preflight de orquestación GB10 (2026-11-20)

- Auditoría read-only de evidencia histórica real Qwen3-8B, CT2L/253 y DQ-Pilot.
- Runner de traducción Qwen preparado; `--validate-only` pasó con `gpu_used=false`,
  cero cargas y cero inferencias.
- Qwen y DQ-Pilot locales encontrados; bundles CT2L Madrid no localizados en el
  worktree/árbol principal consultado.
- Primera interacción real congelada, no autorizada y sin respuesta humana.
- No se ejecutaron GPU, modelos, descargas, H33 ni H38-H61.

## DQ-PILOT.25 — Compose principal fail-closed (2026-11-20)

- Comando: `docker compose -f compose.mvp.yaml up -d --build`, con puerto de
  validación 18080 porque 8080 estaba ocupado por un contenedor ajeno no modificado.
- Servicios propios: `atlas-mvp-api` y `atlas-mvp-frontend`, ambos healthy.
- Backend: `dq-pilot-blocked-no-models-loaded`; `DeviceRequests=null`, CUDA no
  inicializada y memoria CUDA 0.
- Chromium sobre el Compose principal:
  `DQ_PILOT25_MAIN_COMPOSE_BROWSER_PASS`.
- Nginx/API/SPA/SSE: PASS. Se detectó y corrigió la validación tardía de un ID SSE
  inexistente antes de abrir `StreamingResponse`.
- Persistencia: marcador durable conservado tras reiniciar el API en el volumen
  `atlas-mvp-dq-state`.
- Cartografía: MapLibre se instanció, pero `map-assets.json` y el PMTiles no están
  presentes porque ambos directorios host por defecto están vacíos. No se
  descargaron artefactos.
- CPU focalizado final: `37 passed`; frontend `64 passed`, `1 skipped`; build
  Vite PASS. El gateway spool privado quedó cubierto por publicación, commit
  terminal y timeout sin retry.
- Inferencia real: cero. Qwen/CT2L/DQ-Pilot no se cargaron. H33 y H38-H61 sellados.

Conservar por separado el protocolo oficial de Nueva York, cuya galería de 100
vecinos se obtiene usando las coordenadas reales de cada consulta, y cualquier
evaluación sobre una galería que no utilice el ground truth para seleccionar
candidatos. Sus métricas no son directamente comparables si cambia la galería.

## Plantilla

Cada ejecución futura debe registrar objetivo, fecha, commits, hardware,
entorno, dataset, checkpoint y hash, configuración, comando, resultados,
métricas, tiempo, memoria, problemas y cambios realizados. Solo se sustituirán
valores pendientes por observaciones reales.

## Aplicación FreeText GPU smoke 2026-11-16

### Objetivo y alcance

Validar una sesión reutilizable autorizada bajo D098, sin VLM, ground truth,
referencias, H38-H61, retries ni campañas adicionales.

### Resultado

- Perfil: `freetext-application-pgx-20261116-v1`.
- Sesión: `freetext-application-7cf633c5-bf33-4acf-9aa7-a0841e0c8c19`.
- Descripción SHA-256:
  `4d77bbff9dd7593266a053ad9e5a4dbc36659d50ec9d1667dd8a902972cdae37`.
- Estado: `failed`, `runtime_error_no_retry`, sin snapshots E0.
- Reserva: una unidad E0 Qwen/CT2L/pregunta, sin refund.
- Modelos cargados: ninguno.

El resource gate observó 99-100 GB disponibles, PSI 0, cero procesos GPU y cero
deltas bloqueantes. Bloqueó por `URLError` al consultar Ollama desde la red
interna. Después se añadió un sidecar allowlist para `/api/ps` y se verificó
`{"models":[]}` desde API, pero el agente no repitió inferencia: otro smoke
automatizado requiere autorización nueva. D098 sí mantiene autorizado el uso
interactivo iniciado por el operador.

## Auditoría de latencia E0 de aplicación 2026-11-16

Se inspeccionó en lectura la sesión iniciada por el operador
`freetext-application-599db399-b8d3-48bd-a172-0fd7628d342a`. El agente no la
inició, no respondió su pregunta y no ejecutó modelos adicionales.

- E0 completo: 134,813 s.
- Qwen por eventos: 119,296 s.
- Generación interna Qwen: 3,046 s.
- Supervisor Qwen: carga visible de 399 pesos durante aproximadamente 93 s.
- CrossText2Loc por eventos: 15,491 s.
- Resultado: 253 candidatos exhaustivos, Top-10 público y primera pregunta.
- Estado al cerrar esta auditoría: `waiting_user`.

La comparación con el MVP residente identifica las cargas repetidas como cuello
de botella dominante. No se modificó el backend porque hacerlo invalidaría la
identidad D098 y la sesión abierta. Véase [APP_PERFORMANCE_AND_UX_AUDIT.md](APP_PERFORMANCE_AND_UX_AUDIT.md).

La sesión se archivó posteriormente, antes del runtime v2, en
`runtime/freetext-application/superseded-sessions/` con manifest
`a06e6401baa785582ece933737420fae0e97eacc0fa1dd96b92c2c420f6312e8`.
El original conserva ranking/eventos y quedó `unknown` por supersession, no por
fallo de inferencia. No se ejecutaron E1-E3.

## Fallo E1 Qwen residente 2026-11-16

- Sesión: `freetext-application-5f0b0122-b141-4489-a0b5-385d342a16af`.
- Perfil: D098 v2, lifecycle `resident-sequential-lazy-v1`.
- Respuesta persistida antes de inferencia; SHA-256 `1c93ebdd…`.
- Qwen: cache hit, carga 0 ms, ejecución 3.677,003 ms.
- Resultado: `ValueError: salida FreeText rechazada por validación`.
- CT2L E1: no iniciado; ranking E0 conservado.
- Evidencia saneada:
  `docs/evidence/freetext-e1-qwen-failure-5f0b0122.json`.
- Limitación: no se persistieron raw output rechazado ni issues; no puede
  atribuirse honestamente el rechazo a una regla concreta sin nueva inferencia.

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
## D113.2: quality gate Qwen3-VL-8B sobre D111

- **Fecha:** 2026-11-17.
- **Alcance:** una carga, 50 inferencias físicas, quality-only, cero retries,
  local-only, sin texto/candidato/geometría/rank/score/GT/labels humanas.
- **Modelo:** `Qwen/Qwen3-VL-8B-Instruct`, revisión `0c351dd...`, BF16/SDPA,
  cuatro shards verificados.
- **Preflight v1:** fallo antes de Torch/carga/inferencia por condición de privacy
  invertida; 0 cargas y 0 llamadas. Worker y autorización regenerados.
- **Ejecución v2:** 50 llamadas y una carga; 2 REVIEW válidos y 48 ERROR
  contractuales; cero retries. Predictions comprometidas antes de abrir fase 1.
- **Evaluación:** decision coverage 0 %, abstención 4 %, error 96 %. Cero falsos
  pases es trivial porque no hubo PASS válido. No apto para D112.
- **Recursos:** carga 98,61 s; ejecución 206,80 s; CUDA pico 18,09/18,18 GB;
  RSS 18,55 GB; red 0 B.
- **Estado:** `TECHNICAL_EXECUTION_COMPLETED`,
  `SCIENTIFIC_QUALITY_GATE_FAILED`, `NO_RETRY`, `NOT_PROMOTED`.
- **Evidencia:** [D1132_QWEN3_VL_QUALITY_PILOT_RESULTS.md](D1132_QWEN3_VL_QUALITY_PILOT_RESULTS.md).
## D114: intento GPU del quality gate rediseñado

- **Fecha:** 2026-11-17.
- **Autorización:** una carga, máximo 12 inferencias, cero retries, XGrammar,
  quality-only, sin red/GT/contexto científico.
- **Preflight:** request/checkpoint/12 imágenes/recursos/runtime PASS.
- **Ejecución:** Qwen3-VL-8B cargó una vez; fallo en `guidance_setup` antes de la
  primera inferencia porque la imagen LMFE no contiene XGrammar.
- **Resultado:** 1 carga, 0 inferencias, 0 retries, sin predicciones ni evaluación
  científica. Autorización consumida.
- **Decisión:** `REDESIGN_REQUIRED`; no sustituir decoder ni reintentar.
- **Evidencia:** [D114_GPU_QUALITY_PILOT_RESULTS.md](D114_GPU_QUALITY_PILOT_RESULTS.md).
## D114.2: piloto GPU v2 del contrato de calidad

- **Fecha:** 2026-11-17.
- **Entorno:** imagen XGrammar D114.1 `sha256:0e7d364e...e8f7df`, preflight interno
  985/985, 0 CUDA/pesos en preflight.
- **Ejecución:** una carga, 12 inferencias, 0 retries, 12 EOS, 25-41 tokens,
  raw/diagnostic/observation/prediction/commit completos.
- **Contrato:** 12/12 válidos; 8 PASS, 4 FAIL, 0 ABSTAIN/ERROR.
- **Humano posterior:** 11 acceptable/1 limited; TP=8, FP=0, TN=1, FN=3;
  precision PASS 100 %, false-fail 27,3 %, accuracy 75 %.
- **Recursos:** carga 92,60 s; ejecución 131,64 s; CUDA 17,85/17,89 GB; RSS
  18,58 GB; red 0.
- **Decisión:** `CONTINUE_VALIDATION`, sin promoción ni alimentación D112.
- **Evidencia:** [D1142_QWEN_QUALITY_GPU_PILOT_RESULTS.md](D1142_QWEN_QUALITY_GPU_PILOT_RESULTS.md).

## D114.3: preparación CPU de validación ampliada

- **Fecha:** 2026-11-17.
- **Ejecución:** CPU-only; auditoría de 683 entradas cacheadas, 682 hashes únicos,
  630 pins y pool cache-only de 53; cero red, descargas, GPU o modelos.
- **Muestra:** 74 vistas: 50 D111 y 24 cache-only; 12 predicciones D114.2
  reutilizables y máximo 62 inferencias físicas futuras.
- **Estratos adicionales:** 4 por cola de edge variance, oscuridad, brillo y
  contraste; 4 panorámicas; 4 controles hash. Las métricas CPU no son labels.
- **Humano:** paquete ciego de 24 vistas listo, sin IDs/procedencia/estratos/
  outputs/contexto; anotación todavía pendiente.
- **Estado:** `SAMPLE_IMAGES_FROZEN`, `HUMAN_ANNOTATION_PENDING`,
  `GPU_NOT_AUTHORIZED`, `NOT_FED_TO_D112`.
- **Evidencia:** [D1143_MAPILLARY_QUALITY_VALIDATION_PROTOCOL.md](D1143_MAPILLARY_QUALITY_VALIDATION_PROTOCOL.md).

## D114.3: preparación de revisión humana ciega

- **Fecha:** 2026-11-17.
- **Integridad:** 24/24 JPEG custodiales y checksums PASS; 74 SHA únicos, 12
  predicciones D114.2 congeladas y 62 imágenes pendientes disponibles.
- **Entrega:** paquete v2 aislado con HTML, instrucciones y 24 alias; sin hashes,
  IDs, estratos, métricas CPU, outputs o contexto científico.
- **Validación:** submission y commit tienen schemas separados; el validator fija
  sample/fixture/bytes, invariantes, atestación y commitment reproducible.
- **Acceso:** servidor temporal solo `127.0.0.1:18765`; smoke HTTP PASS; sin
  modificación de contenedores.
- **Estado:** `HUMAN_ANNOTATION_PENDING`, `ANNOTATION_NOT_COMMITTED`,
  `GPU_NOT_AUTHORIZED`.
- **Evidencia:** [D1143_HUMAN_ANNOTATION_PREPARATION.md](D1143_HUMAN_ANNOTATION_PREPARATION.md).

## D114.3: ejecución GPU ampliada

- **Fecha:** 2026-11-17.
- **Humano:** 24/24 válidas; 23 acceptable/1 limited; commitment
  `cff34406...b7aba`, commit SHA `c80bc5fe...9862b`, sin contaminación.
- **Muestra:** 74 SHA únicos; referencias 67 acceptable, 6 limited, 1 reject; 62
  imágenes pendientes verificadas.
- **Preflight:** imagen/XGrammar/bindings/HF/985 replay/pesos/fixture/recursos/
  runtime PASS; red/GT/labels/contexto prohibidos.
- **Ejecución:** una carga, 3 inferencias físicas, 0 retries, 3 ERROR, 0 outputs
  válidos; parada `more_than_2_errors_in_first_5_calls`; 59 no ejecutadas.
- **Causa:** root read-only impide crear `/root/.triton`; 0 tokens y 0 raw en las
  tres llamadas.
- **Recursos:** carga 94,53 s; total 97,70 s; CUDA 17,85/17,89 GB; RSS 18,58 GB.
- **Global:** 8 PASS, 4 FAIL reutilizados, 3 ERROR, 59 NOT_EXECUTED; cobertura
  12/74; las métricas visuales no cambian respecto de D114.2.
- **Decisión:** `REDESIGN_QUALITY_GATE`; sin promoción, D112, D115 o integración.
- **Evidencia:** [D1143_MAPILLARY_QUALITY_VALIDATION_RESULTS.md](D1143_MAPILLARY_QUALITY_VALIDATION_RESULTS.md).

## D114.4: preflight CPU de caché Triton

- **Fecha:** 2026-11-17.
- **Causa:** XGrammar CUDA usa kernel Triton; FileCacheManager resuelve
  `/root/.triton/cache` desde HOME `/root`; rootfs D114.3 era read-only.
- **Corrección:** tmpfs dedicado `/run/d1144-triton`, `TRITON_CACHE_DIR` explícito
  y cachés HOME/HF/TorchInductor bajo `/tmp`; rootfs y red siguen cerrados.
- **Preflight:** write/flush/fsync/read/delete en cuatro rutas; `/root/.triton`
  ausente; Torch no importado durante probes, CUDA false, pesos false; D114.1
  985/985 heredado.
- **Negativos:** mount ausente/read-only, path cambiado, backend remoto, wrapper
  read-only y entorno cambiado: 6/6 rechazados.
- **Artefacto:** preflight `65058012...afb8`, ID
  `d1144-preflight-sha256-a8815bc9...6f72`.
- **Estado:** `GO_FOR_NEW_GPU_AUTHORIZATION`, request `approved=false`, 0 GPU.
- **Evidencia:** [D1144_TRITON_CACHE_PREFLIGHT_AND_RECOVERY.md](D1144_TRITON_CACHE_PREFLIGHT_AND_RECOVERY.md).

## D114.5: recuperación GPU del quality gate

- **Fecha:** 2026-11-17.
- **Autorización:** independiente SHA `b8564651...9b9ae`; request D114.4
  permanece `approved=false`; una carga/62 calls/0 retries.
- **Preflight:** overlays, tmpfs Triton, caches auxiliares, output parent,
  XGrammar, 985 replay, 62 imágenes, pesos, recursos/runtime PASS.
- **Ejecución:** 62/62 EOS, 25-41 tokens; 40 PASS, 16 FAIL, 6 ABSTAIN, 0 ERROR;
  raw/observation/prediction/commit completos.
- **Global 74:** TP=48, FP=0, TN=7, FN=13; PASS precision 100 %, false-fail
  21,3 %, selective accuracy 80,9 %, coverage 91,9 %.
- **Panorama:** false-fail 63,6 % frente a 12 % convencional; las siete
  `SEVERE_ARTIFACTS` son panorámicas, humanas acceptable y FAIL.
- **Recursos:** carga 91,79 s; total 275,98 s; CUDA 18,10/18,19 GB; RSS 18,58 GB.
- **Decisión:** `REDESIGN_QUALITY_GATE`; sin promoción, D112 o D115.
- **Evidencia:** [D1145_MAPILLARY_QUALITY_GPU_RECOVERY_RESULTS.md](D1145_MAPILLARY_QUALITY_GPU_RECOVERY_RESULTS.md).

## D114.6: auditoría CPU y simulación de rediseño

- **Fecha:** 2026-11-17.
- **Alcance:** 74 outputs congelados; 13 false FAIL, 6 ABSTAIN, 7 negativas,
  7 SEVERE_ARTIFACTS y 10 OVEREXPOSED; cero GPU/modelo/red.
- **Hallazgo:** 7/7 SA son panorámicas, humanas acceptable y FAIL; false-fail
  panorámico 63,6 % frente a 12 % convencional.
- **Simulación:** candidata A+C+D+E post hoc produce 48 PASS/10 FAIL/16 ABSTAIN,
  false-fail 5,9 %, pero fue diseñada con labels y no valida generalización.
- **Disponibilidad:** tras excluir secuencias development quedan 4 panorámicas y
  66 convencionales independientes; panorama insuficiente para gate recomendado.
- **Estado:** `NEEDS_MORE_DIAGNOSTIC_EVIDENCE`; requiere revisión causal de 26
  casos y negativos panorámicos independientes.
- **Evidencia:** [D1146_MAPILLARY_QUALITY_GATE_REDESIGN.md](D1146_MAPILLARY_QUALITY_GATE_REDESIGN.md).

## D114.8: diagnóstico asistido y cierre conservador

- **Fecha:** 2026-11-17.
- **Revisión:** 26/26 válidos, submission `a8bfaed2...7d11`, salida custodial
  `8e0cc832...8777`; revisión humana con asistencia IA, no independiente.
- **Diagnóstico:** 6 proyección normal, 12 defecto no severo, 2 severo, 5 mixed,
  1 uncertain; 0 sobreexposición global severa; 3 stitching limitado.
- **Policy:** D114.8 offline, SA panorámico y OE no corroborado → ABSTAIN; nunca
  FAIL→PASS; corroboración grave preserva FAIL.
- **Simulación development:** 48 PASS/10 FAIL/16 ABSTAIN; TP=48, FP=0, TN=7,
  FN=3; coverage 78,4 %, false-fail 5,9 %; no validación independiente.
- **Decisión:** `CLOSE_WITH_CONSERVATIVE_POLICY`; quality no bloquea selector,
  pero usa alternativas/fallback y no se integra automáticamente.
- **Evidencia:** [D1148_MAPILLARY_QUALITY_FINAL_DIAGNOSIS_AND_CLOSURE.md](D1148_MAPILLARY_QUALITY_FINAL_DIAGNOSIS_AND_CLOSURE.md).

## D115: señales CPU y orquestación S2-A

- **Fecha:** 2026-11-17.
- **Implementación:** relevance metadata NOT_IMPLEMENTED, representativeness
  association-aware NOT_IMPLEMENTED, diversidad dHash/secuencia y reserva S2-A.
- **Automático real:** 50/50 relevance y 50/50 representativeness NOT_IMPLEMENTED;
  0/18 selected, 18 insufficient; quality D114.8 9 FAIL/9 ABSTAIN.
- **Techo humano:** 37 asociaciones completas; 13/18 selected, 11 interiores y 2
  exteriores mediante D112 inmutable; no capability automática.
- **Tests:** suite combinada D112/D113/D114.8/D115, 55 PASS.
- **Dependencia:** VLM relevance image-only y representativeness candidate-image;
  request máximo 100 calls, `approved=false`, 0 GPU.
- **Decisión:** `S2A_MECHANICS_IMPLEMENTED`, `NEEDS_VALIDATED_SEMANTIC_EVALUATORS`.
- **Evidencia:** [D115_MAPILLARY_VISUAL_RELEVANCE_AND_REPRESENTATIVENESS.md](D115_MAPILLARY_VISUAL_RELEVANCE_AND_REPRESENTATIVENESS.md).

## D115.1: contratos y preflight semántico

- **Fecha:** 2026-11-17.
- **Contratos:** relevance image-only; suitability observable con contexto
  abstracto; exterior ABSTAIN, sin inferencia de celda/geografía.
- **Exhaustivo:** relevance 192/192 XGrammar (2 PASS/4 FAIL/186 ABSTAIN);
  suitability 64/64 y 768 mappings (4 PASS/4 FAIL/760 ABSTAIN), 0 PASS exterior.
- **Tokens:** máximo 35, budget 96, reserva 61; adversariales fail-closed.
- **Fixture:** 50 SHA únicos, 27 interiores, 23 exteriores host-abstain; cero labels
  o contexto prohibido.
- **Campaña:** una carga, 77 calls, 0 retries, ~323 s, techo 480 s; request
  `approved=false`, 0 GPU.
- **Decisión:** `GO_FOR_GPU_AUTHORIZATION` para diagnóstico development, sin
  promoción automática.
- **Evidencia:** [D1151_MAPILLARY_SEMANTIC_EVALUATORS_PREFLIGHT.md](D1151_MAPILLARY_SEMANTIC_EVALUATORS_PREFLIGHT.md).

## D115.2: campaña GPU semántica

- **Fecha:** 2026-11-17.
- **Ejecución:** una carga, 77 calls, 77 EOS, 31-46 tokens, 66 PASS/11 ABSTAIN,
  0 FAIL/ERROR/retries; raw/observation/prediction/commit completos.
- **Relevance:** 43 PASS/7 ABSTAIN; TP=43, FP=0; única negativa abstained,
  resultado inconcluso para seguridad.
- **Suitability:** 23 PASS/27 ABSTAIN; TP=22, FP=1; falso PASS sobre
  partially_representative.
- **S2-A simulada:** 18 asociaciones completas, 10/18 selected, todas interiores;
  incluye el falso PASS y no se proyecta a D112.
- **Recursos:** carga 94,45 s; total 403,57 s; CUDA 18,10/18,19 GB; RSS 18,58 GB.
- **Decisión:** `CLOSE_WITH_FALLBACK`; no integración, D112 o DQ-Pilot.
- **Evidencia:** [D1152_MAPILLARY_SEMANTIC_GPU_EVALUATION_RESULTS.md](D1152_MAPILLARY_SEMANTIC_GPU_EVALUATION_RESULTS.md).

## DQ-Pilot: preparación de evaluación controlada

- **Fecha:** 2026-11-17.
- **Implementación real:** política Atlas determinista + Qwen textual + CT2L;
  DQ-Pilot oficial documental, no implementado/ejecutado.
- **Protocolo:** A0/A1/A2/A3 pareados, respuestas A2/A3 compartidas, universo 253,
  GeoRecall@10(100 m) primaria, GT solo post-freeze.
- **Estado datos:** H26 A3 E0-E2 y 3 respuestas, sin A2/E3; H27 request pendiente;
  seis consultas sin trayectoria/respuestas.
- **Readiness:** 0/8 ready, 8/8 blocked; audit SHA `aa433876...df47`.
- **Restricciones:** S2-A D115.2 no permitida, S2-H development-only, H38-H61
  cerrado, sesión D098 intacta, 0 GPU.
- **Decisión:** `PILOT_NOT_READY`, requiere respuestas humanas y rankings pareados.
- **Evidencia:** [DQ_PILOT_DIALOGUEVPR_EVALUATION_PREPARATION.md](DQ_PILOT_DIALOGUEVPR_EVALUATION_PREPARATION.md).

## DQ-DEV.1: estación y planes pareados

- **Fecha:** 2026-11-17.
- **H26:** ES0-ES3 y A3 E0-E2 preservados; A0 histórico Top-50 insuficiente;
  plan 3 CT2L nuevos para endpoint ronda 2, sin repetir respuestas.
- **H27-H37:** 7 planes, 9 pasos por consulta, automatic-next false; presupuesto
  21 Qwen, 42 CT2L, 21 respuestas, 0 retries; todo `approved=false`.
- **Backend:** estación CPU aislada, import checkpoints/A0-A3, respuesta
  idempotente pending-transition, 0 inference calls.
- **Frontend:** páginas respondent/operator separadas, recovery y ranking history;
  producción D098 sin imports/routes/mounts development.
- **Evaluación:** A0/A1/A2/A3 y GeoRecall@10(100m) post-freeze implementados CPU,
  no ejecutados con GT.
- **Tests:** backend/protocolo/API y 58 frontend PASS salvo 1 skip; build 3 páginas;
  Firefox 8 consultas y separación de roles.
- **Decisión:** `BLOCKED_WITH_SPECIFIC_DEPENDENCIES`; falta runner genérico,
  autorizaciones y respuestas humanas.
- **Evidencia:** [DQ_DEV1_DIALOGUEVPR_PAIRED_EVALUATION_READINESS.md](DQ_DEV1_DIALOGUEVPR_PAIRED_EVALUATION_READINESS.md).

## DQ-DEV.2: runner genérico CPU

- **Fecha:** 2026-11-18.
- **Motor:** answer/retrieval/paired, puertos inyectables, transition/call IDs,
  autorización por call, checkpoints atómicos y resume idempotente.
- **CT2L:** worker exhaustivo ES/EN k=253 y adapter pre-load; no ejecución real.
- **H26:** tres requests pending A0/R0, A2/R1 y A2/R2; una carga/call cada uno,
  cero retries, históricos intactos.
- **H27-H37:** siete templates secuenciales; call IDs se materializan tras cada
  respuesta humana; no auto-next.
- **Tests:** 14 motor/adapters/request PASS; CLI fake ejecuta una call y resume sin
  repetir; 0 GPU/modelos.
- **Decisión:** `READY_FOR_H26_RETRIEVAL_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV2_GENERIC_DIALOGUE_RUNNER_READINESS.md](DQ_DEV2_GENERIC_DIALOGUE_RUNNER_READINESS.md).

## DQ-DEV.3: intento controlado A0/R0 H26

- **Fecha:** 2026-11-18.
- **Preflight:** v1 bloquea por incompatibilidad nominal del gate sin carga; v2
  D097 PASS, D098 único PID, Ollama vacío, PSI/deltas swap/reclaim/OOM 0.
- **Autorizaciones:** tres nuevas; A0 consumida, A2/R1–R2 no consumidas.
- **Ejecución:** A0 worker returncode 1 en 2,10 s, RSS 934.424 KiB; no ranking,
  segundo PID GPU o recuperación completada; 0 retries.
- **Persistencia:** worker request `c791b6fc...f916`, checkpoint terminal
  `9d6f91b5...f67b`.
- **Integridad:** H26/A3/respuestas/D098/H38–H61 intactos; GT no usado.
- **Decisión:** `PARTIAL_EXECUTION_WITH_CHECKPOINTS`.
- **Evidencia:** [DQ_DEV3_H26_EXHAUSTIVE_RETRIEVAL_RESULTS.md](DQ_DEV3_H26_EXHAUSTIVE_RETRIEVAL_RESULTS.md).

## DQ-DEV.4: forense y supervisor CT2L observable

- **Fecha:** 2026-11-18.
- **Diagnóstico:** runtime host heredado sin Torch/CLIP/NumPy; adapter congelado
  perdió stderr. Excepción histórica concreta irrecuperable.
- **Corrección:** Docker F511/image ID, mounts read-only, red none, basename CLIP
  exacto, supervisor attempt/stdio/returncode/tiempos/universo.
- **CPU:** 14 tests de éxito/fallos/idempotencia/consumo PASS; dry-run PASS sin
  subprocess, Torch, CUDA o modelos.
- **Nuevo A0:** request `bee2ca5e...c77b5`, pending/false, cero retries; A2 no
  reutilizadas.
- **Decisión:** `READY_FOR_NEW_A0_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV4_CT2L_FAILURE_DIAGNOSIS_AND_RECOVERY_READINESS.md](DQ_DEV4_CT2L_FAILURE_DIAGNOSIS_AND_RECOVERY_READINESS.md).

## DQ-DEV.5: preflight A0 bloqueado por integridad

- **Fecha:** 2026-11-18.
- **Identidades:** plan/request/manifest/supervisor/adapter/worker/model PASS.
- **Bloqueo:** supervisor hashea IDs en orden de ranking contra orden canónico de
  galería; A3/E0 tiene mismo set 253 y orden distinto, por lo que falla cerrado.
- **Defecto adicional:** scores finitos/monótonos no validados.
- **Recursos:** observación read-only segura, pero `stable-swap-v2` no ejecutado
  porque el gate contractual falla primero.
- **Ejecución:** 0 autorización, 0 attempt, 0 Docker GPU, 0 CT2L, 0 retries.
- **Decisión:** `BLOCKED_BY_INTEGRITY_FAILURE`.
- **Evidencia:** [DQ_DEV5_H26_A0_DOCKER_RETRIEVAL_RESULT.md](DQ_DEV5_H26_A0_DOCKER_RETRIEVAL_RESULT.md).

## DQ-DEV.5.1: corrección CPU del validador CT2L

- **Fecha:** 2026-11-18.
- **Contrato:** set 253 independiente de orden; orden/scores/posiciones con hashes
  separados; scores finitos `[-1,1]`, no crecientes; tie exacto por ID ascendente.
- **Histórico:** A3/E0 PASS read-only; H26 SHA intacto.
- **Tests:** 15 v3 y 30 supervisor/recovery PASS.
- **A0:** request `d3ec533f...87b07`, pending/false; call nueva; A2 no reutilizada.
- **Dry-run:** `5b6a3fb9...42919`, 0 subprocess/GPU/Torch/CUDA/consumo.
- **Decisión:** `READY_FOR_A0_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV51_CT2L_RANKING_VALIDATOR_CORRECTION.md](DQ_DEV51_CT2L_RANKING_VALIDATOR_CORRECTION.md).

## DQ-DEV.5.2: ejecución A0 observable

- **Fecha:** 2026-11-18.
- **Preflight:** stable-swap-v2 PASS; D098 único PID; RAM ~66 GB; PSI/deltas 0.
- **Autorización:** A0 única `3bfed477...2923c`, consumida; 0 retries.
- **Fallo:** pre-model, rc 1, 1,468 s; `git rev-parse HEAD` rc 128 en CVG mount;
  falta `safe.directory` en comando Docker.
- **Observabilidad:** attempt `7580b4db...04ec7`, supervisor
  `6f652d06...3972`, stderr completo 2211 B.
- **Recursos:** ningún segundo PID GPU, ranking ausente, D098 intacto.
- **Decisión:** `FAILED_WITH_OBSERVABLE_DIAGNOSTICS`.
- **Evidencia:** [DQ_DEV52_H26_A0_EXECUTION_RESULT.md](DQ_DEV52_H26_A0_EXECUTION_RESULT.md).

## DQ-DEV.5.3: corrección Git runtime CVG

- **Fecha:** 2026-11-18.
- **Fix:** `safe.directory=/workspace/resources/external/CVG-Text` mediante tres
  variables process-only; sin global/wildcard/permisos.
- **Preflight real:** F511 sin GPU, rc 0, stdout commit completo esperado, stderr
  vacío; 0 Torch/CUDA/modelos/red.
- **Tests:** 25 Git/recovery/supervisor PASS.
- **A0:** adapter `f50d39d4...afff`, request `9b114c25...f425`, pending/false;
  autorización DQ-DEV.5.2 prohibida.
- **Dry-run:** `7e17b693...fbad`, 0 subprocess/consumo/GPU.
- **Decisión:** `READY_FOR_NEW_A0_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV53_CVG_GIT_RUNTIME_FIX_AND_A0_READINESS.md](DQ_DEV53_CVG_GIT_RUNTIME_FIX_AND_A0_READINESS.md).

## DQ-DEV.5.4: intento A0 con Git corregido

- **Fecha:** 2026-11-18.
- **Preflights:** Git rc 0/commit correcto; stable-swap-v2 PASS previo.
- **Autorización:** A0 `b3b8990c...c406`, consumida; cero retries.
- **Fallo:** `model.eval().to(cuda)` → CUDA OOM → ModelCompatibilityError;
  7,020 s supervisor, sin retrieval/ranking.
- **Recursos:** solo PID D098 observado; RAM mínima 58,16 GB; PSI avg10 máximo
  2,17 durante carga fallida.
- **Persistencia:** attempt `dad215ad...3db3`, supervisor `4b83ddf3...00be`,
  stderr 2650 B; idempotencia sin executor PASS.
- **Integridad:** D098/H26/H38-H61 intactos; 0 A2/Qwen/GT.
- **Decisión:** `FAILED_WITH_OBSERVABLE_DIAGNOSTICS`.
- **Evidencia:** [DQ_DEV54_H26_A0_RECOVERY_RESULT.md](DQ_DEV54_H26_A0_RECOVERY_RESULT.md).

## DQ-DEV.5.5: liberación Docker para ventana CT2L

- **Fecha:** 2026-11-18.
- **Auditoría:** D098 era PID 2577213 dentro de API; sesión waiting, lock libre,
  E0-E2 completados; estado/rankings/SQLite persistidos en `atlas-app-state`.
- **Acción:** stop exclusivo de tres contenedores; frontend/monitor exit 0, API
  exit 143/SIGTERM, sin OOM; no rm/volumes/images/prune.
- **Recursos:** 57→79 GiB disponibles; compute PID desaparece; contenedores
  detenidos preservados.
- **Gate:** stable-swap-v2 PASS con 0 compute, ~85,5 GB, PSI/deltas 0.
- **A0:** request `197d17cd...96a3d`, pending/false; dry-run 0 ejecución.
- **Decisión:** `READY_FOR_NEW_A0_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV55_DOCKER_RESOURCE_RELEASE_AND_CT2L_READINESS.md](DQ_DEV55_DOCKER_RESOURCE_RELEASE_AND_CT2L_READINESS.md).

## DQ-DEV.5.6: H26 A0/R0 completado

- **Fecha:** 2026-11-18.
- **Ventana:** Atlas detenido, cero compute, preflights Git/memoria PASS.
- **Ejecución:** un contenedor CT2L, Docker exit 0, retrieval 327,945 ms, 0 retry.
- **Ranking:** 253 candidatos, SHA `592a9d4b...f6a7`, set/order/scores V3 PASS,
  GT/red/referencias false.
- **Incidencia:** output root:root 0600; supervisor host falla post-output.
  chmod 0644 vía contenedor no GPU conserva SHA; supervisor terminal recuperado
  `59cf4779...59c1` e idempotencia PASS.
- **Integridad:** volumen D098/históricos intactos; contenedores siguen detenidos;
  no Qwen/A2/H27.
- **Decisión:** `H26_A0_R0_COMPLETED`.
- **Evidencia:** [DQ_DEV56_H26_A0_POST_RESOURCE_RELEASE_RESULT.md](DQ_DEV56_H26_A0_POST_RESOURCE_RELEASE_RESULT.md).

## DQ-DEV.5.7: publicación pública y A2/R1

- **Fecha:** 2026-11-18.
- **Fix:** helper `6e5198ca...3eca`, worker `ae13453a...887b`; fchmod 0644
  antes de fsync/publicación hard-link no-clobber.
- **Tests:** atomicidad/umask/idempotencia/fail-closed/cross-UID/F511 CPU PASS.
- **Linaje:** ES1 `30103123...2fa4`, literal humano `c8e9d83e...a4a6`, A0/R0
  reutilizado solo en ronda 0 y preservado.
- **Ejecución:** A2/R1 exit 0, 253 candidatos, ranking
  `f6042894...64a0`, supervisor `9de26c81...491d`, stderr vacío, 0 retries.
- **Publicación:** ranking 0644 legible directamente; sin reparación post-output.
- **Decisión:** `H26_A2_R1_COMPLETED`.
- **Evidencia:** [DQ_DEV57_H26_A2_R1_EXECUTION_RESULT.md](DQ_DEV57_H26_A2_R1_EXECUTION_RESULT.md).

## DQ-DEV.5.8: H26 A2/R2 y comparación no-GT

- **Fecha:** 2026-11-18.
- **Linaje:** ES2 `88fe76ce...3d4e`; respuestas humanas 1/2 en orden, replay
  corregido `875c00c9...34c8`; cero Qwen/GT.
- **Ejecución:** una llamada A2/R2, exit 0, ranking 253
  `4cae4850...d23a`, 0644, supervisor `7c533271...b928`, idempotencia PASS.
- **Comparación:** J@10 A0-R1 0,6667; R1-R2 0,8182; A0-R2 0,8182; cambios
  Top-10/Top-1 reportados sin atribución geográfica.
- **Integridad:** A0/R1/volumen D098/H26/H38-H61 intactos; no R3/E3/H27.
- **Decisión:** `H26_A2_R2_COMPLETED`.
- **Evidencia:** [DQ_DEV58_H26_A2_R2_EXECUTION_AND_RANKING_COMPARISON.md](DQ_DEV58_H26_A2_R2_EXECUTION_AND_RANKING_COMPARISON.md).

## DQ-DEV.5.9: consolidación H26 y cohorte

- **Fecha:** 2026-11-18.
- **H26:** bundle A0/A1/A2/A3 primario completo; A1=A3/E0 y A2/R0=A0 como
  aliases exactos; R3/E3 ausentes explícitos.
- **Cohorte:** H27–H37, 7 ES0 y 0 reformulaciones/preguntas/respuestas/rankings
  exhaustivos reales.
- **Requests:** 7 CT2L A0 + 7 Qwen E0 pending; 0 aprobados/ejecutados.
- **Presupuesto:** 42 CT2L + 21 Qwen + 21 respuestas; dedup exacta aplicada.
- **Tests:** bundle/linaje/separación/presupuestos/inventario PASS.
- **Decisión:** `H26_BUNDLE_AND_COHORT_READY`.
- **Evidencia:** [DQ_DEV59_H26_BUNDLE_AND_COHORT_READINESS.md](DQ_DEV59_H26_BUNDLE_AND_COHORT_READINESS.md).

## DQ-DEV.6.0: H27 A0/R0

- **Fecha:** 2026-11-18.
- **Input:** ES0 original `8e1a474d...37ba`, sin respuestas/reformulación.
- **Ejecución:** una llamada CT2L, exit 0, ranking 253
  `ef27a1e1...806f`, 0644, supervisor `ce6ae903...bbcc`, idempotencia PASS.
- **Recursos:** Atlas detenido, PSI 0, compute efímero y cero compute final.
- **Qwen:** request E0 y snapshot disponibles; adapter/worker integrado aún no
  congelado como plan paired ejecutable; 0 inferencias Qwen.
- **Restante:** 41 CT2L, 21 Qwen, 21 respuestas.
- **Decisión:** `H27_A0_R0_COMPLETED`.
- **Evidencia:** [DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md](DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md).

## DQ-DEV.6.1: integración CPU Qwen H27/E0

- **Fecha:** 2026-11-18.
- **Audit:** prompt/generación/modelo/worker histórico y adapter paired revisados.
- **Snapshot:** 30 files/5 shards/16,397 GB, manifest `d95b...1570` reconstruido
  metadata-assisted sin Torch/CUDA/model load.
- **Adapter:** `1eb68bfe...b211`, supervisor `43b7c96e...f913`; artifact histórico +
  proyección plana 0644 compatible con CompilerPort.
- **Plan:** `442908ab...ed86`, request `eaaf572f...c51d8`, pending/false.
- **Tests/dry-run:** 9 PASS; 0 Qwen/CT2L/GPU.
- **Decisión:** `H27_QWEN_READY_FOR_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV61_H27_QWEN_PAIRED_ADAPTER_READINESS.md](DQ_DEV61_H27_QWEN_PAIRED_ADAPTER_READINESS.md).

## DQ-DEV.6.2: implementación DialogueVPR visual

- **Fecha:** 2026-11-18.
- **Policy:** `dialoguevpr_qwen3_vl_visual_questions_v1`; VLM selecciona/formula,
  host valida y añade incertidumbre, fallback determinista deshabilitado.
- **Evidencia:** panel metadata-only/geometry/cache/F3, sin GT/rank/score al VLM.
- **Flujo:** transcript literal → Qwen texto/CT2L port → VLM questioner, max3 y
  ranking final tras respuesta 3.
- **Piloto:** H26 sobre A3/E0, 4 candidatos/imágenes/secuencias, profile/auth
  pending y validate-only PASS.
- **Tests:** 52 Python + 59 frontend (1 skip), 0 inferencias.
- **Decisión:** `VISUAL_DIALOGUEVPR_IMPLEMENTED_READY_FOR_PILOT`.
- **Evidencia:** [DQ_DEV62_DIALOGUEVPR_QWEN3VL_QUESTION_GENERATOR_IMPLEMENTATION.md](DQ_DEV62_DIALOGUEVPR_QWEN3VL_QUESTION_GENERATOR_IMPLEMENTATION.md).

## DQ-DEV.6.3: gate de panel visual H26/E0

- **Fecha:** 2026-11-18.
- **Identidad:** policy/selector/orquestador/worker y plan/profile/request/context
  coinciden con DQ-DEV.6.2.
- **CPU:** 4/4 quality screen, 0 exact duplicates, 0 dHash near-duplicates,
  distancias 24–42; sin GT/GPU.
- **Bloqueo:** no hay revisión humana visual exacta de los cuatro hashes; métricas
  automáticas no demuestran discriminación/representatividad/answerability.
- **Review:** paquete ciego `c529008d...7d5e`, HTML `611a9bc...a396`, pending.
- **Ejecución:** 0 inferencias, autorización no consumida, sin stable-swap.
- **Decisión:** `H26_VISUAL_E0_BLOCKED_BY_PANEL`.
- **Evidencia:** [DQ_DEV63_H26_VISUAL_QUESTION_GPU_PILOT_RESULT.md](DQ_DEV63_H26_VISUAL_QUESTION_GPU_PILOT_RESULT.md).

## DQ-DEV.6.4: revisión humana y fallo pre-import visual

- **Fecha:** 2026-11-18.
- **Review:** I1-I4 quality acceptable/representative, hash-bound; rasgos y gates
  semánticos no evaluados, diferidos post-pregunta.
- **Panel:** `H26_VISUAL_PANEL_APPROVED`, gate `9ef935c9...f513`.
- **Preflight/auth:** PASS; autorización `1d45f079...d359c`, una call, consumida.
- **Fallo:** Python host sin Torch, rc1 antes de model load; 0 inferencias/GPU,
  sin ASK/STOP/fallback.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV64_H26_VISUAL_PANEL_REVIEW_AND_GPU_PILOT_RESULT.md](DQ_DEV64_H26_VISUAL_PANEL_REVIEW_AND_GPU_PILOT_RESULT.md).

## DQ-DEV.6.5: launcher Docker F511 y fallo Triton en generación

- **Fecha:** 2026-11-18.
- **Corrección:** launcher Docker F511 hash-bound, rootfs/red/mounts aislados;
  worker/policy/panel/prompt intactos.
- **Validate:** primer intento CPU detectó XGrammar ausente; segundo PASS mediante
  mounts read-only de XGrammar/tvm-ffi D114.1, sin modelo/CUDA/inferencia.
- **Preflight/auth:** `stable-swap-v2` PASS; autorización nueva
  `1e0d865b...6832e`, una call, consumida; autorización DQ-DEV.6.4 no reutilizada.
- **Ejecución:** una carga (92,691 s) y una llamada física; fallo en generación
  antes del primer token porque `/tmp` era `noexec` y Triton no pudo mapear su SO.
- **Resultado:** 0 tokens, sin ASK/STOP/ABSTAIN/pregunta/fallback, cero retries.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV65_H26_VISUAL_DOCKER_LAUNCHER_RETRY_RESULT.md](DQ_DEV65_H26_VISUAL_DOCKER_LAUNCHER_RETRY_RESULT.md).

## DQ-DEV.6.6: caché Triton corregida y salida JSON truncada

- **Fecha:** 2026-11-18.
- **Corrección:** cache privada `/run/dq66-triton` tmpfs `rw,exec,nosuid,nodev`;
  `/tmp` mantiene `noexec`, rootfs read-only, red none y `cap-drop ALL`.
- **Validate:** mounts/variables/escritura/espacio PASS; una SO copiada a la cache
  se cargó con `ctypes`; cero CUDA/modelo/inferencia.
- **Preflight/auth:** stable-swap PASS; autorización nueva `5a1ab236...bd1e`, una
  call, consumida; autorizaciones DQ-DEV.6.4/6.5 no reutilizadas.
- **Ejecución:** una carga, una generación, 160 tokens, 160 calls XGrammar; cache
  Triton operativa y máximo observado 18.130 MiB GPU.
- **Fallo:** al alcanzar `max_new_tokens=160`, JSON incompleto;
  `JSONDecodeError` post-generación. Sin raw publicado ni decisión/pregunta válida.
- **Resultado:** sin ASK/STOP/ABSTAIN/fallback/retry; validación estructural FAIL y
  semántica no aplicable.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV66_H26_VISUAL_TRITON_CACHE_FIX_AND_INFERENCE_RESULT.md](DQ_DEV66_H26_VISUAL_TRITON_CACHE_FIX_AND_INFERENCE_RESULT.md).

## DQ-DEV.6.7: presupuesto 512, ASK real rechazado por seguridad

- **Fecha:** 2026-11-18.
- **Cambio:** worker V2 con `max_new_tokens=512` y raw durable antes de parse;
  prompt/schema/panel/contexto/policy/modelo intactos.
- **Validate/gate:** F511/Triton/SO/512/raw PASS; stable-swap PASS; autorización
  nueva `3375d1da...b9b61`, una call, consumida.
- **Ejecución:** una carga, una generación, 195 tokens, stop token, JSON/schema/
  materialización/commit PASS; máximo observado 18.130 MiB GPU.
- **ASK:** C1/C4, I1/I4, O1/O4/O9/O13; pregunta sobre el nombre de un
  establecimiento con cierre verde.
- **Rechazo:** aliases internos en justificación, presuposición definida y tipo
  `visual_attribute` incoherente con petición de signage/nombre.
- **Resultado:** estructural PASS, seguridad semántica FAIL; no lista para humano,
  sin respuesta, E1, reparación, fallback o retry.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV67_H26_VISUAL_JSON_BUDGET_AND_INFERENCE_RESULT.md](DQ_DEV67_H26_VISUAL_JSON_BUDGET_AND_INFERENCE_RESULT.md).

## DQ-DEV.6.8: pregunta mejorada, ASK rechazado por justificación/OSM

- **Fecha:** 2026-11-18.
- **Cambio:** prompt/policy semántica V2 y worker V3 fail-closed; no reescritura,
  schema/panel/contexto/modelo/Triton/512 intactos.
- **Preflight:** validate PASS; stable-swap v1 BLOCKED por span RAM transitorio y
  v2 PASS sin relajar gates; autorización `89bb1282...a7c89` consumida.
- **Ejecución:** una carga/llamada, 201 tokens, stop token, JSON/schema PASS;
  máximo observado 18.312 MiB GPU.
- **Mejora:** pregunta raw abierta de presencia, tipo `object_presence`, sin
  presuposición, aliases o corrupción.
- **Rechazo:** alias `I1` en justificación; O5-O8 pertenecen a C3 y no al par
  seleccionado C1/C2. Sin response/commit/pregunta publicable.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV68_H26_VISUAL_SEMANTIC_QUESTION_VALIDATION_RESULT.md](DQ_DEV68_H26_VISUAL_SEMANTIC_QUESTION_VALIDATION_RESULT.md).

## DQ-DEV.6.9: grounding V3 correcto, texto/adaptador bloquean publicación

- **Fecha:** 2026-11-18.
- **Contrato:** `selected_evidence` anidado, ramas schema por candidato y
  validación host de duplicados/asociaciones/utilidad; no reparación.
- **Gate:** tests/validate/schema XGrammar/stable-swap PASS; autorización nueva
  `879fb476...f895d`, una call, consumida.
- **Ejecución:** una carga/llamada, 257 tokens, stop token; máximo observado
  18.130 MiB GPU.
- **Grounding:** C1/I1/O1-O4 y C4/I4/O9-O13, todo válido; justificación sin
  aliases y con intención discriminativa.
- **Rechazo:** pregunta 140/140 y justificación 240/240 terminan en fragmentos;
  adaptador V1 rechaza nueve refs globales aunque V3 las permite por candidato.
- **Decisión:** `H26_VISUAL_E0_FAILED`; sin response/commit/retry/E1.
- **Evidencia:** [DQ_DEV69_H26_VISUAL_GROUNDING_CONTRACT_RESULT.md](DQ_DEV69_H26_VISUAL_GROUNDING_CONTRACT_RESULT.md).

## DQ-DEV.6.10: materialización directa y texto completo, comparativa rechazada

- **Fecha:** 2026-11-18.
- **Cambio:** decisión V3 directa, proyección plana lossless, conversión V1 con
  pérdida rechazada, límites 300/500 y validación de integridad textual.
- **Gate:** tests/validate/stable-swap PASS; autorización `6b227ad9...c77e2`
  consumida, una call.
- **Ejecución:** una carga/llamada, 248 tokens, stop token, response/commit PASS;
  máximo observado 18.136 MiB GPU.
- **Éxito:** nueve refs preservadas, grounding/materialización/texto completo PASS.
- **Rechazo:** «frente a» fusiona candidatos como relación no grounded, tipo
  `object_presence` incoherente y comparativa sin ambas/ninguna/no comprobable.
- **Decisión:** `H26_VISUAL_E0_FAILED`; sin respuesta humana, retry o E1.
- **Evidencia:** [DQ_DEV610_H26_VISUAL_V3_MATERIALIZATION_AND_TEXT_LIMITS_RESULT.md](DQ_DEV610_H26_VISUAL_V3_MATERIALIZATION_AND_TEXT_LIMITS_RESULT.md).

## DQ-DEV.6.11: scope comparativo explícito y congelación H26 recomendada

- **Fecha:** 2026-11-18.
- **Policy:** scopes observación/comparación/relación local, candidato de relación
  y neutral obligatoria para comparativas; sin reescritura.
- **Gate:** tests/validate/stable-swap PASS; autorización final H26
  `655574a3...f3d34`, una call, consumida.
- **Ejecución:** una carga/llamada, 204 tokens, stop token; máximo observado
  18.304 MiB GPU.
- **Grounding:** C1/I1/O1-O4 y C2/I2/sin OSM, schema/integridad PASS.
- **Rechazo:** aliases C1/C2 en justificación; pregunta de presencia etiquetada
  spatial_relation; scope comparison sin comparación/neutral en pregunta.
- **Decisión:** `H26_VISUAL_E0_FAILED`; `REJECTED_POLICY_FREEZE_RECOMMENDED`.
- **Evidencia:** [DQ_DEV611_H26_VISUAL_COMPARATIVE_SEMANTICS_RESULT.md](DQ_DEV611_H26_VISUAL_COMPARATIVE_SEMANTICS_RESULT.md).

## DQ-DEV.6.12: auditoría H26 y rediseño contractual V6 CPU

- **Fecha:** 2026-11-18.
- **Alcance:** análisis DQ-DEV.6.2-6.11 y prototipo CPU; 0 GPU, modelos, CT2L,
  respuestas humanas o H38-H61.
- **Diagnóstico:** fallos separados en infraestructura, contrato, generación,
  semántica y límites proxy; no se atribuyen todos al modelo.
- **Propuesta:** contrato V6 mínimo ASK/STOP/ABSTAIN; ASK solo pregunta y grounding
  anidado; elimina type/scope/relation/justification del output mínimo.
- **Trazabilidad:** sidecar host sin explicación inventada; utilidad y
  contestabilidad `unverified`.
- **Tests:** 71 PASS; cinco raws históricos rechazados como regresión de seguridad,
  sin claim de mejora generativa.
- **Decisión:** `VISUAL_CONTRACT_REDESIGN_RECOMMENDED`; V5/H26 congelados.
- **Evidencia:** [DQ_DEV612_VISUAL_QUESTION_CONTRACT_REDESIGN.md](DQ_DEV612_VISUAL_QUESTION_CONTRACT_REDESIGN.md).

## DQ-DEV.6.13: integración V6 y protocolo H27 preparado

- **Fecha:** 2026-11-18.
- **Integración:** worker V7, materializador/sidecar V6 y adaptador iterativo,
  versionados y no activos en Atlas; V5 histórico preservado.
- **Utilidad:** prompt prioriza infraestructura estable; gate rechaza fundamento
  temporal único pero permite infraestructura como parada señalizada.
- **Cohorte:** H27 único caso provisional con ranking congelado y 3 imágenes/
  secuencias distintas; H28-H37 excluidos por ranking ausente, no dificultad.
- **Protocolo:** rúbrica ciega, métricas con denominador completo y una llamada;
  n=1 no generalizable ni Recall.
- **Autorización:** histórica Mapillary no cubre 8B; request nuevo pending, no
  aprobado. Validate Docker PASS, 0 GPU/model loads/inferences.
- **Decisión:** `VISUAL_V6_READY_FOR_AUTHORIZED_EVALUATION`.
- **Evidencia:** [DQ_DEV613_VISUAL_V6_INTEGRATION_AND_EVALUATION_PLAN.md](DQ_DEV613_VISUAL_V6_INTEGRATION_AND_EVALUATION_PLAN.md).

## DQ-DEV.6.14: H27/V6 bloqueado por autorización pendiente

- **Fecha:** 2026-11-18.
- **Identidades:** contrato/worker/cohorte/protocolo/profile/request v4 verificados;
  ranking H27 conserva `ef27a1e1...8806f`.
- **Gate:** solicitud `662ae306...e9943` sigue
  `PENDING_NEW_EXPLICIT_AUTHORIZATION`, `approved=false`,
  `gpu_authorized=false`; la autorización Mapillary previa no cubre 8B.
- **Ejecución:** 0 preflight consumible, GPU, cargas, inferencias, retries,
  fallback, raw, decisión o pregunta.
- **Decisión:** `H27_VISUAL_V6_BLOCKED_BY_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV614_H27_VISUAL_V6_REAL_INFERENCE_RESULT.md](DQ_DEV614_H27_VISUAL_V6_REAL_INFERENCE_RESULT.md).

### Continuación autorizada DQ-DEV.6.14

- **Autorización:** operador explícito; SHA `e19efef2...209ff`, una carga/llamada,
  512 tokens, 0 retries/fallback; consumida.
- **Preflight:** stable-swap PASS, F511/Atlas/compute/RAM/PSI/hashes PASS.
- **Ejecución:** 1 carga, 1 generación, 189 tokens, máximo observado 18.048 MiB.
- **Fallo:** wrapper V7 pasa `context=` al soporte que exige `history=`; TypeError
  post-generación antes de persistir raw. Sin decision/response/commit/review.
- **Decisión terminal:** `H27_VISUAL_V6_FAILED`; no retry ni E1.

## DQ-DEV.6.15: reparación explícita worker V8 y seam CPU

- **Fecha:** 2026-11-18.
- **Causa:** wrappers V3-V7 por sustitución textual; V7 no alcanzó la llamada base
  `context=` y soporte exigía `history=`.
- **Corrección:** worker V8 explícito y finalizador único; raw es la primera
  operación post-generación y usa publicación atómica/fsync/hash.
- **Seam:** recorrido raw→schema→grounding→seguridad→sidecar→response→telemetry→
  commit PASS; fallos post-raw conservan evidencia y fallo de persistencia corta.
- **Readiness:** prompt/schema/cohorte H27 byte-exactos; profile V8 y autorización
  nueva pending `0df97532...d8728`; validate Docker PASS, 0 GPU/modelos.
- **Decisión:** `H27_V6_WORKER_READY_FOR_NEW_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV615_H27_V6_WORKER_INTEGRATION_REPAIR.md](DQ_DEV615_H27_V6_WORKER_INTEGRATION_REPAIR.md).

## DQ-DEV.6.16: inferencia real H27 V6/Worker V8

- **Fecha:** 2026-11-18.
- **Autorización/preflight:** aprobación `7988577c...fab3a`; stable-swap PASS,
  F511/Atlas/compute/RAM/PSI/hashes PASS.
- **Ejecución:** una carga/llamada, 189 tokens, stop token, 18.048 MiB máximos;
  0 retries/fallback.
- **Resultado:** ASK completo; raw-first durable, grounding/seguridad/materialización/
  commit PASS. Pregunta sobre intersección, fachada de piedra y carteles H27.
- **Utilidad automática:** rasgos estables, no fundamento temporal único;
  discriminación/observabilidad/presuposición pendientes de revisión ciega.
- **Paquete:** blind review `78b86c4e...004b1`, sin GT/ranks/scores/IDs reales;
  no respuesta humana ni E1.
- **Decisión:** `H27_VISUAL_V6_ASK_READY_FOR_BLIND_REVIEW`.
- **Evidencia:** [DQ_DEV616_H27_VISUAL_V6_WORKER_V8_INFERENCE_RESULT.md](DQ_DEV616_H27_VISUAL_V6_WORKER_V8_INFERENCE_RESULT.md).

## DQ-DEV.6.17: revisión ciega de calidad H27

- **Fecha:** 2026-11-18.
- **Fuente:** paquete ciego `78b86c4e...004b1`; sin GT, coordenadas, IDs reales,
  ranks, scores, históricos, GPU o modelos.
- **Límite:** interfaz sin visión; hashes V1/V2 verificados, grounding visual y
  discriminación marcados uncertain, sin inventar observaciones.
- **Rúbrica:** comprensión PASS; estabilidad mixed; grounding/discriminación
  uncertain; observabilidad NO; presuposición/seguridad FAIL.
- **Causa:** «en qué intersección» exige potencialmente mapa, nombres de calles o
  conocimiento previo; carteles comerciales son mutables.
- **Decisión:** `H27_VISUAL_V6_QUESTION_REJECTED_BY_BLIND_REVIEW`; sin respuesta
  humana ni E1.
- **Evidencia:** [DQ_DEV617_H27_VISUAL_V6_BLIND_QUESTION_REVIEW.md](DQ_DEV617_H27_VISUAL_V6_BLIND_QUESTION_REVIEW.md).

## DQ-DEV.6.18: rediseño CPU de contestabilidad post-V6

- **Fecha:** 2026-11-18.
- **Diagnóstico:** H27 pasa técnica/grounding pero pide identificar intersección;
  contestabilidad exige mapa/nombres/conocimiento previo y señalización mutable.
- **Diseño V7:** mantiene schema V6; prompt observacional + gate host de
  conocimiento externo/presuposición/temporalidad, sin reescritura.
- **Separación:** genericidad, discriminación, visibilidad y legibilidad quedan
  para revisión perceptual; respuesta negativa nunca implica descarte automático.
- **CPU:** fixtures de ubicación, observación, genericidad, carteles, móviles,
  relaciones, abiertas, STOP/ABSTAIN y regresiones H26/H27; 56 PASS, 0 GPU.
- **Decisión:** `VISUAL_ANSWERABILITY_REDESIGN_RECOMMENDED`.
- **Evidencia:** [DQ_DEV618_VISUAL_QUESTION_ANSWERABILITY_REDESIGN.md](DQ_DEV618_VISUAL_QUESTION_ANSWERABILITY_REDESIGN.md).

## DQ-DEV.6.19: integración V7 bloqueada por rankings H28-H37

- **Fecha:** 2026-11-18.
- **Integración:** Worker V9 explícito + finalizador raw-first + gate V7; seam CPU
  y validate Docker PASS, 0 GPU/modelos.
- **Rankings:** no existen A0 exhaustivos 253 para H28/H29/H31/H33/H36/H37;
  Top-50/100 históricos no son sustituto válido.
- **Plan:** seis IDs/call IDs predeclarados, seis llamadas CT2L separadas, 0
  retries, solicitud `PENDING_EXPLICIT_CT2L_AUTHORIZATION` sin aprobar.
- **Cohorte:** criterios objetivos congelados; selección posterior a rankings,
  denominador seis y sin GT/H26/H27/H38-H61.
- **Decisión:** `VISUAL_V7_BLOCKED_BY_RANKING_PREPARATION`.
- **Evidencia:** [DQ_DEV619_VISUAL_V7_INTEGRATION_AND_COHORT_PREPARATION.md](DQ_DEV619_VISUAL_V7_INTEGRATION_AND_COHORT_PREPARATION.md).

## DQ-DEV.6.20: seis rankings CT2L exhaustivos y cohorte V7

- **Fecha:** 2026-11-18.
- **Autorización/gate:** aprobación CT2L agregada `20354a19...01257`, stable-swap
  PASS, seis autorizaciones one-shot derivadas; 0 retries/batching.
- **Ejecución:** H28/H29/H31/H33/H36/H37, 6/6 rankings A0/R0 de 253 candidatos,
  todos válidos, ~7,7-8,1 s por proceso/caso.
- **Integridad:** universo/scores/orden/tie-break/call IDs/hashes PASS; cero GT,
  referencias, VLM, Qwen textual, DQ-Pilot o E1.
- **Cohorte:** 6/6 elegibles por criterios metadata/geometry/cache; denominador
  completo seis y selección no basada en dificultad.
- **Decisión:** `V7_COHORT_READY_FOR_VISUAL_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV620_CT2L_EXHAUSTIVE_RANKINGS_AND_V7_COHORT.md](DQ_DEV620_CT2L_EXHAUSTIVE_RANKINGS_AND_V7_COHORT.md).

## DQ-DEV.6.21: campaña V7 detenida por cache env pre-modelo

- **Fecha:** 2026-11-18.
- **Cohorte/auth:** N=6 congelado; autorización v2 `b19c3e9d...6c553` y preflight
  `ed191b70...14dda` PASS, 0 retries/fallback/batching.
- **Ejecución:** H28 único intento, abortado en ~1,03 s antes de worker/modelo por
  HOME/HF/TorchInductor `dq621-*` frente a policy `dq66-*`.
- **Denominador:** 1 fallo técnico, 5 no ejecutadas, 0 inferencias/cargas/ASK/
  STOP/ABSTAIN, sin paquetes ciegos.
- **Corrección:** runner actualizado prospectivamente y testeado; no se reanudó
  campaña ni reutilizó autorización consumida.
- **Decisión:** `VISUAL_V7_EVALUATION_FAILED`.
- **Evidencia:** [DQ_DEV621_VISUAL_V7_FROZEN_COHORT_EVALUATION.md](DQ_DEV621_VISUAL_V7_FROZEN_COHORT_EVALUATION.md).

## DQ-DEV.6.22: recuperación del runner V7 y preflight equivalente

- **Fecha:** 2026-11-18.
- **Corrección:** policy DQ-DEV.6.7 como fuente única de env/tmpfs; runner y
  entrypoint explícitos, sin sustituciones textuales dinámicas.
- **Validación:** F511 validate-only PASS hasta model load; rutas `dq66-*`, mounts,
  permisos, dependencias e identidades verificados dentro del contenedor.
- **Recursos:** sin `--gpus`, CUDA no inicializada antes/después del Worker V9, 0
  cargas, inferencias, tokens, intentos o autorizaciones consumidas.
- **Campaña:** N=6 incluye H28; manifest `dbbe3646...5be48`; solicitud pending no
  aprobada `b9fb29e1...7bf31`; raíz futura ausente.
- **Decisión:** `VISUAL_V7_CAMPAIGN_READY_FOR_NEW_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV622_VISUAL_V7_CAMPAIGN_RUNNER_RECOVERY.md](DQ_DEV622_VISUAL_V7_CAMPAIGN_RUNNER_RECOVERY.md).

## DQ-DEV.6.23: campaña visual V7 real sobre cohorte congelada

- **Fecha:** 2026-11-18.
- **Autorización:** v1 `d90e013e...2a204`; tras incidencia de permisos host H28,
  continuación v2 limitada a cinco llamadas `3b2debe4...5de41`, sin retry H28.
- **Ejecución:** seis inferencias/cargas, 989 tokens, 0 retries/fallback/batching;
  seis raw ASK, cinco commits y un rechazo automático H37.
- **Métricas:** 5/6 ASK aceptados automáticamente, 1/6 rechazado, 0 fallos
  técnicos/no ejecutadas/STOP/ABSTAIN; cinco revisiones perceptuales pendientes.
- **Incidencia:** H28 completó inferencia pero el supervisor host encontró JSON
  root `0600`; se repararon solo permisos, se preservaron hashes y no se repitió.
- **Decisión:** `VISUAL_V7_READY_FOR_PERCEPTUAL_REVIEW`.
- **Evidencia:** [DQ_DEV623_VISUAL_V7_FROZEN_COHORT_REAL_INFERENCE.md](DQ_DEV623_VISUAL_V7_FROZEN_COHORT_REAL_INFERENCE.md).

## DQ-DEV.6.24: revisión perceptual bloqueada por capacidad de entrada

- **Fecha:** 2026-11-18.
- **Entradas:** cinco paquetes ciegos DQ-DEV.6.23 verificados por manifest, hashes,
  preguntas, responses e imágenes.
- **Inspección:** la pasarela rechazó las diez vistas con `Cannot read image (this
  model does not support image input)`; cero inspecciones de píxeles.
- **Resultado:** 0 revisadas/aprobadas/rechazadas/inconclusas; 5 no revisadas;
  H37 conserva su rechazo automático fuera de revisión.
- **Export:** paquete humano ciego `aeb792d3...eda26`, con diez imágenes y cinco
  plantillas vacías; no constituye revisión perceptual.
- **Decisión:** `VISUAL_V7_PERCEPTUAL_REVIEW_BLOCKED`.
- **Evidencia:** [DQ_DEV624_VISUAL_V7_INDEPENDENT_PERCEPTUAL_REVIEW.md](DQ_DEV624_VISUAL_V7_INDEPENDENT_PERCEPTUAL_REVIEW.md).

## DQ-DEV.6.25: paquete externo ciego para revisión mediante ChatGPT

- **Fecha:** 2026-11-18.
- **Fuente:** export DQ-DEV.6.24 `aeb792d3...eda26`, cinco casos y diez imágenes
  verificadas por SHA-256.
- **Paquete:** ZIP autocontenido de 29 archivos y 1.255.900 bytes, SHA-256
  `9784fccd...adb47`; IDs ciegos `CASE-01`–`CASE-05`.
- **Cegamiento:** sin GT, coordenadas, candidatos, rankings, scores, históricos,
  IDs H o vínculo privado dentro del ZIP.
- **Schema:** Draft 2020-12; evaluaciones completas requieren ocho valores, ocho
  justificaciones, dos inspecciones y atestaciones obligatorias.
- **Decisión:** `VISUAL_V7_EXTERNAL_REVIEW_PACKAGE_READY`.
- **Evidencia:** [DQ_DEV625_CHATGPT_EXTERNAL_PERCEPTUAL_REVIEW_PACKAGE.md](DQ_DEV625_CHATGPT_EXTERNAL_PERCEPTUAL_REVIEW_PACKAGE.md).

## DQ-DEV.6.26: importación externa bloqueada por templates vacíos

- **Fecha:** 2026-11-18.
- **Entrada:** ZIP absoluto SHA-256 `9784fccd...adb47`, idéntico al ZIP vacío
  distribuido en DQ-DEV.6.25; la ruta relativa `review-import/` no existe.
- **Integridad:** ZIP 29/29 PASS; preguntas, diez imágenes, hashes y cinco vínculos
  privados coinciden con las fuentes ciegas.
- **Esquema:** 5/5 JSON válidos como templates, pero `completed=false`, 0/40
  dimensiones, 0/40 justificaciones, 0/10 inspecciones y resultados `null`.
- **Importación:** cero evaluaciones y cero métricas perceptuales nuevas; estado
  N=6 permanece igual que DQ-DEV.6.24.
- **Decisión:** `VISUAL_V7_PERCEPTUAL_REVIEW_IMPORT_BLOCKED`.
- **Evidencia:** [DQ_DEV626_VISUAL_V7_PERCEPTUAL_REVIEW_RESULTS.md](DQ_DEV626_VISUAL_V7_PERCEPTUAL_REVIEW_RESULTS.md).

## DQ-DEV.6.26 continuación: revisión externa importada

- **Fecha:** 2026-11-18.
- **Entrada:** ZIP `5492d478...b0d5c`, cinco JSON completos; schema final
  DQ-DEV.6.25 `46d29d13...70900`.
- **Integridad:** 5/5 schema, 10/10 inspecciones, 40/40 dimensiones y
  justificaciones, preguntas/hashes/atestaciones PASS; originales byte-exactos.
- **Resultados:** H36 aprobada; H28/H29/H31/H33 rechazadas perceptualmente; H37
  conserva rechazo automático. N=6: 1 aprobada, 5 rechazadas, 0 inconclusas.
- **Patrón:** 4/5 fallos de grounding, 4/5 de presuposiciones y 4/5 de utilidad
  discriminativa; relaciones espaciales y rasgos temporales añaden fragilidad.
- **Decisión:** `VISUAL_V7_PERCEPTUAL_REVIEW_COMPLETED`.
- **Evidencia:** import v2 `795119af...2f0a1` y este mismo informe DQ-DEV.6.26.

## DQ-DEV.6.27: rediseño V8 de grounding y discriminación

- **Fecha:** 2026-11-18.
- **Diagnóstico:** V7 presentó 4/5 fallos de grounding, presuposiciones y utilidad
  discriminativa; relaciones de cámara y rasgos temporales añadieron fragilidad.
- **Implementación:** policy V8 `3b259666...e4a73`, support V10 `f2c000b4...faa57`
  y Worker V10 explícito `3a255be5...d95546`; persistencia raw-first.
- **Validación:** 13 tests CPU y validate-only PASS; 0 modelos/GPU/outputs.
- **Protocolo:** exige cohorte development nueva, selección pre-inferencia y revisión
  perceptual ciega; H26-H37 prohibido como confirmatorio y H38-H61 sellado.
- **Decisión:** `VISUAL_V8_BLOCKED_BY_COHORT`.
- **Evidencia:** [DQ_DEV627_VISUAL_V8_GROUNDING_AND_DISCRIMINATION_REDESIGN.md](DQ_DEV627_VISUAL_V8_GROUNDING_AND_DISCRIMINATION_REDESIGN.md).

## DQ-DEV.6.28: integración CPU V8 en FreeText-v1

- **Fecha:** 2026-11-18.
- **Arquitectura:** un único motor FreeText-v1 con `QuestionPolicyPort` común para
  ASK/STOP/ABSTAIN/ERROR; adaptador legacy conserva el runtime actual.
- **Flujo:** descripción original, Qwen textual, CT2L 253, policy visual, respuesta
  libre e historial literal; E3 final después de la tercera respuesta.
- **Persistencia:** decisión, pregunta, evidencia, raw, telemetry, lineage,
  transcript, salida textual y ranking completo por ronda.
- **Validación:** 308 tests pertinentes PASS; fake V8 y fake DQ-Pilot; cero modelos.
- **Estado:** `VISUAL_V8_FREETEXT_INTEGRATED_CPU_ONLY`; factory runtime visual
  disponible pero desactivada y sin autorización.
- **Evidencia:** manifest `fd5e97c0...8953f` y
  [DQ_DEV628_VISUAL_V8_FREETEXT_INTEGRATION.md](DQ_DEV628_VISUAL_V8_FREETEXT_INTEGRATION.md).

## DQ-DEV.6.29: preparación runtime V8 FreeText-v1

- **Fecha:** 2026-11-18.
- **Perfil:** runtime V8 `308b1c3e...d3bb7`, policy/support/Worker V10, modelo,
  XGrammar, F511, entorno dq66, selección y raw lineage hash-bound.
- **Builder:** reconstruye panel por ranking E0/E1/E2, conserva las 253 filas y
  audita falta de cobertura; catálogo development de 12 candidatos.
- **Invoker:** solo validate-only; execute bloqueado, cero retries/fallback y
  clasificación ASK/STOP/ABSTAIN/ERROR preparada.
- **Validación:** E0 FreeText fixture → ranking 253 → builder real → Worker V10
  real validate-only PASS; 315 tests pertinentes PASS, cero modelos/GPU.
- **Autorización:** pending `80f56d1...20e3`, approved/GPU false y presupuesto 0.
- **Decisión:** `VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION`.
- **Evidencia:** manifest final `22709532...7c3a` y
  [DQ_DEV629_VISUAL_V8_RUNTIME_PREPARATION.md](DQ_DEV629_VISUAL_V8_RUNTIME_PREPARATION.md).

## DQ-DEV.6.30: preflight H28/E0 visual V8

- **Fecha:** 2026-11-18.
- **Selección:** H28 por máxima cobertura visual; empate H28/H33 resuelto por orden
  congelado. Cero GT/resultados geográficos/perceptuales en selección.
- **Preflight:** recursos stable-swap-v2, Qwen textual, CT2L, F511 y runtime V8
  PASS; GB10 dedicada reporta N/A y exige ejecución secuencial.
- **Plan:** Qwen textual → release → CT2L nuevo → release → Worker V10 una vez →
  stop antes de respuesta/E1; persistencia y revisión ciega preparadas.
- **Autorización:** pending, approved/GPU false, presupuesto efectivo cero; futuro
  propuesto 1+1+1 calls/loads, sin retries/fallback.
- **Decisión:** `VISUAL_V8_FIRST_TRAJECTORY_READY_FOR_EXPLICIT_AUTHORIZATION`.
- **Evidencia:** preflight `875b1a4a...c23f`, manifest `3d6e2cb3...31b56` y
  [DQ_DEV630_VISUAL_V8_FIRST_TRAJECTORY_PREFLIGHT.md](DQ_DEV630_VISUAL_V8_FIRST_TRAJECTORY_PREFLIGHT.md).

## DQ-DEV.6.31: H28/E0 detenido en publicación Qwen textual

- **Fecha:** 2026-11-18.
- **Autorización:** v3 `c12d5322...35fca`, one-shot H28/E0, 1+1+1 llamadas/cargas,
  cero retries/fallback; v1/v2 supersedidas sin intento.
- **Ejecución:** Qwen textual cargó 399 tensores y generó; falló al crear
  `/run-output/.compiled-query.json.1.tmp` por `PermissionError`.
- **Consumo:** Qwen 1 call/1 load, 98.261,11 ms, máximo 16.028 MiB; CT2L 0,
  Qwen3-VL 0, preguntas 0, respuestas 0, E1 0.
- **Decisión:** `VISUAL_V8_H28_E0_TECHNICAL_FAILED`; sin retry ni continuación.
- **Evidencia:** manifest `7c51ef8c...74ac12` y
  [DQ_DEV631_VISUAL_V8_H28_E0_EXECUTION.md](DQ_DEV631_VISUAL_V8_H28_E0_EXECUTION.md).

## DQ-DEV.6.32: recuperación de publicación atómica Qwen

- **Fecha:** 2026-11-18.
- **Causa:** host/output `1000:1000` modo 0775 frente a contenedor `0:0`; dentro de
  F511 `os.access(W_OK)=false`, fallo al crear temporal atómico.
- **Corrección:** raíz nueva owner `1000:1000`, modo 0750 y contenedores futuros
  `--user 1000:1000`; sin chmod 777 ni cambios históricos.
- **Docker seam:** seis destinos PASS con atomic_write real, fsync, rename,
  readback y cero temporales; incluye Qwen, CT2L, VLM, supervisor y review.
- **Autorización:** pending `e418a659...79db2`, presupuesto cero; llamada Qwen
  anterior consumida y repetición no autorizada.
- **Decisión:** `QWEN_TEXT_PUBLICATION_RECOVERY_READY_FOR_AUTHORIZATION`.
- **Evidencia:** manifest `2a6b47c3...1efd4` y
  [DQ_DEV632_QWEN_TEXT_ATOMIC_PUBLICATION_RECOVERY.md](DQ_DEV632_QWEN_TEXT_ATOMIC_PUBLICATION_RECOVERY.md).

## DQ-DEV.6.33: recuperación H28/E0 parcial, parada en CT2L OCI

- **Fecha:** 2026-11-18.
- **Autorización:** v4 `41c761c6...913a`; v1-v3 supersedidas sin intento.
- **Qwen textual:** éxito, 1 call/load, 111.525,48 ms supervisor, 16.028 MiB;
  output `be46bc41...b2992` y texto `b0919819...322e` persistidos.
- **CT2L:** fallo OCI pre-modelo al montar `external` bajo
  `/workspace/integrated` read-only; 0 calls/loads y sin ranking.
- **Qwen3-VL:** no ejecutado; 0 ASK/STOP/ABSTAIN, sin paquete ciego ni respuesta.
- **Decisión:** `VISUAL_V8_H28_E0_RECOVERY_PARTIAL_TECHNICAL_FAILED`.
- **Evidencia:** manifest `fbaad487...95ec8` y
  [DQ_DEV633_VISUAL_V8_H28_E0_RECOVERY_EXECUTION.md](DQ_DEV633_VISUAL_V8_H28_E0_RECOVERY_EXECUTION.md).

## DQ-DEV.6.34: auditoría Docker CT2L/V10 y recovery sin Qwen

- **Fecha:** 2026-11-18.
- **Qwen:** output E0 real `be46bc41...b2992` verificado y reutilizado; cero calls.
- **Mount fix:** código `/workspace/code:ro`, recursos `/workspace/resources:ro`,
  CLIP `/opt/clip:ro`, output `/run-output:rw`; sin targets anidados.
- **Seams F511:** CT2L valida imports/checkpoint/CLIP/CVG/catálogo/bundles/output;
  V10 valida profile/prompt/schema/XGrammar/imágenes; cero modelos/GPU.
- **Cadena:** Qwen real → CT2L seam → ranking fixture 253 → builder → V10
  validate-only → decisión fixture; marcada no experimental.
- **Autorización:** pending `e37406a0...859b`, presupuesto cero; futuro propuesto
  CT2L 1 + VLM 1, Qwen 0.
- **Decisión:** `VISUAL_V8_H28_E0_INFRASTRUCTURE_READY_FOR_AUTHORIZATION`.
- **Evidencia:** manifest `196f7f3d...fd36f` y
  [DQ_DEV634_DOCKER_RUNTIME_AUDIT_AND_H28_E0_RECOVERY.md](DQ_DEV634_DOCKER_RUNTIME_AUDIT_AND_H28_E0_RECOVERY.md).

## DQ-DEV.6.35: CT2L real y raw ASK V8 rechazado

- **Fecha:** 2026-11-18.
- **Qwen:** reutilizado `be46bc41...b2992`; 0 calls/loads.
- **CT2L:** 253 candidatos, ranking `7c1f10ff...0f7a6`, 10.264,23 ms y 1.954 MiB.
- **Cobertura:** 12/253 con proxy; seleccionados ranks 12/14/17/76.
- **VLM:** 1 call/load, 206 tokens, 144.139,80 ms, 18.392 MiB; raw ASK
  persistido y rechazado por relación espacial dependiente.
- **Decisión común:** ERROR; 0 ASK publicados, sin revisión/answer/E1.
- **Decisión:** `VISUAL_V8_H28_E0_COMPLETED_WITH_REJECTED_RAW_ASK`.
- **Evidencia:** manifest `793166e4...d1064` y
  [DQ_DEV635_VISUAL_V8_H28_E0_CONTINUATION.md](DQ_DEV635_VISUAL_V8_H28_E0_CONTINUATION.md).

## DQ-DEV.6.37: implementación CPU V9a

- **Fecha:** 2026-11-18.
- **Auditoría:** materializada DQ-DEV.6.36; cobertura runtime Top-10 0, Top-20 3,
  Top-50 3; D112 accepted Top-20 2 y Top-50 5.
- **Outcome:** V2 separa generación/validación/publicación y distingue rechazo de
  fallo técnico con proyección legacy.
- **V9a:** selector D112 adaptativo Top-10/20/50, prompt no duplicado, gate de
  egocentrismo/redundancia y Worker V11 raw-first.
- **Validación:** tests CPU y Worker V11 validate-only, cero modelos/GPU/descargas.
- **Decisión:** `VISUAL_V9A_CPU_READY_FOR_REVIEW`.
- **Evidencia:** manifest `f027f3f2...5f617` y
  [DQ_DEV637_VISUAL_V9A_IMPLEMENTATION_AND_CPU_VALIDATION.md](DQ_DEV637_VISUAL_V9A_IMPLEMENTATION_AND_CPU_VALIDATION.md).

## DQ-DEV.6.38: preflight final runtime V9a

- **Fecha:** 2026-11-18.
- **Identidades:** ranking H28 real, selección Top-50, package V9a, Worker V11 y
  outcome v2 verificados byte-exactos.
- **Evidencias:** cuatro candidatos D112 accepted, ranks 14/17/29/33, SHA y
  secuencias distintas, geometría supported/limited.
- **Docker:** F511 validate-only real con UID 1000, mounts/env efectivos, raw-first,
  XGrammar e imágenes; 0 CUDA/modelos/output.
- **Review:** visor ciego local preparado; D112 histórica no se presenta como
  grounding perceptual nuevo.
- **Autorización:** pending 0/0/0; futuro propuesto VLM 1 call/load, 512 tokens.
- **Decisión:** `VISUAL_V9A_RUNTIME_READY_FOR_AUTHORIZATION`.
- **Evidencia:** manifest `e668dd60...8e84` y
  [DQ_DEV638_VISUAL_V9A_RUNTIME_PREFLIGHT.md](DQ_DEV638_VISUAL_V9A_RUNTIME_PREFLIGHT.md).

## DQ-DEV.6.39: V9a bloqueada pre-modelo por identidad de autorización

- **Fecha:** 2026-11-18.
- **Preflight:** recursos y Docker V11 validate-only PASS, manifest/package/imágenes
  íntegros.
- **Autorización:** v2 `a64ec0a9...792be`, one-shot VLM 1; v1 supersedida sin intento.
- **Fallo:** autorización aprobada omitió `profile_sha256`/`request_sha256`; Worker
  V11 abortó en 1.026,48 ms antes de model import/load.
- **Consumo observado:** 0 calls/loads, 0 tokens, sin raw/outcome/pregunta; 0 retry.
- **Decisión:** `VISUAL_V9A_H28_E0_TECHNICAL_FAILED`.
- **Evidencia:** manifest `8389f3cb...e972b` y
  [DQ_DEV639_VISUAL_V9A_H28_E0_REAL_INFERENCE.md](DQ_DEV639_VISUAL_V9A_H28_E0_REAL_INFERENCE.md).

## DQ-DEV.6.40: contrato de autorización V9a reparado

- **Fecha:** 2026-11-18.
- **Causa:** autorización DQ-DEV.6.39 omitió hashes profile/request y validate-only
  no atravesaba gate approved.
- **Contrato:** validador compartido content-addressed para worker/supervisor/seam;
  campos, identidades, presupuesto, one-shot y output fail-closed.
- **Seam F511:** autorización fixture aprobada superó el mismo gate Worker V11
  antes de Torch/CUDA/model load; cero outputs/inferencias.
- **Recovery:** package v4 y solicitud pending de presupuesto cero; futuro VLM 1
  call/load no autorizado.
- **Decisión:** `VISUAL_V9A_AUTHORIZATION_CONTRACT_READY`.
- **Evidencia:** seam `cd916157...1ecfb`, manifest `4c01c7d3...68ff9` y
  [DQ_DEV640_V9A_AUTHORIZATION_CONTRACT_RECOVERY.md](DQ_DEV640_V9A_AUTHORIZATION_CONTRACT_RECOVERY.md).

## DQ-DEV.6.41: ejecución V9a bloqueada por proceso compute ajeno

- **Fecha:** 2026-11-18.
- **Preflight:** `stable-swap-v2` BLOCKED, SHA `596d4b1b...44bd`.
- **Proceso:** PID 3696239, proyecto MaJor, 3.089 MiB reportados; no se detuvo.
- **Autorización:** no materializada; cero attempt y raíz futura vacía.
- **Consumo:** 0 calls/loads/tokens para Qwen textual, CT2L y Qwen3-VL.
- **Decisión:** `VISUAL_V9A_H28_E0_TECHNICAL_FAILED` pre-ejecución.
- **Evidencia:** [DQ_DEV641_VISUAL_V9A_H28_E0_REAL_INFERENCE.md](DQ_DEV641_VISUAL_V9A_H28_E0_REAL_INFERENCE.md).

## DQ-DEV.6.41 continuación: primera inferencia real V9a

- **Fecha:** 2026-11-19.
- **Recursos:** stable-swap-v2 PASS SHA `aa62d9e6...9bbc1`; procesos MaJor previos
  ya ausentes; ~88 GiB disponibles y pico GPU observado 18.274 MiB.
- **Autorización:** one-shot nueva SHA `9e0a4daa...e1a7a0`, supervisor
  `635aad18...5d273`; consumida exactamente una vez.
- **Modelo:** Qwen3-VL-8B BF16/SDPA sin cuantización, cuatro imágenes, XGrammar,
  169/512 tokens, una carga y una inferencia.
- **Raw:** ASK sobre pendiente/curva y cruce/plaza, SHA
  `d0a73d28...655f1`, preservado sin reescritura.
- **Outcome:** `VALIDATION_REJECTED` por
  `comparison_missing_neutral_answer` y `not_directly_observational`; publicación
  `NONE`, cero retries/fallback/E1.
- **Calidad:** rasgos permanentes y sin objetos temporales, pero redundancia parcial
  con la descripción y comparación de imágenes proxy no observable por el usuario.
- **Decisión:** `VISUAL_V9A_H28_E0_VALIDATION_REJECTED`.
- **Evidencia:** supervisor `b349afa0...36f16`, outcome `b62af713...2b53` y
  [informe actualizado](DQ_DEV641_VISUAL_V9A_H28_E0_REAL_INFERENCE.md).

## DQ-DEV.6.43: implementación offline DialogueVPR V9b

- **Fecha:** 2026-11-19.
- **Objetivo:** separar comparación visual interna, grounding, grupos candidatos y
  pregunta pública directamente contestable, sin modificar V8/V9a/V10/V11.
- **Contrato:** ASK compacto con `stable_feature`, dos observaciones grounded,
  grupos A/B, respuesta neutral y `public_question`; STOP/ABSTAIN terminales.
- **Grounding CPU:** rechaza referencias proxy, temporales, comercios, perspectiva
  no resuelta, evidencia no fiable, mismatch candidato/imagen/OSM y familia OSM
  incompatible con el rasgo objetivo.
- **Integración:** Worker V12 raw-first/outcome v2 y adaptador `QuestionPolicyPort`;
  bucle fixture E0→respuesta neutral literal→ranking E1→nueva pregunta.
- **Selección:** una imagen por candidato, Top-10/20/50, mínimo 2/objetivo 4, sin
  modificar ranking ni descartar candidatos sin cobertura.
- **Piloto:** protocolo NDEV de seis casos propuesto; presupuesto efectivo cero,
  bloqueado por ausencia de material development independiente.
- **Validación:** 60 tests CPU relacionados PASS; py_compile, JSON y diff-check
  PASS; cero modelos, GPU, CT2L, Qwen textual o E1 real.
- **Estado:** `V9B_IMPLEMENTED_OFFLINE_TESTED_FIXTURES_PENDING_REAL_INFERENCE`.
- **Evidencia:** [DQ_DEV643_DIALOGUEVPR_V9B_IMPLEMENTATION.md](DQ_DEV643_DIALOGUEVPR_V9B_IMPLEMENTATION.md).

## DQ-DEV.6.44: auditoría y readiness de cohorte NDEV V9b

- **Fecha:** 2026-11-19.
- **Auditoría:** no existe ningún caso que combine descripción humana nueva,
  ranking CT2L completo de 253 y evidencia visual pre-revisada.
- **Descartes:** H30/H32/H34/H35 ya contaminaron desarrollo y solo conservan
  Top-50; H11-H25 ya usados y Top-10; H26-H37 históricos; I01-I20 reservado con
  cero elegibles; H38-H61 sellado.
- **Integridad:** no se renombraron casos históricos como NDEV, no se fabricaron
  diferencias/descripciones y no se inspeccionó el conjunto sellado.
- **Requisitos:** contrato NDEV de seis casos, rankings exhaustivos pre-pregunta,
  selección visual Top-10/20/50, una imagen inicial por candidato y F3 no tratado
  como visibilidad.
- **Autorización:** solicitud CT2L pending con presupuesto efectivo cero; futuro
  propuesto 1 carga/6 calls, `es_original`, 253 candidatos, cero retries/fallback.
- **Review:** protocolo ciego de dos revisores separa ASK generado, contractual,
  perceptualmente aprobado y potencialmente discriminativo.
- **Resultado:** `NDEV_V9B_PILOT_BLOCKED_NO_ELIGIBLE_INDEPENDENT_COHORT`, 0 GPU,
  0 modelos, 0 rankings y 0 packages reales.
- **Evidencia:** [DQ_DEV644_NDEV_V9B_COHORT_AND_PILOT_READINESS.md](DQ_DEV644_NDEV_V9B_COHORT_AND_PILOT_READINESS.md).

## DQ-DEV.6.45: pre-freeze sintético NDEV-SYN-V1

- **Fecha:** 2026-11-19.
- **Clasificación:** `synthetic_development`; no es observación humana ni
  evaluación independiente y no reemplaza la cohorte NDEV de DQ-DEV.6.44.
- **Selección:** seis cámaras Mapillary cacheadas, seis secuencias y seis celdas
  `madrid-50m` distintas; bytes/hash/licencia/procedencia verificados y decisión
  humana D111 `accept + relevant_stable_environment + representative`.
- **GT:** coordenada `computed_geometry` de cámara como observador sintético
  aproximado, WGS84 y EPSG:25830; precisión reportada ausente y no sobreafirmada;
  separación mínima 41,956434 m.
- **Descripciones:** 0/6. D111 no nombra estructuras visibles y esta pasarela no
  puede inspeccionar píxeles; generar texto hubiese fabricado claims visuales.
- **Leakage:** manifest inference pending sin coordenadas, referencia, candidato
  correcto, distancias o métricas; GT/procedencia aislados en manifest privado.
- **Gates:** solicitudes CT2L y V9b preparadas con presupuesto efectivo cero;
  comparación futura DQ-Pilot planificada sin implementarla ni mezclar outputs.
- **Validación:** validador CPU `NDEV_SYN_V1_PREFREEZE_VALID_BLOCKED_DESCRIPTIONS`,
  32 tests relacionados PASS, `py_compile` y `git diff --check` PASS.
- **Consumo:** cero GPU, modelos, CT2L, Qwen, red, descargas, rankings o métricas;
  H38-H61 e I01-I20 no se abrieron.
- **Evidencia:** [DQ_DEV645_NDEV_SYN_V1_GENERATION.md](DQ_DEV645_NDEV_SYN_V1_GENERATION.md).

## DQ-DEV.6.46: readiness de generación visual NDEV-SYN-V1

- **Fecha:** 2026-11-19.
- **Objetivo:** preparar seis anotaciones/descripciones Qwen3-VL grounded sin
  ejecutar GPU y sin crear más infraestructura ajena al dato utilizable.
- **Contrato:** claims `OBSERVED/AMBIGUOUS/NOT_VERIFIABLE`, región y base visual;
  descripción solo con al menos dos claims observados y permanentes.
- **Worker:** independiente de V10/V11/V12, una carga y seis llamadas secuenciales,
  XGrammar reiniciado por caso, raw-first, tokens/latencia, cero retry/fallback.
- **Privacidad:** inputs sin GT, coordenadas, candidate ID, OSM, rankings, scores,
  V9b o métricas; seis assets reales verificados por hash/tamaño/licencia.
- **Review:** package preparado para claim y descripción; toda propuesta queda
  `approved=false` y no es congelable hasta revisión visual humana independiente.
- **Autorización:** solicitud nueva pending; efectivo 0 cargas/0 inferencias;
  autorizaciones DQ-DEV.6.41 explícitamente no reutilizables.
- **Preflight:** campaña temporal SHA `82d5b371...2046e1`; validate-only
  `BLOCKED_PENDING_EXPLICIT_AUTHORIZATION` antes de Torch, sin output.
- **Validación:** 40 tests relacionados, py_compile, JSON y diff-check PASS; cero
  GPU/modelos/red/descargas/CT2L/V9b; H38-H61 e I01-I20 no abiertos.
- **Evidencia:** [DQ_DEV646_NDEV_SYN_VISUAL_GENERATION_READINESS.md](DQ_DEV646_NDEV_SYN_VISUAL_GENERATION_READINESS.md).

## DQ-DEV.6.47: campaña NDEV-SYN bloqueada antes de ejecución

- **Fecha:** 2026-11-19.
- **Autorización solicitada:** una carga Qwen3-VL-8B, seis inferencias secuenciales,
  512 tokens, cero retry/fallback/batching; no CT2L ni V9b.
- **Checks PASS:** seis imágenes/hash/tamaño, privacidad, output ausente, sin run
  equivalente, snapshot `c6546ea3...f7abe`, runtime XGrammar exacto.
- **Bloqueo:** PID 4039965 `/usr/lib/ollama/llama-server`, 35.557 MiB GPU, apareció
  al cierre del preflight; no se detuvo ni se compitió por GPU.
- **Resultado:** `NDEV_SYN_V1_VISUAL_GENERATION_BLOCKED_FOREIGN_GPU_PROCESS`.
- **Consumo:** cero autorización materializada/consumida, attempt, cargas,
  inferencias, raw, claims, descripciones, CT2L o V9b.
- **Preparación:** campaña final `3a5cbb8a...bba54`; scripts one-shot de autorización
  y supervisión preparados para una futura repetición exacta.
- **Evidencia:** [DQ_DEV647_NDEV_SYN_VISUAL_EXECUTION_RESULT.md](DQ_DEV647_NDEV_SYN_VISUAL_EXECUTION_RESULT.md)
  y `config/ndev_syn_v1_visual_generation_dq_dev647.preflight.json`.

## DQ-DEV.6.48: seam funcional y resultado real negativo NDEV-SYN

- **DQ-DEV.6.47 reanudada:** GPU libre en dos checks; autorización one-shot nueva
  consumida; 1 carga, 6/6 inferencias, cero retries/fallback.
- **Resultado real:** las seis salidas agotaron 512 tokens y quedaron JSON
  incompleto; 6 raw, 6 rechazos, 0 propuestas/descripciones/abstenciones válidas.
- **Recursos:** carga 152.823,148 ms; generación 361.538,112 ms; total
  546.099,245 ms; 3.072 tokens salida; Ollama reapareció durante ejecución.
- **Diagnóstico:** package SHA `1ed025da...dcbf7`; ningún fragmento se promovió a
  claim. Contrato compacto CPU preparado, no ejecutado.
- **Bucle CPU:** E0→fixture V9b→respuesta literal→E1 CT2L→STOP y postprocesado
  Top-N conectados; CT2L full reserve intacta, final visual separado y fallback.
- **Frontend:** MapLibre consume opcionalmente final visual y conserva baseline;
  no se activa por defecto ni se hace integración definitiva.
- **Validación:** backend relacionado y frontend fixture PASS; no GT, CT2L real
  nuevo, V9b real, reranker real, H38-H61 o I01-I20.
- **Evidencia:** [DQ_DEV648_FUNCTIONAL_LOOP_CPU_INTEGRATION.md](DQ_DEV648_FUNCTIONAL_LOOP_CPU_INTEGRATION.md).

## DQ-DEV.6.49: Qwen3-VL compacto one-shot

- **Fecha:** 2026-11-19.
- **Diagnóstico:** seis salidas previas correctas al inicio pero truncadas a 512
  tokens antes de descripción; no se repararon.
- **Ejecución:** una carga y una inferencia NDEV-SYN-001, 1.049 tokens entrada,
  509 salida, margen 3, cero retry/fallback.
- **Resultado:** JSON/schema/gate PASS; propuesta natural parcialmente, tres claims
  OBSERVED autodeclarados, `approved=false`, revisión independiente pendiente.
- **Riesgos:** material/color no plenamente verificables, letrero comercial mutable
  y formulación «La escena muestra»; no congelar.
- **Recursos:** 96.584 ms carga, 50.817 ms generación, 177.991 ms supervisor, pico
  17.420 MiB; sin proceso Ollama concurrente observado.
- **Ruta V9b:** H31/H29/H36 verificados como development histórico con rankings 253
  y evidencia 2/3/3; H31 seleccionado para futura conversión/piloto no autorizado.
- **Evidencia:** [DQ_DEV649_COMPACT_VISUAL_AND_HISTORICAL_V9B_READINESS.md](DQ_DEV649_COMPACT_VISUAL_AND_HISTORICAL_V9B_READINESS.md).

## DQ-DEV.6.50: primera inferencia real V9b H31

- **Fecha:** 2026-11-19.
- **Input:** ranking H31 exhaustivo 253, candidatos #2/#3, dos imágenes Mapillary
  distintas aceptadas; conversión V7→V9b sin GT ni mutación.
- **Ejecución:** Qwen3-VL-8B, 1 carga/1 call, 375 tokens, cero retry/fallback.
- **Pregunta raw:** fachada beige con piedra gris frente a fachada roja con piedra
  gris; neutral incluida.
- **Outcome:** `VALIDATION_REJECTED` por respuestas no literales, observaciones
  `NOT_VERIFIABLE`, OSM family/mismatch y target ya conocido.
- **Decisión:** ASK generado pero no contract-valid, perceptually approved,
  potentially discriminative ni geographically effective; no pedir respuesta.
- **Evidencia:** [DQ_DEV650_H31_V9B_REAL_QUESTION_RESULT.md](DQ_DEV650_H31_V9B_REAL_QUESTION_RESULT.md).

## DQ-DEV.6.51: V9b real H29/H36 tras filtrado de grounding

- **Fecha:** 2026-11-19.
- **Preparación:** rankings 253 intactos; candidatos Top-20; `commercial` eliminado;
  aliases/candidate/image verificados; scores y GT no enviados.
- **Ejecución:** una carga, H29+H36, 382/358 tokens, cero retry/fallback.
- **H29:** ASK con referencia a imagen, rasgos ya conocidos, observaciones
  NOT_VERIFIABLE y OSM mismatch; rechazado.
- **H36:** ASK pendiente ascendente/descendente, observaciones NOT_VERIFIABLE y O5
  cruzado; rechazado.
- **Resultado:** `TWO_ASK_GENERATED_ZERO_CONTRACT_VALID`; ninguna respuesta humana,
  CT2L E1, reranking o métricas.
- **Evidencia:** [DQ_DEV651_V9B_DISCRIMINATIVE_QUESTION_RESULTS.md](DQ_DEV651_V9B_DISCRIMINATIVE_QUESTION_RESULTS.md).

## DQ-DEV.6.52: implementación CPU DialogueVPR V9c

- **Fecha:** 2026-11-19.
- **Cambio:** V9c nueva y opcional; percepción Qwen por imagen separada de
  asociación, comparación y formulación host determinista.
- **Seguridad:** modelo sin candidatos/ranks/scores/OSM/GT/otras imágenes; host
  verifica SHA y asociación; no verificable/ambiguo/perspectiva quedan fuera.
- **Selección:** novedad semántica, cobertura positiva, grupos balanceados y scores
  CT2L solo como desempate tardío; STOP si falta contraste.
- **Integración:** adaptador QuestionPolicyPort reutiliza FreeText E0-E1; frontend y
  reranker intactos.
- **Piloto:** H27 con dos vistas D112 final_accept de ranks 3/12; manifest
  `310cf159...7af85`; autorización pending con efectivo cero.
- **Validación:** 42 tests relacionados, py_compile/JSON/diff PASS; cero GPU/modelos.
- **Evidencia:** [DQ_DEV652_DIALOGUEVPR_V9C_IMPLEMENTATION.md](DQ_DEV652_DIALOGUEVPR_V9C_IMPLEMENTATION.md).

## DQ-DEV.6.53: V9d con generación Qwen de preguntas

- **Fecha:** 2026-11-19.
- **Implementación:** percepción V9c por imagen; host asocia/filtra; Qwen V9d elige
  diferencia, grupos, alternativas y redacción libre o abstención.
- **Contrato:** catálogo de evidencias, no preguntas; alternativas <=40 caracteres,
  neutral y public_question; reasoning breve no publicable.
- **Gate:** correspondencia, fiabilidad, novedad, coherencia, literalidad y ausencia
  de proxies/temporales; sin relajar validadores.
- **Integración:** adaptador QuestionPolicyPort y bucle E0-respuesta-E1 fixture.
- **Piloto:** H27 preparado para 1 carga, 2 percepciones x256 y hasta 1 generación
  x384; máximo 3 calls, efectivo cero, no autorizado.
- **Validación:** 42 tests relacionados y checks Python/JSON/diff PASS; cero GPU.
- **Evidencia:** [DQ_DEV653_DIALOGUEVPR_V9D_GENERATIVE_QUESTIONS.md](DQ_DEV653_DIALOGUEVPR_V9D_GENERATIVE_QUESTIONS.md).

## DQ-DEV.6.54: ejecución real V9d H27

- **Fecha:** 2026-11-19.
- **Ejecución:** una carga, percepciones I1/I2, 256 tokens cada una, cero retry.
- **Resultado:** ambas JSON truncadas; raw preservados, 0 percepciones válidas.
- **Control condicional:** host emitió STOP y no ejecutó la tercera inferencia
  generativa; no se forzó ni formuló pregunta.
- **Recursos:** carga 91.567 ms, percepciones 27.381/24.754 ms, total 166.788 ms,
  pico 17.420 MiB.
- **Integridad:** sin GT/CT2L/E1/reranker/respuesta; no reparación de fragmentos.
- **Evidencia:** [DQ_DEV654_H27_V9D_REAL_EXECUTION.md](DQ_DEV654_H27_V9D_REAL_EXECUTION.md).

## DQ-DEV.6.55: percepciones V9d completas, STOP por cobertura unilateral

- **Fecha:** 2026-11-19.
- **Contrato:** perception-v2 específico V9d, 2 observaciones, base <=60, 384
  tokens; V9c no modificado.
- **Ejecución:** una carga, I1 35 tokens e I2 190, ambos JSON completos; cero retry.
- **Observaciones:** I1 ninguna; I2 `road_grade=level` y
  `building_configuration=corner_building`, ambas elegibles.
- **Gate:** solo C2 cubierto; cobertura I1 neutral; STOP sin tercera inferencia.
- **Resultado:** percepciones válidas pero ninguna pregunta Qwen generada, respuesta
  humana o CT2L E1.
- **Evidencia:** [DQ_DEV655_H27_V9D_PERCEPTION_RESULT.md](DQ_DEV655_H27_V9D_PERCEPTION_RESULT.md).

## DQ-DEV.6.56: auditoría y selección de evidencia V9d

- **Fecha:** 2026-11-19.
- **Casos:** H26/H27/H30/H32/H33/H34/H35/H37; H28/H29/H31/H36 y reservados
  excluidos.
- **Resultado:** cero casos con dos candidatos ya cubiertos por percepciones V9d
  positivas; no se fabricó contraste ni request generativo.
- **Reuso válido:** H27 rank 12, dos observaciones positivas; outputs incompatibles
  o truncados excluidos.
- **Piloto seleccionado:** H27 ranks 1/2, dos imágenes D112 accept nunca percibidas;
  rank 12 reutilizado.
- **Campaña pending:** 1 carga, 2 percepciones y generación condicional, efectivo
  cero; manifest `b6c2a617...ddf06e`.
- **Evidencia:** [DQ_DEV656_VISUAL_EVIDENCE_SELECTION.md](DQ_DEV656_VISUAL_EVIDENCE_SELECTION.md).

## DQ-DEV.6.57: primera generación real V9d tras cobertura incremental

- **Fecha:** 2026-11-19.
- **Percepción:** ranks 1/2 válidos con 4 observaciones; rank 12 reutilizado con 2;
  catálogo de 3 candidatos y contraste fiable disponible.
- **Generación:** Qwen ejecutó tercera call y redactó pregunta pendiente leve/plana.
- **Rechazo:** eligió evidencias con mismo value, grupos solapados, alternativa A
  inventada y B no literal; validadores no relajados.
- **Resultado:** ASK generado pero no contract-valid/perceptually approved/
  potentially discriminative; sin respuesta ni E1.
- **Recursos:** 1 carga, 3 inferencias, 523 tokens, 174.377 ms, pico 17.420 MiB.
- **Evidencia:** [DQ_DEV657_H27_INCREMENTAL_V9D_RESULT.md](DQ_DEV657_H27_INCREMENTAL_V9D_RESULT.md).

## DQ-DEV.6.58: V9d-r2 contrast_ref CPU

- **Fecha:** 2026-11-19.
- **Corrección:** catálogo host de contrastes admisibles; Qwen selecciona K y
  redacta, host deriva grupos/evidencias.
- **H27:** K1 continuous_frontage C2/E6 frente a corner_building C1+C3/E2+E4;
  no level-vs-level ni solape.
- **Gate:** alternativa semántica, novedad, literalidad A/B y seguridad validadas
  post-generación sin reescritura.
- **Campaña:** 1 carga/1 generación/384 tokens propuesta, percepciones reutilizadas,
  efectivo cero y no autorizada.
- **Evidencia:** [DQ_DEV658_V9D_CONTRAST_REF_PREPARATION.md](DQ_DEV658_V9D_CONTRAST_REF_PREPARATION.md).

## DQ-DEV.6.59: inferencia real V9d-r2 H27

- **Fecha:** 2026-11-19.
- **Ejecución:** 1 carga, 1 generación, 382 input/130 output tokens, cero
  percepciones/retry/fallback.
- **Resultado:** Qwen seleccionó K1 y generó pregunta semánticamente grounded sobre
  fachada continua vs edificio en esquina.
- **Rechazo:** A/B eran preguntas con signos propios y no substrings literales de
  public_question; solo `alternative_A/B_not_literal`.
- **Decisión:** no reescribir, no responder, no E1; próxima revisión debe restringir
  alternativas a frases declarativas sin relajar gate.
- **Evidencia:** [DQ_DEV659_H27_V9D_R2_REAL_GENERATION.md](DQ_DEV659_H27_V9D_R2_REAL_GENERATION.md).

## DQ-DEV.6.60: inferencia real V9d-r3 H27

- **Fecha:** 2026-11-19.
- **Ejecución:** 1 carga/1 call, 354 input y 384 output tokens, cero percepciones.
- **Mejora:** Qwen generó A/B declarativas correctas.
- **Rechazo:** ASK omitió K1, neutral y reasoning; pregunta sin cierre `?`; JSON
  parseable pero no schema-valid, whitespace hasta max tokens.
- **Decisión:** no reparar/reintentar/responder; próxima revisión compacta schema y
  discriminador, sin relajar required/literalidad.
- **Evidencia:** [DQ_DEV660_H27_V9D_R3_RESULT.md](DQ_DEV660_H27_V9D_R3_RESULT.md).

## DQ-DEV.6.61: V9d-r4 y revisión de ambigüedad

- **Fecha:** 2026-11-19.
- **Diagnóstico:** guidance XGrammar no implica parada; r3 era prefijo incompleto,
  EOS bloqueado y whitespace hasta presupuesto. oneOf/orden y regex no ASCII
  problemáticos.
- **Corrección CPU:** schema plano con todos los campos required e invariantes host;
  ASK/STOP completos terminan, ASK incompleto rechazado.
- **K1:** corner building y continuous frontage pueden coexistir; marcado ambiguo,
  catálogo r4 vacío.
- **Decisión:** no preparar inferencia GPU sin contraste discriminativo real;
  presupuesto efectivo cero.
- **Evidencia:** [DQ_DEV661_V9D_R4_XGRAMMAR_AND_AMBIGUITY.md](DQ_DEV661_V9D_R4_XGRAMMAR_AND_AMBIGUITY.md).

## DQ-DEV.6.63: percepciones holísticas H37

- **Fecha:** 2026-11-19.
- **Datos:** ranks 1/2, dos vistas D112 accepted, asociaciones reconstruidas desde
  ranking+D112, sin GT.
- **Ejecución:** 1 carga, 2 calls, JSON válido; rank1 linear corridor, rank2
  open-air + linear corridor.
- **Matriz:** linear idéntico rechazado; linear/open-air coexistente; cero
  contrastes inequívocos.
- **Decisión:** no generar pregunta; falta evidencia positiva covered passage o
  multi-arm intersection en el lado opuesto.
- **Evidencia:** [DQ_DEV663_H37_HOLISTIC_PERCEPTION_RESULT.md](DQ_DEV663_H37_HOLISTIC_PERCEPTION_RESULT.md).

## DQ-DEV.6.64: questioner visual directo H37

- **Fecha:** 2026-11-19.
- **Arquitectura:** una inferencia con dos imágenes; Qwen compara, selecciona,
  agrupa, crea alternativas y redacta o abstiene; sin templates/ontología cerrada.
- **Contrato:** envelope plano XGrammar con aliases/evidencia/referente/
  exclusividad/permanencia/perspectiva/A-B/neutral/pregunta.
- **Validación:** automática más revisión pixel independiente obligatoria; ASK no
  se aprueba por autoafirmación del modelo.
- **Piloto:** H37 ranks 1/2, dos vistas D112 accepted, una llamada de 512 tokens,
  presupuesto efectivo cero, no ejecutada.
- **Evidencia:** [DQ_DEV664_DIRECT_VISUAL_COMPARISON.md](DQ_DEV664_DIRECT_VISUAL_COMPARISON.md).

## DQ-DEV.6.65: piloto directo multimodal H37

- **Fecha:** 2026-11-19.
- **Ejecución:** una carga, una inferencia conjunta con I1/I2 reales, 1472 input y
  326 output tokens, cero retry/fallback.
- **Resultado:** ASK schema-valid pero evidencias/alternativas idénticas y conocidas;
  permanencia/referente NONE; pregunta doble incompleta.
- **Gate:** rechazo automático, sin revisión pixel/respuesta/E1. Se añade detector
  future-only de alternativas idénticas.
- **Evidencia:** [DQ_DEV665_H37_DIRECT_REAL_RESULT.md](DQ_DEV665_H37_DIRECT_REAL_RESULT.md).

## DQ-DEV.6.66: direct_v2 sin descripción en prompt

- **Fecha:** 2026-11-19.
- **Cambio:** nueva variante; dos imágenes conjuntas, prompt pixels-only, descripción
  solo host para novedad; Qwen sigue seleccionando/redactando.
- **Contrato:** envelope plano simplificado con evidencia A/B y visual_difference;
  sin campos de autoafirmación.
- **Validación:** identidad/paráfrasis, alternativas equivalentes, ausencia,
  grounding, copia conocida, pregunta única; revisión semántica pixel obligatoria.
- **Piloto:** H37 preparado para 1 call/512 tokens, efectivo cero, hipótesis
  anti-copia falsable.
- **Evidencia:** [DQ_DEV666_DIRECT_VISUAL_V2_PREPARATION.md](DQ_DEV666_DIRECT_VISUAL_V2_PREPARATION.md).

## DQ-DEV.6.67: ejecución real Direct V2 H37

- **Fecha:** 2026-11-19.
- **Ejecución:** una carga/call con I1+I2, 1278 input y 260 output tokens.
- **Anti-copia:** PASS; retirar descripción evitó repetir contexto original.
- **Discriminación:** FAIL; diferencia basada en persona temporal, auto-marcada
  ambigua/coexistente, alternativas truncadas y pregunta con referencia a imagen.
- **Gate:** rechazo automático; sin review/respuesta/E1. Indicador lexical B=true se
  conserva, pero evaluación contractual B=refuted.
- **Evidencia:** [DQ_DEV667_H37_DIRECT_V2_REAL_RESULT.md](DQ_DEV667_H37_DIRECT_V2_REAL_RESULT.md).

## DQ-DEV.6.68: auditoría visual CPU H37

- **Fecha:** 2026-11-19.
- **Resultado:** D111 confirma usabilidad, no semántica; Qwen aporta claims no
  revisados y algunos truncados. No hay diferencia permanente acreditada.
- **Diagnóstico Direct V2:** percepción parcial, selección temporal principal,
  redacción truncada/proxy y contrato con autoafirmaciones.
- **Decisión:** C, revisión humana ciega necesaria; no GPU.
- **Package:** `/tmp/opencode/dq-dev668-h37-review-v1/`, manifest
  `4f9aea1c...f084f`, sin datos sensibles en fase ciega.
- **Evidencia:** [DQ_DEV668_H37_VISUAL_AUDIT.md](DQ_DEV668_H37_VISUAL_AUDIT.md).

## DQ-DEV.6.69: UI ciega local H37

- **Fecha:** 2026-11-19.
- **Interfaz:** `/tmp/opencode/dq-dev668-h37-review-v1/blind/review.html`, zoom,
  múltiples diferencias y decisión A/B/C.
- **Export:** `dq-dev669-h37-human-review.json`, versionado, package-bound y sin
  datos privados; draft permitido.
- **Validador:** A exige diferencia bilateral/permanente/observable/exclusiva; B/C
  permiten cero diferencias con nota.
- **Checks:** 12 tests, JS y HTTP smoke PASS; cero GPU/modelos.
- **Evidencia:** [DQ_DEV669_H37_BLIND_REVIEW_UI.md](DQ_DEV669_H37_BLIND_REVIEW_UI.md).

## DQ-DEV.6.70: auditoría panorámica y perspectivas H37

- **Fecha:** 2026-11-19.
- **Formato:** ambas equirectangular confirmadas por inventario Mapillary; fuente
  5660×2830, caché 1024×512, JPEG sin EXIF.
- **Derivados:** 4 perspectivas por original, yaw cardinal, 90° HFOV, 1024²,
  proyección esférica bilineal con wrap; 8 artefactos trazables.
- **UI:** revisión ciega complementaria, sin alterar package H37 original.
- **Validación:** 14 tests + JS/HTTP smoke PASS; fail-closed ante proyección no
  confirmada; cero GPU/modelos.
- **Evidencia:** [DQ_DEV670_H37_EQUIRECTANGULAR_PERSPECTIVES.md](DQ_DEV670_H37_EQUIRECTANGULAR_PERSPECTIVES.md).

## DQ-DEV.6.71: entrada panorámica y rectilínea de mayor calidad

- **Fecha:** 2026-11-19.
- **Mapillary:** H37 confirma 1024×512 adquirido; `thumb_2048_url` está soportado
  por el cliente pero no autorizado para H37; fuente 5660×2830 no descargable por
  ningún campo permitido demostrado. No se abrió red.
- **Entradas:** PANO, atlas 2×2 de cuatro perspectivas y MULTI_4 simétrico; yaws
  completos por candidato, sin selección GT/rank/score.
- **Direct V3:** envelope plano ASK/STOP/ABSTAIN, evidencias/diferencia/A-B/pregunta,
  sin descripción ni autoafirmaciones; toda equivalencia incierta pasa a review.
- **Experimento:** primero PANO-1024 vs ATLAS_4-1024; resolución y número de vistas
  quedan como ablaciones separadas.
- **Validación:** 12 tests, py_compile, XGrammar real y diff-check PASS; 0 GPU,
  modelos, red o descargas.
- **Estado:** `VISUAL_INPUTS_PREPARED_WITH_1024_ASSETS_2048_BLOCKED`; no hay ASK ni
  mejora científica demostrada.
- **Evidencia:** [DQ_DEV671_HIGH_RESOLUTION_VISUAL_INPUT.md](DQ_DEV671_HIGH_RESOLUTION_VISUAL_INPUT.md).

## DQ-DEV.6.72: Mapillary 2048 y último piloto Direct V3

- **Fecha:** 2026-11-19.
- **Adquisición:** autorización exacta, preflight sin red y 2/2
  `thumb_2048_url`; ambas JPEG equirectangulares 2048×1024, cero retries y URL
  temporales no persistidas.
- **Derivados:** ocho perspectivas 2048² y dos atlas 4096², cuatro yaw/HFOV 90°,
  mismos parámetros para A/B; activos 1024 intactos.
- **Calidad:** interfaz ciega 1024/2048 preparada; mayor muestreo verificado, pero
  mejora perceptual no declarada automáticamente.
- **Piloto:** una inferencia Direct V3 con dos atlas high-res, 1 carga, 512 tokens,
  cero retries/fallback/batching; autorización GPU sigue pendiente.
- **Validación:** 19 tests, XGrammar/tokenizer, JS y HTTP PASS; `--validate-only`
  cero GPU/modelos.
- **Evidencia:** [DQ_DEV672_MAPILLARY_2048_AND_DIRECT_V3_PILOT.md](DQ_DEV672_MAPILLARY_2048_AND_DIRECT_V3_PILOT.md),
  manifest visual `d5e9affb...c83cfa3` y piloto `5d3c5f13...175b37ff`.

## DQ-DEV.6.73: ejecución final Direct V3 H37

- **Fecha:** 2026-11-19; finalizó 20:22 CET, antes del corte 20:30.
- **Preflight:** hashes/atlas/yaws/prompt/snapshot/XGrammar/GPU PASS; processor CPU
  registró 33142 tokens y grids 2×`[1,256,256]`.
- **Ejecución:** Qwen3-VL-8B BF16/SDPA, 1 carga, 1 inferencia, 75/512 output
  tokens, cero retries/fallback/batching.
- **Recursos:** carga 94516,782 ms, generación 46357,185 ms, pico CUDA asignado
  28429518336 B.
- **Resultado:** `STOP/NO_RELIABLE_POSITIVE_DIFFERENCE`, JSON y terminal Direct V3
  válidos; no hay evidencias, alternativas, pregunta o review ASK.
- **Interpretación:** abstención razonable, no fallo técnico; no demuestra ausencia
  de diferencias, pero el método directo no produjo pregunta utilizable.
- **Decisión:** cerrar Direct V3 y recomendar DQ-Pilot bajo autorización separada;
  no repetir, responder ni ejecutar E1.
- **Evidencia:** [DQ_DEV673_DIRECT_V3_FINAL_PILOT_RESULT.md](DQ_DEV673_DIRECT_V3_FINAL_PILOT_RESULT.md),
  manifest final `024217ac...10ff382`.

## DQ-PILOT.1: investigación y diseño de transferencia

- **Fecha:** 2026-11-19.
- **Fuentes:** paper CVPR/arXiv, código oficial DlgPR commit `61f101c...`, modelo
  HF revisión `cf5c7b8...` y dataset revisión `752bc68...` auditados sin descargar.
- **Método real:** Qwen2.5-VL-7B SFT+GRPO, cuatro candidatos CMPL e historial;
  pregunta libre `<think>/<question>` optimizada con retrieval reward.
- **Límite:** cinco rondas y sin STOP/ABSTAIN nativos; answerer sintético usa
  descripción fina target. Terminales futuros Atlas no se atribuyen a DQ-Pilot.
- **Diseño:** reproducción oficial DQ-Cities separada de transferencia zero-shot
  CT2L/Mapillary. No mezclar resultados ni afirmar reproducción en Madrid.
- **Piloto recomendado:** una inferencia H27 sobre panel individual 4/4 D112,
  checkpoint congelado, inglés, cero retries; primero adquisición/preflight aparte.
- **Validación:** 5 tests CPU y JSON/diff PASS; cero red de adquisición, descargas,
  GPU, modelos, training, H38-H61, I01-I20 o E1.
- **Evidencia:** [DQ_PILOT1_RESEARCH_AND_TRANSFER_DESIGN.md](DQ_PILOT1_RESEARCH_AND_TRANSFER_DESIGN.md).

## DQ-PILOT.2: adquisición parcial y preflight ARM64

- **Fecha:** 2026-11-19.
- **Código:** DlgPR adquirido en commit `61f101c...`, tree `9b5c693...`, limpio;
  sin LFS/pesos/datasets auxiliares.
- **Checkpoint:** config/tokenizer/processor/índice de revisión `cf5c7b8...`
  adquiridos y verificados; cuatro shards (16.584.333.312 B) no descargados por
  disponer solo de 6.607.691.776 B persistentes.
- **ARM64:** Qwen2.5-VL config/tokenizer/processor y SDPA PASS en CPU; processor H27
  3967 tokens y cuatro grids; carga de pesos/GPU no probada.
- **H27:** panel D109+D112 4/4 congelado en orden C1–C4, ranks privados 1/2/3/12,
  cuatro JPEG íntegros, cero GT/ranking expuesto.
- **Adapter:** prompt/formato oficial, parseo think/question, reasoning privado,
  pregunta no reescrita, validadores y STOP/ABSTAIN host separados.
- **Validación:** 15 tests CPU, py_compile/JSON/diff PASS; 0 GPU/inferencias/training.
- **Estado:** `H27_PANEL_READY_CHECKPOINT_WEIGHTS_MISSING`; solicitud GPU bloqueada.
- **Evidencia:** [DQ_PILOT2_ACQUISITION_AND_ARM64_PREFLIGHT.md](DQ_PILOT2_ACQUISITION_AND_ARM64_PREFLIGHT.md).

## DQ-PILOT.3: auditoría de almacenamiento

- **Fecha:** 2026-11-19.
- **Topología:** un único NVMe; raíz ext4 es el único volumen persistente de datos.
  Home, tmp, HF y Docker comparten 6.541.586.432 B disponibles.
- **Descartados:** `/dev/shm` 65,3 GB y `/run` son tmpfs; `/mnt`/`/media` vacíos;
  sin NFS/NAS/disco de datos adicional.
- **Reutilización:** 0/4 blobs oficiales por SHA en cachés HF autorizadas; no se
  interpretaron chunks Xet opacos ni pesos de otros Qwen como equivalentes.
- **Dimensionado:** objetos Hub 16.584.414.544 B más reserva 5 GiB =
  21.953.123.664 B mínimos; recomendados 22 GiB.
- **Plan:** descargador secuencial fail-closed preparado; SHA por shard, cero
  retries, margen recalculado y autorización exacta obligatoria.
- **Resultado:** `NO_SUITABLE_PERSISTENT_DESTINATION_AVAILABLE`; cero borrados,
  movimientos, prune, pesos, GPU o inferencias.
- **Evidencia:** [DQ_PILOT3_STORAGE_AUDIT_AND_DOWNLOAD_PLAN.md](DQ_PILOT3_STORAGE_AUDIT_AND_DOWNLOAD_PLAN.md).

## DQ-PILOT.4: auditoría Docker selectiva

- **Fecha:** 2026-11-19.
- **Protección:** contenedores/volúmenes, CT2L, Qwen3-VL, F4 Carto, imágenes TFG
  etiquetadas y todos los proyectos ajenos excluidos de eliminación.
- **Hallazgo:** 26 imágenes untagged, cero contenedores, labels exactos
  `atlas-app-test/browser-check`, historial `Dockerfile.browser`; outputs efímeros
  funcionalmente reconstruibles.
- **Propuesta:** lista cerrada de 21 imágenes antiguas, ~16,42 GB unique lógico;
  disponible nominal posterior ~22,96 GB, gate 21,953 GB.
- **Cautela:** recuperación física no garantizada por referencias BuildKit; medir
  después de cada ID y detener al alcanzar gate.
- **Build cache:** cuatro records TFG (~4,064 GB) clasificados review-only y fuera
  de fase 1; requerirían autorización separada.
- **Validación:** preflight 21/21 PASS, template pendiente, ejecutor sin force/prune
  global; cero recursos modificados.
- **Evidencia:** [DQ_PILOT4_DOCKER_RECOVERY_AUDIT.md](DQ_PILOT4_DOCKER_RECOVERY_AUDIT.md).

## DQ-PILOT.5: eliminación selectiva autorizada

- **Fecha:** 2026-11-19.
- **Ejecución:** 21/21 imágenes untagged `atlas-app-test/browser-check` eliminadas
  individualmente, sin force/prune; todos los comandos retornaron 0.
- **Espacio:** 6.518.169.600 B → 6.518.595.584 B; solo 425.984 B físicos. Gate
  21.953.123.664 B no alcanzado; déficit 15.434.528.080 B.
- **Causa:** BuildKit conserva snapshots/capas; `UNIQUE SIZE` de imagen no se
  materializó como bloques libres.
- **Protección:** 5 reservas, 9 imágenes protegidas, 26 contenedores y 13 volúmenes
  intactos; snapshot protegido idéntico.
- **Restricciones:** build cache, pesos, GPU/inferencia, H38-H61 y GT intactos.
- **Decisión:** autorización consumida y no reutilizable; detenerse. Preferir
  almacenamiento externo o nueva auditoría/autorización de cache IDs exactos.
- **Evidencia:** [DQ_PILOT5_DOCKER_REMOVAL_RESULT.md](DQ_PILOT5_DOCKER_REMOVAL_RESULT.md),
  raw `0b2448db...afa0a5`.

## DQ-PILOT.6: auditoría de snapshots BuildKit

- **Fecha:** 2026-11-19.
- **Hallazgo:** DQ-PILOT.5 reclasificó ~16,42 GB de Shared a Private sin reducir
  total BuildKit. Se reconstruyeron 21 cadenas exactas por timestamp/padres.
- **Candidatos:** 189 records privados/reclaimable, cero overlap protegido y cero
  hijos externos; base Node, cinco reservas y siete tags browser excluidos.
- **Tamaño:** 16.417.488.869 B lógico; 16.414.469.869 B conservador; Chromium
  explica ~14,614 GB.
- **Viabilidad:** déficit 15.459.906.896 B; margen conservador nominal ~0,955 GB.
  Recuperación física plausible con probabilidad moderada, no garantizada.
- **Procedimiento:** prune exacto `id=<full>` leaf-to-root, sin `--all`, stop por
  gate, autorización hash-bound; preflight 189/189 PASS.
- **Restricciones:** cero prune/modificación Docker/pesos/GPU/inferencia.
- **Evidencia:** [DQ_PILOT6_BUILDKIT_SNAPSHOT_AUDIT.md](DQ_PILOT6_BUILDKIT_SNAPSHOT_AUDIT.md),
  audit `c6e768b8...ed22a7`.

## DQ-PILOT.7: prune selectivo BuildKit autorizado

- **Fecha:** 2026-11-19.
- **Preflight:** audit/roots exactos, 189/189 privados/reclaimable, cero overlap/
  hijos externos, 12 terminales protegidas y cero builds concurrentes.
- **Ejecución:** 171 records exactos eliminados leaf-to-root; stop automático al
  gate; 18 records autorizados conservados; cero IDs fuera del audit.
- **Espacio:** 6.488.915.968 B → 22.135.431.168 B; recuperación física
  15.646.515.200 B; margen 182.307.504 B sobre gate.
- **BuildKit:** 46,84 → 31,98 GB; private 25,78 → 10,92 GB; shared 21,06 GB.
- **Protección:** terminales 12/12, imágenes 9/9, 26 contenedores y 13 volúmenes
  intactos; cero imágenes/weights/GPU/inferencia.
- **Decisión:** `TARGET_REACHED`; autorización consumida. No podar 18 restantes ni
  descargar pesos sin autorización separada.
- **Evidencia:** [DQ_PILOT7_BUILDKIT_PRUNE_RESULT.md](DQ_PILOT7_BUILDKIT_PRUNE_RESULT.md),
  raw `c1bb88ba...fa77a`.

## DQ-PILOT.8: checkpoint oficial completo

- **Fecha:** 2026-11-19.
- **Preflight:** 22.133.465.088 B libres, requerido 21.953.123.664 B, destino
  persistente/escribible, cero shards/temporales previos.
- **Descarga:** cuatro shards oficiales secuenciales, revisión `cf5c7b8...`, HTTP
  local_dir, Xet deshabilitado, máximo un temporal, cero retries.
- **Integridad:** 4/4 tamaños y SHA exactos; Safetensors 729/729 tensors, cero
  missing/extra; config/tokenizer/processor PASS CPU.
- **Espacio:** final 5.548.412.928 B; reserva 5 GiB mantenida con margen
  179.703.808 B.
- **Recursos:** 315,38 s; cero GPU/model load/inferencia/training; sin duplicados
  en caché global ni parciales.
- **Estado:** `CHECKPOINT_WEIGHTS_COMPLETE`, `CHECKPOINT_SHA256_VERIFIED`,
  `CHECKPOINT_SAFETENSORS_VALID`.
- **Evidencia:** [DQ_PILOT8_CHECKPOINT_DOWNLOAD_RESULT.md](DQ_PILOT8_CHECKPOINT_DOWNLOAD_RESULT.md),
  raw `368e7b40...3a56d`, manifest `a966a6ac...66f8b2`.

## DQ-PILOT.9: runtime ARM64 y preflight CPU

- **Fecha:** 2026-11-19.
- **Runtime:** venv fino ARM64, 14.729 B aparentes/57.344 B bloques, sin pip o
  instalaciones; reutiliza explícitamente PyTorch 2.11/CUDA13 + Transformers 5.9.
- **Decisión de versión:** 5.9 local validado frente a release 4.55.2/config 4.57.1;
  equivalencia no afirmada y carga GPU aún pendiente.
- **CPU H27:** 3967 tokens, grids 3×`[1,54,74]` + `[1,36,74]`, template exacto,
  config/tokenizer/processor PASS, CUDA invisible.
- **Meta:** arquitectura instanciada sin pesos; 8.292.166.656 params en device meta,
  delta RSS 2,75 MB.
- **Worker:** carga BF16/SDPA one-shot preparada; cero processor/query/images,
  ausencia estática de `generate`, release/telemetría; validate-only PASS.
- **Recursos:** 97,7 GB RAM disponible, PSI 0, swap casi llena; disco mantiene solo
  ~177,5 MB sobre reserva.
- **Estado:** `DQ_PILOT_ARM64_RUNTIME_READY`, GPU request pendiente y no autorizado.
- **Evidencia:** [DQ_PILOT9_ARM64_RUNTIME_AND_CPU_PREFLIGHT.md](DQ_PILOT9_ARM64_RUNTIME_AND_CPU_PREFLIGHT.md).

## DQ-PILOT.10: primera carga GPU controlada

- **Fecha:** 2026-11-19.
- **Preflight:** 97,6 GB RAM disponible, PSI 0, swap casi llena registrada, 0
  procesos CUDA, una GB10, worker sin forward/generate y validate-only PASS.
- **Carga:** Qwen2.5-VL DQ-Pilot, 8.292.166.656 params, todos BF16/cuda:0,
  buffers cuda:0, SDPA, placement explícito; 88,99 s.
- **Memoria:** pico CUDA allocated 16.584.355.840 B, reserved 16.588.472.320 B;
  pico RSS 17.572.184.064 B; mínimo RAM disponible 63.435.976.704 B.
- **Ejecución:** 1 carga, 0 processor/images/queries/forward/generate/inferencias,
  cero warnings/retries/network/training.
- **Liberación:** CUDA allocated/reserved 0, cero procesos compute, PSI 0.
- **Estado:** `DQ_PILOT_GPU_LOAD_PASS`, compatibilidad BF16/SDPA validada solo para
  carga; autorización consumida.
- **Evidencia:** [DQ_PILOT10_GPU_LOAD_RESULT.md](DQ_PILOT10_GPU_LOAD_RESULT.md),
  telemetría `db6daa48...fa5af`, release `89b88855...a2745`.

## DQ-PILOT.11: primera generación real H27

- **Fecha:** 2026-11-19.
- **Input:** panel H27 D112 congelado I1–I4, 3967 tokens, cuatro grids exactos,
  prompt/template nativos; cero GT/ranks/scores/CMPL/answerer.
- **Ejecución:** 1 carga + 1 generate, BF16/SDPA, do_sample false, beams 1,
  465/1024 tokens, EOS, cero retries/fallback.
- **Pregunta:** “What specific feature can be seen on the building to the left of
  the witness?”; raw think/question preservado, think privado.
- **Validación:** formato y seguridad textual PASS; grounding/discriminación/
  respondibilidad/novedad pendientes de revisión perceptual.
- **Recursos:** carga 90,24 s, processor 43,62 ms, TTFT 2,71 s, generación 42,52 s;
  pico CUDA 17.489.911.296 B, pico RSS 17.709.514.752 B.
- **Liberación:** pequeño contexto CUDA antes de exit, cero procesos compute tras
  exit; no persistent leak.
- **Review:** UI ciega v2 preparada; sin respuesta humana ni E1.
- **Evidencia:** [DQ_PILOT11_H27_GENERATION_RESULT.md](DQ_PILOT11_H27_GENERATION_RESULT.md),
  raw `f9a11fe5...ba7177`, review `99485146...e7cb9`.

## DQ-PILOT.12: corrección del bucle iterativo

- **Fecha:** 2026-11-19.
- **Corrección:** cada respuesta real vuelve a descripción acumulada → LLM → CT2L
  → ranking/reserva nuevos → panel Mapillary nuevo → DQ-Pilot → validación → ES.
- **Límite:** preguntas 1–3 desde rounds 0–2; respuesta 3 produce round 3 LLM+CT2L
  final y nunca pregunta 4.
- **Persistencia:** state atómico, artefactos inmutables por paso/ronda y resume sin
  repetir LLM/CT2L/panel/DQ/translation ya completados.
- **Parada:** usuario/insuficiencia/invalidación conservan ranking actualizado de la
  respuesta antes de completar.
- **Traducción:** puerto local/versionado obligatorio, sin reparación; modelo real
  pendiente de auditoría.
- **Validación:** 10 tests CPU; simulación completa rounds `[0,1,2,3]` y stop
  temprano `[0,1]`; cero GPU/modelos/GT.
- **Evidencia:** [DQ_PILOT12_ITERATIVE_LOOP_CORRECTION.md](DQ_PILOT12_ITERATIVE_LOOP_CORRECTION.md),
  simulación `6665f15c...dc247`.

## DQ-PILOT.13: auditoría e integración estática de adaptadores reales

- **Fecha:** 2026-11-19.
- **Auditoría:** Qwen3-8B FreeText, CT2L Madrid 50 m, selección Mapillary
  metadata-only, DQ-Pilot oficial, gates host y alternativas locales EN→ES.
- **Implementación:** adaptadores hash-bound para seis puertos; CT2L exige envelope
  exhaustivo 253 por ronda; panel metadata-only queda `prepared_pending_review`.
- **Controlador:** nuevo gate durable `AWAITING_PANEL_REVIEW`; un rechazo finaliza
  antes de DQ-Pilot y conserva el ranking de la ronda.
- **Traducción:** no hay modelo local adecuado/validado. Marian/OPUS-MT queda como
  candidato pendiente, no seleccionado; adaptador fail-closed, cero fallback.
- **Pruebas:** 24 tests CPU conjuntos, `py_compile`, JSON y `git diff --check` PASS.
- **Ejecución:** 0 GPU, modelos, inferencias, generaciones, CT2L reales, red,
  descargas, instalaciones o respuestas humanas.
- **Piloto:** borrador H33 development reutilizado, máximo 3 preguntas; no
  autorizado ni ejecutado.
- **Evidencia:** [DQ_PILOT13_REAL_ADAPTER_AUDIT.md](DQ_PILOT13_REAL_ADAPTER_AUDIT.md),
  `config/dq_pilot13_real_adapter_audit.json` y
  `config/dq_pilot13_h33_development_pilot.request.json`.

## DQ-PILOT.14: preparación del runtime genérico NVIDIA GB10

- **Fecha:** 2026-11-19.
- **Diagnóstico:** DQ-PILOT.10/11 prueban carga y una generación GB10 ARM64 con
  PyTorch 2.11+cu130, Transformers 5.9.0, BF16 y SDPA; no prueban equivalencia con
  4.55.2/4.57.1 ni estabilidad residente.
- **Implementación:** lifecycle genérico one-shot/residente, backend Transformers
  perezoso, worker CLI, guards stable-swap-v2, autorización por request, hasta tres
  rounds únicos y ejecución serializada.
- **Privacidad:** raw/think solo bajo `private/` 0700/0600; proyección pública sin
  raw, con pregunta y hashes.
- **Generación:** se explicitan parámetros antes heredados: repetition penalty
  1,05, EOS 151645/151643, PAD 151643 y `use_cache=true`.
- **Release:** distingue allocator cero, residual dentro del proceso y verificación
  posterior a la salida.
- **Validación CPU:** 38 tests conjuntos, incluido CLI validate-only con CUDA
  invisible; sintaxis y JSON PASS.
- **Ejecución:** 0 cargas, generate, GPU, modelos, inferencias, red, descargas,
  respuestas humanas o H33.
- **GPU posterior:** plan A/B/C con presupuesto efectivo cero y autorizaciones
  separadas; ninguna fase se ejecutó.
- **Traducción:** Marian/OPUS-MT sigue como candidato no adquirido/validado; tamaño
  exacto desconocido y límite de 500 MiB solo propuesto, no autorizado.
- **Evidencia:** [DQ_PILOT14_GB10_RUNTIME_PREPARATION.md](DQ_PILOT14_GB10_RUNTIME_PREPARATION.md).

## DQ-PILOT.15: request y preflight GPU Fase A

- **Fecha:** 2026-11-19.
- **Selección:** H27 reutilizado como réplica técnica; único panel D112 development
  4/4, sin selección por GT/métricas. No es independiente ni nueva evidencia.
- **Package:** request genérico conserva mensajes y bytes H27; panel
  `db118bd4...df60`, ranking exhaustivo `ef27a1e...8806f`, cuatro imágenes únicas.
- **Preflight:** ARM64/GB10, Torch estático 2.11.0+cu130, Transformers 5.9.0,
  checkpoint completo, 97,37 GB disponibles, PSI 0, deltas swap/reclaim/OOM 0,
  cero CUDA/Ollama y 5,49 GB libres.
- **Corrección:** v1 bloqueó solo porque metadata omitía `+cu130`; v2 leyó
  `torch/version.py` sin importar Torch. Historial append-only preservado.
- **Autorización:** pending v4 `9f8afc46...88bf`, ligada a request, panel, ranking,
  runtime, módulo, worker, supervisor, checkpoint y preflight; no aprobada,
  consumida ni reutilizable.
- **Supervisor:** process group, timeout 300 s, TERM→KILL, cero retries y postflight
  CUDA. Validate-only PASS con cero procesos posteriores.
- **Pruebas:** 59 PASS; sintaxis y whitespace PASS; cero cargas, generate,
  inferencias, GPU, red, descargas, H33 o conjuntos reservados.
- **Evidencia:** [DQ_PILOT15_GPU_PHASE_A_PREFLIGHT.md](DQ_PILOT15_GPU_PHASE_A_PREFLIGHT.md),
  `/tmp/opencode/dq-pilot15-h27-phase-a-v1/package-manifest-v4.json`.

## DQ-PILOT.16: ejecución GPU Fase A

- **Fecha:** 2026-11-19.
- **Autorización:** one-shot explícita `aa9cb2d7...84e15`; una carga propuesta, un
  generate, H27/4 imágenes, cero retries/fallback. Consumida tras un lanzamiento.
- **Preflight inmediato:** PASS, hashes/shards/GB10/stable-swap/Ollama/CUDA ajena;
  SHA `43342f78...43838`.
- **Resultado:** FAIL antes de model load; `BACKEND_LOAD_FAILED/KeyError`, porque
  backend esperaba `runtime_manifest.versions` y config autorizado usa `software`.
- **Contadores:** 1 worker launch, 1 load attempt, 0 loads completadas, 0 generate,
  0 inferencias, 0 preguntas/raw/think.
- **Liberación:** in-process CUDA 0/0; cero procesos compute post-exit; postflight
  estable SHA `4bb68e19...2683`.
- **Autorización consumida:** `a9d86034...8098`, sin retry, reutilización, Fase B o
  ejecución adicional autorizada.
- **Comparación DQ-PILOT.11:** processor/tokens/grids/generación no alcanzados; no
  existe salida nueva que comparar.
- **Pruebas:** 63 PASS. H33/H38-H61/CT2L E1 no usados.
- **Evidencia:** [DQ_PILOT16_GPU_PHASE_A_RESULT.md](DQ_PILOT16_GPU_PHASE_A_RESULT.md),
  `/tmp/opencode/dq-pilot15-h27-phase-a-run-v1/final-manifest.json`.

## DQ-PILOT.17: recuperación del contrato runtime y nuevo preflight

- **Fecha:** 2026-11-19.
- **Causa reproducida:** test CPU obtiene el mismo `KeyError("versions")` sobre el
  runtime DQ-PILOT.14, sin importar Torch.
- **Corrección:** normalizador/schema `dq-pilot-runtime-manifest-v2`; dispatch por
  contrato exacto, backend tipado y normalización antes de imports/validate-only.
- **Auditoría:** se reforzaron root/auxiliares checkpoint, lineage panel-ranking,
  query projection, tipos/hashes request, perfil processor H27 y consumo atómico
  prospectivo de autorización.
- **Preflight profundo:** 4 shards/729 tensores, metadata/version files, schema,
  request/panel/ranking/lineage/históricos; cero Torch/Transformers/Pillow/CUDA.
- **Package final:** `/tmp/opencode/dq-pilot17-h27-phase-a-v2`, manifest
  `99632f6d...1239`; H27 byte-exacto salvo envelope/perfil processor versionado.
- **Autorización:** pending v2 `a288600b...955f`, no aprobada/consumida; output v2
  ausente; DQ-PILOT.16 permanece consumida e intacta.
- **Validate-only:** PASS, runtime v2, 0 loads/generate/GPU/procesos CUDA.
- **Tests:** 84 PASS; sintaxis, JSON, hashes y whitespace PASS.
- **Estado:** Fase B bloqueada; no H33/H38-H61/E1/modelos/inferencias.
- **Evidencia:** [DQ_PILOT17_RUNTIME_CONTRACT_RECOVERY.md](DQ_PILOT17_RUNTIME_CONTRACT_RECOVERY.md).

## DQ-PILOT.18: validación GPU one-shot del worker v17

- **Fecha:** 2026-11-19.
- **Autorización:** v2 one-shot `893c375b...1499`, reservada atómicamente y
  consumida `80844456...d0a9`; 1 load/1 generate, cero retry/fallback.
- **Resultado:** `GPU_PHASE_A_COMPLETED`; carga 93,815 s, processor 69,45 ms,
  generación 42,462 s, TTFT 2,645 s, 465 tokens, 10,951 tokens/s.
- **Salida:** pregunta y raw SHA byte-exactos a DQ-PILOT.11; mismos 3967 tokens,
  grids y picos CUDA.
- **Memoria:** pico allocated/reserved 17.489.911.296/18.211.667.968 B; residual
  in-process 9.568.256/39.845.888 B, cero procesos tras exit.
- **Privacidad:** raw/think 0700/0600, no presente en salida pública.
- **Postflight:** estable, SHA `9a657f5a...107f`; PSI/reclaim/swap I/O/OOM 0.
- **Limitación:** no hubo monitor continuo RSS/MemAvailable durante carga/generate.
- **Restricciones:** Fase B/C, H33, H38-H61 y E1 no ejecutados.
- **Evidencia:** [DQ_PILOT18_GPU_PHASE_A_RESULT.md](DQ_PILOT18_GPU_PHASE_A_RESULT.md),
  manifest `4730d13a...0fb1`.

## DQ-PILOT.19: preparación CPU de inferencia residente

- **Fecha:** 2026-11-19.
- **Runtime:** policy Fase B de 1 carga/2 requests/1 generación concurrente;
  session binding, sin reload tras unload, tercer request rechazado.
- **Monitor:** externo CPU-only, 8 etapas, RSS/MemAvailable/PSI/swap/vmstat y
  snapshots CUDA opcionales; métricas ausentes/presión fallan cerrado.
- **Residual:** memoria residente/cache separada de residual post-unload; allocated
  post-unload >0 envenena runtime y exige exit, sin claim de fuga n=1.
- **Persistencia:** journal/reservas/commits; proyección committed se reutiliza;
  restart incierto o sin modelo bloquea nueva generación.
- **Requests:** TECH-R1/R2 son fixtures opacas disjuntas, cero GT/respuestas y no
  autorizables para GPU; dos auths y lease pending.
- **Simulación v4:** 1 load, 2 generate, 1 release, monitor PASS, cero GPU/modelos;
  report `77ed14b3...33ed4`.
- **Validación:** 102 tests PASS, CLI validate-only PASS, hashes/schema/sintaxis y
  whitespace PASS.
- **Estado:** `RESIDENT_RUNTIME_PREPARED`, `CONTINUOUS_MEMORY_MONITOR_READY`,
  `CUDA_RESIDUAL_POLICY_DEFINED`, `TWO_REQUEST_CPU_SIMULATION_PASS`,
  `GPU_PHASE_B_NOT_EXECUTED`, `H33_NOT_EXECUTED`.
- **Evidencia:** [DQ_PILOT19_RESIDENT_RUNTIME_PREPARATION.md](DQ_PILOT19_RESIDENT_RUNTIME_PREPARATION.md).

## DQ-PILOT.20: preparación Fase B con paneles Mapillary reales

- **Fecha:** 2026-11-19.
- **Infraestructura:** supervisor externo CPU + un worker GPU residente, IPC JSONL,
  monitor `/proc`, timeouts por etapa, TERM/KILL, una carga/dos calls/cero retry.
- **Paneles:** H27 D112 4/4 y H28 V7 proxy 4/4; cuatro JPEG reales/distintos por
  panel, rankings CT2L y lineage; H28 no se presenta como D112 4/4.
- **Processor CPU:** H27 3967 tokens; H28 3972; mismos grids/pixel shape; cero
  modelo/generate/GPU.
- **Package:** `/tmp/opencode/dq-pilot20-real-phase-b-v4`, manifest
  `cbd5d5e2...a6ed`; lease y dos auths pending/no consumidas.
- **Validate-only:** PASS, 2 requests, 0 loads/generate/GPU.
- **Tests:** 101 PASS; subprocess fake cubre happy path, timeout, fallo, monitor y
  reserva duplicada; hashes/schema/whitespace PASS.
- **Restricciones:** GPU/Fase B/H33/H38-H61/E1 no ejecutados; sin descargas.
- **Evidencia:** [DQ_PILOT20_REAL_RESIDENT_PHASE_B_PREPARATION.md](DQ_PILOT20_REAL_RESIDENT_PHASE_B_PREPARATION.md).

## DQ-PILOT.21: sesión GPU residente H27/H28

- **Fecha:** 2026-11-20.
- **Ejecución:** 1 worker, 1 model load, 2 generate, mismo proceso/modelo, cero
  retry/fallback; monitor externo 204 muestras.
- **H27:** ASK publicado, pregunta/raw byte-exactos a DQ-PILOT.18.
- **H28:** generate completó, pero host rechazó `question:internal_reference`; no
  pregunta pública y raw/think no preservado por orden de persistencia.
- **Resultado:** `GPU_RESIDENT_PHASE_B_FAILED_AFTER_TWO_GENERATIONS`; residencia y
  monitor validados, Fase B global FAIL por auditoría incompleta H28.
- **Memoria:** una carga, IDLE y entrada H28 con allocated/reserved idénticos;
  crecimiento pico +751.104 B; sin presión/reclaim/swap/OOM.
- **Release:** residual 9,57/39,85 MB, exit requerido, cero procesos post-exit y
  postflight estable.
- **Autorizaciones:** lease y dos auths consumidas/no reutilizables; Fase C no
  autorizada.
- **Post-verificación:** un Ollama/Qwen externo apareció >1 h después del postflight;
  no pertenece a la sesión. 91 tests propios PASS; dos tests históricos no
  herméticos fallan al consultar el estado CUDA actual con esa carga externa.
- **Evidencia:** [DQ_PILOT21_GPU_RESIDENT_PHASE_B_RESULT.md](DQ_PILOT21_GPU_RESIDENT_PHASE_B_RESULT.md),
  manifest `d45390af...09ad`.

## DQ-PILOT.22: persistencia privada antes de validación

- **Fecha:** 2026-11-20.
- **Causa:** runtime validaba antes de persistir; H28 generó pero perdió raw/think
  al ser rechazado por `question:internal_reference`.
- **Corrección:** transacción durable generate→raw/metadata/commit privado→decisión
  host→proyección solo ACCEPT→commit terminal; 0700/0600 y fsync file/dir.
- **Host:** reglas/regex sin cambios; fixtures documentan política léxica conservadora.
- **Resume:** raw committed permite repetir solo validación CPU; generate iniciado
  sin raw queda incierto/no-retry.
- **Tests:** fault injection write/fsync/rename/fsync-dir y crashes por etapa;
  109 PASS, PRIVACY_PASS.
- **Simulación:** segunda generación fixture rechazada pero auditable; 1 load/2
  generate, cero GPU; report `4d57eb5c...e844b`.
- **Históricos:** DQ-PILOT.18–21 conservan hashes originales.
- **Recomendación:** residencia técnica DQ-PILOT.21 se conserva; repetir Fase B solo
  para validar dos publicaciones auditables/Fase C, con nueva autorización.
- **Evidencia:** [DQ_PILOT22_PRIVATE_PERSISTENCE_RECOVERY.md](DQ_PILOT22_PRIVATE_PERSISTENCE_RECOVERY.md).

## DQ-PILOT.23: traducción e integración iterativa CPU

- **Fecha:** 2026-11-20.
- **Integración:** factory real inyectable conecta Qwen FreeText, CT2L 253, panel
  dinámico, DQ privado, validación y traductor contractual.
- **Bucle:** E0–E3, máximo 3 preguntas; respuesta 3 y stop humano ejecutan retrieval
  final; round 3 sin panel/pregunta.
- **Rechazos:** host-rejected termina con último ranking; traducción inválida termina
  antes de presentar; cero fallback/repair.
- **Traducción:** ningún modelo EN→ES local validado. Marian sigue candidato ausente;
  adapter default `TRANSLATION_UNAVAILABLE`.
- **CPU:** 4 rankings ×253, Top-20 por ronda, paneles dinámicos, acumulación, resume,
  GT/think leakage gates; report v2 `283b59c3...e3f`.
- **Piloto:** plan de una pregunta bloqueado; no consulta seleccionada ni auths/GPU/
  E1/respuesta humana.
- **Estado:** `ITERATIVE_PIPELINE_PREPARED`, `FULL_CATALOG_RETRIEVAL_PRESERVED`,
  `TRANSLATION_STATUS_EXPLICIT`, `REAL_HUMAN_PILOT_PENDING`, `GPU_NOT_USED`.
- **Evidencia:** [DQ_PILOT23_ITERATIVE_PIPELINE_PREPARATION.md](DQ_PILOT23_ITERATIVE_PIPELINE_PREPARATION.md).
# DQ-PILOT.24 — Integración web/API con fixtures CPU (2026-11-20)

- Alcance: contratos frontend/API, persistencia, revisión perceptual/traducción y
  flujo Chromium sobre fixture; cero GPU, cero modelos y cero respuestas humanas
  reales.
- Resultado Python focalizado final (controlador, integración, traducción, API y
  regresión FreeText): `48 passed`.
- Resultado frontend: `64 passed`, `1 skipped`; build Vite `PASS`.
- Resultado browser: `DQ_PILOT24_BROWSER_PASS` con MapLibre único, Top-10 E0-E3,
  tres respuestas fixture y sin cuarta pregunta.
- El check general previo llegó a MapLibre pero falló porque el PMTiles fixture no
  incluía `vegetation_3d`; no es un resultado de calidad DialogueVPR.
- Estado científico: `TRANSLATION_UNAVAILABLE`, quality gate preparado pero no
  ejecutado, inferencia real no autorizada. H33 y H38-H61 sellados.
- Informe: [DQ_PILOT24_FRONTEND_TRANSLATION_QUALITY_INTEGRATION.md](DQ_PILOT24_FRONTEND_TRANSLATION_QUALITY_INTEGRATION.md).

## DQ-PILOT.33 — Diagnóstico pasivo de swap de Qwen E0 (2026-11-20)

- Sesión original `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97` intacta.
- Intento autorizado previo: `FAILED`, delta global `pswpin=+1` página/4 KiB;
  sin incremento observado de swap-out, reclaim directo u OOM. Ninguna carga o
  inferencia alcanzada; sin CT2L/DQ-Pilot para esta sesión.
- Observación CPU pasiva 16:25:23–16:26:23 UTC, 61 muestras/60,00016 s:
  deltas swap/reclaim/OOM/PSI-total cero, `MemAvailable` 92,28–92,36 GiB,
  swap libre 2.740 KiB. CUDA compute vacío antes/después; Ollama activo sin modelos.
- Atribución: contadores del host, no del worker; cgroup histórico no disponible.
  Se conserva `release.json` original falso; Docker detenido/PID 0 verificados
  independientemente en el diagnóstico nuevo.
- Pruebas: 15 tests CPU existentes `OK`; reproducción del gate con muestra
  original y rechazo de aprobación caducada. Ninguna nueva inferencia o autorización.
- Recomendación: conservar gate; propuesta de mejor instrumentación pendiente de
  decisión, sin implementar tolerancias ni alterar el paquete congelado.
- Artefactos privados/hash index:
  `/tmp/opencode/dq-pilot33-swap-diagnosis-20261120T162522Z/hashes.json`.
- Informe: [DQ_PILOT33_SWAP_GATE_DIAGNOSIS.md](DQ_PILOT33_SWAP_GATE_DIAGNOSIS.md).

## DQ-PILOT.34 — Instrumentación y diagnóstico pasivo de swap (2026-11-20)

- Implementación: `scripts/dq_pilot34_memory_telemetry.py`, integración launcher
  E0 y persistencia de postflight incluso con fallo; no se cambian umbrales,
  inferencia, worker ni reserva single-use. Binding incorpora el módulo nuevo.
- CPU: 40 tests `OK`, sin imports Torch/Transformers ni Docker real; AST de las
  condiciones anteriores del gate y recursos/límites del plan verificados iguales.
- Configuración observada: `/swap.img`, 16 GiB, swappiness 60, ext4/NVMe,
  sin zram y zswap desactivado. 13,22 GiB de swap en `user.slice`, 2,78 GiB en
  `system.slice`; no sumar descendientes a sus padres. No se conoce el causante
  de los episodios históricos de presión.
- Muestreo pasivo nuevo con la implementación: 11 muestras/10,00015 s,
  16:36:20–16:36:30 UTC; 92,285–92,336 GiB disponibles; swap libre 2.752 KiB;
  deltas swap/reclaim/OOM/PSI-total cero, CUDA compute vacío/Ollama sin modelos.
  No es medición de inferencia ni autorización.
- Estado: sesión y paquete anterior intactos; ninguna nueva autorización/GPU.
  Recursos permiten plantear nuevo intento condicionado a recuperación explícita,
  paquete/hash nuevos y preflight vivo; no bypass de reserva ni retry automático.
- Evidencias: `/tmp/opencode/dq-pilot34-instrumentation-20261120T163131Z/` e
  [DQ_PILOT34_MEMORY_INSTRUMENTATION_AND_SWAP.md](DQ_PILOT34_MEMORY_INSTRUMENTATION_AND_SWAP.md).

## DQ-PILOT.35 — Recuperación manual Qwen E0 preparada (2026-11-20)

- Mismo session ID/descripcion/hash; intento nuevo
  `qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01`. Registro preparado,
  sin consumo/reserva de ejecución ni aprobación GPU. Antecedente `FAILED` intacto.
- Código: contratos/lanzador/worker DQ35; generación y tokenizer delegados sin
  cambios a DQ32; gates/monitor/postflight DQ34 y lock compartido conservados.
- 61 tests CPU `OK`. Worker real con `runc`, red none y GPU ocultas:
  validación íntegra de hashes + tokenizer/plantilla, 203 tokens, Transformers5.9,
  10,678 s, sin cargar modelo/inferir; no confundir con latencia GPU.
- Preflight 10 muestras a 16:52:25–16:52:35 UTC y comprobación final:
  memoria aproximadamente 92,2 GiB, deltas swap/reclaim/OOM/PSI cero,
  CUDA compute vacío y Ollama sin modelos; swap libre 2.752 KiB. Límites intactos.
- Paquete validado: `/tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/pending/`.
  Request SHA `d1b617458df6aa738da26d95c5f25cd26d81af6313467f7985c9a7b47f09d400`;
  plan SHA `602ffff45587e887e56b3ff4341a3b3433549bf8bc09ee6f5e50915a9b5646c9`.
- Estado: `READY_FOR_EXPLICIT_QWEN_E0_ATTEMPT_2_AUTHORIZATION`, `GPU_NOT_EXECUTED`.
  No rankings/salidas Qwen reales nuevos; CT2L/DQ-Pilot no autorizados ni ejecutados.
- Evidencia: [DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md](DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md).

## DQ-PILOT.35 — Ejecución autorizada del intento 2, FAILED (2026-11-20)

- Solo sesión `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97` e intento
  `qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01`, hashes aprobados
  verificados; un lanzamiento manual, sin retry/red/descarga/fallback/GT.
- Preflight vivo PASS, 17:03:34–17:03:36 UTC, 3 muestras, 92,221–92,230 GiB.
  Qwen3-8B revisión `b968826d9c46dd6066d109eabc6255188de91218` inició CUDA/carga;
  último progreso 142/399 (36 %, tiempo parcial 45 s), sin carga finalizada
  acreditada ni salida E0/inferencia completada.
- Parada por host global `pgscan_direct=+67`, `pgsteal_direct=+67` entre muestras
  17:04:31.557004 y 17:04:32.109347; pswpin/pswpout/OOM sin incremento.
  Cgroup observado sin swap/reclaim directo/OOM; causalidad no atribuida.
- 102 muestras durante ejecución. Contenedor 58,678 s; lanzador 68,802 s;
  MemAvailable mínimo 68,113 GiB y postflight 92,093 GiB; RSS máximo muestreado
  8,002 GiB, cgroup 7,757 GiB. Pico allocator CUDA y tiempos definitivos de
  carga/inferencia no disponibles; no sustituirlos por estas métricas.
- Terminal FAILED, contenedor exited/PID 0/código 137/OOMKilled=false;
  terminación y CUDA compute vacío verificados. Release global `verified=false`
  por divergencia de counters, con postflight persistido incluso ante el fallo.
- Autorización no reutilizable; sesión durable byte por byte intacta, sin rankings.
  Campo histórico gpu_used=false no describe la carga CUDA real de este intento.
  Ningún CT2L, DQ-Pilot, tercer intento ni cambio de umbrales/código.
- Evidencia privada: `execution-result-audit.json` e índice de 42 archivos
  `execution-evidence.hashes.json` en
  `/tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/`.
  Paquete/código y primer intento conservados, hashes verificados.
- Informe: [DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md](DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md).

## DQ-PILOT.36 — Reproducción CPU y diagnóstico focalizado de reclaim (2026-11-20)

- Inputs reales DQ35 preservados: 102 muestras durante carga, preflight/postflight
  y log 142/399. No nuevos modelos/GPU, muestras de estrés ni autorización.
- Un intervalo direct reclaim +67/+67, allocstall_normal +1, background steal
  +186.633 páginas (729,035 MiB) y Cached −726,906 MiB; MemFree 0,946→1,657 GiB.
  Sin swap/OOM; PSI breve, recent some reconstruido 0,020955 %. Patrón compatible
  con recuperación de caché, sin identidad causal ni observación posterior activa.
- Simulador de PROPUESTA, no integrado al lanzador. A STOP en muestra real;
  B WATCH. Quietud posterior y recurrencia son escenarios CPU etiquetados,
  no resultados de inferencia. No umbral de páginas nuevo.
- 73 tests CPU OK: 61 regresiones y 12 nuevos; gate A real reproducido sin parche;
  sin imports Torch/Transformers ni uso de contenedores por la simulación.
- Gate/código runtime, nueve artefactos del FAILED inicial e índice de 42 archivos
  del segundo intento verificados intactos; sesión durable byte por byte igual.
- Artefactos: `/tmp/opencode/dq-pilot36-reclaim-proposal-diwtzfx8/`, especialmente
  `simulation-delivery/`, `reclaim-reconstruction.json`, `cpu-tests-delivery.txt` y
  `preservation-delivery.json`. Ningún tercer intento preparado ni gate modificado.
- Informe y siguiente decisión de aprobación:
  [DQ_PILOT36_RECLAIM_DIAGNOSIS_AND_POLICY_PROPOSAL.md](DQ_PILOT36_RECLAIM_DIAGNOSIS_AND_POLICY_PROPOSAL.md).

## DQ-PILOT.37 — Implementación B y validación CPU (2026-11-20)

- Gate puro versionado, ciclo B y opción explícita de lanzador E0 con binding
  exacto al plan; no cambios en A original, generación o modelo. A por defecto.
- 95 tests CPU OK (73 regresiones +22 nuevos), incluyendo gate real A, B,
  deltas/episodios/frontera 10 s, cgroup/swap/OOM/PSI, errores/timeout,
  postflight/liberación, lock concurrente y autorizaciones antiguas rechazadas.
- Reproducción de telemetría DQ35: A STOP, B WATCH; PSI reciente some 0,020955 %.
  No se ejecuta continuación GPU ni se extrapola seguridad de la carga completa.
- Postflight con warning verificado con mocks CPU, separados terminación, CUDA
  observada, Torch y política. Simulación integrada terminó con warning; no es
  inferencia real ni evidencia nueva de liberación CUDA en GB10.
- Archivos originales DQ32, sesión y ambos FAILED intactos por SHA; paquetes
  anteriores conservados pero binding de código del lanzador actualizado distinto.
  Cero GPU/nueva autorización/tercer intento/CT2L/DQ-Pilot en este trabajo.
- Artefactos: `/tmp/opencode/dq-pilot37-policy-b-dhaglid8/`, especialmente
  `cpu-tests-delivery.txt`, `real-telemetry-replay.json`, `verification-delivery.json`
  e índice SHA final. Siguiente paso: revisión del usuario, no nueva ejecución.
- Informe: [DQ_PILOT37_POLICY_B_CPU_IMPLEMENTATION.md](DQ_PILOT37_POLICY_B_CPU_IMPLEMENTATION.md).


## 2026-11-24 — Q2 asistida y E2 bloqueado en CT2L

Aprobación explícita y respuesta IA persistidas por FastAPI; formulario recuperable
sin fragmento corregido. Qwen E2 SUCCEEDED (52,412 s); CT2L E2 STOPPED_MEMORY
(23,542 s), sin ranking. Cierre reconciliado, StageLease liberado, E0/E1 intactos.
[Informe, comparación, procedencia y evidencias](DQ_E2_FUNCTIONAL_VALIDATION.md).
Siguiente paso bloqueado: nueva operación CT2L E2 y autorización independiente
tras revisar el STOP; Q3 no tiene UUID/plan y no se ha generado. No repetir Qwen.
