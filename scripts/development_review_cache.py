"""Revisión personal de desarrollo por equivalencia exacta de entradas.

La fuente es un dictamen nativo liberado. No se copian concesiones ni se
crea un terminal de inferencia. Las proyecciones no pueden ser fuentes.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID

from src.tfg_phase0.dialogue_text_blocks import digest

VERSION = "personal-review-development-exact-v1"
POLICY = "dq-flexible-admission-v11-variable-panel"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse(path):
    return json.loads(path.read_bytes())


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def key_for(scope, *, worker, panel, dialogue, assets, model, image, policy):
    """Solo las identidades de transporte son locales a cada expediente."""
    from scripts.personal_review_worker import IDENTITY
    projection = scope["projection"]
    require(scope["contract_version"] == "dq-flexible-directed-question-review-v1"
            and scope["reviewer"] == IDENTITY and scope["admission_policy"] == POLICY
            and scope["ground_truth_used"] is False
            and projection["contract_version"] == "dq-pilot-flexible-round-v1"
            and projection["clarifications"] == [] and projection["public_question"] == projection["main_question"]
            and scope["round_sha256"] == digest(projection)
            and str(UUID(scope["operation_id"])) == scope["operation_id"]
            and projection["request_id"] and re.fullmatch("[a-f0-9]{64}", projection["request_sha256"]),
            "Revisión personal fuera del contrato de desarrollo")
    request = {k: v for k, v in scope.items() if k not in ("operation_id", "round_sha256", "projection")}
    request["projection"] = {k: v for k, v in projection.items() if k not in ("request_id", "request_sha256")}
    require(not {"worker", "panel", "dialogue"}.intersection(assets), "Colisión de activos")
    files = dict(assets, worker=worker, panel=panel, dialogue=dialogue)
    require(files and all(re.fullmatch("[0-9a-f]{64}", value) for value in files.values()),
            "Huellas incompletas del revisor")
    return digest({"contract": VERSION, "request": request, "files": files, "model": model,
                   "image": image, "policy": policy})


def from_plan(scope, plan):
    files = dict(plan["files"])
    return key_for(scope, worker=files.pop("worker"), panel=files.pop("panel"), dialogue=files.pop("dialogue"),
                   assets=files, model=plan["model_revision"], image=plan["image_id"], policy=plan["policy_sha256"])


def verify_entry(entry, lease_root, make_receipt):
    """Revalida procedencia y liberación desde el registro original en cada uso."""
    from scripts.personal_review_runtime import build_plan
    from scripts.personal_review_worker import IDENTITY
    scope, receipt = entry["scope"], entry["receipt"]
    intent, decision = entry["intent"], entry["decision"]
    plan, terminal, post = intent["plan"], decision["terminal"], decision["postflight"]
    key = terminal["operation_sha256"]
    require(re.fullmatch("[a-f0-9]{64}", key) and key == plan["operation_sha256"], "Clave de revisión inválida")
    path = lease_root / (key + ".release.json")
    raw = path.read_bytes()
    release = json.loads(raw)
    proof = {"operation_sha256": key, "release_sha256": sha256(raw).hexdigest()}
    require(set(receipt["runtime"]) == set(proof) and receipt["runtime"] == proof,
            "Se necesita una liberación nativa directa")
    expected = {field: plan[field] for field in (
        "session_id", "operation_id", "component", "mode", "review_request_sha256", "model_revision",
        "configuration_sha256", "policy_sha256", "image_refs")}
    require(entry["session"] == plan["session_id"] and plan["component"] == "personal_question_review"
            and plan["mode"] == "real" and plan["image_refs"] == [x["image_ref"] for x in scope["images"]]
            and plan["review_request_sha256"] == digest(scope) and plan["configuration_sha256"] == digest(plan["files"])
            and plan == build_plan(expected, files=plan["files"], image_id=plan["image_id"]),
            "La decisión no procede de la solicitud sellada")
    require(release["terminal_sha256"] == digest(terminal) and terminal["status"] == "SUCCEEDED"
            and terminal["postflight_sha256"] == digest(post) and post["lease_operation_sha256"] == key
            and post["policy_sha256"] == plan["policy_sha256"]
            and post["resource_release_verified"] is True and post["worker_close_verified"] is True
            and post["policy_compliant"] is True and post["exclusive_lease_verified"] is True
            and post["cuda_pids"] == [] and post["timed_out"] is False
            and release["cgroup_state"] == post["dq_post_exit"]["cgroup_state"] == "removed"
            and release["lease"] == intent["lease"] and release["lease"]["operation_sha256"] == key
            and terminal["result"]["reviewer"] == IDENTITY
            and receipt == make_receipt(scope, terminal["result"], proof, receipt["wall_seconds"]),
            "El dictamen no coincide con su liberación")
    return from_plan(scope, plan)


def add_case(index, case, lease_root, make_receipt):
    """Indexa únicamente expedientes personales finalizados fuera de campaña."""
    auth = parse(case / "scope.json")
    permit = parse(case.parent / "permiso-personal.json")
    slot, = auth["slots"]
    session = slot["id"]
    require(str(UUID(session)) == session == permit["start"]["id"] and slot["modules"]["dialogue"] is True
            and all(obj["campaign_authorized"] is False and obj["ground_truth_used"] is False
                    for obj in (auth, permit)), "Expediente ajeno al desarrollo")
    state = parse(case / "expanded/sessions" / f"{session}.json")
    require(state["status"] == "completed" and state["id"] == session, "Sesión incompleta")
    rows = [*state["workers"], *(row["attempt"] for rec in state["question_recoveries"].values() for row in rec)]
    accepted = {r["operation"]["operation_id"]: r.get("question_review", {}).get("receipt_sha256")
                for r in rows if r["operation"]["stage"] == "question"}
    for path in sorted(case.glob("expanded/operations/*/question-review.json")):
        scope, receipt = parse(path.with_name("question-review.request.json")), parse(path)
        proof = receipt["runtime"]
        if "projection" in proof:
            continue
        require(scope["operation_id"] == path.parent.name and accepted.get(path.parent.name) == fingerprint(path),
                "Revisión sin vínculo al estado final")
        operation = proof["operation_sha256"]
        require(re.fullmatch("[a-f0-9]{64}", operation), "Operación de origen inválida")
        state_dir = path.parent / "revision-local/state" / operation
        entry = dict(session=session, scope=scope, receipt=receipt, intent=parse(state_dir / "intent.json"),
                     decision=parse(state_dir / "decision.json"))
        measured = entry["intent"]["plan"]["files"]
        require(measured["worker"] == auth["personal_question_reviewer"]["worker_sha256"]
                == fingerprint(case / "personal_review_worker.py"), "Worker de origen distinto del autorizado")
        for field, name in (("dialogue", "dialogue.json"), ("panel", "panel.jpg")):
            require(measured[field] == fingerprint(path.parent / "revision-local/input" / name),
                    "Entrada de revisión alterada")
        key = verify_entry(entry, lease_root, make_receipt)
        if key in index:
            previous = index[key]["decision"]["terminal"]["result"]
            omit_time = lambda d: {k: v for k, v in d.items() if k != "seconds"}
            require(omit_time(previous) == omit_time(entry["decision"]["terminal"]["result"]),
                    "La misma entrada produjo dictámenes incompatibles")
        else:
            index[key] = entry


def lookup(index, scope, *, work, worker, lease_root, make_receipt, assets, model, image, policy):
    """Cada coincidencia aporta procedencia explícita. Un fallo de identidad no autoriza inferencia."""
    key = key_for(scope, worker=fingerprint(worker), panel=fingerprint(work / "input/panel.jpg"),
                  dialogue=fingerprint(work / "input/dialogue.json"), assets=assets, model=model, image=image,
                  policy=policy)
    if key not in index:
        return None
    entry = index[key]
    require(verify_entry(entry, lease_root, make_receipt) == key, "Índice y dictamen incompatibles")
    require(scope["operation_id"] != entry["scope"]["operation_id"], "Usar la reanudación del expediente original")
    origin = entry["receipt"]["runtime"]
    proof = {"projection": VERSION, "match_sha256": key, "entry_sha256": digest(entry),
             "source_review_operation": origin["operation_sha256"], "source_release_sha256": origin["release_sha256"],
             "source_session": entry["session"], "source_request_sha256": digest(entry["scope"])}
    return entry["decision"]["terminal"]["result"], proof


def project_review(case, session, scope, work, make_receipt):
    """Cotejo dentro del controlador aislado, después de verificar la nueva salida DQ."""
    from scripts.personal_review_runtime import verified_assets, model_directory, custody, MODEL_REVISION, IMAGE, StageLease

    auth = parse(case / "scope.json")
    slot, = auth["slots"]
    origin = auth["development_review_cache"]
    require(auth["ground_truth_used"] is False and auth["campaign_authorized"] is False
            and slot["id"] == session and slot["modules"]["dialogue"] is True
            and work == case / "expanded/operations" / scope["operation_id"] / "revision-local",
            "El expediente no autoriza la proyección")
    index_file = case / "review-cache.json"
    worker = case / "personal_review_worker.py"
    raw = index_file.read_bytes()
    require(origin["path"] == str(index_file) and sha256(raw).hexdigest() == origin["sha256"]
            and fingerprint(worker) == auth["personal_question_reviewer"]["worker_sha256"],
            "Índice o revisor ajeno a la configuración autorizada")
    index = json.loads(raw)
    require(index["contract"] == VERSION and index["development_only"] is True
            and index["ground_truth_used"] is False and index["campaign_authorized"] is False,
            "Índice ajeno al desarrollo")
    # Una fuente construida con otro revisor nunca es elegible.
    if not any(item["intent"]["plan"]["files"]["worker"] == fingerprint(worker)
               for item in index["entries"].values()):
        return None
    hit = lookup(index["entries"], scope, work=work, worker=worker, lease_root=StageLease.for_host().root,
                 make_receipt=make_receipt, assets=verified_assets(model_directory()), model=MODEL_REVISION,
                 image=IMAGE, policy=custody.POLICY_SHA256)
    if hit:
        require(hit[1]["source_session"] != session, "Usar la revisión de la sesión en curso")
        hit[1]["index_sha256"] = origin["sha256"]
        hit[1]["target_request_sha256"] = digest(scope)
    return hit
