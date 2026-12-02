# DQ-PILOT.24: integración web, traducción y calidad de preguntas

## Resultado y alcance

DQ-PILOT.24 conecta por contrato el controlador iterativo con el frontend principal
MapLibre y la API FreeText existente. No crea otra aplicación. La comprobación
end-to-end usa puertos fixture CPU; no es evidencia de inferencia real ni de calidad
científica.

Estado:

```text
FRONTEND_DIALOGUEVPR_CONNECTED
SESSION_API_READY
MAP_RANKING_UPDATES_READY
QUESTION_QUALITY_GATE_PREPARED
TRANSLATION_VALIDATION_PREPARED
HUMAN_RESPONSE_LOOP_READY
CPU_AND_BROWSER_TESTS_PASS
REAL_INFERENCE_BLOCKED
H38_H61_SEALED
```

## Auditoría

Se reutilizan:

- `frontend/src/main.js`: panel, transcript, pregunta N/3, respuesta, estado,
  recuperación y resultado final.
- `frontend/src/map.js`: una instancia MapLibre actualizada mediante snapshots.
- `backend/atlas_api/routes/freetext.py`: start, get, answer, SSE e idempotencia.
- `research/dq_pilot_iterative_controller_v1.py`: E0-E3 y artefactos por ronda.
- DQ-PILOT.21/.22: runtime residente y raw privado antes de validación; no se
  repitió Fase B.

Los bloqueos reales son traductor no validado, revisión perceptual no ejecutada,
perfil/autorizaciones GPU ausentes y política de tres generaciones DQ no
autorizada. El servicio anuncia la política como `blocked` hasta cerrar los tres
gates.

## Traducción

Qwen3-8B local ya tiene checkpoint, revisión y manifest fijados para transformación
textual. Es compatible como candidato EN-ES, pero no se midieron memoria incremental,
latencia ni fidelidad como traductor. Compartir el modelo podría evitar otro
checkpoint, pero también prolongaría su residencia y debe medirse dentro del
presupuesto GB10.

Marian `Helsinki-NLP/opus-mt-en-es` probablemente tendría menor memoria que un LLM
causal de 8B, pero el checkpoint, tokenizer, revisión, hashes y runtime local no
existen. No se descargó nada.

Artefactos preparados:

- `config/dq_pilot24_translation_corpus_v1.json`: 12 fuentes y referencias humanas.
- `config/dq_pilot24_translation_validation_protocol.json`: dos revisores ciegos,
  una salida por brazo/caso, cero retry/fallback/reparación.

La comparación conserva polaridad, alternativas, relaciones espaciales, nombres,
incertidumbre y contenido discriminativo. Una salida gramatical no basta. Con Marian
ausente la comparación pareada es no evaluable, no una victoria de Qwen.

El controlador incorpora `AWAITING_TRANSLATION_REVIEW`. Una traducción
`translated_pending_human_review` ya no llega al usuario. La aprobación exige hashes
de fuente/traducción y ocho checks semánticos; cualquier fallo termina sin mostrar
inglés ni reparar la pregunta.

## Calidad de preguntas

`config/dq_pilot24_question_quality_gate_v1.json` separa:

| Nivel | Gate |
|---|---|
| A | Sintaxis interrogativa válida |
| B | Sin referencias internas |
| C | Fundamentada en las cuatro imágenes exactas |
| D | Clara y respondible por una persona |
| E | Potencialmente discriminativa y novedosa |

A+B son automáticos, pero nunca aprueban C+D+E. La revisión perceptual debe incluir
los cuatro SHA-256 Mapillary, panel/generación y una rúbrica completa. `reject` o
`insufficient` conserva el ranking CT2L y termina de forma segura. No se cambió el
validador para aceptar más preguntas ni se añadieron plantillas.

## API y persistencia

Política: `dialogue-vpr-dq-pilot-v1`. Sesión: `dq-iterative-<uuid>`.

