# DQ-DEV.3: ejecución controlada CT2L de H26

## 1. Decisión

```text
PARTIAL_EXECUTION_WITH_CHECKPOINTS
```

La auditoría y el gate de recursos pasaron. Se autorizó A0/R0, se materializó su
worker request y el worker terminó con código 1 antes de publicar ranking. No se
observó un segundo proceso GPU ni una recuperación completada.

Por la política de cero retries, no se repitió A0/R0 y no se iniciaron A2/R1 ni
A2/R2. No existen rankings DQ-DEV.3 que puedan compararse con A3.

## 2. Auditoría previa

Manifest DQ-DEV.2:

```text
/tmp/opencode/dq-dev2-transition-requests-v1/manifest.json
SHA-256 0debd2a043f67c5ac25a0b60a2e80f2a008b29d436adc032a483b59181e715d3
```

Planes/requests:

| Transición | Plan SHA-256 | Request SHA-256 | Input SHA-256 |
|---|---|---|---|
| A0/R0 | `98de3a2e...90445` | `85e73ef9...13295` | `92501094...be4b` |
| A2/R1 | `1a314686...82692` | `370bbfbb...a5ab` | `30103123...fa4` |
| A2/R2 | `fc1ec2b...70af7` | `576bafd2...68a0f` | `88fe76ce...3d4e` |

Identidades verificadas:

- universo `madrid-50m`, 253 candidatos;
- universe hash `e5992f74...05f06`;
- embedding dataset `f4-madrid-embeddings-sha256-199dae0e...f84c1`;
- CT2L checkpoint `d0c2f684...a47d`;
- CLIP `3035c92b...1f02`;
- runtime config `38b845fb...e935`;
- región `57235c8b...2a99`;
- CVG `utils.py` `18dad469...a597`;
- worker congelado `d331fc3a...03ce`;
- adapter congelado `db59b0b8...8660`.

No existían outputs reales reutilizables con esos call IDs. El único near-match
era un smoke fake marcado `real_model_inference=false`, no elegible.

## 3. Integridad H26

Estado histórico:

```text
SHA-256 4ada2986657d4646ed3f99c41ce953513c4a3c299ef1aaa9ffb62031d1ea59fb
```

Se verificaron sin cambios:

- ES0 `92501094...be4b`;
- ES1 `30103123...fa4`;
- ES2 `88fe76ce...3d4e`;
- ES3 `bcb00840...b69d`;
- tres respuestas humanas literales;
- EN0–EN2;
- A3/E0 `00b79c9e...f7fe`;
- A3/E1 `cd5b20b0...6afb`;
- A3/E2 `beb80fe9...5a08`;
- stop `max_questions_reached`.

No existe ni se generó R3/E3.

## 4. Gate de recursos

El primer preflight `/tmp/opencode/dq-dev3-h26-execution-v1/preflight.json`
bloqueó sin carga porque el módulo integrado no reconocía el nombre
`stable-swap-v2`. Se conservó como preflight fallido; no fue una inferencia ni un
retry.

El preflight D097 explícito pasó:

```text
/tmp/opencode/dq-dev3-h26-execution-v2/preflight.json
SHA-256 bd079408f23109af9cf13f3eeb6b1f7ee28f24d9396d6d3f31fe86991010756c
```

Resultados:

- D098 único proceso GPU permitido, PID 2577213, 17.817 MiB;
- Ollama vacío;
- RAM disponible 66,15–66,19 GB;
- span RAM < 1 GiB;
- PSI some/full avg10 = 0;
- delta swap-in/out = 0;
- delta direct scan/steal = 0;
- delta OOM = 0;
- major faults = 0 en la ventana;
- swap casi llena, riesgo residual registrado.

## 5. Autorizaciones

Manifest:

```text
/tmp/opencode/dq-dev3-h26-execution-v2/authorizations.json
```

