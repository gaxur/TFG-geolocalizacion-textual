# DQ-PILOT.20: preparación de Fase B residente con Mapillary real

## Resultado

```text
REAL_MAPILLARY_PANELS_READY
RESIDENT_GPU_SUPERVISOR_PREPARED
CONTINUOUS_MONITOR_INTEGRATED
TWO_REQUEST_VALIDATE_ONLY_PASS
PHASE_B_AUTHORIZATION_PENDING
GPU_NOT_USED
H33_NOT_EXECUTED
```

Se preparó una Fase B residente con H27 y H28, una carga máxima y dos generaciones
serializadas. No se ejecutaron modelos, GPU o inferencias. Lease y autorizaciones
permanecen pending.

## Supervisor y worker residentes

Implementaciones:

- `scripts/run_dq_pilot20_resident_supervisor.py`;
- `scripts/run_dq_pilot20_resident_worker.py`;
- `research/dq_pilot_resident_ipc_v1.py`.

Arquitectura:

```text
supervisor CPU + monitor /proc
        |
        +-- un único worker GPU/process group
                +-- una carga
                +-- request 1
                +-- IDLE
                +-- request 2
                +-- release
```

El supervisor:

- valida lease y dos autorizaciones;
- reserva lease/autorizaciones con `O_EXCL`;
- lanza un solo process group;
- registra PID real en el monitor;
- recibe etapas/snapshots por pipe JSONL;
- impone timeout total, carga, generación e idle;
- aplica TERM → espera 10 s → KILL;
- cero retries;
- crea POSTFLIGHT solo tras exit del worker.

El worker:

- carga una vez `TransformersGB10Backend`;
- atiende slots 1 y 2 secuencialmente;
- valida auth single-use y lease por slot;
- publica etapas y snapshots CUDA;
- rechaza tercer request por contrato/lifecycle;
- libera una vez y termina.

## Monitor real integrado

Se integra `research/dq_pilot_resident_monitor_v1.py` desde el supervisor externo.
El monitor no importa Torch y registra:

- RSS/VmSwap del PID worker;
- MemAvailable, PSI y swap;
- swap-in/out, reclaim y OOM;
- estado del worker;
- etapas PRELOAD→POSTFLIGHT;
- snapshots CUDA publicados por el backend.

Un fallo de monitor, protocolo, métrica o timeout termina el process group y
produce `FAILED_NO_RETRY`.

Pruebas subprocess CPU cubren:

- happy path con un worker y dos calls;
- timeout de carga;
- fallo durante primera generación;
- reserva duplicada;
- cero segundo worker/retry.

## Panel 1: H27

Reutiliza el panel validado DQ-PILOT.11/18:

| Artefacto | SHA-256 |
|---|---|
| Request | `853139a2f86282c603586a15cafc1aff487963244baefba3e4b92477de3b45d0` |
| Panel | `db118bd4f3977aa1f67b9aa1eb6a965e06a5bda7234206159375a0d664d4df60` |
| Ranking | `ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f` |
| Lineage | `876f287f4ba0d1aa3b3d475baaf9c0701cfe81abab991ad6a04c722e2df2c34b` |

Panel status: `D112_ACCEPTED_4_OF_4`.

Processor:

```text
input_tokens=3967
pixel_values=[14652,1176]
grids=3×[1,54,74]+[1,36,74]
```

## Panel 2: H28

Segundo panel real seleccionado desde el freeze V7:

- ranking CT2L exhaustivo 253;
- cuatro candidatos distintos, ranks 1/2/3/11;
- cuatro imágenes Mapillary reales, SHA y secuencias distintas;
- bytes locales ya disponibles;
- selección sin GT/referencias/métricas/píxeles/VLM;
- cero respuestas humanas o sintéticas.

H28 fue usado previamente en V7/V8/V9a y no es independiente.

### Matiz D112

H28 **no** tiene aceptación D112 estricta 4/4; D112 seleccionó 2/4. El panel aquí
usado es el freeze V7 posterior con cuatro proxies elegibles. Su estado se fija
como:

```text
V7_FROZEN_PROXY_4_OF_4_NOT_D112_ACCEPTED_4_OF_4
```

No se reinterpreta como D112 4/4.

Imágenes:

| Ref | Rank | SHA-256 |
|---|---:|---|
| I1 | 1 | `ae30b0a320d462466f4526e1f37f1738a641565062f047d1003118096a58e476` |
| I2 | 2 | `6098ed74b60f1687054dc611b53c12daceb2feed5b5a3b45645e4cfd54d0f40c` |
| I3 | 3 | `876ad160eff75f5d1d44218296b418c4a7fc6e73502023657d2397b3691326b1` |
| I4 | 11 | `8f68c78817a4074ce52ed006a3fedaf662812c17095d12c6fd7a8c577821eae7` |

Artefactos:

