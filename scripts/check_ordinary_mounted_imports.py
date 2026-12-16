#!/usr/bin/env python3
"""Prueba las importaciones nativas con montaje privado, sin pesos ni nodos CUDA."""

import argparse
import ast
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
PROBE = "/atlas-probe/imports.py"
SETTINGS = "/atlas-probe/settings.json"
CACHE = Path("/tmp/atlas-torchinductor")
OFFLINE = {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "CUDA_VISIBLE_DEVICES": ""}
WEIGHTS = {".safetensors", ".pt", ".pth", ".bin", ".npy", ".npz"}


def load_bootstrap(path):
    spec = importlib.util.spec_from_file_location("atlas_import_probe_bootstrap", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def runtime_env(worker, bootstrap, entry):
    if hasattr(worker, "worker_environment"):
        return {**worker.worker_environment(entry), **OFFLINE}
    tree = ast.parse(Path(bootstrap).read_bytes())
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    assignment = next(node for node in main.body if isinstance(node, ast.Assign)
                      and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "runtime")
    return {**ast.literal_eval(assignment.value), **OFFLINE}


def enter(bootstrap, document, seal, namespaces):
    worker = load_bootstrap(bootstrap)
    plan = worker.load_plan(Path(document), seal)
    assert not plan["devices"]
    profile = json.loads(Path(plan["arguments"][0]).read_text())
    env = runtime_env(worker, bootstrap, profile["entry"])
    os.umask(0o077)
    isolation = worker.load_isolation(plan)
    worker.enter(plan, namespaces[0])
    worker.verify_view(plan)
    worker.install_probe_base_filter(isolation)
    isolation.enter(namespaces[1:])
    os.execve(plan["python"], [plan["python"], "-sB", PROBE, "--inside"], env)


def inside():
    settings = json.loads(Path(SETTINGS).read_text())
    project, native = settings["project"], settings["native"]
    entry = Path(settings["entry"])
    role = settings["profile"]
    assert not any(Path(node).exists() for node in ("/dev/nvidia0", "/dev/nvidiactl", "/dev/nvidia-uvm"))
    assert not Path("/etc/passwd").exists() and not Path(settings["operator_home"], ".cache").exists()
    assert os.statvfs("/").f_flag & os.ST_RDONLY and not os.statvfs("/tmp").f_flag & os.ST_RDONLY
    assert not CACHE.exists()
    if role == "dq-question":
        from hashlib import file_digest

        sys.path[:0] = [native, str(entry.parent)]
        source = Path(native) / "scripts/run_dq_pilot17_generic_worker.py"
        with source.open("rb") as stream:
            fingerprint = file_digest(stream, "sha256").hexdigest()
        adapter = runpy.run_path(str(entry))
        projected = adapter["projected_source"](source, fingerprint)
        exec(compile(projected, str(source), "exec"), {"__name__": "probe", "__file__": str(source)})
        from scripts.dq_gb10_ats_q1 import load_mapper, materialize_rope, verified_payloads
        from scripts.run_qwen3_gb10_load_worker import checkpoint_layout
        from transformers import AutoConfig, AutoProcessor, Qwen2_5_VLForConditionalGeneration
        imported = [item.__name__ for item in (AutoConfig, AutoProcessor, Qwen2_5_VLForConditionalGeneration,
                                               load_mapper, materialize_rope, verified_payloads, checkpoint_layout)]
    else:
        sys.path[:0] = ([native, project, str(entry.parent)] if role == "qwen-text" else [project, native])
        from src import tfg_phase0

        other = Path(native if role == "ct2l-text" else project) / "src/tfg_phase0"
        if role == "qwen-text":
            tfg_phase0.__path__.insert(0, str(other))
        else:
            tfg_phase0.__path__.append(str(other))
        if role == "ct2l-text":
            from scripts import pgx_native_ct2l as port

            files = {key: Path(value) for key, value in settings["ct2l"].items()}
            _, _, facts = port.qualified.runtime_profile(files, full=False)
            runtime = port.qualified.load_pinned_runtime(files["loader"])
            imported = [*sorted(facts["import_origins"]), runtime.ModelConfig.__name__]
        else:
            from scripts import pgx_native_qwen
            from qwen_gb10_ats_text import generate
            from transformers import AutoTokenizer, GenerationConfig, Qwen3Config, Qwen3ForCausalLM

            imported = [item.__name__ for item in (AutoTokenizer, GenerationConfig, Qwen3Config,
                                                   Qwen3ForCausalLM, generate, pgx_native_qwen)]

    import torch

    assert not torch.cuda.is_initialized()
    result = {"imports": imported, "torch": torch.__version__, "cuda_build": torch.version.cuda,
              "cuda_initialized": False, "devices": [], "no_weights": True, "worker_euid": os.geteuid(),
              "private_tmp": True, "read_only_root": True, "cache_initially_absent": True}
    if os.environ.get("TORCHINDUCTOR_CACHE_DIR"):
        from torch._inductor.runtime.cache_dir_utils import cache_dir

        assert Path(cache_dir()).resolve() == CACHE
        CACHE.mkdir(mode=0o700, exist_ok=True)
        assert CACHE.stat().st_uid == os.geteuid() and stat.S_IMODE(CACHE.stat().st_mode) == 0o700
        with (CACHE / "probe").open("x") as stream:
            stream.write("private cache probe\n")
        result.update(cache=str(CACHE), cache_mode="0700")
    print(json.dumps(result, sort_keys=True))


def probe(scope, configuration, profile, bootstrap):
    mounts = configuration["profiles"][profile]
    with TemporaryDirectory(prefix="dialoguevpr-import-") as directory:
        scratch = Path(directory)
        root, output = scratch / "mount-root", scratch / "execution"
        root.mkdir()
        output.mkdir()
        settings = scratch / "settings.json"
        settings.write_text(json.dumps({"profile": profile, "entry": mounts["entry"], "project": scope["project"],
                                        "native": scope["native_root"], "operator_home": str(Path.home()),
                                        "ct2l": {key: scope["ct2l_assets"][key]["path"]
                                                 for key in ("installation", "clip_wheel", "loader")}}))
        bindings = [row for row in mounts["bindings"] if
                    ("/site-packages" in row["target"] or Path(row["source"]).suffix not in WEIGHTS)
                    and not Path(row["source"]).is_relative_to(Path(scope["qwen_checkpoint"]))]
        for source, target in ((SELF, PROBE), (settings, SETTINGS)):
            bindings.append({"source": str(source), "target": target, "type": "file"})
        worker = load_bootstrap(bootstrap)
        plan = {"contract": worker.CONTRACT, "operation_sha256": sha256(profile.encode()).hexdigest(),
                "root": str(root), "output": str(output), "bindings": bindings,
                "python": mounts["python"], "entry": PROBE, "entry_sha256": sha256(SELF.read_bytes()).hexdigest(),
                "bootstrap_sha256": sha256(bootstrap.read_bytes()).hexdigest(), "arguments": [str(settings)],
                "devices": [], "gate": SETTINGS, "isolation": configuration["isolation"],
                "isolation_sha256": configuration["isolation_sha256"], "negative_paths": configuration["negative_paths"]}
        worker.validate(plan)
        document = scratch / "mount.json"
        document.write_text(json.dumps(plan))
        namespaces = [os.readlink("/proc/self/ns/" + name) for name in ("mnt", "user", "net", "ipc")]
        command = ["/usr/bin/aa-exec", "-p", "rootlesskit", "--", "/usr/bin/unshare", "--user", "--map-root-user",
                   "--mount", "--net", "--ipc", "/usr/bin/python3", "-IB", str(SELF), "--enter", str(bootstrap),
                   str(document), sha256(document.read_bytes()).hexdigest(), *namespaces]
        run = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=90)
        assert not list(root.iterdir()) and not list(output.iterdir())
        return {"profile": profile, "exit_code": run.returncode, "stderr": run.stderr,
                "stdout": run.stdout, "isolated_mount_released": True, "model_calls": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=Path)
    parser.add_argument("bootstrap", type=Path)
    parser.add_argument("profile", choices=("qwen-text", "ct2l-text", "dq-question"))
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    scope = json.loads(args.scope.read_bytes())
    mounts = json.loads(Path(scope["mount_configuration"]["path"]).read_bytes())
    result = probe(scope, mounts, args.profile, args.bootstrap.resolve(strict=True))
    os.umask(0o077)
    with args.receipt.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(result["stdout"] if not result["exit_code"] else result["stderr"], end="")
    return result["exit_code"]


if __name__ == "__main__":
    if sys.argv[1:2] == ["--enter"]:
        enter(*sys.argv[2:5], sys.argv[5:])
    elif sys.argv[1:] == ["--inside"]:
        inside()
    else:
        raise SystemExit(main())
