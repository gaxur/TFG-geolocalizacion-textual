# DQ-PILOT.14: preparación del runtime genérico NVIDIA GB10

## Resultado

```text
GB10_INFERENCE_RUNTIME_PREPARED_CPU_ONLY
DQ_PILOT_GENERIC_WORKER_READY_STATICALLY
RESIDENT_INFERENCE_DESIGNED_AND_CPU_TESTED
UNIFIED_MEMORY_GUARDS_PREPARED
ITERATIVE_CONTROLLER_COMPATIBLE
GPU_VALIDATION_PENDING
H33_NOT_EXECUTED
```

Se preparó un runtime DQ-Pilot genérico para requests dinámicos del controlador.
La fase fue exclusivamente CPU/estática: no se importó Torch/CUDA en las pruebas
del núcleo, no se cargaron pesos, no se ejecutó `generate`, no se usó GPU, red o
descargas y no se inició H33.

## Diagnóstico GB10

### Hechos demostrados por DQ-PILOT.9–11

| Propiedad | Evidencia observada |
|---|---|
| Plataforma | ARM64 `aarch64`, NVIDIA GB10, compute capability 12.1 |
| PyTorch/CUDA | `2.11.0+cu130`, CUDA build 13.0 |
| Transformers efectivo | 5.9.0 |
| Modelo | `graysonggg/dlgpr@cf5c7b8...`, Qwen2.5-VL, 8.292.166.656 parámetros |
| Dtype/placement | BF16, parámetros y buffers en `cuda:0` |
| Atención | `attn_implementation=sdpa` solicitado y registrado |
| Carga | 88.985,71 ms; pico allocated 16.584.355.840 B |
| Generación H27 | 42.522,65 ms; 465 tokens; TTFT host 2.705,51 ms |
| Pico generación | CUDA allocated 17.489.911.296 B; RSS 17.709.514.752 B |
| Memoria unificada | NVML dedicada no utilizable como VRAM separada; RAM host es una señal principal |
| Descargas/red/training | cero durante carga y generación |

DQ-PILOT.10 obtuvo `allocated=reserved=0` dentro del proceso tras liberar. En
DQ-PILOT.11 quedaron 9.568.256 B allocated y 39.845.888 B reserved antes de la
salida; después se verificaron cero procesos compute. Por tanto se distingue:

- liberación completa dentro del proceso;
- asignaciones residuales dentro del proceso;
- liberación efectiva tras terminar el proceso.

El nuevo runtime no etiqueta ambos casos como el mismo resultado.

### Problemas demostrados

1. El worker histórico estaba ligado a H27, 3967 tokens y grids concretos.
2. El runtime DQ-PILOT.9 reutiliza site-packages de otro venv mediante `.pth`; no
   es hermético ni portable.
3. DQ-PILOT.11 conservó `<think>` en un JSON con permisos generales del writer
   histórico; `public=false` no es una barrera de filesystem.
4. La generación heredaba `repetition_penalty=1.05` y tokens especiales del
   `generation_config.json` sin incluirlos completamente en la autorización.
5. El TTFT por streamer supone que el primer `put` es prompt y el segundo token;
   es telemetría host versionada, no métrica interna estable.
6. Los tests históricos consultan el estado CUDA actual y no prueban por sí solos
   la liberación del proceso pasado.

### Riesgos no observados

- equivalencia científica entre Transformers 4.55.2, 4.57.1 y 5.9.0;
- estabilidad tras dos o tres generaciones residentes;
- fragmentación o crecimiento de memoria entre rondas;
- comportamiento con paneles y longitudes distintos de H27;
- convivencia residente con Qwen3-8B y CT2L;
- cambios de backend interno SDPA;
- presión repentina con swap casi llena.

## Compatibilidad Transformers

Se distinguen tres versiones:

- 4.55.2: pin del release oficial DialogueVPR;
- 4.57.1: versión declarada por config y generation config del checkpoint;
- 5.9.0: versión ARM64 ya instalada y realmente usada.

Con 5.9.0 se verificaron config, tokenizer, processor, chat template, carga y una
generación. No existe comparación pareada de tokenización, pixel values, logits,
kernels o secuencia generada frente a 4.55.2/4.57.1. La conclusión se limita a
compatibilidad técnica observada, no equivalencia científica.

El worker nuevo comprueba antes de cargar:

- `platform.machine()=aarch64`;
- versiones exactas de Torch, CUDA build y Transformers;
- una única GPU visible;
- parameter count, BF16 y placement `cuda:0`;
- EOS `[151645,151643]` y PAD `151643`.

