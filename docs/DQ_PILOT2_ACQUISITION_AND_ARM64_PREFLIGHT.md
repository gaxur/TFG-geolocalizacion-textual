# DQ-PILOT.2: adquisición y preflight ARM64 de DQ-Pilot

## Resultado

```text
OFFICIAL_DLGPR_CODE_ACQUIRED_AND_VERIFIED
DQ_PILOT_CONFIG_TOKENIZER_PROCESSOR_ACQUIRED
DQ_PILOT_WEIGHT_SHARDS_BLOCKED_INSUFFICIENT_PERSISTENT_DISK
H27_D112_PANEL_4_OF_4_PREPARED
ZERO_SHOT_HOST_ADAPTER_CPU_VALIDATED
GPU_AND_INFERENCE_NOT_AUTHORIZED_OR_USED
```

Se adquirió el código oficial en el commit autorizado y la configuración ligera
del checkpoint oficial en la revisión fijada. No fue posible descargar los cuatro
shards de pesos porque el volumen persistente dispone de 6,61 GB y los pesos
requieren 16,58 GB. No se intentó una descarga parcial, no se borraron artefactos
ajenos y no se usó `/dev/shm` como almacenamiento temporal no persistente.

No se descargaron DQ-Cities, GSV-Cities, CMPL, LongCLIP, answerer o checkpoints
alternativos. No se ejecutaron GPU, modelos, inferencias o entrenamiento.

## Código oficial

Checkout:

`/tmp/opencode/external-dlgpr-61f101c`

```text
Repositorio: https://github.com/Graysonggg/DlgPR
HEAD: 61f101cd7078d97e592dc3730310c4187929ba12
Tree: 9b5c69311aa117e93a31a51906f3db9db2019a53
Tamaño checkout: 22.579.963 B
Estado: detached, limpio
Licencia: MIT
```

Hashes auditados:

| Archivo | SHA-256 |
|---|---|
| `README.md` | `0b4aa8301ea4d02b9e7cd833817332d172e66116572232a91c9a7158015e5297` |
| `LICENSE` | `ef20de8f06adfcb5262f0a2d22a14153959b280eabbb8161f0048a917a9e5852` |
| `requirements.txt` | `d0f99c08e759094ad0533d46fd8b8574874bb8807d385cad5f5df17de569cb03` |
| `evaluation/dialogue.py` | `d3e65ffacbc5998034855d21fb283068e388ee84a2994a38bfdac20bb4d4d000` |
| `dialogue/retrieval_utils.py` | `7963cf6ada13297f7ba75a0f470bed962b501bf47a379299039242dd98d99961` |
| `training/grpo/questioner_prompt.txt` | `b5b01a780cda8116c2d8aadbdcc9e2fb9a46538db3b1fff07133509d2e57ca54` |

No se modificó el checkout externo.

## Checkpoint

Ruta parcial autorizada:

`/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce`

Revisión:

`cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`.

Se descargaron únicamente config, índice, tokenizer, processor, template y
vocabularios, 15.941.873 B. No se descargaron shards `.safetensors`.

Archivos principales:

| Archivo | SHA-256 |
|---|---|
| `config.json` | `cf9a1cfd3a1e30928894bd17e5e6e0f934067b1805388f152e7ea1025fd25a53` |
| `model.safetensors.index.json` | `4be35310ddc165e46e88de4c3fec8c1210014b0b8717f4544d82cc740814ae0c` |
| `preprocessor_config.json` | `c1c9d43adb750cc52f317b130734fefa8edba78a5814066f6c10ecc1826e98af` |
| `tokenizer.json` | `9c5ae00e602b8860cbd784ba82a8aa14e8feecec692e7076590d014d7b7fdafa` |
| `chat_template.jinja` | `a0bc6f6fc7a29a80017a433e8f03a1cc1236e838a944a2d034295a60c4f2fddb` |

### Shards esperados

| Shard | Bytes | SHA-256 LFS |
|---|---:|---|
| `model-00001-of-00004.safetensors` | 4.968.243.304 | `0b1ad543bfb04df37e421d79d734d92bfc97e049cff29698ee0b40e229777b32` |
| `model-00002-of-00004.safetensors` | 4.991.495.816 | `006fcfec693e689d8a0897d8885c737afc79bd316b51d7d1c73f3807e9859137` |
| `model-00003-of-00004.safetensors` | 4.932.751.040 | `4085adf2f29ae496e13c3f5929d6054003c08e59f6fbc7ab915821ce1f44945a` |
| `model-00004-of-00004.safetensors` | 1.691.924.384 | `ca2531310ae63010c9022b57a4e7504ccc9924f73b040ecfab65d2dc15a7e65e` |