| Artefacto | SHA-256 |
|---|---|
| Request | `5602d2b7ee4429f210b5838e66f9b421a0854f98fcbcdd5e49bcf2e73a9008d5` |
| Panel | `dd3a3f162c7bb7516b258e87f7a99d416b7b5ec9aeae37ce922e121a965f23a7` |
| Ranking | `28f897e8c1dd088308ff4f6076bf4eca2bd3d154fcb84c810c58dfac5d8ff771` |
| Processor preflight | `c19671ec7fa55241458ea8257544e8bde0b3e7e9c0dd06dbc05a933697266807` |

Processor CPU local-only, sin modelo/generate/GPU:

```text
input_tokens=3972
pixel_values=[14652,1176]
grids=3×[1,54,74]+[1,36,74]
processor=71,715 ms
```

## Package y autorizaciones

Package vigente:

`/tmp/opencode/dq-pilot20-real-phase-b-v4/`.

Output futuro, ausente:

`/tmp/opencode/dq-pilot20-real-phase-b-run-v4`.

| Artefacto | SHA-256 |
|---|---|
| Package manifest v2 | `cbd5d5e24e9e3adc5ebb572c0cbf5435edfcf77979212e8b966c77829b58a6ed` |
| Plan | `e46a4cf3e7ebf741d29c2ac6e979c3c5b3d7edc6fac35dff91d68e14550c901e` |
| Lease pending | `40d5cb7fcad39293ba67b7d744866b006fe0476140ec48033a999aa3a8235d46` |
| Auth H27 pending | `a57f59750253ac4ab5d8fb3dd2dd8002fae2ec0a30e84907570f811f70ea6909` |
| Auth H28 pending | `12ba3fce1ae0cb4198db9e12bdbc2dc7c336ecdeace4789dc14e68a393310833` |

```text
approved=false
gpu_authorized=false
authorization_consumed=false
model_loads_max=1
generate_calls_max=2
concurrent_generations=1
automatic_retries=0
fallbacks=0
```

`lease.pending-v2.json` se conserva como intento redundante de ligar los hashes
finales de autorización. La identidad ejecutable vigente es `lease.pending.json`:
liga la proyección de cada autorización con `lease_sha256=null`; cada autorización
final liga el SHA de esa lease. `package-manifest-v2.json` documenta ambos.

No existen lease/auths approved, reservas o output GPU.

## Validate-only

```bash
CUDA_VISIBLE_DEVICES='' python \
  scripts/run_dq_pilot20_resident_supervisor.py \
  --session-root /tmp/opencode/dq-pilot20-real-phase-b-v4 \
  --policy config/dq_pilot19_resident_policy.json \
  --runtime /tmp/opencode/dq-pilot20-real-phase-b-v4/runtime.json \
  --checkpoint-root /home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce \
  --outcome-schema schemas/dq_pilot_host_outcome_v1.schema.json \
  --output-root /tmp/opencode/dq-pilot20-real-phase-b-run-v4 \
  --validate-only
```

Resultado:

```text
DQ_PILOT20_TWO_REQUEST_VALIDATE_ONLY_PASS
request_count=2
model_loads=0
generate_calls=0
gpu_used=false
lease_approved=false
request_authorizations_approved=0
```

## Comando GPU futuro

No es ejecutable con los documentos pending. Tras una autorización expresa nueva
deben crearse `lease.approved.json` y dos `authorization.approved.json`, manteniendo
todos los hashes y límites:

```bash
/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python \
  scripts/run_dq_pilot20_resident_supervisor.py \
  --session-root /tmp/opencode/dq-pilot20-real-phase-b-v4 \
  --policy config/dq_pilot19_resident_policy.json \
  --runtime /tmp/opencode/dq-pilot20-real-phase-b-v4/runtime.json \
  --checkpoint-root /home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce \
  --outcome-schema schemas/dq_pilot_host_outcome_v1.schema.json \
  --output-root /tmp/opencode/dq-pilot20-real-phase-b-run-v4 \
  --load-timeout 180 \
  --generation-timeout 120 \
  --idle-timeout 300 \
  --total-timeout 600
```

No se ha ejecutado.

## Tests CPU

Se verificó con worker subprocess fake:

- un proceso/una carga/dos generaciones;
- monitor externo y PID real;
- autorizaciones independientes;
- concurrencia/duplicados/tercer request;
- timeout de carga y generación;
- fallo de generación sin segundo worker;
- monitor fail-closed;
- residual y release;
- postflight tras exit;
- reserva duplicada;
- privacidad y hashes.

Resultado final:

```text
101 passed
py_compile: PASS
JSON/schema: PASS
git diff --check: PASS
HASH_CHAIN_PASS
GPU/modelos/inferencias: 0
```

## Riesgos residuales

- supervisor/worker residentes aún no ejecutados con modelo real;
- monitor IPC probado con subprocess fake, no con carga GB10;
- consumo/finalización de auths GPU requiere una fase autorizada;
- H28 no cumple D112 estricto 4/4;
- ambos casos son development reutilizado;
- residual CUDA tras release puede exigir exit/KILL y fallo de sesión;
- no se monitorizó todavía una sesión real de dos generaciones;
- Fase B no aporta evaluación científica independiente.
