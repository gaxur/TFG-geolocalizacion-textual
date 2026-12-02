#!/usr/bin/env python3
"""Cotejo TF32 sucesor con las fuentes selladas de CT2L y DQ56."""

import argparse
from inspect import getsource
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from textwrap import dedent
from unittest.mock import patch
from uuid import UUID, uuid4

SOURCE = Path(__file__).resolve()
ROOT = SOURCE.parents[2]
sys.path.insert(0, str(ROOT))

from scripts.ct2l_phase_trace import supervise as traced
from src.tfg_phase0.ct2l_equivalence import compare

legacy = traced.legacy
asset, checksum, read, require = traced.asset, traced.checksum, traced.read, traced.require
digest, native_bytes, publish = traced.digest, traced.native_bytes, traced.publish
BASELINE = legacy.ENVIRONMENT / "qualification-e3-phase-trace-20261201"
BASELINE_SHA = "6ac059c7114358e062eda13f3d4be8d2e319966c223351496726900d8fc41f51"
AUDIT = legacy.BASE / "ct2l-qwen-offline-audit-20261201/ct2l-audit.json"
AUDIT_SHA = "6cc85b8e7937d9577970fdbe0cb8076d73db8cc5dfe133be872b83d2daa7ae2a"
PRECISION = {"pytorch": "high", "cublas_allow_tf32": True, "cudnn_allow_tf32": False,
             "TORCH_ALLOW_TF32_CUBLAS_OVERRIDE": None, "NVIDIA_TF32_OVERRIDE": None,
             "cuda_kernel_dispatch_observed": False}
DERIVED_WORKER = "worker-tf32.py"
PRESERVED = ("criteria", "lease_root", "policy_sha256", "limits", "isolation", "trace")
UNSET = "TORCH_ALLOW_TF32_CUBLAS_OVERRIDE NVIDIA_TF32_OVERRIDE"


def replace_once(source, old, new):
    require(source.count(old) == 1, "La fuente sellada carece de un punto de sustitución único")
    return source.replace(old, new)


def worker_text():
    """Cambios acotados respecto al worker sellado. Se conserva el cuerpo científico."""
    source = traced.WORKER.read_text()
    edits = (
        ('ROOT = Path(__file__).resolve().parents[2]', f'ROOT = Path({str(ROOT)!r})'),
        ('                torch.set_float32_matmul_precision("highest")\n'
         '                torch.backends.cudnn.allow_tf32 = False\n'
         '                require(not torch.backends.cuda.matmul.allow_tf32, "TF32 activo en el perfil FP32")',
         '                require(all(key not in os.environ for key in ("TORCH_ALLOW_TF32_CUBLAS_OVERRIDE",'
         ' "NVIDIA_TF32_OVERRIDE")), "El entorno anula el control de precisión sellado")\n'
         '                torch.set_float32_matmul_precision("high")\n'
         '                torch.backends.cudnn.allow_tf32 = False\n'
         '                precision = {"pytorch": torch.get_float32_matmul_precision(),\n'
         '                             "cublas_allow_tf32": torch.backends.cuda.matmul.allow_tf32,\n'
         '                             "cudnn_allow_tf32": torch.backends.cudnn.allow_tf32,\n'
         '                             **{key: os.getenv(key) for key in ("TORCH_ALLOW_TF32_CUBLAS_OVERRIDE",'
         ' "NVIDIA_TF32_OVERRIDE")},\n'
         '                             "cuda_kernel_dispatch_observed": False}\n'
         '                require(scope["tf32_control"] == precision, "Permiso TF32 efectivo divergente")'),
        ('"dtype": "float32", "tf32": False,', '"dtype": "float32", "tf32": True, "tf32_control": precision,'),
    )
    for old, new in edits:
        source = replace_once(source, old, new)
    return source


def start_function(worker_path):
    """Deriva el Start sellado y modifica solo el entorno del permiso TF32."""
    source = dedent(getsource(original_port.start))
    source = replace_once(source, 'TORCH_ALLOW_TF32_CUBLAS_OVERRIDE",', UNSET + '",')
    source = replace_once(source, ' "--setenv=NVIDIA_TF32_OVERRIDE=0",', '')
    namespace = {**vars(legacy), "WORKER": worker_path}
    exec(compile(source, str(SOURCE), "exec"), namespace)
    return namespace["start"]


