#!/usr/bin/env python3
"""Ejecuta una extracción F5.3 en un expediente E0 independiente y supervisado."""
import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import sys
from time import monotonic
from uuid import UUID, uuid4

F53_TIMEOUTS = (360, 480)
PROGRESS_INTERVAL_TOKENS = 32
CONSTRAINED_DECODING = "f53-compact-json-schema-lmfe-0.11.3"
DECODER_ASSETS_SHA256 = "b64dce5c142677224e9a3c55972d5a5bb7cddcc7e0a86f98ff5ead9dc6cebe95"
DECODER_MOUNT = Path("/f53-decoder")
DECODER_PACKAGES = ("lmformatenforcer", "interegular")
DECODER_METADATA = ("lm_format_enforcer-0.11.3.dist-info", "interegular-0.3.3.dist-info")


def decoder_assets(root):
    """Sella los módulos locales de Python usados por el worker sin instalar paquetes."""
    if any(char in str(root) for char in ":,\n"):
        raise ValueError("Ruta de montaje del decodificador no válida")
    files = []
    for name in DECODER_PACKAGES:
        package = root / name
        if not (package / "__init__.py").is_file():
            raise ValueError(f"Falta el paquete local {name}")
    for name in (*DECODER_PACKAGES, *DECODER_METADATA):
        files.extend(path for path in (root / name).rglob("*") if path.is_file() or path.is_symlink())
    if any(not (root / folder / "METADATA").is_file() for folder in DECODER_METADATA):
        raise ValueError("Faltan las versiones fijadas del decodificador")
    if any(path.is_symlink() or path != path.resolve() for path in files):
        raise ValueError("Activos del decodificador fuera de las rutas selladas")
    return {str(path.relative_to(root)): sha256(path.read_bytes()).hexdigest() for path in sorted(files)}


def decoder_mounts(root):
    return [argument for name in (*DECODER_PACKAGES, *DECODER_METADATA)
            for argument in ("-v", f"{root / name}:{DECODER_MOUNT / name}:ro")]


def compact_prefix(tokenizer, schema):
    from lmformatenforcer import CharacterLevelParserConfig, JsonSchemaParser
    from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn

    return build_transformers_prefix_allowed_tokens_fn(
        tokenizer, JsonSchemaParser(schema, CharacterLevelParserConfig(max_consecutive_whitespaces=2)),
    )


