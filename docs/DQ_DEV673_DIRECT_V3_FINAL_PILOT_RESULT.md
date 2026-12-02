# DQ-DEV.6.73: resultado del piloto final Direct V3

## Estado final

```text
DIRECT_V3_VALID_STOP_NO_RELIABLE_POSITIVE_DIFFERENCE
DIRECT_V3_CLOSED_AFTER_SINGLE_AUTHORIZED_INFERENCE
```

El piloto congelado DQ-DEV.6.72 se ejecutó una vez con Qwen3-VL-8B y los dos
atlas H37 derivados de `thumb_2048_url`. El modelo devolvió un `STOP` completo y
contractualmente válido. No generó ASK, evidencias, alternativas ni pregunta.

No hubo reintentos, fallback, batching, respuesta humana o CT2L E1. La ejecución
terminó a las 20:22 CET, antes del límite operativo de las 20:30.

## Preflight

El preflight se completó a las `2026-11-19T20:18:37+01:00`:

| Comprobación | Resultado |
|---|---|
| Manifest piloto | SHA `5d3c5f13...175b37ff`, PASS |
| Request congelado | SHA `c1039dce...c37ac0`, PASS |
| Atlas A | JPEG RGB 4096×4096, SHA `31bd61cb...f57584`, PASS |
| Atlas B | JPEG RGB 4096×4096, SHA `9515a0bc...191fb2`, PASS |
| Cuatro vistas por grupo | yaw 0/90/180/270, PASS |
| Descripción/historial en prompt | ausentes, PASS |
| GT/rankings/scores en prompt | ausentes, PASS |
| Modelo/tokenizer local | revisión y snapshot autorizados, PASS |
| XGrammar | compilación real, PASS |
| Procesos CUDA ajenos | cero procesos de cómputo, PASS |
| GPU | utilización 0 %, 35 °C, PASS |
| Hora límite | antes de 20:30, PASS |

Los contenedores ajenos activos no aparecían como procesos CUDA y no se detuvieron
ni modificaron.

### Processor multimodal CPU

Antes de cargar pesos se procesaron los dos atlas con `CUDA_VISIBLE_DEVICES=''`:

```json
{
  "status": "PROCESSOR_CPU_PASS",
  "input_tokens": 33142,
  "image_grid_thw": [[1, 256, 256], [1, 256, 256]],
  "pixel_values_shape": [131072, 1536],
  "processor_ms": 1275.161024183035
}
```

Cada atlas produjo una cuadrícula visual 256×256. El total de 131072 filas de
`pixel_values` corresponde a 65536 por atlas. No se alteraron resolución,
presupuesto o configuración para obtener este resultado.

## Ejecución

```text
Modelo: Qwen/Qwen3-VL-8B-Instruct
Revisión: 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
Snapshot: c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe
Precisión: bfloat16
Atención: SDPA
Cargas reales: 1
Inferencias reales: 1
Imágenes: 2
Input tokens: 33142
Output tokens: 75 / 512
Retries: 0
Fallbacks: 0
Batching: no
```

Recursos:

| Métrica | Valor |
|---|---:|
| Carga del modelo | 94516,782 ms |
| Generación | 46357,185 ms |
| Pico CUDA asignado | 28429518336 B |
| Pico CUDA asignado decimal | 28,430 GB |
| Pico CUDA asignado binario | 26,477 GiB |

La métrica CUDA es memoria asignada por PyTorch, no memoria total del sistema ni
un valor de `nvidia-smi`.

## JSON exacto

```json
{
  "action": "STOP",
  "alternative_A": "",
  "alternative_B": "",
  "evidence_A": "",
  "evidence_B": "",
  "neutral_answer": "NONE",
  "public_question": "",
  "reason": "NO_RELIABLE_POSITIVE_DIFFERENCE",
  "visual_difference": ""
}
```

El texto raw conserva espacios y salto antes de `visual_difference`; su contenido
exacto está en `raw-output.json` y su SHA interno es
`0bb19277bacdf7f978621300213ecc1c1ad4f09594874c3bd6997400418346cf`.

