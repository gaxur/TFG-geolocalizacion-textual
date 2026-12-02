# DQ-DEV.6.1: adapter Qwen paired para H27 E0

## 1. Decisión

```text
H27_QWEN_READY_FOR_AUTHORIZATION
```

Se auditó y reutilizó el worker histórico Qwen3-8B mediante una frontera Docker
paired/compile_en nueva. Se prepararon plan, Spanish source, request de
autorización y dry-run CPU-only. No se cargó Qwen, Torch, CUDA ni CT2L.

## 2. H27 A0 preservado

```text
ranking SHA ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f
ES0 SHA     8e1a474dee0a6cb48af934f6eea5554d0e5abfffe5ef0b4764fcbc2f0c1e37ba
```

No se modificó ni reejecutó. A2/R0 se registra como alias exacto de A0/R0.

## 3. Request DQ-DEV.5.9 auditado

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H27/A3-E0/qwen-request.json
SHA-256 803e2dbca110e3def4f5be82c3f2a8f9befe8512398e738f7ec3a041423c65f9
```

Es un request upstream de preparación, no una autorización ejecutable. Contiene:

- H27, round 0, arm A3;
- ES0 exacto y hash;
- `shared_as_A1=true`;
- Qwen/Qwen3-8B, revisión y manifest;
- una call máxima, cero retries;
- GT false;
- CT2L request no creado.

Le faltaban plan transition, call ID, stage `compile_en`, worker SHA, output root,
operador/timestamp y restricciones completas. No se reinterpretó como autorización.

## 4. Worker histórico reutilizado

```text
/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/scripts/run_dialogue_development_qwen_worker.py
SHA-256 c8931565eedfbc53285e445f0f19c953fadc924dfbde7ae10eb26626d7a43a3e
```

No se copió ni reimplementó su lógica. El adapter V6.1 lo ejecutará directamente
desde el workspace principal montado read-only.

### Entrada E0

Contrato histórico v1:

```json
{
  "contract_version": "dialogue-development-qwen-request-v1",
  "query_id": "H27",
  "round": 0,
  "description": "<ES0>",
  "description_sha256": "8e1a...37ba"
}
```

El worker construye Spanish source E0 mediante la política
`description-first-chronological-clarifications-v1`, sin respuestas humanas:

```text
source artifact ID dialogue-spanish-accumulation-sha256-125383ae542c29801a95997b0653b911f8bce92f500685a431e35298bbaefdb4
available_turns []
```

### Prompt

Prompt versionado F5.2:

```text
Devuelve únicamente el texto transformado, sin explicación, listas, comillas ni metacomentarios. No inventes objetos, relaciones, números, distancias, negaciones u orientaciones.
Tarea: Traduce y reformula en inglés cartográfico. Conserva exactamente cada placeholder protegido, entidades y relaciones representables en OSM, relaciones espaciales, negaciones, números, distancias y orientación explícita. Elimina solo detalles visuales sin representación cartográfica evidente. No añadas ni infieras información.
Texto:
<ES0>
```

El worker histórico no configura topónimos protegidos para este flujo.

### Generación

```text
task              translate_en_cartographic
prompt_version    f52-text-transform-v1
max_new_tokens    256
seed              0
do_sample         false
temperature       0
enable_thinking   false
maximum_calls     1
automatic_retries 0
```

La llamada usa chat template con `enable_thinking=false`, fallback compatible si
el tokenizer no soporta ese argumento, y `model.generate(... do_sample=false,
temperature=None)`.

### Output histórico

Contrato:

```text
dialogue-development-compiled-query-v1
status compiled_qwen_worker_complete
variant en_cartographic
language en
query H27-E0
```

Incluye fuente española, texto/hash inglés, transformer metadata, validación
estructural y provenance de una carga/una llamada/cero retries.

## 5. Cierre de dependencias

El plan enlaza worker y módulos científicos importados directamente:

| Dependencia | SHA-256 |
|---|---|
| worker | `c8931565...a3e` |
| runtime de artefacto | `a15e0768...1829` |
| compilador integration | `b54597fe...fa78` |
| acumulación española | `5b872c6b...5530` |
| prompt/transformación | `2df3cd70...5b02` |
| checkpoint histórico | `2269e27b...b121` |
| multiquery/canonical | `59354587...06f5` |

La versión local de `f5_text_transform.py` incluye `cannot` en la detección de
negación inglesa; esa identidad exacta queda congelada en el plan.

## 6. Modelo congelado

```text
model      Qwen/Qwen3-8B
revision   b968826d9c46dd6066d109eabc6255188de91218
manifest   d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570
snapshot   /home/dataai/models/hf/Qwen3-8B-b968826d9c46
```

Preflight:

```text
/tmp/opencode/dq-dev61-qwen-snapshot-preflight-v1.json
SHA-256 119efdaf2b613d044a334796ea4719f1def432e553aaa5324822876379f79466
```

Verificó sin Torch/Transformers/GPU/red:

- 30 ficheros físicos;
- 14 incluidos en manifest y 16 `.cache`;
- cinco shards;
- revisión común;
- tamaños de shards;
- index lógico 16.381.470.720 B y 399 tensors;
- arquitectura Qwen3 BF16;
- Apache-2.0;
- manifest reconstruido `d95b...1570`.

La verificación es `metadata_assisted`: no rehashea de nuevo los 16 GB de cuerpos
de shards, pero combina hashes de metadata ya existentes con rehash de ficheros
pequeños. No se descargó nada.

## 7. Frontera paired/compile_en

### Supervisor

```text
research/qwen_compile_supervisor_v1.py
SHA-256 43b7c96e6a5d0d2a6b7f97012f1629cf790a0fb5ba7666ed5a1dc4daef7f913b
```

Publica attempt/supervisor, return code, stdout/stderr, comando, timings, output
raw, cero retries e idempotencia.

### Adapter

```text
scripts/run_dq_dev61_qwen_adapter.py
SHA-256 1eb68bfe2beee467571907397c7e8c4fe589f918d7771f0222ded1f2422fb211
```

Responsabilidades:

1. valida plan paired y call `compile_en`;
2. valida autorización, source, worker, dependencias y manifest;
3. materializa request histórico v1;
4. ejecuta worker histórico en F511 con red none y mounts read-only;
5. valida contrato/status/artifact ID/lineage/model/revision/manifest/provenance;
6. conserva `compiled-query.json` histórico;
7. publica una proyección plana compatible con `CompilerPort`:

```json
{
  "contract_version": "dq-dev61-compiled-query-call-v1",
  "call_id": "...",
  "query_id": "H27-E0",
  "round_index": 0,
  "variant": "en_cartographic",
  "text": "...",
  "text_sha256": "...",
  "source_spanish_sha256": "8e1a...37ba",
  "language": "en",
  "real_model_inference": true,
  "historical_artifact": {...}
}
```

La proyección resuelve la incompatibilidad anterior: el runner paired espera
`compiled["text"]`, no el objeto histórico anidado.

Ambos artefactos propios se publican atómicamente 0644 mediante el publicador
validado. El worker histórico conserva su propia publicación 0644.

## 8. Plan y request preparados

Raíz:

```text
/tmp/opencode/dq-dev61-h27-qwen-v1/
```

Identidades finales:

```text
plan SHA          442908ab2fdc898f038ec6ef360c735c7e980b5f79d49f379b2ab1ed133aed86
request SHA       eaaf572fbaf0a8acbb027ee5d894c58e2331e595251e14e947dbcb18233c51d8
Spanish source    2854bd08685a013107bca9a9be3d6be3fb39a5a6870a94bc448ca3f68c886fef
manifest SHA      dff8a707fb8551a66bb07dc90bb90e4cf07e11d33f34200704b220784f788bbd
call ID           dialogue-call-sha256-a6621f2ae070220596450cfaad6178f82c660f048c2e2f05628c29afaede829a
upstream request  803e2dbca110e3def4f5be82c3f2a8f9befe8512398e738f7ec3a041423c65f9
```

Estado:

```text
PENDING_OPERATOR_AUTHORIZATION
approved = false
qwen_inferences = 0
ct2l_inferences = 0
```

No existe `run/`.

## 9. Tests CPU-only

Se cubrieron:

- request/plan válido;
- identidad H27 y ES0 byte-exacto;
- E0 sin respuestas humanas;
- modo paired y operación compile_en;
- modelo/revisión/manifest;
- parámetros de generación;
- salida plana en_cartographic;
- artifact ID histórico;
- lineage y hash inglés;
- rechazo de modelo, round, variante, hash, GT y artifact ID divergentes;
- supervisor success/failure/idempotencia;
- publicación 0644;
- prohibición de CT2L automático y R3/E3;
- dry-run sin subprocess/modelos/Torch/CUDA.

```text
9 tests adapter/publicación: PASS
```

## 10. Dry-run

```text
/tmp/opencode/dq-dev61-h27-qwen-dry-run-v1/dry-run.json
SHA-256 6e37a62e91acaa3d7cc135e9b2c5a98f78268b8f0d22abb09b2eabec0fbdb147
```

Comprobó:

- comando Docker F511;
- integrated/main/model montados read-only;
- output único writable;
- red none y offline HF/Transformers;
- autorización no consumida;
- subprocess no iniciado;
- modelos no cargados;
- Torch no importado;
- CUDA no inicializada;
- CT2L no iniciado.

## 11. Riesgos y límites

- Snapshot verificado metadata-assisted, no full shard rehash en esta fase.
- El worker histórico usa cero topónimos protegidos; nombres propios dependen del
  prompt/validación general.
- Validación estructural no demuestra equivalencia semántica; la salida marca
  `human_review_required=true`.
- Worker/adapter/dependencias son artefactos del worktree actual ligados por SHA,
  no deben atribuirse silenciosamente al commit HEAD.
- La ejecución real requerirá ventana CUDA, `stable-swap-v2` y autorización nueva.
- CT2L A3/E0 solo puede prepararse después de congelar una salida inglesa válida.

## 12. Integridad

- H27 A0 conserva SHA `ef27a1e1...806f`;
- H26 y bundle DQ-DEV.5.9 intactos;
- H28-H37 sin iniciar;
- Atlas detenido y cero compute;
- D098 persistido;
- GT/H38-H61/R3-E3 cerrados;
- no preguntas ni respuestas humanas generadas.

## 13. Próximo paso exacto

1. Ejecutar `stable-swap-v2` actual con Atlas detenido.
2. Crear autorización Qwen H27/E0 ligada a plan/request/call/snapshot/dependencias.
3. Ejecutar una carga y una generación, cero retries.
4. Validar y congelar artifact histórico + proyección plana + supervisor.
5. Detenerse para revisión estructural/humana.
6. Solo después preparar CT2L H27 A3/E0, reutilizable como A1.

No se ejecuta Qwen ni CT2L en DQ-DEV.6.1.