No se instaló otra versión. Una comparación de versiones requeriría autorización
de almacenamiento/instalación y un protocolo distinto.

## Worker genérico

Archivos:

- `research/dq_pilot_gb10_runtime_v1.py`;
- `scripts/run_dq_pilot14_generic_worker.py`.

El worker acepta cualquier request `dq-pilot13-native-round-request-v1` de rounds
0–2. Ya no fija H27, tokens de entrada o grids. Verifica:

- `request_id` canónico y SHA exacto del archivo;
- hash/tamaño/ruta de cuatro imágenes I1–I4;
- cuatro hashes físicos únicos;
- ausencia de GT, coordenadas, ranks y scores;
- autorización ligada a request, runtime, checkpoint y worker;
- configuración científica completa;
- output root no preexistente.

Configuración congelada:

```text
BF16 / SDPA / device_map={"": "cuda:0"}
do_sample=false
num_beams=1
max_new_tokens=1024
repetition_penalty=1.05
eos_token_ids=[151645,151643]
pad_token_id=151643
use_cache=true
quantization/LoRA/FlashAttention adicional=false
retries/fallbacks=0
```

`repetition_penalty=1.05` no es un parámetro nuevo: procede del generation config
congelado que usó H27 implícitamente. DQ-PILOT.14 lo hace explícito y hash-bound.

### Privacidad

El raw nativo se conserva en `private/native-output.json`, directorio `0700` y
archivo `0600`. La proyección pública contiene pregunta literal y hashes, pero no
raw o `<think>`. El razonamiento no se considera evidencia científica. El
controlador y el traductor nunca lo reciben.

### Telemetría

Se prepararon campos para:

- carga y cache hit;
- preparación de imágenes;
- input tokens, grids y pixel shape;
- TTFT host;
- generación, tokens y tokens/s;
- CUDA allocated/reserved/peaks;
- RAM/PSI/swap/vmstat;
- latencia total;
- liberación y residual dentro del proceso.

Son campos preparados. Salvo las referencias históricas de la tabla inicial, no
contienen mediciones nuevas hasta una ejecución autorizada.

## Inferencia residente

### Comparación conceptual

| Opción | Ventaja | Riesgo/coste | Estado recomendado |
|---|---|---|---|
| A. Carga por pregunta | Aislamiento y liberación por exit | hasta tres cargas de ~90 s | Primera validación GPU |
| B. Residente por sesión | una carga; permite medir segunda/tercera llamada | presión unificada prolongada y fragmentación desconocida | Solo tras A |
| C. Residente con unload | reduce recargas y permite descargar por idle/presión | política más compleja; timeout por medir | Diseño preparado, valor idle pendiente |

El lifecycle CPU implementa `NEW → LOADING → READY → GENERATING → READY` y
`RELEASING/CLOSED/FAILED`. Propiedades:

- una sesión activa y una llamada serializada;
- máximo tres generaciones y rounds únicos 0–2;
- autorización exacta por request incluso con modelo residente;
- una carga lógica reutilizada entre rondas;
- unload tras inactividad o presión, nunca durante `generate()`;
- fallo de release deja el runtime `FAILED` y no reutilizable;
- cierre explícito obligatorio.

No se fija todavía `idle_unload_seconds`: medir y elegirlo forma parte de la Fase
B. Mantener DQ-Pilot, Qwen3-8B y CT2L simultáneamente no está aprobado. Hasta
validar coexistencia, se prioriza ejecución serial y liberación entre familias de
modelos; el modelo residente solo se estudiará dentro de una sesión DQ aislada.

## Guards de memoria unificada

La sonda host no importa Torch ni inicializa CUDA. Reutiliza el precedente
`stable-swap-v2`:

- `MemAvailable >= 40 GiB`;
- dispersión de cinco muestras `<= 1 GiB`;
- PSI `some/full avg10 < 0,10`;
- cero swap-in/out, reclaim directo y OOM;
- `pgmajfault` diagnóstico, no bloqueo aislado;
- cero procesos CUDA ajenos;
- Ollama verificablemente vacío;
- al menos 128 MiB para outputs pequeños.

La swap casi llena se registra, pero no bloquea por porcentaje si la ventana está
estable. Esto no elimina el riesgo: cualquier actividad de swap/reclaim, PSI,
RAM inestable o métrica no verificable bloquea antes de cargar. Cuando el backend
ya está residente, publica también allocated/reserved sin que el probe host cree
otro contexto CUDA.

