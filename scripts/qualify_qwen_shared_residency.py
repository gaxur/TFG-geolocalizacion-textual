#!/usr/bin/env python3
"""Contrasta dos tareas Qwen3 en una sola instancia y una custodia DQ56."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from threading import Event
from time import monotonic, monotonic_ns, sleep
from uuid import uuid4


SOURCE = Path(__file__).resolve()
ROOT = SOURCE.parents[1]
NEXT_PEAK_RESERVE = 3 * 2**30
IDLE_SECONDS = 2


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def plan_assets(original, expected):
    additions = expected["residency"]["assets"]
    original.require(all(sha(Path(path)) == checksum for path, checksum in additions.items()),
                     "Dependencias de residencia divergentes")
    return {**original.text_assets(expected), **additions}


def select(torch, model, tokenizer, expected, trace, decoder_path):
    from transformers import StaticCache, StoppingCriteria, StoppingCriteriaList
    from scripts import prepare_f53_selector_qualification as prep
    from scripts.qwen_gb10_ats_text import decoder_module, f53_parser_state
    from scripts.run_dq_qwen_cpu_worker import GENERATION_KEYS
    from src.tfg_phase0.qwen_cartographic_blocks import completion_telemetry

    inp = expected["input"]
    config, tokens, cache_spec, ids_sha = prep.token_inputs(tokenizer, inp)
    prep.require(cache_spec == expected["f53_static_cache"] and ids_sha == expected["f53_input_ids_sha256"],
                 "Entrada o capacidad KV de F5.3 divergente")
    from transformers import PreTrainedTokenizerBase, tokenization_utils

    if not hasattr(tokenization_utils, "PreTrainedTokenizerBase"):
        tokenization_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
    decoder = decoder_module(decoder_path).compact_prefix(tokenizer, inp["native_schema"])
    cache = StaticCache(config=model.config, max_cache_len=cache_spec["max_cache_len"])
    prep.require(cache.get_seq_length() == 0, "F5.3 hereda una caché no vacía")
    prompt = tokens["input_ids"][0].tolist()
    first = None

    class First(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            nonlocal first
            if first is None:
                torch.cuda.synchronize()
                first = monotonic()
                trace("selector_first_token")
            return False

    tokens = tokens.to("cuda:0")
    trace("selector_prefill_start", **cache_spec)
    start = monotonic()
    with torch.inference_mode():
        output = model.generate(**tokens, **{key: config[key] for key in GENERATION_KEYS}, use_cache=True,
                                disable_compile=True, past_key_values=cache, prefix_allowed_tokens_fn=decoder,
                                stopping_criteria=StoppingCriteriaList([First()]))
        torch.cuda.synchronize()
    end = monotonic()
    ids = output[0, len(prompt):].tolist()
    text = tokenizer.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    completion = completion_telemetry(ids, eos_ids=config["eos_token_id"], limit=config["max_new_tokens"])
    end_state = f53_parser_state(decoder.token_enforcer, prompt, ids, completion["eos_token_id"], config["eos_token_id"])
    forbidden = {tokenizer.convert_tokens_to_ids(token) for token in ("<think>", "</think>")}
    prep.require(first is not None and completion["stop_reason"] == "eos" and not forbidden.intersection(ids)
                 and end_state["parser_can_end"] and end_state["observed_eos_allowed"], "Terminación F5.3 divergente")
    prep.validate_selection(text, inp["native_schema"])
    trace("selector_generation_finished", tokens=len(ids))
    return {"raw_sha256": sha256(text.encode()).hexdigest(), "generation_seconds": end - start,
            "ttft_seconds": first - start, "tokens": len(ids), "static_cache": cache_spec}


def check_next_model(qwen, folder, expected, reserve):
    group = qwen.host.CGROUPS / qwen.host._cgroup(os.getpid()).lstrip("/")
    limit = int((group / "memory.max").read_text())
    current = int((group / "memory.current").read_text())
    available = next(int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                     if line.startswith("MemAvailable:"))
    with (folder / "dq56-control/monitor.jsonl").open("rb") as stream:
        rows = stream.readlines()
    row = json.loads(rows[-1])
    minimum = qwen.host.POLICY.minimum_host_available_bytes
    qwen.require(row["operation_sha256"] == qwen.digest(expected) and row["memory_guard"] == "OK"
                 and not row["cuda"] and not row["ollama"] and row["cgroup_memory_current"] is not None
                 and 0 <= monotonic_ns() - row["monotonic_ns"] <= 3_000_000_000
                 and limit - max(current, row["cgroup_memory_current"]) >= reserve
                 and min(available, row["host_available_bytes"]) - minimum >= reserve,
                 "MemoryGuard o margen insuficiente para el siguiente tramo residente")
    return {"cgroup_current_bytes": current, "cgroup_limit_bytes": limit, "host_available_bytes": available,
            "host_minimum_bytes": minimum, "reserved_next_peak_bytes": reserve,
            "monitor_sample_monotonic_ns": row["monotonic_ns"]}


def checkpoint_rss(*roots):
    totals = dict.fromkeys(map(str, roots), 0)
    target = None
    for row in Path("/proc/self/smaps").read_text().splitlines():
        columns = row.split(maxsplit=5)
        if len(columns) >= 5 and "-" in columns[0] and ":" in columns[3]:
            target = next((root for root in totals if len(columns) == 6 and columns[5].startswith(root + "/")
                           and columns[5].endswith(".safetensors")), None)
        elif target and row.startswith("Rss:"):
            totals[target] += int(columns[1]) * 1024
    return list(totals.values())


def run_dq_resident(qwen, torch, model, mark, folder, expected, spec):
    from research.dq_pilot_gb10_runtime_v1 import (
        load_and_validate_request, project_flexible_round, uses_question_stop,
    )
    from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
    from types import ModuleType

    packet = Path(spec["packet"])
    request, fingerprint = load_and_validate_request(packet / "request.json")
    manifest = load_runtime_manifest(packet / "runtime.json")
    checkpoint = Path(manifest.checkpoint_root)
    qwen.require(fingerprint == spec["request_sha256"] and str(checkpoint) == spec["checkpoint"]
                 and len(request["images"]) == 10, "Petición residente DQ-Pilot divergente")
    backend_path = Path(spec["backend"])
    source = backend_path.read_text()
    previous = "        torch.set_num_interop_threads(1)"
    checked = '        require(torch.get_num_interop_threads() == 1, "Hilos interop DQ-Pilot divergentes")'
    qwen.require(source.count(previous) == 1, "Inicialización DQ-Pilot divergente")
    resident_backend = ModuleType("atlas_resident_dq_backend")
    exec(compile(source.replace(previous, checked, 1), str(backend_path), "exec"), vars(resident_backend))
    backend = resident_backend.SequentialATSBackend(model_root=checkpoint, runtime_manifest=manifest,
        trace_path=folder / "execution/dq-phases.jsonl", operation_sha256=qwen.digest(expected))
    weights = tuple(param.data_ptr() for param in model.parameters())
    capacity = check_next_model(qwen, folder, expected, spec["peak_reserve_bytes"])
    mark("dq_admitted_with_qwen_resident", **capacity)
    try:
        loaded = backend.load()
        qwen.require(tuple(param.data_ptr() for param in model.parameters()) == weights and backend.model is not None
                     and all(param.is_cuda for param in backend.model.parameters()), "Pesos residentes divergentes")
        mark("two_models_mapped", qwen_parameters=len(weights), dq_parameters=len(backend.owners),
             qwen_checkpoint_rss_bytes=checkpoint_rss(expected["checkpoint"])[0], **loaded)
        sleep(IDLE_SECONDS)
        check_next_model(qwen, folder, expected, spec["peak_reserve_bytes"])
        started = monotonic()
        result = backend.generate(request=request, request_root=packet)
        torch.cuda.synchronize()
        qwen.require(tuple(param.data_ptr() for param in model.parameters()) == weights,
                     "Cambió Qwen durante la generación DQ-Pilot")
        reason = result["termination_reason"]
        qwen.require(reason == "eos_or_stop_token" or (uses_question_stop(request) and reason == "question_block_closed"),
                     "Terminación incompleta de DQ-Pilot residente")
        project_flexible_round(result["raw_output"], request=request, request_sha256=fingerprint)
        qwen_rss, dq_rss = checkpoint_rss(expected["checkpoint"], checkpoint)
        mark("two_models_after_dq_generation", qwen_checkpoint_rss_bytes=qwen_rss, dq_checkpoint_rss_bytes=dq_rss)
        return {"models": 2, "qwen_checkpoint_rss_bytes": qwen_rss, "dq_checkpoint_rss_bytes": dq_rss,
                "qwen_parameter_tensors": len(weights), "dq_parameter_tensors": len(backend.owners),
                "dq_load_ms": loaded["load_ms"], "dq_wall_seconds": monotonic() - started,
                "dq_output_sha256": sha256(result["raw_output"].encode()).hexdigest(), **{
                    key: result[key] for key in ("generated_tokens", "generation_ms", "time_to_first_token_ms",
                                                "termination_reason", "cuda_peak_allocated_bytes")}}
    finally:
        backend.release(reason="resident_experiment_finished")


def dq_reference(source, workspace, lease):
    from scripts import resume_ordinary_after_ct2l_memory as resume
    from scripts.pgx_materialize_operation_mount import question_inputs
    from src.tfg_phase0.dq56_ordinary_gate import require
    from src.tfg_phase0.dialogue_text_blocks import digest

    folder, = (workspace / "packets").iterdir()
    packet = folder / "packet"
    plan_doc = resume.read(folder / "pending.json")
    expected, plan = plan_doc["expected"], plan_doc["plan"]
    decision = resume.read(workspace / "native-state" / folder.name / "decision.json")
    release = resume.read(lease.root / (folder.name + ".release.json"))
    recovered = resume.read(workspace / "controller-release-reconciliation.json")
    require(plan["operation_sha256"] == digest(expected) == folder.name
            and decision["terminal"]["status"] == recovered["status"] == "STOPPED_MEMORY"
            and release["terminal_sha256"] == recovered["terminal_sha256"] == digest(decision["terminal"])
            and release["cgroup_state"] == "removed", "Referencia DQ-Pilot sin custodia acreditada")
    settings = resume.recovered.read(source["mount_configuration"])
    profiles = settings["profiles"]
    qwen, dq = profiles["qwen-text"], profiles["dq-question"]
    require(qwen["python"] == dq["python"] and qwen["native_runtime"] == dq["native_runtime"],
            "Qwen y DQ-Pilot requieren intérpretes distintos")
    targets = {Path(row["target"]) for row in dq["bindings"] if row["type"] == "file"}
    _, packet_bindings = question_inputs(folder, expected, plan, profile=dq, uid=os.geteuid(), targets=targets)
    checkpoint = Path(resume.read(packet / "host-target.json")["checkpoint"])
    require(Path(source["native_root"]) == Path(dq["native_runtime"]), "Entorno DQ-Pilot divergente")
    backend = Path(dq["native_runtime"]) / "scripts/dq_gb10_sequential_backend.py"
    require(sha(backend) == plan["files"]["sequential_backend"], "Código DQ-Pilot divergente")
    files = [Path(row["source"]) for row in packet_bindings] + [backend]
    checkpoint_manifest = checkpoint / "atlas-checkpoint-manifest.json"
    weights = sum(row["size_bytes"] for row in resume.read(checkpoint_manifest)["shards"])
    # Reserve the entire next checkpoint plus auxiliary memory above the observed Q1 cgroup peak.
    auxiliary = 4 * 2**30
    return {"packet": str(packet), "request_sha256": expected["input"]["request_sha256"],
            "checkpoint": str(checkpoint), "backend": str(backend), "weights_bytes": weights,
            "auxiliary_bytes": auxiliary, "peak_reserve_bytes": weights + auxiliary}, files


def worker(folder, native):
    sys.path[:0] = [str(native), str(ROOT), str(SOURCE.parent)]
    from src import tfg_phase0

    tfg_phase0.__path__.insert(0, str(ROOT / "src/tfg_phase0"))
    from scripts import pgx_native_qwen as qwen
    import run_gb10_ats_probe as ats

    package = qwen.read(folder / "pending.json")
    expected = package["expected"]
    share = expected["residency"]
    selector = qwen.read(Path(share["selector"]))
    qwen.require(qwen.digest(selector) == share["selector_sha256"]
                 and share["generations"] == (3 if "dq" in share else 2),
                 "Entrada F5.3 ajena a la residencia autorizada")
    base_assets = qwen.original.text_assets
    def assets(document):
        extra = document["residency"]["assets"]
        qwen.require(all(sha(Path(path)) == value for path, value in extra.items()), "Activos de residencia divergentes")
        return {**base_assets(document), **extra}

    qwen.original.text_assets = assets
    base_probe = ats.qwen_ats_probe

    def paired(checkpoint, trace, *, execute):
        def both(torch, model, tokenizer, mark):
            weights = tuple(param.data_ptr() for param in model.parameters())
            runtime = execute(torch, model, tokenizer, mark)
            torch.cuda.synchronize()
            torch.cuda.empty_cache()
            allocated = torch.cuda.memory_allocated()
            mark("shared_idle_enter", cuda_allocated=allocated, cuda_reserved=torch.cuda.memory_reserved())
            sleep(IDLE_SECONDS)
            group = qwen.host.CGROUPS / qwen.host._cgroup(os.getpid()).lstrip("/")
            peak = int((group / "memory.max").read_text())
            current = int((group / "memory.current").read_text())
            available = next(int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                             if line.startswith("MemAvailable:"))
            qwen.require(peak - current >= NEXT_PEAK_RESERVE
                         and available >= qwen.host.POLICY.minimum_host_available_bytes + NEXT_PEAK_RESERVE,
                         "Margen insuficiente para iniciar el selector sobre Qwen residente")
            mark("shared_idle_exit", cuda_allocated=allocated, cuda_reserved=torch.cuda.memory_reserved(),
                 cgroup_memory_current=current, host_available_bytes=available)
            selector_result = select(torch, model, tokenizer, selector, mark, Path(share["decoder"]))
            qwen.require(tuple(param.data_ptr() for param in model.parameters()) == weights,
                         "Cambió el almacenamiento de los pesos durante F5.3")
            if "dq" in share:
                torch.cuda.empty_cache()
                selector_result["dq"] = run_dq_resident(qwen, torch, model, mark, folder, expected, share["dq"])
            qwen.publish(folder / "execution/shared-selector.json", qwen.native_bytes({**selector_result,
                "operation_sha256": qwen.digest(expected), "one_model_instance": True,
                "idle_seconds": IDLE_SECONDS, "interstage_allocated_bytes": allocated,
                "selector_input_sha256": share["selector_sha256"]}))
            return runtime

        return base_probe(checkpoint, trace, execute=both)

    ats.qwen_ats_probe = paired
    qwen.worker(folder, native)


def launch(args):
    from scripts import resume_ordinary_after_ct2l_memory as resume
    from scripts.dq56_ordinary_driver_probe import write_once
    from scripts.prepare_ordinary_dq56_candidates import binding
    from src.tfg_phase0 import dialogue_fidelity_equivalence as fidelity

    def bind(path):
        return binding(path.resolve(strict=True))

    recovered = resume.recovered
    source = recovered.verify(args.ordinary, bind(args.ordinary)["sha256"])
    original_observer = fidelity.observer
    resume.configure(source)
    fidelity.observer = original_observer
    from scripts import pgx_native_qwen as qwen
    from scripts.pgx_materialize_operation_mount import OperationMounts
    from scripts.qwen_gb10_ats_text import DECODER_CODE

    original = qwen.original
    lease = original.StageLease.for_host()
    path = args.workspace
    previous = Path(source["workspace"])
    f53_scope = resume.read(args.f53 / "scope.json")
    check = resume.read(args.f53 / "functional-outcome.json")
    selector = f53_scope["expected"]
    selector_worker = resume.read(args.f53 / "execution/worker-cuda.json")
    ordinary = recovered.read(source["e0_packet"])
    qwen_key = ordinary["plan"]["operation_sha256"]
    ordinary_decision = resume.read(previous / "native-state" / qwen_key / "decision.json")
    ordinary_worker = resume.read(previous / "packets" / qwen_key / "execution/worker-cuda.json")
    admitted = resume.read(previous / "qwen-e0.terminal.json")["terminal"]
    qwen.require(path.parent == previous.parent and not path.exists()
                 and admitted["status"] == "ADMITTED_AND_RELEASED" and ordinary_decision["terminal"]["status"] == "SUCCEEDED"
                 and ordinary_decision["postflight"]["resource_release_verified"]
                 and check["qualified"] is True and check["scope_sha256"] == sha(args.f53 / "scope.json")
                 and selector["ground_truth_used"] is ordinary["expected"]["ground_truth_used"] is False
                 and selector["checkpoint"] == ordinary["expected"]["checkpoint"]
                 and selector_worker["checkpoint_sha256"] == ordinary_worker["checkpoint_sha256"]
                 and selector["independent_runtime"]["python"] == ordinary["plan"]["independent_runtime"]["python"],
                 "Referencias sueltas o incompatibles para residencia")
    recovery = None
    if args.recover:
        prior_decision, = (args.recover / "state").glob("*/decision.json")
        prior = resume.read(prior_decision)
        prior_terminal = prior["terminal"]
        prior_key = prior_terminal["operation_sha256"]
        prior_folder = args.recover / "packets" / prior_key
        release_path = lease.root / (prior_key + ".release.json")
        release = resume.read(release_path)
        qwen.require(args.recover.parent == previous.parent and prior_terminal["status"] == "FAILED"
                     and prior["postflight"]["resource_release_verified"] and not (prior_folder / "execution/phases").exists()
                     and release["terminal_sha256"] == qwen.digest(prior_terminal) and release["cgroup_state"] == "removed"
                     and "Paquete o intérprete Qwen textual divergentes" in (prior_folder / "dq56-control/worker.log").read_text(),
                     "El resultado anterior no acredita una recuperación sin pesos")
        recovery = {"terminal": bind(prior_decision), "release": bind(release_path)}
    path.mkdir(mode=0o700)
    archived = path / SOURCE.name
    with archived.open("xb") as stream:
        stream.write(SOURCE.read_bytes())
    op = str(uuid4())
    selector_path = path / "selector.json"
    write_once(selector_path, selector)
    prep = ROOT / "scripts/prepare_f53_selector_qualification.py"
    paths = [prep, DECODER_CODE, selector_path, SOURCE]
    resident_dq = None
    if args.dq:
        resident_dq, dq_files = dq_reference(source, args.dq, lease)
        paths.extend(dq_files)
    extra = {str(asset): sha(asset) for asset in paths}
    for asset in (prep, DECODER_CODE):
        qwen.require(f53_scope["native_plan"]["files"][str(asset)] == extra[str(asset)], "Código selector divergente")
    expected = {**ordinary["expected"], "operation_id": op, "residency": {"generations": 2, "assets": extra,
                "selector": str(selector_path), "selector_sha256": qwen.digest(selector), "decoder": str(DECODER_CODE)}}
    if resident_dq:
        expected["residency"].update(generations=3, dq=resident_dq)
    plan = original.build(expected, files=plan_assets(original, expected), image_id=None)
    qwen.require(plan["files"] == {**ordinary["plan"]["files"], **extra},
                 "La prueba cambió los activos del plan ordinario sellado")
    key = plan["operation_sha256"]
    folder = path / "packets" / key
    folder.mkdir(mode=0o700, parents=True)
    folder.parent.chmod(0o700)
    write_once(folder / "pending.json", {"expected": expected, "plan": plan})
    end = datetime.now(timezone.utc) + timedelta(minutes=10)
    approval = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": key,
                "plan_sha256": qwen.digest(plan), "mode": "real", "approved": True,
                "maximum_launches": 1, "expires_at": end.isoformat()}
    auth_sha = sha256(qwen.native_bytes(approval)).hexdigest()
    auth_path = folder / "authorization.operator.json"
    write_once(auth_path, {"authorization": approval, "approved_sha256": auth_sha})
    settings = recovered.read(source["mount_configuration"])
    settings["packets"] = str(folder.parent)
    profile = settings["profiles"]["qwen-text"]
    profile.update(entry=str(SOURCE), entry_sha256=extra[str(SOURCE)])
    if resident_dq:
        by_target = {row["target"]: row for row in profile["bindings"]}
        for row in settings["profiles"]["dq-question"]["bindings"]:
            target = row["target"]
            qwen.require(target not in by_target or by_target[target] == row, "Colisión entre montajes sellados")
            if target not in by_target:
                profile["bindings"].append(row)
    targets = {binding["target"] for binding in profile["bindings"]}
    for asset in paths:
        if str(asset) not in targets:
            profile["bindings"].append({"source": str(archived if asset == SOURCE else asset),
                                        "target": str(asset), "type": "file"})
    mounts = path / "mounts.json"
    write_once(mounts, settings)
    materializer = OperationMounts(mounts, sha(mounts), publisher_uid=os.geteuid(), packet_uid=os.geteuid())
    mount, raw = materializer.build(session=source["coordinator"]["session_id"], profile="qwen-text", expected=expected,
                                    plan=plan, native_approval_sha256=sha(auth_path))
    view = json.loads(raw)
    view["arguments"] = ["--worker", *view["arguments"]]
    qwen.mounted.validate(view)
    write_once(mount, view)
    write_once(path / "scope.json", {"mount": bind(mount), "implementation": bind(archived),
                "plan_sha256": qwen.digest(plan), "ordinary": bind(args.ordinary), "f53": bind(args.f53 / "scope.json"),
                "references": {"text": sha256(ordinary_worker["raw_output"].encode()).hexdigest(),
                               "selector": sha256(selector_worker["raw_output"].encode()).hexdigest()},
                "budget": bind(args.budget), "instruction": bind(args.instruction),
                "inferences": expected["residency"]["generations"], "loads": 2 if resident_dq else 1,
                "retries": 0, "maximum_seconds": plan["timeout_seconds"], "recovery": recovery, "dq": resident_dq})
    if args.recover:
        write_once(args.recover / "retry-claimed.json", {"scope": bind(path / "scope.json")})

    class Port(qwen.Port):
        def verify_packet(self):
            qwen.require(self.plan == original.build(expected, files=plan_assets(original, expected), image_id=None)
                         and qwen.read(folder / "pending.json") == {"expected": expected, "plan": plan},
                         "Plan de residencia divergente")

        def verify_view(self, current):
            actual = qwen.mounted.load_plan(mount, self.fingerprint)
            qwen.require(actual == view and current["operation_sha256"] == actual["operation_sha256"]
                         and set(actual["devices"]) == qwen.mounted.DEVICES, "Montaje de residencia divergente")

    class Supervisor(qwen.Supervisor):
        @staticmethod
        def build_plan(expected, *, files, image_id):
            return original.build(expected, files=files, image_id=image_id)

        @staticmethod
        def _terminal(expected, verdict, observed, output):
            if verdict["status"] == "SUCCEEDED":
                try:
                    from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file
                    report = json.loads(bounded_file(output / "shared-selector.json", os.geteuid(), limit=1024**2))
                    qwen.require(report["operation_sha256"] == key and report["one_model_instance"]
                                 and report["raw_sha256"] == sha256(selector_worker["raw_output"].encode()).hexdigest(),
                                 "La salida F5.3 difiere del control calificado")
                    if resident_dq:
                        joint = report["dq"]
                        qwen.require(joint["models"] == 2 and joint["dq_parameter_tensors"] == 729
                                     and joint["qwen_checkpoint_rss_bytes"] > 0 and joint["dq_checkpoint_rss_bytes"] > 0,
                                     "Residencia simultánea sin evidencia física")
                except (OSError, ValueError, KeyError, TypeError):
                    verdict = {**verdict, "status": "FAILED", "stop_reason": "shared_selector_not_equivalent"}
            return qwen.Supervisor._terminal(expected, verdict, observed, output)

    if args.check:
        print("SHARED_PLAN_READY", key, flush=True)
        return 0
    port = Port(folder, expected, plan, lease=lease, cancelled=Event(), fingerprint=sha(mount))
    supervisor = Supervisor(state=path / "state", inbox=folder / "inbox", lease=lease, worker=port)
    with recovered.ComputeOccupancy() as occupancy, recovered.controlled_host(occupancy, end):
        qwen.require(occupancy.count() == 0, "GB10 ya ocupada antes de la residencia")
        result = supervisor.run(expected, plan, authorization=approval, approved_sha256=auth_sha, output=port.output)
    text = (result.get("result") or {}).get("raw_output")
    same = result["status"] == "SUCCEEDED" and text == ordinary_worker["raw_output"]
    report_path = port.output / "shared-selector.json"
    write_once(path / "result.json", {"operation_sha256": key, "status": result["status"],
               "text_equivalent": same if result["status"] == "SUCCEEDED" else None,
               "f53_equivalent": True if result["status"] == "SUCCEEDED" else None,
               "release_verified": result.get("release", {}).get("verified"),
               "dq": qwen.read(report_path)["dq"] if same and resident_dq else None})
    print(result["status"], "text_equivalent", same, flush=True)
    return 0 if same else 2


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(Path(sys.argv[2]).resolve(strict=True), Path(sys.argv[3]).resolve(strict=True))
    else:
        sys.path.insert(0, str(ROOT))
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ("ordinary", "f53", "instruction", "budget"):
            parser.add_argument(name, type=lambda p: Path(p).resolve(strict=True))
        parser.add_argument("workspace", type=lambda p: Path(p).resolve())
        parser.add_argument("--dq", type=lambda p: Path(p).resolve(strict=True))
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--check", action="store_true")
        mode.add_argument("--recover", type=lambda p: Path(p).resolve(strict=True))
        os.umask(0o077)
        raise SystemExit(launch(parser.parse_args()))
