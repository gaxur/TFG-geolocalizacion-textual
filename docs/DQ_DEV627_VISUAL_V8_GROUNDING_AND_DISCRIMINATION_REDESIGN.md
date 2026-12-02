# DQ-DEV.6.27: rediseño V8 de grounding y discriminación visual

## 1. Decisión

```text
VISUAL_V8_BLOCKED_BY_COHORT
```

La policy V8, el soporte V10, el worker explícito V10 y su integración
validate-only están implementados y pasan CPU. No existe una cohorte development
independiente sin usar disponible para evaluar V8: H26-H37 ya son históricos o
informaron el diseño y H38-H61 continúa sellado.

No se ejecutaron Qwen3-VL, CT2L, Qwen textual o E1.

## 2. Evidencia diagnóstica V7

DQ-DEV.6.26 revisó cinco ASK aceptados automáticamente:

```text
aprobada perceptualmente       1/5
rechazadas perceptualmente     4/5
grounding FAIL                 4/5
presuposiciones FAIL           4/5
discriminación FAIL            4/5
relaciones espaciales FAIL     2/5
contestabilidad FAIL           1/5
observabilidad FAIL            1/5
temporalidad FAIL              1/5
```

Los casos se usaron para identificar patrones generales, no para construir reglas
que aprobasen retrospectivamente preguntas concretas.

## 3. Patrones generales

### Grounding

V7 permitió composiciones semánticamente válidas pero no sustentadas por los
píxeles: farmacia no visible, arco/paso/plaza no observados, pasaje-columnas-
cafetería no acreditados y texto publicitario no legible.

### Presuposiciones

Las preguntas convertían hipótesis visuales en hechos. Mencionar un objeto en una
salida estructuralmente grounded no demuestra que sea visible.

### Relaciones espaciales

Expresiones como `a la izquierda`, `delante`, `a través de` o `al fondo` dependen
de cámara, encuadre y referente. No son automáticamente trasladables a la
perspectiva del usuario.

### Temporalidad

Comercios, publicidad, rótulos y textos exactos pueden cambiar. Su presencia
actual tampoco queda garantizada por una fotografía proxy histórica.

### Contestabilidad y discriminación

Una pregunta puede ser gramaticalmente comprensible y aun no ser contestable in
situ. Un objeto genérico aislado tampoco es discriminativo. En cuatro casos el
rasgo supuestamente distintivo era precisamente el no acreditado.

H36 fue la excepción: infraestructura grande y contrastiva, con rampa descendente
y señales visibles, diferenció las dos vistas. Esta observación inspira una regla
general de preferencia, no un template específico.

## 4. Contrato V8

Se conserva el contrato mínimo V6:

```text
ASK:     action, question, selected_evidence
STOP:    action, reason
ABSTAIN: action, reason
```

Qwen3-VL sigue siendo el único responsable de generar la pregunta. El host:

- no reescribe;
- no sustituye por templates;
- no aplica fallback generativo;
- no repara automáticamente;
- no reintenta.

STOP y ABSTAIN son decisiones válidas y no fallos. No existe tasa mínima de ASK.

## 5. Prompt V8

El prompt exige que ASK:

- se base en objetos y propiedades inequívocamente visibles;
- evite interiores, continuidad fuera de encuadre o naturaleza subterránea inferida;
- no atribuya materiales, estilos o funciones dudosos;
- no use texto literal salvo legibilidad inequívoca;
- combine rasgos permanentes y contrastivos;
- no use un objeto genérico aislado como discriminación;
- evite comercios, publicidad y rótulos como base distintiva;
- evite izquierda/derecha/delante/detrás/al fondo/a través de;
- pueda responderse sin mapa, ubicación conocida o fotografía proxy;
- trate una respuesta negativa como no excluyente.

Favorece geometría vial, fachadas, arcos, soportales, pasajes visibles, balcones,
rampas, señalización fija y estructuras permanentes.

Si las vistas son ambiguas, la cobertura es insuficiente o no existe contraste
fiable, instruye STOP o ABSTAIN.

## 6. Gate CPU V8

`research/dialoguevpr_visual_grounding_v8.py` detecta riesgos verificables sin
píxeles:

- conocimiento externo de ubicación;
- acceso exigido a imagen/foto proxy;
- relaciones dependientes de cámara;
- texto exacto;
- comercio/publicidad mutable como rasgo distintivo;
- inferencias fuera de encuadre;
- pregunta genérica sin atributo contrastivo;
- forma no directamente observacional.

Una pregunta que supera el gate conserva:

```text
perceptual_grounding: requires_independent_pixel_review
object_visibility_verified_by_cpu: false
discriminative_utility_verified_by_cpu: false
proxy_perspective_equals_user_perspective: false
```

Por tanto, los tests CPU no se presentan como garantía de grounding visual.

## 7. Implementación

| Componente | Ruta | SHA-256 |
|---|---|---|
| Policy V8 | `research/dialoguevpr_visual_grounding_v8.py` | `3b259666eb183763b2561290150c566c4607511a0eb128202ed6d024223e4a73` |
| Support V10 | `research/dialoguevpr_visual_worker_v10.py` | `f2c000b4e13876554ee60b31dcd236f28851de1d84a80619951b5885c08faa57` |
| Worker V10 | `scripts/qwen3_vl_visual_question_worker_v10.py` | `3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546` |

Worker V10 es explícito: no usa `replace`, `exec(compile)` o wrappers dinámicos.
Mantiene la misma carga congelada de Qwen3-VL, XGrammar, 512 tokens, SDPA,
bfloat16, cero retries y raw-first.

