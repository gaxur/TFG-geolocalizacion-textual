# DQ-PILOT.10: primera carga GPU controlada

## Estado final

```text
DQ_PILOT_GPU_LOAD_PASS
DQ_PILOT_BF16_SDPA_LOAD_VALIDATED
MODEL_RELEASE_VERIFIED
INFERENCES_ZERO
GENERATE_NOT_CALLED
```

El checkpoint oficial DQ-Pilot se cargó una vez en la NVIDIA GB10 con BF16 y
SDPA. Los 8.292.166.656 parámetros y buffers quedaron íntegramente en `cuda:0`.
No se cargó processor, no se procesaron consultas/imágenes y no se llamó a
`forward` o `generate`.

El modelo se liberó al finalizar y el allocator CUDA del proceso quedó a cero.

## Preflight

Identidades:

```text
Solicitud DQ-PILOT.9 original:
4ae5d1a55b4105765c6f0575aa67aea8a4604b28b2b7d002359919ed3068313c

Runtime:
54a8ff8c1cac56a59fb414740e64337ef2d11cdc1949e54a7c0ec8ed37685b50

Checkpoint manifest:
a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2

CPU preflight:
113c9df114b8671a68207b41cf014f4930b8b899efe15251e96e5370b05857c3
```

Gates dinámicos inmediatamente anteriores:

| Gate | Resultado |
|---|---|
| RAM disponible | 97.596.076.032 B, PASS (>32 GiB) |
| PSI memory `some/full avg10` | 0,00 / 0,00, PASS |
| Swap | 17.179.631.616 / 17.179.865.088 B, casi llena, registrada |
| GPUs visibles | 1, NVIDIA GB10 |
| Procesos CUDA ajenos | 0 |
| GPU util/temperatura | 0 % / 35 °C |
| Memoria dedicada NVML | N/A, memoria unificada |
| Espacio para telemetría | 5.550.092.288 B |
| Output preexistente | no |
| Worker `generate`/`forward` | 0/0 llamadas estáticas |
| `validate-only` | PASS, cero GPU |

La swap casi llena se aceptó porque RAM disponible era ~97,6 GB, PSI era cero y
no había carga CUDA concurrente. No se ejecutó `swapoff` ni se modificó swap.

## Autorización

Preejecución:

`config/dq_pilot10_gpu_load_authorization.json`.

SHA-256:

`e252d003aa661a57dcf6b580a2f5984ee1766c255d523099e5928baa58dffb76`.

Límites:

```text
model_loads=1
inferences=0
generate=false
queries=false
images=false
training=false
downloads/network=false
automatic_retries=0
```

## Carga

```text
Clase: Qwen2_5_VLForConditionalGeneration
Parámetros: 8.292.166.656
Parámetros devices: [cuda:0]
Parámetros dtypes: [torch.bfloat16]
Buffers devices: [cuda:0]
Attention: sdpa
Training mode: false
```

Plataforma:

```text
aarch64
NVIDIA GB10
compute capability 12.1
PyTorch 2.11.0+cu130
CUDA build 13.0
Transformers 5.9.0
```

No se usó `device_map=auto`; placement explícito:

```python
device_map={"": "cuda:0"}
```

No hubo cuantización, LoRA o FlashAttention.

## Tiempo y memoria

| Métrica | Valor |
|---|---:|
| Tiempo de carga | 88.985,71 ms |
| CUDA allocated al terminar carga | 16.584.355.840 B |
| CUDA reserved al terminar carga | 16.588.472.320 B |
| Pico CUDA allocated | 16.584.355.840 B |
| Pico CUDA reserved | 16.588.472.320 B |
| RSS proceso antes | 895.614.976 B |
| Pico RSS proceso | 17.572.184.064 B |
| RSS proceso tras carga | 1.006.587.904 B |
| RAM host disponible antes | 97.114.124.288 B |
| RAM host mínima observada | 63.435.976.704 B |
| RAM host disponible tras carga | 79.948.939.264 B |
| Muestras monitor RAM | 868 |

