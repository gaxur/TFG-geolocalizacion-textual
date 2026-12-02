# DQ-DEV.6.72: Mapillary 2048 y último piloto Direct V3

## Resultado

```text
MAPILLARY_2048_ACQUIRED
HIGHRES_VISUAL_INPUT_READY_GPU_NOT_AUTHORIZED
DIRECT_V3_HIGHRES_PILOT_PREPARED_NOT_GPU_AUTHORIZED
```

Se adquirieron mediante la API oficial las dos variantes `thumb_2048_url`
autorizadas. Se generaron ocho perspectivas rectilíneas y dos atlas, se preparó
una revisión humana 1024/2048 y se congeló una única inferencia Direct V3. No se
ejecutaron GPU, modelos, respuestas humanas ni CT2L E1.

## Autorización y preflight

Autorización:

`config/dq_dev672_mapillary_2048_authorization.json`

El preflight confirmó antes de red:

- IDs exactos `164032475645528` y `1103156960095151`;
- único campo visual `thumb_2048_url`;
- máximo dos descargas y cero reintentos;
- credencial local presente sin mostrarla ni persistirla;
- ninguna copia 2048 equivalente en las cachés buscadas;
- destinos DQ-DEV.6.72 ausentes;
- prohibición de originales, endpoints alternativos y URLs temporales;
- originales 1024 fuera del destino y con hashes históricos intactos.

Resultado: `PREFLIGHT_PASS_NO_NETWORK`. Después se realizaron exactamente dos
consultas de metadata y dos descargas desde las URL oficiales devueltas. El
manifest no conserva esas URL.

## Adquisición 2048

Raíz:

`/tmp/opencode/dq-dev672-h37-mapillary-2048-v1/`

| Grupo | ID Mapillary | Resolución | Bytes | SHA-256 |
|---|---|---:|---:|---|
| A | `164032475645528` | 2048×1024 | 316432 | `16b692275856f6c87da3a6224d81448796f5b4a08d75a2b2971c6d2053126d9e` |
| B | `1103156960095151` | 2048×1024 | 274436 | `af6d601b09b045d03bb30a2d736b753c32bc90077f096283a458eabdf15a49db` |

Ambas son JPEG RGB progresivas, equirectangulares, sin EXIF y con resolución
fuente reportada 5660×2830. No se solicitó ni obtuvo el original 5660×2830.

Manifest SHA-256:

`1f94fee53431edf7440469e8ac436e4b448881adbdc7c555bfa20d731be7753e`.

Los JPEG 1024 históricos conservan:

- A: `f4b126b126b9bf14d37862bc9c93726b12f67154ec459798881364c92b001862`;
- B: `8f68c78817a4074ce52ed006a3fedaf662812c17095d12c6fd7a8c577821eae7`.

## Perspectivas y atlas

Se reutilizó `research/equirectangular_projection_v1.py`:

```text
yaw = 0, 90, 180, 270 grados
pitch = 0 grados
roll = 0 grados
HFOV = 90 grados
salida por perspectiva = 2048×2048
interpolación = bilinear_horizontal_wrap_vertical_clamp
```

La salida 2048 evita una reducción adicional durante esta transformación, pero no
recupera detalle ausente ni equivale al original 5660×2830. Cada atlas coloca las
cuatro perspectivas sin reescalarlas en una lámina 4096×4096.

Raíz:

`/tmp/opencode/dq-dev672-h37-visual-input-v1/`

| Artefacto | SHA-256 |
|---|---|
| Atlas A 4096×4096 | `31bd61cbf3b826dbcb11a4ce9a468b4177efc5455e7fd345bb8e185adaf57584` |
| Atlas B 4096×4096 | `9515a0bcb1f81a50564b0c8bbac6ffd89a1468604f59f5cf267d20cce5191fb2` |
| Package ciego | `3f4fbfda1e5c9b070cc02830f8892275407285c00e08a1d2f8b811a9c5727d11` |
| Manifest visual | `d5e9affbf8c3face286662a796caf2a3a4cce122644aae9f9b2597d05c83cfa3` |

Los ocho hashes y parámetros individuales están en `blind/package.json`.

## Comparación de calidad

La comparación automática se limita a integridad, resolución, dimensiones,
proyección y trazabilidad. No se usa una métrica de bordes como selector, porque
podría premiar ruido o compresión en vez de detalle arquitectónico útil.

Hechos verificables:

| Aspecto | 1024 | 2048 |
|---|---:|---:|
| Panorama | 1024×512 | 2048×1024 |
| Perspectiva | 1024×1024 | 2048×2048 |
| Atlas | 2048×2048 | 4096×4096 |
| Cobertura horizontal | cuatro yaw, 360° | cuatro yaw, 360° |
| Proyección/FOV | idénticos | idénticos |