## Validación

| Validador | Resultado | Interpretación |
|---|---|---|
| Raw preservado | PASS | Salida decodificada completa conservada. |
| JSON completo | PASS | Un único objeto parseable. |
| XGrammar/schema | PASS | Envelope plano Direct V3 válido. |
| Acción/razón terminal | PASS | `STOP` y razón permitida. |
| Invariantes terminales | PASS | Campos ASK vacíos y neutral `NONE`. |
| Descripción/historial ausentes | PASS | Solo contexto host post-generación. |
| GT/rankings/scores ausentes | PASS | No entraron en el request visual. |
| Evidencias positivas diferentes | NO APLICABLE | No se generó ASK. |
| Coherencia evidencia/alternativas | NO APLICABLE | No se generaron evidencias ni alternativas. |
| Temporalidad/ausencia de encuadre | NO APLICABLE | No se emitió claim visual. |
| Alternativas semánticamente distintas | NO APLICABLE | No se generaron alternativas. |
| Pregunta completa/referencias internas | NO APLICABLE | No se generó pregunta. |
| Novedad | NO APLICABLE | No existe contenido ASK que comparar. |
| Revisión semántica/perceptual | NO APLICABLE | STOP válido sin claims perceptuales. |

## Interpretación

Es una abstención razonable y contractualmente válida, no un fallo técnico:

- la salida terminó mucho antes de 512 tokens;
- JSON, XGrammar y contrato pasaron;
- no hubo truncamiento ni reparación host;
- el modelo eligió explícitamente no afirmar una diferencia positiva fiable;
- evitó fabricar evidencia o una pregunta insegura.

No demuestra que las ubicaciones no tengan diferencias visuales. Demuestra que,
con los dos atlas de mayor calidad disponible y el contrato Direct V3 congelado,
Qwen no seleccionó generativamente un contraste suficientemente fiable.

No existen alternativas o pregunta cuya calidad pueda revisarse. Por ello no se
prepara revisión humana de ASK ni se solicita respuesta.

## Artefactos

Raíz:

`/tmp/opencode/dq-dev673-h37-direct-v3-run-v1/`

| Artefacto | SHA-256 |
|---|---|
| `raw-output.json` | `3fed96faed6b55529e564af9cfce6df0e550695791db333ef6a36d46eedc6409` |
| `decision.json` | `27c3c777af3fe7f6eddd4caf7c9ca92ca156480ef49175dfb0b70aa299507aba` |
| `outcome.json` | `116c3b95bf74c06659c2eb96446e01184d18836dbbfc6b378962e09e58034449` |
| `telemetry.json` | `c09e57f8d58900762e0b645a1765547926ef2cba4d8cfac254fe1ee1924007ea` |
| `validation-report.json` | `c0b750d3210651380e5612f7ebef04d441a3314971b0dbb57ff1e281c322e21e` |
| `final-manifest.json` | `024217ac85cdc6d68c2fc3ebb016c94d5b9733dc5e08e325529224b9510ff382` |

Autorización previa a ejecución:

`config/dq_dev673_direct_v3_gpu_authorization.json`, SHA
`3dfb01f601a1af6dd7959d0a3276c43161b32f423e17d64a680004f525e48ebb`.

Registro de consumo no reutilizable:

`config/dq_dev673_direct_v3_gpu_authorization.consumed.json`, SHA
`55ad2be70eb61be12c0059f16b1310b9cf2247c0ae1d9f7580545f5a2f13a864`.

## Recomendación

Cerrar Direct V3 y los intentos de generación directa. No se justifica repetir la
misma inferencia ni ajustar el prompt con H37. El siguiente trabajo recomendado es
DQ-Pilot bajo una tarea y autorización separadas, conservando este STOP como
resultado negativo válido.

No iniciar automáticamente DQ-Pilot, respuesta humana, CT2L E1 o reranking.
