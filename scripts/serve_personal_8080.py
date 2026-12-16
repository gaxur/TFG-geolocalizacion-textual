"""Pasarela de desarrollo personal, de un solo proceso, sobre un socket privado."""
import asyncio
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
import fcntl
import json
import logging
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import sys
from time import monotonic
from uuid import UUID

import httpx
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route
import uvicorn

from personal_8080_case import (
    ACTIVE_TEMPLATE, BASE, CONTROLLERS, CONTINUITY_TEMPLATE, DIALOGUE_ADDITIONAL_COHORT_TEMPLATE, DIALOGUE_BUFFER_REUSE_TEMPLATE,
    DIALOGUE_CONCRETE_QUESTION_TEMPLATES, DIALOGUE_CONTINUITY_TEMPLATE, DIALOGUE_CPU_PRIOR_ROUND_TEMPLATE,
    DIALOGUE_FORMAT_TEMPLATE, DIALOGUE_GB10_TEMPLATE, DIALOGUE_HYBRID_TEMPLATE,
    DIALOGUE_NORMALIZED_RETRY_FIRST_TEMPLATE, DIALOGUE_NORMALIZED_RETRY_TEMPLATE,
    DIALOGUE_PANEL_TEMPLATE, DIALOGUE_PORT_TEMPLATE, DIALOGUE_PREFAULT_TEMPLATE, DIALOGUE_REFERENCES_TEMPLATE,
    DIALOGUE_REJECTION_TEMPLATE, DIALOGUE_SEMANTIC_RETRY_TEMPLATE, DIALOGUE_SIX_TEMPLATE,
    DIALOGUE_TEMPLATE, DIALOGUE_VARIABLE_TEMPLATE,
    FIRST_CONTINUITY_TEMPLATE, FIRST_CPU_PRIOR_ROUND_TEMPLATE, FIRST_DIALOGUE_TEMPLATE, FIRST_GB10_TEMPLATE,
    EXTERIOR_REFINEMENT_TEMPLATES, FIRST_LITERAL_REFINEMENT_TEMPLATE, FIRST_TRIPLE_DIALOGUE_TEMPLATE,
    LITERAL_REFINEMENT_TEMPLATE, MODULES, ORIGIN, QUALIFIED_LITERAL_REFINEMENT_TEMPLATE, REVIEW_SOURCES, ROOT, TEMPLATE, WEB,
    launch, prepare, read, seal, template_for, valid_modules,
)
from personal_8080_stability import prepare_headroom, verified_recovery
from personal_shared_gpu import probe as gpu_probe
from serve_personal_review_gateway import fail, gateway

sys.path.insert(0, str(ROOT))
from src.tfg_phase0 import qwen_cartographic_lexicon as lexicon
from backend.atlas_api.dialogue_sessions import public
from backend.atlas_api.dialogue_literal_refinement_view import personal_view
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion, excludes_photo

START = "/api/v1/dialogue/interactive/sessions"
SESSIONS = "/api/v1/dialogue/sessions/"
CLOSED = {"stopped", "completed", "cancelled"}
lock = asyncio.Lock()
# Un solo inicio bajo lock. Nunca guardar la descripción ni publicar telemetría privada.
start_progress = {}
# Hasta cuatro ventanas completas si cambia PSI al final de la admisión.
# El límite solo cubre la espera previa al primer arranque.
STABILITY_TIMEOUT = 260


def gateway_version():
    scripts = Path(__file__).parent
    digest = sha256()
    for name in ("serve_personal_8080.py", "serve_personal_review_gateway.py", "personal_8080_case.py",
                 "personal_8080_stability.py", "personal_memory_policy.py", "personal_shared_gpu.py"):
        digest.update(sha256((scripts / name).read_bytes()).digest())
    digest.update(sha256((scripts / "probe_qwen3_safetensors_dropbehind.py").read_bytes()).digest())
    for name in ("dialogue_personal_branch.py", "dialogue_personal_view.py", "dialogue_coverage_view.py",
                 "dialogue_continuity_view.py", "dialogue_literal_refinement_view.py", "dialogue_sessions.py",
                 "dialogue_passive_window.py"):
        digest.update(sha256((ROOT / "backend/atlas_api" / name).read_bytes()).digest())
    for module in REVIEW_SOURCES:
        digest.update(sha256(ROOT.joinpath(*module.split(".")).with_suffix(".py").read_bytes()).digest())
    return digest.hexdigest()


LOADED_VERSION = gateway_version()


def now():
    return datetime.now(timezone.utc)


def packets():
    return WEB.glob("sessions/*")


def pending_questions():
    for packet in packets():
        permit = read(packet / "permiso-personal.json")
        if now() >= datetime.fromisoformat(permit["last_new_stage"]):
            continue
        parent = permit["start"]["id"]
        for name in CONTROLLERS:
            checkpoint = packet / name / "expanded/sessions" / f"{parent}.json"
            if checkpoint.exists():
                state = read(checkpoint)
                if state["status"] == "awaiting_question_review":
                    public_id = state.get("personal_branch", {}).get("id", parent)
                    print(f"Q{state['round'] + 1}  {public_id}  {packet / name}  sesión interna {parent}")


def packet_for(sid):
    # La profundidad de los expedientes está fijada por el controlador calificado.
    return BASE / ("consulta-personal-8080-" + sid)


