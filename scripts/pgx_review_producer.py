#!/usr/bin/env python3
"""Productor CPU de las revisiones reservadas en una trayectoria protegida de Atlas."""

from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research.dq_pilot_stage_lease_v1 import StageLease
from scripts import personal_review_runtime as cpu
from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock
from src.tfg_phase0 import pgx_purpose as purpose
from src.tfg_phase0.pgx_operational_registry import _permit_live, protected_directory
from src.tfg_phase0.pgx_reviewed_trajectory import REVIEW, review_approval
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, expiry, must, valid_sha


@contextmanager
def review_window(config, permission, *, reconcile=False):
    """El revisor es CPU. No puede atribuirse ningún contexto CUDA propio."""
    from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
    from src.tfg_phase0.pgx_container_inventory import DockerInventory
    from src.tfg_phase0.pgx_shared_gpu import SharedWindow
    from src.tfg_phase0.pgx_supervisor_broker import ScopedHostTelemetry

    must(config is not None and config.get("continuous_stability") is True, "PGX_GPU_PERMISSION_DIVERGENT")
    authority = config["derivation_authority_sha256"]
    expected = authority
    if purpose.CAMPAIGN:
        from src.tfg_phase0.pgx_operational_registry import campaign_permission
        expected = campaign_permission(config["derived_operations"], 0, authority, permission["session_id"])
    must(expected == digest(permission), "PGX_GPU_PERMISSION_DIVERGENT")
    shared = SharedWindow(config.get(purpose.GPU_WINDOW), scope_sha256=authority,
                          purpose=purpose.GPU_PURPOSE)
    must(shared.end == expiry(permission["expires_at"]), "PGX_GPU_PERMISSION_DIVERGENT")
    if not reconcile:
        shared.check_time(REVIEW["timeout_s"])

    class ReviewTelemetry(ScopedHostTelemetry):
        # El socket de inventario solo admite al servicio supervisor. UID 1000
        # ya opera Docker y usa directamente el mismo filtro fijo de Atlas.
        def unleased_atlas(self):
            return [] if DockerInventory().pipeline_absent() else ["atlas_unleased"]

    broker = config["broker"]
    with ComputeOccupancy() as occupancy:
        telemetry = ReviewTelemetry(cpu.host, broker["inventory_socket"], broker["inventory_uid"],
                                    occupancy, shared=shared)
        with telemetry.monitor():
            yield telemetry


