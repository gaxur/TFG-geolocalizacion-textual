# DQ-DEV.6.21: evaluación V7 sobre cohorte congelada

## 1. Decisión

```text
VISUAL_V7_EVALUATION_FAILED
```

La campaña se detuvo en H28 antes de cargar Qwen3-VL o ejecutar una inferencia.
El contenedor rechazó el entorno de cache porque el runner usó rutas auxiliares
`dq621-*`, mientras la frontera F511 congelada exige rutas `dq66-*`.

No hubo pregunta, raw, modelo cargado, inferencia física, retry o fallback.
H29/H31/H33/H36/H37 no se iniciaron por la política predeclarada de parada ante
primer fallo técnico.

## 2. Identidades verificadas

| Artefacto | SHA-256 |
|---|---|
| Rankings manifest | `94324000e452e0a7c60bf8edae6097fb2e7eea2eccbb53c9c6b80c4e45acfdb9` |
| Cohorte | `57fecb72a9074c5ec5454cbb7d032f0011daff09f27b20358d441e22599c84bc` |
| Protocolo visual | `d841651d7bfe236b37b73b29f9e3214549b29ab835ddb77e570102f9eeeacdf9` |
| Policy V7 | `8446dae2d77d3e62c7d7b9788b8e165d918090fbddccc4ec5d58ed7f75fb1b52` |
| Worker V9 | `5c9a561e3ec45ff4a769c9d6eebf0ffbbc020e9cc464a4ae65909621d4036eb7` |
| Worker support V9 | `b05fc7315b2d4f678810d3b60fa6e842c9a025783267ed30fe75f86389c8bbd7` |
| Campaign manifest | `986a2f8dd7dbd3c4312dd78efe63b189e70cab3884aa73b15133415537741d73` |

Los seis paquetes conservan rankings 253, evidencia congelada, schema V6, prompt
V7 y modelo/revisión Qwen3-VL-8B exactos.

## 3. Cohorte y orden

```text
H28, H29, H31, H33, H36, H37
denominador N=6
```

No se modificaron cohorte, rankings, prompts o evidencias durante la campaña.

## 4. Validate-only previo

Los seis paquetes pasaron F511 `validate-only`:

| Consulta | Supervisor SHA-256 |
|---|---|
| H28 | `00656de826567ca1732027f1c16705fc336a380312383e88c5fe9a97f46cebd4` |
| H29 | `1c29e48bad98eec38805aa48e4b043e527a7497399e6910d9af733420625de90` |
| H31 | `a7beeb9f8c89f8aaf313a0f1ed9f7780208b51b5ed3ffaac14136121a9e8176c` |
| H33 | `6c895e6002d154662c90ffce6650c5c0067c7b35e43e99fe734951d8c74d53fb` |
| H36 | `cad3cfdcc4cbcb866492d3262785d2e60f8547de6376ddc60e69608e154cee19` |
| H37 | `816ac01eae021d02501af1e08cdc4337d27b79e4d6e03bb7388ceb242e9b26b9` |

Estos validates no cargaron modelo ni inicializaron CUDA.

## 5. Autorización

Autorización v1:

```text
10490ddfc467f73ddb3e927ebba24c409eb2d587b489df744d86fbc9ea4e432b
```

El primer arranque del supervisor falló antes de crear outputs por ausencia de
bootstrap Python. La autorización v1 no creó intento y quedó supersedida.

Autorización v2:

```text
b19c3e9dbdfc5f41f471bffbb711b891d614719075702af7386edc1fe596c553
```

Supersede v1 antes de cualquier intento y liga el supervisor corregido. Mantiene
seis llamadas/cargas máximas, 512 tokens, cero retries/fallback y sin batching.

## 6. Preflight

Preflight v2:

```text
/tmp/opencode/dq-dev621-v7-resource-preflight-v2.json
SHA-256 ed191b70bd1018a89d646fe4feefa1d488dce0b8e86c9e390f543cb126c14dda
```

Pasó con Atlas detenido, cero compute, aproximadamente 97,5 GB disponibles, PSI y
contadores estables, F511 exacta y outputs ausentes.

## 7. Fallo H28

