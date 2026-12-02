# Q1 de DialogueVPR: diagnóstico preparado sin inferencia

## Qué se recuperó de H27

DQ-PILOT.18 ejecutó `scripts/run_dq_pilot17_phase_a_supervisor.py` en el
worktree `feature/integrated-app`. Su SHA-256 coincide con el de la
autorización archivada:
`ac4c375b0c98c574ea89350f3f5899f250df2ca3f53660a5f3d3b062a05b6a47`.
El supervisor reservó una sola ejecución, lanzó `run_dq_pilot17_generic_worker.py`
en un grupo propio, consultó CUDA antes y después, y aplicó timeout de 300 s
con TERM y KILL si el proceso no cerraba. Cargó en 93,815 s y generó en
42,462 s. No disponía del cgroup dedicado, StageLease ni del cierre que
exige actualmente FastAPI.

El paquete histórico privado está en `/tmp/opencode/dq-pilot17-h27-phase-a-v2/`:
`authorization.approved.json`, `authorization.consumed.json`, `request.json`,
`runtime-source.json`, `runtime-normalized-v2.json`, `source-panel.json`,
`source-ranking.json`, `source-private-lineage.json`, `preflight.json`,
`history/dq-pilot15-package-manifest-v4.json` y
`history/dq-pilot16-final-manifest.json`. La autorización vincula esos
artefactos al `output_root` histórico. Ni esa autorización consumida ni
el worker histórico acreditan una Q1 de la sesión actual.

