"""Adaptador CPU del revisor personal sobre StageLease y el supervisor Docker de PGX."""
from hashlib import file_digest as stream_digest, sha256
from pathlib import Path
import json
import os
import subprocess
from uuid import NAMESPACE_URL, uuid5

from research import dq_pilot53_supervisor as custody
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_supervised_ct2l import DockerCT2LPort, GATE, host
from scripts.personal_review_worker import IDENTITY, IMAGE, MODEL_REVISION, parse_decision

ASSETS_SHA = "9177d14567947ab6ad8b7746044e8cc27dcfc702edb363e2d2eed97e335cc70d"
MEMORY = 4 * 2**30

def fingerprint(path):
    with path.open("rb") as stream:
        return stream_digest(stream, "sha256").hexdigest()

def model_directory():
    return Path(os.environ.get("ATLAS_PERSONAL_REVIEW_MODEL",
                StageLease.for_host().root.parent / "mvp-general-development/revision-local-punto2/model")).resolve(strict=True)

def verified_assets(directory):
    manifest = directory/"assets.sha256"
    if fingerprint(manifest) != ASSETS_SHA:
        raise ValueError("Manifiesto de pesos o ejecutables del revisor divergente")
    files = {}
    for row in manifest.read_text().splitlines():
        expected, name = row.split("  ")
        if fingerprint(directory/name) != expected:
            raise ValueError("Activo del revisor divergente: " + name)
        files[name] = expected
    return files

def build_plan(expected, *, files, image_id):
    return {**expected, "files":files, "image_id":image_id, "operation_sha256":custody.digest(expected),
            "container_name":"atlas-personal-review-" + expected["operation_id"], "timeout_seconds":180}

class ReviewSupervisor(custody.VisualSupervisor):
    build_plan = staticmethod(build_plan)
    needs_arm = staticmethod(lambda plan: True)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status = verdict["status"]
        result = None
        if status == "SUCCEEDED":
            status = "FAILED"
            if observed["policy_compliant"]:
                try:
                    value = json.loads((output / "result.json").read_bytes())
                    code, basis = parse_decision(value["raw"], expected["image_refs"])
                    if value["reviewer"] == IDENTITY and (code, basis) == (value["code"], value["basis"]):
                        status, result = "SUCCEEDED", value
                except (KeyError, OSError, TypeError, ValueError):
                    pass
        return {"operation_sha256":custody.digest(expected), "status":status, "result":result,
                "postflight_sha256":custody.digest(observed)}

