# DQ-PILOT.19: preparación de inferencia residente

## Resultado

```text
RESIDENT_RUNTIME_PREPARED
CONTINUOUS_MEMORY_MONITOR_READY
CUDA_RESIDUAL_POLICY_DEFINED
TWO_REQUEST_CPU_SIMULATION_PASS
GPU_PHASE_B_NOT_EXECUTED
H33_NOT_EXECUTED
```

Se preparó y validó con mocks CPU una sesión DQ-Pilot residente de una carga y
dos generaciones serializadas. No se cargaron modelos, usó GPU, descargó nada o
ejecutó una Fase B real.

## Runtime residente

`DQPilotRuntime` incorpora ahora políticas configurables:

- `maximum_requests_per_session`;
- `maximum_model_loads_per_session`;
- binding del primer `session_id`;
- rechazo de otra sesión, duplicados, concurrencia y tercer request;
- una sola carga para Fase B;
- prohibición de reload tras idle/pressure unload;
- estados emitidos a un monitor externo;
- residual post-unload distinto de cero → `FAILED` y `EXIT_REQUIRED`.

El límite de dos requests pertenece exclusivamente a Fase B. El controlador
iterativo conserva su máximo independiente de tres preguntas.

Estados observables:

```text
PRELOAD
MODEL_LOADING
MODEL_READY
PROCESSING
GENERATING
IDLE
PROCESSING
GENERATING
IDLE
RELEASING
POSTFLIGHT
```

El runtime permanece `READY`/`IDLE` entre las dos llamadas. No admite requests en
`FAILED`, `RELEASING` o después de cerrar.

## Monitor continuo

Implementación:

`research/dq_pilot_resident_monitor_v1.py`.

El monitor usa únicamente biblioteca estándar y `/proc`; no importa Torch,
Transformers, Pillow o CUDA. Registra periódicamente:

- timestamps monotónicos y wall-clock;
- etapa activa;
- PID objetivo, RSS y VmSwap;
- MemAvailable y swap usada;
- PSI memory;
- `pswpin`, `pswpout`, `pgmajfault`, reclaim directo y OOM;
- snapshots CUDA opcionales publicados por el backend ya cargado.

Los valores CUDA nunca se suman a RSS/MemAvailable. Son métricas del allocator,
no memoria física independiente en GB10.

Política fail-closed:

- métrica obligatoria ausente;
- PSI `>= 0,10`;
- MemAvailable `< 40 GiB`;
- swap I/O;
- reclaim directo;
- OOM;
- RSS por encima de 32 GiB;
- transición de estado inválida;
- monitor fallido.

Artefactos append-only:

```text
monitor/policy.json
monitor/stage-events.jsonl
monitor/resource-samples.jsonl
monitor/cuda-snapshots.jsonl
monitor/monitor-events.jsonl
monitor/summary.json
```

Cada cambio de etapa fuerza una muestra además del intervalo periódico
configurable.

## Política de residual CUDA

Config:

`config/dq_pilot19_resident_policy.json`.

Se distinguen:

1. **Memoria residente:** parámetros/buffers mientras el modelo está READY/IDLE.
2. **Cache allocator residente:** diagnóstico esperado mientras el modelo vive.
3. **Crecimiento entre llamadas:** diferencia de snapshots IDLE/activos.
4. **Residual tras unload:** allocated/reserved medidos después de liberar.

Política conservadora inicial:

```text
post-unload allocated == 0 requerido para reutilizar el mismo proceso
post-unload allocated > 0 -> EXIT_REQUIRED_AND_RUNTIME_FAILED
```

El residual DQ-PILOT.18 de 9.568.256 B allocated y 39.845.888 B reserved no se
declara fuga. Su propietario no está identificado. En Fase B el modelo se conserva
entre llamadas y se libera una sola vez al final; si queda residual, se exige exit
del proceso y postflight, nunca reload en el mismo proceso.

Una única sesión no permite afirmar memory leak. El monitor usa clasificaciones
como `BOUNDED_ACTIVE_GROWTH`, `RESIDUAL_STABLE` o `RESIDUAL_PROCESS`.

## Persistencia y reanudación

Implementación:

`research/dq_pilot_resident_session_v1.py`.

El journal durable conserva:

- session ID;
- generación del estado;
- request activo;
- reservas de autorización;
- commits y hashes por request;
- contadores de cargas/generate;
- release y resumen monitor.

Reglas:

- una proyección committed se reutiliza sin generar;
- estado activo/uncertain bloquea resume;
- después de restart no se reconstruye el modelo residente;
- un segundo request pendiente tras restart/unload requiere una lease nueva;
- no se repite automáticamente una inferencia incierta.

## Requests técnicos

Package final:

`/tmp/opencode/dq-pilot19-resident-phase-b-v2/`.

Se prepararon `TECH-R1` y `TECH-R2`:

