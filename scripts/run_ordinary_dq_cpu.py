#!/usr/bin/env python3
"""Reanuda una pregunta ordinaria con DQ-Pilot CPU y el montaje DQ56."""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from threading import Event
from time import monotonic


SOURCE = Path(__file__).resolve()
ROOT = SOURCE.parents[1]
TIMEOUT = 1800
MEMORY_MAX = 32 * 2**30
MIN_AVAILABLE = 60 * 2**30
VARIANT = "cpu_resident"


def cpu_authorization(prepare, plan, packet, output, checkpoint):
    manifest = packet / "plan.pending.json"
    auth, _ = prepare(plan, read(packet / "processor.json"),
                      manifest_sha256=sha256(manifest.read_bytes()).hexdigest(),
                      checkpoint_path=str(checkpoint), output_path=str(output), prior_sha256=plan["files"]["prior"])
    return {**auth, "status": "OPERATOR_AUTHORIZED", "approved": True, "gpu_authorized": False,
            "execution_variant": VARIANT, "worker_sha256": plan["files"]["cpu_worker"]}


def read(path):
    return json.loads(path.read_bytes())


def worker(folder, native):
    sys.path[:0] = [str(native), str(ROOT), str(native / "scripts")]
    from research import dq_pilot56_host as host
    from research.dq_pilot_cpu_resident import CPUAdmission, TransformersCPUResident, cpu_runtime, verify_sandbox
    from research.dq_pilot_gb10_runtime_v1 import load_and_validate_request
    from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
    from scripts.prepare_dq_pilot53_worker import pending_native_documents
    from scripts.qwen_cpu_parallelism import PARALLELISM, apply_parallelism
    from scripts.run_dq_cpu_worker import disable_process_thp, verify_shards
    from src.tfg_phase0.dialogue_vpr_phase_trace import DialoguePhaseTrace

    os.environ.update(CUDA_VISIBLE_DEVICES="", NVIDIA_VISIBLE_DEVICES="void", **PARALLELISM["env"])
    verify_sandbox()
    sealed = read(folder / "pending.json")
    expected, plan = sealed["expected"], sealed["plan"]
    control, packet, out = (folder / name for name in ("dq56-control", "packet", "execution"))
    armed, claim = (read(control / name) for name in ("armed", "lease-claim.json"))
    operation = host.digest(expected)
    group = host._cgroup(os.getpid())
    cgroup = host.CGROUPS / group.lstrip("/")
    host.require(armed["operation_sha256"] == claim["operation_sha256"] == plan["operation_sha256"] == operation
                 and armed["pid"] == os.getpid() and armed["cgroup_path"] == group
                 and claim["operation_id"] == plan["operation_id"] == expected["operation_id"]
                 and (cgroup / "memory.max").read_text().strip() == str(MEMORY_MAX)
                 and (cgroup / "memory.swap.max").read_text().strip() == "0"
                 and plan["execution_variant"] == VARIANT
                 and sha256(SOURCE.read_bytes()).hexdigest() == plan["files"]["cpu_worker"],
                 "Worker CPU fuera del cgroup, montaje o StageLease sellados")
    target = read(packet / "host-target.json")
    checkpoint = Path(target["checkpoint"])
    auth = read(control / "authorization.json")
    host.require(auth == cpu_authorization(pending_native_documents, plan, packet, out, checkpoint),
                 "Autorización DQ-Pilot CPU divergente")
    request, fingerprint = load_and_validate_request(packet / "request.json")
    recovery = request.get("question_recovery", {})
    personal = recovery.get("version") == "dq-flexible-admission-v11-variable-panel"
    admitted = ((recovery.get("retry") == "computational"
                 or recovery.get("contingency") is True and "contingency_parent" in plan["files"])
                and request["round_index"] in (0, 1, 2)
                if personal else request["round_index"] == 0 and
                request["observer_context_version"] == "dq-flexible-physical-observer-v2" and len(request["images"]) == 10)
    host.require(fingerprint == plan["request_sha256"] and request == expected["input"]["request"]
                 and admitted and request["visual_profile"] == "B_adaptive"
                 and not any(out.iterdir()), "La petición CPU difiere del panel o de la ronda sellada")
    trace = DialoguePhaseTrace(out / "phase-resources.jsonl", operation)

    class Status:
        def emit(self, stage, detail):
            trace.mark(stage.lower(), **detail)

    disable_process_thp()
    trace.mark("checkpoint_verify_start")
    shards = verify_shards(checkpoint)
    trace.mark("checkpoint_verify_done", shards=len(shards))
    import torch

    apply_parallelism(torch, PARALLELISM)
    class PersonalCPUBackend(TransformersCPUResident):
        def generate(self, *, request, request_root):
            from scripts.dq_gb10_ats_q1 import encode_images_sequentially
            from scripts.dq_gb10_sequential_backend import reuse_prefill_mlp_buffers

            core = self.model.model
            features = core.get_image_features

            def encode(pixel_values, image_grid_thw, **kwargs):
                return encode_images_sequentially(features, pixel_values, image_grid_thw, **kwargs)

            core.get_image_features = encode
            try:
                with reuse_prefill_mlp_buffers(core.language_model, torch):
                    return super().generate(request=request, request_root=request_root)
            finally:
                del core.get_image_features

    backend_type = PersonalCPUBackend if personal else TransformersCPUResident
    backend = backend_type(model_root=checkpoint, runtime_manifest=load_runtime_manifest(packet / "runtime.json"))
    handles = {}

    def generation_start():
        handles.update(trace.instrument(backend.model))
        trace.mark("generation_started")

    backend.on_model_generate = generation_start
    backend.on_first_token = lambda: trace.mark("first_token")
    runtime = cpu_runtime(backend=backend, probe=CPUAdmission(out), stage_sink=Status(),
                          outcome_schema=read(native / "schemas/dq_pilot_host_outcome_v1.schema.json"),
                          keep_resident=False)
    try:
        runtime.execute(request_path=packet / "request.json", authorization=auth,
                        operation_root=out, identities=auth)
    finally:
        for handle in handles.values():
            handle.remove()
        runtime.close()
    host.require(runtime.load_count == runtime.generate_count == 1 and not torch.cuda.is_initialized(),
                 "La prueba CPU excedió las llamadas o inicializó CUDA")
    trace.mark("cpu_closed", loads=runtime.load_count, generates=runtime.generate_count, cuda_initialized=False)
    if personal:
        from scripts import pgx_native_dq_worker as close

        host.require(sha256(Path(close.__file__).read_bytes()).hexdigest() == plan["files"]["cpu_close_protocol"],
                     "Protocolo de cierre CPU divergente")
        status = 0 if (out / "generation-projection.json").is_file() else 2
        raise SystemExit(close.wait_for_supervised_release(out, control, operation, status))



