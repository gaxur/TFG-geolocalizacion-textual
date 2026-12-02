# DQ-PILOT.36 — Reclaim observado y propuesta mínima de desbloqueo Qwen E0

## Decisión técnica propuesta, no aplicada

Recomiendo **B, experimental y reversible**: sustituir únicamente la parada por
el primer incremento global de reclaim no corroborado durante la ejecución por
un estado de vigilancia. Mantener el preflight estricto y las protecciones
existentes; añadir comprobaciones de presión reciente y del cgroup antes de
permitir esa vigilancia. Reclaim repetido o cualquier señal de riesgo obliga a
detener. No ajustar un cupo de páginas a las 67 del fallo ni vaciar swap.

**No se modificó el gate vivo.** Solo se añadieron un simulador CPU separado y
tests; no están importados por el lanzador. No se ejecutó GPU, se creó autorización
o preparó un tercer intento. Los dos FAILED, paquete/código y sesión se verificaron
intactos por hashes. La aprobación de esta propuesta es el siguiente paso, no
otra auditoría general ni una autorización GPU implícita.

## 1. Causa inmediata y evolución real

Fuente: intento
`qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01`, sesión
`dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97`.
Se analizaron sus 102 muestras durante ejecución, tres muestras de preflight,
postflight y logs originales, sin nuevas cargas ni muestreos de estrés.

Fechas UTC del 2026-11-20. Tabla extraída de las muestras, no del porcentaje
del cargador; tiempos monotónicos y final de lectura están en los originales.

| UTC | MemAvailable GiB | MemFree GiB | RSS worker GiB | Delta direct scan/steal desde baseline |
| --- | ---: | ---: | ---: | ---: |
| 17:03:34.281766, preflight | 92,230 | 24,228 | 0 | 0 / 0 |
| 17:03:47.285328, primera CUDA observada | 91,578 | 23,557 | 0,886 | 0 / 0 |
| 17:03:52.850445 | 75,092 | 7,070 | 1,624 | 0 / 0 |
| 17:04:09.469146 | 72,590 | 4,568 | 4,191 | 0 / 0 |
| 17:04:25.999281 | 69,903 | 1,882 | 6,836 | 0 / 0 |
| 17:04:31.557004, última sin divergencia | 68,113 | 0,946 | 7,924 | 0 / 0 |
| 17:04:32.109347, muestra que dispara gate | 68,965 | 1,657 | 8,002 | 67 / 67 |
| 17:04:35.311794, postflight | 92,093 | 24,803 | 0 | 67 / 67 |

**Causa inmediata confirmada:** igualdad exigida entre contadores globales
actuales y baseline. `pgscan_direct` y `pgsteal_direct` aumentaron 67 páginas
en el intervalo de 0,552343 s entre las dos últimas muestras. Cada contador
equivale a 268 KiB de páginas de 4 KiB; no sumarlos ni identificarlos con memoria
nueva asignada. El gate detuvo el contenedor; no fue el timeout ni un OOM.

En **ese mismo intervalo**, el vmstat global registró:

| Señal | Delta observado |
| --- | ---: |
| `allocstall_normal` | +1 |
| `pgscan_kswapd` | +187.892 páginas |
| `pgsteal_kswapd` | +186.633 páginas, 729,035 MiB |
| `Cached` | −726,906 MiB |
| `MemFree` | +0,711 GiB |
| `MemAvailable` | +0,852 GiB |
| `pswpin` / `pswpout` / `oom_kill` | 0 / 0 / 0 |
| PSI total some / full | +1.824 / +1.806 µs |
| `compact_stall`, `compact_success`, `compact_fail` | 0 / 0 / 0 |

PSI acumulado desde baseline: some +2.083 µs y full +2.066 µs. Avg10 some/full
permanecieron en 0,00; **esto no equivale a ausencia absoluta de stalls**. La
estimación de PSI reciente sobre la ventana muestreada próxima a 10 s fue
0,020955 % some, inferior al límite existente 0,10 %. Es una reconstrucción,
no un umbral calibrado nuevo.

El cgroup observado del worker mantuvo en cero direct reclaim, pswpin/out,
ocupación de swap, eventos OOM y PSI some/full. Su máximo `memory.current`
muestreado fue 7,757 GiB. En el intervalo final `anon` creció 83.861.504 bytes;
`file` no varió; `pgfault` creció 83.336 y `pgmajfault` no aumentó. Los 11 major
faults anteriores **no prueban swap**, cuyos contadores observados son cero.

### Fases de carga y censura

