#!/usr/bin/env python3
"""Puerto aislado de calificación F5.3. Reutiliza supervisión y recursos DQ56."""

import argparse
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
from importlib.util import find_spec
import os
from pathlib import Path
import re
import sys
from threading import Event
from time import monotonic, monotonic_ns
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import prepare_f53_selector_qualification as preparation

CHECKPOINT = preparation.paths()
from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import POLICY_SHA256, _owned, check_authorization
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts import qwen_gb10_supervised_text as text_port
from scripts.dq56_host_close import await_cgroup_close
from scripts.dq_pilot32_e0_contract import GEN
from scripts.f53_independent_runtime import installed_assets, worker_origins
from scripts.pgx_cuda_context_close import reset_own_cuda_context
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from src.tfg_phase0.dialogue_text_blocks import text_digest

SOURCE = Path(__file__).resolve()
RUNTIME = preparation.RUNTIME
PROFILE = text_port.F53_PROFILE
CONFIGURATION = digest({"runtime": text_port.F53_CONFIGURATION, "selector": preparation.FORMAT})
SCOPE = "atlas-f53-selector-qualification-scope/v1"
LIMITS = {"maximum_launches": 1, "retries": 0, "downloads": 0}
ISO = host.isolation
qwen = text_port.qwen
# Algunos módulos históricos anteponen su montaje durante el import.
sys.path.insert(0, str(preparation.ROOT))


def assets():
    from scripts.qwen_gb10_ats_text import DECODER_CODE

    base = preparation.ROOT
    local = [SOURCE, Path(preparation.__file__), preparation.CONTROL, RUNTIME, DECODER_CODE,
             base / "scripts/dq56_host_close.py",
             base / "scripts/pgx_cuda_context_close.py",
             base / "backend/atlas_api/dialogue_refinement_conditioned.py",
             base / "backend/atlas_api/dialogue_refinement.py"]
    modules = ("f53_hybrid", "f53_literal_plan", "f53_budgeted_contract", "f53_self_contained",
               "f53_closure_evidence", "f53_literal_grounding", "f5_geographic_extraction",
               "compact_osm_extraction", "dialogue_osm_extraction", "hybrid_osm_extraction",
               "osm_f53_adapter", "osm_geometry_verifier", "osm_candidate_scoring", "structured_osm_reranking")
    local.extend(Path(find_spec(f"src.tfg_phase0.{module}").origin) for module in modules)
    return {**text_port.assets(CHECKPOINT), **installed_assets(read(RUNTIME)),
            **{str(path): preparation.checksum(path) for path in local}}


def plan_for(expected, *, files, image_id):
    from jsonschema import Draft202012Validator
    from scripts.qwen_gb10_ats_text import f53_static_cache_spec

    inp = expected["input"]
    cache = expected["f53_static_cache"]
    maximum = inp["generation"]["max_new_tokens"]
    schema = inp["native_schema"]
    Draft202012Validator.check_schema(schema)
    require(expected["configuration_sha256"] == CONFIGURATION and expected["policy_sha256"] == POLICY_SHA256
            and expected["contract_version"] == qwen.OPERATION and expected["mode"] == "real"
            and expected["component"] == "qwen" and expected["model"] == qwen.QWEN_IDENTITY
            and expected["model_revision"] == qwen.QWEN_IDENTITY["revision"]
            and expected["ground_truth_used"] is False and expected["stage"] in ("E0", "E1", "E2", "E3")
            and expected["session_id"] == f"dq-iterative-{expected['operation_id']}"
            and re.fullmatch(r"[a-f0-9-]{36}", expected["operation_id"])
            and expected["independent_runtime"] == read(RUNTIME) and expected["checkpoint"] == str(CHECKPOINT)
            and expected["input_sha256"] == digest(inp) and inp["native_format"] == preparation.FORMAT
            and inp["prompt_sha256"] == text_digest(inp["prompt"]) and inp["native_schema_sha256"] == digest(schema)
            and cache == f53_static_cache_spec(cache["input_tokens"], maximum)
            and 0 < maximum <= text_port.F53_MAX_NEW
            and cache["max_cache_len"] <= min(text_port.F53_MAX_CACHE, GEN["context_tokens"])
            and re.fullmatch(r"[a-f0-9]{64}", expected["f53_input_ids_sha256"]) and image_id is None,
            "Contrato, procedencia o capacidad del selector divergentes")
    return {"contract_version": "atlas-f53-selector-one-shot-plan/v1", "profile": PROFILE,
            **{key: expected[key] for key in ("session_id", "stage", "operation_id", "mode", "policy_sha256",
                                              "configuration_sha256", "model_revision", "component",
                                              "independent_runtime")},
            "operation_sha256": digest(expected), "files": files, "image_id": None,
            "timeout_seconds": text_port.F53_TIMEOUT, "cgroup_memory_max": text_port.MEMORY_MAX,
            "maximum_launches": 1, "retries": 0, "versions": text_port.RUNTIME_VERSIONS}


