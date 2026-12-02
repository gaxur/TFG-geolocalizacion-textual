# DQ-DEV.6.2: generador visual DialogueVPR con Qwen3-VL

## 1. Decisión

```text
VISUAL_DIALOGUEVPR_IMPLEMENTED_READY_FOR_PILOT
```

Se implementa una política de preguntas visuales separada:

```text
dialoguevpr_qwen3_vl_visual_questions_v1
```

Qwen3-VL-8B decide realmente ASK/STOP, selecciona el par de candidatos, las
imágenes, las evidencias OSM y formula el núcleo de la pregunta. El host no
preselecciona una familia semántica ni reescribe el contenido; solo valida
estructura, grounding, leaks y repetición, y añade una cláusula fija de
incertidumbre.

La implementación no está activa en Atlas/D098. El piloto H26 queda preparado y
pendiente de autorización GPU. No se ejecutó Qwen3-VL, Qwen3-8B o CT2L en esta
fase.

## 2. Arquitectura anterior

La trayectoria H26 real usa:

```text
Qwen3-8B textual
→ CT2L exhaustivo
→ selector determinista Top-20 + OSM/F3
→ pregunta plantilla
```

La extensión visual previa (`interactive_dialogue_visual.py` y
`dialogue_visual_evidence.py`) se ejecuta después de una pregunta determinista y
solo clasifica un claim como supported/contradicted/unverifiable. No elige ni
formula la pregunta y no puede modificar consulta/ranking.

Las campañas Atlas/Qwen3-VL H26–H37 son rerankers separados. Tampoco son
generadores de preguntas.

## 3. Nueva arquitectura

```mermaid
flowchart LR
    ES[Descripción y transcript literal ES] --> QT[Qwen3-8B textual]
    QT --> CT[CT2L exhaustivo 253]
    CT --> SEL[Selector de evidencias Mapillary/OSM sin GT]
    SEL --> VLM[Qwen3-VL-8B questioner]
    VLM --> DEC{ASK o STOP}
    DEC -->|ASK| Q[Pregunta visual libre + cláusula host]
    Q --> H[Respuesta humana literal]
    H --> ES
    DEC -->|STOP| S[Abstención explícita]
```

Después de la tercera respuesta se ejecuta la actualización textual/CT2L final
E3 y se cierra sin formular una cuarta pregunta.

## 4. Componentes reutilizados

| Necesidad | Reutilización |
|---|---|
| Ranking CT2L | Supervisor V3 y universo 253 ya validados |
| Texto iterativo | Transcript/respuestas literales FreeText |
| Selección inicial de panel | `select_diverse_candidates` y geometría Mapillary |
| Asociación cámara-celda | `camera_candidate_spatial.py` |
| Aliases compactos | D105 |
| ASK/STOP y cláusula host | D106 |
| Prompt de entorno del usuario | D109 V1 |
| Telemetría/XGrammar | D104–D106 |
| Modelo visual | Qwen/Qwen3-VL-8B-Instruct congelado |
| Publicación | Artefactos atómicos y hashes existentes |

No se reutilizan como questioner:

- `select_question_intent` determinista;
- verificadores post-pregunta;
- D107/D107.1 como selector online;
- rerankers Atlas/Mapillary;
- claims visuales como respuestas humanas.

## 5. Policy visual

Módulo:

```text
research/dialoguevpr_qwen3_vl_visual_questions_v1.py
SHA-256 34127846d8e08dc2bbd66c15af0ff8c79fa27065c272fb280baa5bf6589f02bd
```

### Entrada

- descripción original;
- texto efectivo/transcript;
- historial de preguntas y respuestas literales;
- hash del ranking CT2L actualizado;
- cuatro candidatos relevantes;
- imágenes Mapillary autorizadas/cacheadas;
- asociaciones geométricas;
- evidencias OSM/F3 como aliases;
- presupuesto máximo de tres preguntas.

Ranks, scores, coordenadas e IDs reales se conservan en contexto host para
trazabilidad, pero no se incluyen en el prompt VLM.

### Salida

ASK:

```json
{
  "action": "ASK",
  "question": "¿...?",
  "question_type": "visual_attribute",
  "candidates": ["C1", "C3"],
  "images": ["I1", "I3"],
  "osm_evidence": ["O1"],
  "justification": "..."
}
```

STOP:

```json
{
  "action": "STOP",
  "reason": "NO_SAFE_DISCRIMINATIVE_FEATURE",
  "justification": "..."
}
```

La salida normalizada registra:

- pregunta y tipo;
- candidates/images/OSM usados;
- justificación;
- modelo, prompt y hashes;
- origen `qwen3_vl_visual`;
- abstención `vlm_model_abstention`;
- fallo `technical_failure`;
- fallback `deterministic_fallback`, solo si una policy lo habilita.

En el brazo experimental principal el fallback determinista está deshabilitado.
Una pregunta determinista nunca se atribuye al VLM.

## 6. Selección de evidencias

Módulo:

```text
research/dialoguevpr_visual_evidence_v1.py
SHA-256 789d54c2fe36e308e158d5de45a0991ec85cba65eba798a7ee2cfc32955e03a1
```

Política piloto:

- panel derivado del ranking A3/E0, no de A0;
- Top-3 protegidos + un candidato espacialmente diverso;
- máximo una imagen por candidato;
- asociaciones `camera_inside_candidate` o
  `camera_outside_view_compatible`;
- `spatially_unique` obligatorio;
- `quality_score >= 0.5` metadata-only;
- SHA/cache íntegros;
- secuencias e image bytes distintos;
- features F3 ambiguas excluidas;
- cero GT, referencias, píxeles o outputs VLM durante selección.

La compatibilidad geométrica no se presenta como visibilidad. Las limitaciones
de FOV hipotético y precisión de cámara permanecen en contexto.

El selector no elimina ni reordena candidatos CT2L.

## 7. Prompt

Versión:

```text
dialoguevpr-qwen3-vl-visual-question-v1
```

El prompt indica que:

- Mapillary es evidencia proxy, no la vista del usuario;
- no ver algo no demuestra ausencia;
- el modelo decide qué incertidumbre visual resolver;
- ASK debe elegir exactamente dos candidatos e imágenes asociadas;
- la pregunta debe ser observable/recordable in situ;
- no puede revelar fotos, cámaras, paneles, aliases, IDs, coordenadas, orden
  interno o puntuaciones;
- no puede presuponer que un elemento existe o debe verse;
- debe usar STOP ante cobertura/calidad/ambigüedad insuficiente;
- no debe generar la cláusula de incertidumbre.

El host añade únicamente:

```text
Si no lo sabes o no puedes comprobarlo, indícalo.
```

No realiza reparación semántica.

## 8. Flujo iterativo

Módulo:

```text
research/dialoguevpr_visual_iterative_v1.py
SHA-256 9cf41cd287a579375e56731a1c30484790dded2d7533c9c0537c6881eccaf986
```

El orquestador usa dos puertos externos:

- `TextRetrievalPort`: Qwen3-8B textual + CT2L exhaustivo;
- `VisualContextPort`: evidencia visual/OSM para el ranking actual.

Conserva por separado:

- descripción original;
- respuestas literales y hashes;
- textos ingleses;
- rankings y hashes;
- contextos/paneles visuales;
- decisiones/preguntas VLM;
- procedencia del modelo.

No usa el parser semántico H26. Cada respuesta literal se pasa al siguiente
update textual/CT2L. Máximo tres preguntas y ranking final después de la tercera
respuesta.

## 9. Interfaz futura DQ-Pilot

Frontera backend, no activada:

```text
backend/atlas_api/visual_question_policy.py
SHA-256 f1140973002e269f1cc39ab8e7053b32880eee85814f21848f7b1724e770cee6
```

`QuestionPolicyPort.select(...)` permite que una futura policy DQ-Pilot produzca
el mismo contrato público:

```text
ask | abstained | failed
question
question_origin
question_type
candidate/image/OSM refs
fallback metadata
```

Qwen3-VL y DQ-Pilot compartirán CT2L, inputs, máximo de preguntas, respuestas
libres y métricas, pero producirán preguntas/respuestas propias.

DQ-Pilot no se implementa en DQ-DEV.6.2.

## 10. Worker GPU preparado

```text
scripts/qwen3_vl_visual_question_worker_v1.py
SHA-256 77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2
```

Reutiliza:

- Qwen3-VL-8B revisión `0c351dd...`;
- BF16 + SDPA;
- XGrammar;
- telemetría D104;
- lifecycle D106;
- una call, cero retries;
- local-files-only;
- request/profile/auth hash-bound;
- cache e imágenes verificadas.

Modelo:

```text
Qwen/Qwen3-VL-8B-Instruct
snapshot SHA c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe
```

No se ejecutó inferencia.

## 11. Integración backend/frontend

La policy no está registrada en `backend/atlas_api/main.py` ni activa en D098.

Se añade únicamente:

- puerto/decisión pública backend;
- validador frontend de `question_origin`;
- distinción VLM/abstención/fallo/fallback.

Frontend:

```text
frontend/src/dialogue-development.js
```

Orígenes permitidos:

