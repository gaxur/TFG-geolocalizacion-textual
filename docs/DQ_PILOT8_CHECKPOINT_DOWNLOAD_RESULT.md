# DQ-PILOT.8: descarga y verificación del checkpoint oficial

## Estado final

```text
CHECKPOINT_WEIGHTS_COMPLETE
CHECKPOINT_SHA256_VERIFIED
CHECKPOINT_SAFETENSORS_VALID
GPU_AND_INFERENCE_NOT_USED
```

Se descargaron secuencialmente los cuatro shards oficiales de
`graysonggg/dlgpr` en la revisión congelada. Los tamaños, SHA-256, cabeceras y
729 entradas del índice Safetensors coinciden exactamente.

No se cargó el modelo, no se ejecutó GPU/inferencia/training y no se modificó
Docker.

## Preflight

Destino:

`/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce`.

```text
Filesystem: ext4 persistente, mismo root autorizado
Escribible: sí
Shards existentes: 0
Temporales .incomplete: 0
Espacio libre: 22.133.485.056 B
Espacio requerido: 21.953.123.664 B
Margen: 180.361.392 B
Resultado: PREFLIGHT_PASS
```

La medición varió unos KiB entre comandos por metadata normal. La autorización
registró 22.133.465.088 B y margen 180.341.424 B; el preflight inmediatamente
anterior a ejecutar volvió a pasar.

## Estrategia de descarga

Se mantuvo `scripts/download_dq_pilot_shards.py`, endurecido para este gate:

- `local_dir` apunta directamente al destino canónico;
- `.incomplete` bajo `destination/.cache/huggingface/download`;
- temporal y final en el mismo filesystem;
- rename, sin segunda copia completa;
- Xet deshabilitado para evitar chunk cache externo;
- HTTP stream y metadata sin retries;
- un shard simultáneo;
- cualquier parcial preexistente bloquea;
- espacio antes de cada shard >= bytes restantes + 5 GiB;
- SHA-256 inmediato antes del siguiente shard;
- monitor de espacio/temporales cada 250 ms.

No se creó copia de blobs en `/home/dataai/.cache/huggingface/hub`.

## Shards

| Shard | Bytes | SHA-256 | Tensores |
|---|---:|---|---:|
| `model-00001-of-00004.safetensors` | 4.968.243.304 | `0b1ad543bfb04df37e421d79d734d92bfc97e049cff29698ee0b40e229777b32` | 459 |
| `model-00002-of-00004.safetensors` | 4.991.495.816 | `006fcfec693e689d8a0897d8885c737afc79bd316b51d7d1c73f3807e9859137` | 131 |
| `model-00003-of-00004.safetensors` | 4.932.751.040 | `4085adf2f29ae496e13c3f5929d6054003c08e59f6fbc7ab915821ce1f44945a` | 122 |
| `model-00004-of-00004.safetensors` | 1.691.924.384 | `ca2531310ae63010c9022b57a4e7504ccc9924f73b040ecfab65d2dc15a7e65e` | 17 |
| **Total** | **16.584.414.544** | | **729** |

La metadata local de cada shard registra el commit
`cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40` y el etag SHA esperado.

## Telemetría

| Shard | Tiempo | FS consumido | Máximo temporal | Mínimo libre observado |
|---|---:|---:|---:|---:|
| 1 | 103.418,78 ms | 4.968.280.064 B | 4.949.278.720 B | 17.183.674.368 B |
| 2 | 88.418,23 ms | 4.991.578.112 B | 4.970.250.240 B | 12.194.373.632 B |
| 3 | 93.327,05 ms | 4.932.800.512 B | 4.917.821.440 B | 7.255.257.088 B |
| 4 | 30.218,94 ms | 1.691.938.816 B | 1.677.721.600 B | 5.562.593.280 B |

```text
Tiempo total: 315.383,00 ms
Monitor samples: 1260
Máximo de temporales simultáneos: 1
Temporales después: 0
Retries: 0
Xet: no
```

La diferencia entre tamaño del archivo y bloques consumidos incluye asignación
ext4 y metadata HF.

## Almacenamiento final

```text
Espacio final del run: 5.548.412.928 B
Reserva exigida:       5.368.709.120 B
Margen:                  179.703.808 B
```

Medición posterior independiente: aproximadamente 5.548.236.800 B. La reserva
continúa cumplida, pero el root queda con margen estrecho; no debe iniciarse otra
descarga grande sin nueva auditoría.

## Safetensors e índice

Verificación mediante `safe_open(..., device='cpu')`, sin leer/cargar tensores:

```text
Shard 1: 459 esperados / 459 reales / 0 extra / 0 missing
Shard 2: 131 esperados / 131 reales / 0 extra / 0 missing
Shard 3: 122 esperados / 122 reales / 0 extra / 0 missing
Shard 4:  17 esperados /  17 reales / 0 extra / 0 missing
Total:   729 entradas únicas
metadata: {format: pt}
```

El índice referencia exactamente los cuatro nombres presentes. SHA del índice:

`4be35310ddc165e46e88de4c3fec8c1210014b0b8717f4544d82cc740814ae0c`.

## Configuración

CPU/local-only PASS:

```text
Qwen2_5_VLConfig
Qwen2_5_VLForConditionalGeneration
model_type=qwen2_5_vl
dtype=bfloat16
Qwen2Tokenizer, 151665 tokens
Qwen2_5_VLProcessor
Qwen2VLImageProcessor
```

No se invocó `from_pretrained` del modelo; solo config/tokenizer/processor y
cabeceras Safetensors.

## Autorización

Preejecución:

`config/dq_pilot8_shard_download_authorization.json`.

SHA-256:

`5df1395809e3dbe00cf2cfdcb3956f42f1726d7eb2124025b7395838c9074076`.

Consumo no reutilizable:

`config/dq_pilot8_shard_download_authorization.consumed.json`.

SHA-256:

`aa9693f4f90be7f21ca7a46efc2eec9d8a57fcb34c960aaf2f75995c934a973b`.

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| Descargador | `7207efe0b77b7ce772af0d27354b84d3797b97573d440a849de965e1bd8d30a0` |
| Resultado raw | `368e7b40e913daf7ace86593cfef48d714fb8968dbb5982382c18171ee43a56d` |
| Manifest checkpoint | `a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2` |

Manifest:

`/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce/atlas-checkpoint-manifest.json`.

## Incidencias

No hubo errores, retries, parciales, divergencias de hash o caída bajo la reserva.

Riesgos pendientes:

- espacio libre final estrecho;
- carga BF16/SDPA en GB10 todavía no probada;
- divergencia Transformers release 4.55.2 / config 4.57.1 / global 5.9.0;
- entorno aislado pendiente;
- inferencia no autorizada.

## Próximo paso

Preparar un entorno ARM64 aislado y una autorización separada para **un preflight
de carga sin generación**. Ese preflight deberá medir RAM/CUDA y liberar el modelo
al terminar. No debe ejecutar preguntas ni inferencia DQ-Pilot.

No continuar automáticamente con carga GPU.