def scope_expected(source, session, operation, case_hash, inp, probe):
    inp = {**inp, "description_sha256": text_digest(source.original_description),
           "transcript_sha256": text_digest(source.accumulated_description),
           "session_sha256": digest({"session": session, "case": case_hash})}
    return {"contract_version": qwen.OPERATION, "configuration_sha256": CONFIGURATION, "policy_sha256": POLICY_SHA256,
            "mode": "real", "component": "qwen", "model": qwen.QWEN_IDENTITY,
            "model_revision": qwen.QWEN_IDENTITY["revision"], "stage": source.final_stage, "session_id": session,
            "operation_id": operation, "ground_truth_used": False, "independent_runtime": read(RUNTIME),
            "checkpoint": str(CHECKPOINT), "input": inp, "input_sha256": digest(inp),
            "f53_static_cache": probe["cache"], "f53_input_ids_sha256": probe["input_ids_sha256"]}


def case_source(case):
    from dataclasses import replace
    from src.tfg_phase0.osm_geometry_verifier import STAGES

    desc, questions, answers = (case[k] for k in ("description", "questions", "answers"))
    require(type(desc) is str and bool(desc.strip()) and type(questions) is list and type(answers) is list
            and len(questions) == len(answers) < len(STAGES)
            and all(type(value) is str and bool(value.strip()) for value in [*questions, *answers]),
            "Entrada literal de testimonio incompleta")
    # El validador común comparte la interfaz de refinamiento. Sus 50 IDs internos solo
    # satisfacen la cardinalidad de esa interfaz. El modelo recibe exclusivamente los literales.
    return replace(preparation.transcript_control(desc), human_questions=tuple(questions),
                   human_answers=tuple(answers), accumulated_description="\n".join((desc, *answers)),
                   final_stage=STAGES[len(answers)])


def materialize(case_path, consent_path, reference_path, directory):
    from backend.atlas_api.dialogue_refinement_conditioned import admit_conditioned_extraction
    from src.tfg_phase0.f53_hybrid import compact

    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "" and os.environ.get("HF_HUB_OFFLINE") == "1"
            and os.environ.get("TRANSFORMERS_OFFLINE") == "1", "Preparación offline obligatoria")
    case, consent, reference = (read(path) for path in (case_path, consent_path, reference_path))
    case_hash = preparation.checksum(case_path)
    require(set(case) == {"case_id", "partition", "description", "questions", "answers", "provenance"}
            and case["partition"] in ("development", "calibration") and bool(case["case_id"])
            and case["provenance"]["kind"] == "witness" and case["provenance"]["outside_reserved_sets"] is True
            and consent["case_sha256"] == case_hash and consent["allowed_for_selector_qualification"] is True
            and bool(consent["authorization_reference"])
            and reference["case_sha256"] == case_hash and reference["independent"] is True
            and bool(reference["reviewer_reference"]) and bool(reference["rationale"]),
            "Faltan procedencia del testimonio, permiso de procesamiento o referencia independiente")
    source = case_source(case)
    operation = str(uuid4())
    session = f"dq-iterative-{operation}"
    prepared = preparation.prepare_selection(source, session)
    inp = preparation.selection_input(prepared)
    choices = preparation.validate_selection(compact(reference["choices"]), inp["native_schema"])
    require("?" not in choices.values(), "La referencia positiva debe resolver todos los grupos materiales")
    admitted = admit_conditioned_extraction(source, session, answer=compact(choices), selection_sha256=inp["selection_sha256"])
    require(admitted["status"] == "admitted" and admitted["coverage_accredited"],
            "La referencia no supera la validación común")
    probe = preparation.isolated_probe(inp, choices)
    expected = scope_expected(source, session, operation, case_hash, inp, probe)
    files = assets()
    directory.mkdir(mode=0o700)
    proof_path = directory / "offline.json"
    publish(proof_path, native_bytes({"probe": {key: value for key, value in probe.items() if key != "assets"},
                                     "positive_reference_common_validation": admitted["audit"]["qwen"]["validation"]}))
    scope = {"contract": SCOPE, "status": "PENDING_OPERATOR_AUTHORIZATION", "limits": LIMITS,
             "expected": expected, "native_plan": plan_for(expected, files=files, image_id=None),
             "case": preparation.binding(case_path), "consent": preparation.binding(consent_path),
             "offline": preparation.binding(proof_path), "independent_reference_sha256": preparation.checksum(reference_path)}
    path = directory / "scope.json"
    publish(path, native_bytes(scope))
    print(preparation.checksum(path))


