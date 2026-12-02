# DQ-PILOT.21: resultado de la sesión GPU residente H27/H28

## Estado

```text
GPU_RESIDENT_PHASE_B_FAIL_PARTIAL
EXACTLY_ONE_MODEL_LOAD
EXACTLY_TWO_GENERATIONS
RESIDENT_MODEL_REUSED
CONTINUOUS_MONITOR_PASS
H27_PRIVATE_REASONING_PROTECTED
H28_RAW_NOT_PRESERVED_AFTER_HOST_REJECTION
CUDA_RESOURCES_RELEASED_AFTER_PROCESS_EXIT
H33_NOT_EXECUTED
PHASE_C_NOT_EXECUTED
```

La sesión lanzó un worker, cargó una vez DQ-Pilot y completó dos llamadas a
`model.generate()`. H27 produjo ASK válido. H28 generó una salida, pero el host
rechazó su pregunta por `question:internal_reference`. Debido al orden actual de
persistencia, el raw/think H28 no se escribió antes del rechazo. No hubo retry ni
segunda sesión.

## Autorizaciones y contadores

| Elemento | SHA-256 |
|---|---|
| Lease approved | `c71b69470ae0d2f1cc19ad501863e748901e2b911aa220677e1bb489baf2672d` |
| Lease reservation | `dcf48dd5d66ef32e744c6b1d0a5fd13ab509973e49fd6466ef495b9b6c2168ec` |
| Lease consumed | `001a58754a467f871cd9fa4727b706d88c7fb0adb2c69ccc09833b76d3fba250` |
| H27 auth consumed | `9202e56a713ca95b4cb7af12799d509c7f6819ce926353936663a44a005d2b2c` |
| H28 auth consumed | `058b6998dead1e35e993f60e19a7a8dde297e78aba16cc1cb9c837073c2079fa` |

```text
worker_launches=1
model_loads_completed=1
generate_calls=2
maximum_concurrent_generations=1
automatic_retries=0
fallbacks=0
additional_session_authorized=false
phase_c_authorized=false
```

## Request 1: H27

Estado: `PUBLISHED_ASK`.

Pregunta:

> What specific feature can be seen on the building to the left of the witness?

Raw SHA:

`1005a22bc2478a56e9a99b6cc592d3dea4a2dbdfb75500785ef7291845b36bed`.

Coincide con DQ-PILOT.18 en pregunta y raw SHA. Telemetría H27 residente:

| Métrica | Valor |
|---|---:|
| Carga | 94.209,745 ms |
| Processor | 65,132 ms |
| Generación | 42.202,883 ms |
| TTFT | 2.657,253 ms |
| Tokens entrada/salida | 3967 / 465 |
| Pico allocated/reserved | 17.489.911.296 / 18.211.667.968 B |

Raw/think H27 está en `outputs/request-1/private/` con 0700/0600 y no aparece en
la proyección pública.

## Request 2: H28

Panel: `V7_FROZEN_PROXY_4_OF_4_NOT_D112_ACCEPTED_4_OF_4`.

Processor preflight:

```text
input_tokens=3972
pixel_values=[14652,1176]
grids=3×[1,54,74]+[1,36,74]
```

La llamada a generate terminó, elevando el contador total a 2. El host rechazó
después la pregunta:

```text
PUBLIC_OUTPUT_INVALID
question:internal_reference
```

No existe pregunta pública H28. Tampoco existen raw/think persistidos, por lo que
no se informan tokens generados, texto o SHA. No se repitió la generación.

Defecto identificado: el runtime persiste raw privado después de
`validate_native_question`; una salida rechazada no queda preservada. Debe
corregirse antes de Fase C u otra sesión GPU.

## Monitor continuo y residencia

El monitor externo registró 204 muestras y 5 snapshots CUDA:

```text
PRELOAD
MODEL_LOADING
MODEL_READY
PROCESSING H27
GENERATING H27
IDLE
PROCESSING H28
GENERATING H28
RELEASING
POSTFLIGHT
```

