# DQ-DEV.6.37: implementación y validación CPU de DialogueVPR V9a

## 1. Decisión

```text
VISUAL_V9A_CPU_READY_FOR_REVIEW
```

V9a está implementada como policy prospectiva separada. V8 y Worker V10 conservan
sus hashes. No se ejecutaron modelos, GPU o descargas y V9a no está activa por
defecto.

## 2. Componentes

- `schemas/question_policy_outcome_v2.schema.json`: outcome ortogonal.
- `src/tfg_phase0/question_policy_outcome_v2.py`: constructor, invariantes,
  clasificador V10 y proyección legacy.
- `src/tfg_phase0/visual_evidence_v9a.py`: auditoría Top-K y selector adaptativo.
- `research/dialoguevpr_visual_v9a.py`: prompt/gate V9a.
- `research/dialoguevpr_visual_worker_v11.py`: raw-first + outcome v2.
- `scripts/qwen3_vl_visual_question_worker_v11.py`: worker explícito.
- `scripts/prepare_dq_dev637_v9a.py`: materialización CPU.
- `tests/test_dq_dev637_v9a.py`: regresiones.

## 3. Outcome v2

Separa ejecución, generación, validación y publicación. Resultados:

```text
PUBLISHED_ASK
STOP
ABSTAIN
VALIDATION_REJECTED
TECHNICAL_FAILURE
```

Un ASK rechazado conserva raw y se clasifica `VALIDATION_REJECTED`; legacy recibe
ERROR con `error_kind=validation_rejection`. FreeText-v1 termina fail-closed sin
abrir turno y sin llamarlo fallo técnico. Fallos reales continúan `failed`.

## 4. Selección adaptativa

V9a usa solo evidencias D112 `selected`, cache íntegras, geometría accepted y
secuencias/imágenes distintas. Busca Top-10, Top-20 y Top-50. Mínimo 2, objetivo 4.

Sobre H28 real:

```text
Top-10 accepted 0
Top-20 accepted 2
Top-50 accepted 5
selected window Top-50
selected candidates 4
```

No modifica el ranking CT2L y no utiliza evidencia insuficiente. Si no hay dos,
produce `INSUFFICIENT_VISUAL_COVERAGE` para STOP/ABSTAIN.

## 5. Prompt/gate

La descripción aparece una sola vez como contexto humano no visual. El prompt pide
un contraste nuevo y único, evita repetir afirmaciones, comercios/texto/temporales
y relaciones egocéntricas, y favorece STOP/ABSTAIN.

El gate añade variantes `a mi izquierda/derecha`, `delante/detrás de mí` y
redundancia léxica con polaridad. Las reglas siguen sin probar grounding pixel.

## 6. Worker V11

Worker explícito, XGrammar, contrato V6, 512 tokens, cero retries/fallback y
raw-first. Persistencia terminal:

- ASK/STOP/ABSTAIN aceptado: response, sidecar, outcome y commit;
- rechazo esperado: raw, failure `validation_rejected`, outcome, sin commit;
- fallo técnico: raw si existe, failure técnico y outcome.

## 7. Paquete diagnóstico

```text
/tmp/opencode/dq-dev637-v9a-readiness-v2/blind-diagnostic-review/
```

Incluye las cuatro imágenes originales y hashes, sin GT/ranks/scores/candidatos,
la pregunta raw marcada `question_published=false` y rúbrica vacía. No se simuló
review humano.

## 8. Validate-only

```text
Worker explicit_v11
policy v9a
outcome question-policy-outcome-v2
raw_first true
gpu_used false
models_loaded false
```

No se creó output de ejecución.

## 9. Protocolo futuro

`future-evaluation-protocol.json` separa calidad de preguntas y geografía del
diálogo. Prohíbe H28 como confirmación, H38-H61, GT durante generación, respuestas
sintéticas y tuning posterior. Requiere cohorte development nueva.

## 10. Identidad

```text
/tmp/opencode/dq-dev637-v9a-readiness-v2/manifest.json
SHA-256 f027f3f2b66d42b1a018f9fb412e01fadc4fedbdb71b08c82ebc539b65c5f617
```

Estado: 0 inferencias, 0 cargas, 0 descargas, GT false, H38-H61 false.

## 11. Riesgos

- D112 cubre solo una fracción del ranking.
- Review humano previo puede introducir dependencia development.
- Redundancia léxica no equivale a equivalencia semántica.
- Prompt más corto y panel accepted no garantizan obediencia.
- Outcome legacy sigue proyectando rechazo como ERROR para consumidores antiguos.
- No hay evidencia real de calidad V9a.

## 12. Presupuesto futuro

Una evaluación futura requiere freeze nuevo, una llamada V8 y una V9a por caso,
512 tokens, cero retries, panel común y review ciego. No está autorizada.

## 13. Preservación

V8 `3b259666...e4a73`, Worker V10 `3a255be5...d95546` y resultados DQ-DEV.6.35
permanecen intactos. Runtime legacy sigue por defecto. Sin DQ-Pilot, reranker, OSM,
E1, commit, push, PR o merge.
