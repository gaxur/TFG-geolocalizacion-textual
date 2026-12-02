# DQ-DEV.6.23: inferencia visual V7 sobre la cohorte congelada

## 1. Decisión

```text
VISUAL_V7_READY_FOR_PERCEPTUAL_REVIEW
```

Se completaron seis inferencias físicas, una por consulta y sin retries. Cinco ASK
superaron las validaciones automáticas y quedaron pendientes de revisión
perceptual independiente. El ASK de H37 fue rechazado automáticamente y no se
reformuló.

## 2. Identidades congeladas

| Artefacto | SHA-256 |
|---|---|
| Campaign manifest v4 | `dbbe36467581be120ebd55463b5c23886b74202242e07461e8ddcbff67e5be48` |
| Authorization request | `b9fb29e16f19811a746ccf7d775ab88ff3a53bdc9452892a65c97e87b887bf31` |
| Policy V7 | `8446dae2d77d3e62c7d7b9788b8e165d918090fbddccc4ec5d58ed7f75fb1b52` |
| Worker V9 | `5c9a561e3ec45ff4a769c9d6eebf0ffbbc020e9cc464a4ae65909621d4036eb7` |
| Worker support V9 | `b05fc7315b2d4f678810d3b60fa6e842c9a025783267ed30fe75f86389c8bbd7` |
| Cohorte | `57fecb72a9074c5ec5454cbb7d032f0011daff09f27b20358d441e22599c84bc` |
| Rankings manifest | `94324000e452e0a7c60bf8edae6097fb2e7eea2eccbb53c9c6b80c4e45acfdb9` |
| Protocolo | `d841651d7bfe236b37b73b29f9e3214549b29ab835ddb77e570102f9eeeacdf9` |
| Contrato dq66 | `c04bdfa9877f05cb529b34fd3579af9efbb360454322cbac28c415ea767a88c0` |

El modelo fue `Qwen/Qwen3-VL-8B-Instruct`, revisión
`0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, snapshot
`c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe`.
Docker F511 conservó ID
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`.

## 3. Regresión histórica

El test DQ-DEV.6.0 consultaba el directorio vivo de rankings y esperaba que H28
no tuviera run. DQ-DEV.6.20 materializó ese ranking posteriormente, por lo que la
aserción histórica pasó a depender incorrectamente del estado actual.

Se conservó la aserción, pero se trasladó a un fixture temporal que representa el
snapshot DQ-DEV.6.0. No se eliminaron tests ni se modificaron rankings o resultados
históricos. La suite `tests/test_dq_dev6*.py` pasó con `223 passed` antes de GPU.

## 4. Autorización y preflight

Autorización inicial:

```text
/tmp/opencode/dq-dev623-v7-authorization-v1/authorization.approved.json
SHA-256 d90e013edfcec77682944b3bd03d478f68fc9e2fb3d45ab3f8606ad0aa22a204
```

Se materializaron seis call IDs deterministas y permisos one-shot. No se
reutilizaron las autorizaciones DQ-DEV.6.21 ni el intento H28 histórico.

Preflights previos a H28:

```text
Equivalent Docker:
c2396e415e7fc8f1976471efc8b2f06a59cdaa8009df85379cd724c818820944

stable-swap-v2:
8f6631a2337a0fe35aad6a72e8eca107ef05d1d9cab9faf08be847a099773a81
```

Ambos pasaron con Atlas detenido, cero compute, F511 exacta, entorno `dq66-*`,
Triton ejecutable y outputs nuevos.

## 5. Incidencia H28 y continuación

H28 completó la inferencia, persistió raw, telemetry, response, audit sidecar y
commit, pero el supervisor host no pudo leer `telemetry.json`: los archivos
creados por root quedaron `0600`. No se repitió H28.

Un contenedor sin GPU cambió únicamente permisos a lectura. Los hashes de los
artefactos se conservaron. Se reconstruyó un supervisor desde telemetry y commit:

```text
/tmp/opencode/dq-dev622-v7-runs-v4/H28/supervisor.json
SHA-256 daf10e67e36de51b49022e6778ed06b5d067666892337dd0a7ec5e95b90daa46
```

La memoria GPU H28 queda `null`, porque las muestras del supervisor no se
persistieron antes del error host. No se inventa una medición.

El entrypoint se corrigió prospectivamente para publicar JSON `0644` en `finally`
y pasó validate-only real sobre H29 sin GPU. Se creó una autorización de
continuación limitada a H29/H31/H33/H36/H37:

```text
/tmp/opencode/dq-dev623-v7-authorization-v2/authorization.approved.json
SHA-256 3b2debe41011e00ca65f36f96bd4824e5c6b3e42612ba4d091f2b0e0a2b5de41
maximum_calls 5
h28_retry_permitted false
```

El preflight de recursos v2 pasó con SHA-256
`83e3d70e6f64b914aace7cab44f7fa498f88dabb2210831c213114308d8487e3`.

## 6. Ejecuciones

