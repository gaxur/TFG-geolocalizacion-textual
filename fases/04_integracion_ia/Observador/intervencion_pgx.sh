#!/usr/bin/env bash
# Desde la raíz del proyecto. --aplicar queda reservado a la administración de PGX.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin
die() { echo 'Uso: bash intervencion_pgx.sh --prever|--aplicar --solo-red|--cuenta | --prever --solo-sonda' >&2; exit 2; }
[[ $# -ge 2 && ( $1 == --prever || $1 == --aplicar ) ]] || die
action=$1
shift
source_file=fases/04_integracion_ia/Observador/aprovisionar.py
impl=afcf1df866d8094071c925b582e30bfd762f7f3987197ba55e94c433e1912334
relay=fases/04_integracion_ia/Observador/egreso_aislado.py
relay_sha=9188a0a3cf5952867fee26310a21d6ae7b25517069dcbcce4907d929adfdaef7
scope=/dev/null
mode=$1
account=fases/04_integracion_ia/Observador/comprobar_cuenta.sh
account_sha=2ec26b0a9d23808d3fac52aedc303dc0ebc1429753de9b2ba2555f8491e3da7e
case $1 in
    --solo-red|--cuenta)
        shift
        [[ $# == 0 ]] || die
        if [[ $mode == --cuenta ]]; then
            printf '%s  %s\n' "$account_sha" "$account" | sha256sum --strict -c -
            if [[ $action == --aplicar ]]; then
                [[ -t 0 && -t 1 && -t 2 ]] || { echo 'Se requiere una terminal privada' >&2; exit 5; }
                if [[ -e /run/atlas-tfg/observer-netns ]]; then
                    exec /usr/bin/bash "$account" --cuenta
                fi
            fi
        fi
        # Solo nuestra interfaz LAN y los dos resolutores de PGX contrastados en el ensayo.
        [[ -n $ATLAS_PGX_DNS_1 && -n $ATLAS_PGX_DNS_2 ]] || exit 3
        dns=$(/usr/bin/resolvectl dns enP7s7 | awk -v a="$ATLAS_PGX_DNS_1" -v b="$ATLAS_PGX_DNS_2" '{for(i=1;i<=NF;i++)if($i==a || $i==b){print $i;exit}}')
        [[ -n $dns ]] || { echo 'No está disponible el DNS contrastado' >&2; exit 3; }
        lan=$(/usr/sbin/ip -4 route get "$dns" | awk '/ dev enP7s7 / {for(i=1;i<NF;i++)if($i=="src"){print $(i+1);exit}}')
        [[ -n $lan ]] || { echo 'Interfaz de PGX divergente' >&2; exit 3; }
        args=(--red "$dns" "$lan")
        ;;
    --solo-sonda)
        [[ $# == 1 && $action == --prever ]] || { echo 'Sonda consumida. No volver a emitir.' >&2; exit 3; }
        scope=.runtime/atlas-1647-1512/compartida.json
        seal=46884857f362142a06b2ea76b4eb32d52dc2fb92106d4ab9c431e8390dab7d0a
        args=(--sonda-sha256 "$seal")
        ;;
    *) die ;;
esac
printf '%s  %s\n' "$relay_sha" "$relay" | sha256sum --strict -c -
printf '%s  %s\n' "$impl" "$source_file" | sha256sum --strict -c -
if [[ $scope != /dev/null ]]; then printf '%s  %s\n' "$seal" "$scope" | sha256sum --strict -c -; fi
/usr/bin/python3 -IB "$source_file" "${args[@]}" < "$scope"
[[ $action == --aplicar ]] || exit 0
# El intérprete privilegiado comprueba los bytes que interpreta sin importar del checkout.
# PGX debe revisar la orden completa, los dos sellos y la política antes de aprobar.
size=$(stat -c %s "$source_file")
cat -- "$source_file" "$relay" | sudo /usr/bin/python3 -IB -c '
import hashlib,sys
size=int(sys.argv.pop(1))
expected=sys.argv.pop(1)
if not 0 < size <= 32768: sys.exit("Tamaño divergente")
code=sys.stdin.buffer.read(size)
if hashlib.sha256(code).hexdigest()!=expected: sys.exit("Aprovisionador divergente")
exec(compile(code,"aprovisionar.py","exec"))
' "$size" "$impl" "${args[@]}" --aplicar
if [[ $mode == --cuenta ]]; then
    exec /usr/bin/bash "$account" --cuenta
fi
