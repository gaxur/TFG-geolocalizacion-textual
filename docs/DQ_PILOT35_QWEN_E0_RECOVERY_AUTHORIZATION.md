# DQ-PILOT.35 — Segundo intento Qwen E0 preparado y pendiente de autorización

> **Estado histórico de preparación.** Tras la aprobación explícita del usuario,
> este intento se ejecutó una vez y terminó `FAILED` durante la carga por reclaim
> directo global. La autorización ya no es reutilizable. Resultado actual:
> [DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md](DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md).
> Los flags «sin GPU/pendiente» de esta nota describen únicamente la preparación.

## Resultado y sesión preservada

`QWEN_E0_RECOVERY_PREPARED`, `NEW_ATTEMPT_ID_CREATED`,
`PREVIOUS_ATTEMPT_PRESERVED`, `NEW_PACKAGE_VALIDATED`, `PREFLIGHT_PASS`,
`GPU_NOT_EXECUTED`.

Sesión original: `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97`.
Continúa `waiting_authorization / QWEN_E0`, byte por byte igual. Descripción:
«Estoy en una plaza amplia rodeado de edificios»; SHA-256
`09b0c8ab0d08093de96fe1c5fa657afac0b6c915b18f6fb439edca04d21c879b`.

Identidad nueva:
`qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01`.
Es una **segunda preparación manual solicitada por el usuario**, no un retry
automático. La autorización para inferencia GPU todavía no existe: todos los
flags preparados permanecen `gpu_authorized=false`, `approved=false`.

## Recuperación implementada sin alterar la inferencia

- [`scripts/dq_pilot35_e0_recovery.py`](../scripts/dq_pilot35_e0_recovery.py):
  contrato versionado de intento/request/plan/autorización, procedencia y hashes
  del intento anterior, paths y reservas específicas del segundo intento.
- [`scripts/run_dq_pilot35_qwen_e0.py`](../scripts/run_dq_pilot35_qwen_e0.py):
  preparación/validación/lanzamiento manual; reutiliza gates, monitor, timeout y
  postflight de DQ-PILOT.34. Comparte el lock GPU del lanzador anterior.
- [`scripts/run_dq_pilot35_qwen_e0_worker.py`](../scripts/run_dq_pilot35_qwen_e0_worker.py):
  valida el contrato nuevo y delega exactamente una llamada a `generate()` de
  DQ-PILOT.32, sin cambiarla. Vincula el resultado a intento/request/plan mediante
  `attempt-result-binding.json`.
- [`tests/test_dq_pilot35_e0_recovery.py`](../tests/test_dq_pilot35_e0_recovery.py):
  21 pruebas CPU nuevas; 61 totales con las regresiones DQ-PILOT.32/34.

Los archivos de inferencia DQ-PILOT.32 y la instrumentación DQ-PILOT.34 conservaron
sus hashes. No se renombró simplemente un esquema ni se desactivó la reserva
anterior. El nuevo contrato está comprobado por el worker que lo consume.

El registro de preparación (sin consumo) es
`/tmp/opencode/dq-pilot35-state/dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97/attempt-2.prepared.json`.
Impide preparar otra identidad competidora como «segundo intento».
La reserva de ejecución se creará **solo tras aprobación y preflight vivo**, en
`attempts/qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01/` bajo esa sesión.
No existe todavía. El contenedor GPU futuro tendrá el nombre
`dq-pilot35-qwen-e0-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01`, distinto del anterior.

## Intento anterior conservado

La ruta DQ-PILOT.32, todas sus entradas/telemetría/release/terminal y su paquete
permanecen intactos. Estado `FAILED`, sin resultado ni marcador previo a carga.
Docker anterior: `exited`, `Pid=0`, `Running=false`, `Restarting=false`;
ningún proceso CUDA compute detectado en las comprobaciones.

Su autorización no puede reutilizarse: reserva durable conservada, caducidad
original y binding de código antiguo. El lanzador nuevo rechaza también aquel
paquete porque no contiene la identidad/contrato de recuperación. No se cambió
su flag histórico `authorization_consumed=false` ni su `release.verified=false`.

## Paquete y hashes congelados

Directorio exclusivo:
`/tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/pending/`.

| Archivo | SHA-256 de los bytes del archivo |
| --- | --- |
| `request.json` | `d1b617458df6aa738da26d95c5f25cd26d81af6313467f7985c9a7b47f09d400` |
| `plan.json` | `602ffff45587e887e56b3ff4341a3b3433549bf8bc09ee6f5e50915a9b5646c9` |
| `authorization.pending.json` | `48105ef1e30dfab1900a99b47dc3d6e66817180a69b5dec3db3e9b5be9197a84` |

Incluye sesión, legacy request, identidad y evidencia del predecessor. `plan.json`
recalcula y vincula el código, contrato histórico de inferencia y contrato nuevo.
`package.manifest.json`, fuera de `pending/`, conserva todos los hashes; digest
SHA-256 del mapping de archivos serializado canónicamente:
`120d262a135e04991a63a5020d89637ce2b4e1b401c336208f688ceb0c38c66c`.
No se creó `authorization.approved.json`.

