"""Puertos nativos de refinamiento para el operador interactivo."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic_ns

from scripts import qwen_gb10_supervised_text as cuda_text
from scripts import run_final_visual_v4_supervised as v4
from scripts.qwen_cpu_parallelism import PARALLELISM
from src.tfg_phase0.dialogue_text_blocks import text_digest
from src.tfg_phase0.f53_budgeted_contract import GROUNDED_FORMAT, ROWS_FORMAT, VERSIONS
from src.tfg_phase0.expansion_profile import checksum
from src.tfg_phase0.pgx_native_session import visual_operation_id
from src.tfg_phase0.visual_reranking import parse_verdict_only

from .dialogue_interactive import ApprovedStage, InteractiveAdmission, InteractiveDeferred
from . import dialogue_cpu_deadline
from .dialogue_native import PreflightDiagnostics, digest, host, local_path, qwen, read, record_live_preflight, require
from .dialogue_refinement import refresh_visual_exit
from src.tfg_phase0.f53_selector_contract import FORMAT as SELECTOR_FORMAT
from .dialogue_sessions import atomic
from .dialogue_workers import StageStopped


F53_TIMEOUT = cuda_text.F53_TIMEOUT
VERDICT_TIMEOUT = 600
VISUAL_ENV = {**PARALLELISM["env"], "CUDA_VISIBLE_DEVICES": "", "NVIDIA_VISIBLE_DEVICES": "void",
              "HF_DEACTIVATE_ASYNC_LOAD": "1"}


def cpu_completion(expected, output):
    inputs = expected["input"]
    try:
        proof = read(output / "worker-cpu.json")
        envelope = read(output / "result.json")
        result = envelope["result"]
        raw = result["raw_output"]
        if (envelope["operation_sha256"] != digest(expected)
                or proof["operation_sha256"] != envelope["operation_sha256"]
                or proof["result_sha256"] != digest(result)
                or (proof["device"], proof["dtype"], proof["model_loads"], proof["inferences"])
                   != ("cpu", "bfloat16", 1, 1)
                or proof["stop_reason"] != "eos" or type(proof["output_tokens"]) is not int
                or not 0 < proof["output_tokens"] <= inputs["generation"]["max_new_tokens"]
                or any(result[key] != expected[key] for key in ("stage", "session_id", "model"))
                or any(result[key] != inputs[key] for key in (
                    "description_sha256", "session_sha256", "transcript_sha256", "prompt_sha256"))
                or raw.strip() != result["text"] or text_digest(result["text"]) != result["text_sha256"]
                or proof.get("constrained_decoding") != inputs.get("constrained_decoding")
                or ("constrained_decoding" in inputs and proof["reasoning_tokens"] != 0)):
            return False
        if "native_schema" in inputs:
            from scripts.qwen_gb10_ats_text import f53_json_status

            return f53_json_status(raw, inputs["native_schema"])["json_validation"] == "valid"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False
    return True


# La liberación y la guarda conservan prioridad sobre los fallos de contenido.
def f53_failure(expected, plan, directory, terminal, postflight):
    if (expected["input"].get("native_format") not in {GROUNDED_FORMAT, ROWS_FORMAT} or terminal["status"] != "FAILED"
            or postflight["policy_compliant"] is not False
            or postflight["stop_reason"] is not None or postflight["timed_out"] is not False
            or postflight["worker_close_verified"] is not True
            or postflight["resource_release_verified"] is not True
            or postflight["cuda_pids"] != [] or postflight["process"]["exit_code"] != 1
            or postflight["process"]["oom_killed"] is not False):
        return None

    key = plan["operation_sha256"]
    try:
        verdict = read(directory / "state" / key / "verdict.json")
        if (verdict.get("status"), verdict.get("monitor_verified"), verdict.get("stop_reason")) != (
                "FAILED", True, None):
            return None
        receipt_path = directory / "execution/f53-completion.json"
        if not receipt_path.is_file():
            return "F53_WORKER_FAILED", "El worker salió con código 1 sin recibo de generación."
        result = read(receipt_path)
        inputs = expected["input"]
        if (result["operation_sha256"] != key or result["native_schema_sha256"] != inputs["native_schema_sha256"]
                or result["static_cache"] != expected["f53_static_cache"]
                or len(result["generated_ids"]) != result["output_tokens"]):
            return None
        if result["forbidden_token_ids"]:
            return "F53_GENERATION_FAILED", "forbidden_tokens"
        if result["stop_reason"] != "eos":
            return "F53_GENERATION_FAILED", result["stop_reason"]
        if result["parser_can_end"] is not True or result["observed_eos_allowed"] is not True:
            return "F53_GENERATION_FAILED", "invalid_eos"
        validation = result["json_validation"]
        if validation in {"syntax_error", "schema_error"}:
            return "F53_OUTPUT_INVALID", validation
        if validation == "compact_contract_error":
            reason = result.get("json_error_code", result.get("json_error_type", validation))
            code = "F53_INVALID_REFERENCE" if reason == "unknown_reference" else "F53_EXPANSION_FAILED"
            return code, reason
    except (OSError, KeyError, TypeError, ValueError):
        return None
    return None


class F53CPUPort(qwen.QwenCPUPort):
    def __init__(self, *args, cancelled, **kwargs):
        super().__init__(*args, **kwargs)
        self.cancelled = cancelled

    def start(self, plan):
        identity = super().start(plan)
        # Docker activa primero su watchdog. El reloj exterior empieza una
        # vez observado el contenedor, antes de armar la carga del modelo.
        self.started = monotonic_ns()
        self.memory_close = None
        policy = dialogue_cpu_deadline.operation_memory_policy(
            qwen.PolicyB, self.plan["timeout_seconds"],
            closing_sample=lambda raw, previous: self._closing_sample(identity, raw, previous),
        )
        self.policy = policy(self.baseline, start_ns=self.started, container_id=identity["container_id"])
        return identity

    def _closing_sample(self, identity, raw, previous):
        if (self.cancelled.is_set() or raw.get("errors") != ["worker_rss: "]
                or raw.get("worker_rss_kib") is not None or raw.get("worker_pid") != previous["pid"]
                or raw.get("phase") != "container_running" or raw["cgroup"].get("available") is not True
                or raw["cgroup"].get("errors") != []
                or raw["timestamp_end"]["monotonic_ns"] >= self.started + self.plan["timeout_seconds"] * 10**9):
            return None
        # El proceso ya pudo convertirse en zombi entre worker_pid y /proc/status.
        # Confirmar el estado final del mismo contenedor, como en el cierre DQ56.
        cid = identity["container_id"]
        state = self._inspect(cid)["State"]
        worker_state = None
        if state["Running"] is True and state["Pid"] == identity["pid"] and state["OOMKilled"] is False:
            worker_state = self._worker_state(raw["worker_pid"])
            if worker_state not in {"absent", "Z", "X"} or not cpu_completion(self.expected, self.output):
                return None
            budget = min(.5, self.started / 1e9 + self.plan["timeout_seconds"] - qwen.time.monotonic())
            if budget <= 0:
                raise TimeoutError("watchdog CPU de la operación")
            try:
                host.command("docker", "wait", cid, timeout=budget)
            except subprocess.TimeoutExpired:
                return None
            state = self._inspect(cid)["State"]
        if state["OOMKilled"] is True:
            self.policy.abort("OOM Docker", raw)
            raise qwen.PolicyStop("OOM Docker")
        if (state["Status"] != "exited" or state["Pid"] != 0 or state["Running"] is not False
                or state["Restarting"] is not False or state["OOMKilled"] is not False
                or state["ExitCode"] != 0 or self.cancelled.is_set()
                or not cpu_completion(self.expected, self.output)):
            return None
        self.memory_close = {"sample": raw, "container_state": state, "worker_state": worker_state}
        # RSS cero corresponde a un proceso terminado. Policy B comprueba los
        # contadores del cgroup capturado y todas las métricas del host.
        return {**raw, "errors": [], "worker_pid": None, "worker_rss_kib": 0, "phase": "postflight"}

    @staticmethod
    def _worker_state(pid):
        try:
            return Path(f"/proc/{pid}/stat").read_text().rpartition(") ")[2].split(" ", 1)[0]
        except (FileNotFoundError, ProcessLookupError):
            return "absent"

    def _sample(self, identity, *, finished=False):
        if not finished and self.cancelled.is_set():
            raise InterruptedError("Operación cancelada")
        return super()._sample(identity, finished=finished)

    def wait(self, identity, *, timeout):
        require(timeout == self.plan["timeout_seconds"], "Plazo de supervisión CPU divergente")
        try:
            if self.cancelled.is_set():
                raise InterruptedError("Operación cancelada")
            verdict = super().wait(identity, timeout=timeout)
            if self.memory_close is not None:
                verdict["memory_close"] = self.memory_close
            if verdict["status"] == "SUCCEEDED" and not cpu_completion(self.expected, self.output):
                verdict.update(status="FAILED", stop_reason="incomplete_worker_output")
            return verdict
        except InterruptedError:
            if not self.cancelled.is_set():
                raise
            return {"status": "FAILED", "stop_reason": "operator_cancelled"}


class F53CPUSupervisor(qwen.QwenCPUSupervisor):
    def _observe(self, plan, identity, verdict):
        observed = super()._observe(plan, identity, verdict)
        if "memory_close" in verdict:
            observed["memory_close"] = verdict["memory_close"]
        return observed

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        if verdict["status"] == "SUCCEEDED" and not cpu_completion(expected, output):
            verdict = {**verdict, "status": "FAILED"}
        return qwen.QwenCPUSupervisor._terminal(expected, verdict, observed, output)


class NativeRefinement:
    def __init__(self, workers, source_root, checkpoint_runtime, *, decoder_root=None,
                 reuse_vision_features=True, quality_policy=None, strict_worker_status=False, visual_profile="cpu",
                 f53_profile="cpu", f53_independent_runtime=None, visual_independent_runtime=None,
                 visual_prefill_mlp_tokens=None, conditioned_f53=False, visual_explicit_cuda_close=False,
                 f53_selector_runtime=None, visual_checkpoint=None):
        self.workers = workers
        self.strict_worker_status = strict_worker_status
        self.visual_profile = visual_profile
        self.visual_checkpoint = visual_checkpoint
        self.visual_independent_runtime = visual_independent_runtime
        self.visual_prefill_mlp_tokens = visual_prefill_mlp_tokens
        self.visual_explicit_cuda_close = visual_explicit_cuda_close
        self.source_root = source_root
        self.checkpoint_runtime = checkpoint_runtime
        self.osm_worker = source_root / "scripts/run_osm_extraction_supervised.py"
        self.decoder_root = decoder_root
        self.f53_profile = f53_profile
        self.conditioned_f53 = conditioned_f53
        if f53_selector_runtime is not None:
            require(conditioned_f53 and f53_profile == cuda_text.F53_PROFILE,
                    "El selector requiere el perfil condicionado GB10")
        self.f53_selector_runtime = f53_selector_runtime
        self.f53_independent_runtime = f53_independent_runtime
        require(f53_profile in {"cpu", cuda_text.F53_PROFILE}, "Perfil F5.3 desconocido")
        require(f53_profile == "cpu" or decoder_root is not None or f53_independent_runtime is not None,
                "El perfil CUDA F5.3 requiere el decodificador local sellado")
        spec = spec_from_file_location("interactive_f53_worker", self.osm_worker)
        self.osm_runtime = module_from_spec(spec)
        spec.loader.exec_module(self.osm_runtime)
        self.visual_worker = source_root / "scripts/run_visual_fixture_v4.py"
        self.quality_source = source_root / "src/tfg_phase0/visual_quality_gate.py"
        self.vision_cache_source = (source_root / "src/tfg_phase0/qwen_visual_feature_cache.py"
                                    if reuse_vision_features else None)
        spec = spec_from_file_location("src.tfg_phase0.interactive_quality_contract", self.quality_source)
        self.gate = module_from_spec(spec)
        sys.modules[spec.name] = self.gate
        spec.loader.exec_module(self.gate)
        self.quality_policy = (read(source_root / "config/visual_quality_gate_v1.json")
                               if quality_policy is None else quality_policy)
        self.gate.validate_policy(self.quality_policy)
        self.visual_config = digest({"environment": VISUAL_ENV, "checkpoint": "RWF_DONTCACHE",
                                     "runner": checksum(self.visual_worker), "gate": checksum(self.quality_source),
                                     "quality_policy": self.quality_policy, "timeout": VERDICT_TIMEOUT,
                                     **({"vision_cache": checksum(self.vision_cache_source)}
                                        if self.vision_cache_source else {})})
        approvals = {
            ApprovedStage("qwen", qwen.QWEN_IDENTITY["revision"], qwen.QWEN_CPU_CONFIG_SHA256, qwen.POLICY_B_SHA256),
            ApprovedStage("qwen3_vl_final", v4.MODEL["revision"], self.visual_config, v4.POLICY_SHA256),
        }
        self.cuda_visual_batch = None
        if visual_profile == "gb10_ats_joint":
            from scripts import qwen_vl_gb10_supervised as cuda
            self.cuda_visual_worker = Path(cuda.__file__).resolve().with_name("run_visual_fixture_v4.py")

            require(self.vision_cache_source is not None and
                    (decoder_root is not None or visual_independent_runtime is not None),
                    "El perfil VLM CUDA requiere caché visual y decodificador local sellado")
            if visual_independent_runtime:
                decoder_assets_sha = digest(cuda.independent_helper().installed_assets(visual_independent_runtime))
            else:
                decoder_assets_sha = digest(self.osm_runtime.decoder_assets(decoder_root))
                require(decoder_assets_sha == self.osm_runtime.DECODER_ASSETS_SHA256,
                        "Decodificador visual divergente del perfil validado")
            self.cuda_visual_batch = self.visual_batch
            grounding = Path(cuda.__file__).resolve().parents[1] / "src/tfg_phase0/visual_reranking.py"
            self.cuda_visual_config = digest({"visual_contract": self.visual_config, "profile": cuda.PROFILE,
                                              "runner": checksum(self.cuda_visual_worker),
                                              "visual_grounding": checksum(grounding),
                                              "decoder": decoder_assets_sha, "versions": cuda.VERSIONS,
                                              "environment": cuda.ENV, "memory_max": cuda.MEMORY_MAX,
                                              "timeout": cuda.TIMEOUT, "validator": checksum(Path(__file__))})
            approvals.add(ApprovedStage("qwen3_vl_final", cuda.REVISION, self.cuda_visual_config, cuda.POLICY_SHA256))
        elif visual_profile != "cpu":
            raise ValueError("Perfil de VLM desconocido")
        approvals.add(ApprovedStage("qwen", qwen.QWEN_IDENTITY["revision"], cuda_text.F53_CONFIGURATION,
                                    cuda_text.POLICY_SHA256))
        self.approval = (None if getattr(workers, "protected_dispatch", False) else
                         InteractiveAdmission(workers.lease, frozenset(approvals)))

    def supervised(self, operation, expected, plan, port, supervisor, directory, cancelled, *, build):
        if getattr(self.workers, "protected_dispatch", False):
            dispatch = getattr(self.workers, "protected_refinement_dispatch", None)
            if dispatch is None or plan["image_id"] is not None:
                raise StageStopped("PGX_REFINEMENT_NOT_QUALIFIED",
                                   "El refinamiento con modelo requiere un puerto protegido de Atlas.")
            self.workers.seal(directory, expected, plan)
            terminal = dispatch(operation, expected, plan, cancelled)
            if terminal.status != "SUCCEEDED" or not terminal.released or cancelled.is_set():
                code = ("RELEASE_UNVERIFIED" if not terminal.released else
                        "CANCELLED" if cancelled.is_set() else terminal.status)
                raise StageStopped(code, terminal.reason)
            proof = terminal.telemetry["supervisor_terminal"]
            return terminal.result, {"operation_sha256": plan["operation_sha256"],
                                     "terminal_sha256": proof["terminal_sha256"], "release_sha256": proof["release_sha256"],
                                     "status": terminal.status, "protected_dispatch": True,
                                     "supervisor_terminal": proof,
                                     "pgx_authority_sha256": terminal.telemetry["pgx_authority_sha256"]}
        self.workers.seal(directory, expected, plan)
        stage, _ = self.workers.stage(supervisor, port, operation, expected, plan, directory, lambda row: row, build=build)
        operation_sha = plan["operation_sha256"]
        lease = self.workers.lease
        claim = lease.root / f"{operation_sha}.claim.json"
        release = lease.root / f"{operation_sha}.release.json"
        published = directory / "inbox/terminals" / f"{expected['operation_id']}.json"
        diagnostics = PreflightDiagnostics(lease, "preparation")
        diagnostics.bind(plan, operation_sha)
        diagnostics.check = "interactive_admission"
        preparing = True
        try:
            if published.is_file() and release.is_file():
                terminal = read(published)
            elif claim.exists():
                terminal = stage.supervisor.reconcile(expected, output=stage.output)
            else:
                def preflight(_plan):
                    self.workers.preflight(operation, stage, port, directory, diagnostics=diagnostics)
                    report = read(directory / "preflight.json")
                    return {"status": report["status"], **report["proof"]}

                # La ventana activa y el preflight nativo se comprueban bajo el mismo StageLease.
                native_preflight_only = stage.monitored_gpu and getattr(self.workers, "stability_monitor", None) is not None
                approved = self.approval.prepare(operation, stage, profile="interactive",
                                                 preflight=None if native_preflight_only else preflight,
                                                 cancelled=cancelled)
                atomic(directory / "interactive-approval.json", {
                    "authorization": approved.authorization, "approved_sha256": approved.approved_sha256,
                    "preflight": "native_under_stagelease" if native_preflight_only else "preparation_and_native",
                })
                if cancelled.is_set():
                    raise StageStopped("CANCELLED")
                record_live_preflight(lease, port, directory)
                preparing = False
                terminal = self.workers.run_native(approved, cancelled)
        except InteractiveDeferred as error:
            atomic(directory / "preparation-error.json", diagnostics.measure(error.stop_code, str(error)))
            raise StageStopped(error.stop_code, str(error)) from error
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            if claim.exists():
                raise StageStopped("RELEASE_UNVERIFIED", str(error)) from error
            if cancelled.is_set():
                raise StageStopped("CANCELLED") from error
            code = InteractiveDeferred.stop_code if lease.owner.exists() else "PREFLIGHT_FAILED"
            if preparing:
                atomic(directory / "preparation-error.json", diagnostics.measure(code, str(error)))
            raise StageStopped(code, str(error)) from error
        observed = stage.telemetry().get("postflight")
        require(terminal["operation_id"] == expected["operation_id"], "Terminal de otra operación")
        proof = read(release) if release.is_file() else {}
        if (observed is None or proof.get("terminal_sha256") != digest(terminal)
                or proof.get("cgroup_state") != "removed"
                or proof.get("lease", {}).get("operation_sha256") != operation_sha
                or proof.get("postflight_sha256") != terminal.get("postflight_sha256", terminal.get("evidence", {}).get("postflight_sha256"))
                or observed["worker_close_verified"] is not True or observed["cuda_pids"] != []):
            raise StageStopped("RELEASE_UNVERIFIED")
        if terminal["status"] in {"STOPPED_MEMORY", "TIMED_OUT"}:
            raise StageStopped(terminal["status"], observed.get("stop_reason"))
        if cancelled.is_set():
            raise StageStopped("CANCELLED")
        if supervisor is F53CPUSupervisor and terminal["status"] == "FAILED" and observed.get("stop_reason"):
            raise StageStopped("FAILED", observed["stop_reason"])
        if failure := f53_failure(expected, plan, directory, terminal, observed):
            raise StageStopped(*failure)
        if observed["policy_compliant"] is not True:
            raise StageStopped("POSTFLIGHT_FAILED")
        if self.strict_worker_status and terminal["status"] != "SUCCEEDED":
            raise StageStopped(terminal["status"], observed.get("stop_reason"))
        receipt = {"operation_sha256": operation_sha, "terminal_sha256": digest(terminal),
                   "release_sha256": digest(proof), "status": terminal["status"], "postflight": observed}
        result = terminal["result"] if terminal["status"] == "SUCCEEDED" else None
        if result and "resources" in result:
            receipt["resources"] = result["resources"]
        return result, receipt

    def extraction_inputs(self, handoff, extraction):
        inputs = {**extraction, "handoff_sha256": digest(handoff),
                  "description_sha256": text_digest(handoff["refinement_result"]["original_description"]),
                  "session_sha256": handoff["provenance"]["source_session_sha256"],
                  "transcript_sha256": extraction["text_sha256"],
                  "worker_memory": {"transparent_hugepages": "disabled"}, "execution_timeout_seconds": F53_TIMEOUT}
        if extraction.get("native_format") in VERSIONS.values():
            require(self.f53_profile == cuda_text.F53_PROFILE and self.f53_independent_runtime is not None
                    and self.f53_independent_runtime["max_new_tokens"] == extraction["generation"]["max_new_tokens"],
                    "El contrato F5.3 compacto requiere el perfil CUDA independiente sellado")
        if self.decoder_root is not None or self.f53_profile == cuda_text.F53_PROFILE:
            inputs["constrained_decoding"] = self.osm_runtime.CONSTRAINED_DECODING
        runtime = (self.f53_selector_runtime if extraction.get("native_format") == SELECTOR_FORMAT
                   else self.f53_independent_runtime)
        if self.f53_profile == cuda_text.F53_PROFILE and runtime:
            maximum = runtime.get("max_new_tokens", extraction["generation"]["max_new_tokens"])
            require(type(maximum) is int and 0 < maximum <= extraction["generation"]["max_new_tokens"],
                    "Presupuesto de salida F5.3 fuera del perfil")
            inputs["generation"] = {**extraction["generation"], "max_new_tokens": maximum}
        return inputs

    def extract(self, operation, handoff, extraction, directory, cancelled):
        target = self.extraction_target(directory)
        inputs = self.extraction_inputs(handoff, extraction)
        if cancelled.is_set():
            raise StageStopped("CANCELLED")
        pending_path = directory / "pending.json"
        pending = read(pending_path)["expected"] if pending_path.is_file() else None
        configuration = pending["configuration_sha256"] if pending else (
            cuda_text.F53_CONFIGURATION if self.f53_profile == cuda_text.F53_PROFILE else qwen.QWEN_CPU_CONFIG_SHA256
        )
        if configuration == cuda_text.F53_CONFIGURATION:
            return self.extract_cuda(operation, inputs, target, directory, cancelled, pending)
        try:
            expected, plan, build, assets = self.prepare_cpu(operation, inputs, target)
        except (OSError, ValueError) as error:
            raise StageStopped("PREFLIGHT_FAILED", str(error)) from error
        port = self.cpu_port(expected, plan, target, directory, cancelled, assets)
        result, receipt = self.supervised(operation, expected, plan, port, F53CPUSupervisor,
                                          directory, cancelled, build=build)
        if result:
            receipt["worker"] = read(port.output / "worker-cpu.json")
        return result["raw_output"] if result else None, receipt

    @staticmethod
    def extraction_target(directory):
        return {"model": str(local_path("ATLAS_QWEN_MODEL_PATH", Path.home() / "models/hf/Qwen3-8B-b968826d9c46")),
                "output": str(directory / "execution")}

    def prepare_cpu(self, operation, inputs, target):
        decoder = self.osm_runtime
        decoder_root = self.decoder_root
        expected = self.workers.expected(operation, "qwen", qwen.QWEN_IDENTITY, qwen.QWEN_IDENTITY["revision"],
                                         qwen.QWEN_CPU_CONFIG_SHA256, qwen.POLICY_B_SHA256, inputs)
        timeout = inputs["execution_timeout_seconds"]
        require(type(timeout) is int and timeout == F53_TIMEOUT, "Plazo F5.3 fuera del perfil")

        def asset_hashes():
            files = {**qwen.asset_hashes(target), "extraction_worker": checksum(self.osm_worker),
                     "operation_deadline": checksum(Path(dialogue_cpu_deadline.__file__)),
                     "refinement_supervisor": checksum(Path(__file__)),
                     "extraction_validator": checksum(Path(cuda_text.__file__).with_name("qwen_gb10_ats_text.py"))}
            if decoder_root is not None:
                observed = digest(decoder.decoder_assets(decoder_root))
                require(observed == decoder.DECODER_ASSETS_SHA256, "Decodificador F5.3 divergente del perfil validado")
                files["constrained_decoder"] = observed
            return files

        def build(document, *, files, image_id):
            require(document == expected and image_id == qwen.IMAGE, "Identidad F5.3 divergente")
            return dict(contract_version="atlas-f53-cpu-one-shot-plan-v1", profile=qwen.QWEN_CPU_PROFILE,
                        **{key: expected[key] for key in ("session_id", "stage", "operation_id", "mode", "policy_sha256")},
                        operation_sha256=digest(expected), files=files, image_id=image_id,
                        container_name=f"atlas-f53-cpu-{operation['operation_id']}", timeout_seconds=timeout,
                        maximum_launches=1, retries=0, cpu_parallelism=PARALLELISM)

        return expected, build(expected, files=asset_hashes(), image_id=qwen.IMAGE), build, asset_hashes

    def cpu_port(self, expected, plan, target, directory, cancelled, asset_hashes):
        worker_path = self.osm_worker
        decoder = self.osm_runtime
        decoder_root = self.decoder_root

        class Port(F53CPUPort):
            def preflight(self, plan):
                require(asset_hashes() == plan["files"], "Activos F5.3 divergentes")
                command = self._create_command()
                require(command[command.index("--kill-after=2s") + 1] == str(plan["timeout_seconds"]),
                        "Watchdog F5.3 divergente")
                base = {key: plan["files"][key] for key in ("code", "target", "snapshot")}
                report = super().preflight({**plan, "files": base})
                return {**report, "verified_plan_sha256": digest(plan),
                        "supervisor_timeout_seconds": plan["timeout_seconds"],
                        "docker_watchdog_seconds": plan["timeout_seconds"]}

            def _create_command(self):
                command = super()._create_command()
                index = command.index("--entrypoint")
                command[index:index] = [
                    "-v", f"{worker_path}:/osm-worker.py:ro",
                    *(decoder.decoder_mounts(decoder_root) if decoder_root is not None else ()),
                ]
                return command[:-2] + ["/osm-worker.py", "worker", "/workspace/project", plan["operation_sha256"]]

        return Port(expected, plan, target, lease=self.workers.lease, cancelled=cancelled,
                    fetch_expected=self.workers.live(directory, cancelled))

    def prepare_cuda(self, operation, inputs, model, *, token_budget=None, pending=None):
        configured_runtime = (self.f53_selector_runtime if inputs.get("native_format") == SELECTOR_FORMAT
                              else self.f53_independent_runtime)
        runtime = pending.get("f53_independent_runtime") if pending else configured_runtime
        if inputs.get("native_format") == SELECTOR_FORMAT:
            require(runtime is not None and runtime == configured_runtime,
                    "Calificación del selector F5.3 divergente")
        require(runtime is not None or self.decoder_root is not None, "Falta el decodificador sellado F5.3 CUDA")
        if pending:
            cache, token_sha = pending["f53_static_cache"], pending["f53_input_ids_sha256"]
        elif token_budget is not None:
            cache, token_sha = token_budget
        else:
            options = {"python": Path(runtime["python"])} if runtime else {}
            cache, token_sha = cuda_text.f53_budget(model, inputs, **options)
        expected = self.workers.expected(operation, "qwen", qwen.QWEN_IDENTITY, qwen.QWEN_IDENTITY["revision"],
                                         cuda_text.F53_CONFIGURATION, cuda_text.POLICY_SHA256, inputs)
        expected.update(checkpoint=str(model), f53_static_cache=cache, f53_input_ids_sha256=token_sha,
                        f53_decoder_code=str(self.osm_worker))
        if runtime:
            expected["f53_independent_runtime"] = runtime
        else:
            expected["f53_decoder_root"] = str(self.decoder_root)
        return expected, cuda_text.build_f53(expected, files=cuda_text.f53_assets(expected), image_id=None)

    def extract_cuda(self, operation, inputs, target, directory, cancelled, pending):
        try:
            expected, plan = self.prepare_cuda(operation, inputs, Path(target["model"]), pending=pending)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            raise StageStopped("PREFLIGHT_FAILED", str(error)) from error
        port = cuda_text.Port(directory, expected, plan, lease=self.workers.lease,
                              fetch_expected=self.workers.live(directory, cancelled), cancelled=cancelled)
        result, receipt = self.supervised(operation, expected, plan, port, cuda_text.Supervisor, directory,
                                          cancelled, build=cuda_text.build_f53)
        if result and not receipt.get("protected_dispatch"):
            receipt["worker"] = read(port.output / "worker-cuda.json")
        return result["raw_output"] if result else None, receipt

    def quality(self, operation, cid, photo, directory, cancelled):
        result, receipt = self.visual_call(operation, cid, photo, (), directory, cancelled, quality=True)
        return result["record"] if result else None, receipt

    def verdicts(self, operation, plan, directory, cancelled):
        results, receipts = {}, []
        groups = {}
        associations = {row["image_id"]: row["candidate_id"] for row in plan["associations"]}
        for task in plan["physical"]["tasks"]:
            if not task["policy_unverifiable"]:
                groups.setdefault(task["image_id"], []).append(task)
        for image_id, tasks in groups.items():
            photo = plan["assets"][image_id]
            for start in range(0, len(tasks), 4):
                batch = tasks[start:start + 4]
                native, receipt = self.visual_call(
                    operation, associations[image_id], photo, [task["claim"] for task in batch], directory, cancelled,
                )
                receipts.append(receipt)
                records = {row["claim_id"]: row for row in native["records"]} if native else {}
                for task in batch:
                    record = records.get(task["claim"]["claim_id"])
                    if record:
                        results[task["task_id"]] = record
        for task in plan["physical"]["tasks"]:
            task_id = task["task_id"]
            results[task_id] = {**results.get(task_id, {"status": "failed", "verdict": "unverifiable"}),
                                "source": "supervised_cpu_bf16", "physical_task_id": task_id,
                                "image_id": task["image_sha256"], "atomic_claim_id": task["claim"]["claim_id"]}
        return results, {"visual_workers": receipts}

    def gate_and_claims(self, operation, cid, photo, claims, directory, cancelled):
        """Ejecuta una foto previamente filtrada bajo un único plan y StageLease."""
        return self.visual_call(operation, cid, photo, claims, directory, cancelled,
                                quality=True, combined=True)

    @staticmethod
    def visual_fixture(cid, photo, claims):
        selection = {"provider": photo.get("source", "mapillary"), "candidate_id": cid, "image_id": photo["image_id"],
                     "image_sha256": photo["sha256"], "sequence_id": photo["sequence_id"],
                     "orientation_comparable": False}
        fixture = {"request": {}, "claims": {"claims": list(claims)}, "associations": [selection]}
        fixture["fixture_id"] = f"interactive-v4-{digest(fixture)}"
        return fixture, selection

    def write_visual_inputs(self, inputs, directory, fixture, photo, *, quality):
        inputs.mkdir(parents=True, exist_ok=True, mode=0o700)
        review = {"fixture_id": fixture["fixture_id"], "review_status": "complete",
                  "records": [{"claim": claim, "decision": "approved", "reason": "Evidencia literal ligada al turno."}
                              for claim in fixture["claims"]["claims"]]}
        documents = {"fixture.json": fixture, "review.json": review,
                     "assets.json": {"assets": [{**photo, "logical_path": "photo.jpg"}]}}
        if quality:
            documents["quality-policy.json"] = self.quality_policy
        for name, doc in documents.items():
            path = inputs / name
            if path.exists():
                require(read(path) == doc, "Entrada visual persistida divergente")
            else:
                atomic(path, doc)
        image = inputs / "photo.jpg"
        if not image.is_file():
            raw = (directory / photo["logical_path"]).read_bytes()
            require(len(raw) == photo["size_bytes"] and sha256(raw).hexdigest() == photo["sha256"],
                    "Fotografía visual divergente")
            image.write_bytes(raw)
        require(checksum(image) == photo["sha256"], "Entrada fotográfica divergente")
        return documents, image

    def prepare_visual_batch(self, operation, views, claims, directory, *, handoff_sha256, packet_target):
        """Genera entradas y plan sin crear un puerto de ejecución ni abrir el modelo."""
        from scripts import qwen_vl_gb10_supervised as cuda

        protected = getattr(self.workers, "protected_dispatch", False)
        require(protected == callable(packet_target), "El destino del paquete no corresponde al modo de ejecución")
        require(1 <= len(claims) <= 4 and all(not claim["requires_orientation"] for claim in claims),
                "El worker conjunto requiere claims ejecutables")
        model = (self.visual_checkpoint if protected and getattr(self, "visual_checkpoint", None) is not None
                 else local_path("ATLAS_INTERACTIVE_VLM_MODEL", Path.home() / "models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8"))
        fixtures = [self.visual_fixture(photo.get("candidate_id", key), photo, claims)
                    for key, photo in views.items()]
        keyed_views = any(key != selection["candidate_id"]
                          for key, (_, selection) in zip(views, fixtures, strict=True))
        if keyed_views:
            require(all(key == selection["image_id"] for key, (_, selection) in zip(views, fixtures, strict=True)),
                    "Las vistas múltiples se identifican por su fotografía")
        parent_id = operation["operation_id"]
        batch_sha = digest([parent_id, cuda.PROFILE, [fixture["fixture_id"] for fixture, _ in fixtures]])
        # Los lotes ya preparados conservan su operación, montaje y autorización anteriores.
        legacy = (directory / batch_sha).exists()
        operation = {**operation, "operation_id": batch_sha if legacy else visual_operation_id(batch_sha)}
        packet = directory / operation["operation_id"]
        names = [f"{index:02d}" for index in range(len(fixtures))]
        inputs = [packet / "views" / name for name in names]
        for (fixture, _), photo, target in zip(fixtures, views.values(), inputs, strict=True):
            self.write_visual_inputs(target, directory, fixture, photo, quality=True)
        independent = self.visual_independent_runtime
        if independent:
            decoder_files = {}
        else:
            decoder_files = self.osm_runtime.decoder_assets(self.decoder_root)
            require(digest(decoder_files) == self.osm_runtime.DECODER_ASSETS_SHA256, "Decodificador visual divergente")
        expected = self.workers.expected(operation, "qwen3_vl_final", v4.MODEL, cuda.REVISION,
            self.cuda_visual_config, cuda.POLICY_SHA256, {
                "profile": cuda.PROFILE, "checkpoint": str(model), "runner": str(self.cuda_visual_worker),
                "cache": str(self.vision_cache_source), "decoder": str(self.decoder_root),
                "decoder_files": decoder_files, "views": names, "operation_input_sha256": operation["input_sha256"],
                **({"view_identity": "image_id"} if keyed_views else {}),
                **({"handoff_sha256": handoff_sha256} if protected else {}),
                **({"parent_operation_id": parent_id, "batch_sha256": batch_sha} if not legacy else {}),
                **({"prefill_mlp_tokens": self.visual_prefill_mlp_tokens}
                   if self.visual_prefill_mlp_tokens is not None else {}),
                **({"explicit_cuda_close": True} if self.visual_explicit_cuda_close else {}),
                **({"independent_runtime": independent} if independent else {}),
            })

        def live_files():
            target = packet_target(expected) if protected else None
            return cuda.assets(packet, expected, decoder_files, packet_target=target)

        plan = cuda.build(expected, files=live_files(), image_id=None)

        return operation, expected, plan, packet, fixtures, live_files

    def visual_batch(self, operation, views, claims, directory, cancelled, *, handoff_sha256=None):
        from scripts import qwen_vl_gb10_supervised as cuda

        if cancelled.is_set():
            raise StageStopped("CANCELLED")
        protected = getattr(self.workers, "protected_dispatch", False)
        if protected:
            from src.tfg_phase0.pgx_supervisor_dispatch import valid_sha

            require(valid_sha(handoff_sha256), "El lote protegido requiere un handoff sellado")
            pgx = getattr(getattr(self.workers, "protected_refinement_dispatch", None), "__self__", None)
            if pgx is None or "vlm-batch" not in pgx.refinement_profiles:
                raise StageStopped("PGX_REFINEMENT_NOT_QUALIFIED")
        operation, expected, plan, packet, fixtures, live_files = self.prepare_visual_batch(
            operation, views, claims, directory, handoff_sha256=handoff_sha256,
            packet_target=pgx.visual_packet_target if protected else None)
        names = expected["input"]["views"]
        inputs = [packet / "views" / name for name in names]
        independent = self.visual_independent_runtime

        class Supervisor(cuda.VisualSupervisor):
            modes = ("real",)
            build_plan = staticmethod(cuda.build)

            @staticmethod
            def _terminal(expected, verdict, observed, output):
                status, result = verdict["status"], None
                if status == "SUCCEEDED":
                    status = "FAILED"
                    try:
                        proof = read(output / "receipt.json")
                        require(observed["policy_compliant"] and observed["resource_release_verified"]
                                and proof["identity"] == read(packet / "dq56-control/armed")
                                and proof["plan_sha256"] == digest(plan) and proof["tensors"] == 750
                                and proof["phase_sha256"] == checksum(output / "phases.jsonl")
                                and list(proof["runs"]) == names, "Recibo VLM CUDA divergente")
                        if independent:
                            require(proof["independent_runtime"]["python"] == independent["python"],
                                    "Recibo de entorno VLM divergente")
                        if expected["input"].get("explicit_cuda_close"):
                            require(cuda.valid_cuda_close(proof), "Cierre explícito VLM divergente")
                        records = {}
                        for key, name, (fixture, selection), target in zip(views, names, fixtures, inputs, strict=True):
                            path = output / name / "run.json"
                            require(proof["runs"][name] == checksum(path), "Resultado de vista divergente")
                            records[key] = validate_gate_and_claims(
                                read(path), fixture, selection, target, self.gate,
                                quality_policy=self.quality_policy, vision_cache=self.vision_cache_source, cuda=True,
                            )
                        result = {"views": records, "resources": {"loading": proof["timing"],
                                  "views": {cid: row["resources"] for cid, row in records.items()}}}
                        status = "SUCCEEDED"
                    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
                        pass
                return {"operation_id": expected["operation_id"], "status": status, "result": result,
                        "postflight_sha256": digest(observed)}

        port = cuda.Port(packet, expected, plan, lease=self.workers.lease, cancelled=cancelled,
                         fetch_expected=self.workers.live(packet, cancelled), live_files=live_files)
        result, receipt = self.supervised(operation, expected, plan, port, Supervisor, packet, cancelled, build=cuda.build)
        return result["views"] if result else {}, receipt

    def visual_call(self, operation, cid, photo, claims, directory, cancelled, *, quality=False, combined=False):
        if cancelled.is_set():
            raise StageStopped("CANCELLED")
        if combined:
            require(quality and self.vision_cache_source is not None and 1 <= len(claims) <= 4
                    and all(not claim["requires_orientation"] for claim in claims),
                    "El worker conjunto requiere hasta cuatro claims ejecutables y caché visual")
        model = local_path("ATLAS_INTERACTIVE_VLM_MODEL", Path.home() / "models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8")
        fixture, selection = self.visual_fixture(cid, photo, claims)
        mode = "gate_and_claims" if combined else quality
        operation = {**operation, "operation_id": digest([operation["operation_id"], fixture["fixture_id"], mode])}
        packet = directory / operation["operation_id"]
        inputs = packet / "inputs"
        documents, image = self.write_visual_inputs(inputs, directory, fixture, photo, quality=quality)
        runner, gate, runtime = self.visual_worker, self.quality_source, self.checkpoint_runtime
        vision_cache = self.vision_cache_source if combined or not quality else None
        gate_timeout = self.quality_policy["limits"]["maximum_wall_seconds"]
        timeout = gate_timeout + VERDICT_TIMEOUT if combined else gate_timeout if quality else VERDICT_TIMEOUT
        gate_contract = self.gate
        expected = self.workers.expected(operation, "qwen3_vl_final", v4.MODEL, v4.MODEL["revision"],
            self.visual_config, v4.POLICY_SHA256, {"fixture_id": fixture["fixture_id"], "quality_gate": quality,
                                                   "operation_input_sha256": operation["input_sha256"],
                                                   **({"gate_and_claims": True} if combined else {})})
        expected.update(model_path=str(model), checkpoint_runtime=str(runtime), checkpoint_reader="RWF_DONTCACHE",
                        execution_profile="cpu_bf16_mmap_sequential", worker_environment=VISUAL_ENV,
                        processor_before_cuda=True, allocator_warmup="cpu_no_accelerator")

        def live_files():
            aux = [path for path in model.iterdir() if path.suffix in (".json", ".txt")]
            for name, (size, _) in v4.MODEL_FILES["qwen3-vl-8b"].items():
                path = model / name
                require(not path.is_symlink() and path.stat().st_size == size, "Snapshot visual divergente")
            files = [image, *(inputs / name for name in documents), *aux, runner, gate, Path(__file__),
                     Path(v4.__file__), Path(host.HOST_CODE), Path(v4.LEASE_CODE), Path(v4.docker.__file__),
                     *v4.ROOT.glob("src/**/*.py"), *runtime.glob("research/*.py"),
                     *runtime.glob("scripts/*.py"), *runtime.glob("src/**/*.py")]
            if vision_cache is not None:
                files.append(vision_cache)
            require(all(path == path.resolve() for path in files)
                    and all(not any(char in str(path) for char in ":\n,") for path in (model, runner, gate, runtime, packet)),
                    "Activos visuales fuera de rutas verificables")
            return {str(path): checksum(path) for path in files}

        def build(expected, *, files, image_id):
            return {**v4.build_plan(expected, files=files, image_id=image_id), "timeout_seconds": timeout,
                    **{key: expected[key] for key in ("session_id", "stage", "configuration_sha256", "model_revision")}}

        plan = build(expected, files=live_files(), image_id=v4.IMAGE)

        class Port(v4.V4Port):
            def _live(self):
                require(not cancelled.is_set() and read(packet / "pending.json")["expected"] == expected
                        and live_files() == plan["files"], "Sello visual divergente o cancelado")

            def _create_command(self):
                command = super()._create_command()
                command[command.index(f"{v4.RUNNER}:/job/scripts/runner.py:ro")] = f"{runner}:/job/scripts/runner.py:ro"
                gpu = command.index("--gpus")
                del command[gpu:gpu + 2]
                cuda = command.index("CUDA_VISIBLE_DEVICES=0")
                command[cuda - 1:cuda + 1] = [item for key, value in VISUAL_ENV.items() for item in ("-e", f"{key}={value}")]
                index = command.index("--entrypoint")
                command[index:index] = ["-v", f"{runtime}:/checkpoint-runtime:ro"]
                command.extend(("--checkpoint-runtime", "/checkpoint-runtime", "--cpu-processor-first", "--cpu-bf16"))
                command[command.index(v4.docker.GATE) + 1] = str(timeout)
                if quality:
                    index = command.index("--entrypoint")
                    command[index:index] = ["-v", f"{gate}:/job/src/tfg_phase0/visual_quality_gate.py:ro"]
                    command.extend(("--quality-policy", "/inputs/quality-policy.json"))
                if combined:
                    command.append("--gate-and-claims")
                if vision_cache is not None:
                    index = command.index("--entrypoint")
                    cache_path = "/job/vision-feature-cache.py"
                    command[index:index] = ["-v", f"{vision_cache}:{cache_path}:ro"]
                    command.extend(("--reuse-vision-features", "--vision-cache-source", cache_path))
                return command

            def _diagnostic_sample(self, identity, state, sample, started):
                if cancelled.is_set():
                    raise InterruptedError("Operación cancelada")
                diagnostic = super()._diagnostic_sample(identity, state, sample, started)
                if refresh_visual_exit(state, diagnostic, lambda: self._inspect(identity["container_id"])["State"]):
                    return super()._diagnostic_sample(identity, state, sample, started)
                return diagnostic

        class Supervisor(v4.V4Supervisor):
            @staticmethod
            def _terminal(expected, verdict, observed, output):
                status, result = verdict["status"], None
                if status == "SUCCEEDED":
                    status = "FAILED"
                    if observed["policy_compliant"]:
                        try:
                            run = read(output / "run.json")
                            validator = validate_gate_and_claims if combined else validate_visual
                            result = validator(run, fixture, selection, inputs, gate_contract,
                                               quality_policy=documents.get("quality-policy.json"),
                                               vision_cache=vision_cache)
                            status = "SUCCEEDED"
                        except (ValueError, KeyError, OSError, TypeError, RuntimeError):
                            pass
                return {"operation_id": expected["operation_id"], "status": status, "result": result,
                        "postflight_sha256": digest(observed)}

        port = Port(expected, plan, packet, self.workers.lease)
        return self.supervised(operation, expected, plan, port, Supervisor, packet, cancelled, build=build)


def validate_gate_and_claims(run, fixture, selection, inputs, gate, *, quality_policy, vision_cache, cuda=False):
    require(run["contract_version"] == "visual-gate-and-claims-v1"
            and run["quality_policy_sha256"] == checksum(inputs / "quality-policy.json"),
            "Política conjunta divergente")
    quality = validate_visual(run["quality"], fixture, selection, inputs, gate, quality_policy=quality_policy, cuda=cuda)
    accepted = quality["record"]["quality_decision"] == "ACCEPT"
    claims = validate_visual(run["claims"], fixture, selection, inputs, gate, quality_policy=None,
                             vision_cache=vision_cache, preceding_encodes=1, admitted=accepted, cuda=cuda)
    counts = run["preprocessing"]
    require(set(counts) == {"computed", "reused"}
            and all(type(value) is int and value >= 0 for value in counts.values())
            and counts["computed"] + counts["reused"] == 1 + len(claims["records"]),
            "Telemetría de preprocesamiento divergente")
    if cuda:
        reuse = claims["resources"]["vision_feature_reuse"]
        require(counts == {"computed": 1, "reused": len(claims["records"])}
                and reuse["vision_computed"] == 1 and reuse["vision_reused"] == len(claims["records"]),
                "Reutilización CUDA divergente")
    return {"record": quality["record"], "records": claims["records"], "resources": {
        **claims["resources"], "gate": quality["resources"], "preprocessing": counts,
    }}


def validate_visual(run, fixture, selection, inputs, gate, *, quality_policy, vision_cache=None,
                    preceding_encodes=0, admitted=True, cuda=False):
    resources = run["resources"]
    profile = resources["execution_profile"]
    require((profile["device"], profile["loader"]) == (
                ("cuda", "ats_dlpack_read_only") if cuda else ("cpu", "safetensors_mmap_sequential"))
            and profile["dtype"] == "bfloat16" and profile["attention"] == "sdpa"
            and profile["parallelism"] == {key: PARALLELISM[key] for key in ("intra_op", "inter_op")}
            and (0 < resources["cuda_peak_allocated_bytes"] <= resources["cuda_peak_reserved_bytes"] if cuda else
                 resources["cuda_peak_allocated_bytes"] == resources["cuda_peak_reserved_bytes"] == 0),
            "Perfil visual divergente")
    if quality_policy:
        row, = run["attempts"]
        generation = resources["quality_generation"]
        gate.validate_generated_quality(resources["native_quality_output"], eos_reached=generation["eos_reached"])
        require(run["contract_version"] == "visual-quality-replacement-result-v1"
                and run["policy"] == quality_policy and gate.refresh_run_id(run) == run["run_id"]
                and generation["eos_reached"] is True and 0 < generation["output_tokens"] <= 48
                and run["summary"]["quality_vlm_calls"] == 1
                and run["summary"]["claim_vlm_calls"] == run["summary"]["network_downloads"] == 0
                and all(run["protocol"][key] is False for key in ("ground_truth_used", "rerank_feedback_used",
                        "query_text_used_for_quality", "claims_used_for_quality", "i01_i20_used"))
                and row["quality_status"] == "valid" and row["quality_source"] == "executed"
                and all(row[key] == selection[key] for key in ("candidate_id", "image_id", "image_sha256"))
                and row["quality_task_id"] == gate.quality_task_id(
                    image_sha256=selection["image_sha256"], model=quality_policy["quality_model"])
                and gate.parse_quality_decision(resources["native_quality_output"]) == {
                    "decision": row["quality_decision"], "reason_codes": row["reason_codes"]},
                "Recibo de calidad divergente")
        return {"record": row, "resources": resources}
    rows = run["records"]
    if vision_cache is not None:
        reuse = resources["vision_feature_reuse"]
        identity = reuse["identity"]
        computed, reused = reuse["vision_computed"], reuse["vision_reused"]
        require(profile["vision_feature_reuse"] == checksum(vision_cache)
                and identity["photo_sha256"] == selection["image_sha256"]
                and identity["execution_profile"] == profile and identity["model"] == run["model"]
                and identity["transform"] == "rgb-convert-no-exif-transpose"
                and computed + reused == preceding_encodes + len(rows) and computed == len(reuse["encodings"])
                and all(row["embedding_dtype"] == "torch.bfloat16"
                        and all(re.fullmatch(r"[0-9a-f]{64}", row[key])
                                for key in ("input_sha256", "embeddings_sha256"))
                        for row in reuse["encodings"]),
                "Identidad de codificación visual divergente")
    claims = fixture["claims"]["claims"]
    sealed = {f"{name}_sha256": checksum(inputs / path) for name, path in (
        ("fixture", "fixture.json"), ("asset_manifest", "assets.json"), ("reviewed_claims", "review.json"),
    )}
    require(run["inputs"] == sealed and run["fixture_id"] == fixture["fixture_id"]
            and run["approved_claims"] == claims and run["generation"]["contract"] == "verdict_only_v4"
            and {key: run["model"][key] for key in v4.MODEL} == v4.MODEL
            and run["protocol"]["ground_truth_used"] is False
            and sorted(row["claim_id"] for row in rows) == sorted(claim["claim_id"] for claim in claims if admitted)
            and all(all(row[key] == selection[key] for key in ("candidate_id", "image_id", "image_sha256"))
                    and row["status"] == "valid" and parse_verdict_only(row["raw_output"]) == row["verdict"] for row in rows),
            "Veredictos visuales divergentes")
    return {"records": rows, "resources": resources}
