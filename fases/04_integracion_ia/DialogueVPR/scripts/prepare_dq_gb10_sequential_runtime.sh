#!/usr/bin/env bash
# Materializa una copia operativa junto al runtime DQ56 de referencia.
set -euo pipefail
independent=false
exact_repetition=false
compact_history=false
while [[ ${1:-} == --* ]]; do
  case "$1" in
    --independent-python) independent=true ;;
    --exact-question-repetition) exact_repetition=true ;;
    --compact-observer-history) compact_history=true; exact_repetition=true ;;
    *) break ;;
  esac
  shift
done
if [[ $# != 2 || ! -d "$1" || -e "$2" || -L "$2" ]]; then
  printf 'Uso: %s [--independent-python] [--exact-question-repetition|--compact-observer-history] RUNTIME_DQ56_EXISTENTE DESTINO_NUEVO\n' "$0" >&2
  exit 2
fi
project=$(cd "$(dirname "$0")/../../../.." && pwd -P)
source_root=$(realpath -e -- "$1")
destination=$(realpath -m -- "$2")
staging=$(mktemp -d "$(dirname "$destination")/.dq56-sequential.XXXXXX")
trap 'rm -rf -- "$staging"' EXIT
cp -a -- "$source_root/." "$staging/"
dq="$project/fases/04_integracion_ia/DialogueVPR/parches"
observer="$project/fases/04_integracion_ia/Observador/parches"
# El generador del perfil de PGX también usa el parche secuencial de scripts.
changes=(
  "$project/scripts/dialogue_dq_sequential_runtime.patch"
  "$dq/dialogue_dq_fixed_pedestrian_signs.patch"
  "$dq/dialogue_dq_iterative_context.patch"
  "$observer/dialogue_dq_observer_prompt.patch"
  "$observer/dialogue_dq_concise_observer.patch"
  "$observer/dialogue_dq_anchored_observer.patch"
)
if [[ $exact_repetition == true ]]; then
  # El ensayo parte del runtime v4 ya preparado y conserva su prompt.
  patch --dry-run --force --reverse -d "$staging" -p1 < "$observer/dialogue_dq_anchored_observer.patch" >/dev/null
  changes=()
fi
for change in "${changes[@]}"; do
  # El parche del observador ocupa el contexto del diff iterativo en copias acumuladas.
  if [[ $change == "$dq/dialogue_dq_iterative_context.patch" ]] &&
    rg -Fq 'history_text["text"] = dq_iterative_context.render(request)' "$staging/research/dq_pilot_gb10_runtime_v1.py"; then
    continue
  fi
  if ! patch --dry-run --force --reverse -d "$staging" -p1 < "$change" >/dev/null; then
    patch --batch --forward -d "$staging" -p1 < "$change"
  fi
done
if [[ $independent == true ]]; then
  change="$dq/dialogue_dq_independent_python.patch"
  if ! patch --dry-run --force --reverse -d "$staging" -p1 < "$change" >/dev/null; then
    patch --batch --forward -d "$staging" -p1 < "$change"
  fi
  cp -- "$project/scripts/f53_independent_runtime.py" "$staging/scripts/"
fi
if [[ $exact_repetition == true ]]; then
  change="$dq/dialogue_dq_exact_question_repetition.patch"
  if ! patch --dry-run --force --reverse -d "$staging" -p1 < "$change" >/dev/null; then
    patch --batch --forward -d "$staging" -p1 < "$change"
  fi
  cp -- "$project/scripts/dq_exact_question_repetition.py" "$staging/scripts/"
fi
if [[ $compact_history == true ]]; then
  change="$observer/dialogue_dq_compact_observer_history.patch"
  if ! patch --dry-run --force --reverse -d "$staging" -p1 < "$change" >/dev/null; then
    patch --batch --forward -d "$staging" -p1 < "$change"
  fi
fi
for path in scripts/dq_gb10_sequential_backend.py scripts/dq_gb10_ats_q1.py \
  scripts/run_gb10_ats_probe.py scripts/run_qwen3_gb10_load_worker.py \
  scripts/probe_qwen3_safetensors_dropbehind.py src/tfg_phase0/dialogue_vpr_phase_trace.py \
  src/tfg_phase0/dq_flexible_abstention.py src/tfg_phase0/dq_iterative_context.py; do
  cp -- "$project/$path" "$staging/$path"
done
mv -Tn -- "$staging" "$destination"
[[ ! -d "$staging" ]]