Solo hubo una etapa MODEL_LOADING y dos GENERATING. El mismo PID/modelo atendió
ambas llamadas. Entre H27 y H28:

```text
IDLE allocated=16.593.924.608 B
H28 GENERATING entry allocated=16.593.924.608 B
IDLE reserved=18.211.667.968 B
H28 GENERATING entry reserved=18.211.667.968 B
```

No hubo segunda carga. El máximo allocated aumentó 751.104 B durante H28, visible
en el snapshot RELEASING. Es crecimiento acotado en esta única sesión, no prueba
de fuga.

Monitor summary:

```text
MONITOR_PASS
failure_reason=null
sample_count=204
PSI/swap I/O/reclaim/OOM=sin bloqueo
RSS máximo observado=2.481.823.744 B
classification=RELEASED_TO_BASELINE
```

El RSS del proceso no se suma a CUDA allocated como memoria física independiente.

## Release y postflight

El fallo host H28 activó release:

```text
status=IN_PROCESS_RESIDUAL_ALLOCATIONS
exit_required=true
CUDA allocated tras release=9.568.256 B
CUDA reserved tras release=39.845.888 B
release=326,380 ms
runtime_state=FAILED
```

Tras exit:

- cero procesos CUDA;
- postflight estable;
- cero swap I/O, reclaim directo u OOM;
- PSI 0.

Postflight SHA:

`edb3ac3c22b0a4155c07f022f923e17f2136889b17f167e71d8dd7b2507830bf`.

### Carga externa posterior

El postflight congelado a las `08:55:16Z` registró cero procesos CUDA y cero
modelos Ollama. Durante la verificación final, a las `09:57:00` apareció un
`ollama/llama-server` ajeno, PID `1675437`, con `qwen3.8:latest`. No fue iniciado,
detenido ni modificado por este proyecto y comenzó después del postflight. No se
interpreta como proceso residual de DQ-PILOT.21.

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| Supervisor | `3c2b31558363359f55a43e4b80464edb805bc6992f01acb6ca4243e9edb579a9` |
| Monitor summary | `ae054e6c969de1361ffcd85f726bbf49b81893540c24540a3758eaf5c5d20984` |
| H27 projection | `83ca98b068fe6de5248267994235bd5b7a3dca21afd4107974f25c1f46c962be` |
| H27 private raw | `358085e142c789b18cf5916aef5102752e4fd16f78f4a1b269be75e4a7d20703` |
| H28 failure | `4ba7cdf289b5bbe931235242aef0471a606fec8be3f23cbd50bd843a89518b3f` |
| Release | `3e8a003796aae765ebf174a8887174f69692351cbca3c8d7191667453961773c` |
| Final manifest | `d45390afe488225c74da991f5a00865143636ed9768e5f91abb7e6c2824009ad` |

## Conclusión

Se validaron técnicamente:

- una carga compartida;
- dos llamadas serializadas;
- modelo residente reutilizado;
- monitor continuo real;
- release y postflight externo.

La Fase B global es FAIL porque H28 no produjo salida pública y su raw/think no se
preservó. No se satisface privacidad/auditoría completa para el segundo request.

Antes de cualquier Fase C o nueva GPU:

1. persistir raw privado inmediatamente tras generate, antes de validación host;
2. añadir tokens/latencia por request a un artefacto privado aun si se rechaza;
3. probar esa ruta con mocks y CPU;
4. preparar package/hashes/autorizaciones nuevos;
5. no reutilizar esta lease o auths consumidas.

H33, H38–H61, CT2L E1 y Fase C no se ejecutaron.

## Verificación final

```text
91 tests propios/relevantes PASS
py_compile: PASS
JSON: PASS
git diff --check: PASS
FINAL_CHAIN_PASS
```

Dos tests históricos DQ-PILOT.10/11 que consultan `nvidia-smi` en tiempo presente
fallan cuando el proceso Ollama externo está activo. Esos tests no son herméticos
y no contradicen los snapshots post-exit congelados de DQ-PILOT.10/11/21.
