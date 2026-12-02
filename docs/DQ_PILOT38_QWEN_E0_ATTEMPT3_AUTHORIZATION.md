# DQ-PILOT.38 — Intento 3 Qwen E0 preparado con política B

## Resultado y límites del trabajo

`QWEN_E0_ATTEMPT3_PREPARED`, `POLICY_B_BOUND_AND_VERIFIED`, `CPU_TESTS_PASS`,
`PREFLIGHT_PASS`, `GPU_NOT_EXECUTED`. **No aprobación GPU creada ni consumida.**
La validación CPU no acredita inferencia ni seguridad de B durante una carga GPU.
No se ejecutaron CrossText2Loc o DQ-Pilot, ni se modificaron frontend/Compose,
swap, swappiness, otras sesiones o contenedores ajenos. H33 y H38–H61 no abiertos.

Sesión original: `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97`.
Descripción durable: «Estoy en una plaza amplia rodeado de edificios».
Estado intacto: `waiting_authorization / QWEN_E0`.
SHA-256 de bytes de sesión:
`6e5987ca08037f4e2022a33b9b3da2e740741897dc42f07178f8028927811188`.
El flag histórico `gpu_used=false` no borra la carga CUDA parcial del intento 2.

## Identidad y paquete exclusivo

- Intento: `qwen-e0-attempt-3-e22638ec-a5e1-42c2-8750-674e16f1f974`.
- Tipo: tercer intento **manual solicitado por el operador**, no retry automático.
- Paquete: `/tmp/opencode/dq-pilot38-qwen-e0-20261120T180859Z/pending/`.
- Registro nuevo: `/tmp/opencode/dq-pilot38-state/` → sesión → `attempt-3.prepared.json`.
  Es preparación sin consumo, no reserva de ejecución.
- Salidas futuras: raíz anterior → sesión → `attempts/` → identidad nueva.
  Esa ruta aún no existe; ningún identificador/reserva anterior se reutiliza.

| Artefacto | SHA-256 |
| --- | --- |
| `request.json` | `6cc21ffc784944e19df24753e066236e29f92230aa14340c30877e652ca29531` |
| `plan.json` | `9f5bbdb93bffb17b4059cc7689a025bd09ca2851b5ed7a9bccafccc51973225d` |
| `authorization.pending.json` | `fd324d9dc63496ff311dddeb7161c6a265aac649713bcc6089b8478aa5e118bc` |
| Descripción | `09b0c8ab0d08093de96fe1c5fa657afac0b6c915b18f6fb439edca04d21c879b` |
| Prompt, intacto | `b69b0bf40244c69a968df5078b0ce1497ad192cb5f920bea9dc27fc19d0a4583` |
| Transcript, intacto | `92c1b38c346824d70f14a4b2ea032980d684be5a6d3e93830833a9ea9513c9b2` |

El paquete incluye además sesión, solicitud legacy, identidad y hashes de todos
los archivos de ambos FAILED. Sus contenedores conservan los mismos IDs,
`Running=false`, `Restarting=false`, PID 0; consulta CUDA compute vacía.
Autorizaciones anteriores no reutilizables: caducadas, reservas persistentes y
contrato/selección incompatibles. Se comprobó rechazo de ambos paquetes anteriores
en el nuevo lanzador sin cargar pesos. No se editaron sus flags o evidencias.

## Implementación limitada y versiones

| Archivo nuevo | Función |
| --- | --- |
| [`dq_pilot38_e0_attempt3.py`](../scripts/dq_pilot38_e0_attempt3.py) | Contrato intento 3, historial de ambos FAILED, política y código vinculados a request/plan/pending |
| [`run_dq_pilot38_qwen_e0.py`](../scripts/run_dq_pilot38_qwen_e0.py) | Preparación, validación y futuro lanzamiento exclusivo E0, lock común y reserva single-use |
| [`run_dq_pilot38_qwen_e0_worker.py`](../scripts/run_dq_pilot38_qwen_e0_worker.py) | Valida código/paquete/manifiesto/autorización antes de delegar la generación DQ32 intacta |
| [`test_dq_pilot38_e0_attempt3.py`](../tests/test_dq_pilot38_e0_attempt3.py) | 27 tests nuevos CPU, incluidos preparación, rechazo, concurrencia y ciclo B integrado simulado |

Contratos/worker/lanzador nuevos: `dq-pilot38-qwen-e0`, schemas explícitos `v1`.
SHA worker: `fe9874126b2869df1c276844094e4782639c24fd07fd2d7d552eddba196982c5`.
SHA lanzador: `ab9796a7f706dc7c5a593ff91dda41474383f34952778f8e7d7143d4b11eb9d2`.
SHA adaptador: `803e5698b86614db86eab00249401147e7e0983d0abdfb0ff8706eac5fd9f089`.

B: `dq-pilot37-qwen-e0-memory-policy-b-v1`, SHA módulo
`df616dc79d3ddc2e77678d895902518cd0a3dfb68341739e4ef741624463b145`.
El ciclo DQ37 conserva SHA
`28b32e2b98af0d8abf1a283521d1fa7342fedba4f216463491484603906e3fe5`.
Fuentes DQ32/34/35/37 intactas; **A continúa por defecto**, también en el CLI nuevo.
Este paquete requiere `--memory-policy B` explícito; seleccionar A se rechaza.
No se amplía B a otros workers/sesiones.

## Modelo y parámetros efectivos sin cambios

`Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`.
Manifiesto completo comprobado en host y worker CPU:
`d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570`.

Greedy (`do_sample=false`), semilla 0, `max_new_tokens=256`, thinking desactivado,
EOS `[151645,151643]`, PAD `151643`, contexto `40960`, sin truncamiento.
`GenerationConfig.temperature=0.0`; argumentos de generación:
`temperature=None`, `top_p=None`, `top_k=None`. No se introducen defaults,
reintentos de plantilla ni cambio del prompt.

## Pruebas CPU y preflight real pasivo

**122/122 tests OK**: 95 regresiones DQ32/34/35/36/37 + 27 DQ38.
Cubren contrato/hash/identidad/checkpoint/prompt/parámetros, autorización antigua,
consumida/caducada, selección A incompatible, red/retries/fase posterior,
preparación durable sin GPU, doble preparación/lanzamiento, timeout y postflight
persistido ante terminación fallida. Recorrido integrado B con mocks conserva
warning y binding final; **no es resultado real Qwen**. Reproducción de la
telemetría real del intento 2: **A STOP; B WATCH_GLOBAL_RECLAIM (+67)**.

Worker real de la imagen ARM64 fijada validó paquete, código, pesos por hash y
tokenizer en CPU: Transformers `5.9.0`, **203 tokens, sin thinking**, modelo no
cargado/GPU no ejecutada. Contenedor propio `8dd0ce96adb8…`: runtime `runc`, sin
DeviceRequests/CUDA, red none, mounts read-only y sin salida de inferencia.
Final `ExitCode=0`, PID 0, terminado; duración CPU 10,775 s, **no latencia Qwen**.

| Muestreo UTC del 20-11-2026 | Muestras | MemAvailable | PSI avg10 / deltas PSI | Swap/reclaim/OOM |
| --- | --- | --- | --- | --- |
| 18:09:02–18:09:11, preparación | 10 en 9,392 s | 92,173–92,200 GiB | 0 % / 0 µs | Deltas cero |
| 18:11:23–18:11:25, final | 3 en 2,080 s | 92,277–92,315 GiB | 0 % / 0 µs | Deltas cero |

Ambos preflights estrictos PASS; CUDA compute vacío, Ollama sin modelos.
Swap libre **2,695 MiB**: continúa casi lleno, sin swap I/O observado. No hay cgroup
vivo de inferencia durante preparación; se registra indisponible, no presión cero
atribuida al worker. Debe repetirse preflight vivo tras aprobación.

## Condiciones de parada y garantías observables

Una carga/inferencia, 360 s de fase controlada, sin red/descargas/retry/fallback/GT
ni continuación CT2L/DQ-Pilot. MemAvailable ≥40 GiB, RSS observado ≤32 GiB.
Preflight/prestart estrictos; STOP por cualquier swap global, OOM, señal válida
de reclaim/swap/OOM cgroup, PSI some/full ≥0,10 % (avg10 o totales recientes),
memoria insuficiente, CUDA ajena, Ollama residente, telemetría ausente o discrepancia.

Primer reclaim global sin corroboración entra en vigilancia; segundo incremento
antes de 10 s STOP; 10 s quietos cierran episodio. Sin referencia/cgroup suficiente
no se habilita la excepción. Se conserva el cálculo PSI de DQ37, sin tolerancias
nuevas. Postflight separa cumplimiento/terminación/CUDA/Torch y conserva episodios.

Al alcanzar deadline se detiene únicamente el contenedor propio, se fuerza kill
si sigue vivo y se verifica PID/estado/CUDA. El tiempo de limpieza es adicional al
presupuesto de la fase; no se promete tiempo cero de terminación del kernel.
Si no hay evidencia de liberación suficiente, FAILED y `verified=false`.
RSS y cgroup no son un límite físico completo de CUDA unificada: son gates
muestreados, con pico Torch comprobado al terminar. Swap casi lleno, MemAvailable
estimada y muestreo no continuo siguen siendo riesgos, no garantías resueltas.

## Comando futuro y siguiente autorización

Desde `/tmp/opencode/tfg-integrated-app`, **solo después de aprobación expresa**:

```bash
PYTHONDONTWRITEBYTECODE=1 python -m scripts.run_dq_pilot38_qwen_e0 execute \
  --package /tmp/opencode/dq-pilot38-qwen-e0-20261120T180859Z/pending \
  --approval /tmp/opencode/dq-pilot38-qwen-e0-20261120T180859Z/authorization.approved.json \
  --memory-policy B
```

El archivo aprobado **no existe**; se materializará únicamente tras autorización
del usuario, ligado a los hashes/identidad/B y con caducidad explícita. Un preflight
fallido se persiste y bloquea reutilización; no se ajustan límites ni se reintenta.

Evidencia privada junto al paquete: `cpu-tests.log`, `cpu-worker-validation.json`,
inspecciones Docker, preflights, replay y `verification.json`; índice
`evidence.hashes.json`. Documentación/roadmap actualizados sin modificar BASELINE.
Frontend existente permanece en `http://127.0.0.1:18080/`, sin cambios ni nueva
declaración de validación visual. Sesión recuperable, sin nuevo ranking.

**Único siguiente paso:** aprobación o rechazo de una carga/inferencia Qwen E0
para este intento/paquete. CT2L/253 necesitará autorización separada **después** de
obtener y persistir E0 real; ninguna fase posterior se inicia automáticamente.
