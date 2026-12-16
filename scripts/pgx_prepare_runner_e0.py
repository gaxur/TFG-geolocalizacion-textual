#!/usr/bin/env python3
"""Abre una V01 de desarrollo por el backend instalado hasta su primera solicitud de permiso."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import pwd
import sys
from time import monotonic, sleep

RELEASE = Path("/opt/atlas-tfg/releases/operational-control")
sys.path.insert(0, str(RELEASE))

from backend.atlas_api.dialogue_catalogs import ExpansionSessions
from backend.atlas_api.dialogue_pgx import build_pgx_worker, load_pgx_worker_config
from backend.atlas_api.dialogue_workers import SequentialWorkers, StageStopped
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.expansion_profile import ExpansionProfile
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, must, valid_session

MODULES = {"dialogue": False, "osm": False, "vlm": False}


def prepare(runtime, view, record, session_root):
    config, _ = load_pgx_worker_config(runtime, allow_human_answers=True)
    spec = decode(bounded_file(record, 0))
    session_id = spec["id"]
    must(valid_session(session_id) and spec["modules"] == MODULES and spec["mode"] == "normal"
         and sha256(spec["description"].encode()).hexdigest() == spec["description_sha256"],
         "PGX_FIRST_TEXT_REQUEST_DIVERGENT")
    profile = ExpansionProfile(view, view / spec["profile"], spec["profile_sha256"])
    port = build_pgx_worker(config, profile, session_root.parent / "pgx-submissions")

    def request_ticket(operation, payload, _cancelled):
        must(operation["session_id"] == session_id and operation["stage"] == "text"
             and operation["round"] == 0 and operation["input_sha256"] == digest(payload),
             "PGX_FIRST_TEXT_REQUEST_DIVERGENT")
        port._ticket(operation)  # La ausencia emite el StagePending normal, con UUID y ready_file.
        raise StageStopped("PGX_FIRST_TICKET_ALREADY_PUBLISHED")

    workers = SequentialWorkers("supervised", {"text": request_ticket}, blocks.audit_clip)
    workers.flexible_units_only = True
    workers.cartographic_fidelity = True
    workers.protected_dispatch = True
    workers.qwen_units_prompt_version = blocks.SEGMENTED_UNITS_PROMPT_VERSION
    session_root.mkdir(parents=True, mode=0o700, exist_ok=True)
    must(all(p.name == session_id + ".json" for p in session_root.glob("*.json")), "PGX_FIRST_SESSION_BUSY")
    store = ExpansionSessions(session_root, workers, profile.area, experimental_root=session_root.parent / "historial",
                              dialogue_available=False, visual_profile="B_adaptive", visual_minimum=9,
                              admission_policy="general")
    try:
        store.start(session_id, spec["description"], "normal", MODULES)
        deadline = monotonic() + 15
        while True:
            checkpoint = store.load(session_id)
            if checkpoint["status"] not in {"queued", "text"} or monotonic() >= deadline:
                break
            sleep(.05)
        must(checkpoint["status"] == "awaiting_authorization" and len(checkpoint["workers"]) == 1
             and checkpoint["workers"][0]["status"] == "awaiting_authorization"
             and not checkpoint["rankings"] and not checkpoint["turns"], "PGX_FIRST_TEXT_REQUEST_DIVERGENT")
        request = checkpoint["workers"][0]["approval_scope"]
        must(request["authority_sha256"] == config["authority_sha256"]
             and request["operation"]["input_sha256"] == digest(store.text_payload(checkpoint)),
             "PGX_FIRST_TEXT_REQUEST_DIVERGENT")
        return {"checkpoint": str(session_root / (session_id + ".json")), "request": request}
    finally:
        store.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "view", "record", "sessions"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    must(os.getuid() == os.geteuid() == pwd.getpwnam("atlas-runner").pw_uid, "PGX_RUNNER_REQUIRED")
    os.umask(0o077)
    print(json.dumps(prepare(args.runtime, args.view.resolve(strict=True), args.record, args.sessions)))


if __name__ == "__main__":
    main()
