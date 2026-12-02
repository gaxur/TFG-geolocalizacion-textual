# Auditoría offline de MemoryGuard en GB10

**Auditoría cerrada el 2 de diciembre de 2026.** El titular aprobó mantener
DQ56 v4 y las guardas adicionales vigentes. La candidata queda desactivada.
Continúa la observación en sombra sobre las inferencias necesarias. El replay
identifica un defecto del aviso único de DQ56, pero la mejora observada se
limita a un caso histórico de CPU usado para el diseño. Carecemos de base
para relajar el 0,10 % operativo, elevar el presupuesto de reclaim o
activar una política distinta en GB10. Priorizar la espera antes de la
reserva, la telemetría por fase y las operaciones funcionales ya previstas.

## Implementación y políticas actuales

Se cotejó el SHA-256 del puerto instalado en lectura, el de la copia
archivada y el inventario de custodia. Los tres fijan
`4b463b8525e5cab17793e2dfdcb1c21f18ee3e2cf946cd0dee1dede413e11cda`.
Las reglas originales precedieron a DQ56. El monitor residente DQ19
controlaba RSS, RAM, swap, reclaim y OOM. Las primeras ejecuciones
ordinarias añadieron guardas globales y, posteriormente, cgroup y
contadores PSI. DQ56 v2 detuvo un pulso de 15 µs. V3 introdujo un único
aviso. V4 retuvo la excepción proporcional al intervalo, añadió motivos
y comprobaciones de continuidad conservadoras y mantuvo la combinación
PSI más direct reclaim como veto. La variante CPU permite micropulsos
globales bajo presupuesto. La corrección `close-v1` reconoce una carrera de
retirada del cgroup del worker propio con cierre limpio probado.
El cambio de H26 `stable-swap-v2` dejó `pgmajfault` como diagnóstico al
comprobar que los fallos mayores aislados también ocurrían en ventanas
sanas. [Historial de DQ56 y Q2](EXPERIMENTS.md) · [D097](DECISIONS.md#d097--stable-swap-v2-para-h26) ·
[Inventario](../config/pgx_custody/inventory.json) · [Adaptador de cierre](../scripts/dq56_host_close.py).

| Componente y ruta | RAM previa y en ejecución | Límite del grupo y watchdog | PSI, swap, RSS y CUDA |
| --- | --- | --- | --- |
| Qwen textual nativo, GB10 BF16 SDPA | Suelo común de 40 GiB | 32 GiB, 240 s en E0 ordinario | DQ56 común. El puerto admite `MemorySwapMax=0` si lo fija el plan. El E0 auditado no fija ese campo. |
| CrossText2Loc nativo, GB10 FP32 con TF32 permitido | Preflight ≥64 GiB por reserva de 24 GiB. Suelo común 40 GiB en vivo | 24 GiB, swap local 0, 240 s | DQ56 y guarda CT2L histórica. El contrato de TF32 y la calificación acreditada permanecen disponibles. |
| DQ-Pilot secuencial, GB10 BF16 SDPA | Suelo común de 40 GiB | 32 GiB, 300 s en el perfil secuencial | DQ56 común más watchdog. Las trazas del worker dan información de fases visual, prefill y decode cuando se persisten. |
| F5.3 selector híbrido, GB10 BF16 SDPA | Suelo común de 40 GiB | 32 GiB, 480 s en el alcance singular | DQ56 común. Caché estática ligada al plan. Rama determinista CPU bajo su propio control de duración. |
| Qwen3-VL-8B-Instruct conjunto, GB10 BF16 SDPA | Suelo común de 40 GiB | 32 GiB, 480 s | DQ56 común. Gate y claims comparten carga. El puerto CUDA histórico de VLM en contenedor utilizó la guarda CT2L. |
| DQ-Pilot CPU histórico | Suelo común de 40 GiB en DQ56, perfiles antiguos según archivo | Depende del plan, historial incluye 32 GiB | Variante CPU de micropulsos cuando la declara el monitor. DQ19 residente controla RSS >32 GiB, PSI y deltas host a 1 s y conserva snapshots CUDA diagnósticos si el backend los aporta. |
| Qwen y F5.3 CPU en Docker, políticas A/B | 40 GiB, oscilación de preflight ≤1 GiB. La puerta A toma tres muestras separadas por 1 s. | RSS ≤32 GiB. Presupuesto histórico E0 de 360 s y watchdog por plan. | CUDA vacía en el puerto CPU. PSI 0,10 % global/local, y en B también deltas normalizados de la ventana móvil de 10 s. B observa cada ~0,5 s, tolera un reclaim global sin señal local por ventana y veta repetición antes de 10 s, deltas de swap/OOM globales y reclaim/swap/OOM del grupo. Telemetría incompleta falla en cerrado. |
| Expansión y otros contenedores históricos | Reserva del límite del grupo sobre 40 GiB en expansión | Sellado por lote. En expansión, límite igual para `--memory` y `--memory-swap` | Guarda CT2L de contenedor. El caso de cartografía queda identificado aparte de las inferencias. |
| Supervisor PGX, frontend ordinario y factorial | Consumen el preflight y el terminal del puerto. La capa de publicación comprueba la liberación | Por perfil y alcance sellados. El factorial agrega su ventana global y margen de cierre | El motor de memoria está en el supervisor o puerto. Los demás consumidores aplican identidad, autorización, estado y publicación. Algunos montajes ordinarios históricos seleccionan puertos CPU o Docker distintos de los nativos. |

Los 32 GiB y 24 GiB anteriores son topes de cgroup. El puerto nativo llama
a `ProcSampleProvider(target_pid=None)`. Sus campos RSS y swap de proceso
en cero son valores sin PID objetivo. El monitor usa la consulta CUDA
para identificar PIDs ajenos y vigila la memoria del grupo, sin un tope
independiente de RSS ni de bytes del asignador CUDA. Los picos del
asignador proceden de workers y recibos que los instrumentan. CUDA
separada, `MemAvailable` y RSS responden a preguntas distintas.
[Qwen](../scripts/pgx_native_qwen.py) · [CT2L](../scripts/pgx_native_ct2l.py) ·
[DQ-Pilot](../scripts/pgx_native_dq.py) · [F5.3](../scripts/qualify_f53_selector_supervised.py) ·
[VLM](../scripts/qwen_vl_gb10_supervised.py) · [Expansión](../scripts/run_guarded_expansion.py) ·
[Puertos ordinarios](../backend/atlas_api/dialogue_native.py) ·
[Guarda B archivada](../.runtime/mvp-general-development/native-ct2l-text-dq-q3-exact-repeat-20261201/scripts/dq_pilot37_memory_policy.py).

### Preflight, ejecución y cierre

- **Admisión.** Cinco muestras a intervalos de 2 s, unos 8 s más sondas.
  Se toman el mínimo de `MemAvailable` ≥40 GiB, oscilación ≤1 GiB,
  `avg10` global <0,10 %, deltas de swap, reclaim directo y OOM en cero
  y disco ≥128 MiB. Se verifican perfil y archivos, unidad/cgroup,
  compatibilidad y aislamiento requeridos por el plan, inventario
  incompatible, CUDA ajena, Ollama y StageLease. CT2L suma su margen de
  reserva. La ocupación de swap y los fallos mayores son diagnósticos.
  La estabilidad sirve para admitir un lanzamiento. Los efectos de una carga
  en ejecución se juzgan a partir de sus muestras posteriores.
- **En vivo.** Baseline al armar y pausa nominal de 1 s entre muestras,
  más el tiempo de consulta. Una sola muestra por debajo del suelo o con
  `avg10` global o local ≥0,10 % para inmediatamente. Tras baseline
  también paran un delta de swap I/O u `oom_kill` global, cualquier delta
  PSI local, reclaim directo local o evento `low/high/max/oom/oom_kill`
  del grupo, con `oom_group_kill` cuando está disponible. PSI global más
  reclaim directo global también para. El `avg10` se evalúa antes que
  los deltas PSI y puede ocultar otros disparadores en el motivo registrado.
- **Aviso v4.** Un pulso global sin señal local puede avisar, incluyendo
  reclaim directo global aislado. Para PSI rigen 100 µs históricos o la
  tolerancia proporcional de la muestra, 0,20 % con tope 2.000 µs para
  intervalos de hasta 3 s. Una siguiente muestra limpia en hasta 3 s
  confirma recuperación. El aviso queda gastado durante toda la
  operación. Cualquier nuevo pulso elegible vuelve a vetar aunque hayan
  transcurrido minutos. La variante CPU permite pulsos de hasta 100 µs
  con tasa ≤0,20 %, intervalo ≤3 s y presupuesto agregado de 100 µs en
  10 s. Su presupuesto se conserva.
- **Guarda histórica CT2L.** Evalúa identidad y completitud desde su puerto,
  PSI `avg10` global y local de 0,10 %, swap local 0, eventos de límite u
  OOM, y una excepción de reclaim por operación con ≥60 GiB de RAM,
  intervalo ≤2 s, hasta 8 MiB global, 2 MiB local y 50.000 µs de PSI local
  por intervalo. En el puerto nativo actúa antes de DQ56 en la espera.
  La coincidencia de umbrales duplica chequeos. DQ56 para algunos
  incrementos locales que la guarda CT2L toleraría por sí sola. Un veto de la
  guarda histórica se persiste en `ct2l-memory-stop.json` y puede aparecer
  como `memory_telemetry_unavailable` en la traza principal.
- **Pérdida de datos y cierre.** Las lecturas incompletas, cambio de
  dispositivo/inodo, regresión de contadores, reloj no creciente o pérdida
  de cgroup vivo fallan en cerrado. El adaptador de cierre exige un segundo
  readback de la misma invocación con salida 0 para aceptar la desaparición
  concurrente. El host y los PIDs externos siguen bajo vigilancia.
  DQ56 usa watchdog y señaliza solo la unidad propia, primero TERM y
  después KILL si procede. Postflight vuelve a medir cinco muestras,
  coteja invocación, salida, cgroup y CUDA, y retiene StageLease si la prueba
  de liberación falla. La reconciliación vuelve a acreditar recursos de la
  misma invocación y conserva decisión y autorización consumida.
- **Riesgos de instrumentación.** Las sondas y el sleep hacen variable la
  cadencia. El timestamp del puerto se toma tras lecturas sucesivas de
  host y cgroup. Sus ventanas tienen un desfase. El archivo host PSI se
  lee dos veces en la misma muestra al reutilizar la sonda de preflight.
  El monitor actual registra únicamente `avg10` y `total`, aunque
  algunas marcas de fase contienen el PSI completo. El primer sample
  arma baseline y no puede detectar actividad anterior por delta.
  CT2L impone el límite de hueco también en vivo. En DQ56 base, fuera de
  la confirmación, un hueco largo puede diluir un delta. El watchdog
  conserva su límite independiente. [StageLease y custodia](PGX_CUSTODIA_INTERVENCION.md) ·
  [Cierre ordinario](../scripts/dq56_host_close.py) · [Despacho PGX](../src/tfg_phase0/pgx_supervisor_dispatch.py).

## Interpretación de PSI y último veto de Qwen

PSI de memoria mide fracción de tiempo con tareas detenidas esperando
memoria. `some` indica que se afecta al menos una tarea y `full` que
todas las tareas no ociosas del ámbito están detenidas a la vez. Los
tiempos se solapan y se leen por separado. `avg10`, `avg60` y
`avg300` son promedios exponenciales en porcentaje, con memoria del
historial anterior a cada muestra. Para un intervalo observado, calcular
`100 × Δtotal_us / Δtiempo_us` usando reloj monotónico y la misma
identidad de cgroup. Registrar cada valor de `some` y `full` sin
sumarlos. Un 0,36 en PSI significa 0,36 %, equivalente a 0,0036 como
fracción. El redondeo de `avg10` puede ocultar micropulsos que sí
aparecen en el total. La medida global revela impacto en la PGX y
la local en las tareas del grupo. La procedencia de la presión y el
riesgo de OOM requieren telemetría adicional.
[PSI de Linux](https://docs.kernel.org/accounting/psi.html) ·
[Medias en el kernel](https://github.com/torvalds/linux/blob/master/kernel/sched/psi.c#L331-L343) ·
[cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html).

Qwen E0 ordinario, operación nativa `36e8382ef7bd`, arrancó con
preflight conforme, ≥89,84 GiB disponibles y `avg10=0,00 %`. Las
13 primeras muestras DQ56 quedaron en 0,00 %, incluidos los deltas
PSI entre ellas. La muestra 14 vetó a **0,634 s** de la marca inicial de
prefill, **12,478 s** desde el baseline. El terminal inicial salió a
**30,359 s** de pared. Ningún token de salida ni propuesta se persistió.
[Informe y recibos E0](VALIDACION_FUNCIONAL_ORDINARIA.md#qwen-textual-e0-del-2-de-diciembre-de-2026).

| Señal | Observación acreditada |
| --- | --- |
| PSI avg10 | 0,36 % `some` y `full`, tanto global como en cgroup. La sonda escribió `host_psi_high` por el orden de los predicados. |
| Totales en el intervalo de 1,029461 s | Host +58.510/+58.010 µs, equivalente a 5,68/5,64 % del intervalo. Cgroup +41.014/+41.014 µs, aproximadamente 3,98 %. Estas tasas usan los timestamps del puerto y sus lecturas sucesivas. |
| Cronología del pulso | El snapshot del worker junto a `prefill_start` ya tenía los 41.014 µs locales y los incrementos de reclaim global, con `avg10` aún 0,00. Por tanto, observar el veto dentro del prefill no sitúa el origen del pulso dentro de esa fase ni antes del lanzamiento. |
| Reclaim, faults, swap y OOM | +15.502 en cada contador global de páginas escaneadas y recuperadas, unos 60,55 MiB en cada contador de páginas de 4 KiB, sin sumarlos. Cero reclaim directo local, un major fault global y uno local en ese intervalo, cero variación de swap I/O y cero delta de OOM o eventos del grupo. Cerca de 16 GiB de swap ya ocupada globalmente y unos 11,5 MiB libres en la marca de fase. Swap local 0 en dicha marca. |
| RAM, RSS y CUDA | 87,63 GiB disponibles al veto, 1,36 GiB máximos muestreados en `memory.current`, RSS ≈0,98 GiB en la marca de prefill. Los 16,38 GB mapeados son tamaño de pesos, con residencia y pico CUDA en el veto indeterminados. La lectura de métricas del grupo no atribuye la totalidad del uso físico del iGPU. |
| Liberación | SIGTERM propio, sin OOM observado. El postflight inicial aún midió 0,36 % y retuvo la liberación. La reconciliación midió 0,00 % con deltas bloqueantes vacíos, cgroup retirado, cero PIDs CUDA y StageLease libre. |

El episodio quedó corroborado por presión local y reclaim global.
La evidencia es insuficiente para certificar presión sostenida, OOM
inminente o la autoría del reclaim global. Aun omitiendo los promedios,
v4 también habría detenido por PSI local o por la combinación de PSI
global con reclaim directo. La candidata conserva los tres.

## Incidencias históricas y comparación con controles

El inventario contiene 98 trazas únicas DQ56, 22 copias deduplicadas,
6.854 muestras y 42 terminales de worker `SUCCEEDED`. Encontró
34 terminales `STOPPED_MEMORY`, 31 con STOP explícito de MemoryGuard y
tres monitores iniciales con deltas de reclaim pero sin motivo estructurado.
Entre los 34 terminales se acreditaron cuatro condiciones críticas según
el criterio vigente de swap/OOM, una con pulsos por encima de 100 µs en
intervalos consecutivos, dos posiblemente conservadoras y 27 con evidencia
insuficiente para certificar criticidad, persistencia o conservadurismo.
La categoría crítica por swap acredita actividad vetada, cuya magnitud
puede ser de una sola página. La presión consecutiva no implica una
meseta continua o degradación grave. [Inventario y replay](../.runtime/mvp-general-development/memoryguard-audit-offline-20261202/replay-full.json).

Se inventariaron además 66 monitores de contenedor deduplicados, incluidos
lotes cartográficos, con 18 vetos por sus guardas. Catorce reproducen el
conjunto de métricas disparadoras con la revisión archivada de la guarda
CT2L. Cuatro divergen. El archivo mezcla revisiones y conserva una cola de
hasta 16 muestras por contenedor, que puede omitir el origen de un aviso.
Las cinco trazas del runner residente
quedan como evidencia documental. También se cotejaron 33 veredictos de
la política B CPU, 25 de éxito y ocho de memoria, con motivos de swap
global, reclaim, PSI reciente, timeout o telemetría esencial. Sus recibos
recogen decisiones y episodios, con cobertura parcial de las sondas para
replay. Los recuentos de formatos se conservan
por separado porque una misma operación puede haber escrito varias trazas.
La búsqueda por nombres privilegia los formatos normalizados. Un
subdirectorio de raster histórico era ilegible para esta cuenta y los
receipts del grupo de revisión científica quedaron fuera. La cobertura
mide el archivo accesible y no estima una tasa de fallos de la PGX.

| Expediente | Señal observada y fase | Valoración |
| --- | --- | --- |
| Q1 DQ, transferencia y varios prefills del 23–30 de noviembre | Swap de una o dos páginas, o PSI local y reclaim de hasta decenas de miles de páginas. En una Q1 el pulso global de 9.905 µs llegó antes del primer token con PSI local y otros deltas decisivos en cero. | Conservar el veto de swap/combos. Las trazas censuradas de PSI global aislado carecen de duración y atribución suficientes para reconfigurar el umbral. [Registro](EXPERIMENTS.md#2026-11-27--q1-histórica-interrumpida-por-memoryguard) · [Contraste prefill](DIALOGUEVPR_TECHNICAL_REPORT.md#21-transición-del-encoder-al-prefill-en-gb10). |
| Q2 CPU del 24 de noviembre | Dos pulsos de 1 µs a 60,718 s, con estabilidad intermedia y sin señal local ni otros bloqueos. Una ejecución posterior con la variante de micropulsos terminó de generar y se rechazó por formato. | Posible veto conservador. La reemisión y su salida son un expediente distinto. [Recepción y análisis](DQ_Q2_PSI_RECOVERY.md). |
| CT2L E2 y H26 | Durante la carga CLIP hubo un caso con reclaim global 1.069 páginas y otro con 392 MiB global, 2,82 MiB local y PSI 0,18 % global, 0,36 % local. En H26, dos intervalos de reclaim (53 y 238 páginas) separados por una muestra limpia durante transferencia. | Episodios de distinto tamaño. En H26 existía margen y se verificó la liberación. La decisión sujeta a la guarda histórica se conserva. [CT2L E2](DQ_E2_FUNCTIONAL_VALIDATION.md) · [H26](EXPERIMENTS.md#2026-11-28--crosstext2loc-e0-de-h26-detenido-por-memoryguard). |
| CT2L independiente, 1 de diciembre | +1.036 y +4 µs en intervalos vecinos, sin presión local. En otro intento, cierre 0 y vector diagnóstico, pero +1.067 páginas globales y PSI dentro del intervalo de la retirada del cgroup con aviso pendiente. | Ambos conservan sus vetos. El segundo es una condición de confirmación de CT2L acreditada, aunque el motivo envolvente diga telemetría. [Calificación y contrastes](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-lanzamiento-trazado-en-gb10). |
| F5.3 CUDA, 30 de noviembre y E3 | +239 y +592 µs adyacentes en 1,044 s con local 0. Otros intentos generaron JSON con 26, 28, 33 y 115 muestras `OK` y sufrieron rechazos del contrato semántico o de expansión. | Mantener el veto por recurrencia inmediata y distinguir el rechazo del producto. [F5.3](F53_E3_REFINEMENT_CLOSURE.md). |
| VLM BF16 en contenedor | Par en 0,54 % en carga a 13,56 s, cgroup máximo 901 MB y cierre acreditado. Los monitores OCR incluyen reclaim global de 68–157 MB, PSI local y errores de cierre. | Mantener el veto en los perfiles archivados. El grupo conjunto CUDA DQ56 sí dispone de control completo. [Detalle de monitor](../.runtime/independent-refinement/vlm-pair-dev.ONBkqfzq/cuda/out/monitor.json). |

| Control GB10 con terminal nativo `SUCCEEDED` | Muestras | Pico cgroup muestreado | Evidencia adicional |
| --- | ---: | ---: | --- |
| Qwen E0 ATS `2b1c9ccb10` | 27 | 1,53 GiB | 126,44 MiB de pico asignado por el asignador CUDA. |
| CT2L FP32, TF32 permitido `522fed0bfc` | 13 | 0,93 GiB | 499,66 MiB asignados y 560 MiB reservados por CUDA. |
| DQ-Pilot Q1 secuencial `988899f567` | 63 | 1,85 GiB | Pasó generación y liberación. Delta de asignador por los pesos 0 en el informe ATS. |
| F5.3 caché estática `c04bd5767d` | 43 | 1,79 GiB | 451,96 MiB de pico asignado. Es un control del backend, no la calificación del selector. |
| VLM conjunto `e5a7712a87` | 31 | 2,02 GiB | 17,66 GiB de RSS de worker, picos CUDA asignado/reservado de 349,21/404 MiB. |

Los controles anteriores terminaron con postflight sin delta bloqueante,
PSI 0,00 % y salida 0. La dispersión de fases y métricas impide estimar
un único umbral a partir de sus picos. Las cuatro operaciones DQ de
comparación con paneles muestran que `MemAvailable` previo también
puede ser mayor en la ejecución vetada. El archivo JSON conserva
disponibilidad, PSI, `vmstat`, RSS/CUDA cuando el recibo los mide,
cgroup, fase conocida, duración observada, terminal y liberación. En
algunos casos hay solo una devolución del puerto o un campo ausente.
[Controles y cotejo de montajes](CT2L_INDEPENDENT_QUALIFICATION.md#continuidad-offline-de-qwen-dq-pilot-y-vlm) ·
[Comparación prefill DQ](DIALOGUEVPR_TECHNICAL_REPORT.md#21-transición-del-encoder-al-prefill-en-gb10).

## Implicaciones del GB10

La PGX es ARM64 y usa páginas de 4 KiB. La DRAM del GB10 se comparte
entre la CPU Arm y la GPU Blackwell. El tamaño de un mapeo `safetensors`
es espacio de direcciones. RSS incluye páginas compartidas y puede
contarlas varias veces entre procesos. PSS reparte páginas compartidas.
`memory.current` contabiliza los cargos del cgroup, incluidos tipos de
memoria de kernel, anónima y de archivo. El asignador CUDA contabiliza
tensores y bloques reservados. La reserva incluye la memoria que el
asignador ya considera asignada. Estas métricas y el cambio en
`MemAvailable` se solapan. Sumarlas como consumo total sería doble
contabilización. El código DQ56 leído no realiza esa suma. Su alcance
sí deja un punto ciego para páginas compartidas, mapeos GPU y cargos
efectuados fuera del worker. NVIDIA también documenta que
`cudaMemGetInfo` omite parte de la memoria reclamable, y que
`nvidia-smi` en el iGPU puede carecer de framebuffer reportable.
[Guía de NVIDIA sobre GB10](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html) ·
[Asignador PyTorch](https://docs.pytorch.org/docs/stable/notes/cuda.html#memory-management) ·
[Contabilidad del kernel](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory).

El expediente de Qwen muestra verificación de pesos de 9,141 s, mapeo
de 0,355 s, crecimiento de memoria anónima y fallos menores. El
prefill puede materializar páginas de archivo, activaciones, caché KV y
workspaces. El postflight separa latencia de cierre de la latencia
de cómputo. Les faltan series del asignador, contadores de migración
UVM y trazas de los procesos ajenos. El archivo no establece
fragmentación, transferencias, solapamiento o liberación incompleta
como causas de E0. Posibles optimizaciones con equivalencia comprobable
son una verificación de checkpoint deduplicada dentro de la custodia,
acotar buffers de verificación, mapear pesos una vez por operación,
reutilizar encoder en el VLM conjunto y liberar referencias auditadas
antes de desmontar. Se medirían como comparaciones emparejadas en
operaciones necesarias. `empty_cache()` solo libera bloques
desocupados del asignador y puede añadir sincronización. Pasar una
carga a CPU sigue usando DRAM compartida. Conservar GB10 secuencial,
perfiles de precisión y modelos, con F5.3 determinista, OSM y
agrupamiento en CPU. [Verificación previa y mapeo Qwen](VALIDACION_FUNCIONAL_ORDINARIA.md) ·
[Optimización de NVIDIA](https://docs.nvidia.com/dgx/dgx-spark-porting-guide/1.0.0/optimization.html).

## Contraste de los dos vetos y el sucesor ordinario

| Medida | Qwen E0 anterior | F5.3 condicionado v2 | Qwen E0 sucesor |
| --- | ---: | ---: | ---: |
| Tokens de entrada | 456 | 215 | 456 |
| Verificación del checkpoint | 9,141 s | 9,155 s | 9,020 s |
| CUDA lista a mapeo completo | 0,364 s | 0,286 s | 0,298 s |
| Mapeo completo a inicio de prefill | 0,023 s | 1,830 s | 0,022 s |
| Resultado del prefill | Veto a 0,634 s | Veto a 0,964 s | Primer token a 4,243 s según el recibo de generación |
| PSI `avg10` host / grupo en el veto | 0,36 / 0,36 % | 0,18 / 0,00 % | 0,00 % en las muestras del host y del grupo vivo |
| Delta PSI `some/full` host en el intervalo decisivo | 58.510 / 58.010 µs | 27.086 / 27.051 µs | 0 / 0 en toda la serie |
| Delta PSI `some/full` cgroup en el intervalo decisivo | 41.014 / 41.014 µs | 7.210 / 7.210 µs | 0 / 0 en toda la serie del grupo vivo |
| Reclaim directo host en el intervalo decisivo, escaneo / recuperación | 15.502 / 15.502 páginas | 136 / 136 páginas | 0 / 0 en toda la serie |
| Reclaim directo local | 0 | 0 | 0 |
| `MemAvailable` al veto o mínimo muestreado en el éxito | 87,63 GiB | 88,27 GiB | 87,64 GiB |
| Último RSS de fase antes del veto o máximo de fase en el éxito | 1.025.868 KiB | 1.148.812 KiB | 16.641.724 KiB |
| Pico de asignación CUDA | Indeterminado | Indeterminado | 118,80 MiB |
| Swap I/O y OOM del intervalo decisivo o de la serie en el éxito | 0 | 0 | 0 |
| Liberación | SIGTERM, postflight inicial aún con PSI, reconciliación verificada | SIGTERM, postflight inicial aún con PSI, reconciliación verificada | Salida 0 y liberación verificada en postflight |

Las tres operaciones completaron la verificación y el mapeo de los 399
tensores. El delta de asignador atribuido al mapeo de pesos fue cero.
En la ejecución completa el RSS subió desde 1.025.808 KiB en `prefill_start`
a 16.598.336 KiB en `first_token`. Cayó a 1.837.692 KiB en
`references_released`. El pico muestreado de `memory.current` fue 1,42 GiB.
Las lecturas de RSS, cargos de cgroup y asignador CUDA tienen alcances y
cadencias distintos. El salto medido durante la operación completa
confirma materialización de memoria en esa transición y deja indeterminada
la atribución del reclaim global de los dos vetos. El pulso local de Qwen
previo podía observarse ya en la marca de prefill. Los dos vetos coinciden
con la transición hacia el primer token y muestran distinta intensidad.
La disponibilidad alta, la swap ocupada estable y los controles completos
con RAM mínima comparable acotan la explicación. Quedan sin medir las
migraciones UVM, los picos CUDA de los vetos y la carga atribuible a otros
procesos del host.
[Qwen anterior](VALIDACION_FUNCIONAL_ORDINARIA.md#qwen-textual-e0-del-2-de-diciembre-de-2026) ·
[Traza F5.3](../.runtime/mvp-general-development/validation-resumption-20261202/f53-memoryguard-shadow.json) ·
[Traza sucesor](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/memoryguard-shadow.json).

Los controles históricos completos aportan dos contrastes. Qwen textual
ATS con 472 tokens llegó al primer token en 5,087 s y a EOS tras 10,156 s,
con pico CUDA asignado de 126,44 MiB. F5.3 con caché estática y 1.371 tokens
llegó al primer token en 4,946 s y a EOS tras 25,074 s, con pico de
451,96 MiB. Ambos registraron liberación. Las diferencias de entrada,
decodificación y presión observada limitan la comparación a cada fase.
[Control Qwen](../.runtime/mvp-general-development/fase-04-qwen3-e0-ats-20261129/execution/receipt.json) ·
[Control F5.3](../.runtime/mvp-general-development/fase-04-f53-cache-estatica-20261130/execution/receipt.json).

### Estrategia ante vetos recurrentes

| Alternativa | Prueba y criterio de avance |
| --- | --- |
| Ventanas de menor presión | Priorizar GB10. Tomar una ventana pasiva de 60 s con tope de 63 s antes de reservar. Aplazar si PSI, reclaim, swap, memoria, StageLease o exclusividad impiden admitirla. Aplicar después el preflight sellado. El sucesor Qwen acredita una observación favorable y una ejecución completa. |
| Espera pasiva acotada | Evaluar offline ventanas candidatas sucesivas con plazo total explícito, sin lock ni carga de modelo. Registrar el motivo y el estado de reserva al aplazar. Un veto después del claim consume el intento. |
| Ciclo de vida y memoria auxiliar | Mantener un worker y una carga por operación. Medir RSS/PSS, cgroup y CUDA antes y después de soltar buffers de verificación, referencias de pesos, auxiliares del tokenizer o del procesador y cachés. Acreditar salida, desmontaje y postflight repetibles. |
| Prefill | Perfilar lectura y residencia de páginas, UVM si hay sonda compatible y el pico por fase. Evaluar buffers de verificación acotados, materialización gradual y configuraciones de caché equivalentes en un alcance futuro. Comparar IDs, máscara y posiciones, EOS, salida completa y fidelidad con los mismos pesos y BF16 SDPA. |
| Configuración equivalente | Validar primero diferencias observables de latencia, memoria y resultado offline. Cualquier cambio de perfil, checkpoint o precisión necesita justificación y su propio alcance. |
| CPU/GPU mixta | Reservar para etapas imprescindibles con evidencia de ventaja y permiso explícito. Medir presión y reclaim del host durante transferencia y cómputo, porque ambas rutas comparten DRAM. |

Ante un nuevo `STOPPED_MEMORY`, conservar terminal y monitor, reconciliar
solo la invocación registrada y revisar la traza antes de preparar otro
alcance. DQ56 v4, sus umbrales, el watchdog y la exclusividad siguen
vigentes. Las alternativas de ejecución quedan en estudio offline.

### Ventanas pasivas y coste en campaña

El sucesor Qwen registró 31 muestras durante 60,097 s, preflights
conformes, 22 decisiones DQ56 `OK` y cero incrementos observados de PSI,
reclaim directo o swap I/O. Produjo 33 tokens y terminó en `SUCCEEDED`,
con cgroup retirado, CUDA sin procesos y StageLease libre. El sucesor F5.3
pasó una ventana de 60,091 s y completó su operación con 22 decisiones
`OK` en operativo y en sombra. Su abstención corresponde a la evaluación
semántica. Las dos ejecuciones aportan ventanas favorables observadas.
La relación causal entre la ventana y el éxito computacional queda abierta.
[Qwen](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-del-lanzamiento-autorizado) ·
[F5.3](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-real-del-sucesor-f53).

Una ventana de 60 s añade alrededor de un minuto por observación, aparte
del preflight propio. Una por fila en 400 filas añade 6 h 40 min. Once por
fila añadirían 73 h 20 min bajo ese supuesto. Los brazos y perfiles
reales pueden requerir cantidades distintas y algunas etapas tienen ya
observación previa. Para una propuesta factorial, medir el número efectivo
de ventanas, vetos evitados y tiempo de espera. Comparar una ventana al
principio de una sesión y ventanas dirigidas a transiciones con presión
reciente. Cada etapa conserva su preflight sellado y límites. Cualquier
aplazamiento anterior al claim requiere prueba de reserva ausente. El
plazo total de observación y el presupuesto de reanudación deben figurar
en el alcance de campaña. DQ56 v4 y su replay en sombra siguen vigentes.

## Alternativas, candidata y pruebas

| Alternativa | Decisión |
| --- | --- |
| Suprimir MemoryGuard o subir globalmente sus umbrales | Descartado. Hay actividad de swap, reclaim severo y señales locales simultáneas. Ninguna serie calibra dónde empieza la degradación perjudicial para terceros. |
| Política actual | Mantener en servicio. Sus estados y pruebas de liberación son reproducibles y compatibles con la autorización sellada. Paga vetos por picos aislados y el aviso vitalicio descrito. |
| Medir separado host/cgroup y combinar señales | Medir y publicar en el mismo reloj por fase. Mantener el veto significativo del host aunque el cgroup esté silencioso y conservar la guarda local. Etiquetar todos los disparadores de la muestra antes de plantear un cambio de precedencia. |
| Muestras consecutivas, ventana e histéresis | Candidata acotada para micropulsos globales separados por recuperación acreditada. Promedios heredados y señales críticas conservan una sola muestra como condición suficiente. |
| Perfiles por modelo o límites adaptativos | Mantener los límites de cgroup y watchdog por perfil. La calibración dinámica requeriría observaciones no censuradas de margen, latencias y degradación del host por fase. GB10 UMA dificulta sumar señales independientes como presupuestos. |
| Espera antes de autorizar y recuperación de sesión | Preferida para reducir fallos recuperables sin suavizar la protección durante un trabajo. Usar permisos, ventanas y checkpoints vigentes como frontera. |

La [candidata v1](../src/tfg_phase0/memory_guard_candidate.py) reutiliza
la clase exacta v4. El [archivo de política](../config/memory_guard_candidate_v1.json)
fija `enabled: false`, la huella de referencia y recuperación de 10 s
configurable hacia arriba. Opera sobre muestras archivadas y conserva
el contrato `OK/WARNING/STOP` con un estado diagnóstico adicional.
La variante CPU ya acreditada conserva su presupuesto original. La
guarda CT2L, arm, preflight, watchdog, StageLease, rechazo de CUDA
ajena/Ollama, identidad y liberación son independientes de la capa candidata.

| Estado | Transición |
| --- | --- |
| **NORMAL** | Baseline válido o muestra limpia. Confirma la recuperación de un aviso en la siguiente muestra, dentro de 3 s. |
| **ADVERTENCIA** | Mismo criterio v4 del primer pulso separado. Solo si fue un micropulso de PSI global, ≤100 µs y ≤0,20 % del intervalo, puede rearmarse tras confirmación limpia y al menos 10 s adicionalmente observados limpios, con huecos ≤3 s. Exige grupo vivo y ausencia de CUDA/Ollama ajenos observados. El nuevo pulso tiene los mismos límites y requiere nueva confirmación. |
| **PRESIÓN SOSTENIDA** | Otro pulso antes de quedar recuperado, o repetición de reclaim o señales mixtas que v4 veta, detiene en la misma muestra. El estado operativo indica recurrencia, y la clasificación de duración en el informe requiere métricas suficientes. |
| **CRÍTICO** | Veto inmediato de v4 por disponibilidad, PSI alto global/local, PSI y reclaim corroborados, swap/OOM, eventos del grupo, pérdida de evidencia esencial y vencimiento de confirmación. Los vetos externos del puerto siguen efectuándose por su vía propia. |

Los 100 µs y la ventana de diez segundos reutilizan referencias
existentes, incluida la guarda CPU que se ejercitó después del caso
histórico. La tasa de 0,20 % y el máximo de 3 s se toman de v4. El
rearme es deliberadamente más exigente en reposo verificable que
aceptar intervalos con varios pulsos presupuestados. El dato de diseño
fueron los dos pulsos de 1 µs de Q2. Las pruebas sintéticas usaron
otros tamaños e intervalos, bordes y pérdidas de evidencia. Las
trazas GB10 restantes son contraste retrospectivo, con la limitación
de que el archivo ya era conocido. La validación prospectiva sigue
pendiente.

| Replay DQ56, 87 trazas y 6.315 muestras | Referencia | Candidata |
| --- | ---: | ---: |
| STOP de MemoryGuard | 25 | 24 |
| Avisos | 9 | 10 |
| STOP de las 86 trazas retrospectivas | 24 | 24 |
| Tiempo de respuesta en los STOP comunes | Primera muestra decisiva conservada | Mismo índice de muestra, delta 0 |
| Cambio observado | Q2 CPU de diseño, STOP en la muestra 191 a los 200,882 s de monitor | Aviso en esa muestra. La traza termina allí, sin confirmación posterior observable. |

El replay reproduce los 25 STOP con motivo y nueve avisos de la
referencia. Incluye dos fixtures de carga real para comprobar los
contratos del puerto y el monitor. Por grupo, los vetos reproducidos se reparten entre 15 de DQ,
dos CT2L, tres de Qwen textual/carga, dos F5.3 y tres G1 de carga
sin componente en el plan. Ninguna traza VLM DQ56 cambió. Los
contenedores VLM siguen sujetos a su guarda histórica y el replay
complementario conserva sus límites. Se preservaron todos los vetos de
swap, PSI local, combinación PSI/reclaim y telemetría registrada en el
conjunto comparable. No hay observación del futuro contrafactual del
worker ni del host tras el veto. Las 86 pruebas dirigidas, incluidos 29
casos sintéticos/validaciones de la candidata, cubrieron presión
aislada y repetida, host y grupo, OOM, swap, reclaim, poca RAM,
huecos, telemetría, identidad, cierre, actividad ajena, recuperación,
StageLease a través de los contratos y los puertos del factorial.
[Pruebas](../tests/test_memory_guard_candidate.py) · [Resultados](../.runtime/mvp-general-development/memoryguard-audit-offline-20261202/replay-full.json).

Para reproducir desde la raíz del checkout, usar el intérprete local
y el árbol nativo archivado. El runner solo lee trazas y recibos,
fija la referencia por SHA-256 y requiere un destino nuevo.

```bash
native="$PWD/.runtime/mvp-general-development/native-ct2l-text-dq-q3-exact-repeat-20261201"
audit_dir=$(mktemp -d /tmp/tfg-memoryguard.XXXXXX)
archive=/tmp/opencode
PYTHONPATH="$native:$native/src" "$archive/venvs/dq-pilot-arm64-v1/bin/python" -B \
  scripts/replay_memory_guard.py --archive .runtime \
  --archive "$archive/dq-gb10-integrated-6Dc7Go9W" \
  --archive "$archive/dq-pilot20-real-phase-b-run-v4" \
  --archive "$archive/dq-pilot19-resident-phase-b-cpu-v1" \
  --archive "$archive/dq-pilot19-resident-phase-b-cpu-v2" \
  --archive "$archive/dq-pilot19-resident-phase-b-cpu-v3" \
  --archive "$archive/dq-pilot19-resident-phase-b-cpu-v4" \
  --output "$audit_dir/replay.json"
```

El resultado archivado tiene SHA-256
`b31747f03cf988c5b2964c98d1a294f7599616eb8168bdad70c911b40f186c7a`.
[Implementación del replay](../scripts/replay_memory_guard.py).

## Recuperación nocturna para 400 filas

La propuesta reutiliza `ExecutionWindow`, el ID de sesión derivado de
campaña y fila, `checkpoint_writer_lock`, resultados atómicos y los
estados `PENDING/RESERVED/terminal` del supervisor. Hoy el cliente
escribe intención antes de enviar y recupera una reserva sin reenviar.
Un fallo en el segundo preflight de `submit` puede quedar entre
intención y reserva. El cliente actual trata la ambigüedad como
detención. Para recuperar ese caso automáticamente se necesita del
supervisor un recibo tipado, persistido bajo su mismo lock, que pruebe
`DEFERRED_PRECLAIM` y ausencia de reserva, claim y lanzamiento. Un
`PENDING` aislado tras un error de transporte carece de esa prueba.

| Estado | Acción de la futura política |
| --- | --- |
| Aplazado preclaim | Elegible solo para presión transitoria, CUDA/Ollama incompatible, StageLease ocupado por trabajo legítimo o ventana aún no apta. Conservar ID, presupuesto e insumos. Establecer primero una ventana pasiva de 60 s con los predicados de admisión vigentes, como en la caracterización H26. Repetir el preflight inmediatamente antes de reservar. |
| Reservado o iniciado | Persistir intento y operación, adjuntar la invocación exacta y reconciliarla en reinicio. Si falta prueba de liberación, bloquear nuevas reservas GPU. Cancelar por plazo únicamente el worker propio. |
| Terminal | Escribir una fila idempotente por clave de campaña y variante. Mantener `STOPPED_MEMORY`, timeout, OOM, fallo técnico, salida inadmisible o éxito. Los terminales cuentan en el denominador predeclarado y los fallos de integridad, permisos, derivación o telemetría esencial requieren revisión. |
| Nuevo intento expresamente autorizado | El protocolo sucesor puede autorizar una sola operación adicional por causa predeclarada y con ID, presupuesto y hash propios, padre terminal y cierre verificado. La autorización actual habilita cero reintentos de terminales. |

Como parámetros de planificación, proponer hasta 15 min de espera por
operación y hasta 10 evaluaciones pasivas separadas por esperas
crecientes de 30, 60 y como máximo 120 s. Acotar además por la
caducidad del permiso y la ventana nocturna. Son presupuestos de
cola a sellar, sujetos a la duración disponible, y no nuevos umbrales
de presión. Al agotarlos, persistir `DEFERRED_WINDOW_EXHAUSTED` para
la ventana autorizada siguiente. Admitir una etapa solo con margen
para el timeout real de su perfil, cierre y reconciliación. El
lanzador actual valida el margen del observador, y la versión de
campaña debe calcular además el máximo para los workers que pueda
despachar. Conservar un único StageLease GPU y procesar filas
independientes según el orden experimental sellado. Antes de reanudar,
cotejar checksums de campaña, fila, sesión, etapado y último recibo.
Una interrupción durante publicación vuelve a leer el terminal y
deduplica por clave, incluida la fase de respuesta del observador.
Medir aplazamientos, tiempos de espera y éxitos por factor. Las
estimaciones provisionales de 64,29 h y 24,90 h no garantizan completar
400 filas en una noche. [Adaptador factorial](../backend/atlas_api/factorial_adapter.py) ·
[Puertos PGX](../backend/atlas_api/dialogue_pgx.py) ·
[Lanzador factorial](../scripts/run_factorial_runtime.py).

## Atlas y validación real mínima

Mantener la implementación de la decisión en un solo adaptador DQ56
y una única descripción de política por alcance. En una validación
futura, evaluar primero en sombra a partir del mismo stream, con
versiones y huellas del preflight, supervisor, configuración y
pipeline en el manifiesto protegido. El cliente web y el factorial
consumen el terminal común con evidencia de liberación. Para un
eventual cambio efectivo, vincular la política al compilador y
registro protegido por perfil. Evitar cualquier selector de política
en una petición de usuario. La custodia y la autorización del
sucesor exigen readback de identidad, supervisor, montajes, registro,
restricciones Docker y canales. Observer, Supervisor, intermediario,
operaciones derivadas y Observador Codex continúan en su línea de
preparación. La autenticación personal y el egreso restringido
siguen pendientes. Centro conserva 18 operaciones y 11 lanzamientos
GB10 y su permiso histórico de E0 sin consumir.
[Activación Atlas](PGX_ACTIVACION_OPERATIVA.md) ·
[Alcances ordinarios](VALIDACION_FUNCIONAL_ORDINARIA.md).

1. Calificar el selector F5.3 con su testimonio sintético, permiso singular
   correspondiente y evidencia de menú, concordancia y liberación. El
   alcance ya preparado conserva su política vigente.
2. Emitir el sucesor de Qwen E0 ordinario para su validación textual,
   pues su autorización singular anterior quedó consumida. Acreditar
   generación, admisión y tiempos desde verificación hasta publicación.
3. Ejecutar la nueva trayectoria ordinaria DialogueVPR dentro de sus
   permisos de desarrollo, sin repetir la calificación CT2L. Reusar su
   recuperación necesaria como control.
4. Si el primer handoff nuevo es elegible, sellar el alcance VLM y
   contrastar gate, claims, latencia y liberación del worker conjunto.

En esas operaciones, recopilar los tiempos monotónicos de las sondas
host y grupo, `avg10/60/300`, `total`, eventos cgroup, swap, faults,
RSS/PSS y asignador CUDA por fase, cgroup y postflight. Comparar ambos
motores sobre el mismo recibo sin modificar los resultados. El criterio
de admisión de una política sucesora necesita preservación de vetos
críticos a igual muestra observada, prueba de liberación y presupuesto
compartido, avisos con recuperación comprobada, paridad de salida y
evidencia de que el cambio abre casos recuperables en GB10. Si cambia
la política vinculada, emitir alcance sucesor con hash y autorización
expresa antes de que tenga efecto. La validación offline ha consumido
cero inferencias, descargas y autorizaciones de F5.3 o Centro.
