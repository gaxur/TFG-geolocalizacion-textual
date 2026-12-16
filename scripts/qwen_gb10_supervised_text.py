"""Puerto ordinario de Qwen textual CUDA para el supervisor DQ56."""

from datetime import datetime, timezone
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Event
from time import monotonic_ns

SOURCE = Path(__file__).resolve()
if __name__ == "__main__":
    sys.path[:0] = [str(Path(sys.argv[2]).resolve(strict=True)), str(SOURCE.parents[1]), str(SOURCE.parent)]
    from src import tfg_phase0

    # DQ56 conserva prioridad sobre sus módulos archivados. El contrato
    # sucesor reside en la raíz del código que también usa el supervisor.
    project_modules = str(SOURCE.parents[1] / "src/tfg_phase0")
    pending = json.loads((Path(sys.argv[1]) / "pending.json").read_bytes())
    if "cartographic_fidelity" in pending["expected"]:
        tfg_phase0.__path__.insert(0, project_modules)
    else:
        tfg_phase0.__path__.append(project_modules)

from research import dq_pilot56_host as host, dq_pilot56_isolation as isolation, dq_supervised_qwen_cpu as qwen
from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, _owned, check_authorization
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.dq56_host_close import ClosingHostPort
from scripts.qwen_gb10_ats_text import TEXT_PREFILL_MLP_TOKENS
from src.tfg_phase0.dialogue_text_blocks import text_digest

PROFILE = "gb10_ats_bf16_sdpa"
CONFIGURATION = digest({"profile": PROFILE, "model": qwen.QWEN_IDENTITY, "dtype": "bfloat16",
                        "attention": "sdpa", "threads": [8, 1], "maximum_launches": 1, "retries": 0})
TEXT_PREFILL_CONFIGURATION = digest({"text_runtime": CONFIGURATION, "mlp_tokens": TEXT_PREFILL_MLP_TOKENS})
MEMORY_MAX = 32 * 1024**3
TIMEOUT = 240
RUNTIME_VERSIONS = {"torch": "2.11.0", "transformers": "5.9.0"}
F53_PROFILE = "gb10_ats_static"
F53_MAX_CACHE = 2139
F53_MAX_NEW = 768
F53_TIMEOUT = 480
F53_CONFIGURATION = digest({"profile": F53_PROFILE, "text_runtime": CONFIGURATION,
                            "max_cache_len": F53_MAX_CACHE, "max_new_tokens": F53_MAX_NEW,
                            "timeout_seconds": F53_TIMEOUT, "disable_compile": True})


