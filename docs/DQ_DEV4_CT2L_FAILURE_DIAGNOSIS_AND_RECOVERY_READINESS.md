# DQ-DEV.4: diagnóstico CT2L y readiness de recuperación A0

## 1. Decisión

```text
READY_FOR_NEW_A0_AUTHORIZATION
```

No se ejecutó CT2L, Qwen, GPU o una recuperación real. Se diagnosticó la
frontera de ejecución DQ-DEV.3, se implementó un supervisor observable, se probó
con subprocess dobles CPU y se creó un nuevo A0/R0 pending.

## 2. Evidencia forense preservada

Artefactos DQ-DEV.3 inmutables:

- preflight fallido nominal: `/tmp/opencode/dq-dev3-h26-execution-v1/preflight.json`,
  SHA `d7e33057...87f48`;
- preflight D097 PASS: `/tmp/opencode/dq-dev3-h26-execution-v2/preflight.json`,
  SHA `bd079408...10756c`;
- autorizaciones: `/tmp/opencode/dq-dev3-h26-execution-v2/authorizations.json`,
  SHA `39f443a4...b8c30`;
- checkpoint terminal: `/tmp/opencode/dq-dev3-h26-execution-v2/partial-execution.json`,
  SHA `9d6f91b5...9cf67b`;
- worker request A0: SHA `c791b6fc...03f916`;
- autorización A0 consumida: SHA `58ceb0d4...87a1a2`.

No se modificó ninguno para realizar el diagnóstico.

## 3. Diagnóstico

### 3.1 Hechos demostrados

1. El adapter DQ-DEV.3 creó un request válido y lanzó un único subprocess.
2. El worker devolvió código 1 en 2,10 s y no publicó `ranking.json`.
3. No hubo retry, A2, Qwen, GT, H38–H61 o segundo PID GPU observado.
4. El worker actual tiene exactamente el hash autorizado
   `d331fc3a...03ce`.
5. El adapter ejecutado se reconstruye byte-exacto con hash
   `db59b0b8...08660`.
6. Esa versión capturaba stdout/stderr, pero los descartaba antes de elevar el
   error; por ello no existe traceback histórico.
7. El comando heredaba `sys.executable` del adapter. En el mismo worktree y
   shell, ese ejecutable es `/home/dataai/Projects/.venv/bin/python`.
8. Una comprobación estática con `importlib.util.find_spec()`, sin importar los
   módulos, devuelve `null` para `torch`, `clip` y `numpy` en ese entorno.
9. El contenedor fijado `crosstext2loc-gb10:f511`, image ID
   `sha256:0775ff...aff72`, sí contiene Python 3.12.3, Torch
   `2.11.0a0+eb65b36914.nv26.02`, NumPy 2.1.0 y CLIP; CUDA no se inicializó en
   esa comprobación.

### 3.2 Causa raíz demostrada

La causa raíz operacional reproducible es una frontera de runtime incorrecta:
el adapter DQ-DEV.3 invocaba el worker con el Python host heredado, no con el
entorno CT2L fijado. Ese entorno host no ofrece las dependencias necesarias para
la ruta real de carga CT2L.

También queda demostrada una segunda causa, de observabilidad: el adapter
congelado descartó stdout/stderr y convirtió cualquier fallo en un
`RuntimeError` genérico.

### 3.3 Límite de la conclusión

No puede demostrarse la clase/mensaje exactos de la excepción histórica porque
stderr, `sys.executable`, cwd y entorno no se persistieron. No se afirma que el
traceback perdido fuese literalmente `ModuleNotFoundError`. La demostración es
que el comando/runtime congelado no era una frontera ejecutable válida para
CT2L y que el error concreto se volvió irrecuperable.

### 3.4 Hipótesis abiertas

- etapa exacta alcanzada antes del return code 1;
- módulo concreto cuya resolución falló primero;
- si el proceso llegó a verificar CLIP/checkpoint;
- cwd y `sys.path` completos del instante histórico;
- contenido exacto de stdout/stderr.

Estas hipótesis no justifican repetir DQ-DEV.3.

### 3.5 Causas descartadas por comprobación

- request, texto ES0 o call ID divergentes;
- worker distinto del autorizado;
- contrato worker/runtime incompatible;
- `k=253` inválido;
- checkpoint/CLIP/CVG/galería ausentes actualmente;
- hashes actuales de checkpoint, CLIP o `utils.py` incorrectos;
- permisos de lectura de esos recursos;
- output histórico previo reutilizable;
- fallo por GT o referencias;
- OOM, swap/reclaim activo o conflicto GPU demostrado.

## 4. Defectos adicionales evitados

El dry-run detectó antes de GPU que montar CLIP como `/models/clip.pt` habría
violado el basename exigido por `_require_file()`. El comando final monta:

```text
/models/ViT-L-14-336px.pt
```

También se eliminó la dependencia de paths relativos y del Python host.

## 5. Supervisor v2

Implementación:

```text
research/ct2l_supervisor_v2.py
SHA-256 453ea67ff4244f3f68b89422cf852117be5d06781cf5a9d9e48c7e8b4b0663c6
```

Adapter congelado:

```text
scripts/run_dq_dev4_ct2l_adapter.py
SHA-256 8a25f0d9797b6cb01921b3f42cf557fd5a9da089d18654a49c3fa17df0f75bdb
```