Se conserva el worker oficial vigente y su carga secuencial CPU mapeada →
CUDA, sin volver a la reserva anticipada en CUDA de H27. Se mantienen
`graysonggg/dlgpr@cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, Transformers
5.9.0, PyTorch 2.11.0+cu130, BF16, SDPA, `cuda:0` y la generación congelada.

## Guardas y contrato de cierre

- `scripts/run_dq_q1_diagnostic.py` es una ruta separada. Reusa el preflight
  oficial, StageLease, el aislamiento de systemd/cgroup y el contrato DQ53.
  No cambia DQ56 v4, StageLease, swap ni parámetros globales. DQ56 v4 es
  código del proyecto; si la operación está sujeta a una política externa
  que exige exactamente su monitor, esta ruta no debe lanzarse.
- El cgroup debe confirmar `MemoryMax=32 GiB` antes de abrir el gate.
  Se exige `MemAvailable ≥60 GiB`. Timeout de 300 s por operación, con
  TERM/KILL limitados al cgroup identificado. Se comprueba exclusión antes
  y durante el worker. Se registra PSI global/local, memoria, reclaim,
  swap y eventos/OOM. No se admite una nueva ejecución de la operación.
- La variante diagnóstica admite como **único aviso** un pulso global de
  hasta 5.000 µs y 0,50 % del intervalo observado, con como máximo una
  página de swap-out y sin corroboración local, reclaim, swap-in ni OOM.
  La siguiente muestra debe ser limpia y llegar en ≤3 s. Repetición,
  presión local, PSI `avg10 ≥0,10 %`, otras señales críticas o pérdida de
  telemetría detienen el worker. Un pico superior al tope no se difiere.
- Se exige postflight independiente: worker terminado, cgroup retirado,
  CUDA libre y muestras conformes. DQ53 produce el mismo terminal y
  recibo que valida FastAPI; la evidencia identifica aparte el monitor
  diagnóstico y su hash. Si no hay prueba de liberación, StageLease se
  conserva hasta reconciliar, sin relanzar ni borrar manualmente el lease.
- Riesgos residuales: el cgroup no limita toda la memoria unificada y el
  lease no impide procesos ajenos. Hay un intervalo entre sondas; un
  pulso admitido puede preceder presión real. El preflight en reposo no
  demuestra que la transferencia completa sea viable.

## Operación sellada y preflight

Operación `81d263b4-0256-4c32-a2eb-11075271fd01`, reemitida desde el cierre
acreditado de `ef177d66-0e90-4ade-a31c-133d5423205c`. Mismo E0, ranking y
panel: solo cambió el ID en `expected`; el contexto es idéntico. Plan
privado en `.runtime/dq-integrated-e0/dialoguevpr-q1-81d263b4-0256-4c32-a2eb-11075271fd01/packet/plan.pending.json`.

| Artefacto | SHA-256 |
| --- | --- |
| Plan | `c966b72b4ef60d45fa178ff77c9879f5445391883373b26128793ac1693f1fa9` |
| Operación | `3ce88ab9de4349c55f3bf60a003bdc448dae180ded075007846ca21b203916b1` |
| Lanzador | `f584fe92485308d4e3e6e4801529d8f4451eb99e71dce60a71baeaed7c5dab48` |
| Worker | `9f428eb0eaa76516a7db88147f23d5b736c742c26aa0e4c2338cc36b1cbd772e` |
| Implementación del runtime | `4472b1d4de1548354c736ace020a676f4a9bfedc341afd46148c3091df413713` |
| `preflight.diagnostic.json` | `c0e80cdd1cbcb66cc9f01eac1478f04787890db7b9223cb390ca87ff3fbb64ee` |

**22 pruebas CPU dirigidas**: exclusión y liberación de StageLease, timeout,
señales aisladas y repetidas, presión local, reclaim, swap, OOM, fallo
al verificar el límite y rechazo de recibo alterado por FastAPI. Se comprobó
también el límite efectivo en un cgroup efímero de CPU, sin modelo.

Preflight oficial ampliado conforme el 23 de noviembre de 2026 a las
10:20 UTC: cinco muestras, 90,75 GiB de `MemAvailable` mínimo, PSI `avg10`
0,00 %, sin deltas bloqueantes, sin CUDA ni modelos residentes en Ollama.
StageLease libre, sin claim, autorización, worker ni cgroup de Q1.

## Comando solo después de la autorización explícita del propietario

Tras recibir la aprobación explícita, registrar su procedencia y crear
`approval.owner.json` canónico para este plan, con contrato
`atlas-dq53-operator-approval-v1`, modo `real`, `maximum_launches: 1`,
`approved: true`, ambos hashes de operación y plan de arriba y caducidad
UTC. Usar el SHA-256 registrado al sellar esa aprobación. La autorización
de esta operación ya se consumió; el comando se conserva solo como evidencia.

```bash
cd /tmp/opencode/tfg-integrated-app
MAIN=$(git worktree list --porcelain | awk 'NR == 1 { print $2 }')
Q1="$MAIN/.runtime/dq-integrated-e0/dialoguevpr-q1-81d263b4-0256-4c32-a2eb-11075271fd01"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -B \
  -m scripts.run_dq_q1_diagnostic run-authorized \
  --package "$Q1" --api-port 18779 \
  --authorization "$Q1/approval.owner.json" \
  --approved-sha256 "${Q1_APPROVAL_SHA256:?falta el SHA sellado de la aprobación}"