def consume_reserved_review(dispatcher, *, inbox, slot, work, worker, outbox, profile,
                            approval_sha256, live, deadline, session_id=None):
    """Deposita una sola vez el permiso de custodia. El adaptador verifica el plan antes de ejecutar."""
    import re
    from src.tfg_phase0.development_review_authority import review_request

    registry = dispatcher.registry
    uid, authority = registry.publisher_uid, registry.authority_sha256
    must(re.fullmatch(r"review-a[123]-q[123]", slot) and valid_sha(approval_sha256),
         "PGX_REVIEW_DIVERGENT")
    source = protected_directory(inbox, uid)
    target = work / "approval.json"
    must(work.resolve(strict=True) == work and work.is_dir() and work.stat().st_uid == os.geteuid()
         and not work.stat().st_mode & 0o077, "PGX_UNTRUSTED_ARTIFACT")
    with checkpoint_writer_lock(work / "review-delivery"):
        delivery = decode(bounded_file(source / f"{slot}.input.json", uid))
        if purpose.CAMPAIGN:
            must(delivery["record"]["operation"]["session_id"] == session_id, "PGX_REVIEW_DIVERGENT")
            authority = registry.authority_for(session_id)
            # El revisor v11 recibe exactamente una autoridad y solo puede consultar su sesión.
            from types import SimpleNamespace

            def lookup(query):
                must(query["session_id"] == session_id and query["action"] == "status", "PGX_REVIEW_STATUS_ONLY")
                return registry.get(query)

            scoped = SimpleNamespace(publisher_uid=uid, root=registry.root, authority_sha256=authority, get=lookup)
            dispatcher = SimpleNamespace(registry=scoped, handle=dispatcher.handle,
                                         state=dispatcher.state, custody_sha256=dispatcher.custody_sha256)
        must(delivery["permission_sha256"] == authority and delivery["slot"] == slot
             and delivery.get("review_approval_sha256") == approval_sha256
             and digest({k:v for k,v in delivery.items() if k != "sha256"}) == delivery["sha256"],
             "PGX_REVIEW_DIVERGENT")
        payload = review_approval(delivery, deadline)
        if payload is not None and not os.path.lexists(target):
            _permit_live(registry.root, authority)
            live()
            request = review_request(delivery["record"], delivery["scope"], profile)
            key = digest(request)
            query = dict(action="status", operation_sha256=key, session_id=request["session_id"])
            descriptor = registry.get(query)
            ready = decode(bounded_file(source / f"{slot}.ready.json", uid))
            grant = delivery["review_approval"]
            must(not any(os.path.lexists(work / p) for p in ("review-start.json", "review-end.json", "state"))
                 and delivery["record"]["operation"]["round"] + 1 == int(slot[-1])
                 and delivery["material"]["input_sha256"] == key and descriptor["request"] == request
                 and descriptor["custody_sha256"] == dispatcher.custody_sha256
                 and grant["plan_sha256"] == descriptor["plan_sha256"]
                 and ready == dict(request=request, budget=REVIEW, issued_sha256=descriptor["issued_sha256"],
                                   reservation_sha256=descriptor["reservation_sha256"])
                 and dispatcher.handle(query)["status"] == "PENDING"
                 and datetime.now(timezone.utc) < expiry(grant["expires_at"]), "PGX_REVIEW_DIVERGENT")
            cpu.custody.publish(target, payload)
        raw = bounded_file(target, os.geteuid())
        must(sha256(raw).hexdigest() == approval_sha256 and expiry(decode(raw)["expires_at"]) <= deadline,
             "PGX_REVIEW_DIVERGENT")
        return cpu.consume_reserved_review(dispatcher, inbox=source, slot=slot, work=work, worker=worker,
                                           outbox=outbox, profile=profile, approval_sha256=approval_sha256, live=live)