Antes del subprocess publica `attempt.json`, que consume la autorización. Tras
cualquier resultado observable publica atómicamente `supervisor.json` con:

- attempt/call/request/authorization IDs y hashes;
- comando y cwd;
- secretos de flags sensibles redactados;
- inicio, fin y duración;
- return code y timeout;
- stdout/stderr con hash, longitud, truncamiento y texto acotado;
- existencia/hash de request y ranking;
- clasificación de fallo;
- validación de 253 candidatos y universo ordenado exacto;
- `automatic_retries=0`.

Un `attempt.json` sin supervisor bloquea reejecución. Un supervisor terminal se
devuelve idempotentemente sin relanzar. Un intento distinto en el mismo root
falla cerrado.

## 6. Runtime futuro

Backend congelado:

```text
docker-f511-observable-v1
image crosstext2loc-gb10:f511
image ID sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72
```

Propiedades:

- `--network none`;
- root read-only;
- tmpfs temporal;
- código y recursos read-only;
- solo output writable;
- Python/dependencias del contenedor fijado;
- CLIP con basename contractual;
- gate `stable-swap-v2` obligatorio;
- autorización aprobada debe enlazar SHA del preflight;
- cero retries.

## 7. Tests CPU

Worker double:

`tests/fixtures/ct2l_worker_double.py`

Escenarios probados:

- éxito con 253 candidatos;
- fallo pre-model;
- fallo durante init declarado;
- return code 1 con stderr;
- return code 7 sin stderr;
- output ausente;
- JSON incompleto;
- ranking de 252;
- universo divergente;
- señal/interrupción;
- error al crear proceso;
- timeout con stdout/stderr parcial;
- secretos redactados;
- autorización consumida/no reutilizable;
- idempotencia de éxito;
- conflicto de intento.

Resultados:

```text
14 tests supervisor/recovery: PASS
26 tests DQ-DEV seleccionados: PASS
py_compile: PASS
git diff --check: PASS
```

Ningún test importó Torch, inició CUDA o lanzó Docker con GPU.

## 8. Diagnóstico no inferencial

Dry-run:

```text
/tmp/opencode/dq-dev4-a0-dry-run-v1/dry-run.json
SHA-256 aba2cda3b0dac589049a93ffa8666ef7915c5cb48de44db07874f424c974ac2a
```

Confirma:

- subprocess no iniciado;
- autorización no consumida;
- modelos no cargados;
- Torch no importado;
- CUDA no inicializada;
- red desactivada;
- mounts/rutas/output materializados;
- output real `run/` ausente.

## 9. Nuevo A0/R0

Raíz:

```text
/tmp/opencode/dq-dev4-a0-recovery-v1/
```

Identidades:

```text
plan SHA-256    b35ae93a29025a6d9902d3291be0c79542d441b3202fedf9357494412c5280a7
request SHA-256 bee2ca5ed4b81d30e3c3f60433303529f68c09bca4e14e0c86d45fd8aa2c77b5
call ID         dialogue-call-sha256-ab6765ed4459cf7b68c19181f4d05ac7ab6621ee3db28a82af8132ece85fa6bc
manifest SHA    1f5b3c11110442ba46329df4eacaf6f8a75af730dee7f2f750529823086135ac
```

Estado:

```text
PENDING_OPERATOR_AUTHORIZATION
approved = false
```

Conserva ES0 exacto `92501094...be4b`, 253 candidatos, el checkpoint/modelo y
configuración congelados. Añade:

- candidate IDs file SHA `fe6a35b9...401c`;
- universo ordenado SHA `c7048b38...b356`;
- adapter/supervisor/image ID;
- output root nuevo;
- preflight DQ-DEV.4 obligatorio;
- prohibición explícita de autorización A0 consumida `58ceb0d4...a1a2`.

Las autorizaciones anteriores A2 no se reutilizan (`a2_authorizations_reused=false`).

## 10. Integridad

- H26 histórico SHA `4ada2986...59fb` intacto;
- preguntas/respuestas, ES0–ES3, EN0–EN2 y A3/E0–E2 intactos;
- R3/E3 ausentes;
- GT/referencias no abiertos;
- H38–H61 cerrado;
- H27 no iniciado;
- D098 único PID GPU 2577213, 17.817 MiB;
- sesión `waiting_user`, pregunta 3, SHA `7e0d6878...012da`;
- contenedores healthy;
- sin terminaciones, liberaciones de memoria o despliegues.

## 11. Comando propuesto

Este comando **no se ejecutó**. Requiere antes:

1. un nuevo preflight DQ-DEV.4 `stable-swap-v2` PASS;
2. una autorización aprobada derivada del request pending, con
   `dq_dev4_preflight_sha256` exacto.

```bash
python scripts/run_dq_dev4_ct2l_adapter.py --plan /tmp/opencode/dq-dev4-a0-recovery-v1/plan.json --authorization /tmp/opencode/dq-dev4-a0-recovery-v1/authorization-ct2l.approved.json --resource-preflight /tmp/opencode/dq-dev4-a0-recovery-v1/resource-preflight.json --resource-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --output-root /tmp/opencode/dq-dev4-a0-recovery-v1/run
```

La siguiente ejecución no queda autorizada por DQ-DEV.4 y no se inicia
automáticamente.
