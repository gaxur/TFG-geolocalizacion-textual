# DQ-PILOT.34 — Instrumentación implementada y diagnóstico del swap GB10

## Resultado

Instrumentación implementada, **40 pruebas CPU superadas** y muestreo pasivo
real del host comprobado. No se ejecutaron modelos/GPU, no se prepararon nuevas
autorizaciones, ni se cambiaron swap, umbrales, sesión o contenedores.

Hay evidencia suficiente **a nivel de recursos para plantear otro intento Qwen
E0 con los límites actuales**, condicionado a un preflight nuevo. No equivale a
autorizarlo ni a tener hoy un paquete ejecutable de recuperación. La reserva del
intento cerrado sigue impidiendo repetirlo; no se borró ni se eludió.

## Implementación

| Archivo | Cambio |
| --- | --- |
| [`scripts/dq_pilot34_memory_telemetry.py`](../scripts/dq_pilot34_memory_telemetry.py) | Muestreo pasivo versionado, timestamps, métricas globales y cgroup, errores explícitos y deltas |
| [`scripts/run_dq_pilot32_qwen_e0.py`](../scripts/run_dq_pilot32_qwen_e0.py) | Integra muestreo en preflight, antes de start, durante y postflight; conserva el informe aunque falle el gate |
| [`tests/test_dq_pilot34_memory_telemetry.py`](../tests/test_dq_pilot34_memory_telemetry.py) | 25 pruebas nuevas de métricas, errores, deltas, persistencia y ciclo de vida con mocks CPU |
| [`tests/test_dq_pilot32_qwen_e0.py`](../tests/test_dq_pilot32_qwen_e0.py) | 15 regresiones existentes; adaptación del mock de timeout y uso de directorio temporal para postflight |

Cada muestra `dq-pilot34-memory-sample-v1` registra:

- UTC y `monotonic_ns` al inicio/final de la lectura; `phase`, ID del contenedor y
  PID observado. La lectura no se presenta como instantánea atómica.
- `host.scope=host_global`, memoria disponible y swap total/libre/usado en KiB;
  `/proc/vmstat`, PSI `some/full` con `avg10/60/300` y total en microsegundos.
- Deltas desde baseline y muestra anterior de los cinco counters originales,
  equivalencia lógica de páginas de swap a bytes y detección de counter decreciente.
  No confundir bytes lógicos con I/O físico del dispositivo.
- Cgroup v2 resuelto desde `/proc/PID/cgroup`: `memory.current`, `memory.swap.current`,
  máximos configurados, `memory.stat`, eventos locales/jerárquicos y PSI.
  Si falta o desaparece, se registra la razón; nunca se sustituye por cero.
- Errores de las lecturas obligatorias originales separados de métricas opcionales
  del cgroup. Un fallo obligatorio sigue provocando rechazo fail-closed.

La ocupación `memory.swap.current` **no mide swap I/O**. `pgmajfault` no distingue
swap de fallos sobre ficheros. Los deltas de cgroup solo se calculan si la identidad
del grupo coincide; no se atribuyen al worker deltas exclusivamente globales.
La contabilidad de un cgroup incluye sus descendientes, no solo el PID init.

### Persistencia y parada

El monitor conserva la muestra antes de evaluar el gate. Tras un fallo, se detiene
primero el contenedor sin consultas adicionales previas; se utiliza como referencia
la última muestra ya obtenida. Después se lee el host y se escribe
`postflight.json` (`dq-pilot34-postflight-v1`) **aunque la comparación con baseline
falle o el contenedor no termine**. Este artefacto complementario también queda
incluido en `runtime-telemetry.json` y `release.json` del intento nuevo.

El informe separa `container_termination_verified`, `cuda_release_observed`,
errores de gate/lectura y `verified`. Una detención confirmada no convierte una
operación fallida en éxito. Si falla el almacenamiento, la operación falla; no
se garantiza persistencia ante un disco que rechaza escrituras.

La excepción del deadline no se absorbe como error ordinario de lectura. Continúan
`docker stop --time 2`, kill si sigue activo y comprobación `Running=false`,
`Restarting=false`, `Pid=0`. El deadline de 360 s incluye la nueva muestra
inmediatamente anterior a start; los mismos gates se evalúan allí antes de iniciar.
El tiempo de parada/postflight sigue siendo adicional, como en DQ-PILOT.32.

### Protecciones sin cambios

Comparación AST: las condiciones anteriores de `gate()` siguen idénticas;
solo se antecede la comprobación explícita de errores de telemetría. Recursos y
límites coinciden exactamente con el plan original:

