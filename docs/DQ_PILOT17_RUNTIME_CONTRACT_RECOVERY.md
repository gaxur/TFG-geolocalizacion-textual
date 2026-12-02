# DQ-PILOT.17: corrección del contrato runtime y preflight profundo

## Resultado

```text
RUNTIME_MANIFEST_CONTRACT_FIXED
DQ_PILOT16_FAILURE_REPRODUCED_IN_CPU_TEST
DEEP_CPU_PREFLIGHT_PASS
GENERIC_WORKER_CONTRACTS_AUDITED
NEW_PHASE_A_PACKAGE_PREPARED
NEW_AUTHORIZATION_NOT_APPROVED
GPU_NOT_USED
PHASE_B_BLOCKED
H33_NOT_EXECUTED
```

La corrección es prospectiva y versionada. No se modificaron checkpoint,
autorizaciones consumidas, manifests ni outputs de DQ-PILOT.11/15/16. No se
importaron Torch, Transformers o Pillow durante el preflight profundo y no se
creó contexto CUDA, cargó modelo o ejecutó inferencia.

## Causa raíz exacta

En los bytes usados por DQ-PILOT.16, `TransformersGB10Backend.load()` importaba
Torch/Transformers y después ejecutaba:

```python
expected = self.runtime_manifest["versions"]
```

El runtime autorizado tenía contrato `dq-pilot14-gb10-runtime-v1` y exponía:

```json
{"software": {"torch": "2.11.0+cu130", "transformers_effective": "5.9.0"}}
```

La discrepancia no se detectó en DQ-PILOT.15 porque `--validate-only` retornaba
antes de leer o normalizar el runtime. DQ-PILOT.16 llegó a `load()`, produjo
`KeyError("versions")` y terminó antes de processor, `from_pretrained` o generate.

Archivos afectados:

- `research/dq_pilot_gb10_runtime_v1.py`, backend `load()`;
- `scripts/run_dq_pilot14_generic_worker.py`, antigua ruta validate-only;
- `config/dq_pilot14_gb10_runtime.json`, productor del contrato `software`;
- `config/dq_pilot9_arm64_runtime.json`, contrato histórico distinto `versions`.

El test `test_dq_pilot16_failure_is_reproduced_exactly_without_torch` reproduce el
`KeyError` sobre el config real sin importar Torch.

## Corrección versionada

Se añadió:

- `research/dq_pilot_runtime_manifest_v2.py`;
- `schemas/dq_pilot_runtime_manifest_v2.schema.json`;
- contrato normalizado `dq-pilot-runtime-manifest-v2`.

`normalize_runtime_manifest()`:

1. despacha por `contract_version` exacto;
2. acepta para ejecución solo `dq-pilot14-gb10-runtime-v1`;
3. exige estructura/campos/tipos completos;
4. rechaza manifests ambiguos con `software` y `versions` simultáneos;
5. valida identidad GB10, modelo, dtype, SDPA, device map y generación;
6. conserva `source_contract_version` y SHA del documento fuente;
7. devuelve un `RuntimeManifestSpec` inmutable.

El backend ya no recibe `Mapping[str, Any]`: exige `RuntimeManifestSpec` y accede
a `runtime_manifest.versions`. La normalización ocurre antes de importar Torch o
construir el backend.

Para DQ-PILOT.9 existe únicamente `normalize_runtime_versions()`, que permite
auditar el layout histórico. DQ-PILOT.9 no se promociona silenciosamente a
runtime ejecutable porque no contiene el contrato completo DQ-PILOT.14.

No existe fallback genérico como:

```python
manifest.get("versions", manifest.get("software", {}))
```

## Schema normalizado

El schema Draft 2020-12 utiliza `additionalProperties=false` y fija:

- ARM64, NVIDIA GB10, compute capability 12.1;
- Torch 2.11.0+cu130, CUDA 13.0, Transformers 5.9.0;
- checkpoint/revisión/arquitectura/parámetros;
- BF16, SDPA, `{"": "cuda:0"}`;
- cero cuantización, LoRA o FlashAttention adicional;
- configuración generativa exacta;
- autorización separada obligatoria.

Schema SHA-256:

`a3434d2d313a4d79897ae6ba08aaf233f3a3aa7fbb9ba07512c965f20bf48c9a`.

## Auditoría preventiva de fronteras