def consume_session(dispatcher, *, document, permission, inbox, work_root, worker, outbox, wait, mounts=None, config=None):
    """Recorre una trayectoria v3. Solo custodia puede publicar una entrada y el sello de su permiso."""
    from src.tfg_phase0.pgx_trajectory_scope import CONTROL_CONTRACT, REVIEWED_CONTRACT, REFINEMENT_CONTRACT, validate_budget

    registry = dispatcher.registry
    refinement = document["contract"] == REFINEMENT_CONTRACT and mounts is not None
    control = document["contract"] == CONTROL_CONTRACT and mounts is not None
    authority = digest(permission) if refinement else registry.authority_sha256
    if purpose.CAMPAIGN:
        authority = registry.authority_for(document["session_id"], visual=refinement)
    source = protected_directory(inbox, registry.publisher_uid)
    fixed = document["fixed_inputs"]
    must((refinement or control or document["contract"] == REVIEWED_CONTRACT) and document["status"] == "SEALED_FOR_APPROVAL"
         and permission["approved"] is True and permission["session_id"] == document["session_id"]
         and digest(permission) == authority and digest(document) == permission["manifest_sha256"]
         and fixed["custody_receipt"] == dispatcher.custody_sha256, "PGX_DERIVATION_AUTHORITY_DIVERGENT")
    validate_budget(document)
    deadline = expiry(permission["expires_at"])
    pending = [row["id"] for row in document["stage_order"] if row["kind"] == "review"]
    native = {s["id"]: s for s in document["stage_order"] if mounts is not None
              and s["kind"] in {"qwen", "ct2l", "dq_pilot", "f53", "vlm"}}
    completed = 0
    rounds = set()

    def current():
        if purpose.CAMPAIGN:
            _permit_live(registry.root, registry.authority_sha256)
            _permit_live(registry.root, registry.authority_for(document["session_id"]))
        _permit_live(registry.root, authority)
        must(datetime.now(timezone.utc) < deadline, "PGX_TRAJECTORY_WINDOW_EXPIRED")

    while True:
        veto = source / "terminal-veto.json"
        if os.path.lexists(veto):
            marker = decode(bounded_file(veto, registry.publisher_uid))
            stop = dict(status="TERMINAL_VETO", slot=marker.get("slot"),
                        session_id=document["session_id"], permission_sha256=authority)
            must(marker == {**stop, "sha256":digest(stop)}
                 and stop["slot"] in [row["id"] for row in document["stage_order"]]
                 and not os.path.lexists(source / "handoff.ready.json"), "PGX_TERMINAL_VETO_OR_DIVERGENCE")
            return {"status": "TERMINAL_VETO", "reviews": completed, "slot": stop["slot"]}
        for slot in tuple(native):
            if not os.path.lexists(source / f"{slot}.mount.json"):
                if native[slot]["kind"] == "dq_pilot" and os.path.lexists(source / f"{slot}.prepare.json"):
                    from scripts.pgx_session_supply import prepare_question

                    current()
                    must(fixed.get("operator_work") == digest(str(work_root)), "PGX_UNTRUSTED_ARTIFACT")
                    prepare_question(source, slot, work_root, mounts, authority, document)
                    continue
                if os.path.lexists(source / f"{slot}.packet.json") and os.path.lexists(source / f"{slot}.native.json"):
                    from scripts.pgx_materialize_operation_mount import receive_native_packet

                    current()
                    receive_native_packet(mounts, source, native[slot], session=document["session_id"],
                                          permission=authority, operations=registry.root)
                continue
            from scripts.pgx_materialize_operation_mount import receive_native_order

            current()
            receive_native_order(mounts, source, native[slot], session=document["session_id"],
                                 permission=authority, deadline=deadline, operations=registry.root)
            del native[slot]
            if refinement:
                return {"reviews": 0, "status": "MOUNT_PUBLISHED"}
        for slot in tuple(pending):
            marker = source / f"{slot}.ready.json"
            if not os.path.lexists(marker):
                continue
            delivery = decode(bounded_file(source / f"{slot}.input.json", registry.publisher_uid))
            pin = delivery.get("review_approval_sha256")
            must(valid_sha(pin) and delivery["permission_sha256"] == authority
                 and delivery["record"]["operation"]["session_id"] == document["session_id"],
                 "PGX_REVIEW_DIVERGENT")
            work = work_root / slot
            if "operator_work" in fixed:
                from scripts.pgx_session_supply import prepare_review

                must(fixed["operator_work"] == digest(str(work_root)), "PGX_UNTRUSTED_ARTIFACT")
                work = prepare_review(source, slot, work_root, registry.publisher_uid, delivery, fixed["dialogue_profile"])
            must(work.resolve(strict=True) == work, "PGX_UNTRUSTED_ARTIFACT")
            if "review_approval" not in delivery:
                raw = bounded_file(work / "approval.json", os.geteuid())
                must(sha256(raw).hexdigest() == pin and expiry(decode(raw)["expires_at"]) <= deadline,
                     "PGX_REVIEW_DIVERGENT")
            # Una reapertura puede conciliar un terminal tras vencimiento. El permiso
            # y su vigencia se vuelven a comprobar antes de iniciar trabajo nuevo.
            guard = nullcontext()
            if "operator_work" in fixed or config and purpose.GPU_WINDOW in config:
                # Si ya hay intención se permite releer el cierre tras caducar.
                key = delivery["review_approval"]["operation_sha256"]
                must(valid_sha(key), "PGX_REVIEW_DIVERGENT")
                guard = review_window(config,permission,reconcile=(work/"state"/key/"intent.json").exists())
            with guard:
                result = consume_reserved_review(dispatcher, inbox=source, slot=slot, work=work, worker=worker,
                                                 outbox=outbox, profile=fixed["dialogue_profile"],
                                                 approval_sha256=pin, live=current, deadline=deadline,
                                                 session_id=document["session_id"])
            pending.remove(slot)
            completed += 1
            if result["status"] != "SUCCEEDED":
                return {"reviews": completed, "status": result["status"]}
            rounds.add(slot[-1])
        # El lote visual comparte el buzón con el traspaso de texto ya cerrado.
        # Solo puede concluir al recibir su propia orden de montaje autenticada.
        if not refinement and os.path.lexists(source / "handoff.ready.json"):
            marker = decode(bounded_file(source / "handoff.ready.json", registry.publisher_uid))
            final = decode(bounded_file(source / "handoff.input.json", registry.publisher_uid))
            expected = {"1", "2", "3"}
            if purpose.CAMPAIGN and not control:
                count = final["completed_rounds"]
                must(type(count) is int and count in range(4), "PGX_REVIEW_DIVERGENT")
                expected = {str(n) for n in range(1, count + 1)}
                # La ronda agotada puede contener solo rechazos de estructura, sin revisión.
                must(rounds <= expected | {str(count + 1)}, "PGX_REVIEW_DIVERGENT")
            must(final["slot"] == "handoff" and final["permission_sha256"] == authority
                 and digest({k: v for k, v in final.items() if k != "sha256"}) == final["sha256"]
                 and set(marker) == {"reservation_sha256", "issued_sha256"}
                 and all(valid_sha(value) for value in marker.values())
                 and (not native and not rounds if control else expected <= rounds),
                 "PGX_REVIEW_DIVERGENT")
            break
        remaining = (deadline - datetime.now(timezone.utc)).total_seconds()
        if remaining <= 0:
            return {"reviews": completed, "status": "WINDOW_CLOSED"}
        current()
        wait(min(remaining, 2.0))
    return {"reviews": completed, "status": "CONTROL_PUBLISHED" if control else "REVIEWS_CLOSED"}


