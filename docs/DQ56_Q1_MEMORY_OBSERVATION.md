# DialogueVPR Q1 — Observación lateral de memoria en GB10

**Observación validada; nueva Q1 sellada y pendiente de autorización.** r4 registró +114 páginas de
reclaim directo global (456 KiB), sin identificar qué proceso lo provocó. El
STOP, los límites y el postflight de DQ56 no se modifican.

## Una sola captura, tres fases

| Fase | Ventana y comprobación |
|---|---|
| Línea base | 20 s antes de iniciar DQ56. Verificar JSONL legible, contador de secuencia creciente, métricas globales presentes y `ENOENT` esperado para la unidad nueva. Si no hay telemetría suficiente o la ventana muestra presión, aplazar el lanzamiento; no sustituye el preflight oficial. |
| Carga | Cada 1 s, desde el preflight vivo hasta el terminal. `zoneinfo` al inicio, aproximadamente cada 5 s y al detectar incremento de reclaim directo. No consultar GPU, ejecutar subprocesos por muestra ni seguir el log en vivo. |
| Postflight y limpieza | Mantener la misma captura durante STOP/salida, postflight oficial y 30 s adicionales. Verificar retirada y recibo oficial o registrar que el permiso quedó retenido. No reconciliar ni reintentar automáticamente. |

El [observador](../scripts/observe_dq56_memory.py) solo lee `/proc` y el cgroup
v2 exacto, consulta `stat` del log nativo, y escribe un JSONL nuevo `0600` fuera
del paquete y el buzón. Sin privilegios adicionales, cambios de cgroup, señales
al worker, StageLease, FastAPI, CUDA ni cambios de aislamiento. Registra UTC y
monotónico, `boot_id`, tamaño de página, `MemAvailable`, reclaim, swap I/O y
OOM del host; páginas libres por nodo/zona y sus marcas de agua; y, en el
cgroup, `memory.current/peak/stat/events/events.local/swap.current/pressure`.
`memory.stat` incluye `anon`, `file` (caché) y contadores de reclaim que el
kernel exponga. PSI global/local incluye `some/full`, promedios y `total`
(µs). PID, `start_ticks`, RSS y fallos por PID se recogen si son legibles
(hasta 16 entradas). El avance exacto se extrae después de `worker.log`; la
captura solo marca cambios de tamaño/mtime, no certifica cuándo ocurrió un paso.

## Comandos futuros (no ejecutar mientras siga el bloqueo)

Usar Bash desde la raíz del worktree integrado, con el mismo usuario de DQ56.
Antes: mecanismo administrativo compatible con r4, nueva operación `expected`
acreditada por FastAPI en `DQ_E0`, paquete nuevo sellado con el preparador
oficial, autorización explícita vigente ligada al nuevo hash (un intento, cero
retries), rutas nuevas de salida y estado, y StageLease canónico libre. El
ranking y panel ya admitidos se conservan. No usar el paquete ni la autorización
de r4. Los siguientes valores debe proporcionarlos el operador; no son valores
por defecto ni autorizaciones:

- `PACKET`, `STATE`, `INBOX`, `AUTHORIZATION`: rutas absolutas al paquete nuevo,
  estado nuevo, buzón oficial y autorización nueva, respectivamente.
- `APPROVED_SHA256`, `API_PORT`: SHA-256 del **documento de autorización**
  canónico, entregado por el operador junto al permiso, y puerto oficial local.
  El documento vincula el hash del plan y de la operación. `DQ56_PYTHON`:
  intérprete histórico de DQ56.
- `CG_PARENT`: slice de usuario confirmada en la identidad de DQ56 (en r4,
  `/user.slice/user-1000.slice/user@1000.service/app.slice`). Confirmar en la
  identidad oficial de la nueva ejecución que la ruta observada coincide.

**Rutas exactas del sello actual** (desde el worktree de integración; no
ejecutar ningún bloque hasta recibir la autorización explícita ligada al plan
`3bdd5053497a2aa715a6d62b5cc26fda460c926362173200d1e74054613fb49d`, con caducidad
no posterior a `2026-11-23T21:22:01Z`). El permiso real aún no existe.

```bash
ROOT=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
RUN="$ROOT/.runtime/dq-integrated-e0"
NEW="$RUN/dialoguevpr-q1-0ff58a85-23ed-4e16-9d61-9ef02db19f92"
PACKET="$NEW/packet"
STATE="$NEW/state"
INBOX="$RUN/inbox"
AUTHORIZATION="$NEW/approval.operator.json"
API_PORT=18779
DQ56_PYTHON=/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python
CG_PARENT=/user.slice/user-1000.slice/user@1000.service/app.slice
: "${APPROVED_SHA256:?SHA-256 de la autorización explícita nueva}"
test -f "$AUTHORIZATION" && (cd "$PACKET" && sha256sum -c SHA256SUMS) || exit 1
python3 -B - "$PACKET" "$AUTHORIZATION" "$APPROVED_SHA256" <<'PY' || exit 1
import json, sys
from datetime import datetime, timezone
from pathlib import Path
from research.dq_pilot53_supervisor import check_authorization
from research.dq_pilot_supervised_visual_v1 import digest

packet, auth_path = map(Path, sys.argv[1:3])
read = lambda path: json.loads(path.read_bytes())
seal, plan = read(packet/'approval.pending.json'), read(packet/'plan.pending.json')['plan']
auth = read(auth_path)
assert seal['plan_sha256'] == digest(plan) == '3bdd5053497a2aa715a6d62b5cc26fda460c926362173200d1e74054613fb49d'
assert datetime.fromisoformat(auth['expires_at']) <= datetime.fromisoformat(seal['expires_at'])
check_authorization(plan, auth, sys.argv[3], now=datetime.now(timezone.utc))
PY
```