def uuid_string(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value
    except ValueError:
        return False


def unresolved(state):
    """Una cancelación en espera puede conservar la etapa que nunca se lanzó."""
    if state["status"] not in CLOSED:
        return True
    if not state.get("pending"):
        return False
    events = state.get("events", [])
    cancelled_before_start = (
        state["status"] == "cancelled" and state.get("stop_code") == "USER_CANCELLED"
        and state["pending"].get("ready_file") is None
        and len(events) >= 2 and events[-2]["status"] == "awaiting_execution_window"
        and events[-1]["status"] == "cancelled" and events[-1]["code"] == "USER_CANCELLED"
        and all((row.get("terminal") or {}).get("released") is True for row in state["workers"])
    )
    return not cancelled_before_start


@lru_cache(maxsize=1024)
def checkpoint_open(file, identity):
    # Guardar solo la decisión. Cada escritura, cambio de inodo o de metadatos
    # exige otra lectura. La liberación siempre se acredita desde los recibos.
    return unresolved(read(file))


def active(packet):
    permit = read(packet / "permiso-personal.json")
    sid = permit["start"]["id"]
    for name in CONTROLLERS:
        file = packet / name / "expanded/sessions" / (sid + ".json")
        if file.exists():
            info = file.stat()
            if checkpoint_open(file, (info.st_dev, info.st_ino, info.st_ctime_ns, info.st_mtime_ns, info.st_size)):
                # Una ventana caducada ya no puede lanzar otra etapa. Si aún
                # conserva un proceso o reserva, debe seguir bloqueando el corte.
                if now() < datetime.fromisoformat(permit["deadline"]):
                    return True
                unit = packet / name / "unidad.txt"
                if unit.exists():
                    if subprocess.run(["systemctl", "--user", "is-active", "--quiet",
                                       unit.read_text().strip()]).returncode == 0:
                        return True
    return False


def retire_exited_unit(group, claim, execution):
    # RemainAfterExit puede recrear un cgroup vacío tras la liberación.
    unit = f"atlas-dq56-{claim['operation_id']}.service"
    if not uuid_string(claim["operation_id"]) or group.name != unit:
        return
    expected = {"ActiveState": "active", "SubState": "exited", "Transient": "yes", "RemainAfterExit": "yes",
                "MainPID": "0", "ControlPID": "0", "Description": "Atlas DQ56 " + claim["operation_sha256"],
                "InvocationID": execution["execution_id"], "ControlGroup": execution["cgroup_path"]}
    show = subprocess.run(["systemctl", "--user", "show", unit, "--property=" + ",".join(expected)],
                          capture_output=True, text=True, check=True)
    if dict(line.split("=", 1) for line in show.stdout.splitlines()) != expected:
        return
    if group.is_dir() and "populated 0" in (group / "cgroup.events").read_text().splitlines():
        subprocess.run(["systemctl", "--user", "stop", unit], check=True)


def no_dq56_unit(operation_id):
    show = subprocess.run(["systemctl", "--user", "show", f"atlas-dq56-{operation_id}.service",
                           "--property=LoadState,ActiveState"], capture_output=True, text=True, timeout=5)
    return set(show.stdout.splitlines()) == {"LoadState=not-found", "ActiveState=inactive"}


def interrupted_question_closed(case, worker, lease):
    """Coteja un plan DQ interrumpido y su liberación o ausencia de despacho."""
    from src.tfg_phase0.dialogue_text_blocks import digest

    operation = worker["operation"]
    oid, sid, index = (operation[key] for key in ("operation_id", "session_id", "round"))
    if (worker["status"] != "interrupted" or operation["stage"] != "question"
            or not uuid_string(sid) or not uuid_string(oid) or index not in (0, 1, 2)):
        return False
    pattern = f"question-work/{sid}/dq-q{index + 1}-slot*/packets/*/pending.json"
    matched = []
    for path in case.glob(pattern):
        packet = path.parent
        data = read(path)
        expected, plan = data["expected"], data["plan"]
        if expected["operation_id"] != oid:
            continue
        key = digest(expected)
        if (key != packet.name or plan["operation_sha256"] != key
                or expected["input"]["pgx_session_id"] != sid or expected["stage"] != f"E{index}"
                or expected["component"] != "dq_pilot"):
            return False
        matched.append((packet, key))
    reason = worker.get("reason") or ""
    sealed_asset_prefix = "Activo sellado divergente: "
    if not matched and (reason == "Presupuesto de pared agotado" or reason.startswith(sealed_asset_prefix)):
        # Ambos controles se ejecutan antes de crear el directorio del primer intento.
        workspace = case / "question-work" / sid
        prepared = workspace / "sessions" / (sid + ".json")
        if not prepared.is_file() or not (case / "scope.json").is_file():
            return False
        snapshot = read(prepared)
        event = (snapshot.get("events") or [{}])[-1]
        if (snapshot.get("id") != sid or snapshot.get("status") != "question"
                or snapshot.get("round") != index or event.get("status") != "question"
                or event.get("round") != index or not event.get("at")
                or any(workspace.glob(f"dq-q{index + 1}-slot*"))):
            return False
        scope = read(case / "scope.json")
        if reason == "Presupuesto de pared agotado":
            remaining = datetime.fromisoformat(scope["deadline"]) - datetime.fromisoformat(event["at"])
            if remaining.total_seconds() > 500:
                return False
        else:
            from personal_8080_case import binding

            name = reason.removeprefix(sealed_asset_prefix)
            assets = [scope.get("dq_launcher"), scope.get("clip_audit_parent"),
                      *scope.get("language_admission_sources", []), *scope.get("historical_sources", {}).values()]
            try:
                if ((snapshot.get("workers") or [{}])[-1].get("operation") != operation or not any(
                        Path(asset["path"]).name == name and binding(Path(asset["path"])) == asset
                        for asset in assets if asset)):
                    return False
            except (OSError, ValueError, KeyError, TypeError):
                return False
        return (not (lease / "owner.json").exists()
                and not any(read(p).get("operation_id") == oid for p in lease.glob("*.claim.json"))
                and no_dq56_unit(oid))
    if not matched and reason == "El tercer intento requiere un recibo sellado de los dos fallos":
        # El constructor pudo dejar el plan pendiente, pero nunca devolver una
        # autorización al despachador. Exigir las pruebas de las dos salidas.
        from personal_8080_case import binding

        slot = case.resolve(strict=True) / "question-work" / sid / f"dq-q{index + 1}-slot3"
        drafts = list((slot / "packets").iterdir())
        if (len(drafts) != 1 or drafts[0].is_symlink() or not drafts[0].is_dir()
                or {p.name for p in drafts[0].iterdir()} != {"packet"}
                or (slot / "native-state").exists() or (slot / "dispatch.json").exists()
                or (slot / "native.json").exists() or (lease / "owner.json").exists()
                or read(slot / "preparation.json")["status"] != "FAILED"):
            return False
        key = drafts[0].name
        inner = drafts[0] / "packet"
        draft = read(inner / "plan.pending.json")
        plan = draft["plan"]
        proof = read(slot / "contingency-recovery.json")
        if (draft["approved"] is not False or draft["gpu_authorized"] is not False
                or digest(plan) != draft["plan_sha256"] or plan["operation_sha256"] != key
                or plan["operation_id"] != oid or plan["session_id"] != "dq-dev-b-flexible-" + oid
                or plan["stage"] != f"E{index}" or (inner / "request.json").is_symlink()
                or plan["request_sha256"] != binding(inner / "request.json")["sha256"]
                or proof["attempt"] != 3 or proof["round"] != index + 1 or len(proof["previous"]) != 2):
            return False
        previous = []
        for attempt, rec in enumerate(proof["previous"], 1):
            native = slot.with_name(f"dq-q{index + 1}-slot{attempt}") / "native.json"
            terminal = read(native)
            prior = terminal["operation_sha256"]
            release = lease / (prior + ".release.json")
            if (not re.fullmatch("[0-9a-f]{64}", prior) or binding(native) != rec["terminal"]
                    or rec["release"] != binding(release) or rec["status"] != terminal["status"]
                    or rec["local_rejection"]["status"] != "REJECTED"
                    or read(release)["terminal_sha256"] != digest(terminal)
                    or read(release)["cgroup_state"] != "removed"):
                return False
            previous.append(prior)
        return (len(set(previous)) == 2 and key not in previous and no_dq56_unit(oid)
                and not any((lease / f"{key}.{kind}.json").exists() for kind in ("claim", "execution", "release"))
                and not any(read(p).get("operation_id") == oid for p in lease.glob("*.claim.json")))
    if not matched and worker.get("reason") == "Historial de rechazos fuera del presupuesto":
        # La validación del historial se ejecuta en preparación, antes de sellar o reclamar un paquete.
        slots = case.glob(f"question-work/{sid}/dq-q{index + 1}-slot*/preparation.json")
        aborted = [path for path in slots if read(path).get("status") == "FAILED"
                   and (path.parent / "packets").is_dir()
                   and not any((path.parent / "packets").iterdir())
                   and not (path.parent / "native-state").exists()]
        return (len(aborted) == 1 and not (lease / "owner.json").exists()
                and not any(read(path).get("operation_id") == oid for path in lease.glob("*.claim.json"))
                and no_dq56_unit(oid))
    if len(matched) != 1:
        return False
    packet, key = matched[0]
    release = lease / f"{key}.release.json"
    if release.is_file():
        decision = packet.parents[1] / "native-state" / key
        proof, outcome = read(release), read(decision / "decision.json")
        claim = read(lease / f"{key}.claim.json")
        execution = read(lease / f"{key}.execution.json")
        observed = (read(decision / "recovery-release.json") if (decision / "recovery-release.json").is_file()
                    else outcome["postflight"])
        return (proof["lease"] == claim and claim["operation_id"] == oid and claim["operation_sha256"] == key
                and execution["lease_id"] == claim["lease_id"] and proof["execution_id"] == execution["execution_id"]
                and proof["cgroup_state"] == "removed" and observed["resource_release_verified"] is True
                and proof["postflight_sha256"] == digest(observed)
                and proof["terminal_sha256"] == digest(outcome["terminal"]))
    if (any((packet / name).exists() for name in ("dispatch-intent.json", "execution", "dq56-control"))
            or any((lease / f"{key}.{kind}.json").exists() for kind in ("claim", "execution"))):
        return False
    return no_dq56_unit(oid)


def interrupted_retrieval_closed(case, worker, lease):
    """Acredita un veto de CT2L antes de adquirir StageLease."""
    from src.tfg_phase0.dialogue_text_blocks import digest

    operation = worker["operation"]
    oid, sid, index = (operation[key] for key in ("operation_id", "session_id", "round"))
    if (worker["status"] != "interrupted" or worker.get("reason") != "preflight no superado"
            or operation["stage"] != "retrieval" or not uuid_string(sid) or not uuid_string(oid)
            or index not in range(4)):
        return False
    pattern = f"native-dispatch/*/{sid[:8]}/{oid}/ct2l-e{index}/packets/*/pending.json"
    paths = list(case.glob(pattern))
    if len(paths) != 1:
        return False
    pending, = paths
    packet = pending.parent
    directory = packet.parents[1]
    try:
        data = read(pending)
        expected, plan = data["expected"], data["plan"]
        intent = read(packet / "dispatch-intent.json")
        key = digest(expected)
        if (key != packet.name or plan["operation_sha256"] != key or intent["plan_sha256"] != digest(plan)
                or intent["operation"] != operation or expected["operation_id"] != oid
                or expected["session_id"] != sid or expected["stage"] != f"E{index}"
                or expected["component"] != "crosstext2loc" or expected["ground_truth_used"] is not False
                or read(directory / "dispatch.json")["status"] != "FAILED"):
            return False
    except (OSError, ValueError, KeyError, TypeError):
        return False
    state = directory / "state" / key
    if (not state.is_dir() or not (state / "supervisor.lock").is_file()
            or any(item.name != "supervisor.lock" for item in state.iterdir())
            or any(os.path.lexists(packet / name) for name in ("execution", "dq56-control", "inbox"))
            or (lease / "owner.json").exists()
            or any(os.path.lexists(lease / f"{key}.{kind}.json") for kind in ("claim", "execution", "release"))
            or any(read(path).get("operation_id") == oid for path in lease.glob("*.claim.json"))):
        return False
    return no_dq56_unit(oid)



def cancelled_text_preparation(case, worker, lease, receipt):
    """Cotejar la antigua carrera entre la preparación de Qwen y la cancelación."""
    from personal_8080_case import binding
    from personal_8080_stability import verify_not_dispatched
    from src.tfg_phase0.dialogue_text_blocks import digest

    op = worker["operation"]
    sid, oid = op["session_id"], op["operation_id"]
    state = read(case / "expanded/sessions" / f"{sid}.json")
    if (state["id"] != sid or state["status"] != "stopped" or state["stop_code"] != "WORKER_INTERRUPTED"
            or state["workers"][-1:] != [worker] or state.get("pending")
            or [e["status"] for e in state["events"][-3:]] != ["text", "cancelling", "stopped"]
            or worker.get("reason") != "Operación fuera de la variante declarada"):
        return False
    # La pasarela accede por sessions/<UUID>. El acta guarda la ruta física del controlador.
    directory = case.parent.resolve(strict=True) / case.name / receipt.parent.relative_to(case)
    scope = read(directory / "scope.json")
    pending = list(directory.glob("packets/*/pending.json"))
    if (len(pending) != 1 or scope["operation"] != op or scope["maximum_launches"] != 1
            or scope["plan"] != binding(pending[0])):
        return False
    packet = pending[0].parent
    data = read(pending[0])
    expected = data["expected"]
    key = digest(expected)
    if (data["plan"]["operation_sha256"] != key or expected["operation_id"] != oid
            or expected["session_id"] != "dq-iterative-" + sid or expected["stage"] != f"E{op['round']}"
            or expected["component"] != "qwen" or expected["ground_truth_used"] is not False
            or scope["mount"] != binding(packet / "mount.json")
            or read(packet / "mount.json")["operation_sha256"] != key
            or {p.name for p in directory.iterdir()} != {"packets", "preparation.json", "scope.json",
                                                         "mounts.json", "offline-plan.json"}
            or list((directory / "packets").iterdir()) != [packet]
            or {p.name for p in packet.iterdir()} != {"authorization.operator.json", "pending.json", "mount.json"}):
        return False
    verify_not_dispatched(packet, key, lease)
    return (not any(read(path).get("operation_id") == oid for path in lease.glob("*.claim.json"))
            and no_dq56_unit(oid))


def interrupted_text_preparation_closed(case, worker, lease):
    """Comprueba una preparación interrumpida antes de iniciar Qwen."""
    operation = worker["operation"]
    oid, sid, index = (operation[key] for key in ("operation_id", "session_id", "round"))
    if (worker["status"] != "interrupted" or operation["stage"] != "text"
            or not uuid_string(sid) or not uuid_string(oid) or index not in range(4)):
        return False
    matches = list(case.glob(f"native-dispatch/*/{sid[:8]}/{oid}/qwen-e{index}/preparation.json"))
    if len(matches) != 1:
        return False
    [receipt] = matches
    try:
        preparation = read(receipt)
        if preparation.get("status") == "SUCCEEDED":
            return cancelled_text_preparation(case, worker, lease, receipt)
        return (preparation.get("status") == "FAILED"
                and set(receipt.parent.iterdir()) == {receipt}
                and not (lease / "owner.json").exists()
                and not any(read(path).get("operation_id") == oid for path in lease.glob("*.claim.json"))
                and no_dq56_unit(oid))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def interrupted_visual_closed(case, worker, lease):
    """Una sesión histórica conserva el error aunque el supervisor ya acreditó el cierre."""
    operation = worker["operation"]
    oid, sid = operation["operation_id"], operation["session_id"]
    if (operation["stage"] != "vlm" or not uuid_string(oid) or not uuid_string(sid)
            or worker.get("status") != "RELEASE_UNVERIFIED" or (lease / "owner.json").exists()):
        return False
    try:
        [path] = (case / "expanded/operations" / oid).glob("*/pending.json")
        packet = path.parent
        expected = read(path)["expected"]
        native = expected["operation_id"]
        if (not uuid_string(native) or packet.name != native or expected["component"] != "qwen3_vl_final"
                or expected["mode"] != "real" or expected["session_id"] != "dq-iterative-" + sid
                or expected["stage"] != f"E{operation['round']}" or expected["ground_truth_used"] is not False
                or expected["input"]["operation_input_sha256"] != operation["input_sha256"]
                or expected["input"]["parent_operation_id"] != oid):
            return False
        return verified_recovery(packet, lease, expected, read(packet / "inbox/terminals" / (native + ".json")))
    except (OSError, KeyError, TypeError, ValueError):
        return False


def verify_idle(*, retire_exited=False, selected=None):
    from personal_8080_case import ROOT
    lease = ROOT / ".runtime/stagelease"
    ids = set()
    operations = set()
    with (lease / "lease.lock").open("rb") as file:
        fcntl.flock(file, fcntl.LOCK_SH)
        if (lease / "owner.json").exists():
            raise SystemExit("Hay una reserva StageLease activa.")
        for packet in packets() if selected is None else selected:
            if active(packet):
                raise SystemExit("La consulta sigue abierta. Finaliza o cancela desde el navegador.")
            permit = read(packet / "permiso-personal.json")
            sid = permit["start"]["id"]
            for session_id in (sid, permit["branch"]):
                ids.update((session_id, "dq-iterative-" + session_id))
            for name in CONTROLLERS:
                statefile = packet / name / "expanded/sessions" / (sid + ".json")
                if not statefile.exists():
                    continue
                state = read(statefile)
                workers = [*state["workers"], *(item["attempt"] for attempts in
                           state.get("question_recoveries", {}).values() for item in attempts)]
                operations.update(w["operation"]["operation_id"] for w in workers)
                if any(w["operation"]["session_id"] != sid
                       or ((w.get("terminal") or {}).get("released") is not True
                       and not (interrupted_question_closed(packet / name, w, lease)
                                or interrupted_retrieval_closed(packet / name, w, lease)
                                or interrupted_visual_closed(packet / name, w, lease)
                                or interrupted_text_preparation_closed(packet / name, w, lease)))
                       for w in workers):
                    raise SystemExit("Falta acreditar el cierre de un worker personal.")
        if not ids:
            return
        for path in lease.glob("*.claim.json"):
            claim = read(path)
            if claim["session_id"] not in ids and claim.get("operation_id") not in operations:
                continue
            key = claim["operation_sha256"]
            if path.name != key + ".claim.json":
                raise SystemExit("Identidad de reserva divergente.")
            release = read(lease / (key + ".release.json"))
            execution = read(lease / (key + ".execution.json"))
            group = Path("/sys/fs/cgroup") / execution["cgroup_path"].lstrip("/")
            if (release["lease"] != claim or release["cgroup_state"] != "removed" or
                    release["execution_id"] != execution["execution_id"] or execution["lease_id"] != claim["lease_id"]
                    or ".." in group.parts):
                raise SystemExit("El recibo o el cgroup de una operación personal divergen.")
            if retire_exited and group.exists():
                retire_exited_unit(group, claim, execution)
            if group.exists():
                raise SystemExit("El cgroup de la operación personal sigue presente.")


def controller_unit(case, sid):
    """Solo una unidad transitoria del expediente con el controlador como único proceso."""
    tag = case.name.split("-")[0]
    unit = f"atlas-tfg-v08-{tag}-{sid[:8]}.service"
    if (case.name not in CONTROLLERS or not uuid_string(sid)
            or (case / "unidad.txt").read_text().strip() != unit):
        return None
    ctl = ["systemctl", "--user", "show", unit,
           "--property=MainPID,ControlGroup,ActiveState,SubState,Transient"]
    response = subprocess.run(ctl, capture_output=True, text=True, timeout=5, check=True)
    fields = dict(line.split("=", 1) for line in response.stdout.splitlines())
    pid = fields["MainPID"]
    group = (case / "controlador-cgroup.txt").read_text().strip()
    if (not pid.isdecimal() or int(pid) <= 1 or not group.startswith("/") or ".." in Path(group).parts
            or Path(group).name != unit or fields != dict(MainPID=pid, ControlGroup=group, ActiveState="active",
                                                        SubState="running", Transient="yes")):
        return None
    processes = Path("/sys/fs/cgroup") / group.lstrip("/") / "cgroup.procs"
    if processes.read_text().split() != [pid]:
        return None
    argv = (Path("/proc") / pid / "cmdline").read_bytes().decode().strip("\0").split("\0")
    socket_dir = (case / "socket-dir.txt").read_text().strip()
    if (argv[1:] != ["-B", str(case / "serve.py"), socket_dir]
            or source_socket(case) != Path(socket_dir) / "api.sock"):
        return None
    return unit


def unstarted_ordinary(packet, permit):
    """Un formulario sin admisión ni actividad puede volver a arrancar su controlador."""
    if not permit.get("ordinary_profile"):
        return False
    for name in CONTROLLERS:
        case = packet / name
        sessions = ("expanded/sessions", "history/sessions")
        for area in (*sessions, "expanded/operations", "history/operations", "native-dispatch", "question-work"):
            directory = case / area
            if (directory.is_symlink() or directory.parent.is_symlink()
                    or case.is_symlink() or not directory.is_dir()):
                return False
            for entry in directory.iterdir():
                # El servicio abre el lock al arrancar, antes de admitir una consulta.
                if area not in sessions or entry.name != ".service.lock":
                    return False
                info = entry.lstat()
                if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                        or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size != 0 or info.st_nlink != 1):
                    return False
    return True


