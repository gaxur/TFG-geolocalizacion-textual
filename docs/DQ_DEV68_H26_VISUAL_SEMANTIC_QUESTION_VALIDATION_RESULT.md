# DQ-DEV.6.8: generación semántica visual H26/E0

## 1. Decisión

```text
H26_VISUAL_E0_FAILED
```

La policy V2 mejoró de forma observable la pregunta producida por Qwen3-VL: pasó
los controles de presuposición, coherencia de tipo, español, Unicode y exposición
de aliases en la propia pregunta. Sin embargo, el objeto ASK completo fue
rechazado antes de publicación por dos problemas independientes:

1. la justificación contiene el alias interno `I1`;
2. `O5`, `O6`, `O7` y `O8` pertenecen a C3, no al par seleccionado C1/C2.

El worker preservó el raw y falló cerrado. No existen `response.json` ni
`commit.json`, no se presenta la pregunta al usuario y no hay retry.

## 2. Análisis de DQ-DEV.6.7

La salida anterior tenía cuatro problemas:

- pregunta definida que presuponía un establecimiento visible;
- petición de nombre clasificada como `visual_attribute`;
- aliases en la justificación;
- carácter espurio `吻` al final de la justificación.

Se distinguieron dos fronteras:

- `candidates`, `images` y `osm_evidence` son campos estructurados internos y
  deben contener aliases para grounding y trazabilidad;
- `question` y `justification` son lenguaje natural interpretable por personas y
  no deben revelar aliases, IDs, coordenadas, ranking, scores o GT.

Los aliases estructurados no se consideran filtración.

## 3. Prompt y policy V2

Nueva identidad:

```text
policy_id      dialoguevpr_qwen3_vl_visual_questions_v2
policy_version 2.0.0
prompt_version dialoguevpr-qwen3-vl-visual-question-v2
```

El prompt indica expresamente que Mapillary es evidencia aproximada de candidatos
y no la posición exacta del usuario. Prioriza formulaciones abiertas,
condicionales o de presencia sin imponer una plantilla.

También exige:

- no asumir visibilidad de objetos proxy;
- no pedir texto pequeño salvo diferencia claramente legible;
- coherencia entre presencia, atributo, signage, proximidad y relación espacial;
- no repetir aliases estructurados en campos naturales;
- STOP cuando no haya pregunta segura y contestable;
- español comprensible y ausencia de residuos corruptos.

Qwen3-VL continúa decidiendo ASK/STOP, candidatos, imágenes, OSM, tipo, pregunta y
justificación. El host no genera ni reescribe preguntas.

## 4. Validador semántico V2

El validador se ejecuta después de JSON Schema y antes de materialización o
publicación. Comprueba conservadoramente:

- aliases internos en `question`/`justification`;
- IDs reales, coordenadas, ranking, scores y GT;
- caracteres de control y carácter final CJK aislado;
- presuposiciones definidas inequívocas;
- petición de nombre/rótulo frente a `text_or_signage`;
- preguntas de presencia frente a `object_presence`;
- color/forma/material frente a `visual_attribute`;
- relaciones espaciales inequívocas frente a `spatial_relation`.

No prohíbe Unicode legítimo ni nombres extranjeros. No repara salidas. STOP solo
valida sus campos naturales aplicables.

Componentes:

| Componente | SHA-256 |
|---|---|
| Policy/prompt semántico V2 | `53f583e3ca551f93bdf617fa119c7b760d77994312d7bf9fdbcd9039efae5769` |
| Soporte worker V3 | `23f273d97bf7c9241116b7bf0004e9dd6bc5056cfe1b44f373af678a5256f672` |
| Worker V3 | `89563192ae0321d97fd4bda2caa61307dad39ee62503ec6c94f8e13606d548d2` |
| Supervisor contenedor | `f756255809224ab4c80fdaf9a692425696237d257c6cee5ab9f2e91a3ee2c45d` |
| Launcher | `f295f361324c0c83b459668a9fac271262a40122d690b5d5559b1ed744a948ad` |

## 5. Perfil e inputs

```text
profile SHA 8fcd287cbb1a59e8cca1be4dd9859a1a5fe4803c8057559d62abb4a871cd05dd
plan SHA    72b16b69669e6c4acca1d4821d15a36cbff2fc548363450ef4f3d3f20fe75680
request SHA 9b0002f1ded997aff3e0d58e7528dec6361fa93665f1ca91451b8ff7eb35000a
```

Se conservaron:

- Qwen3-VL-8B y revisión `0c351dd...`;
- BF16, SDPA, XGrammar y 512 tokens;
- panel I1-I4 y revisión humana;
- ranking A3/E0;
- contexto, aliases, schema y cache manifest byte-exactos;
- evidencias visuales/OSM originales;
- cero GT, fallback o respuestas históricas.

## 6. Tests

Las pruebas CPU cubren:

- ASK y STOP correctos;
- pregunta condicional y de presencia;
- signage y atributo visual;
- presuposición definida;
- incoherencia tipo-contenido;
- aliases permitidos en estructura y rechazados en texto libre;
- GT, coordenadas y carácter espurio;
- Unicode legítimo y nombre extranjero;
- no reparación y raw durable;
- regresión exacta DQ-DEV.6.7;
- rechazo antes de `response.json`;
- seguridad Docker/Triton y autorización consumida.