```

El lanzador repite el preflight antes de reclamar. Si hay STOP o fallo,
conservar traza y postflight sin retry. Si se obtiene una pregunta nativa
válida y relevante para el panel, importar el terminal y presentar Q1 en
FastAPI/MapLibre. Esperar la respuesta humana antes de acumular la
descripción, actualizar la interpretación y CT2L, y plantear Q2. Repetir
esa actualización tras la última respuesta aunque no se genere otra
pregunta (máximo tres).

## Resultado de la única ejecución autorizada (23 de noviembre de 2026)

Se verificó el SHA-256 de los cuatro shards y de los artefactos del plan;
la autorización canónica quedó vinculada al claim de StageLease. Preflight
inmediato: 90,53 GiB disponibles y PSI `avg10` 0,00 %; comprobación interna
antes del claim: 90,65 GiB y 0,00 %. Se invocó `run-authorized` una vez.

Los **729/729 pesos BF16** mapeados se verificaron en CPU. Durante la
transferencia, el pulso global de +1.173/+1.169 µs a los 18,58 s se marcó
como aviso y la siguiente muestra fue estable. El segundo pulso global
(+1.740 µs `some` / +1.692 µs `full` en 1,027 s) agotó el aviso único y
causó `host_psi_stall_repeated` a los **102,86 s desde la primera muestra**.
No es una duración de carga completa. No se observó swap, reclaim directo,
OOM ni presión local; PSI `avg10` global/local máximo de 0,00 %. Mínimo de
`MemAvailable`: 71,14 GiB; máximo muestreado del cgroup: 5,14 GiB (no es
memoria CUDA ni el consumo total unificado). No terminó la transferencia,
no empezó la generación y no hay Q1 ni tiempo de generación.

Postflight conforme: worker terminado por SIGTERM, cgroup retirado, cero
procesos CUDA, 90,46 GiB disponibles y PSI `avg10` 0,00 %. StageLease libre
con recibo. FastAPI aplicó `STOPPED_MEMORY`, conservó el ranking y el panel,
y no quedó esperando respuesta humana. Sin reintento ni nueva operación.
En el directorio privado de la operación quedan `dq56-control/monitor.jsonl`
(SHA-256 `1145efa8138c797fdf9240958d9a3f574220da9874a1cad286fdfced0a453f19`),
`state/` con el postflight y `fastapi.consume.json`.

## Lectura focalizada y alternativa propuesta

La traza sellada contiene 102 muestras y solo dos incrementos de PSI
global, separados por **84,28 s**. `some` y `full` se solapan: no se suman.

| Señal | Primer pulso | Segundo pulso |
| --- | ---: | ---: |
| Desde la primera muestra | 18,58 s | 102,86 s |
| PSI `some` / `full` | +1.173 / +1.169 µs | +1.740 / +1.692 µs |
| `some` sobre el intervalo de muestreo | 0,114 % | 0,169 % |
| `MemAvailable` antes → después | 87,76 → 86,54 GiB | 74,49 → 72,94 GiB |
| Cgroup antes → después | 1,56 → 1,72 GiB | 1,22 → 1,38 GiB |

El log acota ambos pulsos al tramo de `model.to(cuda:0, non_blocking=False)`
sin confirmación de fin. Es coincidencia con una **fase**, no con una
copia o asignación identificada: no hay marcas por tensor ni contadores
del allocator o del driver alineados con las muestras. Sin deltas de swap,
reclaim directo, OOM ni presión local. El mínimo de **71,14 GiB** se observó
antes del STOP, en una muestra estable: **19,65 GiB** menos que al inicio,
aunque no cruzó el mínimo del supervisor. El cgroup no contabiliza toda la
memoria unificada, y no cabe asignar la diferencia directamente a CUDA.

La primera confirmación fue limpia en 1,03 s; el aviso quedó gastado para
toda la operación. El segundo pulso confirma repetición bajo esa regla,
no presión sostenida ni agotamiento demostrado. La causa observada de
interrupción fue la supervisión, no un error de transferencia. La traza
termina en el STOP: no se sabe si el host habría seguido estable.

En H27, el mismo checkpoint y stack cargaron directamente con
`from_pretrained(device_map={"": "cuda:0"})` en **93,815 s** y generaron en
**42,462 s**. Pico reservado por PyTorch CUDA: **16,96 GiB**, no un total
físico del host. No hubo telemetría continua comparable ni la regla de
pulsos actual. H27 prueba que esa ruta funcionó, no que no hubiera pulsos
ni que supere hoy las guardas. Los 102,86 s de Q1 no son tiempo de carga.

### Única alternativa: carga directa de H27 bajo las guardas vigentes

Recuperar la ruta soportada ya presente en el backend: que Transformers
coloque los pesos de los shards directamente en `cuda:0`, en vez de cargar
todo el modelo en CPU y moverlo luego con `.to()`. Cambiar solo la selección
de carga del worker, ligada al nuevo plan, sin alterar BF16, SDPA, safetensors,
checkpoint, versiones, generación, identidad de sesión ni `--host-monitor`.
No tocar internals ni añadir excepciones por variables de entorno. Mantener
lanzador, StageLease, aislamiento, cgroup de 32 GiB, margen de host de 60 GiB,
timeout de 300 s, STOP críticos y postflight con recibo para FastAPI.

**Riesgo:** el mapa CUDA reactiva el warmup del allocator antes del primer
shard y puede causar un nuevo STOP. Los 15,45 GiB estimados anteriormente
fueron una simulación, no un pico medido. Se recomienda esta vía por ser
la de menor cambio con éxito histórico, no porque elimine la causa de los
pulsos. Si el preflight falla o hay STOP, no continuar ni relajar guardas.

**Falta antes de lanzar:**

1. Autorizar preparar el cambio del worker. Pruebas CPU dirigidas: comprobar
   selección del mapa CUDA sin `.to()` global y sin cambios en las entradas
   o configuración congelada; verificar valores y dtype con una fixture
   safetensors y las cabeceras/hashes de los 729 pesos; rechazar un paquete
   o código divergente. El placement CUDA real solo se comprueba en GB10.
2. Reemitir desde el cierre acreditado, conservar E0, ranking y panel, y
   sellar el nuevo ID, SHA-256 del plan y hashes del worker y dependencias.
   Pedir autorización explícita para **ese ID y hash**, una sola ejecución;
   no reutilizar la aprobación consumida. Repetir el preflight oficial.
3. Ejecutar una vez y registrar tiempos de fase con reloj monotónico y
   memoria PyTorch al terminar la carga, por separado de host y cgroup.
   Exigir placement CUDA/BF16 y cierre acreditado antes de aceptar el
   resultado. Si hay Q1, revisar su relevancia sobre el panel y distinguir
   la pregunta nativa de la activación del diálogo en español, que exige
   traducción supervisada y revisión por separado en el contrato actual.

En el momento de esta revisión, la alternativa era una propuesta. Si no
se aprueba la prueba o se detiene, conservar E0/CT2L y documentar H27 como
validación histórica de una generación. DialogueVPR de esta sesión queda
bloqueado antes de Q1, fuera de cualquier métrica de mejora por diálogo.

## Carga directa H27 sellada para Q1 — sin autorización de ejecución

La selección explícita `h27_direct_cuda` está en `packet/prior-run.json`,
cuyo hash enlazan el plan y el contrato nativo del worker. Se acepta solo
para Q1 real diagnóstica E0 con `--host-monitor` y su sello de operación.
El worker la registra antes de cargar. Usa el `from_pretrained` existente
con `device_map={"": "cuda:0"}`, BF16, SDPA, safetensors, carga local y
`low_cpu_mem_usage=True`. No pasa por el modelo CPU seguido de `.to()` ni
fuerza el selector secuencial en esta variante; las demás rutas conservan
su comportamiento. No se reordena el índice ni se altera el contenido de
los shards; no se presume el orden físico de las copias concurrentes.
El lanzador solo añade el selector en preparación y valida el sello; la
política, DQ56 v4, StageLease y la supervisión no cambian.

En CPU: **9 pruebas dirigidas** sobre selección y mapa efectivo simulado,
identidad de pesos/configuración con una fixture safetensors en shards,
rechazo de sellos alterados y postflight/recibo compatible con FastAPI.
El runtime y su normalización coinciden byte a byte con H27. Los cuatro
shards coinciden con su SHA-256 oficial y las **729 cabeceras BF16** con
el índice. El `--validate-only` del paquete real confirmó la variante,
sin modelo, CUDA ni generación. El preflight oficial ampliado pasó a las
11:09 UTC: **90,30 GiB** de `MemAvailable` mínimo, PSI `avg10` **0,00 %**,
sin contadores bloqueantes, CUDA ajena ni modelos en Ollama; cgroup CPU
efímero con límite de **32 GiB** verificado. StageLease libre, sin claim,
aprobación, worker de inferencia ni salida. E0, CT2L y panel idénticos.

Operación `5a83a914-bfdb-434d-8f91-630f5c3962de`, reemitida desde el
cierre acreditado de `81d263b4-0256-4c32-a2eb-11075271fd01`.

| Artefacto | SHA-256 |
| --- | --- |
| Plan | `8112e619d08d8248147ed39aa15f563a97385b8d3b66f191964b8abe2dcefa2f` |
| Operación | `d09047601bbbac433e23e7dd1858122e20fc1b18e4e0bc237c389ddcf4bce530` |
| Selector (`prior-run.json`) | `888ae9414e84df7160a1ee4bfc6496b4e1c6cdd29832b484443a38190a296b78` |
| Worker | `bcd99c52e964723ca3fee0ee630447768706b64fd5fc625f504c8747589e6ce6` |
| Lanzador | `690e1bb4f89b70958e79f45818967b4e67185c3b4f0b83f829edb6520023e657` |
| Runtime (igual a H27) | `bffe0d9b7d5b54db56e45a24feacc3138308346004223affc10242a135eb37c0` |
| Implementación del runtime (sin cambios) | `4472b1d4de1548354c736ace020a676f4a9bfedc341afd46148c3091df413713` |
| `preflight.diagnostic.json` | `cad71a51ffc927829cc7c349edec0e63ef964988947c1dde82462238323b7854` |
| `worker.validate-only.json` | `4b8aaedfac8980c9f1a227d00d1da2da75ad13c5d8140b460d1dc27d74b6f064` |

Solo tras la aprobación explícita del propietario para ese ID y hash:
materializar `approval.owner.json`, registrar su hash y repetir el preflight
inmediato. No ejecutar si falla. Comando de la única Q1:

```bash
cd /tmp/opencode/tfg-integrated-app
MAIN=$(git worktree list --porcelain | awk 'NR == 1 { print $2 }')
Q1="$MAIN/.runtime/dq-integrated-e0/dialoguevpr-q1-5a83a914-bfdb-434d-8f91-630f5c3962de"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -B \
  -m scripts.run_dq_q1_diagnostic run-authorized \
  --package "$Q1" --api-port 18779 \
  --authorization "$Q1/approval.owner.json" \
  --approved-sha256 "${Q1_APPROVAL_SHA256:?falta el SHA sellado de la aprobación}"