Total del índice: **16.584.333.312 B**, 8.292.166.656 parámetros.

Estado correcto:

```text
CHECKPOINT_METADATA_VERIFIED
CHECKPOINT_WEIGHTS_MISSING
CHECKPOINT_INTEGRITY_NOT_COMPLETE
```

## Bloqueo de almacenamiento

```text
Filesystem persistente disponible: 6.607.691.776 B
Pesos requeridos:               16.584.333.312 B
Déficit mínimo:                  9.976.641.536 B
```

Se recomienda disponer de al menos 18 GB persistentes libres antes de reanudar,
para pesos y margen de publicación/verificación. `/dev/shm` tiene capacidad, pero
es RAM temporal y no se utilizó sin autorización expresa.

## Compatibilidad ARM64/GB10

Entorno observado:

```text
Arquitectura: aarch64
GPU: NVIDIA GB10
Driver: 580.173.02
Compute capability: 12.1
PyTorch: 2.11.0+cu130
CUDA build: 13.0
SDPA: disponible
Transformers global: 5.9.0
```

El config local carga como:

```text
Qwen2_5_VLConfig
Qwen2_5_VLForConditionalGeneration
Qwen2_5_VLProcessor
Qwen2VLImageProcessor
Qwen2Tokenizer
SDPA supported = true
```

Esto demuestra compatibilidad estructural de config, tokenizer y processor, no
carga de pesos ni compatibilidad GPU completa.

### Divergencia de versiones

- requirements oficiales: Transformers 4.55.2;
- `config.json` declara 4.57.1;
- entorno global observado: 5.9.0.

El processor funciona con 5.9.0, pero el piloto no debe depender silenciosamente
del entorno global. Se requiere un entorno aislado y un smoke local posterior.

### Dependencias mínimas para inferencia directa

Necesarias:

- Python aislado;
- PyTorch compatible con GB10;
- Transformers con Qwen2.5-VL;
- tokenizers;
- safetensors;
- Pillow;
- SDPA.

No necesarias para una inferencia directa secuencial:

- SGLang;
- vLLM;
- FlashAttention;
- `qwen-vl-utils`;
- CMPL/LongCLIP;
- answerer Qwen2.5-3B;
- DQ-Cities/GSV-Cities.

La wheel FlashAttention oficial es x86_64 y no se instalará/compilará. Transformers
puede cargar Qwen2.5-VL con SDPA directamente, pero falta verificarlo con pesos.

Plan reproducible:

`config/dq_pilot2_arm64_runtime_plan.json`.

## Fidelidad al formato oficial

Fuente: `evaluation/dialogue.py` y `dialogue/retrieval_utils.py` del commit fijado.

Formato:

1. system prompt oficial que exige `<think>` y `<question>`;
2. una de tres instrucciones oficiales;
3. texto `Candidate Place N:` seguido de cada imagen;
4. cuatro imágenes en orden de retrieval/panel;
5. texto `Dialogue History:` seguido del historial;
6. generación con `temperature=0.0`, `max_tokens=1024`;
7. extracción regex de `<question>...</question>` y `<think>...</think>`.

El release elige aleatoriamente entre tres instrucciones después de `seed=42`. El
request preparado fija el índice resultante `2` y conserva hash del texto para
reproducibilidad. No se añadieron STOP, ABSTAIN, alternativas, ontología o schema
de generación.

El checkpoint contiene `do_sample=true, temperature=1e-6`, pero la evaluación
oficial sobre SGLang sobreescribe con `temperature=0.0`. El futuro adapter seguirá
la evaluación, no inventará sampling.

Historial H27:

```text
Witness: <descripción española H27 literal>
```

No existe traducción inglesa H27 congelada. No se generó una traducción ad hoc;
el cambio de dominio lingüístico queda registrado.

## Panel H27

Raíz:

`/tmp/opencode/dq-pilot2-h27-v1/`

H27 reutiliza el panel D109 y la selección D112 4/4. Mantiene el Top-3 del ranking
CT2L y el cuarto candidato D109 por farthest-first; no se presenta como Top-4
estricto por rank.

| Ref | Rank CT2L | Imagen D112 | Rol |
|---|---:|---|---|
| C1/I1 | 1 | `1077819482712344` | proxy exterior aceptado |
| C2/I2 | 2 | `633353605560805` | interior estricto aceptado |
| C3/I3 | 3 | `1073198773173279` | proxy exterior aceptado |
| C4/I4 | 12 | `164032475645528` | interior equirectangular aceptado |

