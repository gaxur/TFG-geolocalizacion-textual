"""Custodia del factorial exterior. Proyectar huellas no emite autorizaciones ni lanza procesos."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import run_factorial_runtime as runtime
from scripts.pgx_publish_reserved_operation import native_scope
from src.tfg_phase0 import pgx_purpose as purpose
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
from src.tfg_phase0.factorial_execution import PROTOCOL, VALID_STATES, _factorial_blocks, verify
from src.tfg_phase0.mapillary_visual_pilot import reject_ground_truth
from src.tfg_phase0.pgx_campaign import check_observer, read_campaign_profile, SCOPE
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_observer_session import included_budget_sha256
from src.tfg_phase0.pgx_operational_registry import _permit_live
from src.tfg_phase0.pgx_reviewed_trajectory import propose
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, bounded_file, decode, digest, expiry, must, valid_sha
from src.tfg_phase0.pgx_trajectory_scope import (
    CONTROL_MODULES, CONTROL_TEMPLATE, DIALOGUE_MODULES, control_scope, refinement_scope, validate_budget,
)

DENIED = "PGX_DERIVATION_AUTHORITY_DIVERGENT"
SEALED = "SEALED_FOR_APPROVAL"


def campaign_plan(manifest, observer, parameters, *, template):
    """Reconstruye el lote antes y después de fijar los permisos. Solo devuelve planes y huellas."""
    must(purpose.CAMPAIGN and digest(template) == CONTROL_TEMPLATE, DENIED)
    verify(manifest)
    reject_ground_truth((manifest, observer, parameters))
    rt, jobs = manifest["runtime"], manifest["jobs"]
    _factorial_blocks(jobs)
    check_observer(observer)
    proposal = runtime.propose_sessions(manifest)
    namespace = proposal["namespace_sha256"]
    must(manifest["contract"] == "factorial-inference/v1" and manifest["protocol"] == PROTOCOL
         and manifest["catalog_count"] == 1671 and len(jobs) == 400
         and "prefix_reuse" not in rt and rt["variant_labels"] == runtime.VARIANT_LABELS
         and rt["observer_sha256"] == observer["sha256"]
         and rt["dialogue_campaign_profile"]["pgx_scope"] == SCOPE
         and {row["location_id"]: row["description_sha256"] for row in jobs} == observer["document_bindings"],
         DENIED)
    pins = {"custody", "mounts", "observer_budget", "control_assets", "dialogue_assets", "dq_runtime", "service_config"}
    must(parameters.keys() == pins | {"operator_root", "authority", "starts_at", "expires_at"}
         and all(valid_sha(parameters[k]) for k in pins)
         and isinstance(parameters["authority"], str) and parameters["authority"].strip()
         and expiry(parameters["starts_at"]) < expiry(parameters["expires_at"]), DENIED)
    work_root = Path(parameters["operator_root"])
    must(work_root.is_absolute() and ".." not in work_root.parts, DENIED)
    delegation = dict(contract="atlas-pgx-factorial-delegation/v1", scope=SCOPE,
                      namespace_sha256=namespace, protocol_sha256=rt["protocol_sha256"],
                      profile_sha256=rt["dialogue_campaign_sha256"], observer_sha256=observer["sha256"],
                      maximum_rows=400, automatic_retries=0, maximum_observations=600,
                      additional_spend_allowed=False, **parameters)
    issuer = digest(delegation)
    plans, permissions = {}, {}
    reviewed = propose(template, rt["dialogue_campaign_sha256"])
    reviewed["operation_types"]["panel"].update(photos_min=0, photos_max=10)
    for index, row in enumerate(jobs):
        sid = proposal["sessions"][f"{index:03d}"]
        variant = runtime.VARIANT_LABELS[row["variant"]]
        fixed = dict(scene_seal=digest(row), namespace=namespace, catalogue=manifest["catalog_sha256"],
                     custody_receipt=parameters["custody"], native_scope="0"*64, delegation_sha256=issuer,
                     dialogue_profile=rt["dialogue_campaign_sha256"], description_sha256=row["description_sha256"],
                     query_sha256=digest(row["location_id"]))
        if variant in CONTROL_MODULES:
            fixed["native_assets"] = parameters["control_assets"]
            doc = control_scope(variant, sid, fixed, status=SEALED)
        else:
            fixed.update(observer_manifest=observer["sha256"], observer_budget=parameters["observer_budget"],
                         closed_photo_pool=rt["closed_photo_pool_sha256"], photo_exclusion=rt["photo_exclusion_sha256"],
                         native_assets=parameters["dialogue_assets"], dq_runtime=parameters["dq_runtime"],
                         operator_work=digest(str(work_root / sid)))
            if variant != "V05":
                fixed["refinement_modules"] = digest(DIALOGUE_MODULES[variant])
            doc = dict(deepcopy(reviewed), status=SEALED, session_id=sid, variant=variant, fixed_inputs=fixed)
        doc["fixed_inputs"]["native_scope"] = digest(native_scope(doc, issuer, parameters["mounts"]))
        validate_budget(doc)
        plans[sid] = doc
        # La preimagen incluye el plazo de la delegación. En esta fase solo se exporta la huella.
        permissions[sid] = digest(_permission_fields(doc, delegation))
    must(len(set(permissions.values())) == 400, DENIED)
    return delegation, plans, permissions


def _permission_fields(doc, delegation):
    return dict(manifest_sha256=digest(doc), session_id=doc["session_id"], approved=True,
                expires_at=delegation["expires_at"], authority_sha256=digest(delegation))


def verify_order(manifest, channels, approval, plan, *, config):
    """La autorización externa cubre el manifiesto definitivo y la delegación sin circularidad."""
    delegation, _, permissions = plan
    runtime.verify_authorization(approval, manifest, config)
    runtime.verify_session_permissions(manifest, channels)
    must(purpose.CAMPAIGN and channels["session_authorities"] == permissions
         and approval["delegation_sha256"] == digest(delegation)
         and approval["authority"] == delegation["authority"]
         and approval["expires_at"] == delegation["expires_at"]
         and approval["starts_at"] == delegation["starts_at"]
         and expiry(approval["starts_at"]) <= datetime.now(timezone.utc) < expiry(approval["expires_at"]),
         DENIED)


def visual_stage(doc, permission, *, request, pending, handoff, terminal):
    """Solo una solicitud nativa del traspaso ya conciliado puede producir el hijo visual."""
    variant, sid = doc["variant"], doc["session_id"]
    fixed = doc["fixed_inputs"]
    stage = refinement_scope(request, pending, custody_receipt_sha256=fixed["custody_receipt"])
    index = 3 if variant in DIALOGUE_MODULES else 0
    if "completed_rounds" in handoff:
        index = handoff["completed_rounds"]
        must(variant in DIALOGUE_MODULES and type(index) is int and index in range(3)
             and valid_sha(handoff["continuation_sha256"]), "PGX_REFINEMENT_INPUT_DIVERGENT")
    must(variant in ("V03", "V04", "V07", "V08") and permission["approved"] is True
         and permission["session_id"] == sid == stage["session_id"] == handoff["session_id"]
         and permission["manifest_sha256"] == digest(doc) and permission["authority_sha256"] == fixed["delegation_sha256"]
         and terminal["status"] == "ADMITTED_AND_RELEASED"
         and terminal["output_sha256"] == digest(handoff) == terminal["native_terminal_sha256"]
         and handoff["variant"] == variant and handoff["pending_refinement"] == "vlm"
         and handoff["request_sha256"] == digest(request)
         and handoff["refinement_sha256"] == stage["fixed_inputs"]["handoff"]
         and stage["stage_order"][0]["id"] == f"vlm-e{index}",
         "PGX_REFINEMENT_INPUT_DIVERGENT")
    return stage


def read_root(path, limit=2**21):
    path = Path(path)
    must(path.is_absolute() and path.resolve(strict=True) == path, DENIED)
    return decode(bounded_file(path, 0, limit=limit))


def service_documents(root):
    settings = read_root(root / "services.json")
    must(settings.keys() == {"supervisor", "launcher", "mounts", "inboxes", "grants", "release_cache"}
         and all(isinstance(v, str) and Path(v).is_absolute() for v in settings.values()), DENIED)
    return settings, read_root(settings["supervisor"]), read_root(settings["launcher"])


def issuer_environment(env, controls, dialogues):
    """Coteja los dos entornos de inferencia con los originales de custodia, sin cargar pesos."""
    from src.tfg_phase0.development_dialogue_profile import VERSION

    qwen = controls["qwen"]
    must(isinstance(qwen, dict) and qwen.keys() == {"checkpoint", "runtime", "prefill", "files"}
         and valid_sha(qwen["files"]) and Path(qwen["checkpoint"]).is_absolute()
         and ".." not in Path(qwen["checkpoint"]).parts
         and type(qwen["prefill"]) is int and qwen["prefill"] == 256
         and env["ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS"] == str(qwen["prefill"])
         and env["ATLAS_DQ_RECOVERY_POLICY"] == VERSION and env["ATLAS_DQ_COMPACT_HISTORY"] == "true", DENIED)
    for name, seal in (("ATLAS_QWEN_TEXT_RUNTIME", qwen["runtime"]),
                       ("ATLAS_DQ_INDEPENDENT_RUNTIME", digest(dialogues["dq_runtime"]))):
        path = Path(env[name])
        must(path.is_absolute() and path.resolve(strict=True) == path, DENIED)
        raw = bounded_file(path, 0)
        data = decode(raw)
        must(isinstance(data, dict) and data and digest(data) == seal
             and sha256(raw).hexdigest() == env[name + "_SHA256"], DENIED)
    return dict(ATLAS_QWEN_MODEL_PATH=qwen["checkpoint"], ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS="256",
                ATLAS_QWEN_TEXT_RUNTIME=env["ATLAS_QWEN_TEXT_RUNTIME"],
                ATLAS_QWEN_TEXT_RUNTIME_SHA256=env["ATLAS_QWEN_TEXT_RUNTIME_SHA256"],
                ATLAS_DQ_RECOVERY_POLICY=VERSION)


def prepare_inputs(root, manifest, observer, parameters):
    """Calcula los sellos de los originales de custodia. No hay que transcribirlos al permiso."""
    from src.tfg_phase0.expansion_profile import MADRID_PROFILE_SHA256

    rt = manifest["runtime"]
    env = rt["runtime_environment"]
    profile = read_campaign_profile(ROOT, expected=rt["dialogue_campaign_sha256"], environment=env)
    must(profile == rt["dialogue_campaign_profile"] and rt["profile_sha256"] == MADRID_PROFILE_SHA256
         and env["ATLAS_DIALOGUE_NATIVE_ROOT"] == env["ATLAS_INTERACTIVE_REFINEMENT_SOURCE"] == str(ROOT)
         and env["ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256"] == rt["photo_exclusion_sha256"]
         and rt["dialogue_continuation_policy"] == runtime.PARTIAL_POLICY
         and parameters.keys() == {"operator_root", "authority", "starts_at", "expires_at"}, DENIED)
    budget = read_root(root / "observer.budget.json")
    included = included_budget_sha256(budget, parent_sha256=observer["parent_sha256"], max_calls=600)
    settings, supervisor, launcher = service_documents(root)
    # Sin esta opción el supervisor solo registra la configuración básica de Qwen.
    # El validador del operador también debe corresponder al refinador del ejecutor.
    broker = supervisor["broker"]
    gate = rt["refinement_source_sha256"]["src/tfg_phase0/visual_quality_gate.py"]
    must(supervisor.get("qwen_text_prefill_mlp_tokens") == 256
         and broker["launcher_uid"] == 0 and broker["launcher_socket"] == launcher["socket"]
         and valid_sha(gate) and supervisor["refinement"]["quality_gate_sha256"] == gate
         and sha256(bounded_file(supervisor["refinement"]["quality_gate"], 0)).hexdigest() == gate, DENIED)
    controls = read_root(root / "control-assets.json")
    dialogues = read_root(root / "dialogue-assets.json")
    must(expiry(budget["expires_at"]) >= expiry(parameters["expires_at"])
         and controls.keys() == {"qwen", "ct2l"}
         and all(controls[name] == dialogues[name] for name in controls)
         and {"review_files", "views", "dq_runtime"} <= dialogues.keys(), DENIED)
    issuer_env = issuer_environment(env, controls, dialogues)
    seals = dict(observer_budget=included, control_assets=digest(controls), dialogue_assets=digest(dialogues),
                 dq_runtime=digest(dialogues["dq_runtime"]), service_config=services_seal(settings, supervisor, launcher),
                 custody=sha256(bounded_file(supervisor["custody_receipt"], 0)).hexdigest(),
                 mounts=sha256(bounded_file(settings["mounts"], 0, limit=8*2**20)).hexdigest())
    plan = campaign_plan(manifest, observer, {**parameters, **seals}, template=read_root(root / "template.json"))
    return plan, issuer_env


def run(root, *, project, expected, inspect=False):
    """Lee la copia de custodia. Ningún argumento del ejecutor decide una sesión o un permiso."""
    must(purpose.CAMPAIGN and os.getuid() == os.geteuid() == 0 and root.resolve(strict=True) == root
         and root.stat().st_uid == 0 and not root.stat().st_mode & 0o077, DENIED)
    manifest = read_root(root / ("proposal.json" if project else "manifest.json"))
    observer = read_root(root / "observer.manifest.json")
    parameters = read_root(root / "parameters.json")
    plan, issuer_env = prepare_inputs(root, manifest, observer, parameters)
    delegation, _, permissions = plan
    if project:
        channels = read_root(root / "channels.json")
        must(not {"authority_sha256", "session_authorities"} & channels.keys()
             and runtime.session_config_sha256(channels) == manifest["runtime"]["pgx_batch_config_sha256"], DENIED)
    if inspect:
        must(project and expected is None, DENIED)
        return dict(namespace_sha256=delegation["namespace_sha256"], delegation_sha256=digest(delegation),
                    projected=len(permissions), permissions_written=0)
    with checkpoint_writer_lock(root / "campaign-supply"):
        if project:
            must(expected == digest(delegation), DENIED)
            channels.update(session_authorities=permissions, authority_sha256=digest(permissions))
            fixed_file(root / "runtime.json", canonical_bytes(channels) + b"\n")
            return dict(projected=len(permissions), permissions_written=0, authority_sha256=digest(permissions))
        approval = read_root(root / "approval.json")
        raw = bounded_file(root / "runtime.json", 0)
        channels = decode(raw)
        must(digest(approval) == expected
             and sha256(raw).hexdigest() == manifest["runtime"]["pgx_runtime_config_sha256"], DENIED)
        verify_order(manifest, channels, approval, plan, config=read_root(root / "runtime-config.json"))
        previous = {k: os.environ.get(k) for k in issuer_env}
        try:
            os.environ.update(issuer_env)
            return supply_next(root, manifest, channels, observer, plan, expected)
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--inspect", action="store_true", help="Calcula las huellas sin escribir en custodia.")
    action.add_argument("--project", help="Huella de la delegación prevista. Solo proyecta los canales.")
    action.add_argument("--supply", help="Huella de la autorización externa vigente.")
    args = parser.parse_args()
    os.umask(0o027)
    result = run(args.root, project=args.supply is None, expected=args.project or args.supply, inspect=args.inspect)
    print(json.dumps(result, sort_keys=True))
    if args.supply and result["status"] != "SETTLED":
        raise SystemExit(3)


def _store(path, data):
    fixed_file(path, canonical_bytes(data) + b"\n")


def _workspace(path, *, public=False):
    from src.tfg_phase0.pgx_operational_registry import protected_directory

    mode = 0o2750 if public else 0o700
    if not os.path.lexists(path):
        path.mkdir(mode=mode)
        path.chmod(mode)
    if public:
        return protected_directory(path, 0)
    must(path.resolve(strict=True) == path and path.is_dir() and path.stat().st_uid == 0
         and path.stat().st_mode & 0o7777 == mode, DENIED)
    return path


def services_seal(settings, supervisor, launcher):
    """La delegación fija todo salvo su propio resumen, que se coteja al abrir."""
    sup, launch = dict(supervisor), dict(launcher)
    sup.pop("derivation_authority_sha256", None)
    launch.pop("derivation_authority_sha256", None)
    sup[purpose.GPU_WINDOW] = {k: v for k, v in sup[purpose.GPU_WINDOW].items() if k != "scope_sha256"}
    return digest(dict(settings=settings, supervisor=sup, launcher=launch))


def service_settings(root, delegation, channels):
    """Los montajes y los servicios son responsabilidad del administrador del host."""
    from src.tfg_phase0.pgx_operational_registry import protected_directory
    from src.tfg_phase0.pgx_shared_gpu import SharedWindow

    settings, supervisor, launcher = service_documents(root)
    authority = channels["authority_sha256"]
    window = SharedWindow(supervisor[purpose.GPU_WINDOW], scope_sha256=authority, purpose=purpose.GPU_PURPOSE)
    must(services_seal(settings, supervisor, launcher) == delegation["service_config"]
         and window.end == expiry(delegation["expires_at"]) and window.starts == expiry(delegation["starts_at"])
         and launcher["derivation_authority_sha256"] == supervisor["derivation_authority_sha256"] == authority
         and supervisor["continuous_stability"] is True and supervisor["runner_uid"] == 994
         and launcher["supervisor_uid"] == channels["supervisor_uid"] == 1000
         and channels["question_publisher_uid"] == channels["dispatch_publisher_uid"] == 0
         and supervisor["socket"] == channels["supervisor_socket"]
         and supervisor["outbox"] == channels["supervisor_outbox"]
         and supervisor["packets"] == launcher["packets"]
         and supervisor["lease_root"] == launcher["lease_root"]
         and supervisor["registry_sha256"] == launcher["registry_sha256"]
         and supervisor["derived_operations"] == launcher["derived_operations"]
         and supervisor["refinement"]["profiles"] == launcher["refinement_profiles"] == ["vlm-batch"]
         and sha256(bounded_file(supervisor["custody_receipt"], 0)).hexdigest() == delegation["custody"]
         and sha256(bounded_file(settings["mounts"], 0, limit=8*2**20)).hexdigest() == delegation["mounts"],
         DENIED)
    for folder in (settings["inboxes"], settings["grants"], channels["dispatch_bindings"],
                   channels["question_envelopes"], supervisor["derived_operations"]):
        protected_directory(folder, 0)
    window.check_time()
    return settings, supervisor


def session_spec(root, manifest, channels, observer, settings, supervisor, delegation, doc, inbox, state):
    sid, variant = doc["session_id"], doc["variant"]
    dialogue = variant in DIALOGUE_MODULES
    directory = Path(manifest["runtime"]["execution_directory"])
    assets = read_root(root / ("dialogue-assets.json" if dialogue else "control-assets.json"))
    must(digest(assets) == doc["fixed_inputs"]["native_assets"]
         and (not dialogue or digest(assets["dq_runtime"]) == delegation["dq_runtime"]), DENIED)
    runner = dict(runner_uid=994, requests=str(directory / "native/pgx-submissions/requests"),
                  sessions=str(directory / "native/expanded/sessions"), assets=assets,
                  campaign_manifest=str(root / "manifest.json"), campaign_channels=str(root / "runtime.json"))
    spec = dict(contract=purpose.DIALOGUE_SUPPLY if dialogue else purpose.TEXT_SUPPLY,
                issuer_sha256=digest(delegation), inputs=str(inbox), observer=None,
                runner_evidence=runner,
                native_mounts=dict(path=settings["mounts"], sha256=delegation["mounts"]),
                review_client=dict(state=supervisor["state"], outbox=supervisor["outbox"], supervisor_uid=1000),
                config=dict(approved_manifest=digest(doc), approved_permission=channels["session_authorities"][sid],
                            document=str(inbox / "scope.json"), permission=str(inbox / "permission.json"),
                            state=str(state), custody_sha256=delegation["custody"],
                            operations=supervisor["derived_operations"], bindings=channels["dispatch_bindings"],
                            packets=supervisor["packets"], packet_uid=1000))
    if dialogue:
        spec["operator_work"] = str(Path(delegation["operator_root"]) / sid)
        spec["observer"] = dict(sha256=observer["sha256"], grants=settings["grants"],
                                envelopes=channels["question_envelopes"], release_cache=settings["release_cache"],
                                answer_receipts=str(directory / "observer-receipts"))
        _store(inbox / "observer.manifest.json", observer)
        _store(inbox / "observer.budget.json", read_root(root / "observer.budget.json"))
    return spec


def visual_spec(spec, doc, permission, *, inbox, state):
    """La propuesta procede de next_refinement, nunca del proceso que solicita el lote."""
    proposal = read_root(state / "refinement.proposal.json")
    validate_budget(proposal)
    slot = proposal["stage_order"][0]["id"]
    must(slot in {f"vlm-e{i}" for i in range(4)}, DENIED)
    prefix = slot.removeprefix("vlm-")
    batch = visual_stage(doc, permission, request=read_root(inbox / (slot + ".request.json")),
                         pending=read_root(inbox / (slot + ".packet.json")),
                         handoff=read_root(state / (prefix + ".json"), 4*2**20),
                         terminal=read_root(state / "handoff.terminal.json")["terminal"])
    must(batch == proposal, DENIED)
    child = dict(permission, manifest_sha256=digest(batch))
    settings = dict(spec["config"], document=str(inbox / "visual.scope.json"),
                    permission=str(inbox / "visual.permission.json"), state=str(_workspace(state / "visual")),
                    approved_permission=digest(child), approved_manifest=digest(batch))
    must(digest(child) != digest(permission), DENIED)
    _store(Path(settings["operations"]) / (digest(permission) + ".visual.json"),
           dict(primary=digest(permission), session_id=doc["session_id"], visual=digest(child)))
    _store(inbox / "visual.scope.json", batch)
    _store(inbox / "visual.permission.json", child)
    return dict(contract="atlas-custodian-session/v1", config=settings, issuer_sha256=spec["issuer_sha256"],
                inputs=str(inbox), observer=None, native_mounts=spec["native_mounts"], review_client=spec["review_client"])


def released_stop(state, doc, permission, start, spec, result):
    """Solo un veto con liberación comprobada permite conciliar una fila fallida al reabrir."""
    from scripts.pgx_publish_reserved_operation import _ledger
    from src.tfg_phase0.pgx_operational_registry import SessionIssuer

    config = spec["config"]
    book = _ledger(dict(config, slot=None, envelope=None), 0)
    issuer = SessionIssuer(book, config["operations"], permission_sha256=config["approved_permission"],
                           issuer_sha256=spec["issuer_sha256"])
    slot = result["slot"]
    must(slot in {r["id"] for r in book.document["stage_order"]}
         and book.document["session_id"] == doc["session_id"]
         and book.state in {state, state / "visual"}, DENIED)
    _, _, path = book._files(slot)
    closed = book._read(path)
    issuer._check_veto(slot, closed)
    outcome = closed["terminal"]["status"]
    must((result["status"] == outcome == "TERMINAL_VETO") or
         (result["status"] in {"PGX_MEMORY_RECOVERY_EXHAUSTED", "PGX_QUESTION_ATTEMPTS_EXHAUSTED"}
          and outcome in {"MEMORY_STOP_AND_RELEASED", "REJECTED_AND_RELEASED"}), DENIED)
    _store(state / "stop.json", dict(start=start["sha256"], session_id=doc["session_id"],
           permission=permission, slot=slot, visual=book.state != state, closure=closed["sha256"],
           reason=result["status"]))


def settlement(terminal_path, start, state, permission, sid):
    """El ordinal solo avanza si coinciden el cierre del ejecutor y el de custodia."""
    terminal = decode(bounded_file(terminal_path, 994, limit=32*2**20))
    verify(terminal)
    must(terminal["start_sha256"] == start["sha256"], DENIED)
    if terminal["status"] not in VALID_STATES:
        if not (state / "stop.json").exists():
            return None
        stopped = read_root(state / "stop.json")
        folder = state / "visual" if stopped["visual"] else state
        slot = stopped["slot"]
        must(terminal["status"] == "failed" and terminal["result"] is None and terminal["error"]
             and terminal["diagnostic"]["session_id"] == sid == stopped["session_id"]
             and stopped["start"] == start["sha256"] and stopped["permission"] == permission
             and isinstance(slot, str) and slot.isascii() and slot.replace("-", "").isalnum(), DENIED)
        closed = read_root(folder / (slot + ".terminal.json"))
        verify(closed)
        must(closed["sha256"] == stopped["closure"], DENIED)
        return dict(start=start["sha256"], permission=permission, terminal=terminal["sha256"],
                    failed=digest(stopped))
    must(not os.path.lexists(state / "stop.json"), DENIED)
    result = terminal["result"]
    reject_ground_truth(result)
    order = result["final_order"]
    output = read_root(state / "top10.json", 4*2**20)
    top = output["top10"]
    from src.tfg_phase0.dialogue_continuity import PARTIAL_OUTCOME
    if terminal["status"] == PARTIAL_OUTCOME:
        detail = result["runtime"]
        must(output["continuation_sha256"] == digest(detail["dialogue_continuation"])
             and output["completed_rounds"] == detail["completed_rounds"], DENIED)
    else:
        must("continuation_sha256" not in output, DENIED)
    must(terminal["error"] is None and terminal["status"] == result.get("runtime", {}).get("outcome", "succeeded")
         and output["session_id"] == sid and output["variant"] == runtime.VARIANT_LABELS[start["job"]["variant"]]
         and len(order) == len(set(order)) == 50 and len(top) == 10
         and [r["candidate_id"] for r in top] == order[:10], DENIED)
    return dict(start=start["sha256"], permission=permission, terminal=terminal["sha256"], top10=digest(output))


def supply_next(root, manifest, channels, observer, plan, expected):
    """Un único escritor. Espera al ejecutor y deja el bloqueo al terminar la ventana."""
    from time import sleep
    from scripts.pgx_publish_reserved_operation import supply
    from src.tfg_phase0.factorial_execution import _paths, _run_identity, _verify_start
    from src.tfg_phase0.pgx_observer_dispatch import publish_observer_budget

    delegation, plans, permissions = plan
    settings, supervisor = service_settings(root, delegation, channels)
    operations = Path(supervisor["derived_operations"])
    queue = Path(settings["inboxes"])
    aggregate = channels["authority_sha256"]
    directory = Path(manifest["runtime"]["execution_directory"])
    stop = expiry(delegation["expires_at"])

    def live():
        _permit_live(operations, aggregate)
        must(digest(read_root(root / "approval.json")) == expected, DENIED)
        return datetime.now(timezone.utc) < stop

    must(live(), DENIED)
    _store(operations / (aggregate + ".campaign.json"), permissions)
    # El preflight del observador precede a la primera fila, incluso si es un control sin diálogo.
    first = next(doc for doc in plans.values() if doc["variant"] in DIALOGUE_MODULES)
    initial = _workspace(queue / first["session_id"], public=True)
    for name in ("observer.manifest.json", "observer.budget.json"):
        _store(initial / name, read_root(root / name))
    publish_observer_budget(initial, settings["grants"], fixed=first["fixed_inputs"],
                            observer_sha256=observer["sha256"], deadline=stop, timeout=120)
    for index, (sid, doc) in enumerate(plans.items()):
        start_path, terminal_path = _paths(directory, index)
        state = _workspace(root / sid)
        done = state / "settled.json"
        while not os.path.lexists(start_path):
            must(not os.path.lexists(terminal_path) and not os.path.lexists(done), DENIED)
            if not live():
                return dict(status="WINDOW_CLOSED", settled=index)
            sleep(1)
        start = decode(bounded_file(start_path, 994))
        _verify_start(start, _run_identity(manifest, index))
        if os.path.lexists(done) or os.path.lexists(state / "stop.json"):
            if not os.path.lexists(terminal_path):
                return dict(status="RECONCILE_TERMINAL", settled=index)
            marker = settlement(terminal_path, start, state, permissions[sid], sid)
            must(marker is not None, DENIED)
            _store(done, marker)
            _store(queue / sid / "settled.json", marker)
            continue
        if not live():
            return dict(status="WINDOW_CLOSED", settled=index)
        _permit_live(operations, permissions[sid])
        inbox = _workspace(queue / sid, public=True)
        spec = session_spec(root, manifest, channels, observer, settings, supervisor, delegation, doc, inbox, state)
        permission = _permission_fields(doc, delegation)
        must(digest(permission) == permissions[sid], DENIED)

        def check_campaign(slot):
            must(live(), DENIED)
            _permit_live(operations, permissions[sid])
            # Solo el cotejo CPU puede publicarse después del terminal del ejecutor.
            if os.path.lexists(terminal_path):
                must(slot == "handoff", "PGX_TERMINAL_ALREADY_PRESENT")
                closed = decode(bounded_file(terminal_path, 994, limit=32*2**20))
                verify(closed)
                must(closed["start_sha256"] == start["sha256"] and closed["status"] in VALID_STATES, DENIED)

        def serve(current):
            try:
                result = supply(current, custodian_uid=0, expected_sha256=digest(current), check_campaign=check_campaign)
            except Denied as error:
                if str(error) != "PGX_TERMINAL_ALREADY_PRESENT":
                    raise
                # Si el runner ya terminó y aún falta evidencia, no esperar el
                # resto de la ventana ni abrir otra reserva para suplirla.
                return dict(status="RECONCILE_TERMINAL")
            if result["status"] in {"TERMINAL_VETO", "PGX_MEMORY_RECOVERY_EXHAUSTED", "PGX_QUESTION_ATTEMPTS_EXHAUSTED"}:
                released_stop(state, doc, permissions[sid], start, current, result)
            return result

        if os.path.lexists(terminal_path):
            terminal = decode(bounded_file(terminal_path, 994, limit=32*2**20))
            verify(terminal)
            must(terminal["start_sha256"] == start["sha256"], DENIED)
            # Un terminal aislado nunca justifica la emisión retroactiva del permiso.
            if terminal["status"] not in VALID_STATES or not (state / "ct2l-e0.reserved.json").is_file():
                return dict(status="RECONCILE_TERMINAL", settled=index)
        _store(inbox / "scope.json", doc)
        _store(inbox / "permission.json", permission)
        _store(queue / f"{index:03d}.json", dict(session_id=sid, permission=permissions[sid]))
        result = serve(spec)
        if result["status"] != "SETTLED":
            return dict(status=result["status"], settled=index)
        if (state / "refinement.proposal.json").exists() and not (state / "top10.json").exists():
            must(live(), DENIED)
            _permit_live(operations, permissions[sid])
            visual = visual_spec(spec, doc, permission, inbox=inbox, state=state)
            result = serve(visual)
            if result["status"] != "SETTLED":
                return dict(status=result["status"], settled=index)
        while not os.path.lexists(terminal_path):
            if not live():
                return dict(status="WINDOW_CLOSED", settled=index)
            sleep(1)
        if not (state / "top10.json").exists():
            # Ya cerrado el VLM, conciliar el resultado. El libro conserva el permiso y sus terminales.
            result = serve(spec)
            must(result["status"] == "SETTLED", DENIED)
        marker = settlement(terminal_path, start, state, permissions[sid], sid)
        if marker is None:
            return dict(status="RECONCILE_TERMINAL", settled=index)
        _store(done, marker)
        _store(inbox / "settled.json", marker)
    return dict(status="SETTLED", settled=len(plans))


if __name__ == "__main__":
    main()
