# DQ-DEV.6.43: implementación offline de DialogueVPR V9b

## 1. Estado

```text
V9B_IMPLEMENTED_OFFLINE_TESTED_FIXTURES_PENDING_REAL_INFERENCE
```

V9b se implementa como rama independiente. No modifica V8, V9a, Worker V10 o
Worker V11 y no está activada por defecto. No se ejecutaron modelos, CUDA, GPU,
Qwen textual, CT2L o E1.

## 2. Cambio funcional

V9b separa en una misma salida estructurada:

1. comparación interna de candidatos;
2. rasgo estable objetivo;
3. observaciones ligadas a candidato e imagen;
4. grupos A/B potencialmente discriminables;
5. pregunta pública dirigida al usuario;
6. respuesta neutral explícita.

La comparación interna nunca se publica. La pregunta pública no puede mencionar
imágenes, fotografías, vistas, aliases, candidatos o Mapillary.

## 3. Contrato compacto

Un `ASK` contiene:

```text
action
stable_feature: kind, text
observations[2]: candidate, image, group, feature, verifiability,
                 reliability, perspective_dependency, osm_evidence
groups: A/B con answer y candidate aliases
neutral_answer
public_question
```

`STOP` y `ABSTAIN` conservan únicamente `action` y `reason`.

Familias estables iniciales:

```text
ROAD_GEOMETRY
FACADE_FORM
PERMANENT_STRUCTURE
FIXED_SIGNAGE
STREET_FURNITURE
```

Esto no demuestra que las observaciones del modelo sean correctas; quedan
`eligible_for_independent_pixel_review`.

## 4. Grounding y discriminación CPU

Los validadores comprueban:

- candidato e imagen asociados;
- candidatos e imágenes distintos;
- grupos A/B no solapados;
- respuestas A/B distintas y presentes en la pregunta;
- neutral `Ambas, ninguna o no puedo comprobarlo`;
- observaciones `OBSERVED`, fiabilidad no baja y perspectiva `NONE`;
- correspondencia entre familia OSM y `stable_feature`;
- novedad respecto a descripción e historial;
- pregunta observacional de una sola interrogación;
- ausencia de referencias proxy/internas;
- ausencia de relaciones egocéntricas no verificadas;
- ausencia de temporales, comercios y continuidad fuera de encuadre.

La ausencia en una vista parcial no se interpreta como inexistencia. V9b no
permite descartes duros de candidatos.

## 5. Selección visual

El builder usa inicialmente una imagen aceptada por candidato, SHA íntegro,
secuencia distinta y ventanas Top-10/20/50. Exige mínimo dos candidatos y prefiere
cuatro. No selecciona una segunda imagen automáticamente ni después de observar
la salida.

La falta de cobertura produce abstención pre-modelo. El ranking CT2L completo se
conserva y ningún candidato se elimina por no tener Mapillary.

Una futura variante de dos imágenes por candidato debe ser un brazo separado y
predeclarado, limitado a perspectivas complementarias cuando la primera tenga una
carencia de cobertura conocida antes de generar preguntas.

## 6. Worker e integración

Worker V12 es explícito y conserva:

- BF16/SDPA y checkpoint Qwen3-VL-8B congelado;
- XGrammar;
- 512 tokens máximos;
- cero retry/fallback;
- raw-first;
- outcome v2;
- commit solo para ASK/STOP/ABSTAIN válidos;
- rechazo separado de fallo técnico.

`VisualV9bQuestionPolicyAdapter` implementa `QuestionPolicyPort`. El núcleo
FreeText-v1 existente realiza el ciclo:

```text
ranking E0 → pregunta V9b → respuesta humana literal → Qwen textual → CT2L E1
→ nueva decisión V9b o parada
```

La implementación offline prueba el puerto con fakes deterministas; no prueba que
los modelos reales mejoren CT2L.

## 7. Fixtures y pruebas

Las fixtures `NDEV-*` bajo `tests/fixtures/visual_v9b/` son nuevas y sintéticas.
No usan H28 ni H38-H61.

Pruebas positivas:

- ASK de fachada curva frente a recta;
- STOP y ABSTAIN;
- raw-first y outcome/commit;
- respuesta neutral libre y transición E0→E1;
- package piloto pending con presupuesto cero.

Pruebas adversariales:

- primera/segunda imagen;
- coches/autobuses;
- farmacia/cartel/toldo;
- derecha del usuario;
- mismatch de imagen;
- grupos solapados;
- respuestas idénticas o ausentes de la pregunta;
- rasgo ya conocido;
- observación de baja fiabilidad;
- perspectiva sin resolver;
- evidencia OSM de candidato o familia incorrectos;
- H28 como piloto.

## 8. Piloto real propuesto

`config/dialoguevpr_v9b_pilot_protocol.json` propone seis consultas nuevas
`NDEV-*`, una carga total y una inferencia por consulta, 512 tokens, cero retry,
fallback o batching.

Presupuesto efectivo actual:

```text
model loads 0
calls 0
physical inferences 0
```

El piloto queda bloqueado hasta disponer de material development nuevo con ranking
exhaustivo congelado, evidencia visual autorizada y revisión pre-pregunta. H28 no
puede usarse para optimización o piloto y H38-H61 permanece sellado.

## 9. Revisión del piloto

Por consulta se medirán:

- ASK generado/publicable;
- grounding fotográfico independiente;
- novedad;
- contestabilidad directa;
- estabilidad temporal;
- discriminación potencial;
- seguridad espacial;
- abstención apropiada/excesiva;
- rechazo y fallo técnico;
- tokens, latencia y memoria.

Pasar el gate CPU no basta. Las preguntas requieren revisión humana ciega de
píxeles antes de afirmar grounding o utilidad.

## 10. Prueba iterativa posterior

Tras congelar y revisar un ASK real V9b:

1. conservar ranking inicial;
2. recoger respuesta humana literal, incluida neutral;
3. reinterpretar texto una sola vez;
4. ejecutar CT2L exhaustivo actualizado;
5. conservar ambos rankings/scores;
6. reconstruir panel desde el ranking nuevo;
7. preguntar o parar según presupuesto;
8. abrir referencia solo después de congelar rankings.

La evaluación debe informar mejoras y degradaciones, no seleccionar retrospectivamente
la mejor ronda.

## 11. Archivos

- `research/dialoguevpr_visual_v9b.py`
- `research/dialoguevpr_visual_worker_v12.py`
- `scripts/qwen3_vl_visual_question_worker_v12.py`
- `src/tfg_phase0/question_policy_v9b.py`
- `src/tfg_phase0/visual_question_runtime_v9b.py`
- `scripts/prepare_dq_dev643_v9b_pilot.py`
- `config/dialoguevpr_v9b_pilot_protocol.json`
- `tests/fixtures/visual_v9b/`
- `tests/test_dq_dev643_v9b.py`

## 12. Limitaciones

- cero inferencias V9b reales;
- observaciones del modelo no verificadas perceptualmente;
- pesos/umbrales no calibrados;
- una imagen/candidato no garantiza cobertura;
- no existe aún cohorte NDEV elegible;
- utilidad geográfica posterior a respuesta no evaluada;
- V9b no está congelada, validada ni integrada en runtime por defecto.
