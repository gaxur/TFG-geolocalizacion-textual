# DQ-DEV.6.19: integración V7 y preparación de cohorte H28-H37

## 1. Decisión

```text
VISUAL_V7_BLOCKED_BY_RANKING_PREPARATION
```

La policy de contestabilidad V7 quedó integrada en un worker V9 explícito y
verificada mediante seam CPU y Docker F511 `validate-only`. No se ejecutaron
inferencias Qwen3-VL, cargas de modelo, CT2L, Qwen textual, E1 o DQ-Pilot.

La cohorte visual futura no puede congelarse todavía: no existen rankings
completos de 253 candidatos para H28-H37. Se preparó una solicitud CT2L separada,
pendiente y no aprobada, para seis consultas predeclaradas.

## 2. Arquitectura V7 integrada

```mermaid
flowchart LR
    R[Rankings 253 congelados] --> C[Selección metadata/geometry/cache]
    C --> V[Qwen3-VL Worker V9]
    V --> P[Persistencia raw primero]
    P --> S[Schema + grounding V6]
    S --> A[Contestabilidad V7]
    A --> M[Materialización lossless]
    M --> Q[Revisión perceptual independiente]
```

Componentes:

- `research/dialoguevpr_visual_answerability_v7.py`;
- `research/dialoguevpr_visual_worker_v9.py`;
- `scripts/qwen3_vl_visual_question_worker_v9.py`;
- seam CPU V9;
- launcher Docker V9 validate-only explícito.

No se modifica Worker V8 ni los resultados H26/H27.

## 3. Cambios respecto a V6

El schema mínimo permanece:

- ASK: acción, pregunta, evidencia anidada;
- STOP/ABSTAIN: acción y razón.

V7 añade únicamente:

- prompt que aclara que el usuario puede desconocer su ubicación;
- preferencia por observación y memoria del entorno;
- gate de conocimiento geográfico externo;
- señal temporal/infraestructura estable;
- interpretación no excluyente de respuestas negativas;
- revisión perceptual obligatoria para discriminación/observabilidad.

No reintroduce type, scope, relation candidate o justification. No reescribe ni
repara preguntas.

## 4. Worker V9

Worker y finalizador son explícitos, sin wrappers dinámicos:

```text
research/dialoguevpr_visual_worker_v9.py
SHA-256 b05fc7315b2d4f678810d3b60fa6e842c9a025783267ed30fe75f86389c8bbd7

scripts/qwen3_vl_visual_question_worker_v9.py
SHA-256 5c9a561e3ec45ff4a769c9d6eebf0ffbbc020e9cc464a4ae65909621d4036eb7
```

Recorrido:

```text
decode → raw durable → JSON/schema → grounding V6 → contestabilidad V7
→ materialización → sidecar → response → telemetry → commit
```

Un fallo de contestabilidad conserva raw y publica failure sin fallback/retry.

## 5. Seam CPU V9

```text
/tmp/opencode/dq-dev619-v9-post-generation-seam-v2/
```

Una fixture observacional válida completó ASK y produjo raw, sidecar, response,
telemetry y commit. Fixtures de ubicación externa, objeto móvil y relación proxy
fallan después de persistir raw.

```text
commit SHA 6a6393a86b76a8d0a5e22980011d6012afdf949dedaf747a19312da0d95822fc
```

H27 se usa solo como transporte de archivos ya congelados para verificar código;
no pertenece a la cohorte V7 ni se usa para seleccionar parámetros.

## 6. Auditoría de rankings

No existen rankings exhaustivos de 253 candidatos para H28-H37 bajo las raíces
operativas preparadas.

Existen artefactos históricos Top-50/Top-100 de campañas Mapillary/OSM. No son
compatibles como sustituto porque:

- truncan el universo;
- incluyen brazos/rerankings históricos;
- no son A0/R0 exhaustivo V7;
- cambiarían presupuesto y comparabilidad.

El protocolo fija:

```text
historical_top100_acceptable_substitute=false
```

## 7. IDs predeclarados

```text
H28, H29, H31, H33, H36, H37
```

H26/H27 quedan prohibidos. H30/H32/H34/H35 no aparecen en la cohorte DQ-DEV.5.9
disponible y no se incorporan retrospectivamente.

Cada consulta tiene plan y solicitud CT2L pending previos, candidate universe de
253 y call ID congelado. No se seleccionó por facilidad, imágenes o futuras
preguntas.

## 8. Plan de rankings

```text
/tmp/opencode/dq-dev619-v7-readiness-v4/ranking-plan.json
SHA-256 a80a4302e0da97dcf2d3f42e8b6d98b9192ba63d0cb5dfde415123be7108cd2c
```

Presupuesto futuro separado:

```text
queries/calls          6/6
maximum model loads   6
calls per query        1
automatic retries      0
batching               false
```

Salida requerida por consulta:

- 253 candidatos;
- similitud coseno original;
- galería `madrid-50m`;
- publicación atómica/no-clobber;
- hashes y tiempos;
- cero GT/referencias/H38-H61/VLM.

La solicitud permanece:

