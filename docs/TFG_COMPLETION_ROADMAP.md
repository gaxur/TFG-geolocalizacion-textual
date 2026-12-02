# Hoja de ruta permanente para completar el TFG

## 2026-11-22 — DialogueVPR → VLM final (`IMPLEMENTED`, `TESTED` en CPU)

- El cierre supervisado usa el último ranking exhaustivo CT2L, conserva todas
  las rondas y añade Top-M configurable, abstenciones, ranking combinado y
  Top-10 final con fallback exacto. FastAPI y MapLibre consumen el nuevo campo
  aditivo sin sustituir el Top-10 base.
- [Contrato, puente V4 y solicitud GB10](DIALOGUE_FINAL_VISUAL.md). Las pruebas
  usan fixtures, no modelos ni campañas: 62 pruebas Python y 72 frontend
  aprobadas (1 omitida); compilación Vite correcta. No se ha validado efecto
  geográfico. [Registro de pruebas](EXPERIMENTS.md#2026-11-22--cierre-dialoguevpr--vlm-fixtures-cpu).
- **Siguiente acción, no iniciada:** acordar ventana y telemetría con el
  administrador de GB10, antes de solicitar una autorización nueva. Continúan
  bloqueadas Q1 real y la ejecución real de VLM; no se reemitieron operaciones.

## TFG-INTEGRACIÓN-FINAL — Exclusión supervisada, avance parcial en CPU

- Qwen, CT2L, DQ56 y la validación aislada DQ58 resuelven `.runtime/stagelease`
  en el checkout principal, incluso desde worktrees. Directorio local en ext4
  sobre NVMe, `0700`, propiedad de `dataai`; sin titular. No existía la raíz
  anterior, por lo que no se migró nada. DQ53 persiste identidad antes del gate; conserva el
  permiso tras una caída hasta reconciliar y comprobar proceso, cgroup y
  postflight. Sin identidad acreditable, lo retiene: no hay `force` ni TTL.
- La API lee los recibos de esa raíz por separado del buzón, en solo lectura
  con el overlay. Ningún éxito real avanza sin coincidencia de operación,
  postflight, proceso y terminal. El perfil supervisado no admite ejecutores
  GPU antiguos, ni traducción manual; replay y fixtures siguen separados.
- El recorrido E0–E3 se comprobó con terminales explícitos de fixture,
  incluidas tres traducciones supervisadas simuladas, sin cuarta pregunta.
  [Pruebas y límites](EXPERIMENTS.md#tfg-integración-final--exclusión-y-admisión-en-cpu).
- **Bloqueos:** DQ48/DQ50 no respaldan otro intento CUDA Qwen; DQ47 `execute`
  sigue cerrado. El perfil opcional `qwen_cpu` soporta interpretación y traducción
  con StageLease y política B, probado solo con dobles CPU.
  [Evidencia y límites](EXPERIMENTS.md#qwen_cpu--supervisión-opcional-en-cpu).
  DQ56 no se ejecutó con ranking vivo. No se emitió ningún paquete ni permiso
  de GPU. Los paquetes DQ56/DQ58 previos no vinculan esta revisión del lease.
- **CT2L (CPU, completado):** el [adaptador](../scripts/run_dq_supervised_ct2l.py)
  reutiliza la validación v3 y la custodia DQ53/DQ56. Lee la operación Qwen→CT2L
  vigente, adquiere el mismo lease antes del arranque y publica un terminal
  ligado al cierre observado del proceso/cgroup. [Evidencia](EXPERIMENTS.md#ct2l--integración-del-supervisor-en-cpu).
  No se verificó la imagen en ejecución ni se cargaron modelos. Sin identidad
  durable ante un fallo temprano, el permiso queda retenido.
- **E0 CPU aislada, ejecutada y completada:** una interpretación real con
  Qwen BF16, sin STOP; proceso y cgroup cerrados y lease liberado con recibo.
  [Evidencia](EXPERIMENTS.md#qwen_cpu--validación-e0-pendiente-de-autorización).
  No se validó traducción ni se ejecutó CT2L o DialogueVPR. No iniciar otra
  operación sin autorización independiente.
- **Sesión integral, E0 Qwen completada:** FastAPI admitió el terminal real y
  vinculó el texto inglés a la siguiente operación CT2L de E0. StageLease
  liberado tras el postflight. CT2L no se ejecutó; requiere su propia
  autorización. DialogueVPR queda condicionado al ranking vivo y a un panel
  Mapillary revisado. [Evidencia](EXPERIMENTS.md#sesión-integral--preparación-de-qwen-e0).
- **CT2L E0 completado:** FastAPI admitió el ranking auténtico de 253
  candidatos con el Top-20 y el Top-10. Terminación, cgroup y postflight
  verificados; StageLease libre. [Evidencia](EXPERIMENTS.md#sesión-integral--ct2l-e0-pendiente).
  La sesión espera el panel visual. La selección Mapillary real dio 4/4,
  pero el contrato de panel rechaza dos campos omitidos en la proyección de
  asociaciones. [Evidencia y bloqueo](EXPERIMENTS.md#sesión-integral--panel-mapillary-e0).
  No se creó una operación DialogueVPR. Siguiente paso no iniciado:
  corregir la proyección privada y someter el panel a revisión humana.
- **Panel E0 admitido (`TESTED`):** la proyección conserva el puesto CT2L y
  la pertenencia al radio de cada asociación. FastAPI admitió los cuatro JPEG
  originales (puestos 1, 2, 3 y 16); Firefox los mostró en el panel.
  [Comprobaciones y artefactos](EXPERIMENTS.md#sesión-integral--admisión-del-panel-e0).
  **Siguiente paso:** revisión humana explícita. El panel sigue sin aprobar y
  no existe una operación DialogueVPR preparada ni autorizada.
- **Q1 oficial, preparación `TESTED` en CPU (2026-11-22):** FastAPI registró
  la aprobación humana del panel con reservas de calidad para I3 e I4. La
  sesión está en `DQ_SUPERVISED_PENDING` (`DQ_E0`). El paquete de Q1 quedó
  sellado sin autorización de ejecución. [Evidencias y vigencia](EXPERIMENTS.md#sesión-integral--q1-oficial-pendiente-de-autorización).
  **Siguiente paso:** solicitar autorización explícita para una sola
  inferencia dentro de la vigencia del paquete y exigir el preflight vivo
  bajo StageLease. Cero cargas de modelo; no se repitieron Qwen ni CT2L.
- **Q1 r2 `TESTED` en CPU:** el supervisor del host aplica seccomp al worker
  y solo libera StageLease tras verificar la retirada del cgroup. Si este
  persiste, registra el bloqueo y retiene el permiso.
  [Paquete y evidencia](EXPERIMENTS.md#sesión-integral--q1-r2-aislamiento-y-cierre).
  **Siguiente paso:** obtener autorización nueva ligada al plan r2 y superar
  el preflight vivo. La autorización del plan anterior no se reutiliza.
- **Q1 r2 detenida antes del arranque:** la autorización nueva se registró,
  pero un timeout de la herramienta interrumpió el supervisor antes de
  completar el preflight. Sin lanzamiento ni adquisición de StageLease;
  FastAPI sigue en `DQ_SUPERVISED_PENDING`. No reintentar automáticamente.
  [Evidencia](EXPERIMENTS.md#sesión-integral--q1-r2-detenida-antes-del-arranque).
- **Q1 r2, único lanzamiento autorizado: `FAILED`.** El preflight pasó,
  pero CUDA devolvió error 304 antes de cargar el modelo. FastAPI admitió el
  terminal fallido; no hay pregunta. El postflight acreditó la retirada del
  cgroup y emitió recibo de liberación de StageLease.
  [Evidencia](EXPERIMENTS.md#sesión-integral--q1-r2-fallo-de-inicialización-cuda).
- **Diagnóstico CUDA 304 confirmado con sonda mínima:** `~@network-io`
  bloquea el socket Unix que inicializa el driver de GB10; el control con
  las mismas bibliotecas detecta una GPU. No se cambió el supervisor ni se
  reabrió la sesión; FastAPI conserva `FAILED`.
  [Evidencia](EXPERIMENTS.md#sesión-integral--diagnóstico-cuda-304-y-seccomp).
- **Seccomp experimental `TESTED` en unidad desechable:** la GB10 inicializa
  y ejecuta una operación PyTorch; aislamiento de sockets y limpieza física
  verificados, sin cambios en el supervisor ni en r2.
  [Evidencia](EXPERIMENTS.md#sesión-integral--seccomp-experimental-con-cuda-en-gb10).
- **Aislamiento CUDA integrado y `TESTED` en DQ56:** una sonda sin pesos pasó
  el preflight y postflight reales, con cgroup retirado y liberación observada.
  FastAPI permanece `FAILED` y r2 no cambió. Candidato r3 sellado, no ejecutable.
  [Evidencia](EXPERIMENTS.md#sesión-integral--aislamiento-cuda-integrado-en-dq56).
- **Nueva Q1 `BLOCKED` por ausencia de transición oficial:** la sesión
  conserva el terminal `FAILED` y `expected` devuelve HTTP 409. La aprobación
  de panel solo emite una operación desde `AWAITING_PANEL_REVIEW`; no hay
  transición de reapertura desde `FAILED`. No se modificó la sesión ni se
  emitió otro paquete ejecutable. StageLease libre y sin cgroup ni worker.
- **Reemisión local de Q1 `TESTED` en CPU:** `scripts/reissue_dq_q1.py`
  valida el fallo cerrado, los artefactos y el lease; emite una operación
  pendiente y registra su vínculo en la misma escritura atómica. 37 pruebas
  superadas y 1 omitida, solo con sesiones ficticias. FastAPI real sigue en
  `FAILED`; r2 y el candidato r3 no se modificaron.
- **Reemisión real de Q1 `SUCCESS`:** `ea2c6690-79c4-48eb-a2cf-2cd1a777dd18`
  ligada al terminal fallido anterior. FastAPI `DQ_SUPERVISED_PENDING` (`DQ_E0`),
  `expected` HTTP 200, sin pregunta ni autorización reutilizada. Historial
  y artefactos verificados intactos; StageLease libre y sin recursos residuales.
- **Nuevo Q1 r4 sellado, no autorizado:** paquete `dialoguevpr-q1-ea2c6690-79c4-48eb-a2cf-2cd1a777dd18-r4`,
  plan `6eadad0d602da0f280609c96d85844c09ce2e5c7daf29089627aa57ab9f33fa2`,
  caducidad `2026-11-23T20:59:36Z`. Preparador oficial y verificación estática/CPU
  correctos, 18 entradas de inventario válidas. FastAPI pendiente, StageLease
  libre; sin pesos, generación, arranque ni autorización previa reutilizada.
- **Q1 r4 `STOPPED_MEMORY`:** un arranque autorizado, carga iniciada y
  detenida por reclaim directo; sin generación. Worker y cgroup ausentes,
  pero postflight falló por PSI y StageLease sigue retenido. FastAPI `FAILED`.
  [Evidencia](EXPERIMENTS.md#sesión-integral--q1-r4-detenida-por-la-guarda-de-memoria).
- **Recursos de r4 reconciliados:** postflight repetido por el mecanismo
  oficial con PSI estable al 0,00 %; StageLease libre con recibo. FastAPI
  conserva el `FAILED` y el terminal original. Sin carga ni generación.
- **Observación de memoria preparada:** r4 registró 114 páginas de reclaim
  directo a nivel del host, sin atribución al worker. La guarda detiene ante
  cualquier cambio en esos contadores globales, sin exigir PSI sostenido.
  [Observador independiente](../scripts/observe_dq56_memory.py) validado en
  CPU y en reposo: correlaciona host, zonas, cgroup, PID y progreso sin tocar
  DQ56 ni sus límites. **Siguiente paso, no iniciado:** en una futura prueba
  autorizada, tomar una línea base y registrar la carga y el postflight con
  el observador; no cambiar umbrales ni reemitir Q1 desde este diagnóstico.

### 2026-11-22 — Q1/DQ56: validación del protocolo de observación

- `TESTED` en CPU y en reposo: cinco pruebas (incluido el ciclo de vida del
  cgroup) y 12 muestras válidas. [Protocolo y comandos](DQ56_Q1_MEMORY_OBSERVATION.md);
  [coste y evidencia](EXPERIMENTS.md#sesión-integral--validación-pasiva-del-observador-q1).
  No se cambió el observador ni el supervisor. Cero cargas e inferencias.
- Q1 sigue `BLOCKED`: el reemisor administrativo no admite `STOPPED_MEMORY`
  ni vincula el postflight reconciliado de r4 al terminal original. El recibo
  de liberación existe, pero no convierte r4 en reemitible por ese CLI.
- **Siguiente paso, no autorizado:** resolver esa transición con pruebas CPU
  sin tocar DQ56 ni StageLease. Reservar para después una nueva operación,
  nuevo sello y aprobación explícita de un único lanzamiento. Para la memoria,
  registrar r4 como límite operativo sin atribución causal ni resultado de Q1.

### 2026-11-22 — Q1: reemisión tras `STOPPED_MEMORY` validada en CPU

- `IMPLEMENTED`, `TESTED` con sesiones ficticias. El [reemisor](../scripts/reissue_dq_q1.py)
  conserva terminal y postflight original; solo añade la referencia de la
  reconciliación al registro administrativo de la nueva operación. Sin cambios
  en DQ56, StageLease ni FastAPI. [Pruebas](EXPERIMENTS.md#sesión-integral--reemisión-tras-stop-de-memoria-validada-en-cpu).
- Operación real `BLOCKED` por autorización pendiente: sesión en `FAILED`
  (`DQ_E0`), sin pregunta ni `expected`. **Siguiente paso, no iniciado:** si se
  autoriza expresamente, ejecutar solo la reemisión administrativa de r4. No
  sellar ni inferir como parte de esa transición. Para la memoria, distinguir
  recuperación operativa de un resultado de generación.

### 2026-11-22 — Identidad del generador Q1 en r4

- [Auditoría estática](EXPERIMENTS.md#sesión-integral--identidad-del-modelo-en-r4):
  r4 inició la carga de DQ-Pilot oficial, no de Qwen3-VL-8B. DQ-Pilot genera
  las preguntas; Qwen3-VL-8B se reserva para el reranking posterior (D093).
  Sin cambios de pesos, ajustes, pruebas GPU ni cambios de sesión. Sigue
  pendiente autorizar solo la reemisión administrativa; no cambiar el modelo ni
  la guarda de memoria.

### 2026-11-22 — Q1 reemitida administrativamente tras r4

- **Aplicada una vez:** `0ff58a85-23ed-4e16-9d61-9ef02db19f92` en
  `DQ_SUPERVISED_PENDING` (`DQ_E0`), sin pregunta, StageLease libre y sin nueva
  autorización. [Evidencia](EXPERIMENTS.md#sesión-integral--reemisión-administrativa-real-de-q1).
- **Siguiente paso, no iniciado:** autorizar por separado la preparación y el
  sellado del paquete nuevo con DQ-Pilot oficial. La inferencia sigue bloqueada
  hasta otra autorización explícita y el preflight vivo de DQ56.

### 2026-11-22 — Nuevo paquete Q1 sellado

- `FROZEN`, `TESTED` en CPU: [identidad y vigencia del paquete](EXPERIMENTS.md#sesión-integral--nuevo-paquete-q1-sellado).
  FastAPI sigue pendiente sin pregunta, StageLease libre y sin permiso de GPU.
- **Siguiente paso, no iniciado:** decidir si autorizar un único lanzamiento
  ligado al plan dentro de su vigencia. Aplicar el preflight vivo y el
  [protocolo de observación](DQ56_Q1_MEMORY_OBSERVATION.md), sin retries ni
  cambios de política. Si caduca o falla el preflight, no ejecutar.

### 2026-11-22 — Q1 observada: `STOPPED_MEMORY`, sin pregunta

- Único lanzamiento observado: DQ-Pilot alcanzó 69/729 de carga. DQ56 detectó
  +69 páginas de reclaim directo global y +0 directas en el cgroup; no hay
  atribución al worker ni a otro proceso. FastAPI `FAILED (DQ_E0)`; StageLease
  libre con recibo de reconciliación oficial, sin relanzar.
  [Evidencia](EXPERIMENTS.md#sesión-integral--q1-observada-stop-de-memoria-durante-la-carga).
- **Diagnóstico retrospectivo:** los dos STOP los disparó reclaim directo
  global. La segunda traza confirma presión en Normal, pero no permite
  atribuirla al worker ni a otra carga. [Comparativa y comprobaciones propuestas](EXPERIMENTS.md#diagnóstico-comparativo-de-los-dos-stop-de-q1-en-gb10).
- **Siguiente paso, no iniciado:** revisión de telemetría con el responsable de
  GB10 y acuerdo de una ventana reservada de CPU, E/S y GPU. No reemitir ni
  preparar otra carga sin autorización; no cambiar la guarda. Conservar el
  STOP como resultado operativo, no como evaluación de preguntas.

### 2026-11-23 — Q1: diferencia GPU frente a F5.11 verificada

- Diagnóstico r2 `VALIDATED`: seccomp bloqueaba el IPC de UVM, no faltaba una
  petición Docker. El lanzador host ya incorpora el bootstrap aislado que
  pasó la sonda CUDA archivada; no requiere cambios en esta revisión.
- Distinción `FAILED` / `STOPPED_MEMORY` `TESTED` en CPU (74 pasadas, una
  omitida en las suites dirigidas). [Configuración y evidencia](EXPERIMENTS.md#q1--contraste-con-docker-f511-y-regresión-cpu).
- Q1 sigue `BLOCKED` operativamente tras el STOP por reclaim directo global.
  Siguiente paso: coordinar con el responsable de GB10 una ventana reservada
  de CPU, E/S y GPU y revisar telemetría. No reemitir, sellar ni ejecutar sin
  autorización nueva; sin cambios de DQ56, StageLease o memoria.

### 2026-11-23 — V4 H11 independiente: paquete `FROZEN`, ejecución `BLOCKED`

- Adaptador privado `IMPLEMENTED`, `TESTED` en CPU. Consume un Top-10 CT2L
  congelado y una pareja imagen/claim, con supervisor one-shot, mismo StageLease
  y guardas de memoria. [Evidencia y comando](FINAL_VISUAL_V4_H11_ONE_SHOT.md).
- Próximo paso: confirmar ventana exclusiva y solicitar la aprobación V4 H11
  ligada al sello. Q1 requiere reemisión y autorización separadas tras revisar
  los STOP con el responsable. No se inició ninguna de las dos.

## DQ-PILOT.58 — Paquete histórico H27 aislado, verificado en CPU

DQ57 confirmó que producción rechaza incorporar H27 archivado. DQ58 prepara
una validación histórica privada con una sola operación de 300 s, sin FastAPI
ni buzón de producción, reutilizando el lease, preflight y postflight de DQ56.
[Identidad y comprobaciones](EXPERIMENTS.md#dq-pilot58--validación-histórica-aislada-h27).
**Siguiente paso, no iniciado:** solicitar una autorización explícita para el
paquete antes de su caducidad, con raíz de lease común confirmada y preflight
vivo. Gate B sigue bloqueado; esto no es E0 de producción.

## DQ-PILOT.56 — Supervisor DQ17 en el host, verificado en CPU

DQ54 no encontró una imagen DQ17; DQ55 verificó que DQ18 se ejecutó en el
`venv` ARM64 del host. DQ56 reutiliza ese intérprete y el comando del worker
intacto, sin Docker nuevo. DQ53 persiste permiso e identidad antes de abrir el
gate de una unidad systemd de usuario; FastAPI conserva el buzón DQ52. Ollama
se comprueba en el loopback del host, sin convertir errores en ausencia de
modelos. [Evidencia CPU y restricciones](EXPERIMENTS.md#dq-pilot56--supervisión-dq17-en-el-host-cpu).
**Siguiente paso, no iniciado:** solicitar una autorización de una sola
operación solo cuando exista un ranking vivo aceptado y un panel aprobado;
fijar el hash del plan y repetir el preflight inmediatamente antes. Gate B
sigue bloqueado; no se prepara otro E0 Qwen.

## DQ-PILOT.53 — Worker visual oficial, verificación CPU — 2026-11-22

Processor y CLI nativos DQ17 verificados con los cuatro JPEG H27 A0/R0 y las
dimensiones congeladas. Supervisor visual/lease/postflight y buzón DQ52
verificados con dobles CPU. Compose estático incorpora un perfil de validación
sin GPU. [Evidencias, contratos y límites](DQ_PILOT53_SUPERVISED_WORKER_CPU.md).
**Siguiente paso recomendado, no iniciado:** cerrar el adaptador real del host
con evidencia Docker/cgroup y resolver el acceso verificable a la sonda Ollama
desde el runtime aislado; mantener bloqueados los nuevos lanzamientos. Gate B
sigue `BLOCKED` según DQ50.

## DQ-PILOT.52 — Bucle supervisado visual E0–E3 en CPU — 2026-11-22

Puente FastAPI y navegador verificados con fixtures: ranking vigente → panel →
terminal oficial en su formato nativo → revisión de pregunta EN → traducción
manual o terminal de traducción simulado → revisión ES → respuesta → nueva
operación Qwen. E3 conserva el ranking final sin cuarta pregunta. Overlay
Compose de buzón privado validado sin contenedores ni GPU. DQ51 sigue separado.
[Contratos, pruebas y condiciones](DQ_PILOT52_SUPERVISED_DIALOGUE.md).
**Siguiente paso recomendado, no iniciado:** comprobar el expediente CPU del
worker visual para un futuro ranking vivo (processor, lease y postflight,
sin admitir un lanzamiento). Gate B real continúa `BLOCKED` según DQ50.

## DQ-PILOT.51 — Reproducción histórica local H27 — 2026-11-22

Puente FastAPI/frontend verificado en CPU con un ranking CT2L real archivado
de 253 candidatos, Top-20 derivado, cuatro JPEG Mapillary y la pregunta EN
oficial de DQ18. Estado y eventos persistentes; nunca habilita workers ni E1.
El navegador verificó el Top-10 en el mapa 2D de respaldo, fotos, revisión y
recarga. No se encontró traducción Qwen para esta pregunta; el expediente de
la prueba usa acciones humanas de fixture, no una decisión del operador.
[Artefactos, integridad, uso y límites](DQ_PILOT51_HISTORICAL_REPLAY.md).
**Siguiente paso recomendado, no iniciado:** revisión perceptual y lingüística
humana local de H27. Gate B real continúa `BLOCKED`; se mantiene DQ50.

## DQ-PILOT.50 — Decisión de memoria para Qwen E0 — 2026-11-22

DQ38/DQ48 muestran reclaim de archivo con espera global transitoria y
recuperación tras STOP, sin evidencia de OOM ni de estabilidad si la carga
hubiera continuado. El control de 180 s no reprodujo el estado de poca
memoria libre ni el pulso. Gate B real sigue `BLOCKED`: se mantienen worker y
política B sin planificar otra carga. Solo reconsiderar ante evidencia de
una intervención concreta y medible sobre el pico. [Comparación, captura
pasiva y condiciones de reapertura](DQ_PILOT50_E0_MEMORY_DECISION.md).
No se ha preparado ni ejecutado otro E0.

## DQ-PILOT.49 — Comparación pasiva de PSI — 2026-11-22

Comparación terminada sin GPU. Ambos STOP coinciden con pulsos globales y
reclaim de archivo, sin PSI del cgroup del worker. El control pasivo de
120 s no mostró PSI ni reclaim, pero tuvo más memoria libre que las cargas
en el punto del STOP. No se identificó una causa corregible ni se demuestra
exclusividad de Qwen. [Trazas y evidencias](DQ_PILOT49_PASSIVE_MEMORY_COMPARISON.md).
Gate B real sigue `BLOCKED`. Siguiente paso recomendado, no iniciado:
observación pasiva dirigida a reclaim por zona y cgroup durante actividad normal.

## DQ-PILOT.48 — Qwen E0 detenido por PSI de host — 2026-11-22

Autorización exclusiva consumida una vez. Preflight vivo `PASS`; carga a
126/399 elementos y `STOPPED_MEMORY` por PSI reciente global some/full
1,018599/1,017411 %. Sin deltas de swap/OOM. Docker y ausencia de CUDA compute
verificados; liberación Torch no acreditada. FastAPI persistió el fallo sin
salida, ranking ni CT2L. [Resultado y evidencias](DQ_PILOT48_QWEN_E0_RESULT.md).
Gate B real `BLOCKED`: no se reintenta. Siguiente paso no iniciado: contrastar
pasivamente la presión de host observada en DQ38/DQ48 antes de pedir otra carga.

## DQ-PILOT.47 — Paquete Qwen E0 verificado en CPU — 2026-11-22

Paquete `dq-pilot47-e0-20261122T180926Z` `PREPARED / CPU_VERIFIED_ONLY`, en
sesión FastAPI aislada `waiting_authorization / QWEN_E0`. Manifiesto completo,
imagen y tokenizer históricos comprobados; mismo núcleo DQ38 y política B
intacta. Las pruebas aisladas verifican que STOP no habilita CT2L y que el
resultado correcto se incorpora una sola vez. No hay autorización aprobada,
reserva ni inferencia real. [Identidades, hashes y evidencias](DQ_PILOT47_QWEN_E0_PACKAGE.md).
Siguiente paso no iniciado: esperar aprobación explícita del paquete exacto
y ejecutar únicamente Qwen E0 si pasan las guardas en vivo. Gate B real sigue
bloqueado y CT2L requiere autorización independiente.

## DQ-PILOT.46 — Puente de resultados supervisados sin GPU — 2026-11-21

Gate A conserva las pruebas E0–E3. Gate B: puente E0 `IMPLEMENTED` y `TESTED`
en CPU con terminales nativos simulados. FastAPI valida identidad, hashes,
terminación y liberación; conserva interpretación, ranking 253, reserva 20 y
Top‑10 con SSE durable. La ruta real sigue `BLOCKED` por falta de E0 exitosa y
de autorización para preparar el paquete nuevo. No hay lanzamiento automático,
ni integración real E1–E3 ni avance a C–F.
Evidencia: 122 tests Python, 68 tests frontend y dos recorridos Firefox CPU.
[Contrato y especificación escrita de E0](DQ_PILOT46_SUPERVISED_RESULTS.md).
Siguiente paso no iniciado: solicitar aprobación para materializar y verificar
el paquete solo en CPU; su ejecución GPU requerirá otra aprobación.

## DQ-PILOT.45 — Integración interactiva sin GPU — 2026-11-21

Gate A `TESTED` con fixtures declaradas: progreso y rankings por SSE/API, revisión
bilingüe visible, nueva recuperación antes de la siguiente pregunta y cierre E3.
Reutilizados controlador, persistencia y mapa; el catálogo MVP sigue fail-closed.
Gate B `BLOCKED`: no hay E0 válida de DQ38 ni puente de terminal GPU verificado.
Gates C–F reales no iniciados. [Evidencias y arquitectura](DQ_PILOT45_INTERACTIVE_INTEGRATION.md).
Siguiente paso no iniciado: puente CPU de resultados supervisados y, solo tras
permiso nuevo, preparar una E0 hash-bound con B intacta. No se preparó intento 4.
Para la memoria: distinguir recorrido técnico simulado, inferencia histórica por
componente y sistema real aún no integrado; no aportar métricas científicas.

## DQ-PILOT.40 — Loader secuencial experimental — 2026-11-20

`IMPLEMENTED` y `TESTED` CPU solo en módulo aislado. El loader histórico ya usa
`meta`, safetensors mmap y transferencias por tensor BF16; no se demuestra una
copia completa duplicada. `HF_DEACTIVATE_ASYNC_LOAD=1` elimina la materialización
paralela sin tocar warmup ni colocación. 4/4 pruebas en la imagen ARM64 exacta,
sin cargar Qwen; el efecto sobre el pico GB10 no está medido. E0 `BLOCKED`.
[Informe y fuentes](DQ_PILOT40_QWEN_E0_LOAD_REVIEW.md). Siguiente decisión no
iniciada: aprobar o rechazar comparación CPU acotada antes de plantear CUDA.
Memoria, capítulo de experimentación: distinguir equivalencia CPU y pico no medido.

## DQ-PILOT.39 — Reconstrucción PSI en CPU — 2026-11-20

Diagnóstico `TESTED` CPU; inferencia E0 `BLOCKED`. Confirmado STOP por PSI
reciente y no por `avg10` en la muestra de parada. Hubo dos pulsos en vivo
separados por cinco intervalos sin incremento, y `avg10=0,44 %` en postflight
ya intervenido. La evidencia no justifica excepcionar el episodio: A/B intactas,
sin C operativa. Replay A/B y 8 tests CPU; [informe y hashes](DQ_PILOT39_QWEN_E0_PSI_REVIEW.md).
Siguiente decisión, no iniciada: aprobar o rechazar una única observación
focalizada CPU de recuperación bajo carga, sin preparar ni autorizar GPU.
Memoria, capítulo de experimentación: documentar la censura de los tres intentos
y la distinción entre PSI de host, cgroup y memoria CUDA no medida.

## Ejecución autorizada DQ-PILOT.38 — 2026-11-20

Intento 3 invocado una sola vez con los hashes/B aprobados. Preflight vivo PASS;
carga CUDA real detenida a 155/399 elementos por PSI reciente global:
some/full 0,574792/0,574752 % en 9,893 s, superior al gate 0,10 %. Coincidió con
scan/steal directo +67; swap/OOM sin delta, cgroup sin señales observadas.
B registró cero episodios porque PSI STOP se evalúa antes de habilitar vigilancia.
No se atribuye causalidad del host al worker ni se descarta presión CUDA por cgroup.

FAILED sin salida/inferencia E0. Contenedor 61,226 s; lanzador 71,503 s.
MemAvailable mínima 67,554 GiB, RSS máximo muestreado 8,553 GiB; no pico Torch.
Contenedor terminado/PID 0 y CUDA compute vacío/PID worker ausente verificados;
liberación interna Torch no disponible, release integral false y postflight
persistido. Sesión original intacta `waiting_authorization/QWEN_E0`; intentos 1/2
y paquete/código conservados. Autorización del intento 3 no reutilizable.

Evidencia: [DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md).
Siguiente paso único, **no iniciado**: decisión del usuario sobre el fallo PSI.
No cuarto intento, cambios de gate/swap, CT2L o DQ-Pilot iniciados/autorizados.
La entrada siguiente conserva exclusivamente el estado histórico de preparación.

## Preparación DQ-PILOT.38 — 2026-11-20

Intento manual 3 `qwen-e0-attempt-3-e22638ec-a5e1-42c2-8750-674e16f1f974`
preparado para la misma sesión original, intacta `waiting_authorization/QWEN_E0`.
B versionada vinculada explícitamente a request/plan/pending/código; A sigue por
defecto y fuentes DQ32/34/35/37 conservan hashes. Ambos FAILED, reservas y artefactos
anteriores intactos; autorizaciones antiguas rechazadas, no reutilizables.

122 tests CPU OK y worker real ARM64 en aislamiento CPU/offline validó paquete,
manifiesto y tokenizer (203 tokens, sin thinking), sin cargar modelo/GPU.
Preflight preparación/final PASS: 92,17–92,32 GiB disponibles, PSI y deltas
swap/reclaim/OOM cero; CUDA compute vacío/Ollama sin modelos. Swap libre 2,695 MiB
y limitaciones CUDA/cgroup permanecen. No aprobación/consumo/reserva GPU ni CT2L/DQ.

Paquete `/tmp/opencode/dq-pilot38-qwen-e0-20261120T180859Z/pending/`.
Evidencia, hashes, límites y comando:
[DQ_PILOT38_QWEN_E0_ATTEMPT3_AUTHORIZATION.md](DQ_PILOT38_QWEN_E0_ATTEMPT3_AUTHORIZATION.md).
Siguiente paso único, **no iniciado**: aprobación expresa de una carga/inferencia
Qwen E0 de este intento/paquete con B, y preflight vivo antes de ejecutar.
No modificación de frontend/Compose/swap ni activación de B en otros workers.

## Implementación CPU DQ-PILOT.37 — 2026-11-20

Política `dq-pilot37-qwen-e0-memory-policy-b-v1` implementada como opción
explícita del lanzador E0; A original conserva hashes y sigue por defecto.
Selección B vinculada al plan/versión/hash, no una relajación mediante CLI;
preflight estricto, gates/timeout y single-use conservados. Postflight B separa
política/terminación/CUDA/Torch, conserva episodios y no rechaza solo por
reclaim histórico permitido. Fallos y falta de evidencia siguen FAILED.

95 tests CPU OK; reproducción real A STOP/B WATCH en muestra +67. Ciclo integrado
solo con fixtures/mocks, sin modelos/GPU. Ambos FAILED/artefactos y sesión durable
intactos; no intento 3, paquete, autorización o cambios frontend/CT2L/DQ-Pilot.

Evidencia: [DQ_PILOT37_POLICY_B_CPU_IMPLEMENTATION.md](DQ_PILOT37_POLICY_B_CPU_IMPLEMENTATION.md).
Siguiente paso único, no iniciado: revisión del usuario. Recuperación para intento
3 y autorización GPU necesitarán petición separada; no activación automática B.

## Diagnóstico y propuesta DQ-PILOT.36 — 2026-11-20

Reclaim focalizado: un intervalo observado +67 scan/steal directo, acompañado
por allocstall_normal +1, kswapd/cache recuperada y MemFree 0,946→1,657 GiB.
MemAvailable ≥68,113 GiB; swap/OOM cero y PSI breve. No se identifica al causante
ni se demuestra aislamiento futuro: el gate censuró la carga a 142/399 elementos.

Propuesta B separada del runtime: primer reclaim global sin corroboración →
vigilancia; segundo incremento dentro de 10 s → STOP; conservar preflight,
memoria/swap/OOM/timeout y añadir cgroup/PSI reciente. Sin umbral de páginas
inventado ni seguridad GPU demostrada. 73 tests CPU OK, gate vivo/hash intacto,
sesión y ambos FAILED preservados; GPU/tercer intento/autorización no iniciados.

Evidencia: [DQ_PILOT36_RECLAIM_DIAGNOSIS_AND_POLICY_PROPOSAL.md](DQ_PILOT36_RECLAIM_DIAGNOSIS_AND_POLICY_PROPOSAL.md).
Siguiente paso único: aprobación o rechazo explícito de B para implementación
mínima y tests. Solo después, preparación separada y autorización GPU nuevas.
No otra auditoría general ni cambio automático de política/swap.

## Ejecución autorizada DQ-PILOT.35 — 2026-11-20

El segundo intento se ejecutó una sola vez con el paquete/hashes autorizados.
Preflight vivo PASS; CUDA y carga real iniciadas, detenidas por reclaim directo
global: `pgscan_direct=+67`, `pgsteal_direct=+67`, sin incremento de swap ni OOM.
Último progreso del cargador 142/399 (36 %); no salida E0 ni inferencia completada.
Terminal `FAILED`, autorización no reutilizable y ningún retry/CT2L/DQ-Pilot.

Contenedor 58,678 s; lanzador 68,802 s. Memoria disponible mínima 68,113 GiB;
RSS muestreado máximo 8,002 GiB, no pico CUDA. Contenedor terminado/PID 0 y CUDA
compute vacío verificados; release global falso por divergencia, postflight
persistido. Sesión durable intacta `waiting_authorization/QWEN_E0`; su flag
histórico `gpu_used=false` no sustituye la evidencia real CUDA del intento.

Evidencia, hashes y limitaciones:
[DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md](DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md).
Siguiente paso, no iniciado: diagnóstico pasivo focalizado del reclaim y decisión
del usuario antes de preparar cualquier tercer intento. Límites/código intactos.
La entrada siguiente conserva exclusivamente el estado histórico de preparación.

## Actualización DQ-PILOT.35 — 2026-11-20

Recuperación manual implementada para la misma sesión, con identidad nueva
`qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01`, registro de preparación
sin consumo y reserva futura por intento. El `FAILED`/paquete/contenedor detenido
anteriores permanecen intactos. Se reutiliza sin cambios la inferencia DQ32 y
monitor/gates/postflight DQ34; ninguna relajación ni retry automático.

61 tests CPU `OK`; worker real de la imagen fijada validó paquete/manifiesto y
tokenizer CPU (203 tokens, sin thinking), sin cargar modelo ni reservar GPU.
Preflights de preparación/final pasados: aproximadamente 92,2 GiB disponibles,
deltas swap/reclaim/OOM/PSI cero, CUDA compute vacío/Ollama sin modelos. Swap libre
2,69 MiB; no se modificó. Estado durable intacto `waiting_authorization/QWEN_E0`.

Paquete: `/tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/pending/`.
Evidencia y hashes:
[DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md](DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md).
Siguiente gate único, no iniciado: aprobación explícita de una carga/inferencia
Qwen E0 para esta identidad/paquete, seguida de preflight vivo y parada segura.
No se ejecutó GPU, CT2L o DQ-Pilot ni se creó aprobación GPU.

## Actualización DQ-PILOT.34 — 2026-11-20

Implementada la instrumentación de muestras/deltas/cgroups y postflight persistido
aun con fallo, sin modificar recursos ni umbrales; 40 tests CPU `OK`. Swap activo:
archivo `/swap.img` de 16 GiB, swappiness 60, sin zram/zswap; ocupación concentrada
en `user.slice` (13,22 GiB) y `system.slice` (2,78 GiB). Muestreo nuevo de 10 s:
92,285–92,336 GiB disponibles, deltas swap/reclaim/OOM/PSI cero y gates actuales
pasados, pero solo 2,69 MiB libres en swap. No se atribuye causalidad histórica.

Sesión e intento cerrado intactos; cero GPU y nuevas autorizaciones. El código
instrumentado cambia el binding del plan viejo, conservado sin modificaciones.
No se añade gate de swap libre ni de ocupación cgroup. Evidencia:
[DQ_PILOT34_MEMORY_INSTRUMENTATION_AND_SWAP.md](DQ_PILOT34_MEMORY_INSTRUMENTATION_AND_SWAP.md)
y `/tmp/opencode/dq-pilot34-instrumentation-20261120T163131Z/`.

Siguiente paso, no iniciado: autorizar preparación de recuperación con identidad
de intento nueva en la misma sesión y reserva anterior conservada; después
regenerar paquete y pedir autorización Qwen E0 con límites actuales/preflight vivo.
No se recomienda modificar swap como prerrequisito con los datos presentes.

## Actualización DQ-PILOT.33 — 2026-11-20

El intento Qwen E0 autorizado de DQ-PILOT.32 quedó `FAILED` antes de cargar el
modelo: primera muestra con `pswpin` global +1 página (4 KiB). No hubo Qwen E0,
CT2L ni DQ-Pilot para la sesión. Observación pasiva nueva de 60 s: deltas de swap,
reclaim, OOM y totales PSI cero; memoria disponible 92,28–92,36 GiB, pero swap
casi lleno (2,68 MiB libres). No se atribuye la página al worker.

Contenedor detenido/PID 0 y CUDA de cómputo vacío comprobados por separado;
el release original sigue `verified=false`. Sesión intacta/recuperable, intento
cerrado y aprobación antigua no reutilizable (reserva y caducidad). Pasaron
15 tests CPU y la reproducción del gate con telemetría real, sin GPU.

Evidencia: [DQ_PILOT33_SWAP_GATE_DIAGNOSIS.md](DQ_PILOT33_SWAP_GATE_DIAGNOSIS.md)
y `/tmp/opencode/dq-pilot33-swap-diagnosis-20261120T162522Z/`.
Se conserva la política: no hay relajación ni nueva autorización. Siguiente gate,
no iniciado: decisión del usuario sobre instrumentación adicional sin cambiar
umbrales; cualquier recuperación GPU necesitará procedimiento y aprobación nuevos.
Las notas DQ-PILOT.32 posteriores conservan el estado histórico de preparación,
no el estado actual del intento.

## Actualización DQ-PILOT.28 — 2026-11-20

El mapa vacío del navegador se vinculó a un bundle frontend antiguo observado en
logs. El build vivo añade identidad/no-store y pasó una auditoría Chromium con
cartografía, capas, consola y red. Se preparó traducción experimental por pregunta
y generador de autorización Qwen E0 desde sesión persistida. Siguiente paso: el
usuario prepara su descripción real en navegador y comunica solo el `session_id`;
después se presenta autorización Qwen E0 específica.

## Actualización DQ-PILOT.27 — 2026-11-20

Se prepararon dos UIs locales separadas para completar las revisiones bilingües y
un endpoint/frontend de preparación durable `WAITING_AUTHORIZATION` sin GPU. La
sesión se recupera tras recarga y no contiene rankings. Siguiente paso único:
completar ambas revisiones, validar/adjudicar y decidir promoción. Solo después se
prepara autorización Qwen E0 para una descripción real del usuario.

## Revisión humana de traducción DQ-PILOT.26 — 2026-11-20

Se registró una valoración holística positiva del usuario sobre 12/12 traducciones,
hash-bound y sin alterar outputs. No cumple por sí sola la rúbrica por caso ni la
independencia exigida. Siguiente paso: completar el suplemento dimensional y una
segunda revisión bilingüe independiente; después adjudicar y decidir promoción.
No iniciar inferencia DialogueVPR real antes de esa decisión.

## Actualización DQ-PILOT.26 — 2026-11-20

Cartografía original restaurada mediante mounts read-only; HTTP Range 206,
253 celdas, edificios/calles/agua/landuse y 3D verificados en Chromium. Frontend,
mapa, historial y panel quedan navegables de forma independiente a la inferencia.
Los recursos CT2L/Qwen/DQ/Mapillary fueron localizados pero no cargados. Traducción
sigue pendiente de dos revisores. Véase
[DQ_PILOT26_CARTOGRAPHY_AND_INTERACTIVE_FRONTEND.md](DQ_PILOT26_CARTOGRAPHY_AND_INTERACTIVE_FRONTEND.md).

## Resultado del gate Qwen EN-ES DQ-PILOT.25 — 2026-11-20

La campaña autorizada completó una carga y 12/12 traducciones reales en GB10 con
cero retry/fallback/red. Estado: `COMPLETED_PENDING_BILINGUAL_REVIEW`; no equivale
a `TRANSLATION_VALIDATED`. El siguiente paso único es obtener dos revisiones
bilingües independientes y adjudicar desacuerdos. No autorizar Qwen E0, CT2L o
DQ-Pilot antes de esa decisión.

## Addendum GB10 obligatorio DQ-PILOT.25 — 2026-11-20

Se auditó evidencia real previa en NVIDIA GB10 para Qwen3-8B, CT2L/253 y
DQ-Pilot. Se congeló un orquestador secuencial por procesos y la primera
interacción E0→DQ→respuesta→E1, todavía bloqueada. El único siguiente gate es la
validación Qwen EN-ES de 12 casos, pendiente de autorización GPU explícita. Los
bundles CT2L Madrid no se localizaron en el worktree auditado. Véase
[DQ_PILOT25_GB10_REAL_EXECUTION_ORCHESTRATION.md](DQ_PILOT25_GB10_REAL_EXECUTION_ORCHESTRATION.md).

## Actualización DQ-PILOT.25 — 2026-11-20

`IMPLEMENTED` y `TESTED`: `compose.mvp.yaml` construye el backend/frontend
actuales y arranca Nginx, FastAPI, MapLibre, API/SSE y persistencia DialogueVPR
con un solo comando. El modo base no reserva GPU, no monta pesos ni carga modelos;
la política DQ-Pilot queda visible y bloqueada por traducción, quality gate y
autorizaciones. Chromium sobre el Compose principal pasó.

`BLOCKED`: los directorios cartográficos locales montados están vacíos, por lo que
PMTiles/celdas no están disponibles; el runtime residente congelado admite dos
requests, no tres; Qwen EN-ES no está validado y no existen autorizaciones para la
primera trayectoria real. `REAL_DIALOGUEVPR_WORKING` no se declara. H33 y H38-H61
no se abrieron.

Evidencia: [DQ_PILOT25_MAIN_COMPOSE_AND_REAL_INFERENCE_PREPARATION.md](DQ_PILOT25_MAIN_COMPOSE_AND_REAL_INFERENCE_PREPARATION.md),
`tests/test_dq_pilot25_main_compose.py`,
`tests/test_dq_pilot25_external_spool.py` y
`frontend/scripts/browser-mvp-blocked-check.mjs`.

Siguiente paso único, no iniciado: aprobar o rechazar la solicitud pendiente de
12 traducciones Qwen EN-ES. No ejecutar CT2L/DQ-Pilot ni seleccionar una respuesta
humana antes de cerrar esa revisión bilingüe.

## Actualización DQ-PILOT.24 — 2026-11-20

`IMPLEMENTED` y `TESTED` con fixtures CPU: el frontend MapLibre principal acepta
sesiones DQ-Pilot iterativas, actualiza Top-10 E0-E3, captura respuestas y ofrece
stop con recuperación final. FastAPI aporta sesiones durables, idempotencia,
binding de pregunta, SSE y revisiones separadas. Chromium completó el flujo de
tres preguntas sin cuarta pregunta (`DQ_PILOT24_BROWSER_PASS`).

`BLOCKED` para inferencia real: Qwen3-8B y Marian no están validados como traductor
EN-ES; falta ejecutar revisión perceptual C-D-E sobre cuatro fotografías exactas;
no existe autorización de tres generaciones DQ-Pilot ni autorizaciones E0/E1. La
política real se anuncia no disponible. H33 y H38-H61 no se abrieron.

Evidencia: [DQ_PILOT24_FRONTEND_TRANSLATION_QUALITY_INTEGRATION.md](DQ_PILOT24_FRONTEND_TRANSLATION_QUALITY_INTEGRATION.md),
`tests/test_dq_pilot24_session_api.py`,
`frontend/scripts/browser-dq-pilot24-check.mjs` y los tres contratos
`config/dq_pilot24_*`.

Siguiente paso único, no iniciado: solicitar autorización para generar una salida
Qwen EN-ES por cada uno de los 12 casos congelados, medir memoria/latencia y
realizar revisión bilingüe. No ejecutar CT2L E1 ni piloto humano antes de cerrar
ese gate.

## Propósito y uso

Este documento es la referencia operativa permanente para terminar el TFG de
geolocalización a partir de descripciones y diálogo. Complementa, pero no
sustituye, el alcance de [PROJECT.md](PROJECT.md), las decisiones de
[DECISIONS.md](DECISIONS.md), el registro de [EXPERIMENTS.md](EXPERIMENTS.md) ni
las instrucciones de [AGENTS.md](../AGENTS.md).

Antes de iniciar trabajo sustancial se debe consultar esta hoja de ruta para
identificar estado, dependencias, restricciones y siguiente tarea. Después de
cada tarea sustancial se debe aplicar el [protocolo de actualización](#protocolo-obligatorio-de-actualización),
sin borrar entradas históricas ni promover propuestas a decisiones aceptadas.

Fecha de auditoría inicial: **2026-11-05**.

## Leyenda de estados

Los estados describen dimensiones diferentes y pueden coexistir.

| Estado | Significado exigido |
|---|---|
| `IMPLEMENTED` | Existe código propio utilizable para el alcance indicado. |
| `TESTED` | Hay pruebas ejecutadas o un smoke registrado; la mera existencia de tests no basta. |
| `EVALUATED` | Se aplicó un protocolo y se obtuvieron métricas sobre datos identificados. Debe indicarse si es development, exploratorio o independiente. |
| `VALIDATED` | Superó el protocolo de validación aplicable. Debe distinguirse validación técnica de científica. |
| `FROZEN` | Configuración, protocolo o artefacto tiene identidad reproducible e inmutable. |
| `BLOCKED` | Falta una dependencia, dato, decisión o autorización identificada. |
| `NOT_STARTED` | No existe todavía implementación o ejecución para ese alcance. |

Prioridades:

- **OBLIGATORIA:** necesaria para poder cerrar y defender el TFG.
- **RECOMENDADA:** aumenta la calidad o solidez, pero admite exclusión justificada.
- **OPCIONAL:** solo se realiza si no compromete evaluación, memoria y entrega.

Un checkbox `[x]` solo indica que el criterio de aceptación de esa tarea concreta
se verificó. No implica que toda la fase esté terminada.

## A. Resumen ejecutivo

El proyecto estudia la recuperación de ubicaciones de Madrid desde descripciones
libres del entorno. OpenStreetMap aporta el catálogo geográfico, sus geometrías y
representaciones raster. CrossText2Loc (CT2L), con pesos preentrenados congelados,
ordena candidatos mediante similitud texto-imagen. Qwen3-8B permite estudiar
reformulaciones `en_cartographic`; una política propia inspirada en DialogueVPR
formula hasta tres preguntas y acumula respuestas humanas. Qwen3-VL se ha probado
como verificador visual experimental, pero no ha demostrado todavía una mejora
geográfica generalizable.

El objetivo final es comparar de forma controlada CT2L, reformulación textual,
diálogo y evidencia visual, y determinar su aportación sobre un conjunto
independiente evaluable. La evaluación con una cámara Mapillary es exploratoria:
no sustituye al ground truth (GT) humano F5.4.

### Estado por componente

| Componente | Estado real | Evidencia principal | Implicación |
|---|---|---|---|
| CT2L | `IMPLEMENTED`, `TESTED`, `VALIDATED` técnicamente, `FROZEN`; `BLOCKED` para validación final Madrid | [CROSSTEXT2LOC.md](CROSSTEXT2LOC.md), [PHASE4_CLOSURE.md](PHASE4_CLOSURE.md), `results/reproductions/crosstext2loc-newyork-osm-gb10-v1/result.json` | Nueva York se reprodujo; Madrid tiene retrieval exhaustivo, no precisión oficial. |
| LLM textual | `IMPLEMENTED`, `TESTED`, `EVALUATED` en development, modelo `FROZEN`; estrategia final `BLOCKED` | [QWEN.md](QWEN.md), [PHASE5_TEXT_TRANSFORMATION.md](PHASE5_TEXT_TRANSFORMATION.md), `src/tfg_phase0/f5_text_transform.py` | `en_cartographic` existe, pero su beneficio no está validado como default. |
| DialogueVPR propio | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, parcialmente `FROZEN` | [INTERACTIVE_DIALOGUE_MVP.md](INTERACTIVE_DIALOGUE_MVP.md), `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/`, evaluación Mapillary | No reproduce DQ-pilot; falta evaluación independiente y comparación cartográfica. |
| VLM | `IMPLEMENTED`, `TESTED`, `EVALUATED` en development, política Atlas v3 `FROZEN`; `BLOCKED` para generalización | [PHASE_VLM_VISUAL_RERANKING_PLAN.md](PHASE_VLM_VISUAL_RERANKING_PLAN.md), [EXPERIMENTS.md](EXPERIMENTS.md), `results/generated/mapillary/` | Viabilidad técnica demostrada; mejora geográfica general no demostrada. |
| Galería 50 m | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, artefacto `FROZEN` | `config/madrid_f4_visual_gallery_50m.json`, bundle F4 | 253 candidatos; configuración principal actual. |
| Galería 25 m | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, artefacto `FROZEN` | `config/madrid_f4_visual_gallery_25m.json`, bundle F4 | 1.115 candidatos; elección final frente a 50 m pendiente. |
| Evaluación | Software `IMPLEMENTED`, `TESTED`, `VALIDATED` técnicamente; evaluación final Madrid `BLOCKED` | [PHASE5_GEOGRAPHIC_EVALUATION.md](PHASE5_GEOGRAPHIC_EVALUATION.md), `src/tfg_phase0/f5_ground_truth_evaluation.py` | F5.4 tiene cero observaciones validadas; I01–I20 tiene cero casos elegibles. |
| Memoria LaTeX | Infraestructura `IMPLEMENTED`; compilación histórica; estado actual `BLOCKED` | `latex-memory/main.tex`, `latex-memory/VALIDACION.md` | Capítulos 3, 6 y 7 y anexos están vacíos; referencias/citas pendientes. |
| Reproducibilidad | `IMPLEMENTED`, `TESTED`, parcialmente `VALIDATED` y `FROZEN` en GB10; portabilidad `BLOCKED` | manifests, hashes, [EXPERIMENTS.md](EXPERIMENTS.md), `results/README.md` | Artefactos pesados son locales; falta reproducción limpia/segunda máquina. |
| Entrega y defensa | `NOT_STARTED` / `BLOCKED` | `latex-memory/recursos/FUENTES.md` | Faltan verificación administrativa, memoria final, depósito y presentación. |

## B. Principios metodológicos obligatorios

1. El GT nunca entra en inferencia, generación de consultas, preguntas,
   preselección, retrieval ni reranking.
2. Los rankings no se usan para seleccionar, localizar o fabricar GT.
3. Desarrollo, validación y test se mantienen separados por ubicación y
   procedencia; un conjunto reutilizado para diseñar reglas deja de ser test.
4. No se abren conjuntos sellados sin autorización expresa y protocolo one-shot.
5. Configuración, prompt, modelos, datos, métricas y política se congelan antes de
   evaluar.
6. En cada ablación permanecen constantes los componentes que no son objeto de
   estudio.
7. No se fabrican respuestas humanas ni se usa un LLM como observador sintético
   salvo experimento explícito y separado.
8. No se fabrican claims visuales; toda evidencia VLM conserva imagen, hash,
   procedencia, autorización y alcance.
9. La posición de una cámara no se presenta como posición del observador.
10. Una prueba exploratoria o una consulta no constituyen validación general.
11. No se modifican checkpoints, rankings, datasets o políticas congelados.
12. No se ajustan prompts, parámetros o umbrales con resultados del test.
13. Toda ejecución conserva hashes, commits, revisiones, parámetros y
    procedencia.
14. Se documentan resultados positivos, negativos, abstenciones, fallos y
    regresiones.
15. Se separan implementación, comprobación técnica, experimentación y
    conclusiones científicas.
16. Las métricas oficiales de Nueva York, basadas en 100 vecinos elegidos con GT,
    no se atribuyen a búsqueda exhaustiva en Madrid.
17. La ausencia de un objeto en OSM o en una fotografía parcial no demuestra su
    inexistencia ni contradice automáticamente una respuesta humana.

## Dependencias y orden de cierre

```mermaid
flowchart TD
    P1[CT2L y baselines congelados] --> P2[LLM en_cartographic]
    P1 --> P3[DialogueVPR literal]
    P2 --> P3C[DialogueVPR en_cartographic]
    P2 --> P4[VLM con baseline comparable]
    P3C --> P5[Matriz de ablaciones A0-A5]
    P4 --> P5
    P1 --> P6[25 m frente a 50 m]
    P5 --> P7[Evaluación independiente]
    P6 --> P7
    P7 --> P8[Métricas y conclusiones]
    P1 --> P9[Reproducibilidad]
    P2 --> P9
    P3 --> P9
    P4 --> P9
    P8 --> P10[Memoria LaTeX]
    P9 --> P10
    P10 --> P11[Entrega y defensa]
```

Reglas de dependencia:

- No se ejecuta evaluación antes de congelar protocolo y rankings.
- No se integra VLM sin baseline comparable sin VLM.
- No se usa test para seleccionar hiperparámetros.
- CT2L, preparación de memoria y saneamiento reproducible pueden avanzar en
  paralelo si no abren GT ni cambian protocolos congelados.
- Evaluación independiente, memoria y reproducibilidad son **OBLIGATORIAS**.
- La sensibilidad 25 m es **RECOMENDADA** porque la galería compatible sí existe;
  puede reducirse por recursos con justificación previa.
- GOTPR, TOLoc, HNSW, Milvus y nuevas fuentes visuales son **OPCIONALES**.

## C. Fase 1 — CT2L y baselines

**Objetivo:** conservar un baseline exhaustivo, íntegro y reproducible antes de
añadir LLM, diálogo o VLM.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P1-01 | [x] Congelar checkpoint, CLIP y entorno CT2L | `FROZEN`, `VALIDATED` técnica / OBLIGATORIA | Ninguna | Hashes, commits y contexto 300 verificados | [CROSSTEXT2LOC.md](CROSSTEXT2LOC.md), `config/ct2l_isolated_runtime_cvgtext.json` | 2026-11-05. Revalidar antes de cada campaña autorizada. |
| P1-02 | [x] Materializar embeddings 25 m y 50 m | `IMPLEMENTED`, `TESTED`, `FROZEN` / OBLIGATORIA | P1-01 | 1.115 y 253 embeddings asociados a candidatos únicos | [EXPERIMENTS.md](EXPERIMENTS.md), `config/madrid_f46_retriever.json` | 2026-11-05. No regenerar salvo experimento versionado. |
| P1-03 | [x] Validar recuperación exhaustiva y similitud coseno | `IMPLEMENTED`, `TESTED`, `VALIDATED` técnica / OBLIGATORIA | P1-01, P1-02 | Universo completo, ranks, desempate y repetibilidad | [PHASE4_CLOSURE.md](PHASE4_CLOSURE.md), `src/tfg_phase0/crosstext2loc_runtime.py` | 2026-11-05. Mantener baseline en toda ablación. |
| P1-04 | [x] Congelar baseline original Madrid de la sesión piloto | `EVALUATED` exploratoria, `FROZEN` / RECOMENDADA | P1-03 | Ranking R0 de 253 candidatos y hash persistido | `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/checkpoints/` | 2026-11-05. Reutilizar, no recalcular. |
| P1-05 | [ ] Evaluar A0 sobre conjunto independiente | `BLOCKED` / OBLIGATORIA | P7-02, P7-03 | Rankings sin GT y métricas one-shot sobre consultas elegibles | Pendiente | Siguiente tras congelar dataset independiente. |
| P1-06 | [ ] Cerrar D007, D013 y D016 o documentar límite definitivo | `BLOCKED` / RECOMENDADA | Autores/licencias | Perfil OSM/checkpoint/licencia descritos sin sobreafirmación | [DECISIONS.md](DECISIONS.md), [LICENSES_AND_PERMISSIONS.md](LICENSES_AND_PERMISSIONS.md) | Solicitar decisión/autorización externa cuando proceda. |

## D. Fase 2 — LLM y `en_cartographic`

**Objetivo:** medir la aportación de la reformulación cartográfica inglesa, sin
presuponer mejora y separando el reformulador del LLM opcional de preguntas.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P2-01 | [x] Auditar implementación real de `en_cartographic` | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | Ninguna | Modelo, prompt, parámetros, topónimos y límites identificados | `src/tfg_phase0/f5_text_transform.py`, `results/generated/dialogue-v3-en-cartographic-preparation-v1/implementation-audit.json` | 2026-11-05. Auditoría cerrada. |
| P2-02 | [x] Congelar protocolo E0–E3 y negaciones de visibilidad | `FROZEN`, no ejecutado / OBLIGATORIA | P2-01, P3-02 | Prompt, inputs, parámetros, hashes y política fail-closed | `results/generated/dialogue-v3-en-cartographic-preparation-v1/` | 2026-11-05. `DIALOGUE_V3_EN_CARTOGRAPHIC_PREPARATION_PASS`. |
| P2-03 | [x] Implementar materializador y validador semántico específico | `IMPLEMENTED`, `TESTED` CPU / OBLIGATORIA | P2-02 | Tests CPU de entidad, polaridad, alcance, fuga y rondas | `src/tfg_phase0/dialogue_en_cartographic.py`, cuatro CLIs, 54 tests; `results/generated/dialogue-v3-en-cartographic-implementation-v1/` | 2026-11-05. No se ejecutaron modelos. |
| P2-04 | [ ] Generar E0–E3 una vez por ronda | `BLOCKED` por proceso GPU ajeno / OBLIGATORIA | P2-03, E0 aprobada y GPU libre | Una salida por E0–E3, cero retries, lineage y modelo/hash registrados | E0 aprobada en `dialogue-v3-en-cartographic-e0-human-review-v1.json`; preflight continuation bloqueado por PID 2433323; E1–E3 no generadas | **Esperar fin del proceso ajeno, repetir preflight y crear entonces autorización continuation-v2; no reintentar automáticamente.** |
| P2-05 | [ ] Revisar semántica, alucinaciones y pérdida de información | `NOT_STARTED` / OBLIGATORIA | P2-04 | Revisión ciega a rankings/GT; las cuatro salidas aceptadas o experimento detenido | Bundle E0–E3 revisado | No corregir salidas mirando resultados. |
| P2-06 | [ ] Auditar tokens CLIP y truncamiento | `NOT_STARTED` / OBLIGATORIA | P2-05 | `truncate=False` pasa y coincide con `truncate=True` en E0–E3 | `tokenizer-validation-plan.json` y futuro informe | Si trunca, solicitar política compacta nueva. |
| P2-07 | [ ] Ejecutar CT2L exhaustivo para E0–E3 | `BLOCKED` / OBLIGATORIA | P2-06, autorización CT2L | 4 rankings de 253 candidatos, misma identidad CT2L | Salida prevista `results/generated/dialogue-v3-en-cartographic-retrieval-v1/` | Una carga, cuatro retrievals, cero retries. |
| P2-08 | [ ] Evaluar A0 frente a A1 y congelar resultados | `NOT_STARTED` / OBLIGATORIA | P2-07 | Métricas, latencia, tokens, fallos y comparación B0 pareada | Salida prevista `results/generated/dialogue-v3-en-cartographic-evaluation-v1/` | Abrir referencia solo tras congelar rankings. |

El LLM usado por la política de preguntas es conceptualmente distinto. En el run
phased literal las preguntas fueron deterministas; no se debe describir A2 como
“sin LLM” sin comprobar la configuración concreta.

## E. Fase 3 — DialogueVPR

**Objetivo:** evaluar el efecto de aclaraciones humanas y separar el contenido de
las respuestas de la estrategia de construcción de consultas.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P3-01 | [x] Verificar política de preguntas y claims | `IMPLEMENTED`, `TESTED`, parcialmente `FROZEN` / OBLIGATORIA | P1-03 | Máximo 3 preguntas, ausencia OSM no contradictoria, claims enlazados | `config/interactive_dialogue_multiturn.json`, tests multiturno | 2026-11-05. Política literal preservada. |
| P3-02 | [x] Ejecutar sesión literal R0–R3 | `VALIDATED` funcional, `FROZEN` / OBLIGATORIA | P1-03 | 3 respuestas humanas, 4 rankings exhaustivos, terminal `completed` | `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/` | 2026-11-05. No reabrir ni modificar. |
| P3-03 | [x] Evaluar piloto literal con referencia Mapillary | `EVALUATED` exploratoria, `FROZEN` / RECOMENDADA | P3-02 | Métricas por ronda y limitaciones explícitas | `results/generated/dialogue-v3-mapillary-evaluation-v1/` | 2026-11-05. `DIALOGUE_V3_MAPILLARY_EXPLORATORY_EVALUATION_PASS`. |
| P3-04 | [ ] Ejecutar DialogueVPR `en_cartographic` E0–E3 | `BLOCKED` / OBLIGATORIA | P2-03 a P2-07 | Mismas preguntas/respuestas; E-rankings no realimentan preguntas | Protocolo `dialogue-v3-en-cartographic-preparation-v1` | Tras completar P2. |
| P3-05 | [ ] Comparar literal frente a cartográfico por turno | `NOT_STARTED` / OBLIGATORIA | P3-04 | E0/R0…E3/R3 con error, Top-K, rank, solapamiento y latencia | Evaluación futura | No seleccionar prompt con esta consulta. |
| P3-06 | [ ] Evaluar diálogo en conjunto independiente | `BLOCKED` / OBLIGATORIA | P7-02, P5 freeze | Comparación pareada consulta única / 1 pregunta / 3 preguntas | Pendiente | Requiere respuestas humanas prospectivas o protocolo independiente. |

### Piloto existente que debe conservarse

Resultado: `DIALOGUE_V3_MAPILLARY_EXPLORATORY_EVALUATION_PASS`.

| Ronda | Error Top-1 | Rank de celda Mapillary |
|---|---:|---:|
| R0 | 468,699384 m | 72 |
| R1 | 312,680536 m | 172 |
| R2 | 213,150783 m | 166 |
| R3 | 213,150783 m | 167 |

Reducción R0→R3: **255,548601 m**. Es una sola consulta, la referencia es una
cámara Mapillary y no GT humano F5.4. El error Top-1 mejora, pero la recuperación
exacta de la celda no mejora y queda fuera del Top-10. No demuestra mejora general.

## F. Fase 4 — Integración VLM

**Objetivo:** determinar si evidencia visual autorizada aporta información útil y,
solo bajo un contrato posterior, si mejora la recuperación geográfica.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P4-01 | [x] Auditar Qwen3-VL-8B, workers y políticas | `IMPLEMENTED`, `TESTED`, `EVALUATED` development / OBLIGATORIA | Ninguna | Modelo, revisión, Docker, claims, permisos y gates identificados | `src/tfg_phase0/dialogue_visual_evidence.py`, [EXPERIMENTS.md](EXPERIMENTS.md) | 2026-11-05. Auditoría incorporada al plan VLM. |
| P4-02 | [x] Congelar Atlas v3 como política development | `FROZEN`, no validada externamente / RECOMENDADA | H26–H37 development | Política y fallback reproducibles, sin abrir H38–H61 | [DECISIONS.md](DECISIONS.md), `results/generated/mapillary/` | No recalibrar con I01–I20. |
| P4-03 | [ ] Completar quality gate real independiente | `BLOCKED` / RECOMENDADA | Imágenes autorizadas y GPU | Cobertura/calidad con protocolo ciego, sin claims ni reranking | `results/generated/visual-quality-gate-v1/` contiene solo fixture | Requiere autorización específica. |
| P4-04 | [ ] Diseñar ablación A1 vs A4 | `NOT_STARTED` / OBLIGATORIA si se incluye VLM | P2-08, P5-01 | Misma consulta/ranking base; política visual congelada | Pendiente | No usar GT o rankings para elegir imágenes. |
| P4-05 | [ ] Diseñar ablación A3 vs A5 | `NOT_STARTED` / OBLIGATORIA si se incluye sistema completo | P3-05, P5-01 | Evidencia humana y visual separadas; alcance versionado | `vlm-integration-plan.json` | Contrato actual no permite mejora de ranking. |
| P4-06 | [ ] Ejecutar VLM controlado y medir coste/fallos | `BLOCKED` / RECOMENDADA | P4-03 a P4-05, autorizaciones | Cero fuga, abstenciones y regresiones informadas | Pendiente | No reutilizar `AUTH-MADRID-01` fuera de `square`. |
| P4-07 | [ ] Validar efecto geográfico independiente | `BLOCKED` / OBLIGATORIA para afirmar mejora VLM | P7-02, P4-06 | Mejora repetida, sin pérdida de métricas primarias ni regresión material | Pendiente | Si falla, VLM queda como evidencia explicativa opcional. |

El VLM nunca recibe coordenadas Mapillary, celda correcta ni GT. Los intents
`monument`, `church` y `park` requieren autorizaciones visuales específicas; una
imagen autorizada para `square` no se reutiliza automáticamente.

## G. Fase 5 — Matriz de ablaciones

La taxonomía A0–A5 se adopta en esta hoja de ruta a partir de esta fecha. No era
una convención histórica del repositorio.

| ID | Configuración | Objetivo | Estado actual |
|---|---|---|---|
| A0 | CT2L | Baseline | `IMPLEMENTED`, piloto `EVALUATED`; evaluación independiente pendiente |
| A1 | CT2L + LLM `en_cartographic` | Aportación del LLM | F5 development `EVALUATED`; Dialogue E0 `BLOCKED` |
| A2 | CT2L + DialogueVPR literal | Aportación de aclaraciones literales | Piloto `EVALUATED` exploratoriamente |
| A3 | CT2L + LLM + DialogueVPR | Diálogo con reformulación | `FROZEN` como plan, ejecución `BLOCKED` |
| A4 | CT2L + LLM + VLM | Aportación visual sin diálogo | Componentes `IMPLEMENTED`; ablación alineada `NOT_STARTED` |
| A5 | CT2L + LLM + DialogueVPR + VLM | Sistema completo | `NOT_STARTED` para efecto geográfico; evidencia paralela diseñada |

### Ficha obligatoria por configuración

| ID | Activos / desactivados | Modelo y política | Galería / entrada | Referencia y métricas | Latencia/coste | Artefactos y limitaciones |
|---|---|---|---|---|---|---|
| A0 | CT2L; sin reformulación, diálogo ni VLM | CT2L congelado; texto original | 50 m principal; sensibilidad 25 m | GT independiente futuro; Mapillary solo piloto | CT2L | F4/R0. No confundir New York con Madrid. |
| A1 | CT2L + reformulador; sin diálogo/VLM | Qwen3-8B `en_cartographic`; prompt congelado | E0, mismas galerías | Misma referencia que A0 | LLM + CT2L; registrar tokens | Protocolo P2. Riesgo de pérdida/alucinación. |
| A2 | CT2L + preguntas/respuestas; sin reformulación cartográfica/VLM | `literal_concatenation`; preguntas deterministas en piloto | R0–R3, 50 m | Por turno | CT2L por ronda + interacción | Puede usar LLM para preguntas en otras configuraciones; verificar antes de etiquetar. |
| A3 | CT2L + Qwen textual + diálogo; sin VLM | E0–E3, visibilidad preservada | 50 m; mismas respuestas | Por turno y frente a A1/A2 | Qwen + CT2L por ronda | Preparación congelada, no ejecutada. |
| A4 | CT2L + Qwen textual + VLM; sin diálogo | Política visual por congelar | Igual a A1 | Geográfica y calidad visual | Qwen + CT2L + VLM | Requiere distinguir evidencia paralela de reranking. |
| A5 | Todos | Política completa congelada antes del test | Igual a A3/A4 | Todas las métricas y coste | Total end-to-end | No implementado como protocolo geográfico final. |

Comparaciones obligatorias:

- A0 vs A1: efecto de reformulación.
- A1 vs A3: efecto del diálogo con la misma construcción cartográfica.
- A2 vs A3: efecto de construcción literal frente a cartográfica.
- A3 vs A5: efecto del VLM añadido al diálogo.
- A1 vs A4: efecto del VLM sin diálogo.
- A0 vs A5: sistema completo, con atribución causal limitada porque cambian varios
  componentes.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P5-01 | [ ] Congelar matriz completa antes de test | `NOT_STARTED` / OBLIGATORIA | P2, P3, P4 | Ficha completa A0–A5, presupuestos iguales y políticas hashadas | Esta sección es borrador canónico | Actualizar al cerrar cada brazo. |
| P5-02 | [ ] Ejecutar matriz sobre development sin seleccionar con test | `BLOCKED` / RECOMENDADA | P5-01, datos development | Resultados y fallos por brazo | Pendiente | No sustituye evaluación independiente. |
| P5-03 | [ ] Ejecutar brazos aprobados one-shot | `BLOCKED` / OBLIGATORIA | P7-03 | Sin tuning posterior y con denominador completo | Pendiente | Reducir brazos antes del test si recursos no permiten A0–A5. |

## H. Fase 6 — Resolución espacial 25 m frente a 50 m

| Propiedad | 25 m | 50 m |
|---|---:|---:|
| Candidatos | 1.115 | 253 |
| Manifest | `madrid-pilot-grid-v1-s25-l25` | `madrid-pilot-grid-v1-s50-l50` |
| Manifest SHA-256 | `a23d3f3b...a49f11` | `ad35d5cb...10f2aa` |
| CRS de construcción | EPSG:25830 | EPSG:25830 |
| Publicación de centros | EPSG:4326 | EPSG:4326 |
| Geometría | Celda cuadrada completa en D004 | Celda cuadrada completa en D004 |
| Embeddings CT2L | Disponibles | Disponibles |
| Retrieval exhaustivo | Compatible | Compatible |
| Evaluación oficial | No disponible | No disponible |
| Coste relativo | Mayor | Menor |

El tamaño de celda no es un umbral GeoRecall. La evaluación principal puede
mantenerse en 50 m y usar 25 m como sensibilidad, pero la decisión debe fijarse
antes del test.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P6-01 | [x] Verificar ambas galerías y embeddings | `FROZEN`, `VALIDATED` técnica / OBLIGATORIA | P1-01 | Counts, manifests, CRS y bundles verificados | Configuraciones F4 y [EXPERIMENTS.md](EXPERIMENTS.md) | 2026-11-05. |
| P6-02 | [ ] Congelar protocolo pareado 25/50 | `NOT_STARTED` / RECOMENDADA | P2/P5 | Mismas consultas, modelos, métricas y referencia | Pendiente | No comparar por igualdad de candidate ID entre galerías. |
| P6-03 | [ ] Ejecutar sensibilidad independiente | `BLOCKED` / RECOMENDADA | P7-02, P6-02 | Tabla pareada, coste y cobertura | Pendiente | Puede omitirse con justificación de recursos. |
| P6-04 | [ ] Resolver D003 | `BLOCKED` / OBLIGATORIA para configuración final | P6-03 o decisión justificada | 50 m principal y/o 25 m sensibilidad declarados | [DECISIONS.md](DECISIONS.md) | Decisión expresa del responsable/tutor. |

## I. Fase 7 — Evaluación independiente

Esta fase es obligatoria para conclusiones generales.

Se mantienen separados:

- **Mapillary exploratorio:** cámara proxy, una consulta, no ciego, no F5.4.
- **Evaluación independiente:** referencias autorizadas, protocolo congelado,
  rankings sin GT y apertura única.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P7-01 | [x] Implementar contratos F5.4 y evaluadores | `IMPLEMENTED`, `TESTED`, `VALIDATED` software / OBLIGATORIA | P1 | Tests de asignación, Recall, GeoRecall y fallos | [PHASE5_GEOGRAPHIC_EVALUATION.md](PHASE5_GEOGRAPHIC_EVALUATION.md) | 2026-11-05. |
| P7-02 | [ ] Obtener consultas con GT o referencia independiente elegible | `BLOCKED` / OBLIGATORIA | Trabajo humano/ledger | Al menos 12 elegibles para comparación de políticas o protocolo F5.4 aprobado | I01–I20: 20 adquiridas, 0 elegibles | Completar ledger, anotación, revisión y precisión. |
| P7-03 | [ ] Congelar particiones, brazos, métricas y rankings | `NOT_STARTED` / OBLIGATORIA | P7-02, P5-01 | Descripciones antes de modelos; rankings antes de referencia | Protocolo one-shot pendiente | No abrir H38–H61 para resolver development. |
| P7-04 | [ ] Ejecutar A0–A5 o subconjunto preaprobado | `BLOCKED` / OBLIGATORIA | P7-03, autorizaciones | Denominador completo, sin ajustes posteriores | Pendiente | CT2L puro siempre se informa. |
| P7-05 | [ ] Analizar errores y variabilidad | `NOT_STARTED` / OBLIGATORIA | P7-04 | Tabla por consulta, regresiones, cobertura y dependencia | Pendiente | No ocultar casos sin ranking/imagen. |
| P7-06 | [ ] Decidir apertura de H38–H61 | `FROZEN`, `BLOCKED` / OPCIONAL | Política final y autorización | Apertura única, sin tuning posterior | Test sellado no abierto | Preferir I01–I20 elegible si se completa. |

## J. Fase 8 — Métricas

Métricas obligatorias, cuando sean aplicables:

- Recall@1/5/10 por coincidencia exacta de candidate ID.
- GeoRecall@1/5/10 con umbrales predeclarados.
- Error geográfico Top-1, media y mediana.
- Distancia mínima Top-5 y Top-10.
- Rank del candidato correcto o de la asignación exploratoria claramente etiquetada.
- Número de preguntas y respuestas informativas/no observables.
- Latencia total, LLM, CT2L y VLM.
- Número de cargas y llamadas.
- Tokens de entrada/salida y truncamiento.
- Memoria y coste computacional.

Las métricas por consulta se informan como casos; las agregadas indican
denominador, exclusiones, dispersión y dependencia. Con una sola consulta no se
calculan intervalos de confianza ni se infiere rendimiento general.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P8-01 | [x] Implementar métricas geográficas base | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | P1 | Haversine, Recall, GeoRecall y mínimos Top-K verificados | `src/tfg_phase0/f4_evaluation.py`, tests | 2026-11-05. |
| P8-02 | [ ] Congelar contrato común A0–A5 | `NOT_STARTED` / OBLIGATORIA | P5-01, P7-03 | Mismo esquema y denominadores por brazo | Pendiente | Incluir costes y llamadas. |
| P8-03 | [ ] Generar tablas y figuras finales | `NOT_STARTED` / OBLIGATORIA | P7-05 | Datos trazables, sin sugerir significación inexistente | Pendiente | Cada figura debe tener fuente y hash. |

## K. Fase 9 — Reproducibilidad y cierre técnico

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P9-01 | [x] Versionar schemas, hashes y contratos principales | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | Continua | Validadores y content IDs en fases críticas | `schemas/`, `src/tfg_phase0/`, tests | Mantener en cada cambio. |
| P9-02 | [ ] Ejecutar suite pertinente final | `NOT_STARTED` / OBLIGATORIA | Código final | Tests seleccionados y resultado registrado | Pendiente | No ejecutar modelos como tests unitarios. |
| P9-03 | [ ] Crear inventario portable de artefactos externos | `BLOCKED` / OBLIGATORIA | Decisiones/licencias | Rutas lógicas, hashes y obtención autorizada | `results/README.md`, `checkpoints/README.md` parciales | Eliminar dependencia de rutas absolutas versionadas. |
| P9-04 | [ ] Reproducir experimentos finales desde entorno limpio | `NOT_STARTED` / OBLIGATORIA | P7, P9-03 | Comandos, versiones, outputs y hashes coinciden | Pendiente | Idealmente en segunda máquina; si no, documentar límite. |
| P9-05 | [ ] Auditar errores, fallos y limpieza | `IMPLEMENTED` parcial / OBLIGATORIA | P9-02 | Fail-closed, cero secretos/pesos/datos staged | Runtime phased y guías | Revisar todos los runners finales. |
| P9-06 | [ ] Auditoría final del repositorio | `NOT_STARTED` / OBLIGATORIA | Todas las fases técnicas | Enlaces, Markdown, Mermaid, licencias, secretos, tamaños y estado Git | Pendiente | Antes de entrega de código. |

## L. Fase 10 — Memoria LaTeX

### Estado auditado

| Elemento | Estado real |
|---|---|
| Infraestructura LaTeX | `IMPLEMENTED`; compilación histórica documentada el 2026-10-08 |
| Introducción | Mayormente redactada, pero desactualizada respecto a Madrid actual |
| Estado del arte | Parcial; secciones OSM, SPOT y comparación pendientes |
| Análisis y requisitos | `NOT_STARTED` en contenido; capítulo vacío |
| Diseño | Parcial |
| Implementación | Casi vacío y contiene afirmaciones obsoletas |
| Evaluación | Capítulo vacío |
| Conclusiones | Capítulo vacío |
| Anexos A–C | Vacíos |
| Bibliografía | Parcial; tres citas sin entrada |
| Compilación actual | `BLOCKED`; la validación histórica no cubre el estado presente |
| Normativa tipo B | Recopilación local de fuentes; cumplimiento administrativo no acreditado |

Cada experimento completado crea una tarea de documentación en la memoria: método,
identidades, resultados, limitaciones y relación con objetivos.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / ruta | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P10-01 | [ ] Confirmar título, tipología B, metadatos y situación administrativa | `BLOCKED` / OBLIGATORIA | Dirección/secretaría | Sin `PENDIENTE`; título idéntico al aprobado | `latex-memory/metadata.tex` | Verificar con dirección. |
| P10-02 | [ ] Completar análisis y `tab:requisitos` | `NOT_STARTED` / OBLIGATORIA | Roadmap técnico | Requisitos con IDs y estados verificables | `capitulos/03_analisis.tex` | Resolver referencia rota. |
| P10-03 | [ ] Completar estado del arte y bibliografía | `IMPLEMENTED` parcial / OBLIGATORIA | Fuentes primarias | Sin placeholders ni citas ausentes | `capitulos/02_estado_del_arte.tex`, `bibliografia.bib` | Añadir OSM, SPOT, comparación y claves faltantes. |
| P10-04 | [ ] Actualizar arquitectura y diseño real | `IMPLEMENTED` parcial / OBLIGATORIA | P5 freeze | Diagrama y fronteras actualizados | `capitulos/04_diseno.tex` | Distinguir implementado/propuesto. |
| P10-05 | [ ] Documentar implementación F0–F5, LLM, diálogo y VLM | `NOT_STARTED` en memoria / OBLIGATORIA | P9 | Rutas relativas, contratos, pruebas y procedencia | `capitulos/05_implementacion.tex` | Corregir afirmación de que no hay galería Madrid. |
| P10-06 | [ ] Escribir experimentación y evaluación | `NOT_STARTED` / OBLIGATORIA | P7, P8 | Protocolos, resultados y amenazas trazables | `capitulos/06_evaluacion.tex` | Separar New York, Mapillary y evaluación independiente. |
| P10-07 | [ ] Escribir conclusiones | `NOT_STARTED` / OBLIGATORIA | P10-06 | Objetivos cumplidos/parciales, sin resultados nuevos | `capitulos/07_conclusiones.tex` | Tras cerrar evaluación. |
| P10-08 | [ ] Completar anexos de reproducción, acrónimos e IA | `NOT_STARTED` / OBLIGATORIA | P9, registro de IA | Ningún anexo vacío; coherencia con declaración institucional | `anexos/anexo_a.tex` a `anexo_c.tex` | Registrar uso de agentes y revisión humana. |
| P10-09 | [ ] Crear figuras, tablas y fórmulas finales | `NOT_STARTED` / OBLIGATORIA | P8-03 | Toda figura/tabla citada, explicada y con procedencia | `latex-memory/imagenes/` | Incluir matriz A0–A5 y resultados. |
| P10-10 | [ ] Sanear referencias y compilar limpio | `BLOCKED` / OBLIGATORIA | P10-01 a P10-09 | `latexmk` sin citas/referencias indefinidas; revisión visual | `latex-memory/VALIDACION.md` se actualizará | No compilar en este BUILD. |
| P10-11 | [ ] Verificar normativa tipo B y extensión | `BLOCKED` / OBLIGATORIA | Fuente oficial vigente | Máximo/objetivo confirmado, recuento documentado y formularios identificados | `latex-memory/recursos/FUENTES.md` | Revalidar enlaces y requisitos antes de depósito. |

## M. Fase 11 — Entrega y defensa

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P11-01 | [ ] Revisión científica y editorial final | `NOT_STARTED` / OBLIGATORIA | P10 | Dirección aprueba versión exacta | Pendiente | Incluir revisión de afirmaciones y licencias. |
| P11-02 | [ ] Compilación definitiva y hash del PDF | `NOT_STARTED` / OBLIGATORIA | P11-01 | Build limpio, PDF inspeccionado y SHA-256 registrado | Pendiente | No modificar tras depósito. |
| P11-03 | [ ] Validar normativa, autoría e IA | `BLOCKED` / OBLIGATORIA | P10-11 | Formularios y declaración coherentes | Pendiente | Confirmar Anexos institucionales vigentes. |
| P11-04 | [ ] Preparar entrega de código y reproducción | `NOT_STARTED` / OBLIGATORIA | P9-06 | README final, artefactos permitidos y demo sin secretos | Pendiente | Pesos/datasets fuera de Git. |
| P11-05 | [ ] Preparar demostración reproducible | `NOT_STARTED` / RECOMENDADA | P11-04 | Ruta estable o vídeo/fallback sin red | Pendiente | No depender de servicios no autorizados. |
| P11-06 | [ ] Crear presentación y resumen visual | `NOT_STARTED` / OBLIGATORIA | P11-01 | Problema, aportación, método, resultados, límites y conclusiones | Pendiente | Sin logotipos corporativos no permitidos. |
| P11-07 | [ ] Ensayar defensa y preguntas del tribunal | `NOT_STARTED` / OBLIGATORIA | P11-06 | ≥3 ensayos cronometrados y respuestas sustentadas | Pendiente | Preparar preguntas de protocolo, GT, licencias e IA. |

## Riesgos y bloqueos activos

| ID | Bloqueo | Afecta | Resolución necesaria |
|---|---|---|---|
| B-01 | Cero GT humano F5.4 validado | Evaluación oficial Madrid | Recogida/autorización/evidencia/revisión. |
| B-02 | I01–I20 tiene cero observaciones elegibles | Evaluación independiente | Ledger, anotación, revisión, precisión y ≥12 elegibles. |
| B-03 | H38–H61 permanece sellado | Test one-shot alternativo | Política final y autorización expresa. |
| B-04 | Runner Dialogue `en_cartographic` implementado pero sin inferencias autorizadas | A1/A3 | Revisar P2-03 y autorizar separadamente Qwen, tokenización, CT2L y evaluación. |
| B-05 | Autorizaciones GPU separadas pendientes | Qwen y CT2L E0–E3 | Autorizar recursos, intentos y outputs exactos. |
| B-06 | VLM no tiene evidencia independiente alineada para todos los brazos | A4/A5 | Imágenes y políticas autorizadas, sin selección por GT/ranking. |
| B-07 | Perfil OSM/licencias/checkpoint abiertos | Reproducibilidad/publicación | Resolver D007/D013/D016 o documentar límite. |
| B-08 | Memoria incompleta y estado de compilación obsoleto | Depósito | Completar P10 y recompilar. |
| B-09 | Normativa/título/tipología no acreditados en repo | Entrega | Confirmación oficial con dirección/secretaría. |

## Próxima tarea recomendada

**ID:** `P2-04` — Generar una única vez E0–E3 con Qwen3-8B.

**Justificación:** P2-03 ya implementó y probó en CPU el constructor, el validador
fail-closed, el materializador, el auditor CLIP, el runner CT2L y el evaluador. La
generación E0–E3 es el siguiente gate, pero debe revisarse y autorizarse antes de
cargar Qwen.

**Dependencias:** `P2-02` y `P2-03` completadas; usar los contratos de
`results/generated/dialogue-v3-en-cartographic-preparation-v1/` y el readiness de
`results/generated/dialogue-v3-en-cartographic-implementation-v1/`.

**Autorizaciones necesarias:** autorización Qwen3-8B específica e inmutable que
fije plan, contrato, prompt, snapshot recalculado, output, una carga, cuatro
llamadas, cero retries y `stable-swap-v1`. CT2L y evaluación siguen fuera de este
alcance y requerirán autorizaciones posteriores separadas.

**Resultado esperado:** bundle E0–E3 generado una vez que:

- no lea rankings, Mapillary, GT, OSM o VLM;
- preserve entidad, polaridad y alcance de visibilidad;
- quede pendiente de revisión humana aun si pasa validación automática;
- persista prompts, inputs, outputs, identidad del modelo y hashes;
- se detenga sin retry ni fallback ante el primer rechazo.

No se debe iniciar automáticamente P2-04 sin la autorización descrita.

## Protocolo obligatorio de actualización

Al terminar cualquier tarea sustancial:

1. Leer esta hoja de ruta y localizar el ID de tarea.
2. Verificar los artefactos producidos, no solo la salida de consola.
3. Comprobar todos los criterios de aceptación.
4. Actualizar el estado usando la leyenda, sin marcar `[x]` si falta algún criterio.
5. Registrar evidencia y rutas de artefactos.
6. Registrar bloqueos nuevos y su alcance.
7. Actualizar dependencias si el trabajo las modifica.
8. Identificar una única próxima tarea recomendada.
9. Indicar autorizaciones necesarias y acciones no autorizadas.
10. Añadir una entrada al historial sin borrar ni reescribir las anteriores.
11. Registrar el experimento en [EXPERIMENTS.md](EXPERIMENTS.md) si hubo ejecución.
12. Registrar en [DECISIONS.md](DECISIONS.md) solo decisiones expresamente
    aprobadas; una propuesta sigue siendo propuesta.
13. Crear o actualizar la tarea correspondiente de la memoria LaTeX.
14. No ejecutar automáticamente la tarea siguiente: recomendarla y esperar
    autorización.

Si una tarea falla:

- mantenerla sin completar;
- registrar fase, fallo, causa conocida y evidencia conservada;
- distinguir fallo científico, contractual, de datos, autorización o
  infraestructura;
- indicar la acción mínima necesaria;
- no borrar artefactos históricos ni repetir automáticamente una inferencia.

## Historial de avances

Las entradas son append-only.

### 2026-11-19 — DQ-DEV.6.70 H37 EQUIRECTANGULAR PERSPECTIVES

- **Formato:** ambas camera_type=equirectangular, fuente 5660×2830 y thumbnail
  1024×512; JPEG sin EXIF/XMP útil. Clasificación A confirmada por provider.
- **CPU:** 8 perspectivas rectilíneas, yaw 0/90/180/270, pitch/roll 0, HFOV 90,
  1024², bilinear wrap/clamp; originales intactos.
- **UI:** comparación complementaria ciega original/perspectiva con yaw manual,
  zoom y export; review original sin cambios.
- **Pruebas:** 14 PASS, geometría/seam/repro/blinding/JS/HTTP; cero GPU/Qwen/GT.
- **Riesgos:** pérdida FOV, orientación/sesgo, thumbnail limitado; no implica mejora.
- **Próximo paso:** revisión humana y solo después experimento pareado autorizado.

### 2026-11-19 — DQ-DEV.6.69 H37 BLIND REVIEW UI

- **UI:** HTML local autocontenido con VIEW-A/B, zoom, múltiples diferencias,
  permanencia/observabilidad/perspectiva/coexistencia/incertidumbre y A/B/C.
- **Export:** JSON versionado con package SHA, draft/reviewed y automatic approval
  false; sin GT/lineage/contexto.
- **Gate:** A exige diferencia bilateral completa/exclusiva; B/C no fuerzan
  diferencias y requieren nota.
- **Blinding:** sin query/candidatos/ranks/scores/description/Qwen/Mapillary IDs;
  lineage privado separado.
- **Validación:** 12 PASS, JS parse PASS, HTTP HTML+2 imágenes PASS; cero GPU.
- **Próximo paso:** completar export humano y validarlo por CLI antes de decidir
  A/B/C.

### 2026-11-19 — DQ-DEV.6.68 H37 VISUAL AUDIT REQUIRES HUMAN PIXEL REVIEW

- **Auditoría:** bytes/D112/D111 PASS; D111 humano solo calidad/relevancia/
  representatividad, sin claims semánticos de diferencias.
- **Evidencia:** claims permanentes existentes son autoafirmaciones Qwen, varios
  grounding truncados; Direct V2 estable aparece dentro de claim temporal rechazado.
- **Diagnóstico:** selección temporal es fallo principal; generación/limits producen
  frases incompletas; contrato contiene autoafirmaciones no probatorias.
- **Decisión:** C, insuficiente sin revisión humana. No A/B ni nueva GPU.
- **Package:** fase ciega A/B sin IDs/ranks/descripción/model output/GT; lineage
  privado separado.
- **Próximo paso:** completar revisión pixel y decidir A/B/C; no repetir H37 antes.

### 2026-11-19 — DQ-DEV.6.67 DIRECT_V2 ANTI-COPY PASS, DISCRIMINATION FAIL

- **Ejecución:** 1 carga/1 call conjunta/2 imágenes, 260/512 tokens, cero retry/
  fallback; pico 17.436 MiB.
- **Hipótesis A:** supported; sin descripción en prompt, A/B dejaron de copiar el
  texto original.
- **Hipótesis B:** refutada; Qwen eligió posición de una persona temporal, reason
  ambiguous/coexistent, diferencia y alternativas incompletas, referencia a imagen.
- **Rechazo:** reason ASK no NONE, evidencias temporales, literalidad A/B y proxy.
- **Estado:** schema sí; grounding/contract/perceptual/potential/geographic no; sin
  respuesta/E1.
- **Próximo paso:** mantener pixels-only y bloquear evidencia temporal por contrato,
  alternativas completas; no repetir H37 automáticamente.

### 2026-11-19 — DQ-DEV.6.66 DIRECT_V2 PIXELS-ONLY PROMPT

- **Diagnóstico:** direct_v1 copió literalmente la descripción enviada; además
  fallaron comparación y redacción. Schema no exigía distinción A/B.
- **direct_v2:** prompt solo I1/I2, descripción/historial host-only; envelope plano
  simplificado con visual_difference y sin autoafirmaciones.
- **Gates:** identidad/paráfrasis A/B, equivalencia de alternativas, ausencia,
  grounding conceptual, copia conocida y pregunta única; semántica final pendiente
  de revisión pixel.
- **Pruebas:** 25 PASS relacionados; XGrammar terminated; direct_v1/V9d-r4 intactos.
- **H37:** piloto 1 carga/1 call conjunta/512 tokens, manifest `629e0956...8f3b`,
  efectivo cero, no GPU.
- **Próximo paso:** autorización one-shot; revisión independiente antes de respuesta.

### 2026-11-19 — DQ-DEV.6.65 DIRECT H37 ASK REJECTED

- **Ejecución:** 1 carga/1 call conjunta/2 imágenes, 326/512 tokens, cero retry/
  fallback; pico 17.532 MiB.
- **ASK:** aliases C1/I1-C2/I2 correctos, pero evidencias y alternativas idénticas,
  copiadas de descripción, permanent/referent NONE y pregunta doble incompleta.
- **Rechazo:** referent missing, not permanent, not simple, already known; se añade
  gate futuro identical_alternatives sin reevaluar outcome.
- **Estado:** schema ASK sí, grounding/potential/perceptual/geographic no; sin
  respuesta/E1.
- **Próximo paso:** contrato directo exige diferencias A/B explícitas y contexto
  anti-copia; no repetir H37 automáticamente.

### 2026-11-19 — DQ-DEV.6.64 DIRECT MULTIMODAL QUESTIONER

- **Variante:** direct_v1 nueva; Qwen compara I1/I2 conjuntamente y selecciona/
  redacta ASK o abstención, sin ontología cerrada/templates.
- **Contrato:** envelope plano XGrammar, evidencia positiva A/B, referente,
  exclusividad, permanencia, perspectiva, alternativas y pregunta.
- **Gate:** automático para asociaciones/seguridad/novedad/literalidad; grounding y
  exclusividad de píxeles requieren revisión independiente.
- **Pruebas:** 26 PASS relacionados; grammar completed/EOS/terminated.
- **H37:** ranks 1/2, dos vistas D112 accepted en una misma solicitud; manifest
  `a31a467d...2aed6`, efectivo 0/0.
- **Próximo paso:** autorización 1 carga/1 call multimodal/512 tokens; revisar
  píxeles antes de respuesta humana.

### 2026-11-19 — DQ-DEV.6.63 H37 HOLISTIC PERCEPTION, NO CONTRAST

- **Ontología:** observer_space con 6 configuraciones; solo covered/open-air y
  multi-arm/linear incompatibles; canyon/square ambiguo.
- **Ejecución:** 1 carga, 2 percepciones H37 ranks 1/2, ambas JSON PASS; 117/218
  tokens, cero generación/retry/fallback.
- **Observaciones:** rank1 linear corridor; rank2 open-air + linear corridor, todas
  positivas/permanentes/NONE/HIGH/local coverage.
- **Comparación:** linear-vs-linear idéntico; linear-vs-open-air coexistente; cero
  contrastes admitidos, sin request V9d-r4.
- **Recursos:** total 152,999 s, pico 17.302 MiB.
- **Próximo paso:** auditar otra vista D112 aceptada del mismo candidato para
  covered passage o multi-arm intersection; no repetir percepciones actuales.

### 2026-11-19 — DQ-DEV.6.61 V9D-R4 VALID, K1 AMBIGUOUS

- **Causa XGrammar:** r3 quedó en prefijo no completed/EOS bloqueado; worker solo
  limitaba tokens y emitió whitespace. oneOf/orden práctico incompatible y regex
  no ASCII con warning.
- **r4:** envelope plano, todos required, sin reasoning/oneOf/regex; invariantes
  ASK/STOP/ABSTAIN en host.
- **Grammar CPU:** ASK incompleto rechazado; ASK y STOP completos terminated con
  EOS; cero warnings.
- **Ambigüedad:** continuous_frontage y corner_building pueden coexistir; K1 no
  separa inequívocamente candidatos. Catálogo admisible vacío.
- **Campaña:** no request GPU ni autorización; efectivo 0/0.
- **Próximo paso:** buscar contraste prácticamente incompatible o nueva evidencia
  permitida; no repetir K1 ni relajar gate.

### 2026-11-19 — DQ-DEV.6.60 V9D-R3 DECLARATIVE PASS, SCHEMA FAIL

- **Ejecución:** 1 carga/1 generación, 384/384 tokens, cero percepción/retry/
  fallback; pico 17.208 MiB.
- **Mejora:** alternativas declarativas correctas sin signos interrogativos.
- **Fallo:** objeto ASK cerró sin contrast_ref/neutral/reasoning y pregunta sin `?`;
  JSON parseable pero schema FAIL, seguido de whitespace hasta el límite.
- **Gate:** grounding/literalidad/percepción no evaluados; sin pregunta publicable,
  revisión o respuesta humana.
- **Próximo paso:** schema ASK compacto sin reasoning y discriminador estructural
  simple, manteniendo campos/validadores; nueva autorización requerida.

### 2026-11-19 — DQ-DEV.6.59 V9D-R2 K1 SELECTED, LITERALITY REJECTED

- **Ejecución:** 1 carga/1 inferencia generativa, 130/384 tokens, cero
  percepciones/retry/fallback; pico 17.124 MiB.
- **Qwen:** seleccionó K1 correcto y redactó pregunta fachada continua vs edificio
  en esquina; grounding/semántica/novedad/seguridad PASS.
- **Rechazo:** alternativas redactadas como preguntas independientes y no aparecen
  literalmente completas en public_question; dos reason codes de literalidad.
- **Estados:** ASK y grounding true; contract/perceptual/potential/geographic false;
  sin respuesta humana/E1.
- **Próximo paso:** schema nuevo obliga alternativas declarativas sin `¿?`, sin
  relajar literalidad ni reescribir salida; nueva autorización requerida.

### 2026-11-19 — DQ-DEV.6.58 V9D-R2 CONTRAST_REF

- **Contrato:** Qwen elige contrast_ref y redacta; no envía grupos/evidencias
  libres. Host deriva ambos desde catálogo validado.
- **H27:** único contraste K1, C2 continuous_frontage/E6 frente a C1+C3
  corner_building/E2+E4, confidence/plausibility HIGH.
- **Validación:** K real, semántica A/B, novedad, literalidad separada, seguridad;
  level-vs-level y solapes imposibles por catálogo.
- **Pruebas:** 28 PASS relacionados; V9d original byte-exacto.
- **Campaña:** una única inferencia generativa de 384 tokens, percepciones
  reutilizadas, presupuesto efectivo cero, sin GPU.
- **Próximo paso:** autorización explícita one-shot; revisión perceptual antes de
  respuesta humana.

### 2026-11-19 — DQ-DEV.6.57 V9D GENERATION REACHED, ASK REJECTED

- **Percepciones:** H27 ranks 1/2 JSON PASS, 2 observaciones positivas cada uno;
  rank 12 reutilizado sin inferencia, total 6 observaciones/3 candidatos.
- **Contraste host:** `corner_building` C1/C3 frente a `continuous_frontage` C2;
  tercera inferencia autorizada.
- **ASK Qwen:** pregunta pendiente leve vs calle plana, 165 tokens; seleccionó dos
  evidencias `level` idénticas y grupos solapados.
- **Rechazo:** identical_values, overlapping_groups, alternativa A sin grounding y
  alternativa B no literal. No respuesta humana/CT2L E1.
- **Recursos:** 1 carga, 3 calls, 523 tokens, total 174,377 s, pico 17.420 MiB.
- **Próximo paso:** contrato generativo estructural que ligue grupo-evidencia-value
  y prohíba solape/valor idéntico por schema, manteniendo selección/redacción Qwen.

### 2026-11-19 — DQ-DEV.6.56 VISUAL EVIDENCE SELECTION

- **Auditoría:** H26/H27/H30/H32/H33/H34/H35/H37; ningún caso tiene hoy dos
  candidatos con percepciones V9d positivas comparables.
- **Reutilización:** solo H27 rank 12 tiene percepción exacta válida (`level`,
  `corner_building`); raw truncados/overlap/questions/D111 no se promovieron.
- **Selección:** H27 ranks 1/2, imágenes D112 aceptadas nunca inferidas por V9d;
  justificación concreta y sin GT. Rank 12 se reutiliza.
- **Catálogo:** host-only, contraste `false`, generación bloqueada hasta evidencia
  real; cobertura faltante neutral.
- **Campaña:** futuro 1 carga, 2 percepciones nuevas y 0/1 generación condicional;
  máximo 3 calls/1.152 tokens, efectivo cero.
- **Próximo paso:** autorización independiente de la campaña incremental; STOP si
  no aparecen dos candidatos positivos.

### 2026-11-19 — DQ-DEV.6.55 V9D PERCEPTIONS VALID, HOST STOP

- **Contrato:** V9d perception-v2, máximo 2 observaciones, grounding <=60 y 384
  tokens; V9c permanece byte-exacta.
- **Ejecución:** 1 carga, 2/3 inferencias, ambas JSON/schema PASS; I1 35 tokens sin
  observaciones, I2 190 tokens con `level` y `corner_building` elegibles.
- **Comparación:** 2 observaciones pero solo C2 cubierto; C1 desconocido/neutral.
  STOP `NO_RELIABLE_NOVEL_VISUAL_CONTRAST`.
- **Generación:** tercera inferencia no consumida, sin pregunta/alternativas,
  revisión o respuesta humana.
- **Recursos:** carga 96,576 s, percepciones 23,989 s, total 140,511 s, pico
  17.420 MiB, cero retry/fallback.
- **Próximo paso:** no repetir H27; requiere otro caso permitido con dos candidatos
  positivos o evidencia adicional autorizada para C1.

### 2026-11-19 — DQ-DEV.6.54 REAL V9D H27 STOP BEFORE GENERATION

- **Preflight:** GPU libre, hashes/modelo/imagen/inputs PASS; autorización one-shot
  H27 consumida.
- **Ejecución:** 1 carga, 2 percepciones, ambas 256/256 tokens y JSON truncado;
  cero retries/fallback.
- **Gate:** raw preservado, 0 percepciones promovidas; host devolvió
  `STOP:PERCEPTION_VALIDATION_FAILED` y no consumió la tercera inferencia.
- **Pregunta:** ninguna; no revisión perceptual, respuesta humana, CT2L E1 o
  métricas.
- **Recursos:** carga 91,567 s, percepciones 52,135 s, total 166,788 s, pico
  17.420 MiB.
- **Próximo paso:** nueva autorización/contrato perceptual V9d compacto (2 claims)
  o mayor presupuesto; no modificar V9c/V9d históricos ni reparar raw.

### 2026-11-19 — DQ-DEV.6.53 V9D MODEL-GENERATED QUESTIONS

- **Arquitectura:** V9d nueva reutiliza percepción/asociación V9c; Qwen selecciona
  evidencias, grupos, alternativas y redacta libremente la pregunta o STOP.
- **Sin templates:** V9d no contiene catálogo ni plantillas de preguntas; host solo
  filtra catálogo y valida la salida post-generación.
- **Validación:** grounding, dos candidatos, familia/valores, novedad, alternativas
  literales/completas, neutral, seguridad pública y cobertura.
- **Integración:** QuestionPolicyPort/FreeText E0-E1 existente; STOP pre-modelo si
  percepciones no cubren dos candidatos; default deshabilitado.
- **Pruebas:** 42 PASS relacionados; variantes/workers anteriores byte-exactos.
- **H27:** campaña condicional 2 percepciones + 0/1 generación, manifest
  `584aed5b...14b5e6`, presupuesto efectivo cero.
- **Próximo paso:** autorización explícita 1 carga/máximo 3 inferencias; revisión
  perceptual antes de respuesta humana y CT2L E1.

### 2026-11-19 — DQ-DEV.6.52 V9C INDEPENDENT PERCEPTION

- **Arquitectura:** módulos nuevos V9c separan percepción por imagen, asociación
  host, comparación fiable/novedad y pregunta determinista; default deshabilitado.
- **Percepción:** vocabulario cerrado, máximo 4 observaciones, sin candidato,
  ranking, score, OSM, GT u otras imágenes; ausencias no son valores positivos.
- **Comparación:** solo OBSERVED/permanente/perspectiva NONE/confianza alta-media,
  Top-20, novedad semántica, grupos no solapados, cobertura neutral y score tardío.
- **Pregunta:** plantillas host con alternativas completas y neutral; STOP si no
  hay contraste. Integración mediante QuestionPolicyPort/FreeText existente.
- **Pruebas:** 42 PASS relacionados; V8/V9a/V9b/V10/V11/V12 byte-exactos.
- **Piloto:** H27 ranks 3/12, dos imágenes D112 aceptadas y requests independientes;
  H33/H37 descartados por cobertura insuficiente.
- **Presupuesto:** futuro 1 carga/2 percepciones de 256 tokens; efectivo cero,
  sin autorización/GPU.
- **Próximo paso:** autorización específica H27; comparación CPU posterior sin
  llamada adicional y revisión perceptual antes de respuesta humana.

### 2026-11-19 — DQ-DEV.6.51 V9B H29/H36 ZERO VALID QUESTIONS

- **Corrección input:** candidato-imagen validado, Top-20 plausible, scores ocultos,
  OSM commercial eliminado y aliases incompatibles filtrados; V9b/V12 intactos.
- **Ejecución:** 1 carga, 2/2 inferencias, H29 382 tokens y H36 358, cero
  retry/fallback; pico 17.898 MiB.
- **Resultado:** dos ASK generados, ambos `VALIDATION_REJECTED`; observaciones
  `NOT_VERIFIABLE`, alias OSM cruzado y alternativas incompletas.
- **Novedad:** H29 repite plaza/fachadas/soportales; H36 repite pendiente ascendente
  y zona iluminada. Ninguna pregunta se presenta al usuario.
- **Estados:** contract/perceptual/potential/geographic false para ambos.
- **Próximo paso:** no repetir H29/H36; próximo one-shot debe usar OSM vacío,
  respuesta <=30 caracteres y STOP obligatorio ante NOT_VERIFIABLE.

### 2026-11-19 — DQ-DEV.6.50 FIRST REAL V9B H31

- **Package:** H31 convertido V7→V9b sin cambiar descripción, ranking 253, scores,
  imágenes, hashes o policy; candidatos ranks 2/3 e imágenes distintas.
- **Ejecución:** 1 carga/1 inferencia Worker V12, 375/512 tokens, cero retry/fallback,
  sin GT/CT2L/E1; pico 17.792 MiB.
- **Raw ASK:** contraste fachada beige+piedra gris frente a roja+piedra gris.
- **Rechazo:** observaciones `NOT_VERIFIABLE`, OSM commercial incompatible/mismatch,
  respuestas truncadas y target ya presente en descripción.
- **Estados:** ASK true; contract/perceptual/potential/geographic false. No respuesta
  humana solicitada.
- **Próximo paso:** no ajustar V9b con H31; preparar H29 con OSM no pertinente vacío
  y revisar novedad antes de solicitar una autorización independiente.

### 2026-11-19 — DQ-DEV.6.49 COMPACT ONE-SHOT PASS

- **Diagnóstico:** 6/6 raw DQ-DEV.6.47 empiezan correctamente y agotan 512 tokens
  antes de `description_es`; truncamiento estructural confirmado.
- **Inferencia:** NDEV-SYN-001, 1 carga/1 call, 509/512 tokens, cero retry/fallback;
  JSON completo y propuesta `approved=false`.
- **Calidad:** C1/C2 sobreafirman material/color según sus propias limitaciones;
  C3 usa señal comercial mutable; revisión independiente obligatoria.
- **Recursos:** carga 96,584 s, generación 50,817 s, total 177,991 s, pico 17.420
  MiB; sin Ollama concurrente observado.
- **V9b histórico:** H31 primario, H29/H36 reserva; rankings 253 y 2/3/3 vistas
  aceptadas verificados, presupuesto efectivo cero, H28 excluido.
- **Estado:** `NDEV_SYN_V1_COMPACT_VISUAL_PROPOSAL_PENDING_INDEPENDENT_REVIEW`.
- **Próximo paso:** revisión humana; autorización separada para otras cinco; en
  CPU convertir H31 V7→V9b y solicitar luego una inferencia V9b específica.

### 2026-11-19 — DQ-DEV.6.48 FUNCTIONAL LOOP CPU + DQ-DEV.6.47 NEGATIVE GPU RESULT

- **GPU DQ-DEV.6.47:** tras quedar libre se ejecutaron 1 carga y 6/6 inferencias,
  cero retries; seis raw preservados y 6/6 JSON truncados a 512 tokens, 0 propuestas.
- **Recursos:** carga 152,823 s, generación 361,538 s, total 546,099 s, 3.072
  tokens salida; Ollama reapareció durante el intento, pico reportado 35.557 MiB.
- **Corrección CPU:** contrato NDEV-SYN compacto, máximo 3 claims; no reejecutado
  por falta de nueva autorización.
- **Bucle:** E0→pregunta→respuesta literal→Qwen→CT2L E1→STOP conectado; parada
  humana evita llamadas extra.
- **VLM Top-N:** adaptador final opcional conserva ranking CT2L de 253 y persiste
  baseline/final/evidencia por separado; fallback conserva Top-10 exacto.
- **Frontend:** consume sobre visual opcional en el mapa existente; defaults y
  perfiles D098 no cambian, sin activación real.
- **Evidencia:** CPU fixtures únicamente para V9b/reranker; no preguntas reales,
  respuestas nuevas, rankings NDEV, métricas o afirmación de mejora.
- **Próximo paso:** autorización nueva para contrato visual compacto; después CT2L
  y V9b requerirán gates independientes. No ejecutar automáticamente.

### 2026-11-19 — DQ-DEV.6.47 NDEV-SYN GPU BLOCKED PRE-EXECUTION

- **Autorización del usuario:** 1 carga/6 inferencias Qwen3-VL, 512 tokens, cero
  retry/fallback/batching; CT2L/V9b excluidos.
- **Identidad:** campaña final `3a5cbb8…bba54`, seis assets verificados, snapshot
  `c6546ea3…f7abe` e imagen XGrammar `0e7d364e…8f7df` correctos.
- **Recursos:** ~95,05 GB RAM disponible y PSI avg10=0; al cerrar preflight apareció
  PID 4039965 `ollama/llama-server` con 35.557 MiB GPU.
- **Decisión:** `BLOCKED_FOREIGN_GPU_PROCESS`; no se detuvo el proceso ajeno ni se
  creó autorización aprobada/attempt.
- **Consumo:** 0 cargas, 0/6 inferencias, 0 raw, 0 descripciones, 0 claims, 0 CT2L,
  0 V9b; autorización no consumida.
- **Estado:** `NDEV_SYN_V1_VISUAL_GENERATION_BLOCKED_FOREIGN_GPU_PROCESS`.
- **Próximo paso:** repetir solo preflight cuando la GPU quede libre; después crear
  autorización one-shot nueva. No ejecutar automáticamente ni detener Ollama.

### 2026-11-19 — DQ-DEV.6.46 NDEV-SYN VISUAL GENERATION READINESS

- **Pipeline:** policy/schema grounded, worker de campaña independiente raw-first,
  materializador de seis requests y package de revisión humana implementados.
- **Inputs:** seis imágenes DQ-DEV.6.45 verificadas por SHA/tamaño/licencia; el
  modelo no recibe GT, coordenadas, candidato, OSM, rankings ni outputs V9b.
- **Contrato:** `OBSERVED`, `AMBIGUOUS`, `NOT_VERIFIABLE`; descripción solo desde
  al menos dos claims observados/permanentes; abstención y revisión obligatoria.
- **Campaña:** una carga y seis inferencias secuenciales propuestas, 512 tokens
  cada una, cero retries/fallback/batching; raw y telemetría antes del gate.
- **Autorización:** pending nueva, no reutiliza DQ-DEV.6.41; presupuesto efectivo
  0 cargas/0 inferencias. Validate-only bloqueó antes de Torch y no creó output.
- **Resultados:** anotaciones 0/6, descripciones 0/6, revisiones 0/6; ningún freeze,
  CT2L o package V9b ejecutado.
- **Validación:** 40 tests relacionados PASS; `py_compile`, JSON y diff-check PASS;
  cero GPU/modelos/red/descargas, H38-H61 e I01-I20 cerrados.
- **Estado:** `VISUAL_GENERATION_READY_PENDING_EXPLICIT_GPU_AUTHORIZATION`.
- **Próximo paso:** revisar y autorizar explícitamente 1 carga/6 inferencias
  one-shot; no ejecutar automáticamente. Revisión humana y freeze quedan después.

### 2026-11-19 — DQ-DEV.6.45 NDEV-SYN-V1 PREFREEZE

- **Clasificación:** `synthetic_development`, separada de NDEV humana y de la
  evaluación independiente; H38-H61 e I01-I20 no se abrieron.
- **Ubicaciones:** 6/6 posiciones de cámara Mapillary distintas dentro de
  `madrid-50m`, con WGS84, EPSG:25830, incertidumbre desconocida, licencia,
  secuencia, SHA-256 y revisión D111 aceptada; separación mínima 41,956434 m.
- **Consultas:** 0/6 congeladas. D111 acredita calidad, estabilidad y
  representatividad, pero no semántica visual concreta; la pasarela no permite
  inspeccionar píxeles y no se fabricaron descripciones.
- **Separación:** manifest de inferencia sin GT y manifest privado de evaluación
  con GT aproximado de cámara; validador CPU fail-closed y planes CT2L/V9b/DQ-Pilot.
- **Presupuesto:** CT2L 0 cargas/0 calls; Qwen3-VL 0 cargas/0 inferencias; sin red,
  descargas, CUDA, Qwen textual, rankings, métricas o packages.
- **Pruebas:** 32 PASS DQ-DEV.6.43-6.45; `py_compile`, JSON, validador y
  `git diff --check` PASS.
- **Estado:** `PREFREEZE_LOCATIONS_READY_DESCRIPTIONS_BLOCKED`.
- **Próximo paso:** anotación semántica humana de las seis imágenes y freeze de
  descripciones/claims; después solicitar CT2L explícitamente. No ejecutarlo
  automáticamente.

### 2026-11-19 — DQ-DEV.6.44 NDEV V9B READINESS

- **Cohorte:** 0/6 casos elegibles; no existe atajo científico reutilizando
  H30/H32/H34/H35, H11-H25 o I01-I20.
- **Rankings:** existen rankings completos H26-H37, pero son development histórico;
  ningún ranking NDEV nuevo está disponible y no se autorizó CT2L.
- **Visual:** caché Mapillary/F3 existente no puede asociarse a NDEV antes de
  congelar descripciones y rankings; no hubo descargas.
- **Artefactos:** requisitos NDEV, solicitud CT2L de presupuesto cero y protocolo
  perceptual ciego preparados; packages reales no materializados.
- **Estado:** `BLOCKED_NO_ELIGIBLE_INDEPENDENT_COHORT`; H38-H61 sigue sellado.
- **Próximo paso:** aportar/autorizar seis observaciones humanas nuevas; después,
  solicitar 1 carga y 6 calls CT2L exhaustivas. No ejecutar modelos automáticamente.

### 2026-11-19 — DQ-DEV.6.43 DIALOGUEVPR V9B OFFLINE

- **Implementación:** política V9b, contrato compacto, Worker V12 raw-first,
  outcome v2, builder adaptativo y adaptador al bucle FreeText-v1.
- **Comportamiento:** comparación entre candidatos permanece interna; pregunta
  pública sin imágenes/aliases, con respuestas A/B y neutral; STOP/ABSTAIN válidos.
- **Seguridad científica:** una referencia OSM solo puede apoyar su familia;
  ausencia no equivale a inexistencia; perspectiva proxy no se transfiere al
  usuario; reserva CT2L íntegra.
- **Fixtures:** NDEV sintéticas, sin H28 ni H38-H61; ASK positivo y rechazos de
  proxy, redundancia, temporales, comercio, egocentrismo, grounding y grupos.
- **Integración iterativa:** E0, respuesta humana literal neutral, ranking E1 y
  siguiente decisión verificados con fakes; persistencia de raw/evidencia/lineage.
- **Piloto:** seis NDEV propuestos, 1 carga, 1 call/caso, 512 tokens, cero retry;
  presupuesto efectivo 0 y sin autorización/inferencia.
- **Pruebas:** 60 PASS relacionados; V8/V9a/V10/V11 byte-exactos; cero GPU/modelos.
- **Estado:** `IMPLEMENTED_OFFLINE`, `TESTED_FIXTURES`,
  `BLOCKED_PENDING_NEW_INDEPENDENT_DEVELOPMENT_MATERIAL`.
- **Próximo paso:** revisión humana del diseño y obtención/autorización de cohorte
  NDEV; no preparar ni ejecutar GPU automáticamente.

### 2026-11-19 — DQ-DEV.6.41 V9A H28/E0 REAL INFERENCE

- **Decisión:** `VISUAL_V9A_H28_E0_VALIDATION_REJECTED`.
- **Recursos:** nuevo stable-swap-v2 PASS `aa62d9e…bbc1`; procesos MaJor previos
  ausentes; ~88 GiB disponibles, swap llena sin actividad; pico GPU 18.274 MiB.
- **Autorización:** contrato one-shot nuevo SHA `9e0a4daa…e1a7a0`, consumido una
  vez mediante attempt SHA `d2c65b2e…78507`; autorizaciones anteriores no usadas.
- **Ejecución:** una carga, una inferencia Qwen3-VL-8B BF16/SDPA, 169 tokens,
  133,307 s supervisor; cero retry, fallback, Qwen textual, CT2L o E1.
- **Resultado:** ASK raw preservado, rechazado por
  `comparison_missing_neutral_answer` y `not_directly_observational`; no publicado.
- **Calidad:** usa rasgos permanentes de geometría vial, pero repite pendiente/curva
  ya descritas y pide comparar imágenes proxy que el usuario no observa. No usa
  objetos temporales ni GT.
- **Evidencia:** [informe DQ-DEV.6.41](DQ_DEV641_VISUAL_V9A_H28_E0_REAL_INFERENCE.md)
  y `/tmp/opencode/dq-dev640-v9a-h28-e0-recovery-run-v4/`.
- **Próximo paso:** revisión metodológica independiente del fallo observado; no
  regenerar, reintentar ni reajustar V9a con H28 automáticamente.

### 2026-11-19 — FRONTEND-CARTOGRAPHY-VALIDATION-02

- **PMTiles:** candidato v3 CPU, SHA `dfff769c…928bd`, 14.202.784 B, fuente PBF
  SHA `9ef85f5c…40db8`; archive operativo anterior no sobrescrito.
- **Capas:** `building`, `transportation`, `transportation_name`, `landcover`,
  `landuse`, `place`, `water`, `vegetation_point`, `vegetation_line` y
  `vegetation_3d` validadas en metadata/teselas.
- **Chromium:** `APP_FLOW_BROWSER_PASS`; HTTP Range 206; 190 edificios y 46
  árboles 3D renderizados en cámara auditada; cero peticiones cartográficas
  externas; E0-E3 comprobado con API fixture, no modelos.
- **Capturas:** `frontend-after-desktop-3d.png` y
  `frontend-after-mobile-dialogue.png`, con hashes registrados en
  `FRONTEND_PROFESSIONAL_REDESIGN.md`.
- **PNOA:** WMTS IGN técnicamente compatible y capabilities CC BY 4.0/sin tasas;
  propuesta documentada, sin teselas descargadas. D014/D015 no cambian.
- **Validación:** frontend 62 PASS + 1 skip; backend/cartografía 46 PASS + 2
  skips y 8 subtests; build, py_compile y diff-check PASS. Cero GPU/modelos.
- **Bloqueo:** revisión visual humana de capturas y promoción/copia del PMTiles
  candidato a la ruta PGX siguen pendientes; no ejecutar inferencias como parte
  de esa promoción.

### 2026-11-19 — FRONTEND-MAP-FIRST-DIALOGUEVPR-01

- **Tarea:** rediseñar de forma segura la UX de la aplicación integrada y ampliar
  cartografía MapLibre sin ejecutar modelos ni consumir GPU.
- **Resultado:** Top-10 representado principalmente mediante marcadores; lista
  accesible oculta; cámara ajustada a candidatos; DialogueVPR en modal iniciado
  explícitamente después de E0; historial E0-En conservado; límite de preguntas
  publicado por backend; popups, iluminación y vegetación OSM opcional añadidos.
- **Contratos:** se reutilizan sesiones, respuestas, idempotencia, persistencia y
  SSE existentes. No se reimplementó la política, no se activó V9a y no se añadió
  una base de datos.
- **Cartografía:** soporte futuro versionado para `natural=tree`,
  `natural=tree_row` y `barrier=hedge`; alturas y posiciones solo desde OSM. PNOA
  permanece bloqueado por D014/D015 y falta de artefacto local reproducible.
- **Validación:** 61 frontend PASS + 1 skip; 38 backend/cartografía PASS + 2 skips
  y 8 subtests; build Vite, `py_compile` y `git diff --check` PASS. Cero CUDA,
  inferencias, DQ-DEV, E1 artificial o autorizaciones consumidas.
- **Bloqueos:** browser/capturas finales, PMTiles real con nuevas capas y prueba
  end-to-end con modelos quedan pendientes. El chunk MapLibre mide ~1,13 MB sin
  comprimir.
- **Próximo paso:** ejecutar localmente el smoke browser fixture y reconstruir un
  PMTiles de desarrollo con vegetación para revisión visual; no iniciar modelos ni
  la inferencia V9a automáticamente.

### 2026-11-16 — APP-DEPLOYMENT-PREPARATION-01

- **Tarea:** preparar el despliegue aislado de la aplicación integrada sin
  ejecutar contenedores, modelos ni inferencias.
- **Resultado:** Compose autónomo con API GPU interna, frontend Nginx en loopback,
  mounts de modelos/datos solo lectura, estado persistente y perfil fail-closed;
  guía operativa y tests estáticos añadidos.
- **Evidencia:** `compose.app.yaml`, `.env.app.example`,
  `docs/APP_DEPLOYMENT.md`,
  `config/freetext_application_profile.template.json` y
  `tests/test_app_compose.py`.
- **Decisiones:** el modo aplicación permanece desactivado y la plantilla no está
  aprobada; no se montan cohortes, autorizaciones científicas, imágenes ni VLM.
- **Bloqueos:** activación condicionada a perfil aprobado, hashes/identidad reales
  y revisión explícita de recursos y limitaciones.
- **Próximo paso:** revisar y aprobar un perfil de aplicación separado; no
  habilitar ni ejecutar inferencia automáticamente. La próxima tarea científica
  recomendada del roadmap no cambia.

### 2026-11-16 — FREETEXT-APPLICATION-ADMISSION-01

- **Tarea:** implementar un modo de admisión reutilizable para la aplicación,
  separado de la autorización científica FreeText por ejecución.
- **Resultado:** modo deshabilitado por defecto, perfil aprobado fail-closed,
  ledger SQLite `FULL`/WAL, límites transaccionales, cuotas E0-E3 4/4/3,
  idempotencia durable y acceso solo loopback implementados con tests fake.
- **Evidencia:** `backend/atlas_api/freetext_application.py`,
  `schemas/atlas-dialogue-freetext-application-profile-v1.schema.json`,
  `config/freetext_application_profile.template.json` y
  `tests/test_freetext_application.py`.
- **Decisiones:** D098 se registra como `PROPUESTA`; no modifica ni aprueba el
  flujo científico existente.
- **Bloqueos:** falta crear y aprobar un perfil real con hashes exactos; no se
  ejecutaron modelos ni se habilitó el modo.
- **Próximo paso:** revisión humana de D098 y del perfil antes de cualquier
  activación; no crear ni aprobar el perfil automáticamente.

### 2026-11-16 — INTEGRATED-APPLICATION-COMPOSE-01

- **Compose:** comando autónomo, loopback 18085, API interna, imágenes app propias,
  datos/modelos read-only y estado SQLite persistente.
- **Frontend:** MapLibre principal montado, E0-E3 incremental, PMTiles local, 3D
  solo con `height` explícita, UI app-only y recovery por sesión/operation ID.
- **Backend:** policy application separada, cuotas globales/per-session, no refunds,
  una operación global, rutas científicas ausentes, GT/VLM/H38 prohibidos.
- **Validación:** backend 72 PASS; frontend 45 PASS +1 skip; build/Compose/Nginx;
  `APP_DISABLED_BROWSER_PASS`, `APP_FLOW_BROWSER_PASS` y SSE integration PASS.
- **Runtime:** stack pendiente activo en `127.0.0.1:18085`; readiness 503 esperado,
  cero POST de inferencia y cero modelos residentes.
- **Estado:** `APP_INTEGRATED_PENDING_D098_PROFILE_APPROVAL_AND_REAL_GPU_TEST`.
- **Próximo paso:** aprobar D098/perfil concreto; no activar inferencia ni VLM
  automáticamente.

### 2026-11-16 — FREETEXT-APPLICATION-D098-APPROVAL-01

- **Aprobación:** D098 aceptada expresamente por el operador.
- **Perfil:** `freetext-application-pgx-20261116-v1`, 90 días, sesiones
  acumuladas ilimitadas, una abierta, máximos 4 Qwen/4 CT2L/3 preguntas,
  cero retries y retención hasta revisión del TFG.
- **Restricciones:** loopback/SSH, GPU secuencial, sin GT, VLM, referencias ni
  H38-H61; ninguna inferencia al arrancar Compose.
- **Separación:** core application con stop temprano explícito; core científico
  original sin cambios.
- **Autorización de prueba:** una sesión GPU real E0-E3 como máximo.
- **Estado:** `APP_INTEGRATED_D098_APPROVED_PENDING_REAL_GPU_TEST`.

### 2026-11-16 — FREETEXT-APPLICATION-GPU-SMOKE-01

- **Sesión:** `freetext-application-7cf633c5-bf33-4acf-9aa7-a0841e0c8c19`.
- **Resultado:** fallo E0 `runtime_error_no_retry`; sin ranking, pregunta o carga
  de Qwen/CT2L.
- **Causa:** `URLError` al consultar Ollama desde la red interna; GPU, memoria,
  PSI y vmstat estaban limpios.
- **Cuota:** reserva E0 conservada; cero retries y cero refunds.
- **Corrección CPU/config:** sidecar allowlist `resource-monitor` para `/api/ps`,
  healthy antes de API; no se repitió inferencia.
- **Perfil posterior:** app `c4fef72d…`, core application `80a13a5d…`, executor
  `d5a003a3…`, expiración `2027-02-14T16:56:53Z`.
- **Estado:** `APP_INTEGRATED_D098_APPROVED_GPU_PREFLIGHT_FAILED_NO_RETRY`.
- **Próximo paso:** autorización nueva antes de otro smoke GPU automatizado; el
  uso interactivo del operador permanece autorizado por D098.
- **Validación final CPU/contratos:** 79 backend PASS; frontend 45 PASS +1 skip;
  browser app fake PASS; Compose/py_compile/diff PASS; revisión final 0 blockers.

### 2026-11-16 — INTEGRATED-APP-UX-PERFORMANCE-01

- **Infraestructura:** `atlas-mvp` y `atlas-historical-view` detenidos con
  `compose stop`; contenedores, redes, imágenes, sesiones, volúmenes y evidencia
  conservados. La app principal publica solo `127.0.0.1:8080`.
- **Diagnóstico real:** E0 134,813 s; Qwen 119,296 s (3,046 s generación,
  ~93 s carga); CT2L 15,491 s. Top-10 y pregunta existían en backend.
- **Frontend:** recovery SSE de sesiones activas, errores visibles, nueva búsqueda
  terminal, operation ID segura, mapa dominante, sidebar/drawer responsive y
  conservación del último ranking válido.
- **MapLibre:** D099 aplica `height`, niveles ×3 m y fallback 9 m solo en estilo;
  Chromium observó 4.800 extrusiones y 8.031 features fuente en la cámara final;
  el recuento depende del encuadre y no es un censo.
- **Validación:** 48 frontend PASS +1 skip, 79 backend/regresión PASS,
  `APP_FLOW_BROWSER_PASS`, sesión real Top-10/pregunta PASS y cero POST.
- **Bloqueo:** modelos residentes requieren cambiar backend, regenerar perfil D098
  y decidir el tratamiento de la sesión abierta `freetext-application-599d…`.
- **Próximo paso:** decisión humana sobre preservar la sesión o regenerar perfil;
  no ejecutar otra inferencia automáticamente.

### 2026-11-16 — FREETEXT-APPLICATION-RESIDENT-V2-PREPARATION-01

- **Sesión v1:** archivada byte-exacta con manifest `a06e6401…`; original marcado
  `unknown/runtime_identity_superseded_no_retry`, ranking E0 y eventos conservados.
- **D098 v2:** perfil `freetext-application-pgx-20261116-v2`, versión 2.0.0,
  lifecycle residente secuencial lazy y vigencia hasta `2027-02-14T18:34:52Z`.
- **Runtime:** una carga física lazy por modelo, dos preflights independientes,
  un único `ModelGate` global, lock residente y cierre best-effort.
- **Inferencia:** no ejecutada para v2; viabilidad conjunta Qwen+CT2L pendiente de
  una futura prueba autorizada.
- **Perfil final v2:** executor `6f7adaab…`, readiness
  `resident-sequential-lazy-v1`, solo galería 50 m, cero POST/modelos al startup.
- **Validación:** 83 backend PASS; 48 frontend PASS +1 skip; browser fake E0-E3
  PASS; Compose/py_compile PASS.

### 2026-11-16 — FREETEXT-APPLICATION-SSE-BOUNDARIES-01

- **Defecto:** el frontend cerraba SSE ante `E0_qwen: completed`, antes de CT2L y
  del límite global E0 `waiting_user`.
- **Corrección:** clasificación explícita componente/sesión, reconexión por cursor,
  guards de generación/session ID y doble reconciliación ante carrera terminal.
- **Pruebas:** 50 frontend PASS +1 skip; app browser reload durante E0/E2 y E0-E3
  PASS; Nginx desconexión/replay PASS; fallo E1 conserva Top-10 E0.
- **Despliegue:** solo frontend recreado; API ID/start time y sesión/hash intactos,
  contador POST 2→2, ninguna inferencia nueva.
- **Estado real:** sesión v2 terminó posteriormente `failed` en E1 Qwen por una
  respuesta externa; frontend final recupera E0 y muestra el fallo sin responder.

### 2026-11-16 — INTEGRATED-APP-PROFESSIONAL-UX-01

- **Diseño:** mapa dominante 70 %, panel derecho DialogueVPR, ranking compacto y
  bottom sheet móvil; sistema visual documentado sin dependencias nuevas.
- **Modal:** `<dialog>` bloqueante, focus trap, Escape/backdrop desactivados,
  estados reales Qwen/CT2L/persistencia y cierre global seguro.
- **Chat:** composer autoajustable, Enter/Shift+Enter, borrador durable, pregunta
  N/3, scroll independiente y último ranking válido ante fallo.
- **Validación:** 50 frontend PASS +1 skip; APP_FLOW, Nginx SSE y diseño responsive
  Chromium PASS; capturas fake versionadas, sin inferencia GPU.
- **E1 real:** Qwen cache hit y generación 3,677 s; fallo exacto post-generación
  `ValueError: salida FreeText rechazada por validación`; CT2L E1 no ejecutado.
- **Bloqueo:** output/validation issues rechazados no se persistían; propuesta de
  sidecar diagnóstico pendiente de aprobación antes de cambiar runtime/D098.

### 2026-11-16 — FREETEXT-FAILURE-MODES-AUDIT-01

- **Auditoría:** rutas `failed/unknown`, reservas, persistencia, Qwen, CT2L,
  ModelGate, SSE y recovery inventariadas.
- **Causa intermitente demostrada:** validación post-Qwen en E1/E3; existen otras
  sesiones v2 E3 completadas, por lo que no es un fallo global de residencia.
- **Propuesta:** validador específico y sidecar de rechazo diseñados, pero no
  conservados en código tras revisión de alcance/privacidad; cero GPU.
- **Frontend:** mensajes de validación/CT2L/unknown contextuales; último ranking y
  acción Nueva búsqueda conservados. Desplegado solo frontend, API no reiniciada.
- **Decisión:** D100 permanece `PROPUESTA`; runtime autorizado restaurado byte a
  byte, D098 no regenerado. Requiere aprobación de alcance y retención.

### 2026-11-16 — DIALOGUEVPR-SCIENTIFIC-AUDIT-01

- **Implementación real:** selector propio determinista sobre Top-20, clusters 75 m
  y evidencia F3; DQ-pilot no implementado; Qwen no selecciona preguntas.
- **Adaptatividad CPU:** ranking distinto cambia intención; scores reescalados sin
  cambio de orden no; familias usadas se bloquean; shared feature produce stop.
- **Naturalidad:** estudio determinista bajo `research/`, no importado ni desplegado;
  7 tests nuevos de auditoría/wording y 43 regresiones relacionadas dentro de un
  comando de 50 PASS, sin GPU y sin tocar sesión activa.
- **Limitaciones:** utilidad heurística, unión de features por cluster, ausencia F3
  unknown, sin entropía/visibilidad/parser semántico o convergencia.
- **Decisión:** D101 `PROPUESTA`; no cambia policy, preguntas reales ni D098.

### 2026-11-16 — DIALOGUEVPR-VISUAL-GENERATIVE-OFFLINE-01

- **Objetivo:** preparar la sustitución futura del selector determinista por
  Qwen3-VL-8B como generador visual `ASK/STOP`, priorizando DialogueVPR y sin
  iniciar reranking final u OSM.
- **Implementación:** policy/perfil deshabilitados, cuatro schemas, builder
  Top-20→6 candidatos→máximo 8 imágenes cacheadas, interpretación de respuestas,
  validación grounded/no repetición, preparador y worker multiimagen fail-closed.
- **Aislamiento:** código científico nuevo bajo `research/` y `scripts/`; no se
  modificó `src/tfg_phase0/`, `backend/atlas_api`, D098, D100 o D101. H38-H61,
  red, descargas, GT, modelos y contenedores no se utilizaron.
- **Frontend:** estados futuros honestos, historial de rankings, parada explicada
  y accesos rápidos literales; no desplegado y sin semántica de parada nueva.
- **Validación:** 11 tests nuevos PASS; selección Python 62 PASS +6 subtests;
  regresión final Python 67 PASS +6 subtests; frontend 53 PASS +1 skip; build
  Vite y py_compile PASS. Browser app-flow bloqueado porque `/usr/bin/chromium`
  no existe en el host; no se recrearon contenedores. Cero GPU.
- **Estado:** `IMPLEMENTED_OFFLINE`, `TESTED_FIXTURES`,
  `PENDING_REAL_MODEL_AUTHORIZATION`, `NOT_RUNTIME_INTEGRATED`. D102 permanece
  `PROPUESTA`; DialogueVPR Fase 1 no está completada.
- **Sesión activa:** `freetext-application-db8358ac-559c-441d-a0a0-a3cba6362c41`
  verificada `waiting_user` en E2/pregunta 3 y no modificada.
- **Próximo paso:** aprobar o rechazar D102 y un smoke aislado de una carga/una
  inferencia Qwen3-VL-8B sobre fixture development no sellada, con cero retries.
  No iniciar Fase 2 automáticamente.

### 2026-11-16 — D102-QWEN3-VL-ISOLATED-SMOKE-01

- **Autorización:** D102 aprobada exclusivamente para una carga y una inferencia
  máxima Qwen3-VL-8B, cero retries, sin red, GT, descargas o H38-H61.
- **Fixture:** ranking development exhaustivo sin GT; panel Top-20→6 candidatos,
  8 imágenes Mapillary cacheadas y 6/6 candidatos con cobertura geométrica.
- **Perfil:** `d102-qwen3-vl-8b-isolated-smoke-20261116-v1`, hash-bound a policy,
  worker, snapshot, inventario y manifest de caché.
- **Recursos:** gate de cinco muestras PASS; API D098 única residente, Ollama
  vacío, PSI 0 y 76,59-76,62 GB disponibles. Pesos cargados una vez en ~87 s.
- **Resultado:** cero llamadas a `model.generate()`. Fallo post-carga por
  incompatibilidad LMFE 0.11.3/Transformers 5.9.0. Fallback terminal
  `STOP/OUTPUT_INVALID`, no generado por el modelo. Cero retry.
- **Métricas no disponibles:** inferencia, tokens y pico CUDA del worker no se
  persistieron porque el fallo ocurrió antes de generación.
- **Integridad:** D098, SSE y contenedores sin cambios; sesión activa conservada
  `waiting_user`, E2/pregunta 3, mismo SHA. H38-H61 intacto.
- **Estado:** `MODEL_LOADED`, `REAL_GENERATION_NOT_REACHED`,
  `SMOKE_AUTHORIZATION_CONSUMED`, `DIALOGUEVPR_PHASE1_BLOCKED`.
- **Próximo paso:** proponer una corrección CPU versionada para compatibilidad
  LMFE/Transformers y solicitar una autorización nueva de smoke. No integrar E0-E3
  ni iniciar Fase 2 automáticamente.

### 2026-11-16 — D102-LMFE-TRANSFORMERS-COMPAT-02

- **Causa raíz:** LMFE 0.11.3 importa un alias retirado de Transformers 5.9.0;
  el schema real reveló además incompatibilidad LMFE con `const: []`.
- **Corrección:** alias process-local verificado contra la clase canónica y
  `candidate_contrast` vacío expresado como array con `maxItems=0`. No se
  modificaron paquetes, `src/tfg_phase0` o backend.
- **Pruebas:** tokenizer Qwen real, schema ASK/STOP, replay STOP completo y
  `generate()` CPU de Transformers 5.9 con callback real: 18 PASS. Diez tests
  fail-closed aplicables PASS; dos históricos requieren un raw I01 ausente.
- **Policy:** 0.2.0. Perfil nuevo liga compatibilidad, dependencias, fixture,
  worker, policy, modelo, inventario y caché.
- **Perfil:** `d102-qwen3-vl-8b-isolated-smoke-compat-20261116-v2`, estado
  `PENDING_OPERATOR_AUTHORIZATION`, GPU deshabilitada; validate-only devuelve
  `POLICY_BLOCKED`.
- **Integridad:** cero GPU/modelos en este incremento, D098 y sesión activa
  intactos; H38-H61 no abierto. No se inició reranking u OSM.
- **Próximo paso:** autorización expresa para una carga/una inferencia, cero
  retries, tras gate de recursos. No ejecutar automáticamente.

### 2026-11-16 — D102-QWEN3-VL-ISOLATED-SMOKE-V2-03

- **Autorización:** una carga y una inferencia máxima con perfil compat v2; cero
  retries, red, descargas, GT o H38-H61.
- **Gate:** PASS; único proceso D098, Ollama vacío, PSI 0 y 76,62-76,64 GB de RAM
  disponible. Swap casi llena sin presión activa observada.
- **Ejecución:** 750 tensores cargados una vez en ~91 s. Una llamada a
  `model.generate()` comenzó y no terminó dentro del timeout de 90 s.
- **Resultado:** fallback determinista `STOP/WORKER_TIMEOUT`; no es salida ni
  abstención Qwen3-VL. Sin pregunta, tokens finales o pico CUDA persistido. Cero
  retry.
- **Integridad:** D098, SSE y contenedores intactos; sesión activa conserva estado
  y SHA; H38-H61 cerrado. Reranking/OSM no iniciados.
- **Decisión:** D103 acepta FreeText-v1 como única base del futuro diálogo visual;
  no se crea pipeline paralelo.
- **Estado:** `MODEL_GENERATE_STARTED`, `REAL_GENERATION_TIMED_OUT`,
  `SMOKE_V2_AUTHORIZATION_CONSUMED`, `DIALOGUEVPR_PHASE1_NOT_VALIDATED`.
- **Próximo paso:** diseñar un incremento de rendimiento/telemetría y solicitar
  autorización separada antes de otra inferencia. No integrar automáticamente.

### 2026-11-16 — D104-VISUAL-QUESTION-LATENCY-PREPARATION-01

- **Instrumentación:** sidecar atómico incremental con etapas, tokens visuales,
  primer callback/token, throughput, LMFE, memoria y timeout; no persiste texto o
  IDs de tokens.
- **Perfil CPU:** 8 imágenes producen 5.632 tokens visuales/6.139 totales; 4
  imágenes 2.816/3.054. Decode y processor CPU <100 ms.
- **LMFE:** STOP completo ~233 ms; ASK canónico detecta limitación de token
  contextual al cerrar string/campo. Schema estricto preservado.
- **Optimización:** 4 candidatos/4 imágenes, prompt compacto 840 chars, 238 tokens
  text/control y máximo 256 nuevos. Panel 6/8 conservado como referencia.
- **Pruebas:** 8 telemetría PASS; regresión visual/FreeText 51 PASS. Cero GPU.
- **Perfil:** `d104-qwen3-vl-8b-latency-smoke-20261116-v1`, pendiente, GPU
  deshabilitada y hash-bound a plan, worker, telemetría, fixture y dependencias.
- **Integridad:** D098/FreeText-v1, sesión y H38-H61 intactos; no se inició VLM
  final, OSM o DQ-Pilot.
- **Próximo paso:** autorización expresa para una inferencia D104 instrumentada;
  no ejecutar automáticamente.

### 2026-11-16 — D104-LATENCY-SMOKE-02

- **Gate:** PASS; proceso D098 único, Ollama vacío, PSI 0 y 76,63-76,68 GB
  disponibles.
- **Ejecución:** una carga Qwen3-VL completada en 96,28 s; 4 imágenes decodificadas
  en 25,19 ms. `model.generate()` no se invocó.
- **Fallo:** `SizeDict` no serializable al checkpoint incremental de
  `multimodal_processing`; tampoco pudo persistirse la rama terminal. Cero retry.
- **Recursos:** 17.534.319.104 B CUDA asignada y 17.536.385.024 B reservada tras
  carga; RAM disponible 58.037.059.584 B.
- **Resultado:** fallo técnico, sin ASK, STOP, fallback o timeout persistido.
- **Corrección CPU:** normalización JSON añadida y probada; cambia identidad, por
  lo que el perfil consumido no se reutiliza.
- **Integridad:** D098, sesión, contenedores y H38-H61 intactos; fases posteriores
  no iniciadas.
- **Próximo paso:** regenerar perfil y solicitar autorización nueva solo si se
  decide otro smoke. No ejecutar automáticamente.

### 2026-11-16 — D104-WORKER-HARDENING-03

- **Normalización:** adaptadores explícitos para JSON/SizeDict/NumPy/Torch;
  desconocidos, ciclos, NaN y tensors no escalares fallan cerrado.
- **Persistencia:** temporales únicos, 0600, fsync archivo/directorio, replace,
  verificación SHA y estado de commit; sidecar de emergencia conserva causa.
- **Semántica:** éxito requiere response + telemetría completed + commit. Running
  nunca es éxito; reconciliación solo con owner muerto o autorización explícita.
- **Tests:** siete etapas, telemetría/respuesta, interrupción y metadata real;
  70 PASS más 10 LMFE aplicables. Cero GPU.
- **Perfil:** `d104-qwen3-vl-8b-hardened-smoke-20261116-v2`, pendiente y GPU
  deshabilitada; fixture 4 candidatos/4 imágenes preservada.
- **Integridad:** D098, D103/FreeText-v1, sesión y H38-H61 intactos; DQ-Pilot,
  VLM final y OSM no iniciados.
- **Próximo paso:** autorización expresa separada para una única ejecución GPU;
  no ejecutar automáticamente.

### 2026-11-16 — D104-HARDENED-GPU-SMOKE-04

- **Gate:** PASS; D098 único, Ollama vacío, PSI 0 y 76,59-76,64 GB disponibles.
- **Ejecución:** una carga (92,99 s) y una llamada `generate`; 3.224 tokens de
  entrada, 2.816 visuales y 256 de salida observados. Cero retry.
- **Latencia:** primer callback/token 2,25/2,26 s; generación 46,43 s; LMFE 30,17
  s acumulados (256 calls), coste material. Prefill no dominante en esta sonda.
- **Resultado:** JSON truncado al máximo de 256 tokens; `JSONDecodeError` en
  validación. Fallback `STOP/OUTPUT_INVALID`, no decisión del modelo. Sin commit.
- **Memoria:** pico CUDA 18.577.554.944 B asignada y 18.922.602.496 B reservada.
- **Persistencia:** response, telemetría failed y emergency sidecar íntegros; causa
  primaria preservada. Commit ausente correctamente.
- **Integridad:** D098, D103/FreeText-v1, sesión y H38-H61 intactos; fases
  posteriores no iniciadas.
- **Próximo paso:** optimización CPU del schema/decoder antes de solicitar otra
  inferencia. No integrar automáticamente.

### 2026-11-16 — D105-COMPACT-CONTRACT-PREPARATION-01

- **Auditoría:** D104 emitía ocho campos, nesting y texto redundante; validación
  no ligaba imágenes a slots y worker ignoraba prompt compacto hash-bound.
- **D105:** ASK `a/q/c/i`, STOP `a/r`; aliases C1-C4/I1-I4 allowlisted y mapa
  persistido. Host materializa versiones, free_text e IDs resueltos.
- **Tokens:** STOP 9; ASK mínimo/típico/máximo 40/54/69. Presupuesto propuesto 128.
- **Decoder:** LMFE rechaza las tres secuencias ASK; XGrammar 0.2.1 acepta ASK y
  STOP, EOS y tokens entre campos, con ~27-46 ms callback total ASK en CPU.
- **Validación:** XGrammar + json.loads + Draft 2020-12 + semántica slot-imagen.
  No se relaja fail-closed.
- **Perfil:** `d105-qwen3-vl-8b-compact-smoke-20261116-v1`, pendiente y GPU
  deshabilitada; fixture 4/4 sin GT/H38-H61.
- **Integridad:** D098, D103/FreeText-v1 y sesión intactos; fases posteriores no
  iniciadas.
- **Próximo paso:** autorización expresa para un único smoke D105; no ejecutar
  automáticamente.

### 2026-11-17 — D105-COMPACT-XGRAMMAR-SMOKE-02

- **Gate:** PASS; D098 único, Ollama vacío, PSI 0 y 77,51-77,55 GB disponibles.
- **Ejecución:** una carga (92,75 s), una generación de 49 tokens en 7,26 s y
  XGrammar 2,93 s acumulados. Cero retries.
- **Formal:** JSON completo, XGrammar y Draft PASS; sin truncamiento/timeout.
- **Semántica:** ASK candidato rechazado por ausencia de unknown/unobservable.
  Grounding visual no evaluado; no se persiste raw inválido.
- **Resultado:** fallback `STOP/OUTPUT_INVALID`, telemetría failed y emergency
  sidecar; commit ausente. No es decisión visual válida.
- **Rendimiento:** D105 reduce 256→49 tokens y 46,43→7,26 s frente a D104.
- **Integridad:** D098, D103/FreeText-v1, sesión y H38-H61 intactos; fases
  posteriores no iniciadas.
- **Próximo paso:** contrato CPU que garantice vía unknown/unobservable sin
  convertir la intención visual en selector determinista. No integrar todavía.

### 2026-11-17 — D106-HOST-UNCERTAINTY-PREPARATION-01

- **Diagnóstico:** D105 falló exclusivamente por ausencia de cláusula de
  incertidumbre tras JSON/XGrammar/Draft válidos.
- **Policy:** modelo genera core libre; host añade cláusula fija versionada sin
  cambiar intención, rasgo, slots, imágenes o relaciones.
- **Validación:** core interrogativo 12-120, final ≤180, grounding slot-imagen,
  IDs/coordenadas, repetición sobre cores y materialización hash-bound.
- **Tokens:** STOP 9; ASK min/típico/máximo 32/35/46; presupuesto 96. Prompt 190
  tokens; gramática ~6,76 MB.
- **Pruebas:** D106/D105/D104/FreeText 95 PASS más 10 LMFE aplicables. Cero GPU.
- **Perfil:** `d106-qwen3-vl-8b-uncertainty-smoke-20261117-v1`, pendiente y GPU
  deshabilitada. Worker real aún bloqueado en este incremento CPU.
- **Integridad:** D098, D103/FreeText-v1, sesión y H38-H61 intactos; fases
  posteriores no iniciadas.
- **Próximo paso:** completar y congelar ruta GPU D106, ejecutar regresión CPU y
  solicitar autorización separada. No ejecutar automáticamente.

### 2026-11-17 — D1061-GPU-WORKER-PREPARATION-01

- **Worker:** ruta GPU completa reutilizando primitivas endurecidas D105 sin
  modificar D105 histórico; XGrammar, 4 imágenes, BF16/SDPA, 96 tokens y timeout
  90 s.
- **Terminal:** materialize D106 para ASK/STOP, response, telemetry, diagnostic y
  commit; fallback/emergency sin commit. Output-root previo se rechaza.
- **Diagnóstico:** raw local 0600, hash completo, truncamiento explícito y estados
  JSON/Draft/semántica; nunca se expone a usuario.
- **Pruebas:** ASK/STOP y fallos integrales con dobles CPU; 109 PASS más 10 LMFE
  aplicables. Cero GPU.
- **Perfil:** `d1061-qwen3-vl-8b-uncertainty-smoke-20261117-v1`, pendiente y GPU
  deshabilitada; perfil D106 anterior preservado.
- **Integridad:** D098, D103/FreeText-v1, sesión y H38-H61 intactos; no DQ-Pilot,
  reranking u OSM.
- **Próximo paso:** autorización explícita independiente para un smoke D106.1;
  no ejecutar automáticamente.

### 2026-11-17 — D1061-GPU-SMOKE-02

- **Resultado:** primer ASK técnico válido, EOS 39/96 tokens, commit coherente y
  validaciones automáticas PASS.
- **Pregunta:** «¿Dónde está el paso de cebra en la imagen?» + cláusula host.
- **Rendimiento:** carga 90,79 s; generación 6,37 s; XGrammar 2,44 s; total 98,12
  s; pico CUDA 18,53/18,68 GB.
- **Grounding:** refs C1/C2 e I1/I2 válidas; contenido visual pendiente de revisión
  humana. Formulación «en la imagen» no apta para UX final.
- **Integridad:** D098, D103, sesión y H38-H61 intactos; cero retries.
- **Estado:** `TECHNICAL_ASK_VALID`, `VISUAL_GROUNDING_PENDING_HUMAN_REVIEW`,
  `NOT_RUNTIME_INTEGRATED`.
- **Próximo paso:** validación CPU de deícticos y revisión humana de imágenes antes
  de proponer integración. No ejecutar automáticamente.

### 2026-11-17 — D107-QUESTION-QUALITY-AND-HUMAN-REVIEW-01

- **Auditoría:** ASK D106.1 formal/natural, pero «en la imagen» no apto para UX;
  grounding referencial PASS, visual/discriminación pendientes.
- **Policy:** ACCEPT/TRANSFORM/REJECT; transformación limitada a borrar un único
  locativo de medio y revalidar D106. Sin reescritura semántica.
- **Resultado textual:** TRANSFORM a «¿Dónde está el paso de cebra?», bloqueado por
  presuposición y revisión humana obligatoria; `publishable=false`.
- **Paquete:** I1/I2 byte-exactas, hashes, attribution y formulario ciego sin GT,
  scores o IDs reales. Estado `pending`; no hay resultado humano.
- **Pruebas:** referencias/variantes/internos/transformaciones/review package 19
  PASS. Cero GPU.
- **Integridad:** D098, D103/FreeText-v1, sesión y H38-H61 intactos.
- **Próximo paso:** revisión humana real del package; no integrar ni inferir
  automáticamente.

### 2026-11-17 — D1071-GROUNDING-CRITERIA-CORRECTION-01

- **Corrección:** presencia, ausencia verificable, no verificable, oclusión y
  contradicción separadas; ausencia no observable nunca penaliza.
- **Discriminación:** no exige presencia bilateral; admite presencia/ausencia
  fiable, relación/atributo distinto o contradicción fiable. Presencia compartida
  no basta.
- **Pregunta:** clasificada como `spatial_location`; aceptar exige relación
  observable y respondibilidad in situ, sin convertirla a presencia/ausencia.
- **Paquete:** derivado aditivo D107.1 con I1/I2 byte-exactas, padre/hash D107 y
  formulario pendiente. D107 histórico sin cambios.
- **Pruebas:** combinaciones visuales y regresión histórica 11 PASS; paquete
  `pending`, sin revisión humana.
- **Integridad:** D098, D103/FreeText-v1, sesión y H38-H61 intactos. Cero GPU.
- **Próximo paso:** completar revisión humana D107.1; no inferir ni integrar.

### 2026-11-17 — D1071-HUMAN-GROUNDING-REVIEW-02

- **Revisor:** `autor-tfg`; confirmación explícita y UTC registrada.
- **I1:** no muestra marcas en superficie visible, pero queda `unverifiable`; no
  se declara ausencia fuera de campo.
- **I2:** paso visible y fiable en primer plano fotográfico; relación in situ no
  demostrada.
- **Resultado:** discriminación `unsupported`, evidencia `insufficient`,
  respondibilidad `uncertain`, presuposición `fail`, decisión `reject`.
- **Validación:** schema y validador D107.1 PASS; review SHA `42aa40ad...bc107`.
- **Integridad:** D106.1 y paquete D107 original conservan hashes; cero GPU/GT.
- **Próximo paso:** revisar en CPU panel/prompt/criterios antes de otro experimento;
  no integrar automáticamente.

### 2026-11-17 — D108-VISUAL-EVIDENCE-AND-QUESTION-AUDIT-01

- **Auditoría:** reconstruidos cuatro candidatos, cuatro imágenes, asociaciones,
  cobertura, prioridad geométrica, prompt, aliases y coste D106.1; hechos
  separados de hipótesis causales.
- **Diagnóstico:** cobertura 4/4 era cobertura geométrica, no suficiencia visual;
  tres cámaras exteriores, FOV hipotético, una vista por candidato y ningún gate
  previo de contraste, presuposición o respondibilidad in situ.
- **Límite visual:** esta sesión no pudo inspeccionar píxeles; solo se adoptan como
  hechos visuales las observaciones humanas D107.1 de I1/I2. I3/I4 y solapamiento
  del panel completo quedan no auditados.
- **Estrategia:** cinco variantes controladas más baseline, con pregunta/respuesta
  libres, STOP y métricas D107.1; multivista se pospone hasta justificar utilidad
  frente a 2.816/5.632 tokens visuales medidos para cuatro/ocho imágenes.
- **DQ-Pilot:** arquitectura oficial comprobada en DlgPR `61f101c...`; Qwen2.5-VL
  SFT+GRPO, Top-4 imágenes CMPL, `<think>/<question>`, cinco rondas sin STOP y
  testigo sintético sobre caption. Se separan reproducción y transferencia Madrid.
- **Integridad:** cero GPU, modelos o descargas; D098, FreeText-v1, sesión,
  reranker, OSM y H38-H61 fuera del alcance. Artefactos D106.1-D107.1 preservados.
- **Validación CPU:** 119 tests D102-D107.1 PASS; `py_compile` y
  `git diff --check` PASS. Los siete hashes históricos verificados coinciden.
- **Runtime:** tres contenedores `atlas-app` healthy; health live/ready PASS. La
  sesión activa conserva `waiting_user`, E2, pregunta 3 y SHA `7e0d6878...12da`.
- **Evidencia:**
  [D108_VISUAL_EVIDENCE_AND_QUESTION_STRATEGY_AUDIT.md](D108_VISUAL_EVIDENCE_AND_QUESTION_STRATEGY_AUDIT.md).
- **Estado:** `AUDITED_CPU_DOCUMENTAL`, `NEXT_PILOT_NOT_AUTHORIZED`, D108
  `PROPUESTA`.
- **Próximo paso:** escoger expresamente una variante primaria y preparar paneles
  development y revisión ciega; no ejecutar inferencias ni integrar.

### 2026-11-17 — D109-QUESTIONER-COMPARATIVE-PILOT-FREEZE-01

- **Freeze:** baseline D106.1/V0 y V1 orientada al entorno; V2-V5 reservadas.
  Pregunta y respuesta libres, misma cláusula host y cero templates prefijados.
- **Paneles:** ocho consultas development H26/H27/H28/H29/H31/H33/H36/H37,
  selección D106.1 reproducida desde baseline CT2L, catálogo e inventario hashados;
  4 candidatos/4 imágenes por panel, 32 slots y 18 imágenes únicas.
- **Calidad de entrada:** 19 cámaras dentro de celda, 11 exteriores compatibles y
  2 asociaciones ambiguas; `quality_score` 0,195-0,892. Diversidad visual no
  revisada; estos límites permanecen en el denominador.
- **Paquete:** `d109-package-sha256-6b7f5265...67530`, estado
  `prepared_awaiting_authorization_and_outputs`, 16 outputs planificados y cero
  presentes.
- **Revisión:** schemas/plantilla para doble revisión ciega, evaluación absoluta
  antes de preferencia pareada y separación ASK/model STOP/fallback técnico.
- **DQ-Pilot:** viabilidad documental separada; pesos no descargados, benchmark
  oficial no confundido con transferencia Madrid.
- **Validación:** regeneración byte-exacta PASS; 126 tests D102-D109 PASS;
  `py_compile` y `git diff --check` PASS. Hash de archivo del paquete
  `31c0b027...de54f`; hashes D106.1-D107.1 históricos coinciden.
- **Runtime:** tres contenedores healthy, health live/ready PASS; sesión activa
  conserva `waiting_user`, E2, pregunta 3 y SHA `7e0d6878...12da`.
- **Integridad:** cero GPU/modelos/descargas/GT/H38-H61; D098, D103/FreeText-v1,
  sesión, reranker, OSM y despliegue intactos.
- **Evidencia:**
  [D109_QUESTIONER_COMPARATIVE_PILOT_PROTOCOL.md](D109_QUESTIONER_COMPARATIVE_PILOT_PROTOCOL.md),
  `config/dialogue_visual_questioner_pilot_d109_v1.json` y paquete local D109.
- **Estado:** `PREPARED_NOT_AUTHORIZED`, D109 `PROPUESTA`.
- **Próximo paso:** revisar y, solo mediante aprobación expresa independiente,
  autorizar una carga y 16 inferencias V0/V1. No ejecutar automáticamente.

### 2026-11-17 — D110-MAPILLARY-CELL-COVERAGE-QUALITY-AUDIT-01

- **Selector auditado:** metadata-only/cache-first; radio por distancia a
  superficie, FOV 90 grados hipotético, primera vista greedy y diversidad de
  secuencia inactiva en D109 4/4/1. Sin blur, exposición, oclusión, relevancia o
  deduplicación perceptual en selección.
- **Inventario CPU:** 32 slots/18 candidatos, 7.070 asociaciones inventariadas,
  1.619 cacheadas y 683 imágenes únicas cacheadas auditadas; cero descargas.
- **Cobertura:** 19/32 slots y 12/18 candidatos con interior cacheada; capacidad
  nominal 1/2/3 vistas 30/27/23 slots. Dos slots solo tienen evidencia cacheada
  ambigua/incompatible bajo el contexto geométrico estricto.
- **Calidad:** 0/18 seleccionadas con warnings CPU; una alternativa cacheada con
  warning de dimensión. Cero pares dHash <=6 entre las 18 seleccionadas. Estos
  screenings no son decisiones humanas.
- **Policy propuesta:** interior estricto revisado, exterior compatible revisado
  y abstención por evidencia insuficiente; seis dimensiones separadas y matching
  global de imágenes compartidas. No implementada.
- **Multivista:** comparar posteriormente 1 frente a hasta 2 vistas; 3 reservada.
  Coste visual aproximado 1x/2x/3x, pendiente de profiling.
- **Artefacto:** `/tmp/opencode/d110-mapillary-cell-coverage-audit-v1/audit.json`,
  ID `d110-audit-sha256-c8a1e192...cd3a3`, SHA `b29032ba...b795a`.
- **Validación:** regeneración byte-exacta PASS; 130 tests y 4 subtests de
  geometría/Mapillary/calidad/D102-D109 PASS; `py_compile` y `git diff --check`
  PASS. Hashes D106.1-D109 coinciden.
- **Runtime:** tres contenedores healthy, health live/ready PASS; sesión activa
  conserva `waiting_user`, E2, pregunta 3 y SHA `7e0d6878...12da`.
- **Integridad:** D109 V0/V1 y sus 32 slots intactos; cero GPU, VLM, red,
  descargas, GT, H38-H61, DQ-Pilot, reranking, integración o despliegue.
- **Evidencia:**
  [D110_MAPILLARY_CELL_COVERAGE_AND_QUALITY_AUDIT.md](D110_MAPILLARY_CELL_COVERAGE_AND_QUALITY_AUDIT.md).
- **Estado:** `AUDITED_CPU`, `SELECTOR_NOT_IMPLEMENTED`, D110 `PROPUESTA`.
- **Próximo paso:** autorizar, si se desea, una revisión humana ciega de vistas
  D109 y hasta dos alternativas cacheadas por candidato; no ejecutar inferencia.

### 2026-11-17 — D111-MAPILLARY-EVIDENCE-REVIEW-PACKAGE-01

- **Paquete:** 18 candidatos, 18 originales D109 y 32 alternativas cache-only;
  50 imágenes únicas, 16 candidatos con dos alternativas y 2 sin alternativas.
- **Selección:** ámbito fijo 18 celdas, 15 alternativas interiores y 17 exteriores
  compatibles únicas; originales preservadas aunque no superen policy estricta.
- **Cegado:** fase 1 física sin IDs reales, roles, ranks, geometría, secuencia o
  scores; cero fugas detectadas. Fase 2 requiere compromiso SHA-256 de fase 1.
- **Interfaces:** HTML local responsive con ampliación, calidad, relevancia,
  representatividad, complementariedad, geometría y export JSON. Cero decisiones
  humanas precargadas.
- **Simulación provisional:** S0/S1/S2/S3 cubren 18/11/16/16 candidatos; 18/11/16/32
  vistas; estado `provisional_mechanical_no_human_acceptance`.
- **Coste:** 6.342.781 B de imágenes por fase, 12.931.475 B paquete total; tokens
  estimados 2.816 para S0-S2 y 5.632 para S3 por panel completo.
- **Identidad:** package `d111-package-sha256-38d13ebd...a52b28`, archivo
  `a9bb32f4...a78c`; simulación `8a4a9637...df19`.
- **Validación:** reconstrucción byte-exacta PASS; validador de paquete PASS con
  cero fugas; 138 tests y 4 subtests PASS; JS de ambas interfaces parsea; carga
  HTTP local de HTML/fixtures/imagen PASS; `py_compile` y `git diff --check` PASS.
- **Runtime:** hashes D106.1-D110 coinciden; tres contenedores healthy y health
  live/ready PASS; sesión conserva `waiting_user`, E2, pregunta 3 y SHA
  `7e0d6878...12da`.
- **Estado:** `PACKAGE_PREPARED`, `PENDING_HUMAN_REVIEW`,
  `SELECTOR_NOT_IMPLEMENTED`, D111 `PROPUESTA`.
- **Integridad:** D109/D110 y artefactos históricos sin cambios; cero GPU, VLM,
  red, descargas, GT, H38-H61, DQ-Pilot, reranking o despliegue.
- **Evidencia:**
  [D111_MAPILLARY_EVIDENCE_REVIEW_AND_SELECTOR_SIMULATION.md](D111_MAPILLARY_EVIDENCE_REVIEW_AND_SELECTOR_SIMULATION.md).
- **Próximo paso:** completar manualmente fase 1 y fase 2, validar y repetir la
  simulación humana; no implementar selector ni inferir automáticamente.

### 2026-11-17 — D111-PHASE1-HUMAN-REVIEW-VALIDATION-02

- **Entrada humana:** `d111-phase1-locked.json`, revisor `marcos`, SHA-256
  `f8f76c68...7eb84`; archivo original no modificado.
- **Completitud:** 18/18 candidatos, 50/50 vistas y 32/32 comparaciones de
  complementariedad; cero decisiones pendientes y cero reject/review sin motivo.
- **Integridad:** fixture correcto y compromiso interno
  `sha256:6b02ebf2...be1cb` recalculado exactamente.
- **Corrección contractual:** la UI entregada exportaba motivos humanos libres,
  mientras el schema inicial exigía códigos enumerados. Se corrigió solo el schema
  para aceptar strings no vacíos; no se normalizó ni editó ninguna valoración.
- **Validación:** schema y validador semántico PASS; resultado `valid_locked`;
  9 tests D111 PASS y `git diff --check` PASS.
- **Estado:** fase 1 válida y bloqueada; simulación definitiva no ejecutada.
- **Próximo paso:** importar el mismo JSON en fase 2 geométrica, completar y
  exportar `d111-phase2-reviewed.json`; no simular hasta validarlo.

### 2026-11-17 — D111-PHASE2-HUMAN-REVIEW-BLOCKED-03

- **Entrada:** fase 2 humana SHA-256 `eaede4f2...d5545b`, enlazada al compromiso
  correcto de fase 1; schema y cobertura exacta 18 candidatos/50 vistas PASS.
- **Bloqueo semántico:** `KF67767F51E` tiene 0 vistas `accept` (`review`,
  `reject`, `reject`) pero declara `coverage_status=accepted_multiview`; debe ser
  corregido manualmente o revisarse alguna decisión de vista por el revisor.
- **Validador:** reforzado para exigir coherencia entre número de vistas aceptadas
  y cobertura, y entre cambio real fase 1→2 y `changed_after_geometry`.
- **Integridad:** JSON humano no modificado; protegido 0444. Simulación definitiva
  no ejecutada y análisis/recomendación S0-S3 detenidos.
- **Próximo paso:** reexportar/corregir manualmente la fase 2 y volver a validar;
  no ejecutar simulación hasta PASS.

### 2026-11-17 — D111-FINAL-HUMAN-SIMULATION-04

- **Rectificación:** autorización expresa; único diff
  `/records/9/coverage_status`, fase 2 v1 `eaede4f2...d5545b` preservada y v2
  `6430e043...9e86f` validada. Reporte `2c439f98...21abd`.
- **Validación:** schema, compromiso, fixtures, 18 candidatos/50 vistas, flags de
  cambio, justificaciones y cobertura coherente PASS. Originales 0444 intactos.
- **Human review:** fase 1 41/4/5 accept/review/reject; fase 2 final 29/1/20.
  Cobertura final: 11 multivista, 2 single y 5 insuficientes.
- **Geometría:** interiores 25/27 accept; exteriores 4/23 accept. Exteriores
  aceptadas 2,65-14,97 m; rechazadas 18,07-97,25 m. Guard 15 m solo hipótesis.
- **Simulación alineada:** cobertura S0/S1/S2/S3 13/12/13/13; vistas
  13/12/13/14. S2 selecciona 13/13 acceptable y representative; S3 añade una
  segunda vista efectiva sin ganar cobertura.
- **Recomendación:** S2 jerárquica, una vista por defecto, exterior bajo gates,
  insuficiencia explícita y segunda vista adaptativa excepcional.
- **Artefactos:** simulación `1eefc5a0...19f50e`; análisis final
  `12ef2a67...df03e6`, ID `d111-analysis-sha256-2367f6b9...a76363`.
- **Verificación final:** simulación y análisis reproducidos byte-exactos; 140
  tests y 4 subtests PASS; `py_compile` y `git diff --check` PASS. Hashes
  D109-D111 y revisiones humanas coinciden.
- **Runtime:** tres contenedores healthy, health live/ready PASS; sesión activa
  conserva `waiting_user`, E2, pregunta 3 y SHA `7e0d6878...12da`.
- **Estado:** D111 `HUMAN_REVIEWED`, `VALIDATED`, `SIMULATED_CPU`;
  selector sigue `NOT_IMPLEMENTED`. D112 `PROPUESTA`.
- **Evidencia:**
  [D111_FINAL_HUMAN_REVIEW_AND_POLICY_DECISION.md](D111_FINAL_HUMAN_REVIEW_AND_POLICY_DECISION.md).
- **Próximo paso:** aprobar o rechazar D112 offline; no implementar ni inferir
  automáticamente.

### 2026-11-17 — D112-MAPILLARY-EVIDENCE-SELECTOR-V2-OFFLINE-01

- **Implementación:** core puro en `research/`, policy/schema/CLI y tests; sin
  tocar CT2L, FreeText-v1, backend o runtime. Una vista por defecto; segunda
  implementable pero deshabilitada.
- **Reglas:** interior estricta bajo gates externos; exterior única, orientada,
  sin warnings y <=15 m como guard development; missing/review/reject producen
  insuficiencia. `quality_score` solo desempata al final.
- **Matching:** bipartito global capacidad 1 por SHA, máxima cobertura y coste
  agregado mínimo; estable ante permutaciones y protege imágenes compartidas.
- **Resultado D111:** 13 selected, 5 insufficient, 11 interiores, 2 exteriores,
  0 secundarias; 20/32 slots. Todas las seleccionadas acceptable,
  representative y accept; geometría 10 supported/3 limited.
- **Comparación:** cobertura humana alineada D109/D112 13/13; D112 conserva 12
  originales, reemplaza una y explicita cinco insuficiencias. Sin annotations
  externas selecciona 0/18: no es quality gate automático.
- **Rendimiento:** core ~1,6 ms; CLI mediana 56,6 ms en 20 runs; un único run ID.
- **Tests:** 155 PASS +4 subtests; `py_compile` y `git diff --check` PASS.
- **Identidad:** run `mapillary-selector-v2-sha256-0005d457...83575`, comparison
  `d112-comparison-sha256-f71cb08c...4d177`.
- **Reproducibilidad:** dos materializaciones finales byte-exactas; result SHA
  `3148820a...31517`, comparison SHA `bbf8849d...fec56`. Latencia excluida de la
  identidad científica.
- **Runtime:** tres contenedores healthy, health live/ready PASS; sesión activa
  conserva `waiting_user`, E2, pregunta 3 y SHA `7e0d6878...12da`.
- **Estado:** `IMPLEMENTED_OFFLINE`, `TESTED_CPU`,
  `EVALUATED_DEVELOPMENT_WITH_HUMAN_SIGNALS`, `NOT_RUNTIME_INTEGRATED`.
- **Evidencia:** [D112_MAPILLARY_EVIDENCE_SELECTOR_V2.md](D112_MAPILLARY_EVIDENCE_SELECTOR_V2.md).
- **Próximo paso:** decidir un protocolo CPU de preparación del piloto D109+V1
  frente D112+V1 y la fuente de señales para imágenes nuevas; no ejecutar GPU ni
  integrar automáticamente.

### 2026-11-17 — D113-AUTOMATIC-VISUAL-SIGNAL-DESIGN-01

- **Auditoría:** screening CPU, geometría, SHA/dHash, diversidad, CLIP overlap,
  quality gate Qwen3-VL y campañas claims/pairwise inventariados con estado y
  límites. Quality gate general tiene cero runs reales.
- **Baseline CPU:** 50 vistas/18 candidatos D111; 44 positives y 6 negatives de
  calidad. Warnings D110 pasan 50/50 y producen 6 falsos pases (12 %, Wilson
  descriptivo 5,6-23,8 %), equivalentes a pass-all.
- **Metadata:** `quality_score` mediana 0,684 acceptable frente 0,195 limited,
  pero sin cutoff por ajuste retrospectivo y semántica no calibrada.
- **Arquitectura:** puerto de evaluator por dimensión, prediction schema,
  caché content-addressed, signal bundle y adapter D112; missing/abstain/error
  permanecen ineligible.
- **Plan:** D113.1 contratos/evaluación CPU; D113.2 smoke Qwen quality bajo nueva
  autorización; D113.3 relevance/representativeness separadas; D113.4 selector
  automático development.
- **Experimentos:** A D109/D112+V1, B reproducción DQ-Pilot, C questioners en
  Madrid y D signals humanas/automáticas especificados sin ejecución.
- **Artefacto:** `/tmp/opencode/d113-visual-signal-design/cpu-baselines.json`, ID
  `d113-cpu-report-sha256-0afd5527...1085e`, SHA `c1fd7401...8782f`.
- **Validación:** regeneración byte-exacta PASS; 54 tests y 4 subtests PASS;
  `py_compile` y `git diff --check` PASS. Hashes D109-D112 intactos.
- **Runtime:** tres contenedores healthy, health live/ready PASS; sesión activa
  conserva `waiting_user`, E2, pregunta 3 y SHA `7e0d6878...12da`.
- **Estado:** `AUDITED`, `CPU_BASELINE_EVALUATED`,
  `EXPENSIVE_EVALUATOR_NOT_IMPLEMENTED`, D113 `PROPUESTA`.
- **Integridad:** cero GPU/modelos/red/descargas/GT/H38-H61; D109-D112 y runtime
  intactos.
- **Evidencia:**
  [D113_AUTOMATIC_VISUAL_SIGNAL_EVALUATION_PLAN.md](D113_AUTOMATIC_VISUAL_SIGNAL_EVALUATION_PLAN.md).
- **Próximo paso:** aprobar o rechazar D113.1 (contratos/puerto/cache/evaluador
  CPU); no autorizar implícitamente el smoke Qwen quality.

### 2026-11-17 — D1131-VISUAL-SIGNAL-INFRASTRUCTURE-CPU-01

- **Core:** puerto de evaluator físico sin candidato/geometría, outcomes tipados,
  identity/task/prediction content-addressed, cache 0600, composer dimensional,
  adapter D112 fail-closed y métricas agrupadas.
- **Semántica:** CPU extreme screen produce 2 ABSTAIN/2 FAIL y cero PASS;
  relevance/representativeness son NOT_IMPLEMENTED. Ningún bundle incompleto
  proyecta `final_decision=accept`.
- **Fixture:** 4 asociaciones/3 activos físicos, 16 predicciones, 3 ejecuciones,
  1 cache hit, 12 NOT_IMPLEMENTED, 4 bundles incompletos, 0 annotations D112.
- **Cache:** entradas ligadas a SHA+dimensión+evaluator/config, corrupción y
  symlink fail-closed, manifest derivado; artefactos científicos byte-exactos.
  Locks/telemetría operativos fuera de identidad.
- **Métricas:** TP/FP/TN/FN, coverage/abstain/error/not implemented, false-pass,
  rates con denominadores, Wilson descriptivo, grupos candidato/SHA/secuencia y
  latencia ejecutada separada de hits.
- **Tests:** 84 PASS +4 subtests; `py_compile` y `git diff --check` PASS.
- **Identidad:** report `visual-signal-report-d113-sha256-2a8b790e...40027`.
- **D113.2:** request preparada pero `approved=false`, `gpu_authorized=false`;
  50 quality calls máximas, ~167 s, ~18,1 GB CUDA, 0 red.
- **Estado:** `IMPLEMENTED_CPU`, `TESTED_SYNTHETIC`, `NOT_RUNTIME_INTEGRATED`,
  `D1132_PENDING_EXPLICIT_AUTHORIZATION`.
- **Runtime:** tres contenedores healthy, health live/ready PASS; sesión activa
  conserva `waiting_user`, E2, pregunta 3 y SHA `7e0d6878...12da`.
- **Evidencia:**
  [D1131_VISUAL_SIGNAL_INFRASTRUCTURE_CPU.md](D1131_VISUAL_SIGNAL_INFRASTRUCTURE_CPU.md).
- **Próximo paso:** revisar y aprobar/rechazar D113.2 de forma independiente; no
  ejecutar GPU ni alimentar D112 automáticamente.

### 2026-11-17 — D1132-QWEN3-VL-QUALITY-PILOT-01

- **Autorización:** request `63be3e85...5b28e`; una carga, 50 quality calls, cero
  retries, red/descargas/GT/contexto científico prohibidos.
- **Preflight v1:** condición privacy invertida; fallo antes de Torch/carga/calls,
  registrado con 0/0. Worker v2 `238a6aec...fc9e` y autorización nueva.
- **Ejecución v2:** una carga y 50 inferencias; predictions comprometidas antes de
  abrir D111 humana. 2 REVIEW válidos, 48 ERROR, 0 ACCEPT/REJECT.
- **Errores:** 39 `ACCEPT exige USABLE_SCENE único`, 6 `REVIEW sin ambigüedad`,
  3 decisión incompatible. Sin repair/retry.
- **Métricas:** decision coverage 0 %, abstención 4 %, error 96 %; precision/FPR/
  false-fail N/A. False-pass 0 no interpretable por ausencia de PASS.
- **Recursos:** carga 98,61 s; ejecución 206,80 s; CUDA 18,09/18,18 GB; RSS
  18,55 GB; red 0 B.
- **Artefactos:** predictions `bfa66fb5...10e0f`, commit `e6560d7c...e852c`,
  evaluation `6bb04c6f...704e8`; ID `d1132-evaluation-sha256-579af6ed...c553`.
- **Decisión:** D113.2 exacta `DESCARTADA`; no alimentar D112, no integración y no
  nuevas inferencias automáticas.
- **Integridad:** D109-D113.1, D098, contenedores y sesión intactos; H38-H61
  cerrado.
- **Evidencia:**
  [D1132_QWEN3_VL_QUALITY_PILOT_RESULTS.md](D1132_QWEN3_VL_QUALITY_PILOT_RESULTS.md).
- **Próximo paso:** si se propone otro quality gate, simplificar coherencia
  estructural en CPU y solicitar autorización nueva; no reintentar D113.2.

### 2026-11-17 — D114-QUALITY-GATE-REDESIGN-CPU-01

- **Diagnóstico:** D113.2 mezclaba decisión y reasons; schema no expresaba las
  invariantes del parser y raw no se persistió. Artefactos históricos intactos.
- **Contrato:** modelo emite defects/severity/observability; host deriva una única
  ruta PASS, FAIL severo y resto ABSTAIN; inválido/terminación/infrastr. → ERROR.
- **CPU exhaustivo:** 1.584 combinaciones; 985 válidas/599 inválidas; mapping
  1 PASS/392 FAIL/592 ABSTAIN; XGrammar 985/985; adversariales 6/6 ERROR.
- **Reproducibilidad:** validation final byte-exacta, SHA `72db05e5...cd0f7`;
  setup XGrammar observacional excluido de identidad.
- **Tokenizer:** máximo 41 tokens y 127 caracteres; presupuesto 96, reserva 55;
  setup XGrammar ~373 ms. Sin pesos/GPU.
- **Worker CPU:** raw/diagnostic/observation/prediction/commit, no repair/retry,
  adapter D113.1 tipado y output root fresco.
- **Tests:** 74 PASS +9 subtests; `py_compile` y `git diff --check` PASS.
- **Piloto:** request D114 GPU preparada, `approved=false`, 12 vistas, una carga,
  12 calls, cero retries, ~147 s, ~18,18 GB CUDA; no ejecutada.
- **Plan:** D115 relevance/distinctiveness/representativeness; D116 S2-A; D117
  questioner S0/S2-H/S2-A; D118 integración opcional, todos con gates separados.
- **Estado:** `CPU_VALIDATED`, `GPU_NOT_AUTHORIZED`, `NOT_RUNTIME_INTEGRATED`,
  D114 `PROPUESTA`.
- **Evidencia:**
  [D114_AUTOMATIC_MAPILLARY_QUALITY_GATE_REDESIGN.md](D114_AUTOMATIC_MAPILLARY_QUALITY_GATE_REDESIGN.md).
- **Próximo paso:** revisar y aprobar/rechazar el piloto GPU D114 por separado;
  no iniciar D115 automáticamente.

### 2026-11-17 — D114-GPU-QUALITY-PILOT-02

- **Preflight:** request `65279f7c...cacbe`, contrato/checkpoint/12 imágenes,
  recursos, D098, contenedores y sesión PASS.
- **Ejecución:** una carga Qwen3-VL-8B; fallo en `guidance_setup` antes de la
  primera inferencia por `ModuleNotFoundError: xgrammar`.
- **Imagen:** `qwen3-vl-dialogue-worker:lmfe-0.11.3-tf5.9-v1`, ID
  `sha256:4ed13751...2edd2`; LMFE/interegular presentes, XGrammar ausente.
- **Resultado:** 1 carga, 0/12 calls, 0 retries, 0 raw/diagnostics/predictions;
  evaluación científica no posible. Autorización consumida.
- **Decisión:** `REDESIGN_REQUIRED`; requiere nueva imagen/preflight/autorización,
  sin sustituir decoder o repetir automáticamente.
- **Integridad:** GPU vuelve a PID D098 único; runtime/session/artefactos intactos;
  H38-H61 cerrado.
- **Evidencia:**
  [D114_GPU_QUALITY_PILOT_RESULTS.md](D114_GPU_QUALITY_PILOT_RESULTS.md).
- **Próximo paso:** autorización específica para preparar entorno XGrammar D114;
  no ejecutar inferencias ni iniciar D115.

### 2026-11-17 — D1141-XGRAMMAR-DOCKER-PREFLIGHT-01

- **Causa:** imagen D114 anterior LMFE sin XGrammar; preflight host insuficiente.
- **Dependencias:** sin descargas; wheels locales repacked XGrammar 0.2.1 (44,3
  MB) y apache-tvm-ffi 0.1.9 (2,23 MB), SHA/licencia/procedencia registrados.
- **Imagen:** `qwen3-vl-dialogue-worker:xgrammar-0.2.1-d1141-v1`, ID
  `sha256:0e7d364e...e8f7df`, ARM64, 21,38 GB; original no sobrescrita.
- **Preflight interno:** imports/versiones/bindings/adaptador/tokenizer 151936/EOS,
  schema y 985/985 replay; 599 inválidos y 6 adversariales; máximo 41 tokens,
  reserva 55; CUDA false, 0 pesos/red.
- **Reproducibilidad:** preflight ID `d1141-preflight-sha256-9d3fa6bc...fa3f1`,
  SHA `abd4ee5e...b44f39`, dos runs byte-exactos.
- **Fail-fast:** wrapper valida entorno/preflight antes de delegar; SHA incorrecto
  se rechaza sin pesos/GPU. Sin fallback LMFE.
- **Tests:** 38 PASS +5 subtests; `py_compile` y `git diff --check` PASS.
- **Request:** v2 `7cfc2e2a...ecbfc`, `approved=false`, `gpu_authorized=false`,
  mismas 12 vistas/contrato/modelo, una carga/12 calls/0 retries.
- **Estado:** `IMAGE_READY`, `CPU_PREFLIGHT_PASS`, `GPU_NOT_AUTHORIZED`,
  D114.1 `PROPUESTA`; recomendación `GO_FOR_AUTHORIZATION`.
- **Integridad:** cero GPU/pesos/inferencias/red; contenedores y sesión intactos.
- **Evidencia:**
  [D1141_XGRAMMAR_DOCKER_COMPATIBILITY_AND_PREFLIGHT.md](D1141_XGRAMMAR_DOCKER_COMPATIBILITY_AND_PREFLIGHT.md).
- **Próximo paso:** revisar/aprobar request D114.1 v2 independientemente; no
  ejecutar GPU ni D115 automáticamente.

### 2026-11-17 — D1142-QWEN-QUALITY-GPU-PILOT-V2-01

- **Preflight:** request `7cfc2e2a...ecbfc`, image `0e7d364e...e8f7df`, manifest,
  preflight `abd4ee5e...b44f39`, workers, 12 bytes, recursos/runtime PASS.
- **Ejecución:** una carga, 12 calls, 0 retries, XGrammar obligatorio; 12 EOS,
  25-41 tokens, raw/diagnostic/observation/prediction/commit completos.
- **Contrato:** 12/12 válidos; 8 PASS, 4 FAIL, 0 ABSTAIN/ERROR; gate contractual
  PASS.
- **Evaluación humana:** 11 positives/1 negative; TP=8, FP=0, TN=1, FN=3;
  decision coverage 100 %, PASS precision 100 %, false-fail 27,3 %, accuracy 75 %.
- **Desacuerdos:** tres false rejects por OVEREXPOSED/SEVERE_ARTIFACTS; no se
  ajusta severidad/mapping retrospectivamente.
- **Recursos:** carga 92,60 s; ejecución 131,64 s; CUDA 17,85/17,89 GB; RSS
  18,58 GB; red 0.
- **Artefactos:** run `cc7ab14f...ade4`, commit `5e146026...40ae`, evaluation
  `46ec6548...f5b0`, ID `d1142-evaluation-sha256-814f2c27...b1cb5`.
- **Decisión:** `CONTINUE_VALIDATION`, D114.2 `PENDIENTE DE EXPERIMENTO`; no
  alimentar D112, no integración y no D115 automático.
- **Integridad:** D111-D114.1 intactos; D098/contenedores/sesión intactos;
  H38-H61 cerrado.
- **Evidencia:**
  [D1142_QWEN_QUALITY_GPU_PILOT_RESULTS.md](D1142_QWEN_QUALITY_GPU_PILOT_RESULTS.md).
- **Próximo paso:** diseñar una validación ampliada predeclarada de quality con
  más negatives; solicitar autorización independiente antes de nuevas calls.

### 2026-11-17 — D1143-MAPILLARY-QUALITY-VALIDATION-PREPARATION-01

- **Auditoría D114.2:** los tres falsos rechazos son las tres panorámicas 2:1
  inferidas y contienen `SEVERE_ARTIFACTS`; dos `OVEREXPOSED` tienen solo 0,16 %
  y 0,18 % de píxeles globalmente brillantes. Hipótesis: severidad excesiva y
  sensibilidad a proyección/stitching, sin atribuir causalidad.
- **D111 pendiente:** 38 vistas exactas, con 33 acceptable, 4 limited, 1 reject y
  las 7 panorámicas D111 no inferidas.
- **Inventario local:** 683 imágenes/metadata, 682 SHA únicos, 630 pins; pool
  cache-only íntegro de 53, sin descargas ni apertura de H38-H61.
- **Muestra:** 74 vistas (50 D111 +24 cache-only); 12 predicciones reutilizables,
  máximo 62 inferencias físicas futuras. Seis estratos CPU/hash de cuatro vistas,
  sin usar outputs, labels o GT para seleccionar.
- **Humano:** fixture ciega de 24 vistas y schema/validador preparados; anotación
  pendiente y separada de relevancia/representatividad.
- **Identidad:** D114/Qwen/revisión/imagen XGrammar/preflight/prompt/schema/policy
  sin cambios; request futuro bloqueado y no autorizado.
- **Tests:** tests D114.3 y schema PASS; materialización CPU completa; artefacto
  `sample-manifest.json` SHA `3209300b...c3af`.
- **Estado:** `SAMPLE_IMAGES_FROZEN`, `HUMAN_ANNOTATION_PENDING`,
  `GPU_NOT_AUTHORIZED`, `D112_NOT_MODIFIED`.
- **Evidencia:**
  [D1143_MAPILLARY_QUALITY_VALIDATION_PROTOCOL.md](D1143_MAPILLARY_QUALITY_VALIDATION_PROTOCOL.md).
- **Próximo paso:** completar/congelar la anotación ciega de 24 vistas y solicitar
  autorización separada antes de materializar cualquier ejecución GPU; no iniciar
  D115 automáticamente.

### 2026-11-17 — D1143-HUMAN-ANNOTATION-PREPARATION-02

- **Paquete custodial:** 24/24 imágenes, tamaños y SHA verificados; sample de 74,
  12 predicciones reutilizables y 62 bytes pendientes íntegros.
- **Hardening:** se separa una entrega humana sin fixture/hash/ledger/estratos;
  atestación explícita, carga de imagen obligatoria e invariantes de calidad,
  severidad, defectos y observabilidad.
- **Entrega:** `/tmp/opencode/d1143-human-annotation-delivery-v2/`, 24 alias y
  checksums completos; HTTP smoke PASS en `127.0.0.1:18765`.
- **Congelación:** schema de submission y schema de commit separados; validator
  fija sample/fixture/imágenes, detecta contaminación y escribe commit atómico.
- **Readiness:** Docker/XGrammar/D114.2/62 imágenes/runtime PASS; JSON y commitment
  humanos PENDING; GPU sigue no autorizada.
- **Evidencia:**
  [D1143_HUMAN_ANNOTATION_PREPARATION.md](D1143_HUMAN_ANNOTATION_PREPARATION.md).
- **Próximo paso:** esperar el JSON exportado por la persona revisora; validarlo y
  congelarlo sin inferir ni completar etiquetas. No solicitar GPU todavía.

### 2026-11-17 — D1143-HUMAN-ANNOTATION-UI-FIX-03

- **Síntoma:** la página mostraba header/atestaciones, pero cero tarjetas e
  imágenes.
- **Causa:** `export.onclick` usa la palabra reservada JavaScript `export`; fallo
  de parseo antes de `cards.innerHTML`. Globals DOM implícitos agravaban riesgo.
- **Corrección:** referencias DOM explícitas y `submitButton.addEventListener`;
  solo HTML/generador de entrega, sin cambiar muestra o imágenes.
- **Integridad:** 24 JPEG antes/después con hashes idénticos; checksums de entrega
  regenerados.
- **Navegador real:** Firefox/Geckodriver: 24 artículos, 24/24 imágenes completas,
  24 controles por campo y 0 respuestas preseleccionadas; HTTP 24/24 JPEG 200.
- **URL:** `http://127.0.0.1:18765/annotate.html?v=d1143-ui-fix-1`.
- **Estado:** anotación humana sigue PENDING; GPU no autorizada.

### 2026-11-17 — D1143-MAPILLARY-QUALITY-GPU-VALIDATION-04

- **Anotación:** 24/24 schema-valid, commitment `cff34406...b7aba`, commit humano
  `c80bc5fe...9862b`, `contaminated=false`; original intacto.
- **Muestra:** 74 SHA únicos, 67 acceptable/6 limited/1 reject; 62 pendientes
  disponibles; D114.2 intacta.
- **Preflight:** Docker/XGrammar/bindings/HF/tokenizer/EOS/985 replay, pesos,
  fixture 62, RAM/PSI/GPU/runtime/session PASS.
- **Ejecución:** 1 carga, 3 calls, 0 retries; 3 ERROR y parada predeclarada; 59
  NOT_EXECUTED. Causa: root read-only bloquea `/root/.triton`; 0 raw/tokens.
- **Recursos:** carga 94,53 s, total 97,70 s, CUDA 17,85/17,89 GB, RSS 18,58 GB.
- **Evaluación:** cobertura 12/74 al reutilizar D114.2; TP=8, FP=0, TN=1, FN=3;
  false-fail 27,3 %. Panorámicas decididas 3/3 false-fail, convencional 0/8.
- **Decisión:** `REDESIGN_QUALITY_GATE`, no promoción ni alimentación D112; no
  iniciar D115/D116.
- **Artefactos:** run `7ea9f48c...dac3`, commit `cc23a6cf...6580`, evaluación
  `76841a40...9da7`.
- **Evidencia:**
  [D1143_MAPILLARY_QUALITY_VALIDATION_RESULTS.md](D1143_MAPILLARY_QUALITY_VALIDATION_RESULTS.md).
- **Próximo paso:** detenerse. Cualquier arreglo Triton y nueva campaña requiere
  identidad, protocolo y autorización nuevos; no reintentar automáticamente.

### 2026-11-17 — D1144-TRITON-CACHE-PREFLIGHT-05

- **Causa raíz:** XGrammar selecciona Triton para CUDA; Triton 3.6 crea cache en
  `/root/.triton/cache` porque D114.3 tenía HOME `/root`, sin override, con rootfs
  read-only.
- **Corrección:** rootfs read-only; tmpfs exclusivo `/run/d1144-triton` y
  `TRITON_CACHE_DIR=/run/d1144-triton/cache`; HOME/HF/TorchInductor aislados en
  `/tmp`; red none y cap-drop ALL.
- **Preflight:** write/fsync/read/delete, mounts/variables/usuario/fallback,
  D114.1 985/985, vocab/EOS/schema; Torch ausente durante probes, CUDA/pesos false.
- **Negativos:** seis escenarios fallan antes de delegar; wrapper check-only PASS
  y repite probes en el entorno de ejecución.
- **Identidad:** preflight ID `d1144-preflight-sha256-a8815bc9...6f72`, SHA
  `65058012...afb8`; policy `39e90fac...dcf0`; wrapper `7580bb35...b3e8`.
- **Request:** D114.4 nuevo para 62, una carga/0 retries, `approved=false`, sin
  autorización ni output root.
- **Estado:** `GO_FOR_NEW_GPU_AUTHORIZATION`; 0 GPU/CUDA/pesos/inferencias.
- **Evidencia:**
  [D1144_TRITON_CACHE_PREFLIGHT_AND_RECOVERY.md](D1144_TRITON_CACHE_PREFLIGHT_AND_RECOVERY.md).
- **Próximo paso:** esperar autorización explícita independiente; no ejecutar la
  campaña, D115 o integración automáticamente.

### 2026-11-17 — D1145-MAPILLARY-QUALITY-GPU-RECOVERY-06

- **Autorización:** D114.5 v2 independiente `b8564651...9b9ae`; request D114.4
  inmutable. Supervisor añade probe de output antes de XGrammar/Torch.
- **Preflight:** cache/output write-fsync-read-delete, tmpfs, XGrammar/985,
  fixture 62, shards, RAM/PSI/GPU, Atlas y sesión PASS.
- **Ejecución:** una carga, 62 calls, 0 retries, 62 EOS; 40 PASS, 16 FAIL,
  6 ABSTAIN y 0 ERROR; stop completed.
- **Persistencia:** 62 directorios completos; run `c37f8ce9...d206`, commit
  `d1ceac3c...281a`, congelados antes de abrir etiquetas.
- **Evaluación 74:** TP=48, FP=0, TN=7, FN=13; coverage 91,9 %, false-fail
  21,3 %, selective accuracy 80,9 %; 7 negativas, debajo del mínimo 10.
- **Panorama:** 7/11 false-fail (63,6 %) frente a 6/50 (12 %); delta 51,6 puntos;
  7/7 `SEVERE_ARTIFACTS` son panorámicas acceptable falsamente rechazadas.
- **Recursos:** carga 91,79 s, total 275,98 s, CUDA 18,10/18,19 GB, RSS 18,58 GB.
- **Decisión:** `REDESIGN_QUALITY_GATE`; no promoción, D112, D115 o integración.
- **Evidencia:**
  [D1145_MAPILLARY_QUALITY_GPU_RECOVERY_RESULTS.md](D1145_MAPILLARY_QUALITY_GPU_RECOVERY_RESULTS.md).
- **Próximo paso:** detenerse y esperar instrucciones; cualquier rediseño requiere
  identidad y autorización nuevas.

### 2026-11-17 — D1146-MAPILLARY-QUALITY-REDESIGN-07

- **Auditoría:** 74 casos reconstruidos por SHA; 13 false FAIL, 6 ABSTAIN,
  7 negativas, 7 SA y 10 OE. Tabla y hojas CPU reproducibles.
- **Diagnóstico:** 7/7 SA son panorámicas acceptable/FAIL; OE aparece en 8/10
  acceptable. Problema combinado de interpretación, categorías, severidad y
  mapping uniforme.
- **Simulación development-only:** candidata A+C+D+E cambia SA panorámico y OE no
  corroborado a ABSTAIN, nunca PASS; false-fail post hoc 5,9 %, coverage 78,4 %.
- **Limitación causal:** píxeles no interpretables por este entorno; revisión
  humana de 26 casos preparada, sin reemplazar labels originales.
- **Independencia:** tras excluir secuencias development quedan 4 secuencias
  equirectangulares y 66 perspective; insuficiente para ocho panorámicas.
- **Decisión:** `NEEDS_MORE_DIAGNOSTIC_EVIDENCE`; no congelar/promover mapping,
  no D112/D115.
- **Evidencia:**
  [D1146_MAPILLARY_QUALITY_GATE_REDESIGN.md](D1146_MAPILLARY_QUALITY_GATE_REDESIGN.md).
- **Próximo paso:** revisión causal humana de 26 casos y decisión expresa sobre
  adquisición panorámica independiente; no ejecutar GPU automáticamente.

### 2026-11-17 — D1147-CAUSAL-HUMAN-REVIEW-PREPARATION-08

- **Conjunto:** unión congelada 13 false FAIL +6 ABSTAIN +7 negativas = 26 SHA
  únicos, sin solapamientos; bytes verificados desde fixtures D114.2/D114.5.
- **Ceguera:** aliases HMAC y orden reproducible; ledger alias-SHA separado; la
  entrega no contiene outputs, labels, grupos, candidatos, rankings o GT.
- **Interfaz:** nueve dimensiones causales, evidencia obligatoria, confirmación
  individual, zoom inline/modal y exportación JSON sin defaults.
- **Validación:** schema submission por alias y validador custodial que materializa
  SHA y valida contra D114.6; test sintético solo mecánico.
- **Navegador:** Firefox/Geckodriver PASS, 26 tarjetas/imágenes completas,
  234 selects, 26 textareas, zoom/modal y 0 preselecciones.
- **URL:** `http://127.0.0.1:18767/annotate.html?v=d1147-v1`, loopback only.
- **Estado:** `HUMAN_REVIEW_PENDING`, 0 GPU/inferencia; no analizar resultados.
- **Evidencia:**
  [D1147_CAUSAL_HUMAN_REVIEW_PREPARATION.md](D1147_CAUSAL_HUMAN_REVIEW_PREPARATION.md).
- **Próximo paso:** esperar JSON humano, validarlo y congelarlo; no ejecutar fases
  posteriores automáticamente.

### 2026-11-17 — D1148-QUALITY-FINAL-DIAGNOSIS-CLOSURE-09

- **Validación D114.7:** 26/26, aliases/bytes/schema PASS; original
  `a8bfaed2...7d11`, custodial `8e0cc832...8777`; respuestas no modificadas.
- **Procedencia:** revisión humana con asistencia IA; diagnóstica development, no
  independiente.
- **Diagnóstico:** 6 proyección normal, 12 no severo, 2 severo, 5 mixed, 1
  uncertain; 10 panoramas interpretables full; 3 stitching limited, 0 severe.
- **Policy D114.8:** overlay offline fail-closed; SA panorámico y OE no corroborado
  FAIL→ABSTAIN; nunca PASS; formato ausente conserva FAIL.
- **CPU:** 10 cambios, todos false FAIL a ABSTAIN; dos severos y 7 negativas
  permanecen FAIL; TP=48/FP=0/TN=7/FN=3; coverage 78,4 %, false-fail 5,9 %.
- **Decisión:** `CLOSE_WITH_CONSERVATIVE_POLICY`; baseline D114 preservado,
  policy no integrada/promovida.
- **Continuación:** relevancia/representatividad fail-closed → selector S2-A con
  alternativas → comparación de preguntas → DQ-Pilot; CT2L invariante y fallback.
- **Evidencia:**
  [D1148_MAPILLARY_QUALITY_FINAL_DIAGNOSIS_AND_CLOSURE.md](D1148_MAPILLARY_QUALITY_FINAL_DIAGNOSIS_AND_CLOSURE.md).
- **Próximo paso:** detenerse. D115 o equivalente requiere nueva instrucción; no
  iniciar automáticamente.

### 2026-11-17 — D115-MAPILLARY-VISUAL-SIGNALS-S2A-10

- **Auditoría:** D112 matching/guards listos; D113.1 port/cache/composer listos;
  D114.8 quality offline lista. Faltaban relevance y representativeness reales.
- **Contratos:** relevance image-intrinsic y representativeness association-aware;
  metadata/geometría no pueden producir PASS semántico.
- **S2-A:** capa aditiva, D112 intacto, diversity dHash/secuencia, reserve order
  interior→alternativas→exterior, missing/nonpass ineligible, ranking none.
- **Automático:** 0/18 selected, 18 insufficient; 50 relevance y 50
  representativeness NOT_IMPLEMENTED; resultado fail-closed esperado.
- **Techo D111:** 13/18 selected, 11 interior/2 exterior con labels humanas; prueba
  mecánica development, no automatic capability.
- **Tests:** 55 PASS combinados; invariancia, alternativas, asociación, gates,
  campos prohibidos y D112 inmutable.
- **Dependencia:** request VLM relevance/representativeness de hasta 100 calls,
  pendiente/no autorizado; no GPU.
- **Decisión:** `S2A_MECHANICS_IMPLEMENTED / NEEDS_VALIDATED_SEMANTIC_EVALUATORS`.
- **Evidencia:**
  [D115_MAPILLARY_VISUAL_RELEVANCE_AND_REPRESENTATIVENESS.md](D115_MAPILLARY_VISUAL_RELEVANCE_AND_REPRESENTATIVENESS.md).
- **Próximo paso:** presentar resultados y esperar autorización para validar las
  dos dimensiones; no integrar ni iniciar DQ-Pilot automáticamente.

### 2026-11-17 — D1151-SEMANTIC-EVALUATORS-PREFLIGHT-11

- **Rediseño:** representativeness se limita a suitability condicionada; modelo no
  infiere celda. Relevance image-only; context association-aware opaco.
- **Mappings:** relevance PASS solo estable/suficiente/full; suitability PASS solo
  broad/sufficient/full interior; exteriores ABSTAIN; invalid ERROR.
- **XGrammar:** 192 relevance +64 suitability, 768 mappings, 0 PASS exterior;
  máximo 35 tokens/reserva 61, CUDA/pesos false.
- **Fixture:** 50 imágenes únicas, 27 interiores/23 exteriores; 77 calls máximas,
  una carga, 0 retries. Persistencia/cache identities separadas.
- **Preflight runtime:** cache D114.4 + contratos D115.1 + XGrammar PASS, CUDA
  false, pesos no cargados.
- **Request:** D115.1 hash-bound, `approved=false`, GPU no autorizada.
- **Decisión:** `GO_FOR_GPU_AUTHORIZATION` development-only; denominador relevance
  negativo insuficiente para validación fuerte.
- **Evidencia:**
  [D1151_MAPILLARY_SEMANTIC_EVALUATORS_PREFLIGHT.md](D1151_MAPILLARY_SEMANTIC_EVALUATORS_PREFLIGHT.md).
- **Próximo paso:** detenerse y esperar autorización; no ejecutar S2-A, integración
  o DQ-Pilot automáticamente.

### 2026-11-17 — D1152-SEMANTIC-GPU-EVALUATION-12

- **Autorización:** independiente `d9a0167f...8c34`; request D115.1 inmutable.
- **Preflight:** v4/fixture/cache/output/resources/runtime PASS; 50 relevance +27
  suitability, 23 exterior host-abstain.
- **Ejecución:** una carga, 77 calls, 0 retries/ERROR, 77 EOS; 66 PASS/11 ABSTAIN;
  run `747bfed0...be45`, commit `ee0b8dc7...0f98` antes de labels.
- **Evaluación:** relevance TP=43/FP=0 con única negativa abstained; suitability
  TP=22/FP=1, coverage 46 %. Development/single reviewer.
- **S2-A:** 10/18 selected, 8 insufficient, incluye falso PASS; no alimentar D112.
- **Recursos:** 403,57 s total, CUDA 18,10/18,19 GB, RSS 18,58 GB.
- **Decisión:** `CLOSE_WITH_FALLBACK`; representativeness automática sigue no
  segura, no recalibrar ni ejecutar campañas adicionales.
- **Evidencia:**
  [D1152_MAPILLARY_SEMANTIC_GPU_EVALUATION_RESULTS.md](D1152_MAPILLARY_SEMANTIC_GPU_EVALUATION_RESULTS.md).
- **Próximo paso:** detenerse; continuar proyecto solo con fallback/S2-H o nueva
  decisión expresa, no DQ-Pilot automático.

### 2026-11-17 — DQ-PILOT-DIALOGUE-EVALUATION-PREPARATION-13

- **Auditoría:** Atlas DialogueVPR/FreeText y D098 implementados; DQ-Pilot oficial
  no tiene source/checkpoint/CMPL/DQ-Cities/answerer ni ejecución local.
- **Cohorte:** H26-H37 development, 8 consultas; H26 tiene 3 respuestas y E0-E2
  A3, sin A2 ni ranking tras respuesta 3; H27 plan pending; seis no iniciadas.
- **Protocolo:** A0 original, A1 cartográfico inicial, A2 diálogo literal, A3
  diálogo cartográfico; mismas respuestas y universo 253.
- **Métrica:** primaria GeoRecall@10(100 m); Recall@K/error/rank/Jaccard y
  preguntas/coste secundarios; referencias post-freeze solamente.
- **Visual:** S2-A D115.2 prohibida; S2-H solo development; falta evidencia →
  insufficient + fallback textual/OSM/STOP.
- **Readiness:** 0/8 ready; audit `aa433876...df47`; H38-H61 sellado; 0 GPU.
- **Decisión:** `PILOT_NOT_READY / BLOCKED_PENDING_HUMAN_ANSWERS_AND_PAIRED_RANKINGS`.
- **Evidencia:**
  [DQ_PILOT_DIALOGUEVPR_EVALUATION_PREPARATION.md](DQ_PILOT_DIALOGUEVPR_EVALUATION_PREPARATION.md).
- **Próximo paso:** esperar autorización incremental y respuestas humanas; no
  ejecutar H27, DQ-Pilot oficial o evaluación parcial automáticamente.

### 2026-11-17 — DQ-DEV1-PAIRED-TRAJECTORY-READINESS-14

- **H26:** 3 respuestas y A3 E0-E2 preservados; E3 nunca generado; A0 histórico
  Top-50 no cumple universo 253; plan A0/R1/R2 nuevo, sin re-preguntar.
- **H27-H37:** planes secuenciales, no autorizados; presupuesto corregido 21 Qwen,
  42 CT2L y 21 respuestas, cero retries, no avance automático.
- **Estación:** backend CPU aislado/import-only y frontend multi-page respondent
  ciego/operator rankings; atomicidad, idempotencia y recovery.
- **Producción:** D098 main/compose/nginx/profile/sesión sin cambios; estación no
  registrada ni desplegada.
- **Pareado:** evaluador A0-A3 CPU con universo 253, freeze pre-GT,
  GeoRecall@10(100 m), transiciones y deltas; no ejecutado por falta de brazos.
- **Tests:** 12 DQ-DEV, 19 API/D098, 58 frontend (1 skip), build 3 entradas y smoke
  Firefox roles PASS.
- **Decisión:** `BLOCKED_WITH_SPECIFIC_DEPENDENCIES`; falta runner genérico por
  transición, autorizaciones y respuestas humanas.
- **Evidencia:**
  [DQ_DEV1_DIALOGUEVPR_PAIRED_EVALUATION_READINESS.md](DQ_DEV1_DIALOGUEVPR_PAIRED_EVALUATION_READINESS.md).
- **Próximo paso:** implementar runner genérico CPU-tested y solicitar autorización
  H26 CT2L; no iniciar H27 ni tocar sesión activa automáticamente.

### 2026-11-18 — DQ-DEV2-GENERIC-RUNNER-15

- **Motor:** modos answer/retrieval/paired reales con puertos fake/external,
  transition/call IDs, autorización exacta y checkpoints inmutables.
- **Idempotencia:** final/checkpoints existentes se recuperan sin repetir ports;
  bytes divergentes fallan cerrado; parent histórico no se modifica.
- **CT2L:** worker exhaustivo texto es/en k=253 y adapter valida antes de cargar;
  solo startup CPU probado.
- **H26:** tres planes/requests pending A0/R0, A2/R1, A2/R2; call IDs distintos,
  universo madrid-50m/253, 0 retries; manifest `0debd2a0...15d3`.
- **H27-H37:** templates por transición, autorización una call cada vez, no
  siguiente consulta automática.
- **Tests:** 14 específicos PASS; CLI fake call+resume PASS; 0 GPU/CT2L real.
- **Decisión:** `READY_FOR_H26_RETRIEVAL_AUTHORIZATION`.
- **Evidencia:**
  [DQ_DEV2_GENERIC_DIALOGUE_RUNNER_READINESS.md](DQ_DEV2_GENERIC_DIALOGUE_RUNNER_READINESS.md).
- **Próximo paso:** presentar los tres requests H26 para aprobación independiente;
  no ejecutar ni iniciar H27 automáticamente.

### 2026-11-18 — DQ-DEV3-H26-RETRIEVAL-EXECUTION-16

- **Gate:** auditoría íntegra; `stable-swap-v2` PASS con D098 único PID permitido,
  Ollama vacío, RAM >65 GB, PSI/swap/reclaim/OOM sin delta.
- **Autorización:** A0/R0 consumida; A2/R1 y A2/R2 no consumidas.
- **Intento:** worker A0 devolvió 1 en 2,10 s antes de ranking; adapter DQ-DEV.2
  no persistió stderr; cero retries y secuencia detenida.
- **Outputs:** solo worker request A0 y checkpoint terminal; 0/3 rankings.
- **Integridad:** H26 histórico, A3 E0-E2, respuestas, D098, sesión y H38-H61
  intactos; GT no usado.
- **Decisión:** `PARTIAL_EXECUTION_WITH_CHECKPOINTS`.
- **Evidencia:**
  [DQ_DEV3_H26_EXHAUSTIVE_RETRIEVAL_RESULTS.md](DQ_DEV3_H26_EXHAUSTIVE_RETRIEVAL_RESULTS.md).
- **Próximo paso:** congelar adapter con supervisor persistente, preparar nuevo
  plan/request/autorización A0 y no iniciar A2 o H27 automáticamente.

### 2026-11-18 — DQ-DEV4-CT2L-FORENSICS-17

- **Causa operacional:** adapter DQ-DEV.3 heredaba Python host sin dependencias
  CT2L; pérdida diagnóstica demostrada por stderr no persistido.
- **Recovery:** supervisor v2 atómico, Docker F511 por image ID, red none,
  mounts read-only, CLIP basename contractual, universo ordenado 253.
- **Tests:** 14 supervisor/recovery y 26 DQ-DEV seleccionados PASS; dry-run no
  consume autorización ni inicia subprocess/GPU.
- **A0:** nuevo request pending `bee2ca5e...c77b5`; autorización DQ-DEV.3
  consumida prohibida; A2 previas no reutilizadas.
- **Integridad:** H26/D098/sesión/H38–H61 intactos; cero inferencias/GPU.
- **Decisión:** `READY_FOR_NEW_A0_AUTHORIZATION`.
- **Evidencia:**
  [DQ_DEV4_CT2L_FAILURE_DIAGNOSIS_AND_RECOVERY_READINESS.md](DQ_DEV4_CT2L_FAILURE_DIAGNOSIS_AND_RECOVERY_READINESS.md).
- **Próximo paso:** solicitar preflight/autorización nuevos A0; no ejecutar ni
  iniciar A2/H27 automáticamente.

### 2026-11-18 — DQ-DEV5-A0-INTEGRITY-GATE-18

- **Auditoría:** identidades y recursos congelados PASS; output A0 ausente.
- **Bloqueo:** validador compara orden del ranking con orden de galería; mismo
  conjunto 253 en A3/E0 tiene orden diferente. Scores finitos tampoco validados.
- **Parada:** antes de stable-swap-v2, autorización, attempt o Docker/GPU.
- **Consumo:** 0 CT2L, 0 Qwen, 0 retries; request DQ-DEV.4 sigue pending.
- **Integridad:** D098/H26/H38-H61 intactos; GT no abierto.
- **Decisión:** `BLOCKED_BY_INTEGRITY_FAILURE`.
- **Evidencia:**
  [DQ_DEV5_H26_A0_DOCKER_RETRIEVAL_RESULT.md](DQ_DEV5_H26_A0_DOCKER_RETRIEVAL_RESULT.md).
- **Próximo paso:** corregir validación set/order/scores, regenerar identidades y
  solicitar nueva autorización; no ejecutar A2/H27 automáticamente.

### 2026-11-18 — DQ-DEV51-RANKING-VALIDATOR-19

- **Corrección:** supervisor v3 separa conjunto canónico, orden observado,
  posiciones y scores; valida finitud/rango/monotonía/tie-break exacto.
- **Regresión:** A3/E0 histórico PASS sin cambios; 15 v3 y 30 combinados PASS.
- **Runtime:** Docker F511 e imagen sin cambios; adapter v5.1 nuevo hash-bound.
- **A0:** plan/request/call nuevos, pending/false; autorización no creada.
- **Dry-run:** comando completo sin subprocess, Torch, CUDA, GPU o consumo.
- **Integridad:** D098/H26/DQ-DEV.3/DQ-DEV.5/H38-H61 intactos; GT cerrado.
- **Decisión:** `READY_FOR_A0_AUTHORIZATION`.
- **Evidencia:**
  [DQ_DEV51_CT2L_RANKING_VALIDATOR_CORRECTION.md](DQ_DEV51_CT2L_RANKING_VALIDATOR_CORRECTION.md).
- **Próximo paso:** preflight/autorización nuevos A0; no ejecutar ni iniciar A2
  o H27 automáticamente.

### 2026-11-18 — DQ-DEV52-A0-DOCKER-EXECUTION-20

- **Gate:** stable-swap-v2 PASS; identidad/runtime/D098 PASS.
- **Intento:** una llamada A0 autorizada; rc 1 pre-model en 1,468 s.
- **Causa:** `git rev-parse HEAD` rc 128 en CVG mount; adapter Docker omitió la
  configuración `safe.directory` ya usada por F511 histórico.
- **Persistencia:** attempt, supervisor y stderr completos; 0 ranking/retry/A2.
- **Integridad:** D098/H26/DQ-DEV.3/DQ-DEV.5/H38-H61 intactos; GT cerrado.
- **Decisión:** `FAILED_WITH_OBSERVABLE_DIAGNOSTICS`.
- **Evidencia:** [DQ_DEV52_H26_A0_EXECUTION_RESULT.md](DQ_DEV52_H26_A0_EXECUTION_RESULT.md).
- **Próximo paso:** adapter nuevo con safe.directory, preflight CPU Git, nuevas
  identidades/autorización; no reintentar ni iniciar A2 automáticamente.

### 2026-11-18 — DQ-DEV53-CVG-GIT-FIX-21

- **Fix:** adapter nuevo con safe.directory CVG específico process-only.
- **Validación:** `git rev-parse HEAD` real en F511 sin GPU PASS, commit
  `6910d274...1218`, stderr vacío; host global intacto.
- **Preservación:** supervisor V3/worker/modelo/universo sin cambios.
- **A0:** nuevo plan/request/call pending; autorizaciones consumidas prohibidas.
- **Tests/dry-run:** 25 PASS; 0 CT2L/Qwen/GPU/CUDA/modelos/consumo.
- **Integridad:** D098/H26/intentos previos/H38-H61 intactos; GT cerrado.
- **Decisión:** `READY_FOR_NEW_A0_AUTHORIZATION`.
- **Evidencia:**
  [DQ_DEV53_CVG_GIT_RUNTIME_FIX_AND_A0_READINESS.md](DQ_DEV53_CVG_GIT_RUNTIME_FIX_AND_A0_READINESS.md).
- **Próximo paso:** nuevo stable-swap-v2/autorización A0; no ejecutar A2/H27.

### 2026-11-18 — DQ-DEV54-A0-CUDA-OOM-22

- **Preflight:** Git y stable-swap-v2 PASS; identidad/D098 PASS.
- **Intento:** una llamada A0; Git/recursos/pesos CPU pasan; OOM en transferencia
  `model.eval().to(cuda)` antes de retrieval.
- **Persistencia:** attempt/supervisor/stderr completos; idempotencia PASS.
- **Resultado:** 0 ranking/retry/A2; autorización consumida.
- **Integridad:** D098 sigue único PID/session intacta; H26/H38-H61/GT intactos.
- **Decisión:** `FAILED_WITH_OBSERVABLE_DIAGNOSTICS`.
- **Evidencia:** [DQ_DEV54_H26_A0_RECOVERY_RESULT.md](DQ_DEV54_H26_A0_RECOVERY_RESULT.md).
- **Próximo paso:** esperar ventana GPU exclusiva externa o demostrar capacidad
  concurrente; no detener D098 ni reintentar automáticamente.

### 2026-11-18 — DQ-DEV55-DOCKER-RESOURCE-RELEASE-23

- **Persistencia:** sesión D098/rankings/SQLite byte-exactos en volumen nombrado;
  lock libre y ninguna inferencia activa.
- **Parada:** únicamente tres contenedores Atlas; D098 deja de estar activo;
  contenedores conservados detenidos, volúmenes/imágenes/red intactos.
- **Recursos:** cero compute, RAM ~79 GiB posterior; stable-swap-v2 PASS con
  ~85,5 GB durante cinco muestras y deltas/PSI 0.
- **A0:** nuevo plan/request/call pending, dry-run CPU, 0 inferencias.
- **Integridad:** H26/intentos/H38-H61/GT intactos; A2/H27 no iniciados.
- **Decisión:** `READY_FOR_NEW_A0_AUTHORIZATION`.
- **Evidencia:**
  [DQ_DEV55_DOCKER_RESOURCE_RELEASE_AND_CT2L_READINESS.md](DQ_DEV55_DOCKER_RESOURCE_RELEASE_AND_CT2L_READINESS.md).
- **Próximo paso:** autorización A0 nueva con contenedores aún detenidos; no
  ejecutar automáticamente.

### 2026-11-18 — DQ-DEV56-H26-A0-COMPLETED-24

- **Ejecución:** una recuperación A0 en ventana exclusiva; Docker exit 0.
- **Resultado:** ranking exhaustivo 253, scores/universo/ranks/coordenadas V3
  PASS; SHA `592a9d4b...f6a7`; GT no usado.
- **Recovery:** permiso 0600 causó excepción host post-output; chmod 0644 sin
  cambio de bytes, evento Docker y supervisor terminal recuperado/idempotente.
- **Integridad:** Atlas sigue detenido, volumen D098 e históricos intactos; cero
  retry/Qwen/A2/H27/H38-H61.
- **Decisión:** `H26_A0_R0_COMPLETED`.
- **Evidencia:**
  [DQ_DEV56_H26_A0_POST_RESOURCE_RELEASE_RESULT.md](DQ_DEV56_H26_A0_POST_RESOURCE_RELEASE_RESULT.md).
- **Próximo paso:** corregir permisos de output y preparar autorización A2/R1;
  no iniciarla automáticamente.

### 2026-11-18 — DQ-DEV57-H26-A2-R1-COMPLETED-25

- **Publicación:** helper/worker nuevos publican 0644 atómico no-clobber; tests
  cross-UID e integración F511 CPU PASS.
- **Linaje:** respuesta humana 1 y ES1 congelados, sin modificación/GT/Qwen.
- **Resultado:** A2/R1 completo 253, ranking `f6042894...64a0`, scores/universo
  V3 PASS, supervisor directo e idempotencia PASS.
- **Recursos:** Atlas detenido, PSI 0, RAM mínima ~84,78 GB, cero compute final.
- **Integridad:** A0/H26/volumen D098/intentos/H38-H61 intactos.
- **Decisión:** `H26_A2_R1_COMPLETED`.
- **Evidencia:** [DQ_DEV57_H26_A2_R1_EXECUTION_RESULT.md](DQ_DEV57_H26_A2_R1_EXECUTION_RESULT.md).
- **Próximo paso:** preparar nueva autorización A2/R2 con ES2; no iniciarla.

### 2026-11-18 — DQ-DEV58-H26-A2-R2-COMPLETED-26

- **Linaje:** ES2 y respuestas humanas 1/2 congeladas, orden cronológico.
- **Resultado:** A2/R2 253 candidatos, ranking `4cae4850...d23a`, scores/universo
  V3 PASS, publicación 0644 y supervisor/idempotencia PASS.
- **No-GT:** Jaccard@10 y transiciones Top-10/Top-1 A0/R1/R2 reportadas sin
  interpretación de precisión geográfica.
- **Integridad:** A0/R1/H26/volumen/intentos/H38-H61 intactos; no R3/E3/Qwen/H27.
- **Decisión:** `H26_A2_R2_COMPLETED`.
- **Evidencia:**
  [DQ_DEV58_H26_A2_R2_EXECUTION_AND_RANKING_COMPARISON.md](DQ_DEV58_H26_A2_R2_EXECUTION_AND_RANKING_COMPARISON.md).
- **Próximo paso:** congelar bundle H26 A0-A3 y esperar cohorte completa antes de
  evaluación con referencias; no iniciar R3/E3.

### 2026-11-18 — DQ-DEV59-H26-BUNDLE-COHORT-27

- **Bundle:** H26 A0-A3 hasta R2 completo/inventariado; aliases y ausencias
  explícitos; referencias/GT cerrados.
- **Cohorte:** H27-H37 solo ES0 real; 0 turns/questions/answers/rankings.
- **Planes:** 7 A0 CT2L y 7 Qwen E0 pending; CT2L E0 espera consulta inglesa.
- **Restante:** 42 CT2L, 21 Qwen, 21 respuestas; cero retries/auto-next.
- **Runtime:** Atlas detenido, cero compute; V3/V5.7/publicador conservados.
- **Decisión:** `H26_BUNDLE_AND_COHORT_READY`.
- **Evidencia:** [DQ_DEV59_H26_BUNDLE_AND_COHORT_READINESS.md](DQ_DEV59_H26_BUNDLE_AND_COHORT_READINESS.md).
- **Próximo paso:** autorizar solo H27/A0-R0, freeze y detenerse.

### 2026-11-18 — DQ-DEV60-H27-A0-COMPLETED-28

- **Resultado:** H27 A0/R0 253 candidatos, ranking `ef27a1e1...806f`, scores y
  universo V3 PASS, publicación 0644, supervisor/idempotencia PASS.
- **Reutilización:** A2/R0 alias exacto de A0/R0.
- **Aislamiento:** H28-H37 intactos; no Qwen/preguntas/respuestas/GT.
- **Qwen next:** snapshot/request E0 existen, pero falta plan paired/worker
  integrado CPU-tested antes de autorizar.
- **Decisión:** `H27_A0_R0_COMPLETED`.
- **Evidencia:** [DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md](DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md).
- **Próximo paso:** preparar Qwen H27/E0 CPU-only; no ejecutarlo ni iniciar H28.

### 2026-11-18 — DQ-DEV61-H27-QWEN-READINESS-29

- **Contrato:** paired/compile_en E0, ES0 exacto, 1 load/call, generación
  determinista, artefacto histórico + proyección CompilerPort.
- **Identidad:** worker histórico y seis dependencias hash-bound; snapshot Qwen
  metadata-assisted PASS.
- **CPU:** adapter/supervisor/publicación/rechazos/idempotencia y dry-run PASS.
- **Estado:** request Qwen pending, 0 inferencias; CT2L E0 no materializado.
- **Integridad:** H27 A0/H26/cohorte/D098/H28-H37/H38-H61 intactos.
- **Decisión:** `H27_QWEN_READY_FOR_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV61_H27_QWEN_PAIRED_ADAPTER_READINESS.md](DQ_DEV61_H27_QWEN_PAIRED_ADAPTER_READINESS.md).
- **Próximo paso:** preflight/autorización Qwen E0, ejecutar/freeze y detenerse.

### 2026-11-18 — DQ-DEV61-AUDIT-ACTIVE-GENERATOR-30

- **H26:** selector determinista CT2L Top-20 + OSM/F3, ejecutado.
- **D098:** selector determinista FreeText distinto, ejecutado E0-E2; runtime
  actualmente detenido y estado persistido.
- **Qwen3-8B:** construcción textual inglesa, no selector de pregunta.
- **Qwen3-VL:** verificador visual posterior/reranker separado; 0 calls en
  sesiones DialogueVPR elegibles, no generador activo.
- **DQ-Pilot:** no implementado/integrado/ejecutado.
- **Decisión:** `DIALOGUEVPR_DETERMINISTIC_ACTIVE_CONFIRMED` con variantes H26 y
  D098 separadas.
- **Evidencia:**
  [DQ_DEV61_DIALOGUEVPR_ACTIVE_GENERATOR_AUDIT.md](DQ_DEV61_DIALOGUEVPR_ACTIVE_GENERATOR_AUDIT.md).
- **Próximo paso:** continuar H27-H37 con policy H26 determinista; no mezclar
  respuestas de D098, visual o DQ-Pilot.

### 2026-11-18 — DQ-DEV62-VISUAL-QUESTIONER-31

- **Arquitectura:** nueva policy Qwen3-VL ASK/STOP que selecciona/formula, no
  verificador post-pregunta ni reranker.
- **Reuso:** D105 aliases, D106 materialización/worker, D109 prompt, geometría y
  F3; panel A3/E0 nuevo, no panel D109/A0 incompatible.
- **Integración:** orquestador literal y QuestionPolicyPort futuro DQ-Pilot;
  backend/frontend contracts añadidos pero runtime no activado.
- **Piloto H26:** profile/request/auth pending, validate-only CPU PASS, 0 GPU.
- **Tests:** 52 Python y 59 frontend; Atlas detenido/D098 preservado.
- **Decisión:** `VISUAL_DIALOGUEVPR_IMPLEMENTED_READY_FOR_PILOT`.
- **Evidencia:**
  [DQ_DEV62_DIALOGUEVPR_QWEN3VL_QUESTION_GENERATOR_IMPLEMENTATION.md](DQ_DEV62_DIALOGUEVPR_QWEN3VL_QUESTION_GENERATOR_IMPLEMENTATION.md).
- **Próximo paso:** autorización GPU de una inferencia H26 E0 y revisión blind;
  no ejecutar cohorte completa.

### 2026-11-18 — DQ-DEV63-H26-PANEL-GATE-32

- **Panel:** 4 imágenes/secuencias, asociaciones únicas, hashes y quality metadata
  válidos; auditoría CPU 0 duplicados/near-duplicates.
- **Bloqueo:** falta revisión humana visual de utilidad, representatividad,
  grounding y answerability; no se sustituye por dHash/quality_score.
- **Acción:** paquete ciego I1-I4 preparado; 0 stable-swap/auth/GPU.
- **Integridad:** H26/H27/D098/H38-H61 intactos, Atlas detenido.
- **Decisión:** `H26_VISUAL_E0_BLOCKED_BY_PANEL`.
- **Evidencia:** [DQ_DEV63_H26_VISUAL_QUESTION_GPU_PILOT_RESULT.md](DQ_DEV63_H26_VISUAL_QUESTION_GPU_PILOT_RESULT.md).
- **Próximo paso:** completar review humano hash-bound; después nuevo gate/auth.

### 2026-11-18 — DQ-DEV64-H26-VISUAL-PREIMPORT-33

- **Review:** cuatro imágenes declaradas acceptable/representative por usuario;
  panel aprobado, semántica/answerability diferida post-pregunta.
- **Gate:** stable-swap y validate-only PASS; autorización única creada/consumida.
- **Fallo:** launcher usa Python host sin Torch, antes de modelo/CUDA/inferencia.
- **Persistencia:** failure/supervisor externos, 0 retries, sin ASK/STOP/fallback.
- **Integridad:** H26/H27/D098/H38-H61 intactos, Atlas detenido.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV64_H26_VISUAL_PANEL_REVIEW_AND_GPU_PILOT_RESULT.md](DQ_DEV64_H26_VISUAL_PANEL_REVIEW_AND_GPU_PILOT_RESULT.md).
- **Próximo paso:** launcher Docker F511 hash-bound, nuevas identidades/auth.

### 2026-11-18 — DQ-DEV65-H26-VISUAL-TRITON-34

- **Launcher:** Docker F511 real, image ID verificado, red/rootfs read-only y
  mounts mínimos; policy/worker/panel/prompt conservados.
- **Validate:** detectó XGrammar ausente y después pasó con dependencias D114.1
  read-only; 13 tests focales PASS, cero modelo/GPU/inferencias.
- **Gate:** `stable-swap-v2` PASS; Atlas detenido, cero compute; autorización
  nueva one-shot creada y consumida, sin reutilizar DQ-DEV.6.4.
- **Ejecución:** una carga y una llamada; fallo tras cargar modelo y antes del
  primer token porque Triton no puede mapear su SO desde tmpfs `noexec`.
- **Persistencia:** attempt/supervisor/failure/telemetry congelados; 0 retries,
  sin ASK/STOP/ABSTAIN/pregunta/fallback.
- **Integridad:** H26/H27/D098/H38-H61 intactos; Atlas detenido al cierre.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV65_H26_VISUAL_DOCKER_LAUNCHER_RETRY_RESULT.md](DQ_DEV65_H26_VISUAL_DOCKER_LAUNCHER_RETRY_RESULT.md).
- **Próximo paso:** caché Triton writable/ejecutable aislada, nuevas identidades,
  preflight y autorización; no reintentar automáticamente.

### 2026-11-18 — DQ-DEV66-H26-VISUAL-JSON-LIMIT-35

- **Cache:** tmpfs Triton privado `exec`; `/tmp` mantiene `noexec`; rootfs
  read-only, red none y capacidades eliminadas. Carga SO con `ctypes` PASS.
- **Validate/gate:** inputs byte-exactos, stable-swap PASS, Atlas detenido, cero
  compute; autorización nueva one-shot creada y consumida.
- **Ejecución:** una carga y una generación; 160 tokens, 160 calls XGrammar,
  primer token y cache Triton funcional; máximo observado 18.130 MiB GPU.
- **Fallo:** salida alcanza `max_new_tokens=160` sin cerrar JSON; parse falla y el
  worker no publica raw, response o commit.
- **Persistencia:** attempt/supervisor/failure/telemetry congelados, 0 retries,
  sin ASK/STOP/ABSTAIN/pregunta/fallback.
- **Integridad:** H26/H27/D098/H38-H61 intactos; Atlas detenido al cierre.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV66_H26_VISUAL_TRITON_CACHE_FIX_AND_INFERENCE_RESULT.md](DQ_DEV66_H26_VISUAL_TRITON_CACHE_FIX_AND_INFERENCE_RESULT.md).
- **Próximo paso:** decidir y congelar presupuesto mayor o contrato compacto en
  una fase nueva; no reintentar ni avanzar a E1 automáticamente.

### 2026-11-18 — DQ-DEV67-H26-VISUAL-SEMANTIC-REJECT-36

- **Cambio:** 512 tokens y worker V2 que persiste raw antes de parse; contrato,
  prompt, panel, contexto, policy y modelo conservados.
- **Gate:** validate Docker/Triton/raw/512 y stable-swap PASS; autorización nueva
  one-shot creada y consumida, anteriores no reutilizadas.
- **Ejecución:** una carga/llamada; 195 tokens, stop token, JSON/schema/commit y
  grounding candidato-imagen/OSM PASS; máximo observado 18.130 MiB GPU.
- **ASK rechazado:** pregunta sobre nombre de establecimiento con cierre verde;
  justificación filtra aliases, pregunta presupone existencia y tipo no coincide.
- **Persistencia:** raw/response/telemetry/commit/validación congelados, 0 retries,
  sin respuesta humana, reparación, fallback o E1.
- **Integridad:** H26/H27/D098/H38-H61 intactos; Atlas detenido al cierre.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV67_H26_VISUAL_JSON_BUDGET_AND_INFERENCE_RESULT.md](DQ_DEV67_H26_VISUAL_JSON_BUDGET_AND_INFERENCE_RESULT.md).
- **Próximo paso:** endurecer validación host de campos libres, presuposición y
  coherencia de tipo bajo una identidad nueva; no reintentar automáticamente.

### 2026-11-18 — DQ-DEV68-H26-VISUAL-GLOBAL-CONSISTENCY-37

- **Policy:** prompt V2 explicita proxy Mapillary, preguntas abiertas, coherencia
  de tipo y no aliases en campos naturales; worker V3 valida antes de publicar.
- **Tests/gates:** regresión DQ-DEV.6.7 y casos semánticos PASS; validate PASS;
  stable-swap inicial bloqueado por RAM transitoria y segundo PASS sin cambios.
- **Ejecución:** una carga/llamada, 201 tokens, stop token, JSON/schema PASS;
  máximo observado 18.312 MiB GPU.
- **Mejora:** pregunta abierta y coherente `object_presence`, sin presuposición,
  fugas o corrupción en el texto visible.
- **Rechazo global:** alias I1 en justificación y O5-O8 fuera del par C1/C2;
  raw/failure/telemetry preservados, sin response/commit/retry.
- **Integridad:** H26/H27/D098/H38-H61 intactos; Atlas detenido al cierre.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV68_H26_VISUAL_SEMANTIC_QUESTION_VALIDATION_RESULT.md](DQ_DEV68_H26_VISUAL_SEMANTIC_QUESTION_VALIDATION_RESULT.md).
- **Próximo paso:** reforzar consistencia justificación/refs OSM con par elegido
  bajo identidad nueva; no reintentar ni avanzar a E1 automáticamente.

### 2026-11-18 — DQ-DEV69-H26-VISUAL-GROUNDING-V3-38

- **Contrato:** evidencia anidada y `oneOf` por candidato restringe imagen/OSM;
  host valida distintos, duplicados y utilidad sin reescribir.
- **Gate:** tests, validate XGrammar y stable-swap PASS; autorización one-shot
  creada/consumida, anteriores no reutilizadas.
- **Ejecución:** una carga/llamada, 257 tokens, stop token; máximo observado
  18.130 MiB GPU.
- **Éxito parcial:** grounding C1/I1/O1-O4 y C4/I4/O9-O13 PASS; justificación sin
  aliases y discriminativa.
- **Bloqueo:** pregunta/justificación alcanzan 140/240 con fragmentos; adaptador
  legado V1 rechaza nueve OSM globales válidos en V3. Sin response/commit/retry.
- **Integridad:** H26/H27/D098/H38-H61 intactos; Atlas detenido al cierre.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV69_H26_VISUAL_GROUNDING_CONTRACT_RESULT.md](DQ_DEV69_H26_VISUAL_GROUNDING_CONTRACT_RESULT.md).
- **Próximo paso:** materialización V3 directa y prevención de límites textuales
  bajo identidad nueva; no reintentar ni avanzar a E1 automáticamente.

### 2026-11-18 — DQ-DEV610-H26-VISUAL-DIRECT-V3-39

- **Materialización:** contrato V3 directo conserva árbol anidado y nueve refs;
  proyección plana lossless; conversión V1 con pérdida se rechaza.
- **Texto:** schema 300/500 y validador de completitud; prompt pide brevedad y
  frases cerradas. Tests/validate/stable-swap PASS.
- **Ejecución:** una carga/llamada, 248 tokens, stop token, response/commit PASS;
  máximo observado 18.136 MiB GPU.
- **Éxito técnico:** grounding, materialización, compatibilidad lossless e
  integridad textual PASS.
- **Rechazo semántico:** «frente a» fusiona alternativas de candidatos como
  relación no grounded; tipo incoherente y sin opción neutral explícita.
- **Integridad:** H26/H27/D098/H38-H61 intactos; Atlas detenido al cierre.
- **Decisión:** `H26_VISUAL_E0_FAILED`.
- **Evidencia:** [DQ_DEV610_H26_VISUAL_V3_MATERIALIZATION_AND_TEXT_LIMITS_RESULT.md](DQ_DEV610_H26_VISUAL_V3_MATERIALIZATION_AND_TEXT_LIMITS_RESULT.md).
- **Próximo paso:** restringir comparativas cross-candidate y exigir opción neutral
  bajo identidad nueva; no reintentar ni avanzar a E1 automáticamente.

### 2026-11-18 — DQ-DEV611-H26-VISUAL-FREEZE-40

- **Policy:** scope explícito distingue observación, comparación y relación local;
  comparativas requieren neutral y relaciones candidato sustentado.
- **Gate:** tests/validate/stable-swap PASS; autorización final H26 one-shot
  creada/consumida.
- **Ejecución:** una carga/llamada, 204 tokens, stop token; máximo observado
  18.304 MiB GPU.
- **Grounding:** C1/I1/O1-O4 y C2/I2/sin OSM PASS; texto completo PASS.
- **Rechazo:** aliases en justificación; pregunta de presencia declarada relación;
  scope comparison sin comparación ni neutral. Sin response/commit/retry.
- **Integridad:** H26/H27/D098/H38-H61 intactos; Atlas detenido al cierre.
- **Decisión:** `H26_VISUAL_E0_FAILED`; congelar ajustes automáticos H26.
- **Evidencia:** [DQ_DEV611_H26_VISUAL_COMPARATIVE_SEMANTICS_RESULT.md](DQ_DEV611_H26_VISUAL_COMPARATIVE_SEMANTICS_RESULT.md).
- **Próximo paso:** decisión humana explícita sobre evaluar policy en otra cohorte
  development predeclarada o rediseñar; no continuar H26 ni E1 automáticamente.

### 2026-11-18 — DQ-DEV612-VISUAL-CONTRACT-REDESIGN-41

- **Auditoría:** DQ-DEV.6.2-6.11 clasificado por infraestructura, contrato,
  generación, semántica y evidencia proxy; H26 cerrado para calibración.
- **Diseño:** V6 mínimo discriminado ASK/STOP/ABSTAIN; ASK conserva pregunta y
  grounding anidado, elimina type/scope/relation/justification redundantes.
- **Trazabilidad:** sidecar host con hashes/gates; utilidad/contestabilidad quedan
  unverified y no se genera explicación decorativa.
- **CPU:** prototipo no conectado a runtime; 71 tests PASS sobre contratos y raws
  históricos; 0 GPU/modelos/CT2L/GT/H38-H61.
- **Decisión:** `VISUAL_CONTRACT_REDESIGN_RECOMMENDED`; V5 e H26 congelados.
- **Evidencia:** [DQ_DEV612_VISUAL_QUESTION_CONTRACT_REDESIGN.md](DQ_DEV612_VISUAL_QUESTION_CONTRACT_REDESIGN.md).
- **Próximo paso:** decisión humana sobre cohorte development distinta y
  predeclarada para evaluar V6; no ejecutar automáticamente H27-H37, E1 o DQ-Pilot.

### 2026-11-18 — DQ-DEV613-VISUAL-V6-INTEGRATION-42

- **Integración:** contrato/worker/sidecar/adaptador iterativo V6 versionados, no
  registrados en Atlas; V5 histórico preservado.
- **Cohorte:** H27 provisional por ranking congelado y 3 evidencias cacheadas
  distintas; restantes excluidos por ranking no materializado.
- **Protocolo:** métricas separan técnica/semántica/utilidad, rúbrica ciega a GT y
  una llamada/0 retries; n=1 solo piloto contractual.
- **Autorización:** Mapillary previa no cubre 8B; request nuevo pending. Validate
  Docker PASS con 0 cargas/inferencias/GPU.
- **Decisión:** `VISUAL_V6_READY_FOR_AUTHORIZED_EVALUATION`.
- **Evidencia:** [DQ_DEV613_VISUAL_V6_INTEGRATION_AND_EVALUATION_PLAN.md](DQ_DEV613_VISUAL_V6_INTEGRATION_AND_EVALUATION_PLAN.md).
- **Próximo paso:** aprobación humana del protocolo y autorización específica 8B
  H27/E0; no ejecutar automáticamente, no respuesta humana ni E1.

### 2026-11-18 — DQ-DEV614-H27-V6-AUTH-BLOCK-43

- **Identidad:** V6/cohorte/protocolo H27 v4 íntegros; ranking H27 congelado y
  tres evidencias elegibles preservadas.
- **Bloqueo:** request `PENDING_NEW_EXPLICIT_AUTHORIZATION`, sin aprobación ni
  permiso GPU; autorización Mapillary histórica no cubre Qwen3-VL-8B.
- **Ejecución:** 0 stable-swap consumible, GPU, cargas, inferencias, raw o
  decisiones; Atlas detenido y cero compute.
- **Decisión:** `H27_VISUAL_V6_BLOCKED_BY_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV614_H27_VISUAL_V6_REAL_INFERENCE_RESULT.md](DQ_DEV614_H27_VISUAL_V6_REAL_INFERENCE_RESULT.md).
- **Próximo paso:** recibir aprobación humana explícita hash-bound; después nuevo
  stable-swap-v2 y una sola llamada. No ejecutar automáticamente ni avanzar a E1.

### 2026-11-18 — DQ-DEV614-H27-V6-WORKER-FAIL-44

- **Autorización/preflight:** aprobación explícita one-shot y stable-swap PASS;
  autorización consumida, F511/Atlas/compute/hashes correctos.
- **Ejecución:** una carga/llamada, 189 tokens y 18.048 MiB máximos observados;
  cero retries/fallback.
- **Fallo:** wrapper dinámico V7 conserva `context=` pero soporte exige `history=`;
  TypeError tras generación y antes de persistir raw.
- **Salida:** failure/telemetry/supervisor congelados; sin ASK/STOP/ABSTAIN,
  response, commit, revisión o E1.
- **Decisión:** `H27_VISUAL_V6_FAILED`.
- **Evidencia:** [DQ_DEV614_H27_VISUAL_V6_REAL_INFERENCE_RESULT.md](DQ_DEV614_H27_VISUAL_V6_REAL_INFERENCE_RESULT.md).
- **Próximo paso:** nueva identidad y autorización solo tras seam CPU que cubra la
  llamada expandida post-generación; no reintentar automáticamente.

### 2026-11-18 — DQ-DEV615-H27-V8-REPAIR-45

- **Causa/corrección:** se eliminan wrappers textuales del worker; V8 llama un
  finalizador explícito con context/history y raw durable primero.
- **Seam CPU:** ASK/STOP/ABSTAIN, fallos JSON/grounding/temporal/persistencia,
  sidecar/response/telemetry/commit y hashes cubiertos end-to-end.
- **Docker:** validate-only F511 PASS, cero cargas/inferencias/CUDA; modo execute
  bloqueado en esta fase.
- **Readiness:** H27/prompt/schema/cohorte intactos; autorización DQ-DEV.6.14
  consumida; nueva solicitud pending y no aprobada.
- **Decisión:** `H27_V6_WORKER_READY_FOR_NEW_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV615_H27_V6_WORKER_INTEGRATION_REPAIR.md](DQ_DEV615_H27_V6_WORKER_INTEGRATION_REPAIR.md).
- **Próximo paso:** aprobación humana explícita nueva; después stable-swap y una
  sola llamada. No ejecutar automáticamente ni avanzar a E1.

### 2026-11-18 — DQ-DEV616-H27-V8-ASK-46

- **Autorización/gate:** aprobación one-shot y stable-swap PASS; F511/Atlas/
  compute/RAM/PSI/hashes correctos.
- **Ejecución:** una carga/llamada, 189 tokens, 18.048 MiB máximos; raw-first,
  sidecar, response, telemetry y commit PASS; cero retries/fallback.
- **ASK:** pregunta sobre intersección, fachada de piedra gris y carteles; C1/I1 y
  C2/I2 grounded, 12 refs OSM lossless.
- **Utilidad:** rasgos estables y no temporales; discriminación, observabilidad y
  presuposición pendientes de revisión independiente, sin claim Recall.
- **Paquete:** blind review preparado sin GT/coordenadas/ranks/scores/IDs reales;
  no se solicita respuesta ni E1.
- **Decisión:** `H27_VISUAL_V6_ASK_READY_FOR_BLIND_REVIEW`.
- **Evidencia:** [DQ_DEV616_H27_VISUAL_V6_WORKER_V8_INFERENCE_RESULT.md](DQ_DEV616_H27_VISUAL_V6_WORKER_V8_INFERENCE_RESULT.md).
- **Próximo paso:** revisión independiente de calidad; no responder pregunta ni
  ejecutar E1 automáticamente.

### 2026-11-18 — DQ-DEV617-H27-BLIND-REJECT-47

- **Fuente:** paquete ciego H27 íntegro, sin GT/coordenadas/ranks/scores/IDs reales;
  0 GPU/modelos/CT2L/E1.
- **Límite:** interfaz sin visión; imágenes verificadas por hash pero no
  inspeccionadas perceptualmente; grounding/discriminación quedan uncertain.
- **Rúbrica:** pregunta comprensible, estabilidad mixed; observabilidad NO y
  presuposición/seguridad FAIL porque exige identificar una intersección.
- **Decisión:** `H27_VISUAL_V6_QUESTION_REJECTED_BY_BLIND_REVIEW`.
- **Evidencia:** [DQ_DEV617_H27_VISUAL_V6_BLIND_QUESTION_REVIEW.md](DQ_DEV617_H27_VISUAL_V6_BLIND_QUESTION_REVIEW.md).
- **Próximo paso:** no respuesta humana ni E1; decisión humana sobre rediseño o
  evaluación en otra cohorte development, sin ajustar automáticamente H27.

### 2026-11-18 — DQ-DEV618-VISUAL-ANSWERABILITY-V7-48

- **Diagnóstico:** V6 no distingue observación local de identificación geográfica;
  H27 exige potencialmente mapa/nombres/conocimiento previo.
- **Diseño:** V7 conserva schema V6 y añade prompt/gate de contestabilidad,
  temporalidad y presuposición; no genera type/scope/justification ni reescribe.
- **Separación:** host decide riesgos deterministas; observabilidad, grounding
  fotográfico y discriminación requieren revisión perceptual ciega.
- **CPU:** prototipo/fixtures 56 PASS, 0 GPU/modelos/CT2L/GT; H26/H27 solo
  regresiones históricas.
- **Decisión:** `VISUAL_ANSWERABILITY_REDESIGN_RECOMMENDED`.
- **Evidencia:** [DQ_DEV618_VISUAL_QUESTION_ANSWERABILITY_REDESIGN.md](DQ_DEV618_VISUAL_QUESTION_ANSWERABILITY_REDESIGN.md).
- **Próximo paso:** predeclarar cohorte fuera de H26/H27, materializar rankings en
  fase CT2L separada y revisar perceptualmente antes de respuestas/E1.

### 2026-11-18 — DQ-DEV619-V7-RANKING-BLOCK-49

- **Integración:** Worker V9 explícito, raw-first, contestabilidad V7 y seam CPU;
  Docker F511 validate-only PASS, 0 cargas/inferencias.
- **Rankings:** H28/H29/H31/H33/H36/H37 predeclarados; no hay rankings 253
  materializados y Top-50/100 históricos se rechazan como sustituto.
- **Plan:** seis llamadas CT2L separadas, 0 retries/batching, outputs exhaustivos;
  solicitud pending no aprobada y ninguna GPU ejecutada.
- **Cohorte/métricas:** criterios objetivos y denominador seis congelados antes de
  VLM; revisión perceptual obligatoria, sin tasa mínima ASK ni Recall claim.
- **Decisión:** `VISUAL_V7_BLOCKED_BY_RANKING_PREPARATION`.
- **Evidencia:** [DQ_DEV619_VISUAL_V7_INTEGRATION_AND_COHORT_PREPARATION.md](DQ_DEV619_VISUAL_V7_INTEGRATION_AND_COHORT_PREPARATION.md).
- **Próximo paso:** autorización humana específica CT2L para fase R; no ejecutar
  VLM/E1/GT ni seleccionar cohorte antes de congelar rankings.

### 2026-11-18 — DQ-DEV620-V7-COHORT-READY-50

- **CT2L:** autorización/preflight PASS; seis A0/R0 exhaustivos 253 completados,
  hashes/scores/orden/ties/call IDs validados, 0 retries/batching.
- **Cohorte:** H28/H29/H31/H33/H36/H37, 6/6 elegibles por criterios objetivos;
  denominador completo, cero GT/píxeles/VLM en selección.
- **Protocolo:** V7 visual queda pending autorización separada, una llamada por
  consulta, revisión perceptual y métricas técnica/semántica/utilidad separadas.
- **Preservación:** H26/H27/D098/H38-H61 intactos; no VLM/Qwen textual/E1.
- **Decisión:** `V7_COHORT_READY_FOR_VISUAL_AUTHORIZATION`.
- **Evidencia:** [DQ_DEV620_CT2L_EXHAUSTIVE_RANKINGS_AND_V7_COHORT.md](DQ_DEV620_CT2L_EXHAUSTIVE_RANKINGS_AND_V7_COHORT.md).
- **Próximo paso:** autorización humana visual específica; no ejecutar
  automáticamente ni solicitar respuestas humanas.

### 2026-11-18 — DQ-DEV621-V7-CACHE-ENV-FAIL-51

- **Gate:** cohorte N=6, seis paquetes validate-only, autorización y stable-swap
  PASS; cero cambios a V7/cohorte.
- **Fallo:** H28 aborta pre-modelo por entorno cache `dq621-*` incompatible con
  policy congelada `dq66-*`; 0 cargas/inferencias/tokens.
- **Campaña:** stop-on-first-technical-failure; H29/H31/H33/H36/H37 no ejecutadas;
  N=6 conserva 1 fallo + 5 no ejecutadas.
- **Corrección:** runner prospectivo corregido/testeado; autorización H28 consumida,
  no retry ni reanudación.
- **Decisión:** `VISUAL_V7_EVALUATION_FAILED`.
- **Evidencia:** [DQ_DEV621_VISUAL_V7_FROZEN_COHORT_EVALUATION.md](DQ_DEV621_VISUAL_V7_FROZEN_COHORT_EVALUATION.md).
- **Próximo paso:** nueva identidad/autorización/preflight para recuperación; no
  ejecutar automáticamente ni E1/respuestas humanas.

### 2026-11-06 — P2-04-CONTINUATION-BLOCKED-01

- **Tarea:** registrar aprobación humana de E0 y generar E1–E3 mediante contrato
  continuation-v2.
- **Resultado:** E0 se registró como `APPROVED_WITHOUT_CHANGES` y quedó ligada
  por hash al parent histórico. Los 71 tests CPU pasan. `stable-swap-v1` bloqueó
  antes de crear autorización por un proceso compute ajeno de otro proyecto;
  cero inferencias E1–E3.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-e0-human-review-v1.json`
  y `results/generated/dialogue-v3-en-cartographic-continuation-blocked-v2.json`.
- **Decisiones:** no detener el proceso ajeno, no crear autorización innecesaria y
  no crear bundles de continuación o composición parciales.
- **Bloqueos:** PID 2433323, `/home/dataai/Projects/MaJor/.venv/bin/python`, con
  2.513 MiB GPU; el swap sigue casi lleno aunque estable.
- **Próximo paso:** cuando el proceso termine, repetir preflight y solicitar una
  autorización continuation-v2 nueva ligada a review, parent, runner y validador.

### 2026-11-05 — P2-04-VALIDATOR-FIX-01

- **Tarea:** corregir el falso positivo de idioma de E0 y preparar continuación
  E1–E3 sin inferencia.
- **Resultado:** `dialogue-language-evidence-v2` trata palabras compartidas como
  neutrales y exige evidencia inglesa positiva sin español inequívoco. E0 conserva
  exactamente su texto/hash y pasa controles v2 como
  `ELIGIBLE_FOR_HUMAN_REVIEW`; no está aprobada por una persona.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-validator-fix-v2.json`,
  `src/tfg_phase0/dialogue_en_cartographic.py` y
  `scripts/continue_dialogue_en_cartographic.py`; 70 tests CPU pasan.
- **Decisiones:** no modificar el rechazo v1 ni regenerar E0. La continuación usa
  contrato v2, output separado y targets exactos E1–E3. Un bundle compuesto
  exitoso declararía cuatro llamadas en dos cargas, no una sola carga total.
- **Bloqueos:** revisión humana explícita de E0 y autorización nueva de
  continuación; no se creó autorización en este BUILD.
- **Próximo paso:** el responsable revisa E0; si la aprueba, autoriza una carga y
  máximo tres llamadas E1–E3 con cero retries.

### 2026-11-05 — P2-04-REJECTED-01

- **Tarea:** generar E0–E3 con una carga Qwen3-8B tras liberar GPU.
- **Resultado:** `stable-swap-v1` pasó; se cargó el modelo y E0 produjo `I am in
  a plaza surrounded by buildings with balconies.`. El validador fail-closed la
  rechazó por `language_mismatch`; E1–E3 no se intentaron y no hubo retry.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-queries-v1/` y
  `results/generated/dialogue-v3-en-cartographic-qwen-rejected-v1.json`.
- **Decisiones:** conservar el bundle rechazado; no corregir ni aprobar E0 de
  forma automática. `plaza` es inglés válido, por lo que el detector presenta un
  posible falso positivo que exige revisión y versión nueva.
- **Bloqueos:** revisar tests y contrato del detector de idioma sin modificar el
  prompt ni los outputs históricos; después será necesaria autorización nueva.
- **Próximo paso:** nuevo BUILD CPU para corregir/versionar el validador; P2-04
  permanece sin completar.

### 2026-11-05 — P2-04-BLOCKED-01

- **Tarea:** ejecutar una carga Qwen3-8B y cuatro generaciones E0–E3.
- **Resultado:** `stable-swap-v1` bloqueó antes de cargar el modelo por un proceso
  compute ajeno y Ollama con `qwen3.8:latest` residente; cero generaciones.
- **Evidencia:**
  `results/generated/dialogue-v3-en-cartographic-qwen-blocked-v1.json`.
- **Decisiones:** no detener el proceso ajeno, no reintentar y no reutilizar la
  autorización consumida.
- **Bloqueos:** esperar a que el propietario descargue el modelo Ollama y volver a
  verificar GPU, Ollama, memoria y snapshot.
- **Próximo paso:** solicitar una autorización Qwen nueva cuando los recursos estén
  libres; P2-04 permanece sin completar.

### 2026-11-05 — P2-03

- **Tarea:** implementar la rama DialogueVPR `en_cartographic` E0–E3.
- **Resultado:** constructor y fuentes byte-exactas, prompt versionado, validador
  fail-closed, materializador `prepare/fake/real`, auditor CLIP, runner CT2L
  independiente y evaluador E/R implementados; 54 tests CPU pasan.
- **Evidencia:** `src/tfg_phase0/dialogue_en_cartographic.py`,
  `scripts/*dialogue_en_cartographic*.py`, `tests/test_dialogue_en_cartographic.py`
  y `results/generated/dialogue-v3-en-cartographic-implementation-v1/`.
- **Decisiones:** la equivalencia semántica siempre requiere revisión humana; los
  fixtures sintéticos no son resultados científicos; cada fase real exige una
  autorización inmutable separada.
- **Bloqueos:** no existen todavía E0–E3 reales ni auditoría CLIP real; Qwen, CT2L
  y evaluación no se ejecutaron.
- **Próximo paso:** `P2-04`, solo tras revisión y autorización Qwen explícita.

### 2026-11-05 — ROADMAP-01

- **Tarea:** crear la hoja de ruta permanente.
- **Resultado:** inventario inicial de fases P1–P11, matriz A0–A5, dependencias,
  bloqueos y protocolo de actualización.
- **Evidencia:** este documento; auditoría de README, decisiones, documentación,
  código, resultados y `latex-memory/`.
- **Decisiones:** A0–A5 se adopta como taxonomía de seguimiento desde esta fecha;
  no se presenta como convención histórica.
- **Bloqueos:** evaluación independiente y memoria final permanecen abiertos.
- **Próximo paso:** `P2-03`.

### 2026-11-05 — P2-02

- **Tarea:** preparar comparación DialogueVPR `literal_concatenation` frente a
  `en_cartographic`.
- **Resultado:** `DIALOGUE_V3_EN_CARTOGRAPHIC_PREPARATION_PASS`; no hubo
  inferencia.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-preparation-v1/`.
- **Decisiones:** E0–E3 son una rama paralela; preservación de negaciones de
  visibilidad; cero retries.
- **Bloqueos:** falta runner, autorización Qwen y autorización CT2L.
- **Próximo paso:** `P2-03`.

### 2026-11-05 — P3-03

- **Tarea:** evaluar la sesión DialogueVPR literal con referencia de cámara
  Mapillary.
- **Resultado:** error Top-1 468,699384→213,150783 m; celda 72→167; sin hit
  Top-10 de celda.
- **Evidencia:** `results/generated/dialogue-v3-mapillary-evaluation-v1/`.
- **Decisiones:** resultado exploratorio, no GT humano F5.4 ni mejora general.
- **Bloqueos:** evaluación independiente pendiente.
- **Próximo paso:** comparación `en_cartographic`.

### 2026-11-05 — P3-02

- **Tarea:** cerrar sesión DialogueVPR v3 literal de tres preguntas.
- **Resultado:** run terminal, cuatro rankings exhaustivos y tres claims activos.
- **Evidencia:** `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/`.
- **Decisiones:** run congelado; no reabrir ni modificar.
- **Bloqueos:** sin GT F5.4 enlazado.
- **Próximo paso:** evaluación exploratoria separada, ya completada en P3-03.

### 2026-11-18 — DQ-DEV.6.22

- **Tarea:** recuperar el runner visual V7 y verificar un preflight equivalente
  al arranque real sin consumir GPU ni autorización.
- **Resultado:** contrato DQ-DEV.6.7 centralizado sin modificarlo; runner y
  entrypoint explícitos; Docker F511 validate-only PASS hasta la frontera previa
  a model load, con CUDA no inicializada y cero inferencias/tokens.
- **Evidencia:**
  [DQ_DEV622_VISUAL_V7_CAMPAIGN_RUNNER_RECOVERY.md](DQ_DEV622_VISUAL_V7_CAMPAIGN_RUNNER_RECOVERY.md),
  campaña `dbbe3646...5be48` y preflight `1f986556...c4928`.
- **Decisión:** `VISUAL_V7_CAMPAIGN_READY_FOR_NEW_AUTHORIZATION`; campaña N=6
  preparada con H28 y solicitud pending no aprobada.
- **Bloqueos:** ninguna inferencia está autorizada; falta autorización humana
  explícita nueva y preflight operativo vigente para una fase posterior.
- **Próximo paso:** decidir si se autoriza una ejecución DQ-DEV.6.23; no iniciarla
  automáticamente.

### 2026-11-18 — DQ-DEV.6.23

- **Tarea:** ejecutar la campaña visual V7 autorizada sobre H28/H29/H31/H33/H36/H37.
- **Resultado:** seis inferencias one-shot y 989 tokens; cinco ASK aceptados
  automáticamente, H37 rechazado post-raw por contrato V6, cero fallos técnicos.
- **Evidencia:**
  [DQ_DEV623_VISUAL_V7_FROZEN_COHORT_REAL_INFERENCE.md](DQ_DEV623_VISUAL_V7_FROZEN_COHORT_REAL_INFERENCE.md),
  métricas `d4ffa120...aae6e` y manifest final `133f86b0...3f025`.
- **Decisión:** `VISUAL_V7_READY_FOR_PERCEPTUAL_REVIEW`; cinco paquetes ciegos
  pendientes, sin revisión simulada.
- **Incidencia:** H28 requirió reparación de permisos post-contenedor y supervisor
  recuperado; no se repitió la inferencia. Continuación con autorización nueva y
  presupuesto restante cinco.
- **Bloqueos:** faltan revisiones perceptuales independientes; no se confirma aún
  grounding fotográfico o capacidad discriminativa.
- **Próximo paso:** decidir si se autoriza la revisión perceptual de los cinco
  paquetes; no iniciar E1 ni respuestas humanas automáticamente.

### 2026-11-18 — DQ-DEV.6.24

- **Tarea:** revisar perceptualmente los cinco ASK V7 aceptados automáticamente.
- **Resultado:** revisión no realizada; la pasarela indicó que el modelo actual no
  admite entrada de imagen. No se sustituyeron píxeles por metadatos ni hashes.
- **Evidencia:**
  [DQ_DEV624_VISUAL_V7_INDEPENDENT_PERCEPTUAL_REVIEW.md](DQ_DEV624_VISUAL_V7_INDEPENDENT_PERCEPTUAL_REVIEW.md)
  y export ciego `aeb792d3...eda26`.
- **Decisión:** `VISUAL_V7_PERCEPTUAL_REVIEW_BLOCKED`; 0 revisadas y 5 no
  revisadas, H37 fuera de revisión como rechazo automático histórico.
- **Bloqueos:** se requiere una revisión humana independiente de las diez imágenes
  mediante las cinco plantillas congeladas.
- **Próximo paso:** decidir si se autoriza y organiza esa revisión humana separada;
  no iniciar E1 ni solicitar respuestas a las preguntas.

### 2026-11-18 — DQ-DEV.6.25

- **Tarea:** preparar un ZIP ciego autocontenido para revisión perceptual externa
  de las cinco preguntas V7 mediante ChatGPT.
- **Resultado:** paquete final de 29 archivos, cinco casos, diez imágenes y cinco
  templates vacíos; SHA-256 `9784fccd...adb47`, validación integral PASS.
- **Evidencia:**
  [DQ_DEV625_CHATGPT_EXTERNAL_PERCEPTUAL_REVIEW_PACKAGE.md](DQ_DEV625_CHATGPT_EXTERNAL_PERCEPTUAL_REVIEW_PACKAGE.md)
  y `/tmp/opencode/dq-dev625-final/DQ_DEV625_V7_BLIND_PERCEPTUAL_REVIEW.zip`.
- **Decisión:** `VISUAL_V7_EXTERNAL_REVIEW_PACKAGE_READY`.
- **Bloqueos:** la revisión externa todavía no se ha realizado ni importado.
- **Próximo paso:** entregar manualmente el ZIP a un evaluador ChatGPT con visión y
  devolver cinco JSON conformes al schema; no iniciar E1 automáticamente.

### 2026-11-18 — DQ-DEV.6.26

- **Tarea:** validar e importar cinco evaluaciones perceptuales externas V7.
- **Resultado:** importación bloqueada; el ZIP recibido es byte-exacto al paquete
  vacío DQ-DEV.6.25 y contiene cinco templates sin completar.
- **Evidencia:**
  [DQ_DEV626_VISUAL_V7_PERCEPTUAL_REVIEW_RESULTS.md](DQ_DEV626_VISUAL_V7_PERCEPTUAL_REVIEW_RESULTS.md),
  entrada `9784fccd...adb47`.
- **Decisión:** `VISUAL_V7_PERCEPTUAL_REVIEW_IMPORT_BLOCKED`; cero resultados
  importados y sin métricas perceptuales nuevas.
- **Bloqueos:** faltan cinco JSON con inspecciones, dimensiones, justificaciones,
  atestaciones y resultados globales completos.
- **Próximo paso:** solicitar/custodiar un ZIP realmente completado y ejecutar una
  nueva importación con identidad separada; no iniciar E1.

### 2026-11-18 — DQ-DEV.6.26 continuación

- **Tarea:** resolver el bloqueo con el ZIP externo completado y recalcular N=6.
- **Resultado:** cinco evaluaciones importadas byte-exactas; H36 aprobada,
  H28/H29/H31/H33 rechazadas perceptualmente y H37 rechazado automáticamente.
- **Evidencia:** ZIP `5492d478...b0d5c`, import manifest `795119af...2f0a1` y
  métricas `a185af81...f61de`.
- **Decisión:** `VISUAL_V7_PERCEPTUAL_REVIEW_COMPLETED`.
- **Limitaciones:** 4/5 fallos de grounding, presuposiciones y discriminación; una
  sola aprobación development no valida V7 de forma general.
- **Próximo paso:** decidir si H36 puede avanzar bajo autorización separada; no
  iniciar E1 ni respuestas humanas automáticamente.

### 2026-11-18 — DQ-DEV.6.27

- **Tarea:** rediseñar V8 para reducir fallos de grounding, presuposiciones y
  discriminación observados en V7.
- **Resultado:** policy V8, support/Worker V10 explícitos, raw-first, 13 tests CPU
  y fixture validate-only PASS; cero inferencias.
- **Evidencia:**
  [DQ_DEV627_VISUAL_V8_GROUNDING_AND_DISCRIMINATION_REDESIGN.md](DQ_DEV627_VISUAL_V8_GROUNDING_AND_DISCRIMINATION_REDESIGN.md)
  e integración `a9e49a18...43d9a`.
- **Decisión:** `VISUAL_V8_BLOCKED_BY_COHORT`.
- **Bloqueos:** H26-H37 ya se usó para desarrollo; H30/H32/H34/H35 no existe en
  la cohorte disponible; H38-H61 permanece sellado.
- **Próximo paso:** decidir adquisición o autorización de material development
  nuevo sin abrir H38-H61; no ejecutar V8 automáticamente.

### 2026-11-18 — DQ-DEV.6.28

- **Tarea:** integrar DialogueVPR visual V8 en el único bucle FreeText-v1 mediante
  un puerto común de políticas.
- **Resultado:** ASK/STOP/ABSTAIN/ERROR integrados; E0-E3, respuestas libres,
  actualización Qwen/CT2L y persistencia/recovery validados con fakes CPU.
- **Evidencia:**
  [DQ_DEV628_VISUAL_V8_FREETEXT_INTEGRATION.md](DQ_DEV628_VISUAL_V8_FREETEXT_INTEGRATION.md)
  y manifest `fd5e97c0...8953f`.
- **Decisión:** `VISUAL_V8_FREETEXT_INTEGRATED_CPU_ONLY`; selector legacy sigue
  activo por defecto y la factory visual permanece desactivada.
- **Orden A-E:** A integrado en CPU pero pendiente de runtime/ejecución real; B y C
  no iniciados; D sin autorización Git; E fuera del PR y no modificado.
- **Bloqueos:** perfil/context builder/invocador V10 reales, validate-only runtime,
  autorización GPU y cohorte confirmatoria independiente.
- **Próximo paso:** preparar wiring runtime V8 hash-bound y solicitud pending, sin
  ejecutar inferencia; solicitar autorización antes de cualquier GPU o respuesta.

### 2026-11-18 — DQ-DEV.6.29

- **Tarea:** preparar perfil, builder, invocador y validate-only del runtime visual
  V8 dentro de FreeText-v1.
- **Resultado:** perfil hash-bound, catálogo de 12 candidatos, panel reconstruido
  por ranking actual, invocador Worker V10 fail-closed y E0 validate-only PASS.
- **Evidencia:**
  [DQ_DEV629_VISUAL_V8_RUNTIME_PREPARATION.md](DQ_DEV629_VISUAL_V8_RUNTIME_PREPARATION.md),
  manifest final `22709532...7c3a` y validación `cc4c4848...3192a`.
- **Decisión:** `VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION`; approved/GPU false,
  máximo de llamadas/cargas 0 y runtime desactivado.
- **Bloqueos:** autorización nueva no cero, preflight actual, respuestas humanas,
  cobertura visual escasa y cohorte independiente ausente.
- **Próximo paso:** solicitar decisión/autorización explícita sobre una ejecución
  development limitada; no inferir ni activar producción automáticamente.

### 2026-11-18 — DQ-DEV.6.30

- **Tarea:** seleccionar y preparar una primera trayectoria development V8 E0 sin
  ejecutar modelos.
- **Resultado:** H28 seleccionada por cobertura/orden congelado; preflight de
  recursos, Qwen textual, CT2L, F511 y runtime V8 PASS.
- **Evidencia:**
  [DQ_DEV630_VISUAL_V8_FIRST_TRAJECTORY_PREFLIGHT.md](DQ_DEV630_VISUAL_V8_FIRST_TRAJECTORY_PREFLIGHT.md),
  preflight `875b1a4a...c23f` y manifest `3d6e2cb3...31b56`.
- **Decisión:** `VISUAL_V8_FIRST_TRAJECTORY_READY_FOR_EXPLICIT_AUTHORIZATION`;
  approved/GPU false, presupuesto efectivo cero y sin intento.
- **Bloqueos:** autorización H28/E0 1+1+1, nuevo supervisor ligado, preflight
  inmediatamente anterior; respuestas humanas/E1 requieren fase posterior.
- **Próximo paso:** esperar decisión explícita del operador; no ejecutar por haber
  superado el preflight.

### 2026-11-18 — DQ-DEV.6.31

- **Tarea:** ejecutar una única trayectoria H28/E0 V8 con Qwen textual, CT2L y
  Qwen3-VL secuenciales.
- **Resultado:** fallo técnico tras carga/generación Qwen textual al publicar el
  JSON por permisos de `/run-output`; CT2L y Qwen3-VL no se iniciaron.
- **Evidencia:**
  [DQ_DEV631_VISUAL_V8_H28_E0_EXECUTION.md](DQ_DEV631_VISUAL_V8_H28_E0_EXECUTION.md),
  manifest `7c51ef8c...74ac12` y supervisor `9736fb0c...45943`.
- **Decisión:** `VISUAL_V8_H28_E0_TECHNICAL_FAILED`; consumo 1 Qwen call/load,
  cero retries/fallback y cero preguntas/respuestas.
- **Bloqueos:** permisos/UID de output deben validarse antes de model load; una
  recuperación exige identidad, preflight, output y autorización nuevos.
- **Próximo paso:** decidir expresamente si autorizar una recuperación Qwen; no
  reintentar ni continuar CT2L/VLM automáticamente.

### 2026-11-18 — DQ-DEV.6.32

- **Tarea:** corregir prospectivamente la publicación atómica Qwen sin repetir la
  inferencia consumida.
- **Resultado:** causa UID/GID confirmada; raíz nueva 1000:1000 modo 0750 y seis
  seams F511 de atomic_write PASS con `--user 1000:1000`.
- **Evidencia:**
  [DQ_DEV632_QWEN_TEXT_ATOMIC_PUBLICATION_RECOVERY.md](DQ_DEV632_QWEN_TEXT_ATOMIC_PUBLICATION_RECOVERY.md),
  manifest `2a6b47c3...1efd4`.
- **Decisión:** `QWEN_TEXT_PUBLICATION_RECOVERY_READY_FOR_AUTHORIZATION`; solicitud
  pending, approved/GPU false y presupuesto cero.
- **Bloqueos:** repetir Qwen requiere autorización independiente, nuevo preflight y
  supervisor ligado a la identidad corregida.
- **Próximo paso:** esperar decisión explícita; no inferir por haber pasado seams.

### 2026-11-18 — DQ-DEV.6.33

- **Tarea:** recuperar H28/E0 con UID/GID corregidos y ejecutar Qwen, CT2L y VLM
  secuencialmente.
- **Resultado:** Qwen textual completó y publicó output; CT2L falló antes del modelo
  por mount anidado bajo `/workspace/integrated` read-only; VLM no se inició.
- **Evidencia:**
  [DQ_DEV633_VISUAL_V8_H28_E0_RECOVERY_EXECUTION.md](DQ_DEV633_VISUAL_V8_H28_E0_RECOVERY_EXECUTION.md),
  manifest `fbaad487...95ec8` y supervisor `bd14304b...7129f`.
- **Decisión:** `VISUAL_V8_H28_E0_RECOVERY_PARTIAL_TECHNICAL_FAILED`; consumo 1
  Qwen call/load, CT2L/VLM cero, sin retry/fallback.
- **Bloqueos:** corregir layout de mounts CT2L con seam exacto; repetir CT2L exige
  nueva identidad, preflight y autorización. Qwen congelado solo puede reutilizarse
  si una autorización posterior lo permite expresamente.
- **Próximo paso:** esperar decisión; no reintentar CT2L ni iniciar VLM/E1.

### 2026-11-18 — DQ-DEV.6.34

- **Tarea:** auditar comandos Docker CT2L/V10 y preparar recovery H28/E0 sin
  repetir Qwen.
- **Resultado:** layout separado code/resources/output; seams F511 CT2L y V10
  PASS; cadena contractual completa validate-only PASS sin modelos.
- **Evidencia:**
  [DQ_DEV634_DOCKER_RUNTIME_AUDIT_AND_H28_E0_RECOVERY.md](DQ_DEV634_DOCKER_RUNTIME_AUDIT_AND_H28_E0_RECOVERY.md),
  validación `1fc0db97...b344c` y manifest `196f7f3d...fd36f`.
- **Decisión:** `VISUAL_V8_H28_E0_INFRASTRUCTURE_READY_FOR_AUTHORIZATION`; Qwen E0
  reutilizado, solicitud pending y presupuesto efectivo cero.
- **Bloqueos:** autorización nueva CT2L 1 + VLM 1, preflight actual y ejecución
  one-shot; seam no garantiza éxito de inferencia.
- **Próximo paso:** esperar autorización explícita; no ejecutar por readiness.

### 2026-11-18 — DQ-DEV.6.35

- **Tarea:** continuar H28/E0 desde Qwen congelado con CT2L y Worker V10 reales.
- **Resultado:** CT2L completó ranking 253; V10 generó raw ASK pero contrato V6 lo
  rechazó por relación espacial dependiente; decisión común ERROR.
- **Evidencia:**
  [DQ_DEV635_VISUAL_V8_H28_E0_CONTINUATION.md](DQ_DEV635_VISUAL_V8_H28_E0_CONTINUATION.md),
  ranking `7c1f10ff...0f7a6` y manifest `793166e4...d1064`.
- **Decisión:** `VISUAL_V8_H28_E0_COMPLETED_WITH_REJECTED_RAW_ASK`; Qwen 0,
  CT2L 1, VLM 1, cero retries/fallback/respuestas/E1.
- **Limitaciones:** cobertura visual 12/253 y panel ranks 12/14/17/76; V8 gate
  bloquea preguntas inseguras pero el generador aún puede producirlas.
- **Próximo paso:** revisar el resultado antes de decidir otra consulta o cambio de
  prompt; no avanzar H28 a E1 sin ASK válido y autorización.

### 2026-11-18 — DQ-DEV.6.37

- **Tarea:** materializar auditoría DQ-DEV.6.36 e implementar V9a prospectiva sin
  inferencias.
- **Resultado:** outcome v2, selector D112 adaptativo Top-10/20/50, prompt/gate
  V9a, Worker V11 raw-first y paquete diagnóstico ciego implementados.
- **Evidencia:**
  [DQ_DEV636_VISUAL_QUESTION_GROUNDING_AND_COVERAGE_AUDIT.md](DQ_DEV636_VISUAL_QUESTION_GROUNDING_AND_COVERAGE_AUDIT.md),
  [DQ_DEV637_VISUAL_V9A_IMPLEMENTATION_AND_CPU_VALIDATION.md](DQ_DEV637_VISUAL_V9A_IMPLEMENTATION_AND_CPU_VALIDATION.md)
  y manifest `f027f3f2...5f617`.
- **Decisión:** `VISUAL_V9A_CPU_READY_FOR_REVIEW`; V9a no activa runtime ni cambia
  V8/V10.
- **Bloqueos:** review humano del paquete diagnóstico, cobertura D112 parcial,
  cohorte development nueva y autorización separada para inferencia.
- **Próximo paso:** revisar diseño/artefactos V9a; no ejecutar modelos ni abrir
  H38-H61 automáticamente.

### 2026-11-18 — DQ-DEV.6.38

- **Tarea:** preparar V9a para una primera inferencia real sin ejecutarla.
- **Resultado:** package V9a congelado, cuatro evidencias D112 accepted Top-50,
  Docker F511 validate-only PASS, visor ciego y supervisor one-shot preparados.
- **Evidencia:**
  [DQ_DEV638_VISUAL_V9A_RUNTIME_PREFLIGHT.md](DQ_DEV638_VISUAL_V9A_RUNTIME_PREFLIGHT.md),
  manifest `e668dd60...8e84`.
- **Decisión:** `VISUAL_V9A_RUNTIME_READY_FOR_AUTHORIZATION`; approved/GPU false y
  presupuesto efectivo cero.
- **Bloqueos:** review diagnóstica pendiente, inferencia V9a no ejecutada y H28 no
  apta como confirmación independiente.
- **Próximo paso:** esperar autorización explícita para una llamada V11; no activar
  runtime ni ejecutar por haber pasado preflight.

### 2026-11-18 — DQ-DEV.6.39

- **Tarea:** ejecutar una única inferencia V9a H28/E0.
- **Resultado:** fallo pre-modelo por ausencia de `profile_sha256` y
  `request_sha256` en autorización; 0 cargas/inferencias/tokens.
- **Evidencia:**
  [DQ_DEV639_VISUAL_V9A_H28_E0_REAL_INFERENCE.md](DQ_DEV639_VISUAL_V9A_H28_E0_REAL_INFERENCE.md),
  manifest `8389f3cb...e972b` y supervisor `cad269a3...23254`.
- **Decisión:** `VISUAL_V9A_H28_E0_TECHNICAL_FAILED`; autorización consumida, sin
  raw/outcome/pregunta/review.
- **Bloqueos:** autorización futura debe incluir hashes profile/request y pasar seam
  approved-fixture antes de model load; requiere autorización nueva.
- **Próximo paso:** esperar decisión, no reintentar automáticamente.

### 2026-11-18 — DQ-DEV.6.40

- **Tarea:** unificar y reparar el contrato de autorización V9a antes de otra
  inferencia.
- **Resultado:** validador compartido, profile/request hashes derivados, matriz
  negativa y seam approved-fixture F511 PASS antes de model load.
- **Evidencia:**
  [DQ_DEV640_V9A_AUTHORIZATION_CONTRACT_RECOVERY.md](DQ_DEV640_V9A_AUTHORIZATION_CONTRACT_RECOVERY.md),
  seam `cd916157...1ecfb` y manifest `4c01c7d3...68ff9`.
- **Decisión:** `VISUAL_V9A_AUTHORIZATION_CONTRACT_READY`; solicitud pending,
  approved/GPU false y presupuesto cero.
- **Bloqueos:** nueva autorización operativa explícita y preflight de recursos;
  seam no demuestra éxito de inferencia.
- **Próximo paso:** esperar decisión, no ejecutar automáticamente.

### 2026-11-18 — DQ-DEV.6.41

- **Tarea:** ejecutar una única recuperación V9a H28/E0.
- **Resultado:** bloqueada antes de autorización/attempt por proceso GPU ajeno PID
  3696239 del proyecto MaJor; no se intervino sobre él.
- **Evidencia:**
  [DQ_DEV641_VISUAL_V9A_H28_E0_REAL_INFERENCE.md](DQ_DEV641_VISUAL_V9A_H28_E0_REAL_INFERENCE.md)
  y resource preflight `596d4b1b...44bd`.
- **Decisión:** `VISUAL_V9A_H28_E0_TECHNICAL_FAILED`; 0 cargas/inferencias/tokens,
  sin autorización operativa creada.
- **Bloqueos:** esperar liberación por propietario, nuevo preflight y autorización
  one-shot; no detener procesos ajenos ni reanudar automáticamente.
- **Próximo paso:** esperar instrucción tras liberación del recurso.

### 2026-11-19 — DQ-DEV.6.71

- **Tarea:** mejorar y controlar la representación visual H37 sin GPU ni GT.
- **Resultado:** auditado límite Mapillary; 1024 es lo realmente adquirido,
  `thumb_2048_url` queda tras autorización nueva y fuente 5660×2830 no está
  accesible por un campo demostrado. PANO, ATLAS_4 y MULTI_4 materializados.
- **Evidencia:**
  [DQ_DEV671_HIGH_RESOLUTION_VISUAL_INPUT.md](DQ_DEV671_HIGH_RESOLUTION_VISUAL_INPUT.md),
  manifest `464d8a68...3c84b2` y 12 tests CPU PASS.
- **Decisión:** `VISUAL_INPUTS_PREPARED_WITH_1024_ASSETS_2048_BLOCKED`; Direct V3
  es experimental, independiente y deshabilitado; cero red/GPU/modelos.
- **Bloqueos:** autorización exacta para dos 2048, inspección perceptual final y
  autorización one-shot distinta para PANO-1024 frente a ATLAS_4-1024.
- **Próximo paso:** decidir únicamente la autorización de adquisición 2048 o, si
  se descarta, autorizar por separado el piloto GPU pareado; no iniciar E1.

### 2026-11-19 — DQ-DEV.6.72

- **Tarea:** adquirir dos H37 2048 autorizadas y preparar el último piloto Direct
  V3 sin ejecutarlo.
- **Resultado:** 2/2 `thumb_2048_url` oficiales 2048×1024; ocho perspectivas y dos
  atlas high-res; interfaz ciega comparativa y piloto hash-bound preparados.
- **Evidencia:**
  [DQ_DEV672_MAPILLARY_2048_AND_DIRECT_V3_PILOT.md](DQ_DEV672_MAPILLARY_2048_AND_DIRECT_V3_PILOT.md),
  adquisición `1f94fee5...7753e`, visual `d5e9affb...c83cfa3`, piloto
  `5d3c5f13...175b37ff` y 19 tests PASS.
- **Decisión:** `DIRECT_V3_HIGHRES_PILOT_PREPARED_NOT_GPU_AUTHORIZED`; atlas 2048
  elegido por integridad/muestreo, no por mejora perceptual automática.
- **Bloqueos:** revisión humana comparativa y autorización GPU one-shot ligada a
  manifest/request; respuesta humana y CT2L E1 siguen prohibidos.
- **Próximo paso:** completar la revisión 1024/2048 y decidir exclusivamente la
  autorización de una carga/una inferencia Direct V3; no iniciar DQ-Pilot aquí.

### 2026-11-19 — DQ-DEV.6.73

- **Tarea:** ejecutar una única inferencia final Direct V3 con atlas H37 2048.
- **Resultado:** preflight completo PASS; 1 carga/1 inferencia Qwen3-VL-8B produjo
  `STOP/NO_RELIABLE_POSITIVE_DIFFERENCE`, terminal contractual válido.
- **Evidencia:**
  [DQ_DEV673_DIRECT_V3_FINAL_PILOT_RESULT.md](DQ_DEV673_DIRECT_V3_FINAL_PILOT_RESULT.md),
  raw `3fed96fa...c6409`, telemetría `c09e57f8...007ea` y manifest
  `024217ac...10ff382`.
- **Recursos:** 33142 input/75 output tokens; carga 94,52 s; generación 46,36 s;
  pico CUDA asignado 28.429.518.336 B; cero retries/fallback.
- **Decisión:** `DIRECT_V3_CLOSED_AFTER_SINGLE_AUTHORIZED_INFERENCE`; no ASK, review
  humano, respuesta o E1. La abstención es válida, no un fallo técnico.
- **Bloqueos:** cualquier DQ-Pilot requiere tarea/autorización nueva; no usar este
  H37 para reajustar y reintentar generación directa.
- **Próximo paso:** solicitar autorización separada para comenzar DQ-Pilot; no
  iniciarlo automáticamente.

### 2026-11-19 — DQ-PILOT.1

- **Tarea:** investigar DQ-Pilot oficial y diseñar integración reproducible sin
  GPU, descargas o inferencia.
- **Resultado:** código/checkpoint/dataset oficiales verificados; DQ-Pilot es
  Qwen2.5-VL-7B SFT+GRPO con reward de retrieval, Top-4 CMPL e historial, no un
  reprompt de Direct V3.
- **Evidencia:**
  [DQ_PILOT1_RESEARCH_AND_TRANSFER_DESIGN.md](DQ_PILOT1_RESEARCH_AND_TRANSFER_DESIGN.md),
  protocolo `config/dq_pilot1_research_transfer_protocol.json`, schema host y 5
  tests CPU PASS.
- **Decisión:** separar reproducción DQ-Cities de transferencia Madrid. STOP y
  ABSTAIN son gates Atlas porque el método oficial no los genera nativamente.
- **Bloqueos:** licencias GSV-Cities/CMPL, descarga autorizada de checkpoint,
  compatibilidad ARM64/GB10 y reconstrucción hash-bound del panel H27 4/4.
- **Próximo paso:** decidir exclusivamente autorización de adquisición/preflight
  del checkout y checkpoint oficiales; no implementar runtime ni inferir todavía.

### 2026-11-19 — DQ-PILOT.2

- **Tarea:** adquirir código/checkpoint oficial y preparar preflight H27 sin GPU.
- **Resultado:** código exacto adquirido; config/tokenizer/processor del checkpoint
  PASS en ARM64 CPU; panel H27 D112 4/4 y adapter host preparados.
- **Evidencia:**
  [DQ_PILOT2_ACQUISITION_AND_ARM64_PREFLIGHT.md](DQ_PILOT2_ACQUISITION_AND_ARM64_PREFLIGHT.md),
  manifest H27 `54ddcc00...2a8418` y 15 tests PASS.
- **Bloqueo:** pesos 16.584.333.312 B frente a 6.607.691.776 B persistentes libres;
  shards no descargados y checkpoint no íntegro. No se usó RAM temporal.
- **Decisión:** `H27_PANEL_READY_CHECKPOINT_WEIGHTS_MISSING`; GPU request permanece
  `approved=false`, sin worker/inferencia/training.
- **Próximo paso:** proporcionar/liberar y autorizar un volumen persistente con al
  menos 18 GB; completar/verificar shards y luego autorizar otro preflight de carga,
  no una inferencia automática.

### 2026-11-19 — DQ-PILOT.3

- **Tarea:** buscar almacenamiento persistente y reutilización sin borrar/mover.
- **Resultado:** solo raíz ext4 persistente, 6,54 GB libres; sin segundo disco,
  mounts compartidos o blobs DQ-Pilot reutilizables. tmpfs descartados.
- **Evidencia:**
  [DQ_PILOT3_STORAGE_AUDIT_AND_DOWNLOAD_PLAN.md](DQ_PILOT3_STORAGE_AUDIT_AND_DOWNLOAD_PLAN.md),
  auditoría `config/dq_pilot3_storage_audit.json` y descargador fail-closed.
- **Dimensionado:** 16.584.414.544 B de objetos + 5 GiB de reserva =
  21.953.123.664 B; objetivo operativo 22 GiB.
- **Decisión:** `NO_SUITABLE_PERSISTENT_DESTINATION_AVAILABLE`; no se descargaron
  pesos ni se ejecutó limpieza, GPU o inferencia.
- **Próximo paso:** montar/autorizar `/mnt/tfg-models` con >=22 GiB o autorizar una
  limpieza selectiva revisada; después ejecutar solo preflight y descarga de cuatro
  shards, no carga/inferencia automática.

### 2026-11-19 — DQ-PILOT.4

- **Tarea:** identificar Docker propio recuperable sin afectar TFG ni otros usuarios.
- **Resultado:** 26 snapshots browser-check untagged y sin contenedores atribuidos
  exactamente a `atlas-app-test`; imágenes científicas/ajenas protegidas.
- **Propuesta:** 21 IDs antiguos, 16,42 GB unique lógico, ejecutor individual con
  gates y stop a 21.953.123.664 B; cinco IDs quedan de reserva.
- **Evidencia:**
  [DQ_PILOT4_DOCKER_RECOVERY_AUDIT.md](DQ_PILOT4_DOCKER_RECOVERY_AUDIT.md),
  auditoría `config/dq_pilot4_docker_recovery_audit.json` y preflight 21/21 PASS.
- **Limitación:** BuildKit puede retener snapshots; espacio físico no garantizado.
  Cuatro cache IDs TFG quedan fuera y requieren segunda autorización.
- **Decisión:** `AUDIT_COMPLETE_NO_DELETION_AUTHORIZED`; cero imágenes/cache/
  contenedores/volúmenes modificados.
- **Próximo paso:** decidir autorización cerrada de los 21 IDs o preferir volumen
  externo; después solo eliminar/medir y detenerse, sin descargar pesos.

### 2026-11-19 — DQ-PILOT.5

- **Tarea:** eliminar la lista cerrada de 21 imágenes browser-check y medir espacio.
- **Resultado:** 21/21 eliminadas correctamente; recuperación física 425.984 B,
  porque BuildKit retuvo snapshots. Gate no alcanzado.
- **Evidencia:**
  [DQ_PILOT5_DOCKER_REMOVAL_RESULT.md](DQ_PILOT5_DOCKER_REMOVAL_RESULT.md),
  resultado raw `0b2448db...afa0a5` y manifest final local.
- **Protección:** cinco reservas, nueve imágenes protegidas, 26 contenedores y 13
  volúmenes intactos; sin prune/cache/pesos/GPU/inferencia.
- **Decisión:** `AUTHORIZED_LIST_EXHAUSTED_TARGET_NOT_REACHED`; autorización
  consumida, déficit 15.434.528.080 B.
- **Próximo paso:** nueva decisión separada entre almacenamiento externo o auditoría
  de cache records browser-check exactos; no tocar reservas ni descargar pesos.

### 2026-11-19 — DQ-PILOT.6

- **Tarea:** identificar snapshots BuildKit exactos que retienen browser-check.
- **Resultado:** 21 cadenas, 189 records privados/reclaimable, 0 overlap protegido,
  0 hijos externos; preflight exacto 189/189 PASS.
- **Evidencia:**
  [DQ_PILOT6_BUILDKIT_SNAPSHOT_AUDIT.md](DQ_PILOT6_BUILDKIT_SNAPSHOT_AUDIT.md),
  audit `c6e768b8...ed22a7` y roots `f989a55c...dc32e`.
- **Tamaño:** 16,417 GB lógico / 16,414 GB conservador frente a déficit 15,460 GB;
  margen <1 GB y recuperación física no garantizada.
- **Decisión:** `AUDIT_COMPLETE_NO_PRUNE_AUTHORIZED`; procedimiento leaf-to-root
  preparado sin `--all` ni ampliación de lista.
- **Próximo paso:** decidir autorización cerrada de audit+roots o usar volumen
  externo; si se ejecuta, solo prune/medición y detener, sin descargar pesos.

### 2026-11-19 — DQ-PILOT.7

- **Tarea:** podar exclusivamente 189 records BuildKit auditados hasta alcanzar gate.
- **Resultado:** 171 eliminados, 18 conservados al stop; gate alcanzado con
  22.135.431.168 B disponibles y 15.646.515.200 B recuperados.
- **Evidencia:**
  [DQ_PILOT7_BUILDKIT_PRUNE_RESULT.md](DQ_PILOT7_BUILDKIT_PRUNE_RESULT.md),
  raw `c1bb88ba...fa77a`, manifest `744f9036...62b800`.
- **Protección:** cero IDs fuera del audit; terminales 12/12, imágenes 9/9,
  contenedores 26 y volúmenes 13 intactos; sin weights/GPU/inferencia.
- **Decisión:** `DQ_PILOT_STORAGE_GATE_REACHED`; autorización consumida y no
  reutilizable. No eliminar los 18 restantes.
- **Próximo paso:** autorización separada para cuatro shards oficiales, tras repetir
  preflight de espacio; no autorizar GPU/inferencia automáticamente.

### 2026-11-19 — DQ-PILOT.8

- **Tarea:** descargar y verificar exclusivamente cuatro shards DQ-Pilot oficiales.
- **Resultado:** 4/4 completos, tamaños/SHA verificados, 729/729 tensors indexados,
  cabeceras Safetensors y config/tokenizer/processor válidos.
- **Evidencia:**
  [DQ_PILOT8_CHECKPOINT_DOWNLOAD_RESULT.md](DQ_PILOT8_CHECKPOINT_DOWNLOAD_RESULT.md),
  raw `368e7b40...3a56d`, manifest checkpoint `a966a6ac...66f8b2`.
- **Descarga:** secuencial, Xet off, cero retries, máximo un temporal; 315,38 s.
- **Espacio:** 5.548.412.928 B final, margen 179.703.808 B sobre reserva de 5 GiB.
- **Decisión:** `CHECKPOINT_WEIGHTS_COMPLETE_SHA256_VERIFIED_SAFETENSORS_VALID`;
  autorización consumida, sin carga GPU/inferencia/training.
- **Próximo paso:** entorno ARM64 aislado y autorización separada para preflight de
  carga sin generación; no ejecutar pregunta automáticamente.

### 2026-11-19 — DQ-PILOT.9

- **Tarea:** preparar runtime ARM64 y validar CPU antes de carga GPU.
- **Resultado:** venv fino sin instalaciones, processor H27 reproducido, template
  exacto y modelo meta de 8.292M params; worker load-only preparado.
- **Evidencia:**
  [DQ_PILOT9_ARM64_RUNTIME_AND_CPU_PREFLIGHT.md](DQ_PILOT9_ARM64_RUNTIME_AND_CPU_PREFLIGHT.md),
  CPU preflight `113c9df1...857c3`, runtime `54a8ff8c...85b50`.
- **Versiones:** PyTorch 2.11+cu130, Transformers 5.9 reutilizado; release 4.55.2 y
  config 4.57.1 registrados, equivalencia no afirmada.
- **Recursos:** 97,7 GB RAM disponible, PSI 0, swap casi llena; disco ~177,5 MB
  sobre reserva. GPU/inferencias/pesos cargados: 0.
- **Decisión:** `GPU_LOAD_WORKER_PREPARED`; solicitud pending, una carga/cero
  generate/queries/images.
- **Próximo paso:** autorización separada para carga+liberación únicamente, con
  preflight inmediato RAM/PSI/CUDA; no generar pregunta.

### 2026-11-19 — DQ-PILOT.10

- **Tarea:** cargar una vez DQ-Pilot BF16/SDPA en GB10 sin inferencia.
- **Resultado:** 8.292M params/buffers íntegramente cuda:0, carga 88,99 s, cero
  warnings; pico CUDA 16.584.355.840 B y pico RSS 17.572.184.064 B.
- **Evidencia:**
  [DQ_PILOT10_GPU_LOAD_RESULT.md](DQ_PILOT10_GPU_LOAD_RESULT.md), telemetría
  `db6daa48...fa5af`, release `89b88855...a2745`.
- **Liberación:** allocated/reserved 0 y cero procesos CUDA; RAM/PSI recuperados.
- **Decisión:** `DQ_PILOT_BF16_SDPA_LOAD_VALIDATED`; 1 carga, 0 forward/generate/
  inferencias. Autorización consumida.
- **Próximo paso:** autorización separada para una inferencia H27 nativa y revisión
  host; no ejecutar respuesta humana/CT2L E1 automáticamente.

### 2026-11-19 — DQ-PILOT.11

- **Tarea:** ejecutar una generación DQ-Pilot real sobre panel H27 congelado.
- **Resultado:** ASK nativo completo: “What specific feature can be seen on the
  building to the left of the witness?”. Formato/seguridad PASS.
- **Evidencia:**
  [DQ_PILOT11_H27_GENERATION_RESULT.md](DQ_PILOT11_H27_GENERATION_RESULT.md), raw
  `f9a11fe5...ba7177`, telemetría `365bb01d...98ce1`, review `99485146...e7cb9`.
- **Recursos:** 1 load/1 generate, 465 tokens, carga 90,24 s, generación 42,52 s,
  pico CUDA 17,49 GB; cero retries/fallback/answerer/CMPL/E1.
- **Decisión:** `ASK_PENDING_INDEPENDENT_PERCEPTUAL_REVIEW`; éxito técnico, éxito
  científico no demostrado. Riesgos: referente abierto, left/right, redundancia.
- **Próximo paso:** completar revisión humana ciega; no responder ni ejecutar E1
  sin aprobación y autorización separadas.

### 2026-11-19 — DQ-PILOT.12

- **Tarea:** corregir el diseño para rerun LLM+CT2L+panel+DQ tras cada respuesta.
- **Resultado:** controlador CPU durable por estados/puertos, ranking y reserva
  independientes rounds 0–3, traducción ES y resume idempotente.
- **Evidencia:**
  [DQ_PILOT12_ITERATIVE_LOOP_CORRECTION.md](DQ_PILOT12_ITERATIVE_LOOP_CORRECTION.md),
  controlador `726ba04a...d6c02`, simulación `6665f15c...dc247`.
- **Invariantes:** máximo 3 preguntas; respuesta 3 ejecuta recuperación final;
  parada anticipada usa ranking actualizado; cero GT/respuestas sintéticas.
- **Estado:** `ITERATIVE_LLM_CT2L_DQ_PILOT_CONTROLLER_IMPLEMENTED_CPU_ONLY`;
  adaptadores/modelos reales no autorizados.
- **Próximo paso:** auditar/fijar LLM textual, CT2L, panel, DQ-Pilot y traductor
  local; después solicitar una trayectoria development, no ejecutar automáticamente.

### 2026-11-19 — DQ-PILOT.13

- **Tarea:** auditar e integrar estáticamente los adaptadores reales del bucle
  iterativo, sin ejecutar modelos.
- **Resultado:** puertos Qwen/CT2L/Mapillary/DQ-Pilot/validator/traductor preparados;
  hashes y envelopes reforzados; CT2L conserva catálogo completo y rankings por
  ronda; contexto pregunta-respuesta explícito.
- **Gate nuevo:** panel metadata-only exige `AWAITING_PANEL_REVIEW` antes de toda
  generación DQ-Pilot. No se equipara proximidad geométrica con evidencia visual.
- **Traducción:** ninguna solución EN→ES local está disponible y validada. Marian
  queda como candidato pendiente; la trayectoria falla cerrada sin traducción.
- **Piloto:** borrador H33, development reutilizado/no independiente, máximo 11
  llamadas y 3 respuestas humanas. No se creó autorización ejecutable.
- **Validación:** 24 tests CPU, sintaxis, JSON y whitespace PASS; 0 GPU/modelos/
  red/descargas/inferencias/respuestas.
- **Evidencia:** [DQ_PILOT13_REAL_ADAPTER_AUDIT.md](DQ_PILOT13_REAL_ADAPTER_AUDIT.md),
  `research/dq_pilot_real_adapters_v1.py` y configs DQ-PILOT.13.
- **Bloqueos:** traductor local comparado y fijado; worker DQ genérico; factories
  públicas Qwen/CT2L; revisiones perceptuales; autorizaciones GPU y respuestas.
- **Próximo paso recomendado:** auditar/adquirir bajo autorización un traductor
  EN→ES ligero y evaluarlo sobre un corpus congelado. No iniciar el piloto H33.

### 2026-11-19 — DQ-PILOT.14

- **Tarea:** preparar un worker DQ-Pilot genérico y una arquitectura residente
  robusta para NVIDIA GB10, sin GPU ni inferencias.
- **Resultado:** runtime one-shot/residente con backend perezoso BF16/SDPA,
  serialización, máximo tres rounds, autorizaciones por request, telemetría,
  privacidad de think y release fail-closed.
- **GB10:** carga y generación histórica compatibles con 5.9.0; equivalencia con
  Transformers 4.55.2/4.57.1 no afirmada. Memoria unificada y residual in-process
  de DQ-PILOT.11 quedan explícitos.
- **Guards:** stable-swap-v2, 40 GiB, PSI <0,10, cero reclaim/swap I/O/OOM, GPU
  ajena u Ollama; swap llena por sí sola no bloquea una ventana estable.
- **Tests:** 38 CPU, CLI validate-only con CUDA invisible, sintaxis y JSON PASS;
  cero cargas/modelos/generate/GPU/red/descargas.
- **GPU:** plan progresivo A one-shot → B residente dos llamadas → C integración
  serial; presupuesto efectivo 0 y autorizaciones nuevas obligatorias.
- **Traducción:** Marian permanece candidato no adquirido; metadata, tamaño,
  licencia, descarga y validación siguen pendientes.
- **Evidencia:** [DQ_PILOT14_GB10_RUNTIME_PREPARATION.md](DQ_PILOT14_GB10_RUNTIME_PREPARATION.md),
  `research/dq_pilot_gb10_runtime_v1.py` y configs DQ-PILOT.14.
- **Estado:** `GB10_INFERENCE_RUNTIME_PREPARED_CPU_ONLY`,
  `DQ_PILOT_GENERIC_WORKER_READY_STATICALLY`, `GPU_VALIDATION_PENDING`,
  `H33_NOT_EXECUTED`.
- **Próximo paso recomendado:** seleccionar y congelar, sin GT, un único request
  development no H33 para Fase A y preparar su autorización one-shot. No ejecutar
  GPU automáticamente.

### 2026-11-19 — DQ-PILOT.15

- **Tarea:** seleccionar y preparar el request Fase A del worker genérico, sin GPU.
- **Request:** H27 development reutilizado, panel D112 4/4 y ranking CT2L 253
  congelados; cuatro imágenes Mapillary distintas; cero GT/respuestas/E1.
- **Preflight:** PASS estático ARM64/GB10, paquetes, cuatro shards y stable-swap-v2;
  compatibilidad de kernels CUDA sigue pendiente de la propia Fase A.
- **Autorización:** pending v4, `approved=false`, `gpu_authorized=false`, una carga,
  una generación, cuatro imágenes, cero retries/fallback; ligada también al
  supervisor y al módulo runtime.
- **Liberación:** supervisor one-shot con process group, timeout, TERM/KILL y
  comprobación inmediata de procesos CUDA; validate-only PASS.
- **Ejecución:** 0 modelos/cargas/generate/inferencias/GPU/red/descargas; output
  futuro ausente; H33 y H38–H61 no usados.
- **Pruebas:** 59 PASS, py_compile/whitespace PASS.
- **Evidencia:** [DQ_PILOT15_GPU_PHASE_A_PREFLIGHT.md](DQ_PILOT15_GPU_PHASE_A_PREFLIGHT.md).
- **Estado:** `DQ_PILOT15_GPU_PHASE_A_REQUEST_READY`,
  `GENERIC_WORKER_PREFLIGHT_PASS`, `AUTHORIZATION_PREPARED_NOT_APPROVED`,
  `GPU_AND_INFERENCE_NOT_USED`, `H33_NOT_EXECUTED`.
- **Próximo paso recomendado:** revisión humana de la autorización v4 y, solo con
  aprobación explícita, materializar una autorización nueva approved. No ejecutar
  Fase A automáticamente.

### 2026-11-19 — DQ-PILOT.16

- **Tarea:** ejecutar una única validación GPU Fase A autorizada sobre H27.
- **Preflight:** PASS inmediato; cadena, shards, GB10, memoria, PSI, swap, CUDA
  ajena y Ollama verificados antes del lanzamiento.
- **Resultado:** `GPU_PHASE_A_FAILED_BEFORE_MODEL_LOAD`. Un único worker terminó en
  12,37 s con `BACKEND_LOAD_FAILED/KeyError`; 0 loads completadas y 0 generate.
- **Causa:** mismatch estático: backend lee `runtime_manifest["versions"]` pero el
  config DQ-PILOT.14 autorizado publica `software`. No se alcanzó processor/modelo.
- **Seguridad:** cero retries; autorización consumida/no reutilizable; release
  CUDA 0/0, cero procesos post-exit y postflight estable.
- **Privacidad:** no se crearon raw, pregunta o think. H33/H38-H61/E1 no usados.
- **Evidencia:** [DQ_PILOT16_GPU_PHASE_A_RESULT.md](DQ_PILOT16_GPU_PHASE_A_RESULT.md),
  manifest `a6393735...e744`, consumed `a9d86034...8098`.
- **Estado:** Fase A no completada; worker genérico todavía no validado en
  generación GB10; Fase B bloqueada.
- **Próximo paso recomendado:** preparar una recuperación one-shot separada con
  corrección versionada `versions/software`, tests CPU, nuevos hashes/preflight y
  nueva autorización. No reintentar DQ-PILOT.16 ni iniciar Fase B.

### 2026-11-19 — DQ-PILOT.17

- **Tarea:** corregir y auditar profundamente el contrato runtime antes de otra GPU.
- **Corrección:** `dq-pilot-runtime-manifest-v2`, schema cerrado y backend tipado;
  `software` DQ-PILOT.14 se normaliza explícitamente, `versions` DQ-PILOT.9 queda
  solo como lectura histórica.
- **Regresión:** fallo DQ-PILOT.16 reproducido en CPU; validate-only antiguo no
  interpretaba runtime. El nuevo worker valida runtime/schema antes de imports.
- **Auditoría preventiva:** request/panel/ranking/lineage, root/auxiliares del
  checkpoint, perfil processor H27 y autorización v2 hash-bound.
- **Package:** `/tmp/opencode/dq-pilot17-h27-phase-a-v2`; autorización pending no
  aprobada, output ausente, mismos bytes/prompt/panel/ranking/checkpoint.
- **Validación:** deep CPU preflight y supervisor validate-only PASS, 84 tests;
  0 GPU/modelos/generate/red/descargas.
- **Históricos:** DQ-PILOT.11/15/16 y consumed/manifests conservan hashes originales.
- **Estado:** `RUNTIME_MANIFEST_CONTRACT_FIXED`, `DEEP_CPU_PREFLIGHT_PASS`,
  `NEW_PHASE_A_PACKAGE_PREPARED`, `NEW_AUTHORIZATION_NOT_APPROVED`,
  `GPU_NOT_USED`, `PHASE_B_BLOCKED`, `H33_NOT_EXECUTED`.
- **Próximo paso recomendado:** revisar package/autorización v2 y, solo bajo nueva
  autorización expresa, ejecutar una recuperación one-shot Fase A. No iniciar
  Fase B automáticamente.

### 2026-11-19 — DQ-PILOT.18

- **Tarea:** ejecutar una única Fase A GPU con package/worker v17 corregidos.
- **Resultado:** `GPU_PHASE_A_COMPLETED`, 1 load y 1 generate; output H27
  byte-exacto a DQ-PILOT.11, 465 tokens y misma pregunta.
- **Recursos:** carga 93,815 s, generación 42,462 s, pico CUDA 17,49/18,21 GB;
  residual in-process histórico y cero procesos post-exit.
- **Seguridad:** autorización reservada/consumida, cero retries/fallback; raw/think
  privado 0700/0600; postflight estable.
- **Evidencia:** [DQ_PILOT18_GPU_PHASE_A_RESULT.md](DQ_PILOT18_GPU_PHASE_A_RESULT.md),
  manifest `4730d13a...0fb1`, consumed `80844456...d0a9`.
- **Limitación:** telemetría host no monitorizó continuamente RSS/MemAvailable
  durante carga/generación; no se infiere pico host.
- **Estado:** worker genérico validado one-shot en GB10. Fase B continúa no
  autorizada/no ejecutada; H33/H38-H61/E1 sin uso.
- **Próximo paso recomendado:** diseñar Fase B residente con monitor host continuo,
  política sobre residual/unload y nueva autorización. No iniciarla automáticamente.

### 2026-11-19 — DQ-PILOT.19

- **Tarea:** preparar por CPU/mocks una sesión residente de una carga y dos calls.
- **Runtime:** límite Fase B 2, session binding, serialización, no reload tras
  unload, tercer request y otra sesión rechazados.
- **Monitor:** CPU-only continuo PRELOAD→POSTFLIGHT, host `/proc`, snapshots CUDA
  publicados por backend, fail-closed y artefactos durables.
- **Residual:** allocated post-unload debe ser 0 para reuse; si no, runtime FAILED
  y exit requerido. No se declara fuga con una sesión.
- **Simulación:** v4 PASS, 1 load/2 generate/1 release, commits/resume/privacidad;
  cero GPU/modelos/respuestas sintéticas.
- **Package:** `/tmp/opencode/dq-pilot19-resident-phase-b-v2`, dos fixtures técnicas
  disjuntas y auths/lease pending; no son imágenes VLM ni autorizables para GPU.
- **Validación:** 102 tests, CLI validate-only, schemas/hashes/whitespace PASS.
- **Estado:** Fase B no autorizada/ejecutada; H33/H38-H61 sin uso.
- **Próximo paso recomendado:** integrar monitor en un supervisor GPU residente,
  preparar dos paneles Mapillary válidos y solicitar lease + dos autorizaciones
  independientes. No ejecutar automáticamente.

### 2026-11-19 — DQ-PILOT.20

- **Tarea:** preparar Fase B GPU residente con dos paneles Mapillary reales.
- **Supervisor:** un worker/process group, IPC, monitor continuo externo, timeouts,
  reserva single-use, no retry y postflight tras exit.
- **Paneles:** H27 D112 4/4; H28 freeze V7 4/4, explícitamente no D112 4/4 y no
  independiente. Rankings/lineage/bytes hashados, cero GT/respuestas.
- **Processor:** CPU local-only PASS; H27/H28 3967/3972 tokens, mismos grids.
- **Package:** `/tmp/opencode/dq-pilot20-real-phase-b-v4`; lease y dos auths pending,
  output ausente, presupuesto 1 load/2 generate/1 concurrente/0 retry.
- **Validación:** 101 tests, supervisor validate-only, schemas/hashes/whitespace
  PASS; cero GPU/modelos/inferencias/descargas.
- **Estado:** `REAL_MAPILLARY_PANELS_READY`, `RESIDENT_GPU_SUPERVISOR_PREPARED`,
  `CONTINUOUS_MONITOR_INTEGRATED`, `TWO_REQUEST_VALIDATE_ONLY_PASS`,
  `PHASE_B_AUTHORIZATION_PENDING`, `GPU_NOT_USED`, `H33_NOT_EXECUTED`.
- **Próximo paso recomendado:** revisión humana del package v4 y, solo bajo una
  autorización expresa nueva, materializar lease + dos auths approved. No ejecutar
  Fase B automáticamente.

### 2026-11-20 — DQ-PILOT.21

- **Tarea:** ejecutar una sesión GPU residente H27/H28 con 1 load y 2 generate.
- **Residencia:** PASS técnico: mismo worker/modelo, IDLE entre requests, monitor
  204 muestras, una carga y dos generaciones seriales.
- **H27:** ASK byte-exacto a DQ-PILOT.18.
- **H28:** generate completó pero host rechazó referencia interna; raw/think no se
  preservó porque persistencia ocurre después de validación.
- **Resultado:** Fase B global FAIL parcial; privacidad/auditoría H28 incompleta.
- **Memoria:** crecimiento pico adicional 751.104 B, sin presión; residual histórico
  tras release, cero procesos post-exit y postflight estable.
- **Autorizaciones:** lease/auths consumidas; cero retry; Fase C/H33/H38-H61/E1 no
  ejecutados.
- **Verificación:** 91 tests propios PASS; carga Ollama ajena apareció después del
  postflight y no se atribuye al worker. Dos tests históricos live-state no son
  evidencia contraria al snapshot congelado.
- **Evidencia:** [DQ_PILOT21_GPU_RESIDENT_PHASE_B_RESULT.md](DQ_PILOT21_GPU_RESIDENT_PHASE_B_RESULT.md),
  final `d45390af...09ad`, postflight `edb3ac3c...830bf`.
- **Próximo paso recomendado:** corregir preservación raw pre-validación y añadir
  telemetría privada de outputs rechazados; tests CPU y nueva autorización antes
  de otra GPU. No iniciar Fase C.

### 2026-11-20 — DQ-PILOT.22

- **Tarea:** preservar raw/think antes de validación y hacer auditable un rechazo.
- **Corrección:** transacción durable privada, decisión host separada, proyección
  solo ACCEPT y commit terminal; validación host permanece estricta/sin reparación.
- **Journal:** estados irreversibles y resume sin repetir generate; raw committed
  reanuda únicamente validación CPU.
- **Tests:** 109 PASS con fault injection de filesystem/crash, privacidad e
  integración residente; simulación rechazo auditable 1 load/2 generate.
- **Históricos:** DQ-PILOT.18/19/20/21, lease/auths y H28 failure intactos.
- **Estado:** `PRIVATE_RAW_BEFORE_HOST_VALIDATION`,
  `REJECTED_GENERATION_AUDITABLE`, `HOST_VALIDATION_UNCHANGED`,
  `NO_PRIVATE_REASONING_LEAK`, `CPU_REGRESSION_PASS`, `GPU_NOT_USED`.
- **Decisión:** residencia técnica DQ-PILOT.21 validada; publicación doble no.
  Repetir Fase B solo si se requiere auditoría de dos resultados o Fase C, con
  package/hashes/autorización nuevos. No ejecutar automáticamente.

### 2026-11-20 — DQ-PILOT.23

- **Tarea:** integrar por CPU el bucle real y explicitar estrategia EN→ES.
- **Pipeline:** Qwen FreeText → CT2L 253 → Top-N → panel dinámico/review → DQ
  privado → host/review → traducción contractual → respuesta → nueva E/CT2L.
- **Final:** 3 preguntas máximo, 4 retrievals E0–E3; round 3 no genera panel/Q4;
  parada humana conserva respuesta y ranking actualizado.
- **Traducción:** `TRANSLATION_UNAVAILABLE`; Marian checkpoint/revisión/corpus no
  presentes, sin fallback Qwen/Ollama/inglés.
- **Seguridad:** host reject y translation reject terminan con último ranking;
  privacidad impuesta en controlador; resume nested evita repetir DQ.
- **Validación:** simulación CPU v2 PASS, 4×253, paneles dinámicos, Top-N/hashes,
  stop/rechazos/resume; cero GPU/GT/H33/reservados.
- **Piloto humano:** plan de 1 pregunta preparado pero bloqueado por traductor y
  autorizaciones; no se ejecutó E1 ni se pidió respuesta.
- **Próximo paso recomendado:** auditar/adquirir bajo autorización Marian EN→ES y
  validar corpus bilingüe. Solo después preparar piloto development no H33.

## Checklist de cierre global

- [x] CT2L y galerías Madrid cerrados técnicamente.
- [x] Qwen3-8B y `en_cartographic` implementados y probados en development.
- [x] Piloto DialogueVPR literal completado y evaluado exploratoriamente.
- [x] VLM implementado y evaluado en development.
- [ ] Comparación DialogueVPR `en_cartographic` ejecutada y congelada.
- [ ] Matriz de ablaciones final congelada.
- [ ] Dataset independiente elegible.
- [ ] Evaluación one-shot completada.
- [ ] Reproducibilidad final auditada.
- [ ] Memoria LaTeX completa y compilada limpiamente.
- [ ] Normativa y expediente administrativo verificados.
- [ ] Entrega, presentación y defensa preparadas.

### DQ-PILOT.31 — Qwen E0

Autorización ejecutable pendiente. La [auditoría del contrato](DQ_PILOT31_QWEN_E0_CONTRACT_AUDIT.md)
identifica parámetros no vinculados y límites no garantizados por el lanzador histórico.
La sesión sigue intacta; no se ejecutó GPU. Siguiente paso: fijar la configuración efectiva
y verificar en CPU el adaptador y el lanzador E0 aislado antes de regenerar el paquete.

### DQ-PILOT.32 — Qwen E0 aislado

[Worker y lanzador implementados](DQ_PILOT32_QWEN_E0_EXECUTION.md). Pasaron 15 pruebas CPU,
la validación de la solicitud real con el manifiesto completo y la detención de un contenedor CPU.
El paquete regenerado está pendiente de autorización expresa; la sesión permanece intacta.
Siguiente paso: una sola ejecución Qwen E0 si el operador aprueba y pasa el preflight en vivo.
CT2L E0 requerirá autorización posterior y separada. No se ejecutó GPU.


## 2026-11-24 — Q2 asistida y E2 bloqueado en CT2L

Aprobación explícita y respuesta IA persistidas por FastAPI; formulario recuperable
sin fragmento corregido. Qwen E2 SUCCEEDED (52,412 s); CT2L E2 STOPPED_MEMORY
(23,542 s), sin ranking. Cierre reconciliado, StageLease liberado, E0/E1 intactos.
[Informe, comparación, procedencia y evidencias](DQ_E2_FUNCTIONAL_VALIDATION.md).
Siguiente paso bloqueado: nueva operación CT2L E2 y autorización independiente
tras revisar el STOP; Q3 no tiene UUID/plan y no se ha generado. No repetir Qwen.
