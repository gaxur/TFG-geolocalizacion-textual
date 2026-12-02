# DQ-DEV.6.29: preparación del runtime visual V8 de FreeText-v1

## 1. Decisión

```text
VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION
```

El perfil runtime, builder de contexto por ronda, invocador Worker V10,
validate-only end-to-end y solicitud de autorización pendiente están preparados.
Esta decisión expresa readiness técnica para solicitar autorización; no autoriza
GPU, modelos, respuestas humanas o E1.

## 2. Flujo preparado

```mermaid
flowchart TD
    D[Descripción original ES] --> QT[Qwen3-8B textual]
    QT --> CT[CT2L exhaustivo, 253]
    CT --> FR[Ranking completo persistido]
    CT --> B[VisualContextBuilderV8]
    C[Catálogo candidato-proxy congelado] --> B
    F[F3/OSM proyectado] --> B
    B --> P[Panel visual separado + auditoría]
    P --> A[VisualV8QuestionPolicyAdapter]
    A --> I[WorkerV10Invoker]
    I --> W[Worker V10 / XGrammar / raw-first]
    W -->|ASK| H[Pregunta literal al usuario]
    W -->|STOP| S[Fin válido]
    W -->|ABSTAIN| S
    W -->|ERROR| E[Fallo técnico]
    H --> R[Respuesta libre]
    R --> QT
    R -->|tercera respuesta| E3[Qwen textual + CT2L final E3]
```

El ranking completo nunca se sustituye por el panel visual. La ausencia de proxy
no elimina candidatos ni modifica ranks/scores.

## 3. Perfil runtime

```text
/tmp/opencode/dq-dev629-visual-v8-runtime-v1/runtime-profile.json
SHA-256 308b1c3e8f36f231081b93774ffaee01b170a59b1faf911d487bf2a0fc7d3bb7
```

Identifica:

- Policy V8 `3b259666...e4a73`;
- Support V10 `f2c000b4...faa57`;
- Worker V10 `3a255be5...d95546`;
- `QuestionPolicyPort` DQ-DEV.6.28;
- modelo `Qwen/Qwen3-VL-8B-Instruct`;
- revisión `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`;
- snapshot `c6546ea3...7abe`;
- prompt `dialoguevpr-qwen3-vl-visual-grounding-v8`;
- schema mínimo V6;
- XGrammar 0.2.1 y mounts read-only;
- BF16, SDPA, `do_sample=false`, 512 tokens y cero retries;
- Docker F511 y policy de caché `dq66-*`;
- catálogo Mapillary y proyección F3;
- selección máxima de cuatro candidatos por ronda;
- raw destination y revisión perceptual independiente.

El perfil declara:

```text
enabled_by_default false
legacy_selector_remains_default true
```

No se modificaron `main.py`, Compose, frontend o D098.

## 4. Catálogo visual

```text
evidence-catalogue.json
SHA-256 6d5e5f58f530a73c430621adc98a9599c6a1a13b81bf83e2f5017b9418581832

f3-features.json
SHA-256 185c172046f6d342f2ae6d44edeedfa436882d40f5a81e27b9b93a8d2007507c
```

El catálogo contiene 12 candidatos distintos con proxy congelado y cache
verificado. Procede de H28/H29/H31/H33/H36/H37 y solo puede usarse como
development/integración, no confirmación independiente.

Cobertura congelada por consulta:

| Consulta | Proxies elegibles distintos |
|---|---:|
| H28 | 4 |
| H29 | 3 |
| H31 | 2 |
| H33 | 4 |
| H36 | 3 |
| H37 | 2 |

```text
coverage.json
SHA-256 2846ad98e03fbd73a79530693ee1b8d9162961466dc70f6ed72722adf54bb6a2
```

La cobertura es escasa frente al universo 253. Esta limitación no se oculta.

## 5. Builder por ronda

`VisualContextBuilderV8` recibe descripción original, historial literal, ranking
actual E0/E1/E2 y presupuesto restante.

