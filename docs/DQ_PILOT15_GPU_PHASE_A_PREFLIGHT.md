# DQ-PILOT.15: request y preflight de la validación GPU Fase A

## Resultado

```text
DQ_PILOT15_GPU_PHASE_A_REQUEST_READY
GENERIC_WORKER_PREFLIGHT_PASS
AUTHORIZATION_PREPARED_NOT_APPROVED
GPU_AND_INFERENCE_NOT_USED
H33_NOT_EXECUTED
```

Se preparó una validación one-shot del worker genérico DQ-Pilot. No se cargaron
modelos, no se creó contexto CUDA, no se llamó a `generate`, no se usó red y no
se creó el output futuro de Fase A.

## Request seleccionado

Se seleccionó H27, reutilizando exactamente el panel development congelado de
DQ-PILOT.11. No es una consulta independiente ni una nueva evaluación científica:
es una réplica técnica para comparar el worker genérico con un request que ya
generó correctamente una vez en GB10.

El criterio se fijó sin GT, referencia geográfica o métricas:

- H27 era el único caso D112 development con cobertura aceptada 4/4;
- existían cuatro imágenes Mapillary reales, distintas y hashadas;
- existían ranking CT2L exhaustivo, panel y lineage congelados;
- la selección del panel antecede a la pregunta DQ-Pilot;
- no existen respuesta humana o sintética, CT2L E1 o modificación del ranking.

H33 quedó excluido. H38–H61 no se abrió.

## Proyección contractual

El request histórico tenía contrato `dq-pilot2-h27-native-request-v1`. Se proyectó
a `dq-pilot13-native-round-request-v1` para el worker genérico.

Se conservaron byte/literalmente:

- `native_messages` y prompt DQ-Pilot;
- descripción original y ausencia de turnos;
- orden I1–I4;
- bytes y hashes de las cuatro imágenes;
- correspondencia C1–C4;
- parámetros científicos usados en H27.

Solo se añadieron envelope, hashes de panel/ranking y parámetros que antes se
heredaban del checkpoint. `content_changed_for_quality=false`.

Raíz autocontenida:

`/tmp/opencode/dq-pilot15-h27-phase-a-v1/`.

| Artefacto final | SHA-256 |
|---|---|
| Request genérico | `1c06a0655aec9e8f1070f926644c9e0e726d8bba620634c7dc49b944bd67c8df` |
| Panel fuente | `db118bd4f3977aa1f67b9aa1eb6a965e06a5bda7234206159375a0d664d4df60` |
| Ranking fuente | `ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f` |
| Lineage privado fuente | `876f287f4ba0d1aa3b3d475baaf9c0701cfe81abab991ad6a04c722e2df2c34b` |
| Preflight v2 | `e35426c5b3c5b58d0224e3779f01583a90636dadccb6137dd8e10f5b29815fa9` |
| Autorización pending v4 | `9f8afc460141401fc3459a7dbefeb45f7487c0030b522dccec568f48ab0188bf` |
| Manifest final v4 | `f521c59639eefad9c1d7603a75e2366f474c0bd732a11faeda4224ea056167d0` |

Imágenes:

| Ref | Candidato CT2L | Rank fuente | SHA-256 |
|---|---|---:|---|
| I1/C1 | `...R0011_C0011` | 1 | `73e92f80a032afcfc382976c876bd699504c407c2cb03bd6009fb763a0fef7f5` |
| I2/C2 | `...R0009_C0010` | 2 | `a86da6dbda80cfaa0e3e83f50763fa4d089d0d59c271ef884b68ad63acd32390` |
| I3/C3 | `...R0010_C0010` | 3 | `04acb1ddbe5f61678ba353dac1a72e23790e3e1824e28c297da427c689b01760` |
| I4/C4 | `...R0016_C0014` | 12 | `f4b126b126b9bf14d37862bc9c93726b12f67154ec459798881364c92b001862` |

No es un Top-4 literal: conserva Top-3 y un cuarto candidato diverso de rank 12,
según la variante Atlas ya congelada.

## Validación del request

Pasaron:

