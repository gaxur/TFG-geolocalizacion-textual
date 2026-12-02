# DQ-PILOT.12: corrección del bucle iterativo DialogueVPR

## Resultado

```text
ITERATIVE_LLM_CT2L_DQ_PILOT_CONTROLLER_IMPLEMENTED_CPU_ONLY
DYNAMIC_RANKING_AND_PANEL_PER_ROUND_ENFORCED
FINAL_RETRIEVAL_AFTER_THIRD_ANSWER_ENFORCED
RESUMABLE_WITHOUT_REPEATING_COMPLETED_STEPS
REAL_MODELS_AND_GPU_NOT_USED
```

El diseño prospectivo queda corregido: las preguntas no se formulan sobre un
único ranking inicial. Cada respuesta humana desencadena una interpretación LLM,
una recuperación CT2L completa, una nueva reserva Top-N y, salvo ronda terminal,
un nuevo panel Mapillary y una nueva pregunta DQ-Pilot.

Esta corrección sustituye únicamente el diseño futuro. No reinterpreta ni modifica
ejecuciones históricas H26/H27 o Direct V1–V3.

## Bucle correcto

```mermaid
flowchart TD
    O[Descripción original inmutable] --> A[Descripción acumulada]
    A --> L[LLM de interpretación textual]
    L --> C[CrossText2Loc exhaustivo]
    C --> R[Ranking y reserva Top-N de la ronda]
    R --> P[Panel Mapillary nuevo]
    P --> D[DQ-Pilot]
    D --> V[Validación host y perceptual]
    V --> T[Traducción fiel al español]
    T --> U[Pregunta al usuario]
    U --> H[Respuesta humana literal]
    H --> A
```

El panel se deriva del ranking de **esa ronda**. No se reutiliza automáticamente
el panel anterior y no se asume estabilidad de candidatos.

## Rondas y preguntas

| Ronda de recuperación | Fuente textual | Resultado si continúa |
|---|---|---|
| `round_0` | descripción original | pregunta 1 |
| `round_1` | original + respuesta 1 | pregunta 2 |
| `round_2` | original + respuestas 1–2 | pregunta 3 |
| `round_3` | original + respuestas 1–3 | ranking final; nunca pregunta 4 |

La distinción entre `round_index` y `questions_asked` es obligatoria. Tras la
tercera respuesta, `questions_asked=3`, pero se ejecuta `round_3` LLM+CT2L antes
de completar.

## Máquina de estados

```text
INITIAL_DESCRIPTION
LLM_INTERPRETATION
CT2L_RETRIEVAL
MAPILLARY_PANEL
DQ_GENERATION
QUESTION_VALIDATION
SPANISH_TRANSLATION
AWAITING_USER
ACCUMULATE_ANSWER
CHECK_CONTINUATION
COMPLETED
FAILED
```

Transición cíclica:

```text
AWAITING_USER
→ ACCUMULATE_ANSWER
→ LLM_INTERPRETATION
→ CT2L_RETRIEVAL
→ MAPILLARY_PANEL
→ DQ_GENERATION
→ QUESTION_VALIDATION
→ SPANISH_TRANSLATION
→ AWAITING_USER
```

Tras respuesta 3:

```text
ACCUMULATE_ANSWER
→ LLM_INTERPRETATION
→ CT2L_RETRIEVAL
→ CHECK_CONTINUATION
→ COMPLETED
```

## Implementación CPU

Núcleo:

`research/dq_pilot_iterative_controller_v1.py`.

Puertos independientes:

- `InterpreterPort`;
- `RetrieverPort`;
- `PanelPort`;
- `QuestionerPort`;
- `ValidatorPort`;
- `TranslatorPort`.

El controlador no importa modelos, CUDA, Mapillary, CT2L o DQ-Pilot. Las
implementaciones reales futuras se conectarán mediante esos puertos y necesitarán
autorización por etapa.

## Inicialización

`start()` ejecuta:

1. persiste configuración y descripción original;
2. construye `accumulated_description=original_description`;
3. ejecuta LLM `round_0`;
4. ejecuta CT2L `round_0`;
5. persiste ranking completo y reserva Top-N;
6. construye panel desde ese ranking;
7. ejecuta DQ-Pilot, valida y traduce;
8. queda `AWAITING_USER` con pregunta 1.

Se conservan texto interpretado, scores, IDs, hashes y panel. GT no forma parte de
la configuración o puertos.

## Acumulación de respuesta

La descripción original nunca cambia. La acumulación usada por fixtures es
explícita y cronológica:

```text
<descripción original>
Respuesta 1: <literal humano>
Respuesta 2: <literal humano>
...
```

El LLM futuro puede transformar esa fuente literal, pero no incorporar como hechos:

- preguntas de DQ-Pilot;
- razonamiento `<think>`;
- rasgos de las fotografías;
- hipótesis de candidatos;
- GT o coordenadas.

Cada turno conserva pregunta original, pregunta española, traductor, respuesta
literal y hashes separados.

## Candidatos dinámicos

Cada ronda publica archivos propios:

```text
rounds/round-N/llm-interpretation.json
rounds/round-N/ct2l-ranking.json
rounds/round-N/top-n-reserve.json
rounds/round-N/mapillary-panel.json
rounds/round-N/dq-generation.json
rounds/round-N/question-validation.json
rounds/round-N/spanish-translation.json
```

