# DQ-PILOT.16: resultado de la validación GPU Fase A

## Estado

```text
GPU_PHASE_A_FAIL_BEFORE_MODEL_LOAD
ONE_AUTHORIZED_WORKER_LAUNCH_CONSUMED
MODEL_LOADS_COMPLETED_ZERO
GENERATE_CALLS_ZERO
CUDA_RESOURCES_RELEASED
PRIVATE_OUTPUT_NOT_CREATED
H33_NOT_EXECUTED
PHASE_B_BLOCKED
```

La única ejecución autorizada se lanzó una vez y falló durante la entrada a la
fase de carga, antes de `from_pretrained`, processor o `model.generate()`. No se
repitió ni se modificó el runtime para intentar recuperar la ejecución.

## Preflight inmediato

Antes del lanzamiento se verificaron otra vez:

- cadena DQ-PILOT.15 sin divergencias;
- H27 round 0 y output ausente;
- autorización previa no consumida;
- cuatro hashes completos del checkpoint;
- ARM64 y NVIDIA GB10;
- Torch estático 2.11.0+cu130 y CUDA build 13.0;
- stable-swap-v2, cero presión/reclaim/OOM;
- cero procesos CUDA y cero modelos Ollama.

Preflight:

`/tmp/opencode/dq-pilot15-h27-phase-a-v1/preflight-dq-pilot16.json`

SHA-256:

`43342f7858807daf1fb4797a82dddeca21b6a9f03e4d1fdd59ccd8eed1d43838`.

La autorización aprobada one-shot quedó en:

`/tmp/opencode/dq-pilot15-h27-phase-a-v1/authorization.approved.json`

SHA-256:

`aa9cb2d7cf1c97cdd9c9cc567d44f2882a2b4f33e9b125b9c0005af4e9a84e15`.

## Ejecución

Supervisor:

```text
worker_launches=1
duration=12,370474 s
returncode=2
timeout=false
SIGKILL=false
automatic_retries=0
post_exit_compute_processes=[]
```

Resultado del worker:

```text
code=BACKEND_LOAD_FAILED
stage=load
message=KeyError
model_load_attempts=1
model_loads_completed=0
generate_calls=0
inferences=0
```

## Causa raíz

`TransformersGB10Backend.load()` intentó leer:

```python
runtime_manifest["versions"]
```

pero el config DQ-PILOT.14 autorizado expone las versiones bajo:

```python
runtime_manifest["software"]
```

El `KeyError` ocurrió antes de cargar processor, config o shards mediante
`from_pretrained`. Es un fallo de contrato entre implementación y configuración,
no un OOM, incompatibilidad BF16/SDPA o fallo observado del checkpoint.

La configuración y los bytes autorizados no se corrigieron durante la ejecución.
Una recuperación requerirá código/test/preflight y autorización nuevos.

## Telemetría disponible

No existen tiempos de carga, processor, TTFT, generación, tokens, tokens/s o picos
de generación porque esas fases no se alcanzaron. No se inventan valores.

Datos observados:

| Métrica | Valor |
|---|---:|
| Duración supervisor | 12,370474 s |
| Release in-process | 94,033538 ms |
| CUDA allocated tras release | 0 B |
| CUDA reserved tras release | 0 B |
| MemAvailable post-exit inicial | 97.479.421.952 B |
| Swap usada | 17.179.631.616 B |
| Procesos CUDA post-exit | 0 |

Postflight estable, cinco muestras:

```text
MemAvailable mínimo: 97.417.871.360 B
Dispersión: 31.748.096 B
PSI avg10: 0,0
swap-in/out: 0/0
reclaim directo: 0/0
OOM: 0
procesos CUDA: 0
Ollama: 0 modelos
```

Postflight SHA-256:

`4bb68e19723724dd55949551173ba7ba5650837d86e7a45395759faef5002683`.

En GB10 no se suman CUDA allocated y RAM host como memorias independientes.

## Privacidad

No se generó raw, pregunta o `<think>`. No existen `private/`,
`public-result.json` ni `telemetry.json` de generación. Por tanto no hubo
exposición de razonamiento interno.

Los artefactos de fallo y autorización son `0600`. El package permanece `0700`.

## Comparación con DQ-PILOT.11

| Dimensión | DQ-PILOT.11 | DQ-PILOT.16 |
|---|---|---|
| Request/panel | H27 congelado | Proyección literal H27 ligada al mismo panel |
| Processor | 3967 tokens | No alcanzado |
| Grids | 3×`[1,54,74]` + `[1,36,74]` | No alcanzado |
| Generate | 1 | 0 |
| Tokens salida | 465 | 0 |
| Pregunta | “What specific feature can be seen…” | Ninguna |
| Raw SHA | `1005a22b...6bed` | No existe |
| Carga | 90.244,87 ms | No completada |
| Generación | 42.522,65 ms | No alcanzada |
| Pico CUDA | 17.489.911.296 B | No medido; release 0/0 |

No hay diferencia de salida de modelo que analizar porque DQ-PILOT.16 no llegó a
inferir. Tampoco demuestra una regresión del checkpoint o de Transformers.

## Autorización consumida

`authorization.consumed.json`:

`a9d860348790db32b7fa15c78531c9ec7eafba17191e05cf86daf1e9776a8098`.

```text
authorization_consumed=true
result=FAIL_BEFORE_MODEL_LOAD
additional_execution_authorized=false
phase_b_authorized=false
reusable=false
```

Manifest final:

`/tmp/opencode/dq-pilot15-h27-phase-a-run-v1/final-manifest.json`

SHA-256:

`a63937352eff2e92b66539d6b00610284e7495e3a56366e889049a71d242e744`.

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| `failure.json` | `3b3e0a7354166a7c141ae2c1781710076f5acdd91bad85f9fb45c8db88a78df1` |
| `release.json` | `31308f5d6cec05a7920a985a26ae13eb10120ea5905c0e30f33eb49e33c37eff` |
| `final-manifest.json` | `a63937352eff2e92b66539d6b00610284e7495e3a56366e889049a71d242e744` |
| `postflight.json` | `4bb68e19723724dd55949551173ba7ba5650837d86e7a45395759faef5002683` |

## Verificación

```text
63 passed
py_compile: PASS
postflight: POST_EXIT_HOST_STABLE
procesos CUDA posteriores: 0
retries: 0
segunda ejecución: 0
H33/H38-H61/CT2L E1: 0
```

## Recomendación

Fase B permanece bloqueada. El siguiente trabajo posible es una fase de
recuperación separada que:

1. corrija el acceso `versions`/`software` mediante una interfaz versionada;
2. añada un test CPU que cargue ambos contratos de configuración sin Torch;
3. regenere hashes de runtime, worker y supervisor;
4. ejecute un preflight nuevo;
5. solicite una autorización one-shot nueva.

No se debe reabrir la autorización DQ-PILOT.16 ni avanzar a modo residente.