class ReviewPort(DockerCT2LPort):
    def __init__(self, plan, work, worker, model, live, *, attempt=1):
        self.plan = plan
        self.output = work / ("execution" if attempt == 1 else f"execution-{attempt}")
        self.worker, self.model, self.lease = worker, model, StageLease.for_host()
        self._live = live

    def preflight(self, plan):
        self._live()
        if host.command("docker","image","inspect",IMAGE,"--format","{{.Id}}").strip() != IMAGE:
            raise ValueError("Imagen de revisión divergente")
        for _ in range(6):
            self._live()
            snap = host._stable(self.output.parent)
            if (custody._snapshot_ok(snap) and host._other_pipeline_absent()
                    and snap["host_available_bytes"] - MEMORY >= host.POLICY.minimum_host_available_bytes):
                break
        else:
            (self.output.parent / "preflight-veto.json").write_bytes(custody.native_bytes(snap))
            raise ValueError("No se alcanzó la ventana de estabilidad del revisor")
        self._live()
        return {**snap, "exclusive_pipeline_checked":True,
                "expected_operation_sha256":plan["operation_sha256"], "verified_plan_sha256":custody.digest(plan)}

    def start(self, plan):
        # Tras la reserva, registrar la identidad del proceso en espera antes de
        # comprobar de nuevo la cancelación en arm(). Así queda reconciliable.
        if json.loads(self.lease.owner.read_bytes())["operation_sha256"] != plan["operation_sha256"]:
            raise ValueError("Reserva del revisor divergente")
        self.output.mkdir(mode=0o700)
        mounts = []
        for source, dest, mode in [(self.worker,"/review.py","ro"), (self.output,"/run-output","rw"),
                (self.output.parent / "input/dialogue.json","/input/dialogue.json","ro"),
                (self.output.parent / "input/panel.jpg","/input/panel.jpg","ro"),
                *((self.model / f, "/" + f if f.startswith("runtime/") else "/model/" + f, "ro")
                  for f in plan["files"] if f not in {"worker","panel","dialogue"})]:
            mounts.extend(["--mount", f"type=bind,src={source},dst={dest}" + (",readonly" if mode == "ro" else "")])
        cid = host.command("docker","create","--pull","never","--restart","no","--runtime","runc",
            "--name",plan["container_name"],"--label","atlas.dq.operation-sha256="+plan["operation_sha256"],
            "--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges",
            "--user",f"{os.getuid()}:{os.getgid()}","--pids-limit","192","--cpus","6",
            "--memory",str(MEMORY),"--memory-swap",str(MEMORY),"--tmpfs","/tmp:rw,nosuid,nodev,size=256m",
            "--env","HOME=/tmp","--env","HF_HUB_OFFLINE=1","--env","CUDA_VISIBLE_DEVICES=",
            "--env","TOKENIZERS_PARALLELISM=false","--env","OPENBLAS_NUM_THREADS=1",
            *mounts,"--workdir","/tmp","--entrypoint","python",IMAGE,"-IB","-c",GATE,"165","/review.py",
            timeout=15).strip()
        host.command("docker","start",cid,timeout=15)
        pid = self._inspect(cid)["State"]["Pid"]
        return {"container_id":cid, "container_name":plan["container_name"], "pid":pid,
                "image_id":IMAGE, "cgroup_path":host._cgroup(pid), "operation_sha256":plan["operation_sha256"]}

    def _diagnostic_sample(self, identity, state, sample, started):
        self._live()
        diagnostic = super()._diagnostic_sample(identity, state, sample, started)
        group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
        if state["Status"] == "running" and not group.exists():
            # El worker puede cerrar entre el primer inspect y la lectura de PSI.
            current = self._inspect(identity["container_id"])["State"]
            if current["Status"] == "exited" and current["Pid"] == 0 and current["Running"] is False:
                state.update(current)
                diagnostic = super()._diagnostic_sample(identity, state, sample, started)
        return diagnostic

def verify_review_dialogue(work, scope):
    """Contrasta la entrada del revisor con el contexto exacto de la pregunta liberada."""
    from backend.atlas_api.dialogue_personal_question_review import project_dialogue
    from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, must

    raw = bounded_file(work / "input/dialogue.json", os.geteuid())
    context = dict(description=scope["description_initial"], turns=scope["previous_turns"])
    expected = project_dialogue(scope, context)
    must(decode(raw) == expected, "PGX_REVIEW_DIVERGENT")
    return sha256(raw).hexdigest()


def prepare_review(work, *, session, scope_hash, worker):
    """Calcula el plan antes de autorizar una reserva. No inicia contenedores."""
    model = model_directory()
    files = verified_assets(model)
    files.update(worker=fingerprint(worker), panel=fingerprint(work / "input/panel.jpg"),
                 dialogue=fingerprint(work / "input/dialogue.json"))
    expected = {"session_id":session, "operation_id":str(uuid5(NAMESPACE_URL, IDENTITY + scope_hash)),
                "component":"personal_question_review", "mode":"real", "review_request_sha256":scope_hash,
                "model_revision":MODEL_REVISION, "configuration_sha256":custody.digest(files),
                "policy_sha256":custody.POLICY_SHA256, "image_refs":json.loads((work / "input/dialogue.json").read_bytes())["image_refs"]}
    return expected, files, model


