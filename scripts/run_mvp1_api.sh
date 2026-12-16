#!/usr/bin/env bash
set -euo pipefail

if [[ ${ATLAS_MVP_MODE:-retrieval} == retrieval ]]; then
  : "${CLIP_WEIGHTS_PATH:?CLIP_WEIGHTS_PATH es obligatorio}"
  : "${ATLAS_CVG_UTILS_SHA256:?ATLAS_CVG_UTILS_SHA256 es obligatorio}"
fi

HOST=${ATLAS_API_HOST:-127.0.0.1}
PORT=${ATLAS_API_PORT:-8000}

case "${ATLAS_API_ENTRYPOINT:-mvp}" in
  mvp) atlas_entrypoint=backend.atlas_api.main:create_app ;;
  application) atlas_entrypoint=backend.atlas_api.application_main:create_app ;;
  *) printf '%s\n' 'ATLAS_API_ENTRYPOINT debe ser mvp o application.' >&2; exit 2 ;;
esac

exec uvicorn "$atlas_entrypoint" \
  --factory \
  --host "$HOST" \
  --port "$PORT" \
  --workers 1
