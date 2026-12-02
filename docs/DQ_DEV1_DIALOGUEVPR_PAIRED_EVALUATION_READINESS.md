# DQ-DEV.1: readiness de trayectorias DialogueVPR y evaluación pareada

## 1. Resultado ejecutivo

DQ-DEV.1 recupera el estado exacto de H26, prepara planes hash-bound para H26 y
H27–H37, implementa una estación development aislada con persistencia/reanudación
y congela el evaluador A0/A1/A2/A3. No ejecuta Qwen, CT2L, GT ni respuestas
humanas nuevas.

```text
H26_HISTORY_PRESERVED
H26_RECONSTRUCTION_PLAN_READY
SEVEN_QUERY_PLANS_READY_NOT_AUTHORIZED
DEVELOPMENT_STATION_READY_NOT_DEPLOYED
RESPONDENT_OPERATOR_VIEWS_SEPARATED
PAIRED_EVALUATOR_IMPLEMENTED_CPU
H38_H61_SEALED
GPU_NOT_EXECUTED
BLOCKED_WITH_SPECIFIC_DEPENDENCIES
```

La preparación técnica está avanzada, pero todavía no se puede comenzar H27 desde
el runner científico: `run_dialogue_development.py` sigue autorizando únicamente
`--mode start --query-id H26`. Falta generalizar una transición secuencial sin
alterar workers/contratos, y después aprobar cada consulta/ronda y recoger
respuestas humanas.

## 2. Auditoría de implementación

### Reutilizado sin cambios

- núcleo FreeText-v1 y pregunta determinista;
- Qwen3-8B `en_cartographic`;
- recuperación CT2L exhaustiva de 253 candidatos;
- workers efímeros Qwen/CT2L;
- `AdaptiveEnCartographicDialogueOrchestrator`;
- acumulación española determinista;
- `run_paired_frozen_trajectory()` para brazos literales/cartográficos;
- contratos de respuestas y autorizaciones por etapa;
- persistencia atómica, gates de memoria y cero retries;
- métricas Haversine/Recall/GeoRecall existentes;
- frontend FreeText: transcript, stage snapshots, comparación de ranks y recovery.

### No reutilizable directamente

- D098: perfil/rutas/mounts hash-bound y sesión activa;
- `run_dialogue_development.py`: modos `answer/paired` declarados pero bloqueados;
- `run_h26_sequential()`: hardcoded H26/start/E0;
- suitability D115.2: cerrada con fallback;
- DQ-Pilot oficial: no implementado.

## 3. Protección D098

La estación development no se registra en:

- `backend/atlas_api/main.py`;
- `compose.app.yaml`;
- `frontend/index.html`;
- Nginx application.

Por tanto, la aplicación activa mantiene:

- `ATLAS_DIALOGUE_ENABLED=false`;
- aplicación FreeText D098 exclusiva;
- ningún mount cohort/Mapillary;
- mismas rutas y profile identity;
- una sesión abierta intacta.

La estación usa una FastAPI distinta y CPU-only; no contiene ejecutor ni funciones
de inferencia.

## 4. Estado exacto H26

Artefacto congelado:

```text
H26-final-state.json
SHA-256 4ada2986657d4646ed3f99c41ce953513c4a3c299ef1aaa9ffb62031d1ea59fb
```

Disponible:

- descripción original ES0;
- tres preguntas y respuestas literales;
- ES1, ES2 y ES3;
- EN0, EN1 y EN2;
- rankings A3 E0, E1 y E2 exhaustivos;
- estado terminal `max_questions_reached`;
- `rankings_frozen_before_reference_access=true`.

No existe EN3/E3 porque la política cerró al alcanzar tres preguntas. No es un
checkpoint perdido. Generarlo sería una extensión nueva.

### A0 histórico

Existe `baseline_results`, pero solo Top-50. El protocolo pareado exige universo
253; no puede usarse como A0 final.

### Plan H26

```text
/tmp/opencode/dq-dev1-trajectory-preparation-v1/H26-plan.json
plan_id dq-dev1-h26-plan-sha256-b0bf614c851d493e5209116ddf1439941b9a50e3eb4e44c082cc534dc0aca8ac
```

Endpoint primario: ronda 2, última con ranking A3 histórico tras dos respuestas.

Tareas nuevas pendientes:

