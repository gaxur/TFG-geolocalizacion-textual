# DQ-DEV.6.28: integración de DialogueVPR visual V8 en FreeText-v1

## 1. Estado

```text
VISUAL_V8_FREETEXT_INTEGRATED_CPU_ONLY
```

V8 se integró en el único núcleo FreeText-v1 mediante un puerto común de políticas
de preguntas. No se creó otro motor de diálogo. El selector F3 actual permanece
como default del runtime y la factory visual está desactivada mientras no exista
un perfil y autorización nuevos.

No se ejecutaron Qwen3-VL, Qwen3-8B real, CrossText2Loc real, DQ-Pilot o E1.

## 2. Arquitectura integrada

```mermaid
flowchart TD
    D[Descripción original ES] --> Q0[Qwen3-8B en_cartographic E0]
    Q0 --> C0[CT2L exhaustivo E0, 253 candidatos]
    C0 --> P{QuestionPolicyPort}
    P -->|ASK| V[Pregunta literal generada por la policy]
    P -->|STOP| S[Fin válido]
    P -->|ABSTAIN| A[Fin válido por abstención]
    P -->|ERROR| F[Fallo técnico, sin fingir abstención]
    V --> H[Respuesta humana libre]
    H --> T[Descripción original + historial literal]
    T --> QN[Qwen3-8B en_cartographic actualizado]
    QN --> CN[CT2L exhaustivo actualizado]
    CN --> P
    H -->|tercera respuesta| E3[Qwen3-8B + CT2L E3 final]
    E3 --> Z[Fin por máximo de tres preguntas]
```

El puerto puede recibir una policy DialogueVPR V8 o una futura adaptación
DQ-Pilot. Qwen textual, CT2L, transcript, límite de turnos y ranking final siguen
siendo responsabilidad de FreeText-v1.

## 3. Contrato común

`src/tfg_phase0/question_policy.py` define:

```text
ASK      question obligatoria, sin reason/error
STOP     reason obligatoria, sin pregunta
ABSTAIN  reason obligatoria, sin pregunta
ERROR    error técnico obligatorio, sin pregunta
```

Cada decisión conserva:

- `policy_id`;
- pregunta literal y SHA cuando aplica;
- origen y tipo;
- evidencias;
- raw;
- telemetría;
- lineage;
- error técnico cuando aplica;
- `decision_id` content-addressed.

STOP/ABSTAIN terminan válidamente. ERROR deja estado `failed` y nunca se convierte
en abstención.

## 4. Compatibilidad y adaptación V8

`VisualV8QuestionPolicyAdapter` recibe por ronda:

- descripción original;
- historial literal completo;
- ranking CT2L actualizado de 253 candidatos;
- stage E0/E1/E2;
- presupuesto restante;
- contexto/evidencias construidos por una función inyectada;
- identidad de policy/worker.

El invocador inyectado será la frontera futura con Worker V10. En esta fase los
tests usan un fake CPU.

`normalize_visual_v10_result()` proyecta artefactos reales V10:

- `decision.status=ask` → ASK común;
- `decision.status=abstained` + kind → STOP o ABSTAIN;
- `failure/status=failed` → ERROR.

La pregunta y `selected_evidence` se transportan literalmente. El host no genera,
reformula o sustituye la pregunta.

## 5. Integración FreeText-v1

`FreeTextDialogueExecutor` acepta exactamente una de estas opciones:

```text
questions=QuestionPort legacy
question_policy=QuestionPolicyPort común
```

`LegacyQuestionPolicyAdapter` preserva el selector F3 y sus auditorías. Las 42
regresiones iniciales de FreeText/API pasaron sin cambios de comportamiento.

Con el puerto común:

1. `_stage()` conserva el flujo Qwen textual → CT2L exhaustivo;
2. `_decide()` llama a la policy con ranking actualizado;
3. `_apply_decision()` abre turno solo para ASK;
4. la respuesta se conserva byte a byte como `answer.literal`;
5. E1/E2 vuelven a ejecutar Qwen textual y CT2L antes de decidir;
6. después de la tercera respuesta se ejecuta E3 completo y no se llama a una
   cuarta pregunta.

No existe parser semántico de respuestas ni reducción a sí/no.

## 6. Persistencia

El estado FreeText-v1 conserva por ronda:

- descripción original y SHA;
- pregunta literal y SHA;
- respuesta literal y SHA;
- transcript acumulado y SHA;
- prompt textual y SHA;
- salida Qwen textual;
- ranking completo y SHA;
- decisión visual y `decision_id`;
- evidencias y hashes aportados por la policy;
- raw, telemetría y lineage del questioner;
- estado terminal y fallo técnico.

`FreeTextSessionService` persiste el estado atómicamente, valida los cuatro
rankings exhaustivos y recupera decisiones visuales sin perder raw/evidencias.

Raw-first sigue siendo responsabilidad de Worker V10 en ejecución real; el puerto
no lo reordena ni lo sintetiza.

## 7. Runtime desactivado por defecto

`FreeTextRuntimeExecutor` admite `question_policy_factory`, pero su valor por
defecto es `None`. En ese estado crea `RuntimeQuestionPort` legacy exactamente
como antes.

Solo una construcción futura explícita puede inyectar V8:

```text
question_policy=self._question_policy_factory(self, session_root)
```

No se modificaron `main.py`, Compose, frontend, D098, perfiles activos o
autorizaciones. Por tanto, el runtime desplegado no puede ejecutar V8 todavía.

## 8. Compatibilidad futura DQ-Pilot

