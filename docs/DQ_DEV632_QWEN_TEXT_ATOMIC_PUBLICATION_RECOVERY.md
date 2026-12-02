# DQ-DEV.6.32: recuperación de publicación atómica Qwen3-8B

## 1. Decisión

```text
QWEN_TEXT_PUBLICATION_RECOVERY_READY_FOR_AUTHORIZATION
```

La incompatibilidad UID/GID y permisos del bind mount quedó diagnosticada y
corregida prospectivamente en una raíz nueva. Se verificó dentro de Docker F511 el
mismo `atomic_write` real sobre todos los destinos previstos.

No se ejecutaron modelos, GPU, CT2L, Qwen3-VL, respuestas humanas o E1.

## 2. Causa raíz

Estado histórico DQ-DEV.6.31:

```text
host uid:gid          1000:1000
container uid:gid     0:0
run root owner        1000:1000
qwen-text owner       1000:1000
directory mode        0775
request mode          0664
```

Desde F511 con el mismo bind mount:

```text
uid=0(root) gid=0(root)
stat /run-output: 0775 1000 1000
os.access(/run-output, W_OK): false
```

El contenedor no pudo crear:

```text
/run-output/.compiled-query.json.1.tmp
```

El mecanismo real `backend.atlas_api.dialogue_sessions.atomic_write`:

1. crea `.<nombre>.<pid>.tmp` con `open("xb")`;
2. escribe JSON canonical;
3. `flush()`;
4. `fsync()`;
5. `os.replace()` al nombre final.

El fallo ocurrió en el paso 1, antes de write/fsync/rename.

No era un fallo de modelo, prompt, checkpoint, parámetros, CUDA o generación.

## 3. Corrección mínima

La corrección prospectiva es:

```text
container --user 1000:1000
new output owner 1000:1000
directory mode 0750
world permissions none
```

No se usa `chmod 777`, ACL global, cambio recursivo o modificación del run
histórico.

`src/tfg_phase0/atomic_output_runtime.py`:

- crea una raíz nueva y destinos conocidos;
- fija `0750` solo en esa raíz;
- valida directorio real, no symlink;
- valida UID/GID exactos;
- rechaza cualquier bit de permiso para `others`;
- rechaza raíz preexistente;
- limpia solo temporales con prefijo propio y owner esperado.

SHA-256:

```text
622b7450e4493fc305ff64b62b9d498a4bc0bf2aa7ddf3b799693d3b10ba2de6
```

## 4. Nueva raíz

```text
/tmp/opencode/dq-dev632-v8-h28-e0-recovery-run-v1/
```

Destinos preparados `0750`, owner `1000:1000`:

```text
qwen-text/
ct2l/
visual/
visual/package/
visual/worker/
supervisor/
blind-review/
seam-evidence/
```

Los destinos de ejecución están vacíos. La evidencia CPU está separada bajo
`seam-evidence/`. No existe `attempt.json`.

## 5. Seam Docker F511

Se utilizó:

```text
image crosstext2loc-gb10:f511
network none
read-only root filesystem
cap-drop ALL
tmpfs /tmp rw,noexec,nosuid,nodev
user 1000:1000
same host bind mapping
```

El probe invocó directamente `dialogue_sessions.atomic_write` y verificó
publicación/readback/ausencia de temporales.

Destinos probados:

| Destino | Resultado |
|---|---|
| Qwen `compiled-query` | PASS |
| CT2L `ranking` | PASS |
| Visual raw | PASS |
| Visual worker telemetry anidada | PASS |
| Supervisor | PASS |
| Paquete ciego | PASS |

En los seis casos:

```text
uid 1000
gid 1000
directory mode 0750
create PASS
write PASS
fsync PASS
rename PASS
readback PASS
temporaries after []
```

Probe:

```text
scripts/probe_dq_dev632_atomic_output.py
672c6f2c094821162b1153b70625be54089176f58b062113094e6e70fd6de9d0
```

## 6. Auditoría preventiva

### Qwen textual

El mismo directorio que falló históricamente pasa con UID/GID alineados. El worker
y `atomic_write` no se modificaron.

### CrossText2Loc

El destino `ct2l/` pasa publicación atómica. El futuro comando también usa
`--user 1000:1000`.

### Qwen3-VL