C1 reemplaza la imagen D109 original según D112; C2–C4 se conservan. La decisión
procede de señales D111/D112 development congeladas, no de GT ni de resultados
DQ-Pilot.

Los cuatro JPEG existen y coinciden con sus hashes D112. El paquete ciego solo
expone C1–C4, I1–I4, resoluciones, bytes y hashes. IDs, ranks y lineage permanecen
en `private-lineage.json`.

Hashes:

| Artefacto | SHA-256 |
|---|---|
| `request.json` | `9f3dbe76a54acaaa51c2b505c9e62184d2e4c2167f636cc8f3683d301aed9017` |
| `manifest.json` | `54ddcc002222b0b9363086b52e08cfd6faa5121f9c979651d1f5f825002a8418` |
| `blind/package.json` | `db118bd4f3977aa1f67b9aa1eb6a965e06a5bda7234206159375a0d664d4df60` |
| `private-lineage.json` | `876f287f4ba0d1aa3b3d475baaf9c0701cfe81abab991ad6a04c722e2df2c34b` |
| `authorization.request.json` | `8b6e017b7e69cb85b2690c3b8a8768af1ddbc13fc63de0a9ddb2e5e60a82ac34` |

## Processor CPU H27

Con `CUDA_VISIBLE_DEVICES=''` y sin pesos:

```text
input tokens: 3967
pixel_values shape: [14652,1176]
image grids:
  I1 [1,54,74]
  I2 [1,54,74]
  I3 [1,54,74]
  I4 [1,36,74]
processor: 68,75 ms
```

I4 es una panorámica 2:1 y conserva una cuadrícula diferente. No se recortó ni
rectificó para ocultar esa diferencia de entrada.

## Adaptador zero-shot

Componentes propios:

- `research/dq_pilot_zero_shot_v1.py`;
- `scripts/prepare_dq_pilot2_h27.py`;
- schema host DQ-PILOT.1.

El adaptador:

- reproduce prompts/instrucciones/orden oficiales;
- prepara aliases e imágenes;
- parsea exactamente `<think>/<question>`;
- mantiene el reasoning interno y no lo publica;
- publica la pregunta nativa sin reescritura;
- rechaza vacío, formato inválido, temporalidad, referencias internas y
  redundancia exacta normalizada;
- exige revisión semántica y perceptual para ASK;
- emite STOP host solo pre-inferencia;
- emite ABSTAIN host solo post-inferencia;
- no atribuye terminales host al modelo.

No se implementó un worker GPU ni se cargaron pesos porque el checkpoint está
incompleto y la inferencia no está autorizada.

## Pruebas CPU

```text
15 passed
py_compile: PASS
JSON: PASS
git diff --check: PASS
processor ARM64 CPU: PASS
GPU/model loads/inferences: 0
```

Se validaron configuración/tokenizer/processor, identidad de código/modelo, shards
esperados, panel/orden/hashes, prompt oficial, parser, separación de reasoning,
rechazos de seguridad/redundancia y terminales host.

## Solicitud GPU futura

Preparada pero bloqueada:

`/tmp/opencode/dq-pilot2-h27-v1/authorization.request.json`.

```text
approved=false
gpu_authorized=false
status=BLOCKED_CHECKPOINT_WEIGHTS_MISSING_NOT_AUTHORIZED

modelo: graysonggg/dlgpr@cf5c7b8...
cargas: 1
inferencias: 1
imágenes: 4
rondas: 1
temperatura: 0
max tokens: 1024
retries: 0
fallbacks: 0
batching: no
training/fine-tuning: no
CMPL/answerer: no
```

No debe aprobarse mientras falten shards y no exista un preflight GPU independiente.

## Riesgos pendientes

- checkpoint incompleto por falta de disco;
- carga BF16/SDPA en GB10 no probada;
- Transformers 4.55.2/4.57.1/5.9.0 divergentes;
- entorno global no reproducible para el piloto;
- idioma español fuera de la distribución principal inglesa;
- domain shift GSV-Cities a Mapillary;
- C1/C3 son proxies exteriores;
- I4 equirectangular frente a tres perspectivas 4:3;
- D112 depende de señales humanas development y no es selector desplegable;
- DQ-Pilot carece de abstención nativa;
- revisión perceptual seguirá siendo obligatoria;
- H27 no es evaluación independiente.

## Próximo paso mínimo

Proporcionar o liberar un volumen **persistente** con al menos 18 GB libres y
autorizar esa ruta exacta para completar los cuatro shards. Después verificar
SHA-256/safetensors y crear un entorno Python aislado para un preflight de carga
sin generación. GPU e inferencia requerirán una autorización posterior distinta.