def follow_campaign(dispatcher, queue, work_root, *, worker, outbox, mounts, config, wait):
    """Sigue el orden sellado de custodia. Una fila conciliada nunca abre otro trabajador."""
    from src.tfg_phase0.pgx_supervisor_dispatch import valid_session

    error = "PGX_DERIVATION_AUTHORITY_DIVERGENT"
    must(purpose.CAMPAIGN and mounts is not None, error)
    registry = dispatcher.registry
    protected_directory(queue, registry.publisher_uid)
    end = expiry(config[purpose.GPU_WINDOW]["expires_at"])
    seen = set()

    def read(path):
        return decode(bounded_file(path, registry.publisher_uid))

    def pending():
        _permit_live(registry.root, registry.authority_sha256)
        if datetime.now(timezone.utc) >= end:
            return False
        wait(1)
        return True

    for index in range(400):
        marker = queue / f"{index:03d}.json"
        while not os.path.lexists(marker):
            if not pending():
                return dict(status="WINDOW_CLOSED", settled=index)
        row = read(marker)
        sid = row["session_id"]
        must(valid_session(sid) and sid not in seen and row["permission"] == registry.authority_for(sid), error)
        seen.add(sid)
        inbox = protected_directory(queue / sid, registry.publisher_uid)
        done = inbox / "settled.json"
        if os.path.lexists(done):
            must(read(done)["permission"] == row["permission"], error)
            continue
        work = work_root / sid
        work.mkdir(mode=0o700, exist_ok=True)
        must(work.resolve(strict=True) == work and work.is_dir()
             and work.stat().st_uid == os.geteuid() and not work.stat().st_mode & 0o077, error)
        for prefix in ("", "visual."):
            if prefix:
                while not os.path.lexists(done) and not os.path.lexists(inbox / "visual.permission.json"):
                    if not pending():
                        return dict(status="WINDOW_CLOSED", settled=index)
                if os.path.lexists(done):
                    break
            document = read(inbox / (prefix + "scope.json"))
            permission = read(inbox / (prefix + "permission.json"))
            must(document["session_id"] == sid and expiry(permission["expires_at"]) == end, error)
            result = consume_session(dispatcher, document=document, permission=permission, inbox=inbox,
                                     work_root=work, worker=worker, outbox=outbox, wait=wait, mounts=mounts,
                                     config=config)
            if result["status"] not in {"REVIEWS_CLOSED", "CONTROL_PUBLISHED", "MOUNT_PUBLISHED"}:
                return dict(status=result["status"], settled=index)
        while not os.path.lexists(done):
            if not pending():
                return dict(status="WINDOW_CLOSED", settled=index)
        must(read(done)["permission"] == row["permission"], error)
    return dict(status="SETTLED", settled=len(seen))


