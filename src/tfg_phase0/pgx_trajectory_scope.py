"""Verificación offline del presupuesto y linaje de una trayectoria PGX."""

from collections import Counter
from datetime import datetime, timezone

from . import pgx_purpose as purpose
from .pgx_supervisor_dispatch import digest, expiry, must, valid_session, valid_sha

REVIEWED_CONTRACT = purpose.REVIEWED
CONTROL_CONTRACT = purpose.CONTROL
CONTROL_MODULES = {
    "V01": dict(dialogue=False, osm=False, vlm=False),
    "V02": dict(dialogue=False, osm=True, vlm=False),
    "V03": dict(dialogue=False, osm=False, vlm=True),
    "V04": dict(dialogue=False, osm=True, vlm=True),
}
DIALOGUE_MODULES = {
    "V05": dict(CONTROL_MODULES["V01"], dialogue=True),
    "V06": dict(CONTROL_MODULES["V02"], dialogue=True),
    "V07": dict(CONTROL_MODULES["V03"], dialogue=True),
    "V08": dict(CONTROL_MODULES["V04"], dialogue=True),
}
CONTROL_TEMPLATE = "6c0ba89a4d948da8981ca867d2312ffad4637e8a3f909bc84e3ae37a252329d1"
COUNTS = {"qwen": 4, "ct2l": 4, "dq_pilot": 3, "panel": 3, "observer": 3, "handoff": 1}
ORDINARY_CONTRACT = "atlas-ordinary-dialoguevpr-trajectory/v1"
ORDINARY_CONDITIONAL_CONTRACT = "atlas-ordinary-dialoguevpr-trajectory/v2"
ORDINARY_CONTRACTS = (ORDINARY_CONTRACT, ORDINARY_CONDITIONAL_CONTRACT)
CONDITIONAL_E0_PARENTS = ["native_scope", "e0_native_plan", "e0_input", "normalization_policy", "custody_receipt"]
ORDINARY_COUNTS = {**{kind: count for kind, count in COUNTS.items() if kind != "observer"}, "answer": 3}
REFINEMENT_CONTRACT = "atlas-pgx-refinement-stage/v1"
REFINEMENT_PARENTS = ["custody_receipt", "handoff", "native_plan", "stage_input"]
REFINEMENT_TIME_SECONDS = 480
REFINEMENT_WINDOW_SECONDS = 600
REFINEMENT_MEMORY_BYTES = 32 * 2**30
REFINEMENT_STAGES = {"osm": ("f53", "f53-extraction"), "vlm": ("vlm", "vlm-batch")}
REFINEMENT_LIMITS = {"operations": 1, "local_gb10_calls": 1, "total_model_calls": 1, "calls_per_slot": 1,
                     "retries": 0, "downloads": 0, "model_cpu_fallback": False,
                     "stage_watchdogs_sum_s": REFINEMENT_TIME_SECONDS, "schedule_stop_after_s": REFINEMENT_WINDOW_SECONDS}


def reviewed_variant(document):
    """Las trayectorias v3 históricas solo cubren V05. Vincular todo refinador al borrador."""
    variant = document.get("variant", "V05")
    must(document["contract"] == REVIEWED_CONTRACT and isinstance(variant, str)
         and variant in DIALOGUE_MODULES, "PGX_PROFILE_DISABLED")
    pin = document["fixed_inputs"].get("refinement_modules")
    must(("refinement_modules" not in document["fixed_inputs"] if variant == "V05"
          else pin == digest(DIALOGUE_MODULES[variant])), "PGX_PROFILE_DISABLED")
    return variant