| Frontera | Estado estático | Corrección/limitación |
|---|---|---|
| Supervisor → Worker | Validada | supervisor v17 crea launch envelope; futura ejecución reserva autorización con `O_EXCL` |
| Worker → Runtime | Validada | worker normaliza runtime y valida schema antes del backend |
| Runtime → Backend | Corregida | backend tipado con `RuntimeManifestSpec` |
| Backend → Processor | Preparada, no ejecutada | perfil H27 exacto; requiere imports/procesamiento CPU o GPU posterior |
| Backend → Model | No validable en CPU profundo | placement, BF16, kernels y carga requieren GPU |
| Request → Panel | Validada | orden C1–C4/I1–I4, bytes/tamaños/hashes |
| Panel → Ranking | Validada | lineage privado ligado; candidatos/ranks contra 253 filas |
| Authorization → graph | Validada | runtime source/normalizado, root/auxiliares checkpoint, lineage e históricos |

Hallazgos adicionales corregidos:

- `--runtime`/`--configuration` histórico se sustituye en v17 por runtime source y
  runtime normalizado explícitos;
- autorización v2 liga root del checkpoint y seis auxiliares, no solo manifest;
- autorización v2 liga lineage panel-ranking y manifests DQ-PILOT.15/16;
- H27 usa perfil processor exacto: 3967 tokens, pixel shape y cuatro grids;
- preprocessing vuelve al histórico `RGB convert`, sin EXIF transpose;
- request valida tipos exactos, hash de historial, C/I refs y hashes del prompt;
- supervisor real reserva autorización atómicamente antes de lanzar; validate-only
  no la consume;
- worker recalcula auxiliares, no confía en los valores de autorización.

## Clasificación de comprobaciones

### A. Estáticas completadas

- schemas, campos, tipos y versiones;
- hashes/rutas/roots;
- runtime source y normalizado;
- request/panel/ranking/lineage;
- 253 ranks y protocolo sin GT;
- cuatro shards, índice y auxiliares;
- metadata/static version files;
- autorización pending y entrypoint hashes;
- ausencia de imports top-level de modelo;
- históricos inmutables.

### B. Requieren imports CPU

- disponibilidad efectiva de clases Qwen2.5-VL;
- firma real `dtype`, `attn_implementation`, `device_map`;
- processor/chat template y tensors H27;
- efecto real de Pillow sobre bytes H27.

No se ejecutaron en esta fase. DQ-PILOT.9 aporta evidencia histórica, pero no
sustituye una comprobación del código v17.

### C. Solo GPU

- CUDA disponible y kernels GB10;
- carga de pesos BF16/SDPA;
- placement y parameter count efectivos;
- generate, latencias, memoria y liberación.

No se declaran validados por el preflight CPU.

## Preflight profundo CPU

Implementación:

`research/dq_pilot_deep_preflight_v1.py`.

Verifica sin decodificar imágenes:

- normalización y schema;
- metadata `dist-info` y versiones AST estáticas;
- cuatro shards completos e índice de 729 tensores;
- hashes de config/generation/processor/tokenizer/template/index;
- request H27 y perfil processor;
- panel, ranking, lineage y proyección `H27 + A0 + round 0 → H27-A00`;
- ausencia de fugas al prompt;
- hashes de worker/supervisor;
- lineage de DQ-PILOT.15 y fallo/postflight DQ-PILOT.16.

Estado:

```text
DEEP_CPU_PREFLIGHT_PASS_GPU_COMPATIBILITY_NOT_PROVEN
torch_imported=false
transformers_imported=false
pillow_imported=false
images_decoded=0
models_loaded=0
generate_calls=0
```

## Tests de regresión

Se añadieron casos para:

- manifest `software` válido;
- versions histórico solo para lectura;
- manifest sin schema/campos;
- tipos incorrectos, incluidos booleanos donde se esperaba integer;
- manifest ambiguo;
- versión/contrato no soportado;
- generación incompleta;
- backend rechazando Mapping antes de imports;
- reproducción exacta del KeyError DQ-PILOT.16;
- request con hash modificado;
- checkpoint inconsistente con fixture pequeña;
- autorización pending y consumida;
- lineage request/panel/ranking;
- entrypoint hashes y launch envelope;
- reconstrucción/reanudación fail-closed sin repetir operaciones.

Resultado relevante:

```text
84 passed
```

## Nuevo package H27

Package final:

`/tmp/opencode/dq-pilot17-h27-phase-a-v2/`.

Output futuro, ausente:

`/tmp/opencode/dq-pilot17-h27-phase-a-run-v2`.

Se mantienen byte-exactamente:

- I1–I4 y orden;
- `native_messages` y prompt;
- panel `db118bd4...df60`;
- ranking `ef27a1e...8806f`;
- lineage `876f287f...c34b`;
- configuración generativa y checkpoint.

El request nuevo añade únicamente perfil processor y lineage de corrección.