Un fake DQ-Pilot implementa el mismo método `decide()` y completa FreeText-v1 sin
cambios del motor. Esto valida forma de puerto, no implementa ni reproduce
DQ-Pilot.

La adaptación futura deberá proporcionar identidad propia, declarar ausencia de
STOP nativo y proyectar sus decisiones sin answerer sintético ni más de tres
preguntas.

## 9. Archivos

| Archivo | Función | SHA-256 |
|---|---|---|
| `src/tfg_phase0/question_policy.py` | Puerto común y adaptador V8 | `d8d452ecf5f7af2785229540cb326e59b1465af21c3959779ad3f5f4517dc106` |
| `src/tfg_phase0/dialogue_freetext_v1.py` | Integración en E0–E3 | `56e1c5c1949645ac970cfbaccfd62267aeb7443d0ebb6372845080b181964392` |
| `backend/atlas_api/visual_question_policy.py` | Proyección backend común | `dfd9379f650a1a3f7e52999517a79a6b8a1a475b0a74d08425ca6104dc6dd94c` |
| `backend/atlas_api/dialogue_freetext_executor.py` | Factory opcional desactivada | `6070c6f4c09a16fcd3f6a90bfeee003b0dc5339dbae46bd0d5d9518ad431f90d` |
| `tests/test_dq_dev628_visual_freetext_integration.py` | Tests CPU de integración | `a67e18b387903cecd551eeda347bd8774f51de89a0a265aaff9190ace090fa84` |

V8/V10 conservan sus identidades DQ-DEV.6.27:

```text
Policy V8  3b259666eb183763b2561290150c566c4607511a0eb128202ed6d024223e4a73
Support V10 f2c000b4e13876554ee60b31dcd236f28851de1d84a80619951b5885c08faa57
Worker V10 3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546
```

## 10. Pruebas CPU

La suite específica verifica:

- E0, E1, E2 y E3;
- tres respuestas libres con negación, duda y corrección;
- Qwen/CT2L actualizado tras cada respuesta;
- E3 tras la tercera respuesta;
- contexto visual ligado al ranking de cada ronda;
- pregunta no reescrita ni sustituida por template;
- STOP anticipado;
- ABSTAIN anticipado;
- ERROR técnico distinto de abstención;
- STOP después de respuesta solo tras Qwen+CT2L actualizado;
- raw/evidencias/telemetría/lineage persistidos;
- recuperación mediante `FreeTextSessionService`;
- ranking completo de 253 candidatos;
- compatibilidad formal con DQ-Pilot futuro;
- exactamente una interfaz de questioner;
- proyección ASK/STOP/ABSTAIN/failure desde Worker V10.

Resultado agregado pertinente:

```text
308 passed
1 warning: deprecación Starlette TestClient
```

No se ejecutaron modelos en los tests.

## 11. Identidad congelada

```text
/tmp/opencode/dq-dev628-visual-freetext-integration-v1/manifest.json
SHA-256 fd5e97c041d76e50881d928b760d173b61fd00031eba2aecf468f010fa28953f
```

Estado:

```text
gpu_inferences 0
qwen3_vl_calls 0
qwen_text_real_calls 0
ct2l_real_calls 0
ground_truth_used false
h38_h61_opened false
e1_executed false
authorization.created false
```

## 12. Estado de A–E

### A. DialogueVPR visual

Integración CPU completada. Pendiente:

- perfil runtime V8 hash-bound;
- builder real de contexto visual por ranking/ronda;
- launcher Worker V10 ligado a FreeText-v1;
- validate-only end-to-end del runtime;
- autorización explícita;
- ejecución development y respuestas humanas;
- revisión perceptual y métricas geográficas.

La falta de cohorte independiente no bloquea esta integración, pero sigue
bloqueando una validación confirmatoria.

### B. DQ-Pilot adaptado

No iniciado. El puerto común ya está disponible, pero no se descargó, implementó
o autorizó DQ-Pilot.

### C. Comparación

No iniciada. Requiere A y B completos, mismo FreeText-v1, presupuesto y protocolo.

### D. PR a main

No iniciado. Requiere completar/revisar A–C y autorización Git explícita.

### E. Verificador OSM y reranker Top-N

Fuera de alcance. No se modificaron.

## 13. Riesgos pendientes

- El builder real debe seleccionar panel visual sin GT y con lineage por ronda.
- El Worker V10 real necesita aislamiento, recursos y autorización separados.
- Un fallo VLM debe persistirse y llegar como ERROR, no fallback o ABSTAIN.
- STOP/ABSTAIN deben conservar su reason exacto.
- El runtime debe reconciliar output raw-first tras interrupciones.
- H26–H37 solo sirve como development; H38–H61 sigue sellado.
- La pregunta aprobada H36 no autoriza E1 ni una campaña nueva.

## 14. Siguiente paso mínimo

Preparar, todavía sin GPU:

1. perfil runtime V8 ligado a los hashes congelados;
2. builder de contexto/evidencias desde ranking y cache autorizada;
3. invocador Worker V10 fail-closed;
4. launcher validate-only E0 sobre una fixture development declarada no evaluativa;
5. preflight y solicitud de autorización con `approved=false`.

Después debe solicitarse autorización explícita antes de cualquier inferencia o
respuesta humana.

## 15. Preservación

- Qwen textual y CT2L no cambiaron;
- descripción e historial literal no cambiaron;
- selector legacy sigue activo por defecto;
- D098, frontend, Compose y main no cambiaron;
- V7/V8 históricos intactos;
- H38–H61 sellado;
- cero GPU, inferencias, GT o E1;
- sin commit, push, PR o merge.