def control_scope(variant, sid, fixed, *, status="DRAFT"):
    """Solo Qwen y CT2L en E0. Los refinadores conservan su propio permiso de una etapa."""
    must(variant in CONTROL_MODULES and status in ("DRAFT", "SEALED_FOR_APPROVAL")
         and valid_session(sid) and fixed.keys() == {"scene_seal", "custody_receipt", "native_scope",
             "dialogue_profile", "native_assets", "namespace", "catalogue", *purpose.FIXED}
         and all(valid_sha(v) for v in fixed.values()), "PGX_PROFILE_DISABLED")
    kinds = dict(
        qwen=dict(context_tokens=40960, executor="supervisor_gb10", memory_bytes=32 * 2**30,
                  model_calls=1, new_tokens=256, timeout_s=240),
        ct2l=dict(candidate_count=1671, context_tokens=300, executor="supervisor_gb10",
                  k_dialogue=10, k_output=10, memory_bytes=24 * 2**30, model_calls=1, reserve=50, timeout_s=240),
        handoff=dict(executor="runner_cpu", model_calls=0, timeout_s=60))
    stages = [dict(id="qwen-e0", kind="qwen", requires=["scene_seal", "custody_receipt", "native_scope"]),
              dict(id="ct2l-e0", kind="ct2l", requires=["qwen-e0"]),
              dict(id="handoff", kind="handoff", requires=["ct2l-e0", "qwen-e0"])]
    limits = dict(operations=3, local_gb10_calls=2, total_model_calls=2, observer_calls=0,
                  reviewer_calls=0, calls_per_slot=1, rounds=0, retries=0, downloads=0,
                  model_cpu_fallback=False, stage_watchdogs_sum_s=540, schedule_stop_after_s=600)
    return dict(contract=CONTROL_CONTRACT, status=status, variant=variant, session_id=sid,
                source_sha256=CONTROL_TEMPLATE, **purpose.FLAGS,
                fixed_inputs=dict(fixed), operation_types=kinds, limits=limits, stage_order=stages)


def refinement_specification():
    return {"executor": "supervisor_gb10", "model_calls": 1,
            "timeout_s": REFINEMENT_TIME_SECONDS, "memory_bytes": REFINEMENT_MEMORY_BYTES}


def refinement_scope(request, pending, *, custody_receipt_sha256):
    """Prepara una propuesta por etapa. La aprobación la emite el custodio aparte."""
    from .pgx_native_session import bound_native_session

    must(isinstance(request, dict) and request.keys() == {"contract", "operation", "native_binding", "handoff_sha256"}
         and request["contract"] == "atlas-pgx-protected-dispatch-request/v1"
         and isinstance(pending, dict) and pending.keys() == {"expected", "plan"}, "PGX_REFINEMENT_INPUT_DIVERGENT")
    operation, expected, plan = request["operation"], pending["expected"], pending["plan"]
    must(operation.keys() == {"operation_id", "session_id", "stage", "round", "source", "input_sha256"}
         and operation["stage"] in REFINEMENT_STAGES and operation["source"] == "supervised"
         and type(operation["round"]) is int and operation["round"] in range(4), "PGX_OPERATION_DIVERGENT")
    kind, profile = REFINEMENT_STAGES[operation["stage"]]
    bound_native_session(profile, expected, operation["session_id"])
    native_sha, plan_sha = digest(expected), digest(plan)
    inputs = expected["input"]
    must(operation["operation_id"] == expected["operation_id"] and expected["mode"] == "real"
         and expected["stage"] == f"E{operation['round']}"
         and plan["operation_sha256"] == native_sha and plan["image_id"] is None
         and request["native_binding"] == {"operation_sha256": native_sha, "plan_sha256": plan_sha}
         and expected["input_sha256"] == digest(inputs) and inputs.get("handoff_sha256") == request["handoff_sha256"]
         and (kind == "f53" or inputs.get("operation_input_sha256") == operation["input_sha256"]),
         "PGX_REFINEMENT_INPUT_DIVERGENT")
    fixed = {"custody_receipt": custody_receipt_sha256, "handoff": request["handoff_sha256"],
             "native_plan": plan_sha, "stage_input": operation["input_sha256"]}
    document = {"contract": REFINEMENT_CONTRACT, "status": "SEALED_FOR_APPROVAL", "session_id": operation["session_id"],
                "fixed_inputs": fixed, "stage_order": [{"id": f"{kind}-e{operation['round']}", "kind": kind,
                                                        "requires": list(REFINEMENT_PARENTS)}],
                "operation_types": {kind: refinement_specification()}, "limits": dict(REFINEMENT_LIMITS)}
    validate_budget(document)
    return document


