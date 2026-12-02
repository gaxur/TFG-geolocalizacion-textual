# DQ-PILOT.9: runtime ARM64 y preflight CPU

## Estado final

```text
DQ_PILOT_ARM64_RUNTIME_READY
CHECKPOINT_INTEGRITY_PRESERVED
H27_PROCESSOR_CPU_VALIDATED
GPU_LOAD_WORKER_PREPARED
GPU_AND_INFERENCE_NOT_USED
```

Se preparó un entorno fino ARM64 que reutiliza las dependencias CUDA/PyTorch ya
validadas, sin instalar o duplicar paquetes. Config, tokenizer, processor, chat
template, request H27 y arquitectura meta se validaron con CUDA invisible.

Se preparó un worker para una futura carga GPU sin processor, imágenes, consultas
o generación. La solicitud permanece `approved=false`.

## Checkpoint

Ruta:

`/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce`.

Se reutilizó el manifest DQ-PILOT.8:

`a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2`.

Comprobaciones reutilizadas:

- cuatro shards presentes;
- tamaños exactos;
- cuatro SHA-256 verificados;
- 729/729 tensors del índice;
- cabeceras Safetensors válidas;
- config/tokenizer/processor/template/generation config presentes.

No se recalcularon innecesariamente los cuatro hashes de 16,6 GB durante cada test;
la verificación completa DQ-PILOT.8 y el manifest permanecen como evidencia.

## Selección de runtime

### Versiones consideradas

| Transformers | Papel | Evaluación |
|---|---|---|
| 4.55.2 | Pin del `requirements.txt` oficial | Referencia del release, pero anterior a la versión declarada por el checkpoint. No instalada. |
| 4.57.1 | `transformers_version` del config fusionado | Referencia de mayor fidelidad del checkpoint. No instalada. |
| 5.9.0 | Versión ARM64 ya instalada | Seleccionada provisionalmente; APIs Qwen2.5-VL/SDPA y processor H27 verificadas. |

No se descargaron wheels de otras versiones porque el margen sobre la reserva es
solo ~178 MB y no se permite instalar paquetes voluminosos. Tampoco se afirma que
5.9.0 sea semánticamente equivalente a 4.55.2/4.57.1.

### Entorno fino

Ruta:

`/tmp/opencode/venvs/dq-pilot-arm64-v1`.

Creación:

```bash
python -m venv \
  --system-site-packages \
  --symlinks \
  --without-pip \
  --prompt dq-pilot-arm64-v1 \
  /tmp/opencode/venvs/dq-pilot-arm64-v1
```

El Python base `/usr/bin/python3.12` no contiene PyTorch. Se añadió un único `.pth`
explícito y versionado localmente hacia:

`/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages`.

Esto reutiliza las dependencias sin copiarlas ni modificar el venv fuente. El
entorno está aislado como entrypoint/configuración, pero no es hermético: depende
intencionalmente del runtime fuente y debe revalidarse antes de GPU.

```text
Tamaño aparente venv: 14.729 B
Bloques consumidos al crear: 57.344 B
Paquetes instalados: 0
Paquetes descargados: 0
pip dentro del venv: ausente
PyTorch duplicado: no
Checkpoint duplicado: no
```

## Versiones efectivas

```text
Python 3.12.3
aarch64
PyTorch 2.11.0+cu130
Torchvision 0.26.0+cu130
CUDA build 13.0
Transformers 5.9.0
Tokenizers 0.22.2
Safetensors 0.7.0
Pillow 12.2.0
NumPy 2.3.5
Accelerate 1.13.0
psutil 7.0.0
```

Runtime:

`config/dq_pilot9_arm64_runtime.json`, SHA
`54a8ff8c1cac56a59fb414740e64337ef2d11cdc1949e54a7c0ec8ed37685b50`.

Identidad del venv:

```text
pyvenv.cfg:
4f7dde087b676b781788b529f8569e59038af800cde0bb94f79933158807fec1

.pth:
7eba270379feab609a3c5d852d2607d2ec15411d407a81078359a7d83579b9c4
```

## Fidelidad del modelo

El runtime expone:

```text
Qwen2_5_VLConfig
Qwen2_5_VLForConditionalGeneration
Qwen2_5_VLProcessor
Qwen2Tokenizer
BF16 config
SDPA supported = true
```

No se habilitó:

- FlashAttention;
- cuantización;
- LoRA;
- modificación de arquitectura/pesos;
- SGLang/vLLM;
- red o descargas.

El chat template cargado por tokenizer coincide byte-exactamente con
`chat_template.jinja`, SHA
`a0bc6f6fc7a29a80017a433e8f03a1cc1236e838a944a2d034295a60c4f2fddb`.

## Preflight CPU H27

Script:

`scripts/preflight_dq_pilot9_cpu.py`.

Comando ejecutado:

```bash
CUDA_VISIBLE_DEVICES='' \
/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python \
  scripts/preflight_dq_pilot9_cpu.py \
  --runtime config/dq_pilot9_arm64_runtime.json \
  --model-root /home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce \
  --request-root /tmp/opencode/dq-pilot2-h27-v1 \
  --output /tmp/opencode/dq-pilot9-runtime-v1/cpu-preflight.json
```