def retire_closed_controllers(exclude=None):
    """Bajo la exclusión de admisión, conservar cada archivo y las ofertas de revisión pendientes."""
    ctl = ["systemctl", "--user"]
    running = subprocess.run([*ctl, "list-units", "atlas-tfg-v08-*.service", "--state=running",
                              "--plain", "--no-legend", "--no-pager"], capture_output=True,
                             text=True, timeout=5, check=True)
    live = {line.split()[0] for line in running.stdout.splitlines() if line.strip()}
    if not live:
        return
    candidates = []
    for entry in packets():
        sid = entry.name
        if sid == exclude or not any(unit.endswith(f"-{sid[:8]}.service") for unit in live):
            continue
        packet = entry.resolve(strict=True)
        if packet != packet_for(sid):
            continue
        permit = read(packet / "permiso-personal.json")
        if (permit["start"]["id"] != sid or permit["campaign_authorized"] is not False
                or permit["ground_truth_used"] is not False):
            continue
        states = [read(file) for name in CONTROLLERS
                  if (file := packet / name / "expanded/sessions" / f"{sid}.json").exists()]
        if any(s["id"] != sid or unresolved(s) for s in states):
            continue
        if (not states and not unstarted_ordinary(packet, permit)
                or states and states[-1].get("stop_code") == "TEXT_UNVERIFIED"):
            # Conservar las ofertas de revisión y cualquier arranque ambiguo.
            if now() < datetime.fromisoformat(permit["last_new_stage"]):
                continue
        candidates.append(packet)
    if not candidates:
        return
    verify_idle(retire_exited=True, selected=candidates)
    with (ROOT / ".runtime/stagelease/lease.lock").open("rb") as gate:
        fcntl.flock(gate, fcntl.LOCK_SH | fcntl.LOCK_NB)
        if os.path.lexists(ROOT / ".runtime/stagelease/owner.json"):
            return
        units = []
        for packet in candidates:
            sid = read(packet / "permiso-personal.json")["start"]["id"]
            for name in CONTROLLERS:
                case = packet / name
                if (case / "unidad.txt").exists() and (case / "unidad.txt").read_text().strip() in live:
                    if unit := controller_unit(case, sid):
                        units.append(unit)
        if units:
            subprocess.run([*ctl, "stop", *units], check=True, timeout=40)
            logging.info("Retirados %d controladores cerrados del 8080", len(units))