def verify_scope(directory, seal, *, full):
    scope_path = directory / "scope.json"
    scope = read(scope_path)
    expected, plan = scope["expected"], scope["native_plan"]
    require(preparation.checksum(scope_path) == seal and scope["contract"] == SCOPE
            and scope["status"] == "PENDING_OPERATOR_AUTHORIZATION" and scope["limits"] == LIMITS
            and plan == plan_for(expected, files=assets() if full else plan["files"], image_id=None),
            "Sello o activos ejecutables del selector divergentes")
    if full:
        for key in ("case", "consent", "offline"):
            item = scope[key]
            require(preparation.binding(Path(item["path"])) == item, "Procedencia offline divergente")
    return scope


class Port(text_port.Port):
    # El worker conserva su propio PID y espera el muestreo tras cerrar CUDA.
    supervised_close = True
    memory_monitor_version = "atlas-dq56-memory-monitor-v4-close-v2"

    def __init__(self, directory, scope, seal, lease):
        expected, plan = scope["expected"], scope["native_plan"]
        super().__init__(directory, expected, plan, lease=lease, cancelled=Event(),
                         fetch_expected=lambda: read(directory / "scope.json")["expected"])
        self.seal = seal

    def verify_packet(self):
        scope = verify_scope(self.packet, self.seal, full=True)
        require(not self.cancelled.is_set() and self.plan == scope["native_plan"], "Plan DQ56 divergente")

    def start(self, plan):
        self.verify_packet()
        owner = read(self.lease.owner)
        require(plan == self.plan and owner["operation_sha256"] == plan["operation_sha256"]
                and owner["operation_id"] == plan["operation_id"] and host._unit(self.unit)["LoadState"] == "not-found"
                and not host.ollama_models() and not host._cuda_pids() and host._other_pipeline_absent(),
                "Recursos o StageLease divergentes al lanzar el selector")
        self.control.mkdir(mode=0o700)
        host.command(
            "systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
            "--expand-environment=no", "--unit=" + self.unit, "--description=" + self.label,
            "--working-directory=" + str(host.ROOT), "--property=KillMode=control-group",
            "--property=TimeoutStopSec=10s", "--property=Restart=no", "--property=UMask=0077",
            "--property=RuntimeMaxSec=" + str(plan["timeout_seconds"]),
            "--property=MemoryMax=" + str(plan["cgroup_memory_max"]), *ISO.PROPERTIES,
            "--property=StandardInput=null", "--property=StandardError=inherit",
            "--property=StandardOutput=append:" + str(self.control / "worker.log"),
            "--property=UnsetEnvironment=PYTHONPATH PYTHONHOME CUDA_VISIBLE_DEVICES LD_LIBRARY_PATH LD_PRELOAD LD_AUDIT",
            *(f"--setenv={key}={value}" for key, value in host.ENV.items()), "--",
            *ISO.launch(self.python, self.control / "armed", SOURCE, "worker", self.packet, "--sha256", self.seal),
        )
        row = host._unit(self.unit)
        identity = {"unit": self.unit, "invocation_id": row["InvocationID"], "pid": int(row["MainPID"]),
                    "cgroup_path": row["ControlGroup"], "operation_sha256": plan["operation_sha256"]}
        _owned(plan, identity)
        require(self._ours(identity)["ActiveState"] == "active"
                and host._cgroup(identity["pid"]) == identity["cgroup_path"], "Cgroup del selector divergente")
        return identity


