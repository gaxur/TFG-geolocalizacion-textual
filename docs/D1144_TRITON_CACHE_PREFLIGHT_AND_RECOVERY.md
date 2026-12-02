# D114.4: corrección de caché Triton y preflight de escritura

## 1. Resultado ejecutivo

D114.4 diagnostica y corrige, sin GPU, el error que detuvo D114.3:

```text
OSError: [Errno 30] Read-only file system: '/root/.triton'
```

Resultado:

```text
ROOT_CAUSE_CONFIRMED
DEDICATED_TRITON_TMPFS_READY
DURABLE_WRITE_PREFLIGHT_PASS
RUNTIME_WRAPPER_CHECK_PASS
NEGATIVE_TESTS_PASS
TORCH_NOT_IMPORTED_DURING_WRITE_PREFLIGHT
CUDA_NOT_INITIALIZED
MODEL_WEIGHTS_NOT_LOADED
GPU_NOT_EXECUTED
GO_FOR_NEW_GPU_AUTHORIZATION
```

`GO_FOR_NEW_GPU_AUTHORIZATION` significa únicamente que puede revisarse una nueva
solicitud independiente. No autoriza inferencias ni crea una autorización GPU.

## 2. Configuración D114.3 auditada

### Imagen y proceso

| Propiedad | Valor |
|---|---|
| Imagen | `qwen3-vl-dialogue-worker:xgrammar-0.2.1-d1141-v1` |
| Image ID | `sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df` |
| Arquitectura | ARM64 |
| Usuario efectivo | `uid=0(root)`, `gid=0(root)` |
| Umask | `0022` |
| HOME | `/root` |
| WorkingDir de imagen | `/workspace/CVG-Text` |
| WorkingDir D114.3 | `/workspace` |
| Root filesystem | `--read-only` |
| Red | `--network none` |
| `/tmp` | tmpfs RW |

D114.3 no definió `TRITON_CACHE_DIR`, `TRITON_HOME` ni un mount escribible bajo
`/root`. Un tmpfs escribible en `/tmp` no cambia por sí solo la ruta que Triton
resuelve desde `HOME=/root`.

### Montajes D114.3 relevantes

- proyecto en `/workspace`, read-only;
- fixture/autorización en `/campaign`, read-only;
- preflight D114.1 en `/preflight`, read-only;
- modelo en `/model`, read-only;
- output separado, read-write;
- `/tmp`, tmpfs read-write;
- ningún mount para `/root/.triton`.

## 3. Causa raíz

La escritura no procede directamente de Qwen, Transformers o el contrato D114.
La cadena comprobada es:

1. el worker crea un `LogitsProcessor` XGrammar;
2. el processor aplica el bitmask a logits CUDA;
3. `xgrammar.matcher` selecciona `backend="triton"` cuando el tensor es CUDA;
4. `apply_token_bitmask_inplace_triton.py` lanza el kernel Triton;
5. el compilador llama a `triton.runtime.cache.get_cache_manager`;
6. `FileCacheManager` ejecuta `os.makedirs(self.cache_dir, exist_ok=True)`;
7. sin override, Triton 3.6.0 resuelve el cache desde `HOME=/root` a
   `/root/.triton/cache`.

Evidencia dentro de la imagen:

- XGrammar 0.2.1, `matcher.py` líneas 149-171;
- kernel XGrammar Triton, `apply_token_bitmask_inplace_triton.py` líneas 117-128;
- Triton `compiler.py` línea 248;
- Triton `runtime/cache.py` líneas 51-55;
- Triton `knobs.py` líneas 343-347;
- `pytorch-triton==3.6.0+git9844da95.nv26.2`.

El directorio se intenta crear en la primera aplicación CUDA del bitmask, después
de cargar el modelo. Por eso el preflight D114.1, que no usaba GPU, no detectó el
problema.

## 4. Corrección mínima

Se conserva el rootfs read-only y no se monta `/root`. La futura configuración
usa:

```text
TRITON_CACHE_DIR=/run/d1144-triton/cache
HOME=/tmp/d1144-home
HF_HOME=/tmp/d1144-huggingface
TORCHINDUCTOR_CACHE_DIR=/tmp/d1144-torchinductor
```

Montajes efímeros y aislados:

```text
--tmpfs /run/d1144-triton:rw,exec,nosuid,nodev,size=128m
--tmpfs /tmp:rw,exec,nosuid,nodev,size=2g
```

Razonamiento:

- `TRITON_CACHE_DIR` fija directamente el cache normal de compilación;
- el tmpfs desaparece al terminar y no comparte caché con otros procesos;
- `/root/.triton` debe permanecer ausente;
- `HOME`, Hugging Face y TorchInductor se separan como cachés auxiliares bajo
  `/tmp`; no sustituyen ni se confunden con el cache Triton;
- no se usa backend remoto, cache manager custom, dump u override;
- se mantienen `--read-only`, `--network none` y `--cap-drop ALL`;
- no se requieren privilegios adicionales ni cambios en la imagen.

El flag `exec` se fija prospectivamente porque un simple probe de escritura no
demuestra que una futura carga de artefactos compilados tolere `noexec`. D114.4 no
ejecuta un kernel Triton real porque eso requeriría CUDA, prohibida en esta fase.

Policy:

`config/d1144_triton_cache_policy.json`

SHA-256:

```text
39e90fac57500becdaab451f918dbf25c7eb81ab1d02983de4086df4758bdcf0
```

## 5. Preflight obligatorio

Script:

`scripts/preflight_d1144_triton_cache.py`

SHA-256:

```text
444aca3f005674685449d5c847fc6d7d4ab90b7c835e99238ef1af93cf089c3a
```

Artefacto final:

```text
/tmp/opencode/d1144-triton-cache-preflight-v2/preflight.json
```

Identidad:

```text
preflight_id d1144-preflight-sha256-a8815bc914c2207855db7207a9b5554ef81de1cf93f5b6dc6536551d679f6f72
SHA-256 65058012b0b2ed50986a2351268e18d0fd1b34e8899f9a2faa6c46ef0551afb8
```

Comprobaciones realizadas antes de importar Torch:

1. usuario efectivo UID/GID;
2. variables exactas de caché;
3. ausencia de variables Triton remotas/custom/dump/override;
4. path absoluto y dedicado `/run/d1144-triton/cache`;
5. mount point exacto `/run/d1144-triton`;
6. filesystem `tmpfs`, RW, `nosuid`, `nodev`;
7. `/tmp` como tmpfs RW dedicado;
8. creación de directorio Triton;
9. write, flush, `fsync`, readback y delete;
10. mismos probes para HOME, HF_HOME y TorchInductor;
11. root filesystem efectivamente read-only;
12. ausencia de `/root/.triton`;
13. enlace por hash al preflight D114.1;
14. herencia de 985/985 XGrammar, vocabulario 151936, EOS 151643/151645 y schema
    D114 exacto;
15. Torch ausente, CUDA no inicializada y pesos no cargados.

Todos los probes escribieron 38 bytes, sincronizaron, leyeron el mismo SHA y
eliminaron el archivo.

## 6. Wrapper de ejecución futura

Wrapper:

`scripts/run_d1144_xgrammar_quality_gpu_worker.py`

SHA-256:

```text
7580bb3519dfb9887fdb63aea4904f837e5a56639de498d4d04ecbe51a70b3e8
```

Antes de delegar al worker:

- verifica policy y preflight por SHA;
- exige el mismo entorno;
- vuelve a inspeccionar mount tmpfs RW;
- crea y repite write/fsync/read/delete en el contenedor de ejecución;
- prueba las tres cachés auxiliares;
- rechaza `/root/.triton`;
- verifica XGrammar, tvm-ffi, bindings y adaptador HF;
- confirma CUDA no inicializada;
- no contiene fallback LMFE ni reparación.

Importar XGrammar 0.2.1 importa Torch como dependencia. La afirmación precisa es:

