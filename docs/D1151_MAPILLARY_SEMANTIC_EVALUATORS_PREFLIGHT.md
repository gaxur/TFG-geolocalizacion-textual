# D115.1: preflight de evaluadores semánticos Mapillary

## 1. Resultado ejecutivo

D115.1 implementa y valida en CPU los contratos, mappings, identidades de caché,
persistencia, fixture y preflight necesarios para una única campaña Qwen3-VL-8B
de relevancia estable y suitability visual candidato–imagen.

```text
RELEVANCE_CONTRACT_READY
CONDITIONAL_SUITABILITY_CONTRACT_READY
ASSOCIATION_AWARE_IDENTITY_READY
STRICT_JSON_AND_HOST_MAPPING_READY
XGRAMMAR_REPLAY_PASS
RUNTIME_CACHE_PREFLIGHT_PASS
GPU_WORKER_READY_NOT_AUTHORIZED
GPU_NOT_EXECUTED
GO_FOR_GPU_AUTHORIZATION
```

`GO_FOR_GPU_AUTHORIZATION` autoriza únicamente solicitar un diagnóstico
development de 77 calls. No promueve señales, no alimenta D112 y no integra S2-A.

## 2. Reutilización de infraestructura

Se reutilizan sin duplicar:

- XGrammar 0.2.1 y apache-tvm-ffi 0.1.9;
- tokenizer Qwen, vocabulario 151936 y EOS 151643/151645;
- `src/tfg_phase0/xgrammar_guidance.py`;
- imagen Docker D114.1;
- tmpfs/caché Triton y probes D114.4;
- patrón strict JSON/parser/mapping D114;
- persistencia diagnostic/observation/prediction/commit;
- `DimensionOutcome`, prediction/cache/bundles y métricas D113.1;
- fixture D111 de 50 SHA únicos;
- asociación y guards geométricos D112/D115.

No se modifica D112, D114, D113.1 ni sus artefactos.

## 3. Corrección metodológica de representatividad

El diseño D115 preliminar incluía campos como `candidate_region_visibility` y
`proxy_exterior_support`. El VLM no puede observar una celda abstracta sin máscara,
mapa, coordenadas o grounding geográfico, todos prohibidos.

D115.1 redefine la dimensión como:

> Suitability visual de una fotografía condicionada a una asociación que el host
> ya ha establecido geométricamente.

El modelo no verifica ubicación ni correspondencia geográfica. Observa únicamente
alcance de escena, cobertura de encuadre y observabilidad. El host combina esa
observación con contexto categórico abstracto.

## 4. Evaluador de relevancia estable

Schema:

`schemas/d115_stable_relevance_observation.schema.json`

Output:

```json
{
  "stable_environment_visible": "YES|NO|UNCERTAIN",
  "usable_urban_context": "SUFFICIENT|LIMITED|ABSENT|UNCERTAIN",
  "transient_content_dominance": "NONE|PARTIAL|DOMINANT|UNCERTAIN",
  "observability": "FULL|PARTIAL|NONE|UNKNOWN"
}
```

El prompt recibe una imagen y ninguna asociación. Prohíbe inferir lugar, ciudad,
candidato o ubicación.

Mapping:

- PASS `relevant_stable_environment` solo para
  `YES + SUFFICIENT + (NONE|PARTIAL) + FULL`;
- FAIL `irrelevant` solo para `NO + ABSENT + FULL`;
- resto ABSTAIN;
- invalid/infraestructura ERROR.

No se habilita `generic_but_usable` como PASS en esta primera campaña; prioriza
seguridad frente a cobertura.

Identidad cache image-only:

```text
image SHA
+ evaluator identity
+ schema/prompt/generation/preprocessing/policy hashes
```

## 5. Evaluador de suitability visual

Schema model output:

`schemas/d1151_visual_suitability_observation.schema.json`

```json
{
  "scene_context_scope": "BROAD|LOCALIZED|ABSENT|UNCERTAIN",
  "frame_coverage": "SUFFICIENT|LIMITED|INSUFFICIENT|UNCERTAIN",
  "observability": "FULL|PARTIAL|NONE|UNKNOWN"
}
```

Contexto abstracto:

`schemas/d1151_association_context.schema.json`

