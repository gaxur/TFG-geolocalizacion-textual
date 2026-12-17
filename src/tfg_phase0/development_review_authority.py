"""Verificación de dos cierres en la copia de desarrollo del ejecutor factorial.

Consulta estado y proyecta solo salidas liberadas. Este módulo no registra operaciones,
no concede autorizaciones y no ofrece un cliente predeterminado.
"""
from hashlib import sha256
import math
import os
from pathlib import Path
from uuid import UUID

from .development_dialogue_profile import REVIEWER, VERSION
from .pgx_supervisor_dispatch import bounded_file, decode, digest, valid_sha
from .pgx_supervisor_client import verify_terminal

REQUEST = "development-automatic-question-review-request/v1"
OUTPUT = "development-automatic-question-review-output/v1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def review_request(record, scope, profile):
    """La identidad depende de la pregunta liberada, el contexto y el perfil íntegros."""
    op = record["operation"]
    sid = op["session_id"]
    terminal = record["terminal"]
    telemetry = terminal["telemetry"]
    dq = telemetry["supervisor_terminal"]
    projection = scope["projection"]
    images = scope.get("images")
    require(isinstance(scope.get("description_initial"), str) and scope["description_initial"].strip()
            and isinstance(scope.get("previous_turns"), list) and isinstance(images, list) and len(images) <= 10
            and all(isinstance(row, dict) and isinstance(row.get("image_ref"), str) and row["image_ref"]
                    and valid_sha(row.get("sha256")) for row in images)
            and len({row["image_ref"] for row in images}) == len(images),
            "Contexto o referencias de imagen incompletos para el revisor")
    require(str(UUID(sid)) == sid and str(UUID(op["operation_id"])) == op["operation_id"]
            and valid_sha(profile) and valid_sha(telemetry["pgx_authority_sha256"])
            and op["stage"] == "question" and op["operation_id"] == scope["operation_id"]
            and type(op["round"]) is int and op["round"] == len(scope["previous_turns"])
            and 0 <= op["round"] < 3 and record["status"] == terminal["status"] == dq["status"] == "SUCCEEDED"
            and terminal["released"] is True and "output_sha256" in dq
            and all(terminal.get(name) == value for name, value in op.items()), "Pregunta sin liberación")
    verify_terminal(dq, dq["operation_sha256"])
    require(projection == {**{k: terminal["result"][k] for k in ("main_question","clarifications","panel_sha256")},
                           "native_terminal_sha256":dq["terminal_sha256"]}
            and not projection["clarifications"] and scope["round_sha256"] == digest(projection)
            and scope["reviewer"] == REVIEWER and scope["ground_truth_used"] is False
            and scope["admission_policy"] == VERSION, "Alcance de revisión divergente")
    return {"contract":REQUEST, "session_id":sid, "question_operation_id":op["operation_id"],
            "question_input_sha256":op["input_sha256"], "question_receipt_sha256":dq["sha256"],
            "authority_sha256":telemetry["pgx_authority_sha256"], "reviewer":REVIEWER,
            "profile_sha256":profile, "scope_sha256":digest(scope), "ground_truth_used":False,
            "development_only":True, "campaign_authorized":False}


