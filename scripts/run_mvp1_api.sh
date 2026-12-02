#!/usr/bin/env bash
set -euo pipefail

if [[ ${ATLAS_MVP_MODE:-retrieval} == retrieval ]]; then
  : "${CLIP_WEIGHTS_PATH:?CLIP_WEIGHTS_PATH es obligatorio}"
  : "${ATLAS_CVG_UTILS_SHA256:?ATLAS_CVG_UTILS_SHA256 es obligatorio}"
fi

HOST=${ATLAS_API_HOST:-127.0.0.1}
PORT=${ATLAS_API_PORT:-8000}

exec uvicorn backend.atlas_api.main:create_app \
  --factory \
  --host "$HOST" \
  --port "$PORT" \
  --workers 1
