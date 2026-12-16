# Guía de actualización y validación del MVP en PGX

Esta guía actualiza el código sin sobrescribir cambios locales, reutiliza los
artefactos ya instalados en PGX y valida el despliegue sin descargar datasets ni
checkpoints. No ejecutes inferencias mientras otra persona o proyecto use la GPU.

## Elección del carril de ejecución para el cierre del TFG

| Carril | Garantías y dependencias | Uso en la recta final |
|---|---|---|
| Atlas protegido | Supervisor, lanzador e inventario instalados. Recepción de permisos en un registro raíz, separación por UID y publicación de proyecciones liberadas. Requiere backend `atlas-runner`, emisor y vinculación de todos los permisos de sesión. | Mantener instalado. Resulta apropiado para un servicio permanente que deba acreditar despachos protegidos como tales. |
| Supervisado simplificado | API privada, StageLease, MemoryGuard, DQ56, trabajadores aislados y cierre auditado. Autoridad local por manifiesto de sesión con operaciones, caducidad, presupuesto y revisiones vinculadas. | Ruta preferida para validar el TFG. Un permiso de sesión puede abarcar sus etapas exactas; el despacho conserva los permisos por operación y sus recibos. |
| Desarrollo previo | Controlador en socket Unix privado y expedientes de desarrollo con consulta, variante, vistas y límites fijados. V08 reales ya completadas con este mecanismo. | Reutilizar para la serie inmediata. Para admitir nuevas consultas humanas, aislar un buzón de entrada y fijar un permiso por sesión que ligue descripción, módulos y presupuesto antes de la primera inferencia. |

Conservar StageLease, DQ56, MemoryGuard, los trabajadores aislados, los
recibos de liberación, el control independiente de las preguntas y la
separación de las referencias. El despliegue humano puede quedar bajo
acceso local autenticado y con respuestas en la interfaz. Ese recorrido
carece de dependencias del observador automatizado. La campaña requiere
un observador independiente y un emisor que vincule pregunta, ronda y
concesión. Un observador remoto exige egreso autorizado, aislamiento,
credencial personal y cuota comprobada. El testigo de desarrollo en un
contenedor sin red sirve para contrastar sesiones con sus propias fuentes.
El comando `run` del factorial vigente exige la configuración protegida
Atlas con CT2L CPU FP32 de cuatro hilos y el observador operativo. Para
usar otro transporte en la campaña, hay que acreditar una implementación
equivalente del emisor, el aislamiento, la conciliación y los recibos y
aprobarla antes de congelar el ejecutor.

