# DQ-DEV.6.34: auditoría Docker y recuperación H28/E0 sin repetir Qwen

## 1. Decisión

```text
VISUAL_V8_H28_E0_INFRASTRUCTURE_READY_FOR_AUTHORIZATION
```

La reformulación Qwen E0 se reutiliza por identidad; no se repitió Qwen. Se
eliminó el layout de mounts anidados que bloqueó CT2L y se validaron dentro de
F511 los comandos efectivos CT2L y Worker V10, sin GPU ni modelos cargados.

La solicitud permanece pending y con presupuesto cero.

## 2. Qwen E0 reutilizado

```text
/tmp/opencode/dq-dev632-v8-h28-e0-recovery-run-v1/qwen-text/compiled-query.json
SHA-256 be46bc4136ad9431672c36602f36b0f0307783b6fa0f8f10e07f268ba95b2992
```

Verificaciones:

| Propiedad | Resultado |
|---|---|
| Contrato `atlas-dialogue-freetext-en-v1` | PASS |
| Stage E0 | PASS |
| Texto SHA `b0919819...322e` | PASS |
| Modelo `Qwen/Qwen3-8B` | PASS |
| Revisión `b968826d...1218` | PASS |
| Manifest `d95b2ee5...1570` | PASS |
| `real_model_inference=true` | PASS |
| Prompt version/hash con request | PASS |
| Transcript hash con request | PASS |
| Texto/hash idénticos al request CT2L | PASS |
| Lineage DQ-DEV.6.33 | PASS |

El plan fija:

```text
repeat_permitted false
qwen_text_calls 0
qwen_text_loads 0
```

No se regeneró, reformuló o modificó la salida.

## 3. Causa raíz CT2L

DQ-DEV.6.33 montó:

```text
worktree integrado → /workspace/integrated:ro
resources/data     → /workspace/integrated/data:ro
resources/checkpoints → /workspace/integrated/checkpoints:ro
resources/external → /workspace/integrated/external:ro
```

`external` no existe en el worktree integrado. Docker intentó crear ese target
dentro del parent read-only y falló durante OCI init. CT2L nunca arrancó.

Cambiar solo el target no era suficiente: `load_runtime_config` resuelve todos los
paths relativos contra `project_root`, incluyendo checkpoint, CVG-Text, catálogo,
visual bundle y embedding bundle.

## 4. Nuevo layout de mounts

| Recurso | Target | Modo | Uso |
|---|---|---|---|
| Código propio | `/workspace/code` | read-only | scripts, config, imports propios |
| Proyecto de recursos | `/workspace/resources` | read-only | data, checkpoints, external |
| CLIP | `/opt/clip/ViT-L-14-336px.pt` | read-only | pesos CLIP fijados |
| Output | `/run-output` | read-write | publicación atómica |
| Cache Mapillary | `/authorized-images` | read-only | proxies visuales |
| Qwen3-VL | `/model` | read-only | snapshot VLM |
| XGrammar/tvm-ffi | `/opt/dq622-deps` | read-only | structured decoding |

No existen mounts de recursos bajo `/workspace/code`. Todos los targets son
absolutos y los roots principales preexisten como mountpoints independientes.

Los contenedores futuros usan:

```text
--user 1000:1000
--network none
--read-only
--cap-drop ALL
```

## 5. Generador único de comandos

```text
scripts/dq_dev634_docker_runtime.py
SHA-256 6a3c2b4900972a13d5caf270aab455c50a4c3b5f164a8876066a94f0c995f700
```

Las funciones `ct2l_command(mode=...)` y `visual_command(mode=...)` generan seams
y ejecución futura. Las diferencias son únicamente:

- validate no añade `--gpus all`;
- CT2L recibe `--mode validate|execute`;
- V10 validate añade `--validate-only`.

Mounts, UID/GID, seguridad, workdir, entrypoint, recursos y argumentos son
compartidos. El comando visual contiene un solo `PYTHONPATH` efectivo:

```text
/workspace/code:/opt/dq622-deps
```

## 6. Worker CT2L explícito

```text
scripts/run_dq_dev634_ct2l_e0_worker.py
SHA-256 dc7dcef365eccaf2c6f0d486743a765f339646152cd2986f59b75c2bad0cc694
```

En validate-only, antes de importar/cargar el modelo:

- valida request H28/E0 y texto SHA;
- ejecuta `load_runtime_config` con `/workspace/resources`;
- localiza checkpoint y verifica SHA;
- localiza CLIP y verifica SHA;
- localiza CVG-Text;
- localiza catálogo 50 m;
- localiza visual y embedding bundles;
- confirma una galería `madrid-50m`;
- prueba publicación atómica/readback/cleanup;
- retorna antes de `CrossText2LocRetriever.load()`.

## 7. CT2L Docker seam real

Resultado dentro de F511:

```text
DQ_DEV634_CT2L_DOCKER_PREFLIGHT_PASS
imports_passed true
checkpoint d0c2f684...a47d
CLIP 3035c92b...f02
CVG root /workspace/resources/external/CVG-Text
catalog /workspace/resources/data/processed/catalog/manifest-50m.json
visual bundle localizado
embedding bundle localizado
output write/read/rename/cleanup true
models_loaded false
cuda_initialized false
retrievals 0
```

El proceso arrancó y terminó limpiamente con el comando de producción experimental
en modo validate.

## 8. Qwen3-VL Docker seam real

Entrypoint de infraestructura:

```text
scripts/run_dq_dev634_visual_container.py
SHA-256 a7a7029bc3eb7c59ae6e68a31426ec7f85053b2df3143ccaabe7d97b1db717be
```

Worker V10 permaneció intacto:

```text
3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546
```

El seam F511 verificó:

- UID/GID y mounts;
- imports de policy/support/contrato;
- profile y hashes;
- prompt V8 y schema V6;
- modelo/revisión/snapshot declarados;
- XGrammar/tvm-ffi;
- cache dq66 y paths;
- imágenes Mapillary y SHA;
- destinos de raw/telemetry/sidecar;
- publicación preparada;
- retorno anterior a Torch/model load.

Resultado:

```text
VALIDATION_PASS
worker explicit_v10
grounding_policy v8
raw_output_persistence first_post_generation_action
gpu_used false
models_loaded false
```

## 9. Cadena contractual end-to-end

Se validó sin inferencias:

```text
Qwen E0 real congelado
→ request CT2L byte-exacto
→ CT2L Docker validate
→ ranking fixture 253 explícitamente no real
→ VisualContextBuilderV8
→ paquete V10 hash-bound
→ Worker V10 validate-only
→ decisión fixture ABSTAIN/VALIDATE_ONLY_NO_MODEL_DECISION
```

El ranking fixture se identifica como:

```text
fixture_not_real_h28_e0 true
```

La decisión fixture declara:

```text
not_h28_model_output true
questions_generated 0
```

Validación final:

```text
/tmp/opencode/dq-dev634-runtime-chain-validation-v2.json
SHA-256 1fc0db97c6a82c0dc0f3f2f85a862de6b4eda00247036d53914a9973172b344c
status PASS
models_loaded 0
physical_inferences 0
ct2l_retrievals 0
questions_generated 0
authorization_consumed false
```

## 10. Gates fail-closed

La preparación bloquea ante:

- Qwen E0 o text SHA divergente;
- request CT2L incompatible;
- target/mount layout divergente;
- checkpoint o CLIP incorrectos;
- CVG/catálogo/bundles ausentes;
- import ausente;
- output no escribible;
- publicación atómica fallida;
- UID/GID divergente;
- profile/request/schema/imagen V10 divergentes;
- autorización no pending en DQ-DEV.6.34;
- output prospectivo preexistente;
- intento previo;
- F511 o recursos incompatibles;
- presupuesto no autorizado.

## 11. Tests

Once tests específicos cubren:

- regresión de mount anidado;
- ausencia del target antiguo;
- target separado existente;
- layout validate/execute compartido;
- UID/GID 1000:1000;
- output como único mount RW;
- checkpoint/recurso ausente;
- imports anteriores a model load;
- publicación atómica;
- Qwen E0 y request CT2L;
- validate-only sin GPU/inferencia;
- Worker V10 histórico intacto;
- supervisor bloqueado en execute y output preexistente.

```text
11 passed
```

## 12. Recuperación prospectiva

Plan:

```text
/tmp/opencode/dq-dev634-runtime-audit-v1/plan.json
SHA-256 372533a0c6f6d713657c71f855143d709014c54ccb5e35ca0267672f93eabfd8
```

Supervisor prospectivo:

```text
scripts/run_dq_dev634_h28_e0_recovery.py
SHA-256 7982ea08df6f3e7df982a689f4d4306b4cab336d42f23fe839aedb2d7a50583a
```

En esta fase admite solo dry-run. El execute está bloqueado.

Nueva raíz futura, ausente:

```text
/tmp/opencode/dq-dev634-v8-h28-e0-runtime-recovery-run-v1
```

## 13. Solicitud de autorización

```text
/tmp/opencode/dq-dev634-runtime-audit-v1/authorization.request.json
SHA-256 e37406a07d1fa4bfab9d715af134a785b203fc6b37fa722770aa32675e4e859b
```

```text
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
qwen_text_calls 0
qwen_text_loads 0
```

Presupuesto futuro propuesto, no autorizado:

```text
CT2L 1 call/load
Qwen3-VL 1 call/load
512 tokens visuales
0 retries
0 fallback
```

No reutiliza presupuestos DQ-DEV.6.31/6.33. Qwen se reutiliza como artefacto, no
como llamada.

## 14. Identidad final

```text
/tmp/opencode/dq-dev634-runtime-audit-final-manifest-v1.json
SHA-256 196f7f3ddd0804f010aed2a7d85ab2a2ae147347bb05ce7b3f3a641a2e4fd36f
```

```text
VISUAL_V8_H28_E0_INFRASTRUCTURE_READY_FOR_AUTHORIZATION
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
attempt_created false
models_loaded 0
physical_inferences 0
```

## 15. Riesgos residuales

- Un seam no demuestra que CT2L/Qwen3-VL completarán inferencia.
- La GB10 usa memoria unificada; repetir preflight justo antes de ejecutar.
- H28 es development y no validación independiente.
- La cobertura visual sigue limitada a 12/253 candidatos del catálogo runtime.
- Una salida CT2L real puede seleccionar un panel diferente del fixture.
- Un ASK futuro requiere revisión perceptual independiente.

## 16. Preservación

- cero nuevas inferencias y cargas;
- Qwen E0 reutilizado byte-exacto;
- cero CT2L retrievals y preguntas;
- V8/Worker V10 sin cambios;
- cero GT y H38-H61 sellado;
- runtime global desactivado;
- DQ-Pilot/reranker/OSM intactos;
- sin commit, push, PR o merge.

La fase se detiene y requiere autorización explícita antes de ejecutar CT2L o
Qwen3-VL.