Resultado:

```text
DQ_PILOT_ARM64_CPU_PREFLIGHT_PASS
CUDA visible: false
weights loaded: false
generate called: false
inferences: 0
```

### Processor

```text
Orden: I1, I2, I3, I4
Input tokens: 3967
Pixel values shape: [14652,1176]
Grids:
  I1 [1,54,74]
  I2 [1,54,74]
  I3 [1,54,74]
  I4 [1,36,74]
Tiempo processor: 69,48 ms
```

Coincide con DQ-PILOT.2. El render del chat template tiene 1.397 caracteres y SHA
`dffabd78847b22c6cac8a5c5af05b1b7104250270b4a257ab531aca50fd05912`.

### Instanciación conceptual

Se usó `accelerate.init_empty_weights(include_buffers=True)`:

```text
Parámetros: 8.292.166.656
Buffers: 148
Devices parámetros: meta
Devices buffers: meta
Tiempo: 20,49 ms
Delta RSS meta: 2.752.512 B
```

No se asignaron tensores reales ni se leyeron shards. El aumento RSS total del
proceso incluye imports, tokenizer y processor y no representa memoria del modelo.

Artefacto CPU:

`/tmp/opencode/dq-pilot9-runtime-v1/cpu-preflight.json`, SHA
`113c9df114b8671a68207b41cf014f4930b8b899efe15251e96e5370b05857c3`.

## Worker GPU preparado

Worker:

`scripts/dq_pilot9_gpu_load_worker.py`, SHA
`d99d20fd71d952971bb14dde702a415dc2b03d1262e8ef27e8283dc551d8067c`.

Propiedades:

- exige autorización hash-bound;
- `local_files_only` y offline;
- una carga máxima;
- BF16 y SDPA;
- `device_map={"": "cuda:0"}`;
- no acepta request o imágenes;
- no importa `AutoProcessor`;
- no contiene llamada a `generate`;
- no procesa consultas;
- registra load time, RSS, RAM disponible, CUDA allocated/reserved/peak, devices,
  dtypes y parameter count;
- libera modelo, GC y CUDA cache al finalizar;
- publica release/failure incluso sin generación.

`--validate-only` pasó con CUDA invisible:

```text
VALIDATION_PASS_NO_GPU
model_loads=0
inferences=0
generate_called=false
```

## Estado del host y presupuesto

Medición CPU actual:

```text
RAM total:       130.595.160.064 B
RAM disponible:   97.699.057.664 B
Memory PSI avg10: 0.00 some / 0.00 full
Swap total:       17.179.865.088 B
Swap usada:       17.179.631.616 B
GPU compute processes: 0
GPU util: 0 %
GPU temperatura: 35 C
```

La swap está prácticamente llena y debe reportarse/revisarse antes de cargar,
aunque RAM y PSI sean favorables.

Payload BF16 mínimo:

```text
16.584.333.312 B = 15,45 GiB
```

No es una estimación de pico. Carga, buffers, allocator, CUDA context, staging y
memoria unificada añaden coste. Presupuesto futuro:

```text
Model loads: 1
Inferences: 0
Queries/images: 0
generate: prohibido
Training: no
Network/downloads: no
GPU visible: exactamente 1
RAM disponible mínima: 32 GiB
Procesos CUDA ajenos: 0
PSI memory avg10: 0
Retries: 0
```

## Almacenamiento

```text
Espacio libre final: 5.546.221.568 B
Reserva mínima:      5.368.709.120 B
Margen:                177.512.448 B
```

El runtime añadió únicamente decenas de KiB. No debe instalarse otro stack en el
root con este margen.

## Solicitud pendiente

`config/dq_pilot9_gpu_load_authorization.request.json`, SHA
`4ae5d1a55b4105765c6f0575aa67aea8a4604b28b2b7d002359919ed3068313c`.

Estado:

```text
approved=false
gpu_authorized=false
model_loads=1
inferences=0
generate_permitted=false
queries_permitted=false
images_permitted=false
```

La futura autorización debe materializar una copia nueva con `approved=true` y
`gpu_authorized=true`, manteniendo todos los hashes y límites. Antes de ejecutarla
debe repetirse el gate de RAM/PSI/CUDA/swap.

## Riesgos pendientes

- Transformers 5.9.0 no es el pin oficial;
- carga real BF16/SDPA no demostrada;
- GB10 usa memoria unificada y no informa VRAM dedicada normal;
- swap llena;
- margen de disco ~178 MB;
- `device_map`/Accelerate puede introducir comportamiento distinto al SGLang
  oficial, aunque no cambia pesos;
- el venv depende de otro venv existente y no es hermético;
- una carga exitosa no valida generación o calidad DQ-Pilot.

## Próximo paso

Solicitar autorización exclusiva para una carga y liberación sin generación. No
autorizar una pregunta, processor H27 o inferencia en la misma fase.
