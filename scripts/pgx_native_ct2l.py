#!/usr/bin/env python3
"""Consulta nueva CT2L mediante el perfil calificado, sin referencia E3 en el worker."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from sys import argv, path as python_path
from time import monotonic_ns, perf_counter, sleep


SOURCE = Path(__file__).resolve()
ROOT = SOURCE.parents[1]
if __name__ == "__main__":
    python_path[:0] = [str(ROOT), argv[2]]
    from src import tfg_phase0

    tfg_phase0.__path__.append(str(Path(argv[2]) / "src/tfg_phase0"))

from research import dq_pilot53_supervisor as visual
from research.dq_supervised_ct2l import CT2LMemoryGuard
from scripts.dq56_host_close import ClosingHostPort, MemoryGuardVeto
from scripts import ct2l_independent_worker as qualified, pgx_mount_worker as mounted
from scripts.pgx_native_qwen import (
    Adapter as HostAdapter, digest, host, isolation, launch_mounted, mounted_resources_clear,
    native_bytes, publish, read, require, reset_own_cuda_context,
)
from src.tfg_phase0.dialogue_text_blocks import text_digest
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file


MEMORY_MAX = 24 * 2**30
TIMEOUT = 240
CPU_SOURCE = ROOT / "scripts/qualify_ordinary_ct2l_cpu.py"
CPU_THREADS = 4
CPU_PROFILE = {"device": "CPU", "dtype": "float32", "cublas_allow_tf32": False,
               "threads": CPU_THREADS, "expanded_positional_embedding": True,
               "candidate_count": 1671, "reserve": 50, "k_dialogue": 10, "k_output": 10}
GPU_PROFILE = {key: value for key, value in CPU_PROFILE.items() if key != "threads"}
GPU_PROFILE.update(device="NVIDIA GB10", cublas_allow_tf32=True)
QUALIFIED_ASSETS = {
    "installation": "067f6a11b9bc271d70a12db043ea9c12314ea5b873240263e6c62701b1d28af0",
    "clip_wheel": "0bff1fbe8a932e6d6eba3a310b882c7c3a2be8a28c78b41dd7f8134ab9e1a82c",
    "profile": "01cd5940f8674ecc13a593cca8f58ac94ab7cda539255eb00b9d50f689a51d6d",
    "loader": "e83d6df9384a7ee56f0659ba2f8b251ef17068231fa8c9ac6d57b3e4e66b7d90",
    "checkpoint": "d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d",
    "clip_weights": "3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02",
    "cvg_utils": "18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597",
}


MADRID_PROFILE = ROOT / "fases/03_catalogo/perfil-madrid-20261014.json"
MADRID_ASSETS = {**QUALIFIED_ASSETS, "profile": "e8a4f2cf4cb879883755910bc884b3c4eeadff874921494ea341723aa13602ab"}
MADRID_ORDER = "87f283a0049968e4fd543402b5790acbfbc60edb7aa13ba32d54c8deb63a3b30"
MADRID_MATRIX = "be4ae3956ebe50d297f382df92b57c35d819afdde9fd6ecec808aaa953fa8192"


def promote_madrid(bindings, old_profile):
    """Sustituye solo rutas equivalentes en una vista CT2L nueva de desarrollo."""
    from hashlib import file_digest

    root, new_profile = ROOT, MADRID_PROFILE

    def checked(path):
        if not path.is_relative_to(root) or path.resolve(strict=True) != path:
            raise ValueError("Ruta de Madrid no canónica")
        with path.open("rb") as stream:
            return file_digest(stream, "sha256").hexdigest()

    if (checked(old_profile) != QUALIFIED_ASSETS["profile"] or checked(new_profile) != MADRID_ASSETS["profile"]):
        raise ValueError("Perfil ajeno al ascenso del catálogo")
    changes = {}

    def compare(before, after):
        if isinstance(before, dict) and isinstance(after, dict) and before.keys() == after.keys():
            for key, value in before.items():
                compare(value, after[key])
        elif before != after:
            source, target = root / before, root / after
            if (not source.is_relative_to(root / ".runtime") or not target.is_relative_to(root / "data/processed")
                    or checked(source.resolve(strict=True)) != checked(target)):
                raise ValueError("Diferencia ajena a una ruta equivalente")
            changes[source] = target

    compare(json.loads(old_profile.read_bytes()), json.loads(new_profile.read_bytes()))
    if len(changes) != 21:
        raise ValueError("Transición incompleta de Madrid")
    # El lector de embeddings abre dos ficheros hermanos del manifiesto por región.
    for source, target in list(changes.items()):
        if source.name == "manifest.json" and "embed-visual-only" in source.parts:
            for name in ("embeddings/candidate_ids.jsonl", "embeddings/image_embeddings.npy"):
                a, b = source.parent / name, target.parent / name
                if checked(a) != checked(b):
                    raise ValueError("Embeddings de Madrid divergentes")
                changes[a] = b
    changes[old_profile] = new_profile
    result, seen = [], set()
    for binding in bindings:
        source, target = map(Path, (binding["source"], binding["target"]))
        if target in changes:
            if (target in seen or binding["type"] != "file" or source != target.resolve(strict=True)
                    or (target != old_profile and checked(source) != checked(changes[target]))):
                raise ValueError("Origen de catálogo divergente")
            seen.add(target)
            item = str(changes[target])
            result.append(dict(source=item, target=item, type="file"))
        else:
            if any(path.as_posix().startswith(str(root / ".runtime/madrid-expansion-")) for path in (source, target)):
                raise ValueError("Queda una dependencia cartográfica de trabajo")
            result.append(binding.copy())
    if seen != changes.keys() or len(seen) != 26 or len({b["target"] for b in result}) != len(result):
        raise ValueError("Montaje de Madrid incompleto o repetido")
    return result


def qualified_assets(expected):
    """El perfil promovido exige la ruta canónica y la identidad completa de la galería."""
    inp = expected["input"]
    if expected.get("configuration_sha256") != MADRID_ASSETS["profile"]:
        return QUALIFIED_ASSETS
    require(inp["assets"]["profile"]["path"] == str(MADRID_PROFILE)
            and inp["profile"] == CPU_PROFILE and inp["candidate_order_sha256"] == MADRID_ORDER
            and inp["embedding_sha256"] == MADRID_MATRIX, "Perfil promovido de Madrid divergente")
    return MADRID_ASSETS


def inputs(expected):
    inp = expected["input"]
    require(expected["mode"] == "real" and expected["component"] == "crosstext2loc"
            and expected["ground_truth_used"] is False and expected["policy_sha256"] == visual.POLICY_SHA256
            and expected["input_sha256"] == digest(inp) and {key: asset["sha256"] for key, asset in inp["assets"].items()} == qualified_assets(expected)
            and isinstance(inp["text"], str) and 0 < len(inp["text"]) <= 20000
            and text_digest(inp["text"]) == inp["text_sha256"]
            and inp["profile"] in (GPU_PROFILE, CPU_PROFILE),
            "Consulta, recursos o perfil CrossText2Loc fuera del alcance")
    for key in ("weight_read_hint", "runtime_read_hint"):
        require(key not in inp or inp[key] == "RWF_DONTCACHE", "Modo de verificación CT2L incompatible")
    require("explicit_cuda_close" not in inp or inp["explicit_cuda_close"] is True,
            "Modo de cierre CT2L incompatible")
    return inp


def build(expected, *, files, image_id):
    inp = inputs(expected)
    require(image_id is None and files == {key: asset["sha256"] for key, asset in inp["assets"].items()},
            "Activos nativos CrossText2Loc fuera del alcance")
    contract = ("atlas-pgx-ct2l-cpu-qualification/v1" if inp["profile"] == CPU_PROFILE
                else "atlas-pgx-ct2l-plan/v1")
    return {**expected, "contract_version": contract, "operation_sha256": digest(expected),
            "image_id": None, "files": files, "timeout_seconds": TIMEOUT, "maximum_launches": 1, "retries": 0,
            "cgroup_memory_max": MEMORY_MAX, "memory_swap_max_bytes": 0}


def dropbehind_digest(path, scratch):
    """Verifica el archivo entero sin poblar la caché de páginas del worker."""
    from scripts.probe_qwen3_safetensors_dropbehind import RWF_DONTCACHE, read_exact

    digestor = sha256()
    with path.open("rb", buffering=0) as stream:
        fd = stream.fileno()
        before = os.fstat(fd)
        for offset in range(0, before.st_size, len(scratch)):
            chunk = scratch[:min(len(scratch), before.st_size - offset)]
            read_exact(fd, chunk, offset, RWF_DONTCACHE)
            digestor.update(chunk)
        after = os.fstat(fd)
        require((before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
                (after.st_size, after.st_mtime_ns, after.st_ctime_ns), "Archivo CrossText2Loc modificado durante la lectura")
    return digestor.hexdigest(), before.st_size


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


class Port(ClosingHostPort):
    memory_monitor_version = ClosingHostPort.memory_monitor_version + "+ct2l-history"

    def __init__(self, *, folder, expected, plan, lease, cancelled, fingerprint):
        inp = inputs(expected)
        paths = bound_assets(inp, verify_all=False)
        python = Path(read(paths["installation"]).get("environment_root", paths["installation"].parent / "venv")) / "bin/python"
        super().__init__(plan=plan, packet=folder, checkpoint=paths["checkpoint"], control=folder / "dq56-control",
                         output=folder / "execution", fetch_expected=lambda: expected, lease=lease, python=python)
        self.document, self.fingerprint = folder / "mount.json", fingerprint
        self.cancelled, self.ct2l_guard = cancelled, CT2LMemoryGuard()
        self.cpu = inp["profile"] == CPU_PROFILE
        self.requires_continuous_stability = not self.cpu

    def verify_packet(self):
        expected = self.fetch_expected()
        bound_assets(inputs(expected), verify_all=False)
        require(self.plan == build(expected, files=self.plan["files"], image_id=None),
                "Paquete CrossText2Loc divergente")

    def verify_view(self, plan):
        view = mounted.load_plan(self.document, self.fingerprint)
        entry = CPU_SOURCE if self.cpu else SOURCE
        arguments = [str(self.packet), str(host.ROOT)]
        if self.cpu:
            arguments.insert(0, "--worker")
        devices = set() if self.cpu else mounted.DEVICES
        require(view["operation_sha256"] == plan["operation_sha256"] and view["output"] == str(self.output)
                and view["root"] == str(self.packet / "mount-root") and view["gate"] == str(self.control / "armed")
                and view["python"] == str(self.python) and view["entry"] == str(entry)
                and view["arguments"] == arguments
                and view["isolation"] == str(isolation.CODE) and set(view["devices"]) == devices,
                "Montaje fuera del perfil CrossText2Loc")

    def preflight(self, plan):
        self.verify_view(plan)
        snapshot = super().preflight(plan)
        self.verify_memory_margin(snapshot)
        return snapshot

    @staticmethod
    def verify_memory_margin(snapshot):
        require(snapshot["host_available_bytes"] - MEMORY_MAX >= host.POLICY.minimum_host_available_bytes,
                "Margen insuficiente tras reservar el cgroup de CrossText2Loc")

    def closing_sample(self, identity, *, exited):
        if not exited and self.cancelled.is_set():
            raise InterruptedError("Recuperación cancelada")
        group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
        # La lectura adicional de CT2L debe quedar dentro de la vida del
        # grupo que verifica DQ56. Una lectura tardía podía perder el fichero
        # después de que DQ56 hubiese confirmado el inodo por última vez.
        swap = None
        try:
            initial = group.stat()
            swap = int((group / "memory.swap.current").read_text())
        except FileNotFoundError:
            if group.exists():
                raise
        sample, row = super().closing_sample(identity, exited=exited)
        local = sample["cgroup_memory"]
        unit = row or self._ours(identity)
        if local is None:
            require(not group.exists() and self.clean_exit(unit) and (exited or row is not None),
                    "Retirada de cgroup sin confirmación de systemd")
        else:
            require(swap is not None and (local["device"], local["inode"]) == (initial.st_dev, initial.st_ino),
                    "Cambio de cgroup durante la lectura de swap")
        sample["ct2l_swap_bytes"] = swap
        diagnostic = {"host": sample, "global_pressure": sample["host_memory_pressure"],
                      "container_oom_killed": unit["Result"] == "oom-kill"}
        if local is not None:
            diagnostic.update(local_pressure=local["pressure"], local_reclaim=local["stat"],
                              memory_events=local["events"], memory_current=sample["cgroup_memory_current"],
                              memory_swap_current=swap)
        triggers, warning = self.ct2l_guard.inspect(diagnostic, cgroup_removed=local is None)
        if local is None and swap not in (None, 0):
            triggers.append(dict(metric="memory.swap.current", observed=swap, threshold=0, comparison="!="))
        sample["historical_ct2l_guard"] = {"triggers": triggers, "warning": warning}
        if triggers:
            publish(self.control / "ct2l-memory-stop.json", native_bytes(sample))
            raise MemoryGuardVeto(sample, "ct2l_historical_guard_veto")
        return sample, row

    def start(self, plan):
        self.verify_packet()
        self.verify_view(plan)
        claim = read(self.lease.owner)
        require(plan == self.plan and not self.cancelled.is_set()
                and claim["operation_sha256"] == plan["operation_sha256"] and claim["operation_id"] == plan["operation_id"]
                and mounted_resources_clear(self),
                "Recursos o StageLease divergentes al lanzar CrossText2Loc")
        self.control.mkdir(mode=0o700)
        self.output.mkdir(mode=0o700)
        (self.packet / "mount-root").mkdir(mode=0o700)
        publish(self.control / "lease-claim.json", native_bytes(claim))
        return launch_mounted(self, plan)


class Supervisor(visual.VisualSupervisor):
    modes = ("real",)
    build_plan = staticmethod(build)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, ranking_sha = verdict["status"], None
        runtime_profile = None
        if status == "SUCCEEDED":
            status = "FAILED"
            try:
                ranking = json.loads(bounded_file(output / "ranking.json", os.geteuid(), limit=1024**2))
                evidence = json.loads(bounded_file(output / "receipt.json", os.geteuid(), limit=1024**2))
                rows = ranking["rows"]
                cpu = expected["input"]["profile"] == CPU_PROFILE
                if cpu:
                    require(evidence["device_profile"] == CPU_PROFILE and evidence["cuda_initialized"] is False,
                            "Recibo ajeno al perfil CT2L CPU")
                elif expected["input"].get("runtime_read_hint"):
                    require(evidence["runtime_read_hint"] == expected["input"]["runtime_read_hint"],
                            "Lectura del entorno CT2L divergente")
                if not cpu and expected["input"].get("explicit_cuda_close"):
                    close = evidence["cuda_close"]
                    require(close["device_reset_return_code"] == 0 and close["before_ns"] < close["after_ns"],
                            "Cierre propio de CT2L sin acreditar")
                require(observed["policy_compliant"] and observed["resource_release_verified"]
                        and observed["dq_post_exit"]["cgroup_state"] == "removed"
                        and evidence["operation_sha256"] == digest(expected)
                        and evidence["identity"] == read(output.parent / "dq56-control/armed")
                        and evidence["ranking_sha256"] == digest(ranking)
                        and (cpu or (evidence["device_capability"] == [12, 1] and evidence["cublas_allow_tf32"] is True))
                        and evidence["model_loads"] == evidence["forwards"] == 1
                        and ranking["text_sha256"] == expected["input"]["text_sha256"]
                        and len(rows) == len({row["candidate_id"] for row in rows}) == 1671
                        and ranking["reserve"] == rows[:50] and ranking["top_k"] == rows[:10]
                        and all(row["rank"] == index and math.isfinite(row["cosine_similarity"])
                                for index, row in enumerate(rows, 1)), "Recibo CT2L divergente")
                ranking_sha = digest(ranking)
                status = "SUCCEEDED"
                if cpu:
                    runtime_profile = {name: CPU_PROFILE[name] for name in ("device", "dtype", "threads")}
            except (OSError, ValueError, TypeError, KeyError):
                pass
        return {"contract_version": "atlas-pgx-ct2l-native-terminal/v1", "operation_id": expected["operation_id"],
                "operation_sha256": digest(expected), "status": status, "ranking_sha256": ranking_sha,
                "postflight_sha256": digest(observed), "release_verified": observed["resource_release_verified"],
                **({"runtime_profile": runtime_profile} if runtime_profile else {})}


class Adapter(HostAdapter):
    @staticmethod
    def project(terminal, port):
        ranking = json.loads(bounded_file(port.output / "ranking.json", os.geteuid(), limit=1024**2))
        require(digest(ranking) == terminal["ranking_sha256"], "Ranking divergente de la liberación")
        return {"ranking": ranking, **({"runtime_profile": terminal["runtime_profile"]} if "runtime_profile" in terminal else {})}

    def _operation(self, key, record, cancelled):
        scope = record["scope"]
        folder = self.packets / scope["native_operation_sha256"]
        require(folder.resolve(strict=True) == folder and folder.is_dir(), "Paquete nativo inaccesible")
        package = read(folder / "pending.json")
        expected, plan = package["expected"], package["plan"]
        require(scope["plan_sha256"] == digest(plan) and digest(expected) == scope["native_operation_sha256"]
                and self.matches_session("ct2l-text", expected, scope) and scope["timeout_seconds"] == TIMEOUT
                and plan == build(expected, files=plan["files"], image_id=None), "Plan CT2L fuera del alcance")
        auth_bytes = (folder / "authorization.operator.json").read_bytes()
        require(sha256(auth_bytes).hexdigest() == scope["native_approval_sha256"], "Permiso nativo divergente")
        port = self.create_port(Port, key, record, expected, folder=folder, expected=expected, plan=plan,
                                lease=self.lease, cancelled=cancelled, fingerprint=scope["mount_sha256"])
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
    require(inp["profile"] == GPU_PROFILE, "Este punto de entrada exige el perfil CT2L de GB10")
    output = directory / "execution"
    phase_directory = output / "phases"
    phase_directory.mkdir(mode=0o700)
    phases = {}

    def mark(name, **details):
        phases[name] = perf_counter()
        publish(phase_directory / f"{len(phases):02d}-{name}.json", native_bytes({
            "operation_sha256": operation, "phase": name, "monotonic_ns": monotonic_ns(),
            "cgroup_memory_current": int((cgroup / "memory.current").read_text()), **details,
        }))

    mark("verify_assets_started")
    weight_read_hint = inp.get("weight_read_hint")
    files = bound_assets(inp, verify_all=weight_read_hint is None)
    if weight_read_hint:
        from scripts.probe_qwen3_safetensors_dropbehind import BLOCK_BYTES

        with memoryview(bytearray(BLOCK_BYTES)) as scratch:
            for key in ("checkpoint", "clip_weights"):
                mark(f"verify_{key}_started")
                fingerprint, verified_bytes = dropbehind_digest(files[key], scratch)
                require(fingerprint == inp["assets"][key]["sha256"], "Peso CrossText2Loc divergente")
                mark(f"verify_{key}_finished", bytes_read=verified_bytes, strategy=weight_read_hint)
    mark("runtime_import_started")
    if inp.get("runtime_read_hint"):
        from scripts.probe_qwen3_safetensors_dropbehind import BLOCK_BYTES

        with memoryview(bytearray(BLOCK_BYTES)) as scratch:
            torch, clip, facts = qualified.runtime_profile(
                files, full=True, hash_runtime_file=lambda path: dropbehind_digest(path, scratch)[0])
    else:
        torch, clip, facts = qualified.runtime_profile(files, full=True)
    mark("runtime_import_finished")
    profile = ExpansionProfile(ROOT, files["profile"], inp["assets"]["profile"]["sha256"])
    matrix, ids, cells, lineage, integrity = qualified.load_joint_gallery(
        profile.catalog.parent.parent, None, None, manifests=profile.manifests, deep_validate=False)
    require(len(ids) == len(profile.ids) == 1671 and tuple(ids) == profile.ids
            and digest(list(ids)) == inp["candidate_order_sha256"]
            and matrix.flags.c_contiguous and sha256(memoryview(matrix).cast("B")).hexdigest() == inp["embedding_sha256"],
            "Matriz o universo CrossText2Loc divergentes")
    mark("gallery_ready")
    tokens = clip.tokenize(inp["text"], context_length=300, truncate=True)
    require(tokens.shape == (1, 300), "Contexto CLIP fuera del alcance")
    runtime = qualified.load_pinned_runtime(files["loader"])
    config = runtime.ModelConfig(files["checkpoint"], files["clip_weights"], files["cvg_utils"].parent,
                                 inp["assets"]["cvg_utils"]["sha256"], device="cuda:0", loader="direct_mmap_text")
    require("TORCH_ALLOW_TF32_CUBLAS_OVERRIDE" not in os.environ and "NVIDIA_TF32_OVERRIDE" not in os.environ,
            "Variable de precisión no permitida")
    mark("cuda_init_started")
    torch.cuda.init()
    mark("cuda_init_finished")
    device, capability = torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0)
    require(torch.cuda.device_count() == 1 and "GB10" in device and capability == (12, 1), "Dispositivo distinto de GB10")
    torch.set_float32_matmul_precision("high")
    torch.backends.cudnn.allow_tf32 = False
    require(torch.backends.cuda.matmul.allow_tf32 and not torch.backends.cudnn.allow_tf32, "Permiso TF32 divergente")
    torch.cuda.reset_peak_memory_stats()
    model, _, _ = runtime._load_checkpoint_direct(config, torch, clip, mark)
    mark("encode_started")
    try:
        with torch.inference_mode():
            result = model.encode_text(tokens.to("cuda:0"))
            require(result.device.type == "cuda" and result.dtype == torch.float32, "Salida ajena a FP32")
            vector = normalize_l2(result.cpu().numpy()[0], label="embedding textual")
            del result
        mark("encode_finished", peak_cuda_allocated=torch.cuda.max_memory_allocated())
        ordered = exhaustive_rank(matrix, ids, vector, len(ids))
        mark("ranking_finished")
    finally:
        del model
        torch.cuda.synchronize()
        torch.cuda.empty_cache()
    mark("model_references_released")
    rows = [{"candidate_id": key, "rank": rank, "cosine_similarity": score,
             "latitude": cells[key][0].latitude, "longitude": cells[key][0].longitude}
            for rank, (key, score) in enumerate(ordered, 1)]
    ranking = {"text_sha256": inp["text_sha256"], "rows": rows, "reserve": rows[:50], "top_k": rows[:10]}
    peak_cuda = torch.cuda.max_memory_allocated()
    close = (reset_own_cuda_context(monitor=control / "monitor.jsonl", operation_sha256=operation)
             if inp.get("explicit_cuda_close") else None)
    publish(output / "ranking.json", native_bytes(ranking))
    publish(output / "receipt.json", native_bytes({
        "operation_sha256": operation, "identity": armed, "ranking_sha256": digest(ranking), "device": device,
        "device_capability": capability, "cublas_allow_tf32": True, "dtype": "float32", "model_loads": 1,
        "forwards": 1, "cuda_build": facts["cuda_build"], "gallery": integrity, "region_lineage": lineage,
        "wall_seconds": perf_counter() - started, "weight_read_hint": weight_read_hint,
        "runtime_read_hint": inp.get("runtime_read_hint"), "cuda_close": close, "peak_cuda_allocated": peak_cuda,
        "load_phases_seconds": {key: value - started for key, value in phases.items()},
    }))
    if close is not None:
        sleep(1.2)
        os._exit(0)


if __name__ == "__main__":
    retrieve(Path(argv[1]).resolve(strict=True), Path(argv[2]).resolve(strict=True))