```text
stderr: entorno de caché DQ-DEV.6.7 divergente
returncode: 1
duration: 1025,61 ms
model_loads: 0
physical_inferences: 0
```

Causa:

```text
Runner:
HOME=/tmp/dq621-home
HF_HOME=/tmp/dq621-huggingface
TORCHINDUCTOR_CACHE_DIR=/tmp/dq621-torchinductor

Contenedor/policy congelada:
HOME=/tmp/dq66-home
HF_HOME=/tmp/dq66-huggingface
TORCHINDUCTOR_CACHE_DIR=/tmp/dq66-torchinductor
```

El gate interno abortó antes de crear `worker/`, cargar Torch/modelo o ejecutar
generación. La autorización one-shot H28 se considera consumida por el intento.

Artefactos:

```text
attempt.json
44abb58675bf4da8bd48568c33517b645eaf81cb019f75e566f32b70e61919a9

supervisor.json
3f0476aef67a3d27a791e77320144b20ca267872cd1d41ea2acc12249e1a6fda
```

No existen raw, failure interno, telemetry, response, sidecar o commit.

## 8. Parada de campaña

```text
calls_started        1
technical_failure    1
not_executed         5
physical_inferences  0
model_loads          0
automatic_retries    0
fallback             false
```

H29/H31/H33/H36/H37 permanecen sin intento. No se reanudó la campaña después de
corregir el runner porque eso requeriría identidad, autorización y preflight
nuevos; H28 no puede reintentarse bajo la autorización consumida.

## 9. Métricas N=6

```text
ASK                    0/6
STOP                   0/6
ABSTAIN                0/6
fallo técnico          1/6
no ejecutadas          5/6
ASK aceptado auto      0/6
ASK rechazado auto     0/6
review perceptual pending 0/6
temporary-only         0/6
```

No hay preguntas, tokens, latencias de modelo o memoria GPU que informar. El
fallo fue pre-modelo.

```text
/tmp/opencode/dq-dev621-v7-results-v2/metrics.json
SHA-256 789889e21f728e902cd8e554f8635e2b40bb12f706a22d064642ccd61836fb31
```

## 10. Paquetes ciegos

No se prepararon paquetes de revisión porque no hubo ASK ni inferencia. No existe
grounding fotográfico nuevo que revisar.

## 11. Corrección no ejecutada

El runner se corrigió prospectivamente para reutilizar las rutas `dq66-*` exactas
y se añadió una regresión CPU. No se materializó otra autorización ni se ejecutó
GPU después de esa corrección.

## 12. Artefactos de campaña

```text
Campaign manifest
986a2f8dd7dbd3c4312dd78efe63b189e70cab3884aa73b15133415537741d73

Campaign run
f4003996679c7b3b7e740b70209727085399fa4efba28782698fe3dfad5424c7

Authorization v2
b19c3e9dbdfc5f41f471bffbb711b891d614719075702af7386edc1fe596c553

Preflight v2
ed191b70bd1018a89d646fe4feefa1d488dce0b8e86c9e390f543cb126c14dda

Final metrics
789889e21f728e902cd8e554f8635e2b40bb12f706a22d064642ccd61836fb31
```

## 13. Análisis

La campaña no aporta evidencia sobre la calidad generativa de V7. El fallo es de
configuración de launcher y no debe atribuirse a Qwen3-VL, al contrato o a la
cohorte.

No se comparan tasas con H26/H27 ni se ajusta V7. No se afirma Recall@K.

## 14. Preservación

- H26/H27 intactos;
- rankings/cohorte V7 intactos;
- D098 intacto, Atlas detenido;
- H38-H61 sellado;
- cero GT, CT2L adicional, Qwen textual, DQ-Pilot, E1 o respuestas humanas;
- no commits, push, PR o merges.

## 15. Decisión final

```text
VISUAL_V7_EVALUATION_FAILED
```

Una futura recuperación exige nueva identidad del runner corregido, nueva
autorización y nuevo preflight. No se inicia automáticamente y no debe reutilizar
la autorización H28 consumida.

## 16. Verificación final

```text
36 tests CPU PASS
py_compile PASS
git diff --check PASS
```

Al cierre, Atlas permanece detenido y no existen procesos compute GPU.
