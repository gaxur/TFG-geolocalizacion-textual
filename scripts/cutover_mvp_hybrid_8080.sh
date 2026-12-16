#!/usr/bin/env bash
# Publicación reversible del contenedor Nginx en el mismo puerto local.
set -euo pipefail
umask 077

project=$(cd "$(dirname "$0")/.." && pwd -P)
work="${ATLAS_HYBRID_FRONTEND_DIR:-$project/.runtime/mvp-general-development/h33-hybrid-checkpoint-20261203/web-validation}"
old=7144aa92895d34b8e3c84be3cc339a696808de3d4b5755631c5fbf1b70a4915a
image=sha256:e7ab92b720079852aae6d7e2c8704a1793035846b74718dede04a57c0006cf99
new=atlas-dialogue-hybrid-8080
endpoint=http://127.0.0.1:8080
map_assets="$project/data/processed/map-assets"
protected_question_policy="${ATLAS_HYBRID_DQ_POLICY:-dq-flexible-admission-v8}"

case "$protected_question_policy" in
  dq-physical-contrast-bounded-v2|dq-flexible-admission-v1|dq-flexible-admission-v2|dq-flexible-admission-v3|dq-flexible-admission-v4|dq-flexible-admission-v6|dq-flexible-admission-v7|dq-flexible-admission-v8|dq-flexible-admission-v8-directed-first|dq-flexible-admission-v9-clause) ;;
  *) printf '%s\n' "Política de preguntas de aceptación desconocida." >&2; exit 2 ;;
esac

baseline_container() {
  test "$(docker container inspect "$old" --format '{{.Name}}')" = /atlas-dialogue-general-development-web &&
  test "$(docker container inspect "$old" --format '{{.Image}}')" = "$image" &&
  test "$(docker container inspect "$old" --format '{{(index (index .HostConfig.PortBindings "8080/tcp") 0).HostIp}}:{{(index (index .HostConfig.PortBindings "8080/tcp") 0).HostPort}}')" = 127.0.0.1:8080
}

baseline() {
  baseline_container
  test -s "$work/build/index.html"
  (cd "$work" && sha256sum --quiet --strict -c frontend.sha256)
  docker image inspect "$image" >/dev/null
}

check_profile() {
  jq -e --argjson require_dialogue "${1:-true}" --argjson require_cpu "${2:-false}" '
    .available and .source == "supervised" and .interactive_available and .refinement_available
    and .search_area.catalog_identity.candidate_count == 1671
    and (if $require_cpu then .profile.retrieval == "CrossText2Loc/CPU/FP32/direct_mmap_text"
      else (.profile.retrieval | test("^CrossText2Loc/(CPU|CUDA)/FP32/direct_mmap_text$")) end)
    and (.profile.qwen_text_profile == "gb10_ats" or .profile.qwen_text_profile == "gb10_ats_contextual")
    and (if $require_dialogue then
      .dialogue_available and .profile.dq_pilot_profile == "gb10_ats_sequential"
      and (.profile.dq_recovery_policy == "dq-physical-contrast-bounded-v1"
        or .profile.dq_recovery_policy == "dq-physical-contrast-bounded-v2"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v1"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v2"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v3"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v4"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v6"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v7"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v8"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v8-directed-first"
        or .profile.dq_recovery_policy == "dq-flexible-admission-v9-clause")
      else true end)
    and .profile.vlm_profile == "gb10_ats_joint" and .profile.vlm_prefill_mlp_tokens == 256
  ' >/dev/null
}

published_candidate() {
  test "$(docker container inspect "$new" --format '{{index .Config.Labels "org.atlas-tfg.cutover.baseline"}}')" = "$old" &&
  test "$(docker container inspect "$new" --format '{{.Image}}')" = "$image" &&
  test "$(docker container inspect "$new" --format '{{(index (index .HostConfig.PortBindings "8080/tcp") 0).HostIp}}:{{(index (index .HostConfig.PortBindings "8080/tcp") 0).HostPort}}')" = 127.0.0.1:8080
}

variant_modules() {
  case "$1" in
    V01) printf '%s\n' '{"dialogue":false,"osm":false,"vlm":false}' ;;
    V02) printf '%s\n' '{"dialogue":false,"osm":true,"vlm":false}' ;;
    V03) printf '%s\n' '{"dialogue":false,"osm":false,"vlm":true}' ;;
    V04) printf '%s\n' '{"dialogue":false,"osm":true,"vlm":true}' ;;
    V05) printf '%s\n' '{"dialogue":true,"osm":false,"vlm":false}' ;;
    V06) printf '%s\n' '{"dialogue":true,"osm":true,"vlm":false}' ;;
    V07) printf '%s\n' '{"dialogue":true,"osm":false,"vlm":true}' ;;
    V08) printf '%s\n' '{"dialogue":true,"osm":true,"vlm":true}' ;;
    *) return 2 ;;
  esac
}

