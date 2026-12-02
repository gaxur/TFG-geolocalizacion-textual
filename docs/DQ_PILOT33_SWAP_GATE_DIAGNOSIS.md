# DQ-PILOT.33 — Diagnóstico pasivo del fallo de swap de Qwen E0

## Resultado y alcance

El intento autorizado terminó `FAILED` al detectar **una página adicional de
swap-in global: 4.096 bytes**. No llegó al marcador previo a carga del worker;
no existe salida, carga acreditada ni inferencia Qwen E0. No se ejecutaron CT2L
ni DQ-Pilot para esta sesión. En esta tarea solo se observaron recursos y se
ejecutaron pruebas CPU; no se cambiaron gates, autorizaciones, sesiones o
contenedores. No se consultaron H33, H38–H61 ni ground truth.

Sesión: `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97`.
Descripción inmutable: «Estoy en una plaza amplia rodeado de edificios».
SHA-256: `09b0c8ab0d08093de96fe1c5fa657afac0b6c915b18f6fb439edca04d21c879b`.

## Reconstrucción del intento original

Fuente privada original:
`/tmp/opencode/dq-pilot32-state/dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97/`.
Se conservaron todos sus archivos; sus hashes quedan en `reconstruction.json` del
diagnóstico. Horas siguientes en UTC, salvo la salida `vmstat`, que indica CET.

| Paso | Evidencia | Alcance temporal |
| --- | --- | --- |
| Preflight | Tres muestras, `pswpin=3781705`, resto de counters estable, PSI 0, CUDA vacío y ningún modelo Ollama residente | El código separa las muestras mediante esperas de 1 s; no guarda timestamps |
| Reserva y entradas vinculadas | `claim.json` y copias de request/plan/aprobación/sesión | Antes de crear Docker; mtime de claim `16:13:13.730761155Z`, no timestamp del gate |
| Creación Docker | `Created=2026-11-20T16:13:13.767321008Z` | Timestamp Docker |
| Inicio Docker | `StartedAt=2026-11-20T16:13:13.797927327Z` | Timestamp Docker |
| Primera y única muestra durante | `pswpin=3781706`, RSS del PID init 25.304 KiB, disponible 96.825.092 KiB, PSI 0, CUDA vacío | Después del inicio y antes de la detención; sin timestamp de muestra |
| Activación del gate | `ValueError: swap, reclaim directo u OOM: divergencia` | Inmediatamente después de leer esa muestra, según el código |
| Detención | `FinishedAt=2026-11-20T16:13:16.051130981Z`, `ExitCode=137`, `OOMKilled=false` | Tiempo Docker iniciado→terminado: aproximadamente 2,253 s; no latencia de inferencia |
| Postflight | Segunda divergencia en `terminal-commit.json`; `release.json={"verified":false}` | El código detiene/verifica Docker antes de evaluar counters; no persiste la muestra final si falla el gate |

La diferencia confirmada entre baseline y primera muestra es:

| Contador global | Baseline | Primera muestra | Delta |
| --- | ---: | ---: | ---: |
| `pswpin` | 3.781.705 | 3.781.706 | +1 página |
| `pswpout` | 16.050.737 | 16.050.737 | 0 |
| `pgscan_direct` | 27.529.401 | 27.529.401 | 0 |
| `pgsteal_direct` | 25.467.406 | 25.467.406 | 0 |
| `oom_kill` | 0 | 0 | 0 |

El tamaño de página del host comprobado es 4.096 bytes. El intervalo identificable
es **última muestra preflight→primera muestra durante**, que incluye preparación
de archivos y creación/inicio de Docker. No puede fecharse más exactamente ni
afirmarse que el incremento ocurrió durante un intervalo nominal de 0,5 s: el
fallo sucede en la primera iteración, antes de esa espera del monitor.

`worker-started.json` se escribe después de validar el checkpoint y antes de
invocar `generate()`. Está ausente, al igual que `qwen-e0.json`, telemetría y
release del worker; los logs Docker están vacíos. El fallo ocurrió antes de
alcanzar la ruta de carga del modelo. El código 137 por sí solo no demuestra OOM;
Docker informa `OOMKilled=false` y el contador global no aumentó.

### Limitación de postflight

`finish()` detiene el contenedor, lee el host y aplica el mismo baseline global.
Solo entonces devuelve su informe de liberación. Si un contador acumulativo ya
divergió, puede seguir rechazando el postflight aunque cesara la actividad. En
ese caso se pierde del informe la evidencia parcial de Docker y la muestra final.
Esto explica que el archivo original diga `verified=false`; no permite conocer
el delta exacto posterior. No se sobrescribió ni se convirtió en un éxito.