```text
qwen3_vl_visual
vlm_model_abstention
technical_failure
deterministic_fallback
```

D098 conserva `vlm_permitted=false`. Atlas sigue detenido.

## 12. Piloto H26

Raíz:

```text
/tmp/opencode/dq-dev62-h26-visual-pilot-v1/
```

El piloto usa A3/E0 histórico:

```text
ranking SHA 00b79c9e8b09026629d1b58dc5074a47b95261ab83b1814acb8270081059f7fe
state SHA   aad78b6cd036ff2aeeee8d73262a853db60528e319273dd23787508c6b9a3f60
```

No usa el panel D109/A0, que fue detectado como incompatible con el flujo
Qwen3-8B→CT2L A3/E0.

Panel nuevo:

- cuatro candidatos A3/E0;
- cuatro imágenes cacheadas;
- cuatro secuencias distintas;
- asociaciones espacialmente únicas;
- quality score metadata 0.675–0.879;
- geometría inside/proxy compatible;
- OSM aliases commercial/intersection;
- cero referencias/GT/H38–H61;
- cero respuestas H26 reutilizadas.

Identidades:

```text
panel SHA       7a0c2863a069ee5429283ad9b203be9a6a0c466e44b34adae5a8a3090d86e515
context SHA     a6a90385d6e772735f087f215b793aeeaa0ee5528577862719e9f4450b880da9
aliases SHA     6bd4d5704e5360450516b950adab6704896698bdd4443b19f3fd4aa9e98576c1
schema SHA      791e97baa89cadae2c3fb550fa2e1ede72523f863fd156ae35172da4c03a8035
request SHA     ef17f8f890361cf9951bfe6594470b866ba5fc56ea9b98259bdaaabadcd55807
profile SHA     0d5e293f1adfe7dd7334a132ca941e037c2f3ec91e459e99343422995f0388c1
plan SHA        ae0d5cbe1775c7debc0d47ca18175ca905d448e15924ff8b7941ace6061f406a
authorization request SHA 5de3f38c10612728eade2eea84146b909b2d59ca7ad9a33bc28371105aed4bd7
```

Estado:

```text
PREPARED_NOT_AUTHORIZED
profile PENDING_OPERATOR_AUTHORIZATION
approved false
gpu_inference_permitted false
inferences_executed 0
```

`--validate-only` pasó verificando profile/request/context/aliases/schema/cache e
imágenes:

```text
VALIDATION_PASS
gpu_used false
torch_imported false
models_loaded false
```

## 13. Tests

La suite CPU cubre:

- selección reproducible y no-GT;
- cobertura/ambigüedad/secuencias/calidad;
- autonomía VLM para elegir pair/tipo/pregunta/refs;
- ASK, STOP, technical failure y fallback explícito;
- prohibición de leaks;
- repetición;
- H38–H61;
- una call/cero retries;
- ranking inmutable;
- transcript literal y nueva recuperación tras respuesta;
- tres preguntas y ranking final;
- import isolation sin Torch/Transformers;
- profile/piloto/hash/validate-only;
- backend/frontend source metadata;
- regresiones D105/D106/D109.

```text
52 tests Python visuales: PASS
59 tests frontend: 58 PASS, 1 SKIP
py_compile: PASS
git diff --check: PASS
```

## 14. Limitaciones

1. Mapillary sigue siendo evidencia proxy; asociación no demuestra visibilidad.
2. `quality_score` metadata no sustituye quality gate visual humano/modelo.
3. El selector piloto usa píxeles solo en la futura inferencia, nunca en selección.
4. No existe pHash nuevo para este panel; se exige SHA y secuencia distinta, pero
   near-duplicate perceptual sigue como riesgo.
5. La validación host es estructural/grounding; no prueba que la pregunta sea
   verdaderamente discriminativa o respondible.
6. D107/D109 blind review debe evaluar outputs del piloto posteriormente, no
   seleccionar preguntas online.
7. No se comparó contra DQ-Pilot y H26–H37 sigue siendo development.
8. La policy no está desplegada ni activa en frontend/backend.

## 15. Próximo paso exacto

1. Revisar profile/panel H26 y riesgos de asociación proxy.
2. Ejecutar `stable-swap-v2` con Atlas detenido.
3. Crear autorización GPU específica para una sola inferencia visual H26 E0.
4. Ejecutar worker V1 una vez, cero retries.
5. Congelar response/telemetry/commit.
6. Someter la pregunta a revisión blind D107.1/D109.
7. No ejecutar todavía la trayectoria completa ni H27–H37.
8. No activar D098/backend/frontend hasta aceptar el piloto.
