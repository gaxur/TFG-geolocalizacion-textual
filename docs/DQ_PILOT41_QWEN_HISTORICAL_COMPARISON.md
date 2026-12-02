# DQ-PILOT.41 — Qwen funcional en GB10 frente al worker E0

**Resultado (2026-11-21):** se recuperaron los comandos de dos smokes exitosos
y la invocación del intento 3. **No se encontró un cargador histórico distinto**:
coinciden la imagen, la revisión del modelo y los argumentos de carga. DQ-PILOT.38
terminó por una orden del supervisor ante presión de memoria global medida
durante la carga. No se sabe qué originó esa presión ni si la carga habría
terminado de forma segura sin la parada.

## 1. Ejecuciones funcionales recuperadas

- **F5.11, 22 de octubre, 07:37 UTC (registro del comando):** el [smoke conjunto](../scripts/smoke_f511_joint_runtime.py)
  cargó CT2L y después Qwen textual en un único proceso. Mantuvo ambos residentes
  mientras transformaba un texto y recuperaba Top-10. El loader llegó a 399/399 en
  `01:28` según su barra; no es el tiempo completo del constructor. Con ambos
  modelos: 18.093.952.512 B CUDA asignados y 18.161.336.320 B reservados; pico
  asignado de 18.141.917.696 B tras transformación y ranking. No se recuperó una
  serie de RAM, swap, PSI u OOM para esta carga.
