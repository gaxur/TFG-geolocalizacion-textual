# DQ-PILOT.37 — Política B implementada y validada en CPU

## Resultado y alcance

`POLICY_B_IMPLEMENTED`, `POLICY_A_UNCHANGED`, `CPU_TESTS_PASS`,
`GPU_NOT_EXECUTED`. Postflight verificado **con fixtures/mocks CPU**, no con una
nueva inferencia ni una nueva liberación CUDA real. Se pasó de simulación separada
a implementación seleccionable exclusivamente en el lanzador Qwen E0.

**A sigue por defecto.** B no se activa por importar el módulo ni por otras
sesiones/workers. No se creó intento 3, paquete o autorización. No se modificaron
frontend, CrossText2Loc, DQ-Pilot, swap, swappiness o contenedores ajenos.

## Archivos y versiones

| Archivo | Cambio |
| --- | --- |
| [`dq_pilot37_memory_policy.py`](../scripts/dq_pilot37_memory_policy.py) | Nuevo gate B puro, estado por operación, ventanas PSI, episodios y selección vinculada |
| [`dq_pilot37_e0_lifecycle.py`](../scripts/dq_pilot37_e0_lifecycle.py) | Nuevo ciclo B de vigilancia/timeout/postflight; reutiliza stop/kill y muestreo originales |
| [`run_dq_pilot35_qwen_e0.py`](../scripts/run_dq_pilot35_qwen_e0.py) | Opción `--memory-policy A\|B`, default A, rama B explícita, montaje read-only y hashes nuevos |
| [`dq_pilot35_e0_recovery.py`](../scripts/dq_pilot35_e0_recovery.py) | Campo opcional versionado `memory_policy` en plan, validado íntegramente |
| [`test_dq_pilot37_memory_policy.py`](../tests/test_dq_pilot37_memory_policy.py) | 22 tests CPU nuevos, con subcasos y recorrido integrado simulado |

Versión B: **`dq-pilot37-qwen-e0-memory-policy-b-v1`**.
Postflight B: **`dq-pilot37-postflight-b-v1`**.
Los tres archivos originales DQ32 —lanzador A, contrato y worker— conservan
exactamente los SHA-256 previos. A delega a sus mismas funciones de gate,
preflight, watch y finish; no se parchean símbolos globales para activar B.

Se actualizan también este informe, [roadmap](TFG_COMPLETION_ROADMAP.md),
[experimentos](EXPERIMENTS.md) y [decisiones](DECISIONS.md).

## Selección, autorización y aislamiento

La opción B exige que el plan incluya **exactamente** `memory_policy` con id,
versión, SHA-256 del módulo, ventana, umbrales y timeout autorizados. El hash del
plan queda vinculado a la autorización; no basta cambiar una opción CLI. El código
de gate y ciclo de vida entra además en `code_sha256`. A rechaza un plan B y B
rechaza un plan A o un binding alterado antes de reservar/arrancar.

El worker sigue con el mismo prompt, checkpoint y generación DQ32. Comprueba el
plan B mediante el contrato actualizado y el módulo B montado read-only; no se
modificó su función de inferencia. Los tests verifican que ese montaje no se añade
a A y que B conserva red none y ausencia de CT2L.

El CLI permite seleccionar B para validación/ejecución de un futuro paquete
correctamente vinculado; **no se generó ninguno**. `prepare --memory-policy B`
está rechazado en este incremento: no habilitar indirectamente una recuperación
o autorización aún no solicitada. La identidad actual del contrato sigue siendo
el segundo intento; ampliarla al tercero será trabajo posterior explícito.

Los paquetes antiguos permanecen intactos, pero no coinciden con los hashes del
lanzador/contrato actualizado. Se comprobó el rechazo del paquete DQ35 sin cargar
pesos ni consultar GPU; la autorización antigua también está caducada y la reserva
del intento sigue cerrada. No se cambian sus flags históricos para reutilizarla.
Las dos ramas comparten el lock exclusivo previo y la reserva durable single-use.

## Reglas implementadas y deltas

