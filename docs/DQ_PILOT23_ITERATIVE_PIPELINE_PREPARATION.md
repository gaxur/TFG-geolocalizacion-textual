# DQ-PILOT.23: traducción e integración del bucle iterativo

## Resultado

```text
ITERATIVE_PIPELINE_PREPARED
FULL_CATALOG_RETRIEVAL_PRESERVED
HUMAN_ANSWERS_ACCUMULATED
DYNAMIC_PANELS_SUPPORTED
TRANSLATION_STATUS_EXPLICIT
CPU_INTEGRATION_TESTS_PASS
REAL_HUMAN_PILOT_PENDING
GPU_NOT_USED
H33_NOT_EXECUTED
```

La integración software completa está preparada y probada por contratos CPU. No
existe todavía un traductor EN→ES local validado, por lo que la trayectoria real
falla cerrada antes de presentar una pregunta. No se ejecutaron modelos o GPU.

## Componentes integrados

Se reutilizan:

- `IterativeDialogueController` y `IterativeRunStore`;
- `RealTextInterpreterAdapter` y FreeText Qwen;
- `RealCT2LRetrieverAdapter`, una instancia por sesión;
- `MetadataOnlyMapillaryPanelAdapter` con revisión 4/4 obligatoria;
- `PreparedDQPilotQuestionerAdapter`;
- runtime/transacción privada DQ-Pilot;
- `DQPilotHostValidatorAdapter`;
- contrato de traducción DQ-PILOT.23;
- nueva factory `dq_pilot23_integration_v1.py`.

La factory inyecta runtimes/recursos, no carga modelos. Reutiliza la misma instancia
del retriever durante toda la sesión para no resetear el universo de 253 candidatos.

## Flujo

```mermaid
flowchart TD
    O[Descripción original inmutable] --> A[Transcript con pares pregunta-respuesta]
    A --> Q[Qwen3-8B FreeText]
    Q --> C[CT2L exhaustivo 253]
    C --> R[Ranking completo y Top-N]
    R --> P[Panel Mapillary dinámico 4/4]
    P --> PR[Revisión perceptual]
    PR --> D[DQ-Pilot]
    D --> X[Raw privado y decisión host]
    X --> V[Validación/revisión de pregunta]
    V --> T[Traducción EN-ES validada]
    T --> U[Pregunta española]
    U --> H[Respuesta humana literal]
    H --> A
```

Tras respuesta 3:

```text
acumulación → Qwen E3 → CT2L E3 → ranking final → COMPLETED
```

No se crea panel round 3 ni pregunta 4.

## Rondas y persistencia

Cada ronda conserva por separado:

```text
llm-interpretation.json
ct2l-ranking.json
top-n-reserve.json
mapillary-panel.json / approved
dq-generation.json
question-validation/review.json
spanish-translation.json
human-answer.json
```

Los rankings previos no se sobrescriben. La reserva Top-N contiene el hash del
ranking completo. Panel, DQ, validación, traducción y respuesta están ligados por
hash y round.

La descripción original no cambia. El transcript acumula preguntas y respuestas
literales asociadas; no incorpora think, visual claims, GT o coordenadas.

## Recuperación exhaustiva

La prueba integrada usa `RealCT2LRetrieverAdapter` y envelopes CT2L contractuales:

- E0, E1, E2 y E3;
- 253 candidatos cada vez;
- mismo universo de candidate IDs;
- ranking/order/scores nuevos por ronda;
- cuatro reservas Top-20 ligadas;
- paneles dinámicos en rounds 0–2;
- cero panel en round 3.

Un cambio del universo entre rondas falla cerrado.

## Rechazos seguros

### Pregunta host-rejected

El execution port proyecta un terminal público mínimo:

```text
status=host_rejected
question=null
reasoning_public=false
host_decision_sha256
terminal_commit_sha256
```

No incluye raw o think. El validator lo convierte en `invalid` y el controlador
termina con `question_invalid_or_abstained`, preservando el ranking actualizado.

### Traducción rechazada/no disponible

El controlador termina:

```text
translation_rejected_before_user_presentation
question_presented=false
questions_asked sin incremento
```

