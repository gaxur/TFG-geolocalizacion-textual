# Intervención única de custodia para la PGX

**Estado al 1 de diciembre de 2026.** Paquete administrativo preparado para
revisión y autorización expresa. La acreditación exige ejecutar su aceptación
desde los servicios instalados. Ambos servicios arrancan en modo de custodia.
Centro sigue pendiente del recibo efectivo y de un alcance ejecutable sucesor.
[Manifiesto administrativo](../config/pgx_custody_administrative_scope.json) ·
[Inventario](../config/pgx_custody/inventory.json).

## Identidades, directorios y servicios

| Identidad | Lectura prevista | Escritura y recursos de host |
|---|---|---|
| `atlas-custody` | Referencia evaluadora de Centro, procedencia, original fotográfico archivado y sello E0 en su bóveda 0700. | `/srv/atlas-tfg/atlas-custody/results`. Identidad primaria propia. |
| `atlas-observer` | Dossier literal Centro, vista JPEG sanitizada, configuración y buzón de permisos. | Su caché y el socket `/srv/atlas-tfg/observer-ipc/observer.sock` 0660. Cuenta y credenciales operativas quedan para la acreditación previa al primer diálogo. |
| `atlas-runner` | Descripción y exclusión proyectadas, transporte Unix de observador y supervisor. Los resultados operativos se publicarían en un buzón de solo lectura para el runner. | Resultados propios. Grupo primario propio más `atlas-observer-ipc` y `atlas-supervisor-ipc`. |
| Supervisor `dataai` | Código sellado, registro root, cgroup v2, contadores del host y StageLease existente. | Despacho privado y socket `/srv/atlas-tfg/supervisor-ipc/supervisor.sock` 0660. Usa el Docker **ya accesible** al operador para telemetría y su bus systemd de usuario para el watchdog. |
| Worker DQ56 | Entradas de solo lectura, raíz privada y registro del cgroup propio. Un UID interno 0 mapeado a 1000, capacidades cero y `NoNewPrivs`. | Salida privada ligada al SHA de la sonda y temporales de su namespace. Los nodos NVIDIA se comprueban por metadatos desde el host. |
| Administrador | Manifiesto, comprobaciones previas, fuentes de Centro y diario. | Aprovisionamiento, registro root, unidades, aceptación y reversión. Conserva el recibo root. |

El inventario detalla las rutas de origen y destino, resolución de alias,
permisos, propietarios, identidades, modo de acceso, huellas y dependencias.
Agrupa las copias pequeñas de custodia, las referencias estáticas de los perfiles
operativos y los recursos que se materializan por operación. Las rutas de control
de credenciales se comprueban por metadatos en el host y mediante apertura
denegada en los roles. El paquete omite su contenido y también el de los activos
de campaña. Una copia controlada de la fotografía original de Centro queda
en la bóveda y funciona como control positivo de custodia.

Se instalan dos unidades estáticas, `atlas-tfg-observer.service` y
`atlas-tfg-supervisor.service`. El paquete arranca las dos durante la ventana.
El número de servicios habilitados para el arranque es **cero**. Los dos
endpoints Unix los crean sus procesos y verifican al interlocutor con
`SO_PEERCRED`. Custodio y runner se prueban en dos unidades transitorias
del sistema. El supervisor usa una unidad transitoria propia del gestor de
UID 1000 para el watchdog. El registro de custodia es root y solo contiene
vectores de prueba ligados a la huella administrativa.

La frontera de confianza incluye al operador `dataai` y al administrador.
Las unidades limitan la vista del árbol personal. El supervisor conserva la
telemetría del host bajo los permisos que ya tenía el operador. Los tres
usuarios nuevos carecen de membresía en Docker y sudo. El bootstrap DQ56
deniega Docker y el bus desde la vista del worker. La aceptación comprueba
estas propiedades en cada contexto aplicable.

## Inventario por perfil y montaje de operaciones

