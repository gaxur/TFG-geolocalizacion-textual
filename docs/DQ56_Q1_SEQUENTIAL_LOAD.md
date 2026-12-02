# Q1: materialización secuencial bajo DQ56

## Diagnóstico de la ejecución conservada

Operación `4329faf1-8528-4f3f-9674-9a14fe87653c`, unidad DQ56 con PID 363788.
`t` es tiempo monotónico desde la primera muestra, no tiempo desde el primer
tensor. El progreso del worker solo ofrece tiempo relativo al cargador.

| Tramo | MemAvailable | Cgroup | Señal |
|---|---:|---:|---|
| 11,387–12,417 s | 90,27 → 74,34 GiB | +126 MiB | Sin incremento de PSI. Compatible con el *warmup* del allocator, no demostrado. |
| 49,407–50,434 s | −1.051 MiB | +166 MiB | +9 µs PSI global; se confirmó sin repetición en la muestra siguiente. |
| 53,518–54,552 s | −97 MiB | +163 MiB, predominio anónimo | +7.397/+7.283 µs PSI global `some/full`. Sin deltas locales de reclaim, PSI ni `memory.events`; último progreso 132/729. |
| STOP → primera muestra de postflight (2,054 s) | 66,81 → 90,98 GiB | Worker terminado | +64 páginas de scan/steal directos, +272 de swap-out y PSI `avg10` 0,14 %, medidos después del STOP. |

No hubo salto anómalo del cgroup en la muestra del STOP. No se encontraron
eventos de error NVIDIA/UVM u OOM en el diario del kernel de esa ventana. No
constan trazas por asignación del driver ni por tarea global: la reserva,
las transferencias y la caché de archivos en GB10 son fuentes plausibles de
presión durante la carga, no una atribución del segundo pulso.

## Cambio y alcance

Transformers 5.9.0 abre los cuatro shards safetensors locales con `mmap` y usa
vistas diferidas. El índice y las cabeceras, sin leer pesos, identifican 729
tensores BF16 (15,45 GiB). El backend ya construye el modelo en `meta`, hace
colocación directa `{"": "cuda:0"}` y no construye ni mueve un segundo modelo CPU.
En esta versión `low_cpu_mem_usage` es un argumento legado sin efecto. El
allocator realiza una reserva antes de materializar los pesos; no se cambia.

En el worktree operativo `feature/integrated-app`, DQ17 activa
`HF_DEACTIVATE_ASYNC_LOAD=1` solo alrededor de `from_pretrained` para sesiones
vivas bajo DQ56. Se restaura el entorno aun si falla. El cargador usa las mismas
operaciones de materialización, sin los futuros concurrentes (hasta cuatro
hilos). No cambia el checkpoint, BF16, SDPA, el destino, el prompt ni la
generación. Tres pruebas CPU verificaron la restauración, los argumentos y la
identidad exacta de pesos de un Qwen2.5-VL sintético multishard. No verifican el
pico de GB10, la equivalencia de generación en GPU ni la latencia real. El
modo residente no evita la primera carga y no se habilita entre rondas con
otros modelos en este protocolo.

## Validación en GB10 y procedimiento de referencia