En GB10 la memoria es unificada. `torch.cuda.memory_allocated` describe memoria
asignada por PyTorch al dispositivo lógico, no una VRAM físicamente separada.
El pico RSS incluye staging/mapeos del proceso; no se suma directamente al pico
CUDA como si fueran memorias físicas independientes.

La diferencia de CUDA allocated respecto al payload tensorial es 22.528 B; la
reserva añade aproximadamente 4,12 MB de allocator.

## Warnings

```text
warnings capturados: 0
errores: 0
retries: 0
```

La carga con Transformers 5.9.0 fue compatible en este alcance. Esto valida
carga/placement BF16/SDPA, no equivalencia completa con el release 4.55.2 ni
comportamiento de generación.

## Liberación

Secuencia:

1. eliminación de referencia al modelo;
2. `gc.collect()`;
3. `torch.cuda.empty_cache()`;
4. sincronización CUDA;
5. publicación de `release.json`.

Resultado:

```text
CUDA allocated after release: 0 B
CUDA reserved after release: 0 B
RSS process after release: 1.006.624.768 B
Procesos compute posteriores: 0
PSI posterior: 0
RAM disponible posterior: ~97,68 GB
```

## Ejecución funcional

```text
Model loads: 1
Processor loaded: false
Queries processed: 0
Images processed: 0
Forward calls: 0
Generate calls: 0
Inferences: 0
Training: false
Network/downloads: 0
```

## Recursos protegidos

No se modificaron Docker, contenedores, volúmenes, BuildKit, checkpoint, H27,
frontend, CrossText2Loc, Qwen3-VL, DialogueVPR o F4.

Snapshot previo de protección:

```text
9 imágenes protegidas
26 contenedores
13 volúmenes
05be77724c615a6a02acac68885a81436d2aa546ddd0c48a0abe6c5660cea5db
```

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| Worker | `6e72af60cf16a055ca44a2cd926e63aa868cf036aa606f82a000d0cfda0e8a20` |
| Telemetría | `db6daa48ff3b6bc9bc04e90f219ddba8b762aff47201de0dfa9149147e3fa5af` |
| Release | `89b88855f04b7ac28bbe022c4d0d49ec92f74f9e0672b84f25e353d1a4fa2745` |
| Manifest final | `54ce9b47581e590091430196cdeabf81594d06cdf94b358adef4e3e280c93a7d` |
| Consumo autorización | `0e052de8b0bdebe4f9c7b024151508c57b87a60ee2340311d4da77e4f6ca02cc` |

Rutas:

- `/tmp/opencode/dq-pilot10-gpu-load-v1/telemetry.json`;
- `/tmp/opencode/dq-pilot10-gpu-load-v1/release.json`;
- `/tmp/opencode/dq-pilot10-gpu-load-final-manifest.json`;
- `config/dq_pilot10_gpu_load_authorization.consumed.json`.

## Riesgos pendientes

- forward y generación no probados;
- processor + modelo simultáneos añadirán memoria/tokens;
- H27 en español supone cambio de dominio;
- DQ-Pilot no tiene STOP nativo;
- Transformers 5.9.0 difiere del release;
- swap sigue casi llena;
- margen de disco reducido;
- una pregunta generada aún requiere gates y revisión perceptual.

## Recomendación para primera inferencia H27

Preparar una autorización independiente para:

```text
1 carga
1 inferencia
4 imágenes H27
1 ronda
temperature=0
max_tokens=1024
0 retries/fallback
sin answerer/CMPL/GT
```

El worker de inferencia debe reutilizar el request H27 congelado, preservar raw
`<think>/<question>`, no publicar `<think>`, aplicar validación host y liberar el
modelo. Esta fase no autoriza todavía esa inferencia.
