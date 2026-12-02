# DQ-PILOT.18: validación GPU one-shot del worker corregido

## Estado

```text
GPU_PHASE_A_COMPLETED
GENERIC_WORKER_VALIDATED_ON_GB10
EXACTLY_ONE_MODEL_LOAD
EXACTLY_ONE_GENERATION
PRIVATE_REASONING_PROTECTED
CUDA_RESOURCES_RELEASED_AFTER_PROCESS_EXIT
PHASE_B_NOT_EXECUTED
H33_NOT_EXECUTED
```

El worker DQ-Pilot v17 completó una carga y una generación real H27 en NVIDIA
GB10. No hubo retries, fallback, segunda generación o continuación de diálogo.

## Autorización y ejecución

| Elemento | Valor |
|---|---|
| Autorización aprobada | `893c375bb0d1a8f055d60e8b1f1ad3930cbaed18edba56d04f575f53248e1499` |
| Reserva atómica | `c98510705c9cc15cca918dab88a376cdb26deebf8bea8734ce5d9aee9e5ac16e` |
| Launch envelope | `81f499dead858b59c6eee703a817827416069c6c5397ca4ac8f9eb6643cfa655` |
| Autorización consumida | `808444566ea13eaef540048053fc4f62138f0cdca1ae9bd8a80cf7b31de6d0a9` |
| Lanzamientos | 1 |
| Cargas completadas | 1 |
| Generate calls | 1 |
| Inferencias | 1 |
| Retries/fallbacks | 0/0 |
| Duración supervisor | 146,008316 s |
| Timeout/SIGKILL | no/no |

La autorización está consumida, `reusable=false`, y no autoriza ejecución
adicional o Fase B.

## Resultado público

Pregunta literal:

> What specific feature can be seen on the building to the left of the witness?

Raw SHA-256:

`1005a22bc2478a56e9a99b6cc592d3dea4a2dbdfb75500785ef7291845b36bed`.

Proyección pública:

`7d88b1163f1d841b8d8bf276d4963960605b183a7ce2dabbebe1ed3d85c3bd43`.

## Telemetría

| Métrica | Valor |
|---|---:|
| Carga | 93.815,035 ms |
| Preparación de imágenes/processor | 69,452 ms |
| TTFT host | 2.644,947 ms |
| Generación | 42.461,509 ms |
| Tokens generados | 465 |
| Tokens/s | 10,9511 |
| Input tokens | 3.967 |
| CUDA allocated tras carga | 16.584.355.840 B |
| CUDA reserved tras carga | 16.588.472.320 B |
| Pico CUDA allocated | 17.489.911.296 B |
| Pico CUDA reserved | 18.211.667.968 B |

GB10 usa memoria unificada. CUDA allocated no se suma a RAM host como memoria
física independiente.

Guard pre-call:

```text
MemAvailable mínimo: 97.311.473.664 B
Dispersión: 55.062.528 B
PSI avg10: 0,0
Swap usada: 17.179.631.616 B
swap-in/out: 0/0
reclaim directo: 0/0
OOM: 0
CUDA ajena: 0 procesos
Ollama: 0 modelos
```

El worker v17 no monitorizó continuamente RSS/MemAvailable durante carga y
generación. No se inventan picos host. Es una limitación de telemetría pendiente.

## Privacidad

El raw y `<think>` están exclusivamente en:

`private/native-output.json`.

Permisos:

```text
private/: 0700
private/native-output.json: 0600
```

La proyección pública no contiene `raw_output` ni razonamiento. Solo conserva la
pregunta, hashes y metadatos autorizados. `reasoning_public=false`.

## Comparación DQ-PILOT.11

| Dimensión | DQ-PILOT.11 | DQ-PILOT.18 | Resultado |
|---|---:|---:|---|
| Input tokens | 3967 | 3967 | igual |
| Grids | `3×[1,54,74]+[1,36,74]` | igual | igual |
| Tokens salida | 465 | 465 | igual |
| Pregunta | misma | misma | igual |
| Raw SHA | `1005a22b...6bed` | `1005a22b...6bed` | igual |
| Carga | 90.244,875 ms | 93.815,035 ms | +3.570,160 ms |
| Processor | 43,616 ms | 69,452 ms | +25,836 ms |
| Generación | 42.522,654 ms | 42.461,509 ms | -61,145 ms |
| TTFT | 2.705,507 ms | 2.644,947 ms | -60,560 ms |
| Pico allocated | 17.489.911.296 B | 17.489.911.296 B | igual |
| Pico reserved | 18.211.667.968 B | 18.211.667.968 B | igual |

La salida es byte-exacta. Las diferencias temporales son dos observaciones
individuales y no demuestran mejora o regresión estadística.

## Liberación y postflight

Dentro del proceso, tras GC/empty-cache/synchronize:

```text
status=IN_PROCESS_RESIDUAL_ALLOCATIONS
CUDA allocated=9.568.256 B
CUDA reserved=39.845.888 B
release=309,731 ms
```

Es exactamente el mismo residual observado en DQ-PILOT.11. Tras terminar el
proceso, el supervisor y postflight verificaron cero procesos CUDA.

Postflight estable:

```text
MemAvailable mínimo: 97.373.442.048 B
Dispersión: 53.444.608 B
PSI avg10: 0,0
swap-in/out: 0/0
reclaim directo: 0/0
OOM: 0
procesos CUDA: 0
Ollama: 0 modelos
```

Postflight SHA:

`9a657f5ada12d27bc7b1c09acda461257ebdff1048f0f003ca901c67556a107f`.

## Artefactos finales

| Artefacto | SHA-256 |
|---|---|
| `generation-projection.json` | `7d88b1163f1d841b8d8bf276d4963960605b183a7ce2dabbebe1ed3d85c3bd43` |
| `public-result.json` | `b606016e38b75d9a827f4a3047114a363cc373f513bed409b3035495702d9523` |
| `private/native-output.json` | `0c1254a7c83174796bc81b38c700ac3cdefd89118ca501707b1c2c8ab2ad5ef8` |
| `telemetry.json` | `a611469d071e594abc9842453bfc20a3fa9db16a784ccfb7ce193ccfb2e79f86` |
| `release.json` | `9baeccf1ba6cdaf2ff7408f6b29a00654be720f4bf246e784868c10206039765` |
| `final-manifest.json` | `4730d13ab2e1742997cb05c9b016a19711b147089282712fc75070a89fd90fb1` |
| `postflight.json` | `9a657f5ada12d27bc7b1c09acda461257ebdff1048f0f003ca901c67556a107f` |

## Conclusión y Fase B

El worker genérico corregido queda validado técnicamente en GB10 para una
generación one-shot H27.

Fase B **no está autorizada ni ejecutada**. Antes de proponerla se recomienda:

1. añadir monitor continuo de RSS/MemAvailable durante carga/generación;
2. decidir si el residual in-process obliga a descarga por exit entre fases;
3. preparar contrato residente y dos requests autorizados por separado;
4. mantener una sesión activa, serialización y unload fail-closed;
5. solicitar autorización nueva.

H33, H38–H61 y CT2L E1 permanecieron sin uso.
