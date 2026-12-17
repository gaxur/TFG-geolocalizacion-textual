# Custodia y observador aislado en la PGX

Propuesta para `dataai-pgx`. Las rutas bajo `/srv/atlas-tfg` y `/opt/atlas-tfg` son destinos propuestos. El archivo histórico y el snapshot citados se localizaron en la PGX. La revisión, el sello y las ejecuciones mantienen sus autorizaciones propias.


La propuesta consolidada del 1 de diciembre reutiliza estas identidades y el
transporte del observador, añade la frontera del supervisor y sustituye los
comandos de instalación históricos. La intervención mantiene estado
pendiente de autorización y de los puertos de montaje.
[Intervención administrativa única](PGX_CUSTODIA_INTERVENCION.md).

## Comprobación en la PGX

`dataai` (UID 1000) es la única cuenta ordinaria local visible. NSS resolvió una cuenta de dominio con otro UID y pertenencia a un grupo de administración Linux. Su autorización para el TFG no consta. systemd 255 dispone de unidades transitorias DQ56 en el gestor de `dataai`. La consulta de las ubicaciones y servicios pertinentes no acreditó cuentas, almacén ni socket del observador preexistentes.

`dataai` pertenece a `sudo` y `docker`. El socket del daemon del sistema está activo y tiene propietario `root:docker` y modo `0660`. El administrador y operadores con acceso al daemon forman parte de la base de confianza de la PGX. Si la protección debe resistir al propio `dataai` mientras conserve ese acceso, el almacén y el contexto que procesa sus vistas deben quedar fuera de su dominio administrativo. [Permisos del daemon Docker](https://docs.docker.com/engine/install/linux-postinstall/#manage-docker-as-a-non-root-user).

## Identidades y permisos

| Identidad | Acceso necesario | Accesos denegados |
|---|---|---|
| `atlas-custody` | Archivo acotado de desarrollo, originales, derivados, inventarios, GT y asociaciones. Prepara el sello. Evalúa con los resultados cerrados y el sidecar aprobado. | Socket, trabajo vivo del ejecutor, modelos, Docker y credenciales de Codex. |
| `atlas-observer` | Copia revisada de los expedientes de la partición activa, vistas autorizadas, recibos, caché y autenticación propia de ChatGPT. Red saliente para Codex. Crea el socket. | Bóveda de custodia, sidecar de evaluación, rankings, puntuaciones, galería, fotos candidatas y modelos locales. |
| `atlas-runner` | Proyección de exclusión aprobada con constancia y hashes. Código, perfil, catálogo, galería, modelos y entradas operativas de lectura. Escritura en su espacio privado. Preguntas por socket. | Originales privados, GT, inventarios, asociaciones, credenciales y archivos del observador, Docker y administración del host. |
| Operador de host | Supervisión autorizada de los workers, lease único y guardas de recursos. | Su interfaz para el ejecutor admite operaciones fijadas y no concede comandos o montajes Docker arbitrarios. Los workers sólo montan artefactos operativos del pipeline. |

Para redactar descripciones sintéticas, el observador recibe una selección autorizada de vistas recodificadas sin EXIF, con orientación aplicada, y un ID opaco. El titular revisa el literal y el custodio mantiene su vínculo con la fuente. Para responder, el archivo del servicio exige hoy una referencia de cámara para validar cada expediente. El contexto que recibe Codex omite coordenadas e incertidumbre y contiene sólo los datos permitidos. El sidecar puntuable y la asociación completa quedan en custodia. El evaluador verifica el cierre de la campaña antes de abrir el sidecar y entrega las métricas autorizadas. Desarrollo, calibración y evaluación se mantienen en árboles propios. [Contrato del observador](FACTORIAL_SIMULATED_OBSERVER.md#expedientes-privados-e-intercambio).

## Intervención administrativa propuesta

Bloques para una sesión Bash root ya autorizada. Revisar el código de trabajo y sus huellas antes de copiarlo. El código instalado queda bajo control de root. Las cuentas de servicio tienen el login general bloqueado. El administrador opera en su nombre o habilita a un custodio designado por un canal independiente. Evitar que `dataai` pueda lanzar comandos arbitrarios bajo las nuevas identidades.

```bash
set -euo pipefail
umask 077
test "$(id -u)" = 0
test "$(hostname)" = dataai-pgx
repo=$TFG_ROOT
base=/srv/atlas-tfg
tools=/opt/atlas-tfg
for dest in "$base" "$tools"; do
  test ! -e "$dest" && test ! -L "$dest"
done
for role in atlas-custody atlas-observer atlas-runner; do
  if getent passwd "$role" >/dev/null || getent group "$role" >/dev/null; then exit 1; fi
done
if getent group atlas-observer-ipc >/dev/null; then exit 1; fi

/usr/sbin/groupadd --system atlas-observer-ipc
for role in atlas-custody atlas-observer atlas-runner; do
  /usr/sbin/useradd --system --user-group --no-create-home \
    --home-dir "$base/$role" --shell /usr/sbin/nologin "$role"
done
/usr/sbin/usermod --append --groups atlas-observer-ipc atlas-runner

install -d -o root -g root -m 0755 "$base" "$tools" "$tools/code/scripts" "$tools/code/src/tfg_phase0"
for role in atlas-custody atlas-observer atlas-runner; do
  install -d -o "$role" -g "$role" -m 0700 "$base/$role"
done
for partition in development calibration evaluation; do
  for role in atlas-custody atlas-observer; do
    install -d -o "$role" -g "$role" -m 0700 "$base/$role/$partition"
  done
done
install -d -o atlas-custody -g atlas-custody -m 0700 "$base/atlas-custody/development/custody"
install -d -o atlas-observer -g atlas-observer -m 0700 "$base/atlas-observer/.codex"
install -d -o atlas-observer -g atlas-observer-ipc -m 2750 "$base/ipc"
install -d -o root -g atlas-runner -m 0750 "$base/exclusion"

install -o root -g root -m 0644 "$repo/fases/05_experimentos/Calibraciones/scripts/prepare_q1_custody_inventory.py" \
  "$tools/code/scripts/prepare_q1_custody_inventory.py"
for script in build_private_photo_exclusion.py run_factorial_observer.py; do
  install -o root -g root -m 0644 "$repo/scripts/$script" "$tools/code/scripts/$script"
done
rsync -rt --chmod=D755,F644 --exclude=__pycache__/ \
  "$repo/src/tfg_phase0/" "$tools/code/src/tfg_phase0/"

run_as() {
  local actor=$1
  shift
  /usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 /usr/sbin/runuser -u "$actor" -- "$@"
}
for role in atlas-custody atlas-observer atlas-runner; do
  id "$role"
  case " $(id -nG "$role") " in
    *' sudo '*|*' docker '*|*' lxd '*|*' incus '*|*' adm '*|*' dataai '*) exit 1 ;;
  esac
  run_as "$role" test ! -w /run/docker.sock
  run_as "$role" test ! -x /home/dataai
done
run_as atlas-runner test -x "$base/ipc"
run_as atlas-runner test ! -w "$base/ipc"
run_as atlas-runner test -x "$base/exclusion"
run_as atlas-runner test ! -w "$base/exclusion"
run_as atlas-custody test ! -x "$base/ipc"
run_as atlas-custody test ! -x "$base/atlas-runner"
run_as atlas-runner test ! -x "$base/atlas-custody"
run_as atlas-runner test ! -x "$base/atlas-observer"
run_as atlas-observer test ! -x "$base/atlas-custody"
run_as atlas-observer test ! -x "$base/atlas-runner"
namei -l "$base/ipc" "$base/exclusion"
```

Instalar Pillow 12.2.0 para usar la versión del piloto al calcular las huellas perceptuales. Sus bytes coinciden con el SHA-256 publicado. Copiar la distribución nativa de Codex tras cotejarla con la distribución aprobada por el administrador. La huella identifica el binario instalado que se observó en PGX. [Artefactos de Pillow](https://pypi.org/project/pillow/12.2.0/#files).

```bash
wheel='pillow-12.2.0-cp312-cp312-manylinux_2_27_aarch64.manylinux_2_28_aarch64.whl'
tmp_wheel=$(mktemp -d)
trap 'rm -f -- "$tmp_wheel/$wheel"; rmdir -- "$tmp_wheel"' EXIT
curl -fsSL \
  "https://files.pythonhosted.org/packages/2b/54/1789c455ed10176066b6e7e6da1b01e50e36f94ba584dc68d9eebfe9156d/$wheel" \
  -o "$tmp_wheel/$wheel"
printf '%s  %s\n' 7371b48c4fa448d20d2714c9a1f775a81155050d383333e0a6c15b1123dda005 \
  "$tmp_wheel/$wheel" | sha256sum -c -
/usr/bin/python3 -m venv "$tools/cpu"
"$tools/cpu/bin/python" -m pip --isolated --disable-pip-version-check install \
  --no-index --no-deps "$tmp_wheel/$wheel"
chmod -R u=rwX,go=rX "$tools/cpu"
run_as atlas-custody "$tools/cpu/bin/python" -B -c 'import PIL; assert PIL.__version__ == "12.2.0"'

vendor=$HOME/.nvm/versions/node/v24.15.0/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-arm64/vendor/aarch64-unknown-linux-musl
install -d -o root -g root -m 0755 "$tools/codex"
rsync -rt --chmod=D755,F644 "$vendor/" "$tools/codex/"
chmod 0755 "$tools/codex/bin/codex" "$tools/codex/bin/codex-code-mode-host" "$tools/codex/codex-path/rg"
codex_bin="$tools/codex/bin/codex"
printf '%s  %s\n' 28c24ad7fb3bf29c95cd66a12e72d2219f06170efefae8b02002ceb50e2866b9 \
  "$codex_bin" | sha256sum -c -
run_as atlas-observer "$codex_bin" --version
```

**Límite del montaje actual.** El `StageLease` resuelve su raíz por el directorio Git común y exige que el propietario sea el supervisor. En PGX es `.runtime/stagelease` con `dataai:dataai 0700`. DQ56 requiere `docker ps` incluso en preflight y usa `systemd --user`. CT2L usa Docker para inspeccionar, crear, arrancar y verificar el contenedor. El ejecutor dedicado necesita una interfaz acotada al operador de host para seguir usando esas operaciones y el mismo lease. Esa interfaz no está acreditada en el montaje actual. Abrir el socket Docker o crear un segundo lease invalidaría la separación o la exclusión de GPU.

Dar al ejecutor y al operador una vista de lectura con sólo código, catálogo, perfil, embeddings, checkpoint de CT2L y CLIP, Qwen, DQ-Pilot, F5.3, VLM y entradas operativas revisadas. Preservar las rutas relativas del perfil, los hashes y los montajes de cada worker. En particular, limitar `/workspace/project` de CT2L a esa vista saneada. Los árboles actuales bajo `/home/dataai` y `/tmp/opencode` contienen dependencias y otros datos. Las rutas de los dispositivos `/dev/nvidia0`, `/dev/nvidiactl` y `/dev/nvidia-uvm` se verificaron. El observador usa dispositivos privados. El alta y la entrega de custodia caben en una intervención. Integrar y comprobar el montaje operativo es condición adicional antes de Q1.

El punto de integración existente es [el adaptador de supervisión](../backend/atlas_api/dialogue_supervised.py). Su llamada liga operación, plan, autorización y huella aprobada al terminal. La interfaz del operador debe cubrir también la ventana pasiva que consulta DQ56 antes de Q1. Conserva el muestreo y preflight del host, el StageLease único y la cancelación y liberación por operación. Los directorios y comandos se eligen del lado operador a partir del perfil fijado. Antes de habilitar el servicio se comprueba que una petición con otro UID, plan, ruta o huella queda vetada. El operador entrega únicamente terminales y evidencias operativas que valida el adaptador.

## Transferir el archivo y extraer el borrador real

El administrador copia los JSON históricos íntegros que exige el preparador y únicamente el original y las coincidencias exactas declaradas para H33. El bloque conserva las rutas relativas. No transfiere JPEG candidatos ni referencias de H38–H61. Los bytes originales se verifican con el preparador bajo custodia.

```bash
archive="$base/atlas-custody/development/archive"
custody="$base/atlas-custody/development/custody"
incoming=$(mktemp -d "$base/.q1-incoming.XXXXXX")
/usr/bin/python3 -I -B - "$repo" "$incoming" <<'PY'
import json
from pathlib import Path
import re
import shutil
import sys

source, target = (Path(value).resolve(strict=True) for value in sys.argv[1:])
development = Path("results/generated/mapillary/h26-h37-calibration-v1")
witness = Path(".runtime/dq-flex-batch-development/e0.selection.json")
photo_metadata = Path(".runtime/madrid-expansion-preparation.EaJ8Sk8i/photos")
records = [
    witness,
    Path("results/generated/dialogue-development-h26-h37-v3/cohort.json"),
    Path(".runtime/mvp-general-development/fase-05-cotejo-referencias-20261129/audit.json"),
    Path(".runtime/mvp-general-development/dq-int-20261130/q1-answer-evidence.json"),
    development / "assets-hashed.json",
    development / "remote-campaign-annotations.frozen.json",
    development / "pixel-independence.json",
    *(photo_metadata / f"{region}-metadata.json" for region in ("centro", "retiro")),
]

def checked(relative):
    assert not relative.is_absolute() and ".." not in relative.parts
    path = source / relative
    assert path.resolve(strict=True) == path and path.is_file()
    return path

selection = json.loads(checked(witness).read_bytes())
assert selection["query_id"] == "H33"
assets = json.loads(checked(development / "assets-hashed.json").read_bytes())["assets"]
reference, = [item for item in assets if item["query_id"] == "H33"
              and item["role"] == "reference_annotation_only"]
assert reference["sha256"] == selection["testigo"]["sha256"]
assert development / reference["logical_path"] == Path(selection["testigo"]["path"])
images = [development / item["logical_path"] for item in assets
          if item["query_id"] == "H33" and item["sha256"] == reference["sha256"]]
reserved = re.compile(r"(?<![A-Za-z0-9])H(?:3[89]|[45][0-9]|6[01])(?![A-Za-z0-9])", re.I)
for relative in images:
    assert relative.is_relative_to(development) and relative.suffix.lower() in {".jpg", ".jpeg"}
    assert not reserved.search(relative.as_posix())
files = [(name, checked(name)) for name in dict.fromkeys([*records, *images])]
for relative, path in files:
    dest = target / relative
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("rb") as original, dest.open("xb") as copied:
        shutil.copyfileobj(original, copied)
PY
test ! -e "$archive" && test ! -L "$archive"
chown -R atlas-custody:atlas-custody "$incoming"
mv -T -- "$incoming" "$archive"
cd "$tools/code"
run_as atlas-custody /usr/bin/python3 -B scripts/prepare_q1_custody_inventory.py \
  --archive-root "$archive" --custody-dir "$custody"
```

Entregar la revisión bajo `$custody/inventario-q1` únicamente al titular. Acreditar si el literal E0 tuvo fuentes visuales previas, resolver las coincidencias perceptuales históricas y completar las reservas aplicables con originales, derivados, IDs, secuencias y URLs. Un origen pertinente pendiente mantiene el inventario abierto. El original histórico conserva su ubicación, fuera del alcance del nuevo ejecutor. [Revisión y alcance](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#generación-y-sellado-en-custodia).

## Sellar, publicar y validar Q1

Con el inventario completo en `inventario-revisado.json`, generar el borrador. Revisar versión, alcance, recuentos de los cinco mecanismos y archivos sin huella perceptual. El titular aprueba ambos hashes y la constancia pública de alcance. Esta constancia contiene la versión, los hashes, los recuentos y la aprobación, sin asociaciones, rutas privadas ni GT.

El contrato operativo incluye IDs, secuencias y URLs de origen autorizadas. Si un proveedor permite recuperar por esas URLs una vista reservada, el aislamiento de los archivos locales no cierra esa vía. El montaje debe mantener las credenciales y la descarga bajo el operador y comprobar que el filtro se aplica antes de entregar imágenes al ejecutor. [Adquisición y exclusión](../src/tfg_phase0/interactive_mapillary.py).

```bash
inventory="$custody/inventario-q1"
cd "$tools/code"
run_as atlas-custody "$tools/cpu/bin/python" -B scripts/build_private_photo_exclusion.py \
  "$inventory/inventario-revisado.json" "$inventory/exclusion-global.borrador.json"
```

Publicar una vez que `CANONICAL_SHA`, `FILE_SHA` y `APPROVED_SCOPE` identifiquen las huellas aprobadas y la ruta de la constancia revisada.

```bash
manifest="$inventory/exclusion-global.borrador.json"
cd "$tools/code"
run_as atlas-custody "$tools/cpu/bin/python" -B -c '
from hashlib import sha256
from pathlib import Path
from sys import argv
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion
path, canonical, file_sha = Path(argv[1]), argv[2], argv[3]
assert sha256(path.read_bytes()).hexdigest() == file_sha
assert PhotoExclusion.load(path, canonical).hashes
' "$manifest" "$CANONICAL_SHA" "$FILE_SHA"
test ! -e "$base/exclusion/$FILE_SHA"
install -d -o root -g atlas-runner -m 0750 "$base/exclusion/$FILE_SHA"
install -o root -g atlas-runner -m 0640 "$manifest" "$base/exclusion/$FILE_SHA/exclusion.json"
install -o root -g atlas-runner -m 0640 "$APPROVED_SCOPE" "$base/exclusion/$FILE_SHA/scope.json"
run_as atlas-runner test -r "$base/exclusion/$FILE_SHA/exclusion.json"
run_as atlas-runner test ! -w "$base/exclusion/$FILE_SHA/exclusion.json"
printf '%s  %s\n' "$FILE_SHA" "$base/exclusion/$FILE_SHA/exclusion.json" | sha256sum -c -
```

El snapshot histórico se encuentra en `.runtime/mvp-general-development/dq-stable-60s-20261130/sessions/ID_LOCAL.json`. Preservar la disposición relativa de los JPEG. Con el snapshot y los JPEG accesibles al nuevo UID, ejecutar desde la copia operativa del repo con el intérprete del piloto y FastAPI y Pillow disponibles. `Q1_SNAPSHOT` y `Q1_PYTHON` apuntan a esa vista del nuevo ejecutor.

```bash
"$Q1_PYTHON" -B scripts/check_q1_photo_exclusion.py \
  --snapshot "$Q1_SNAPSHOT" \
  --snapshot-sha256 1304e5fc5818cc406c1e83203c0e46c4557156c0ecb0d31c89ab9ba3abcc477d \
  --manifest "/srv/atlas-tfg/exclusion/$FILE_SHA/exclusion.json" \
  --canonical-sha256 "$CANONICAL_SHA" --file-sha256 "$FILE_SHA"
```

Con `PASS_PANEL` y el paquete idéntico, conservar los 3.421 tokens. Ante una exclusión, aplicar `B_adaptive` al ranking archivado y preparar sólo el panel y paquete afectados. Completar `authorization-q1-after-exclusion.pending.json` con sello, alcance, panel, paquete, configuración efectiva y plan supervisado. El titular autoriza expresamente una sesión desde Q1 hasta Top-10, API, lista, MapLibre y liberación, con cero reintentos. [Solicitud y comprobación](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-iterative-context-validation).

## Autenticar y acreditar el observador

La CLI nativa observada ofrece `login --device-auth` y `login status`. El titular autoriza su cuenta de ChatGPT y la política del workspace debe admitir la autenticación. Mantener autenticación y cuota bajo el UID observador. [Autenticación de Codex](https://learn.chatgpt.com/docs/auth).

```bash
cd "$tools/code"
run_as atlas-observer "$codex_bin" login --device-auth
run_as atlas-observer "$codex_bin" login status

observer_archive="$base/atlas-observer/evaluation"
observer_socket="$base/ipc/observer.sock"
run_as atlas-observer "$tools/cpu/bin/python" -B scripts/run_factorial_observer.py \
  --archive "$observer_archive" --codex "$codex_bin" freeze \
  --manifest "$observer_archive/observer-manifest.json"
```

Para campaña, congelar los 50 expedientes admitidos y un `config.json` con `runner_uid` obtenido de `id -u atlas-runner`, binario, versión, modelo y límites autorizados. Publicar sólo el manifiesto público en el directorio de entrega, ligándolo a la campaña. Con la huella resultante en `OBSERVER_SHA` y la autorización de la sesión, levantar el servidor existente. Para la calificación previa usar el expediente real de desarrollo en su propio árbol y mantener cerradas las otras particiones.

```bash
install -d -o root -g atlas-runner -m 0750 "$base/observer-public"
install -o root -g atlas-runner -m 0640 "$observer_archive/observer-manifest.json" \
  "$base/observer-public/$OBSERVER_SHA.json"

systemd-run --unit=atlas-tfg-observer --collect --service-type=exec \
  --uid=atlas-observer --gid=atlas-observer \
  -p NoNewPrivileges=yes -p PrivateDevices=yes -p PrivateTmp=yes \
  -p ProtectSystem=strict -p ProtectHome=yes -p Restart=no -p UMask=0077 \
  -p "ReadWritePaths=$observer_archive $base/atlas-observer/.codex $base/ipc" \
  -p "InaccessiblePaths=$base/atlas-custody $base/atlas-runner $base/atlas-observer/development $base/atlas-observer/calibration" \
  --working-directory="$tools/code" "$tools/cpu/bin/python" -B \
  scripts/run_factorial_observer.py --archive "$observer_archive" \
  --codex "$codex_bin" serve --socket "$observer_socket" --sha256 "$OBSERVER_SHA"

# Después de que el servicio haya enlazado el socket.
test "$(stat -c '%U:%G:%a' "$observer_socket")" = atlas-observer:atlas-observer-ipc:660
run_as atlas-runner test ! -r "$observer_archive/index.json"
run_as atlas-observer test ! -x "$base/atlas-runner"
run_as atlas-observer test ! -x "$base/atlas-custody"
```

Con presupuesto acreditado, enviar sólo `preflight`, que comprueba presupuesto sin inferencia. El cliente verifica el UID del servidor y el servidor verifica el del cliente. La segunda sonda se conecta como UID observador y comprueba su rechazo como cliente.

```bash
probe='
import json, socket, struct, sys
path, expected_uid, expected_sha, mode = sys.argv[1:]
with socket.socket(socket.AF_UNIX) as conn:
    conn.settimeout(10)
    conn.connect(path)
    _, uid, _ = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    assert uid == int(expected_uid)
    conn.sendall(b"{\"action\":\"preflight\"}\n")
    with conn.makefile("rb") as stream:
        reply = stream.readline()
    if mode == "allow":
        assert json.loads(reply) == {"status": "ready", "observer_sha256": expected_sha}
    else:
        assert not reply
'
run_as atlas-runner /usr/bin/python3 -B -c "$probe" \
  "$observer_socket" "$(id -u atlas-observer)" "$OBSERVER_SHA" allow
run_as atlas-observer /usr/bin/python3 -B -c "$probe" \
  "$observer_socket" "$(id -u atlas-observer)" "$OBSERVER_SHA" deny
```

Verificar también los accesos reales desde ambos servicios a GT, inventarios, rankings, fotos candidatas y credenciales, junto con UID, grupos, capacidades y montajes. Calificar Codex y sus respuestas en desarrollo tras la autorización, con el AppArmor vigente. Evaluar bajo custodia con el subcomando `evaluate` de `scripts/run_factorial_runtime.py` y un sidecar autorizado para la copia de la campaña cerrada. [Presupuesto y recepción](FACTORIAL_SIMULATED_OBSERVER.md#comprobación-de-cuota-y-recepción-de-expedientes).

## Reversión

Detener exclusivamente el servicio de esta propuesta. Preservar los árboles bajo propiedad de root y decidir con el titular la revocación de autenticación y retención. Si después se habilitó un gestor de usuario persistente para el nuevo ejecutor, retirar su persistencia y detener sólo sus unidades antes de borrar la cuenta.

```bash
test "$(id -u)" = 0
if systemctl is-active --quiet atlas-tfg-observer.service; then
  systemctl stop atlas-tfg-observer.service
fi
for role in atlas-custody atlas-observer atlas-runner; do
  if pgrep -u "$role" >/dev/null; then
    printf 'Todavía hay procesos de %s\n' "$role" >&2
    exit 1
  fi
done
retired=$(mktemp -d /srv/atlas-tfg-retired.XXXXXX)
chmod 0700 "$retired"
mv -T /srv/atlas-tfg "$retired/state"
mv -T /opt/atlas-tfg "$retired/tools"
for role in atlas-runner atlas-observer atlas-custody; do
  /usr/sbin/userdel "$role"
  if getent group "$role" >/dev/null; then /usr/sbin/groupdel "$role"; fi
done
/usr/sbin/groupdel atlas-observer-ipc
printf 'Archivo retirado: %s\n' "$retired"
```

## Acreditación pendiente para el corpus público

Para el piloto público, la intervención mínima debe dar al API,
al ejecutor y a los workers una vista de sólo lectura del corpus
cerrado y de los recursos explícitos del pipeline. Reservar para
custodia el archivo histórico, las galerías privadas, GT,
H38–H61, seis expedientes de calibración y 50 definitivos.
Desde el contexto efectivo de cada proceso, acreditar accesos
permitidos al corpus, permisos denegados sobre las raíces
reservadas, ausencia de descriptores y montajes ajenos, y el
acceso al supervisor por la interfaz autorizada sin Docker
administrativo. El recibo de no solapamiento del custodio debe
ligar los SHA-256 canónico y de archivo del corpus, la proyección
`atlas-global-photo-exclusion/v1` y el control por ID, secuencia,
URL, SHA-256 y huella perceptual. Entregar sólo la proyección y la
constancia necesaria al ejecutor. Mantener el socket exclusivo y
la verificación del observador para B-11. El piloto público
permanece pendiente del control y de su autorización operativa.
[Estado y puertos del piloto](TFG_TRABAJO_INDEPENDIENTE.md#commons-cerrado-y-cobertura-de-dialoguevpr).
