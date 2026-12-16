#!/usr/bin/env bash
# Ejecutar desde una terminal de PGX. Nunca redirigir una sesión de dispositivo.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin
[[ $# == 1 && ( $1 == --comprobar || $1 == --cuenta ) ]] || {
    echo 'Uso: bash comprobar_cuenta.sh --comprobar|--cuenta' >&2
    exit 2
}
base=/opt/atlas-tfg
bin="$base/releases/operational-v2/bin/codex"
quota="$base/releases/operational-v2/scripts/inspect_codex_observer_quota.py"
egress="$base/releases/operational-control/scripts/pgx_verify_observer_egress.py"
settings="$base/etc/observer-egress.json"
dns="$base/etc/observer-resolv.conf"
net=/run/atlas-tfg/observer-netns
relay=/run/atlas-tfg/egreso_aislado.py
home=/srv/atlas-tfg/atlas-observer
test "$(id -u atlas-observer)" = 995
for file in "$bin" "$quota" "$egress"; do
    test "$(realpath -e -- "$file")" = "$file"
    test -f "$file" && test "$(stat -c %u "$file")" = 0 || exit 3
    (( (8#$(stat -c %a "$file") & 022) == 0 ))
done
printf '%s  %s\n' \
    28c24ad7fb3bf29c95cd66a12e72d2219f06170efefae8b02002ceb50e2866b9 "$bin" \
    56a095edf8705d32fae3ca454475abd9e96d5ed8b3a051def80983e7007db07e "$quota" \
    69396093b1f9cb37b6d4dcfb08fb6d69493ae6ea239888f4f2e939c493a354e6 "$egress" |
    sha256sum --strict -c -
missing=0
for file in "$net" "$dns" "$settings" "$relay"; do
    if [[ ! -e $file ]]; then
        printf 'Falta el recurso de red aprobado %s\n' "$file" >&2
        missing=1
    else
        test "$(realpath -e -- "$file")" = "$file" && test -f "$file" || exit 3
        test "$(stat -c %u "$file")" = 0
        (( (8#$(stat -c %a "$file") & 022) == 0 ))
    fi
done
if (( missing )); then exit 4; fi
printf '%s  %s\n' 9188a0a3cf5952867fee26310a21d6ae7b25517069dcbcce4907d929adfdaef7 "$relay" | sha256sum --strict -c -
systemctl is-active --quiet atlas-tfg-egreso.service
test "$net" -ef /run/netns/atlas-tfg-observer
[[ ! "$net" -ef /proc/self/ns/net ]]
/usr/bin/python3 -IB "$egress" "$settings" --check-config
/usr/bin/python3 -IB - "$settings" "$net" "$dns" <<'VALIDATE'
import json, os, sys
from pathlib import Path
cfg = json.loads(Path(sys.argv[1]).read_bytes())
if not (cfg["allow_https"] == ["auth.openai.com", "chatgpt.com"] and cfg["observer_uid"] == 995
        and cfg["network_namespace"] == sys.argv[2] and cfg["host_namespace_inode"] == os.stat("/proc/self/ns/net").st_ino
        and Path(sys.argv[3]).read_text() == "nameserver " + cfg["resolver"] + "\noptions timeout:2 attempts:2\n"
        and cfg["deny_probes"]["lan"]["port"] == 8080 and cfg["deny_probes"]["outside_allowlist"]["port"] == 443):
    raise SystemExit("Recursos ajenos al perfil de red autorizado")
VALIDATE
if [[ $1 == --comprobar ]]; then exit 0; fi
[[ -t 0 && -t 1 && -t 2 ]] || { echo 'Se requiere una terminal privada' >&2; exit 5; }
# El código solo se interpreta después del descenso a la cuenta aislada.
sudo /usr/bin/systemd-run --quiet --wait --collect --pipe --uid=atlas-observer --unit=atlas-tfg-cuenta \
    --property=RuntimeDirectory=atlas-tfg-cuenta --property=RuntimeDirectoryMode=0700 \
    --property="NetworkNamespacePath=$net" --property='TemporaryFileSystem=/run:ro /srv:ro' \
    --property="BindReadOnlyPaths=$net $relay $dns:$(realpath -e /etc/resolv.conf)" \
    --property="BindPaths=/run/atlas-tfg-cuenta:$home $home/.codex" \
    --property=ProtectProc=invisible --property='RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6' \
    --property=NoNewPrivileges=yes --property=CapabilityBoundingSet= --property=UMask=0077 --property=LimitCORE=0 \
    --property=ProtectHome=yes --property=ProtectSystem=strict \
    --property=PrivateTmp=yes --property=PrivateDevices=yes --property=RuntimeMaxSec=1050 \
    /usr/bin/env -i HOME="$home" CODEX_HOME="$home/.codex" PATH=/usr/bin:/bin LANG=C.UTF-8 \
    /usr/bin/bash -s -- "$egress" "$settings" "$bin" "$quota" "$relay" <<'ACCOUNT'
set -euo pipefail
umask 077
test "$(id -u)" = 995
test "$(stat -c '%u:%a' -- "$HOME")" = 995:700
mountpoint -q "$HOME"
for path in /run/docker.sock /run/systemd/private /run/dbus/system_bus_socket /run/user/1000 \
            /srv/atlas-tfg/{operator,atlas-custody,atlas-runner,project-view,observer-grants} "$HOME/development"; do
    [[ ! -r $path && ! -w $path && ! -x $path ]] || exit 6
done
/usr/bin/python3 -IB "$5" --verificar "$2"
/usr/bin/python3 -IB "$1" "$2"
test ! -L "$CODEX_HOME"
test "$(stat -c '%u:%a' -- "$CODEX_HOME")" = 995:700
test -w "$CODEX_HOME" && mountpoint -q "$CODEX_HOME" || exit 7
logs=$(mktemp -d)
cd "$logs"
if [[ ! -e $CODEX_HOME/auth.json && ! -L $CODEX_HOME/auth.json ]]; then
    "$3" -c 'forced_login_method="chatgpt"' -c 'cli_auth_credentials_store="file"' \
        -c "log_dir=\"$logs\"" login --device-auth </dev/null
fi
test ! -L "$CODEX_HOME/auth.json"
test "$(stat -c '%u:%a' -- "$CODEX_HOME/auth.json")" = 995:600
/usr/bin/python3 -IB "$4"
ACCOUNT
