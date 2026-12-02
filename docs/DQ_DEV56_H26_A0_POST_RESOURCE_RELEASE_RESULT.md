# DQ-DEV.5.6: resultado H26 A0/R0 tras liberar recursos

## 1. Decisión

```text
H26_A0_R0_COMPLETED
```

Se ejecutó una única recuperación real CT2L H26 A0/R0. El contenedor terminó
con exit 0 y publicó un ranking exhaustivo válido de 253 candidatos. No se
ejecutó Qwen, retry, A2, H27, GT o H38–H61.

El supervisor host sufrió una excepción **posterior** a la publicación porque el
ranking fue creado `root:root` con modo `0600`. Se recuperó el checkpoint sin
repetir CT2L: se cambió solo el modo a `0644`, el SHA permaneció idéntico, se
validó el ranking con Supervisor V3 y se publicó un supervisor terminal atómico
respaldado por el evento Docker `die exitCode=0`.

## 2. Identidades

| Artefacto | SHA-256 |
|---|---|
| Adapter V5.3 | `f50d39d481cb78466305cbe654f527ae9b4af08cd8d846d811b5f40378b8afff` |
| Supervisor V3 | `2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c` |
| Worker | `d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce` |
| Plan | `4b04f05213cf6b83a261511cc01e11e5a1b207af1959d90e5f76af4954bb58c6` |
| Request pending | `197d17cd1498e17b6a6f0e98a25a7dd717c98b75992d2c65117a16c56af96a3d` |
| Manifest | `57956d0a6d729eece6b2748c1b11efcddf71ad83cfdcd3c1440bc10a13f4f5c7` |

Call ID:

```text
dialogue-call-sha256-41d157a38256f17c08925fbc6042479d364fcdbb69c5e861b7eb6b8b6e2842b7
```

ES0, universo 253, checkpoint, CLIP, CVG commit, `utils.py`, región,
configuración e imagen coincidieron antes de autorizar.

## 3. Estado Atlas/D098

Los tres contenedores Atlas permanecieron detenidos durante toda la ejecución:

| Contenedor | Estado | Exit | OOM |
|---|---|---:|---|
| frontend | exited | 0 | false |
| API/D098 | exited | 143 | false |
| resource monitor | exited | 0 | false |

D098 no estaba activo y no existía ningún proceso compute antes de CT2L.

El volumen `atlas-app-state` conservó, antes y después:

| Artefacto | SHA-256 |
|---|---|
| sesión D098 | `45b0d7eb71db7f6fdd1e714e8dea71825020ea773926f61ac316710fb2e645c1` |
| ranking E0 | `3fd812c5350a9423a16d80389e55ccde47551256bf31dcb97b4b26486e5d4fe3` |
| ranking E1 | `4866b28815146f5903333d4f85a7ac26b898465906cafa700e74e9566d48a491` |
| ranking E2 | `e801caf84e3474bc253e6e7058b6117ff46bb102f0a47f35c7f30f41961f0384` |
| SQLite | `79d11fdc849395afb1c0cd839169a5082b91ee794887f71a2a655c0ec095eccf` |

Los contenedores no se reiniciaron, eliminaron o modificaron.

## 4. Preflights

### Git CVG

```text
/tmp/opencode/dq-dev56-cvg-git-preflight-v1.json
SHA-256 d422fcd7c6b9e406f2fdc2dbefa74b40e285142cabda5b7675f588000fa675cd
```

Return code 0, stderr vacío y commit:

```text
6910d2747a94fbe985309bde60cd4732bcbbf50f
```

### Recursos

El primer artefacto combinado no tenía la forma top-level requerida por el
adapter y fue rechazado antes de crear `run/`, `attempt.json`, Docker o CT2L. Su
autorización `5fa395c8...92cea` no fue consumida ni reutilizada.

Se ejecutó un gate fresco directamente consumible:

```text
/tmp/opencode/dq-dev56-resource-preflight-v2.json
SHA-256 c0469bf93715fdc2465e0066cedf55a23a8c53516d09135caa6c37ace1ce5496
```

Resultado: PASS, contenedores detenidos, cero procesos compute, Ollama vacío,
RAM > 40 GiB, PSI seguro y deltas cero de swap-in/out, direct reclaim y OOM.

## 5. Autorización

```text
/tmp/opencode/dq-dev56-a0-authorization-v2/authorization-ct2l.approved.json
SHA-256 4b50f0d83c036a316251d2379ae49552825a0a3705c0bab11ab5b1fbd9fe87c5
```

Autoriza una llamada A0/R0 y está consumida por `attempt.json`. Cero retries;
Qwen, A2 y H27 no autorizados.

## 6. Runtime y ejecución

Comando ejecutado una sola vez:

```bash
python scripts/run_dq_dev53_ct2l_adapter.py --plan /tmp/opencode/dq-dev55-a0-recovery-v1/plan.json --authorization /tmp/opencode/dq-dev56-a0-authorization-v2/authorization-ct2l.approved.json --resource-preflight /tmp/opencode/dq-dev56-resource-preflight-v2.json --resource-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --output-root /tmp/opencode/dq-dev55-a0-recovery-v1/run
```

Runtime:

- `docker-f511-observable-v1`;
- `crosstext2loc-gb10:f511`, image ID `sha256:0775ff...aff72`;
- red none;
- root/código/recursos read-only;
- solo output writable;
- CLIP basename contractual;
- `safe.directory` CVG específico;
- cero retries.

Docker registró:

```text
container 294ce1bfa7dd13e485dc3b037bd258350552e7441179ac144ed719dd3546e00c
execDuration 7 s
die exitCode 0
destroy posterior por --rm
```