- `request_id` canónico;
- SHA exacto del archivo;
- cuatro rutas confinadas al package;
- cuatro tamaños y hashes físicos distintos;
- candidate/image refs ordenados;
- correspondencia candidate ID/rank contra las 253 filas CT2L;
- panel y ranking sin GT;
- prompt sin IDs reales, coordenadas, ranks o scores;
- formato nativo de cuatro imágenes;
- generación congelada:
  `do_sample=false`, `num_beams=1`, `max_new_tokens=1024`,
  `repetition_penalty=1.05`, EOS `[151645,151643]`, PAD `151643`,
  `use_cache=true`.

## Preflight CPU

El preflight se ejecutó con `CUDA_VISIBLE_DEVICES=''`. `nvidia-smi` se usó solo
como consulta NVML/driver de identidad y procesos; no crea contexto de modelo.

```text
Arquitectura: aarch64, 64 bit
GPU: NVIDIA GB10
Driver: 580.173.02
Torch estático: 2.11.0+cu130
Torchvision estático: 0.26.0+cu130
CUDA build estático: 13.0
Transformers metadata: 5.9.0
MemAvailable mínimo: 97.367.478.272 B
Dispersión RAM: 52.940.800 B
PSI memory máximo avg10: 0,0
Swap usada: 17.179.631.616 B
Swap-in/out: 0/0
Reclaim directo: 0/0
OOM: 0
Procesos CUDA ajenos: 0
Modelos Ollama: 0
Disco libre: 5.489.844.224 B
```

Los cuatro shards, 16,58 GB, se recalcularon y coincidieron con el manifest. Se
verificaron también config, generation config, processor, tokenizer, chat template
e índice Safetensors.

### Corrección append-only

`preflight.json` v1 quedó bloqueado porque `importlib.metadata` devuelve
`torch=2.11.0` y omite el sufijo local `+cu130`. No hubo bloqueo de recursos.

`preflight-v2.json` corrigió exclusivamente esa representación leyendo
`torch/version.py` como AST literal, sin importar Torch y sin repetir la ventana.
Los artefactos v1 se conservan. Las autorizaciones v3/v4 añadieron hashes del
módulo runtime y del supervisor; ninguna estuvo aprobada o consumida.

El estado preciso es:

```text
CPU_STATIC_PREFLIGHT_PASS_CUDA_COMPATIBILITY_NOT_PROVEN
```

La compatibilidad de kernels CUDA sigue requiriendo Fase A.

## Autorización pending

Artefacto vigente:

`/tmp/opencode/dq-pilot15-h27-phase-a-v1/authorization.pending-v4.json`.

```text
approved=false
gpu_authorized=false
authorization_consumed=false
one_shot=true
reusable=false
model_loads=1
generate_calls=1
queries=1
images=4
retries=0
fallbacks=0
```

Está ligada a:

| Componente | SHA-256 |
|---|---|
| Runtime config | `bffe0d9b7d5b54db56e45a24feacc3138308346004223affc10242a135eb37c0` |
| Runtime implementation | `c4c83264b997f5dc18399262eaeecf75cb60751cf8dc1a4b95cc0fc299c3dd84` |
| Worker | `509bcf2f81ae0b0fe4c48f241b80520c416fb47f45c10b5b17da2a2def7382ab` |
| Supervisor | `cc45643606ce2d77185d5afa0459e936fc5c36e51520b78e265d4cfd0935ae4e` |
| Checkpoint manifest | `a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2` |

No reutiliza la autorización consumida de DQ-PILOT.11.

## Privacidad

El package utiliza root/media `0700`; request, preflight, autorizaciones y
manifests propios son `0600`. Los artefactos fuente copiados conservan sus bytes.

En una futura ejecución:

- raw y `<think>` irán a `private/` 0700 y fichero 0600;
- la salida pública contendrá pregunta literal y hashes, nunca raw/think;
- el controlador recibirá solo la proyección pública;
- logs y telemetría excluyen razonamiento interno.

## Telemetría preparada

El worker medirá carga, preparación de imágenes, TTFT host, generación, tokens,
tokens/s, CUDA allocated/reserved/peaks, RAM mínima, RSS, PSI, swap y liberación.

