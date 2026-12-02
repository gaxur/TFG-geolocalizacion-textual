# DQ-PILOT.22: persistencia privada pre-validación y auditoría

## Resultado

```text
PRIVATE_RAW_BEFORE_HOST_VALIDATION
REJECTED_GENERATION_AUDITABLE
HOST_VALIDATION_UNCHANGED
NO_PRIVATE_REASONING_LEAK
CPU_REGRESSION_PASS
HISTORICAL_ARTIFACTS_PRESERVED
GPU_NOT_USED
H33_NOT_EXECUTED
```

Se corrigió el orden transaccional de una generación DQ-Pilot. Toda llamada a
`generate()` que retorna raw debe comprometerlo de forma privada y durable antes
de ejecutar `validate_native_question()`. Una pregunta rechazada queda auditable,
pero no publicable.

## Causa raíz

El orden anterior en `DQPilotRuntime.execute()` era:

```text
generate
incrementar contador
validate_native_question
persistir raw privado
```

En DQ-PILOT.21, H28 llegó a `generate_calls=2`, pero
`validate_native_question()` lanzó `question:internal_reference` antes de la
persistencia. Solo quedaron `failure.json` y `release.json`; raw, tokens, pregunta
nativa y think se perdieron.

No se reconstruyó ni se infirió esa salida perdida.

## Nuevo orden

```text
RESERVED
GENERATE_STARTED
model.generate
PRIVATE_RAW_COMMITTED
VALIDATION_STARTED
HOST_ACCEPTED o HOST_REJECTED
PUBLIC_PROJECTION_COMMITTED, solo ACCEPT
TERMINAL_COMMITTED
```

Después de `generate()`:

1. se calcula SHA del raw;
2. se escribe `private/native-output.json`;
3. se escribe `private/generation-metadata.json`;
4. se escribe `private/raw-commit.json`;
5. se verifica la cadena de hashes;
6. se ejecuta el validador host;
7. se escribe siempre `host-decision.json`;
8. solo ACCEPT crea `generation-projection.json`;
9. ACCEPT/REJECT crean `terminal-commit.json`.

## Archivos modificados

- `research/dq_pilot_generation_transaction_v1.py`, nuevo;
- `research/dq_pilot_gb10_runtime_v1.py`;
- `research/dq_pilot_resident_session_v1.py`;
- tests DQ-PILOT.22;
- simulador CPU de rechazo residente.

## Durabilidad y privacidad

`DurableJsonWriter` aplica:

- directorios privados `0700`;
- ficheros `0600`;
- temporal único con UUID y `O_EXCL`;
- `flush` + `fsync(file)`;
- permisos antes de publicar;
- rename;
- `fsync(directory)`;
- verificación SHA post-publicación;
- no-clobber/idempotencia por hash;
- error estructurado por fase.

Si falla persistencia privada:

- no se ejecuta validación host;
- no se publica pregunta;
- el runtime entra en fallo;
- se intenta release;
- la generación queda incierta/no repetible automáticamente.

Raw y think no aparecen en decisión host, failure, journal, commit terminal,
proyección pública, stdout o stderr de los tests.

## Decisión host

Nuevo contrato:

```text
dq-pilot-host-decision-v1
```

Contiene:

- request SHA;
- raw commit SHA;
- ACCEPT/REJECT;
- reason codes;
- pregunta pública solo para ACCEPT;
- `publishable`;
- validator contract;
- retry automático prohibido.

Las reglas host no cambian. No se reescribe, repara, traduce o acepta una pregunta
inválida.

## `question:internal_reference`

El regex actual, sin cambios, rechaza términos completos:

```text
imagen, imágenes, foto, fotografía, cámara, candidato,
ranking, rank, score, alias, mapillary,
candidate place, image, photo, picture, camera
```

Se mantiene `re.I` y boundaries `\b`.

Fixtures positivos:

- “Which candidate image has an arch?”;
- “Can you see this photo?”;
- “Which camera view shows a tower?”;
- “Does Candidate Place 2 have balconies?”;
- “Which ranking is correct?”;
- “Is this Mapillary picture curved?”;
- “camera-shaped sign”, porque contiene el token completo `camera`.

Fixtures negativos:

- “Is there an arched entrance?”;
- “Can you see a stone facade?”;
- “photographic mural”, que no contiene el token completo `photo`;
- “candidate street”, porque solo `candidate place` está en el patrón inglés.

La política es léxica y conservadora y puede producir falsos positivos en frases
como `camera-shaped`. No se modifica porque no existe evidencia suficiente de un
error contractual. La salida H28 original no está disponible y no se usa para
ajustar el regex.

