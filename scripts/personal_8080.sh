#!/usr/bin/env bash
# Publicación reversible de Nginx en el 8080 de la LAN y de loopback.
set -Eeuo pipefail
umask 077
repo=$(cd -- "$(dirname "$0")/.." && pwd -P)
cd "$repo"
area="$repo/.runtime/mvp-general-development/personal-8080"
lan="$area/lan"
ip=$(jq -er .address "$lan/network.json")
net=$(jq -er .network "$lan/network.json")
url="http://$ip:8080"
previous=$(cat "$lan/anterior/container.id")
new=atlas-dialogue-personal-lan-8080
unit=atlas-dialogue-personal-8080.service
image=$(docker inspect -f '{{.Image}}' "$previous")
exec 9>"$repo/.runtime/cutover-8080.lock"
flock -n 9

previous_ready() {
  test "$(docker inspect -f '{{.Name}}' "$previous")" = /atlas-dialogue-personal-8080
  test "$(docker port "$previous" 8080/tcp)" = 127.0.0.1:8080
  curl -fsS --noproxy '*' --netrc-file "$area/credencial.netrc" --retry 4 --retry-connrefused \
    --max-time 5 http://127.0.0.1:8080/api/v1/dialogue/settings | jq -e '.personal_v08' >/dev/null
}
candidate() {
  test "$(docker inspect -f '{{.Id}}' "$new")" = "$(cat "$lan/container.id")"
  test "$(docker inspect -f '{{index .Config.Labels "org.atlas-tfg.personal.previous"}}' "$new")" = "$previous"
}
ready() {
  curl -fsS --noproxy '*' --retry 4 --retry-connrefused --max-time 6 "$1/api/v1/dialogue/settings" |
    jq -e '.available and .source == "supervised" and .personal_variants == true' >/dev/null
}
idle() {
  exec 8>"$area/admission.lock"
  flock -n -x 8 || { echo "Hay una petición en curso." >&2; return 1; }
  PYTHONPATH=scripts .venv-geo/bin/python -B -c 'from serve_personal_8080 import verify_idle; verify_idle(retire_exited=True)'
}
restore_previous() {
  docker stop "$new" >/dev/null || true
  docker start "$previous" >/dev/null
  previous_ready
}
prepare_frontend() {
  stage=$(mktemp -d "$lan/publicacion.XXXXXXXX")
  trap 'rm -rf -- "$stage"' EXIT
  PYTHONPATH=scripts .venv-geo/bin/python -B -c 'from personal_8080_case import verify_controller_sources; verify_controller_sources()'
  PYTHONPATH=. .venv-geo/bin/python -B -c 'from scripts.personal_review_runtime import model_directory, verified_assets; verified_assets(model_directory())'
  PYTHONPATH=. .venv-geo/bin/python -B tests/test_personal_question_review.py
  PYTHONPATH=scripts .venv-geo/bin/python -B tests/test_personal_8080_gateway.py
  (cd frontend && VITE_ATLAS_UI_MODE=ordinary VITE_ATLAS_API_BASE_URL=/api/v1 \
    ./node_modules/.bin/vite build --outDir "$stage/build") >"$stage/build.log" 2>&1
  echo ok >"$stage/build/healthz"
  local chrome=${CHROME_PATH:-} path
  if [[ -z "$chrome" ]]; then
    chrome=$(command -v chromium || command -v chromium-browser || true)
  fi
  if [[ -z "$chrome" ]]; then
    for path in "$repo"/.runtime/mvp-general-development/cierre-funcional-1209/browser/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell; do
      if [[ -x "$path" ]]; then chrome=$path; break; fi
    done
  fi
  CHROME_PATH="$chrome" node frontend/scripts/browser-personal-8080.mjs "$stage/build"
  (cd "$stage" && find build -type f -print0 | sort -z | xargs -0 sha256sum) > "$stage/frontend.sha256"
}
publish_frontend() {
  local file relative
  cp "$lan/build/index.html" "$stage/index.anterior"
  cp "$lan/frontend.sha256" "$stage/manifest.anterior"
  # El índice cambia al final. Las pestañas anteriores aún pueden descargar sus fragmentos.
  while IFS= read -r -d '' file; do
    relative=${file#"$stage/build/"}
    [[ "$relative" != index.html ]] || continue
    if [[ -f "$lan/build/$relative" ]] && cmp -s "$file" "$lan/build/$relative"; then continue; fi
    mkdir -p "$(dirname "$lan/build/$relative")"
    install -m 600 "$file" "$stage/asset.tmp"
    mv -f "$stage/asset.tmp" "$lan/build/$relative"
  done < <(find "$stage/build" -type f -print0)
  cp "$stage/frontend.sha256" "$stage/manifest.tmp"
  cp "$stage/build/index.html" "$stage/index.tmp"
  mv -f "$stage/index.tmp" "$lan/build/index.html"
  mv -f "$stage/manifest.tmp" "$lan/frontend.sha256"
  (cd "$lan" && sha256sum --quiet --strict -c frontend.sha256)
}
restore_frontend() {
  mv -f "$stage/index.anterior" "$lan/build/index.html"
  mv -f "$stage/manifest.anterior" "$lan/frontend.sha256"
}
published_index() {
  curl -fsS --noproxy '*' --max-time 6 "$1/" | cmp - "$lan/build/index.html"
}
ensure_gateway() {
  local expected
  expected=$(PYTHONPATH=scripts .venv-geo/bin/python -B -c 'from serve_personal_8080 import LOADED_VERSION; print(LOADED_VERSION)')
  if ! gateway_ready "$expected"; then
    idle
    systemctl --user restart "$unit"
    for _ in {1..20}; do
      if gateway_ready "$expected"; then return; fi
      sleep 0.3
    done
    echo "La pasarela del 8080 no ha cargado la versión comprobada." >&2
    return 1
  fi
}
gateway_ready() {
  (cd "$area/socket" && curl -fsS --noproxy '*' --unix-socket api.sock --max-time 4 \
    http://127.0.0.1/api/v1/health/ready 2>/dev/null) | jq -e --arg version "$1" '.gateway_version == $version' >/dev/null
}
case "${1:-estado}" in
  acceso) echo "$url/#dialogue" ;;
  pendientes) PYTHONPATH=scripts .venv-geo/bin/python -B -c 'from serve_personal_8080 import pending_questions; pending_questions()' ;;
  estado)
    docker ps --filter publish=8080 --format '{{.Names}} {{.Ports}}'
    if [[ $(docker inspect -f '{{.State.Running}}' "$new" 2>/dev/null) == true ]]; then
      candidate
      ready "$url"
      echo "$url/#dialogue"
    else
      previous_ready
      echo "Perfil anterior en loopback."
    fi ;;
  publicar)
    if [[ $(docker inspect -f '{{.State.Running}}' "$new" 2>/dev/null) == true ]]; then
      candidate
      live=true
    else
      previous_ready
      live=false
    fi
    prepare_frontend
    ensure_gateway
    (cd "$lan" && sha256sum --quiet --strict -c frontend.sha256)
    if "$live"; then
      trap 'if [[ -f "$stage/manifest.anterior" ]]; then restore_frontend; fi' ERR
      publish_frontend
      ready "$url"
      ready http://127.0.0.1:8080
      published_index "$url"
      trap - ERR
      echo "$url/#dialogue"
      exit 0
    fi
    publish_frontend
    gateway=$(docker network inspect bridge -f '{{(index .IPAM.Config 0).Gateway}}')
    # Un montaje de archivo en un contenedor existente mantiene el inodo.
    sed -e "s|{lan_ip}|$ip|g" -e "s|{lan_net}|$net|g" -e "s|{bridge_gateway}|$gateway|g" \
      docker/nginx-dialogue-lan.conf.template > "$lan/nginx.conf"
    (cd "$lan" && sha256sum --quiet --strict -c frontend.sha256)
    mounts=(--pull never --user "$(id -u):$(id -g)" --read-only --cap-drop ALL --security-opt no-new-privileges
      --tmpfs /tmp:rw,nosuid,nodev --entrypoint /usr/sbin/nginx -v "$area/socket:/dialogue-operator:ro"
      -v "$lan/build:/usr/share/nginx/html:ro" -v "$lan/nginx.conf:/etc/nginx/conf.d/default.conf:ro"
      -v "$repo/docker/nginx-dialogue-hybrid.conf:/etc/nginx/atlas-nginx.conf:ro"
      -v "$repo/data/processed/map-assets:/usr/share/nginx/map-assets:ro")
    docker run --rm --network none "${mounts[@]}" "$image" -t -c /etc/nginx/atlas-nginx.conf
    if ! docker inspect "$new" >/dev/null 2>&1; then
      docker create --name "$new" --restart unless-stopped --label "org.atlas-tfg.personal.previous=$previous" \
        "${mounts[@]}" -p 127.0.0.1:8080:8080 -p "$ip:8080:8080" "$image" -c /etc/nginx/atlas-nginx.conf -g 'daemon off;' > "$lan/container.id"
    fi
    candidate
    idle
    systemctl --user start "$unit"
    trap 'restore_previous' ERR
    trap 'restore_previous; exit 130' INT TERM HUP
    docker stop --time 15 "$previous" >/dev/null
    docker start "$new" >/dev/null
    ready "$url"
    ready http://127.0.0.1:8080
    published_index "$url"
    trap - ERR INT TERM HUP
    echo "$url/#dialogue" ;;
  revertir)
    if [[ $(docker inspect -f '{{.State.Running}}' "$previous") == true ]]; then previous_ready; exit; fi
    candidate
    idle
    trap 'docker stop "$previous" >/dev/null || true; docker start "$new" >/dev/null' ERR
    restore_previous
    trap - ERR
    echo "Restaurado el despliegue personal anterior en loopback." ;;
  *) echo "Uso: $0 {acceso|estado|pendientes|publicar|revertir}" >&2; exit 2 ;;
esac
