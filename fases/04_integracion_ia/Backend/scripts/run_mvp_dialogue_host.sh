#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../../.."
project=$PWD
source_root=${ATLAS_DIALOGUE_NATIVE_SOURCE:-$project/.runtime/dq-flex-batch-development/source-qwen-cartographic-blocks-traced}
runtime=${ATLAS_DIALOGUE_NATIVE_ROOT:-$project/.runtime/mvp-native}
spatial=${ATLAS_DIALOGUE_SPATIAL_PATCH:-$project/.runtime/dq-flex-es-spatial-validator-01/spatial-validator.patch}
python=${ATLAS_DIALOGUE_HOST_PYTHON:-/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python}
if [[ ! -f "$runtime/.atlas-runtime-ready" ]]; then
  staging=$(mktemp -d "$(dirname "$runtime")/.mvp-native.XXXXXX")
  trap 'rm -rf -- "$staging"' EXIT
  cp -a "$source_root/." "$staging/"
  cp "$project/src/tfg_phase0/dq_flexible_abstention.py" "$staging/src/tfg_phase0/"
  (
    cd "$staging"
    patch --force --dry-run --reverse -p1 < "$project/scripts/dialogue_cartographic_qwen_phase_trace.proposed.patch"
    if ! patch --force --dry-run --reverse -p1 < "$spatial"; then
      patch --batch --forward -p1 < "$spatial"
    fi
    patch --batch --forward -p1 < "$project/scripts/dialogue_flexible_abstention.patch"
  )
  touch "$staging/.atlas-runtime-ready"
  mv -T "$staging" "$runtime"
fi
(
  cd "$runtime"
  patch --force --dry-run --reverse -p1 < "$project/scripts/dialogue_cartographic_qwen_phase_trace.proposed.patch"
  patch --force --dry-run --reverse -p1 < "$spatial"
  cmp "$project/src/tfg_phase0/dq_flexible_abstention.py" src/tfg_phase0/dq_flexible_abstention.py
  compact_patch="$project/scripts/dialogue_compact_abstention.patch"
  if ! patch --force --dry-run --reverse -p1 < "$compact_patch"; then
    patch --force --dry-run --reverse -p1 < "$project/scripts/dialogue_flexible_abstention.patch"
    patch --batch --dry-run --forward -p1 < "$compact_patch"
    patch --batch --forward -p1 < "$compact_patch"
  fi
) >&2
adaptive_patch="$project/scripts/dialogue_profile_b_adaptive.patch"
(
  cd "$runtime"
  if ! patch --force --dry-run --reverse -p1 < "$adaptive_patch"; then
    patch --batch --dry-run --forward -p1 < "$adaptive_patch"
    patch --batch --forward -p1 < "$adaptive_patch"
  fi
) >&2
units_patch="$project/scripts/dialogue_qwen_flexible_units.patch"
replacement_patch="$project/scripts/dialogue_qwen_replacement_review.patch"
v4_patch="$project/scripts/dialogue_qwen_flexible_v4.patch"
append_patch="$project/scripts/dialogue_operational_append.patch"
general_patch="$project/scripts/dialogue_general_append.patch"
(
  cd "$runtime"
  if ! patch --force --dry-run --reverse -p1 < "$general_patch"; then
    if ! patch --force --dry-run --reverse -p1 < "$append_patch"; then
      if ! patch --force --dry-run --reverse -p1 < "$v4_patch"; then
        if ! patch --force --dry-run --reverse -p1 < "$replacement_patch"; then
          if ! patch --force --dry-run --reverse -p1 < "$units_patch"; then
            patch --batch --dry-run --forward -p1 < "$units_patch"
            patch --batch --forward -p1 < "$units_patch"
          fi
          patch --batch --dry-run --forward -p1 < "$replacement_patch"
          patch --batch --forward -p1 < "$replacement_patch"
        fi
        patch --batch --dry-run --forward -p1 < "$v4_patch"
        patch --batch --forward -p1 < "$v4_patch"
      fi
      patch --batch --dry-run --forward -p1 < "$append_patch"
      patch --batch --forward -p1 < "$append_patch"
    fi
    patch --batch --dry-run --forward -p1 < "$general_patch"
    patch --batch --forward -p1 < "$general_patch"
  fi
  for source in dialogue_append_admission.py dialogue_text_blocks.py qwen_cartographic_blocks.py; do
    cmp "$project/src/tfg_phase0/$source" "src/tfg_phase0/$source"
  done
) >&2
export ATLAS_DIALOGUE_NATIVE_ROOT="$runtime"
export PYTHONPATH="$project:$runtime"
export ATLAS_MVP_MODE=real HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 CUDA_VISIBLE_DEVICES=''
export ATLAS_DIALOGUE_ROOT=${ATLAS_DIALOGUE_ROOT:-$project/.runtime/mvp-real/sessions}
socket=${ATLAS_DIALOGUE_SOCKET:-$project/.runtime/mvp-real/socket/api.sock}
mkdir -p "$(dirname "$socket")"
# Uvicorn owns the socket. The frontend mounts only its directory in real mode.
args=(backend.atlas_api.main:create_app --factory --uds "$socket" --workers 1)
if [[ -n ${ATLAS_DIALOGUE_HOST_SUPPORT_SITE:-} ]]; then
  exec "$python" -c '
import runpy
import sys
from pathlib import Path

support = Path(sys.argv[1]).resolve(strict=True)
if not support.is_dir() or "vllm-docker" in support.parts:
    raise SystemExit("Dependencias de apoyo del supervisor divergentes")
sys.path.append(str(support))
sys.argv = ["uvicorn", *sys.argv[2:]]
runpy.run_module("uvicorn", run_name="__main__")
' "$ATLAS_DIALOGUE_HOST_SUPPORT_SITE" "${args[@]}"
fi
exec "$python" -m uvicorn "${args[@]}"