```text
/tmp/opencode/dq-dev619-v7-readiness-v4/ranking-authorization.request.json
SHA-256 67d915442bab83d28ef5420918b2fa8fc85e042360fce01afb3c0955290106c2
status=PENDING_EXPLICIT_CT2L_AUTHORIZATION
approved=false
gpu_authorized=false
```

No se ejecutó CT2L porque requiere autorización GPU separada.

## 9. Selección de cohorte futura

Se aplicará solo después de congelar los seis rankings:

- ranking completo e íntegro;
- mínimo dos imágenes cacheadas;
- mínimo dos asociaciones `spatially_unique`;
- geometría elegible;
- SHA y secuencias distintos;
- quality metadata ≥ 0,5;
- integridad de cache;
- cero GT, referencias, píxeles u outputs VLM.

Las únicas exclusiones permitidas son dependencias objetivas. No se selecciona por
dificultad de pregunta o resultado esperado.

El denominador será los seis IDs predeclarados, incluidos fallos/exclusiones.

## 10. Protocolo de evaluación

Fases separadas:

```text
R: rankings CT2L con autorización propia
C: congelación de cohorte sin GT
V: una inferencia visual por caso seleccionado
P: revisión perceptual independiente
```

V requiere autorización futura distinta de R.

Métricas:

- ASK/STOP/ABSTAIN/fallo;
- ASK estructuralmente válido;
- ASK semánticamente seguro;
- ASK contestable;
- ASK potencialmente discriminativo;
- temporal-only ASK;
- grounding correcto;
- latencias.

No se fija tasa mínima ASK ni se afirma Recall@K.

## 11. Recursos y autorizaciones

Fase actual:

```text
GPU inferences 0
model loads    0
CT2L calls     0
```

La preparación de rankings requiere:

1. aprobación humana explícita de la solicitud CT2L;
2. stable-swap-v2 actual;
3. Atlas detenido y cero compute;
4. seis outputs nuevos/ausentes;
5. una llamada por autorización/caso, cero retries.

No se ejecuta automáticamente.

## 12. Identidades finales

Raíz:

```text
/tmp/opencode/dq-dev619-v7-readiness-v4/
```

| Artefacto | SHA-256 |
|---|---|
| Policy V7 | `8446dae2d77d3e62c7d7b9788b8e165d918090fbddccc4ec5d58ed7f75fb1b52` |
| Worker support V9 | `b05fc7315b2d4f678810d3b60fa6e842c9a025783267ed30fe75f86389c8bbd7` |
| Worker V9 | `5c9a561e3ec45ff4a769c9d6eebf0ffbbc020e9cc464a4ae65909621d4036eb7` |
| Seam V9 | `127c5d6decdca8be6d0761a86c6aba23b5baad00e2e2f913ed48c6702c05a98e` |
| Container validate | `61543ce74e4d3b1d082ae3ce825fe3b86ead6cde1c796c6f2285f826e3bf07f3` |
| Launcher validate | `27159e3b6931f62ed228c30a9c4f8e5c0faa3f777a96315ecc81b924ede2046a` |
| Manifest | `ada9a17560f847177406cbc56f824d2c0b7a0ffd4d4ebddddb025b6ca62f2cb0` |
| Protocolo | `ddb1fd6be9d0a82879585b09202231c918d94199915838481c92ffc38de05161` |
| Cohort plan | `b9828a9f879643786b0a856b69502f087c3b844f139daee57fc5847e38a6597b` |
| Metrics | `c4c41cd6cb59f19a0acb2ab303d99f109f0ed5f078af5ba9d4d1216f61525dbe` |

Las raíces v1-v3 generadas durante checks quedan superseded; v4 es final.

## 13. Docker validate-only

La fixture de transporte H27, explícitamente excluida de evaluación, verificó la
integración V9 dentro de F511:

```text
/tmp/opencode/dq-dev619-v9-validate-v2/supervisor.json
SHA-256 3b4a983f9e32dc51a523a348526d66b741bbaf67f10f230148b5bb1c993a32e0
VALIDATION_PASS
model loads 0
physical inferences 0
CUDA initialized false
```

El launcher rechaza modo execute.

## 14. Tests

```text
52 tests CPU PASS
py_compile PASS
git diff --check PASS
GPU/model loads/inferences 0
```

Cubren gate V7, Worker V9, seam end-to-end, persistencia raw, protocolo de
rankings, selección objetiva, solicitud pending, STOP/ABSTAIN y regresiones V6.

## 15. Preservación

- H26/H27 intactos y fuera de cohorte V7;
- Worker V8 y outputs históricos intactos;
- D098 intacto y Atlas detenido;
- H38-H61 sellado;
- cero GT, CT2L, Qwen visual/textual, DQ-Pilot, E1 o respuestas humanas;
- no commits, push, PR o merges.

## 16. Decisión final

```text
VISUAL_V7_BLOCKED_BY_RANKING_PREPARATION
```

La integración V7 está verificada. El siguiente paso es una autorización CT2L
separada para materializar seis rankings exhaustivos. Solo después puede
congelarse la cohorte visual y prepararse autorización Qwen3-VL.