@contextmanager
def admission():
    with (WEB / "admission.lock").open("a") as file:
        fcntl.flock(file, fcntl.LOCK_SH | fcntl.LOCK_NB)
        yield


def source_socket(case):
    return Path(read(case / "endpoints.json")["uds"])


async def controller_ready(case):
    endpoint = case / "endpoints.json"
    if not endpoint.exists():
        return False
    try:
        transport = httpx.AsyncHTTPTransport(uds=str(source_socket(case)))
        async with httpx.AsyncClient(transport=transport, timeout=4) as client:
            response = await client.get("http://localhost/api/v1/dialogue/settings")
        response.raise_for_status()
    except httpx.TransportError:
        return False
    settings = response.json()
    if (settings.get("source") != "supervised" or not all(settings.get(k) is True for k in
            ("available", "interactive_available", "dialogue_available", "refinement_available"))
            or settings.get("profile") != read(case / "protocol.json")["expected_profile"]):
        raise ValueError("El perfil efectivo difiere del autorizado.")
    return True


def require_origin(request):
    headers = request.headers
    return (headers.getlist("host") == ["127.0.0.1"] and headers.getlist("origin") == [ORIGIN]
            and headers.getlist("x-forwarded-proto") == ["http"]
            and headers.getlist("x-forwarded-host") in ([], ["127.0.0.1"])
            and headers.getlist("sec-fetch-site") == ["same-origin"])