Docker arrancó a 17:03:36.542665580; PID CUDA 2478431 apareció en la muestra
de 17:03:47.285328. La carga real estaba en curso: último progreso del log
`142/399`, 36 %, tiempo parcial 45 s. El buffer Docker se volcó al terminar:
**no hay UTC individual recuperable para cada elemento del cargador**. No hubo
salida E0 ni registro definitivo de tiempo de carga/inferencia o pico Torch.

Solo **un intervalo** tiene incrementos de direct reclaim. No volvieron a crecer
en el postflight, pero el worker ya estaba detenido. No existe una muestra
posterior al evento con la carga todavía activa: la observación quedó censurada.
Por tanto, el patrón observado es un episodio único, **no prueba que hubiese
seguido siendo aislado sin la parada**.

## 2. Hechos, inferencias e incertidumbres

- **Hecho:** hubo un allocation stall global y reclaim de páginas, no solo un
  contador histórico diferente. Memoria verdaderamente libre llegó a 0,946 GiB;
  la estimación de disponible seguía por encima de 68 GiB gracias, en parte, a
  memoria recuperable. La recuperación de caché y de memoria libre está registrada.
- **Inferencia compatible:** el host recuperó caché para atender asignaciones
  mientras se cargaba el modelo. No se demuestra que el reclaim lo iniciara Qwen.
- **Incertidumbre:** no se capturaron identidad del task que hizo reclaim,
  watermarks por zona ni orden/restricciones de la asignación. No se puede
  diagnosticar fragmentación o agotamiento de una zona concreta con estos datos.
- **GB10:** RSS/cgroup no representan toda la memoria unificada CUDA. La caída
  global de MemAvailable no coincide con el crecimiento del cgroup; no adjudicar
  la diferencia íntegra a CUDA ni confiar solo en el cgroup para declarar seguridad.
- **Otros procesos:** se comprobó que no había CUDA de cómputo ajena ni Ollama
  residente; no se registró un trazado por proceso de las asignaciones CPU ajenas.
  No puede excluirse su contribución. No se detuvo ningún proceso ajeno.
- **Swap:** seguían libres solo 2.756 KiB (~2,69 MiB) de ~16 GiB. No hubo I/O de
  swap en este intento, pero queda muy poco margen si empieza presión anónima.
  No hay evidencia suficiente para tolerar swap ni exigir vaciarlo como solución.

La evidencia confirma **presión breve de asignación/reclaim**, no demuestra
presión sostenida ni OOM inminente. MemAvailable alto tampoco garantiza que una
asignación CUDA restringida sea satisfacible.

## 3. Comparación y condiciones exactas de B

| Alternativa | Ventaja | Limitación |
| --- | --- | --- |
| A: cualquier reclaim global → STOP | Conservadora, sin espera de corroboración | No distingue recuperar caché de presión sostenida ni identifica al causante; falla la muestra real |
| B: combinación + vigilancia del primer evento | Permite continuar observando el episodio sin descartar señales globales/CUDA | Relaja explícitamente una protección; solo propuesta experimental, no seguridad demostrada |

### Reglas, por orden de precedencia

1. **Sin cambios:** preflight vivo antes de arrancar, contadores globales estrictos,
   disponible ≥40 GiB, variación ≤1 GiB, PSI avg10 <0,10 %, ausencia de CUDA ajena
   y Ollama residente. Una carga/una inferencia E0, 360 s, cero retry/fallback/red/
   descarga/GT/otras etapas; hashes, checkpoint y configuración idénticos.
2. **STOP inmediato al detectarlo:** fallo de telemetría obligatoria, timestamp/
   contador incoherente o reiniciado, identidad alterada, CUDA ajena, Ollama,
   timeout, fallo del worker, OOM global o del cgroup; MemAvailable <40 GiB;
   RSS >32 GiB. Pico Torch >32 GiB sigue siendo comprobación del worker, no un
   límite físico de toda la memoria unificada.
3. **Swap sin tolerancia:** cualquier incremento global de pswpin **o** pswpout
   desde baseline → STOP, incluso una página. Si hay cgroup completo: cualquier
   swap-in/out, ocupación de swap o direct reclaim en su cgroup nuevo → STOP.
   No confundir ocupación con I/O; ambas son condiciones conservadoras distintas.