- durante los probes de escritura, Torch no está importado;
- después de importar XGrammar para verificar identidad, Torch está importado;
- CUDA sigue sin inicializarse;
- no se cargan pesos.

El modo `--cache-runtime-check-only` pasó dentro de un contenedor nuevo con la
configuración prospectiva y terminó sin delegar.

## 7. Pruebas negativas

Todas se ejecutaron sin GPU, red, Torch en el preflight o pesos:

| Caso | Resultado esperado | Resultado |
|---|---|---|
| Sin mount Triton dedicado | Rechazar | PASS, rechazado |
| Bind mount Triton read-only | Rechazar | PASS, rechazado |
| `TRITON_CACHE_DIR` distinto | Rechazar | PASS, rechazado |
| Backend remoto definido | Rechazar | PASS, rechazado |
| Wrapper con mount read-only | Rechazar antes de XGrammar | PASS, rechazado |
| Wrapper con entorno cambiado | Rechazar antes de XGrammar | PASS, rechazado |

Mensajes observados:

```text
mount Triton no es tmpfs RW dedicado
variables de caché incompatibles
variables Triton prohibidas: ['TRITON_REMOTE_CACHE_BACKEND']
mount Triton D114.4 no es tmpfs RW dedicado
entorno de caché cambió tras preflight D114.4
```

Los logs quedan bajo `/tmp/opencode/d1144-negative-*.log`.

## 8. Nueva ejecución científica preparada

Request:

`config/d1144_quality_gpu_recovery.request.json`

Estado:

```text
pending_explicit_authorization
approved = false
gpu_authorized = false
```

Conserva:

- muestra D114.3 de 74 fotografías;
- 24 anotaciones humanas y commitment congelados;
- 12 predicciones D114.2 reutilizables;
- fixture de 62 imágenes con SHA
  `28bf763ef2c91dc5f174459fdebe42d2a87796b9e8b00cb09eb1dd7ef83f3f7f`;
- mismo modelo, revisión, contrato, prompt, schema, policy y parámetros;
- una carga, máximo 62 inferencias, una llamada por imagen, cero retries;
- XGrammar obligatorio, 96 tokens y parada automática;
- output root futuro nuevo;
- cero GT, labels, contexto, selector, questioner, red o descargas.

Las tres llamadas D114.3 fallidas tienen 0 raw y 0 tokens. No son predicciones
visuales, no se reutilizan y no reducen las 62 llamadas físicas del request nuevo.

El request enlaza el run fallido, sample, commitment humano, D114.1, policy,
preflight y wrapper D114.4. No existe autorización consumible ni output root.

## 9. Reproducibilidad y limitaciones

- La imagen Docker no cambia; la corrección es exclusivamente configuración de
  mounts, entorno y wrapper.
- La escritura POSIX está validada, pero no se compiló un kernel Triton real por
  la prohibición de GPU de D114.4.
- El siguiente preflight deberá repetirse inmediatamente antes de una campaña
  autorizada y verificar también recursos y runtime.
- Un tmpfs de 128 MiB es presupuesto propuesto, no consumo Triton medido en una
  generación completa.
- El request futuro necesitará autorización independiente ligada a una identidad
  final y output root nuevo.
- No se modifica retrospectivamente D114.3 ni se ocultan sus tres ERROR.

## 10. Integridad

- 0 GPU, CUDA initialization, cargas o inferencias;
- 0 red y descargas;
- D111-D114.3 y anotaciones humanas intactas;
- D112, DialogueVPR, FreeText-v1 y CT2L no modificados;
- H38-H61 cerrado y DQ-Pilot no ejecutado;
- D098 sigue como único proceso GPU;
- contenedores Atlas healthy;
- sesión activa conserva su SHA;
- sin commit, push, PR, merge o despliegue.

## 11. Decisión

```text
GO_FOR_NEW_GPU_AUTHORIZATION
```

La causa raíz y el gate de escritura están resueltos a nivel CPU/container. Esta
decisión no autoriza la campaña, no garantiza todavía compilación Triton CUDA y no
inicia D115. Se debe detener el trabajo y esperar una autorización GPU expresa.
