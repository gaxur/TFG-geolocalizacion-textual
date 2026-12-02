# DQ-PILOT.40 — Carga de Qwen3-8B: materialización secuencial experimental

**Resultado:** hay un cambio acotado que reduce el número de materializaciones
simultáneas, `HF_DEACTIVATE_ASYNC_LOAD=1`. Se comprobó el cambio de ruta en CPU
con las dependencias exactas; **no se ha medido una reducción del pico en GB10**.
El worker real queda intacto y E0 sigue bloqueada. No se reevalúa DQ-PILOT.39.

## Mecanismo del intento 3

Se cotejaron los SHA-256 de [DQ38](../scripts/run_dq_pilot38_qwen_e0_worker.py)
y del [generador DQ32 delegado](../scripts/run_dq_pilot32_qwen_e0_worker.py)
con el plan histórico. La llamada exacta del generador es:

```python
AutoModelForCausalLM.from_pretrained(
    model_path, local_files_only=True, trust_remote_code=False,
    torch_dtype='auto', device_map='cuda',
)
```

Entorno comprobado mediante metadatos y fuentes del contenedor local ARM64
(`aarch64`) sin GPU, con la imagen del intento 3:
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`.
Transformers **5.9.0**, PyTorch **2.11.0a0+eb65b36914.nv26.2**,
Accelerate **1.13.0** y Safetensors **0.7.0**. El entorno histórico no fijaba
`HF_DEACTIVATE_ASYNC_LOAD`.

- **Pesos.** Snapshot `Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`.
  `config.json` declara `torch_dtype: bfloat16`; el índice y las cabeceras de
  los cinco shards concuerdan: 399 tensores, todos `BF16`, 16 381 470 720 B
  (15,256 GiB) de pesos, sin leer payload. El máximo individual es
  1 244 659 712 B (embeddings y `lm_head`, pesos no ligados). `auto` selecciona
  BF16 con esta configuración; no hay conversión general a FP32 para cargar.
- **Inicialización.** Transformers 5.9.0 construye el esqueleto en `meta`
  para esta ruta, sin una segunda copia inicializada de todos los pesos.
  El worker no pasa `low_cpu_mem_usage`; esta versión descarta ese argumento
  legado, no es un interruptor adicional. El mapa simple asigna todo a un
  solo CUDA (`LOCAL_RANK` por defecto 0); se requiere Accelerate, pero no se
  infiere un mapa repartido ni se llama al dispatch multi-dispositivo con hooks.
- **Carga y transferencias.** El snapshot está en ext4 local, con bind mount
  de solo lectura. En esta ruta `safe_open(..., device='cpu')` abre los cinco
  shards y registra vistas diferidas `get_slice` para todos los pesos. No es
  una lectura íntegra de los shards como `bytes`. Cada vista se materializa
  al acceder a `tensor[...]`, y `.to(device=..., dtype=...)` transfiere el
  tensor a CUDA; se instala el tensor resultante como parámetro, no se hace
  `model.to('cuda')` sobre un modelo CPU completo. El posterior `inputs.to`
  mueve los tokens, no los pesos. CUDA y CPU comparten memoria física en GB10,
  pero eso no convierte `.to` ni la caché de fichero en un único almacenamiento.
- **Dos costes distintos.** Antes de materializar pesos, el loader llama
  a `caching_allocator_warmup`: solicita un `torch.empty` temporal en CUDA
  de tamaño calculado a partir de los parámetros, ajustado por caché y memoria
  del dispositivo. El `float16` de ese buffer solo fija el tamaño por elemento;
  no altera BF16. El tensor se libera al salir, pero el allocator puede retener
  la reserva para reutilizarla. No demuestra dos copias completas de pesos.
  Después, el loader por defecto usa hasta cuatro hilos que adelantan
  materializaciones mediante `Future`: pueden solaparse accesos al respaldo CPU
  y transferencias/asignaciones de destino. Los resultados son los pesos que se
  instalan, no una segunda copia CUDA del modelo. No se conoce el solape real,
  el staging interno de CUDA ni el tamaño del pico histórico; el worker no
  terminó la carga y no persistió su pico Torch.

## Comparación y cambio aislado

| Opción | Qué cambia | Decisión |
|---|---|---|
| Actual: mmap, `meta`, carga directa y paralela | Acorta potencialmente la carga; adelanta varios tensores con futuros | Referencia operativa, intacta |
| `HF_DEACTIVATE_ASYNC_LOAD=1` | Sin pool; el mismo materializador se ejecuta cuando se consume cada peso. No cambia ubicación, dtype, pesos, mmap ni warmup | **Única variante recomendada para evaluar** con este stack |
| Explicitar `low_cpu_mem_usage=True`, `dtype=bfloat16` o `cuda:0` | Argumento legado ignorado o los mismos dtype/destino del caso actual | No reducen las asignaciones |
| CPU y después `.to('cuda')`; mapa automático o `device_map='sequential'` | La primera opción materializa un modelo CPU; las otras eligen colocación, no serializan el loader | No mejoran la ruta directa probada; no usar como sustituto del flag |
| `disable_mmap=True` | La fuente lee shards completos como `bytes` y acumula tensores CPU | Descartado para este objetivo |
| Omitir el warmup mediante parche interno | Evitaría una asignación identificable, pero retira una optimización del allocator y no hay un flag equivalente en esta ruta | No propuesto: mayor riesgo de fragmentación/latencia, sin medida en GB10 |

El [módulo experimental](../research/qwen_e0_sequential_load.py) fija solo ese
flag en el proceso dedicado, restaura el entorno incluso al fallar y delega al
generador original con los mismos argumentos. No tiene CLI ni es llamado por
un lanzador. No cambia snapshot, tokenizer, plantilla, semilla, `enable_thinking`,
decodificación greedy, 256 tokens máximos ni EOS/PAD. No modifica A/B ni añade C.

**Expectativa y límite:** se elimina el adelanto en paralelo y, por tanto, la
posibilidad de varias materializaciones explícitas del loader a la vez. Esto
podría reducir la presión transitoria al combinar pesos grandes, E/S y copias;
no reduce los 15,256 GiB de pesos, no evita el warmup ni garantiza menos caché
o menor pico global. La reserva del allocator podría dominar. El cambio puede
ralentizar la carga y alcanzar el mismo timeout de 360 s; no se propone ampliarlo.
No se afirma equivalencia de salida bit a bit en la GPU a partir del test CPU.

## Validación CPU y siguiente decisión

**4/4 pruebas OK** en la imagen exacta con `runc`, red desactivada, CPU sin
dispositivos GPU y sin montar los shards de Qwen. Un GPT-2 sintético pequeño
BF16 en seis shards comprobó `Future` frente a llamadas diferidas, igualdad de
los tensores/precisión, configuración de generación y tokens greedy. El
tokenizer real y el request histórico comprobaron el hash del prompt, contrato
`GEN`, plantilla sin thinking e inputs idénticos de **203 tokens**; sin
instanciar Qwen. Se probó también delegación exacta y restauración del entorno.

La comprobación funcional secuencial barata ya se hizo. **No adelantar una
prueba CUDA a la observación CPU acotada.** Siguiente decisión: aprobar, o no,
una comparación CPU focalizada de materialización paralela/secuencial en un
sustituto acotado, midiendo temporales/tiempo sin modelo real ni cambios de
política. No mide staging CUDA ni garantiza resolver el bloqueo. Si después se
considera una carga CUDA real, requiere otra aprobación explícita para la
variante, su código/imagen/flag/artefactos ligados y la operación de carga
con los límites y B sin cambios. No se prepara aquí ningún intento ni se expide
autorización; tampoco se modifica el host u otros contenedores.

### Identidades de evidencia

| Fuente | SHA-256 |
|---|---|
| `transformers/modeling_utils.py` | `5a01834350dedc53fbf56b01055441837bde7c5d79543b38765627cc64205231` |
| `transformers/core_model_loading.py` | `7fcc267a8bd91d7dce38ad610d2751e38e2937c73049756efcd7c52a50359150` |
| `transformers/integrations/accelerate.py` | `7ad89defc59ad25380529ad52fa6288464b3ba19ecfded159bde01c8a2c3c017` |
| `config.json` del snapshot | `f7c4eadfbbf522470667b797a3c89be2524832d2d599797248dc304fff447c30` |
| `model.safetensors.index.json` | `f9fdbcb91c23971c13ec5d5f2573d2349e8f61f2f049371ec699281748fdb1bc` |
| Log local `/tmp/opencode/dq40-load-cpu.GdSC8L/tests.log` | `6f54252fdb96e790472bf51bcf4dc5fdabf8af3a4a766b1d8b97970e10d08823` |

Suite: [`tests.test_qwen_e0_sequential_load`](../tests/test_qwen_e0_sequential_load.py),
con `DQ40_TOKENIZER` limitado a los ficheros de tokenizer/configuración y
`DQ40_REQUEST` al request persistido del intento 3. No se copió ningún peso.