| Control | Valor / comportamiento conservado |
| --- | --- |
| Memoria disponible | ≥40 GiB |
| Variación preflight | ≤1 GiB |
| PSI `avg10`, máximo some/full | <0,10 |
| RSS observado del worker | ≤32 GiB |
| Pico CUDA asignado Torch | ≤32 GiB, comprobación posterior existente |
| Swap-in/out, reclaim directo y OOM globales | Cualquier divergencia frente al baseline aborta |
| CUDA ajena y modelos Ollama residentes | Rechazo |
| Inferencia | Una carga/una inferencia, 360 s, cero retry/fallback/red/descargas |

No se añadió un umbral de swap libre ni un gate nuevo sobre ocupación del cgroup.
Tampoco se retiró ninguna protección. Los límites RSS/CUDA siguen siendo controles
observados/posteriores, no un límite duro garantizado de memoria unificada.
El worker y su contrato/parámetros de generación permanecen sin cambios.

El módulo nuevo se incorpora al binding de hashes de código. Por tanto, el plan
viejo **no corresponde al código nuevo** y no puede reutilizarse. Se conserva una
copia del launcher anterior para comparar, sin alterar el paquete ni el intento
originales. No se generó otro request, plan o autorización.

## Diagnóstico del swap

Lecturas pasivas de `/proc/swaps`, `/proc/meminfo`, sysctls, sysfs, fstab y cgroups:

| Configuración | Resultado observado |
| --- | --- |
| Swap activo | Solo `/swap.img`, tipo `file`, prioridad −2 |
| Tamaño de archivo | 17.179.869.184 bytes: 16 GiB; modo 0600 |
| Capacidad utilizable | 16.777.212 KiB |
| Usado / libre en comprobación final de 10 s | 16.774.460 / 2.752 KiB: aproximadamente 99,984 % usado y 2,69 MiB libres |
| Dispositivo subyacente | `/dev/nvme0n1p2`, raíz ext4; no se leyó el contenido del swap |
| Persistencia de configuración | Entrada `/swap.img none swap sw 0 0` en fstab |
| `vm.swappiness` | 60 |
| zram / zswap | Sin dispositivos zram observados; zswap `enabled=N` |

La contabilidad jerárquica localiza la ocupación:

| Grupo no solapado | Swap contabilizado | Proporción aproximada del swap usado |
| --- | ---: | ---: |
| `user.slice` | 13,22 GiB | 82,64 % |
| `system.slice` | 2,78 GiB | 17,36 % |

No se suman padres y descendientes. Las lecturas son secuenciales y no justifican
igualdad contable exacta con una muestra global tomada en otro instante.

En `user.slice`, numerosas sesiones contienen procesos `opencode` con entre
cientos de MiB y más de 1 GiB en `VmSwap`; varios tienen PPID 1 y RSS de pocos
MiB. PPID 1 no demuestra que puedan terminarse sin perder trabajo. La lectura
encontró páginas intercambiadas en 260 procesos. Ejemplos relevantes:

- `session-7754.scope`: aproximadamente 1,64 GiB de swap, con dos procesos
  `opencode` identificados; alrededor de 21 MiB de `memory.current`.
- Cgroup Docker de `timeseries-backend`: aproximadamente 1,52 GiB de swap;
  proceso `pt_main_thread` con `VmSwap=1.589.588 KiB`.
- Cgroup Docker de `anythingllm`: aproximadamente 1,11 GiB de swap.

Son sesiones/servicios ajenos al intento Qwen; se identificaron por sus grupos y
`docker ps`, **sin terminarlos, reiniciarlos o cambiar sus límites**. `VmSwap`
es una ocupación actual parcial por proceso, no atribución histórica de lecturas.

### Qué explica la ocupación y qué sigue desconocido

**Confirmado:** las páginas están contabilizadas principalmente en procesos
persistentes de sesiones de usuario y algunos servicios antiguos. Los counters
globales acumulados y PSI total muestran actividad histórica de swap/reclaim,
pero no fechan qué carga la produjo. El host lleva aproximadamente 86 días
arrancado. Los eventos OOM observados en `user.slice` y `system.slice` son cero.

**Explicación compatible, no causalidad demostrada:** tras episodios previos de
presión, Linux puede mantener páginas anónimas poco accedidas en swap mientras
esos procesos continúan vivos, aun habiendo recuperado memoria disponible. La
configuración swappiness 60 permite esa política relativa; no prueba por sí sola
cuándo o por qué se intercambió cada página.

**No demostrado:** que Qwen E0 agotara swap (ese intento no cargó el modelo), que
un servicio concreto causara toda la presión o que el incremento aislado de
DQ-PILOT.32 correspondiera a alguno de estos procesos.