| Artefacto | SHA-256 |
|---|---|
| Request v17 | `bc0552fc3c15262c82dd171706e1a30e3ae03415fbb6e382a92960c29ec18fad` |
| Runtime source | `bffe0d9b7d5b54db56e45a24feacc3138308346004223affc10242a135eb37c0` |
| Runtime normalizado v2 | `52eb8f0c4ce7a83f31110b6f8eb48b081e85b2da295fecffb8c8dd1f8c2fea13` |
| Preflight | `8f20344866402bc67b1e355922f1450ed93bdc809ca64eef7128461a9a45416b` |
| Autorización pending | `a288600b3679fad9d2512ff66a704684ddd6a71fb459dfb4f2773f298a9d955f` |
| Manifest package | `99632f6dfc3bbeb03fe22c349dd55342f1f8fb4861047dfa607df39ca0851239` |

Identidades de código:

| Componente | SHA-256 |
|---|---|
| Normalizador | `f781bd95fb55d2129dba6fe447e9676e140d085ce3a6d3162ef212cb1495ca06` |
| Preflight profundo | `72531e988a48d0fd3f669f0a85e67a9b8fa8eb21bea31fcc44fe2111d28b786b` |
| Runtime corregido | `0ab19e44210ea25e45c5119b67679e797d621e969455775c9aff19b0457ec174` |
| Worker v17 | `1d2d73888960fcd1face3c668aaa36968f1cb61e4e031c0ddff5a3fcdfd8ea57` |
| Supervisor v17 | `ac4c375b0c98c574ea89350f3f5899f250df2ca3f53660a5f3d3b062a05b6a47` |

Estos hashes corresponden al momento de materializar el package v2 y están
ligados en la autorización. Cualquier cambio posterior obliga a un package nuevo.

## Autorización pending

`/tmp/opencode/dq-pilot17-h27-phase-a-v2/authorization.pending.json`

```text
contract=dq-pilot17-generation-authorization-v2
approved=false
gpu_authorized=false
authorization_consumed=false
one_shot=true
reusable=false
model_loads=1
generate_calls=1
retries=0
fallbacks=0
```

No reutiliza ni reabre DQ-PILOT.16.

## Validate-only

El supervisor v17 ejecutó una vez validate-only:

```text
DQ_PILOT17_DEEP_STATIC_VALIDATION_PASS
runtime_contract=dq-pilot-runtime-manifest-v2
model_loads=0
generate_calls=0
gpu_used=false
post_exit_compute_processes=[]
```

Launch envelope:

`563ab4571762b5910404b52a2b1da2128d71005eeecdc2760fcd242a999a0bdc`.

## Comando futuro

Requerirá una autorización nueva `approved=true` ligada a los mismos hashes:

```bash
/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python \
  scripts/run_dq_pilot17_phase_a_supervisor.py \
  --request /tmp/opencode/dq-pilot17-h27-phase-a-v2/request.json \
  --authorization /tmp/opencode/dq-pilot17-h27-phase-a-v2/authorization.approved.json \
  --runtime /tmp/opencode/dq-pilot17-h27-phase-a-v2/runtime-source.json \
  --normalized-runtime /tmp/opencode/dq-pilot17-h27-phase-a-v2/runtime-normalized-v2.json \
  --panel /tmp/opencode/dq-pilot17-h27-phase-a-v2/source-panel.json \
  --ranking /tmp/opencode/dq-pilot17-h27-phase-a-v2/source-ranking.json \
  --lineage /tmp/opencode/dq-pilot17-h27-phase-a-v2/source-private-lineage.json \
  --preflight /tmp/opencode/dq-pilot17-h27-phase-a-v2/preflight.json \
  --source-package-manifest /tmp/opencode/dq-pilot17-h27-phase-a-v2/history/dq-pilot15-package-manifest-v4.json \
  --failed-run-manifest /tmp/opencode/dq-pilot17-h27-phase-a-v2/history/dq-pilot16-final-manifest.json \
  --checkpoint-root /home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce \
  --outcome-schema schemas/dq_pilot_host_outcome_v1.schema.json \
  --output-root /tmp/opencode/dq-pilot17-h27-phase-a-run-v2 \
  --timeout-seconds 300
```

No existe autorización approved, reservation o output root.

## Riesgos residuales

- Imports/API processor/model todavía no ejercitados por v17.
- La compatibilidad CUDA/GB10, BF16 y SDPA requiere GPU.
- El preflight lee 16,58 GB para verificar shards; es costoso pero fail-closed.
- Persiste una ventana TOCTOU; el worker recalcula hashes críticos antes de imports.
- H27 es development reutilizado y no valida calidad científica/generalización.
- Fase B permanece bloqueada hasta una Fase A one-shot exitosa bajo autorización
  separada.