**Iniciar observación.** Ejecutar los tres bloques en la misma shell dedicada;
no cerrar la terminal ni envolver DQ56 en un timeout de herramienta corto.

```bash
umask 077
: "${PACKET:?}" "${STATE:?}" "${INBOX:?}" "${AUTHORIZATION:?}"
: "${APPROVED_SHA256:?}" "${API_PORT:?}" "${DQ56_PYTHON:?}" "${CG_PARENT:?}"
EXPECTED="$PACKET/expected.json"
OP_ID=$(python3 -B -c 'import json,sys,uuid; print(uuid.UUID(json.load(open(sys.argv[1]))["operation_id"]))' "$EXPECTED") || exit 1
TARGET=$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["output"])' "$PACKET/host-target.json") || exit 1
CG="$CG_PARENT/atlas-dq56-$OP_ID.service"
test -f /sys/fs/cgroup/cgroup.controllers && test -d "/sys/fs/cgroup$CG_PARENT" &&
  test ! -e "/sys/fs/cgroup$CG" || exit 1
OBS=$(mktemp -d /tmp/opencode/dq56-q1.XXXXXXXX) || exit 1
nice -n 10 python3 -B -m scripts.observe_dq56_memory \
  --period 1 --duration 420 --cgroup "$CG" \
  --progress-log "$(dirname "$TARGET")/dq56-control/worker.log" \
  --output "$OBS/memory.jsonl" 2>"$OBS/observer.stderr" &
observer_pid=$!
sleep 20
kill -0 "$observer_pid" && test -s "$OBS/memory.jsonl" || exit 1
```

**Solo después de validar la línea base, con autorización.** Lanzar sin demoras
para conservar cobertura del postflight. No repetir si DQ56 rechaza la
operación. Si falla solo el observador tras el lanzamiento, registrar la pérdida
de evidencia y dejar que DQ56 complete su propio cierre.

```bash
timeout --foreground --signal=TERM 420s \
  "$DQ56_PYTHON" -B -m scripts.run_dq_pilot56_host run-authorized \
  --expected "$EXPECTED" --packet "$PACKET" --state "$STATE" --inbox "$INBOX" \
  --api-port "$API_PORT" --authorization "$AUTHORIZATION" \
  --approved-sha256 "$APPROVED_SHA256" >"$OBS/supervisor.log" 2>&1
```

**Detener solo el observador** después del cierre oficial y de la cola de 30 s:

```bash
sleep 30
if jobs -pr | grep -Fxq -- "$observer_pid"; then kill -TERM "$observer_pid"; fi
wait "$observer_pid"
```

`143` es normal tras `TERM` deliberado. El JSONL se escribe por línea; en un
corte no se exige `summary` y se descarta solo una última línea incompleta.
Alternativamente, `wait "$observer_pid"` sin `TERM` conserva el resumen al
caducar a los 420 s. Si el cierre oficial excede esa ventana, marcar cobertura
parcial; no detener DQ56 ni modificar su postflight. Conservar logs privados y
anotar el resultado oficial, incluso si no hubo pregunta. Un timeout externo
no acredita cierre: no relanzar ni liberar manualmente StageLease.

## Correlación y límites

- Misma máquina y `boot_id`; unir por `operation_id`, `operation_sha256` e
  identidad oficial de `state/<operation_sha256>/identity.json` (cgroup, PID,
  `invocation_id`). Usar `monotonic_ns` de `monitor.jsonl` y de las muestras de
  postflight en `decision.json`, no el reloj UTC como orden primario. Acotar
  cada delta entre dos lecturas consecutivas; las lecturas de una muestra no
  son atómicas. Los cambios de `worker.log` solo acotan cuándo se vio el avance.
- `unavailable` con `ENOENT` y sin métricas antes/después es ausencia observada,
  no cero ni error de memoria. Si cambia `device/inode`, hay una muestra
  parcial, falta un contador o se pierde la identidad del PID, no calcular
  deltas de esa serie atravesando el hueco. Un cgroup efímero entre dos
  muestras puede no verse; la prueba oficial de retirada sigue siendo DQ56.
- Contrastar deltas de reclaim global y local con anon/file, PSI acumulado,
  swap, OOM y zonas libres/marcas de agua. Un aumento local coincidente apoya
  que el cgroup estuvo implicado, pero no identifica por sí solo qué proceso
  disparó reclaim. Un aumento solo global queda sin atribución: no prueba que
  viniera de otro proceso ni excluye al worker. PSI avg10 a cero no excluye un
  episodio corto; las zonas muestran el estado leído, no un mínimo histórico.

## Reemisión administrativa

El CLI anterior solo admitía `FAILED` con `supervised_dq_pilot_failed` y exigía
que terminal y liberación apuntasen al mismo postflight satisfactorio.
Para `STOPPED_MEMORY`, el [reemisor corregido](../scripts/reissue_dq_q1.py)
verifica por separado el hash del postflight fallido en el terminal y el hash
del postflight reconciliado en el recibo oficial. No modifica ninguno. La
reconciliación debe acreditar la misma ejecución, cinco muestras posteriores
coherentes y conformes con la política vigente, worker terminado, cgroup
retirado y StageLease libre. Sin evidencia suficiente falla de forma cerrada.
Validado con sesiones ficticias y aplicado una sola vez a r4 con autorización
administrativa. El sello y la ejecución siguen pendientes y requieren
autorizaciones independientes.
