#!/usr/bin/env python3
"""Consulta nueva CT2L mediante el perfil calificado, sin referencia E3 en el worker."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from sys import argv, path as python_path
from time import perf_counter


SOURCE = Path(__file__).resolve()
ROOT = SOURCE.parents[1]
if __name__ == "__main__":
    python_path[:0] = [str(ROOT), argv[2]]
    from src import tfg_phase0

    tfg_phase0.__path__.append(str(Path(argv[2]) / "src/tfg_phase0"))

from research import dq_pilot53_supervisor as visual
from research.dq_supervised_ct2l import CT2LMemoryGuard
from scripts.dq56_host_close import ClosingHostPort
from scripts import ct2l_independent_worker as qualified, pgx_mount_worker as mounted
from scripts.pgx_native_qwen import (
    Adapter as HostAdapter, BrokeredPort, digest, host, isolation, native_bytes, publish, read, require,
)
from src.tfg_phase0.dialogue_text_blocks import text_digest
from src.tfg_phase0.pgx_native_session import bound_native_session
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file


MEMORY_MAX = 24 * 2**30
TIMEOUT = 240
QUALIFIED_ASSETS = {
    "installation": "067f6a11b9bc271d70a12db043ea9c12314ea5b873240263e6c62701b1d28af0",
    "clip_wheel": "0bff1fbe8a932e6d6eba3a310b882c7c3a2be8a28c78b41dd7f8134ab9e1a82c",
    "profile": "01cd5940f8674ecc13a593cca8f58ac94ab7cda539255eb00b9d50f689a51d6d",
    "loader": "e83d6df9384a7ee56f0659ba2f8b251ef17068231fa8c9ac6d57b3e4e66b7d90",
    "checkpoint": "d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d",
    "clip_weights": "3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02",
    "cvg_utils": "18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597",
}


def inputs(expected):
    inp = expected["input"]
    require(expected["mode"] == "real" and expected["component"] == "crosstext2loc"
            and expected["ground_truth_used"] is False and expected["policy_sha256"] == visual.POLICY_SHA256
            and expected["input_sha256"] == digest(inp) and {key: asset["sha256"] for key, asset in inp["assets"].items()} == QUALIFIED_ASSETS
            and isinstance(inp["text"], str) and 0 < len(inp["text"]) <= 20000
            and text_digest(inp["text"]) == inp["text_sha256"]
            and inp["profile"] == {"device": "NVIDIA GB10", "dtype": "float32", "cublas_allow_tf32": True,
                                   "expanded_positional_embedding": True, "candidate_count": 1671,
                                   "reserve": 50, "k_dialogue": 10, "k_output": 10},
            "Consulta, recursos o perfil CrossText2Loc fuera del alcance")
    return inp


def build(expected, *, files, image_id):
    inp = inputs(expected)
    require(image_id is None and files == {key: asset["sha256"] for key, asset in inp["assets"].items()},
            "Activos nativos CrossText2Loc fuera del alcance")
    return {**expected, "contract_version": "atlas-pgx-ct2l-plan/v1", "operation_sha256": digest(expected),
            "image_id": None, "files": files, "timeout_seconds": TIMEOUT, "maximum_launches": 1, "retries": 0,
            "cgroup_memory_max": MEMORY_MAX, "memory_swap_max_bytes": 0}


def bound_assets(inp, *, verify_all):
    files = {}
    for key, binding in inp["assets"].items():
        filename = Path(binding["path"])
        require(filename.is_absolute() and filename.resolve(strict=True) == filename and filename.is_file(),
                "Ruta de recurso CrossText2Loc no canónica")
        if verify_all or key not in {"checkpoint", "clip_weights"}:
            require(qualified.checksum(filename) == binding["sha256"], "Recurso CrossText2Loc divergente")
        files[key] = filename
    return files


class Port(BrokeredPort, ClosingHostPort):
    memory_monitor_version = ClosingHostPort.memory_monitor_version + "+ct2l-history"

    def __init__(self, *, folder, expected, plan, lease, cancelled, fingerprint):
        inp = inputs(expected)
        paths = bound_assets(inp, verify_all=False)
        python = Path(read(paths["installation"])["environment_root"]) / "bin/python"
        super().__init__(plan=plan, packet=folder, checkpoint=paths["checkpoint"], control=folder / "dq56-control",
                         output=folder / "execution", fetch_expected=lambda: expected, lease=lease, python=python)
        self.document, self.fingerprint = folder / "mount.json", fingerprint
        self.cancelled, self.ct2l_guard = cancelled, CT2LMemoryGuard()

    def verify_packet(self):
        expected = self.fetch_expected()
        bound_assets(inputs(expected), verify_all=False)
        require(self.plan == build(expected, files=self.plan["files"], image_id=None),
                "Paquete CrossText2Loc divergente")

    def verify_view(self, plan):
        view = mounted.load_plan(self.document, self.fingerprint)
        require(view["operation_sha256"] == plan["operation_sha256"] and view["output"] == str(self.output)
                and view["root"] == str(self.packet / "mount-root") and view["gate"] == str(self.control / "armed")
                and view["python"] == str(self.python) and view["entry"] == str(SOURCE)
                and view["arguments"] == [str(self.packet), str(host.ROOT)]
                and view["isolation"] == str(isolation.CODE) and set(view["devices"]) == mounted.DEVICES,
                "Montaje fuera del perfil CrossText2Loc")

    def preflight(self, plan):
        self.verify_view(plan)
        snapshot = super().preflight(plan)
        require(snapshot["host_available_bytes"] - MEMORY_MAX >= host.POLICY.minimum_host_available_bytes,
                "Margen insuficiente tras reservar el cgroup de CrossText2Loc")
        return snapshot

    def closing_sample(self, identity, *, exited):
        if not exited and self.cancelled.is_set():
            raise InterruptedError("Recuperación cancelada")
        sample, row = super().closing_sample(identity, exited=exited)
        group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
        local = sample["cgroup_memory"]
        diagnostic = {"host": sample, "global_pressure": sample["host_memory_pressure"],
                      "container_oom_killed": (row or self._ours(identity))["Result"] == "oom-kill"}
        if local is not None:
            diagnostic.update(local_pressure=local["pressure"], local_reclaim=local["stat"],
                              memory_events=local["events"], memory_current=sample["cgroup_memory_current"],
                              memory_swap_current=int((group / "memory.swap.current").read_text()))
        triggers, warning = self.ct2l_guard.inspect(diagnostic, cgroup_removed=local is None)
        sample["historical_ct2l_guard"] = {"triggers": triggers, "warning": warning}
        if triggers:
            publish(self.control / "ct2l-memory-stop.json", native_bytes(sample))
            raise ValueError("El guard histórico CT2L no admite la muestra")
        return sample, row

    def start(self, plan):
        self.verify_packet()
        self.verify_view(plan)
        claim = read(self.lease.owner)
        require(plan == self.plan and not self.cancelled.is_set()
                and claim["operation_sha256"] == plan["operation_sha256"] and claim["operation_id"] == plan["operation_id"]
                and not host.ollama_models() and not host._cuda_pids() and self.pipeline_absent(),
                "Recursos o StageLease divergentes al lanzar CrossText2Loc")
        self.control.mkdir(mode=0o700)
        self.output.mkdir(mode=0o700)
        (self.packet / "mount-root").mkdir(mode=0o700)
        publish(self.control / "lease-claim.json", native_bytes(claim))
        return self.launch_registered(plan)


class Supervisor(visual.VisualSupervisor):
    modes = ("real",)
    build_plan = staticmethod(build)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, ranking_sha = verdict["status"], None
        if status == "SUCCEEDED":
            status = "FAILED"
            try:
                ranking = json.loads(bounded_file(output / "ranking.json", os.geteuid(), limit=1024**2))
                evidence = json.loads(bounded_file(output / "receipt.json", os.geteuid(), limit=1024**2))
                rows = ranking["rows"]
                require(observed["policy_compliant"] and observed["resource_release_verified"]
                        and observed["dq_post_exit"]["cgroup_state"] == "removed"
                        and evidence["operation_sha256"] == digest(expected)
                        and evidence["identity"] == read(output.parent / "dq56-control/armed")
                        and evidence["ranking_sha256"] == digest(ranking)
                        and evidence["device_capability"] == [12, 1] and evidence["cublas_allow_tf32"] is True
                        and evidence["model_loads"] == evidence["forwards"] == 1
                        and ranking["text_sha256"] == expected["input"]["text_sha256"]
                        and len(rows) == len({row["candidate_id"] for row in rows}) == 1671
                        and ranking["reserve"] == rows[:50] and ranking["top_k"] == rows[:10]
                        and all(row["rank"] == index and math.isfinite(row["cosine_similarity"])
                                for index, row in enumerate(rows, 1)), "Recibo CT2L divergente")
                ranking_sha = digest(ranking)
                status = "SUCCEEDED"
            except (OSError, ValueError, TypeError, KeyError):
                pass
        return {"contract_version": "atlas-pgx-ct2l-native-terminal/v1", "operation_id": expected["operation_id"],
                "operation_sha256": digest(expected), "status": status, "ranking_sha256": ranking_sha,
                "postflight_sha256": digest(observed), "release_verified": observed["resource_release_verified"]}


class Adapter(HostAdapter):
    @staticmethod
    def project(terminal, port):
        ranking = json.loads(bounded_file(port.output / "ranking.json", os.geteuid(), limit=1024**2))
        require(digest(ranking) == terminal["ranking_sha256"], "Ranking divergente de la liberación")
        return {"ranking": ranking}

    def _operation(self, key, record, cancelled):
        scope = record["scope"]
        folder = self.packets / scope["native_operation_sha256"]
        require(folder.resolve(strict=True) == folder and folder.is_dir(), "Paquete nativo inaccesible")
        package = read(folder / "pending.json")
        expected, plan = package["expected"], package["plan"]
        bound_native_session("ct2l-text", expected, scope["session_id"])
        require(scope["plan_sha256"] == digest(plan) and digest(expected) == scope["native_operation_sha256"]
                and scope["timeout_seconds"] == TIMEOUT
                and plan == build(expected, files=plan["files"], image_id=None), "Plan CT2L fuera del alcance")
        auth_bytes = (folder / "authorization.operator.json").read_bytes()
        require(sha256(auth_bytes).hexdigest() == scope["native_approval_sha256"], "Permiso nativo divergente")
        port = Port(folder=folder, expected=expected, plan=plan, lease=self.lease,
                    cancelled=cancelled, fingerprint=scope["mount_sha256"])
        self.bind_port(port, key, scope, expected)
        supervisor = Supervisor(state=self.state, inbox=folder / "inbox", lease=self.lease, worker=port)
        return supervisor, port, expected, plan, json.loads(auth_bytes)


def retrieve(directory, native_runtime):
    from src.tfg_phase0.expansion_profile import ExpansionProfile
    from src.tfg_phase0.f4_retrieval import normalize_l2, exhaustive_rank

    started = perf_counter()
    package = read(directory / "pending.json")
    expected, plan = package["expected"], package["plan"]
    require(native_runtime == host.ROOT and plan == build(expected, files=plan["files"], image_id=None),
            "Paquete nativo divergente")
    approval = read(directory / "authorization.operator.json")
    visual.check_authorization(plan, approval["authorization"], approval["approved_sha256"],
                               now=datetime.now(timezone.utc))
    control = directory / "dq56-control"
    claim, armed = read(control / "lease-claim.json"), read(control / "armed")
    group = host._cgroup(os.getpid())
    cgroup = host.CGROUPS / group.lstrip("/")
    operation = digest(expected)
    require(armed["operation_sha256"] == operation == claim["operation_sha256"]
            and claim["authorization_sha256"] == approval["approved_sha256"]
            and claim["operation_id"] == expected["operation_id"]
            and armed["pid"] == os.getpid() and armed["cgroup_path"] == group
            and (cgroup / "memory.max").read_text().strip() == str(MEMORY_MAX)
            and (cgroup / "memory.swap.max").read_text().strip() == "0"
            and not host.monitored_ollama(control / "monitor.jsonl", operation), "CT2L fuera de StageLease o cgroup")

    inp = inputs(expected)
    files = bound_assets(inp, verify_all=True)
    torch, clip, facts = qualified.runtime_profile(files, full=True)
    profile = ExpansionProfile(ROOT, files["profile"], inp["assets"]["profile"]["sha256"])
    matrix, ids, cells, lineage, integrity = qualified.load_joint_gallery(
        profile.catalog.parent.parent, None, None, manifests=profile.manifests, deep_validate=False)
    require(len(ids) == len(profile.ids) == 1671 and tuple(ids) == profile.ids
            and digest(list(ids)) == inp["candidate_order_sha256"]
            and matrix.flags.c_contiguous and sha256(memoryview(matrix).cast("B")).hexdigest() == inp["embedding_sha256"],
            "Matriz o universo CrossText2Loc divergentes")
    tokens = clip.tokenize(inp["text"], context_length=300, truncate=True)
    require(tokens.shape == (1, 300), "Contexto CLIP fuera del alcance")
    runtime = qualified.load_pinned_runtime(files["loader"])
    config = runtime.ModelConfig(files["checkpoint"], files["clip_weights"], files["cvg_utils"].parent,
                                 inp["assets"]["cvg_utils"]["sha256"], device="cuda:0", loader="direct_mmap_text")
    require("TORCH_ALLOW_TF32_CUBLAS_OVERRIDE" not in os.environ and "NVIDIA_TF32_OVERRIDE" not in os.environ,
            "Variable de precisión no permitida")
    torch.cuda.init()
    device, capability = torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0)
    require(torch.cuda.device_count() == 1 and "GB10" in device and capability == (12, 1), "Dispositivo distinto de GB10")
    torch.set_float32_matmul_precision("high")
    torch.backends.cudnn.allow_tf32 = False
    require(torch.backends.cuda.matmul.allow_tf32 and not torch.backends.cudnn.allow_tf32, "Permiso TF32 divergente")
    phases = {}
    model, _, _ = runtime._load_checkpoint_direct(config, torch, clip, lambda phase: phases.update({phase: perf_counter()}))
    try:
        with torch.inference_mode():
            result = model.encode_text(tokens.to("cuda:0"))
            require(result.device.type == "cuda" and result.dtype == torch.float32, "Salida ajena a FP32")
            vector = normalize_l2(result.cpu().numpy()[0], label="embedding textual")
            del result
        ordered = exhaustive_rank(matrix, ids, vector, len(ids))
    finally:
        del model
        torch.cuda.synchronize()
        torch.cuda.empty_cache()
    rows = [{"candidate_id": key, "rank": rank, "cosine_similarity": score,
             "latitude": cells[key][0].latitude, "longitude": cells[key][0].longitude}
            for rank, (key, score) in enumerate(ordered, 1)]
    ranking = {"text_sha256": inp["text_sha256"], "rows": rows, "reserve": rows[:50], "top_k": rows[:10]}
    output = directory / "execution"
    publish(output / "ranking.json", native_bytes(ranking))
    publish(output / "receipt.json", native_bytes({
        "operation_sha256": operation, "identity": armed, "ranking_sha256": digest(ranking), "device": device,
        "device_capability": capability, "cublas_allow_tf32": True, "dtype": "float32", "model_loads": 1,
        "forwards": 1, "cuda_build": facts["cuda_build"], "gallery": integrity, "region_lineage": lineage,
        "wall_seconds": perf_counter() - started,
        "load_phases_seconds": {key: value - started for key, value in phases.items()},
    }))


if __name__ == "__main__":
    retrieve(Path(argv[1]).resolve(strict=True), Path(argv[2]).resolve(strict=True))