4. **Presión:** some **o** full avg10 ≥0,10 % en host/cgroup → STOP. Además,
   calcular `100 × delta PSI-total-us / tiempo-real-us` para ambos sobre los
   extremos disponibles de los últimos 10 s (sin interpolar ni rellenar datos).
   Resultado ≥0,10 % → STOP. Antes de formar la ventana, usar el tiempo disponible;
   si aún no hay dos extremos, registrar `null`, no cero, y no permitir la
   excepción de reclaim sin referencia del cgroup. Avg10 sigue obligatorio.
   Reutiliza el porcentaje y escala temporal existentes,
   pero este detector por totales es una **comprobación nueva propuesta**, no la
   misma media exponencial del kernel ni una calibración de GB10.
5. **Excepción limitada a ejecución:** primer incremento global de scan **o**
   steal, con todas las reglas anteriores satisfechas y cgroup completo vinculado
   al worker → `WATCH_GLOBAL_RECLAIM`. Persistir razón y magnitud, sin atribuirlo.
   No resetear baseline ni borrar el evento. Sin cgroup fiable, no habilitar la
   excepción: conservar STOP por reclaim global. Errores de lecturas del cgroup
   disponible → STOP; ausencia opcional se declara, no se sustituye por cero.
6. **Repetición:** un segundo intervalo con incremento de scan o steal antes de
   10 s desde el primero → STOP. No tiene que ser consecutivo ni del mismo contador.
   Si pasan 10 s de muestras sin nuevo incremento, cerrar vigilancia y conservar
   el evento histórico. Es una definición conservadora de recurrencia, no una
   afirmación de que 10 s sean una frontera física de seguridad.

**Justificación de la tolerancia:** cambiar la reacción a un evento global sin
corroboración, no tolerar una tasa inventada. Solo se observó uno, con recuperación
de memoria libre/caché y PSI breve. No hay base para definir X páginas/s, un
presupuesto de 67/100/1.000 páginas ni una tolerancia de swap. Los 10 s vienen de
la escala de PSI avg10; el segundo evento es la observación mínima que evidencia
recurrencia. Ambos criterios necesitan aprobación; no se presentan como límites
empíricos seguros para cualquier carga.

### Observabilidad y riesgos residuales

Host: disponibles/libres/caché, swap, reclaim, OOM, PSI y procesos CUDA. Cgroup:
memoria contabilizada, contadores y presión de ese grupo, **no contabilidad CUDA
exhaustiva ni identidad causal**. Torch: pico asignado propio, solo disponible si
el worker llega a registrarlo. No observables aquí: atribución exacta, necesidades
de páginas contiguas, toda la residencia CUDA y presión posterior al corte.

B podría permitir un reclaim global grande en un único intervalo, porque no
existe un umbral de magnitud defendible con esta muestra. Se mantienen memoria,
PSI, swap y OOM como corroboradores; esto **no elimina** el riesgo de una
asignación/OOM brusca entre muestras. El muestreo actual ronda 0,55 s incluyendo
lecturas y puede retrasarse; no prometer detección instantánea física. Un segundo
evento benigno también podría parar B. No se garantiza completar la carga ni se
promueve B a producción/evaluación científica por pasar tests CPU.

## 4. Escenarios reproducibles, solo CPU

Simulador aislado:
[`simulate_dq_pilot36_reclaim_policy.py`](../scripts/simulate_dq_pilot36_reclaim_policy.py).
Tests: [`test_dq_pilot36_reclaim_proposal.py`](../tests/test_dq_pilot36_reclaim_proposal.py).
Resultado final: **73/73 tests OK**, 61 regresiones y 12 tests nuevos, con varias
subpruebas. No imports Torch/Transformers ni llamadas a sample/Docker desde el
simulador/tests nuevos. Se reprodujo también el gate A **real**, sin parchearlo.

| Escenario | A | B simulada |
| --- | --- | --- |
| Muestra real censurada, +67 direct reclaim | STOP | WATCH, no aprobación de seguridad |
| +67 y 20 muestras quietas posteriores, sintéticas/10 s | STOP | CONTINUE tras vigilancia |
| Segundo incremento +67 a +0,55 s, sintético | STOP | STOP |
| Direct reclaim / swap / OOM / PSI solo del cgroup, sintéticos | CONTINUE en gate de muestras | STOP |
| PSI some/full global elevado | STOP | STOP |
| Totales PSI recientes elevados con avg10 cero | CONTINUE en gate de muestras | STOP |
| Swap-in o swap-out global, incluso una página | STOP | STOP |
| OOM global, disponible insuficiente, fallo de lectura | STOP | STOP |
| CUDA ajena, timeout | STOP | STOP |
| Cgroup ausente o incompleto en el evento | STOP | STOP; sin excepción |

