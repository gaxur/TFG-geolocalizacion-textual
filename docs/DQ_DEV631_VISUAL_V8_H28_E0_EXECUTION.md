# DQ-DEV.6.31: ejecución limitada H28/E0 visual V8

## 1. Decisión

```text
VISUAL_V8_H28_E0_TECHNICAL_FAILED
```

La trayectoria se detuvo en Qwen3-8B textual después de cargar el modelo y
generar, pero antes de publicar `compiled-query.json`. No se ejecutaron CT2L,
Qwen3-VL, respuesta humana o E1. No hubo retry ni fallback.

## 2. Autorización

La autorización explícita limitaba H28/E0 a:

```text
Qwen3-8B: 1 call / 1 load
CT2L: 1 call / 1 load
Qwen3-VL-8B: 1 call / 1 load
512 tokens visuales
0 retries
0 fallback
sin batching, respuesta humana o E1
```

Las autorizaciones v1 y v2 se supersedieron antes de crear intento por correcciones
pre-ejecución del supervisor. No consumieron presupuesto.

Autorización efectiva v3:

```text
/tmp/opencode/dq-dev631-h28-e0-authorization-v3.json
SHA-256 c12d5322bb61a8ee57d53ecd3c606c81e7475db60dd83fb0c1e10ec076535fca
```

Está consumida y no es reutilizable.

## 3. Preflight

El preflight inmediatamente anterior pasó:

```text
/tmp/opencode/dq-dev631-h28-e0-preflight-v2.json
SHA-256 2e1e458e46627902b4387cec4c300d7e57c079f38f1cc60396740b802e8871ff
```

Verificó:

- Atlas detenido;
- Ollama vacío;
- cero compute;
- RAM/PSI/swap estables;
- Docker F511 exacta;
- Qwen textual, CT2L y V8/V10 íntegros;
- output nuevo ausente;
- ejecución estrictamente secuencial.

El dry-run posterior pasó sin crear output, intento, carga o inferencia.

## 4. Ejecución observada

```text
componente: Qwen3-8B textual
return code: 1
duración supervisor: 98.261,11 ms
muestras GPU: 96
memoria máxima observada: 16.028 MiB
pesos cargados: 399/399
```

El traceback ocurrió después de `generate_prompt()`, al publicar el JSON:

```text
PermissionError:
/run-output/.compiled-query.json.1.tmp
```

El directorio host `qwen-text/` no era escribible por root dentro del contenedor
bajo el mapping utilizado. La salida generada permaneció en memoria y no es
recuperable; no se inventa ni reconstruye.

## 5. Parada fail-closed

El supervisor detuvo la trayectoria inmediatamente:

```text
Qwen textual call/load: 1/1
CT2L call/load: 0/0
Qwen3-VL call/load: 0/0
Retries: 0
Fallbacks: 0
```

`ct2l/` y `visual/` fueron reservados al crear la raíz, pero no contienen ranking
ni worker visual. No se iniciaron esos modelos.

No existen:

- `qwen-text/compiled-query.json`;
- `ct2l/ranking.json`;
- `visual/worker/`;
- `question-policy-decision.json`;
- pregunta ASK/STOP/ABSTAIN;
- paquete ciego;
- respuesta humana;
- E1.

## 6. Persistencia

Run:

```text
/tmp/opencode/dq-dev631-v8-h28-e0-run-v1/
```

Artefactos:

| Artefacto | SHA-256 |
|---|---|
| `attempt.json` | `471238d0ed8a54f9155f02fdf1d9bfc8ce27de20518890e7df11dbc5d96d7aae` |
| `supervisor.json` | `9736fb0c519ace98f4b011aa183666e700daa7be8f8b750f65f29b95da845943` |
| `description-original.json` | `1a209dafa459ab38a8dfbadd5c2fe6a993ca1b953efcc86e5246738c443d0f36` |
| `literal-transcript-E0.json` | `e09559cef7ff2cd278e778e21bb1fa47477dda4a34be60d1eda5136d524de32d` |
| `qwen-text/request.json` | `0ab85bedb57d0318d94707741d86e20aef7bb93a6d2c6d864f8940815c0b024f` |

Cierre:

```text
/tmp/opencode/dq-dev631-v8-h28-e0-results-v1/result.json
d9ed84539f1ca5a34a62da7ff300872f97cd0b8c2bd1521194c474feaa71dd93

/tmp/opencode/dq-dev631-v8-h28-e0-results-v1/manifest.json
7c51ef8ceec87d43e6021481a163c69e4c3b56e15577f44e84b38e485d74ac12
```

## 7. Consumo físico

| Recurso autorizado | Consumido | Restante no ejecutado |
|---|---:|---:|
| Qwen textual calls | 1 | 0 |
| Qwen textual loads | 1 | 0 |
| CT2L calls | 0 | 1 |
| CT2L loads | 0 | 1 |
| Qwen3-VL calls | 0 | 1 |
| Qwen3-VL loads | 0 | 1 |

El presupuesto restante no es transferible ni reutilizable: la autorización era
one-shot y quedó consumida por el intento H28/E0.

## 8. Clasificación

```text
QWEN_TEXT_PUBLICATION_FAILED_AFTER_INFERENCE
```

No es:

- fallo de identidad o checkpoint;
- falta de recursos GPU;
- salida Qwen semánticamente rechazada;
- fallo CT2L;
- fallo Qwen3-VL;
- STOP o ABSTAIN visual.

Es un fallo de infraestructura en publicación atómica post-generación.

## 9. Corrección prospectiva no ejecutada

Una recuperación futura debe garantizar antes de cargar Qwen:

- directorio host escribible por el usuario efectivo del contenedor; o
- alineación explícita de UID/GID; o
- preparación de permisos equivalente validada con exactamente el comando real.

Requiere:

1. identidad nueva del supervisor;
2. preflight nuevo;
3. raíz de output nueva;
4. autorización explícita nueva;
5. decisión expresa sobre repetir la llamada Qwen consumida.

No se aplica automáticamente y no se reanuda CT2L/VLM.

## 10. Preservación

- V8/V10 intactos;
- H28 histórico y rankings previos intactos;
- H38-H61 sellado;
- cero GT;
- selector legacy sin activar V8 globalmente;
- DQ-Pilot/reranker/OSM intactos;
- cero respuestas humanas y E1;
- sin commit, push, PR o merge.

## 11. Verificación final

```text
1 inferencia física Qwen textual
1 carga Qwen textual
0 CT2L
0 Qwen3-VL
0 retries
0 fallbacks
0 procesos compute al cierre
```

La fase termina como fallo técnico y no solicita respuesta humana.