| Perfil | Recursos ya identificados | Vinculación por operación |
|---|---|---|
| Qwen textual, GB10 BF16 | Qwen3-8B original, cinco shards, tokenizer, manifiesto integral, lock y entorno independiente, puerto PGX y guardas. | Literal E0 o estado y respuesta admitida, plan y permiso propios, gate y prueba de titularidad. |
| CrossText2Loc, GB10 FP32 con TF32 cuBLAS permitido | Checkpoint original, CLIP, entorno y cargador calificados, perfil, catálogo, configuración por región, matrices y listas de IDs, manifiestos cartográficos y visuales. | Consulta inglesa y terminal Qwen, orden y huella de matriz. La referencia E3 permanece fuera del worker. |
| DQ-Pilot, GB10 BF16 | Snapshot original e índice de shards, procesador, tokenizer, entorno DQ56 y puertos de pregunta. | Ranking admitido, historial compacto, configuración de ronda, 9–10 vistas aprobadas, paquete nativo y autorización. |
| Observador simulado | Python del sistema y su Pillow, código mínimo, identificación del dossier y vista sanitizada de Centro. | Transporte de custodia ahora. Para la trayectoria, identidad y cuota acreditadas, un permiso por pregunta sellada y el recibo de una llamada. |
| Supervisor | Bootstrap, código de despacho y dependencias de las guardas. StageLease compartido, gestor del operador y telemetría existente. | El montaje privado del worker contiene exclusivamente archivos sellados por operación y los pseudoarchivos y temporales requeridos por el bootstrap. |
| Ejecutor factorial | Descripción, exclusión, índice y 64 JPEG auditados, contratos de trayectoria, catálogo y fuente factorial identificada. | Recibos de sus padres, resultados publicados tras liberar recursos, destino de checkpoints y enlaces a los dos sockets PGX. |

Los checkpoints, matrices y archivos cartográficos grandes se referencian
en origen. El instalador solo copia los archivos pequeños explícitos del
inventario. El montaje DQ56 conserva los segmentos de sistema del bootstrap
acreditado, el cgroup de la propia operación y una salida privada. El cierre
operativo debe expandir los RECORD de los entornos y crear montajes de archivo
con orígenes resueltos, incluida la ruta lógica del manifiesto visual CT2L.
Los campos dependientes de sesiones, respuestas, rankings y paneles se fijan
cuando sus operaciones padre producen evidencia admitida.

F5.3 híbrido conserva GB10 para el selector y CPU para la extracción
determinista, verificación OSM y agrupamiento. Requiere menús elegibles,
citas literales, gramática y presupuesto sellados. El VLM conserva
Qwen3-VL-8B en GB10 BF16 y exige handoff postdiálogo, reserva Top-50,
claims y fotos elegibles. Los dos perfiles pueden usar el mismo contrato
de registro, StageLease, recepciones y montaje por archivo. Su calificación
sigue el ROADMAP y el paquete administrativo les asigna cero operaciones.

## Comprobación y aplicación de la intervención

Como usuario ordinario, desde la raíz del proyecto, usar la huella exacta
autorizada por el titular. `preflight` coteja NSS, systemd, rutas, StageLease,
orígenes y permisos de las muestras, el entorno CPU y el readback HTTP de 8080.
`export` crea una copia local pequeña de los archivos sellados.

```bash
: "${PGX_ADMIN_SHA:?Huella del manifiesto administrativo}"
project=$PWD
staged="$project/.runtime/pgx-custody-release-$PGX_ADMIN_SHA"
/usr/bin/python3 -IB scripts/pgx_admin_custody.py preflight --sha256 "$PGX_ADMIN_SHA"
/usr/bin/python3 -IB scripts/pgx_admin_custody.py export --sha256 "$PGX_ADMIN_SHA" --destination "$staged"
```

Tras autorización expresa, el bloque administrativo crea una carpeta dedicada
de root, copia el paquete y vuelve a cotejar el manifiesto y el instalador antes
de ejecutar. `install` vuelve a cotejar todos los archivos y fuentes. Crea
cuentas y grupos dedicados, los dos árboles, configuración y unidades, ejecuta
`daemon-reload`, arranca los servicios y acredita su aceptación. El alcance del
permiso incluye el registro y las pruebas de este bloque.