`finalize_generated_v10` persiste `raw-output.json` antes de schema, contrato V6,
gate V8, materialización, sidecar o respuesta. Un rechazo posterior conserva raw y
crea `failure.json`; un ASK válido queda marcado para revisión perceptual.

V5/V6/V7, Worker V9 y todos los resultados históricos permanecen sin cambios.

## 8. Pruebas CPU

Trece pruebas específicas cubren:

- texto exacto no acreditado;
- comercio/cartel mutable;
- relaciones de cámara ambiguas;
- dependencia de fotografía proxy;
- inferencia fuera de encuadre;
- pregunta genérica;
- objeto cuya visibilidad CPU no puede demostrar;
- ASK válido pendiente de píxeles;
- STOP válido;
- ABSTAIN válido;
- persistencia raw antes de rechazo;
- ruta completa ASK/STOP/ABSTAIN;
- prompt sin reescritura y worker explícito.

Resultado:

```text
13 passed
```

## 9. Integración validate-only

Se materializó un fixture técnico en:

```text
/tmp/opencode/dq-dev627-v8-integration-v1/
```

H28 se reutiliza únicamente para validar hashes, imágenes y wiring. El manifest lo
declara `H28_REUSED_FOR_VALIDATE_ONLY_NOT_EVALUATION`; no aporta evidencia de
calidad V8 ni pertenece a una futura cohorte.

Identidades:

```text
manifest.json
a9e49a180f4f53792765ba6cb86b054dad1b813ef8cf0a50ad93837c34643d9a

profile.json
0a62f0c56e7b7d1839330325463f4af46f4a4abdd22d1b7e0a66ec969327f004

request.json
d4c87c2ba2654abd4ae7ae6727de0534fc908496332d57e34a26ee04402f3b30
```

La autorización está `PENDING_NEW_EXPLICIT_AUTHORIZATION`, con `approved=false`,
`gpu_authorized=false`, `maximum_calls=0` y `maximum_model_loads=0`.

Worker V10 retornó:

```text
VALIDATION_PASS
gpu_used false
models_loaded false
raw_output_persistence first_post_generation_action
perceptual_grounding requires_independent_pixel_review
```

No se creó output de ejecución.

## 10. Protocolo futuro

`future-evaluation-protocol.json` predeclara:

- selección anterior a inferencia;
- consulta development nueva, no H26-H37;
- ranking exhaustivo congelado sin GT;
- mínimo dos proxies cacheados distintos;
- geometría y secuencias elegibles;
- selección sin píxeles ni outputs de modelo;
- cero retries/fallback/batching;
- una llamada por consulta y 512 tokens;
- revisión perceptual ciega obligatoria;
- métricas ASK/STOP/ABSTAIN/rechazo y ocho dimensiones perceptuales.

Prohíbe H26, H27, H28-H37, H38-H61, GT, referencias, E1, DQ-Pilot, Qwen textual y
ajuste del prompt tras resultados.

## 11. Bloqueo de cohorte

La auditoría encontró:

- H26/H27: históricos y usados;
- H28/H29/H31/H33/H36/H37: cohorte V7 que originó el diagnóstico V8;
- H30/H32/H34/H35: no pertenecen a la cohorte DQ-DEV.5.9 disponible;
- H38-H61: sellado y no abierto.

No existe material development independiente suficiente. Reutilizar H28-H37
sería una evaluación circular; abrir H38-H61 violaría el encargo.

El protocolo queda:

```text
status: BLOCKED_NO_UNUSED_DEVELOPMENT_COHORT
available_independent_query_ids: []
decision_required: acquire_or_authorize_new_development_material_without_opening_H38_H61
```

Se requiere una decisión humana sobre nueva adquisición/selección development.
Esta fase no inicia automáticamente esa tarea.

## 12. Diferencias V7/V8

| Aspecto | V7 | V8 |
|---|---|---|
| Grounding CPU | contestabilidad y contrato | riesgos de grounding explícitos, sin fingir píxeles |
| Texto exacto | podía pasar | rechazado sin acreditación perceptual |
| Comercio/carteles | revisión posterior | no pueden ser base distintiva |
| Perspectiva | proxy declarada | acceso a foto y relaciones de cámara bloqueados |
| Genericidad | revisión discriminativa | genérico sin contraste se rechaza |
| STOP/ABSTAIN | válidos | promovidos cuando no hay contraste fiable |
| Audit | answerability V7 | señales V8 + revisión perceptual obligatoria |
| Worker | V9 | V10 explícito, raw-first |

## 13. Limitaciones

- Las reglas léxicas pueden producir falsos positivos/negativos.
- “Visible” y “discriminativo” requieren inspección perceptual; CPU no los prueba.
- V8 no ha ejecutado una sola inferencia real.
- No hay métricas de calidad V8.
- Los trece tests son de contrato y regresión, no validación científica.
- El patrón proviene de cinco casos development y no se extrapola.

## 14. Preservación

- V5/V6/V7 y Worker V9 intactos;
- rankings, cohorte, preguntas y revisiones externas intactos;
- H26/H27 y D098 intactos;
- H38-H61 sellado;
- cero GPU, inferencias, CT2L, Qwen textual o E1;
- sin commit, push, PR o merge.

## 15. Verificación

```text
13 tests V8 PASS
validate-only PASS
py_compile PASS
git diff --check PASS
output de ejecución ausente
zero compute processes
```

La integración técnica está preparada, pero la evaluación autorizada permanece
bloqueada hasta disponer de una cohorte development nueva e independiente.
