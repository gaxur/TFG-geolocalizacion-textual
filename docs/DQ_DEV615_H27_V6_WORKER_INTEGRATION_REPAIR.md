# DQ-DEV.6.15: reparación del worker V6 H27

## 1. Decisión

```text
H27_V6_WORKER_READY_FOR_NEW_AUTHORIZATION
```

Se corrigió la integración post-generación mediante un worker V8 explícito y se
validó el recorrido completo con un seam CPU. No se ejecutaron GPU, modelos,
inferencias físicas, CT2L, Qwen textual, E1 o DQ-Pilot.

La policy, prompt, schema, ranking y evidencias V6 permanecen byte-exactos. La
autorización DQ-DEV.6.14 está consumida y no se reutiliza. La nueva solicitud queda
pending.

## 2. Causa raíz

La cadena histórica era:

```text
worker V3 explícito
  → V4 lee V3 como texto y sustituye nombres
  → V5 lee V4 como texto
  → V6 lee V5 como texto
  → V7 lee V6 como texto
```

La llamada real a `process_raw_output_*` permanecía en V3:

```text
schema=schema, context=context, aliases=aliases
```

V7 intentó sustituir esa cadena leyendo solo el wrapper V6. V6 no contenía la
llamada real, sino otra transformación textual. Por tanto, el reemplazo no tuvo
efecto. Tras generar 189 tokens, la llamada expandida invocó:

```text
process_raw_output_v7(..., context=context, ...)
```

pero el soporte V7 exigía:

```text
process_raw_output_v7(..., history=..., ...)
```

Python rechazó el keyword antes de entrar en la función. Por eso tampoco se
ejecutó `preserve_raw_output`.

## 3. Recorrido V8 explícito

```mermaid
flowchart LR
    G[Generación Qwen3-VL] --> D[Decode raw]
    D --> F[finalize_generated_v8]
    F --> R[Persistir raw atómico]
    R --> J[JSON + Schema V6]
    J --> V[Grounding y seguridad]
    V --> M[Materialización lossless]
    M --> A[Audit sidecar]
    A --> P[Response]
    P --> T[Telemetry terminal]
    T --> C[Commit]
```

Worker V8 llama directamente a `finalize_generated_v8()` con argumentos
explícitos:

```text
context=context
history=context.get("history", [])
```

El finalizador verifica que el history recibido coincide con el contexto. No hay
`read_text()` de otros workers, `source.replace()` ni `exec(compile(...))` en el
worker V8.

## 4. Persistencia temprana

La primera operación del finalizador, tras comprobar history/context, es publicar:

```text
raw-output.json
```

El documento conserva:

- raw literal y SHA-256;
- tokens y límite;
- motivo de terminación;
- identidad profile/autorización/request;
- etapa `generated_before_any_validation`;
- cero retries y reparación;
- estado de persistencia atómica.

Se usa el escritor durable existente:

1. archivo temporal en el output autorizado;
2. modo privado inicial;
3. write + flush + `fsync`;
4. `os.replace` atómico;
5. `fsync` del directorio;
6. verificación SHA.

Si falla esta persistencia, no se parsea ni valida el raw y se intenta publicar un
failure mínimo con `failure_stage=raw_persistence`. Si falla cualquier etapa
posterior, el raw committed permanece y el failure declara
`raw_output_preserved=true`.

## 5. Componentes V8

| Componente | SHA-256 |
|---|---|
| Soporte/finalizador V8 | `8635b9cb13a88f95c67e5bd3996ff0043f1bf4eb9c5de27a79415a468e00dffc` |
| Worker explícito V8 | `3691442401cd2b51db6161d16f3f97d1cdf602e01247907059ef95630ac8c028` |
| Seam post-generación | `935dbc476ea99b062ebac3665e0255b2711ce19dfe979fbe2188ae3be745a7e8` |

El contrato V6 conserva SHA
`c8bf0e49912819dff3e54feb04e836054378c95f7443400677c862e53395caec`.

## 6. Seam CPU completo

El seam ejecuta exactamente `finalize_generated_v8()` con una generación simulada
y los artefactos H27 congelados. Recorre:

- raw generado;
- persistencia durable;
- JSON Schema V6;
- grounding;
- seguridad semántica y temporal;
- materialización;
- sidecar;
- response;
- telemetry terminal;
- commit.

Ejecución válida:

```text
/tmp/opencode/dq-dev615-post-generation-seam-v1/
status COMPLETED
decision_status ask
```

Artefactos:

```text
raw-output.json 185cfc863a1a66f13d739ab61de95049730eb3e5b402f49f76cc061e5c7b8bf8
audit-sidecar   220c90b0f65d7e0ecb59d81443b653a661af1ff72024dc07331c7d15fb1296c9
response        e8523914b4589053f8ee45512e37f6612019fb4ebe207a1f7185c0c588b5a8ba
telemetry       5754c8a92cd8c474c374bea087c15e28db88a8d6a63745af4b3d0e59f1e4d9bb
commit          4cb895b828aa7572499ddfd46596ad1fbd419b3acad29c9db37637856fae0dff
```

## 7. Regresiones CPU

Se cubrieron:

- ASK, STOP y ABSTAIN válidos;
- JSON inválido;
- grounding inválido y duplicados;
- pregunta espacial proxy insegura;
- pregunta basada solo en autobús;
- raw persistido antes de fallos posteriores;
- fallo durante persistencia;
- firma explícita del finalizador;
- propagación de history y contexto;
- materialización lossless;
- cero reparación, fallback y retries;
- hashes de raw/sidecar/response/telemetry/commit;
- causa exacta del TypeError DQ-DEV.6.14;
- seam CLI usando el finalizador real.

## 8. Readiness H27 V8

Raíz:

```text
/tmp/opencode/dq-dev615-h27-v8-readiness-v1/
```

Se copiaron byte-exactos desde V6 v4:

- request/prompt;
- schema;
- contexto y aliases;
- cohort H27;
- cache manifest;
- rúbrica y métricas.

Solo cambian profile, protocolo, manifest y solicitud para ligar V8.

```text
manifest SHA 24caa1d9bc813b2dc48c5567925c5cb00fba08f220a95b8b71123fff0f6dd98b
profile SHA  772044f15a57fb78ec5f84ea76c3a9161b832f2f073067076302f74146e56420
protocol SHA 240abb3dfefa964448ba2cabcbba551bbb6af01ae01ddd046c2de85219e87593
request SHA  f3956c09e5435d24d1477ab562b14dd0aa06e5347b69b62f6631e2785253b6d4
schema SHA   4f1df569ac9f0db80c12acee29a2f39ecb38365e62df1f5ba9da99610309e233
cohort SHA   5af39fbd7d0afa5710859c053842313a93f3cdd02c5dbcba8fcc4960e7d82d45
```

## 9. Docker validate-only

```text
/tmp/opencode/dq-dev615-h27-v8-validate-v1/supervisor.json
SHA-256 5ea67973dc47e04a1a572355945d7ece1fab4df46b5084d9643adfe77290f5d3
```

Resultado:

```text
VALIDATION_PASS
worker explicit_v8
post_generation_finalizer finalize_generated_v8
raw persistence first_post_generation_action
model loads 0
physical inferences 0
CUDA initialized false
```

F511, XGrammar, Triton, mounts, imágenes, profile/request y hashes pasaron. El
launcher DQ-DEV.6.15 rechaza modo execute.

## 10. Solicitud nueva

```text
/tmp/opencode/dq-dev615-h27-v8-readiness-v1/authorization.request.json
SHA-256 0df97532a17564d1c51a44dee4e6435745811f1b8d6458d859be659e41ad8728
```

Estado:

```text
PENDING_NEW_EXPLICIT_AUTHORIZATION
approved=false
gpu_authorized=false
```

La autorización DQ-DEV.6.14
`e19efef2ae3161a1e5cc1638b718a5089103ef1d1daffd8ffdd851d7258209ff`
consta consumida y no es reutilizable.

Una futura aprobación debe ligar V8, finalizador, seam, profile, protocolo,
cohorte, request, modelo, output nuevo, una carga/llamada, 512 tokens, cero retries
y cero fallback.

## 11. Preservación

- policy/prompt/schema V6 intactos;
- H26 congelado;
- ranking/evidencias H27 intactos;
- D098 intacto y Atlas detenido;
- H28-H37 sin iniciar;
- H38-H61 sellado;
- cero GPU/model loads/inferences en esta fase;
- no CT2L, Qwen textual, DQ-Pilot, E1 o respuestas humanas.

## 12. Estado final

```text
H27_V6_WORKER_READY_FOR_NEW_AUTHORIZATION
```

La reparación está lista para revisión/autorización nueva. No se ejecuta GPU ni
se repite H27 automáticamente.

## 13. Verificación final

```text
46 tests CPU PASS
py_compile PASS
git diff --check PASS
GPU/model loads/inferences 0
```

Atlas permanece detenido y no existen procesos compute GPU.
