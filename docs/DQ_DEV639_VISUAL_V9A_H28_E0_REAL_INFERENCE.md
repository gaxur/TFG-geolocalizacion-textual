# DQ-DEV.6.39: primera ejecución autorizada V9a H28/E0

## 1. Decisión

```text
VISUAL_V9A_H28_E0_TECHNICAL_FAILED
```

La ejecución fue rechazada dentro de Worker V11 durante la validación de la
autorización, antes de importar/cargar el modelo. No hubo inferencia física,
tokens, raw, outcome ni pregunta.

No se reintentó.

## 2. Identidades

```text
Runtime manifest
e668dd6051265377452942845965d91eee7c62a2886eedb26c493323b2228e84

Ranking H28/E0
7c1f10ffcd50b2b7ff3c65a398508954e930400b4d1222250909d90e5df0f7a6

Policy V9a
4a24a6a45f0f881e267f5aa1b6d7ab2bb5801579e64998efbc1efe41972a6352

Worker V11
8a9ec216bb5c12bb91383506f946f8c178414ff5af371aee3cc98558d97b9676

Outcome v2
2f72daa481e70b211883505554298c47cb7c44ee4ac28216802571d20a95d803

Profile
92fe174d78647f780946b09a718ac2dc600bb53a90cd1e7d5623e3305eedbc1a

Request
2d60ff1f3e50812aeb62d4c15a4b2925d1e2e9a013f3e59a3a8310ee6160273a
```

Las cuatro imágenes D112 accepted, prompt, schema y contexto pasaron el preflight.

## 3. Preflight

Resource preflight inmediato:

```text
a0f6ce0d3d448e9221e7670bef08bd18ed76fecc33afd353a1e75ef5424aa492
```

Docker validate-only efectivo:

```text
/tmp/opencode/dq-dev639-v9a-h28-e0-preflight-v2.json
SHA-256 da99fb55d989b5ef31e8497d9fcc53b15cce09e637fb8f3da60331230031fa4e
```

Comprobó F511, UID/GID, mounts, red, filesystem, XGrammar, imágenes, profile,
request, prompt, schema, cachés y output vacío. Terminó con:

```text
VALIDATION_PASS
gpu_used false
models_loaded false
```

## 4. Autorización

Autorización efectiva v2:

```text
/tmp/opencode/dq-dev639-v9a-h28-e0-authorization-v2.json
SHA-256 a64ec0a920b8f2b36619d43a7d07770a0f818ebf6f2ff48d2cd75d4e8e3792be
```

La v1 se supersedió sin intento al refrescar el preflight.

Presupuesto autorizado:

```text
Qwen textual 0
CT2L 0
Qwen3-VL máximo 1 call/load
512 tokens
0 retries
0 fallback
```

La autorización v2 quedó consumida por el intento y no es reutilizable.

## 5. Fallo

Worker V11 terminó en aproximadamente `1.026,48 ms` con:

```text
autorización/snapshot visual ausente
```

Causa exacta: el documento agregado DQ-DEV.6.39 no incluía los campos obligatorios
que Worker V11 valida antes de model load:

```text
profile_sha256
request_sha256
```

El attempt sí persistió ambos hashes esperados, pero la autorización montada no
los contenía.

Clasificación:

```text
AUTHORIZATION_PROFILE_REQUEST_IDENTITY_MISSING
boundary: worker_input_validation_before_model_import
```

## 6. Outcome

```text
execution.status FAILED
generation.action null
validation.status NOT_RUN
publication.action NONE
final_outcome TECHNICAL_FAILURE
```

No existe `worker/outcome.json` porque el worker abortó antes de crear su output.
El supervisor materializa esta clasificación terminal en el cierre, sin inventar
una salida del modelo.

## 7. Consumo físico real

| Componente | Calls | Loads |
|---|---:|---:|
| Qwen3-8B | 0 | 0 |
| CT2L | 0 | 0 |
| Qwen3-VL-8B | 0 | 0 |

```text
Tokens 0
GPU memory observed null
Raw absent
Retries 0
Fallback 0
```

El campo `budget` del supervisor expresa el máximo autorizado, no consumo. El
consumo observado es cero porque el gate abortó antes del model import/load.

## 8. Resultado de calidad

No hay salida generada. No puede analizarse novedad, permanencia, egocentrismo,
discriminación o grounding.

```text
Pregunta literal: no existe
Evidencias usadas por inferencia: ninguna
Review perceptual: no aplicable
```

El panel preparado permanece únicamente como input congelado no consumido por el
modelo.

## 9. Artefactos

```text
/tmp/opencode/dq-dev638-v9a-h28-e0-run-v1/attempt.json
173a9ca36bc0672a9e00253ec7f1a3b3d283ab3add2b8879ab8add1656f6c31a

/tmp/opencode/dq-dev638-v9a-h28-e0-run-v1/supervisor.json
cad269a3009e4e5d1955264ca3416c52c0e0fef053fefc8a7d06b9fa28e23254
```

Cierre:

```text
/tmp/opencode/dq-dev639-v9a-h28-e0-results-v1/result.json

/tmp/opencode/dq-dev639-v9a-h28-e0-results-v1/manifest.json
SHA-256 8389f3cb37c74324c9807457bf8320f085f423f419f3ca7be91ff6b5819e972b
```

## 10. Corrección prospectiva no ejecutada

Una futura recuperación debe:

1. añadir `profile_sha256` y `request_sha256` a la autorización aprobada;
2. ejecutar un seam con una autorización approved fixture y el mismo gate Worker
   V11, terminando antes de model load;
3. usar nueva identidad de supervisor/autorización/preflight/output;
4. solicitar autorización explícita para repetir la llamada no consumida
   físicamente pero cuyo intento one-shot consumió la autorización.

No se aplica automáticamente.

## 11. Preservación

- V8/V10/V9a/V11 intactos;
- ranking y panel intactos;
- cero GT y H38-H61 sellado;
- runtime V9a no activado;
- cero respuestas humanas y E1;
- sin DQ-Pilot/reranker/OSM;
- sin commit, push, PR o merge.

DQ-DEV.6.39 termina sin inferencia física y sin pregunta.