- identidades, panels y rankings disjuntos;
- cuatro bytes opacos distintos por panel;
- cero GT;
- cero respuesta humana real o sintética;
- autorizaciones pending independientes;
- `scientific_evidence=false`.

Estos bytes no son fotografías válidas para el VLM y **no son autorizables para
GPU**. Sirven solo para probar contratos y lifecycle CPU. Una futura Fase B real
necesita dos paneles Mapillary válidos, congelados y autorizados por separado.

Hashes:

| Artefacto | SHA-256 |
|---|---|
| Package manifest | `053d148b12a5e97edec093bab6335fd3c563252fb86fef499a898d44d1d04cff` |
| Plan | `bad70519487f741db1c2e886956314835e71a496c1a2cc5f82051083cac177d0` |
| Lease pending | `fa3557679b2e82dfb11d25266fd6540d5a3f6f29e1b075bac75667cd68f7092e` |
| Request 1 | `cb99af1ae168057614945a7b29fa38400a76bb7d5c6ce4af30a0b9a12e78bfd0` |
| Auth 1 pending | `e66caa2c4d7366d3425469b099915f41251dcec795fe097c2d9bcd23c9224a27` |
| Request 2 | `981b879fa4837f9aa0c37adb1ea0c6b8fd163939f8f7b99fbb947ca677a26a49` |
| Auth 2 pending | `cd21a9817790b0445f503fc21734fd5d2516cf5868ee56065b17b1154b2162af` |

```text
lease approved=false
lease gpu_authorized=false
request auths approved=0/2
authorization_consumed=false
```

## Simulación CPU

Simulación final:

`/tmp/opencode/dq-pilot19-resident-phase-b-cpu-v4/`.

```text
TWO_REQUEST_CPU_SIMULATION_PASS
model_loads=1
generate_calls=2
releases=1
gpu_used=false
real_model_inference=false
scientific_evidence=false
synthetic_human_answers=false
```

Report SHA:

`77ed14b3b61a2d3b4a2816674890e68540c99ed100278e3b9d50ac3b2a233ed4`.

Monitor:

```text
MONITOR_PASS
12 muestras
6 snapshots CUDA simulados
8 clases de etapa cubiertas
RELEASED_TO_BASELINE
torch_imported_by_monitor=false
```

Monitor summary SHA:

`eef165471a4efdf1859b6ce3314594cc32c5a6638111bbeda13976d46178eb5c`.

La simulación inicial v1 falló antes de backend por un estado de autorización de
fixture incompatible. Se conserva con `uncertain=true` y no se reanudó. Las
simulaciones v2/v3 quedan como iteraciones históricas; v4 es la vigente.

## Pruebas CPU

Se cubre:

- una carga y dos generaciones;
- orden serial y `RUNTIME_BUSY`;
- session binding;
- duplicados y tercer request;
- autorizaciones separadas;
- privacidad de think;
- ocho etapas y monitor fail-closed;
- presión y métricas ausentes;
- unload sin reload;
- residual que envenena runtime;
- commits, journal y reanudación sin repetir;
- postflight y clasificación de crecimiento;
- package/hashes/lease pending.

Resultado relevante:

```text
102 passed
py_compile: PASS
JSON/schema: PASS
git diff --check: PASS
HASH_CHAIN_PASS
GPU/modelos/inferencias: 0
```

## Presupuesto Fase B

```text
model_loads=1
generate_calls_max=2
concurrent_generations=1
fallbacks=0
idle_timeout_seconds=300
```

Las dos generaciones requieren autorizaciones single-use independientes y una
lease residente. Ninguna está aprobada.

## Validación CLI

```bash
CUDA_VISIBLE_DEVICES='' python \
  scripts/validate_dq_pilot19_resident_phase_b.py \
  --package-root /tmp/opencode/dq-pilot19-resident-phase-b-v2 \
  --policy config/dq_pilot19_resident_policy.json \
  --validate-only
```

Resultado:

```text
DQ_PILOT19_RESIDENT_VALIDATE_ONLY_PASS
model_loads=0
generate_calls=0
gpu_used=false
lease_approved=false
request_authorizations_approved=0
```

No existe un comando GPU habilitado en DQ-PILOT.19. Debe implementarse y auditarse
un supervisor residente real, preparar dos paneles Mapillary válidos y solicitar
una autorización nueva antes de ejecutar Fase B.

## Riesgos residuales

- monitor real aún no integrado en un worker GPU residente;
- snapshots CUDA reales entre llamadas no ejercitados;
- thresholds RSS/growth necesitan predeclaración antes de GPU;
- residual tras unload puede exigir salida del proceso;
- restart no permite continuar una sesión residente sin nueva carga/lease;
- requests actuales son fixtures opacos, no inputs VLM;
- traducción EN→ES y trayectoria iterativa real siguen bloqueadas;
- H33 y Fase C permanecen fuera de alcance.
