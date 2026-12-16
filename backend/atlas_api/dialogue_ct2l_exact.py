"""Identidad de cómputo y liberación para proyectar un CT2L CPU previo."""

from hashlib import sha256
import os
from pathlib import Path
import stat

from src.tfg_phase0.dialogue_text_blocks import digest, text_digest
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, valid_sha


ADMISSION = frozenset({"qwen_terminal_sha256", "description_sha256", "interpretation_sha256", "text_admission_sha256"})
OPERATION = frozenset({"operation_id", "stage", "session_id", "input", "input_sha256", "operation_sha256"})
CONTRACT = "atlas-ct2l-cpu-exact-reuse/v1"


def compute_identity(expected, plan, cpu_profile):
    inputs = expected["input"]
    if (expected["component"] != "crosstext2loc" or expected["mode"] != "real"
            or expected["ground_truth_used"] is not False or inputs["profile"] != cpu_profile
            or expected["input_sha256"] != digest(inputs) or plan["operation_sha256"] != digest(expected)
            or inputs["text_sha256"] != text_digest(inputs["text"])
            or not all(valid_sha(inputs.get(name)) for name in ADMISSION)):
        raise ValueError("El plan no acredita la identidad del CT2L CPU")
    return digest({
        "expected": {name: value for name, value in expected.items() if name not in OPERATION},
        "plan": {name: value for name, value in plan.items() if name not in OPERATION},
        "input": {name: value for name, value in inputs.items() if name not in ADMISSION},
    })


def _entry_identity(path, kind):
    info = path.stat(follow_symlinks=False)
    if ((kind == "tree" and not stat.S_ISDIR(info.st_mode))
            or (kind == "file" and not stat.S_ISREG(info.st_mode))):
        raise ValueError("Recurso CT2L sin identidad regular")
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def resource_identity(mount, packet):
    """Observa las dependencias de la vista, incluidos los archivos de los árboles de runtime."""
    if mount["devices"]:
        raise ValueError("La proyección requiere la vista del perfil CPU")
    volatile = {packet / name for name in ("pending.json", "authorization.operator.json", "dq56-control")}
    files = {}
    for row in mount["bindings"]:
        source, target, kind = Path(row["source"]), Path(row["target"]), row["type"]
        if source in volatile and source == target:
            continue
        if kind not in {"file", "tree"} or source.resolve(strict=True) != source:
            raise ValueError("Vista CT2L fuera del inventario de dependencias")
        entries = [(".", _entry_identity(source, kind))]
        if kind == "tree":
            for path in sorted(source.rglob("*")):
                path_kind = "tree" if path.is_dir() else "file"
                entries.append((str(path.relative_to(source)), _entry_identity(path, path_kind)))
        files[str(target)] = (str(source), entries)
    bootstrap = {name: mount[name] for name in ("contract", "bootstrap_sha256", "entry", "entry_sha256",
                                                "isolation", "isolation_sha256", "python", "negative_paths")}
    bootstrap["arguments"] = [None if argument == str(packet) else argument for argument in mount["arguments"]]
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    return digest({"boot": boot, "bootstrap": bootstrap, "files": files})


def physical_origin(release_path, decision_path, expected, recorded):
    """Vuelve a cotejar el terminal físico con el escritor StageLease y su postflight."""
    release_bytes = bounded_file(release_path, os.geteuid())
    release = decode(release_bytes)
    decision = decode(bounded_file(decision_path, os.geteuid(), limit=1024**2))
    terminal, postflight = decision["terminal"], decision["postflight"]
    terminal_sha, release_sha = digest(terminal), sha256(release_bytes).hexdigest()
    operation = digest(expected)
    if (recorded["status"] != "SUCCEEDED" or recorded["terminal_sha256"] != terminal_sha
            or recorded["release_sha256"] != release_sha
            or terminal["contract_version"] != "atlas-pgx-ct2l-native-terminal/v1"
            or terminal["status"] != "SUCCEEDED" or terminal["release_verified"] is not True
            or terminal["operation_sha256"] != operation or terminal["operation_id"] != expected["operation_id"]
            or release["lease"]["operation_sha256"] != operation
            or release["lease"]["operation_id"] != expected["operation_id"]
            or release["lease"]["session_id"] != expected["session_id"]
            or release["terminal_sha256"] != terminal_sha or release["cgroup_state"] != "removed"
            or not release["postflight_sha256"] == terminal["postflight_sha256"] == digest(postflight)
            or release["execution_id"] != postflight["process"]["execution_id"]
            or postflight["dq_post_exit"]["cgroup_state"] != "removed" or postflight["cuda_pids"] != []
            or postflight["resource_release_verified"] is not True or postflight["policy_compliant"] is not True):
        raise ValueError("El CT2L de origen carece de una liberación física verificable")
    return terminal, release_sha
