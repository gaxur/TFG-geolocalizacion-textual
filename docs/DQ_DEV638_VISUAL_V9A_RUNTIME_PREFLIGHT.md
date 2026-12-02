# DQ-DEV.6.38: preflight final del runtime visual V9a

## 1. Decisión

```text
VISUAL_V9A_RUNTIME_READY_FOR_AUTHORIZATION
```

El paquete V9a, cuatro evidencias D112 accepted, comando Docker F511, Worker V11,
visor ciego, supervisor one-shot y solicitud pending están preparados. No se
ejecutó inferencia ni se cargó modelo.

## 2. Identidades verificadas

```text
Ranking H28/E0 real
7c1f10ffcd50b2b7ff3c65a398508954e930400b4d1222250909d90e5df0f7a6

DQ-DEV.6.37 manifest
f027f3f2b66d42b1a018f9fb412e01fadc4fedbdb71b08c82ebc539b65c5f617

Adaptive selection
1bd8ec41c2ef0a8f9ad107d7887178f17312765536b1bbaa7716cbda20ed349c

Policy V9a
4a24a6a45f0f881e267f5aa1b6d7ab2bb5801579e64998efbc1efe41972a6352

Support V11
6bced8dbbc60427eb0551e5527d3f30795d03e31e6fe086a1b8dfa4e06c7986c

Worker V11
8a9ec216bb5c12bb91383506f946f8c178414ff5af371aee3cc98558d97b9676

Outcome v2
2f72daa481e70b211883505554298c47cb7c44ee4ac28216802571d20a95d803
```

Prompt, schema, context, aliases, cache manifest, request y profile coinciden
byte-exactamente con DQ-DEV.6.37 v2.

## 3. Contexto visual

V9a amplió determinísticamente Top-10 → Top-20 → Top-50:

```text
Top-10 D112 accepted 0
Top-20 D112 accepted 2
Top-50 D112 accepted 5
selected window Top-50
selected candidates 4
```

Evidencias congeladas:

| Rank | Imagen | Geometría | Review | Secuencia |
|---:|---|---|---|---|
| 14 | `325716336550397` | supported | accept | `Rd4Nag...` |
| 17 | `284824823192165` | supported | accept | `Wj7MtQ...` |
| 29 | `1073198773173279` | limited | accept | `M05EET...` |
| 33 | `633353605560805` | supported | accept | `DMYBm3...` |

Verificado:

- cuatro candidatos distintos;
- cuatro SHA distintos;
- cuatro secuencias distintas;
- todas las posiciones ≤50;
- cache/size/SHA íntegros;
- D112 `selected` y review `accept`;
- geometría supported/limited;
- cero GT;
- ranking completo no modificado.

La review D112 es input histórico de selección, no confirmación perceptual nueva.

## 4. Prompt y schema

Prompt V9a:

```text
2.108 caracteres
275 palabras
descripción original: 1 aparición
```

La descripción está etiquetada como contexto humano, no evidencia visual. Se pide
un único contraste nuevo y STOP/ABSTAIN si no está sustentado.

El schema permanece ASK/STOP/ABSTAIN V6, con aliases del panel V9a. No se amplió
el payload generativo innecesariamente.

## 5. Docker F511 real

Comando compartido:

```text
scripts/dq_dev638_visual_runtime.py
SHA-256 b071c20d78ed13c3119daf7c6096cd44cf0c4a0d425f1e6e83551f2b185792c3
```

Entrypoint:

```text
scripts/run_dq_dev638_visual_container.py
SHA-256 8942b08e622dc8d14d44bf6643a9efca2c2565bd717fd3b9ea46b6ad5ce2e0b6
```

Configuración:

- F511 exacta `sha256:0775ff...aff72`;
- `--user 1000:1000`;
- `--network none`;
- root filesystem read-only;
- capabilities dropped;
- tmpfs `/tmp` noexec y Triton exec;
- entorno/cache dq66;
- código `/workspace/code:ro`;
- package, imágenes, modelo y XGrammar read-only;
- output `/run-output:rw`;
- un único `PYTHONPATH=/workspace/code:/opt/dq622-deps`.

Validate y execute comparten mounts/env/workdir/entrypoint. Solo execute añade GPU
y validate añade `--validate-only`.

## 6. Validate-only

Se ejecutó dentro de F511:

```text
VALIDATION_PASS
worker explicit_v11
policy v9a
outcome question-policy-outcome-v2
raw_first true
gpu_used false
models_loaded false
```

No se creó `/worker`, raw, telemetry, outcome o intento. No se inicializó CUDA ni
se generaron preguntas.

## 7. Visor local

```text
/tmp/opencode/dq-dev638-v9a-runtime-v1/blind-review/index.html
```

Incluye únicamente cuatro vistas V1–V4, sin GT, coordenadas, candidatos, ranks,
scores o históricos. Los campos de review están vacíos.

```text
review_performed false
grounding_confirmed false
```

Mantiene separadas review D112 histórica, review diagnóstica nueva, validación CPU
y futura revisión perceptual independiente.

## 8. Supervisor prospectivo

```text
scripts/run_dq_dev638_v9a_once.py
SHA-256 544e5ddcd01535e49bc867e669cd7d583f3f2c94c6c1f98b5476252561b0881a
```

El dry-run construye exactamente un comando V11. No contiene Qwen textual ni
CT2L. En DQ-DEV.6.38 `execute` está bloqueado.

## 9. Solicitud pending

```text
/tmp/opencode/dq-dev638-v9a-runtime-v1/authorization.request.json
```

```text
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
qwen_text_calls 0
ct2l_calls 0
qwen3_vl_calls 0
```

Presupuesto futuro propuesto, no autorizado:

```text
Qwen3-VL calls 1
Qwen3-VL loads 1
max_new_tokens 512
retries 0
fallback 0
```

Nueva raíz futura vacía:

```text
/tmp/opencode/dq-dev638-v9a-h28-e0-run-v1
```

## 10. Compatibilidad

Outcome v2 conserva proyección legacy ASK/STOP/ABSTAIN/ERROR. FreeText-v1 abre
turno solo para ASK publicado, termina fail-closed diferenciado en
VALIDATION_REJECTED y mantiene fallo técnico para TECHNICAL_FAILURE.

V8 y Worker V10 conservan hashes históricos y siguen sin ser sustituidos.

## 11. Identidad final

```text
/tmp/opencode/dq-dev638-v9a-runtime-final-manifest-v1.json
SHA-256 e668dd6051265377452942845965d91eee7c62a2886eedb26c493323b2228e84
```

```text
VISUAL_V9A_RUNTIME_READY_FOR_AUTHORIZATION
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
attempt_created false
models_loaded 0
physical_inferences 0
```

## 12. Limitaciones

- D112 es review development histórica, no grounding nuevo.
- El visor está pendiente de review humana.
- H28 informó diseño V9a y no puede confirmar mejora.
- V9a no tiene inferencias reales.
- Top-50 accepted reduce profundidad frente a V8, pero no garantiza contraste.
- Outcome legacy aún proyecta rechazo como ERROR para consumidores antiguos.

## 13. Siguiente paso

Requiere autorización explícita nueva ligada al manifest final para una única
inferencia V11, 512 tokens, cero retries/fallback, sin Qwen textual/CT2L/E1. No se
activa automáticamente al superar validate-only.

## 14. Preservación

- GPU/inferencias/cargas/descargas: 0;
- GT false y H38-H61 sellado;
- V8/V10 intactos;
- runtime V9a no activado;
- sin DQ-Pilot, reranker, OSM o E1;
- sin commit, push, PR o merge.