```bash
admin_release="/root/atlas-pgx-$PGX_ADMIN_SHA"
sudo /usr/bin/test ! -e "$admin_release"
sudo /usr/bin/mkdir -m 0700 -- "$admin_release"
sudo /usr/bin/cp -R -- "$staged/." "$admin_release/"
sudo /usr/bin/bash -s -- "$admin_release" "$project" "$PGX_ADMIN_SHA" <<'PGX_ROOT'
set -eu
release=$1
project=$2
approved=$3
manifest="$release/config/pgx_custody_administrative_scope.json"
printf '%s  %s\n' "$approved" "$manifest" | /usr/bin/sha256sum --strict -c -
/usr/bin/python3 -IB - "$release" <<'PY'
from hashlib import sha256
import json
from pathlib import Path
import sys
release = Path(sys.argv[1])
code = "scripts/pgx_admin_custody.py"
scope = json.loads((release / "config/pgx_custody_administrative_scope.json").read_bytes())
if sha256((release / code).read_bytes()).hexdigest() != scope["code_sha256"][code]:
    raise SystemExit("Instalador divergente")
PY
/usr/bin/python3 -IB "$release/scripts/pgx_admin_custody.py" install \
  --release "$release" --source "$project" --sha256 "$approved"
PGX_ROOT
```

Se crean tres cuentas de servicio, sus grupos primarios, dos grupos IPC,
dos archivos de unidad y contenidos expresos bajo `/srv/atlas-tfg` y
`/opt/atlas-tfg`. La base NSS local se actualiza al aprovisionar las
identidades. PID 1 recarga sus unidades para reconocer los dos nombres
dedicados. Las unidades transitorias consumen CPU y memoria acotadas,
con cero contextos CUDA de la sonda. Los únicos objetos del proyecto
reutilizados directamente son las fuentes de lectura y el lock de
StageLease. La aceptación toma el lock brevemente y exige que carezca
de titular. El frontend 8080 se comprueba por HTTP en loopback y
comparación de su huella. El impacto potencial es una espera breve
para lanzadores que compiten por StageLease durante la prueba del
watchdog y el uso de CPU, caché y disco de los artefactos indicados.
[Instalador](../scripts/pgx_admin_custody.py) ·
[Unidad observador](../config/pgx_custody/atlas-tfg-observer.service) ·
[Unidad supervisor](../config/pgx_custody/atlas-tfg-supervisor.service).

## Aceptación efectiva sin inferencia

1. **Existencia y acceso.** El administrador constata que cada control
   positivo o negativo existe antes de arrancar la prueba. Custodio,
   observador y runner abren sus archivos permitidos y prueban la
   escritura en su destino propio. La sonda comprueba denegaciones sobre
   los controles privados, GT de desarrollo, foto original y credenciales
   ajenas. Para observador incluye el ranking y los cosenos E3.
2. **Supervisor y transporte.** La unidad acredita capacidades cero,
   `NoNewPrivs`, UID, cgroup, montaje y telemetría disponible.
   El runner prueba autenticación mutua, peticiones ajenas al contrato,
   un permiso alterado, uno vencido, una reserva consumida y el veto
   de perfil nativo. Un UID ajeno conecta a ambos endpoints y obtiene
   cierre sin trama. La reentrega de la sonda válida recupera el mismo
   terminal y el mismo recibo.
3. **Worker supervisado.** El despacho real lanza el bootstrap DQ56
   con un manifiesto de prueba sin GPU ni entrypoint de inferencia.
   Acredita PID, namespace, UID mapeado, entradas de solo lectura,
   denegaciones, filtros de sockets y escritura en la salida privada.
   El supervisor coteja los hashes de terminal y liberación tras
   recoger el PID.
4. **StageLease, MemoryGuard y watchdog.** El supervisor obtiene el
   lock real, verifica el veto a una segunda apertura y conserva
   intacto el titular. MemoryGuard evalúa muestras del cgroup de la
   sonda con las guardas archivadas. Un control de umbral prueba el
   rechazo sin causar presión. El gestor del operador detiene el
   proceso CPU por timeout y se comprueba la retirada de su cgroup
   y PID.
5. **Recibo.** `/srv/atlas-tfg/audit/effective-custody.json` se escribe
   únicamente tras pasar las comprobaciones y cotejar el readback de
   8080. Incluye la huella administrativa, evidencias por rol,
   trazabilidad de la liberación y cero inferencias.

La aceptación ejecutable queda integrada en `install`. Los contextos de
montaje nativo y los paquetes ligados a operaciones reales se cotejarán al
sellar el sucesor. El estado actual conserva los resultados offline y los
dos montajes descartables como evidencia histórica.
[Sonda de aceptación](../scripts/pgx_accept_custody.py) ·
[Sonda de montaje](../scripts/audit_pgx_custody_mount.py).

## Reversión