Algoritmo determinista:

1. valida exactamente 253 candidatos y ranks 1–253;
2. recorre el ranking actual en su orden efectivo;
3. busca cobertura en el catálogo congelado;
4. valida bytes, geometría, SHA y secuencia;
5. selecciona hasta cuatro proxies distintos;
6. crea aliases C/I/O y evidencia F3 sin claims de visibilidad;
7. registra todos los candidatos considerados y razones;
8. genera contexto, schema y prompt V8 content-addressed.

Razones auditadas incluyen:

```text
no_visual_catalogue_entry
cache_integrity_failure
duplicate_image_bytes
duplicate_sequence
geometry_not_eligible
panel_capacity_reached
```

El builder no usa GT, referencias, píxeles para seleccionar o outputs VLM. Los
scores CT2L solo forman parte del orden de ranking ya producido; no se recalibran.
El panel se reconstruye en cada ronda y registra el stage, evitando reutilización
silenciosa del panel anterior.

## 6. Invocador Worker V10

`WorkerV10Invoker` materializa por ronda:

```text
context.json
aliases.json
decision-schema.json
cache-manifest.json
selection-audit.json
request.json
profile.json
authorization.request.json
```

Cada paquete está ligado por hashes a ranking, prompt, contexto, imágenes, policy,
worker y perfil.

En DQ-DEV.6.29:

- `command(execute=True)` lanza `PermissionError` antes de subprocess;
- solo se permite `--validate-only`;
- `maximum_calls=0` y `maximum_model_loads=0`;
- no existe retry ni fallback;
- el host no reescribe preguntas.

Clasificación futura:

| Resultado Worker V10 | Puerto común |
|---|---|
| ASK válido | ASK |
| STOP válido | STOP |
| ABSTAIN válido | ABSTAIN |
| Infraestructura/subprocess | ERROR técnico |
| Fallo model load/generation | ERROR técnico |
| Raw persistido pero inválido | ERROR con failure V10 |

Raw-first pertenece a Worker V10 y el invocador conserva su lineage.

## 7. Integración FreeText-v1

La factory opcional de DQ-DEV.6.28 permite inyectar builder+invocador sin cambiar
el motor. Por defecto sigue `None` y se usa el selector F3 legacy.

Los tests CPU cubren:

- E0/E1/E2 con ranking y panel cambiantes;
- tres preguntas y respuestas libres;
- negaciones, incertidumbre y corrección;
- E3 final sin cuarta pregunta;
- STOP/ABSTAIN sin respuesta inventada;
- ERROR distinto de abstención;
- persistencia y recuperación;
- 253 candidatos intactos;
- candidatos sin cobertura auditados;
- compatibilidad legacy.

## 8. Validate-only end-to-end

```text
/tmp/opencode/dq-dev629-visual-v8-runtime-validation-v1/validation.json
SHA-256 cc4c48487a439fac37583bb43be89d71ba3ad954ee8db6d13eb501d9fbf3192a
```

Recorrido validado:

```text
FreeText E0
→ Qwen textual fixture
→ ranking CT2L H28 congelado de 253
→ builder real
→ paquete hash-bound
→ Worker V10 real --validate-only
→ ABSTAIN técnico VALIDATE_ONLY_NO_MODEL_DECISION
```

Resultado:

```text
status PASS
qwen_fixture_calls 1
ct2l_fixture_calls 1
visual_validate_calls 1
models_loaded 0
physical_inferences 0
generated_tokens 0
gpu_used false
authorization_consumed false
output_created false
```

El ABSTAIN de validate-only no es una decisión científica del modelo ni se usará
como resultado experimental.

## 9. Solicitud de autorización

```text
/tmp/opencode/dq-dev629-visual-v8-runtime-v1/authorization.request.json
SHA-256 80f56d1adfcb1155719a2eab438562649aade7fa271caa8f19074502f17420e3
```

Valores efectivos:

```text
status PENDING_NEW_EXPLICIT_AUTHORIZATION
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
automatic_retries 0
fallback_permitted false
runtime_activation_permitted false
```