## Comprobación pasiva con la implementación nueva

11 muestras/10,00015 s, `16:36:20.035397`–`16:36:30.035533` UTC:

- `MemAvailable`: 92,285–92,336 GiB.
- Todos los deltas originales de swap/reclaim/OOM: 0.
- PSI some/full: avg10/60/300 0 y delta total 0.
- Cada consulta de CUDA compute vacía; Ollama sin modelos residentes.
- Las 11 muestras pasan `gate()` con los límites actuales. No constituyen
  autorización ni preflight vinculante para una operación futura.
- Duración máxima observada del muestreo global: 41,12 ms.
- El lector de cgroup también se comprobó en el propio proceso CPU del observador,
  etiquetado `cpu_observer_cgroup`, no como worker Qwen ni evidencia GPU.

La estabilidad actual coincide con el diagnóstico previo de 60 s, sin repetir
esa auditoría completa. Swap ocupado no equivale a presión activa.

## Pruebas CPU y evidencias

```bash
PYTHONDONTWRITEBYTECODE=1 TMPDIR=/tmp/opencode \
  python -m unittest discover -s tests -p 'test_dq_pilot3[24]*.py' -v
```

**40/40 OK**, sin importar Torch/Transformers ni iniciar Docker/modelos:
timestamps, deltas/reset, fallos/malformed de lecturas, swap global y ocupación
cgroup separados, PSI, OOM global/cgroup, ausencia de presión, postflight aun
fallando gate/stop, timeout sin absorción, stop antes de muestrear, kill/release,
reserva anti-retry, hashes y no continuación hacia CT2L. Los resultados de worker
en pruebas son fixtures CPU aislados y no se usan en modo real.

Artefactos privados en
`/tmp/opencode/dq-pilot34-instrumentation-20261120T163131Z/`:
`swap-diagnosis.json`, `live-samples.jsonl`, `live-summary.json`,
`live-cgroup-reader-selftest.json`, `cpu-tests.txt`, `launcher.before.py`,
`launcher.diff`, `implementation-verification.json`, snapshots de sesión,
identidades Docker e índices de hashes. Las mediciones reales son del host en
reposo; no existen nuevas latencias o picos de inferencia.

## Recomendación concreta para Qwen E0

1. **No vaciar/ampliar swap ni cambiar swappiness o gates como requisito añadido.**
   No hay presión activa observada y queda un margen grande de memoria disponible
   respecto a los 40 GiB mínimos y al presupuesto observado de 32 GiB del worker.
2. Preparar, en una tarea autorizada posterior, una recuperación con identidad
   de intento nueva pero **la misma sesión/descripcion**, conservando íntegros
   el `FAILED`, su reserva y su paquete. El launcher actual sigue rechazando
   repetir aquella reserva: esta tarea no implementa un bypass ni un retry.
3. Regenerar después el paquete vinculado al código instrumentado y solicitar
   autorización específica de una carga/inferencia, 360 s y límites actuales.
4. Ejecutar solo si el preflight vivo correspondiente pasa; abortar ante cualquier
   divergencia sin retries y sin continuar a CT2L/DQ-Pilot.

**Riesgo GB10 restante:** CPU y GPU comparten memoria; `MemAvailable` incluye
memoria reclamable y no garantiza una reserva para CUDA. Una caída súbita, memoria
no intercambiable o competencia ajena podría causar reclaim, fallo de asignación
u OOM con solo 2,69 MiB de margen en swap. El muestreo de seguridad no es una
garantía matemática contra transitorios. Además, el gate de una página sigue
pudiendo abortar por actividad ajena: la mejora explica el fallo, no lo tolera.

No se considera necesario un cambio operativo del swap con estos datos.
Cerrar trabajo OpenCode obsoleto solo podría plantearse por sus propietarios,
identificando sesiones concretas y guardando trabajo; no es una acción autorizada
aquí ni una condición nueva del gate. No se propone terminar contenedores ajenos,
`swapoff`, limpieza de cachés o reinicios; tampoco se promete reversión de un cierre
de proceso que perdería estado.

## Estado preservado

Sesión `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97`:
`waiting_authorization`, `current_stage=QWEN_E0`, sin cambio byte por byte.
Descripción/hash originales intactos. El intento previo sigue `FAILED`; su
contenedor permanece detenido y la autorización vieja no es reutilizable.
No se abrieron H33/H38–H61 ni GT. No hubo nuevas autorizaciones, inferencias,
descargas, cambios de otros servicios, commits, push o PR.