La fuente 2048 contiene el doble de muestras por eje que la miniatura 1024. Esto
justifica estudiarla, pero no demuestra mejor nitidez perceptual después del
processor multimodal. Distorsión geométrica, contexto y política de yaw son
iguales. Compresión y desenfoque del proveedor pueden seguir limitando detalle.

Interfaz ciega:

`/tmp/opencode/dq-dev672-h37-visual-input-v1/blind/quality-review.html`

Comando:

```bash
python -m http.server 8772 \
  --bind 127.0.0.1 \
  --directory /tmp/opencode/dq-dev672-h37-visual-input-v1/blind
```

Abrir `http://127.0.0.1:8772/quality-review.html`. Compara por grupo los cuatro
yaw y el atlas, y exporta una revisión sin promoción automática.

## Atlas elegido

El piloto congelado usa los atlas derivados de `thumb_2048_url` porque:

- ambas adquisiciones oficiales completaron integridad y dimensiones;
- aportan mayor muestreo fuente verificable;
- incluyen exactamente las mismas cuatro orientaciones por candidato;
- no seleccionan una orientación mediante GT o inspección favorable;
- mantienen una sola entrada visual agrupada por candidato.

La elección es provisional y metodológica, no una afirmación de mejor calidad. Si
la revisión humana rechaza 2048, debe prepararse un piloto 1024 nuevo y con hashes
distintos; no se sustituirán los archivos congelados.

## Piloto Direct V3

Raíz:

`/tmp/opencode/dq-dev672-h37-direct-v3-pilot-v1/`

Incluye:

- `request.json`: prompt/schema Direct V3 y dos atlas;
- `host-validation-context.json`: descripción original solo para novedad host;
- `perceptual-review.schema.json`: revisión independiente;
- `manifest.json`: identidad y presupuesto;
- `authorization.request.json`: GPU pendiente;
- `media/`: copias hash-bound de los dos atlas.

El prompt no contiene descripción, historial, GT, rankings, ontología cerrada o
plantillas. Qwen decide libremente `ASK`, `STOP` o `ABSTAIN`. El host rechaza
temporalidad, ausencia, evidencias/alternativas equivalentes, preguntas
incompletas, referencias internas y copia del contexto conocido. Un ASK válido
queda todavía pendiente de revisión semántica y perceptual.

El Worker `scripts/qwen3_vl_direct_v3_worker.py` soporta `--validate-only`. Ese
modo verificó hashes y compiló XGrammar con el tokenizer local antes de Torch/GPU:

```text
VALIDATION_PASS_NO_GPU
images = 2
xgrammar = compiled
effective_inferences = 0
```

## Presupuesto GPU pendiente

```text
Modelo: Qwen/Qwen3-VL-8B-Instruct
Revisión: 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
Snapshot SHA-256: c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe
Precisión: bfloat16
Atención: SDPA
Cargas: 1
Inferencias: 1
Entradas: 2 atlas 4096×4096
Máximo de salida: 512 tokens
Retries: 0
Fallbacks: 0
Batching: no
Red: no
```

La memoria CUDA exacta, tokens visuales, resize efectivo y latencia se medirán si
se autoriza la ejecución. La referencia histórica de carga es aproximadamente
17,6–17,8 GB CUDA y 87–98 s, no una medición de este piloto.

Manifest del piloto:

`5d3c5f1325bcc1b24d29d9a37685990cb5daae0d6a1004502b5ca6cd175b37ff`.

Request:

`c1039dceb920a5e41d7104202b158618d8a77314de30e7f95e28a0ec20c37ac0`.

Solicitud GPU pendiente:

`d2869ec2670c15a9478f1ad392fd5ce2031f8500c24d676992e3e9cb60f211ae`.

## Validación CPU

```text
19 passed
py_compile: PASS
XGrammar/tokenizer local: PASS
JavaScript parse: PASS
HTTP smoke: PASS, 22 recursos
git diff --check: PASS
GPU/modelos: 0
```

No se abrieron H38–H61 ni I01–I20. No se usó GT. Direct V1/V2, V9d-r4,
frontend, DQ-Pilot y reranker no se modificaron.

## Próximo paso mínimo

Completar la revisión humana 1024/2048. Si no rechaza el atlas 2048, solicitar una
autorización GPU one-shot independiente para exactamente el manifest y request
anteriores. No ejecutar respuesta humana ni CT2L E1 aunque se obtenga ASK hasta
superar validación automática y revisión semántica/perceptual independiente.