def review_reserved(work, *, record, scope, profile, worker, ready, descriptor, client,
                    authority_sha256, custody_sha256, approval_sha256, live):
    """Productor CPU de confianza. Requiere el permiso nativo separado de la entrega.

    Los sellos y la función de vigencia los proporciona el custodio. El emisor y
    el supervisor de estado carecen de acceso al motor de contenedores.
    """
    from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock
    from src.tfg_phase0.development_review_authority import review_request
    from src.tfg_phase0.pgx_reviewed_trajectory import REVIEW, validate_review_status
    from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, digest, must, valid_sha

    request = review_request(record, scope, profile)
    key, sid = digest(request), request["session_id"]
    dq = record["terminal"]["telemetry"]["supervisor_terminal"]
    query = dict(action="status", operation_sha256=key, session_id=sid)
    validate_review_status(descriptor, query, authority_sha256)
    must(descriptor["custody_sha256"] == custody_sha256 and descriptor["generation_sha256"] == dq["operation_sha256"]
         and descriptor["request"] == request and valid_sha(approval_sha256)
         and ready == dict(request=request, budget=REVIEW, issued_sha256=descriptor["issued_sha256"],
                           reservation_sha256=descriptor["reservation_sha256"]), "PGX_REVIEW_DIVERGENT")
    must(work.resolve(strict=True) == work and work.stat().st_uid == os.geteuid()
         and not work.stat().st_mode & 0o077 and worker.resolve(strict=True) == worker and worker.is_file()
         and not worker.stat().st_mode & 0o022, "PGX_UNTRUSTED_ARTIFACT")
    for item in (work / "input/dialogue.json", work / "input/panel.jpg"):
        must(item.resolve(strict=True) == item and item.is_file() and item.stat().st_uid == os.geteuid()
             and not item.stat().st_mode & 0o022, "PGX_UNTRUSTED_ARTIFACT")
    with checkpoint_writer_lock(work / "reserved-review"):
        must(client.call("status", session_id=sid, operation_sha256=dq["operation_sha256"]) == dq
             and client.call("status", session_id=sid, operation_sha256=key) ==
             {"operation_sha256": key, "status": "PENDING"}, "PGX_REVIEW_DIVERGENT")
        raw = bounded_file(work / "approval.json", os.geteuid())
        must(sha256(raw).hexdigest() == approval_sha256, "PGX_REVIEW_DIVERGENT")
        approved = json.loads(raw)
        dialogue_sha256 = verify_review_dialogue(work, scope)
        expected, files, model = prepare_review(work, session="dq-iterative-" + sid,
                                                scope_hash=request["scope_sha256"], worker=worker)
        plan = build_plan(expected, files=files, image_id=IMAGE)
        must(files["dialogue"] == dialogue_sha256 and digest(plan) == descriptor["plan_sha256"]
             and plan["timeout_seconds"] == REVIEW["timeout_s"]
             and MEMORY == REVIEW["cgroup_memory_max"] and IDENTITY == REVIEW["reviewer"]
             and raw == custody.native_bytes(dict(contract_version="atlas-dq53-operator-approval-v1",
                 operation_sha256=plan["operation_sha256"], plan_sha256=digest(plan),
                 expires_at=approved["expires_at"], mode="real", maximum_launches=1, approved=True)),
             "PGX_REVIEW_DIVERGENT")
        # No reintentar por memoria. Una intención existente solo se concilia.
        if not (work / "state" / plan["operation_sha256"] / "intent.json").exists():
            live()
        return review_once(work, expected, files, worker, model, approved["expires_at"], live, 1,
                           approval_pin=approval_sha256)