valid_uuid() {
  [[ "$1" =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
}

private_api() {
  local socket_dir
  socket_dir=$(realpath -e -- "$1")
  socket="$socket_dir/api.sock"
  test -S "$socket"
  curl -fsS --noproxy '*' --max-time 10 --unix-socket "$socket" http://localhost/api/v1/health/ready >/dev/null
  curl -fsS --noproxy '*' --max-time 10 --unix-socket "$socket" http://localhost/api/v1/dialogue/settings |
    check_profile "${2:-true}" "${3:-false}"
}

check_protected_profile() {
  jq -e --arg dq_policy "$protected_question_policy" '
      .profile.atlas_dispatch_stages == ["osm", "question", "retrieval", "text", "vlm"]
         and .profile.vlm_max_views == 4
         and .profile.qwen_text_profile == "gb10_ats_contextual"
         and .profile.qwen_units_prompt_version == "dialogue-en-cartographic-flexible-units-v5"
         and .profile.dq_recovery_policy == $dq_policy' >/dev/null
}

variant_success() {
  jq -e --arg id "$1" --argjson modules "$2" '
    (if $modules.dialogue then 3 else 0 end) as $rounds
    | .operations as $attempts
    | .id == $id and .status == "completed" and .source == "supervised"
      and .stop_code == (if $modules.dialogue then "MAX_ROUNDS" else "DIALOGUE_DISABLED" end)
      and .completed_rounds == $rounds and (.turns | length) == $rounds
      and [.rankings[].round] == [range(0; $rounds + 1)]
      and all(.turns[]; (.answer | type) == "string" and (.answer | length) > 0)
      and .final_ranking.final == true and .final_ranking.round == $rounds
      and [.final_ranking.results[].rank] == [range(1; 11)]
      and ([.final_ranking.results[].candidate_id] | unique | length) == 10
      and .interactive_modules == $modules
      and all([(.refinement_states // {}) | to_entries[] | .value][]; . != "technical_failure")
      and (.evidence | length) == $rounds and all(.evidence[]; length >= 9)
      and all(range($attempts | length); . as $index
        | $attempts[$index] as $attempt
        | $attempt.released == true and (
          $attempt.status == "SUCCEEDED" or (
            $attempt.operation.stage == "vlm"
            and ($attempt.status == "STOPPED_MEMORY" or $attempt.status == "PREFLIGHT_FAILED")
            and any($attempts[$index + 1:][];
              .status == "SUCCEEDED" and .released == true
              and .operation.stage == $attempt.operation.stage
              and .operation.round == $attempt.operation.round
              and .operation.session_id == $attempt.operation.session_id
              and .operation.input_sha256 == $attempt.operation.input_sha256
              and .operation.operation_id != $attempt.operation.operation_id))))
      and ([$attempts[] | select(.status == "SUCCEEDED") | .operation | [.stage, .round]] ==
        ([range($rounds) as $round | ["text", $round], ["retrieval", $round], ["question", $round]]
         + [["text", $rounds], ["retrieval", $rounds]]
         + (if $modules.osm then [["osm", $rounds]] else [] end)
         + (if $modules.vlm then [["vlm", $rounds]] else [] end)))
  ' >/dev/null
}

uniform_retrieval() {
  jq -e '
    [.operations[] | select(.operation.stage == "retrieval")] as $retrieval
    | ($retrieval | length > 0) and all($retrieval[];
        .retrieval_profile == {device:"CPU", dtype:"float32", threads:4})
  ' >/dev/null
}

protected_variant() {
  jq -e --arg id "$1" --arg dq_policy "$protected_question_policy" '
    .operations as $active
    | .question_recovery_attempts as $retries
    | .refinement_states as $refinements
    | ($active | length > 0) and all($active[];
        .operation.session_id == $id and (.atlas_release_verified == true or (
          .operation.stage == "vlm" and .status == "SUCCEEDED" and .released == true
          and ((.no_inference_fallback == "no_admitted_visual_claim" and $refinements.vlm == "fallback")
            or (.no_inference_fallback == "no_quality_admitted_view" and $refinements.vlm == "coverage_missing"))) or (
          .operation.stage == "osm" and .status == "SUCCEEDED" and .released == true and $refinements.osm == "fallback"
          and (.no_inference_fallback == "f53_coverage_blocked" or .no_inference_fallback == "no_effective_osm_signal"))))
      and ($retries | type == "array")
      and (if ($dq_policy | startswith("dq-flexible-admission-")) then
        .question_policy == $dq_policy
        and (.question_admissions | type == "array")
        and ([.question_admissions[]?.round] == [range(1; .completed_rounds + 1)])
        and all(.question_admissions[]?; .level == "A" or .level == "B")
      else true end)
      and ([$retries[].round] | length == (unique | length))
      and ([$active[].operation.operation_id, $retries[].operation_id] | length == (unique | length))
      and all($retries[]; . as $retry
        | .session_id == $id and .stage == "question"
          and (.round | type) == "number"
          and (.operation_id | type) == "string" and (.operation_id | length) > 0
          and .released == true and .atlas_release_verified == true
          and ((.category == "semantic" and .code == "INVALID_QUESTION"
                and (.status == "SUCCEEDED" or .status == "INVALID_QUESTION"))
            or (.category == "computational" and .code == "STOPPED_MEMORY" and .status == "STOPPED_MEMORY"))
          and ([$active[] | select(.operation.stage == "question" and .operation.round == $retry.round)]
            | length == 1))
  ' >/dev/null
}

variant_report() {
  local variant=$1 uuid=$2 modules=$3 session=$4 completed=false uniform_ct2l=false
  if variant_success "$uuid" "$modules" <<< "$session"; then completed=true; fi
  if uniform_retrieval <<< "$session"; then uniform_ct2l=true; fi
  jq -c --arg variant "$variant" --arg id "$uuid" --argjson modules "$modules" \
    --argjson completed "$completed" --argjson uniform_ct2l "$uniform_ct2l" '
    [(.refinement_states // {}) | to_entries[] | select(.value == "fallback" or .value == "coverage_missing") | .key] as $fallbacks
    | {variant: $variant, id: $id, status, stop_code, completed_rounds, uniform_ct2l: $uniform_ct2l,
       fallback_stages: $fallbacks, refinement_states, panel_coverage, outcome:
      (if .id != $id or .source != "supervised" or .interactive_modules != $modules then "sesion_incompatible"
       elif $completed and ($uniform_ct2l | not) then "perfil_no_acreditado"
       elif $completed and ($fallbacks | length) > 0 then "completado_con_fallback"
       elif $completed then "satisfactorio"
       elif $modules.dialogue and .status == "completed" and .stop_code == "DIALOGUE_PARTIAL_RANKING"
         and .completed_rounds >= 0 and .completed_rounds < 3
         and .dialogue_continuation.completed_rounds == .completed_rounds
         and .dialogue_continuation.exhausted_round == (.completed_rounds + 1)
         and .final_ranking.final == true and .final_ranking.round == .completed_rounds
         and [.final_ranking.results[].rank] == [range(1; 11)] then "dialogo_parcial"
       elif .status == "stopped" and .stop_code == "DIALOGUE_TECHNICAL_RECOVERY_EXHAUSTED"
         and (.technical_ranking.results | length) == 10
         and .technical_ranking.round == .rankings[-1].round
         and .technical_ranking.results == .rankings[-1].results then "cierre_tecnico"
       elif .status == "stopped" and .panel_coverage.technical_acquisition == true then "fallo_computacional"
       elif .status == "stopped" and (.stop_code == "DIALOGUE_NOT_STARTED_INSUFFICIENT_PANEL"
         or (.stop_code == "INCOMPLETE_PANEL" and .panel_coverage.technical_acquisition == false))
         then "cobertura_insuficiente"
       elif .status == "stopped" and .stop_code == "PREFLIGHT_FAILED" then "bloqueo_preflight"
       elif any((.refinement_states // {})[]; . == "technical_failure") then "fallo_computacional"
       elif .status == "stopped" and any(.operations[]?;
         .status == "STOPPED_MEMORY" or .status == "FAILED" or .status == "POSTFLIGHT_FAILED"
         or .status == "interrupted" or .released == false) then "fallo_computacional"
       elif $modules.dialogue and (.completed_rounds > 0)
         and (.status == "completed" or .status == "stopped" or .status == "cancelled") then "dialogo_parcial"
       elif .status == "completed" or .status == "stopped" or .status == "cancelled" then "fallo"
       else "pendiente" end)}
  ' <<< "$session"
}

restore() {
  baseline_container || return
  local candidate_exists=false
  if docker container inspect "$new" >/dev/null 2>&1; then
    published_candidate || return
    candidate_exists=true
    if [[ "$(docker container inspect "$new" --format '{{.State.Running}}')" == true ]]; then
      docker stop --time 15 "$new" >/dev/null || return
    fi
  fi
  docker start "$old" >/dev/null || return
  curl -fsS --noproxy '*' --max-time 8 --retry 5 --retry-connrefused --retry-delay 1 \
    "$endpoint/api/v1/health/ready" >/dev/null || return
  if [[ "$candidate_exists" == true ]]; then
    docker rm "$new" >/dev/null || return
  fi
  printf '%s\n' "8080 restaurado sobre el contenedor original."
}

lock_publication() {
  exec 9>"$project/.runtime/cutover-8080.lock"
  flock -n 9
}

proxy_arguments() {
  local socket_dir=$1
  proxy=(
    --pull never --user "$(id -u):$(id -g)" --read-only --tmpfs /tmp:rw,nosuid,nodev
    --entrypoint /usr/sbin/nginx
    -v "$socket_dir:/dialogue-operator:ro"
    -v "$work/build:/usr/share/nginx/html:ro"
    -v "$work/nginx-uds.conf:/etc/nginx/conf.d/default.conf:ro"
    -v "$project/docker/nginx-dialogue-hybrid.conf:/etc/nginx/atlas-nginx.conf:ro"
    -v "$map_assets:/usr/share/nginx/map-assets:ro"
  )
}

mode=${1:-check}
case "$mode" in
  check)
    baseline
    printf '%s\n' "Línea base de 8080, imagen y build verificadas."
    ;;
  start-variant)
    if [[ $# != 5 ]]; then
      printf '%s\n' "Uso: $0 start-variant DIRECTORIO_SOCKET VARIANTE UUID DESCRIPCION_TXT" >&2
      exit 2
    fi
    modules=$(variant_modules "$3")
    valid_uuid "$4"
    private_api "$2" "$(jq -r '.dialogue' <<< "$modules")" true
    jq -en --arg id "$4" --rawfile literal "$5" --argjson modules "$modules" '
      select(($literal | gsub("\\s"; "") | length) > 0)
      | {id: $id, description: ($literal | sub("\\r?\\n$"; "")), mode: "normal", modules: $modules}
    ' | curl -fsS --noproxy '*' --max-time 10 --unix-socket "$socket" -H 'Content-Type: application/json' --data-binary @- \
      http://localhost/api/v1/dialogue/interactive/sessions | jq '{id, status, stop_code, interactive_modules}'
    ;;
  open-supervised|verify-proxy)
    if [[ "$mode" == open-supervised ]]; then
      if [[ $# != 2 ]]; then
        printf '%s\n' "Uso: $0 open-supervised DIRECTORIO_EXPEDIENTE" >&2
        exit 2
      fi
      case_dir=$(realpath -e -- "$2")
      (cd "$case_dir" && sha256sum --quiet --strict -c SHA256SUMS)
      request="$case_dir/start-request.json"
      session_id=$(jq -er .id "$request")
      valid_uuid "$session_id"
      jq -e --slurpfile request "$request" '
        .ground_truth_used == false and .campaign_authorized == false
        and (.slots | length) == 1 and $request[0].mode == "normal"
        and (.slots[0] | .id == $request[0].id and .description == $request[0].description
             and .modules == $request[0].modules)' "$case_dir/scope.json" >/dev/null
      socket_dir=$(realpath -e -- "$(cat "$case_dir/socket-dir.txt")")
      private_api "$socket_dir" "$(jq -er '.modules.dialogue | tostring' "$request")" true
      response=$(curl -sS --noproxy '*' --unix-socket "$socket" --max-time 10 -w $'\n%{http_code}' \
        "http://localhost/api/v1/dialogue/sessions/$session_id")
      case "${response##*$'\n'}" in
        200)
          jq -e --slurpfile request "$request" '
            .id == $request[0].id and .description == $request[0].description
            and .interactive_modules == $request[0].modules' <<< "${response%$'\n'*}" >/dev/null
          session_action=session ;;
        404)
          jq -e '.error.code == "SESSION_NOT_FOUND"' <<< "${response%$'\n'*}" >/dev/null
          last_new_stage=$(jq -er .last_new_stage "$case_dir/scope.json")
          if (( $(date -u +%s) >= $(date -u -d "$last_new_stage" +%s) )); then
            printf '%s\n' "El permiso para comenzar una etapa ha caducado." >&2
            exit 1
          fi
          session_action=start ;;
        *) printf '%s\n' "La API privada no pudo comprobar la sesión." >&2; exit 1 ;;
      esac
      set -- "$mode" "$socket_dir" "$session_id"
    fi
    if [[ $# != 3 ]] && { [[ $# -lt 5 ]] || [[ "$4" != -- ]]; }; then
      printf '%s\n' "Uso: $0 verify-proxy DIRECTORIO_SOCKET UUID [-- COMANDO ARGUMENTOS]" >&2
      exit 2
    fi
    baseline
    valid_uuid "$3"
    socket_dir=$(realpath -e -- "$2")
    if [[ "$mode" == verify-proxy ]]; then private_api "$socket_dir" false; fi
    proxy_arguments "$socket_dir"
    probe=$(docker run --rm -d "${proxy[@]}" -p 127.0.0.1::8080 "$image" \
      -c /etc/nginx/atlas-nginx.conf -g 'daemon off;')
    trap 'docker stop --time 5 "$probe" >/dev/null' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    trap 'exit 129' HUP
    listen=$(docker port "$probe" 8080/tcp)
    [[ "$listen" =~ ^127\.0\.0\.1:[0-9]+$ ]]
    curl -fsS --noproxy '*' --retry 4 --retry-connrefused --max-time 8 \
      "http://$listen/api/v1/health/ready" >/dev/null
    if [[ "${session_action:-session}" == session ]] && ! awk '/^id: 2\r?$/ {found=1; exit} END{exit !found}' < <(
      curl -fsSN --noproxy '*' --max-time 8 -H 'Last-Event-ID: 1' \
        "http://$listen/api/v1/dialogue/sessions/$3/events" 2>/dev/null
    ); then
      printf '%s\n' 'La sesión no reanudó SSE con el evento 2.' >&2
      exit 1
    fi
    curl -fsS --noproxy '*' --max-time 8 "http://$listen/" >/dev/null
    printf '%s\n' "Proxy privado verificado con el mismo UID y socket del backend."
    if [[ "$mode" == open-supervised ]]; then
      printf 'Abrir http://%s/?%s=%s#dialogue\n' "$listen" "$session_action" "$session_id"
      read -r -p "Pulsa Intro para cerrar el proxy: " _
    elif [[ $# -gt 3 ]]; then
      export MVP_BASE_URL="http://$listen"
      shift 4
      "$@"
    fi
    ;;
  report-variants|verify-variants|verify-protected-variants|publish)
    if [[ $# != 10 ]]; then
      printf '%s\n' "Uso: $0 $mode DIRECTORIO_SOCKET V01_UUID V02_UUID V03_UUID V04_UUID V05_UUID V06_UUID V07_UUID V08_UUID" >&2
      exit 2
    fi
    baseline
    if [[ "$mode" == publish ]]; then lock_publication; fi
    require_atlas=false
    if [[ "$mode" == verify-protected-variants || "$mode" == publish ]]; then
      require_atlas=true
    fi
    socket_dir=$(realpath -e -- "$2")
    if [[ "$mode" == report-variants ]]; then
      private_api "$socket_dir" false
    else
      private_api "$socket_dir" true true
    fi
    if [[ "$require_atlas" == true ]] && ! curl -fsS --noproxy '*' --max-time 10 --unix-socket "$socket" \
      http://localhost/api/v1/dialogue/settings | check_protected_profile; then
      printf 'La aceptación requiere las cinco etapas protegidas, la política %s y un límite de cuatro vistas VLM.\n' "$protected_question_policy" >&2
      exit 1
    fi

    shift 2
    for uuid in "$@"; do
      valid_uuid "$uuid"
    done
    test "$(printf '%s\n' "$@" | sort -u | wc -l)" -eq 8
    verified_selector_run=false
    verified_visual_run=false
    for variant in V01 V02 V03 V04 V05 V06 V07 V08; do
      uuid=$1
      shift
      modules=$(variant_modules "$variant")
      if [[ "$mode" != report-variants ]]; then
        session=$(curl -fsS --noproxy '*' --max-time 10 --unix-socket "$socket" "http://localhost/api/v1/dialogue/sessions/$uuid")
        if ! variant_success "$uuid" "$modules" <<< "$session"; then
          printf 'La variante %s carece de un Top-10 final con las etapas supervisadas requeridas.\n' "$variant" >&2
          exit 1
        fi
        if ! uniform_retrieval <<< "$session"; then
          printf 'La variante %s carece de recibos CT2L CPU FP32 de cuatro hilos para todas sus rondas.\n' "$variant" >&2
          exit 1
        fi
        if [[ "$require_atlas" == true ]] && ! protected_variant "$uuid" <<< "$session"; then
          printf 'La variante %s carece de recibos de liberación de Atlas para esta sesión.\n' "$variant" >&2
          exit 1
        fi
        if jq -e 'any(.operations[]; .operation.stage == "vlm"
          and .status == "SUCCEEDED" and .atlas_release_verified == true)' <<< "$session" >/dev/null; then
          verified_visual_run=true
        fi
        if jq -e 'any(.operations[]; .operation.stage == "osm"
          and .status == "SUCCEEDED" and .atlas_release_verified == true)' <<< "$session" >/dev/null; then
          verified_selector_run=true
        fi
        continue
      fi
      url="http://localhost/api/v1/dialogue/sessions/$uuid"
      if response=$(curl -sS --noproxy '*' --max-time 10 --unix-socket "$socket" -w $'\n%{http_code}' "$url"); then
        http_status=${response##*$'\n'}
        session=${response%$'\n'*}
      else
        http_status=000
      fi
      if [[ "$http_status" != 200 ]]; then
        jq -nc --arg variant "$variant" --arg id "$uuid" --arg http "$http_status" '
          {variant: $variant, id: $id, http_status: $http,
           outcome: (if $http == "404" then "pendiente" else "fallo_consulta" end)}
        '
        continue
      fi
      variant_report "$variant" "$uuid" "$modules" "$session"
    done
    if [[ "$mode" == report-variants ]]; then exit 0; fi
    if [[ "$require_atlas" == true && "$verified_visual_run" != true ]]; then
      printf '%s\n' "La matriz requiere al menos una inferencia VLM protegida y liberada." >&2
      exit 1
    fi
    if [[ "$require_atlas" == true && "$verified_selector_run" != true ]]; then
      printf '%s\n' "La matriz requiere al menos una inferencia del selector F5.3 protegida y liberada." >&2
      exit 1
    fi
    if [[ "$mode" == verify-protected-variants ]]; then
      printf '%s\n' "Ocho variantes verificadas con recibos de liberación de Atlas."
      exit 0
    fi
    if [[ "$mode" == verify-variants ]]; then
      printf '%s\n' "Ocho variantes verificadas mediante la API privada."
      exit 0
    fi

    test "$(docker container inspect "$old" --format '{{.State.Running}}')" = true
    curl -fsS --noproxy '*' --max-time 8 "$endpoint/api/v1/health/ready" >/dev/null
    proxy_arguments "$socket_dir"
    docker create "${proxy[@]}" --name "$new" -p 127.0.0.1:8080:8080 \
      --label "org.atlas-tfg.cutover.baseline=$old" \
      "$image" -c /etc/nginx/atlas-nginx.conf -g 'daemon off;' >/dev/null
    cutover_interrupted() {
      local status=$?
      trap - EXIT
      trap '' INT TERM HUP
      if ! restore; then
        printf '%s\n' "No se pudo restaurar 8080. Repite el comando rollback desde PGX." >&2
        exit 1
      fi
      exit "$status"
    }
    trap cutover_interrupted EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    trap 'exit 129' HUP
    docker stop --time 15 "$old" >/dev/null
    docker start "$new" >/dev/null
    curl -fsS --noproxy '*' --max-time 8 --retry 5 --retry-connrefused --retry-delay 1 \
      "$endpoint/api/v1/health/ready" >/dev/null
    curl -fsS --noproxy '*' --max-time 8 "$endpoint/api/v1/dialogue/settings" | check_profile true true
    curl -fsS --noproxy '*' --max-time 8 "$endpoint/api/v1/dialogue/settings" | check_protected_profile
    trap - EXIT INT TERM HUP
    printf '%s\n' "Perfil híbrido publicado en 127.0.0.1:8080."
    ;;
  rollback)
    lock_publication
    restore
    ;;
  *)
    printf '%s\n' "Uso: $0 {check|start-variant|open-supervised|verify-proxy|report-variants|verify-variants|verify-protected-variants|publish|rollback}" >&2
    exit 2
    ;;
esac
