"""Verificación offline del presupuesto y linaje de una trayectoria PGX."""

from collections import Counter
from datetime import datetime, timezone

from .pgx_supervisor_dispatch import digest, expiry, must, valid_session, valid_sha


COUNTS = {"qwen": 4, "ct2l": 4, "dq_pilot": 3, "panel": 3, "observer": 3, "handoff": 1}


def validate_budget(document):
    stages, limits, kinds = document["stage_order"], document["limits"], document["operation_types"]
    must(Counter(row["kind"] for row in stages) == COUNTS, "PGX_INVALID_STAGE_COUNTS")
    must(len(stages) == limits["operations"] == 18
         and limits["local_gb10_calls"] == 11 and limits["observer_calls"] == limits["rounds"] == 3
         and limits["total_model_calls"] == 14 and limits["calls_per_slot"] == 1
         and limits["clarifications_per_question"] == 2 and limits["clarifications_total"] == 6
         and limits["retries"] == limits["downloads"] == 0 and limits["model_cpu_fallback"] is False,
         "PGX_INVALID_BUDGET")
    order = ["qwen-e0", "ct2l-e0"]
    for index in range(1, 4):
        order.extend([f"panel-q{index}", f"dq-q{index}", f"observer-q{index}",
                      f"qwen-e{index}", f"ct2l-e{index}"])
    order.append("handoff")
    must([row["id"] for row in stages] == order
         and [stage["prompt"] for stage in stages if stage["kind"] == "dq_pilot"] == ["Q1 v2", "Q2 v4", "Q3 v5"]
         and sum(kinds[row["kind"]]["timeout_s"] for row in stages) == limits["stage_watchdogs_sum_s"] == 3420
         and limits["schedule_stop_after_s"] == 5400, "PGX_INVALID_STAGE_ORDER")
    must(all(kinds[key]["executor"] == "supervisor_gb10" and kinds[key]["model_calls"] == 1
             for key in ("qwen", "ct2l", "dq_pilot"))
         and all(kinds[key]["executor"] == "runner_cpu" and kinds[key]["model_calls"] == 0
                 for key in ("panel", "handoff"))
         and kinds["observer"]["executor"] == "observer_socket" and kinds["observer"]["model_calls"] == 1,
         "PGX_INVALID_MODEL_COUNTS")
    return dict(COUNTS)


def child(document, approval, commits, fixed, *, stage_id, input_sha256, plan_sha256, now=None):
    """Deriva una ranura única desde los artefactos del coordinador de confianza."""
    validate_budget(document)
    session_id = document["session_id"]
    root_sha = digest(document)
    current_time = now or datetime.now(timezone.utc)
    must(document["status"] == "SEALED_FOR_APPROVAL" and valid_session(session_id)
         and set(approval) == {"approved", "manifest_sha256", "authority_sha256", "expires_at", "session_id"}
         and approval["approved"] is True and approval["manifest_sha256"] == root_sha
         and valid_sha(approval["authority_sha256"]) and approval["session_id"] == session_id
         and current_time < expiry(approval["expires_at"]), "PGX_TRAJECTORY_NOT_AUTHORIZED")
    must(fixed == document["fixed_inputs"] and all(valid_sha(value) for value in fixed.values()),
         "PGX_FIXED_INPUTS_DIVERGENT")
    must(valid_sha(input_sha256) and valid_sha(plan_sha256), "PGX_CHILD_INPUT_UNSEALED")
    stages = document["stage_order"]
    must(len(commits) < len(stages) and stages[len(commits)]["id"] == stage_id, "PGX_SLOT_OUT_OF_ORDER")

    declared = set(fixed)
    previous = {}
    for row, receipt in zip(stages, commits):
        operation, outcome = receipt["operation"], receipt["terminal"]
        must(operation["slot_id"] == row["id"] and operation["session_id"] == session_id
             and operation["trajectory_sha256"] == root_sha and operation["authorization_sha256"] == digest(approval)
             and operation["budget"] == document["operation_types"][row["kind"]]
             and operation["ordered_parent_receipt_sha256s"] == parent_hashes(row, fixed, previous)
             and valid_sha(operation["input_sha256"]) and valid_sha(operation["native_plan_sha256"])
             and outcome == terminal(operation, **{key: outcome[key] for key in
                ("status", "output_sha256", "validated_decision_sha256", "native_terminal_sha256", "release_sha256")})
             and outcome["status"] == "ADMITTED_AND_RELEASED", "PGX_TERMINAL_VETO_OR_DIVERGENCE")
        previous[row["id"]] = digest(outcome)
        declared.add(row["id"])
    row = stages[len(commits)]
    must(set(row["requires"]) <= declared, "PGX_MISSING_PARENTS")
    return {"contract": "atlas-pgx-trajectory-child/v1", "authorization_sha256": digest(approval),
            "trajectory_sha256": root_sha, "session_id": session_id, "slot_id": stage_id,
            "ordered_parent_receipt_sha256s": parent_hashes(row, fixed, previous),
            "input_sha256": input_sha256, "native_plan_sha256": plan_sha256,
            "budget": document["operation_types"][row["kind"]]}


def parent_hashes(stage, fixed, known):
    return [known[key] if key in known else fixed[key] for key in stage["requires"]]


def terminal(operation, *, status, output_sha256, validated_decision_sha256,
             native_terminal_sha256, release_sha256):
    evidence = {"output_sha256": output_sha256, "validated_decision_sha256": validated_decision_sha256,
                "native_terminal_sha256": native_terminal_sha256, "release_sha256": release_sha256}
    must(status in {"ADMITTED_AND_RELEASED", "TERMINAL_VETO"}
         and all(valid_sha(value) for value in evidence.values()), "PGX_TERMINAL_UNSEALED")
    body = {"contract": "atlas-pgx-trajectory-terminal/v1", "child_sha256": digest(operation),
            "status": status, **evidence}
    return {**body, "sha256": digest(body)}