original_port = legacy.Port
original_supervisor = traced.Supervisor


class Supervisor(original_supervisor):
    @staticmethod
    def _terminal(expected, verdict, observed, output):
        terminal = original_supervisor._terminal(expected, verdict, observed, output)
        if terminal["status"] == "SUCCEEDED":
            try:
                receipt = read(output / "receipt.json")
                require(receipt["tf32"] is True and receipt["tf32_control"] == PRECISION,
                        "Recibo sin el permiso TF32 sellado")
            except (OSError, ValueError, KeyError):
                terminal.update(status="FAILED", stop_reason="ct2l_tf32_control_unverified")
        return terminal


def baseline_evidence():
    path = BASELINE / "scope.json"
    baseline = read(path)
    traced.verify_scope(baseline, path, BASELINE_SHA, full=True)
    require(checksum(AUDIT) == AUDIT_SHA, "Auditoría de custodia divergente")
    for name, value in read(AUDIT)["bound_custody_sha256"].items():
        require(checksum(ROOT / name) == value, f"Recibo histórico divergente: {name}")
    receipt = read(BASELINE / "execution/receipt.json")
    require(receipt["tf32"] is False and receipt["status"] == "DIVERGENT" and
            read(BASELINE / "phase-receipt.json")["publication_admitted"] is False,
            "El control previo no corresponde a TF32 desactivado")
    return baseline


def precedence(python):
    program = """
import json, os, sys, torch
def policy():
    return [torch.get_float32_matmul_precision(), torch.backends.cuda.matmul.allow_tf32]
initial = policy()
torch.set_float32_matmul_precision(sys.argv[1])
torch.backends.cudnn.allow_tf32 = False
print(json.dumps(dict(torch=torch.__version__, python=sys.version.split()[0], cuda=torch.version.cuda,
                      initialized=torch.cuda.is_initialized(), initial=initial, configured=policy(),
                      cudnn=torch.backends.cudnn.allow_tf32)))
"""
    environment = {"PATH": "/usr/bin:/bin", "CUDA_VISIBLE_DEVICES": "", "NVIDIA_VISIBLE_DEVICES": "void"}
    cases = {
        "baseline": ("highest", {"NVIDIA_TF32_OVERRIDE": "0"}),
        "candidate": ("high", {}),
        "torch_override_only": ("highest", {"TORCH_ALLOW_TF32_CUBLAS_OVERRIDE": "1"}),
        "candidate_with_nvidia_override_zero": ("high", {"NVIDIA_TF32_OVERRIDE": "0"}),
    }
    outcomes = {}
    for key, (profile, extra) in cases.items():
        outcome = subprocess.run([str(python), "-IB", "-c", program, profile], env={**environment, **extra},
                                 capture_output=True, text=True, timeout=30, check=True)
        data = json.loads(outcome.stdout)
        require(data["torch"] == "2.11.0+cu130" and data["cuda"] == "13.0" and data["python"] == "3.12.3"
                and not data["initialized"] and data["cudnn"] is False,
                "Build o aislamiento de la sonda de precisión divergentes")
        outcomes[key] = {**data, "environment": extra}
    require(outcomes["baseline"]["configured"] == ["highest", False]
            and outcomes["candidate"]["configured"] == ["high", True],
            "La API PyTorch no reproduce las dos políticas selladas")
    return outcomes


