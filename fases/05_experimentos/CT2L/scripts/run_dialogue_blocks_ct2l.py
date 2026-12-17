"""Prepara o ejecuta, con autorización separada, CT2L supervisado para bloques revisados.

Usar el snapshot supervisado con soporte validated_blocks_sha256 en PYTHONPATH
junto a src del repositorio. La preparación solo verifica y sella.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from uuid import uuid4

from research.dq_pilot53_supervisor import _snapshot_ok
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_supervised_ct2l import (
    CONFIG, CT2L_IDENTITY, IMAGE_ID, OPERATION, POLICY_SHA256, CT2LSupervisor, DockerCT2LPort,
    asset_hashes, digest, file_digest, launch_plan, native_bytes, publish, read, require,
)
from tfg_phase0 import dialogue_text_blocks as blocks


def _sha(path: Path) -> str:
    return file_digest(path.read_bytes())


def _inputs(folder: Path, stage: str, session: str) -> dict:
    recovery_path, budget_path = (folder / name for name in ("recovery.json", "clip-budget.json"))
    recovery, budget = read(recovery_path), read(budget_path)
    state = recovery["state"]
    e0 = recovery["e0"]
    common = {**state, "events": state["events"][:1]}
    recorded_counts = iter(
        [budget["original_translation"], *budget["answer_blocks"], budget["accumulated"]]
    )
    # Replay verifies literals, review bindings and active units before trusting the sealed offline audit.
    # The canonical projection is compared independently to the audit's text and state.
    projection = blocks.prepare_retrieval(state, lambda _: 0)
    require(recovery["contract"] == "dialogue-blocks-recovery-v1" and recovery["ground_truth_used"] is False
            and recovery["state_sha256"] == budget["state_sha256"] == projection["state_sha256"]
            and recovery["common_state_sha256"] == blocks.digest(common)
            and budget["contract"] == blocks.CONTRACT
            and projection.get("variant") == budget.get("variant") == blocks.CARTOGRAPHIC
            and budget["model_loads"] == budget["inference_calls"] == 0
            and budget["status"] == "READY_FOR_CT2L" and budget["context_positions"] == blocks.CONTEXT_LENGTH
            and 2 <= budget["accumulated"]["positions"] <= blocks.CONTEXT_LENGTH
            and all(row["special_tokens"] == 2 and row["content_tokens"] + 2 == row["positions"]
                    for row in recorded_counts)
            and all(budget[key] == projection[key] for key in
                    ("text", "text_sha256", "round", "query_id", "active_unit_ids"))
            and [row["turn"] for row in budget["answer_blocks"]] == list(range(1, projection["round"] + 1))
            and stage == f"E{projection['round']}"
            and e0["gallery_id"] == CT2L_IDENTITY["gallery_id"]
            and e0["candidate_count"] == CT2L_IDENTITY["candidate_count"]
            and e0["checkpoint_sha256"] == CT2L_IDENTITY["checkpoint_sha256"],
            "evidencia de bloques, presupuesto o E0 divergente")
    config = read(CONFIG)["galleries"][e0["gallery_id"]]
    # Los IDs se confirman de nuevo con los manifiestos reales mediante asset_hashes.
    return dict(
        description_sha256=state["original"]["sha256"],
        accumulated_description_sha256=projection["text_sha256"],
        interpretation_sha256=blocks.digest(budget),
        validated_blocks_sha256=recovery["state_sha256"], text_variant=blocks.CARTOGRAPHIC,
        recovery_file_sha256=_sha(recovery_path), clip_budget_file_sha256=_sha(budget_path),
        launcher_sha256=_sha(Path(__file__)), blocks_component_sha256=_sha(Path(blocks.__file__)),
        common_e0_sha256=e0["ranking_sha256"],
        text=projection["text"], text_sha256=projection["text_sha256"],
        query_id=f"{session}-{stage}", language="en", gallery_ids=[e0["gallery_id"]],
        k=e0["candidate_count"], candidate_set_sha256=e0["candidate_set_sha256"],
        visual_dataset_id=Path(config["visual_bundle"]).name,
        embedding_dataset_id=Path(config["embedding_bundle"]).name,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run-authorized", "reconcile"))
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--resource-root", type=Path)
    parser.add_argument("--clip", type=Path)
    parser.add_argument("--session")
    parser.add_argument("--stage", choices=("E0", "E1", "E2", "E3"))
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--approved-sha256")
    args = parser.parse_args()
    folder = args.packet.resolve(strict=True)
    pending = folder / "pending.json"

    if args.action == "prepare" and not pending.exists():
        require(all((args.resource_root, args.clip, args.session, args.stage)), "faltan recursos o identidad")
        inp = _inputs(folder, args.stage, args.session)
        target = dict(resource_root=str(args.resource_root.resolve(strict=True)), clip=str(args.clip.resolve(strict=True)),
                      output=str(folder/"ct2l-worker"), loader="direct_mmap")
        require(read(CONFIG)["model"]["device"] == "cuda", "CT2L fuera de CUDA")
        expected = dict(contract_version=OPERATION, session_id=args.session, operation_id=str(uuid4()),
                        stage=args.stage, component="crosstext2loc", mode="real", model=CT2L_IDENTITY,
                        model_revision=CT2L_IDENTITY["cvg_commit"], configuration_sha256=_sha(CONFIG),
                        policy_sha256=POLICY_SHA256, input=inp, input_sha256=digest(inp), ground_truth_used=False)
        plan = launch_plan(expected, files=asset_hashes(expected, target), image_id=IMAGE_ID)
        publish(pending, native_bytes(dict(expected=expected, target=target, plan=plan, approved=False)))

    packet = read(pending)
    expected, plan, target = (packet[key] for key in ("expected", "plan", "target"))

    def live_expected():
        require(read(pending) == packet and expected["input"] == _inputs(folder, expected["stage"], expected["session_id"]),
                "paquete CT2L o fuentes revisadas divergentes")
        return expected

    lease = StageLease.for_host()
    require(packet["approved"] is False and target["loader"] == "direct_mmap"
            and target["output"] == str(folder/"ct2l-worker")
            and plan["files"]["targets"] == digest(target)
            and plan == launch_plan(live_expected(), files=plan["files"], image_id=IMAGE_ID),
            "paquete CT2L no conforme")
    worker = DockerCT2LPort(expected, plan, target, lease=lease, fetch_expected=live_expected)
    preflight = folder / "preflight.json"
    request_path = folder / "authorization.request.json"
    if args.action == "prepare":
        if not preflight.exists():
            with lease._guard(reject_busy=True):
                require(not lease.owner.exists() and not worker.output.exists()
                        and not (lease.root/f"{digest(expected)}.claim.json").exists(), "StageLease ocupado u operación consumida")
                proof = worker.preflight(plan)
                require(_snapshot_ok(proof) and proof["exclusive_pipeline_checked"] is True
                        and proof["expected_operation_sha256"] == digest(expected)
                        and proof["verified_plan_sha256"] == digest(plan), "preflight de CT2L bloqueado")
                publish(preflight, native_bytes(dict(status="PASS_NO_INFERENCE", proof=proof,
                                                    worker_starts=0, model_loads=0, inference_calls=0)))
    receipt = read(preflight)
    proof = receipt["proof"]
    require(receipt["status"] == "PASS_NO_INFERENCE" and _snapshot_ok(proof)
            and proof["verified_plan_sha256"] == digest(plan)
            and proof["expected_operation_sha256"] == digest(expected), "recibo preflight divergente")
    request = dict(status="PENDING_OPERATOR_AUTHORIZATION", query_id=read(folder/"clip-budget.json")["query_id"],
                   stage=expected["stage"], component=expected["component"], loader="direct_mmap", device="cuda",
                   operation_id=expected["operation_id"], operation_sha256=digest(expected), plan_sha256=digest(plan),
                   plan_file_sha256=_sha(pending), preflight_file_sha256=_sha(preflight), launcher_sha256=_sha(Path(__file__)),
                   maximum_loads=1, maximum_calls=1, automatic_retries=0, fallbacks=0, ground_truth_used=False)
    if args.action == "prepare":
        publish(request_path, native_bytes(request))
        print(native_bytes(request).decode(), end="")
        return
    require(request == read(request_path), "solicitud de autorización divergente")
    supervisor = CT2LSupervisor(state=folder/"ct2l-state", inbox=folder/"ct2l-inbox", lease=lease, worker=worker)
    if args.action == "run-authorized":
        require(args.authorization and args.approved_sha256, "autorización explícita de CT2L requerida")
        terminal = supervisor.run(expected, plan, authorization=read(args.authorization),
                                  approved_sha256=args.approved_sha256, output=worker.output)
    else:
        terminal = supervisor.reconcile(expected, output=worker.output)
    print(native_bytes({key: terminal[key] for key in ("operation_id", "status", "output_sha256")}).decode(), end="")


if __name__ == "__main__":
    main()
