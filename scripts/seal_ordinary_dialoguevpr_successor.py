#!/usr/bin/env python3
"""Reencuaderna E0 y los activos técnicos del sucesor sin emitir ningún permiso."""

import argparse
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory
from threading import Event
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.prepare_ordinary_dialoguevpr import binding, write
from scripts.run_ordinary_dialoguevpr_successor import directory_files, read, verify, wire
from scripts.run_ordinary_dialoguevpr import bound, load_scope
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.pgx_native_session import bound_native_session
from src.tfg_phase0.pgx_supervisor_dispatch import must


PROFILES = {"qwen-text": "qwen", "ct2l-text": "ct2l", "dq-question": "dq"}


def auxiliary(root):
    return {"path": str(root), "files": [binding(Path(file)) for file in directory_files(root)]}


def mount_check(scope, current):
    wire(scope)
    native = Path(scope["native_root"])
    sys.path.append(str(native))
    import src.tfg_phase0 as phase0

    phase0.__path__.append(str(native / "src/tfg_phase0"))
    from backend.atlas_api.dialogue_ordinary import OrdinarySessions, OrdinaryWorkers
    from scripts import pgx_native_qwen as qwen

    expected, plan = current["expected"], current["plan"]
    must(plan == qwen.original.build(expected, files=qwen.original.text_assets(expected), image_id=None),
         "El worker no reconstruye el plan E0 sucesor")
    op = scope["e0_operation"]
    sid = scope["coordinator"]["session_id"]
    bound_native_session("qwen-text", expected, sid)
    with TemporaryDirectory(prefix="mount-check-", dir=scope["workspace"]) as directory:
        root = Path(directory)
        settings = read(scope["mount_configuration"])
        settings["packets"] = str(root / "packets")
        control = deepcopy(scope)
        control["mount_configuration"] = write(root / "mounts.json", settings)
        workers = OrdinaryWorkers(root, control, {})
        must(str(workers.lease.root) == read(scope["local_custody"])["lease"], "StageLease divergente")
        with closing(OrdinarySessions(root / "sessions", workers, workers.profile.area, visual_profile="B_adaptive",
                                      visual_minimum=9)) as store:
            session = store.new_session(sid, expected["input"]["state"]["original"]["literal"], "normal",
                                        {"dialogue": True, "osm": False, "vlm": False})
            must(session["text_state"] == expected["input"]["state"]
                 and store.new_operation(session, "text", None) == op,
                 "La sesión sucesora no reproduce el estado congelado")
        packet = workers.packets / digest(expected)
        packet.mkdir(mode=0o700)
        write(packet / "pending.json", current)
        fixture = write(packet / "authorization.operator.json", {"approved": False, "fixture": "solo-montaje"})
        folder, view = workers.mounts.build(session=sid, profile="qwen-text", expected=expected,
                                            plan=plan, native_approval_sha256=fixture["sha256"])
        folder.write_bytes(view)
        mount = binding(folder)
        port = qwen.Port(packet, expected, plan, lease=workers.lease, cancelled=Event(), fingerprint=mount["sha256"])
        port.verify_packet()
        port.verify_view(plan)
        argv = qwen.mounted_argv(folder, mount["sha256"])
        must(scope["successor"]["bootstrap"]["path"] in argv, "El puerto eligió otro bootstrap")
    return {"previous_materializers": scope["materializer_check"], "model_calls": 0, "dispatch_emitted": False,
            "qwen_bootstrap": scope["successor"]["bootstrap"], "qwen_port_and_view_verified": True,
            "new_e0_plan_sha256": digest(plan), "scope_session": sid, "new_e0_operation_id": op["operation_id"]}