No reutiliza autorizaciones históricas.

Presupuesto futuro declarado, pero no autorizado:

```text
máximo 3 llamadas/cargas visuales por sesión
máximo 4 Qwen textuales
máximo 4 CT2L
512 tokens por llamada visual
```

Estimación, no autorización, basada en DQ-DEV.6.23:

```text
memoria GPU visual observada: 17.884–18.468 MiB
carga visual observada: 92.994,53–99.339,58 ms
```

## 10. Criterios de parada y revisión

Criterios preparados:

- STOP del modelo;
- ABSTAIN del modelo;
- ERROR técnico;
- máximo tres preguntas;
- cobertura visual insuficiente;
- divergencia de identidad/autorización.

Los ASK futuros requieren revisión perceptual independiente ciega antes de
presentarse en un diálogo development autorizado. El destino futuro de raws está
declarado, pero no creado.

## 11. Identidades de implementación

| Archivo | SHA-256 |
|---|---|
| `src/tfg_phase0/visual_question_runtime_v8.py` | `aa5a12acaab2d192b14d2770e77f18ca57b8c77fe83d57c1775770e80e0fb52c` |
| `scripts/prepare_dq_dev629_visual_runtime.py` | `92a53057b0e5848ffdabdeae2b218c7b98e36c98a133c300e681e0f288f60986` |
| `scripts/validate_dq_dev629_visual_runtime.py` | `2034077a888b914ca902d3ca11dabe2a8c27885c948d7e42bee6e2a3bcf51427` |
| `scripts/finalize_dq_dev629_visual_runtime.py` | `e6f48f3673223970b41ed39f90df2e45fd9076628203eb99c73177f01c2d5b9e` |
| `tests/test_dq_dev629_visual_runtime.py` | `012f22a092b541d105333d710a7233b564da02f094e0f0edf6a53360838608da` |

Manifest final:

```text
/tmp/opencode/dq-dev629-visual-v8-runtime-final-manifest-v2.json
SHA-256 227095329cfde966b335c6a3c43d56633c6e254055a1fffc8c66cb3ee48c7c3a
```

## 12. Pruebas

La suite focal DQ-DEV.6.27–6.29 pasó con 35 tests. La suite pertinente ampliada:

```text
315 passed
1 warning deprecación Starlette TestClient
py_compile PASS
git diff --check PASS
```

Ningún test ejecutó modelos reales o GPU.

## 13. Bloqueos y límites

- La cobertura es 12 candidatos del universo 253, no una galería visual completa.
- H28-H37 es development y contribuyó al diseño V8; no confirma generalización.
- H38-H61 sigue sellado.
- El validate-only E0 usa Qwen/CT2L fixtures, no mide latencia o calidad real.
- Falta un launcher Docker FreeText completo que coordine modelos secuenciales bajo
  una autorización futura.
- Falta revisión de recursos actual antes de cualquier llamada.
- Falta autorización de respuestas humanas y campaña development.
- La cohorte independiente sigue bloqueada.

## 14. Preservación

- runtime real no activado;
- selector F3 legacy por defecto;
- V7 y resultados perceptuales intactos;
- DQ-Pilot no implementado;
- comparación experimental no iniciada;
- Verificador OSM y reranker Top-N intactos;
- GT no usado;
- H38-H61 no abierto;
- cero GPU, modelos e inferencias;
- sin commit, push, PR o merge.

## 15. Siguiente paso

La preparación técnica permite solicitar una autorización nueva y específica para
una ejecución development limitada. Antes de cualquier inferencia se requiere:

1. decidir consultas y rondas development exactas;
2. crear presupuesto no cero nuevo;
3. materializar autorización aprobada ligada al manifest final;
4. ejecutar preflight actual de recursos/F511;
5. autorizar por separado respuestas humanas;
6. preservar cero retries y raw-first;
7. detenerse tras el alcance autorizado.

DQ-DEV.6.29 se detiene aquí.
