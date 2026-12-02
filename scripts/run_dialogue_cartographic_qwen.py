"""Sella y supervisa una sola generación Qwen CPU de bloques en_cartographic."""

from __future__ import annotations

import argparse
from pathlib import Path
import time
from uuid import uuid4

from research.dq_pilot53_supervisor import _snapshot_ok
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_supervised_qwen_cpu import (
    BLOCK_MODEL, IMAGE, OPERATION, POLICY_B_SHA256, QWEN_CPU_CONFIG_SHA256,
    QwenCPUPort, QwenCPUSupervisor, asset_hashes, digest, launch_plan,
)
from scripts.dq_pilot32_e0_contract import GEN, require
from scripts.prepare_dq_pilot52_visual import file_digest, native_bytes, publish, read
from src.tfg_phase0 import qwen_cartographic_blocks as blocks


def _sha(path):
    return file_digest(path.read_bytes())


def inputs(folder):
    source_path, token_path = (folder / name for name in ("source.json", "tokenization.json"))
    source, tokens = read(source_path), read(token_path)
    inp = blocks.operation_input(
        source["state"], source["turns"], arm=source["arm"], recovery=source["recovery"],
        protected_toponyms=source.get("protected_toponyms"), provenance=source["provenance"],
    )
    cfg = blocks.generation_config(GEN, inp)
    require(source["ground_truth_used"] is False and tokens["status"] == "PASS_NO_INFERENCE"
            and tokens["prompt_sha256"] == inp["prompt_sha256"]
            and tokens["source_file_sha256"] == _sha(source_path)
            and tokens["generation"] == cfg and tokens["enable_thinking"] is False
            and type(tokens["input_tokens"]) is int and 0 < tokens["input_tokens"]
            and tokens["input_tokens"] + cfg["max_new_tokens"] <= cfg["context_tokens"]
            and tokens["model_loads"] == tokens["generation_calls"] == 0,
            "preflight de tokenización Qwen divergente")
    return {
        **inp, "provenance": {
            **inp["provenance"], "source_file_sha256": _sha(source_path),
            "tokenization_file_sha256": _sha(token_path), "launcher_sha256": _sha(Path(__file__)),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run-authorized", "reconcile"))
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--session")
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--approved-sha256")
    args = parser.parse_args()
    directory = args.packet.resolve(strict=True)
    packet_path = directory / "pending.json"

    if args.action == "prepare" and not packet_path.exists():
        require(args.model and args.session, "faltan snapshot y sesión")
        inp = inputs(directory)
        expected = dict(contract_version=OPERATION, session_id=args.session, operation_id=str(uuid4()),
                        stage=f"E{inp['request']['turn_indices'][-1]}", component="qwen", mode="real", model=BLOCK_MODEL,
                        model_revision=BLOCK_MODEL["revision"], configuration_sha256=QWEN_CPU_CONFIG_SHA256,
                        policy_sha256=POLICY_B_SHA256, input=inp, input_sha256=digest(inp), ground_truth_used=False)
        target = dict(model=str(args.model.resolve(strict=True)), output=str(directory/"worker"))
        plan = launch_plan(expected, files=asset_hashes(target), image_id=IMAGE)
        publish(packet_path, native_bytes(dict(expected=expected, target=target, plan=plan, approved=False)))

    packet = read(packet_path)
    expected, plan, target = (packet[key] for key in ("expected", "plan", "target"))

    def live():
        require(read(packet_path) == packet and expected["input"] == inputs(directory), "entrada Qwen divergente")
        return expected

    require(packet["approved"] is False and expected["model"] == BLOCK_MODEL
            and target["output"] == str(directory/"worker")
            and plan["files"]["target"] == digest(target)
            and plan == launch_plan(live(), files=plan["files"], image_id=IMAGE), "plan de bloques divergente")
    lease = StageLease.for_host()
    worker = QwenCPUPort(expected, plan, target, lease=lease, fetch_expected=live)
    preflight_path = directory / "preflight.json"
    if args.action == "prepare" and not preflight_path.exists():
        with lease._guard(reject_busy=True):
            require(not lease.owner.exists() and not worker.output.exists()
                    and not (lease.root/f"{digest(expected)}.claim.json").exists(), "lease ocupado u operación consumida")
            proof = worker.preflight(plan)
            require(_snapshot_ok(proof) and proof["exclusive_pipeline_checked"] is True
                    and proof["expected_operation_sha256"] == digest(expected)
                    and proof["verified_plan_sha256"] == digest(plan), "preflight Qwen bloqueado")
            publish(preflight_path, native_bytes(dict(status="PASS_NO_INFERENCE", proof=proof,
                                                      worker_starts=0, model_loads=0, generation_calls=0)))

    receipt = read(preflight_path)
    require(receipt["status"] == "PASS_NO_INFERENCE" and _snapshot_ok(receipt["proof"])
            and receipt["proof"]["expected_operation_sha256"] == digest(expected)
            and receipt["proof"]["verified_plan_sha256"] == digest(plan), "recibo preflight divergente")
    inp = expected["input"]
    cfg = blocks.generation_config(GEN, inp)
    request = dict(status="PENDING_OPERATOR_AUTHORIZATION", query_id=inp["state"]["query_id"],
                   component="qwen", stage=expected["stage"], variant=inp["request"]["variant"],
                   operation_id=expected["operation_id"], plan_sha256=digest(plan), operation_sha256=digest(expected),
                   plan_file_sha256=_sha(packet_path), preflight_file_sha256=_sha(preflight_path),
                   tokenization_file_sha256=_sha(directory/"tokenization.json"), prompt_sha256=inp["prompt_sha256"],
                   block_turns=inp["request"]["turn_indices"], enable_thinking=cfg["enable_thinking"],
                   max_new_tokens=cfg["max_new_tokens"], device="cpu", maximum_loads=1, maximum_calls=1,
                   automatic_retries=0, fallbacks=0, ground_truth_used=False)
    request_path = directory / "authorization.request.json"
    if args.action == "prepare":
        publish(request_path, native_bytes(request))
        print(native_bytes(request).decode(), end="")
        return

    require(request == read(request_path), "solicitud de autorización divergente")
    supervisor = QwenCPUSupervisor(state=directory/"state", inbox=directory/"inbox", lease=lease, worker=worker)
    if args.action == "run-authorized":
        require(args.authorization and args.approved_sha256, "autorización explícita Qwen requerida")
        started = time.monotonic()
        terminal = supervisor.run(expected, plan, authorization=read(args.authorization),
                                  approved_sha256=args.approved_sha256, output=worker.output)
        publish(directory/"supervised-timing.json", native_bytes(dict(
            operation_sha256=digest(expected), terminal_sha256=digest(terminal),
            supervised_total_ms=(time.monotonic()-started)*1000)))
    else:
        terminal = supervisor.reconcile(expected, output=worker.output)
    print(native_bytes({key: terminal[key] for key in ("operation_id", "status", "output_sha256")}).decode(), end="")


if __name__ == "__main__":
    main()
