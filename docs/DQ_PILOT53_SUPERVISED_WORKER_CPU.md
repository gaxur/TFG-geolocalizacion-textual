# DQ-PILOT.53 — Worker oficial y supervisión por etapas en CPU

**Resultado:** processor y CLI oficial validados en CPU con H27 A0/R0. El
supervisor de ciclo de vida y el buzón FastAPI se probaron con contenedor,
telemetría y terminales simulados. No se cargaron pesos ni se autorizó una
operación. El lanzador GB10 para Compose sigue pendiente; no ejecutar este
perfil esperando generar una pregunta.

## Configuración oficial congelada

| Elemento | Identidad o comprobación |
|---|---|
| Modelo | `graysonggg/dlgpr@cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, arquitectura `Qwen2_5_VLForConditionalGeneration` |
| Worker reutilizado sin cambios | [`run_dq_pilot17_generic_worker.py`](../scripts/run_dq_pilot17_generic_worker.py), SHA-256 `1d2d73888960fcd1face3c668aaa36968f1cb61e4e031c0ddff5a3fcdfd8ea57` |
| [Configuración](../config/dq_pilot14_gb10_runtime.json) | SHA-256 `bffe0d9b7d5b54db56e45a24feacc3138308346004223affc10242a135eb37c0`; BF16, SDPA, `cuda:0`, sin cuantización ni LoRA |
| Manifiesto del checkpoint | `a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2`; se verificaron los auxiliares, no se releen los shards |
| Processor/tokenizer efectivos | `Qwen2_5_VLProcessor`, `Qwen2Tokenizer`; Transformers 5.9.0, Torch 2.11.0 (metadato CPU), Tokenizers 0.22.2, Pillow 12.2.0. El checkpoint declara Transformers 4.57.1; configuración de los autores: 4.55.2. No se demuestra equivalencia entre esas versiones. |
| Plantilla oficial | `chat_template.jinja` SHA-256 `a0bc6f6fc7a29a80017a433e8f03a1cc1236e838a944a2d034295a60c4f2fddb`; `tokenizer.json` SHA-256 `9c5ae00e602b8860cbd784ba82a8aa14e8feecec692e7076590d014d7b7fdafa` |
| Generación | Una llamada, greedy, un haz, hasta 1.024 tokens, repetición 1,05, EOS 151645/151643, PAD 151643, caché activa; sin reintentos ni fallback. Una pregunta en inglés con `?`, formato nativo `<think>…</think><question>…</question>`; el razonamiento queda privado. El modelo no emite una condición de parada nativa del diálogo. |
| Operación | One-shot, timeout externo de 300 s; no residencia entre rondas. Política visual existente `RuntimePolicy(mode='one_shot')`, SHA-256 canónico `cf7c3c155f64601c8bd0cbade8e0287fecbb20d676c452477d6280212acd1865`. No es la política B de Qwen E0. |

Se verificó la [línea histórica H27](DQ_PILOT51_HISTORICAL_REPLAY.md): 253
candidatos, reserva Top-20 y cuatro JPEG de Mapillary `I1…I4` en puestos
**1, 2, 3, 12** (`C1…C4`). El modelo recibe las imágenes en RGB, sin transposición
EXIF y en ese orden; no recibe coordenadas, puestos, puntuaciones ni IDs Mapillary.
El historial nativo conserva `Witness:`/`You:` y respuestas literales (H27 R0
no tiene turnos previos). Los mensajes se regeneraron desde el historial
archivado con la instrucción oficial de índice 2, semilla 42. La solicitud
archivada `bc0552fc3c15262c82dd171706e1a30e3ae03415fbb6e382a92960c29ec18fad`
dio **3.967 tokens**, `pixel_values=[14652,1176]`, rejillas `3×[1,54,74] + [1,36,74]`.
Son dimensiones de H27, no un requisito para todos los casos. No se creó
ningún resultado supervisado de producción a partir de H27.

## Contrato y supervisor

1. [`prepare_dq_pilot53_worker`](../scripts/prepare_dq_pilot53_worker.py) parte de
   `expected`, contexto vigente, panel aprobado y JPEG del productor DQ52.
   Liga sesión, UUID, E0–E2, revisión, configuración/política, solicitud,
   historial, ranking de 253, Top-20 exacto, panel y fotos por hashes. Congela
   también el ID de imagen, código, manifiestos, config del processor y timeout.
   Construye la solicitud ciega para DQ17 y sus documentos nativos **pendientes**;
   no crea una autorización ejecutable.
2. [`VisualSupervisor`](../research/dq_pilot53_supervisor.py) recibe un puerto
   de ejecución de confianza. Requiere aprobación externa por hash, vigencia,
   preflight ligado al `expected` vigente y al plan, exclusión y lease
   durable antes del arranque. Registra la identidad del contenedor, imagen,
   PID inicial y cgroup. Tras un reinicio solo reconcilia; nunca relanza. Si no
   alcanzó a registrar la identidad, el lease no se libera por presunción.
3. Postflight independiente: mismo contenedor e identidad, estado `exited`,
   PID 0, sin reinicio, cgroup v2 vacío o retirado y ventana de cinco muestras
   dentro de la política visual (≥40 GiB disponibles, dispersión ≤1 GiB,
   PSI avg10 <0,10, sin I/O swap, reclaim directo, OOM durante la ventana,
   GPU ajena ni modelos Ollama). No basta que no se vean procesos CUDA.
   El éxito exige también exit 0, no OOM del contenedor y un monitor sin STOP
   ni timeout. El lease solo se libera tras el postflight; ausencia de prueba
   lo retiene incluso si ya se publica un fallo para el navegador.
4. Se conserva el `release.json` nativo, **incluidas** asignaciones residuales
   antes de que el proceso salga. DQ18 registró 9.568.256 B asignados y 39.845.888 B
   reservados, después salida y host estable. No se sustituyen por ceros ni se
   usa la evidencia histórica para acreditar el cgroup de una operación nueva.
   FastAPI exige `visual_safety.dq_post_exit` para una pregunta de modo real;
   no se cambia la exigencia de Torch a cero en Qwen intérprete/traductor.
   El supervisor verifica commit `PUBLISHED`, las pruebas de validación nativa,
   proyección, telemetría y hashes de salida/release. Solo deposita el terminal
   DQ52 en `terminals/<UUID>.json`; FastAPI lo incorpora por el endpoint interno
   existente, sin cambios en SSE ni frontend. STOP, timeout y fallo no arrastran
   ninguna salida, incluso si hubiera archivos parciales. El informe postflight
   y el recibo de liberación quedan en estado privado, no en el navegador.

## Compose y bloqueos

[`compose.dq-worker.yaml`](../compose.dq-worker.yaml) añade únicamente un perfil
**CPU opt-in** `dq-worker-cpu`: worker DQ17 `--validate-only`, sin GPU, sin red,
con código mínimo, solicitud y checkpoint de solo lectura y salida aislada.
No monta el buzón ni la persistencia de FastAPI. Se comprobó `docker compose
config --quiet`; no se construyó ni inició el perfil. La imagen por defecto
`pending` no es una imagen certificada.

**Antes de pedir permiso GPU** falta conectar y verificar el puerto real del
host (arranque/stop limitado por ID, monitor durante carga y observaciones
independientes), certificar imagen ARM64 por digest y resolver una
incompatibilidad concreta: el worker intacto llama a `ollama ps` en su sonda.
En red `none` no se puede dar por visto el Ollama del host. No tratar una sonda
inaccesible como «cero modelos», ni reutilizar el lanzador histórico como si
participara en el lease común. La ruta real debe mantener la comprobación
del host y limitar el acceso del worker; también debe conservar la ruta de
checkpoint esperada por el runtime congelado. No se ha habilitado dicha ruta.
Los lanzadores históricos Qwen/CT2L no participan en el lease: se deben excluir
explícitamente con un preflight vivo o integrar sus envoltorios al desplegar.

**Primera prueba real propuesta, no preparada ni autorizada:** una operación
DQ-Pilot E0–E2, con ranking real vigente ya aceptado por FastAPI y panel
Mapillary aprobado (no la reproducción H27), una carga y una generación,
300 s, sin Qwen, CT2L ni traducción simultáneos. La autorización separada deberá
nombrar sesión, ronda, UUID, SHA-256 del plan/solicitud, política, digest de
imagen y caducidad; condicionada a preflight vivo, lease único, STOP intacto
y liberación comprobada. DQ18 midió un pico histórico de 18.211.667.968 B
reservados por Torch; no es un límite del host ni garantiza que otra carga sea
segura. Gate B sigue bloqueado por E0 Qwen según DQ50; no se prepara otro intento.

## Verificación

- 75 pruebas Python pertinentes, incluidas H27, el `--validate-only` real de
  DQ17 (sin crear salida) y STOP/timeout, duplicado, aislamiento y reinicio
  simulados. Fixtures marcadas como CPU, no presentadas como preguntas reales.
- `npm test`: 70 OK, 1 omitida (PMTiles real); Firefox sin WebGL: E0–E3 con
  fixtures, SSE, revisión, recarga y sin cuarta pregunta.
- Compose estático y `git diff --check`: OK. Ninguna carga, generación, GPU o
  cambio en A/B, estado de contenedores o artefactos históricos.