def consume_reserved_review(dispatcher, *, inbox, slot, work, worker, outbox, profile,
                            approval_sha256, live):
    """Un paso del productor de confianza. La cola no indica rutas ni concede permisos."""
    import re
    import time
    from types import SimpleNamespace
    from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
    from src.tfg_phase0.development_review_authority import publish_released_review, review_request
    from src.tfg_phase0.pgx_observer_dispatch import fixed_file
    from src.tfg_phase0.pgx_operational_registry import protected_directory, _permit_live
    from src.tfg_phase0.pgx_reviewed_trajectory import REVIEW
    from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, must, valid_sha

    registry = dispatcher.registry
    uid, authority = registry.publisher_uid, registry.authority_sha256
    must(re.fullmatch(r"review-a[123]-q[123]", slot) and valid_sha(approval_sha256),
         "PGX_REVIEW_DIVERGENT")
    source = protected_directory(inbox, uid)
    delivery = decode(bounded_file(source / f"{slot}.input.json", uid))
    ready = decode(bounded_file(source / f"{slot}.ready.json", uid))
    record, scope = delivery["record"], delivery["scope"]
    request = review_request(record, scope, profile)
    key = digest(request)
    query = dict(action="status", operation_sha256=key, session_id=request["session_id"])
    descriptor = registry.get(query)
    must(delivery["permission_sha256"] == authority and delivery["slot"] == slot
         and record["operation"]["round"] + 1 == int(slot[-1])
         and digest({k:v for k,v in delivery.items() if k != "sha256"}) == delivery["sha256"]
         and delivery["material"]["input_sha256"] == key and descriptor["request"] == request
         and descriptor["custody_sha256"] == dispatcher.custody_sha256
         and ready == dict(request=request, budget=REVIEW, issued_sha256=descriptor["issued_sha256"],
                           reservation_sha256=descriptor["reservation_sha256"]), "PGX_REVIEW_DIVERGENT")
    must(work.resolve(strict=True) == work and work.is_dir() and work.stat().st_uid == os.geteuid()
         and not work.stat().st_mode & 0o077 and protected_directory(outbox, os.geteuid()) == outbox,
         "PGX_UNTRUSTED_ARTIFACT")
    lease = StageLease.for_host().root

    def current():
        _permit_live(registry.root, authority)
        live()

    def status(action, **fields):
        must(action == "status", "PGX_REVIEW_STATUS_ONLY")
        return dispatcher.handle(dict(action=action, **fields))

    def local(path):
        return decode(bounded_file(path, os.geteuid()))

    with checkpoint_writer_lock(work / "producer"):
        raw = bounded_file(work / "approval.json", os.geteuid())
        must(sha256(raw).hexdigest() == approval_sha256 and
             decode(raw)["plan_sha256"] == descriptor["plan_sha256"], "PGX_REVIEW_DIVERGENT")
        pinned = dict(request_sha256=key, ready_sha256=digest(ready), approval_sha256=approval_sha256,
                      input_sha256=delivery["sha256"])
        start, end = work / "review-start.json", work / "review-end.json"
        if not end.exists():
            must(dispatcher.handle(query)["status"] == "PENDING", "PGX_REVIEW_DIVERGENT")
            boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
            if not start.exists():
                current()
                fixed_file(start, canonical_bytes(dict(**pinned, boot=boot, start_ns=time.monotonic_ns())))
            origin = local(start)
            must(origin == dict(**pinned, boot=boot, start_ns=origin["start_ns"])
                 and type(origin["start_ns"]) is int and 0 < origin["start_ns"] <= time.monotonic_ns(),
                 "PGX_REVIEW_DIVERGENT")
            review_reserved(work, record=record, scope=scope, profile=profile, worker=worker,
                            ready=ready, descriptor=descriptor, client=SimpleNamespace(call=status),
                            authority_sha256=authority, custody_sha256=dispatcher.custody_sha256,
                            approval_sha256=approval_sha256, live=current)
            fixed_file(end, canonical_bytes(dict(start_sha256=digest(origin), end_ns=time.monotonic_ns())))
        origin, finish = local(start), local(end)
        must(all(origin[k] == v for k,v in pinned.items()) and finish["start_sha256"] == digest(origin)
             and type(finish["end_ns"]) is int and finish["end_ns"] >= origin["start_ns"],
             "PGX_REVIEW_DIVERGENT")
        # La recuperación previa al cierre se incluye en el tiempo. Nunca reiniciar el reloj.
        elapsed = (finish["end_ns"] - origin["start_ns"]) / 1e9
        return publish_released_review(dispatcher, outbox, lease, work, ready, wall_seconds=elapsed)


