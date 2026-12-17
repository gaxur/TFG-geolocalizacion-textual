#!/usr/bin/env python3
"""Ejecuta un claim OCR con el worker V4 existente y el supervisor de PGX."""
import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import sys
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run-authorized", "reconcile"))
    for name in ("packet", "runtime", "model", "source-root", "checkpoint-runtime"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--literal")
    parser.add_argument("--quality-photo", type=Path, help="Manifiesto de una foto revisada a ciegas")
    parser.add_argument("--authority")
    parser.add_argument("--cpu-bf16", action="store_true", help="Usa el perfil provisional CPU BF16")
    parser.add_argument("--quality-policy", type=Path, help="Prueba el gate técnico sobre la foto OCR")
    parser.add_argument("--comparison-plan", type=Path, help="Dos veredictos CPU/CUDA predeclarados")
    parser.add_argument("--paired-photo-plan", type=Path, help="Prueba CPU/CUDA nueva sobre una foto admitida")
    parser.add_argument("--cpu-campaign-plan", type=Path, help="Campaña CPU independiente sobre una foto admitida")
    parser.add_argument("--shared-e0-plan", type=Path, help="Un claim literal revisado sobre una foto de un E0 real")
    parser.add_argument("--accepted-quality", type=Path, help="Paquete con la aceptación técnica de la misma foto")
    args = parser.parse_args()
    if args.action == "run-authorized" and not args.authority:
        parser.error("La autorización delegada requiere referencia al permiso del usuario")
    if args.quality_policy and not args.cpu_bf16:
        parser.error("--quality-policy requiere el perfil CPU BF16")
    photo_plans = [path for path in (args.paired_photo_plan, args.cpu_campaign_plan, args.shared_e0_plan)
                   if path is not None]
    if len(photo_plans) > 1:
        parser.error("Selecciona un único plan fotográfico")
    photo_plan = photo_plans[0] if photo_plans else None
    if (args.cpu_campaign_plan or args.shared_e0_plan) and not args.cpu_bf16:
        parser.error("La campaña independiente requiere CPU BF16")
    if args.quality_photo:
        if (bool(args.quality_policy) == bool(photo_plan)
                or args.replay or args.literal or args.comparison_plan):
            parser.error("--quality-photo exige un gate independiente o un nuevo plan emparejado")
    elif not (args.replay and args.literal):
        parser.error("Se requieren --replay y --literal para un claim OCR o emparejado")
    if args.comparison_plan is not None and (not args.cpu_bf16 or args.quality_policy or not args.accepted_quality):
        parser.error("La prueba emparejada requiere CPU BF16 y un recibo previo de calidad")
    if photo_plan and (not args.quality_photo or not args.accepted_quality):
        parser.error("El nuevo plan requiere la foto independiente y su recibo de calidad")
    if args.accepted_quality and not (args.comparison_plan or photo_plan):
        parser.error("--accepted-quality requiere un plan emparejado")

    sys.path.insert(0, str(args.runtime.resolve()))
    from research.dq_pilot53_supervisor import _snapshot_ok
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts import run_final_visual_v4_supervised as v4
    from scripts.prepare_dq_pilot52_visual import native_bytes, publish, read
    from src.tfg_phase0.final_visual_ranking import visual_request
    from src.tfg_phase0.visual_reranking import compile_atomic_claims_v2, parse_verdict_only
    lease = StageLease.for_host()

    packet, model = args.packet.resolve(), args.model.resolve()
    checkpoint_runtime = args.checkpoint_runtime.resolve()
    if args.cpu_bf16:
        import runpy
        parallelism = runpy.run_path(str(checkpoint_runtime / "scripts/qwen_cpu_parallelism.py"))["PARALLELISM"]
        cpu_environment = {
            **parallelism["env"], "CUDA_VISIBLE_DEVICES": "", "NVIDIA_VISIBLE_DEVICES": "void",
            "HF_DEACTIVATE_ASYNC_LOAD": "1",
        }
    warmup = "cpu_no_accelerator" if args.cpu_bf16 else "skipped"
    runner = Path(__file__).resolve().parents[4] / "scripts" / "run_visual_fixture_v4.py"
    if args.quality_photo:
        photo_manifest = read(args.quality_photo)
        if (photo_manifest["contract_version"] != "independent-quality-photo/v1"
                or photo_manifest["human_quality"] not in ("acceptable", "limited", "reject")
                or photo_manifest["ground_truth_used"] is not False
                or photo_manifest["ranking_used"] is not False):
            raise ValueError("La fotografía requiere una revisión técnica independiente")
        asset = photo_manifest["asset"]
        provenance = {"session_id": str(asset["image_id"])}
        replay_bytes = args.quality_photo.read_bytes()
        request = {}
        selection = {
            "provider": "mapillary", "image_id": asset["image_id"], "image_sha256": asset["sha256"],
            "candidate_id": photo_manifest.get("e0_candidate_id", "independent-quality-development"),
            "sequence_id": photo_manifest.get("sequence_id"),
            "orientation_comparable": False,
        }
        claims = {"claims": []}
    else:
        replay_bytes = args.replay.read_bytes()
        replay = read(args.replay)
        refinement, provenance = replay["refinement_result"], replay["provenance"]
        desc = refinement["original_description"]
        if (provenance["dialogue_enabled"] is not False or provenance["ground_truth_used"] is not False
                or desc.count(args.literal) != 1 or f"«{args.literal}»" not in desc):
            raise ValueError("El OCR requiere un rótulo literal único en un E0 independiente")
        evidence = replay["vlm"]["evidence"]
        association = min(evidence["associations"], key=lambda row: (
            row["surface_distance_m"], row["center_distance_m"], row["image_id"],
        ))
        asset = evidence["photographs"][str(association["image_id"])]
        request = visual_request(ranking=refinement["last_valid_ranking"], description=desc, depth=50)
        selection = {
            "provider": "mapillary", "image_id": asset["image_id"], "image_sha256": asset["sha256"],
            "candidate_id": association["candidate_id"], "sequence_id": association["sequence_id"],
            "orientation_comparable": False,
        }
        if selection["candidate_id"] not in request["candidate_ids"]:
            raise ValueError("Foto ajena al Top-50")
        claims = compile_atomic_claims_v2(desc, proper_toponyms=(args.literal,))
    source = (args.source_root / asset["logical_path"]).resolve()
    if not source.is_relative_to(args.source_root.resolve()):
        raise ValueError("Ruta de evidencia fuera de su origen")
    photo = source.read_bytes()
    if sha256(photo).hexdigest() != asset["sha256"] or len(photo) != asset["size_bytes"]:
        raise ValueError("Fotografía divergente")
    selected_claims = [row for row in claims["claims"] if row["requires_ocr"]]
    if not args.quality_photo and len(selected_claims) != 1:
        raise ValueError("El OCR requiere un único claim")
    comparison_seals = {}
    extra_seals = ()
    comparison = None
    if args.comparison_plan is not None:
        from src.tfg_phase0.selector_e2e import physical_task_id

        comparison = read(args.comparison_plan)
        pairs = comparison["pairs"]
        if (comparison["contract_version"] != "independent-vlm-cpu-cuda-paired-development/v1"
                or comparison["model"] != evidence["model"]
                or comparison["replay_sha256"] != sha256(replay_bytes).hexdigest()
                or comparison["budget"]["claim_worker_timeout_seconds"] != 600
                or [pair["cuda_verdict"] for pair in pairs] != ["supported", "unverifiable"]
                or any(comparison[key] != selection[key] for key in ("candidate_id", "image_id", "image_sha256"))):
            raise ValueError("La prueba emparejada no corresponde a la reserva y fotografía selladas")
        selected_claims = [pair["claim"] for pair in pairs]
        for pair in pairs:
            atom = pair["claim"]
            historic = evidence["physical_verdicts"][pair["task_id"]]
            if (atom["requires_ocr"] or atom["requires_orientation"]
                    or historic["image_id"] != selection["image_sha256"]
                    or historic["atomic_claim_id"] != atom["claim_id"]
                    or parse_verdict_only(historic["raw_output"]) != pair["cuda_verdict"]
                    or pair["task_id"] != physical_task_id(
                        evidence["model"], selection["image_sha256"], atom, policy_unverifiable=False)):
                raise ValueError("La tarea emparejada no coincide con su veredicto CUDA")
    elif args.shared_e0_plan:
        from src.tfg_phase0.mapillary_visual_pilot import reject_ground_truth
        from src.tfg_phase0.visual_reranking import validate_atomic_claims_v2, verdict_only_prompt

        comparison = read(photo_plan)
        handoff_path = photo_plan.resolve().parent / "handoff.json"
        handoff = read(handoff_path)
        reject_ground_truth(handoff)
        provenance = handoff["provenance"]
        refinement = handoff["refinement_result"]
        description = refinement["original_description"]
        request = visual_request(ranking=refinement["last_valid_ranking"], description=description, depth=50)
        claims = comparison["claims"]
        validate_atomic_claims_v2(claims)
        claim, = claims["claims"]
        if (comparison["contract_version"] != "independent-vlm-shared-e0/v1"
                or comparison["model"] != v4.MODEL
                or comparison["handoff_sha256"] != sha256(handoff_path.read_bytes()).hexdigest()
                or comparison["photo_manifest_sha256"] != sha256(replay_bytes).hexdigest()
                or comparison["budget"] != {"claim_worker_timeout_seconds": 600, "maximum_launches": 1, "retries": 0}
                or refinement["contract_version"] != "refinement_result/v1"
                or refinement["final_stage"] != "E0" or refinement["human_answers"]
                or provenance["dialogue_enabled"] is not False or provenance["ground_truth_used"] is not False
                or photo_manifest["e0_session_id"] != provenance["session_id"]
                or list(request["candidate_ids"]) != refinement["reserve_top_n"]
                or selection["candidate_id"] not in request["candidate_ids"]
                or photo_manifest["classification"] not in {"camera_inside_candidate", "camera_outside_view_compatible"}
                or any(comparison[key] != selection[key] for key in ("candidate_id", "image_id", "image_sha256"))
                or claims["source_text"] != description or claim["requires_ocr"] or claim["requires_orientation"]
                or comparison["prompt_sha256"] != sha256(verdict_only_prompt(claim).encode()).hexdigest()):
            raise ValueError("Claim, foto o ranking ajeno al E0 sellado")
        selected_claims = [claim]
        extra_seals = (handoff_path,)
    elif photo_plan:
        from src.tfg_phase0.visual_reranking import verdict_only_prompt

        comparison = read(photo_plan)
        profile_contract = ("independent-vlm-cpu-campaign/v1" if args.cpu_campaign_plan
                            else "independent-vlm-new-photo-pair/v1")
        devices = ["cpu"] if args.cpu_campaign_plan else ["cuda", "cpu"]
        if (comparison["contract_version"] != profile_contract
                or comparison["model"] != v4.MODEL
                or comparison["photo_manifest_sha256"] != sha256(replay_bytes).hexdigest()
                or comparison["budget"]["claim_worker_timeout_seconds"] != 600
                or comparison["budget"]["maximum_launches_per_device"] != 1
                or comparison["budget"]["retries"] != 0
                or comparison["devices"] != devices
                or any(comparison[key] != selection[key] for key in ("candidate_id", "image_id", "image_sha256"))):
            raise ValueError("El nuevo plan no coincide con la fotografía o el perfil sellado")
        claims = compile_atomic_claims_v2(comparison["fixture_text"], proper_toponyms=(comparison["ocr_literal"],))
        indexed = {claim["claim_id"]: claim for claim in claims["claims"]}
        selected_claims = [indexed[task["claim_id"]] for task in comparison["tasks"]]
        if (len(selected_claims) != 2
                or {row["requires_ocr"] for row in selected_claims} != {True, False}
                or any(claim["requires_orientation"] or
                       sha256(verdict_only_prompt(claim).encode()).hexdigest() != task["prompt_sha256"]
                       for claim, task in zip(selected_claims, comparison["tasks"], strict=True))):
            raise ValueError("El par requiere un claim visual y un literal OCR con prompts idénticos")

    if comparison is not None:
        quality_packet = args.accepted_quality.resolve()
        pending_file = quality_packet / "pending.json"
        prior = read(pending_file)
        operation_sha = v4.digest(prior["expected"])
        terminal_file = quality_packet / "inbox/terminals" / f"{prior['expected']['operation_id']}.json"
        release_file = lease.root / f"{operation_sha}.release.json"
        terminal, release = read(terminal_file), read(release_file)
        if (terminal["status"] != "SUCCEEDED" or "quality_policy_sha256" not in prior["expected"]
                or prior["plan"]["operation_sha256"] != operation_sha
                or release["lease"]["operation_sha256"] != operation_sha
                or release["terminal_sha256"] != v4.digest(terminal) or release["cgroup_state"] != "removed"):
            raise ValueError("Falta el cierre verificable de una decisión de calidad")
        approved = terminal["result"]["record"]
        if (approved["quality_decision"] != "ACCEPT" or approved["quality_status"] != "valid"
                or any(approved[key] != selection[key] for key in ("candidate_id", "image_id", "image_sha256"))):
            raise ValueError("El gate técnico no admitió la fotografía del par")
        comparison_seals = {
            str(path.resolve()): sha256(path.read_bytes()).hexdigest()
            for path in (args.comparison_plan or photo_plan, pending_file, terminal_file, release_file, *extra_seals)
        }
    fixture = {"request": request, "claims": {**claims, "claims": selected_claims}, "associations": [selection]}
    fixture["fixture_id"] = f"independent-ocr-v4-{v4.digest(fixture)}"
    review = {"fixture_id": fixture["fixture_id"], "review_status": "complete",
              "records": [{"claim": row, "decision": "approved", "reason": (
                  "Afirmación literal vinculada al expediente de desarrollo." if comparison_seals else
                  "Rótulo literal en la descripción original, sin afirmación nueva."
              )} for row in selected_claims]}
    inputs = packet / "inputs"
    documents = {"fixture.json": fixture, "review.json": review,
                 "assets.json": {"assets": [{**asset, "logical_path": "photo.jpg"}]}}
    quality_hash = None
    if args.quality_policy is not None:
        import src.tfg_phase0 as phase0
        phase0.__path__.insert(0, str(runner.parents[1] / "src/tfg_phase0"))
        from src.tfg_phase0 import visual_quality_gate as gate

        quality_gate_source = runner.parents[1] / "src/tfg_phase0/visual_quality_gate.py"
        if Path(gate.__file__).resolve() != quality_gate_source:
            raise ValueError("Supervisor y worker deben compartir el contrato de calidad")
        parse_quality_decision, quality_task_id = gate.parse_quality_decision, gate.quality_task_id
        refresh_run_id = gate.refresh_run_id

        quality = read(args.quality_policy)
        gate.validate_policy(quality)
        quality_hash = sha256(native_bytes(quality)).hexdigest()
        documents["quality-policy.json"] = quality

    def build_independent_plan(expected, *, files, image_id):
        plan = v4.build_plan(expected, files=files, image_id=image_id)
        if quality_hash:
            plan["timeout_seconds"] = quality["limits"]["maximum_wall_seconds"]
        if comparison_seals:
            plan["timeout_seconds"] = comparison["budget"]["claim_worker_timeout_seconds"]
        return plan

    def seal():
        selected = [inputs / name for name in (*documents, "photo.jpg")]
        auxiliaries = [path for path in model.iterdir() if path.suffix in (".json", ".txt")]
        files = [*selected, *auxiliaries, Path(__file__).resolve(), runner, Path(v4.__file__),
                 *sorted(checkpoint_runtime.glob("scripts/*.py")),
                 *sorted(checkpoint_runtime.glob("research/*.py")),
                 *sorted(checkpoint_runtime.glob("src/**/*.py")),
                 Path(v4.docker.__file__), Path(v4.host.HOST_CODE), Path(v4.LEASE_CODE),
                 v4.ROOT / "research/dq_pilot53_supervisor.py", *sorted(v4.ROOT.glob("src/**/*.py"))]
        if quality_hash:
            files.append(quality_gate_source)
        for name, (size, _hash) in v4.MODEL_FILES["qwen3-vl-8b"].items():
            verify = model / name
            if not verify.is_file() or verify.is_symlink() or verify.stat().st_size != size:
                raise ValueError("Shard visual fuera del manifiesto")
        if (any(not path.is_file() or path != path.resolve() for path in files)
                or any(not path.is_absolute() or any(char in str(path) for char in ":\n,")
                       for path in (packet, model, v4.ROOT, checkpoint_runtime))):
            raise ValueError("Activos OCR fuera de las rutas selladas")
        return {str(path): sha256(path.read_bytes()).hexdigest()
                for path in (*files, *map(Path, comparison_seals))}

    if args.action == "prepare":
        packet.mkdir(mode=0o700)
        inputs.mkdir(mode=0o700)
        for name, doc in documents.items():
            publish(inputs / name, native_bytes(doc))
        publish(inputs / "photo.jpg", photo)
        expected = dict(session_id=f"independent-{provenance['session_id']}", operation_id=uuid4().hex + uuid4().hex,
                        component="qwen3_vl_final", mode="real", model=v4.MODEL, policy_sha256=v4.POLICY_SHA256,
                        model_path=str(model), replay_sha256=sha256(replay_bytes).hexdigest(), dialogue_enabled=False,
                        checkpoint_reader="RWF_DONTCACHE", checkpoint_runtime=str(checkpoint_runtime),
                        processor_before_cuda=True, allocator_warmup=warmup)
        if args.cpu_bf16:
            expected.update(trial_uuid=str(uuid4()), execution_profile="cpu_bf16_mmap_sequential",
                            worker_environment=cpu_environment)
        if quality_hash:
            expected["quality_policy_sha256"] = quality_hash
        if comparison_seals:
            expected["comparison_seals"] = comparison_seals
        plan = build_independent_plan(expected, files=seal(), image_id=v4.IMAGE)
        publish(packet / "pending.json", native_bytes({"expected": expected, "plan": plan}))
    else:
        pending = read(packet / "pending.json")
        expected, plan = pending["expected"], pending["plan"]
        for name, doc in documents.items():
            if read(inputs / name) != doc:
                raise ValueError("La entrada OCR ya sellada diverge")
        if (expected["replay_sha256"] != sha256(replay_bytes).hexdigest()
                or expected["checkpoint_runtime"] != str(checkpoint_runtime)
                or expected["checkpoint_reader"] != "RWF_DONTCACHE"
                or expected["processor_before_cuda"] is not True
                or expected["allocator_warmup"] != warmup
                or expected.get("quality_policy_sha256") != quality_hash
                or expected.get("comparison_seals", {}) != comparison_seals
                or (args.cpu_bf16 and (expected["execution_profile"] != "cpu_bf16_mmap_sequential"
                                       or expected["worker_environment"] != cpu_environment))):
            raise ValueError("Replay OCR divergente")

    class Port(v4.V4Port):
        def _live(self):
            if seal() != plan["files"]:
                raise ValueError("Activos del paquete OCR divergentes")

        def _create_command(self):
            command = super()._create_command()
            command[command.index(f"{v4.RUNNER}:/job/scripts/runner.py:ro")] = f"{runner}:/job/scripts/runner.py:ro"
            if args.cpu_bf16:
                gpu_flag = command.index("--gpus")
                del command[gpu_flag:gpu_flag + 2]
                cuda_env = command.index("CUDA_VISIBLE_DEVICES=0")
                environment = [item for key, value in cpu_environment.items() for item in ("-e", f"{key}={value}")]
                command[cuda_env - 1:cuda_env + 1] = environment
            index = command.index("--entrypoint")
            command[index:index] = ["-v", f"{checkpoint_runtime}:/checkpoint-runtime:ro"]
            command.extend(("--checkpoint-runtime", "/checkpoint-runtime", "--cpu-processor-first",
                            "--cpu-bf16" if args.cpu_bf16 else "--skip-allocator-warmup"))
            command[command.index(v4.docker.GATE) + 1] = str(plan["timeout_seconds"])
            if quality_hash:
                mount = command.index("--entrypoint")
                command[mount:mount] = ["-v", f"{quality_gate_source}:/job/src/tfg_phase0/visual_quality_gate.py:ro"]
                command.extend(("--quality-policy", "/inputs/quality-policy.json"))
            return command

    class Supervisor(v4.V4Supervisor):
        build_plan = staticmethod(build_independent_plan)

        @staticmethod
        def _terminal(expected, verdict, observed, output):
            status = verdict["status"]
            result = None
            if status == "SUCCEEDED":
                status = "FAILED"
                if observed["policy_compliant"]:
                    run = read(output / "run.json")
                    profile = run["resources"].get("execution_profile")
                    cpu_profile = (not args.cpu_bf16 or (profile and profile["device"] == "cpu"
                                   and profile["dtype"] == "bfloat16" and profile["attention"] == "sdpa"
                                   and profile["loader"] == "safetensors_mmap_sequential"
                                   and profile["parallelism"] == {"intra_op": parallelism["intra_op"],
                                                                  "inter_op": parallelism["inter_op"]}
                                   and run["resources"]["cuda_peak_allocated_bytes"] == 0
                                   and run["resources"]["cuda_peak_reserved_bytes"] == 0))
                    if quality_hash:
                        if cpu_profile and run.get("contract_version") == "visual-quality-replacement-result-v1":
                            row, = run["attempts"]
                            generation = run["resources"].get("quality_generation") or {}
                            if (run["policy"] == quality and refresh_run_id(run) == run["run_id"]
                                    and generation.get("eos_reached") is True
                                    and 0 < generation.get("output_tokens", 0) <= 48
                                    and run["summary"]["quality_vlm_calls"] == 1
                                    and run["summary"]["claim_vlm_calls"] == run["summary"]["network_downloads"] == 0
                                    and all(run["protocol"][key] is False for key in (
                                        "ground_truth_used", "rerank_feedback_used", "query_text_used_for_quality",
                                        "claims_used_for_quality", "i01_i20_used"))
                                    and row["quality_status"] == "valid" and row["quality_source"] == "executed"
                                    and row["candidate_id"] == selection["candidate_id"]
                                    and row["image_id"] == selection["image_id"]
                                    and row["image_sha256"] == selection["image_sha256"]
                                    and row["quality_task_id"] == quality_task_id(
                                        image_sha256=selection["image_sha256"], model=quality["quality_model"])
                                    and parse_quality_decision(run["resources"]["native_quality_output"]) == {
                                        "decision": row["quality_decision"], "reason_codes": row["reason_codes"]}):
                                status, result = "SUCCEEDED", {"record": row, "resources": run["resources"]}
                    else:
                        rows = run["records"]
                        used_assets = {f"{name}_sha256": sha256((inputs / file).read_bytes()).hexdigest()
                                       for name, file in (("fixture", "fixture.json"), ("asset_manifest", "assets.json"),
                                                          ("reviewed_claims", "review.json"))}
                        if (run["fixture_id"] == fixture["fixture_id"] and run["inputs"] == used_assets
                                and cpu_profile
                                and run["approved_claims"] == selected_claims
                                and run["generation"]["contract"] == "verdict_only_v4"
                                and {key: run["model"][key] for key in v4.MODEL} == v4.MODEL
                                and run["protocol"]["ground_truth_used"] is False
                                and sorted(row["claim_id"] for row in rows) == sorted(atom["claim_id"] for atom in selected_claims)
                                and all(row["candidate_id"] == selection["candidate_id"]
                                        and row["image_sha256"] == selection["image_sha256"] and row["status"] == "valid"
                                        and parse_verdict_only(row["raw_output"]) == row["verdict"] for row in rows)):
                            status = "SUCCEEDED"
                            result = {"resources": run["resources"]}
                            result.update({"records": rows} if comparison_seals else {"record": rows[0]})
            return {"operation_id": expected["operation_id"], "status": status, "result": result,
                    "postflight_sha256": v4.digest(observed)}

    port = Port(expected, plan, packet, lease)
    supervisor = Supervisor(state=packet / "state", inbox=packet / "inbox", lease=lease, worker=port)
    if args.action == "prepare":
        with lease._guard(reject_busy=True):
            if lease.owner.exists():
                raise ValueError("StageLease ocupado")
            preflight = port.preflight(plan)
            if not _snapshot_ok(preflight):
                raise ValueError("Preflight OCR no superado")
            publish(packet / "preflight.json", native_bytes(preflight))
        print(*(expected[key] for key in ("trial_uuid", "operation_id") if key in expected),
              v4.digest(expected), v4.digest(plan), flush=True)
    elif args.action == "reconcile":
        print(supervisor.reconcile(expected, output=port.output)["status"], flush=True)
    else:
        preflight_sha = sha256((packet / "preflight.json").read_bytes()).hexdigest()
        approval = dict(contract_version="atlas-dq53-operator-approval-v1", operation_sha256=v4.digest(expected),
                        plan_sha256=v4.digest(plan), expires_at=(datetime.now(timezone.utc) + timedelta(minutes=20)).isoformat(),
                        mode="real", maximum_launches=1, approved=True)
        encoded = native_bytes(approval)
        publish(packet / "authorization.operator.json", encoded)
        publish(packet / "authorization.delegation.json", native_bytes({
            "authority": args.authority, "preflight_sha256": preflight_sha,
            "approval_sha256": sha256(encoded).hexdigest(), "maximum_launches": 1, "retries": 0,
        }))
        terminal = supervisor.run(expected, plan, authorization=approval, approved_sha256=sha256(encoded).hexdigest(),
                                  output=port.output)
        print(terminal["status"], flush=True)


if __name__ == "__main__":
    main()