No queda en `SPANISH_TRANSLATION`, no presenta inglés y no usa fallback.

### Parada humana

La respuesta literal de parada se acumula y aún ejecuta Qwen+CT2L final. No se
crea otro panel/pregunta.

## Traducción EN→ES

Estado real:

```text
TRANSLATION_UNAVAILABLE
```

Auditoría local:

- Marian/OPUS-MT: código/dependencias parciales, checkpoint EN→ES ausente;
- Argos: runtime/package ausente;
- CTranslate2: runtime/modelo ausente;
- NLLB/M2M100: pesos/tokenizers ausentes;
- Qwen3-8B: checkpoint presente, pero no validado para este contrato EN→ES;
- Ollama Qwen: no fijado ni validado como traductor;
- Qwen3-VL: no necesario/no permitido como default.

Se implementó `dq_pilot_translation_v1.py`:

- source/target y round exactos;
- hashes fuente/traducción;
- identidad/revisión/manifest del traductor local;
- pregunta española/interrogativa;
- sin retry/fallback/red;
- `semantic_repair_performed=false`;
- revisión humana semántica obligatoria.

`UnavailableSpanishTranslator` falla cerrado. No se declara traducción funcional.

## Privacidad y resume

El controlador rechaza cualquier generación pública con `raw_output`, think o
reasoning textual. Exige `reasoning_public=false` y raw privado retenido.

El questioner recupera una proyección ya committed bajo `runtime/` antes de llamar
al execution port, evitando repetir DQ tras una caída en la copia superior.

La transacción privada DQ-PILOT.22 permite reanudar validación/publicación sin
repetir generate. El controlador conserva además resume idempotente en estados
terminales/awaiting y artifacts LLM/CT2L existentes.

## Tests CPU

La simulación integrada cubre:

- máximo tres preguntas;
- cuatro recuperaciones E0–E3;
- 253 candidatos en cada ranking;
- cuatro reservas Top-20;
- respuestas acumuladas por pregunta;
- paneles dinámicos/disjuntos;
- no panel/pregunta round 3;
- traducción contractual;
- rechazo host;
- rechazo de traducción;
- parada humana y retrieval final;
- resume sin repetir;
- hashes y ausencia de GT/think.

Las respuestas fixture son únicamente inputs de software, se declaran no
científicas y no representan observaciones humanas.

Reporte final:

`/tmp/opencode/dq-pilot23-iterative-cpu-v2/report.json`

SHA-256:

`283b59c37bd529070454646508979c87cc7f62692cf9c1e9c3816840f0564e3f`.

## Piloto humano de una pregunta

Plan:

`config/dq_pilot23_one_question_human_pilot.pending.json`.

Objetivo futuro:

```text
Qwen E0 → CT2L E0/253 → panel/review → DQ/review → traducción ES
→ una respuesta humana literal → Qwen E1 → CT2L E1/253 → comparación → stop
```

Estado:

```text
BLOCKED_TRANSLATOR_UNAVAILABLE_NOT_AUTHORIZED
```

No se seleccionó consulta, creó autorización GPU, ejecutó CT2L E1 ni solicitó una
respuesta humana. H33 permanece excluido.

## Riesgos científicos

- Qwen FreeText puede alterar semántica aunque pase validación estructural;
- CT2L sigue zero-shot Madrid/New York;
- panel metadata-only requiere revisión humana y no equivale a D112 automático;
- cámaras Mapillary no son posición/perspectiva del observador;
- host-valid no implica grounding/calidad científica;
- traductor ausente y futura equivalencia EN→ES pendiente;
- fixtures CPU no miden calidad ni precisión;
- una consulta/piloto no demuestra mejora general.

## Siguiente paso mínimo

1. auditar metadata/revisión/licencia/tamaño exactos de Marian EN→ES;
2. solicitar autorización separada de descarga si procede;
3. congelar manifest/runtime offline;
4. validar un corpus bilingüe de preguntas con revisión humana;
5. solo si pasa, seleccionar un caso development no H33 y preparar autorizaciones
   separadas para E0/DQ/traducción/respuesta/E1;
6. no ejecutar automáticamente el piloto.