def command_check(worker_path):
    """Compara argumentos reales de Start interceptando la única llamada a systemd."""
    class Captured(Exception):
        pass

    from types import SimpleNamespace
    plan = {"operation_id": "fixture", "operation_sha256": "fixture"}
    with TemporaryDirectory(prefix="ct2l-tf32-start-") as directory:
        root = Path(directory)
        owner = root / "owner.json"
        owner.write_bytes(native_bytes(plan))
        captured = []

        def capture(*args):
            captured.append(args)
            raise Captured

        for method in (original_port.start, start_function(worker_path)):
            port = SimpleNamespace(verify_packet=lambda: None, lease=SimpleNamespace(owner=owner),
                                   plan=plan, unit="fixture", label="fixture", control=root / str(len(captured)),
                                   python=legacy.worker_python(read(BASELINE / "scope.json")),
                                   scope_path=root / "scope.json", seal="fixture")
            with patch.multiple(legacy.host, command=capture, _unit=lambda _: {"LoadState": "not-found"},
                                _other_pipeline_absent=lambda: True, ollama_models=list, _cuda_pids=list):
                try:
                    method(port, plan)
                except Captured:
                    pass
        def normalized(args):
            return [str(item).replace(str(root / "0") + "/", "control/")
                    .replace(str(root / "1") + "/", "control/") for item in args]
        before, after = map(normalized, captured)
        expected = []
        for arg in before:
            if arg == "--setenv=NVIDIA_TF32_OVERRIDE=0":
                continue
            if arg.startswith("--property=UnsetEnvironment="):
                arg += " NVIDIA_TF32_OVERRIDE"
            if arg == str(traced.WORKER):
                arg = str(worker_path)
            expected.append(arg)
        require(after == expected and "--property=RuntimeMaxSec=240" in after
                and "--property=MemoryMax=24G" in after and "--property=MemorySwapMax=0" in after,
                "El comando cambia parámetros fuera del permiso TF32")
    return {"guard_and_launch_arguments_equal_except_tf32_and_worker_path": True, "systemd_calls_forwarded": 0}


def build_scope(baseline, bindings, operation):
    return {**{key: baseline[key] for key in PRESERVED}, "contract": traced.SCOPE_CONTRACT,
            "status": "PENDING_AUTHORIZATION", "predecessor_scope_sha256": BASELINE_SHA,
            "device": {**baseline["device"], "tf32": True}, "tf32_control": PRECISION,
            "expected": {**baseline["expected"], "operation_id": operation, "session_id": "ct2l-tf32-" + operation},
            "files": {**baseline["files"], **bindings}}


def prepare(directory, preparation):
    require(not directory.exists(), "El expediente sucesor ya existe")
    baseline = baseline_evidence()
    worker_path = directory / DERIVED_WORKER
    offline = {"model_loads": 0, "inferences": 0, "downloads": 0, "cuda_initialized": False,
               "original_audit_sha256": AUDIT_SHA, "environment_probes": precedence(legacy.worker_python(baseline)),
               "launch_command": command_check(worker_path),
               "original_terminal_controls": traced.verify_publication_offline()}
    directory.mkdir(mode=0o700)
    worker = worker_text()
    compile(worker, str(worker_path), "exec")
    publish(worker_path, worker.encode())
    files = {"worker": asset(worker_path), "tf32_launcher": asset(SOURCE),
             "tf32_predecessor": asset(BASELINE / "scope.json"), "tf32_custody_audit": asset(AUDIT),
             "tf32_off_ranking": asset(BASELINE / "execution/ranking.json"),
             "tf32_off_comparison": asset(BASELINE / "execution/equivalence.json")}
    auth_data = {"attachment_sha256": checksum(preparation), "preparation_authorized": True,
                 "inference_authorized": False}
    for key, data in (("tf32_preparation_authority", auth_data), ("tf32_offline_checks", offline)):
        destination = directory / (key.replace("_", "-") + ".json")
        publish(destination, native_bytes(data))
        files[key] = asset(destination)
    path = directory / "scope.json"
    publish(path, native_bytes(build_scope(baseline, files, str(uuid4()))))
    seal = checksum(path)
    verify(directory, seal)
    print(seal)


def verify(directory, seal):
    path = directory / "scope.json"
    scope = read(path)
    require(checksum(path) == seal, "Se requiere el SHA-256 exacto de la comparación TF32")
    baseline = baseline_evidence()
    worker = directory / DERIVED_WORKER
    fixed = {"worker": asset(worker), "tf32_launcher": asset(SOURCE),
             "tf32_predecessor": asset(BASELINE / "scope.json"), "tf32_custody_audit": asset(AUDIT),
             "tf32_off_ranking": asset(BASELINE / "execution/ranking.json"),
             "tf32_off_comparison": asset(BASELINE / "execution/equivalence.json"),
             "tf32_preparation_authority": asset(directory / "tf32-preparation-authority.json"),
             "tf32_offline_checks": asset(directory / "tf32-offline-checks.json")}
    operation = scope["expected"]["operation_id"]
    require(str(UUID(operation)) == operation and operation != baseline["expected"]["operation_id"]
            and scope == build_scope(baseline, fixed, operation) and worker.read_text() == worker_text(),
            "La comparación sucesora cambia activos, guardas o configuración fuera de alcance")
    with patch.object(legacy, "WORKER", worker):
        legacy.verify_files(scope, path, seal, full=False)
    return scope


