# DQ-DEV.6.33: ejecución de recuperación H28/E0 visual V8

## 1. Decisión

```text
VISUAL_V8_H28_E0_RECOVERY_PARTIAL_TECHNICAL_FAILED
```

La recuperación corrigió la publicación atómica de Qwen3-8B y persistió una
reformulación real. La trayectoria se detuvo después, antes de cargar CT2L, por un
fallo OCI al crear un mountpoint anidado bajo el proyecto read-only. Qwen3-VL no
se ejecutó.

No hubo retry, fallback, respuesta humana o E1.

## 2. Precondiciones

Se verificaron antes de la ejecución:

- manifest recovery DQ-DEV.6.32
  `2a6b47c3ac8c93f08fb7e468a9a2fad5341a7b8050ed8e1f0a73ec145f91efd4`;
- F511 exacta;
- Atlas detenido y Ollama vacío;
- cero procesos compute;
- stable-swap-v2 PASS;
- raíz `0750`, owner `1000:1000`;
- seis seams F511 actuales de publicación atómica;
- checkpoints Qwen/CT2L/Qwen3-VL presentes;
- destinos vacíos y sin `attempt.json`;
- dry-run de los tres comandos con `--user 1000:1000`.

Preflight final:

```text
/tmp/opencode/dq-dev633-h28-e0-recovery-preflight-v4.json
SHA-256 2c895d7cb0deab8d5e56bd460c6c84f1fd5ed201efc66c7f57b7e4a5b66d20d8
```

## 3. Autorización

La autorización efectiva fue:

```text
/tmp/opencode/dq-dev633-h28-e0-recovery-authorization-v4.json
SHA-256 41c761c6c381804564ba476ad16641f54724c301122247521d86f229de43913a
```

Las autorizaciones v1-v3 quedaron supersedidas antes de crear intento por
correcciones fail-closed del gate. No consumieron inferencias.

Presupuesto v4:

```text
Qwen textual 1 call/load
CT2L 1 call/load
Qwen3-VL 1 call/load
512 tokens visuales
0 retries
0 fallback
sin batching, respuesta humana o E1
```

Está consumida y no es reutilizable.

## 4. Qwen3-8B textual

```text
status SUCCEEDED
returncode 0
supervisor duration 111.525,48 ms
model generation duration 11.061,99 ms
maximum reported memory 16.028 MiB
model loads 1
physical calls 1
```

La corrección de UID/GID funcionó: `compiled-query.json` se publicó atómicamente.

Reformulación literal:

> I am next to an asphalt road that rises slightly and curves to the right. In front of me, there is a pedestrian crossing marked by white stripes. Across the road, slightly to my left, I see a facade covered with advertising posters and a pharmacy with two signs that read "Farmacia." Next to these establishments, there are several people walking or waiting on the sidewalk. To my right, the road continues between multi-story buildings, with metal bollards next to the sidewalks and a double white line marking the road's path.

Identidad:

```text
text SHA-256 b0919819fccadd7a4209331b9de73c8086596a1d9bbe40faacd49b8e1c23322e
compiled-query SHA-256 be46bc4136ad9431672c36602f36b0f0307783b6fa0f8f10e07f268ba95b2992
model Qwen/Qwen3-8B
revision b968826d9c46dd6066d109eabc6255188de91218
manifest d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570
```

No se revisó semánticamente la reformulación en esta fase; se conserva raw y texto
exactos.

## 5. CrossText2Loc

El request E0 se materializó con el texto Qwen real:

```text
/tmp/opencode/dq-dev632-v8-h28-e0-recovery-run-v1/ct2l/request.json
SHA-256 4af0d4cc69aed50236d13592d0a6dd7b7554d88c298d6ac18dc8f5ece858d8a6
```

Docker falló antes de iniciar el proceso:

```text
returncode 125
OCI runtime create failed
error mounting .../external to /workspace/integrated/external
mkdirat .../workspace/integrated/external: read-only file system
```

Causa: el comando montó primero el worktree integrado completo read-only en
`/workspace/integrated` y después intentó crear/montar targets anidados
`data/checkpoints/external`. `external` no existe en ese worktree; Docker no pudo
crear el mountpoint bajo el parent read-only.

Clasificación:

```text
OCI_BIND_MOUNT_TARGET_CREATION_FAILED
TECHNICAL_FAILED_PRE_MODEL
```