## Journal y resume

El journal distingue:

- `RESERVED`;
- `GENERATE_STARTED`;
- `PRIVATE_RAW_COMMITTED`;
- `VALIDATION_STARTED`;
- `HOST_ACCEPTED` / `HOST_REJECTED`;
- `PUBLIC_PROJECTION_COMMITTED`;
- `TERMINAL_COMMITTED`;
- `UNCERTAIN`.

Recuperación:

| Estado | Acción |
|---|---|
| `GENERATE_STARTED` sin raw | `UNCERTAIN_NO_RETRY` |
| `PRIVATE_RAW_COMMITTED` | repetir solo validación CPU |
| `HOST_ACCEPTED` | completar proyección pública |
| `HOST_REJECTED` | devolver terminal, sin publicar |
| `PUBLIC_PROJECTION_COMMITTED` | completar commit terminal |
| `TERMINAL_COMMITTED` | reutilizar/verificar |

`resume_validation()` lee el raw desde el commit durable y nunca llama al backend.

El journal residente clasifica un rechazo terminal como completed/rejected, no
como generación incierta. Los estados con raw committed pero decisión pendiente
quedan `RECOVERY_REQUIRED_NO_GENERATE`.

## Fault injection

Se probaron fallos en:

- write;
- `fsync(file)`;
- rename;
- `fsync(directory)`;
- caída tras generate y antes de raw;
- caída tras raw y antes de validar;
- caída tras ACCEPT y antes de proyectar;
- caída tras proyección y antes de commit;
- destino divergente/idempotencia.

Todos bloquean publicación o re-generación según la fase alcanzada.

## Simulación CPU residente

Raíz:

`/tmp/opencode/dq-pilot22-rejected-resident-cpu-v1/`.

Resultado:

```text
REJECTED_GENERATION_AUDITABLE
model_loads=1
generate_calls=2
gpu_used=false
real_model_inference=false
scientific_evidence=false
```

El segundo request ficticio fue rechazado por referencia interna y conserva:

| Artefacto | SHA-256 |
|---|---|
| Report | `4d57eb5c0114d3547b1b0b04693a11d58b58b321c8e2a7344fc6e5df72be844b` |
| Private raw | `12115d0a43db06eca3cdd42c5999872dbd0a94401fe9376628e07a15b65474b3` |
| Private metadata | `061ff86e85270d6ad231281950e02b19316a6aab5a53e2b81b803aed5a3e30e8` |
| Raw commit | `643d77ad43683f7bc5c40a4b24ecb41e3d37eb226073ae2738e44668e2b568c4` |
| Host decision | `897377fb1a480c99e91c0bca9448de5c59d695a108364626f9b2827f4e762390` |
| Terminal commit | `3a02851f8007009fdebff721e15eabecd0e56c7aeee1c70f61affdc106171e4e` |

No existe proyección pública para el request rechazado. `PRIVACY_PASS`.

## Tests

Se cubren:

- aceptación;
- rechazo por referencia interna;
- rechazo de formato;
- persistencia pre-validación;
- write/fsync/rename/fsync-dir;
- cuatro puntos de crash/resume;
- reanudación de validación sin generate;
- privacidad, permisos y hashes;
- rechazo sin proyección pública;
- dos requests residentes con segundo rechazado;
- release ante fallo de persistencia.

Resultado:

```text
109 passed
py_compile: PASS
JSON: PASS
git diff --check: PASS
PRIVACY_PASS
GPU/modelos/inferencias=0
```

## Integridad histórica

Se verificaron sin modificar:

- DQ-PILOT.18 final `4730d13a...0fb1`;
- DQ-PILOT.19 simulación `77ed14b3...33ed4`;
- DQ-PILOT.20 package `cbd5d5e2...a6ed`;
- DQ-PILOT.21 final `d45390af...09ad`;
- DQ-PILOT.21 postflight `edb3ac3c...830bf`.

## Recomendación

La validación técnica de residencia de DQ-PILOT.21 se conserva:

- una carga;
- dos generate;
- mismo modelo/proceso;
- monitor PASS;
- memoria y release observados.

No se consiguió validar publicación/auditoría completa de dos preguntas porque H28
se perdió. Si el objetivo inmediato es estudiar residencia, **no hace falta repetir
DQ-PILOT.21**. Si se necesita validar dos resultados auditables o avanzar a Fase C,
sí hace falta una nueva Fase B one-shot-resident autorizada con esta corrección.

Validación científica de calidad permanece pendiente en ambos casos. No se ha
preparado autorización GPU nueva.
