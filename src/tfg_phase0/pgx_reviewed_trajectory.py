"""Trayectoria exterior con revisión. Calcula la rama a partir de cierres, sin emitir permisos."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256

from . import pgx_purpose as purpose
from .development_dialogue_profile import REVIEWER, VERSION
from .pgx_supervisor_dispatch import digest, must, valid_sha
from .pgx_trajectory_scope import REVIEWED_CONTRACT as CONTRACT, reviewed_variant

ADMIT = "ADMITTED_AND_RELEASED"
REJECT = "REJECTED_AND_RELEASED"
MEMORY = "MEMORY_STOP_AND_RELEASED"
VETO = "TERMINAL_VETO"
COUNTS = dict(qwen=4, ct2l=4, panel=3, dq_pilot=9, review=9, observer=3, handoff=1)
REVIEW = dict(executor="independent_review_cpu", reviewer=REVIEWER, timeout_s=180,
              cgroup_memory_max=4 * 2**30, model_calls=1, question_policy=VERSION)
REVIEW_STATUS = "atlas-reviewed-question-status/v1"
LIMITS = dict(operations=33, local_gb10_calls=17, reviewer_calls=9, observer_calls=3,
              total_model_calls=29, calls_per_slot=1, rounds=3, attempts_per_question=3,
              clarifications_per_question=0, clarifications_total=0, retries=0, downloads=0,
              model_cpu_fallback=False, stage_watchdogs_sum_s=6840, schedule_stop_after_s=6840)


def propose(template, profile_sha256):
    """Mantiene el origen de la plantilla. Hay que sellar y autorizar otra identidad."""
    from .pgx_trajectory_scope import validate_budget

    must(template["contract"] == "atlas-development-trajectory-scope-candidate/v2"
         and valid_sha(profile_sha256), "PGX_PROFILE_DISABLED")
    validate_budget(template)
    kinds = deepcopy(template["operation_types"])
    for key in ("dq_pilot", "observer"):
        kinds[key]["max_clarifications"] = 0
    kinds["review"] = dict(REVIEW)
    kinds["dq_pilot"]["question_policy"] = VERSION
    order = []
    for row in template["stage_order"]:
        if row["kind"] == "dq_pilot":
            for attempt in range(1, 4):
                suffix = f"a{attempt}-q{row['id'][-1]}"
                order.append(dict(id="dq-" + suffix, kind="dq_pilot",
                                  requires=[*row["requires"], "dialogue_profile"]))
                order.append(dict(id="review-" + suffix, kind="review",
                                  requires=["dq-" + suffix, "dialogue_profile"]))
        else:
            order.append(dict(id=row["id"], kind=row["kind"], requires=list(row["requires"])))
    return dict(contract=CONTRACT, status="DRAFT", session_id=template["session_id"],
                source_sha256=digest(template), **purpose.FLAGS,
                fixed_inputs={**template["fixed_inputs"], "dialogue_profile":profile_sha256},
                operation_types=kinds, limits=dict(LIMITS), stage_order=order)


def validate(document):
    reviewed_variant(document)
    stages, kinds = document["stage_order"], document["operation_types"]
    must(all(document.get(k) == v and type(document.get(k)) is type(v) for k, v in purpose.FLAGS.items())
         and valid_sha(document["source_sha256"]) and valid_sha(document["fixed_inputs"]["dialogue_profile"])
         and digest(document["limits"]) == digest(LIMITS) and kinds.keys() == COUNTS.keys()
         and all(kinds[key]["executor"] == "supervisor_gb10" for key in ("qwen","ct2l","dq_pilot"))
         and all(kinds[key]["executor"] == "runner_cpu" for key in ("panel","handoff"))
         and kinds["observer"]["executor"] == "observer_socket"
         and all(type(value["model_calls"]) is int and value["model_calls"] == int(key not in {"panel","handoff"})
                 for key, value in kinds.items())
         and digest(kinds["review"]) == digest(REVIEW) and kinds["dq_pilot"]["question_policy"] == VERSION
         and all(kinds[key]["max_clarifications"] == 0 for key in ("dq_pilot", "observer"))
         and Counter(s["kind"] for s in stages) == COUNTS
         and sum(kinds[s["kind"]]["timeout_s"] for s in stages) == LIMITS["stage_watchdogs_sum_s"]
         and sum(kinds[s["kind"]]["model_calls"] for s in stages) == LIMITS["total_model_calls"],
         "PGX_INVALID_BUDGET")
    expected = [("qwen-e0", "qwen"), ("ct2l-e0", "ct2l")]
    for n in range(1, 4):
        expected.append((f"panel-q{n}", "panel"))
        for a in range(1, 4):
            expected.extend([(f"dq-a{a}-q{n}", "dq_pilot"), (f"review-a{a}-q{n}", "review")])
        expected.extend([(f"observer-q{n}", "observer"), (f"qwen-e{n}", "qwen"), (f"ct2l-e{n}", "ct2l")])
    expected.append(("handoff", "handoff"))
    must([(row["id"], row["kind"]) for row in stages] == expected, "PGX_INVALID_STAGE_ORDER")
    for row in stages:
        name, kind, requires = row["id"], row["kind"], row["requires"]
        if kind in {"panel", "qwen", "ct2l", "handoff"}:
            if kind == "handoff":
                expected_parents = ["ct2l-e3", "qwen-e3"]
            elif kind == "panel":
                expected_parents = [f"ct2l-e{int(name[-1])-1}", "closed_photo_pool", "photo_exclusion"]
            elif kind == "ct2l":
                expected_parents = [f"qwen-e{name[-1]}"]
            elif name == "qwen-e0":
                expected_parents = ["scene_seal", "custody_receipt", "native_scope"]
            else:
                expected_parents = [f"observer-q{name[-1]}", f"qwen-e{int(name[-1])-1}"]
            must(requires == expected_parents, "PGX_MISSING_PARENTS")
        else:
            n = int(name[-1])
            if kind == "observer":
                required = {f"dq-q{n}", "observer_manifest", "observer_budget"}
            elif kind == "review":
                required = {name.replace("review-", "dq-"), "dialogue_profile"}
            else:
                required = {f"panel-q{n}", f"qwen-e{n-1}", f"ct2l-e{n-1}", "dialogue_profile"}
            must(required == set(requires) and len(required) == len(requires)
                 and (kind != "review" or requires[1] == "dialogue_profile"), "PGX_MISSING_PARENTS")
    return dict(COUNTS)


def follows(document, status):
    """Reproducir hasta la primera posición sin cerrar. Nunca reservar las ramas omitidas."""
    if document["contract"] != CONTRACT:
        yield from document["stage_order"]
        return
    selected, previous, stops, eligible = {}, None, 0, False
    for row in document["stage_order"]:
        slot, kind = row["id"], row["kind"]
        n = slot[-1]
        parents = list(row["requires"])
        if kind == "panel":
            previous, stops, rejected = None, 0, []
        if kind in ("dq_pilot", "review") and n in selected:
            continue
        if kind == "dq_pilot" and previous:
            parents.append(previous)
        if kind == "review" and (not eligible or previous != parents[0]):
            continue
        if kind == "observer":
            if purpose.CAMPAIGN and n not in selected and not stops and len(rejected) == LIMITS["attempts_per_question"]:
                # El último ranking válido y los tres rechazos liberados son
                # los únicos padres posibles. Nunca se deriva un turno ficticio.
                k = int(n) - 1
                yield dict(id="handoff", kind="handoff",
                           requires=[f"ct2l-e{k}", f"qwen-e{k}", f"panel-q{n}", *rejected])
                return
            must(n in selected, "PGX_QUESTION_ATTEMPTS_EXHAUSTED")
            parents[parents.index(f"dq-q{n}")] = selected[n]
            parents.append(previous)
        yield {**row, "requires":parents}
        result = status(slot)
        if result is None or result == VETO:
            return
        if result == MEMORY:
            stops += 1
            must(kind == "dq_pilot" and stops == 1, "PGX_MEMORY_RECOVERY_EXHAUSTED")
        elif result == REJECT:
            must(kind in ("dq_pilot", "review"), "PGX_TERMINAL_VETO_OR_DIVERGENCE")
            rejected.append(slot)
        else:
            must(result == ADMIT, "PGX_TERMINAL_VETO_OR_DIVERGENCE")
            if kind == "review":
                selected[n] = previous
        previous = slot
        eligible = kind == "dq_pilot" and result == ADMIT


def review_approval(delivery, deadline):
    """Transfiere exclusivamente un permiso nativo aportado y fijado por custodia."""
    from hashlib import sha256

    from .append_jsonl_checkpoint import canonical_bytes
    from .pgx_supervisor_dispatch import expiry

    pin = delivery.get("review_approval_sha256")
    must(valid_sha(pin), "PGX_REVIEW_DIVERGENT")
    if "review_approval" not in delivery:
        return None  # Entrega anterior con el original ya depositado por el operador.
    grant = delivery["review_approval"]
    must(isinstance(grant, dict) and grant.keys() == {"contract_version", "operation_sha256", "plan_sha256",
         "expires_at", "mode", "maximum_launches", "approved"}
         and grant["contract_version"] == "atlas-dq53-operator-approval-v1"
         and grant["approved"] is True and grant["mode"] == "real"
         and type(grant["maximum_launches"]) is int and grant["maximum_launches"] == 1
         and valid_sha(grant["operation_sha256"]) and valid_sha(grant["plan_sha256"])
         and grant["plan_sha256"] == delivery["material"]["plan_sha256"]
         and expiry(grant["expires_at"]) <= deadline, "PGX_REVIEW_DIVERGENT")
    payload = canonical_bytes(grant) + b"\n"
    must(sha256(payload).hexdigest() == pin, "PGX_REVIEW_DIVERGENT")
    return payload


def review_input(delivery, history, fixed):
    from .development_review_authority import review_request

    generation = history[-1]
    op, released = generation["operation"], generation["terminal"]
    record, scope = delivery["record"], delivery["scope"]
    dq = record["terminal"]["telemetry"]["supervisor_terminal"]
    request = review_request(record, scope, fixed["dialogue_profile"])
    if purpose.CAMPAIGN:
        must(sha256(scope["description_initial"].encode()).hexdigest() == purpose.description_seal(fixed),
             "PGX_QUESTION_SCOPE_DIVERGENT")
    public = dict(round=int(op["slot_id"][-1]), question=scope["projection"]["main_question"], clarifications=[])
    observed = [row["terminal"]["output_sha256"] for row in history
                if row["operation"]["slot_id"].startswith("observer-q")]
    must(delivery["slot"] == op["slot_id"].replace("dq-", "review-") and op["slot_id"].startswith("dq-a")
         and request["session_id"] == op["session_id"] and request["authority_sha256"] == op["authorization_sha256"]
         and request["question_input_sha256"] == op["input_sha256"] and record["operation"]["round"]+1 == public["round"]
         and dq["terminal_sha256"] == released["native_terminal_sha256"]
         and dq["release_sha256"] == released["release_sha256"]
         and released["status"] == ADMIT and released["output_sha256"] == digest(public)
         and observed == [digest(turn) for turn in scope["previous_turns"]]
         and delivery["material"]["input_sha256"] == digest(request), "PGX_QUESTION_SCOPE_DIVERGENT")
    return request


def register_review(operations, issued, reservation, request, generation, custody_sha256):
    """Publica solo huellas para la consulta de estado. El texto sigue en custodia."""
    from .append_jsonl_checkpoint import canonical_bytes
    from .pgx_observer_dispatch import fixed_file
    from .pgx_supervisor_client import verify_terminal

    operation = issued["operation"]
    key = digest(request)
    verify_terminal(generation, generation["operation_sha256"])
    must(issued["dispatch"] is None and issued["material"]["profile"] == "independent-review"
         and operation["budget"] == REVIEW and reservation["issued_sha256"] == issued["sha256"]
         and generation["status"] == "SUCCEEDED" and "output_sha256" in generation
         and generation["sha256"] == request["question_receipt_sha256"]
         and operation["session_id"] == request["session_id"]
         and operation["authorization_sha256"] == request["authority_sha256"]
         and operation["input_sha256"] == key and valid_sha(custody_sha256),
         "PGX_REVIEW_DIVERGENT")
    descriptor = dict(contract=REVIEW_STATUS, request=request, generation_sha256=generation["operation_sha256"],
                      custody_sha256=custody_sha256, issued_sha256=issued["sha256"],
                      reservation_sha256=reservation["sha256"], plan_sha256=operation["native_plan_sha256"])
    fixed_file(operations / f"{key}.review.json", canonical_bytes(descriptor))
    return descriptor


def validate_review_status(descriptor, value, authority_sha256):
    """La identidad pública es la de la solicitud, nunca la de un despacho genérico."""
    from .development_review_authority import REQUEST
    from .pgx_supervisor_dispatch import valid_session

    hashes = {"generation_sha256", "custody_sha256", "issued_sha256", "reservation_sha256", "plan_sha256"}
    must(value["action"] == "status" and isinstance(descriptor, dict)
         and descriptor.keys() == hashes | {"contract", "request"}
         and descriptor["contract"] == REVIEW_STATUS and all(valid_sha(descriptor[k]) for k in hashes),
         "PGX_REVIEW_STATUS_ONLY")
    request = descriptor["request"]
    fields = {"authority_sha256", "profile_sha256", "question_input_sha256",
              "question_receipt_sha256", "scope_sha256"}
    must(isinstance(request, dict) and request.keys() == fields | {"contract", "session_id",
         "question_operation_id", "reviewer", "ground_truth_used", *purpose.FLAGS}
         and all(valid_sha(request[k]) for k in fields) and request["authority_sha256"] == authority_sha256
         and request["contract"] == REQUEST and request["reviewer"] == REVIEWER
         and request["session_id"] == value["session_id"] and valid_session(request["question_operation_id"])
         and request["ground_truth_used"] is False and all(request[k] == v and type(request[k]) is type(v)
             for k, v in purpose.FLAGS.items()) and digest(request) == value["operation_sha256"]
         and descriptor["generation_sha256"] != value["operation_sha256"], "PGX_REVIEW_DIVERGENT")
    return descriptor


def review_decision(verdict):
    """Clasificar el dictamen recuperado del supervisor con el mismo criterio en los dos roles."""
    from .dq_recovery_policy import admission_level

    detail, = verdict["interrogatives"]
    level, reasons = admission_level(verdict["checks"], physical_environment=detail["physical_environment"],
                                     single_question=True)
    if not detail["natural_spanish"]:
        level, reasons = "C", [*reasons, "natural_spanish"]
    must(level in ("A", "B", "C") and verdict["wall_seconds"] <= REVIEW["timeout_s"],
         "PGX_REVIEW_DIVERGENT")
    return level, reasons


def reviewed_evidence(client, delivery, history, fixed, *, reservation_sha256=None):
    """Solo acepta las salidas independientes que vuelven a leerse del supervisor."""
    from .development_review_authority import fetch

    request = review_input(delivery, history, fixed)
    if reservation_sha256 is not None:
        from .pgx_operational_registry import PendingEvidence
        from .pgx_supervisor_client import verify_terminal

        key, sid = digest(request), request["session_id"]
        final = client.call("status", session_id=sid, operation_sha256=key)
        if final == {"status": "PENDING", "operation_sha256": key}:
            raise PendingEvidence
        verify_terminal(final, key)
        must(final["reservation_sha256"] == reservation_sha256, "PGX_REVIEW_DIVERGENT")
        if final["status"] != "SUCCEEDED":
            # Un fallo liberado cierra la rama. El hash identifica el recibo de fallo,
            # pues no existe una salida de modelo ni se puede inventar un dictamen.
            dq = delivery["record"]["terminal"]["telemetry"]["supervisor_terminal"]
            must(final["status"] in {"FAILED", "STOPPED_MEMORY", "CANCELLED", "TIMED_OUT"}
                 and all(final[k] != dq[k] for k in ("operation_sha256", "terminal_sha256",
                                                     "release_sha256", "reservation_sha256"))
                 and client.call("status", session_id=sid, operation_sha256=dq["operation_sha256"]) == dq,
                 "PGX_REVIEW_DIVERGENT")
            return dict(status=VETO, output_sha256=final["sha256"],
                        validated_decision_sha256=digest({"veto": final["status"], "receipt": final["sha256"]}),
                        native_terminal_sha256=final["terminal_sha256"], release_sha256=final["release_sha256"])
    verdict = fetch(client, delivery["record"], delivery["scope"], fixed["dialogue_profile"])
    level, reasons = review_decision(verdict)
    proof = verdict["runtime"]["review"]
    must(reservation_sha256 is None or proof == final, "PGX_REVIEW_DIVERGENT")
    return dict(status=ADMIT if level in ("A", "B") else REJECT, output_sha256=digest(verdict),
                validated_decision_sha256=digest(dict(level=level, reasons=reasons)),
                native_terminal_sha256=proof["terminal_sha256"], release_sha256=proof["release_sha256"])