def compare_three(directory, scope, seal, destination):
    output = directory / "execution"
    receipt = read(output / "receipt.json")
    require(receipt["scope_sha256"] == seal and receipt["tf32"] is True and receipt["tf32_control"] == PRECISION
            and receipt["model_loads"] == receipt["inferences"] == 1 and receipt["retries"] == 0
            and receipt["scores_sha256"] == checksum(output / "ranking.json")
            and receipt["comparison_sha256"] == checksum(output / "equivalence.json"),
            "Faltan resultados íntegros de la codificación sucesora")
    phase = read(directory / "phase-receipt.json")
    terminal_path = directory / "inbox/terminals" / (scope["expected"]["operation_id"] + ".json")
    terminal = read(terminal_path)
    require(phase["scope_sha256"] == seal and phase["terminal_sha256"] == digest(terminal),
            "Falta el terminal vinculado de la codificación sucesora")
    files = scope["files"]
    old = read(Path(files["tf32_off_ranking"]["path"]))
    new = read(output / "ranking.json")
    historical = read(Path(files["historical_ranking"]["path"]))["ranking"]
    ids = sorted(row["candidate_id"] for row in historical)
    require(len(ids) == len(set(ids)) == 1671 and old["tokenizer"] == new["tokenizer"]
            and old["text_sha256"] == new["text_sha256"], "Consulta o catálogo incompatibles")
    reference = read(Path(files["offline"]["path"]))["reference_estimate"]
    criteria = scope["criteria"]
    known_off = read(Path(files["tf32_off_comparison"]["path"]))
    observed = compare(historical, new["rows"], ids, reference, new["ranking_text_embedding"], criteria)
    require(observed == read(output / "equivalence.json"), "Comparación de referencia divergente")
    tf32_effect = compare(old["rows"], new["rows"], ids, {"vector": old["ranking_text_embedding"],
                          "l2_norm": old["text_embedding_identity"]["l2_norm"]},
                          new["ranking_text_embedding"], criteria)
    publish(destination, native_bytes({"contract": "ct2l-tf32-three-way/v1", "scope_sha256": seal,
             "historical_text_vector_available": False,
             "historical_vs_disabled": known_off, "historical_vs_permitted": observed,
             "disabled_vs_permitted_diagnostic": tf32_effect,
             "disabled_vs_permitted_vector_reference": "archived_observed_fp32",
             "terminal_status": terminal["status"], "publication_admitted": phase["publication_admitted"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify", "run-authorized", "reconcile", "compare"))
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--preparation-attachment", type=Path)
    parser.add_argument("--scope-sha256")
    parser.add_argument("--approval-record", type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    require(directory.parent == legacy.ENVIRONMENT and directory.name.startswith("qualification-e3-tf32-"),
            "El sucesor requiere un expediente propio fuera de las referencias históricas")
    if args.action == "prepare":
        require(args.preparation_attachment is not None, "Falta autorización de preparación")
        prepare(directory, args.preparation_attachment)
        return 0
    if args.action == "run-authorized":
        require(args.approval_record is not None, "Falta autorización singular")
    scope = verify(directory, args.scope_sha256)
    if args.action == "verify":
        print(f"CT2L_TF32_SCOPE_VERIFIED {args.scope_sha256}")
        return 0
    if args.action == "compare":
        compare_three(directory, scope, args.scope_sha256, directory / "three-way.json")
        return 0
    worker = directory / DERIVED_WORKER
    port = type("TF32Port", (original_port,), {"start": start_function(worker)})
    with patch.multiple(traced, Supervisor=Supervisor), patch.multiple(legacy, WORKER=worker, Port=port):
        return traced.run_authorized(directory, scope, directory / "scope.json", args.scope_sha256,
                                     args.approval_record, reconcile=args.action == "reconcile")


if __name__ == "__main__":
    raise SystemExit(main())