def fetch(client, record, scope, profile):
    """Ni un dictamen local ni una huella declarada por el solicitante bastan."""
    from backend.atlas_api.dialogue_personal_question_review import make_receipt
    require(client is not None, "Falta el cliente autorizado de revisión")
    request = review_request(record, scope, profile)
    sid = request["session_id"]
    dq = record["terminal"]["telemetry"]["supervisor_terminal"]
    origin = client.call("status", session_id=sid, operation_sha256=dq["operation_sha256"])
    require(origin == dq, "El supervisor no reconoce la generación")
    operation = digest(request)
    receipt = client.call("status", session_id=sid, operation_sha256=operation)
    verify_terminal(receipt, operation)
    require(receipt["status"] == "SUCCEEDED" and "output_sha256" in receipt and
            all(receipt[key] != dq[key] for key in ("operation_sha256", "terminal_sha256",
                "release_sha256", "reservation_sha256", "output_sha256")), "Falta una segunda liberación independiente")
    result = client.read_released(receipt, session_id=sid, operation_sha256=operation)
    fixed = {"contract":OUTPUT, "session_id":sid, "operation_sha256":operation,
             "release_sha256":receipt["release_sha256"], "native_terminal_sha256":receipt["terminal_sha256"],
             "request":request, "ground_truth_used":False, "reviewer":REVIEWER}
    require(result.keys() == fixed.keys() | {"code","basis","wall_seconds"}
            and all(result[k] == value for k,value in fixed.items())
            and result["ground_truth_used"] is False and digest(result["request"]) == operation
            and result["code"] in {"A","B","R","P","G","H","F","L"}
            and isinstance(result["basis"],str) and 0 < len(result["basis"].strip()) <= 4096
            and type(result["wall_seconds"]) in (int,float) and math.isfinite(result["wall_seconds"])
            and result["wall_seconds"] >= 0, "Resultado de revisión divergente")
    proof = {"generation_sha256":dq["sha256"], "review":receipt,
             "authority_sha256":request["authority_sha256"], "profile_sha256":profile}
    return make_receipt(scope, result, proof, result["wall_seconds"])


def verify(client, record, scope, profile, receipt):
    trusted = fetch(client, record, scope, profile)
    require(digest(trusted) == digest(receipt), "El dictamen no coincide con la salida liberada")
    return digest(trusted["runtime"])