def stages_for(document, status):
    if document["contract"] == REVIEWED_CONTRACT:
        from .pgx_reviewed_trajectory import follows
        return follows(document, status)
    return iter(document["stage_order"])


def validate_budget(document):
    if purpose.CAMPAIGN and document["contract"] in (REVIEWED_CONTRACT, CONTROL_CONTRACT):
        purpose.description_seal(document["fixed_inputs"])
        must(document["source_sha256"] == CONTROL_TEMPLATE and valid_session(document["session_id"])
             and document["status"] in ("DRAFT", "SEALED_FOR_APPROVAL")
             and all(valid_sha(v) for v in document["fixed_inputs"].values()), "PGX_PROFILE_DISABLED")
    if document["contract"] == CONTROL_CONTRACT:
        expected = control_scope(document["variant"], document["session_id"], document["fixed_inputs"],
                                 status=document["status"])
        must(digest(expected) == digest(document), "PGX_INVALID_TRAJECTORY_BUDGET")
        return dict(qwen=1, ct2l=1, handoff=1)
    if document["contract"] == REVIEWED_CONTRACT:
        from .pgx_reviewed_trajectory import validate
        return validate(document)
    stages, limits, kinds = document["stage_order"], document["limits"], document["operation_types"]
    if document["contract"] == REFINEMENT_CONTRACT:
        must(len(stages) == 1 and stages[0]["kind"] in {"f53", "vlm"}, "PGX_INVALID_STAGE_COUNTS")
        stage, = stages
        kind = stage["kind"]
        must(stage["id"] in {f"{kind}-e{index}" for index in range(4)}
             and stage["requires"] == REFINEMENT_PARENTS
             and document["fixed_inputs"].keys() == set(REFINEMENT_PARENTS)
             and all(valid_sha(value) for value in document["fixed_inputs"].values())
             and kinds == {kind: refinement_specification()}
             and type(kinds[kind]["model_calls"]) is int,
             "PGX_INVALID_STAGE_ORDER")
        must(limits == REFINEMENT_LIMITS
             and all(type(value) is int for key, value in limits.items() if key != "model_cpu_fallback")
             and limits["model_cpu_fallback"] is False, "PGX_INVALID_BUDGET")
        return {kind: 1}
    ordinary = document["contract"] in ORDINARY_CONTRACTS
    counts = ORDINARY_COUNTS if ordinary else COUNTS
    response = "answer" if ordinary else "observer"
    must(Counter(row["kind"] for row in stages) == counts, "PGX_INVALID_STAGE_COUNTS")
    must(len(stages) == limits["operations"] == 18
         and limits["local_gb10_calls"] == 11 and limits["rounds"] == 3
         and limits["observer_calls"] == (0 if ordinary else 3)
         and limits["total_model_calls"] == 11 + limits["observer_calls"] and limits["calls_per_slot"] == 1
         and limits["clarifications_per_question"] == 2 and limits["clarifications_total"] == 6
         and limits["retries"] == limits["downloads"] == 0 and limits["model_cpu_fallback"] is False,
         "PGX_INVALID_BUDGET")
    if ordinary:
        must(limits["human_answers"] == 3 and kinds["dq_pilot"]["max_clarifications"] == 2
             and kinds[response]["max_clarifications"] == 2, "PGX_INVALID_BUDGET")
    order = ["qwen-e0", "ct2l-e0"]
    for index in range(1, 4):
        order.extend([f"panel-q{index}", f"dq-q{index}", f"{response}-q{index}",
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
         and (kinds[response]["executor"], kinds[response]["model_calls"])
         == (("runner_human", 0) if ordinary else ("observer_socket", 1)),
         "PGX_INVALID_MODEL_COUNTS")
    if ordinary:
        for index in range(1, 4):
            panel, question, answer, update, retrieve = stages[2 + 5 * (index - 1):2 + 5 * index]
            must(panel["kind"] == "panel" and question["kind"] == "dq_pilot" and answer["kind"] == "answer"
                 and update["kind"] == "qwen" and retrieve["kind"] == "ct2l"
                 and f"ct2l-e{index - 1}" in panel["requires"]
                 and {panel["id"], f"qwen-e{index - 1}"} <= set(question["requires"])
                 and question["id"] in answer["requires"]
                 and {answer["id"], f"qwen-e{index - 1}"} <= set(update["requires"])
                 and update["id"] in retrieve["requires"], "PGX_INVALID_STAGE_ORDER")
        first_parents = (CONDITIONAL_E0_PARENTS if document["contract"] == ORDINARY_CONDITIONAL_CONTRACT
                         else ["native_scope", "qwen_qualification", "custody_receipt"])
        must([stages[i]["kind"] for i in (0, 1, -1)] == ["qwen", "ct2l", "handoff"]
             and stages[0]["requires"] == first_parents
             and stages[1]["requires"] == ["qwen-e0"] and stages[-1]["requires"] == ["ct2l-e3", "qwen-e3"],
             "PGX_INVALID_STAGE_ORDER")
    return dict(counts)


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
    if purpose.CAMPAIGN and document["contract"] in (REVIEWED_CONTRACT, CONTROL_CONTRACT):
        must(approval["authority_sha256"] == document["fixed_inputs"]["delegation_sha256"],
             "PGX_TRAJECTORY_NOT_AUTHORIZED")
    must(fixed == document["fixed_inputs"] and all(valid_sha(value) for value in fixed.values()),
         "PGX_FIXED_INPUTS_DIVERGENT")
    must(valid_sha(input_sha256) and valid_sha(plan_sha256), "PGX_CHILD_INPUT_UNSEALED")
    outcomes = {r["operation"]["slot_id"]: r["terminal"]["status"] for r in commits}
    stages = list(stages_for(document, outcomes.get))
    must(len(commits) < len(stages) and stages[len(commits)]["id"] == stage_id, "PGX_SLOT_OUT_OF_ORDER")
    if document["contract"] == ORDINARY_CONDITIONAL_CONTRACT:
        first = commits[0]["operation"] if commits else {"native_plan_sha256": plan_sha256, "input_sha256": input_sha256}
        must(first["native_plan_sha256"] == fixed.get("e0_native_plan") and first["input_sha256"] == fixed.get("e0_input"),
             "PGX_CONDITIONAL_E0_DIVERGENT")
    if document["contract"] == REFINEMENT_CONTRACT:
        must(plan_sha256 == fixed["native_plan"] and input_sha256 == fixed["stage_input"],
             "PGX_REFINEMENT_INPUT_DIVERGENT")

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
             and (outcome["status"] == "ADMITTED_AND_RELEASED"
                  or document["contract"] == REVIEWED_CONTRACT and outcome["status"] != "TERMINAL_VETO"), "PGX_TERMINAL_VETO_OR_DIVERGENCE")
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
    allowed = {"ADMITTED_AND_RELEASED", "TERMINAL_VETO"}
    if "question_policy" in operation["budget"]:
        from .pgx_reviewed_trajectory import MEMORY, REJECT, VERSION
        if operation["budget"]["question_policy"] == VERSION:
            if operation["slot_id"].startswith("dq-a"):
                allowed.update({MEMORY, REJECT})
            if operation["slot_id"].startswith("review-a"):
                allowed.add(REJECT)
    must(status in allowed
         and all(valid_sha(value) for value in evidence.values()), "PGX_TERMINAL_UNSEALED")
    body = {"contract": "atlas-pgx-trajectory-terminal/v1", "child_sha256": digest(operation),
            "status": status, **evidence}
    return {**body, "sha256": digest(body)}