def stopped_note(case, state):
    """Causas públicas contrastadas. Las rutas y telemetría permanecen privadas."""
    if state.get("status") != "stopped" or not state.get("workers"):
        return None
    last = state["workers"][-1]
    terminal = last.get("terminal") or {}
    if terminal.get("released") is not True:
        return None
    if state["stop_code"] == "PREFLIGHT_FAILED" and terminal.get("reason") in {
            "Sin ventana vigente de estabilidad antes del claim",
            "La ventana de estabilidad cambió durante el preflight",
            "Cambió la estabilidad durante el preflight nativo"}:
        return ("Los recursos no se mantuvieron estables el tiempo necesario. "
                "La etapa no llegó a iniciarse. Puedes volver a usar tu descripción.")
    if state["stop_code"] == "INCOMPLETE_PANEL" and terminal.get("reason") == "Panel sin cotejo exterior a tiempo":
        return ("No se pudo completar a tiempo la verificación de las fotografías. "
                "Puedes volver a usar tu descripción.")
    if state["stop_code"] != "FAILED" or last["operation"]["stage"] != "text":
        return None
    native = (terminal.get("telemetry") or {}).get("supervisor_terminal") or {}
    key = native.get("operation_sha256", "")
    if not re.fullmatch(r"[a-f0-9]{64}", key) or native.get("operation_id") != last["operation"]["operation_id"]:
        return None
    from src.tfg_phase0.dialogue_text_blocks import digest
    try:
        decision, = (case / "native-dispatch").glob(f"*/*/*/*/native-state/{key}/decision.json")
        data = read(decision)
        if (data["terminal"] != native or native["status"] != "FAILED"
                or digest(data["postflight"]) != native["evidence"]["postflight_sha256"]):
            return None
        if data["postflight"]["stop_reason"] == "foreign_cuda_or_ollama":
            return ("El supervisor interrumpió la interpretación al detectar otro uso de los recursos de cálculo. "
                    "Se conserva la descripción para iniciar una consulta nueva.")
        if data["postflight"]["stop_reason"] is None:
            snapshot = data["postflight"].get("host_snapshot") or {}
            if (data["postflight"].get("resource_release_verified") is False
                    and snapshot.get("blocking_vmstat_deltas")):
                return ("La búsqueda se detuvo porque la memoria dejó de estar estable al cerrar la interpretación. "
                        "Puedes volver a usar la descripción cuando los recursos estén disponibles.")
            packet = decision.parents[2] / "packets" / key
            expected = read(packet / "pending.json")["expected"]
            completion = read(packet / "execution/qwen-completion.json")
            if (digest(expected) == key == completion["operation_sha256"] and expected["component"] == "qwen"
                    and expected["cartographic_fidelity"]["format"]["grammar_sha256"] == completion["grammar_sha256"]
                    and completion["stop_reason"] == "token_limit" and completion["token_limit_reached"] is True
                    and completion["parser_can_end"] is False):
                return ("La interpretación se interrumpió antes de completar la traducción. "
                        "Puedes volver a usar la descripción o dividirla en frases más breves.")
    except (ValueError, KeyError, OSError, TypeError):
        return None
    return None


def execution_note(sid, stage):
    """Estado orientativo. No concede una reserva ni anticipa el resultado."""
    if stage not in {"text", "retrieval", "question", "vlm", "osm", "awaiting_question_review"}:
        return None
    try:
        claim = read(ROOT / ".runtime/stagelease/owner.json")
    except FileNotFoundError:
        if stage == "osm":
            return "Se están preparando y contrastando las observaciones del mapa."
        if stage in {"question", "text", "vlm"}:
            return "La etapa incluye preparación, comprobación de estabilidad y revisión de la salida."
        return None
    if (stage == "question" and claim.get("component") == "dq_pilot"
            and claim["session_id"] == "dq-dev-b-flexible-" + claim.get("operation_id", "")):
        return "El generador de preguntas está en ejecución bajo supervisión."
    if claim["session_id"] not in (sid, "dq-iterative-" + sid):
        return "Los recursos compartidos están ocupados. Se mantiene la supervisión."
    return "La etapa tiene los recursos reservados hasta que se confirme su cierre."