| Método | Ruta | Función |
|---|---|---|
| POST | `/api/v1/dialogue-freetext/sessions` | Inicio idempotente |
| GET | `/api/v1/dialogue-freetext/sessions/{id}` | Progreso, pregunta y Top-10 |
| POST | `/api/v1/dialogue-freetext/sessions/{id}/answers` | Respuesta ligada a pregunta |
| POST | `/api/v1/dialogue-freetext/sessions/{id}/stop` | Respuesta stop y retrieval final |
| GET | `/api/v1/dialogue-freetext/sessions/{id}/events` | Historial durable |
| GET | `/api/v1/dialogue-freetext/sessions/{id}/events/stream` | SSE/reanudación |
| GET | `/api/v1/dialogue-freetext/iterative/operations/{op}` | Recuperación de create perdido |
| POST | `.../{id}/panel-reviews` | Revisión operador hash-bound |
| POST | `.../{id}/question-reviews` | Rúbrica perceptual A-E |
| POST | `.../{id}/translation-reviews` | Revisión bilingüe |

`IterativeDialogueSessionService` usa `flock` por sesión, operaciones idempotentes,
escritura atómica y binding por turno, ID y hash de pregunta. La proyección pública
solo contiene Top-10; el ranking completo de 253 y Top-N permanecen en los
artefactos del controlador. Raw, think, scores privados, GT e imágenes de revisión
no se proyectan.

Tras respuesta tres se ejecuta E3 y no se crea panel, turno ni pregunta cuatro. Un
stop conserva la respuesta y también ejecuta una recuperación final.

## Frontend

El panel existente incorpora política DQ, pregunta española, N/3, respuesta,
`Detener diálogo`, procesamiento, errores, transcript y resultado terminal. Cada
snapshot reemplaza `state.results` y actualiza la misma instancia MapLibre. No hay
reranking estático de las cuatro imágenes.

Nginx permite únicamente prefijos DQ loopback y desactiva buffering SSE. La imagen
API empaqueta los módulos propios requeridos, pero Compose real no activa el
servicio ni añade autorizaciones implícitas.

## Pruebas

Ejecutadas sin GPU/modelos:

```text
Python focalizado final (controlador, integración, traducción, API y regresión): 48 passed
Frontend Node: 64 passed, 1 skipped
Vite build: PASS
Chromium + Nginx + MapLibre fixture: DQ_PILOT24_BROWSER_PASS
py_compile: PASS
git diff --check: PASS
```

Chromium verificó un solo MapLibre, Top-10 E0-E3, pregunta 1/3 a 3/3,
respuestas desde navegador, botón stop y ausencia de cuarta pregunta. El primer
check general encontró que el PMTiles de fixture no incluía la capa opcional de
árboles 3D; el check DQ específico no convierte esa ausencia cartográfica en un
fallo del diálogo.

## Arranque

Prueba CPU/browser reproducible:

```bash
docker compose -f compose.app-test.yaml up --build --abort-on-container-exit --exit-code-from browser-check browser-check
docker compose -f compose.app-test.yaml down
```

Tests locales:

```bash
PYTHONPATH=. pytest -q tests/test_dq_pilot12_iterative_controller.py tests/test_dq_pilot24_session_api.py
npm --prefix frontend test
npm --prefix frontend run build
```

No existe todavía un comando honesto de arranque de inferencia real DQ-PILOT.24:
publicarlo ahora eludiría los gates declarados.

## Piloto real pendiente

La consulta recomendada es una development distinta de H33, seleccionada solo
después de revisar disponibilidad de cuatro imágenes Mapillary y sin abrir
H38-H61. No se seleccionó definitivamente ni se ejecutó E0/E1.

Siguiente paso mínimo: autorizar una ejecución aislada del corpus Qwen EN-ES,
medir memoria/latencia y realizar revisión bilingüe. Si no pasa, solicitar por
separado la adquisición fijada de Marian. Solo después deben congelarse revisión
perceptual, consulta development y autorizaciones separadas para Qwen E0, CT2L E0,
DQ-Pilot, traducción, respuesta humana y E1.