```

El warmup de CUDA se reactiva y puede provocar otro STOP; las pruebas CPU
no acreditan el placement real ni el margen bajo carga. Ante fallo, conservar
traza y cierre, sin reintentos, nuevas estrategias ni cambios de umbrales.

## Resultado de la única Q1 con carga directa H27

Se ejecutó una vez `run-authorized` para `5a83a914-bfdb-434d-8f91-630f5c3962de`.
El preflight inmediato pasó con 89,80 GiB de `MemAvailable` y PSI `avg10`
0,00 %. La autorización queda consumida en el claim de StageLease.

- `h27_direct_cuda` se detuvo en `from_pretrained`: el último progreso
  visible fue **206/729 tensores**, a **1 min 03 s** en la barra de carga.
  No terminó la carga ni comenzó la generación; no hay Q1.
- STOP `host_psi_with_global_direct_reclaim` a **76,14 s desde la primera
  muestra** (76 muestras). En 1,031 s: **+117.494 µs `some` / +117.222 µs
  `full`**, con **32 páginas escaneadas y 32 recuperadas** por reclaim
  directo global. Un aviso previo de +9/+9 µs había confirmado estabilidad
  en la muestra siguiente; el STOP no fue por consumir el aviso único.
  No hubo swap, OOM ni presión local observados. PSI `avg10` global/local
  durante las muestras de ejecución: 0,00 %. No se atribuye la causa global
  a una copia CUDA concreta.
- `MemAvailable` mínimo de **64,41 GiB** y máximo muestreado del cgroup
  de **9,98 GiB** durante la operación. No son un pico físico de memoria
  unificada ni incluyen una carga completa.
- El postflight inicial registró al worker terminado y cero procesos CUDA,
  pero **no liberó StageLease** porque PSI `avg10` alcanzó **0,90 %**.
  La reconciliación del mismo cierre, sin ejecutar el modelo, acreditó
  retirada del cgroup, cero procesos CUDA, **90,88 GiB** disponibles y PSI
  `avg10` **0,02 %**. StageLease quedó libre con recibo verificable.
- FastAPI aplicó `STOPPED_MEMORY`; conservó E0, ranking y panel. No se
  publicó pregunta ni se espera una respuesta humana. No hubo reintento,
  cambio de guardas ni reemisión posterior.

En el directorio privado se conservan `dq56-control/monitor.jsonl`
(SHA-256 `2d3db66c298bc9bd242bd3a6b3573a2c1f9e7d895a44c935e0e047c2b32dbd76`),
la decisión original, `recovery-release.json` y `fastapi.consume.json`.
