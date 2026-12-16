#!/usr/bin/env python3
"""Prepara dos despachos de desarrollo sobre A1 E1 y A2 E0."""

import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.run_ordinary_dialoguevpr import bound
from src.tfg_phase0.pgx_supervisor_dispatch import decode


BASE = ROOT / ".runtime/mvp-general-development"
OLD = BASE / "hybrid-accreditation-robustness-20261203"
NATIVE = BASE / "dq-observer-unnumbered-20261202/review-runtime/research"
MODULE = ROOT / "src/tfg_phase0/dq_question_alternatives.py"
ADMISSION = ROOT / "src/tfg_phase0/dq_question_admission.py"
STABILITY = ROOT / "backend/atlas_api/dialogue_passive_window.py"

FLEXIBLE = '''
_single_round = project_flexible_round

def project_flexible_round(raw, *, request, request_sha256, maximum=DEFAULT_MAX_INTERROGATIVES):
    count = request.get("question_recovery", {}).get("alternatives")
    if count is None:
        return _single_round(raw, request=request, request_sha256=request_sha256, maximum=maximum)
    from src.tfg_phase0.dq_question_alternatives import project_alternatives
    valid, rejected = project_alternatives(raw, request={**request, "question_alternatives": count},
        request_sha256=request_sha256, project=_single_round, error_type=DQPilotHostError, maximum=1)
    if not valid:
        raise DQPilotHostError(rejected[0]["reasons"])
    return {**valid[0]["projection"], "native_output_sha256": sha256_text(raw)}
'''

OBSERVER = '''
_single_observer = unnumbered_observer_prompt

def unnumbered_observer_prompt(native, request):
    count = request.get("question_recovery", {}).get("alternatives")
    task = _single_observer(native, request)
    if count is None:
        return task
    from src.tfg_phase0.dq_question_alternatives import prompt
    user = native["messages"][1]["content"][-1]
    original = "En <think> identifica los dos estados observados."
    task = prompt(task.partition(original)[0].strip(), count)
    user["text"] = user["text"].rpartition("\\n\\n")[0] + "\\n\\n" + task
    native["messages"][0]["content"] = (
        "Analiza las vistas internamente y sigue el formato indicado al final del mensaje. "
        "Cada pregunta debe poder responderse desde la posición del testigo."
    )
    return task
'''


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"No se pudo proyectar exactamente {old}")
    return source.replace(old, new, 1)


def prepare(work):
    if work.parent != BASE or work.exists():
        raise ValueError("Se requiere un expediente privado nuevo bajo la raíz de desarrollo")
    previous = decode((OLD / "protocol.json").read_bytes())
    runner_source = bound(previous["question_runner"])
    observer_source = bound(previous["observer_context"])
    work.mkdir(mode=0o700)
    observer = work / "observer-context.py"
    observer.write_text(observer_source.read_text() + OBSERVER)
    flexible = work / "flexible.py"
    flexible.write_text((NATIVE / "dq_pilot_flexible_v1.py").read_text() + FLEXIBLE)

    source = runner_source.read_text()
    source = replace(source, "    return scope, overlay", '''    from research import dq_pilot_flexible_v1, dq_pilot_gb10_runtime_v1
    replacement = load_candidate_flexible()
    dq_pilot_flexible_v1._single_round = replacement._single_round
    dq_pilot_flexible_v1.project_flexible_round = replacement.project_flexible_round
    dq_pilot_gb10_runtime_v1.project_flexible_round = replacement.project_flexible_round
    extra = {"question_admission_module": WORK / "dq_question_admission.py",
             "question_alternatives_module": WORK / "dq_question_alternatives.py"}
    v6.OVERLAYS.update({key: f"src/tfg_phase0/{path.name}" for key, path in extra.items()})
    overlay.update(extra, flexible_contract=WORK / "flexible.py")
    return scope, overlay''')
    source = replace(source, '            operation = operation_for(sid, "question", index, "supervised", question_input)',
                     '''            from src.tfg_phase0.dq_recovery_policy import VERSION
            question_input["question_recovery"] = {"version": VERSION, "retry": None,
                                                   "alternatives": scope_protocol["alternatives"][case_id]}
            operation = operation_for(sid, "question", index, "supervised", question_input)''')
    source = replace(source, '            worker.photo_exclusions = policy',
                     '            worker.question_recovery_policy = VERSION\n            worker.photo_exclusions = policy')
    source = replace(source, '    scope, overlay = configure()\n    from backend.atlas_api import dialogue_native',
                     '''    scope, overlay = configured
    from backend.atlas_api import dialogue_native''')
    source = replace(source, '            for label, file in overlay.items():\n                row, =',
                     '''            for label, file in overlay.items():
                if label in ("question_alternatives_module", "question_admission_module"):
                    mounts["profiles"]["dq-question"]["bindings"].append(
                        {"source": str(file), "target": str(native_root / targets[label]), "type": "file"})
                    continue
                row, =''')
    source = replace(source, '    main(sys.argv[1])', '''    from scripts.run_dq_alternative_control import run
    run(globals())''')
    runner = work / "run-question.py"
    runner.write_text(source)
    compile(source, str(runner), "exec")
    for path in (MODULE, ADMISSION, STABILITY):
        shutil.copyfile(path, work / path.name)

    for case in ("A1", "A2"):
        checkpoint = bound(previous["checkpoints"][case])
        directory = work / case
        sessions = directory / "sessions"
        sessions.mkdir(mode=0o700, parents=True)
        shutil.copyfile(checkpoint, sessions / checkpoint.name)
        index = 1 if case == "A1" else 0
        shutil.copyfile(bound(previous["panels"][case]), directory / f"panel-e{index}.json")
    now = datetime.now(timezone.utc)
    write_once(work / "protocol.json", {
        **previous, "parent": binding(OLD / "protocol.json"), "registered_at": now.isoformat(),
        "deadline": (now + timedelta(hours=2)).isoformat(), "question_runner": binding(runner),
        "observer_context": binding(observer), "recovery": {}, "maximum_new_generations_per_question": 1,
        "alternatives": {"A1": 2, "A2": 3}, "maximum_launches": 2, "downloads": 0,
        "sources": [binding(work / path.name) for path in (MODULE, ADMISSION, STABILITY)]
        + [binding(flexible), binding(ROOT / "scripts/run_dq_alternative_control.py")],
    })
    return binding(work / "protocol.json")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    args = parser.parse_args()
    print(prepare(args.workspace.resolve()))