El resultado final de suite se registra en la sección 13.

## 7. Validate y preflight

`validate-only` pasó dentro de F511 con:

```text
semantic policy      v2
maximum_new_tokens   512
raw persistence      before_parse
model loads          0
physical calls       0
CUDA initialized     false
```

```text
validate supervisor e763a8c635ad15cda03e3e1f2ba7465b51022ae1ea0d32f804add804c6f637e7
```

El primer `stable-swap-v2` quedó BLOCKED por un span transitorio de RAM de 5,07
GB, sin compute, PSI, reclaim, swap u OOM. Se preservó:

```text
c28a2a1eba1f74bd045723c4122d7d747e5f73f6d08f13fc357a895e582dbdbd
```

Tras esperar diez segundos, se repitió solo el gate CPU sin cambiar umbrales. El
segundo preflight pasó con aproximadamente 97,0 GB disponibles y span de 57 MB:

```text
ac7d07b6e0e4bfbd2b9d80b948ed5c289de1fdb864d9712a0523e0f4dd4e4925
```

Atlas estaba detenido y no había procesos compute.

## 8. Autorización

```text
/tmp/opencode/dq-dev68-h26-visual-authorization-v1/authorization.approved.json
SHA-256 89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89
```

Una carga/llamada, 512 tokens, cero retries, red/GT/H38-H61/fallback/CT2L/Qwen
textual prohibidos. Las cuatro autorizaciones anteriores constan consumidas.

## 9. Inferencia real

```text
model loads                         1
physical generation calls           1
output tokens                        201
maximum new tokens                   512
termination reason                   stop_token
automatic retries                    0
model load                            99,831 s
generation                            23,517 s
first token                           3,712 s
tokens/s after first                  10,100
XGrammar calls                        201
XGrammar total                        11,380 s
worker elapsed                        124,559 s
supervisor elapsed                    146,715 s
maximum observed GPU memory           18.312 MiB
```

El raw JSON es sintácticamente completo y pasó schema. El validador V2 lo rechazó
antes de materialización por `justification:internal_alias`.

## 10. ASK original rechazado

```text
action        ASK
candidates    C1, C2
images        I1, I2
OSM evidence  O1-O8
question type object_presence
```

Pregunta raw exacta:

> ¿Ves un edificio de esquina con fachada curva y balcones de barandillas negras?

La pregunta por sí sola pasa:

- formulación abierta de presencia;
- ausencia de presuposición definida;
- coherencia con `object_presence`;
- español comprensible;
- ausencia de aliases, IDs, coordenadas, ranking, scores, GT o corrupción.

No se publica porque el ASK completo no cumple el contrato.

## 11. Bloqueos del objeto completo

Validador post-run:

```text
/tmp/opencode/dq-dev68-h26-visual-run-v1/result-validation.json
SHA-256 3d876fe2da033ce90c1484e1f977e6c841c2e1168dc16be8411b707b853041ab
```

Checks:

```text
JSON Schema                    PASS
question semantic safety      PASS
candidate-image grounding     PASS
justification semantic safety FAIL
OSM grounding                 FAIL
raw preserved                 PASS
no automatic repair           PASS
stop token below budget       PASS
```

Bloqueos exactos:

```text
justification:internal_alias
osm_grounding: O5, O6, O7, O8 pertenecen a C3, no a C1/C2
```

La justificación escribió `I1` pese a la instrucción de no repetir aliases. Las
refs OSM O1-O4 pertenecen a C1; O5-O8 pertenecen a C3. C2 no tiene refs OSM en
este contexto. El host no elimina refs ni reescribe la justificación.

## 12. Artefactos

```text
attempt.json           6c941259b022b6b31c072b8ccf6812738babce1d1ba390362aa7412ce0b2c30a
supervisor.json        47e9e011a4a887f04f1f0651e5deead437dd9ecdc12f06dc2fa59ba0b5bd179a
raw-output.json        103f6963268449fdc8d2a528b09d211438df12126fdb63ddcf871ad1eeb0395e
failure.json           caf6763ea0fd71223bd6afcb6dd8e3726f977fe2384818de22d51ae41e1f6ad1
telemetry.json         c7f2e8577c64c8780323e3f401f351aa031e894d995365377cdb0e1ac2457388
result-validation.json 3d876fe2da033ce90c1484e1f977e6c841c2e1168dc16be8411b707b853041ab
```

No existen `response.json` ni `commit.json`. Los artefactos del worker son `0644`.

## 13. Integridad y próximo paso

H26 histórico, H27, D098, H28-H37 y H38-H61 permanecen intactos. Atlas está
detenido; no hay compute al cierre. No se ejecutó E1, DQ-Pilot, CT2L adicional,
Qwen textual, fallback, reparación o segunda inferencia.

La mejora de prompt solucionó los tres defectos de la pregunta visible de
DQ-DEV.6.7. El siguiente bloqueo está en consistencia global del objeto: aliases
en justificación y OSM refs fuera del par elegido. Una fase futura debería
reforzar explícitamente esos invariantes en generación/validación; no se reintenta
automáticamente.

## 14. Verificación final

```text
112 tests PASS
2 warnings deprecación SWIG, no bloqueantes
py_compile PASS
git diff --check PASS
```

Al cierre, F511 conserva su image ID, los tres contenedores Atlas siguen `exited`
y no existen procesos compute GPU.