- **F5.11, validación integrada:** el registro recuperado del browser-check muestra
  `PASS` en las cuatro combinaciones mediante Compose (Nginx → FastAPI → GPU).
  [MVP.md](MVP.md#validación-realizada-en-la-pgx) resume la campaña; su fecha
  general del 19 de octubre no sustituye el timestamp del comando recuperado.
  No se recuperó un `docker inspect` archivado ni telemetría de la carga integrada.
- **4 de noviembre, 11:15 UTC:** el [smoke de coexistencia](../scripts/run_triple_model_coexistence_smoke.py)
  cargó CT2L, Qwen textual (C2) y, solo después, el VLM (C3), en el mismo proceso.
  Las inferencias fueron **secuenciales**, no peticiones simultáneas. C2 terminó
  en **84.259,392 ms** de reloj de pared (constructor y sincronización en el
  script); la barra de pesos marcó `01:14`. CUDA en C2: 18.093.952.512 B asignados
  y máximo asignado, 18.161.336.320 B reservados y máximo reservado. Pico RSS
  de **todo** el smoke: 19.158.827.008 B, no un pico aislado de Qwen. Total/libre
  de GPU no verificados por NVML. Fuentes: `c1.json`, `c2.json`, `metrics.json`
  en el directorio de resultados indicado al final.

### Comandos históricos recuperados (registro, no instrucciones de ejecución)

```bash
docker run --rm --gpus all --network none \
  -e HOME=/root -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory \
  -e GIT_CONFIG_VALUE_0=/workspace/project/external/CVG-Text \
  -v "$PWD:/workspace/project:ro" -v "$HOME/.cache/clip:/root/.cache/clip:ro" \
  -v "$HOME/models/hf/Qwen3-8B-b968826d9c46:/models/Qwen3-8B:ro" -w /workspace/project \
  crosstext2loc-gb10:f511 python scripts/smoke_f511_joint_runtime.py \
  --qwen-model-path /models/Qwen3-8B --clip-weights /root/.cache/clip/ViT-L-14-336px.pt \
  --cvg-utils-sha256 18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597

MVP_API_IMAGE=crosstext2loc-gb10:f511 \
  MVP_QWEN_MODEL_DIR="$HOME/models/hf/Qwen3-8B-b968826d9c46" \
  MVP_HTTP_PORT=18080 scripts/smoke_mvp3_stack.sh

docker run --rm --gpus all --network none --ipc=host --ulimit memlock=-1 --ulimit stack=67108864 \
  -e CUDA_VISIBLE_DEVICES=0 -e HOME=/root -e HF_HOME=/tmp/huggingface \
  -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory \
  -e GIT_CONFIG_VALUE_0=/workspace/project/external/CVG-Text \
  -v "$PWD:/workspace/project" -v "$HOME/.cache/clip:/root/.cache/clip:ro" \
  -v "$HOME/models/hf/Qwen3-8B-b968826d9c46:/models/Qwen3-8B:ro" \
  -v "/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8:/models/Qwen3-VL-8B:ro" \
  -w /workspace/project crosstext2loc-gb10:f511 python scripts/run_triple_model_coexistence_smoke.py \
  --output-root results/generated/triple-model-coexistence-smoke-v1 \
  --clip-weights /root/.cache/clip/ViT-L-14-336px.pt \
  --cvg-utils-sha256 18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597 \
  --qwen-model-dir /models/Qwen3-8B --vlm-model-dir /models/Qwen3-VL-8B \
  --fixture results/generated/qwen3-vl-8b-memory-smoke-v1/synthetic-visual-fixture.png \
  --host-compute-process-count 0 --host-ollama-status service_active_no_llama_server
```

## 2. Comparación con el intento 3 del 20 de noviembre

| Campo | Históricos | DQ-PILOT.38, intento 3 |
| --- | --- | --- |
| Imagen y dependencias | `crosstext2loc-gb10:f511` ARM64. El build de F5.11 y el inspect archivado del 4 de noviembre identifican `sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`. La salida histórica de esa imagen da PyTorch `2.11.0a0+eb65b36914.nv26.02` (banner NGC 26.02), CUDA 13.1, Transformers `5.9.0` y Accelerate `1.13.0`. | Mismo ID en el inspect del contenedor y en el plan. DQ-PILOT.40 comprobó Transformers `5.9.0`, Accelerate `1.13.0` y Safetensors `0.7.0` en esa imagen. El Python del lanzador en el host no es el runtime de inferencia. No se verificó equivalencia de drivers/kernel y configuración efectiva del host. |
| Modelo y checkpoint | `Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`, cinco shards Safetensors en el snapshot de esa revisión. C2 fija hash de config `f7c4eadfbbf522470667b797a3c89be2524832d2d599797248dc304fff447c30`. No consta en los artefactos del run histórico el hash agregado de los shards: no se certifica identidad byte a byte retrospectiva. | Misma revisión y hash de config. Plan fija manifest del snapshot `d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570`. |
| Carga | [`QwenTransformersAdapter`](../src/tfg_phase0/f5_text_transform.py): `AutoTokenizer` y `AutoModelForCausalLM` locales, `local_files_only=True`, `trust_remote_code=False`; para modelo `torch_dtype="auto"` → BF16, `device_map="cuda"`. Sin cuantización, offload, mapa repartido ni `model.to("cuda")` posterior. El adaptador llama a `empty_cache()` y reinicia picos antes del tokenizer; calcula el manifest después de cargar. | El worker DQ38 valida los contratos y delega al generador DQ32 verificado por SHA. Mismos argumentos, BF16 y destino CUDA; misma ruta base de Transformers. Tokeniza y valida la entrada antes de los pesos; reinicia picos antes de `from_pretrained`. Sin `empty_cache()` previo ni nueva lectura completa de pesos para recalcular identidad dentro del constructor. Es un proceso nuevo, no se ha demostrado un beneficio de vaciar caché. |
| Inferencia y residencia | CT2L ya residente al cargar Qwen. F5.11 usa `en_cartographic`; el smoke de noviembre usa una frase técnica y 24 tokens de salida como máximo. El VLM no estaba cargado en C2. | Solo Qwen; sin CT2L/VLM ni procesos compute ajenos, Ollama sin modelo residente en preflight. E0 congelado: plantilla sin thinking, greedy, semilla 0, máximo 256 tokens, EOS `[151645, 151643]`, PAD `151643`; no alcanzó generación. |
| Docker y recursos | Ambos smokes directos: `--rm --gpus all --network none`, pesos RO, sin `--memory`/`--memory-swap` ni cuota CPU explícita. F5.11: repo RO; noviembre: repo RW, `--ipc=host`, `memlock=-1`, `stack=67108864`. No consta un inspect de cgroups de esos smokes. El Compose histórico es otro entorno; su receta declara raíz RO, `restart: "no"`, `tmpfs` y red interna. | `docker create --pull=never`, GPU `device=0`, red `none`, raíz y entradas/código/modelo RO, salida dedicada RW, UID:GID `1000:1000`, `cap-drop=ALL`, `no-new-privileges`, 128 PID, IPC privado, `/dev/shm` 64 MiB, `/tmp` tmpfs de 1 GiB, sin reinicio. `Memory=0`, `MemorySwap=0`, `CpuQuota=0` y `memory.max`/`memory.swap.max=max`; los ceros Docker no significan swap deshabilitada. No se alcanzó un límite Docker. |
| Variables | Overrides de los smokes en los comandos de arriba. Compose declara `CUDA_VISIBLE_DEVICES=0`, `HOME=/root`, `HF_HOME=/tmp/huggingface` e identidad/configuración Atlas, entre otras; no es un dump de su entorno efectivo. | `PYTHONPATH=/code`, `PYTHONDONTWRITEBYTECODE=1`, `HOME=/tmp`, `HF_HOME=/tmp/hf`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` y entorno base NGC, p. ej. `CUDA_MODULE_LOADING=LAZY`. No figura `HF_DEACTIVATE_ASYNC_LOAD` ni un override del allocator en el inspect. Los comandos históricos tampoco fijan ese flag; no hay un dump histórico completo. |
| RAM disponible | Noviembre: 98.512.576.512 B en el host antes del run, 97.930.031.104 B en preflight interno, 94.444.007.424 B antes de Qwen (C1), 78.368.870.400 B al terminarlo (C2). Sin mínimos intrafase ni RSS separado. | 92,218–92,237 GiB (tres muestras de preflight), mínimo muestreado 67,554 GiB; RSS máximo 8,553 GiB y cgroup máximo 8,307 GiB. Ni RSS ni cgroup equivalen al pico CUDA, que no se persistió. |
| Swap y supervisión | Noviembre: 2.075.332.608 B libres en C1; 2.075.336.704 B libres en C2. Gate **después** de Qwen y antes de VLM: RAM ≥40 GiB, aumento de swap ocupada ≤1 GiB C0→C2 y solo procesos propios. No había parada intrafase por PSI reciente, `pswpin/out` o reclaim. No se encontró STOP de memoria equivalente en F5.11. | 2.760 KiB libres (≈2,7 MiB) en preflight y durante la carga; sin incremento de swap I/O ni OOM observado y swap de cgroup 0. B supervisa host y cgroup durante la carga, con STOP por PSI reciente ≥0,10 % sobre una ventana de hasta 10 s, además de otros controles de memoria. Timeout 360 s; una carga/una inferencia como máximo, sin retry ni fallback. |

La invocación de host registrada fue `python -m scripts.run_dq_pilot38_qwen_e0
execute --package <evidencia>/pending --approval <evidencia>/authorization.approved.json
--memory-policy B`, usando `/home/dataai/Projects/vllm-docker/.venv/bin/python`.
Entrypoint real del contenedor: `python -m scripts.run_dq_pilot38_qwen_e0_worker`
en `/code`. Aquí `<evidencia>` identifica el directorio de DQ38, no un paquete reutilizable.

## 3. Qué explica la parada y qué muestran los históricos

- **Causa inmediata verificada:** `PolicyStop: PSI reciente excedido`. Llegó a
  **155/399 (39 %, `00:46` en la barra)**. A las 18:17:47 UTC, los deltas `some/full`
  del host (56.866/56.862 µs en 9,893319 s) dieron **0,574792/0,574752 %**,
  ambos por encima de 0,10 %, aunque `avg10` aún redondeaba a cero. El intervalo
  final también registró reclaim directo `+67/+67`, `kswapd +187.003/+187.003`
  (scan/steal) y `allocstall_normal +1`.
  La señal de PSI se evalúa antes de la excepción de vigilancia de reclaim; B no
  llegó a iniciar un episodio de vigilancia. El contenedor salió a los 61,226 s
  con 137 y `OOMKilled=false`: no fue timeout, OOM registrado ni fallo Python del
  loader. No hay duración completa de carga, pico CUDA, inferencia ni salida E0.
- **Histórico Qwen textual (C1→C2):** los totales acumulativos PSI `some/full`
  fueron idénticos en ambos extremos (`242414698/242177949` µs). En el alcance
  global de esos contadores, no se registró un pulso PSI como el de DQ38 en esa
  carga. La ocupación de swap bajó 4 KiB netos, pero no hay contadores de I/O o
  reclaim para descartar actividad intermedia. No se encontraron eventos OOM en
  el journal de kernel consultado para ese smoke; esto no sustituye la serie
  de contadores. En F5.11 el éxito por sí solo no prueba ausencia de presión.
- **Histórico VLM (C2→C3), no achacable al Qwen textual:** con Qwen y CT2L aún
  residentes, PSI subió a `avg10=0,05 %` en el punto C3 y creció la ocupación de
  swap en 2.074.898.432 B, hasta dejar 438.272 B libres. Entre C2 y C3, los totales
  PSI aumentaron 387.629/380.476 µs; no permiten reconstruir ventanas de 10 s ni
  decidir si B habría parado. Después de terminar, no quedaron procesos compute,
  repuntó la RAM y `avg10` volvió a 0, pero la swap siguió casi llena. Es evidencia
  de recuperación **después** de terminar, no garantía de seguridad durante la carga.
- **Origen de la presión no confirmado:** el margen de swap era mucho menor en
  DQ38, pero no hubo swap I/O observado durante ese intento. La RAM disponible no
  mide todas las restricciones de asignación. El cgroup no registró PSI o reclaim;
  eso no localiza el origen del PSI global ni excluye efectos de CUDA unificada.
  Estado previo de caché/allocator, procesos CPU, E/S y configuración del host no
  están igualados. No hay evidencia de que IPC, `memlock`, el flag de carga
  secuencial o `empty_cache()` expliquen la divergencia.

## 4. Reutilización, cambios mínimos y siguiente prueba

**La carga histórica ya se reutiliza a nivel de llamada.** Sustituir el worker por
el adaptador F5.11 completo cambiaría generación, momento de validación y lecturas
de identidad sin aislar una diferencia en el loader. No se recomienda restaurar
su contenedor (IPC host, montajes RW) ni la residencia conjunta. Si interesa evitar
duplicación en el futuro, compartir solo la construcción local del modelo y dejar
tokenización/validación previa, `GEN`, identidad y manifiestos, contrato de sesión,
salidas atómicas, autorización de un solo uso, timeout y supervisión en el worker
actual. El mismo entrypoint aislado puede empaquetarse después en Compose sin
delegar la vigilancia del host a un healthcheck ni cambiar A/B.

**Cambio mínimo recomendado: ninguno al cargador, Docker o política ahora.** Si
se aprueba trabajo adicional, añadir solo trazabilidad de fases (timestamps
monotónicos de tokenización, entrada/salida de `from_pretrained`, primera señal
CUDA disponible y STOP), sin sincronizaciones extra en la ruta crítica ni
hashar pesos adicionales. No confundir la recuperación de RAM tras parar con
recuperación bajo carga. Faltan trazas comparables de presión del host/cgroup,
reclaim y E/S, estado inicial de caché y memoria del allocator durante la carga.

**Siguiente prueba, no iniciada:** con aprobación, validar en CPU los nuevos
marcadores mediante una lectura/asignación sintética acotada, sin pesos ni GPU.
La pregunta no es si un loader distinto funciona, sino si la traza distingue
presión de fondo, presión coincidente con la fase de carga y recuperación tras
la parada. Registrar PSI con reloj monotónico, deltas no solapados de
PSI/reclaim/swap/OOM y RAM/caché antes, durante y después, sin forzar presión ni
prolongar la prueba tras un STOP. Usar la traza DQ38 como caso de regresión:
debe producir el mismo STOP, sin publicar E0 ni mutar la sesión. La prueba CPU
no reproduce CUDA unificada ni demuestra que la carga real termine. Confirmarlo
exigiría autorización separada y un diseño que mantenga el supervisor; no se
prepara aquí un cuarto intento.

## Fuentes auditadas

- Historial local de comandos (lectura): F5.11 build `prt_1628aabd30011TupSoOOUwEmfG`,
  smoke `prt_1628af0b5001p1goYxRut6RPYI`, Compose `prt_1628cb65f0019hD4T87kCQLW7Q`;
  noviembre, versión/inspect `prt_1a62dc78c001yWNoJio7pkjru7`, smoke
  `prt_1a6455f1d001FrmwTrUGBJ44Fe`. Referencias de código histórico: Git `1b18034`
  (F5.11) y `9540775` (smoke triple publicado después del run). El manifiesto
  persistido prevalece sobre campos añadidos al script a posteriori.
- `results/generated/triple-model-coexistence-smoke-v1/`: 14/14 hashes y tamaños
  comprobados. SHA-256 de `manifest.json`:
  `47b0325e6db94d199971b2b44fe31ee5b4b14ee37d0d5036550a93b045815f64`.
- `/tmp/opencode/dq-pilot38-qwen-e0-20261120T180859Z/`: invocación, inspect,
  stderr, preflight, auditoría y plan de intento cotejados con
  `execution-evidence.hashes.json` (SHA-256
  `ad5baa6b5c66b35f138d7efc9aebf40b13f01b3eb8189e187b610f2e2cb3c75b`). También se
  cotejaron telemetría y terminal del estado externo, y los 12 scripts de
  `plan.json` contra el worktree local `tfg-integrated-app`. En ese worktree se
  consultaron los informes DQ-PILOT.38–40 para contraste.

Auditoría de solo lectura sobre ejecución y artefactos: sin cargas, GPU, CT2L,
DialogueVPR ni datos reservados; sin cambios operativos o de A/B.