def seal(previous_path, previous_sha256, root):
    previous = load_scope(previous_path, previous_sha256)
    sid = previous["coordinator"]["session_id"]
    original = Path(previous["workspace"])
    snapshot = binding(original / "sessions" / (sid + ".json"))
    session = read(snapshot)
    must(session["status"] == "stopped" and not session["rankings"] and not session["turns"]
         and len(session["workers"]) == 1, "El predecesor conserva otras operaciones")
    worker = session["workers"][0]
    historic = read(previous["e0_packet"])
    old_key = historic["plan"]["operation_sha256"]
    receipt = binding(original / "native-state" / old_key / "decision.json")
    decision = read(receipt)
    must(worker["status"] == decision["terminal"]["status"] == "FAILED"
         and worker["operation"] == previous["e0_operation"]
         and decision["terminal"]["release"]["verified"] is True, "Fallo anterior no conciliado")

    scope = deepcopy(previous)
    op = str(uuid4())
    expected = {**historic["expected"], "operation_id": op}
    plan = {**historic["plan"], "operation_id": op, "operation_sha256": digest(expected)}
    current = {"expected": expected, "plan": plan}
    mounts = binding(root / "mounts-final.json")
    bootstrap = binding(root / "bootstrap/pgx_mount_worker.py")
    proofs = {profile: binding(root / (name + "-import-final.json")) for profile, name in PROFILES.items()}
    custody = read(previous["local_custody"])
    custody.update(mount_setup=mounts, import_receipts=proofs, previous_static_probes=previous["local_custody"])
    must(not (Path(custody["lease"]) / "owner.json").exists(), "StageLease ocupado durante el sellado")
    scope.update(workspace=str(root), e0_packet=write(root / "e0.pending.json", current),
                 e0_operation={**previous["e0_operation"], "operation_id": op}, mount_configuration=mounts,
                 local_custody=write(root / "local-custody.json", custody))
    scope["coordinator"]["fixed_inputs"].update(native_scope=scope["e0_packet"]["sha256"],
                                                  e0_native_plan=digest(plan),
                                                  custody_receipt=scope["local_custody"]["sha256"])
    scope["successor"] = {"bootstrap": bootstrap, "previous_scope": binding(previous_path),
                          "import_receipts": proofs,
                          "auxiliary_directories": {"ct2l": auxiliary(root / "ct2l-dependencies"),
                                                    "operator_geo": auxiliary(root / "operator-geo")},
                          "previous_consumption": {
                              "operations": 1, "gb10_launches": 1, "seconds": 43.13,
                              "status": "FAILED_BEFORE_CUDA", "semantic_verdict": "not_evaluated",
                              "session": snapshot, "decision": receipt}}
    scope["code"].extend(binding(file) for file in (Path(__file__).resolve(),
        ROOT / "scripts/run_ordinary_dialoguevpr_successor.py", ROOT / "scripts/check_ordinary_mounted_imports.py",
        ROOT / "scripts/probe_qwen3_safetensors_dropbehind.py", bound(bootstrap)))
    scope["materializer_check"] = write(root / "materializer-check.json", mount_check(scope, current))
    scope["host_availability"] = {"lease_owner_present_at_seal": False,
                                  "live_preflight_required_per_operation": True}
    candidate = write(root / "scope.json", scope)
    verify(bound(candidate), candidate["sha256"])
    changes = {key: {"before": previous.get(key), "after": scope.get(key)} for key in
               ("workspace", "e0_packet", "e0_operation", "mount_configuration", "local_custody",
                "materializer_check", "host_availability")}
    changes["coordinator.fixed_inputs"] = {"before": previous["coordinator"]["fixed_inputs"],
                                           "after": scope["coordinator"]["fixed_inputs"]}
    changes["code"] = {"added": scope["code"][len(previous["code"]):], "removed": []}
    changes["successor"] = scope["successor"]
    write(root / "scope-differences.json", changes)
    return candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=lambda p: Path(p).resolve(strict=True))
    parser.add_argument("previous_sha256")
    parser.add_argument("workspace", type=lambda p: Path(p).resolve(strict=True))
    args = parser.parse_args()
    os.umask(0o077)
    print(seal(args.previous, args.previous_sha256, args.workspace)["sha256"])


if __name__ == "__main__":
    main()
