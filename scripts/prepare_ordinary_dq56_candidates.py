#!/usr/bin/env python3
"""Prepare private DQ56 scope candidates without an executable authorization."""

import argparse
from copy import deepcopy
from hashlib import file_digest
import json
import os
from pathlib import Path
import sys
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.dq56_ordinary_driver_probe import BUDGET, CONTRACT, write_once
from scripts.run_ordinary_dialoguevpr import bound, load_scope
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.dq56_ordinary_gate import require
from src.tfg_phase0.pgx_trajectory_scope import validate_budget


def binding(path):
    with path.open("rb") as stream:
        return {"path": str(path), "sha256": file_digest(stream, "sha256").hexdigest()}


def write(path, body):
    write_once(path, body)
    return binding(path)


def probe_policy(profile, workspace):
    runtime = Path(profile["python"]).parent.parent
    assets = {"file": set(), "tree": set()}
    for row in profile["bindings"]:
        source, target = Path(row["source"]), Path(row["target"])
        if source.is_relative_to(runtime) and target.is_relative_to(runtime):
            assets[row["type"]].add(str(source))
    require(len(assets["file"]) > 0 and len(assets["tree"]) > 0, "Falta el entorno Python acreditado")
    files = {"/etc/ld.so.cache", "/proc/devices", "/proc/cpuinfo", "/proc/meminfo", "/proc/stat",
             "/proc/sys/vm/mmap_min_addr"}
    trees = {"/proc/driver/nvidia", "/sys/devices", "/usr/share/nvidia"}
    # CPython enumera los directorios de paquetes antes de abrir un módulo.
    # Mantener la lectura de contenido limitada al inventario de archivos.
    listings = {str(parent) for path in assets["file"] | assets["tree"]
                for parent in Path(path).parents if parent.is_relative_to(runtime)}
    require(all(Path(path).is_file() for path in files) and all(Path(tree).is_dir() for tree in trees),
            "Metadatos del sistema ausentes")
    return {"files": sorted(files | assets["file"]), "trees": sorted(trees | assets["tree"]),
            "listings": sorted(listings),
            "executable_trees": ["/usr/bin", "/usr/lib"],
            "writable": [str(workspace / "execution"), str(workspace / "tmp")],
            "devices": ["/dev/null", "/dev/zero", "/dev/random", "/dev/urandom",
                        "/dev/nvidia0", "/dev/nvidiactl", "/dev/nvidia-uvm"]}


def prepare(previous_path, previous_sha256, root):
    previous = load_scope(previous_path, previous_sha256)
    sealed = {"path": str(previous_path), "sha256": previous_sha256}
    configuration = json.loads(bound(previous["mount_configuration"]).read_bytes())
    code = [binding(ROOT / name) for name in ("src/tfg_phase0/dq56_ordinary_boundary.py",
                                             "src/tfg_phase0/dq56_ordinary_gate.py")]
    isolation = {"path": configuration["isolation"], "sha256": configuration["isolation_sha256"]}
    bound(isolation)
    custody = json.loads(bound(previous["local_custody"]).read_bytes())
    packet = json.loads(bound(previous["e0_packet"]).read_bytes())
    terminal = json.loads((Path(previous["workspace"]) / "native-state" / packet["plan"]["operation_sha256"]
                           / "decision.json").read_bytes())["terminal"]
    require(terminal["status"] == "FAILED" and terminal["release"]["verified"] is True,
            "Falta el cierre del E0 anterior")
    require(not root.exists(), "El expediente candidato ya existe")
    root.mkdir(mode=0o700)
    probe_dir = root / "probe"
    probe_dir.mkdir(mode=0o700)
    profile = configuration["profiles"]["qwen-text"]
    probe_expected = {"mode": "real", "component": "cuda_driver_probe", "operation_id": str(uuid4()),
                      "session_id": str(uuid4()), "policy_sha256": packet["plan"]["policy_sha256"],
                      "ground_truth_used": False}
    probe = write(probe_dir / "candidate.json", {
        "contract": CONTRACT, "status": "CANDIDATE_PENDING_RESERVATION", "launch_authority": False,
        "authorization": None, "reservation": None, "budget": BUDGET, "predecessor": sealed,
        "expected": probe_expected, "operation_id": probe_expected["operation_id"],
        "operation_sha256": digest(probe_expected), "python": profile["python"],
        "environment": {"HOME": str(probe_dir / "tmp"), "TMPDIR": str(probe_dir / "tmp"),
                        "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"},
        "unset_environment": ["PYTHONPATH", "PYTHONHOME", "CUDA_VISIBLE_DEVICES", "LD_LIBRARY_PATH", "LD_PRELOAD", "LD_AUDIT"],
        "policy": probe_policy(profile, probe_dir), "lease": custody["lease"], "historical_isolation": isolation,
        "own_thread_names": True,
        "code": [*code, binding(ROOT / "scripts/dq56_ordinary_driver_probe.py")],
        "pending": ["administrative_reservation", "aggregate_dq56_host_port", "operator_authorization"],
    })

    e0 = str(uuid4())
    expected = {**packet["expected"], "operation_id": e0}
    plan = {**packet["plan"], "operation_id": e0, "operation_sha256": digest(expected)}
    native = write(root / "e0.candidate.json", {"expected": expected, "plan": plan})
    local_custody = write(root / "custody.candidate.json", {
        "status": "CANDIDATE_PENDING_PROFILE_CUSTODY", "lease": custody["lease"], "code": code,
        "historical_isolation": isolation, "profile_input_inventory": previous["mount_configuration"],
        "photo_exclusion": previous["exclusion"], "probe": probe, "launch_authority": False,
    })
    coordinator = deepcopy(previous["coordinator"])
    coordinator["fixed_inputs"].update(native_scope=native["sha256"], e0_native_plan=digest(plan),
                                       custody_receipt=local_custody["sha256"])
    validate_budget(coordinator)
    trajectory = write(root / "dialoguevpr.candidate.json", {
        "contract": "atlas-ordinary-dialoguevpr-dq56-candidate/v1", "status": "CANDIDATE_PENDING_CUDA",
        "launch_authority": False, "authorization": None, "reservation": None, "probe": probe, "predecessor": sealed,
        "workspace": str(root), "historical_isolation": isolation, "code": code, "lease": custody["lease"],
        "e0_operation": {**previous["e0_operation"], "operation_id": e0}, "e0_packet": native,
        "local_custody": local_custody,
        "coordinator": coordinator, **{key: previous[key] for key in (
            "budget", "acceptance", "round_prompts", "reference_token_budget", "photo_count", "photo_pool",
            "photo_exclusion_sha256", "extra_clarification", "vlm")},
        "pending": ["administrative_reservation", "aggregate_dq56_host_port", "profile_entrypoints_and_custody",
                    "probe_success_and_release", "operator_compound_authorization"],
    })
    print(json.dumps({"probe_candidate": probe, "dialoguevpr_candidate": trajectory}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predecessor", type=lambda path: Path(path).resolve(strict=True))
    parser.add_argument("predecessor_sha256")
    parser.add_argument("workspace", type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    os.umask(0o077)
    prepare(args.predecessor, args.predecessor_sha256, args.workspace)