def publish_released_review(dispatcher, outbox, lease_root, work, ready, *, wall_seconds):
    """Proyección del productor de confianza. Solo lee una revisión ya terminada.

    El servicio proporciona sus propios directorios. La solicitud del runner no
    puede elegir rutas, modelo, respuesta, terminal ni ubicación del registro.
    """
    from .append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
    from .pgx_observer_dispatch import fixed_file
    from .pgx_reviewed_trajectory import REVIEW
    from .pgx_supervisor_dispatch import must
    from scripts.personal_review_worker import MODEL_REVISION, parse_decision

    request = ready["request"]
    key = digest(request)
    query = dict(action="status", operation_sha256=key, session_id=request["session_id"])
    descriptor = dispatcher.registry.get(query)
    must(ready.keys() == {"request", "budget", "issued_sha256", "reservation_sha256"}
         and ready["budget"] == REVIEW and descriptor["request"] == request
         and all(ready[k] == descriptor[k] for k in ("issued_sha256", "reservation_sha256")),
         "PGX_REVIEW_DIVERGENT")
    for path in (work, lease_root, outbox):
        info = path.lstat()
        must(path.resolve(strict=True) == path and path.is_dir() and info.st_uid == os.geteuid()
             and not info.st_mode & 0o022, "PGX_UNTRUSTED_ARTIFACT")
    must(not outbox.stat().st_mode & 0o027, "PGX_UNTRUSTED_OUTBOX")

    def local(path):
        must(path.resolve(strict=True) == path, "PGX_UNTRUSTED_ARTIFACT")
        return bounded_file(path, os.geteuid(), limit=1024**2)

    # Una sola operación privada por directorio. La sesión debe ser la de la solicitud.
    approval_raw = local(work / "approval.json")
    approval = decode(approval_raw)
    native = approval["operation_sha256"]
    must(valid_sha(native) and approval["plan_sha256"] == descriptor["plan_sha256"]
         and approval["contract_version"] == "atlas-dq53-operator-approval-v1"
         and approval["approved"] is True and type(approval["maximum_launches"]) is int
         and approval["maximum_launches"] == 1
         and approval["mode"] == "real", "PGX_REVIEW_DIVERGENT")
    state = work / "state" / native
    intent = decode(local(state / "intent.json"))
    decision = decode(local(state / "decision.json"))
    raw = local(lease_root / (native + ".release.json"))
    release = decode(raw)
    plan, post, terminal = intent["plan"], decision["postflight"], decision["terminal"]
    must(digest(plan) == descriptor["plan_sha256"] and plan["operation_sha256"] == native
         and plan["component"] == "personal_question_review" and plan["mode"] == "real"
         and plan["session_id"] == "dq-iterative-" + request["session_id"]
         and plan["configuration_sha256"] == digest(plan["files"])
         and plan["model_revision"] == MODEL_REVISION and plan["timeout_seconds"] == REVIEW["timeout_s"]
         and plan["review_request_sha256"] == request["scope_sha256"], "PGX_REVIEW_DIVERGENT")
    status = terminal["status"]
    must(release["terminal_sha256"] == digest(terminal)
         and status in {"SUCCEEDED", "FAILED", "STOPPED_MEMORY", "TIMED_OUT"}
         and release["postflight_sha256"] == terminal["postflight_sha256"] == digest(post)
         and release["lease"] == intent["lease"]
         and release["lease"]["authorization_sha256"] == sha256(approval_raw).hexdigest()
         and native == terminal["operation_sha256"] == post["lease_operation_sha256"] == release["lease"]["operation_sha256"]
         and post["policy_sha256"] == plan["policy_sha256"] and post["cuda_pids"] == []
         and all(post[k] is True for k in ("resource_release_verified", "exclusive_lease_verified",
                                         "worker_close_verified"))
         and release["cgroup_state"] == post["dq_post_exit"]["cgroup_state"] == "removed"
         and post["timed_out"] is (status == "TIMED_OUT") and post["process"]["running"] is False
         and post["process"]["execution_id"] == release["execution_id"], "PGX_RELEASE_UNVERIFIED")
    body = dict(status=status, operation_sha256=key, reservation_sha256=ready["reservation_sha256"],
                terminal_sha256=digest(terminal), release_sha256=sha256(raw).hexdigest())
    result = terminal["result"]
    target = outbox / (key + ".json")
    if status == "SUCCEEDED":
        must(post["policy_compliant"] is True and post["process"]["exit_code"] == 0
             and post["process"]["oom_killed"] is False, "PGX_RELEASE_UNVERIFIED")
        code, basis = parse_decision(result["raw"], plan["image_refs"])
        must(result["reviewer"] == REVIEWER and (code, basis) == (result["code"], result["basis"])
             and type(wall_seconds) in (float, int) and type(result["seconds"]) in (float, int)
             and 0 <= result["seconds"] <= wall_seconds <= REVIEW["timeout_s"], "PGX_REVIEW_DIVERGENT")
        projection = dict(contract=OUTPUT, session_id=request["session_id"], operation_sha256=key,
                          release_sha256=body["release_sha256"], native_terminal_sha256=digest(terminal),
                          request=request, ground_truth_used=False, reviewer=REVIEWER, code=code, basis=basis,
                          wall_seconds=wall_seconds)
        payload = canonical_bytes(projection)
        body["output_sha256"] = sha256(payload).hexdigest()
    else:
        must(result is None, "PGX_REVIEW_DIVERGENT")
    receipt = {**body, "sha256": digest(body)}
    with checkpoint_writer_lock(dispatcher.state / (key + ".review")):
        before = dispatcher.handle(query)
        must(before["status"] == "PENDING" or before == receipt, "PGX_REVIEW_DIVERGENT")
        if status == "SUCCEEDED":
            fixed_file(target, payload)
        else:
            must(not os.path.lexists(target), "PGX_REVIEW_DIVERGENT")
        fixed_file(dispatcher.state / (key + ".terminal.json"), canonical_bytes(receipt))
        require(dispatcher.handle(query) == receipt, "Cierre de revisión divergente")
    return receipt