## 7. Incidencia post-output

El worker publicó `ranking.json` como `root:root`, modo `0600`. El supervisor
host, ejecutado como UID 1000, no pudo abrirlo para calcular su SHA y terminó con:

```text
PermissionError: [Errno 13] Permission denied: ranking.json
```

Esto ocurrió después de que el worker terminara con exit 0 y publicara el
ranking. No se repitió CT2L.

Se usó un contenedor efímero sin GPU para ejecutar únicamente:

```text
chmod 0644 /run-output/ranking.json
```

Los bytes no cambiaron:

```text
SHA antes 592a9d4ba32ca0421d33f73a3b95b9aa725c2ffa0a1cd691e76846beeecff6a7
SHA después 592a9d4ba32ca0421d33f73a3b95b9aa725c2ffa0a1cd691e76846beeecff6a7
```

Stdout/stderr del worker no son recuperables tras la excepción host. No se
presentan como vacíos. El return code 0 sí queda respaldado por Docker events.

## 8. Resultado A0/R0

Ranking:

```text
/tmp/opencode/dq-dev55-a0-recovery-v1/run/ranking.json
SHA-256 592a9d4ba32ca0421d33f73a3b95b9aa725c2ffa0a1cd691e76846beeecff6a7
size 46.922 B
```

Validación V3:

```text
gallery_id                 madrid-50m
ranking_method             exhaustive_cosine
candidate_count            253
candidate_id_set_sha256    c7048b38bf6400e6123a73906967080000162f8dc032cc7094528872cc3eb356
ranking_order_sha256       2d049b655c016ace05e8ec3bd3f9b879cab0fe64386dfb3c719731f583b9dedc
scores_sha256              d95d5c5a0d73a75d8cbd3bb8b6062ff41aee2414b62ee5f7ddfcba114f818f56
scores finite              true
scores non-increasing      true
exact ties                 0
tie break                  candidate_id_ascending
ranks                      1..253
coordinates valid          true
```

Protocolo del ranking:

```text
automatic_retries 0
ground_truth_used false
network_used false
references_used false
h38_h61_used false
```

Timings del worker:

```text
text encoding 326,568 ms
ranking madrid-50m 0,658 ms
total retrieval 327,945 ms
```

No son equivalentes al tiempo total del contenedor, que incluye carga de modelo
y validaciones.

## 9. Top-10

| Rank | Candidate ID | Cosine similarity |
|---:|---|---:|
| 1 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0002` | 0.2735880613 |
| 2 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0001` | 0.2733971179 |
| 3 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0010_C0002` | 0.2709177732 |
| 4 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0001_C0012` | 0.2694319189 |
| 5 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0005` | 0.2687384486 |
| 6 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0016_C0014` | 0.2662136555 |
| 7 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0004` | 0.2653257251 |
| 8 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0004_C0005` | 0.2638747096 |
| 9 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0009_C0002` | 0.2634023428 |
| 10 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0001_C0011` | 0.2612583637 |

No se afirma corrección geográfica y no se usó GT.

## 10. Checkpoints terminales

| Artefacto | SHA-256 |
|---|---|
| `attempt.json` | `48da44289aebc63d531b4c866cb7be4abd5ac95ba25a37858d07b9d5935c14c2` |
| `worker-request.json` | `cdf3af532e475afa2edda7bbc8904e445de672c4f05535e7754b54394e403621` |
| `ranking.json` | `592a9d4ba32ca0421d33f73a3b95b9aa725c2ffa0a1cd691e76846beeecff6a7` |
| `docker-events.json` | `03155c4b60fe71c5d8d7c0c823ec04b615f40a73d4328fce748d10dd4ecde982` |
| `supervisor.json` | `59cf4779ccfb5b90b49dafca058a083d6544de47acd4271b848719cd65af59c1` |
| monitor | `0390222a1fd97a402813de267cdfeee3bb7083332aa2758c490dd02f4bc3054f` |

El supervisor terminal recuperado declara `SUCCEEDED` y enlaza todos estos
artefactos.

## 11. Idempotencia

El finalizador se ejecutó de nuevo sin CT2L y produjo exactamente los mismos
hashes de ranking/supervisor:

```text
IDEMPOTENT_RECOVERY_PASS
```

La autorización está consumida y no puede reutilizarse.

## 12. Recursos

El monitor capturó estados compute del worker efímero y su desaparición. Debido a
la ausencia inicial de `supervisor.json`, siguió hasta 290,57 s; esta duración no
es la duración del retrieval.

Resumen:

- RAM disponible mínima 83.594.473.472 B;
- swap libre mínima 159.744 B;
- PSI some/full máximo 0;
- estados GPU observados: vacío, PID efímero con 11 MiB y con 283 MiB;
- al finalizar: cero procesos compute.

## 13. Integridad histórica

- tres contenedores Atlas siguen detenidos;
- volumen D098 conserva los cinco hashes auditados;
- H26 histórico conserva SHA `4ada2986...59fb`;
- DQ-DEV.3, DQ-DEV.5, DQ-DEV.5.2 y DQ-DEV.5.4 intactos;
- ES0–ES3, EN0–EN2 y A3/E0–E2 intactos;
- no Qwen, A2, H27, GT, H38–H61 o R3/E3.

## 14. Siguiente transición

La siguiente transición metodológica es preparar A2/R1 con plan/request/call ID
y autorización nuevos, manteniendo los contenedores Atlas detenidos mientras se
requiera la ventana CUDA. No se inicia automáticamente.

Antes debe corregirse operacionalmente el worker/adapter para publicar outputs
legibles por el host (`0644`) y evitar recuperación post-output manual.