async def session_route(packet, request):
    permit = read(packet / "permiso-personal.json")
    parent, branch = (packet / name for name in CONTROLLERS)
    continuous = template_for(permit) in {
        FIRST_CONTINUITY_TEMPLATE, CONTINUITY_TEMPLATE, FIRST_LITERAL_REFINEMENT_TEMPLATE, LITERAL_REFINEMENT_TEMPLATE,
        QUALIFIED_LITERAL_REFINEMENT_TEMPLATE, *EXTERIOR_REFINEMENT_TEMPLATES, FIRST_DIALOGUE_TEMPLATE, DIALOGUE_PORT_TEMPLATE,
        DIALOGUE_PANEL_TEMPLATE, DIALOGUE_FORMAT_TEMPLATE, DIALOGUE_SIX_TEMPLATE, DIALOGUE_HYBRID_TEMPLATE,
        DIALOGUE_TEMPLATE, FIRST_TRIPLE_DIALOGUE_TEMPLATE, DIALOGUE_VARIABLE_TEMPLATE, DIALOGUE_CONTINUITY_TEMPLATE,
        DIALOGUE_REFERENCES_TEMPLATE, DIALOGUE_REJECTION_TEMPLATE, FIRST_CPU_PRIOR_ROUND_TEMPLATE, DIALOGUE_CPU_PRIOR_ROUND_TEMPLATE,
        FIRST_GB10_TEMPLATE, DIALOGUE_GB10_TEMPLATE, DIALOGUE_PREFAULT_TEMPLATE, DIALOGUE_BUFFER_REUSE_TEMPLATE,
        DIALOGUE_SEMANTIC_RETRY_TEMPLATE, DIALOGUE_NORMALIZED_RETRY_FIRST_TEMPLATE, DIALOGUE_NORMALIZED_RETRY_TEMPLATE,
        DIALOGUE_ADDITIONAL_COHORT_TEMPLATE, *DIALOGUE_CONCRETE_QUESTION_TEMPLATES,
    }
    clarification = None if continuous else text_clarification
    app = gateway(parent, branch, permit["branch"], source_socket(parent), published_origin=ORIGIN,
                  clarify_answer=clarification)
    response = await app.routes[0].endpoint(request)
    if request.method == "GET" and not request.url.query and response.status_code == 503:
        target = request.scope["path"].removeprefix(SESSIONS).split("/")
        if target[0] in {permit["start"]["id"], permit["branch"]}:
            return await asyncio.to_thread(archived_read, packet, permit, target)
    if request.method != "GET" or request.scope["path"] != SESSIONS + permit["start"]["id"]:
        return response
    snapshot = parent / "aclaracion-publica.json"
    if response.status_code == 200:
        view = json.loads(response.body)
        if view.get("status") == "stopped" and view.get("stop_code") in {"FAILED", "PREFLIGHT_FAILED", "INCOMPLETE_PANEL"}:
            checkpoint = read(parent / "expanded/sessions" / (view["id"] + ".json"))
            if message := stopped_note(parent, checkpoint):
                return JSONResponse({**view, "stop_message": message}, headers={"Cache-Control": "no-store"})
        if note := execution_note(permit["start"]["id"], view.get("status")):
            return JSONResponse({**view, "execution_note": note}, headers={"Cache-Control": "no-store"})
        if view.get("stop_code") == "TEXT_CLARIFICATION_NEEDED" and view["round"] == 0:
            checkpoint = read(parent / "expanded/sessions" / (view["id"] + ".json"))
            verdict = checkpoint.get("text_admissions", {}).get("0", {}).get("final_verdict", {})
            if verdict.get("reason") == "AMBIGUOUS_LEXEME":
                view["clarification_message"] = clarification_message(verdict["terms"])
            if not snapshot.exists():
                seal(snapshot, view)
            return JSONResponse(view, headers={"Cache-Control": "no-store"})
    return response


def archived_read(packet, permit, target):
    """Recupera el resultado público cuando el controlador temporal ya terminó."""
    sid = permit["start"]["id"]
    parent, branch = (packet / name / "expanded/sessions" / (sid + ".json") for name in CONTROLLERS)
    is_branch = target[0] == permit["branch"]
    path = branch if is_branch else parent
    missing = fail(404, "SESSION_NOT_FOUND", "La consulta no se encuentra en el archivo.")
    if not path.is_file():
        return missing
    state = read(path)
    if (state["id"] != sid or state["description"] != permit["start"]["description"] or
            state["interactive_modules"] != permit["start"]["modules"] or
            state["mode"] != "normal" or state["source"] != "supervised"):
        return missing
    lineage = {"id": permit["branch"], "parent_id": sid, "manual": True, "official": False}
    child = state if is_branch else read(branch) if branch.is_file() else {}
    stamp = child.get("personal_branch", {})
    has_branch = (all(stamp.get(k) == v for k, v in lineage.items()) and
                  stamp.get("parent_checkpoint_sha256") == sha256(parent.read_bytes()).hexdigest())
    if is_branch and not has_branch:
        return missing
    if unresolved(state):
        return fail(503, "CONTROLLER_UNAVAILABLE", "El expediente requiere recuperar su controlador.")
    if len(target) == 4 and target[1] == "evidence" and re.fullmatch("[0-2]/(?:10|[1-9])", "/".join(target[2:])):
        index, rank = map(int, target[2:])
        case = packet / CONTROLLERS[int(is_branch)]
        exclusion = read(case / "scope.json")["exclusion"]
        policy = PhotoExclusion.load(exclusion["path"], exclusion["canonical_sha256"])
        for panel in state["panels"]:
            if panel["round"] != index:
                continue
            directory = Path(panel["media_directory"])
            if (not re.fullmatch(r"[a-f0-9]{64}", directory.name) or directory.is_symlink() or
                    directory.parent.resolve() not in {(packet / name / "expanded/operations/panels").resolve()
                                                       for name in CONTROLLERS}):
                continue
            for image in panel["images"]:
                if (image["rank"] != rank or image["source"] != "mapillary" or image["logical_path"] != f"I{rank}.jpg"):
                    continue
                photo = directory / image["logical_path"]
                if photo.is_symlink() or not photo.is_file():
                    break
                content = photo.read_bytes()
                # El panel ya acreditó la exclusión perceptual. La identidad
                # byte a byte impide que una imagen distinta herede su admisión.
                if sha256(content).hexdigest() == image["sha256"] and not excludes_photo(
                        policy, image["provenance"], image_id=image["image_id"], sequence_id=image["sequence_id"],
                        hashes=[image["sha256"], image["source_sha256"]]):
                    return Response(content, media_type="image/jpeg", headers={
                        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})
        return fail(404, "EVIDENCE_NOT_FOUND", "La fotografía no está disponible.")
    if len(target) != 1:
        return missing
    view = public(state)
    if message := stopped_note(packet / CONTROLLERS[int(is_branch)], state):
        view["stop_message"] = message
    view.update(id=target[0], personal_execution=personal_view(state, authorized_session=sid), archived=True)
    if has_branch:
        view["personal_branch"] = lineage
    if is_branch:
        view["manual_reviews"] = [{"round": h["round"], "at": h["confirmed_at"]} for h in state["personal_review_log"]]
    if state["stop_code"] == "TEXT_CLARIFICATION_NEEDED" and state["round"] == 0:
        verdict = state.get("text_admissions", {}).get("0", {}).get("final_verdict", {})
        if verdict.get("reason") == "AMBIGUOUS_LEXEME":
            view["clarification_message"] = clarification_message(verdict["terms"])
    return JSONResponse(view, headers={"Cache-Control": "no-store"})