Para el primer uso humano, limitar el permiso a una sesión nueva con un
único usuario autorizado, sus tres módulos configurables y el presupuesto
común. Usar el proxy privado en un puerto loopback efímero. Mantener el
corte de 8080 sujeto a la aceptación que corresponda al perfil publicado.
Registrar como desarrollo las ejecuciones del carril supervisado. El
registro de aceptación protegida corresponde a los recibos de Atlas.
[Corte y verificación](#ejecución-y-diagnóstico-de-las-ocho-variantes) ·
[Atlas y publicación](PGX_ACTIVACION_OPERATIVA.md#atlas-operativo-y-reservas-pendientes-del-9-de-diciembre).

### Uso personal puntual con supervisión

**Consulta del parque, 9 de diciembre, V08.** El titular puede abrir la
sesión en PGX o usar el siguiente túnel desde su ordenador. El formulario
precarga su relato y activa DialogueVPR, OSM y VLM. El botón **Buscar en el
mapa** inicia la ejecución. El plazo para comenzar nuevas etapas vence el
10 de diciembre de 2026 a las 02:15:46 CET. La autorización vence a las
02:25:46 CET. El navegador recibe el progreso por SSE y muestra cada
pregunta admitida en la pestaña Conversación. Introduce la respuesta y pulsa
**Continuar** cuando aparezca el turno. Si Qwen detiene una ronda por
fidelidad, el detalle de interpretación permite leer su propuesta y el
tiempo de la etapa. [Abrir la consulta](http://127.0.0.1:32802/?start=ID_LOCAL#dialogue) · [Retomar la sesión iniciada](http://127.0.0.1:32802/?session=ID_LOCAL#dialogue).

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:32802:127.0.0.1:32802 dataai@dataai-pgx
```

En PGX se puede consultar el estado y recuperar el enlace vigente. Si la
pasarela se reabre con otro puerto, sustituye los dos `32802` del túnel
por el puerto impreso. Para retirar la exposición web se puede ejecutar
`cerrar-proxy`. Tras **Finalizar** o **Cancelar** en la interfaz,
`retirar` coteja el estado, los recibos de los workers y sus cgroups
antes de detener las dos unidades de esta consulta.

```bash
cd $TFG_ROOT
atlas_personal="$PWD/.runtime/mvp-general-development/sesion-personal-parque-v08"
bash "$atlas_personal/acceso.sh" estado
bash "$atlas_personal/acceso.sh" abrir
```

```bash
bash "$atlas_personal/acceso.sh" cerrar-proxy
bash "$atlas_personal/acceso.sh" retirar
```

El estado **Revisión supervisada de la pregunta** requiere el dictamen
independiente de Codex en cada intento que llegue a revisión. Al reanudar
la supervisión, el operador obtiene el panel y los literales del intento
pendiente con estos comandos. El evaluador examina exclusivamente la
descripción, el historial y ese panel. Registra `literals` con las
interrogativas literales, `interrogatives` con la novedad, referente,
relación con la principal, español, detalle y justificación de cada una,
y `checks` con los cinco criterios de admisión. Los campos booleanos
reflejan su evaluación individual. El backend comprueba las huellas y lee
el recibo en su sondeo periódico. Si se admite la pregunta, el navegador
habilita el turno del titular. [Criterios](../src/tfg_phase0/dq_recovery_policy.py) · Herramienta de la sesión (evidencia local).

Si el comparador detiene la traducción por falta de cobertura y acredita
la salida y su liberación, el panel **Cotejar traducción** muestra el
original español de esa ronda, las unidades en inglés y la salida íntegra
de Qwen. El titular puede contrastarlos y marcar la casilla de fidelidad.
Solo el botón **Continuar en la rama personal/manual** envía esa decisión,
vinculada al texto y al terminal concretos. Al aceptarse aparece una
sesión con otro UUID y las confirmaciones del titular quedan identificadas
por ronda. La sesión original conserva su cierre. La rama sigue el
desarrollo personal y se excluye de las estadísticas de admisión y de la
campaña. **Ver sesión original** vuelve al expediente inicial, que ofrece
**Retomar mi rama personal**. Las preguntas posteriores conservan la
revisión independiente de DialogueVPR y las responde el titular.
[Volver a la rama tras confirmarla](http://127.0.0.1:32802/?session=ID_LOCAL#dialogue).

```bash
atlas_caso="$atlas_personal/personal-referentes"
atlas_id=$(jq -er .id "$atlas_caso/start-request.json")
atlas_revision=$(mktemp -d "$atlas_personal/revision-pendiente.XXXXXXXX")
PYTHONPATH="$PWD" python3 -B "$atlas_caso/review-question.py" "$atlas_id" \
  --sheet "$atlas_revision/panel.jpg" > "$atlas_revision/literales.json"
```

Con el dictamen real del evaluador guardado en
`$atlas_revision/dictamen.json`, este comando lo liga al intento.

```bash
PYTHONPATH="$PWD" python3 -B "$atlas_caso/review-question.py" "$atlas_id" \
  --review "$atlas_revision/dictamen.json"
```

El titular elige los tres módulos antes de autorizar una consulta nueva.
El operador prepara un único expediente y el permiso fija el UUID, el
literal, los módulos, el presupuesto, la caducidad y las revisiones
independientes. El backend privado conserva StageLease, MemoryGuard y
DQ56. El operador abre esa sesión por el socket Unix y permanece durante
el despacho. La interfaz abre el UUID autorizado y permite responder en
los turnos que superen la revisión. Un cambio de consulta o variante
requiere otra admisión. La V08 supervisada de H27 acreditó las tres
respuestas por Chromium y el Top-10 final por este proxy.

Para escribir la descripción desde el formulario antes del primer POST,
el operador entrega el directorio absoluto del expediente de desarrollo
vigente que acaba de preparar para ese literal y esa variante. Desde PGX:

```bash
set -euo pipefail
cd $TFG_ROOT
read -r -p 'Directorio del expediente autorizado para esta consulta: ' atlas_expediente
atlas_expediente=$(realpath -e -- "$atlas_expediente")
export ATLAS_HYBRID_FRONTEND_DIR="$PWD/.runtime/mvp-general-development/frontend-inicio-supervisado.AHydrOI9"
bash "$atlas_expediente/arrancar.sh" "$atlas_expediente" --solo-controlador
bash scripts/cutover_mvp_hybrid_8080.sh open-supervised "$atlas_expediente"
```

Si el operador ya arrancó ese controlador se ejecuta únicamente el
último comando. Abrir la dirección impresa en el navegador de PGX. El
puerto es efímero. `?start=UUID#dialogue` presenta el formulario con la
identidad autorizada; `?session=UUID#dialogue` recupera la consulta si
ya existe. Pegar el literal admitido, activar los módulos de la variante
y pulsar el botón del formulario. Si la ventana de recursos aún madura,
reintentar el mismo formulario tras el aviso. El backend coteja la
descripción, el UUID, los módulos y el presupuesto antes del despacho.

| Variante | Módulos que activar |
| --- | --- |
| V01 | Ninguno |
| V02 | OSM |
| V03 | VLM |
| V04 | OSM y VLM |
| V05 | DialogueVPR |
| V06 | DialogueVPR y OSM |
| V07 | DialogueVPR y VLM |
| V08 | DialogueVPR, OSM y VLM |

Al alcanzar un estado terminal, pulsar Intro en la terminal que mantiene
el proxy. El operador concilia las liberaciones y cierra su controlador.
Para interrumpir una consulta, usar «Cancelar» y esperar esa conciliación
antes de apagarlo. Cada nuevo literal o combinación recibe su propio
expediente. La interfaz se comprobó iniciando H30 V08 con Chromium por
esta vía y obteniendo HTTP 202. Recibo de inicio (evidencia local).

En la raíz del proyecto y con una sesión ya abierta, asignar
`atlas_hybrid_socket_dir` al directorio privado que contiene `api.sock`
y `atlas_session` al UUID del permiso. El comando usa la build validada,
comprueba la salud y la reanudación SSE, y mantiene el proxy en
`127.0.0.1` hasta cerrar la ventana de supervisión.

```bash
set -euo pipefail
: "${atlas_hybrid_socket_dir:?Directorio privado con api.sock}"
: "${atlas_session:?UUID de la única consulta autorizada}"
export ATLAS_HYBRID_FRONTEND_DIR="$PWD/.runtime/mvp-general-development/estabilizacion-frontend-1209"
./scripts/cutover_mvp_hybrid_8080.sh verify-proxy "$atlas_hybrid_socket_dir" "$atlas_session" -- \
  bash -ec 'printf "%s\n" "$MVP_BASE_URL/?session=$1#dialogue"; read -r atlas_cierre' \
  atlas-consulta-puntual "$atlas_session"
```

Abrir la URL de loopback en el navegador de la misma máquina. Al
terminar, confirmar el estado terminal de la sesión en el navegador y
pulsar Intro en esa terminal. El comando retira el proxy por su ID. Si
se interrumpe la consulta antes del terminal, usar «Cancelar» en la
interfaz o enviar la cancelación por el mismo socket, y esperar la
conciliación antes de cerrar el backend propio.

```bash
curl -fsS --noproxy '*' --max-time 10 --unix-socket "$atlas_hybrid_socket_dir/api.sock" \
  -X POST "http://localhost/api/v1/dialogue/sessions/$atlas_session/cancel" |
  jq -e '{status, stop_code}'
curl -fsS --noproxy '*' --max-time 10 --unix-socket "$atlas_hybrid_socket_dir/api.sock" \
  "http://localhost/api/v1/dialogue/sessions/$atlas_session" | jq '{status, stop_code, operations}'
```

Conservar los recibos de liberación y cerrar el controlador de esta
sesión según su manifiesto. El corte en 8080 tiene su propia aceptación
y reversión. [Prueba de H27](../fases/04_integracion_ia/Frontend/README.md#progreso-y-estados-con-expedientes-reales) ·
Comprobación de salud, SSE y cierre del proxy (evidencia local).

## 1. Comprobar la copia de trabajo de PGX

Usa la ruta real del checkout existente; no des por supuesto el nombre del
directorio:

```bash
PROJECT_ROOT="$HOME/Projects/TFG-geolocalizacion-textual"
cd "$PROJECT_ROOT"
git remote -v
git status --short --branch
git rev-parse --show-toplevel
```

Si `git status` muestra cambios, **no** ejecutes `switch`, `pull`, `reset`,
`clean` ni `stash` automáticamente. Inspecciona y conserva primero los cambios
locales. Copia de seguridad opcional fuera del checkout:

```bash
BACKUP_DIR=$(mktemp -d "$HOME/tfg-worktree-backup.XXXXXX")
git diff --binary > "$BACKUP_DIR/unstaged.patch"
git diff --cached --binary > "$BACKUP_DIR/staged.patch"
git ls-files -z --others --exclude-standard \
  | tar --null -T - -czf "$BACKUP_DIR/untracked.tar.gz"
printf 'Copia local en %s\n' "$BACKUP_DIR"
```

Esta copia no incluye artefactos ignorados (`data/`, `checkpoints/`,
`external/`). Mantén el checkout como está hasta decidir cómo conservar sus
cambios y recursos locales.

## 2. Obtener la rama publicada sin sobrescribir el checkout

En un checkout limpio, o después de resolver conscientemente sus cambios:

```bash
git fetch origin
git ls-remote --heads origin feature/mvp-maplibre-progress-pgx
git switch --track -c feature/mvp-maplibre-progress-pgx \
  origin/feature/mvp-maplibre-progress-pgx
git status --short --branch
git rev-parse HEAD
```

Si la rama local ya existe, comprueba primero que el checkout esté limpio y usa:

```bash
git switch feature/mvp-maplibre-progress-pgx
git merge --ff-only origin/feature/mvp-maplibre-progress-pgx
```

La actualización normal de la rama conserva los archivos ignorados del mismo
checkout; no borres ni reemplaces `data/`, `external/`, `checkpoints/` o `.env`.

## 3. Inventariar dependencias y artefactos locales

El runtime necesita el clon CVG-Text fijado, el checkpoint CrossText2Loc, CLIP,
los dos manifests F1, las selecciones F4, los bundles visuales/embeddings de ambas
galerías y Qwen3-8B. El mapa usa GeoJSON F1 y, para el basemap/extrusión local,
PMTiles con provenance. El PBF F4 y el snapshot F2 solo hacen falta para
regenerar o auditar cartografía; no se requieren para la inferencia online.

Verifica identidades y rutas antes de copiar nada:

```bash
test "$(git -C external/CVG-Text rev-parse HEAD)" = \
  6910d2747a94fbe985309bde60cd4732bcbbf50f
test -f external/CVG-Text/utils.py
test -f checkpoints/CrossText2Loc/long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth
test "$(sha256sum checkpoints/CrossText2Loc/long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth | cut -d' ' -f1)" = \
  d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d
CLIP_WEIGHTS="${MVP_CLIP_CACHE_DIR:-$HOME/.cache/clip}/ViT-L-14-336px.pt"
test -f "$CLIP_WEIGHTS"
test "$(sha256sum "$CLIP_WEIGHTS" | cut -d' ' -f1)" = \
  3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02
test -f "${MVP_QWEN_MODEL_DIR:-$HOME/models/hf/Qwen3-8B-b968826d9c46}/config.json"
test -f "${MVP_QWEN_MODEL_DIR:-$HOME/models/hf/Qwen3-8B-b968826d9c46}/tokenizer.json"
test -f data/processed/catalog/manifest-25m.json
test -f data/processed/catalog/manifest-50m.json
test -f data/processed/map-assets/map-assets.json
test -f data/processed/map-assets/cells-25m.geojson
test -f data/processed/map-assets/cells-50m.geojson
test -f data/processed/map-assets/madrid.pmtiles
test -f data/processed/map-assets/madrid.pmtiles.provenance.json
```

El wrapper `scripts/run_mvp3_stack.sh` comprueba el checkpoint, CLIP, Qwen,
CVG-Text, manifests, bundles visuales y embeddings del runtime antes de arrancar.
Confirma también que la imagen `crosstext2loc-gb10:f511` existe. Si falta una
dependencia, detente y localiza la copia autorizada antes de descargar o
transferir artefactos. No crees directorios vacíos para superar el preflight.

Para transferir desde otro checkout de **la misma PGX**, haz primero un inventario
de origen y destino. Copia solo las rutas verificadas que falten y conserva las
existentes, por ejemplo:

```bash
rsync -a --ignore-existing --info=progress2 \
  "$SOURCE_PROJECT/data/processed/catalog/" \
  "$PROJECT_ROOT/data/processed/catalog/"
```

Repite únicamente para el bundle o directorio concreto que hayas confirmado como
ausente. Comprueba hashes/manifests después de copiar. No transfieras `data/raw`
si no vas a regenerar cartografía, ni pesos/modelos ya instalados. `rsync` de esta
guía no se ejecuta automáticamente.

## 4. Comprobar Docker, GPU y configuración

```bash
docker compose version
docker info --format '{{json .Runtimes}}'
nvidia-smi
docker image inspect crosstext2loc-gb10:f511 \
  --format '{{.Id}} {{.Architecture}} {{.Os}}'
docker compose -f compose.mvp.yaml config --quiet
docker compose -f compose.mvp.yaml ps
```

Comprueba primero los contenedores existentes. Si `atlas-mvp-api` o
`atlas-mvp-frontend` pertenecen a una sesión activa, no los recrees ni detengas;
consulta al responsable de esa sesión antes de actualizar. No ejecutes pruebas de
GPU mientras haya otro trabajo usando la GPU.

La imagen API debe ser compatible con la arquitectura Linux ARM64, el driver y
NVIDIA Container Toolkit de esa PGX. No reutilices una imagen de otra arquitectura
sin comprobarla. El servicio `api` solicita `gpus: all`; no se añaden servicios
auxiliares.

## 5. Arrancar el MVP

El arranque recomendado ejecuta el preflight y construye el frontend:

```bash
MVP_BIND_HOST=127.0.0.1 scripts/run_mvp3_stack.sh
```

Para Compose directo, después de completar las verificaciones anteriores:

```bash
MVP_BIND_HOST=127.0.0.1 docker compose -f compose.mvp.yaml up --build
```

El comando habitual también se conserva cuando las imágenes ya están construidas:

```bash
MVP_BIND_HOST=127.0.0.1 docker compose -f compose.mvp.yaml up
```

El bind local restringe el acceso a PGX. Para acceso desde una LAN de confianza,
configura `MVP_BIND_HOST=0.0.0.0` conscientemente y aplica las reglas de red del
responsable; no publiques el servicio directamente en Internet.

## 6. Healthcheck y PMTiles HTTP Range

En otra terminal de PGX:

```bash
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:8080/api/v1/health/live
curl -fsS http://127.0.0.1:8080/api/v1/health/ready
curl -fsS http://127.0.0.1:8080/api/v1/capabilities
curl -sS -D - -H 'Range: bytes=0-126' -o /dev/null \
  http://127.0.0.1:8080/map-assets/madrid.pmtiles
```

La respuesta Range esperada es `206 Partial Content` y
`Content-Range: bytes 0-126/1961605` para el archive actualmente documentado.
Comprueba el hash local contra el sidecar antes de servirlo:

```bash
test "$(sha256sum data/processed/map-assets/madrid.pmtiles | cut -d' ' -f1)" = \
  b267ebc4bb8de10e0ec0c7e6ba024793cb5ce0bc11dfb951cd6d9fe25541e093
```

No descargues ni regeneres PMTiles si el archive existente pasa sus verificaciones.

## 7. Probar SSE y una consulta real CrossText2Loc

Ejecuta una consulta únicamente cuando el runtime indique readiness y no haya otra
inferencia activa. Este comando abre el SSE primero, espera su evento de conexión
real, y después envía un POST real. La espera breve solo permite establecer HTTP;
no simula etapas ni progreso.

```bash
BASE=http://127.0.0.1:8080
QUERY_ID="pgx-$(date +%s)-$$"
SSE_FILE=$(mktemp)
RESULT_FILE=$(mktemp)
curl --no-buffer --silent --show-error \
  --max-time 600 \
  "$BASE/api/v1/progress/$QUERY_ID" > "$SSE_FILE" &
SSE_PID=$!
trap 'kill "$SSE_PID" 2>/dev/null || true; rm -f "$SSE_FILE" "$RESULT_FILE"' EXIT
for attempt in $(seq 1 50); do
  if grep -q '"event_type":"connected"' "$SSE_FILE"; then break; fi
  sleep 0.1
done
grep -q '"event_type":"connected"' "$SSE_FILE" || {
  echo 'No se estableció el SSE; no se enviará el POST de prueba.' >&2
  exit 1
}
curl -fsS -X POST "$BASE/api/v1/retrievals" \
  -H 'Content-Type: application/json' \
  --data-binary "{\"schema_version\":\"1.0\",\"contract_version\":\"atlas-experimental-retrieval-request-v2\",\"query\":{\"query_id\":\"$QUERY_ID\",\"text\":\"Estoy en una plaza amplia rodeada de edificios.\",\"language\":\"es\"},\"gallery_id\":\"madrid-50m\",\"processing_mode\":\"no_llm\",\"top_k\":10}" \
  > "$RESULT_FILE"
wait "$SSE_PID" || true
cat "$SSE_FILE"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); r=d["retrievals"][0]; assert len(r["results"]) == 10; print("Top-10 válido:",r["gallery_id"],len(r["results"]))' "$RESULT_FILE"
rm -f "$SSE_FILE" "$RESULT_FILE"
trap - EXIT
```

Los eventos deben llevar el `query_id` de esa consulta y secuencias crecientes.
CT2L informa codificación textual/ranking cuando el canal SSE se conecta a
tiempo; sin eventos, el POST aún debe devolver su contrato normal. Los tiempos no
son porcentajes. Cancelar `curl` solo cierra el cliente; no demuestra que la
inferencia haya sido detenida en FastAPI.

## 8. Probar Qwen opcional y revisar el mapa

Comprueba antes que Con LLM esté disponible:

```bash
curl -fsS http://127.0.0.1:8080/api/v1/capabilities \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); print(next(x for x in d["processing_modes"] if x["id"]=="with_llm"))'
```

Solo si está disponible y la GPU está libre, realiza **una** consulta de prueba
usando `processing_mode: "with_llm"`; la transformación Qwen corre antes de
CrossText2Loc. No hay fallback silencioso. El estado SSE debe mostrar Qwen
únicamente cuando el backend confirma su inicio y fin/error.

```bash
QWEN_QUERY_ID="pgx-llm-$(date +%s)-$$"
curl -fsS -X POST http://127.0.0.1:8080/api/v1/retrievals \
  -H 'Content-Type: application/json' \
  --data-binary "{\"schema_version\":\"1.0\",\"contract_version\":\"atlas-experimental-retrieval-request-v2\",\"query\":{\"query_id\":\"$QWEN_QUERY_ID\",\"text\":\"Estoy en una plaza amplia rodeada de edificios.\",\"language\":\"es\"},\"gallery_id\":\"madrid-50m\",\"processing_mode\":\"with_llm\",\"top_k\":10}"
```

Abre `http://127.0.0.1:8080/` en un navegador de PGX. Comprueba que se muestran
10 tarjetas, 10 marcadores, la celda seleccionada sincronizada y el Top-1
destacado. Prueba 3D solo si `capabilities`/mapa declara edificios 3D disponibles:
la extrusión es parcial y usa alturas OSM explícitas, no `building:levels`.
La similitud coseno no es una probabilidad y las celdas no confirman la posición
del observador.

El test completo opcional
`docker compose -f compose.mvp.yaml --profile test run --rm browser-check npm run test:browser:real`
ejecuta varias consultas con los modelos reales y consume GPU. Úsalo solo después
de confirmar que no hay otro proceso activo y con autorización para esa prueba.

## 9. Logs y parada

```bash
docker compose -f compose.mvp.yaml ps
docker compose -f compose.mvp.yaml logs --tail=100 api frontend
```

Cuando la consulta haya terminado y confirmes que estos servicios pertenecen a
esta sesión del MVP, detén únicamente este Compose project:

```bash
docker compose -f compose.mvp.yaml down
```

No uses `down -v`, `docker stop`, `docker rm` ni detengas contenedores por nombre
si no has verificado que son de esta ejecución.

## Estado conocido desde el checkout de desarrollo

La última auditoría local encontró F2, PBF F4, manifests F1, GeoJSON/PMTiles y el
clon CVG-Text fijado. En ese checkout faltaban checkpoint CrossText2Loc, CLIP,
Qwen3-8B y bundles visuales/embeddings; por tanto, no pudo ejecutarse allí una
consulta real. No fue posible autenticar por SSH al host PGX y no se conoce desde
esta sesión si sus artefactos o contenedores están presentes. Verifica esas rutas
en PGX antes de cualquier transferencia; esta guía no inicia descargas.

## 10. Estado PGX y DialogueVPR interactivo

En PGX la rama se mantiene en un worktree separado para preservar los cambios
experimentales locales. Los modelos, catálogos, embeddings y resultados pueden
reutilizarse desde el checkout original mediante rutas absolutas o montajes, sin
duplicar bytes. Los cinco map assets todavía deben transferirse desde Windows.

La UI ya incluye controles DialogueVPR y la API implementa catálogo, validación
byte-exacta de descripciones oficiales, imagen original, respuestas, persistencia
atómica y reanudación. `ATLAS_DIALOGUE_ENABLED` continúa desactivado hasta integrar
y versionar el ejecutor secuencial HXX validado. Véase
[MVP_DIALOGUEVPR.md](../fases/04_integracion_ia/DialogueVPR/README.md#docs-mvp_dialoguevpr).
# Activación del FreeText operacional

La política de producto está deshabilitada por defecto. Para una ejecución
autorizada en PGX:

```bash
ATLAS_FREETEXT_OPERATIONAL_ENABLED=true
MVP_FREETEXT_OPERATIONAL_SESSION_DIR=./runtime/freetext-operational-sessions
ATLAS_QWEN_REQUIRED=false
docker compose -f compose.mvp.yaml up --build
```

`ATLAS_QWEN_REQUIRED=false` evita mantener Qwen residente junto a CT2L. El
servicio FreeText lanza workers secuenciales y aplica los gates existentes antes
de cada carga. Los artefactos host necesarios siguen montados read-only; solo el
directorio de sesiones operativas es writable.

Antes de activar:

1. comprobar snapshot Qwen y revisión;
2. comprobar checkpoint/CLIP/CVG-Text/embeddings;
3. verificar espacio, GPU, Ollama, RAM, PSI y swap;
4. usar un solo worker Uvicorn;
5. conservar `stable-swap-v2` y cero retries;
6. no montar GT o H38-H61 en el contenedor.

La candidata medium provisional no se activa mediante esta variable y requiere
una autorización distinta.

## Publicación acotada del perfil híbrido en 8080

El candidato de interfaz usa la build verificada en Chromium sobre los
cuatro expedientes privados de H33. Los resultados proceden de una
continuación de E0. La lectura actual de 8080 identifica el backend
anterior, con CT2L CUDA, Qwen CPU y VLM CPU. Se comprobó la sintaxis Nginx
de la nueva build con el upstream Unix y los prefijos SSE. El contenedor
histórico se conserva como destino de reversión.
Cuatro comprobaciones de Chromium (evidencia local).

La verificación de solo lectura coteja el contenedor original, su imagen
local, el puerto loopback y las huellas de la nueva build y configuración.

```bash
cd $TFG_ROOT
./scripts/cutover_mvp_hybrid_8080.sh check
```

La comprobación privada recibe ocho UUID distintos en orden V01–V08.
Coteja los perfiles activos, los tres conmutadores, las etapas supervisadas
con liberación acreditada y el Top-10 final. La aceptación exige CT2L
CPU FP32 en la instancia activa y recibos nativos CPU FP32 de cuatro
hilos en cada ronda de cada variante. En V05–V08 exige tres
preguntas respondidas y un mínimo de nueve vistas en cada ronda.
`verify-variants` consulta la instancia por su socket Unix.
`verify-protected-variants` coteja además el perfil protegido y los
recibos Atlas de las ocho variantes. `publish` repite las comprobaciones
protegidas antes del cambio en 8080 y requiere autorización de despliegue.
Los cuatro expedientes de H33 quedan como evidencia previa de visualización.

Para un fallback OSM determinista, la API acredita cero llamadas al
selector, finalización liberada, ajustes nulos y el orden exacto del
Top-50 de entrada. Si OSM cierra la consulta, también coteja su Top-10
publicado. El gate admite ese fallback en la variante que corresponda.
La matriz exige al menos un terminal protegido y liberado del selector
F5.3 y otro de VLM. Las pruebas del corte rechazan un fallback OSM con
una llamada, un ajuste o un orden final divergente.

El build actual y su configuración Nginx se pueden indicar con
`ATLAS_HYBRID_FRONTEND_DIR`. El directorio incluye `build/`,
`nginx-uds.conf` y las huellas en `frontend.sha256`.

### Ejecución y diagnóstico de las ocho variantes

En el socket Unix de la instancia privada con los perfiles reales, iniciar
una variante por vez con un UUID preasignado y un literal de desarrollo.
El envío usa el mismo endpoint interactivo que la interfaz. Responder en
la sesión a cada pregunta admitida. Cumplir las autorizaciones y guardar
los recibos de cada etapa antes de iniciar la siguiente variante. V01–V04
pueden avanzar independientemente del resultado de V05–V08.

```bash
export ATLAS_HYBRID_FRONTEND_DIR="$PWD/.runtime/mvp-general-development/hybrid-accreditation-robustness-20261203/frontend-preparation"
./scripts/cutover_mvp_hybrid_8080.sh start-variant \
  "$atlas_hybrid_socket_dir" V01 "$atlas_v01" "$atlas_development_description"
./scripts/cutover_mvp_hybrid_8080.sh report-variants \
  "$atlas_hybrid_socket_dir" "$atlas_v01" "$atlas_v02" "$atlas_v03" "$atlas_v04" \
  "$atlas_v05" "$atlas_v06" "$atlas_v07" "$atlas_v08"
```

`report-variants` emite una línea JSON por variante. El veredicto distingue
ejecución completa, fallback de evidencia, diálogo parcial, cierre con
el Top-10 anterior, cobertura insuficiente, bloqueo de preflight y fallo
de cómputo. `completed_rounds`, `fallback_stages` y `panel_coverage`
detallan la salida. `uniform_ct2l` verifica los recibos del perfil común.
`verify-variants`, `verify-protected-variants` y `publish` exigen ocho
finalizaciones satisfactorias. La salud HTTP de 8080 y la reproducción
de sesiones históricas tienen sus propios recibos.

El 4 de diciembre, `report-variants` confirmó V01–V04 completadas y
V05–V08 con cierre técnico tras E2. Chromium verificó el cierre móvil de
la nueva continuación de H29 y el ranking y progreso SSE de H26 desde su
ejecución real en escritorio. La API identificó el perfil CT2L CPU FP32
de la instancia privada. Los resultados históricos de V01–V08 conservan
los dispositivos de sus recibos. El 8080 sigue sirviendo el backend de
custodia. Recepción de las ocho variantes (evidencia local) ·
Comprobación de Chromium (evidencia local).

H28 se inició en Chromium con los tres controles activos. Chromium
recuperó su historial y conservó el orden de los diez candidatos del
cierre técnico en escritorio y móvil. La comprobación observó la vista
3D a 48° en ambos tamaños. En escritorio se renderizaron edificios
para ese encuadre. El control previo de móvil confirmó extrusión con
un candidato y zoom 19. El proxy Nginx privado verificó HTML, salud y
replay SSE del cierre de H28. Inicio de H28 (evidencia local) ·
Mapa e historial H28 (evidencia local) ·
Extrusiones en móvil (evidencia local) ·
Proxy privado con H28 (evidencia local).

El alcance acotado posterior probó el perfil común en cuatro consultas
nuevas con diálogo desactivado. V01 publicó diez resultados con recibos
de Qwen GB10 y CT2L CPU FP32 de cuatro hilos. V03 y V04 conservaron E0
en CPU y sendos terminales de VLM detuvieron el refinamiento por MemoryGuard.
V04 acreditó el fallback neutro de OSM antes de la detención visual.
V02 quedó en el preflight previo al claim. Chromium verificó el Top-10
final de V01 en los dos tamaños y, en V04, el aviso de memoria y los
diez resultados conservados de E0.
Se mantienen las ocho sesiones históricas y el requisito de completar
las ocho variantes con sus recibos del perfil común antes del cambio en 8080.
Preselección y presupuesto (evidencia local) ·
Resultados y tiempos (evidencia local) ·
Chromium (evidencia local) ·
Control de publicación (evidencia local).

Utilizar el socket y los ocho UUID ordenados del alcance privado activo.
Los expedientes del 4 de diciembre conservan sus recibos y los sockets
temporales se retiraron durante el cierre. Los archivos de endpoints y
alcance renovados proporcionan los valores del bloque siguiente.
Para probar el mismo Nginx del despliegue, `verify-proxy` usa un puerto
loopback efímero y comprueba el HTML, la salud de la API y SSE de una
sesión ya cerrada. Nginx se ejecuta con el UID del backend para acceder
al socket privado y mantiene el puerto 8080 de custodia durante la
prueba.

```bash
atlas_hybrid_socket_dir=$(dirname "$(jq -er '.uds' "$atlas_candidate_endpoints")")
mapfile -t atlas_variants < <(jq -er '.slots[].id' "$atlas_acceptance_manifest")
export ATLAS_HYBRID_FRONTEND_DIR="$PWD/.runtime/mvp-general-development/hybrid-accreditation-robustness-20261203/frontend-preparation"
bash scripts/cutover_mvp_hybrid_8080.sh verify-proxy "$atlas_hybrid_socket_dir" "${atlas_variants[0]}"
bash scripts/cutover_mvp_hybrid_8080.sh report-variants "$atlas_hybrid_socket_dir" "${atlas_variants[@]}"
```

```bash
./scripts/cutover_mvp_hybrid_8080.sh verify-protected-variants \
  "$atlas_hybrid_socket_dir" "${atlas_variants[@]}"
./scripts/cutover_mvp_hybrid_8080.sh publish \
  "$atlas_hybrid_socket_dir" "${atlas_variants[@]}"
curl --fail --silent --show-error http://127.0.0.1:8080/api/v1/health/ready
curl --fail --silent --show-error http://127.0.0.1:8080/api/v1/dialogue/settings
```

El cambio afecta al contenedor Nginx de 8080 y toma un lock exclusivo
durante la intervención. Un fallo del arranque o de la comprobación
del perfil, o la señal de interrupción, restablece el contenedor inicial.
La reversión coteja su identidad y puerto, verifica la salud HTTP y
retira el proxy candidato identificado por su etiqueta. Puede repetirse
después de restaurar el servicio y funciona con la build candidata ausente.

```bash
./scripts/cutover_mvp_hybrid_8080.sh rollback
```

### Integración posterior del puerto protegido

El arranque interactivo acepta por `ATLAS_INTERACTIVE_PGX_RUNTIME_CONFIG`
la configuración raíz del despacho PGX que usa el factorial. Con esa opción,
Qwen, CT2L y DQ-Pilot esperan los tickets publicados por el custodio desde
la sesión. El runtime debe declarar `"retrieval_profile":
{"device":"CPU","dtype":"float32","threads":4}`. La API comprueba ese perfil
en cada salida liberada. El montaje `ct2l-text` con `"cpu":true` usa el
worker cualificado `qualify_ordinary_ct2l_cpu.py` y deja la lista de
dispositivos CUDA vacía. [Activación del supervisor](PGX_ACTIVACION_OPERATIVA.md#entrega-para-la-intervención-del-4-de-diciembre).

El backend con configuración protegida mantiene el catálogo ampliado
activo y permite consultar los expedientes históricos. Las operaciones
de escritura pertenecen al catálogo ampliado. La API y el ejecutor
factorial comparten el puerto protegido y el tratamiento del despacho
interrumpido. El corte en 8080 exige las cinco etapas declaradas por
Atlas y los ocho terminales completos acreditados. Tras la instalación
de la base, falta habilitar los puertos de refinamiento protegidos y
aceptar la ruta desde las unidades efectivas. El servicio de custodia
continúa en `http://127.0.0.1:8080/` en la PGX.
[Runbook operativo](PGX_ACTIVACION_OPERATIVA.md#estado-instalado-al-5-de-diciembre-de-2026).

La build sucesora pasó Chromium en 1.440 × 960 y 390 × 844 con estados
reproducidos desde expedientes reales. El proxy temporal comprobó HTML,
salud HTTP y reanudación SSE. La reversión cambió entre dos Nginx
propios en un puerto loopback efímero, restauró la línea base dos veces
y comprobó el 8080 de custodia. La validación en vivo del perfil híbrido
continúa pendiente del preflight de GB10 y de las ocho variantes.
Chromium (evidencia local) ·
Proxy (evidencia local) ·
Reversión (evidencia local).

### Resultado de la recuperación de V03 y V04

La instancia privada con Qwen GB10 y CT2L CPU FP32 de cuatro hilos
aceptó V01–V04. V03 y V04 recuperaron sus rankings E0 y publicaron
sus Top-10 después de liberar el worker visual GB10. V04 conservó el
fallback OSM admitido. Chromium comprobó el selector de ocho
variantes, los estados de memoria y los rankings finales desde
la API activa a través del proxy privado. La continuación de H36
acreditó V08 en desarrollo con tres rondas y CT2L CPU uniforme.
Chromium recuperó sus respuestas literales y su Top-10 final. Los
dos refinamientos de H36 conservaron el orden por sus gates.
V05, V06 y V07 completaron consultas nuevas iniciadas y verificadas
en Chromium con el perfil uniforme. V06 conservó el orden mediante el
fallback OSM. V07 evaluó cuatro fotos públicas con VLM GB10 y conservó
el orden de E3 cuando la verificación de la farmacia y sus rótulos
quedó indeterminada. Quedaron aceptadas las ocho variantes en desarrollo.
El frontend ofrece la recuperación del cierre visual cuando el API
confirma que existe un permiso delegado para ese checkpoint.
Informe operativo (evidencia local) ·
Chromium V03 (evidencia local) ·
Chromium V04 (evidencia local) ·
Chromium V05 (evidencia local) ·
Chromium V06 (evidencia local) ·
Chromium V07 (evidencia local) ·
Chromium V08 (evidencia local).

La nueva sesión V08 de H27 cerró técnicamente en E2 con tres CT2L
CPU liberados. Chromium mostró las dos rondas completas y cotejó el
Top-10 técnico con el API. La build sucesora indica explícitamente
que OSM y VLM quedaron sin ejecutar en esa sesión. La aceptación V08
se apoya en el Top-10 completo de H36.
Cierre H27 en Chromium (evidencia local).

El 8080 de la PGX conserva el frontend de custodia. La publicación
de desarrollo requiere atender descripciones nuevas con los workers
híbridos y las garantías de custodia. La instancia privada solo
admitía los expedientes previstos. El transporte protegido común
queda pendiente de la instalación del lanzador, el inventario y
el registro operativo de permisos. La publicación definitiva
mantiene la aceptación real de las ocho variantes.
[Intervención administrativa](PGX_ACTIVACION_OPERATIVA.md#entrega-para-la-intervención-del-4-de-diciembre).

### Candidata reversible verificada

El paquete local contiene la última build verificada en Chromium, su
manifiesto SHA-256 y la configuración Nginx hacia el socket Unix. El
preflight cotejó el contenedor original de 8080, su puerto loopback,
la imagen y la build candidata. Nginx validó la sintaxis en un
contenedor propio sin red. La comprobación de lectura se ejecuta
desde la raíz del proyecto.

```bash
ATLAS_HYBRID_FRONTEND_DIR="$PWD/.runtime/mvp-general-development/cierre-1204-2100/publicacion-8080" \
  ./scripts/cutover_mvp_hybrid_8080.sh check
```

Cuando el backend general protegido esté operativo, `verify-variants`
comprueba los ocho UUID disponibles en el mismo socket y su perfil CPU.
La publicación reversible exige pasar esa comprobación con las cinco
etapas protegidas y el recibo de liberación de Atlas en cada operación
de la sesión aceptada. Los recibos de desarrollo sirven de referencia
para cotejar las nuevas consultas del backend general.
Preflight de la candidata (evidencia local) ·
Sintaxis Nginx (evidencia local).

### Candidata de la intervención del 5 de diciembre

La compilación de esta intervención tiene 16 archivos cotejados y
usa la configuración Nginx del proxy privado. En la sonda de seis
transiciones SSE, la compilación anterior leyó cinco veces el estado
y la candidata dos veces, incluida la lectura inicial. Chromium
reprodujo el Top-10 final de H33 V04 y el Top-10 técnico de H31 V08.
La prueba de agrupamiento usó un fixture separado con dos áreas que se
mostraron en MapLibre 2D y 3D en escritorio y móvil. La comprobación de
lectura excluyó V04 privada y el cierre de H31 del gate protegido.
8080 sigue en custodia, con 0/8 en la aceptación de publicación.
Manifiesto de la candidata (evidencia local) ·
Candidata sobre SSE (evidencia local) ·
Comparación con la build previa (evidencia local) ·
Prueba del gate (evidencia local).

La reproducción de interacción en móvil partió de la pregunta
admitida de H31. Chromium envió una vez la respuesta de incertidumbre
de la ronda 1. El proxy de prueba devolvió el terminal archivado y el
navegador presentó el cierre técnico. El ensayo ejercitó el formulario
y sus transiciones con cero inferencias.
Reproducción de la interacción (evidencia local).

### Candidata del 6 de diciembre

El frontend elige el último Top-10 admitido cuando el SSE indica un
cierre técnico sin reintento disponible. Si el servidor autoriza un
reintento, mantiene esa acción visible. El recibo incluye la huella
nativa cuando llega dentro de `native_binding`. Durante la prueba con
el SSE archivado de V04 H33, Chromium recibió la revisión 6, mostró el
fallback OSM y el veto VLM, y recuperó los diez candidatos y MapLibre
al recargar en anchos de 1.440 y 390 píxeles. La prueba hizo cero
escrituras en la API.
Registro Chromium (evidencia local) ·
Regresión JavaScript (evidencia local).

La reproducción aislada del SSE de la V04 completa de H33 midió el
paso de la revisión final al Top-10 presentado. En tres cargas de
escritorio, los diez resultados estuvieron en la interfaz en 38,1–77,3
ms. En tres cargas con emulación móvil, el tramo fue de 5,8–41,9 ms.
Las marcas de oportunidad de pintado tras dos callbacks de animación
quedaron entre 23,9 y 91,8 ms. Cada carga leyó una vez el estado inicial
y una vez la revisión final, con cero escrituras. Con la revisión final
en `Last-Event-ID`, la repetición devolvió cero eventos. La medición
corresponde a Chromium y el proxy local con terminal archivado.
Temporización Chromium (evidencia local).

El arranque protegido del frontend admite respuestas humanas por
sesión con Atlas. Requiere el supervisor, el publicador, una reserva
operativa y los puertos de refinamiento aplicables. El observador
automatizado puede permanecer en custodia durante ese recorrido.
La publicación general sigue condicionada a los ocho recibos
protegidos del servicio que atenderá 8080.
[Configuración del backend](PGX_ACTIVACION_OPERATIVA.md#despacho-del-frontend-con-respuestas-humanas) ·
[Criterios operativos](PGX_ACTIVACION_OPERATIVA.md#criterios-de-la-próxima-validación-efectiva).

La lectura del candidato cotejó 15 archivos y la instancia supervisada
de 8080. El control de publicación comprueba la configuración efectiva
de cinco etapas protegidas y el máximo de cuatro vistas de VLM. Las
pruebas locales rechazaron un puerto OSM ausente y un límite de una
vista. El ensayo mantuvo la instancia de custodia.
Manifiesto y cotejo (evidencia local) ·
Controles del perfil (evidencia local).

La revisión del candidato de publicación conserva la build verificada y
exige la política de DialogueVPR fijada para el despacho protegido.
`verify-protected-variants` y `publish` cotejan
también el recibo Atlas de cada reintento archivado junto a la operación
admitida de la misma ronda y sesión. La lectura ordinaria sigue
admitiendo los perfiles privados v1 y v2. El endpoint de testigo
mantiene privado el historial de intentos.

El cotejo de solo lectura recuperó los tres intentos descartados de H36
con liberación local. Su evidencia carece de recibo Atlas, de acuerdo
con el origen privado del terminal E1. Las pruebas del gate cubren
un reintento con su recibo de prueba, ausencia de registros, huella
divergente, duplicidad y ronda incorrecta. Para la intervención
instalada, usar la build de las 13:30 que superó Chromium con H36 y
H33 y el gestor actualizado del manifiesto de revisión.
Lectura de H36 (evidencia local) ·
Regresión (evidencia local) ·
Manifiesto de revisión (evidencia local).

Desde la raíz del proyecto y con los ocho UUID del manifiesto de
aceptación y el directorio del socket de la instancia protegida,
`verify-protected-variants` coteja el flujo completo, el perfil
común y los recibos de Atlas. Antes de
ejecutar `publish`, abrir Chromium contra la build candidata conectada
al socket protegido mediante el proxy privado. Guardar evidencia de los
ocho nuevos UUID, la selección independiente de módulos, la recepción
SSE y su reanudación, el literal de pregunta y respuesta, el Top-10 y
MapLibre en escritorio y móvil. Revisar la etiqueta de los estados de
cobertura y de cierre técnico cuando se activen en las pruebas de
interfaz. `publish` acredita los recibos de Atlas y conserva la reversión
automática durante el corte.

Usar la build y la política de DialogueVPR fijadas en el manifiesto.
La ruta del ejemplo contiene la candidata revisada el 8 de diciembre
con la recuperación SSE integrada.

```bash
export ATLAS_HYBRID_FRONTEND_DIR="$PWD/.runtime/mvp-general-development/reanudacion-1208-2338/atlas/frontend-candidato-recuperacion"
./scripts/cutover_mvp_hybrid_8080.sh verify-protected-variants "$atlas_hybrid_socket_dir" "${atlas_variants[@]}"
./scripts/cutover_mvp_hybrid_8080.sh publish "$atlas_hybrid_socket_dir" "${atlas_variants[@]}"
```

[Cotejo y reversión de 8080](#ejecución-y-diagnóstico-de-las-ocho-variantes).

La prueba privada del 6 de diciembre recuperó por SSE la V08 H28 desde
la API activa en 1.440 × 960 y 390 × 844. Mostró el Top-10 técnico de E0
y el mapa. El caso agotó los dos intentos de Q1 y queda fuera de las
ocho sesiones de aceptación. 8080 continúa en custodia. Para aceptar
una descripción nueva en el carril humano, cada operación espera su
ticket del publicador protegido. La puesta en marcha del observador
aislado tiene su propio procedimiento.
Chromium de la V08 privada (evidencia local) ·
[Publicación de tickets](PGX_ACTIVACION_OPERATIVA.md#activación-y-comprobación-del-primer-ticket-humano).

La V08 privada de H26 también se comprobó en Chromium contra la build
candidata del corte, mediante un proxy de lectura en red aislada. El
historial mostró la pregunta y la respuesta literal de Q1. La vuelta
desde `Last-Event-ID` entregó el cierre por cobertura y el orden exacto
del Top-10 admitido de E1. Los dos tamaños de ventana mostraron
MapLibre local en 2D y en 3D con inclinación de 48°. El cierre parcial
carece de agrupamiento y de la pestaña de ranking final. El navegador
emitió cero mutaciones y se retiró con el proxy al terminar.
Cotejo Chromium (evidencia local).

La V08 H37 completó los tres turnos y entregó el ranking final. El
proxy privado permitió verificar los tres literales de pregunta y
respuesta, la reanudación SSE, las diez filas finales y MapLibre en
ambos tamaños. El mapa y la API coincidieron en cero grupos para
este ranking. Las comprobaciones de interfaz terminaron. La limpieza
interna del perfil de Chromium devolvió `ENOTEMPTY` después de escribir
el resultado. Docker retiró el navegador, su perfil efímero y el proxy.
Resultado H37 (evidencia local) ·
Retirada de ambos contenedores (evidencia local).

### Recuperación del cierre técnico de H36 el 7 de diciembre

El proxy privado sirvió la build híbrida y el backend de la V08
H36. Chromium reanudó SSE con `Last-Event-ID` y recuperó dos
preguntas y sus respuestas, el Top-10 admitido de E2 y el estado
detenido. En 1.440 y 390 píxeles verificó MapLibre 2D y 3D y la
ausencia de grupos finales en ese cierre técnico. El navegador
efectuó solo lecturas. El proxy y Chromium se retiraron al cerrar
la prueba. La aceptación protegida y el relevo de 8080 siguen
pendientes de la intervención de Atlas.
Aserciones de Chromium (evidencia local) ·
Liberación del proxy y navegador (evidencia local).