def main():
    """Proceso del operador de revisión. No instala unidades ni modifica el supervisor."""
    import argparse
    from time import sleep
    from src.tfg_phase0.pgx_operational_registry import OperationalRegistry
    from src.tfg_phase0.pgx_supervisor_dispatch import Dispatcher, Registry

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="Configuración de sistema del supervisor")
    parser.add_argument("--native-config", type=Path, help="Catálogo de montajes fijado por custodia")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check-config", action="store_true")
    action.add_argument("--consume", type=Path, nargs=4,
                        metavar=("MANIFIESTO", "PERMISO", "ENTRADAS", "TRABAJO"))
    action.add_argument("--campaign", type=Path, nargs=2, metavar=("ENTRADAS", "TRABAJO"))
    args = parser.parse_args()
    os.umask(0o077)
    must(os.getuid() == os.geteuid() == 1000, "PGX_REVIEW_IDENTITY_REQUIRED")
    config = decode(bounded_file(args.config, 0))
    raw = bounded_file(config["custody_receipt"], 0)
    custody_receipt = decode(raw)
    must(custody_receipt["status"] == "EFFECTIVE_CUSTODY_VERIFIED"
         and custody_receipt["runner_uid"] == config["runner_uid"] == 994
         and custody_receipt["lease_root"] == config["lease_root"]
         and custody_receipt["role_checks"] == ["custody", "observer", "runner", "worker"],
         "PGX_EFFECTIVE_CUSTODY_UNVERIFIED")
    lease = StageLease.for_provisioned_host(config["lease_root"])
    static = Registry(config["registry"], publisher_uid=0, registry_sha256=config["registry_sha256"])
    registry = OperationalRegistry(static, config["derived_operations"], publisher_uid=0,
                                   authority_sha256=config["derivation_authority_sha256"])
    dispatcher = Dispatcher(registry, config["state"], {}, custody_only=False,
                            custody_sha256=sha256(raw).hexdigest())
    outbox = protected_directory(config["outbox"], os.geteuid())
    worker = Path(__file__).resolve().with_name("personal_review_worker.py")
    must(worker.resolve(strict=True) == worker and worker.is_file() and not worker.stat().st_mode & 0o022
         and cpu.fingerprint(worker) == "265fee17f2a7eb67e8da9f1a957e71a20aa9dc954ee3d716a8b4c2135adf3a3b",
         "PGX_UNTRUSTED_ARTIFACT")
    # El proceso ajeno a Git debe resolver exactamente el lease aprobado.
    must("ATLAS_PERSONAL_REVIEW_MODEL" not in os.environ
         and cpu.model_directory() == (lease.root.parent / "mvp-general-development/revision-local-punto2/model"),
         "PGX_UNTRUSTED_STATE")
    if args.check_config:
        print(json.dumps({"configuration_valid": True, "issued_permissions": 0, "model_calls": 0}))
        return
    must(purpose.CAMPAIGN == (args.campaign is not None), "PGX_PROFILE_DISABLED")
    work_root = (args.campaign or args.consume)[-1]
    must(worker.stat().st_uid == 0 and Path(__file__).stat().st_uid == 0, "PGX_UNTRUSTED_ARTIFACT")
    must(work_root.resolve(strict=True) == work_root and work_root.is_dir()
         and work_root.stat().st_uid == os.geteuid() and not work_root.stat().st_mode & 0o077,
         "PGX_UNTRUSTED_ARTIFACT")
    mounts = None
    if args.native_config is not None:
        from scripts.pgx_materialize_operation_mount import OperationMounts
        from src.tfg_phase0.pgx_operational_registry import MOUNT_LIMIT

        pin = sha256(bounded_file(args.native_config, 0, limit=2*MOUNT_LIMIT)).hexdigest()
        mounts = OperationMounts(args.native_config, pin, publisher_uid=0, packet_uid=os.geteuid())
        must(mounts.packets == Path(config["packets"]), "PGX_MOUNT_CONFIGURATION_DIVERGENT")
    if args.campaign:
        result = follow_campaign(dispatcher, *args.campaign, worker=worker, outbox=outbox, mounts=mounts,
                                 config=config, wait=sleep)
    else:
        document, permission, inbox, work_root = args.consume
        result = consume_session(dispatcher, document=decode(bounded_file(document, 0)), mounts=mounts,
                                 permission=decode(bounded_file(permission, 0)), inbox=inbox,
                                 work_root=work_root, worker=worker, outbox=outbox, wait=sleep, config=config)
    print(json.dumps(result, sort_keys=True))
    if result["status"] not in {"REVIEWS_CLOSED", "CONTROL_PUBLISHED", "MOUNT_PUBLISHED", "SETTLED"}:
        sys.exit(1)


if __name__ == "__main__":
    main()