| Transición | Call ID | Autorización SHA-256 | Estado final |
|---|---|---|---|
| A0/R0 | `...155c64a0...2004` | `58ceb0d4...a1a2` | consumida, fallo pre-ranking |
| A2/R1 | `...04290b8d...42d4` | `d433c956...5244` | no consumida |
| A2/R2 | `...d4a09732...ff48` | `e07b0195...fe08` | no consumida |

No se autorizaron Qwen, H27–H37, R3/E3, GT, referencias, red o descargas.

## 6. Comando ejecutado

```bash
/usr/bin/time -v python scripts/run_dq_dev2_ct2l_adapter.py --plan /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A0-R0/plan.json --authorization /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A0-R0/authorization-ct2l.approved.json --worker scripts/run_dq_dev2_exhaustive_ct2l_worker.py --project-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --runtime-config config/madrid_f46_retriever.json --region-config config/madrid.yaml --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --cvg-utils-sha256 18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597 --output-root /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A0-R0/run
```

No se ejecutó ningún otro comando de retrieval.

## 7. Resultado A0/R0

```text
worker returncode: 1
adapter status: failure, no retry
elapsed: 2,10 s
maximum RSS: 934.424 KiB
ranking created: false
CT2L retrievals completed: 0
```

Checkpoint preservado:

```text
/tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A0-R0/run/worker-request.json
SHA-256 c791b6fcfdc08d70ed35eaf2e5274c778e70171b89f5ff5d020aaa24f103f916
```

No existen `ranking.json`, `<call_id>.json` ni checkpoint de ranking.

El adapter DQ-DEV.2 capturó stderr del worker pero lo descartó antes de elevar un
error genérico. La causa raíz no es recuperable sin repetir la ejecución, acción
prohibida por `automatic_retries=0`. No se atribuye el fallo a CT2L, GPU o input
sin evidencia.

## 8. Monitorización durante el intento

- 139 muestras cada 2 s;
- estado GPU observado únicamente `2577213, 17817`;
- ningún segundo PID GPU observado;
- RAM disponible mínima 65.708.953.600 B;
- swap libre mínima 151.552 B;
- D098 no reiniciado ni modificado.

Aunque el monitor continuó hasta su límite tras el fallo rápido, no observó una
carga CT2L tardía.

## 9. Persistencia y endurecimiento

Checkpoint terminal:

```text
/tmp/opencode/dq-dev3-h26-execution-v2/partial-execution.json
SHA-256 9d6f91b51b673a6ae7a6bca1fbc853c396be3f0ba6ccd67cf2910df7779cf67b
```

El adapter se endureció después del cierre para que ejecuciones futuras publiquen
`supervisor.json` con stdout/stderr/returncode. Ese cambio modifica su hash, por
lo que no puede usarse con los planes o autorizaciones actuales. No se aplicó
retroactivamente y no se relanzó A0.

## 10. Comparación A0/A2/A3

No procede calcular Jaccard@10, cambios de ranking, entradas/salidas Top-10 o
consistencia de candidatos porque no se produjo ningún ranking DQ-DEV.3. Los
rankings A3 históricos permanecen intactos, pero no existe brazo A0/A2 real con
el que compararlos. No se usó GT.

## 11. Estado final D098

- contenedores API/frontend/resource-monitor healthy;
- ready `resident-sequential-lazy-v1`;
- PID GPU 2577213 único, 17.817 MiB;
- sesión `waiting_user`, pregunta 3;
- session SHA `7e0d6878...012da`;
- main/compose/perfil D098 conservan hashes previos.

## 12. Dependencias restantes

Antes de otra ejecución H26:

1. congelar el adapter endurecido y su hash;
2. realizar un preflight CPU que reproduzca el fallo con un worker doble y
   compruebe `supervisor.json`;
3. preparar un nuevo plan/request A0/R0 y output root;
4. solicitar una nueva autorización A0/R0;
5. no reutilizar `58ceb0d4...a1a2`;
6. dejar A2/R1 y A2/R2 sin iniciar hasta completar A0;
7. no iniciar H27.

La siguiente tarea no se inicia automáticamente.