def validate_proof(expected, proof):
    from jsonschema import ValidationError

    inp = expected["input"]
    try:
        preparation.validate_selection(proof["raw_output"], inp["native_schema"])
    except ValidationError as error:
        raise ValueError("Selección ajena al esquema sellado") from error
    require(proof["static_cache"] == expected["f53_static_cache"]
            and proof["input_ids_sha256"] == expected["f53_input_ids_sha256"]
            and proof["input_tokens"] == expected["f53_static_cache"]["input_tokens"]
            and proof["observed_eos_allowed"] and proof["parser_can_end"] and not proof["possible_truncation"]
            and proof["eos_token_id"] in GEN["eos_token_id"]
            and 0 < proof["output_tokens"] <= inp["generation"]["max_new_tokens"]
            and proof["independent_runtime"]["python"] == expected["independent_runtime"]["python"]
            and proof["independent_runtime"]["decoder_seal_sha256"] == expected["independent_runtime"]["decoder_seal_sha256"],
            "Tokenización, terminación o entorno selector divergentes")


class Supervisor(text_port.Supervisor):
    build_plan = staticmethod(plan_for)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        if verdict["status"] == "SUCCEEDED":
            try:
                proof = read(output / "worker-cuda.json")
                validate_proof(expected, proof)
                close = proof["cuda_close"]
                require(close["device_reset_return_code"] == 0
                        and 0 < close["before_ns"] <= close["after_ns"], "Cierre CUDA del selector sin acreditar")
            except (OSError, ValueError, KeyError, TypeError):
                verdict = {**verdict, "status": "FAILED"}
        return text_port.Supervisor._terminal(expected, verdict, observed, output)