def independent_runtime_checks():
    # DQ56 antepone su árbol archivado al proyecto. Supervisor y worker
    # verifican el mismo código hermano del lanzador, ligado a sus activos.
    spec = spec_from_file_location("atlas_f53_independent_runtime", SOURCE.with_name("f53_independent_runtime.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def f53_budget(checkpoint, inp, *, python=host.PYTHON):
    """Cuenta los IDs renderizados con el tokenizer del worker, con CUDA oculta."""
    code = """
import json, sys
sys.path[:0] = sys.argv[1:3]
from transformers import AutoTokenizer
from scripts.dq_pilot32_e0_contract import GEN
from scripts.qwen_gb10_ats_text import f53_static_cache_spec, f53_tokenization
from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
inp = json.load(sys.stdin)
tokenizer = AutoTokenizer.from_pretrained(sys.argv[3], local_files_only=True, trust_remote_code=False)
config = {**GEN, "max_new_tokens": inp["generation"]["max_new_tokens"]}
tokens, size = tokenize(tokenizer, {"prompt": inp["prompt"], "generation": config})
print(json.dumps([f53_static_cache_spec(size, config["max_new_tokens"]), f53_tokenization(tokens, size)]))
"""
    process = subprocess.run(
        [str(python), "-IB", "-c", code, str(host.ROOT), str(SOURCE.parents[1]), str(checkpoint)],
        input=json.dumps({"prompt": inp["prompt"], "generation": inp["generation"]}), text=True,
        capture_output=True, timeout=60, check=True,
        env={**host.ENV, "CUDA_VISIBLE_DEVICES": "", "NVIDIA_VISIBLE_DEVICES": "void"},
    )
    cache, token_sha = json.loads(process.stdout)
    require(cache["max_cache_len"] <= F53_MAX_CACHE,
            f"F5.3 CUDA requiere {cache['max_cache_len']} posiciones; límite de desarrollo: {F53_MAX_CACHE}")
    return cache, token_sha


def f53_assets(expected):
    from scripts.qwen_gb10_ats_text import decoder_assets
    from src.tfg_phase0 import f53_budgeted_contract as bounded
    from src.tfg_phase0 import f53_selector_contract as selector

    code = Path(expected["f53_decoder_code"])
    files = (code, code.parents[1] / "src/tfg_phase0/compact_osm_extraction.py",
             host.ROOT / "scripts/run_dq_cpu_worker.py")
    if expected["input"].get("native_format") in bounded.VERSIONS.values():
        require(Path(bounded.__file__) == SOURCE.parents[1] / "src/tfg_phase0/f53_budgeted_contract.py",
                "Origen del contrato F5.3 compacto divergente")
        files += (Path(bounded.__file__), Path(bounded.__file__).with_name("f53_closure_evidence.py"))
        if expected["input"]["native_format"] == bounded.ROWS_FORMAT:
            files += (Path(bounded.__file__).with_name("f53_self_contained.py"),)
    if expected["input"].get("native_format") == selector.FORMAT:
        files += (Path(selector.__file__), Path(selector.__file__).with_name("f53_hybrid.py"),
                  Path(selector.__file__).with_name("f53_literal_plan.py"))
    if runtime := expected.get("f53_independent_runtime"):
        decoder = independent_runtime_checks().installed_assets(runtime, expected["input"])
    else:
        python = host.PYTHON
        decoder = {str(path): file_digest(path.read_bytes()) for path in (python, python.parent.parent / "pyvenv.cfg")}
        decoder["constrained_decoder"] = decoder_assets(Path(expected["f53_decoder_root"]), code)
    return {**assets(Path(expected["checkpoint"])), **{str(path): file_digest(path.read_bytes()) for path in files},
            **decoder}


def build_f53(expected, *, files, image_id):
    from scripts.dq_pilot32_e0_contract import GEN
    from scripts.qwen_gb10_ats_text import arguments, f53_static_cache_spec
    from src.tfg_phase0 import f53_selector_contract as selector

    inp = expected["input"]
    cache = expected["f53_static_cache"]
    budget = inp["generation"]["max_new_tokens"]
    require(expected["configuration_sha256"] == F53_CONFIGURATION
            and expected["policy_sha256"] == POLICY_SHA256 and image_id is None
            and expected["component"] == "qwen" and expected["model"] == qwen.QWEN_IDENTITY
            and expected["model_revision"] == qwen.QWEN_IDENTITY["revision"]
            and expected["contract_version"] == qwen.OPERATION and expected["mode"] == "real"
            and expected["ground_truth_used"] is False and expected["stage"] in ("E0", "E1", "E2", "E3")
            and re.fullmatch(r"dq-iterative-[0-9a-f-]{36}", expected["session_id"])
            and re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", expected["operation_id"])
            and digest(inp) == expected["input_sha256"] and text_digest(inp["prompt"]) == inp["prompt_sha256"]
            and inp["worker_memory"] == {"transparent_hugepages": "disabled"}
            and inp["execution_timeout_seconds"] == F53_TIMEOUT,
            "Operación nativa F5.3 CUDA divergente")
    require(type(budget) is int and 0 < budget <= F53_MAX_NEW
            and cache == f53_static_cache_spec(cache["input_tokens"], budget)
            and cache["max_cache_len"] <= min(F53_MAX_CACHE, GEN["context_tokens"])
            and re.fullmatch(r"[0-9a-f]{64}", expected["f53_input_ids_sha256"]),
            "Presupuesto de entrada y salida F5.3 CUDA divergente")
    runtime = expected.get("f53_independent_runtime")
    root = Path(runtime["python"]).parent.parent if runtime else Path(expected["f53_decoder_root"])
    arguments(expected, root, Path(expected["f53_decoder_code"]))
    if inp.get("native_format") == selector.FORMAT:
        proof_path, proof = independent_runtime_checks().selector_proof(runtime, inp)
        observed = proof["qualification"]
        require(files[str(proof_path)] == runtime["selector_proof"]["sha256"]
                and observed["cache"] == cache
                and observed["input_ids_sha256"] == expected["f53_input_ids_sha256"],
                "Tokens o caché del selector divergentes de la comprobación independiente")
    return dict(contract_version="atlas-f53-ats-one-shot-plan-v1", profile=F53_PROFILE,
                **{key: expected[key] for key in ("session_id", "stage", "operation_id", "mode", "policy_sha256",
                                                  "configuration_sha256", "model_revision", "component")},
                operation_sha256=digest(expected), files=files, image_id=None, timeout_seconds=F53_TIMEOUT,
                cgroup_memory_max=MEMORY_MAX, maximum_launches=1, retries=0, versions=RUNTIME_VERSIONS,
                f53_static_cache=cache, f53_input_ids_sha256=expected["f53_input_ids_sha256"],
                **({"independent_runtime": runtime} if runtime else {}))



def assets(checkpoint):
    from scripts.dq_pilot32_e0_contract import verify_snapshot

    verify_snapshot(checkpoint, full=False)
    files = [
        SOURCE, host.HOST_CODE, isolation.CODE, SOURCE.with_name("dq56_host_close.py"),
        SOURCE.with_name("run_gb10_ats_probe.py"), SOURCE.with_name("qwen_gb10_ats_text.py"),
        SOURCE.with_name("run_qwen3_gb10_load_worker.py"), SOURCE.with_name("probe_qwen3_safetensors_dropbehind.py"),
        *checkpoint.glob("*.json"), *checkpoint.glob("*.txt"),
        *(host.ROOT / "scripts" / name for name in (
            "dq_gb10_verified_shards.py", "dq_pilot32_e0_contract.py", "qwen_snapshot_verification.py",
            "run_dq_pilot32_qwen_e0_worker.py", "run_dq_qwen_cpu_worker.py",
        )),
        *(host.ROOT / "research" / name for name in (
            "dq_pilot53_supervisor.py", "dq_pilot_stage_lease_v1.py", "dq_supervised_qwen_cpu.py",
        )),
        *(host.ROOT / "src/tfg_phase0" / name for name in ("dialogue_text_blocks.py", "qwen_cartographic_blocks.py")),
    ]
    return {str(path): file_digest(path.read_bytes()) for path in files}


def text_assets(expected):
    files = assets(Path(expected["checkpoint"]))
    if expected.get("explicit_cuda_close"):
        close = SOURCE.with_name("pgx_cuda_context_close.py")
        files[str(close)] = file_digest(close.read_bytes())
    if runtime := expected.get("text_independent_runtime"):
        from scripts.f53_independent_runtime import installed_assets

        files.update(installed_assets(runtime))
    if "cartographic_fidelity" in expected:
        from src.tfg_phase0 import dialogue_observer_position, qwen_cartographic_normalization as textual

        comparator = textual.lexicon.v4
        modules = (textual, textual.blocks, textual.constrained, textual.lexicon, textual.grounded, comparator,
                   comparator.observer, dialogue_observer_position, comparator.baseline, comparator.baseline.grammar,
                   sys.modules[comparator.baseline.Proposition.__module__])
        paths = {Path(module.__file__).resolve() for module in modules}
        require(all(path.parent == SOURCE.parents[1] / "src/tfg_phase0" for path in paths),
                "Resolución de módulos contextuales divergente")
        files.update({str(path): file_digest(path.read_bytes()) for path in paths})
    return files


def build(expected, *, files, image_id):
    requested = expected.get("text_prefill_mlp_tokens")
    configuration = TEXT_PREFILL_CONFIGURATION if "text_prefill_mlp_tokens" in expected else CONFIGURATION
    require(expected["configuration_sha256"] == configuration and expected["policy_sha256"] == POLICY_SHA256
            and image_id is None, "Perfil Qwen CUDA divergente")
    if configuration == TEXT_PREFILL_CONFIGURATION:
        require(type(requested) is int and requested == TEXT_PREFILL_MLP_TOKENS and "cartographic_fidelity" in expected,
                "Bloques MLP ajenos al perfil contextual")
    legacy = {**expected, "configuration_sha256": qwen.QWEN_CPU_CONFIG_SHA256,
              "policy_sha256": qwen.POLICY_B_SHA256}
    qwen.check_expected(legacy)
    if "cartographic_fidelity" in expected:
        from src.tfg_phase0 import qwen_cartographic_normalization as textual

        binding = expected["cartographic_fidelity"]
        fixed = {"input_tokens", "input_ids_sha256"}
        require(expected.get("text_independent_runtime") is not None
                and set(binding) in ({"format"}, {"format"} | fixed)
                and binding["format"] == textual.format_binding(expected["input"]["request"])
                and (not fixed <= set(binding) or (
                    expected["stage"] == "E0" and type(binding["input_tokens"]) is int
                    and binding["input_tokens"] > 0 and re.fullmatch(r"[a-f0-9]{64}", binding["input_ids_sha256"])
                )), "Perfil textual contextual divergente")
    require("explicit_cuda_close" not in expected or
            (expected["explicit_cuda_close"] is True and "cartographic_fidelity" in expected),
            "Cierre CUDA fuera del perfil Qwen contextual")
    require(expected["model"] == qwen.BLOCK_MODEL, "Se requiere Qwen en_cartographic")
    return dict(contract_version="atlas-qwen-ats-one-shot-plan-v1", profile=PROFILE,
                **{key: expected[key] for key in ("session_id", "stage", "operation_id", "mode", "policy_sha256",
                                                  "configuration_sha256", "model_revision", "component")},
                operation_sha256=digest(expected), files=files, image_id=None, timeout_seconds=TIMEOUT,
                cgroup_memory_max=MEMORY_MAX, maximum_launches=1, retries=0, versions=RUNTIME_VERSIONS,
                **({"text_prefill_mlp_tokens": requested} if requested is not None else {}),
                **({"independent_runtime": expected["text_independent_runtime"]}
                   if expected.get("text_independent_runtime") else {}))


class Port(ClosingHostPort):
    def __init__(self, directory, expected, plan, *, lease, fetch_expected, cancelled):
        super().__init__(plan=plan, packet=directory, checkpoint=Path(expected["checkpoint"]),
                         control=directory / "dq56-control", output=directory / "execution",
                         fetch_expected=fetch_expected, lease=lease,
                         python=Path(plan.get("independent_runtime", {}).get("python", host.PYTHON)))
        self.cancelled = cancelled

    def verify_packet(self):
        expected = self.fetch_expected()
        if expected["configuration_sha256"] == F53_CONFIGURATION:
            rebuilt = build_f53(expected, files=f53_assets(expected), image_id=None)
        else:
            rebuilt = build(expected, files=text_assets(expected), image_id=None)
        require(not self.cancelled.is_set() and self.plan == rebuilt,
                "El plan Qwen CUDA dejó de coincidir con el runtime")

    def start(self, plan):
        self.verify_packet()
        owner = read(self.lease.owner)
        require(plan == self.plan and owner["operation_sha256"] == plan["operation_sha256"]
                and owner["operation_id"] == plan["operation_id"]
                and host._unit(self.unit)["LoadState"] == "not-found"
                and not host.ollama_models() and not host._cuda_pids() and host._other_pipeline_absent(),
                "Recursos o StageLease divergentes al lanzar Qwen CUDA")
        self.control.mkdir(mode=0o700)
        unset = "PYTHONPATH PYTHONHOME CUDA_VISIBLE_DEVICES"
        if "independent_runtime" in plan:
            unset += " LD_LIBRARY_PATH LD_PRELOAD LD_AUDIT"
        host.command(
            "systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
            "--expand-environment=no", "--unit=" + self.unit, "--description=" + self.label,
            "--working-directory=" + str(host.ROOT), "--property=KillMode=control-group",
            "--property=TimeoutStopSec=10s", "--property=Restart=no", "--property=UMask=0077",
            "--property=RuntimeMaxSec=" + str(plan["timeout_seconds"]),
            "--property=MemoryMax=" + str(plan["cgroup_memory_max"]),
            *isolation.PROPERTIES, "--property=StandardInput=null", "--property=StandardError=inherit",
            "--property=StandardOutput=append:" + str(self.control / "worker.log"),
            "--property=UnsetEnvironment=" + unset,
            *(f"--setenv={key}={value}" for key, value in host.ENV.items()), "--",
            *isolation.launch(self.python, self.control / "armed", SOURCE, self.packet, host.ROOT),
        )
        row = host._unit(self.unit)
        identity = dict(unit=self.unit, invocation_id=row["InvocationID"], pid=int(row["MainPID"]),
                        cgroup_path=row["ControlGroup"], operation_sha256=plan["operation_sha256"])
        _owned(plan, identity)
        require(self._ours(identity)["ActiveState"] == "active"
                and host._cgroup(identity["pid"]) == identity["cgroup_path"], "Cgroup Qwen CUDA divergente")
        return identity

    def _monitor_memory(self, identity, *, exited=False):
        if not exited and self.cancelled.is_set():
            raise InterruptedError("Operación Qwen CUDA cancelada")
        return super()._monitor_memory(identity, exited=exited)

    def closing_sample(self, identity, *, exited):
        if not exited and self.cancelled.is_set():
            raise InterruptedError("Operación Qwen CUDA cancelada")
        return super().closing_sample(identity, exited=exited)


class Supervisor(VisualSupervisor):
    modes = ("real",)
    build_plan = staticmethod(build)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, result, worker_sha = verdict["status"], None, None
        if status == "SUCCEEDED":
            status = "FAILED"
            try:
                proof = read(output / "worker-cuda.json")
                result = read(output / "result.json")["result"]
                inp = expected["input"]
                require(observed["policy_compliant"] and observed["resource_release_verified"]
                        and observed["dq_post_exit"]["cgroup_state"] == "removed"
                        and proof["operation_sha256"] == digest(expected)
                        and proof["identity"] == read(output.parent / "dq56-control/armed")
                        and proof["device"] == "cuda" and proof["tensors"] == 399
                        and proof["cuda_weight_allocator_delta"] == 0 and proof["stop_reason"] == "eos"
                        and proof["generations"] == 1 and proof["result_sha256"] == digest(result)
                        and proof["raw_output"] == result["raw_output"]
                        and result["text_sha256"] == text_digest(result["text"])
                        and all(result[k] == inp[k] for k in
                                ("description_sha256", "session_sha256", "transcript_sha256", "prompt_sha256"))
                        and result["stage"] == expected["stage"] and result["session_id"] == expected["session_id"]
                        and result["model"] == expected["model"], "Evidencia nativa Qwen CUDA inválida")
                if "cartographic_fidelity" in expected:
                    from src.tfg_phase0 import qwen_cartographic_normalization as textual

                    require(result["format_proof"] == proof["format_proof"], "Recibo EOS divergente")
                    textual.verify_format(inp["request"], result["raw_output"], proof["format_proof"])
                require(proof.get("text_prefill_mlp_tokens") == expected.get("text_prefill_mlp_tokens"),
                        "Recibo MLP divergente del plan Qwen")
                if expected["configuration_sha256"] == F53_CONFIGURATION:
                    validate_f53_result(expected, proof, result)
                if environment := expected.get("text_independent_runtime"):
                    require(proof["independent_runtime"]["python"] == environment["python"],
                            "Recibo de entorno Qwen textual divergente")
                status, worker_sha = "SUCCEEDED", digest(proof)
            except (OSError, ValueError, KeyError, TypeError):
                result = None
        post_sha = digest(observed)
        terminal = qwen.make_terminal(expected, status=status, result=result, process=observed["process"],
            release=dict(verified=observed["resource_release_verified"],
                         cuda_released=observed["cuda_pids"] == [], worker_released=observed["worker_close_verified"],
                         policy_compliant=observed["policy_compliant"], policy_sha256=expected["policy_sha256"],
                         torch_allocated_bytes=0 if observed["resource_release_verified"] else None,
                         torch_reserved_bytes=0 if observed["resource_release_verified"] else None),
            evidence=dict(postflight_sha256=post_sha, worker_release_sha256=worker_sha,
                supervisor_commit_sha256=digest(dict(operation_sha256=digest(expected), status=status,
                    postflight_sha256=post_sha, result_sha256=digest(result) if result is not None else None,
                    worker_sha256=worker_sha))),
            visual_safety=dict(exclusive_lease_verified=True, timed_out=False, stop_reason=None,
                               dq_post_exit=observed["dq_post_exit"]) if status == "SUCCEEDED" else None)
        qwen.validate_terminal(expected, terminal)
        return terminal


def validate_f53_result(expected, proof, result):
    from jsonschema import ValidationError
    from scripts.dq_pilot32_e0_contract import GEN
    from scripts.qwen_gb10_ats_text import validate_f53_json

    inp = expected["input"]
    cache = expected["f53_static_cache"]
    require(proof["static_cache"] == cache and proof["input_tokens"] == cache["input_tokens"]
            and proof["input_ids_sha256"] == expected["f53_input_ids_sha256"]
            and proof["constrained_decoding"] == inp["constrained_decoding"]
            and proof["stop_reason"] == "eos" and proof["eos_token_id"] in GEN["eos_token_id"]
            and proof["possible_truncation"] is False
            and 0 < proof["output_tokens"] <= inp["generation"]["max_new_tokens"]
            and result["text"] == result["raw_output"],
            "Recibo F5.3 CUDA sin tokens, caché, decodificador o EOS conformes")
    if runtime := expected.get("f53_independent_runtime"):
        origins = proof["independent_runtime"]
        require(origins["python"] == runtime["python"]
                and origins["decoder_seal_sha256"] == runtime["decoder_seal_sha256"],
                "Recibo divergente del intérprete o decodificador independiente")
    try:
        return validate_f53_json(result["raw_output"], inp["native_schema"], inp=inp)
    except ValidationError as error:
        raise ValueError("JSON F5.3 incompatible con su esquema sellado") from error


def worker(directory, runtime, *, mounted_f53=False):
    if mounted_f53:
        os.environ["TORCHINDUCTOR_CACHE_DIR"] = "/tmp/atlas-torchinductor"
    from qwen_gb10_ats_text import generate
    from run_gb10_ats_probe import qwen_ats_probe
    from scripts.qwen_snapshot_verification import phase_resources

    sealed = read(directory / "pending.json")
    expected, plan = sealed["expected"], sealed["plan"]
    independent = plan.get("independent_runtime")
    python = Path(independent["python"]) if independent else host.PYTHON
    require(runtime == host.ROOT and Path(sys.prefix) == python.parent.parent
            and all(version(name) == pinned for name, pinned in RUNTIME_VERSIONS.items()),
            "Runtime Qwen CUDA divergente")
    f53 = expected["configuration_sha256"] == F53_CONFIGURATION
    control, output = directory / "dq56-control", directory / "execution"
    key = digest(expected)
    checkpoint = Path(expected["checkpoint"])
    auth_path = directory / "authorization.operator.json"
    if not mounted_f53 and (directory / "interactive-approval.json").is_file():
        auth_path = directory / "interactive-approval.json"
    approval = read(auth_path)
    check_authorization(plan, approval["authorization"], approval["approved_sha256"], now=datetime.now(timezone.utc))
    if mounted_f53:
        require(f53 and independent and plan == build_f53(expected, files=f53_assets(expected), image_id=None)
                and output.is_dir() and not any(output.iterdir()), "Montaje F5.3 CUDA divergente")
        claim = read(control / "lease-claim.json")
    else:
        lease = StageLease.for_host()
        port = Port(directory, expected, plan, lease=lease, fetch_expected=lambda: expected, cancelled=Event())
        port.verify_packet()
        claim = read(lease.owner)
    armed = read(control / "armed")
    group = host._cgroup(os.getpid())
    require(armed["operation_sha256"] == key == claim["operation_sha256"]
            and claim["authorization_sha256"] == approval["approved_sha256"]
            and claim["operation_id"] == expected["operation_id"]
            and armed["pid"] == os.getpid() and armed["cgroup_path"] == group
            and (Path("/sys/fs/cgroup") / group.lstrip("/") / "memory.max").read_text().strip() == str(MEMORY_MAX)
            and not host.monitored_ollama(control / "monitor.jsonl", key),
            "Qwen CUDA sin cgroup, StageLease y autorización verificables")
    write_result = independent_runtime_checks().publish_worker if mounted_f53 else publish
    phases = output / "phases"
    phases.mkdir(parents=True, mode=0o700)
    sequence = 0

    def trace(phase, **details):
        nonlocal sequence
        sequence += 1
        write_result(phases / f"{sequence:02d}-{phase}.json", native_bytes({
            "phase": phase, "operation_sha256": key, "monotonic_ns": monotonic_ns(),
            "resources": phase_resources(), **details,
        }))

    inp = expected["input"]
    options = {}
    if "cartographic_fidelity" in expected:
        options["completion_receipt"] = lambda row: write_result(
            output / "qwen-completion.json", native_bytes({"operation_sha256": key, **row}),
        )
    if f53:
        from scripts.run_dq_cpu_worker import disable_process_thp
        from src import tfg_phase0

        disable_process_thp()
        decoder_code = Path(expected["f53_decoder_code"])
        tfg_phase0.__path__.append(str(decoder_code.parents[1] / "src/tfg_phase0"))
        options = {"decoder_root": python.parent.parent if independent else Path(expected["f53_decoder_root"]),
                   "installed_decoder": independent is not None, "decoder_code": decoder_code,
                   "static_cache": expected["f53_static_cache"],
                   "completion_receipt": lambda row: write_result(output / "f53-completion.json", native_bytes({
                       "operation_sha256": key, **row,
                   }))}
    if independent:
        worker_origins = independent_runtime_checks().worker_origins
        worker_origins(independent)
    proof = qwen_ats_probe(checkpoint, trace,
                          execute=lambda torch, model, tokenizer, mark: generate(torch, model, tokenizer,
                                                                                expected, mark, **options))
    raw = proof["raw_output"]
    result = {**{k: expected[k] for k in ("stage", "session_id", "model")},
              **{k: inp[k] for k in ("description_sha256", "session_sha256", "transcript_sha256", "prompt_sha256")},
              "text": raw if f53 else raw.strip(), "raw_output": raw,
              "duration_ms": 1000 * proof["generation_seconds"]}
    result["text_sha256"] = text_digest(result["text"])
    if f53:
        proof["constrained_decoding"] = inp["constrained_decoding"]
        if independent:
            proof["independent_runtime"] = worker_origins(
                independent, required_packages=("torch", "transformers", "tokenizers", "lmformatenforcer",
                                                "interegular", "jsonschema", "safetensors"))
        validate_f53_result(expected, proof, result)
    else:
        if independent:
            proof["independent_runtime"] = worker_origins(
                independent, required_packages=("torch", "transformers", "tokenizers", "safetensors"))
        result.update(variant=inp["request"]["variant"], prompt_version=inp["request"]["prompt_version"],
                      raw_output_sha256=text_digest(raw))
        if "cartographic_fidelity" in expected:
            result["format_proof"] = proof["format_proof"]
    write_result(output / "result.json", native_bytes({"operation_sha256": key, "result": result}))
    write_result(output / "worker-cuda.json", native_bytes({
        **proof, "operation_sha256": key, "identity": armed, "device": "cuda", "result_sha256": digest(result),
    }))


if __name__ == "__main__":
    runtime = Path(sys.argv[2]).resolve(strict=True)
    # DQ56 ejecuta con Python aislado; el contrato usa el árbol supervisado.
    if sys.argv[3:] == ["--verify-contextual-plan"]:
        expected, plan = pending["expected"], pending["plan"]
        require("cartographic_fidelity" in expected
                and plan == build(expected, files=text_assets(expected), image_id=None), "Plan contextual divergente")
        print(digest(plan))
    else:
        require(sys.argv[3:] in ([], ["--pgx-mounted-f53"]), "Argumentos del worker desconocidos")
        worker(Path(sys.argv[1]).resolve(strict=True), runtime, mounted_f53=bool(sys.argv[3:]))