Una inspección nueva confirma por separado `Running=false`, `Restarting=false`,
`Pid=0`, cero reinicios y ausencia de procesos CUDA de cómputo en los inventarios
antes/después de la observación. El contenedor detenido se conserva como evidencia,
no como proceso residual activo. No hay medición Torch de liberación ni de pico
CUDA del intento, pues no se alcanzó la carga.

## Observación pasiva de 60 segundos

Artefactos privados:
`/tmp/opencode/dq-pilot33-swap-diagnosis-20261120T162522Z/`.

Se tomaron 61 muestras a intervalos de aproximadamente 1 s, de
`2026-11-20T16:25:23.041280+00:00` a
`2026-11-20T16:26:23.041426+00:00`: duración monotónica 60,00016 s.
Cada muestra conserva `/proc/vmstat`, `/proc/meminfo` y `/proc/pressure/memory`,
UTC, tiempo transcurrido y valores parseados en `samples.jsonl`.
`vmstat -w -t 1 61` se registró paralelamente: **la primera fila resume desde el
arranque**, no ese segundo; las 60 filas de intervalo tienen `si=so=0`.

| Métrica | Inicio | Fin / máximo | Delta en 60 s |
| --- | ---: | ---: | ---: |
| `pswpin` | 3.781.706 | 3.781.706 | 0 |
| `pswpout` | 16.050.737 | 16.050.737 | 0 |
| `pgscan_direct` | 27.529.401 | 27.529.401 | 0 |
| `pgsteal_direct` | 25.467.406 | 25.467.406 | 0 |
| `oom_kill` | 0 | 0 | 0 |
| PSI `some/full avg10` | 0 / 0 | máximo 0 / 0 | Sin incremento de sus totales de stalls |
| `MemAvailable`, KiB | 96.826.212 | final 96.806.328 | −19.884 |
| `SwapFree`, KiB | 2.740 | 2.740 | 0 |
| `SwapCached`, KiB | 25.960 | 25.960 | 0 |

`MemAvailable` osciló entre 96.765.312 y 96.850.940 KiB: aproximadamente
92,28–92,36 GiB, amplitud 83,62 MiB. Ningún intervalo presentó deltas de swap,
reclaim directo, `allocstall_*` u OOM. No hay evidencia de actividad sostenida de
swap ni presión de memoria durante esta ventana; no es una prueba bajo carga GPU.

**Riesgo separado:** `SwapTotal=16.777.212 KiB` y solo 2.740 KiB libres
(aproximadamente 2,68 MiB; ocupación 99,984 %). Swap ocupado no equivale a swap I/O
actual, pero deja un margen mínimo ante una futura presión. No se vació swap ni
se tocaron procesos. Una lectura posterior de `VmSwap` encontró 260 procesos con
páginas en swap, incluidos procesos `opencode`, `node` y `pt_main_thread`;
`process-swap-observation.json` conserva las mayores cifras visibles. Son gauges
actuales, no atribución de aquella lectura de 4 KiB ni motivo para terminar procesos.

Ollama tiene un servidor activo `/bin/ollama serve`, pero `/api/ps` devuelve
`models=[]` antes y después: **servicio activo, ningún modelo residente declarado**.
`nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader`
devolvió lista vacía con código 0 en ambos extremos. Esto describe procesos CUDA
de cómputo observables, no afirma ausencia de toda actividad gráfica del host.

## Hechos, hipótesis y atribución

- **Hecho:** el gate compara igualdad exacta de cinco contadores globales con el
  baseline original; una sola página basta para abortar, aun con PSI 0 y mucha
  memoria disponible. La reproducción CPU con la muestra real confirma que solo
  esa diferencia causa el rechazo.
- **Hecho:** no se capturaron counters del cgroup ni timestamps de muestras en
  el intento. La ruta systemd esperada del cgroup del contenedor ya no existe;
  no se dispone de su estado histórico para reconstruir atribución.
- **Hipótesis compatible:** un proceso existente pudo acceder a una página
  previamente intercambiada, incluso sin nueva presión. Otra posibilidad es
  actividad de preparación/arranque del runtime. No se identifica responsable.
- **No demostrado:** que Qwen necesitara swap, que la página fuera del worker,
  que hubiera thrashing, OOM, ni que el evento fuera definitivamente ajeno.

`memory.swap.current` sería ocupación por cgroup, no un contador de lecturas.
`memory.stat` puede aportar fallos mayores/reclaim y `memory.events` OOM; un fallo
mayor tampoco distingue por sí solo fichero frente a swap. Una futura instrumentación
debe declarar la semántica y disponibilidad real de cada métrica, sin inventar
atribución de I/O. Los contadores globales siguen siendo importantes para proteger
el host compartido aunque no pertenezcan al worker.

