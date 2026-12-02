# Cuenta personal de ChatGPT para el observador Atlas

## Condiciones para preparar el inicio de sesión

`atlas-observer` existe como UID 995 y su directorio personal es
`/srv/atlas-tfg/atlas-observer`, con modo 0700. El CLI actual de `dataai`
reside bajo su directorio personal. Se identificó el binario nativo ARM64
0.172.0 con SHA-256
`28c24ad7fb3bf29c95cd66a12e72d2219f06170efefae8b02002ceb50e2866b9`.
La entrega definitiva debe aprovisionar ese binario desde la copia local
en `/opt/atlas-tfg/releases/operational-v2/bin/codex`, de root y de solo
lectura para el observador, y la sonda de cuota en la misma entrega.
La unidad actual sigue en custodia, con red privada y esos destinos
pendientes de aprovisionar.

La conexión a ChatGPT usa el flujo de dispositivo del CLI. Activa primero
el inicio de sesión por código de dispositivo desde la configuración de
seguridad de tu cuenta personal. Completa el código solo en el navegador
indicado por el CLI. El entorno del comando fija un directorio de credenciales
propio del UID 995 y selecciona exclusivamente el inicio con ChatGPT.
[Autenticación oficial de Codex](https://learn.chatgpt.com/docs/auth).

## Comandos para el titular después del aprovisionamiento autorizado

Usa una terminal SSH administrativa ya autenticada en PGX. El manifiesto
definitivo debe haber aprovisionado la ruta del binario y el namespace de
red de Atlas de la primera comprobación. El bloque usa los mismos UID y
egreso que el servicio futuro. El código de dispositivo aparece en tu
terminal. La salida que interesa para el expediente es solo el estado y
las ventanas de cuota.

```bash
(
  set -euo pipefail
  release=/opt/atlas-tfg/releases/operational-v2
  observer_net=/run/atlas-tfg/observer-netns
  bin="$release/bin/codex"
  quota="$release/scripts/inspect_codex_observer_quota.py"
  printf '%s  %s\n' \
    '28c24ad7fb3bf29c95cd66a12e72d2219f06170efefae8b02002ceb50e2866b9' "$bin" |
    /usr/bin/sha256sum --strict -c -
  test -x "$bin"
  test -r "$quota"
  test -e "$observer_net"
  /usr/bin/nsenter --net="$observer_net" -- /usr/sbin/runuser -u atlas-observer -- \
    /usr/bin/env -i HOME=/srv/atlas-tfg/atlas-observer \
    CODEX_HOME=/srv/atlas-tfg/atlas-observer/.codex PATH=/usr/bin:/bin LANG=C.UTF-8 \
    /usr/bin/bash -s -- "$bin" "$quota" <<'ATLAS_OBSERVER'
set -euo pipefail
umask 077
test "$(/usr/bin/id -u)" -eq 995
/usr/bin/install -d -m 0700 -- "$CODEX_HOME"
logs=$(/usr/bin/mktemp -d /dev/shm/atlas-codex-login.XXXXXXXX)
trap '/usr/bin/rm -f -- "$logs/codex-login.log"; /usr/bin/rmdir -- "$logs" 2>/dev/null || true' EXIT
cd "$logs"
opts=(-c 'forced_login_method="chatgpt"' -c 'cli_auth_credentials_store="file"' -c "log_dir=\"$logs\"")
"$1" "${opts[@]}" login --device-auth
"$1" "${opts[@]}" login status
test "$(/usr/bin/stat -c '%u:%a' -- "$CODEX_HOME/auth.json")" = 995:600
/usr/bin/python3 -IB "$2"
ATLAS_OBSERVER
)
```

La sonda de cuota pide al App Server únicamente `account/rateLimits/read`.
Devuelve porcentajes y vencimientos de las ventanas. Los porcentajes no
permiten deducir cuántas preguntas quedan. La reserva local de tres llamadas
de Centro y el presupuesto acreditable de la campaña tienen sus propios
recibos. El contrato de campaña actual también exige una reserva monetaria
positiva. Debe definirse y probarse una regla compatible con una cuenta
personal antes de usarla en las 400 filas. La sonda omite los datos de
identidad, créditos y respuestas completas del servidor.
[Protocolo de cuota](https://learn.chatgpt.com/docs/app-server#6-rate-limits-chatgpt) ·
[Sonda](../scripts/inspect_codex_observer_quota.py).

## Frontera del servicio

La red del observador debe permitir DNS a un resolutor controlado y HTTPS
de ChatGPT y de autenticación por un canal de Atlas. Debe permitir las
conexiones WebSocket a `chatgpt.com` por 443 cuando las necesite el CLI.
Los destinos exactos se fijan en la autorización de egreso tras revisar
la configuración local. La aceptación debe verificar que el observador
no llega a la LAN, a Docker ni a los gestores de unidades, y que un destino
fuera de la lista queda denegado. El proceso de login y el servicio
deben usar esa misma frontera.
[Requisitos de red de OpenAI](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps).

El directorio privado de credenciales debe quedar disponible para que el
CLI renueve la sesión. La entrada de generación es el expediente sanitizado,
el historial permitido y la pregunta DQ autorizada. Mantener fuera de su
montaje el directorio de rankings, el catálogo candidato, el árbol del
runner, las credenciales de `dataai` y la referencia de evaluación.
La aceptación tendrá que probar estas denegaciones desde la unidad efectiva.