def text_clarification(text):
    terms = sorted({term for clause in lexicon.v4.baseline._clauses(text, "es")
                    for term in lexicon._open_senses(clause)})
    return clarification_message(terms) if terms else None


def clarification_message(terms):
    quoted = ", ".join(f"«{term}»" for term in terms)
    message = f"Precisa qué significa {quoted} en tu texto."
    if any(term in {"fuente", "fuentes"} for term in terms):
        message += " Por ejemplo, ¿ves una fuente ornamental, un surtidor de agua potable o un manantial?"
    return message + " Si desconoces ese detalle, puedes omitirlo y buscar con lo que sí ves."


async def start_session(request):
    if request.url.query or request.headers.get("content-type", "").split(";")[0] != "application/json":
        return fail(415, "INVALID_CONTENT_TYPE", "Se requiere un envío JSON desde el formulario.")
    # El límite de Nginx se aplica también con transferencia por fragmentos.
    body = await request.body()
    if len(body) > 16000:
        return fail(413, "BODY_TOO_LARGE", "La descripción excede el límite.")
    try:
        data = json.loads(body)
        valid = (isinstance(data, dict) and set(data) == {"id", "mode", "modules", "description"}
                 and uuid_string(data["id"]) and data["mode"] == "normal" and valid_modules(data["modules"])
                 and (request.headers.get("x-atlas-public-origin") or data["modules"] == MODULES)
                 and isinstance(data["description"], str)
                 and 0 < len(data["description"]) <= 2400 and data["description"].strip()
                 and "\x00" not in data["description"])
        if valid:
            data["description"].encode("utf-8")
    except (ValueError, UnicodeError):
        valid = False
    if not valid:
        return fail(422, "INVALID_START", "Introduce una descripción y selecciona los módulos de la consulta.")
    packet = packet_for(data["id"])
    ticket = packet / "permiso-personal.json"
    if not ticket.exists() and ACTIVE_TEMPLATE not in {
        CONTINUITY_TEMPLATE, LITERAL_REFINEMENT_TEMPLATE, DIALOGUE_TEMPLATE,
        DIALOGUE_VARIABLE_TEMPLATE, DIALOGUE_CONTINUITY_TEMPLATE, DIALOGUE_REFERENCES_TEMPLATE, DIALOGUE_REJECTION_TEMPLATE,
        FIRST_GB10_TEMPLATE, DIALOGUE_GB10_TEMPLATE, DIALOGUE_PREFAULT_TEMPLATE, DIALOGUE_BUFFER_REUSE_TEMPLATE,
        DIALOGUE_SEMANTIC_RETRY_TEMPLATE, DIALOGUE_NORMALIZED_RETRY_FIRST_TEMPLATE, DIALOGUE_NORMALIZED_RETRY_TEMPLATE,
        DIALOGUE_ADDITIONAL_COHORT_TEMPLATE, *DIALOGUE_CONCRETE_QUESTION_TEMPLATES,
    }:
        # Es el mismo control léxico de E0. La aclaración precede a la reserva y a Qwen.
        if message := text_clarification(data["description"]):
            return fail(422, "TEXT_CLARIFICATION_NEEDED", message)
    if await asyncio.to_thread(lambda: any(entry.resolve() != packet and active(entry) for entry in packets())):
        return fail(409, "SESSION_ACTIVE", "El supervisor está atendiendo otra consulta. Puedes volver a enviar tu descripción cuando termine.")
    if ticket.exists():
        permit = read(ticket)
        if permit["start"] != data:
            return fail(409, "SESSION_CONFLICT", "Este identificador ya pertenece a otra descripción.")
        if now() >= datetime.fromisoformat(permit["last_new_stage"]):
            return fail(409, "EXPIRED", "La ventana ha finalizado. Inicia una consulta nueva.")
        # La lectura de un UUID ya admitido nunca arranca el controlador ni los modelos.
        if (packet / CONTROLLERS[0] / "expanded/sessions" / (data["id"] + ".json")).is_file():
            path = SESSIONS + data["id"]
            replay = Request({**request.scope, "method": "GET", "path": path, "raw_path": path.encode()})
            return await session_route(packet, replay)
    owner = ROOT / ".runtime/stagelease/owner.json"
    if os.path.lexists(owner):
        # Una liberación en curso no autoriza a sustituir al propietario.
        try:
            for _ in range(15):
                start_progress[data["id"]] = "Esperando la confirmación de cierre de la operación anterior."
                await asyncio.sleep(2)
                if await request.is_disconnected():
                    return Response(status_code=499)
                if not os.path.lexists(owner):
                    break
        finally:
            start_progress.pop(data["id"], None)
    if os.path.lexists(owner):
        return fail(409, "RESOURCES_RESERVED", "El supervisor aún no ha confirmado la liberación de los recursos. "
                    "La medición no puede empezar. Si persiste, solicita una revisión del cierre.")
    # Descontar la espera de GPU del mismo plazo. Se reserva una ventana completa.
    before_gpu = monotonic()
    try:
        while True:
            baseline, issue = await asyncio.to_thread(gpu_probe)
            if await request.is_disconnected():
                return Response(status_code=499)
            if os.path.lexists(owner):
                return fail(409, "RESOURCES_RESERVED", "La reserva ha cambiado durante la espera.")
            if issue is None:
                break
            start_progress[data["id"]] = issue + " Esperando antes de iniciar la consulta."
            if monotonic() - before_gpu >= STABILITY_TIMEOUT - 63:
                return fail(409, "STABILITY_TIMEOUT", issue + " La consulta no se inició. Puedes volver a enviarla.")
            await asyncio.sleep(2)
    finally:
        start_progress.pop(data["id"], None)
    waited_gpu = monotonic() - before_gpu
    if ticket.exists() and now() >= datetime.fromisoformat(permit["last_new_stage"]):
        return fail(409, "EXPIRED", "La ventana ha finalizado. Inicia una consulta nueva.")
    if not ticket.exists():
        try:
            await asyncio.to_thread(retire_closed_controllers, data["id"])
        except (SystemExit, subprocess.SubprocessError, OSError, ValueError, KeyError):
            logging.exception("Sin confirmación del cierre de los controladores anteriores")
            return fail(503, "CLOSURE_PENDING", "No se pudo confirmar el cierre anterior. "
                        "Tu descripción está guardada. Puedes volver a intentarlo.")
    advice = None
    if not ticket.exists():
        advice = await asyncio.to_thread(prepare_headroom, ROOT / ".runtime/stagelease",
                                         before_visual=data["modules"]["vlm"] and not data["modules"]["dialogue"],
                                         needs_dialogue=data["modules"]["dialogue"])
    await asyncio.to_thread(prepare, packet, data, origin=request.headers.get("x-atlas-public-origin", ORIGIN),
                            gpu_baseline=baseline)
    if advice is not None:
        seal(packet / "paginas-inactivas.json", advice)
    index = WEB / "sessions" / data["id"]
    if not index.exists():
        index.symlink_to(packet)
    for name in CONTROLLERS:
        case = packet / name
        if not await controller_ready(case):
            if (case / "expanded/sessions" / (data["id"] + ".json")).exists():
                return fail(503, "CONTROLLER_UNAVAILABLE", "El expediente requiere recuperar su controlador.")
            await asyncio.to_thread(launch, packet, name)
            if not await controller_ready(case):
                raise ValueError("El controlador no responde después del arranque.")
    return await wait_for_stability(packet, request, data["id"], waited_gpu=waited_gpu)


