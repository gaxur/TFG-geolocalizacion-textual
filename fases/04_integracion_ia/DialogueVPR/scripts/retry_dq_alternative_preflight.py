#!/usr/bin/env python3
"""Reutiliza el paquete A2 después de un veto de estabilidad anterior al claim."""

from datetime import datetime, timezone
import os
from pathlib import Path
import runpy
import sys
from threading import Event

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from scripts.run_dq_alternative_control import run


def retry(context):
    def resume(case):
        from research.dq_pilot_flexible_v1 import canonical_sha256
        from research.dq_pilot_stage_lease_v1 import StageLease
        from scripts import pgx_native_dq as dq
        from scripts.start_ordinary_q1_from_ct2l_cpu import dq_preparer, qualified_dq_authorization

        bind, read, require, write_once = (context[key] for key in ("binding", "read", "require", "write_once"))
        scope, overlay = context["configured"]
        require(case == "A2", "La recuperación fue acotada al preflight de A2")
        original = context["WORK"] / case / "dq-q1-slot1"
        initial = read(original / "stability-handoff.json")
        packet, = (original / "packets").iterdir()
        pending = read(packet / "pending.json")
        expected, plan = pending["expected"], pending["plan"]
        lease = StageLease.for_host()
        key = plan["operation_sha256"]
        state = original / "native-state"
        approval = read(packet / "authorization.operator.json")
        expires = datetime.fromisoformat(approval["authorization"]["expires_at"])
        require(initial["verdict"] == "blocked" and initial["reason"] == "no_fresh_stability_window"
                and initial["operation_sha256"] == key and datetime.now(timezone.utc) < expires
                and not (lease.root / f"{key}.claim.json").exists() and not lease.owner.exists()
                and not (state / key / "intent.json").exists()
                and not (packet / "execution").exists() and not (packet / "dq56-control").exists(),
                "La plaza original está consumida o su preflight no permite recuperación")
        directory = original / "window-retry"
        directory.mkdir(mode=0o700)
        write_once(directory / "retry-scope.json", {"prior_veto": bind(original / "stability-handoff.json"),
                   "maximum_window_retries": 1, "new_inference_slots": 0, "plan": bind(packet / "pending.json"),
                   "runner": bind(Path(__file__).resolve())})
        overlay["sequential_backend"] = context["PREVIOUS"] / "dq_gb10_sequential_backend_q3_512.py"

        class Port(dq.Port):
            def extra_assets(self):
                return {**super().extra_assets(), **overlay}

        port = Port(root=packet, expected=expected, plan=plan, lease=lease, cancelled=Event(),
                    fingerprint=bind(packet / "mount.json")["sha256"])
        port.verify_packet()
        port.verify_view(plan)
        supervisor = dq.Supervisor(state=state, inbox=packet / "inbox", lease=lease, worker=port)
        prepare, _ = dq_preparer(scope)
        with qualified_dq_authorization(prepare):
            native, release = context["dispatch"](directory, directory, expected, plan, approval["authorization"],
                approval["approved_sha256"], supervisor, port, lease, expires, "DQ-Pilot Q1",
                "GB10 BF16, vistas secuenciales, MLP 512", passive=True)
        projection, literal = context["project_released"](port, native, expected, original, release)
        if projection is not None:
            write_once(directory / "review-request.json", {"native": bind(directory / "native.json"),
                       "release": release, "projection": projection, "round_sha256": canonical_sha256(projection),
                       "recovered_literal": literal is not None, "panel": bind(original / "panel.json"),
                       "ct2l_terminal_sha256": expected["input"]["ct2l_terminal_sha256"]})

    context["main"] = resume
    run(context)


if __name__ == "__main__":
    os.umask(0o077)
    runner, case, slot, protocol = sys.argv[1:]
    sys.argv[:] = [runner, case, slot, protocol]
    context = runpy.run_path(runner)
    retry(context["main"].__globals__)