La reserva incluye el hash del ranking persistido completo. El panel debe declarar
ese mismo `source_ranking_sha256`; una divergencia bloquea la transición.

Las pruebas usan rankings deliberadamente disjuntos por ronda. Los paneles reciben
candidatos diferentes y DQ-Pilot recibe exactamente los IDs del panel nuevo. Por
ello una reutilización accidental del panel inicial haría fallar la suite.

## Traducción

La traducción se ejecuta únicamente después de que la pregunta nativa sea válida.
El puerto exige:

- `source_question` idéntica a la pregunta DQ-Pilot;
- `translated_question` no vacía;
- `semantic_repair_performed=false`;
- identidad/versionado del traductor.

El traductor concreto sigue `PENDING_SEPARATE_AUDIT`. Se priorizará un modelo
local ligero y reproducible. Qwen3-VL no está autorizado para traducción. Una
pregunta inválida se detiene antes de llegar al traductor.

## Parada anticipada

Casos:

- panel visual insuficiente;
- DQ-Pilot inválido/abstención host;
- evidencia no aprobada;
- usuario solicita terminar;
- máximo de tres preguntas;
- fallo técnico.

Una corrección importante respecto al controlador histórico: si el usuario pide
terminar mediante una respuesta, esa respuesta se acumula y se ejecuta LLM+CT2L.
El ranking actualizado de esa respuesta se convierte en resultado final; no se
genera otra pregunta.

Si no hay panel/pregunta válida después de una respuesta, el ranking CT2L de esa
ronda ya está persistido y actúa como resultado final.

## Persistencia e idempotencia

`IterativeRunStore` ofrece:

- `configuration.json` inmutable;
- `state.json` atómico por rename;
- artefactos de paso no-clobber;
- directorios por ronda;
- hashes de provenance;
- reanudación por estado.

Antes de llamar a un puerto se consulta el artefacto correspondiente. Si existe,
se reutiliza y no se repite la llamada. Esto permite reanudar después de:

- respuesta humana ya publicada;
- LLM completado;
- CT2L completado;
- panel/DQ/validación/traducción completados.

Las pruebas simulan caída tras una respuesta durable y tras LLM+CT2L. La
reanudación avanza sin repetir esos trabajos. Si el estado ya es `AWAITING_USER` o
terminal, `resume()` no hace llamadas.

## Evaluación posterior

Solo tras congelar todos los rankings:

- Recall@1/5/10;
- GeoRecall@10(100 m);
- cambio de rank por ronda;
- candidatos ganados/perdidos en Top-N/Top-K;
- latencia LLM, CT2L, panel, DQ, validación y traducción;
- preguntas realizadas;
- tasa de preguntas válidas;
- efecto de cada respuesta;
- mejoras y degradaciones individuales.

GT se abre exclusivamente después del freeze. No se asume mejora monótona: una
respuesta puede empeorar el ranking o perder candidatos.

## Pruebas CPU

`tests/test_dq_pilot12_iterative_controller.py` verifica:

1. cada respuesta desencadena LLM y CT2L;
2. cada pregunta usa candidatos actualizados;
3. preguntas al usuario en español;
4. acumulación literal correcta;
5. máximo tres preguntas;
6. recuperación final tras respuesta 3;
7. cuatro rankings y reservas intermedias preservados;
8. parada anticipada con ranking actualizado;
9. cero GT y respuestas sintéticas;
10. resume sin repetir artefactos completados.

Resultado:

```text
10 passed
py_compile: PASS
JSON: PASS
git diff --check: PASS
GPU/modelos: 0
```

## Simulación durable

Raíz:

`/tmp/opencode/dq-pilot12-iterative-cpu-v1/`.

Reporte SHA:

`6665f15c685aeb8fa0cb973c40a1cebd341ff346350ae4cdfb944a088c6dc247`.

Trayectoria completa:

```text
questions_asked=3
rounds=[0,1,2,3]
final_round=3
stop=max_questions_reached_after_final_retrieval
```

Parada humana tras respuesta 1:

```text
questions_asked=1
rounds=[0,1]
final_round=1
stop=human_requested_stop_after_updated_retrieval
```

No se usaron modelos, GPU, GT o respuestas presentadas como resultados.

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| Controlador | `726ba04a5fab0b3a20206752b4fe42b20d812a13e883417e5c075c9c81ed6c02` |
| Protocolo | `be4c6a74b38ac5fc966e94aea7ec12573bb4fd19afb3e54f36891f43d01840bb` |
| Tests | `5b09b75a98997918b5edeaf20b85bafa3e8fa95f591fb50fe893b8218271113a` |
| Simulador | `3eaaa0d3a737ff89a54ff3a99fd4886c8ad058ff74bfc489dce54e7f763e5012` |
| Reporte simulación | `6665f15c685aeb8fa0cb973c40a1cebd341ff346350ae4cdfb944a088c6dc247` |

Protocolo:

`config/dq_pilot12_iterative_dialogue_protocol.json`.

## Próximo paso

Auditar y fijar adaptadores reales para:

1. LLM textual acumulativo;
2. CT2L por ronda;
3. panel dinámico Mapillary;
4. DQ-Pilot;
5. traductor local español.

Después preparar una autorización de una sola trayectoria development. No ejecutar
el flujo real ni recopilar respuestas en esta fase.