def worker(runtime, operation_sha):
    sys.path.insert(0, str(runtime))
    from research.dq_pilot_supervised_v1 import digest, digest_text
    from scripts.dq_pilot32_e0_contract import GEN, read, require, write
    from scripts.run_dq_cpu_worker import disable_process_thp
    from scripts.run_dq_qwen_cpu_worker import GENERATION_KEYS, guard_cpu, phase_recorder, tokenize
    from scripts.qwen_cpu_parallelism import PARALLELISM, apply_parallelism

    guard_cpu()
    output, model_path = Path("/run-output"), Path("/model")
    expected = read(output / "expected.json")
    require(digest(expected) == operation_sha == read(output / "armed")["operation_sha256"],
            "La operación F5.3 no está armada")
    require(expected["input"]["worker_memory"] == {"transparent_hugepages": "disabled"},
            "Configuración de memoria F5.3 divergente")
    disable_process_thp()
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

    inp = expected["input"]
    config = {**GEN, "max_new_tokens": inp["generation"]["max_new_tokens"]}
    apply_parallelism(torch, PARALLELISM)
    torch.random.default_generator.manual_seed(config["seed"])
    mark = phase_recorder(output, operation_sha, model_path)
    local = {"local_files_only": True, "trust_remote_code": False}
    mark("input_preparation_started", transparent_hugepages="disabled")
    tokenizer = AutoTokenizer.from_pretrained(model_path, **local)
    inputs, size = tokenize(tokenizer, {"prompt": inp["prompt"], "generation": config})
    guidance = {}
    if inp.get("constrained_decoding") == CONSTRAINED_DECODING:
        require(inp["native_format"] == "f53-compact-literal-v1", "Esquema compacto requerido")
        sys.path.insert(0, str(DECODER_MOUNT))
        mark("decoder_preparation_started")
        guidance["prefix_allowed_tokens_fn"] = compact_prefix(tokenizer, inp["native_schema"])
        mark("decoder_preparation_finished")
    else:
        require("constrained_decoding" not in inp, "Decodificador F5.3 desconocido")
    require(all(tensor.device.type == "cpu" for tensor in inputs.values()), "Entrada fuera de CPU")
    mark("inputs_prepared", input_tokens=size)
    mark("from_pretrained_started")
    started = monotonic()
    model = AutoModelForCausalLM.from_pretrained(model_path, dtype=torch.bfloat16, device_map="cpu", **local)
    load_ms = (monotonic() - started) * 1000
    mark("from_pretrained_finished", load_ms=load_ms, torch_threads=torch.get_num_threads(),
         torch_interop_threads=torch.get_num_interop_threads())
    require(model.device.type == "cpu" and all(
        parameter.device.type == "cpu" and (not parameter.is_floating_point() or parameter.dtype == torch.bfloat16)
        for parameter in model.parameters()
    ), "Modelo fuera del perfil CPU BF16")
    model.eval()
    started = monotonic()
    first_token = None
    forward_calls = 0

    def mark_forward(_module, _args):
        nonlocal forward_calls
        forward_calls += 1
        if forward_calls == 1:
            mark("prefill_started")
        elif forward_calls == 2:
            mark("decode_started")

    class GenerationProgress(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            nonlocal first_token
            generated = input_ids.shape[1] - size
            if first_token is None:
                first_token = monotonic()
                mark("first_token_generated", output_tokens=generated, ttft_ms=(first_token - started) * 1000)
            elif generated % PROGRESS_INTERVAL_TOKENS == 0:
                decode_seconds = monotonic() - first_token
                mark("decode_progress", output_tokens=generated, decode_seconds=decode_seconds,
                     tokens_per_second=(generated - 1) / decode_seconds)
            return False

    handle = model.register_forward_pre_hook(mark_forward)
    mark("generate_called")
    try:
        with torch.inference_mode():
            tokens = model.generate(**inputs, stopping_criteria=StoppingCriteriaList([GenerationProgress()]),
                                    **guidance, **{key: config[key] for key in GENERATION_KEYS})
    finally:
        handle.remove()
    finished = monotonic()
    duration_ms = (finished - started) * 1000
    require(tokens.device.type == "cpu", "Salida fuera de CPU")
    completion = tokens[0, size:].tolist()
    eos_ids = config["eos_token_id"]
    stop_reason = ("eos" if completion and completion[-1] in eos_ids else
                   "token_limit" if len(completion) == config["max_new_tokens"] else "other")
    decode_seconds = finished - first_token if first_token is not None else None
    rate = (len(completion) - 1) / decode_seconds if decode_seconds else None
    mark("generate_returned", output_tokens=len(completion), stop_reason=stop_reason,
         decode_seconds=decode_seconds, tokens_per_second=rate)
    require(not {tokenizer.convert_tokens_to_ids(tag) for tag in ("<think>", "</think>")}.intersection(completion),
            "Tokens de razonamiento en la extracción")
    raw = tokenizer.decode(completion, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    result = dict(stage=expected["stage"], session_id=expected["session_id"], model=expected["model"],
                  text=raw, raw_output=raw, text_sha256=digest_text(raw), duration_ms=duration_ms,
                  **{key: inp[key] for key in
                     ("description_sha256", "session_sha256", "transcript_sha256", "prompt_sha256")})
    del model, inputs, tokens
    mark("worker_references_dropped")
    write(output / "result.json", {"operation_sha256": operation_sha, "result": result})
    write(output / "worker-cpu.json", dict(operation_sha256=operation_sha, device="cpu", dtype="bfloat16",
          model_loads=1, inferences=1, load_ms=load_ms, inference_ms=duration_ms, input_tokens=size,
          output_tokens=len(completion), result_sha256=digest(result), transparent_hugepages="disabled",
          stop_reason=stop_reason, decode_seconds=decode_seconds, tokens_per_second=rate,
          **({"constrained_decoding": inp["constrained_decoding"]} if guidance else {}),
          reasoning_tokens=0,
          ttft_ms=(first_token - started) * 1000 if first_token is not None else None))


def supervise(args):
    runtime = args.runtime.resolve()
    sys.path.insert(0, str(runtime))
    from research import dq_supervised_qwen_cpu as qwen
    from research.dq_pilot53_supervisor import _snapshot_ok
    from research.dq_pilot_stage_lease_v1 import StageLease
    from research.dq_pilot_supervised_v1 import OPERATION, digest, digest_text
    from scripts.dq_pilot32_e0_contract import read, require, write
    from scripts.qwen_cpu_parallelism import PARALLELISM

    # Las funciones F5.3 pertenecen al árbol del verificador, no al runtime vivo.
    import src.tfg_phase0 as phase0
    phase0.__path__.insert(0, str(Path(__file__).resolve().parents[1] / "src/tfg_phase0"))
    from src.tfg_phase0 import compact_osm_extraction, dialogue_osm_extraction
    from src.tfg_phase0.osm_geometry_verifier import RefinementResult

    packet = args.packet.resolve()
    target = {"model": str(args.model.resolve()), "output": str(packet / "execution")}
    seed_path = packet / "handoff.json"
    handoff = read(seed_path)
    provenance = handoff["provenance"]
    validation_id = str(UUID(provenance["session_id"]))
    require(provenance["dialogue_enabled"] is False and provenance["ground_truth_used"] is False
            and validation_id != provenance["source_session_id"], "Expediente independiente requerido")
    doc = dict(handoff["refinement_result"])
    require(doc.pop("contract_version") == "refinement_result/v1" and doc["final_stage"] == "E0"
            and not doc["human_answers"] and not doc["human_questions"], "Se requiere E0 sin diálogo")
    pending_path = packet / "pending.json"
    expected_format = (args.compact if args.action == "prepare" else
                       read(pending_path)["expected"]["input"].get("native_format") == compact_osm_extraction.COMPACT_FORMAT)
    decoder_root = args.decoder_site_packages.resolve(strict=True) if args.decoder_site_packages else None
    constrained = (decoder_root is not None if args.action == "prepare" else
                   read(pending_path)["expected"]["input"].get("constrained_decoding") == CONSTRAINED_DECODING)
    require(constrained == (decoder_root is not None) and (not constrained or expected_format),
            "El decodificador requiere un esquema compacto y los paquetes locales fijados")
    prompt_version = (args.compact_prompt_version if args.action == "prepare" else
                      read(pending_path)["expected"]["input"]["prompt_version"])
    extraction = dialogue_osm_extraction.prepare_extraction(
        RefinementResult(**doc), validation_id, compact=expected_format,
        compact_version=prompt_version or compact_osm_extraction.COMPACT_FORMAT,
    )
    require(extraction["model_id"] == qwen.QWEN_IDENTITY["model_id"]
            and extraction["model_revision"] == qwen.QWEN_IDENTITY["revision"], "Modelo F5.3 divergente")

    def files():
        assets = qwen.asset_hashes(target)
        assets["extraction_worker"] = sha256(Path(__file__).read_bytes()).hexdigest()
        assets["handoff"] = sha256(seed_path.read_bytes()).hexdigest()
        if expected_format:
            for module in (dialogue_osm_extraction, compact_osm_extraction):
                source = Path(module.__file__)
                assets[source.stem] = sha256(source.read_bytes()).hexdigest()
        if constrained:
            assets["constrained_decoder"] = digest(decoder_assets(decoder_root))
        return assets

    def build_plan(expected, *, files, image_id):
        inp = expected["input"]
        require(image_id == qwen.IMAGE and expected["input_sha256"] == digest(inp)
                and all(inp[key] == value for key, value in extraction.items())
                and expected["session_id"] == f"dq-iterative-{validation_id}"
                and expected["component"] == "qwen" and expected["stage"] == "E0"
                and expected["mode"] == "real" and expected["contract_version"] == OPERATION
                and expected["model"] == qwen.QWEN_IDENTITY
                and expected["model_revision"] == qwen.QWEN_IDENTITY["revision"]
                and expected["configuration_sha256"] == qwen.QWEN_CPU_CONFIG_SHA256
                and expected["policy_sha256"] == qwen.POLICY_B_SHA256
                and expected["ground_truth_used"] is False
                and inp["worker_memory"] == {"transparent_hugepages": "disabled"}
                and inp.get("constrained_decoding") == (CONSTRAINED_DECODING if constrained else None)
                and type(inp["execution_timeout_seconds"]) is int
                and inp["execution_timeout_seconds"] in F53_TIMEOUTS, "Operación F5.3 divergente")
        op = str(UUID(expected["operation_id"]))
        return dict(contract_version="atlas-f53-cpu-one-shot-plan-v1", profile=qwen.QWEN_CPU_PROFILE,
                    **{key: expected[key] for key in ("session_id", "stage", "operation_id", "mode", "policy_sha256")},
                    operation_sha256=digest(expected), files=files, image_id=image_id,
                    container_name=f"atlas-f53-cpu-{op}", timeout_seconds=inp["execution_timeout_seconds"],
                    maximum_launches=1, retries=0, cpu_parallelism=PARALLELISM)

    if args.action == "prepare":
        inp = {**extraction, "description_sha256": digest_text(doc["original_description"]),
               "session_sha256": provenance["source_session_sha256"],
               "transcript_sha256": extraction["text_sha256"],
               "worker_memory": {"transparent_hugepages": "disabled"},
               "execution_timeout_seconds": args.timeout_seconds}
        if constrained:
            inp["constrained_decoding"] = CONSTRAINED_DECODING
        expected = dict(contract_version=OPERATION, session_id=f"dq-iterative-{validation_id}",
                        operation_id=str(uuid4()), stage="E0", component="qwen", mode="real",
                        model=qwen.QWEN_IDENTITY, model_revision=extraction["model_revision"],
                        configuration_sha256=qwen.QWEN_CPU_CONFIG_SHA256, policy_sha256=qwen.POLICY_B_SHA256,
                        input=inp, input_sha256=digest(inp), ground_truth_used=False)
        plan = build_plan(expected, files=files(), image_id=qwen.IMAGE)
        write(pending_path, {"expected": expected, "plan": plan})
    else:
        pending = read(pending_path)
        expected, plan = pending["expected"], pending["plan"]
        require(plan == build_plan(expected, files=files(), image_id=qwen.IMAGE), "Activos F5.3 divergentes")

    class Port(qwen.QwenCPUPort):
        def preflight(self, plan):
            require(files() == plan["files"], "Activos F5.3 divergentes en preflight")
            # Mantiene las verificaciones del puerto base. Los activos adicionales ya se comprobaron arriba.
            base_files = {key: plan["files"][key] for key in ("code", "target", "snapshot")}
            command = self._create_command()
            watchdog = command[command.index("--kill-after=2s") + 1]
            require(watchdog == str(plan["timeout_seconds"]), "Watchdog F5.3 divergente del plazo sellado")
            result = super().preflight({**plan, "files": base_files})
            return {**result, "verified_plan_sha256": digest(plan),
                    "docker_watchdog_seconds": int(watchdog), "supervisor_timeout_seconds": plan["timeout_seconds"]}

        def _create_command(self):
            command = super()._create_command()
            mounts = ["-v", f"{Path(__file__).resolve()}:/osm-worker.py:ro"]
            if constrained:
                mounts.extend(decoder_mounts(decoder_root))
            index = command.index("--entrypoint")
            command[index:index] = mounts
            return command[:-2] + ["/osm-worker.py", "worker", "/workspace/project", plan["operation_sha256"]]

    lease = StageLease.for_host()
    port = Port(expected, plan, target, lease=lease, fetch_expected=lambda: read(pending_path)["expected"])
    if args.action == "prepare":
        with lease._guard(reject_busy=True):
            require(not lease.owner.exists() and not port.output.exists(), "StageLease ocupado")
            preflight = port.preflight(plan)
            require(_snapshot_ok(preflight) and preflight["exclusive_pipeline_checked"], "Preflight F5.3 no superado")
            write(packet / "preflight.json", preflight)
        print(expected["operation_id"], digest(expected), digest(plan), flush=True)
        return

    class Supervisor(qwen.QwenCPUSupervisor):
        @staticmethod
        def _terminal(expected, verdict, observed, output):
            if verdict["status"] == "SUCCEEDED" and observed["policy_compliant"]:
                try:
                    proof = read(output / "worker-cpu.json")
                    complete = (proof["stop_reason"] == "eos"
                                and 0 < proof["output_tokens"] <= expected["input"]["generation"]["max_new_tokens"]
                                and proof.get("constrained_decoding") == expected["input"].get("constrained_decoding"))
                except (OSError, ValueError, KeyError, TypeError):
                    complete = False
                if not complete:
                    verdict = {**verdict, "status": "FAILED"}
            return qwen.QwenCPUSupervisor._terminal(expected, verdict, observed, output)

    supervisor = Supervisor(state=packet / "state", inbox=packet / "inbox", lease=lease, worker=port)
    supervisor.build_plan = build_plan
    if args.action == "reconcile":
        terminal = supervisor.reconcile(expected, output=port.output)
    else:
        approval_path = packet / "authorization.operator.json"
        if args.action == "authorize-delegated":
            require((packet / "preflight.json").is_file(), "Falta el preflight sellado")
            approval = dict(contract_version="atlas-dq53-operator-approval-v1", operation_sha256=digest(expected),
                            plan_sha256=digest(plan), expires_at=(datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(),
                            mode="real", maximum_launches=1, approved=True)
            write(approval_path, approval)
            write(packet / "authorization.delegation.json", {
                "authority": args.authority, "scope": "Qwen F5.3 con DialogueVPR desactivado en PGX compartida",
                "operation_id": expected["operation_id"], "approval_sha256": sha256(approval_path.read_bytes()).hexdigest(),
                "preflight_sha256": sha256((packet / "preflight.json").read_bytes()).hexdigest(),
                "maximum_launches": 1, "retries": 0,
            })
            return
        delegation = read(packet / "authorization.delegation.json")
        require(delegation["operation_id"] == expected["operation_id"]
                and delegation["preflight_sha256"] == sha256((packet / "preflight.json").read_bytes()).hexdigest(),
                "Preflight de la autorización delegada divergente")
        terminal = supervisor.run(expected, plan, authorization=read(approval_path),
                                  approved_sha256=delegation["approval_sha256"], output=port.output)
    print(terminal["status"], flush=True)


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "worker":
        worker(Path(sys.argv[2]), sys.argv[3])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "authorize-delegated", "run-authorized", "reconcile"))
    for option in ("runtime", "packet", "model"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    parser.add_argument("--authority")
    parser.add_argument("--compact", action="store_true", help="Preparar el formato nativo compacto F5.3")
    parser.add_argument("--compact-prompt-version", help="Versión explícita del prompt compacto de desarrollo")
    parser.add_argument("--decoder-site-packages", type=Path, help="Paquetes locales fijados para restringir el JSON compacto")
    parser.add_argument("--timeout-seconds", type=int, choices=F53_TIMEOUTS, default=360)
    args = parser.parse_args()
    if args.action == "authorize-delegated" and not args.authority:
        parser.error("La autorización delegada requiere una referencia al permiso del usuario")
    if args.compact_prompt_version and (args.action != "prepare" or not args.compact):
        parser.error("--compact-prompt-version solo aplica a la preparación en formato compacto")
    supervise(args)


if __name__ == "__main__":
    main()