def verify_rejected_dispatch(port, record):
    """Releer el cierre de DQ sin publicar, recuperar ni reservar una operación."""
    from backend.atlas_api.dialogue_workers import StagePending, StageStopped

    op, terminal = record["operation"], record["terminal"]
    telemetry = terminal["telemetry"]
    receipt = telemetry["supervisor_terminal"]
    require(port is not None and op["stage"] == "question" and terminal["released"] is True
            and record["status"] == terminal["status"] == receipt["status"] == "INVALID_QUESTION"
            and receipt["question_issue"] == telemetry["question_issue"], "Falta el rechazo protegido de DQ")
    try:
        ticket = port._ticket(op)
    except (StagePending, StageStopped) as error:
        raise ValueError("Falta el permiso original de la pregunta rechazada") from error
    require(ticket["operation"] == op and ticket["authority_sha256"] == telemetry["pgx_authority_sha256"],
            "La pregunta rechazada corresponde a otro permiso")
    key = ticket["operation_sha256"]
    verify_terminal(receipt, key)
    require(port.client.call("status", session_id=op["session_id"], operation_sha256=key) == receipt,
            "El supervisor no reconoce el rechazo de la pregunta")
    return key


def audit_completed(store, state):
    """Revalida los recibos originales al reanudar, también en prefijos heredados."""
    if state["status"] != "completed" or not state["interactive_modules"]["dialogue"]:
        return
    original = state
    if origin := state.get("prefix_reuse"):
        original = store.load(origin["base_session_id"])
        require(original["turns"] == state["turns"] and original["status"] == "completed" and
                original["dialogue_profile_sha256"] == state["dialogue_profile_sha256"],
                "La fuente no tiene el mismo historial o perfil")
    from .development_trajectory_receipts import account
    events = account(original)
    client = getattr(store, "development_review_client", None)
    old = [a["attempt"] for items in original.get("question_recoveries",{}).values() for a in items]
    seen, admitted, rejected = set(), set(), set()
    for record in [*original["workers"],*old]:
        if record["operation"]["stage"] != "question":
            continue
        op = record["operation"]
        review = record.get("question_review",{})
        if "receipt_sha256" not in review:
            # Una repetición vetada antes del modelo no consume una reserva de revisión.
            require(record in old and review.get("status") != "ACCEPTED", "Falta el recibo de una pregunta")
            protected = getattr(store.workers, "protected_dispatch", False)
            if record["status"] == "INVALID_QUESTION" and (
                    protected or "pgx_authority_sha256" in record["terminal"].get("telemetry", {})):
                require(protected, "Falta el puerto de preguntas bajo supervisión")
                key = verify_rejected_dispatch(store.workers.ports.get("question"), record)
                require(key not in rejected, "El mismo rechazo de DQ ocupa dos intentos")
                rejected.add(key)
            continue
        key = op["operation_id"]
        require(key not in seen and str(UUID(key)) == key and op["session_id"] == original["id"],
                "Revisión duplicada o ajena")
        seen.add(key)
        folder = Path(store.workers.root) / key
        require(folder.resolve(strict=True) == folder, "Directorio de revisión divergente")
        scope = decode(bounded_file(folder / "question-review.request.json", os.geteuid()))
        blob = bounded_file(folder / "question-review.json", os.geteuid())
        require(sha256(blob).hexdigest() == review["receipt_sha256"], "Dictamen alterado tras su consumo")
        proof = verify(client, record, scope, original["dialogue_profile_sha256"], decode(blob))
        require(proof == review["release_pair_sha256"], "Par de liberaciones obsoleto")
        from backend.atlas_api.dialogue_sessions import flexible_review_verdict
        level, reasons = flexible_review_verdict(scope, decode(blob))
        require(record["question_admission"] == {"level":level, "reasons":reasons}
                and review["status"] == ("REJECTED" if reasons else "ACCEPTED"), "Admisión alterada")
        if not reasons:
            index = op["round"]
            require(index not in admitted and record not in old
                    and original["turns"][index]["question"] == scope["projection"]["main_question"],
                    "Pregunta admitida ajena al historial")
            admitted.add(index)
    require(admitted == set(range(len(original["turns"]))), "Falta una admisión liberada")
    return events