```text
CT2L model loads 0
CT2L physical retrievals 0
ranking persisted false
```

No se reintentó.

## 6. Qwen3-VL y decisión visual

Qwen3-VL no se inició porque CT2L no produjo ranking E0 nuevo.

```text
Qwen3-VL loads 0
Qwen3-VL calls 0
raw visual absent
ASK 0
STOP 0
ABSTAIN 0
ERROR 1
```

No existe pregunta visual literal, evidencia seleccionada, decisión visual o
paquete ciego.

## 7. Consumo físico

| Componente | Calls | Loads | Resultado |
|---|---:|---:|---|
| Qwen3-8B | 1 | 1 | éxito y output persistido |
| CT2L | 0 | 0 | fallo OCI pre-modelo |
| Qwen3-VL-8B | 0 | 0 | no ejecutado |

```text
Total calls 1
Total loads 1
Retries 0
Fallbacks 0
Human answers 0
E1 false
```

El presupuesto no consumido de CT2L/VLM no se reutiliza automáticamente.

## 8. Artefactos

Run:

```text
/tmp/opencode/dq-dev632-v8-h28-e0-recovery-run-v1/
```

| Artefacto | SHA-256 |
|---|---|
| `attempt.json` | `2d17f8aa3160296f0eed914823851240d413430447e9b537de1d2bfc4505515c` |
| `supervisor.json` | `bd14304bace814d1fa205a2720cb0bb24bcbcca253d3ed96c39c11236687129f` |
| `description-original.json` | `1a209dafa459ab38a8dfbadd5c2fe6a993ca1b953efcc86e5246738c443d0f36` |
| `literal-transcript-E0.json` | `e09559cef7ff2cd278e778e21bb1fa47477dda4a34be60d1eda5136d524de32d` |
| `qwen-text/compiled-query.json` | `be46bc4136ad9431672c36602f36b0f0307783b6fa0f8f10e07f268ba95b2992` |
| `qwen-text/telemetry.json` | `eab8f4f59a3ebc2cfe086960106e7795e2cb3931ded2d0f01e98dc126249c549` |
| `ct2l/request.json` | `4af0d4cc69aed50236d13592d0a6dd7b7554d88c298d6ac18dc8f5ece858d8a6` |

Cierre:

```text
/tmp/opencode/dq-dev633-v8-h28-e0-recovery-results-v1/result.json
d5cd50a0e8afa254e9fa86a28d6c7a6eb2fdcc3fba8804f514b739327174c023

/tmp/opencode/dq-dev633-v8-h28-e0-recovery-results-v1/manifest.json
fbaad4875c2e53ac39b5c375ea94201770c3431640bd4fcc2f779f7ef8995ec8
```

## 9. Revisión perceptual

```text
Estado: NOT_APPLICABLE_NO_VISUAL_DECISION
```

No se preparó paquete ciego porque no hubo ASK. No se solicita respuesta humana.

## 10. Corrección prospectiva no ejecutada

Una futura recuperación CT2L debe evitar mounts anidados bajo
`/workspace/integrated` read-only. Opciones mínimas:

- usar una raíz separada, por ejemplo `/workspace/resources`, para
  data/checkpoints/external; o
- asegurar mountpoints existentes en una imagen/worktree adecuado antes de montar.

Debe probarse con un seam Docker CPU usando exactamente el comando CT2L futuro.
Requiere nueva identidad, preflight, autorización y decisión expresa para repetir
CT2L. No requiere repetir Qwen si el nuevo protocolo autoriza reutilizar el output
Qwen congelado; esa decisión debe ser explícita.

## 11. Limitaciones

- H28 sigue siendo development y no valida V8 independientemente.
- No hay ranking E0 nuevo ni contexto visual.
- La reformulación Qwen no se evaluó semánticamente aquí.
- No existe resultado sobre calidad de preguntas V8.
- La trayectoria E0 permanece incompleta.

## 12. Preservación

- cero GT y H38-H61 sellado;
- V8/V10 intactos;
- runtime global desactivado;
- DQ-Pilot/reranker/OSM intactos;
- cero respuesta humana y E1;
- sin commit, push, PR o merge.

La fase se detiene sin reintentar CT2L o iniciar Qwen3-VL.