| Query | Estado | Tokens | Load ms | Generation ms | Supervisor ms | GPU MiB |
|---|---:|---:|---:|---:|---:|---:|
| H28 | SUCCEEDED | 194 | 98151,09 | 22882,38 | 122117,00 | no persistida |
| H29 | SUCCEEDED | 143 | 99339,58 | 17300,87 | 141441,23 | 18056 |
| H31 | SUCCEEDED | 145 | 95330,43 | 17167,23 | 135367,42 | 17884 |
| H33 | SUCCEEDED | 211 | 96498,12 | 24571,27 | 145716,73 | 18468 |
| H36 | SUCCEEDED | 127 | 94264,94 | 15717,07 | 134238,79 | 18056 |
| H37 | REJECTED | 169 | 92994,53 | 19466,24 | 137384,68 | 17884 |

Total: 989 tokens, seis cargas, seis inferencias, cero retries, cero fallback y
sin batching. H37 es rechazo automático post-raw, no fallo técnico.

## 7. Preguntas exactas

**H28, aceptada automáticamente**

> ¿Hay un edificio con balcones de hierro forjado y una fachada con un letrero de farmacia visible en la imagen?

**H29, aceptada automáticamente**

> ¿Hay un arco de piedra que atraviesa un edificio y permite ver una plaza con un edificio de fachada rojiza y balcones?

**H31, aceptada automáticamente**

> ¿Hay un pasaje cubierto con entrada enmarcada por columnas de piedra, situado delante del edificio y a la izquierda de la cafetería?

**H33, aceptada automáticamente**

> ¿En la intersección de la calle, hay un edificio con fachada amarilla y una ventana grande con un cartel que dice 'A tu lado, para que cumplas tus ilusiones'?

**H36, aceptada automáticamente**

> ¿En la imagen se observa una estructura arquitectónica con un pasaje subterráneo y una señalización de altura y velocidad en la acera?

**H37, rechazada automáticamente**

> ¿Hay una parada de autobús con techo de cristal y estructura metálica en la acera, junto a un edificio con balcones?

Motivo: `question:spatial_relation_requires_separate_evidence_contract`. El raw
se conservó y no se reformuló.

## 8. Persistencia y validación

Las seis llamadas persistieron raw atómicamente antes del postprocesamiento. Los
cinco commits aceptados enlazan por SHA-256 raw, response, audit sidecar y
telemetry. En H28/H29/H31/H33/H36 pasaron:

- JSON Schema y contrato V6;
- grounding;
- seguridad semántica;
- contestabilidad V7;
- estabilidad temporal automática;
- integridad textual y materialización lossless;
- ausencia de fallback, repair automático y leaks declarados.

H37 falló el contrato V6 después de raw-first. No se publicaron response, sidecar
o commit para ese caso.

## 9. Métricas N=6

```text
ASK raw                         6/6
STOP                            0/6
ABSTAIN                         0/6
ASK aceptados automáticamente   5/6
ASK rechazados automáticamente  1/6
fallos técnicos                 0/6
no ejecutadas                   0/6
temporary-only                  0/6
revisión perceptual pending     5/6
```

Artefactos agregados:

```text
/tmp/opencode/dq-dev623-v7-results-v1/metrics.json
SHA-256 d4ffa120f74662dec7a7a174130da3cc0f23526671c4612c528958a912daae6e

/tmp/opencode/dq-dev623-v7-results-v1/campaign-run-v2.json
SHA-256 3da04564314f66e4c1e21823709c33949b6fcde515258a514f2a0bde645c4360

/tmp/opencode/dq-dev623-v7-results-v1/manifest.json
SHA-256 133f86b030509bf2ab58dc2f5d164d3f674bcf5e0d4c6c74af5efd15d863f025
```

`campaign-run-v2.json` corrige el call ID H28 del resumen v1 desde el
`attempt.json` consumido. El resumen v1 se conserva sin sobrescribir.

No se afirma mejora de Recall@K.

## 10. Paquetes ciegos

Se generaron paquetes para H28/H29/H31/H33/H36 bajo:

```text
/tmp/opencode/dq-dev623-v7-results-v1/blind-review/
```

Incluyen pregunta exacta, proxies por symlink, hashes, categorías OSM y rúbrica.
Ocultan GT, coordenadas, IDs reales, rankings, scores e históricos. Todos tienen:

```text
status PERCEPTUAL_REVIEW_PENDING
perceptual_review_performed false
answer_question false
advance_e1 false
```

No se realizó ni simuló revisión perceptual.

## 11. Preservación y límites

- H26/H27, D098 y H38-H61 permanecen intactos;
- no hubo CT2L adicional, Qwen textual, DQ-Pilot, E1 o respuestas humanas;
- Atlas quedó detenido y no hay procesos compute al cierre;
- V7, prompts, schemas, cohorte, rankings y protocolo no cambiaron;
- no se hicieron commits, push, PR o merges.

Los cinco ASK aceptados solo son elegibles para revisión independiente. Su
grounding fotográfico, observabilidad y capacidad discriminativa no se consideran
confirmados hasta esa revisión.

## 12. Verificación final

```text
223 tests DQ-DEV.6.x PASS
py_compile PASS
git diff --check PASS
seis raw persistidos
cinco commits íntegros
cinco paquetes ciegos pending
cero compute al cierre
```

La fase se detiene sin iniciar E1 ni solicitar respuestas humanas.