El supervisor externo registra proceso, timeout, TERM/KILL, return code y procesos
CUDA posteriores. No se sumarán RAM host y CUDA allocated como memorias
independientes en GB10.

## Procedimiento de liberación

1. terminar `generate`;
2. borrar output, inputs, mensajes, imágenes, processor y modelo;
3. `gc.collect()`;
4. `torch.cuda.empty_cache()`;
5. sincronizar;
6. publicar release in-process, incluido cualquier residual;
7. terminar el proceso one-shot;
8. supervisor verifica inmediatamente cero procesos CUDA.

Ante error: cero retries, TERM al process group, espera máxima 10 s, KILL si es
necesario, registro estructurado y ninguna segunda llamada.

## Comando futuro de Fase A

El comando **no es ejecutable** con la autorización pending. Tras una aprobación
expresa debe crearse un nuevo archivo hash-bound con `approved=true`,
`gpu_authorized=true`, sin modificar ningún otro campo:

```bash
/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python \
  scripts/run_dq_pilot15_phase_a_supervisor.py \
  --request /tmp/opencode/dq-pilot15-h27-phase-a-v1/request.json \
  --authorization /tmp/opencode/dq-pilot15-h27-phase-a-v1/authorization.approved.json \
  --runtime config/dq_pilot14_gb10_runtime.json \
  --configuration config/dq_pilot14_gb10_runtime.json \
  --panel /tmp/opencode/dq-pilot15-h27-phase-a-v1/source-panel.json \
  --ranking /tmp/opencode/dq-pilot15-h27-phase-a-v1/source-ranking.json \
  --preflight /tmp/opencode/dq-pilot15-h27-phase-a-v1/preflight-v2.json \
  --checkpoint-root /home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce \
  --outcome-schema schemas/dq_pilot_host_outcome_v1.schema.json \
  --output-root /tmp/opencode/dq-pilot15-h27-phase-a-run-v1 \
  --timeout-seconds 300
```

No se ha creado `authorization.approved.json` ni el output root.

## Presupuestos

### Memoria

- admisión: al menos 40 GiB de `MemAvailable` y ventana estable;
- payload BF16: 16.584.333.312 B;
- referencia histórica pico carga: 16.584.355.840 B CUDA allocated;
- referencia histórica pico generación H27: 17.489.911.296 B;
- referencia histórica RAM host mínima: 63.311.122.432 B.

Son mediciones históricas de DQ-PILOT.10/11, no resultados del worker genérico ni
garantías de techo.

### Tiempo

- carga histórica: 90,24 s;
- processor histórico: 43,62 ms;
- generación histórica: 42,52 s;
- timeout operacional propuesto/autorizable: 300 s;
- retries: 0.

No se presenta el tiempo histórico como predicción de Fase A.

## Criterios

Éxito técnico de Fase A requerirá:

- preflight inmediato todavía válido;
- una carga y un `generate` exactos;
- request/panel/ranking/modelo sin divergencias;
- raw privado y pregunta pública literal válidos;
- telemetría completa;
- cero retry/fallback;
- release publicado;
- cero procesos CUDA tras exit.

Fallo ante cualquier gate, timeout, excepción, formato nativo inválido, pérdida de
hash, residual post-exit o métrica obligatoria no verificable. Un fallo no autoriza
otro intento.

## Riesgos

- Transformers 5.9.0 no es equivalente demostrado a 4.55.2/4.57.1;
- H27 es development reutilizado y no evalúa generalización;
- la pregunta anterior H27 sigue pendiente de validez perceptual;
- GB10 usa memoria unificada y swap casi llena;
- TTFT por streamer es telemetría host dependiente de versión;
- una ejecución exitosa validará el worker, no la calidad científica de DQ-Pilot.

## Pruebas

```text
59 passed
CLI worker --validate-only: PASS
Supervisor --validate-only: PASS
py_compile: PASS
git diff --check: PASS
model_loads=0
generate_calls=0
inferences=0
GPU/modelos/red/descargas=0
```
