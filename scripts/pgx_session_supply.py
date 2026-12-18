"""Entradas del emisor para la sesión exterior protegida.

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
from src.tfg_phase0 import pgx_purpose as purpose
from src.tfg_phase0.development_dialogue_profile import BUDGET, VERSION, verify_session
from src.tfg_phase0.literal_refinement_evidence import POLICY as LITERAL_POLICY
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_operational_registry import MOUNT_LIMIT, PendingEvidence
from src.tfg_phase0.pgx_reviewed_trajectory import ADMIT, REVIEW
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, expiry, must, valid_session, valid_sha
from src.tfg_phase0.pgx_trajectory_scope import (CONTROL_CONTRACT, CONTROL_MODULES, DIALOGUE_MODULES,
                                                  child, reviewed_variant)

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
    if purpose.CAMPAIGN:
        must(sha256(state["description"].encode()).hexdigest() == purpose.description_seal(fixed),
             "PGX_TEXT_HISTORY_DIVERGENT")
    control = ledger.document["contract"] == CONTROL_CONTRACT
    modules = (CONTROL_MODULES[ledger.document["variant"]] if control else
               DIALOGUE_MODULES[reviewed_variant(ledger.document)])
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
    if purpose.CAMPAIGN and panel["images"]:
        from src.tfg_phase0.pgx_campaign import check_panel_sources
        check_panel_sources(runner["campaign_manifest"], panel["images"])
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


def transfer_reason(state, dialogue):
    if purpose.CAMPAIGN and dialogue and "dialogue_continuation" in state:
        from src.tfg_phase0.dialogue_continuity import PARTIAL_STOP
        return PARTIAL_STOP
    return "MAX_ROUNDS" if dialogue else "DIALOGUE_DISABLED"


def verify_transfer(state, *, dialogue, rounds=3):
    """Contrasta lo que recibirá el refinador con las entradas ya liberadas."""
    handoff = state["refinement_handoff"]
    origin, result = handoff["provenance"], handoff["refinement_result"]
    stages, turns = state["rankings"], state["turns"]
    latest = stages[-1]
    must(origin["session_id"] == state["id"] and origin["ground_truth_used"] is False
         and origin["dialogue_enabled"] is dialogue
         and origin["stop_code"] == transfer_reason(state, dialogue)
         and origin["catalog_size"] == 1671 and origin["reserve_size"] == 50
         and origin["gallery_id"] == latest["ranking"]["gallery_id"]
         and result["original_description"] == state["description"]
         and result["final_stage"] == (f"E{rounds}" if dialogue else "E0")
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


def replay_literal_osm(state, operation):
    """Custodia vuelve a calcular las puntuaciones con la cartografía sellada, sin cliente de inferencia."""
    from dataclasses import asdict
    from threading import Event
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from scripts.pgx_development_session import ROOT, literal_osm_assets
    from src.tfg_phase0.expansion_profile import ExpansionProfile, MADRID_PROFILE_SHA256

    profile = ExpansionProfile(ROOT, ROOT / "fases/03_catalogo/perfil-madrid-20261014.json", MADRID_PROFILE_SHA256)
    handoff = state["refinement_handoff"]
    must(handoff["provenance"]["catalog_identity"] == profile.area["catalog_identity"]
         and handoff["provenance"]["refinement_text_policy"] == LITERAL_POLICY, END)
    assets = literal_osm_assets(profile)
    refiner = ExpansionRefinement(profile, None, None, None, allow_network=False)
    result, telemetry = refiner.osm(operation, dict(handoff=handoff), None, Event())
    must(telemetry["f53_model_calls"] == 0, END)
    return asdict(result), digest(assets)


def local_result(state, index, stage, payload):
    """Un cálculo local no puede apropiarse de una autorización o de un terminal nativo."""
    from backend.atlas_api.dialogue_workers import SequentialWorkers

    records = [row for row in state["workers"] if row["operation"]["stage"] == stage]
    must(len(records) == 1, END)
    worker = records[0]
    op, terminal = worker["operation"], worker["terminal"]
    telemetry = terminal["telemetry"]
    must(valid_session(op["operation_id"]) and digest(op) == digest(dict(operation_id=op["operation_id"],
         source="supervised", stage=stage, session_id=state["id"], round=index, input_sha256=digest(payload)))
         and worker["status"] == terminal["status"] == "SUCCEEDED" and terminal["released"] is True
         and all(terminal[k] == v for k,v in op.items()) and "approval_scope" not in worker
         and not {"supervisor_terminal", "pgx_authority_sha256", "protected_dispatch"} & telemetry.keys(), END)
    return worker, SequentialWorkers.validate(op, terminal)


def local_ranking(state, modules, index, output, *, osm, vlm=None):
    """Reconstruye el Top-10 conservando la posición que tenía cada fila en CT2L."""
    final, stored = state["final_ranking"], state["refinement"]
    last = state["rankings"][-1]
    reserve = {row["candidate_id"]:row for row in output["top50"]}
    last_stage = vlm if vlm is not None else osm
    order = list(last_stage["candidate_order"]) if last_stage is not None else list(reserve)
    must(len(order) == len(set(order)) == len(reserve) == 50 and set(order) == reserve.keys(), END)
    rows = []
    for rank, cid in enumerate(order[:10], 1):
        row = dict(reserve[cid], rank=rank, ct2l_rank=reserve[cid]["rank"])
        if osm is not None:
            row["osm_score"] = osm["scores"][cid]["osm_score"]
        if vlm is not None:
            row["visual_score"] = vlm["scores"][cid]["visual_score"]
        rows.append(row)
    must(state["status"] == "completed" and not state.get("pending") and not stored.get("released_failures")
         and state["stop_code"] == transfer_reason(state, modules["dialogue"])
         and stored["modules"] == modules and digest(stored["osm"]) == digest(osm)
         and digest(stored["vlm"]) == digest(vlm) and stored["final_order"] == order
         and stored["visible_top10"] == order[:10] and final["round"] == index and final["final"] is True
         and digest(final["results"]) == digest(rows) and final["text"] == last["query"]["text"]
         and final["gallery_id"] == last["ranking"]["gallery_id"], END)
    return dict(output, top10=rows)


def visual_pool(state, runner, profile, directory):
    """Reconstruye el inventario cerrado que originó el UUID del plan de desarrollo."""
    from scripts import pgx_development_session as entry
    from src.tfg_phase0.interactive_mapillary import InteractiveMapillary
    from src.tfg_phase0.private_photo_exclusion import PhotoExclusion

    must(runner and runner["runner_uid"] == 994, END)
    if purpose.CAMPAIGN:
        from src.tfg_phase0.pgx_campaign import campaign_visual_pool
        return campaign_visual_pool(state, runner, profile, directory)
    job = Path(runner["sessions"]).parent
    root = job.parent / "runner"
    must(root.is_absolute() and root.resolve(strict=True) == root and root.stat().st_uid == 0
         and not root.stat().st_mode & 0o022 and job.name == "case", END)
    settings = entry.load(root, "session.json")
    channels = entry.load(root, "runtime.json")
    manifest = decode(private_file(job / "plan.json", runner["runner_uid"], limit=2**20))
    runtime = manifest["runtime"]
    proposal = entry.runtime.propose_sessions(manifest)
    limit = channels["vlm_assets"]["max_views"]
    must(settings["work"] == str(job) and settings["namespace"] == proposal["namespace_sha256"]
         and settings["session_id"] == state["id"] == proposal["sessions"][settings["variant"]]
         and settings["catalogue"] == digest(list(profile.ids))
         and runtime["pgx_runtime_config_sha256"] == digest(channels)
         and runtime["pgx_session_config_sha256"] == entry.runtime.session_config_sha256(channels)
         and type(limit) is int and 1 <= limit <= 4, END)
    pool = bounded_file(root / "pool.json", 0, limit=2**21)
    seal = runtime["photo_exclusion_sha256"]
    must(decode(pool)["exclusion_sha256"] == seal
         and all(entry.load(root, name+"-metadata.json") == [] for name in profile.manifests), END)
    exclusions = PhotoExclusion.load(root / "exclusion.json", seal)
    cache = entry.approved_cache(root, pool, runtime["closed_photo_pool_sha256"], directory / "cache")
    return InteractiveMapillary(None, cache, {}, profile.cells, exclusions=exclusions), limit


def stage_visual_views(directory, parent, views, claims, handoff, *, channels, pending, inbox):
    """El emisor reconstruye los cinco archivos por vista antes de proponer el lote."""
    from types import SimpleNamespace
    from backend.atlas_api.dialogue_native import NativeWorkers
    from scripts import pgx_development_session as entry
    from scripts.pgx_materialize_operation_mount import VISUAL_FILES

    native = entry.native_visual(SimpleNamespace(protected_dispatch=True, expected=NativeWorkers.expected),
                                 channels["vlm_assets"])
    destination = Path(channels["refinement_packets"])
    _, expected, plan, packet, _, _ = native.prepare_visual_batch(
        parent, views, claims, directory, handoff_sha256=handoff,
        packet_target=lambda op: destination / digest(op))
    must(expected["ground_truth_used"] is False
         and digest(pending) == digest(dict(expected=expected, plan=plan))
         and 1 <= len(views) <= channels["vlm_assets"]["max_views"] <= 4, END)
    slot = f"vlm-e{parent['round']}"
    for name in expected["input"]["views"]:
        for filename in VISUAL_FILES:
            raw = bounded_file(packet / "views" / name / filename, os.geteuid(), limit=MOUNT_LIMIT)
            target = destination / digest(expected) / "views" / name / filename
            must(sha256(raw).hexdigest() == plan["files"][str(target)], END)
            fixed_file(inbox / f"{slot}.{name}.{filename}", raw, limit=MOUNT_LIMIT)
    put(inbox / f"{slot}.packet.json", pending, limit=1024**2)


def replay_visual(state, operation, payload, *, runner=None, batch=None, prepare=None):
    """Repite selección y puntuación sin red. Solo acepta un lote previamente liberado."""
    from dataclasses import asdict
    from tempfile import TemporaryDirectory
    from threading import Event
    from types import SimpleNamespace
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from backend.atlas_api.dialogue_workers import StagePending
    from scripts.pgx_development_session import ROOT, load
    from src.tfg_phase0.expansion_profile import ExpansionProfile, MADRID_PROFILE_SHA256

    def released(parent, views, claims, directory, cancelled, *, handoff_sha256):
        from backend.atlas_api.dialogue_refinement_native import NativeRefinement

        must(runner is not None and not cancelled.is_set(), END)
        if prepare is not None:
            inbox, pending = prepare
            if purpose.CAMPAIGN:
                channels = decode(bounded_file(runner["campaign_channels"], 0))
            else:
                channels = load(Path(runner["sessions"]).parent.parent / "runner", "runtime.json")
            stage_visual_views(directory, parent, views, claims, handoff_sha256,
                               channels=channels, pending=pending, inbox=inbox)
            raise StagePending("awaiting_authorization", None, stage="vlm", approval_scope=worker_scope)
        must(batch is not None, END)
        inputs, responses, receipt = batch
        fixtures = [NativeRefinement.visual_fixture(cid, photo, claims)[0]["fixture_id"]
                    for cid, photo in views.items()]
        must(inputs["parent_operation_id"] == parent["operation_id"] and inputs["profile"] == "gb10_ats_joint"
             and inputs["batch_sha256"] == digest([parent["operation_id"], inputs["profile"], fixtures])
             and inputs["handoff_sha256"] == handoff_sha256 and "view_identity" not in inputs
             and inputs["views"] == [f"{i:02d}" for i in range(len(views))]
             and 1 <= len(views) <= limit and views.keys() == responses.keys(), END)
        return responses, receipt

    profile = ExpansionProfile(ROOT, ROOT / "fases/03_catalogo/perfil-madrid-20261014.json", MADRID_PROFILE_SHA256)
    origin = state["refinement_handoff"]["provenance"]
    must(origin["catalog_identity"] == profile.area["catalog_identity"]
         and origin["refinement_text_policy"] == LITERAL_POLICY, END)
    with TemporaryDirectory() as work:
        directory = Path(work)
        acquisition, limit = (None, 1) if runner is None else visual_pool(state, runner, profile, directory)
        refiner = ExpansionRefinement(profile, None, SimpleNamespace(cuda_visual_batch=released), acquisition,
                                     max_visual_views=limit, allow_network=False, joint_visual_worker=True)
        if prepare is not None:
            must(batch is None, END)
            worker_scope = state["workers"][-1]["approval_scope"]
            try:
                refiner.vlm(operation, payload, directory, Event())
            except StagePending as pause:
                must(pause.approval_scope is worker_scope and pause.stage == "vlm", END)
                return
            must(False, END)
        result, telemetry = refiner.vlm(operation, payload, directory, Event())
    if batch is None:
        must(telemetry["visual_workers"] == [] and not result.evidence["plan"]["physical"]["tasks"], END)
    else:
        must(telemetry["visual_workers"] == [batch[2]], END)
    if runner is None:
        must(result.fallback == "no_admitted_visual_claim" and result.evidence["plan"]["claims"] == [], END)
    else:
        report = result.evidence["photography"]
        must((batch is not None or result.fallback == "no_quality_admitted_view") and result.evidence["plan"]["claims"]
             and report["photo_exclusion_sha256"] == acquisition.exclusions.seal
             and len(report["candidates"]) == 50 and report["local_pages"] == {}
             and report["downloads"] == report["downloaded_bytes"] == report["image_metadata_requests"] == 0
             and all(r["availability_reason"] != "acquisition_error"
                     and all(a["status"] != "acquisition_error" for a in r["attempts"])
                     for r in report["candidates"]), END)
    return asdict(result)


def keep_selection_time(actual, expected):
    from math import isfinite

    # Los relojes del emisor y del ejecutor son independientes.
    elapsed = actual["evidence"]["photography"]["elapsed_seconds"]
    must(type(elapsed) in (float, int) and isfinite(elapsed) and 0 <= elapsed <= 3600, END)
    expected["evidence"]["photography"]["elapsed_seconds"] = elapsed


def visual_transfer(state, modules, index, output, *, osm=None, runner=None):
    """Solo se omite la propuesta de lote si la selección compartida confirma el motivo."""
    from backend.atlas_api.dialogue_sessions import vlm_no_inference_fallback

    if state["status"] != "completed":
        return dict(output, **pending_refinement(state, modules, index, osm=osm))
    if runner is not None and "approval_scope" in state["workers"][-1]:
        # Al reabrir, el sello de E0/E3 sigue representando la petición original.
        # Su resultado se publica por separado tras cotejar el terminal del supervisor.
        scope = bound_refinement(state, "vlm", index, osm=osm)
        return dict(output, pending_refinement="vlm", request_sha256=digest(scope))
    must(modules["vlm"] and modules["osm"] == (osm is not None)
         and state.get("refinement_text_policy") == LITERAL_POLICY
         and state["refinement"].get("execution_states", {}).get("vlm") == "fallback"
         and [r["operation"]["stage"] for r in state["workers"] if r["operation"]["stage"] in ("osm", "vlm")]
         == (["osm", "vlm"] if osm is not None else ["vlm"]), END)
    payload = dict(handoff=state["refinement_handoff"], osm=osm)
    worker, actual = local_result(state, index, "vlm", payload)
    reason = vlm_no_inference_fallback(state, worker)
    must(worker == state["workers"][-1] and reason in {"no_admitted_visual_claim", "no_quality_admitted_view"}, END)
    if reason == "no_quality_admitted_view":
        must(runner is not None, END)
        expected = replay_visual(state, worker["operation"], payload, runner=runner)
        keep_selection_time(actual, expected)
    else:
        expected = replay_visual(state, worker["operation"], payload)
    order = output.get("osm_order", [row["candidate_id"] for row in output["top50"]])
    must(digest(actual) == digest(expected) and list(actual["candidate_order"]) == order
         and actual["scores"].keys() == set(order), END)
    result = dict(output, vlm_output_sha256=digest(expected), vlm_terminal_sha256=digest(worker["terminal"]),
                  vlm_model_calls=0, vlm_fallback=actual["fallback"])
    return local_ranking(state, modules, index, result, osm=osm, vlm=actual)


def literal_transfer(state, modules, index, output, *, runner=None):
    """Verifica el paso OSM local antes del Top-10 o de un único lote visual."""
    must(modules["osm"] and state["refinement_text_policy"] == LITERAL_POLICY, END)
    worker, actual = local_result(state, index, "osm", dict(handoff=state["refinement_handoff"]))
    terminal = worker["terminal"]
    telemetry = terminal["telemetry"]
    must(type(telemetry.get("f53_model_calls")) is int and telemetry["f53_model_calls"] == 0, END)
    expected, pins = replay_literal_osm(state, worker["operation"])
    order = list(expected["candidate_order"])
    scores = expected["scores"]
    reserve = {row["candidate_id"]:row for row in output["top50"]}
    must(digest(actual) == digest(expected) and len(order) == 50 and set(order) == scores.keys() == reserve.keys()
         and (expected["fallback"] is None or order == list(reserve))
         and expected["evidence"]["source_policy"] == LITERAL_POLICY, END)
    result = dict(output, osm_output_sha256=digest(expected), osm_terminal_sha256=digest(terminal),
                  osm_assets_sha256=pins, osm_model_calls=0, osm_order=order)
    if modules["vlm"]:
        must([r["operation"]["stage"] for r in state["workers"][-2:]] == ["osm", "vlm"], END)
        return visual_transfer(state, modules, index, result, osm=actual, runner=runner)
    must(worker == state["workers"][-1] and not any(r["operation"]["stage"] == "vlm" for r in state["workers"]), END)
    return local_ranking(state, modules, index, result, osm=actual)


def pending_refinement(state, modules, index, *, osm=None):
    """Entrega solo la solicitud de la primera etapa. Su ejecución requiere otra autoridad."""
    stage = "osm" if modules["osm"] and osm is None else "vlm"
    must(modules[stage] and state["status"] == "awaiting_authorization"
         and state["pending"]["stage"] == stage and not state.get("final_ranking"), END)
    worker = state["workers"][-1]
    must(worker["status"] == "awaiting_authorization" and "terminal" not in worker, END)
    scope = bound_refinement(state, stage, index, osm=osm)
    return dict(pending_refinement=stage, request_sha256=digest(scope))


def bound_refinement(state, stage, index, *, osm=None):
    """Coteja la operación original incluso si se interrumpió después de publicar el permiso."""
    worker = state["workers"][-1]
    scope = worker["approval_scope"]
    request = scope["operation"]
    original = worker["operation"]
    payload = {"handoff": state["refinement_handoff"]}
    if stage == "vlm":
        payload["osm"] = osm
    # El VLM crea una operación por lote con UUID propio, ligada a la operación de la sesión.
    must(scope.keys() == {"contract", "operation", "native_binding", "handoff_sha256"}
         and scope["contract"] == "atlas-pgx-protected-dispatch-request/v1"
         and scope["native_binding"].keys() == {"operation_sha256", "plan_sha256"}
         and all(valid_sha(value) for value in scope["native_binding"].values())
         and scope["handoff_sha256"] == digest(payload["handoff"])
         and valid_session(request["operation_id"]) and valid_session(original["operation_id"])
         and (original["operation_id"] == request["operation_id"]) is (stage == "osm")
         and digest(original) == digest(dict(request, operation_id=original["operation_id"]))
         and digest(request) == digest(dict(operation_id=request["operation_id"], session_id=state["id"],
             stage=stage, round=index, source="supervised", input_sha256=digest(payload))), END)
    return scope


def checked_submission(worker, requests, uid, authority):
    """El plan y las entradas capturadas por el ejecutor deben coincidir con la solicitud de la sesión."""
    from src.tfg_phase0.pgx_native_session import bound_native_session

    scope = worker["approval_scope"]
    request = scope["operation"]
    must(valid_session(request["operation_id"]), END)
    path = Path(requests) / (request["operation_id"]+".json")
    captured = decode(private_file(path, uid, limit=4*1024**2))
    must(captured.keys() == {"operation","authority_sha256","payload"} and captured["authority_sha256"] == authority
         and digest(captured["operation"]) == digest(request), END)
    pending = captured["payload"]
    expected, plan = pending["expected"], pending["plan"]
    must(pending.keys() == {"expected","plan"} and expected["input"]["handoff_sha256"] == scope["handoff_sha256"]
         and expected["operation_id"] == request["operation_id"] and expected["stage"] == f"E{request['round']}"
         and expected["mode"] == "real" and expected["input_sha256"] == digest(expected["input"])
         and digest(expected) == plan["operation_sha256"] == scope["native_binding"]["operation_sha256"]
         and digest(plan) == scope["native_binding"]["plan_sha256"] and plan["image_id"] is None, END)
    if request["stage"] == "vlm":
        bound_native_session("vlm-batch",expected,request["session_id"])
        must(expected["input"]["parent_operation_id"] == worker["operation"]["operation_id"]
             and expected["input"]["operation_input_sha256"] == request["input_sha256"], END)
    return pending


def partial_rounds(state, history):
    """Cotejar el recibo de Atlas con los cierres de DQ y, si intervino, del revisor."""
    from backend.atlas_api.dialogue_sessions import partial_dialogue_receipt
    from src.tfg_phase0.pgx_reviewed_trajectory import LIMITS, REJECT, VERSION

    k = state["round"]
    receipt = state["dialogue_continuation"]
    must(purpose.CAMPAIGN and type(k) is int and k in range(3)
         and state["question_policy"] == VERSION
         and state["question_maximum_attempts"] == LIMITS["attempts_per_question"]
         and receipt is not None and receipt == partial_dialogue_receipt(state)
         and receipt == state["refinement_handoff"]["provenance"]["dialogue_continuation"], END)
    panel = dict(state["panels"][k])
    must(panel.pop("round") == k, END)
    endings = {r["operation"]["slot_id"]: r for r in history}
    released = endings[f"panel-q{k+1}"]["terminal"]
    must(released["status"] == ADMIT and released["output_sha256"] == digest(panel)
         and f"observer-q{k+1}" not in endings, END)
    for i, rejected in enumerate(state["question_recoveries"][str(k)], 1):
        suffix = f"a{i}-q{k+1}"
        generation = endings["dq-" + suffix]
        dq = generation["terminal"]
        record = rejected["attempt"]
        native = record["terminal"]["telemetry"]["supervisor_terminal"]
        must(rejected["category"] == "semantic" and rejected["code"] == "INVALID_QUESTION"
             and record["question_admission"]["level"] == "C"
             and record["operation"]["input_sha256"] == generation["operation"]["input_sha256"]
             and native["terminal_sha256"] == dq["native_terminal_sha256"]
             and native["release_sha256"] == dq["release_sha256"], END)
        review = endings.get("review-" + suffix)
        if review is None:
            must(dq["status"] == REJECT, END)
        else:
            assessment = record["question_admission"]
            must(dq["status"] == ADMIT and review["terminal"]["status"] == REJECT
                 and record["question_review"]["status"] == "REJECTED"
                 and valid_sha(record["question_review"]["release_pair_sha256"])
                 and review["terminal"]["validated_decision_sha256"] == digest(assessment), END)
    return k


def completed_handoff(state, history, variant="V05", *, runner=None):
    """Verifica el último ranking admitido antes del cálculo local o de la petición nativa."""
    must(variant in DIALOGUE_MODULES, END)
    modules = DIALOGUE_MODULES[variant]
    refining = variant != "V05"
    literal = modules["osm"] and state.get("refinement_text_policy") == LITERAL_POLICY
    target = "awaiting_authorization" if refining and (not literal or modules["vlm"]) else "completed"
    visual_closed = modules["vlm"] and state["status"] == "completed"
    if (state["status"] != target and not visual_closed) or "refinement_handoff" not in state:
        must(state["status"] not in {"completed", "stopped", "cancelled"}, END)
        raise PendingEvidence
    must(digest(state["interactive_modules"]) == digest(modules), END)
    outcomes = {r["operation"]["slot_id"]: r["terminal"] for r in history}
    partial = "dialogue_continuation" in state
    rounds = partial_rounds(state, history) if partial else 3
    must((refining or state["stop_code"] == transfer_reason(state, True))
         and state["round"] == len(state["turns"]) == rounds
         and len(state["queries"]) == len(state["rankings"]) == rounds + 1
         and len(state["panels"]) == rounds + int(partial)
         and state["reserve_size"] == 50 and "prefix_reuse" not in state, END)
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
    verify_transfer(state, dialogue=True, rounds=rounds)
    last = state["rankings"][-1]
    reserve = last["reserve"]
    ids = [row["candidate_id"] for row in reserve]
    must(len(set(ids)) == len(ids) == 50 and last["ranking"]["candidate_count"] == 1671
         and reserve == last["ranking"]["results"][:50], END)
    output = dict(session_id=state["id"], top50=reserve, refinement_sha256=digest(state["refinement_handoff"]),
                  turns_sha256=digest(state["turns"]))
    if partial:
        output.update(completed_rounds=rounds, continuation_sha256=digest(state["dialogue_continuation"]))
    if literal:
        return literal_transfer(state, modules, rounds, dict(output, variant=variant), runner=runner)
    if modules["vlm"] and not modules["osm"]:
        return visual_transfer(state, modules, rounds, dict(output, variant=variant), runner=runner)
    if refining:
        return dict(output, variant=variant, **pending_refinement(state, modules, rounds))
    final = state["final_ranking"]
    must(final["round"] == rounds and final["final"] is True
         and state["refinement"]["visible_top10"] == ids[:10]
         and digest(final["results"]) == digest([dict(row, ct2l_rank=row["rank"]) for row in reserve[:10]])
         and final["text"] == last["query"]["text"] and final["gallery_id"] == last["ranking"]["gallery_id"], END)
    if purpose.CAMPAIGN:
        output["variant"] = variant
    return dict(output, top10=final["results"])


def control_handoff(state, history, variant, *, runner=None):
    """Controles E0 sin diálogo. Una derivación local verificada puede cerrar el Top-10."""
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
    if modules["osm"] and state.get("refinement_text_policy") == LITERAL_POLICY:
        target = "awaiting_authorization" if modules["vlm"] else "completed"
        if state["status"] != target and not (modules["vlm"] and state["status"] == "completed"):
            must(state["status"] not in ("completed", "awaiting_authorization"), END)
            raise PendingEvidence
        return literal_transfer(state, modules, 0, output, runner=runner)
    if variant == "V03":
        return visual_transfer(state, modules, 0, output, runner=runner)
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
        output.update(pending_refinement(state, modules, 0))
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
            output = control_handoff(state, history, ledger.document["variant"], runner=runner)
            source = digest(output)
        else:
            output = completed_handoff(state, history, reviewed_variant(ledger.document), runner=runner)
            source = digest(output) if "variant" in output else digest({
                "stop": state["stop_code"], "final": state["final_ranking"], "refinement": state["refinement"]})
        must("pending_refinement" not in output or state["status"] == "awaiting_authorization", END)
        payload = state["refinement_handoff"]
    plan = dict(slot=slot, worker_uid=runner["runner_uid"], profile=ledger.document["fixed_inputs"]["dialogue_profile"],
                input_sha256=digest(payload), budget=ledger.document["operation_types"][stage["kind"]])
    material = dict(profile=ledger.profiles[stage["kind"]][0], input_sha256=digest(payload), plan_sha256=digest(plan))
    body = dict(slot=slot, permission_sha256=digest(ledger.approval), history_sha256=digest(history),
                material=material, output_sha256=digest(output), source_sha256=source)
    if purpose.CAMPAIGN and slot == "handoff" and ledger.document["contract"] != CONTROL_CONTRACT:
        body["completed_rounds"] = len(state["turns"])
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
        target = "top10.json"
        if "pending_refinement" in output:
            default_round = 0 if ledger.document["contract"] == CONTROL_CONTRACT else 3
            target = f"e{output.get('completed_rounds', default_round)}.json"
        put(ledger.state / target, output, limit=MOUNT_LIMIT)
    # Estas dos huellas son del paso CPU. Nunca se presentan como una liberación CUDA.
    release = dict(contract="atlas-cpu-publication/v1", slot=slot, source_sha256=current["source_sha256"],
                   output_sha256=current["output_sha256"], reservation_sha256=reserved["sha256"])
    put(ledger.state / f"{slot}.cpu.json", release)
    return dict(status=ADMIT, output_sha256=digest(output), native_terminal_sha256=current["source_sha256"],
                release_sha256=digest(release), validated_decision_sha256=digest([current, ready, release])), None


def visual_release(supervisor, request, inner, key):
    """El estado y la salida se leen del operador. El runner no certifica el lote."""
    from types import SimpleNamespace
    from backend.atlas_api.dialogue_pgx import project_refinement
    from src.tfg_phase0.pgx_supervisor_client import SupervisorClient, verify_terminal

    uid = supervisor["supervisor_uid"]
    must(valid_sha(key) and request["stage"] == "vlm" and inner["operation_id"] == request["operation_id"], END)
    proof = decode(private_file(Path(supervisor["state"]) / (key+".terminal.json"), uid, limit=65536))
    verify_terminal(proof, key)
    if proof["status"] != "SUCCEEDED":
        return proof, None
    reader = SimpleNamespace(outbox=Path(supervisor["outbox"]), supervisor_uid=uid)
    projection = SupervisorClient.read_released(reader, proof, operation_sha256=key, session_id=request["session_id"])
    return proof, project_refinement(request, inner, projection)


def released_visual(state, output, pending, *, runner, supervisor, bindings, authority):
    """Reconstruye el Top-10 a partir de la proyección del supervisor, sin repetir la llamada."""
    from backend.atlas_api.dialogue_pgx import published_document
    from backend.atlas_api.dialogue_sessions import refinement_condition
    from backend.atlas_api.dialogue_workers import SequentialWorkers

    worker = state["workers"][-1]
    scope, inner = worker["approval_scope"], pending["expected"]
    request = scope["operation"]
    ticket = published_document(bindings, request["operation_id"]+".json", os.geteuid())
    key, grant = ticket["operation_sha256"], ticket["authority_sha256"]
    must(valid_sha(key) and valid_sha(grant) and grant != authority
         and inner["ground_truth_used"] is False and inner["input"].get("explicit_cuda_close") is True
         and ticket == signed(dict(operation=request, authority_sha256=grant, operation_sha256=key,
                                  native_binding=scope["native_binding"])), END)
    proof, projected = visual_release(supervisor, request, inner, key)
    must(projected is not None, END)
    replies = projected["views"]
    terminal = worker["terminal"]
    actual = SequentialWorkers.validate(worker["operation"], terminal)
    receipt = dict(operation_sha256=digest(inner), status="SUCCEEDED", terminal_sha256=proof["terminal_sha256"],
                   release_sha256=proof["release_sha256"], protected_dispatch=True, supervisor_terminal=proof,
                   pgx_authority_sha256=grant)
    telemetry = terminal["telemetry"]
    modules = state["interactive_modules"]
    expected_stages = ["osm", "vlm"] if modules["osm"] else ["vlm"]
    must(worker["status"] == "SUCCEEDED" and telemetry["visual_workers"] == [receipt]
         and telemetry["supervisor_terminal"] == proof and telemetry["pgx_authority_sha256"] == grant
         and [r["operation"]["stage"] for r in state["workers"] if r["operation"]["stage"] in ("osm", "vlm")]
         == expected_stages and refinement_condition("vlm", actual, worker) != "technical_failure"
         and state["refinement"]["execution_states"]["vlm"] == ("fallback" if actual["fallback"] else "completed"), END)

    osm = state["workers"][-2]["terminal"]["result"] if modules["osm"] else None
    payload = dict(handoff=state["refinement_handoff"], osm=osm)
    expected = replay_visual(state, worker["operation"], payload, runner=runner, batch=(inner["input"], replies, receipt))
    keep_selection_time(actual, expected)
    prior = output.get("osm_order", [row["candidate_id"] for row in output["top50"]])
    must(digest(actual) == digest(expected) and actual["scores"].keys() == set(prior)
         and (actual["fallback"] is None or list(actual["candidate_order"]) == prior), END)
    result = {k:v for k,v in output.items() if k != "pending_refinement"}
    result.update(vlm_batches=1, vlm_views=len(replies), vlm_output_sha256=digest(actual),
                  vlm_terminal_sha256=digest(terminal), vlm_release_sha256=proof["release_sha256"],
                  vlm_dispatch_sha256=key, vlm_fallback=actual["fallback"])
    return local_ranking(state, modules, state["round"], result, osm=osm, vlm=actual)


def next_refinement(ledger, runner, *, supervisor=None, bindings=None, inbox=None):
    """Recupera la propuesta del último ranking admitido y, si ya se ejecutó, su resultado. No expide permisos."""
    from src.tfg_phase0.pgx_trajectory_scope import refinement_scope

    doc = ledger.document
    control = doc["contract"] == CONTROL_CONTRACT
    variant = doc["variant"] if control else reviewed_variant(doc)
    must(variant not in ("V01", "V05"), END)
    issued, reserved, closed = map(ledger._read, ledger._files("handoff"))
    must(issued is not None and reserved is not None and closed is not None
         and issued["sha256"] == reserved["issued_sha256"] and reserved["sha256"] == closed["reservation_sha256"], END)
    state = checkpoint(runner, ledger)
    history = ledger._history("handoff")
    must(issued["operation"] == ledger._child("handoff", history, issued["material"], expiry(reserved["reserved_at"])), END)
    check = control_handoff if control else completed_handoff
    output = check(state, history, variant, runner=runner)
    evidence = closed["terminal"]
    release = decode(bounded_file(ledger.state / "handoff.cpu.json", os.geteuid()))
    target = f"e{state['round']}.json" if "pending_refinement" in output else "top10.json"
    saved = decode(bounded_file(ledger.state / target, os.geteuid(), limit=MOUNT_LIMIT))
    must(digest(saved) == digest(output) == evidence["output_sha256"] == evidence["native_terminal_sha256"]
         and evidence["status"] == ADMIT and evidence["child_sha256"] == digest(issued["operation"])
         and evidence["sha256"] == digest({k:v for k,v in evidence.items() if k != "sha256"})
         and release == dict(contract="atlas-cpu-publication/v1", slot="handoff", source_sha256=digest(output),
                             output_sha256=digest(output), reservation_sha256=reserved["sha256"])
         and digest(release) == evidence["release_sha256"]
         and issued["material"]["input_sha256"] == output["refinement_sha256"], END)
    if target == "top10.json":
        modules = (CONTROL_MODULES if control else DIALOGUE_MODULES)[variant]
        if modules["osm"]:
            must(output["osm_model_calls"] == 0 and valid_sha(output["osm_terminal_sha256"]), END)
        if modules["vlm"]:
            must(output["vlm_model_calls"] == 0 and valid_sha(output["vlm_terminal_sha256"])
                 and output["vlm_fallback"] in {"no_admitted_visual_claim", "no_quality_admitted_view"}, END)
        return None
    worker = state["workers"][-1]
    pending = checked_submission(worker,runner["requests"],runner["runner_uid"],digest(ledger.approval))
    proposal = refinement_scope(worker["approval_scope"], pending, custody_receipt_sha256=ledger.custody_sha256)
    if state["status"] == "completed":
        existing = decode(bounded_file(ledger.state / "refinement.proposal.json", os.geteuid()))
        must(existing == proposal and supervisor is not None and bindings is not None
             and output["pending_refinement"] == "vlm", END)
        final = released_visual(state, output, pending, runner=runner, supervisor=supervisor,
                                bindings=bindings, authority=digest(ledger.approval))
        put(ledger.state / "top10.json", final, limit=MOUNT_LIMIT)
    elif inbox is not None and output["pending_refinement"] == "vlm":
        osm = state["workers"][-2]["terminal"]["result"] if state["interactive_modules"]["osm"] else None
        payload = dict(handoff=state["refinement_handoff"], osm=osm)
        replay_visual(state, worker["operation"], payload, runner=runner, prepare=(inbox, pending))
        slot = proposal["stage_order"][0]["id"]
        put(inbox / f"{slot}.request.json", worker["approval_scope"])
    return proposal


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
                          profile=ledger.document["fixed_inputs"]["dialogue_profile"], fixed=ledger.document["fixed_inputs"])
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