async def wait_for_stability(packet, request, sid, *, waited_gpu=0):
    # Reintentar exclusivamente antes de crear la sesión, con el mismo permiso y UUID.
    deadline = monotonic() + STABILITY_TIMEOUT - waited_gpu
    try:
        while True:
            response = await session_route(packet, request)
            if response.status_code != 409:
                return response
            error = json.loads(response.body).get("error", {})
            if error.get("code") == "STABILITY_WAIT":
                message = error["message"]
            elif error.get("message") == "La ventana de estabilidad todavía está madurando.":
                # Compatibilidad con los controladores sellados antes de introducir el código.
                message = "Esperando 60 s de estabilidad. Este controlador anterior no informa del progreso."
            else:
                return response
            start_progress[sid] = message
            if monotonic() >= deadline:
                observed = message.split(" Faltan unos ", 1)[0]
                return fail(409, "STABILITY_TIMEOUT", f"Se agotó la espera de {STABILITY_TIMEOUT} s. {observed} "
                            "La consulta no se inició. Puedes volver a enviarla.")
            await asyncio.sleep(2)
            if await request.is_disconnected():
                return Response(status_code=499)
    finally:
        start_progress.pop(sid, None)


async def dispatch(request: Request):
    path = request.scope["path"]
    if request.headers.getlist("host") != ["127.0.0.1"] or request.scope["raw_path"] != path.encode():
        return fail(403, "ORIGIN_DENIED", "Utiliza la dirección local de la consulta personal.")
    if request.method == "POST" and not require_origin(request):
        return fail(403, "ORIGIN_DENIED", "El envío requiere el navegador del mismo origen.")
    if request.method == "GET" and not request.url.query:
        if path.startswith(START + "/") and path.endswith("/stability"):
            sid = path[len(START) + 1:-len("/stability")]
            if uuid_string(sid):
                return JSONResponse({"message": start_progress.get(sid)}, headers={"Cache-Control": "no-store"})
        if path == "/api/v1/dialogue/settings":
            settings = read(TEMPLATE / CONTROLLERS[0] / "settings-readback.json")
            profile = read(ACTIVE_TEMPLATE / CONTROLLERS[0] / "protocol.json")["expected_profile"]
            return JSONResponse({**settings, "profile": profile, "personal_v08": True,
                                 "personal_variants": bool(request.headers.get("x-atlas-public-origin"))},
                                headers={"Cache-Control": "no-store"})
        if path in {"/api/v1/health/live", "/api/v1/health/ready"}:
            return JSONResponse({"status": "ready", "service": "personal-8080", "source": "supervised",
                                 "gateway_version": LOADED_VERSION})
    try:
        if request.method == "POST" and path == START:
            if lock.locked():
                return fail(409, "START_PENDING", "Ya se está preparando una consulta.")
            async with lock:
                with admission():
                    return await start_session(request)
        sid = path.removeprefix(SESSIONS).partition("/")[0]
        if path.startswith(SESSIONS) and uuid_string(sid):
            direct = WEB / "sessions" / sid
            for entry in ([direct] if direct.is_symlink() else packets()):
                permit = read(entry / "permiso-personal.json")
                if entry.name != permit["start"]["id"] or sid not in {entry.name, permit["branch"]}:
                    continue
                if request.method == "POST":
                    if lock.locked():
                        return fail(409, "START_PENDING", "Hay un envío personal en curso.")
                    async with lock:
                        with admission():
                            if now() >= datetime.fromisoformat(permit["last_new_stage"]) and not path.endswith("/cancel"):
                                return fail(409, "EXPIRED", "Ha caducado la ventana personal para nuevas etapas.")
                            if path.endswith("/personal-review") and any(p != entry and active(p) for p in packets()):
                                return fail(409, "SESSION_ACTIVE", "Hay otra consulta en curso.")
                            return await session_route(entry.resolve(), request)
                return await session_route(entry.resolve(), request)
    except BlockingIOError:
        return fail(503, "MAINTENANCE", "El supervisor está realizando una comprobación exclusiva de recursos. "
                    "Espera a que termine antes de volver a enviar la consulta.")
    except Exception:
        logging.exception("Fallo en el controlador personal")
        return fail(503, "CONTROLLER_UNAVAILABLE", "El controlador supervisado no pudo completar la petición.")
    return fail(404, "SESSION_NOT_FOUND", "No se encontró la sesión.")


if __name__ == "__main__":
    os.umask(0o077)
    (WEB / "sessions").mkdir(parents=True, exist_ok=True)
    sock_dir = WEB / "socket"
    sock_dir.mkdir(exist_ok=True)
    path = sock_dir / "api.sock"
    if path.is_socket():
        path.unlink()
    sock = socket.socket(socket.AF_UNIX)
    # La ruta absoluta del proyecto puede exceder sun_path. Nginx usa el montaje corto.
    cwd = Path.cwd()
    os.chdir(sock_dir)
    try:
        sock.bind("api.sock")
    finally:
        os.chdir(cwd)
    path.chmod(0o600)
    app = Starlette(routes=[Route("/{path:path}", dispatch, methods=["GET", "HEAD", "POST"])])
    uvicorn.Server(uvicorn.Config(app, access_log=False, proxy_headers=False)).run(sockets=[sock])