def generate(torch, model, tokenizer, trace, expected):
    from transformers import StaticCache, StoppingCriteria, StoppingCriteriaList
    from scripts.qwen_gb10_ats_text import f53_parser_state
    from scripts.run_dq_qwen_cpu_worker import GENERATION_KEYS
    from src.tfg_phase0.qwen_cartographic_blocks import completion_telemetry

    inp = expected["input"]
    config, tokens, cache, token_hash = preparation.token_inputs(tokenizer, inp)
    require(cache == expected["f53_static_cache"] and token_hash == expected["f53_input_ids_sha256"]
            and cache["max_cache_len"] <= model.config.max_position_embeddings
            and model.generation_config.use_cache is not False and model.generation_config.cache_implementation is None,
            "Tokens o KV del selector fuera del sello")
    decoder = preparation.constraint(tokenizer, inp["native_schema"])
    prompt = tokens["input_ids"][0].tolist()
    kwargs = {key: config[key] for key in GENERATION_KEYS}
    static = StaticCache(config=model.config, max_cache_len=cache["max_cache_len"])
    first = None

    class FirstToken(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            nonlocal first
            if first is None:
                torch.cuda.synchronize()
                first = monotonic()
                trace("first_token")
            return False

    tokens = tokens.to("cuda:0")
    trace("generation_cache_selected", **cache)
    trace("prefill_start", input_tokens=len(prompt))
    started = monotonic()
    with torch.inference_mode():
        output = model.generate(**tokens, **kwargs, use_cache=True, disable_compile=True, past_key_values=static,
                                prefix_allowed_tokens_fn=decoder, stopping_criteria=StoppingCriteriaList([FirstToken()]))
        torch.cuda.synchronize()
    finished = monotonic()
    completion = output[0, len(prompt):].tolist()
    raw = tokenizer.decode(completion, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    telemetry = completion_telemetry(completion, eos_ids=config["eos_token_id"], limit=config["max_new_tokens"])
    state = f53_parser_state(decoder.token_enforcer, prompt, completion, telemetry["eos_token_id"], config["eos_token_id"])
    forbidden = {tokenizer.convert_tokens_to_ids(tag) for tag in ("<think>", "</think>")}
    require(first is not None and telemetry["stop_reason"] == "eos" and not forbidden.intersection(completion),
            "Terminación no conforme del selector")
    trace("generation_finished", input_tokens=len(prompt), generated_tokens=len(completion),
          generation_seconds=finished - started, ttft_seconds=first - started)
    return {"raw_output": raw, "generations": 1, "input_tokens": len(prompt), "input_ids_sha256": token_hash,
            "generation_seconds": finished - started, "ttft_seconds": first - started, "static_cache": cache,
            **telemetry, **state}


def worker(directory, seal):
    from run_gb10_ats_probe import qwen_ats_probe
    from scripts.qwen_snapshot_verification import phase_resources
    from scripts.run_dq_cpu_worker import disable_process_thp

    scope = verify_scope(directory, seal, full=False)
    expected, plan = scope["expected"], scope["native_plan"]
    runtime = expected["independent_runtime"]
    require(sys.executable == runtime["python"] and all(version(name) == pin for name, pin in plan["versions"].items()),
            "Entorno del selector divergente")
    release = StageLease.for_host()
    approval = read(directory / "supervisor-approval.json")
    approval_sha = file_digest(native_bytes(approval))
    check_authorization(plan, approval, approval_sha, now=datetime.now(timezone.utc))
    operator = read(directory / "operator-approval.json")
    claim, armed = read(release.owner), read(directory / "dq56-control/armed")
    key = digest(expected)
    cgroup = host._cgroup(os.getpid())
    durable = read(release.root / f"{key}.execution.json")
    require(operator["scope_sha256"] == seal and operator["authorized_launches"] == 1
            and armed["operation_sha256"] == key == claim["operation_sha256"]
            and claim["authorization_sha256"] == approval_sha and claim["operation_id"] == expected["operation_id"]
            and durable == {"lease_id": claim["lease_id"], "execution_id": armed["invocation_id"], "cgroup_path": cgroup}
            and armed["pid"] == os.getpid() and armed["cgroup_path"] == cgroup
            and armed["invocation_id"] == os.environ.get("INVOCATION_ID")
            and (host.CGROUPS / cgroup.lstrip("/") / "memory.max").read_text().strip() == str(text_port.MEMORY_MAX)
            and not host.monitored_ollama(directory / "dq56-control/monitor.jsonl", key),
            "El worker carece de autorización, StageLease o identidad DQ56")
    verify_scope(directory, seal, full=True)
    disable_process_thp()
    worker_origins(runtime)
    output = directory / "execution"
    phases = output / "phases"
    phases.mkdir(parents=True, mode=0o700)
    sequence = 0

    def trace(phase, **detail):
        nonlocal sequence
        sequence += 1
        publish(phases / f"{sequence:02d}-{phase}.json", native_bytes({"phase": phase, "operation_sha256": key,
                "monotonic_ns": monotonic_ns(), "resources": phase_resources(), **detail}))

    proof = qwen_ats_probe(CHECKPOINT, trace, execute=lambda torch, model, tokenizer, mark:
                           generate(torch, model, tokenizer, mark, expected))
    proof["independent_runtime"] = worker_origins(runtime, required_packages=preparation.PACKAGES)
    validate_proof(expected, proof)
    proof["cuda_close"] = reset_own_cuda_context()
    raw = proof["raw_output"]
    result = {**{k: expected[k] for k in ("stage", "session_id", "model")},
              **{k: expected["input"][k] for k in ("description_sha256", "session_sha256", "transcript_sha256", "prompt_sha256")},
              "text": raw, "raw_output": raw, "text_sha256": text_digest(raw),
              "duration_ms": 1000 * proof["generation_seconds"]}
    publish(output / "result.json", native_bytes({"operation_sha256": key, "result": result}))
    publish(output / "worker-cuda.json", native_bytes({**proof, "operation_sha256": key, "identity": armed,
            "device": "cuda", "result_sha256": digest(result)}))
    raise SystemExit(await_cgroup_close(directory / "dq56-control", key, 0))


def authorized(directory, seal, approval_record):
    approval = read(approval_record)
    require(approval.get("scope_sha256") == seal and type(approval.get("authorized_launches")) is int
            and approval["authorized_launches"] == 1 and bool(approval.get("user_authorization_reference")),
            "El titular debe autorizar un lanzamiento sobre el SHA-256 exacto")
    scope = verify_scope(directory, seal, full=True)
    expected, plan = scope["expected"], scope["native_plan"]
    path = directory / "operator-approval.json"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(native_bytes(approval))
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(directory, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    authorization = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": digest(expected),
                     "plan_sha256": digest(plan), "approved": True, "mode": "real", "maximum_launches": 1,
                     "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()}
    publish(directory / "supervisor-approval.json", native_bytes(authorization))
    lease = StageLease.for_host()
    port = Port(directory, scope, seal, lease)
    supervisor = Supervisor(state=directory / "state", inbox=directory / "inbox", lease=lease, worker=port)
    terminal = supervisor.run(expected, plan, authorization=authorization, approved_sha256=file_digest(native_bytes(authorization)),
                              output=port.output)
    print(native_bytes(terminal).decode(), end="")


def evaluate(directory, seal, reference_path):
    from backend.atlas_api.dialogue_refinement_conditioned import admit_conditioned_extraction
    from research.dq_pilot_supervised_v1 import validate_terminal

    scope = verify_scope(directory, seal, full=True)
    expected = scope["expected"]
    key = digest(expected)
    terminal = read(directory / "inbox/terminals" / f"{expected['operation_id']}.json")
    validate_terminal(expected, terminal)
    release_path = StageLease.for_host().root / f"{key}.release.json"
    release = read(release_path)
    require(preparation.checksum(reference_path) == scope["independent_reference_sha256"]
            and terminal["status"] == "SUCCEEDED" and terminal["release"]["policy_compliant"]
            and release["cgroup_state"] == "removed" and release["terminal_sha256"] == digest(terminal)
            and release["postflight_sha256"] == terminal["evidence"]["postflight_sha256"],
            "Resultado sin referencia o liberación acreditadas")
    raw = terminal["result"]["raw_output"]
    inp = expected["input"]
    selected = preparation.validate_selection(raw, inp["native_schema"])
    source = case_source(read(Path(scope["case"]["path"])))
    admitted = admit_conditioned_extraction(source, expected["session_id"], answer=raw, selection_sha256=inp["selection_sha256"])
    common = admitted["audit"]["qwen"]["validation"] if admitted["audit"] else None
    agrees = selected == read(reference_path)["choices"]
    report = {"scope_sha256": seal, "terminal_sha256": digest(terminal), "release": preparation.binding(release_path),
              "reference_agreement": agrees, "coverage": admitted["coverage"], "common_validation": common,
              "admission_status": admitted["status"], "qualified": agrees and admitted["coverage_accredited"],
              "osm_executed": False, "published_osm_decisions": 0}
    publish(directory / "qualification.json", native_bytes(report))
    print(native_bytes(report).decode(), end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify", "run-authorized", "worker", "evaluate", "reconcile"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--case", type=Path)
    parser.add_argument("--consent", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--approval-record", type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    require(directory.is_relative_to(preparation.BASE) and directory.name.startswith("f53-selector-qualification-"),
            "Se necesita un expediente nuevo del selector bajo el área de desarrollo")
    if args.action == "prepare":
        require(not directory.exists() and all((args.case, args.consent, args.reference)), "Falta expediente positivo nuevo")
        return materialize(args.case, args.consent, args.reference, directory)
    require(bool(args.sha256), "Falta SHA-256 del alcance ejecutable")
    if args.action == "run-authorized":
        require(args.approval_record is not None, "Falta autorización singular")
        return authorized(directory, args.sha256, args.approval_record)
    if args.action == "worker":
        return worker(directory, args.sha256)
    if args.action == "evaluate":
        require(args.reference is not None, "Falta referencia independiente")
        return evaluate(directory, args.sha256, args.reference)
    scope = verify_scope(directory, args.sha256, full=True)
    if args.action == "reconcile":
        lease = StageLease.for_host()
        port = Port(directory, scope, args.sha256, lease)
        supervisor = Supervisor(state=directory / "state", inbox=directory / "inbox", lease=lease, worker=port)
        print(native_bytes(supervisor.reconcile(scope["expected"], output=port.output)).decode(), end="")
        return
    print(args.sha256)


if __name__ == "__main__":
    main()