def launch(args):
    from scripts import resume_ordinary_after_ct2l_memory as resume
    from scripts.dq56_ordinary_driver_probe import write_once
    from scripts.prepare_ordinary_dq56_candidates import binding
    from scripts.run_ordinary_dialoguevpr import bound
    from scripts.start_ordinary_q1_from_ct2l_cpu import dq_mount_assets, dq_preparer, recover_sealed_panel
    from src.tfg_phase0 import dialogue_text_blocks as blocks
    from src.tfg_phase0.dq56_ordinary_gate import require
    from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file

    previous, path = args.previous, args.workspace
    previous_scope = read(previous / "scope.json")
    parents = previous_scope["parents"]
    cpu_scope = read(bound(parents["cpu_scope"]))
    source = resume.recovered.verify(bound(cpu_scope["source_scope"]), cpu_scope["source_scope"]["sha256"])
    resume.configure(source)
    from backend.atlas_api.dialogue_ordinary import OrdinarySessions, OrdinaryWorkers
    from backend.atlas_api.dialogue_workers import StagePending, Terminal
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts import pgx_native_dq as dq, pgx_native_qwen as qwen

    lease = StageLease.for_host()
    native = Path(source["native_root"])
    mounts = resume.recovered.read(source["mount_configuration"])
    mounts["packets"] = str(path / "packets")
    assets = dq_mount_assets(source, mounts)
    prepare, preparer = dq_preparer(source)
    retained, borrowed, panel_parents = recover_sealed_panel(
        bound(parents["previous_q1_scope"]).parent, source, bound(parents["ranking"]),
        lease, assets, prepare, preparer)
    last_outcome = read(previous / "outcome.json")
    current = read(bound(last_outcome["checkpoint"]))
    old_packet, = (previous / "packets").iterdir()
    decision_path = previous / "native-state" / old_packet.name / "decision.json"
    decision = read(decision_path)
    prior_release = lease.root / (old_packet.name + ".release.json")
    reconciliation = previous / "controller-release-reconciliation.json"
    prior_terminal_sha = blocks.digest(decision["terminal"])
    require(decision["terminal"]["status"] == read(reconciliation)["status"] == "STOPPED_MEMORY"
            and prior_terminal_sha == read(prior_release)["terminal_sha256"] == read(reconciliation)["terminal_sha256"]
            and read(prior_release)["cgroup_state"] == "removed"
            and current["workers"][:-1] == retained["workers"] and current["panels"] == retained["panels"]
            and current["rankings"] == retained["rankings"] and current["text_admissions"] == retained["text_admissions"]
            and current["status"] == "stopped" and current["round"] == 0 and not current["turns"]
            and path.parent == previous.parent and not path.exists(), "El checkpoint ordinario cambió")
    old_request = read(old_packet / "packet/request.json")
    current["workers"].pop()
    current.pop("stop_detail", None)
    bootstrap_failure = None
    claim_path = previous / "cpu-successor-claimed.json"
    if args.recover_unloaded:
        failed = args.recover_unloaded
        previous_cpu = read(failed / "scope.json")
        failed_packet, = (failed / "packets").iterdir()
        failed_decision = failed / "native-state" / failed_packet.name / "decision.json"
        terminal = read(failed_decision)["terminal"]
        release = lease.root / (failed_packet.name + ".release.json")
        log_path = failed_packet / "dq56-control/worker.log"
        log = log_path.read_text()
        require(previous_cpu["source_checkpoint"] == last_outcome["checkpoint"]
                and previous_cpu["instruction"] == binding(args.instruction)
                and terminal["status"] == "FAILED" and read(release)["terminal_sha256"] == blocks.digest(terminal)
                and read(release)["cgroup_state"] == "removed"
                and "FileNotFoundError" in log and any(str(failed_packet / name) in log for name in
                                                       ("pending.json", "packet/host-target.json"))
                and not (failed_packet / "execution/phase-resources.jsonl").exists(),
                "La apertura CPU anterior no acredita cero cargas")
        bootstrap_failure = {"decision": binding(failed_decision), "release": binding(release), "log": binding(log_path)}
        if claim_path.exists():
            earlier = read(claim_path)
            require(Path(earlier["workspace"]) == failed and bound(earlier["scope"]) == failed / "scope.json",
                    "El permiso CPU ya tiene otro sucesor")
            claim_path = failed / "cpu-successor-claimed.json"
    path.mkdir(mode=0o700)
    archived = path / SOURCE.name
    with archived.open("xb") as stream:
        stream.write(SOURCE.read_bytes())
    profile = mounts["profiles"]["dq-question"]
    cpu_sources = {
        "cpu_worker": SOURCE,
        "cpu_backend": native / "research/dq_pilot_cpu_resident.py",
        "cpu_tools": native / "scripts/run_dq_cpu_worker.py",
        "cpu_parallelism": native / "scripts/qwen_cpu_parallelism.py",
    }
    targets = {row["target"] for row in profile["bindings"]}
    for key, file in cpu_sources.items():
        if str(file) not in targets:
            profile["bindings"].append({"source": str(archived if key == "cpu_worker" else file),
                                        "target": str(file), "type": "file"})
    # Keep the canonical DQ entry available for packet validation.
    profile.update(entry=str(SOURCE), entry_sha256=binding(archived)["sha256"])
    write_once(path / "mounts.json", mounts)
    outbox = path / "released"
    outbox.mkdir(mode=0o750)
    outbox.chmod(0o2750)
    deadline = datetime.now(timezone.utc) + timedelta(minutes=35)
    scope = path / "scope.json"
    write_once(scope, {"instruction": binding(args.instruction), "operator": binding(archived),
                       "source_checkpoint": last_outcome["checkpoint"], "prior_terminal": binding(decision_path),
                       "prior_release": binding(prior_release), "prior_reconciliation": binding(reconciliation),
                       "seal": panel_parents, "mounts": binding(path / "mounts.json"),
                       "recovered_before_load": bootstrap_failure,
                       "native_cpu": {key: binding(file) for key, file in cpu_sources.items() if key != "cpu_worker"},
                       "timeout_seconds": TIMEOUT, "expires_at": deadline.isoformat(),
                       "memory_max_bytes": MEMORY_MAX, "minimum_available_bytes": MIN_AVAILABLE,
                       "loads": 1, "generations": 1, "retries": 0, "qwen_loads": 0, "ct2l_loads": 0})
    write_once(claim_path, {"workspace": str(path), "scope": binding(scope)})
    manifest = {**source, "workspace": str(path), "mount_configuration": binding(path / "mounts.json"), **borrowed}
    permission = {"authority_sha256": binding(scope)["sha256"], "expires_at": deadline.isoformat(),
                  "session_id": current["id"]}

    def build(expected, *, files, image_id):
        require(expected["stage"] == "E0" and image_id is None, "Alcance CPU limitado a Q1")
        return {**dq.visual.launch_plan(expected, files=files, image_id=image_id), "execution_variant": VARIANT,
                "timeout_seconds": TIMEOUT, "cgroup_memory_max": MEMORY_MAX, "memory_swap_max_bytes": 0}

    class Supervisor(dq.Supervisor):
        build_plan = staticmethod(build)

    class Workers(OrdinaryWorkers):
        def run(self, operation, payload, cancelled):
            from scripts.pgx_native_qwen import native_bytes

            require(operation["stage"] == "question" and operation["round"] == 0 and not cancelled.is_set()
                    and operation["input_sha256"] == blocks.digest(payload)
                    and bounds_open(), "Operación fuera del alcance de Q1 CPU")
            expected, gpu_plan = self.materialize(operation, payload, cancelled)
            request = expected["input"]["request"]
            ignored = {"session_id", "request_id"}
            require({k: v for k, v in request.items() if k not in ignored}
                    == {k: v for k, v in old_request.items() if k not in ignored},
                    "La petición CPU cambió el prompt, procesador o panel")
            key = blocks.digest(expected)
            folder = self.packets / key
            packet = folder / "packet"
            plan = build(expected, files={**gpu_plan["files"], **{key: binding(file)["sha256"]
                         for key, file in cpu_sources.items()}}, image_id=None)
            draft = packet / "plan.pending.json"
            require(read(draft)["plan"] == gpu_plan, "Borrador de Q1 divergente")
            scratch = packet / "cpu-plan.pending.json"
            write_once(scratch, {"plan": plan, "plan_sha256": blocks.digest(plan),
                                 "approved": False, "gpu_authorized": False})
            scratch.replace(draft)
            write_once(folder / "pending.json", {"expected": expected, "plan": plan})
            approval = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": key,
                        "plan_sha256": blocks.digest(plan), "mode": "real", "approved": True,
                        "maximum_launches": 1, "expires_at": deadline.isoformat()}
            seal = sha256(native_bytes(approval)).hexdigest()
            auth = folder / "authorization.operator.json"
            write_once(auth, {"authorization": approval, "approved_sha256": seal})
            mount, raw = self.mounts.build(session=operation["session_id"], profile="dq-question",
                                           expected=expected, plan=plan, native_approval_sha256=binding(auth)["sha256"])
            view = json.loads(raw)
            view.update(devices=[], arguments=["--worker", str(folder), str(native)])
            additions = (folder / "pending.json", packet / "host-target.json")
            for asset in additions:
                view["bindings"].append({"source": str(asset), "target": str(asset), "type": "file"})
            require({folder / "pending.json", packet / "host-target.json", packet / "plan.pending.json",
                     packet / "processor.json", packet / "request.json", packet / "runtime.json",
                     native / "schemas/dq_pilot_host_outcome_v1.schema.json"}
                    <= {Path(row["target"]) for row in view["bindings"]}, "Faltan activos en el montaje de Q1 CPU")
            dq.mounted.validate(view)
            write_once(mount, view)
            mount_sha = binding(mount)["sha256"]

            class Port(dq.Port):
                def verify_view(self, current_plan):
                    actual = dq.mounted.load_plan(mount, mount_sha)
                    require(actual == view and current_plan["operation_sha256"] == key and not actual["devices"],
                            "Montaje divergente de la Q1 CPU")

                def extra_assets(self):
                    return {**super().extra_assets(), **cpu_sources}

                def preflight(self, plan):
                    report = super().preflight(plan)
                    require(report["host_available_bytes"] >= MIN_AVAILABLE, "Margen CPU inferior a 60 GiB")
                    return report

                def start(self, plan):
                    self.verify_packet()
                    self.verify_view(plan)
                    owner = read(lease.owner)
                    require(owner["operation_sha256"] == key and owner["authorization_sha256"] == seal
                            and dq.host._unit(self.unit)["LoadState"] == "not-found" and bounds_open()
                            and not dq.host._cuda_pids() and not dq.host.ollama_models()
                            and dq.host._other_pipeline_absent(),
                            "StageLease, ventana o exclusión divergente antes de Q1 CPU")
                    self.control.mkdir(mode=0o700)
                    self.output.mkdir(mode=0o700)
                    (folder / "mount-root").mkdir(mode=0o700)
                    write_once(self.control / "lease-claim.json", owner)
                    write_once(self.control / "authorization.json",
                               cpu_authorization(prepare, plan, packet, self.output, self.checkpoint))
                    return qwen.launch_mounted(self, plan)

            port = Port(root=folder, expected=expected, plan=plan, lease=lease, cancelled=cancelled,
                        fingerprint=mount_sha)
            supervisor = Supervisor(state=path / "native-state", inbox=folder / "inbox", lease=lease, worker=port)
            dispatch = {"scope": {"session_id": expected["session_id"]}}
            if cancelled.is_set():
                raise InterruptedError("Q1 CPU cancelada antes de reclamar StageLease")
            write_once(path / "dispatch-intent.json", {"operation": operation, "native": key, "mount_sha256": mount_sha})
            started = monotonic()
            result = supervisor.run(expected, plan, authorization=approval, approved_sha256=seal, output=port.output)
            if not (lease.root / f"{key}.release.json").is_file() and result["status"] != "SUCCEEDED":
                result = supervisor.reconcile(expected, output=port.output)
            adapter = dq.Adapter(self.packets, path / "native-state", lease.root, outbox)
            release = adapter._result(key, dispatch, expected, result, port, cancelled.is_set())
            telemetry = {"dispatch_release": release, "stage_wall_seconds": monotonic() - started,
                         "supervisor_terminal": {field: release[field] for field in ("terminal_sha256", "release_sha256")}}
            if release["status"] != "SUCCEEDED":
                return Terminal(**operation, status=release["status"], released=True, telemetry=telemetry)
            released = bounded_file(outbox / f"{key}.json", os.geteuid(), limit=1024**2)
            output = json.loads(released)
            require(sha256(released).hexdigest() == release["output_sha256"]
                    and output["operation_sha256"] == key and output["session_id"] == expected["session_id"]
                    and output["native_terminal_sha256"] == release["terminal_sha256"]
                    and output["release_sha256"] == release["release_sha256"], "Proyección CPU divergente")
            projected = self.project_result(operation, payload, output)
            return Terminal(**operation, status="SUCCEEDED", released=True, result=projected, telemetry=telemetry)

    def bounds_open():
        return datetime.now(timezone.utc) < deadline

    class Sessions(OrdinarySessions):
        def review_question(self, session, payload, question):
            operation = session["workers"][-1]
            review = path / "question-review.request.json"
            evidence = {"operation": operation["operation"],
                        "terminal": operation["terminal"]["telemetry"]["supervisor_terminal"],
                        "question_sha256": blocks.digest(question), "context_sha256": blocks.digest(payload),
                        "validation": "directed_flexible_review", "ground_truth_used": False}
            if review.exists():
                require(read(review) == evidence, "Solicitud de revisión de Q1 CPU divergente")
            else:
                write_once(review, evidence)
            raise StagePending("awaiting_question_review", review)

    workers = Workers(path, manifest, permission)
    with closing(Sessions(path / "sessions", workers, workers.profile.area,
                          visual_profile="B_adaptive", visual_minimum=9)) as store:
        store.transition(current, "queued")
        with resume.recovered.ComputeOccupancy() as occupancy, resume.recovered.controlled_host(occupancy, deadline):
            require(occupancy.count() == 0 and not lease.owner.exists(), "Host ocupado antes de Q1 CPU")
            store.run(current["id"], Event())
        final = store.load(current["id"])
        write_once(path / "outcome.json", {"status": final["status"], "stop_code": final.get("stop_code"),
                   "checkpoint": binding(path / "sessions" / (current["id"] + ".json"))})
        if final["status"] == "awaiting_question_review":
            print(final["status"], flush=True)
            return 0
        print(final["status"], final.get("stop_code"), final["workers"][-1].get("reason"), flush=True)
        return 2


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(Path(sys.argv[2]).resolve(strict=True), Path(sys.argv[3]).resolve(strict=True))
    else:
        sys.path.insert(0, str(ROOT))
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ("previous", "workspace", "instruction"):
            parser.add_argument(name, type=lambda value: Path(value).resolve())
        parser.add_argument("--recover-unloaded", type=lambda value: Path(value).resolve(strict=True))
        os.umask(0o077)
        raise SystemExit(launch(parser.parse_args()))
