"""Entradas del emisor para la sesión exterior protegida de desarrollo.

Custodia comprueba el panel y el cierre. El operador prepara DQ y revisión en su
directorio. Ninguno de estos documentos es un permiso de despacho por sí solo.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
from src.tfg_phase0.development_dialogue_profile import BUDGET, VERSION, verify_session
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_operational_registry import MOUNT_LIMIT, PendingEvidence
from src.tfg_phase0.pgx_reviewed_trajectory import ADMIT, REVIEW
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, expiry, must, valid_session, valid_sha
from src.tfg_phase0.pgx_trajectory_scope import CONTROL_CONTRACT, CONTROL_MODULES, child

PANEL = "PGX_PANEL_DIVERGENT"
END = "PGX_HANDOFF_DIVERGENT"
DQ = "PGX_QUESTION_SCOPE_DIVERGENT"
REVIEW_ERROR = "PGX_REVIEW_DIVERGENT"


def put(path, body, *, limit=65536):
    fixed_file(path, canonical_bytes(body) + b"\n", limit=limit)


def signed(body):
    return {**body, "sha256": digest(body)}


def private_file(path, owner, limit=MOUNT_LIMIT):
    try:
        must(path.is_absolute() and ".." not in path.parts and path.resolve(strict=True) == path
             and path.parent.stat().st_uid == owner and not path.parent.stat().st_mode & 0o077,
             "PGX_UNTRUSTED_ARTIFACT")
        return bounded_file(path, owner, limit=limit)
    except FileNotFoundError:
        raise PendingEvidence from None


def checkpoint(runner, ledger):
    sid = ledger.document["session_id"]
    must(valid_session(sid), "PGX_INVALID_SESSION")
    raw = private_file(Path(runner["sessions"]) / (sid + ".json"), runner["runner_uid"], 32 * 1024**2)
    state = decode(raw)
    fixed = ledger.document["fixed_inputs"]
    verify_session(state, seal=fixed["dialogue_profile"])
    control = ledger.document["contract"] == CONTROL_CONTRACT
    modules = (CONTROL_MODULES[ledger.document["variant"]] if control else
               dict(dialogue=True, osm=False, vlm=False))
    must(state["id"] == sid and state["source"] == "supervised" and state["mode"] == "witness"
         and digest(runner["assets"]) == fixed["native_assets"]
         and digest(state["interactive_modules"]) == digest(modules),
         "PGX_PROFILE_DISABLED")
    return state


def checked_panel(state, history, index):
    """El único origen del panel es el Top-10 de la recuperación liberada."""
    from backend.atlas_api.dialogue_sessions import DialogueSessions

    if len(state["panels"]) <= index:
        must(state["status"] not in {"stopped", "cancelled", "completed"}, PANEL)
        raise PendingEvidence
    previous = state["rankings"][index]
    ranking = previous["ranking"]
    parent, = [r["terminal"] for r in history if r["operation"]["slot_id"] == f"ct2l-e{index}"]
    worker, = [r for r in state["workers"] if r["operation"]["stage"] == "panel"
               and r["operation"]["round"] == index]
    op, terminal = worker["operation"], worker["terminal"]
    panel = terminal["result"]
    payload = dict(gallery_id=ranking["gallery_id"], session_id=state["id"], round=index,
                   ranking_sha256=digest(ranking), candidates=ranking["results"][:10],
                   visual_profile="B_adaptive", minimum_images=0, visual_token_budget=BUDGET)
    must(parent["status"] == ADMIT and parent["output_sha256"] == digest(previous)
         and op["session_id"] == state["id"] and op["input_sha256"] == digest(payload)
         and op["source"] == "supervised" and valid_session(op["operation_id"])
         and all(terminal[k] == v for k,v in op.items()) and terminal["released"] is True
         and worker["status"] == terminal["status"] == "SUCCEEDED"
         and panel["ranking_sha256"] == payload["ranking_sha256"]
         and state["panels"][index] == dict(panel, round=index), PANEL)
    DialogueSessions.validate_panel(panel, payload["candidates"], "supervised", profile="B_adaptive", minimum=0)
    return payload, terminal


def panel_images(runner, panel, inbox, slot):
    """Solo exporta al operador los JPEG cotejados con el conjunto cerrado y el acta exterior."""
    media = Path(panel["media_directory"])
    root = Path(runner["sessions"]).parent / "operations" / "panels"
    must(media.parent == root and valid_sha(media.name), PANEL)
    allowed = runner["assets"]["views"]
    seen = set()
    for row in panel["images"]:
        name = f"I{row['rank']}.jpg"
        pin = row["sha256"]
        must(row["source"] == "mapillary" and row["logical_path"] == name and type(row["rank"]) is int
             and 1 <= row["rank"] <= 10 and valid_sha(pin) and pin not in seen
             and allowed.get(pin) == row["source_sha256"], PANEL)
        raw = private_file(media / name, runner["runner_uid"], 2**21)
        must(sha256(raw).hexdigest() == pin and len(raw) == row["size_bytes"], PANEL)
        fixed_file(inbox / f"{slot}.{name}", raw, limit=2**21)
        seen.add(pin)


def verify_transfer(state, *, dialogue):
    """Contrasta lo que recibirá el refinador con las entradas ya liberadas."""
    handoff = state["refinement_handoff"]
    origin, result = handoff["provenance"], handoff["refinement_result"]
    stages, turns = state["rankings"], state["turns"]
    latest = stages[-1]
    must(origin["session_id"] == state["id"] and origin["ground_truth_used"] is False
         and origin["dialogue_enabled"] is dialogue
         and origin["stop_code"] == ("MAX_ROUNDS" if dialogue else "DIALOGUE_DISABLED")
         and origin["catalog_size"] == 1671 and origin["reserve_size"] == 50
         and origin["gallery_id"] == latest["ranking"]["gallery_id"]
         and result["original_description"] == state["description"]
         and result["final_stage"] == ("E3" if dialogue else "E0")
         and result["human_questions"] == [t["question"] for t in turns]
         and result["human_answers"] == [t["answer"] for t in turns]
         and all(t["clarifications"] == [] for t in turns)
         and result["cartographic_description"] == latest["query"]["text"]
         and digest(result["reviewed_text_blocks"]) == digest(state["text_state"]) == latest["query"]["state_sha256"]
         and result["reserve_top_n"] == [row["candidate_id"] for row in latest["reserve"]], END)
    for name, stage in (("original_ct2l_ranking", stages[0]), ("last_valid_ranking", latest)):
        native = dict(stage["ranking"]["native_ranking"])
        native["results"] = native.pop("ranking")
        must(native["ground_truth_used"] is False and digest(result[name]) == digest(native), END)


def completed_handoff(state, history):
    """Rechaza un cierre anticipado incluso si hay un Top-10 de diagnóstico."""
    if state["status"] != "completed":
        must(state["status"] not in {"stopped", "cancelled"}, END)
        raise PendingEvidence
    outcomes = {r["operation"]["slot_id"]: r["terminal"] for r in history}
    must(state["stop_code"] == "MAX_ROUNDS" and state["round"] == len(state["turns"]) == 3
         and len(state["queries"]) == len(state["rankings"]) == 4 and len(state["panels"]) == 3
         and state["reserve_size"] == 50 and "dialogue_continuation" not in state
         and "prefix_reuse" not in state, END)
    for k, stage in enumerate(state["rankings"]):
        for slot, pin in ((f"ct2l-e{k}", digest(stage)), (f"qwen-e{k}", state["queries"][k]["state_sha256"])):
            must(outcomes[slot]["status"] == ADMIT and outcomes[slot]["output_sha256"] == pin, END)
        must(stage["query"] == state["queries"][k] and stage["round"] == k, END)
        if k:
            turn = state["turns"][k-1]
            observer = outcomes[f"observer-q{k}"]
            panel = dict(state["panels"][k-1])
            released = outcomes[f"panel-q{k}"]
            must(turn["round"] == k and observer["status"] == ADMIT and observer["output_sha256"] == digest(turn)
                 and panel.pop("round") == k-1 and released["status"] == ADMIT
                 and released["output_sha256"] == digest(panel), END)
    verify_transfer(state, dialogue=True)
    last = state["rankings"][-1]
    reserve = last["reserve"]
    ids = [row["candidate_id"] for row in reserve]
    final = state["final_ranking"]
    must(len(set(ids)) == len(ids) == 50 and last["ranking"]["candidate_count"] == 1671
         and reserve == last["ranking"]["results"][:50] and final["round"] == 3 and final["final"] is True
         and state["refinement"]["visible_top10"] == ids[:10]
         and digest(final["results"]) == digest([dict(row, ct2l_rank=row["rank"]) for row in reserve[:10]])
         and final["text"] == last["query"]["text"] and final["gallery_id"] == last["ranking"]["gallery_id"], END)
    return dict(session_id=state["id"], top50=reserve, top10=final["results"],
                refinement_sha256=digest(state["refinement_handoff"]), turns_sha256=digest(state["turns"]))


def control_handoff(state, history, variant):
    """V01 entrega la salida final. Los otros tres brazos solo entregan la reserva E0 al refinador."""
    modules = CONTROL_MODULES[variant]
    must(digest(state["interactive_modules"]) == digest(modules) and not state["turns"] and not state["panels"]
         and "prefix_reuse" not in state and "dialogue_continuation" not in state and state["round"] == 0
         and state["status"] not in {"cancelled", "stopped"}, END)
    if "refinement_handoff" not in state:
        must(state["status"] != "completed", END)
        raise PendingEvidence
    handoff = state["refinement_handoff"]
    must(len(history) == len(state["queries"]) + 1 == len(state["rankings"]) + 1 == 2
         and state["reserve_size"] == 50, END)
    verify_transfer(state, dialogue=False)
    latest = state["rankings"][0]
    q, retrieval = history
    reserve = latest["reserve"]
    ids = [row["candidate_id"] for row in reserve]
    must(q["operation"]["slot_id"] == "qwen-e0" and retrieval["operation"]["slot_id"] == "ct2l-e0"
         and q["terminal"]["status"] == retrieval["terminal"]["status"] == ADMIT
         and q["terminal"]["output_sha256"] == digest(state["text_state"]) == state["queries"][0]["state_sha256"]
         and digest(latest) == retrieval["terminal"]["output_sha256"] and latest["round"] == 0
         and latest["query"] == state["queries"][0] and latest["ranking"]["candidate_count"] == 1671
         and reserve == latest["ranking"]["results"][:50] and len(set(ids)) == len(ids) == 50, END)
    output = dict(session_id=state["id"], variant=variant, top50=reserve, refinement_sha256=digest(handoff))
    if variant == "V01":
        if state["status"] != "completed":
            raise PendingEvidence
        final = state["final_ranking"]
        must(state["stop_code"] == "DIALOGUE_DISABLED" and final["round"] == 0 and final["final"] is True
             and state["refinement"]["visible_top10"] == ids[:10]
             and digest(final["results"]) == digest([dict(row, ct2l_rank=row["rank"]) for row in reserve[:10]])
             and final["text"] == latest["query"]["text"] and final["gallery_id"] == latest["ranking"]["gallery_id"], END)
        output["top10"] = final["results"]
    else:
        if state["status"] != "awaiting_authorization":
            must(state["status"] != "completed", END)
            raise PendingEvidence
        scope = state["workers"][-1]["approval_scope"]
        op = scope["operation"]
        must(op["session_id"] == state["id"] and op["round"] == 0
             and op["stage"] == ("osm" if modules["osm"] else "vlm")
             and scope["handoff_sha256"] == output["refinement_sha256"], END)
        output["pending_refinement"] = op["stage"]
    return output


def cpu_entry(stage, history, ledger, runner, inbox):
    """Sella la lectura reproducible de pasos CPU ya persistidos por UID 994."""
    state = checkpoint(runner, ledger)
    slot = stage["id"]
    if stage["kind"] == "panel":
        payload, terminal = checked_panel(state, history, int(slot[-1])-1)
        output = terminal["result"]
        panel_images(runner, output, inbox, slot)
        source = digest(terminal)
    else:
        must(slot == "handoff" and stage["kind"] == "handoff", END)
        if ledger.document["contract"] == CONTROL_CONTRACT:
            output = control_handoff(state, history, ledger.document["variant"])
            source = digest(output)
        else:
            output = completed_handoff(state, history)
            source = digest({"stop": state["stop_code"], "final": state["final_ranking"], "refinement": state["refinement"]})
        payload = state["refinement_handoff"]
    plan = dict(slot=slot, worker_uid=runner["runner_uid"], profile=ledger.document["fixed_inputs"]["dialogue_profile"],
                input_sha256=digest(payload), budget=ledger.document["operation_types"][stage["kind"]])
    material = dict(profile=ledger.profiles[stage["kind"]][0], input_sha256=digest(payload), plan_sha256=digest(plan))
    body = dict(slot=slot, permission_sha256=digest(ledger.approval), history_sha256=digest(history),
                material=material, output_sha256=digest(output), source_sha256=source)
    return signed(body), output


def finish_cpu(issued, reserved, delivery, stage, history, ledger, runner, inbox):
    slot = stage["id"]
    try:
        ready = decode(bounded_file(inbox / f"{slot}.ready.json", os.geteuid()))
    except FileNotFoundError:
        raise PendingEvidence from None
    current, output = cpu_entry(stage, history, ledger, runner, inbox)
    must(current == delivery and issued["material"] == current["material"]
         and ready == dict(reservation_sha256=reserved["sha256"], issued_sha256=issued["sha256"])
         and reserved["issued_sha256"] == issued["sha256"], "PGX_DERIVATION_RELEASE_UNVERIFIED")
    if slot == "handoff":
        target = "e0.json" if "pending_refinement" in output else "top10.json"
        put(ledger.state / target, output, limit=MOUNT_LIMIT)
    # Estas dos huellas son del paso CPU. Nunca se presentan como una liberación CUDA.
    release = dict(contract="atlas-cpu-publication/v1", slot=slot, source_sha256=current["source_sha256"],
                   output_sha256=current["output_sha256"], reservation_sha256=reserved["sha256"])
    put(ledger.state / f"{slot}.cpu.json", release)
    return dict(status=ADMIT, output_sha256=digest(output), native_terminal_sha256=current["source_sha256"],
                release_sha256=digest(release), validated_decision_sha256=digest([current, ready, release])), None


def stage_proposal(stage, history, ledger, runner, inbox, mounts, work_root):
    """Publicación en dos fases. El productor no elige el permiso ni los padres."""
    from scripts.pgx_native_dq import expected_plan
    from scripts.pgx_publish_reserved_operation import check_question_packet

    state = checkpoint(runner, ledger)
    slot, uid = stage["id"], runner["runner_uid"]
    index = int(slot[-1]) - 1
    permission = digest(ledger.approval)
    if state["status"] != "awaiting_authorization":
        must(state["status"] not in {"stopped", "cancelled", "completed"}, DQ)
        raise PendingEvidence
    row = state["workers"][-1]
    op = row["operation"]
    must(valid_session(op["operation_id"]) and op["round"] == state["round"] == index
         and op["stage"] == "question" and op["session_id"] == state["id"]
         and op["source"] == "supervised" and row["approval_scope"] == {
             "contract":"atlas-pgx-protected-dispatch-request/v1", "authority_sha256":permission, "operation":op}
         and slot == f"dq-a{1+len(state.get('question_recoveries',{}).get(str(index),[]))}-q{index+1}", DQ)
    capture = decode(private_file(Path(runner["requests"]) / (op["operation_id"]+".json"), uid))
    payload = capture["payload"]
    _, panel = checked_panel(state, history, index)
    must(capture == dict(operation=op, authority_sha256=permission, payload=payload)
         and digest(payload) == op["input_sha256"] and payload["panel"] == panel["result"]
         and payload["question_recovery"]["version"] == VERSION
         and payload["ranking"] == state["rankings"][index]["ranking"]
         and payload["history"] == state["turns"] and payload["original"] == state["description"]
         and payload["accumulated_description"] == state["queries"][index]["text"], DQ)
    spec = dict(slot=slot, permission_sha256=permission, history_sha256=digest(history), capture=capture,
                runtime=runner["assets"]["dq_runtime"], configuration_sha256=mounts.configuration_sha256)
    put(inbox / f"{slot}.prepare.json", signed(spec), limit=MOUNT_LIMIT)
    proposal = decode(private_file(work_root / slot / "proposal.json", mounts.packet_uid))
    key = proposal["operation_sha256"]
    must(valid_sha(key) and proposal["source_sha256"] == digest(spec), DQ)
    package = decode(private_file(mounts.packets / key / "pending.json", mounts.packet_uid))
    expected, plan = package["expected"], package["plan"]
    must(digest(expected) == key and digest(plan) == proposal["plan_sha256"]
         and plan == expected_plan(expected, files=plan["files"], image_id=None)
         and plan["files"]["dq_supervised_close"] == mounts.settings["profiles"]["dq-question"]["entry_sha256"]
         and expected["operation_id"] == op["operation_id"] and expected["mode"] == "real"
         and expected["ground_truth_used"] is False, DQ)
    check_question_packet(state, capture, op, expected, history, slot=slot, permission=permission,
                          profile=ledger.document["fixed_inputs"]["dialogue_profile"])
    body = dict(slot=slot, permission_sha256=permission, history_sha256=digest(history),
                profile="dq-question", envelope=op, configuration_sha256=mounts.configuration_sha256,
                native_operation_sha256=key, plan_sha256=digest(plan))
    put(inbox / f"{slot}.native.json", signed(body))


def review_data(record, scope, profile, inbox, slot, owner):
    """El clasificador recibe únicamente el diálogo y las vistas de la pregunta."""
    from PIL import Image, ImageDraw, ImageOps
    from backend.atlas_api.dialogue_personal_question_review import project_dialogue
    from src.tfg_phase0.development_review_authority import review_request

    request = review_request(record, scope, profile)
    context = dict(description=scope["description_initial"], turns=scope["previous_turns"])
    dialogue = project_dialogue(scope, context)
    refs = dialogue["image_refs"]
    must(refs == [f"I{i}" for i in range(1,11) if f"I{i}" in refs], REVIEW_ERROR)
    sheet = Image.new("RGB", (1400,530), "#f4f3ef")
    labels = ImageDraw.Draw(sheet)
    for position, row in enumerate(scope["images"]):
        name = row["image_ref"] + ".jpg"
        must(row["logical_path"] == name, REVIEW_ERROR)
        raw = bounded_file(inbox / f"panel-q{slot[-1]}.{name}", owner, limit=2**21)
        must(sha256(raw).hexdigest() == row["sha256"], REVIEW_ERROR)
        with Image.open(BytesIO(raw)) as original:
            must(original.format == "JPEG" and max(original.size) <= 560, REVIEW_ERROR)
            image = ImageOps.contain(original.convert("RGB"), (270,233))
        x, y = position % 5 * 280, position // 5 * 265
        sheet.paste(image, (x + (280-image.width)//2, y+7))
        labels.text((x+10,y+244), row["image_ref"], fill="black")
    binary = BytesIO()
    sheet.save(binary, format="JPEG", quality=90)
    return request, canonical_bytes(dialogue)+b"\n", binary.getvalue()


def review_delivery(stage, history, ledger, runner, inbox):
    """Deriva el único plan de revisión compatible con los bytes que leerá el operador."""
    from scripts import personal_review_runtime as cpu
    from src.tfg_phase0.pgx_reviewed_trajectory import review_input

    state = checkpoint(runner, ledger)
    slot, sid = stage["id"], state["id"]
    must(state["status"] == "awaiting_question_review" and state["round"] == int(slot[-1])-1, REVIEW_ERROR)
    record = state["workers"][-1]
    local = record["operation"]["operation_id"]
    must(valid_session(local), REVIEW_ERROR)
    directory = Path(runner["sessions"]).parent / "operations" / local
    scope = decode(private_file(directory / "question-review.request.json", runner["runner_uid"], 65536))
    _, terminal = checked_panel(state, history, state["round"])
    views = [dict(image_ref=f"I{row['rank']}", logical_path=row["logical_path"], sha256=row["sha256"])
             for row in terminal["result"]["images"]]
    must(scope["images"] == views and scope["description_initial"] == state["description"]
         and scope["previous_turns"] == state["turns"]
         and scope["description_accumulated"] == state["queries"][-1]["text"]
         and scope["projection"]["panel_sha256"] == digest(terminal["result"]), REVIEW_ERROR)
    fixed = ledger.document["fixed_inputs"]
    request, dialogue, sheet = review_data(record, scope, fixed["dialogue_profile"], inbox, slot, os.geteuid())
    files = dict(runner["assets"]["review_files"], panel=sha256(sheet).hexdigest(), dialogue=sha256(dialogue).hexdigest())
    must(files["worker"] == cpu.fingerprint(Path(cpu.__file__).with_name("personal_review_worker.py")), REVIEW_ERROR)
    expected = dict(session_id="dq-iterative-"+sid, operation_id=str(uuid5(NAMESPACE_URL, cpu.IDENTITY+digest(scope))),
                    component="personal_question_review", mode="real", review_request_sha256=digest(scope),
                    model_revision=cpu.MODEL_REVISION, configuration_sha256=digest(files),
                    policy_sha256=cpu.custody.POLICY_SHA256, image_refs=decode(dialogue)["image_refs"])
    plan = cpu.build_plan(expected, files=files, image_id=cpu.IMAGE)
    material = dict(profile="independent-review", input_sha256=digest(request), plan_sha256=digest(plan))
    body = dict(slot=slot, permission_sha256=digest(ledger.approval), history_sha256=digest(history),
                material=material, record=record, scope=scope)
    must(review_input(body, history, fixed) == request and plan["timeout_seconds"] == REVIEW["timeout_s"]
         and cpu.IDENTITY == REVIEW["reviewer"] and cpu.MEMORY == REVIEW["cgroup_memory_max"], REVIEW_ERROR)
    now = datetime.now(timezone.utc)
    child(ledger.document, ledger.approval, history, fixed, stage_id=slot,
          input_sha256=digest(request), plan_sha256=digest(plan), now=now)
    must(now + timedelta(seconds=REVIEW["timeout_s"]) <= expiry(ledger.approval["expires_at"]),
         "PGX_TRAJECTORY_WINDOW_EXPIRED")
    grant = dict(contract_version="atlas-dq53-operator-approval-v1", mode="real", maximum_launches=1,
                 approved=ledger.approval["approved"], expires_at=ledger.approval["expires_at"],
                 operation_sha256=digest(expected), plan_sha256=digest(plan))
    return signed(dict(body, review_approval=grant,
                       review_approval_sha256=sha256(canonical_bytes(grant)+b"\n").hexdigest()))


def operator_directory(root, slot):
    import re
    must(re.fullmatch(r"(?:dq|review)-a[123]-q[123]", slot) and root.is_absolute()
         and root.resolve(strict=True) == root and root.stat().st_uid == os.geteuid()
         and not root.stat().st_mode & 0o077, "PGX_UNTRUSTED_ARTIFACT")
    work = root / slot
    work.mkdir(mode=0o700, exist_ok=True)
    must(work.resolve(strict=True) == work and work.stat().st_uid == os.geteuid()
         and not work.stat().st_mode & 0o077, "PGX_UNTRUSTED_ARTIFACT")
    return work


def prepare_question(source, slot, work_root, mounts, permission, document):
    """El operador prepara el paquete sin ejecutar un modelo ni emitir la autorización."""
    from backend.atlas_api.dialogue_native import NativeWorkers, SEQUENTIAL_GB10

    work = operator_directory(work_root, slot)
    spec = decode(bounded_file(source / f"{slot}.prepare.json", mounts.publisher_uid, limit=MOUNT_LIMIT))
    spec_hash = spec.pop("sha256")
    capture = spec["capture"]
    op, payload, runtime = capture["operation"], capture["payload"], spec["runtime"]
    must(digest(spec) == spec_hash and spec["slot"] == slot and spec["configuration_sha256"] == mounts.configuration_sha256
         and spec["permission_sha256"] == capture["authority_sha256"] == permission
         and op["session_id"] == document["session_id"] and op["round"] == int(slot[-1])-1
         and digest(payload) == op["input_sha256"] and valid_session(op["operation_id"])
         and runtime["python"] == mounts.settings["profiles"]["dq-question"]["python"]
         and digest(runtime) == document["fixed_inputs"]["dq_runtime"], DQ)
    with checkpoint_writer_lock(work / "prepare"):
        result = work / "proposal.json"
        if os.path.lexists(result):
            must(decode(bounded_file(result, os.geteuid()))["source_sha256"] == spec_hash, DQ)
            return
        media = work / "media"
        media.mkdir(mode=0o700, exist_ok=True)
        must(media.resolve(strict=True) == media and media.stat().st_uid == os.geteuid()
             and not media.stat().st_mode & 0o077, DQ)
        for row in payload["panel"]["images"]:
            name = row["logical_path"]
            must(name == f"I{row['rank']}.jpg" and type(row["rank"]) is int and 1 <= row["rank"] <= 10, DQ)
            raw = bounded_file(source / f"panel-q{slot[-1]}.{name}", mounts.publisher_uid, limit=2**21)
            must(sha256(raw).hexdigest() == row["sha256"], DQ)
            fixed_file(media / name, raw, limit=2**21)
        payload["panel"]["media_directory"] = str(media)
        class Operator:
            expected = staticmethod(NativeWorkers.expected)
            compact_history = True
            question_recovery_policy = VERSION
            question_profile = SEQUENTIAL_GB10
            dq_runtime = runtime

        expected, plan = NativeWorkers.prepare_visual(Operator(), op, payload, work, mounted_packets=mounts.packets)
        folder = mounts.packets / digest(expected)
        put(folder / "pending.json", dict(expected=expected, plan=plan), limit=MOUNT_LIMIT)
        put(result, dict(source_sha256=spec_hash, operation_sha256=digest(expected), plan_sha256=digest(plan)))


def prepare_review(source, slot, work_root, publisher_uid, delivery, profile):
    work = operator_directory(work_root, slot)
    directory = work / "input"
    directory.mkdir(mode=0o700, exist_ok=True)
    must(directory.resolve(strict=True) == directory and directory.stat().st_uid == os.geteuid()
         and not directory.stat().st_mode & 0o077, REVIEW_ERROR)
    request, text, sheet = review_data(delivery["record"], delivery["scope"], profile, source, slot, publisher_uid)
    must(digest(request) == delivery["material"]["input_sha256"], REVIEW_ERROR)
    fixed_file(directory / "dialogue.json", text)
    fixed_file(directory / "panel.jpg", sheet, limit=MOUNT_LIMIT)
    return work