def infer(work, *, session, scope_hash, worker, deadline, live):
    expected, files, model = prepare_review(work, session=session, scope_hash=scope_hash, worker=worker)
    for attempt in (1, 2):
        live()
        if attempt == 2:
            expected["operation_id"] = str(uuid5(NAMESPACE_URL, IDENTITY + scope_hash + "/memory-retry"))
        terminal, proof = review_once(work, expected, files, worker, model, deadline, live, attempt)
        if terminal["status"] == "SUCCEEDED":
            return terminal["result"], proof
        if terminal["status"] != "STOPPED_MEMORY":
            break
    raise RuntimeError("El revisor terminó con " + terminal["status"])


def review_once(work, expected, files, worker, model, deadline, live, attempt, *, approval_pin=None):
    plan = build_plan(expected, files=files, image_id=IMAGE)
    port = ReviewPort(plan, work, worker, model, live, attempt=attempt)
    supervisor = ReviewSupervisor(state=work/"state", inbox=work/"inbox", lease=port.lease, worker=port)
    approval = dict(contract_version="atlas-dq53-operator-approval-v1", operation_sha256=plan["operation_sha256"],
                    plan_sha256=custody.digest(plan), expires_at=deadline, mode="real", maximum_launches=1, approved=True)
    release = port.lease.root / (plan["operation_sha256"] + ".release.json")
    root = supervisor.state / plan["operation_sha256"]
    if (root / "intent.json").exists():
        terminal = supervisor.reconcile(expected, output=port.output)
    else:
        grant = work / ("approval.json" if attempt == 1 else f"approval-{attempt}.json")
        if approval_pin is not None:
            from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, must
            original = bounded_file(grant, os.geteuid())
            must(attempt == 1 and original == custody.native_bytes(approval)
                 and sha256(original).hexdigest() == approval_pin, "PGX_REVIEW_DIVERGENT")
        elif grant.exists():
            approval = json.loads(grant.read_bytes())
        else:
            custody.publish(grant,custody.native_bytes(approval))
        terminal = supervisor.run(expected, plan, authorization=approval,
            approved_sha256=sha256(custody.native_bytes(approval)).hexdigest(), output=port.output)
    for _ in range(12):
        if release.exists():
            break
        terminal = supervisor.reconcile(expected, output=port.output)
    if not release.exists():
        raise RuntimeError("Liberación del revisor pendiente de una ventana estable")
    proof = json.loads(release.read_bytes())
    if proof["terminal_sha256"] != custody.digest(terminal) or proof["cgroup_state"] != "removed":
        raise RuntimeError("Liberación del revisor sin acreditar")
    cid = proof["execution_id"]
    # Una reanudación tras publicar la liberación puede encontrar el contenedor ya retirado.
    if subprocess.run(["docker","inspect","--type","container",cid], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL,timeout=5).returncode == 0:
        details = port._inspect(cid)
        if details["State"]["Status"] != "exited":
            raise RuntimeError("El contenedor del revisor continúa activo")
        if terminal["status"] != "SUCCEEDED":
            (work / ("worker.log" if attempt == 1 else f"worker-{attempt}.log")).write_text(subprocess.run(["docker","logs","--tail","32",cid],
                       capture_output=True,text=True,timeout=5).stderr)
        host.command("docker","rm",cid)
    return terminal, {"operation_sha256":plan["operation_sha256"], "release_sha256":fingerprint(release)}