- Preflight y muestra anterior al arranque: **A estricta**, sin tolerancia de
  swap/reclaim/OOM. Disponible ≥40 GiB, dispersión ≤1 GiB, RSS ≤32 GiB y PSI
  avg10 <0,10 %. Una carga/inferencia, máximo 360 s, sin retry/fallback/red/GT.
- En B: STOP por swap global —incluso una página—, OOM, señales de reclaim/swap/OOM
  del cgroup válido, PSI, falta/fallo de telemetría, insuficiente memoria, CUDA
  ajena, Ollama residente, identidad/contador/tiempo alterados o timeout.
- El incremento global es `actual − muestra anterior`, **no el valor absoluto ni
  la diferencia acumulada con baseline**. Baseline se conserva para swap/OOM e
  integridad de contadores. El cgroup nuevo privado se comprueba contra nacimiento
  cero: un primer contador ya positivo no se convierte silenciosamente en benigno.
- Primer incremento global no corroborado: `WATCH_GLOBAL_RECLAIM`. Conserva
  instante UTC/monotónico, deltas y muestra completa. Sin cgroup completo y una
  referencia temporal de presión, no se habilita la excepción.
- Otro incremento antes de 10 s, incluso en el otro contador: STOP latched. Una
  lectura posterior quieta no puede borrar ese fallo. Timeout/fallo externo
  también queda latched y se conserva al finalizar.
- A los 10 s sin nuevos incrementos: `CLOSED_QUIET_WINDOW`. Un incremento en ese
  instante o después inicia otro episodio. Los valores acumulados del episodio
  anterior no disparan una parada falsa ni se borran del registro.

### PSI: cálculo y unidades

`avg10` del kernel es porcentaje: **0,10 % = fracción 0,001**, no 10 %.
El gate compara directamente `avg10 ≥ 0.10`, para some o full en host/cgroup.

La señal adicional se calcula independientemente para some/full:

```text
elapsed_us = (timestamp_actual_ns - timestamp_referencia_ns) / 1000
psi_recent_percent = 100 × (total_actual_us - total_referencia_us) / elapsed_us
STOP si psi_recent_percent ≥ 0,10
```

La referencia es el extremo más antiguo disponible dentro de los últimos 10 s;
se usa la duración real entre muestras, sin interpolar, completar ventanas o
suponer una duración exacta de 10 s. Con menos historia se usa el intervalo
disponible. Sin dos extremos se registra `null`, nunca presión medida igual a
cero, y no se habilita una excepción de reclaim sin referencia del cgroup.
Esto es una señal adicional basada en totales, **no la media exponencial avg10**.
Se registran referencia, duración, deltas y porcentajes. Ejemplos verificados:
900 µs/1 s = 0,09 %; 1.000 µs/1 s = 0,10 % → STOP.

## Postflight

La detención va **antes** de lecturas nuevas; se reutiliza stop→kill si fuera
necesario y la verificación de PID/estado Docker. El postflight se persiste también
con fallo de gate, timeout, consulta CUDA fallida, contenedor que no termina o
estado B ausente.

Campos separados:

| Campo | Evidencia requerida |
| --- | --- |
| `container_termination_verified` | No running/restarting y PID Docker 0 |
| `cuda_release_observed` | Consulta CUDA disponible, sin error de consulta y sin procesos compute |
| `worker_release_verified` | Registro Torch exacto: allocated=reserved=0 |
| `resource_release_verified` | Terminación + CUDA observada + registro Torch válido |
| `policy_compliant` | Sin STOP latched ni señales nuevas de parada |
| `operation_succeeded` | Exit 0, sin OOM, salida y telemetría válidas, una carga/inferencia y pico en presupuesto |

Un delta histórico permitido **no vuelve a fallar por igualdad acumulada** en
postflight. Nuevos incrementos se comprueban contra la última muestra válida;
un nuevo reclaim después de parar no obtiene excepción de worker vivo. Episodios
aún abiertos se cierran como `CLOSED_WORKER_TERMINATED`, sin afirmar que hubo
10 s de quietud. El fallo previo permanece, aunque el host se recupere.