- A0/R0 CT2L exhaustivo;
- A2/R1 CT2L literal;
- A2/R2 CT2L literal.

A2/R0 reutiliza A0 porque usa el mismo texto original. Cero respuestas se repiten.

Extensión opcional y no primaria:

- A2/R3 CT2L;
- A3/E3 Qwen;
- A3/E3 CT2L.

Todo resultado nuevo debe etiquetarse `reconstructed/new_execution`, nunca
histórico.

## 5. Preparación H27–H37

Consultas:

```text
H27, H28, H29, H31, H33, H36, H37
```

Planes:

```text
/tmp/opencode/dq-dev1-trajectory-preparation-v1/pending-query-plans.json
```

Cada plan contiene:

1. A0/R0 CT2L original;
2. A3/E0 Qwen+CT2L;
3. pregunta 1 y respuesta humana;
4. A2/R1 CT2L;
5. A3/E1 Qwen+CT2L;
6. pregunta 2 y respuesta humana;
7. A2/R2 CT2L;
8. A3/E2 Qwen+CT2L;
9. pregunta 3 y respuesta humana, sin ranking posterior en endpoint primario.

No se avanza automáticamente a otra consulta.

## 6. Presupuesto corregido

El presupuesto inicial 21+21 CT2L era insuficiente porque A0 histórico solo tiene
Top-50. Para siete consultas:

| Concepto | Máximo |
|---|---:|
| Respuestas humanas | 21 |
| Qwen A3 E0–E2 | 21 |
| CT2L A3 E0–E2 | 21 |
| CT2L A0/R0, reutilizado como A2/R0 | 7 |
| CT2L A2 R1–R2 | 14 |
| CT2L total | 42 |
| Retries | 0 |

H26 añade tres CT2L obligatorios para endpoint ronda 2. R3/E3 opcional añade
1 Qwen y 2 CT2L bajo otra autorización.

Requests preparados:

```text
/tmp/opencode/dq-dev1-trajectory-preparation-v1/authorization-requests.json
approved_count = 0
```

Son presupuestos de preparación, no autorizaciones consumibles.

## 7. Estación development

Backend aislado:

- `backend/atlas_api/dialogue_development_sessions.py`;
- `backend/atlas_api/routes/dialogue_development.py`;
- `backend/atlas_api/dialogue_development_main.py`;
- `scripts/serve_dialogue_development_station.py`.

Capacidades:

- catálogo exacto H26–H37;
- preparación/reanudación idempotente por consulta;
- import de checkpoints congelados;
- import de bundles A0–A3 congelados;
- validación universo 253 y hashes;
- persistencia atómica y session SHA;
- respuesta humana ligada a turno/pregunta;
- respuesta idempotente ante pérdida HTTP;
- estado `answer_submitted_pending_authorized_transition`;
- `inference_calls=0` siempre en HTTP;
- references/H38 flags false.

No posee executor, model gate, Qwen o CT2L. Las transiciones se realizan
externamente solo con autorización; después se importa el checkpoint.

## 8. Frontend

La UI principal/producción no cambia ni importa código development.

Páginas separadas:

```text
development.html            # respondente, sin rankings
```

Módulos:

- `frontend/src/dialogue-development.js`;
- `frontend/src/development-main.js`.

Funciones:

- seleccionar H26–H37;
- consultar estado;
- guardar/reanudar session ID en localStorage;
- mostrar transcript y pregunta actual;
- guardar respuesta literal;
- mostrar estado pending/error/completed;
- operador: stages, Top-10 y delta de rank;
- respondent: nunca solicita snapshots de ranking.

Vite produce tres entradas independientes. No se realizó despliegue.

## 9. Brazos A0/A1/A2/A3

Protocolo congelado:

`config/dq_pilot_dialogue_evaluation_protocol.json`

Implementación prevista:

- A0: ES0 original exhaustivo;
- A1: EN0 inicial, mismo artefacto que A3/E0;
- A2: ES0/ES1/ES2 literal determinista;
- A3: EN0/EN1/EN2 con las mismas respuestas;
- universo 253 y scores separados;
- respuestas A2/A3 idénticas por hash;
- referencias cerradas hasta freeze.

`run_paired_frozen_trajectory()` ya implementa el principio de misma fuente
española y preguntas congeladas. Falta exponerlo mediante el runner genérico por
consulta; no se reimplementó la lógica científica.

## 10. Evaluación pareada CPU