## Modelo y configuración efectiva sin cambios

| Parámetro | Valor |
| --- | --- |
| Modelo / revisión | `Qwen/Qwen3-8B` / `b968826d9c46dd6066d109eabc6255188de91218` |
| Snapshot local | `/home/dataai/models/hf/Qwen3-8B-b968826d9c46` |
| Manifiesto del checkpoint | `d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570` |
| Greedy / semilla / nuevos tokens | `do_sample=false` / 0 / 256 |
| EOS / PAD | `[151645, 151643]` / `151643` |
| Contexto / truncamiento / thinking | 40.960 / false / false |
| Transformers: temperature/top_p/top_k | `None` / `None` / `None` |
| Temperatura histórica contractual | `config_temperature=0.0`, no enviada como temperatura de generación |
| Prompt / transcript | Idénticos al intento anterior; prompt SHA `b69b0bf40244c69a968df5078b0ce1497ad192cb5f920bea9dc27fc19d0a4583` |
| Imagen ARM64 | `sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72` |

## Validaciones y preflight

**61/61 tests CPU OK**, sin imports Torch/Transformers en esos tests. Se verifican
request, identidad, autorización caducada/consumida/ajena, predecessor alterado,
registro único, rutas, parámetros, reserva por intento, lock compartido,
timeout/terminación/postflight, salida vinculada y prohibición de CT2L.
Las autorizaciones simuladas son fixtures aislados, no aprobaciones del usuario.

Además, el **worker real en la imagen fijada** aceptó el paquete con
`--validate-only --check-tokenizer`: runtime `runc`, red none, sin `--gpus`,
`NVIDIA_VISIBLE_DEVICES=void`, `CUDA_VISIBLE_DEVICES=`. Verificó íntegramente el
manifiesto del checkpoint leyendo hashes, sin deserializar/cargar el modelo;
tokenizer/plantilla CPU: 203 tokens, Transformers 5.9.0, sin thinking y sin fallback.
Duración de esa comprobación: 10,678 s, **no latencia de inferencia**.
El contenedor CPU finalizó y fue eliminado por `--rm`; no dejó artefactos de inferencia.

Preflight de preparación: 10 muestras entre `16:52:25.661253` y
`16:52:35.082663` UTC del 2026-11-20. Memoria disponible 92,185–92,231 GiB;
PSI 0; deltas pswpin/pswpout/reclaim/OOM y PSI-total 0;
CUDA compute vacío, Ollama sin modelos residentes y sin errores de lectura.
Comprobación final posterior al worker CPU: tres muestras, 92,194–92,208 GiB,
sin divergencias; `PREFLIGHT_PASS` registrado a `16:55:02.886831Z`.
Swap libre observado: 2.752 KiB (2,69 MiB), sin modificarlo.

Estas lecturas no sustituyen el preflight vivo que se repetirá después de la
aprobación y antes de iniciar el contenedor GPU. Si falla, no se inicia ni se
cambian límites para continuar.

## Operación que se solicita autorizar

**Solo una carga y una inferencia Qwen E0 de este intento y paquete.**
Timeout 360 s; red none; cero descargas, retries, fallback, GT o continuación.
No CT2L ni DQ-Pilot.

Se conservan los umbrales: disponible ≥40 GiB, variación preflight ≤1 GiB,
PSI avg10 <0,10; RSS observado ≤32 GiB y pico Torch asignado ≤32 GiB
(comprobación posterior, no reserva física ni límite duro de memoria unificada).
Cualquier divergencia de swap/reclaim/OOM, CUDA ajena, Ollama residente, falta de
telemetría, timeout, identidad/hash/contrato incorrectos o fallo del worker obliga
a detener y registrar `FAILED`, sin retry.

Tras detener: verificar estado/PID Docker y CUDA compute, persistir postflight y
release aunque falle otro gate. El tiempo de parada/verificación es adicional al
deadline de operación, como en DQ-PILOT.32/34. La memoria compartida y el swap casi
lleno mantienen riesgo de fallos/transitorios; no se garantiza éxito de inferencia.

### Comando exacto, únicamente después de aprobación expresa

```bash
PYTHONPATH=/tmp/opencode/tfg-integrated-app PYTHONDONTWRITEBYTECODE=1 \
python /tmp/opencode/tfg-integrated-app/scripts/run_dq_pilot35_qwen_e0.py execute \
  --package /tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/pending \
  --approval /tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/authorization.approved.json
```

El archivo de aprobación separado solo podrá crearse tras la aprobación del
usuario, con intento/hashes exactos y caducidad UTC. El comando no se ejecutó.
No ejecutar otras fases automáticamente aunque Qwen termine correctamente.

## Evidencias y siguiente gate

En `/tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/`: paquete, auditoría focalizada
del predecessor, `cpu-tests.txt`, `cpu-worker-validation*.json`, preflights,
manifiesto y `verification.json`. Código/documentación sin commit, push o PR.
No se abrieron H33, H38–H61 ni GT; frontend/sesión no se modificaron.

Siguiente gate único: **aprobación explícita para este intento Qwen E0 y estos
hashes**, seguida de preflight en vivo. No se inicia ese gate automáticamente.