```json
{
  "association_ref": "A... opaco",
  "association_mode": "STRICT_INTERIOR|PROXY_EXTERIOR",
  "geometry_gate": "SUPPORTED|LIMITED|NOT_PASSING",
  "ambiguity_gate": "UNIQUE|NOT_UNIQUE_OR_UNKNOWN",
  "geometry_source_sha256": "..."
}
```

No contiene candidate ID real, coordenadas, geometría cruda, distancias, heading,
place name, OSM, query, rank, score o GT.

Mapping:

- PASS `representative` solo para
  `BROAD + SUFFICIENT + FULL + STRICT_INTERIOR + geometry passing`;
- FAIL `not_representative` solo para `ABSENT + INSUFFICIENT + FULL`;
- PROXY_EXTERIOR siempre ABSTAIN en D115.1;
- geometry NOT_PASSING siempre ABSTAIN;
- resto ABSTAIN;
- invalid/infraestructura ERROR.

Esto no afirma visibilidad de celda. Exterior no se promociona sin grounding.

## 6. Identidad association-aware

La prediction genérica D113.1 conserva correctamente
`candidate_context_used=false`. No se debilitó.

D115.1 añade un contrato separado:

`schemas/d1151_association_prediction.schema.json`

Task identity:

```text
image SHA
+ association context canónico y SHA
+ evaluator identity
+ observation schema
+ prompt/generation/preprocessing/policy
```

Dos candidatos con los mismos bytes generan task IDs distintos. Relevance puede
reutilizar cache por bytes; suitability no se reutiliza entre asociaciones.

## 7. Contratos y persistencia

Core:

- `research/semantic_visual_contracts_d1151.py`;
- `research/semantic_visual_worker_d1151.py`.

Propiedades:

- JSON estricto sin whitespace externo, Markdown o trailing prose;
- máximo raw 512 caracteres;
- exact keys;
- schema Draft 2020-12;
- model output sin decision/confidence/texto libre;
- host mapping total;
- no repair/default/retry;
- terminación max_tokens → ERROR;
- raw SHA, tokens, termination, decoder metrics;
- observation solo si válida;
- prediction y commit hash-bound.

## 8. Validación exhaustiva

Artefacto:

```text
/tmp/opencode/d1151-semantic-contracts-cpu-v4/preflight.json
```

Identidad:

```text
preflight_id d1151-preflight-sha256-cd40dad56dbb914c42b34c362e3f328ece94bc03f27018cd5d20f95aa2baecd0
SHA-256 27f4358f502e8764d9cdd9b3a9807b62c5b02dbaa99c49b89ccb860227db5830
```

Relevance:

| Métrica | Resultado |
|---|---:|
| Documentos | 192 |
| XGrammar completados | 192/192 |
| PASS | 2 |
| FAIL | 4 |
| ABSTAIN | 186 |
| Máximo tokens | 35 |

Suitability:

| Métrica | Resultado |
|---|---:|
| Observaciones | 64 |
| XGrammar completadas | 64/64 |
| Casos observation×context | 768 |
| PASS | 4 |
| FAIL | 4 |
| ABSTAIN | 760 |
| PASS exteriores | 0 |
| Máximo tokens | 22 |

Generación:

- budget 96;
- máximo observado 35;
- reserva 61 tokens;
- cinco adversariales ERROR;
- CUDA false;
- pesos no cargados;
- red 0.

No es necesario modificar el budget D115.

## 9. Fixture ciega

Materializador:

`scripts/prepare_d1151_semantic_fixture.py`

Artefacto:

```text
/tmp/opencode/d1151-semantic-fixture-v1/
fixture_id d1151-fixture-sha256-ad725fd6a4f7d54172be575dda4daa9e85d9043334cdfdd000a1c451bf8afe07
fixture SHA-256 08bdb718ac849e6eeffc2587ba86f4e13a112bb09c14a7b9be8bff4f04b20805
```

Contiene:

- 50 imágenes únicas;
- 27 asociaciones STRICT_INTERIOR;
- 23 PROXY_EXTERIOR;
- refs opacas;
- contextos categóricos;
- cero labels, GT, query, identidad geográfica, coordenadas, rank o score.

## 10. Estrategia de campaña

Una carga, dos grammars compiladas:

1. 50 calls relevance, una por SHA.
2. 27 calls suitability, solo interiores.
3. 23 exteriores → ABSTAIN host sin llamada GPU.

Total:

```text
77 calls físicas máximas
```

Worker:

`scripts/run_d1151_semantic_gpu_worker.py`

Wrapper:

`scripts/run_d1151_xgrammar_semantic_gpu_worker.py`

El wrapper reutiliza preflight de cache D114.4 y preflight semántico D115.1,
repite probes, verifica XGrammar/bindings y confirma CUDA false antes de delegar.
El `runtime-check-only` pasó sin pesos ni GPU.

## 11. Request final

`config/d1151_semantic_evaluators_gpu.request.json`

Estado:

```text
pending_explicit_authorization
approved = false
gpu_authorized = false
```

Identidades hash-bound:

- fixture, policy y ambos schemas;
- schema/context/prediction association-aware;
- prompts;
- contract y worker core;
- worker y wrapper;
- preflights D114.4 y D115.1;
- imagen/modelo/revisión.

Presupuesto:

| Recurso | Presupuesto |
|---|---:|
| Cargas | 1 |
| Relevance calls | 50 |
| Suitability calls | 27 |
| Total máximo | 77 |
| Tokens/call | 96 |
| Retries | 0 |
| Tiempo central estimado | ~323 s |
| Techo | 480 s |
| CUDA estimada | 18,19 GB |
| Red | 0 B |

## 12. Aceptación y parada

### Aceptación técnica

- 77 outputs terminales;
- 0 invalid, 0 retries;
- raw/diagnostic/observation/prediction/commit completos;
- labels ocultas hasta commit;
- relevance y representativeness evaluadas separadamente;
- exterior abstiene sin GPU;
- cero alimentación automática D112.

### Aceptación visual development

- false-pass count 0 sobre negativas definitivas de cada dimensión;
- unresolved no puede PASS;
- reportar PASS precision, false-fail, abstención y grupos SHA/secuencia;
- cualquier denominador negativo pequeño queda inconcluso;
- no promoción automática.

D111 solo tiene una negativa relevance y doce negativas de representativeness;
por ello relevance será diagnóstico técnico, no validación fuerte aunque FP=0.

### Parada

- mismatch identidad/preflight/cache;
- contexto prohibido;
- primer retry/reparación;
- persistencia fallida;
- más de dos ERROR en primeras diez calls por dimensión;
- presión GPU/RAM o proceso ajeno;
- labels/GT/rank/query accesibles;
- contrato sistemáticamente inválido.

Failure → mantener 0/18 y fallback, no recalibrar indefinidamente.

## 13. Pruebas

Cubren:

- mapping exhaustivo 192 y 768 casos;
- exteriores nunca PASS;
- strict parser y adversariales;
- contextos geográficos/rank/GT rechazados;
- prompts sin inferencia geográfica;
- cache relevance image-only;
- cache suitability association-aware;
- provenance candidate_context/geometry true solo en contrato separado;
- persistencia terminal de ambas dimensiones;
- fixture 50+27 exacta y sin fuga;
- request pendiente, límites e identidades;
- worker sin selector/backend y wrapper fail-fast;
- runtime-check cache/XGrammar/CUDA false.

## 14. Limitaciones

- D111 development, un revisor y muy desbalanceado.
- Relevance tiene una sola negativa definitiva.
- Suitability no prueba contenido de celda; solo utilidad condicionada.
- Exteriores permanecen ABSTAIN y reducen cobertura.
- Association mode/geometry son host facts, no evidencia visual.
- No validación independiente.
- No selector/questioner/ranking/geografía evaluados.

## 15. Decisión

```text
GO_FOR_GPU_AUTHORIZATION
```

El diseño, contratos, mappings, cache identities, fixture, budget y preflights
están listos para una única campaña development de 77 calls. Esta decisión no
autoriza GPU ni implica promoción.

Camino posterior, solo tras autorización y evaluación:

1. inferencia semántica;
2. commit y apertura de labels;
3. evaluación por dimensión;
4. S2-A offline;
5. comparación S0/S2-H/S2-A;
6. integración controlada y disabled-by-default;
7. DQ-Pilot.

No se ejecuta ninguna fase posterior automáticamente.
