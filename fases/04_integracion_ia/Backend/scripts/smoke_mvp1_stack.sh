#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)
PORT=${ATLAS_API_PORT:-18000}
NAME=${ATLAS_API_CONTAINER_NAME:-atlas-mvp1-smoke}
OUTPUT=${ATLAS_SMOKE_OUTPUT:-results/generated/mvp1/http-stack-smoke.json}
LOG_FILE=$(mktemp /tmp/atlas-mvp1-stack.XXXXXX.log)

cleanup() {
  docker stop --timeout 30 "$NAME" >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

ATLAS_API_PORT="$PORT" ATLAS_API_CONTAINER_NAME="$NAME" "$ROOT/scripts/run_mvp1_api_docker.sh" >"$LOG_FILE" 2>&1 &
wrapper_pid=$!

for attempt in $(seq 1 60); do
  status=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/api/v1/health/ready" || true)
  if [[ "$status" == "200" ]]; then break; fi
  if ! kill -0 "$wrapper_pid" 2>/dev/null; then
    wait "$wrapper_pid"
  fi
  sleep 1
done
[[ "${status:-}" == "200" ]]

top_output=$(docker top "$NAME" -eo pid,ppid,args)
worker_count=$(TOP_OUTPUT="$top_output" python -c 'import os; print(sum("uvicorn backend.atlas_api.main:create_app" in line for line in os.environ["TOP_OUTPUT"].splitlines()))')
[[ "$worker_count" == "1" ]]

"$ROOT/.venv-geo/bin/python" "$ROOT/fases/04_integracion_ia/Backend/verificar_http.py" \
  --base-url "http://127.0.0.1:$PORT" \
  --api-only \
  --output "$ROOT/$OUTPUT"

cleanup
wait "$wrapper_pid" || true
trap - EXIT INT TERM
test -z "$(docker ps -q --filter name="$NAME")"
grep -q 'Application shutdown complete' "$LOG_FILE"
rm -f "$LOG_FILE"
echo "MVP.1 stack smoke: PASS"