Se verificaron tanto `visual/` como `visual/worker/`. Raw, telemetry, response,
sidecar, failure y commit podrán escribirse con owner coherente. Worker V10 y su
raw-first no se modificaron.

### Supervisor y revisión ciega

Ambos destinos pasan el mismo mecanismo atómico y permanecen separados de outputs
de modelos.

## 7. Tests CPU

Diez tests cubren:

- raíz `0750` owner/group only;
- rechazo de `0777`/permisos world;
- UID incompatible;
- GID incompatible;
- detección del directorio histórico no escribible para identidad del contenedor;
- publicación atómica correcta;
- propagación de error en rename;
- limpieza exclusiva de temporales propios;
- bloqueo por raíz preexistente antes de inferencia;
- preservación de permisos/hashes históricos;
- inserción reproducible de `--user 1000:1000`;
- bloqueo estático de execute en DQ-DEV.6.32.

Resultado:

```text
10 passed
```

La suite pertinente ampliada terminó con `337 passed` y una advertencia no
bloqueante de deprecación de `Starlette TestClient`. `py_compile` y
`git diff --check` pasaron.

## 8. Supervisor prospectivo

```text
scripts/run_dq_dev632_h28_e0_recovery.py
SHA-256 de90111efd0782b3363c501eeaa46bb05ba6fdd0f7500511abe458e42aec7223
```

Construye los tres comandos futuros a partir del supervisor DQ-DEV.6.31 y añade:

```text
--user 1000:1000
```

Antes de construir comandos valida owner, grupo y modo de todos los destinos.

En esta fase:

```text
--mode dry-run: permitido
--mode execute: bloqueado
```

Dry-run observado:

```text
DQ_DEV632_RECOVERY_DRY_RUN_PASS
subprocess_started false
models_loaded 0
physical_inferences 0
authorization_consumed false
```

## 9. Preservación histórica

Se compararon antes/después:

```text
DQ-DEV.6.31 attempt SHA
DQ-DEV.6.31 supervisor SHA
DQ-DEV.6.31 result SHA
DQ-DEV.6.31 manifest SHA
run root mode
qwen-text mode
```

Todos coinciden. No se hizo chmod/chown ni edición sobre DQ-DEV.6.31.

## 10. Nueva solicitud pending

```text
/tmp/opencode/dq-dev632-v8-h28-e0-recovery-v1/authorization.request.json
SHA-256 e418a659c1d89dbdbe439b2fe67f60b6e1e8d431494b87e95b16565fdb679db2
```

Estado:

```text
status PENDING_NEW_EXPLICIT_AUTHORIZATION
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
automatic_retries 0
fallback_permitted false
```

Registra expresamente:

```text
previous_qwen_text_calls_consumed 1
previous_qwen_text_loads_consumed 1
supersedes_consumed_authorization c12d5322...35fca
```

Presupuesto futuro 1+1+1 aparece únicamente como propuesta no autorizada.

## 11. Identidad final

```text
/tmp/opencode/dq-dev632-v8-h28-e0-recovery-v1/final-manifest.json
SHA-256 2a6b47c3ac8c93f08fb7e468a9a2fad5341a7b8050ed8e1f0a73ec145f91efd4
```

```text
QWEN_TEXT_PUBLICATION_RECOVERY_READY_FOR_AUTHORIZATION
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
attempt_created false
models_loaded 0
physical_inferences 0
```

## 12. Riesgos pendientes

- Ejecutar como UID 1000 debe conservar acceso de lectura a modelos y mounts.
- El preflight de recursos debe repetirse inmediatamente antes de una recuperación.
- La llamada Qwen anterior está consumida; repetirla requiere autorización nueva.
- Una recuperación real necesita supervisor/authorization ligados a esta identidad.
- La cobertura visual y cohorte continúan siendo development, no validación.
- H38-H61 permanece sellado.

## 13. Preservación

- cero inferencias y cargas;
- cero GPU;
- cero CT2L/Qwen3-VL;
- cero respuestas/E1;
- V8, prompts, checkpoints y parámetros intactos;
- run DQ-DEV.6.31 intacto;
- DQ-Pilot/reranker/OSM intactos;
- sin commit, push, PR o merge.

La fase se detiene a la espera de una autorización independiente para cualquier
repetición de Qwen3-8B.