El worker one-shot libera en `finally` del lifecycle. Una futura supervisión GPU
debe usar process group, TERM, espera acotada, KILL y postflight inmediato de
procesos. La comprobación post-exit no se sustituye por un test ejecutado después.

## Integración iterativa

`DQPilotRuntimeExecutionPort` implementa el puerto esperado por
`PreparedDQPilotQuestionerAdapter`. Cada resultado está ligado a:

- SHA exacto del request;
- hash canónico del panel;
- hash del ranking fuente;
- runtime, checkpoint, worker y autorización;
- telemetría y private output.

El adaptador revalida también una proyección preexistente antes de reanudar. La
pregunta validada continúa al gate perceptual y solo después al traductor. Cada
respuesta vuelve a Qwen textual y CT2L; no hay DQ-Pilot en round 3.

## Traducción

La auditoría DQ-PILOT.13 se mantiene: no existe un traductor local validado.
Marian/OPUS-MT EN→ES es el candidato concreto por ser pair-specific y offline,
pero no está seleccionado.

Propuesta: `config/dq_pilot14_spanish_translation_proposal.json`.

El tamaño exacto permanece `null` porque no se consultó ni descargó metadata nueva.
Se propone, no autoriza, un límite de adquisición de 500 MiB. Antes de pedir la
descarga se debe obtener por una auditoría metadata-only la revisión, archivos,
bytes y licencia exactos; si supera el límite, la autorización debe revisarse.
Después se exige un corpus bilingüe congelado y revisión humana de negaciones,
alternativas, relaciones, nombres, incertidumbre y contenido discriminativo.

No se usa Qwen3-VL. Qwen3-8B sigue disponible pero no validado y no actúa como
fallback.

## Pruebas CPU

La suite verifica:

1. una carga lógica y tres generaciones residentes;
2. one-shot carga/genera/libera;
3. privacidad y permisos del raw;
4. rechazo de round 3, GT e imágenes inválidas antes de cargar;
5. presión de memoria y swap estable;
6. serialización y `RUNTIME_BUSY`;
7. unload por idle y presión;
8. fallo de release envenena el runtime;
9. autorización ligada al request exacto;
10. máximo tres rounds, sin cuarta generación;
11. integración con el questioner y validador;
12. CLI `--validate-only` con CUDA invisible, cero outputs/cargas/generaciones.

```text
38 passed
py_compile: PASS
JSON: PASS
GPU/modelos/inferencias/red/descargas: 0
```

Los bytes, preguntas y respuestas de los tests son fixtures técnicas; no se
presentan como evidencia humana o científica.

## Plan GPU posterior

`config/dq_pilot14_gpu_validation_plan.json` conserva presupuesto efectivo cero.

### Fase A

Una carga y una generación one-shot sobre un request development congelado que no
sea H33, con telemetría completa y release/post-exit. Requiere una autorización
nueva ligada a todos los hashes.

### Fase B

Solo si A se acepta: una carga residente y dos requests distintos autorizados por
separado. Medir primera/segunda latencia, memoria y crecimiento; liberar al final.

### Fase C

Solo tras A, B y traducción: integración serial de Qwen textual, CT2L, panel,
DQ-Pilot y traductor. No equivale a ejecutar H33 ni una trayectoria completa.

Ninguna fase está autorizada por este documento.

## Autorizaciones necesarias

1. Autorizar Fase A con request development, worker/runtime/checkpoint y output
   exactos; una carga, una generación, cero retries.
2. Tras revisar A, autorizar Fase B y cada uno de sus dos requests, además de la
   lease residente, máximo de llamadas y política de cierre.
3. Elegir un timeout idle después de B; no inferirlo de H27.
4. Autorizar por separado Fase C y la convivencia/serialización de componentes.
5. Auditar metadata y, si procede, autorizar adquisición de Marian dentro de un
   límite de bytes explícito; autorizar después su evaluación.
6. Mantener H33 bloqueado hasta cerrar runtime, traducción y gates humanos.

## Artefactos

- `research/dq_pilot_gb10_runtime_v1.py`;
- `scripts/run_dq_pilot14_generic_worker.py`;
- `tests/test_dq_pilot14_gb10_runtime.py`;
- `config/dq_pilot14_gb10_runtime.json`;
- `config/dq_pilot14_gpu_validation_plan.json`;
- `config/dq_pilot14_spanish_translation_proposal.json`.