La única [ejecución autorizada](EXPERIMENTS.md#2026-11-23--q1-secuencial-en-gb10-stop-durante-la-carga)
del loader secuencial terminó en 148/729 tensores por PSI global con reclaim
directo. No hubo Q1 ni reintento. El procedimiento de esa validación se conserva
a continuación como referencia histórica; no autoriza volver a ejecutarla.

1. Desde el worktree operativo, usar `scripts.reissue_dq_q1` con la sesión
   `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`, el intento
   `4329faf1-8528-4f3f-9674-9a14fe87653c` como `--previous-id`, su directorio
   como `--previous-run`, el hash de su terminal admitido como
   `--terminal-sha256` y un UUID nuevo como `--request-id`. Usar
   `.runtime/dq-integrated-e0/{sessions,inbox}` del checkout principal para
   `--session-root` y `--inbox`. No usar un ID, salida ni recibo anterior.
2. Obtener el nuevo `expected` y `visual-context` desde FastAPI en loopback.
   Contrastar que solo cambie el ID en `expected`. Ejecutar `prepare` de
   `scripts.run_dq_pilot56_host` con el panel, los JPEG y checkpoint existentes,
   un paquete y salida nuevos. Verificar que el plan selle los hashes nuevos
   de `worker` y `runtime_implementation` y el mismo DQ56 v3 que el intento
   anterior. Registrar la autorización directa canónica, con caducidad,
   hash de plan y de operación, un lanzamiento y cero reintentos.
3. Ejecutar desde el worktree con el intérprete DQ56 ya validado:

   ```bash
   PYTHONPATH=src:. "$DQ56_PYTHON" -B -m scripts.run_dq_pilot56_host run-authorized \
     --expected "$EXPECTED" --packet "$PACKET" --state "$STATE" --inbox "$INBOX" \
     --api-port "$API_PORT" --authorization "$APPROVAL" --approved-sha256 "$APPROVED_SHA256"
   ```

   El supervisor debe pasar su preflight bajo el lock, sin procesos CUDA ajenos
   ni modelos Ollama residentes, con memoria y PSI dentro de política y
   StageLease libre. Mantener DQ56 v3 y el límite de 300 s. Si retorna STOP,
   conservar la traza y no repetir. Admitir el terminal en FastAPI; si hay una
   Q1 válida, presentarla y esperar una respuesta humana antes de seguir.

## Auditoría del warmup del allocator en Transformers 5.9.0

En el intérprete sellado de GB10, `Qwen2_5_VLForConditionalGeneration`
hereda `from_pretrained` y `_load_pretrained_model` sin sobrescribirlos.
`modeling_utils.py` llama a `caching_allocator_warmup` antes de abrir los
shards si `device_map` no es nulo y la ruta no es HQQ ni Quark. Para
`{"": "cuda:0"}`, el helper estima los bytes de los parámetros, ajusta por
la memoria y caché del dispositivo y llama a `torch.empty` con un buffer
temporal FP16. El dtype de ese buffer no cambia los pesos BF16. SHA-256 del
archivo instalado:
`5a01834350dedc53fbf56b01055441837bde7c5d79543b38765627cc64205231`.

No hay argumento público ni variable de Transformers 5.9.0 que omita solo
esa asignación manteniendo el mapa CUDA. `HF_DEACTIVATE_ASYNC_LOAD` controla
los futuros en `core_model_loading.py`, después del warmup. Quitar el mapa o
usar CPU evita el warmup CUDA pero cambia la colocación durante la carga;
mover luego el modelo completo a CUDA puede solapar copias. `max_memory` no
desactiva el helper con el mapa explícito y cambiar la caché de PyTorch no
elimina la llamada a `torch.empty`. No se implementó un parche interno.

Las tres pruebas CPU del cargador existente pasaron con el intérprete sellado:
restauración tras fallo, ausencia de futuros e identidad de pesos BF16 y
configuración de generación en Qwen2.5-VL sintético multishard. La prueba
focal adicional interceptó `torch.empty` en el helper real: con el tamaño del
índice de los 729 tensores y caché simulada vacía, pidió **15,45 GiB** para
`cuda:0` aun con el flag secuencial; para CPU no pidió ese buffer. Fue una
simulación sin inicializar CUDA, no una medida física ni una atribución del
STOP. Se comprobaron el sello y el recibo de cierre anteriores.

La alternativa compatible es que el cargador exponga una opción que salte
solo el warmup, sin cambiar el mapa ni la materialización. Buscar o proponer
ese soporte upstream antes de ensayar una nueva versión fijada en CPU; no
asumir que una actualización lo ofrece. No se reemitió Q1 ni se lanzó GPU.

## H27 frente a la ruta de Q1 y prueba de CPU a CUDA

Comparación de los artefactos históricos privados DQ-PILOT.11 y .18 con el
paquete sellado de la sesión viva. DQ-PILOT.18 repitió la pregunta de .11
con el worker genérico; no se volvió a ejecutar H27.

| Dimensión | H27 (.11 y .18) | Q1, antes de CPU→CUDA |
|---|---|---|
| Software y CUDA | Transformers 5.9.0, Torch 2.11.0+cu130, CUDA build 13.0, GB10 (SM 12.1); driver 580.173.02 acreditado en .18 | Mismos contratos de versiones, GPU y driver |
| Carga | Safetensors locales y `from_pretrained` con `{"": "cuda:0"}`; BF16 y SDPA. No consta que se fijara el flag secuencial | Mismo checkpoint, mapa, BF16 y SDPA; flag secuencial explícito |
| Warmup | Lo activa ese mapa en Transformers 5.9.0; reserva histórica no medida por separado | Misma llamada antes del primer shard; 15,45 GiB fue una simulación posterior, no una medida histórica |
| Aislamiento y presión | .18 usó un subproceso con grupo propio y timeout, sin cgroup dedicado acreditado. Guardas alrededor de la inferencia, sin monitor continuo en .18; .11 registró continuamente RAM/RSS, sin evidencia de una parada equivalente por PSI acumulado | Unidad systemd/cgroup e aislamiento DQ56, StageLease y monitor global/local con parada por PSI y reclaim durante la carga |

Evidencia histórica: `telemetry.json` de DQ-PILOT.11 SHA-256
`365bb01df12323aaa7e2aff10dfd1a0085dc09fab5747fe193ccfb2e79f86` y configuración
de DQ-PILOT.18 SHA-256
`bffe0d9b7d5b54db56e45a24feacc3138308346004223affc10242a135eb37c0`.
La diferencia más clara es la guarda durante la carga, no una versión de
Transformers ni la ausencia de warmup. No sabemos qué pulsos hubo en H27.

**A, no seleccionada:** el código publicado de Transformers [v5.24.0](https://github.com/huggingface/transformers/blob/v5.24.0/src/transformers/modeling_utils.py)
y los tags `v4.55.2` y `v4.57.1` conservan la llamada con el mapa CUDA para
esta ruta; no se identificó allí un control explícito. No se instaló otra versión.

**B, ejecutada:** `from_pretrained` en CPU con el cargador secuencial y
verificación de que cada parámetro BF16 apunta a un shard mapeado, no a una
copia anónima del modelo. Solo entonces se permite `Module.to('cuda:0')`
bloqueante, sobre la misma instancia y sin conservar un segundo `state_dict`.
Las vistas de archivo y las asignaciones CUDA pueden coexistir durante la
transferencia; los datos en páginas de archivo no equivalen a una segunda
copia anónima, pero la memoria unificada sigue compartida. No se cambiaron
internals de Transformers, el modelo, la generación ni las guardas.

La operación `a23e1f54-1524-4267-bc00-a6930923ec7e` verificó **729/729 en CPU**
y empezó la transferencia. Se detuvo antes de completarla; no hubo Q1.
[Mediciones y cierre](EXPERIMENTS.md#2026-11-23--q1-de-cpu-a-cuda-carga-cpu-completa-stop-en-transferencia).