## Recomendación y riesgos

**Conservar el gate vigente por ahora y no reintentar.** Es muy sensible y puede
producir falsos positivos respecto a «presión causada por Qwen», pero este único
evento y una ventana de reposo no justifican una tolerancia numérica segura,
especialmente con swap casi lleno. La causalidad de este caso no está resuelta.

Antes de plantear una relajación recomiendo autorizar una mejora de trazabilidad,
sin cambiar umbrales: timestamp de todas las muestras, deltas por intervalo y
baseline; evidencia Docker y postflight persistida incluso si falla otro gate;
lecturas de cgroup mientras existe y señalización explícita de métricas no
disponibles. No se implementó aquí, ni se regeneró el paquete congelado.

Una política posterior, **solo propuesta y no aceptada**, podría separar un
swap-in global aislado de swap atribuible y presión sostenida, manteniendo parada
ante OOM, reclaim directo, swap-out, memoria/PSI fuera de presupuesto, CUDA ajena
o telemetría insuficiente. Los límites de cantidad, tasa y ventana requerirían
datos adicionales y aprobación expresa; no se adoptó «una página permitida».

Riesgos de relajar: tolerar el inicio de thrashing, atribución incompleta,
transitorios entre muestras, retraso de PSI `avg10`, presión de otros servicios
y prácticamente ningún margen de swap. Riesgos de conservar: abortos benignos,
indisponibilidad y autorizaciones agotadas sin carga. No se compensa ninguno
mediante retries ni alterando servicios ajenos.

### Pruebas CPU para cualquier propuesta futura

1. Swap-in global aislado con cgroup estable frente a swap-in repetido/sostenido;
   fronteras de cantidad, tasa y ventana aprobadas, sin cambiar defaults.
2. Swap-out, reclaim directo, OOM global/cgroup y bajo `MemAvailable`: parada.
3. PSI por intervalo/total y `avg10`: distinguir retraso del promedio y ráfagas.
4. Cgroup ausente, lectura denegada, gauge estable con I/O o counter reiniciado:
   declarar desconocido y aplicar el comportamiento fail-closed aprobado.
5. Fallo del gate con contenedor ya detenido: conservar evidencia parcial y
   muestra postflight; nunca convertir `FAILED` en éxito automáticamente.
6. Timeout/kill, CUDA residual, doble lanzamiento, autorización caducada y
   prohibición de continuación: conservar garantías de DQ-PILOT.32.

En esta tarea pasaron las **15 pruebas CPU existentes** de contrato/ciclo de vida.
Además se reprodujo el rechazo con la muestra original, se comprobó que una copia
CPU con counters iguales pasa y se verificó el rechazo por caducidad de la
aprobación original. Esa copia no modifica evidencia, gate ni presupuesto.
Registro: `cpu-checks.txt`; no son resultados de inferencia.

## Estado de sesión y siguiente gate

La sesión durable y su copia vinculada son iguales byte por byte:
SHA-256 de archivo `6e5987ca08037f4e2022a33b9b3da2e740741897dc42f07178f8028927811188`.
Continúa `waiting_authorization`, `current_stage=QWEN_E0`,
`gpu_used=false`, `search_executed=false`, sin ranking. Recuperable no significa
que el lanzador permita repetir la operación fallida.

El intento está cerrado en `terminal-commit.json` como `FAILED`. La autorización
original **no puede reutilizarse**: existe reserva durable por sesión que rechaza
reintentos y caducó a `2026-11-20T16:23:11Z`. El archivo original conserva
`authorization_consumed=false`; no se falsificó ese flag. La garantía de
single-use aquí la proporciona la reserva y, actualmente, también la caducidad.

No se creó ninguna nueva autorización. Siguiente paso, no iniciado: decidir si se
autoriza mejorar instrumentación conservando la política. Cualquier recuperación
de ejecución requerirá un procedimiento explícito que preserve el intento
cerrado, paquete y autorización nuevos y preflight vivo; no borrar reservas ni
reutilizar aprobaciones. CT2L y DQ-Pilot siguen sin autorización para esta sesión.

## Artefactos del diagnóstico

En el directorio privado indicado: `samples.jsonl`, `summary.json`, `vmstat.txt`,
`inventory.before.json`, `inventory.after.json`, `reconstruction.json`,
`session-observed.json`, `container.logs.json`, `process-swap-observation.json`,
`cpu-checks.txt` y `hashes.json`. El observador usado es
`/tmp/opencode/dq_pilot33_passive_observer.py` y no importa modelos ni modifica
procesos. El inventario original y los hashes de request/plan/aprobación permanecen
conservados; no se modificó el worker ni el lanzador autorizado.