`research/dialogue_paired_evaluation_preparation.py` implementa:

- validación A0–A3 completos;
- mismo universo 253;
- hashes de ranking;
- respuestas compartidas;
- freeze antes de referencias;
- Haversine y GeoRecall@1/5/10(100 m);
- Recall exacto;
- Top-1 y mínimo Top-10;
- rank exacto;
- Jaccard@10;
- transiciones improved/degraded/tied;
- comparaciones A0-A2, A1-A3, A0-A1 y A2-A3.

No se ejecutó con referencias porque faltan brazos. La métrica primaria sigue:

```text
GeoRecall@10(100 m)
```

## 11. Aislamiento y leakage

- H38–H61 no abierto;
- GT/referencias no montadas en estación;
- S2-A y suitability D115.2 prohibidas;
- respondent no ve rankings;
- operator no puede responder;
- ninguna respuesta artificial;
- ninguna transición automática;
- A0 histórico Top-50 no se presenta como A0 exhaustivo;
- E3 inexistente no se presenta como histórico;
- rankings missing cuentan y no se omiten;
- D098 y H26 históricos no se sobrescriben.

## 12. Pruebas

Backend/CPU:

- catálogo exacto y disabled-by-default;
- preparación/import/reanudación;
- respuesta atómica/idempotente;
- ocultación de rankings al respondent;
- bundle A0–A3 y universo 253;
- import H26 real sin nueva pregunta/inferencia;
- API aislada sin executor;
- protocolo/freeze/evaluación pareada;
- protección H38/S2-A;
- D098 route/mount set intacto.

Frontend:

- catálogo/request/answer/recovery;
- rankings y deltas operador;
- separación respondent/operator;
- main production sin imports development;
- build multi-page.

Resultados:

```text
12 tests DQ-DEV backend/protocolo: PASS
58 tests frontend: 57 PASS, 1 SKIP
frontend build: PASS, 3 entrypoints
19 tests API/D098 previos: PASS
```

Smoke Firefox:

- respondent: 8 consultas, 0 rank tabs;
- operator: 8 consultas, 0 answer forms;
- ambas páginas cargan por loopback;
- backend full POST/GET cubierto por TestClient.

## 13. Dependencias específicas restantes

1. Generalizar `run_dialogue_development.py`/`run_h26_sequential()` a una única
   transición parametrizada por query/round/action, conservando workers/gates.
2. Implementar realmente modos `answer` y `paired` actualmente rechazados.
3. Materializar autorizaciones consumibles por consulta/ronda.
4. Ejecutar H26 A0/A2 bajo autorización.
5. Autorizar H27 start y obtener respuesta humana.
6. Repetir secuencialmente H28–H37; nunca iniciar la siguiente automáticamente.
7. Importar checkpoints/bundles a la estación.
8. Congelar A0–A3 y emitir autorización post-freeze.
9. Abrir referencias development y evaluar CPU.

No falta frontend, almacenamiento o métrica; falta la frontera genérica de
inferencia por transición y las respuestas/autorizaciones.

## 14. Próximos pasos operativos

Orden mínimo:

1. Implementar/generalizar una transición development con dobles CPU y tests.
2. Regenerar hashes de runner/boundary y planes.
3. Solicitar autorización H26 para 3 CT2L.
4. Completar/importar H26 A0–A3 ronda 2.
5. Solicitar autorización H27 E0/A0.
6. Ejecutar H27, mostrar pregunta en respondent UI y esperar respuesta.
7. No iniciar H28 hasta decisión expresa.
8. Al cerrar ocho consultas, congelar bundle y evaluar post-freeze.

Comandos preparados, no ejecutados:

```bash
python scripts/serve_dialogue_development_station.py \
  --cohort <cohort-v3.json> \
  --session-root <nuevo-directorio> \
  --host 127.0.0.1 --port 18768

python scripts/prepare_dialogue_development_execution.py --help
python scripts/run_dialogue_development.py --help
python scripts/evaluate_dialogue_development.py --help
```

## 15. Decisión

```text
BLOCKED_WITH_SPECIFIC_DEPENDENCIES
```

El sistema está preparado para persistir/reanudar, presentar preguntas y evaluar
A0–A3, pero no está autorizado ni implementado el runner genérico H27–H37. No se
declara experimento completo y no se ejecutan las siete trayectorias.