Los escenarios de cgroup solo evalúan el gate de muestras A; el lanzador
existente sí comprueba `OOMKilled`/exit code al terminar. Las continuaciones son
contrafactuales etiquetados, **no presión observada, inferencia o autorización**.

Reproducción desde la raíz (ajustar rutas si se mueve la evidencia):

```bash
export DQ_PILOT36_TELEMETRY=/tmp/opencode/dq-pilot35-state/dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97/attempts/qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01/runtime-telemetry.json
PYTHONDONTWRITEBYTECODE=1 python -m unittest tests.test_dq_pilot36_reclaim_proposal -v
PYTHONDONTWRITEBYTECODE=1 python -m scripts.simulate_dq_pilot36_reclaim_policy \
  --telemetry "$DQ_PILOT36_TELEMETRY" --output /tmp/opencode/dq-pilot36-comparison-new
```

El directorio de salida debe ser nuevo. No admite acciones execute/authorize,
modelos o contenedores.

## 5. Cambios mínimos tras aprobación y tercer intento

1. Aprobar explícitamente la política B descrita, riesgos incluidos. **Nada aplicado
   ahora.** No tocar swappiness/swap ni expulsar otros procesos.
2. Implementar un gate versionado de ejecución con estado de vigilancia, ventanas
   PSI y validación de métricas; conservar el gate A del preflight. Reutilizar
   monitor, locks, timeout y stop/kill verificado: no crear otro runtime general.
3. Separar en postflight: terminación/CUDA/Torch, nuevos incrementos desde última
   muestra y eventos históricos. Un evento permitido por B no debe volver a fallar
   solo por igualdad acumulada con baseline. Tampoco marcar release correcto si
   hay nueva presión, telemetría fallida o liberación no verificada. Persistir
   explícitamente `COMPLETED_WITH_MEMORY_WARNING` si corresponde, no borrar warnings.
4. Probar equivalencia con este simulador y regresiones de stop/timeout/postflight,
   cgroups incompletos, eventos en bordes temporales, exclusión concurrente y
   single-use. Una prueba CPU no autoriza ejecución GPU.
5. Preparar, **solo con autorización para esa preparación**, una identidad nueva
   vinculada a ambos FAILED. No reutilizar reservas ni crearla en este trabajo.
   Recalcular bindings de contrato/código/policy/request/plan y verificar worker
   CPU, descripción/prompt/configuración inmutables, contenedores anteriores
   detenidos y sesión recuperable.
6. Presentar paquete y autorización GPU nuevos y específicos; preflight vivo
   estricto PASS, una carga/inferencia/360 s. Si falla, STOP sin modificar límites.
   No CT2L/DQ-Pilot ni retry automático aunque termine correctamente.

**Siguiente decisión concreta:** aprobar o rechazar B para su implementación
aislada y pruebas. No es necesario solicitar otra auditoría general ni ejecutar
GPU para tomar esa decisión. Si se conserva A, este episodio seguirá siendo
motivo de parada; cambiar de intento sin cambiar la política no resuelve ese caso.

## Evidencia preservada

Artefactos nuevos privados:
`/tmp/opencode/dq-pilot36-reclaim-proposal-diwtzfx8/`.
`simulation-delivery/` contiene comparación, escenarios etiquetados y timeline CSV.
`reclaim-reconstruction.json`, `cpu-tests-delivery.txt` y `preservation-delivery.json`
registran diagnóstico, 73 tests y verificación de invariantes. Los archivos de
la primera ejecución del simulador se conservan como antecedentes; la versión
final usa 20 muestras sintéticas para la ventana quieta, no una muestra aislada.

SHA-256 de `evidence-delivery.hashes.json`:
`9b11fb0072ffb783b4681a3d377380294f89ab9c236b0780bc04320b033c1943`.
El índice verifica los archivos de evidencia nuevos; la reconstrucción y
comparación vinculan fuentes originales por SHA-256. Los índices y salidas
anteriores permanecen intactos; la entrega no presenta ventanas PSI aún
no formadas como presión medida igual a cero.

La sesión mantiene SHA de bytes
`6e5987ca08037f4e2022a33b9b3da2e740741897dc42f07178f8028927811188`,
descripción/hash originales y `waiting_authorization/QWEN_E0`. Ambos intentos
siguen FAILED, sin nuevas autorizaciones; no se abrió H33, H38–H61 ni GT, se
descargaron modelos, modificó swap o hicieron commits/push/PR.

Antecedente: [resultado del intento 2](DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md).