Éxito con warning conserva `COMPLETED_WITH_MEMORY_WARNING`; no oculta episodios.
Sin evidencia Torch no se verifica liberación integral aunque Docker y CUDA
compute hayan terminado. El binding de salida del intento se valida además en
el lanzador. Estos mecanismos se verificaron solo con mocks CPU en este trabajo.

## Pruebas ejecutadas

**95/95 tests CPU OK**: 73 regresiones DQ32/34/35/36 y 22 tests DQ37.
Incluyen A sin cambios, B, primer/segundo/nuevo episodio, frontera 10 s, contadores
acumulados, reclaim/swap/OOM cgroup, swap global, PSI avg10/reciente/unidades,
memoria/RSS, CUDA ajena/Ollama, lecturas incompletas/NaN, timestamps/identidades,
timeout, latch, postflight/persistencia/parada/liberación insuficiente, concurrencia,
CLI default, rechazo de paquetes/autorizaciones antiguas y aceptación de plan B
por contrato del worker sin cargar modelo. El recorrido integrado B se completó
con fixtures CPU y terminal con warning, **no con inferencia**.

Reproducción desde la raíz, con evidencia local existente:

```bash
export DQ_PILOT36_TELEMETRY=/tmp/opencode/dq-pilot35-state/dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97/attempts/qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01/runtime-telemetry.json
export DQ_PILOT37_OLD_PACKAGE=/tmp/opencode/dq-pilot35-qwen-e0-20261120T164540Z/pending
PYTHONDONTWRITEBYTECODE=1 python -m unittest \
  tests.test_dq_pilot32_qwen_e0 tests.test_dq_pilot34_memory_telemetry \
  tests.test_dq_pilot35_e0_recovery tests.test_dq_pilot36_reclaim_proposal \
  tests.test_dq_pilot37_memory_policy -v
```

Reproducción de las muestras reales del intento 2:

| Política | Resultado en la muestra +67 |
| --- | --- |
| A original | STOP |
| B implementada | WATCH_GLOBAL_RECLAIM; PSI reciente some 0,020955 % |

No se extrapola continuación o seguridad tras esa muestra: la carga original
fue interrumpida. No se importaron Torch/Transformers en estas pruebas, cargaron
modelos ni usó GPU; Docker del ciclo de vida estuvo sustituido por mocks.

## Evidencia, estado y siguiente paso

Artefactos nuevos: `/tmp/opencode/dq-pilot37-policy-b-dhaglid8/`.
Incluye snapshots de código previo, `source.before.json`, sesión previa,
`real-telemetry-replay.json`, `cpu-tests-delivery.txt` y
`verification-delivery.json`. Las primeras pruebas se conservan como antecedentes.
Índice final `evidence-delivery.hashes.json`, SHA-256:
`be131701c4511ba4278ef2f31c2b75f8ad2c51d5c09df8efce4abb412ddaec73`.
La verificación registra hashes exactos de código nuevo y fuentes inmutables.

Sesión `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97` intacta:
`waiting_authorization/QWEN_E0`, SHA de bytes
`6e5987ca08037f4e2022a33b9b3da2e740741897dc42f07178f8028927811188`.
Descripción original y SHA `09b0c8ab0d08093de96fe1c5fa657afac0b6c915b18f6fb439edca04d21c879b`
sin cambios. Ambos intentos siguen FAILED; nueve artefactos del primero e índice
de 42 del segundo verificados intactos. El campo histórico de sesión gpu_used
no sustituye la evidencia CUDA del segundo intento anterior.

Riesgos: cgroup/RSS no cubren toda CUDA unificada; MemAvailable es una estimación,
swap casi lleno y muestreo no continuo. No se ha probado B con carga GPU ni
demostrado seguridad después del evento. El status con warning deberá revisarse
al integrar resultados con el controlador, sin adelantar CT2L/DialogueVPR ahora.

**Siguiente paso único:** revisión del usuario de implementación/resultados.
Preparar identidad 3, modificar el contrato de recuperación para ella, regenerar
bindings y solicitar GPU serán pasos separados y explícitos, no iniciados.
No H33/H38–H61, GT, descargas, commits, push o PR.