La reversión usa el diario root de esta intervención. Verifica identidad
de cada objeto y, para las unidades, la huella. Detiene solo las unidades
dedicadas registradas, pide ausencia de procesos de las cuentas creadas,
archiva los dos árboles y unidades en directorios root 0700 del mismo
filesystem y retira las identidades registradas. El expediente científico
original, los recibos y los resultados de aceptación archivados se
conservan. La reversión coteja otra vez el cuerpo HTTP de 8080.

```bash
sudo /usr/bin/python3 -IB "$admin_release/scripts/pgx_admin_custody.py" rollback \
  --release "$admin_release" --source "$project" --sha256 "$PGX_ADMIN_SHA"
```

## Centro, autorización compuesta y aclaraciones

El original E0 Centro conserva
`a7f3180798d6bad7b1eb2a96075480031b7df1cdec245a917bcfd29ad89175a8`
y su permiso singular sin consumir. La plantilla sucesora incorpora su
huella exacta y exige ligar recibo de custodia, sesión, vista de montaje,
bootstrap, worker, supervisor, configuración, entrada, pesos, comparador
v2, entorno y plan. El manifiesto de trayectoria compuesto v2 prevé
incluir un E0 efectivo en su ranura inicial. Cuando el alcance nativo
y el montaje estén fijados, el permiso compuesto puede vincular el
sucesor explícitamente y cubrir ese lanzamiento único. El registro nativo
deberá comprobar esa vinculación antes de reservar. La aprobación
administrativa y el permiso histórico quedan independientes.
[Plantilla sucesora](../config/development_centre_e0_successor_template.json) ·
[Alcance de trayectoria v2](../config/development_centre_trajectory_scope_v2.json).

| Variante de aclaración | Contabilización |
|---|---|
| Hasta dos interrogativas ya incluidas en la pregunta DQ sellada | Una inferencia DQ y una llamada del observador para todo el paquete. La respuesta literal puede aportar evidencia conjunta y declarar incógnitas por apartado. |
| Nueva pregunta de DQ tras recibir una respuesta | Una inferencia DQ individual. Si se dirige al observador, otra llamada y otro permiso. |
| Respuesta adicional en otra solicitud | Otra llamada al observador. Una relectura verificada del mismo recibo conserva la misma reserva. |
| Nueva actualización de texto o recuperación | Una operación Qwen o CT2L por separado, con sus respectivas guardas y autorización. |

La primera trayectoria cubre tres rondas con paquetes de aclaración ya
generados. Las reaperturas dentro de una ronda necesitan otro alcance.
El presupuesto v2 mantiene cuatro Qwen, cuatro CT2L, tres DQ, tres
paneles, tres llamadas del observador y un handoff. Se mantienen los
vetos, la recuperación por recibo, los 11 lanzamientos GB10 y las
18 operaciones. [Contrato del observador](../src/tfg_phase0/factorial_observer.py) ·
[Contexto flexible iterativo](../src/tfg_phase0/dq_iterative_context.py).

La puesta en servicio operativa posterior debe resolver dos dependencias
de código. En el arranque con modelos el puerto del supervisor reasigna
`args` a una tupla antes de leer `args.custody_only`. El ejecutor factorial
vigente todavía usa su lanzador ordinario y requiere vincular el despacho
PGX y el observador de sesión. El paquete administrativo usa el modo de
custodia de los servicios y el cliente de aceptación. El ROADMAP recoge
la secuencia posterior y conserva las estimaciones.
[Supervisor](../scripts/pgx_supervisor_service.py) ·
[Ejecutor](../scripts/run_factorial_runtime.py) ·
[ROADMAP](TFG_COMPLETION_ROADMAP.md).

## Integración offline de los tres puertos y del bootstrap

Se preservan el despacho, los adaptadores Qwen, CT2L y DQ-Pilot, 94 pruebas
offline, dos montajes descartables, 99 archivos del expediente y 30 activos
del plan nativo. V2 sigue como comparador operativo, v3 como candidato
offline, Retiro E0 en reserva y sus controles bilingües con etiquetas
separadas. También se preservan el cierre de E3, la calificación CT2L,
los recibos históricos y el sello H38–H61.
Recibo offline (evidencia local) ·
[Calificación CT2L](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification) ·
[Cierre E3](../fases/05_experimentos/Extractor_Evidencias/README.md#docs-f53_e3_operational_closure).
