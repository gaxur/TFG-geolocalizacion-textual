#!/usr/bin/env python3
"""Ejecuta Q1 v6 con el paquete CPU admitido y los perfiles DQ56 existentes."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
from threading import Event
from time import monotonic
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import resume_ordinary_after_ct2l_memory as resume
from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.run_dialoguevpr_after_quiet_window import sample_window
from scripts.run_ordinary_dialoguevpr import bound
from scripts.run_ordinary_dq_cpu import MEMORY_MAX, MIN_AVAILABLE, TIMEOUT, VARIANT, cpu_authorization
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.dq56_ordinary_gate import require
from src.tfg_phase0.dq_iterative_context import UNNUMBERED_OBSERVER_VERSION

RUNTIME = ROOT / ".runtime/mvp-general-development"
CANDIDATE = RUNTIME / "dq-observer-unnumbered-20261202"
PRIOR = RUNTIME / "hybrid-ordinary-q1-cpu-20261202-03"
BASE = RUNTIME / "dialoguevpr-ordinary-stable-memory-r3-20261202/scope.json"
BUDGET = "tfg-dq-pilot-v6-development-budget/v1"
DEVICE_FOLDERS = {"GB10": "q1-gb10", "CPU": "q1-cpu"}
OVERLAYS = {
    "runtime_implementation": "research/dq_pilot_gb10_runtime_v1.py",
    "flexible_contract": "research/dq_pilot_flexible_v1.py",
    "iterative_context": "src/tfg_phase0/dq_iterative_context.py",
}


def read(path):
    return json.loads(path.read_bytes())


def load_overlay(name, path):
    require(name not in sys.modules, f"Importación previa de {name}")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)


def source_package(lease):
    previous_outcome = read(PRIOR / "functional-review/outcome.json")
    saved = read(bound(previous_outcome["checkpoint"]))
    packet, = (PRIOR / "packets").iterdir()
    previous = read(packet / "pending.json")
    decision_path = PRIOR / "native-state" / packet.name / "decision.json"
    decision = read(decision_path)
    release_path = lease.root / f"{packet.name}.release.json"
    release = read(release_path)
    terminal = decision["terminal"]
    require(previous["plan"]["operation_sha256"] == blocks.digest(previous["expected"]) == packet.name
            and terminal["status"] == "SUCCEEDED" and decision["postflight"]["resource_release_verified"]
            and release["terminal_sha256"] == blocks.digest(terminal) and release["cgroup_state"] == "removed"
            and saved["round"] == 0 and not saved["turns"] and len(saved["panels"]) == 1
            and [(r["operation"]["stage"], r["status"]) for r in saved["workers"][:3]]
            == [("text", "SUCCEEDED"), ("retrieval", "SUCCEEDED"), ("panel", "SUCCEEDED")]
            and all(r["terminal"]["released"] for r in saved["workers"][:3]),
            "E0, CT2L CPU o panel previo divergentes")
    return saved, packet, previous, {
        "checkpoint": previous_outcome["checkpoint"], "decision": binding(decision_path),
        "release": binding(release_path), "packet": binding(packet / "pending.json"),
    }


def configure():
    budget_path = CANDIDATE / "budget.json"
    budget = read(budget_path)
    require(budget["contract"] == BUDGET and budget["prompt_version"] == UNNUMBERED_OBSERVER_VERSION
            and budget["limits"]["loads"] == budget["limits"]["generations"] == 4
            and budget["limits"]["automatic_retries"] == budget["limits"]["downloads"] == 0,
            "Presupuesto v6 divergente")
    for field in ("audit", "patch", "context", "request_q1", "processor_q1", "review_audit"):
        bound(budget[field])
    old_scope = read(PRIOR / "scope.json")
    recovered_scope = read(bound(old_scope["seal"]["previous_q1_scope"]))
    cpu_scope = read(bound(recovered_scope["parents"]["cpu_scope"]))
    require(bound(cpu_scope["source_scope"]) == BASE, "Alcance de origen divergente")
    scope = read(bound(cpu_scope["source_scope"]))
    # The source seal is used for custody and mounting. This continuation
    # never enters its historical controller or dispatches its E0 packet.
    for field in ("local_custody", "mount_configuration", "exclusion", "photo_pool"):
        bound(scope[field])
    custody = resume.recovered.read(scope["local_custody"])
    lock = (Path(custody["lease"]) / "lease.lock").stat()
    require(lock.st_uid == os.geteuid() and (lock.st_dev, lock.st_ino)
            == (custody["lock_device"], custody["lock_inode"]), "StageLease histórico divergente")
    native = Path(scope["native_root"])
    overlay = {
        label: bound(budget["context"]) if label == "iterative_context" else CANDIDATE / "review-runtime" / relative
        for label, relative in OVERLAYS.items()
    }
    # Audit identifies the two reviewed sources from the sealed candidate.
    expected_hashes = {
        "runtime_implementation": "c9099a090bf6f30189dc3ed9514474ef44b5d4f0def0d4fbd12d38ccf1928f76",
        "flexible_contract": "c0924f2b1b71774e94c956b6d59efd5fb78a47011d481828e2fa46734cefcab1",
    }
    sys.path.append(str(native))
    for label in ("flexible_contract", "runtime_implementation"):
        fingerprint = expected_hashes[label]
        path = overlay[label]
        bound({"path": str(path), "sha256": fingerprint})
        load_overlay("research." + path.stem, path)
    resume.configure(scope)
    return budget, budget_path, scope, overlay


def rekey_request(budget, previous):
    request = read(bound(budget["request_q1"]))
    historical = previous["expected"]["input"]["request"]
    changed = {"request_id", "observer_context_version", "native_messages", "native_prompt_identity",
               "processor_expectation"}
    require({k: v for k, v in request.items() if k not in changed}
            == {k: v for k, v in historical.items() if k not in changed}
            and len(request["images"]) == 10 and request["round_index"] == 0,
            "La petición v6 cambió el historial o el panel")
    from research.dq_pilot_gb10_runtime_v1 import concise_request_messages
    rendered = concise_request_messages(request)
    require(request["native_messages"] == rendered.pop("messages")
            and request["native_prompt_identity"] == rendered
            and request["observer_context_version"] == UNNUMBERED_OBSERVER_VERSION,
            "La petición v6 no reproduce el prompt sellado")
    report = read(bound(budget["processor_q1"]))
    require(report["request_sha256"] == budget["request_q1"]["sha256"]
            and report["expectation"] == request["processor_expectation"]
            and report["expectation"]["input_tokens"] == 2944, "Procesador v6 divergente")
    return request, report


def materialize(path, device, budget, scope, overlay, old_packet, previous):
    from scripts import pgx_native_dq as dq
    from scripts.pgx_materialize_operation_mount import OperationMounts
    from scripts.run_dq_flexible_concise import seal_expected

    request, report = rekey_request(budget, previous)
    native = Path(scope["native_root"])
    operation_id = str(uuid4())
    prior = previous["expected"]
    session_id = "dq-dev-b-flexible-" + operation_id
    request["session_id"] = session_id
    expected = seal_expected({**prior, "operation_id": operation_id, "session_id": session_id,
                              "input": {**prior["input"], "request": request}})
    key = blocks.digest(expected)
    folder = path / "packets" / key
    packet = folder / "packet"
    packet.mkdir(parents=True, mode=0o700)
    (packet / "media").mkdir(mode=0o700)
    old = old_packet / "packet"
    files = previous["plan"]["files"].copy()

    def publish(name, content):
        filename = name.replace("_", "-") + ".json" if name != "prior" else "prior-run.json"
        raw = dq.native_bytes(content)
        dq.publish(packet / filename, raw)
        files[name] = sha256(raw).hexdigest()

    for name in ("runtime", "normalized_runtime", "host_runtime", "panel", "ranking", "reserve", "lineage"):
        filename = name.replace("_", "-") + ".json"
        shutil.copyfile(bound({"path": str(old / filename), "sha256": files[name]}), packet / filename)
    for row in request["images"]:
        relative = row["logical_path"]
        shutil.copyfile(bound({"path": str(old / relative), "sha256": row["sha256"]}), packet / relative)
    checkpoint = Path(read(old / "host-target.json")["checkpoint"])
    output = folder / "execution"
    publish("host_target", {"packet": str(packet), "checkpoint": str(checkpoint), "output": str(output)})
    publish("request", request)
    publish("processor", {**report, "request_sha256": files["request"]})
    publish("prior", {**read(old / "prior-run.json"), "operation_sha256": key})
    for name in ("cpu_worker", "cpu_backend", "cpu_tools", "cpu_parallelism"):
        del files[name]
    extra = overlay.copy()
    settings = resume.recovered.read(scope["mount_configuration"])
    settings["packets"] = str(path / "packets")
    profile = settings["profiles"]["dq-question"]
    bindings = profile["bindings"]
    for label, source in overlay.items():
        target = str(native / OVERLAYS[label])
        rows = [row for row in bindings if row["target"] == target]
        require(len(rows) == 1, f"Falta el destino nativo {label}")
        rows[0]["source"] = str(source)
    from scripts.start_ordinary_q1_from_ct2l_cpu import dq_mount_assets
    dq_mount_assets(scope, settings)

    if device == "CPU":
        original = ROOT / "scripts/run_ordinary_dq_cpu.py"
        cpu_worker = path / original.name
        source = original.read_text()
        match = '"dq-flexible-physical-observer-v2"'
        require(source.count(match) == 1, "Contrato histórico CPU divergente")
        cpu_worker.write_text(source.replace(match, repr(UNNUMBERED_OBSERVER_VERSION)))
        extra.update(cpu_worker=cpu_worker, cpu_backend=native / "research/dq_pilot_cpu_resident.py",
                     cpu_tools=native / "scripts/run_dq_cpu_worker.py",
                     cpu_parallelism=native / "scripts/qwen_cpu_parallelism.py")
        for label, file in extra.items():
            if label.startswith("cpu_"):
                target = str(original if label == "cpu_worker" else file)
                if not any(row["target"] == target for row in bindings):
                    bindings.append({"source": str(file), "target": target, "type": "file"})
        profile.update(entry=str(original), entry_sha256=binding(cpu_worker)["sha256"])
    files.update({name: binding(asset)["sha256"] for name, asset in extra.items()})
    plan = dq.expected_plan(expected, files=files, image_id=None)
    if device == "CPU":
        plan.update(execution_variant=VARIANT, timeout_seconds=TIMEOUT, cgroup_memory_max=MEMORY_MAX,
                    memory_swap_max_bytes=0)
    write_once(folder / "pending.json", {"expected": expected, "plan": plan})
    write_once(packet / "plan.pending.json", {"plan": plan, "plan_sha256": blocks.digest(plan),
                                             "approved": False, "gpu_authorized": False})
    write_once(path / "mounts.json", settings)
    mounts = OperationMounts(path / "mounts.json", binding(path / "mounts.json")["sha256"],
                             publisher_uid=os.geteuid(), packet_uid=os.geteuid())
    return dq, mounts, expected, plan, folder, extra


def launch(device, path, budget, budget_path, scope, overlay, lease, saved, old_packet, previous, parents):
    from scripts.pgx_native_qwen import native_bytes
    from scripts.start_ordinary_q1_from_ct2l_cpu import dq_preparer, qualified_dq_authorization

    dq, mounts, expected, plan, folder, extra = materialize(path, device, budget, scope, overlay, old_packet, previous)
    key = plan["operation_sha256"]
    prepare, preparer = dq_preparer(scope)
    deadline = datetime.now(timezone.utc) + timedelta(seconds=plan["timeout_seconds"] + 180)
    approval = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": key,
                "plan_sha256": blocks.digest(plan), "mode": "real", "approved": True,
                "maximum_launches": 1, "expires_at": deadline.isoformat()}
    approval_sha = sha256(native_bytes(approval)).hexdigest()
    auth_path = folder / "authorization.operator.json"
    write_once(auth_path, {"authorization": approval, "approved_sha256": approval_sha})
    mount_path, raw = mounts.build(session=saved["id"], profile="dq-question", expected=expected,
                                  plan=plan, native_approval_sha256=binding(auth_path)["sha256"])
    view = json.loads(raw)
    if device == "CPU":
        view.update(devices=[], arguments=["--worker", str(folder), scope["native_root"]])
        view["bindings"].extend({"source": str(asset), "target": str(asset), "type": "file"}
                                for asset in (folder / "pending.json", folder / "packet/host-target.json"))
    dq.mounted.validate(view)
    write_once(mount_path, view)
    mount_asset = binding(mount_path)
    scope_path = path / "scope.json"
    write_once(scope_path, {"candidate": binding(budget_path), "operation": key, "checkpoint_parents": parents,
                            "sources": {name: binding(asset) for name, asset in extra.items()},
                            "mount": mount_asset, "launcher": binding(Path(__file__)), "preparer": preparer,
                            "profile": device, "maximum_loads": 1, "maximum_generations": 1,
                            "qwen_loads": 0, "ct2l_loads": 0, "downloads": 0, "retries": 0})

    class Port(dq.Port):
        def extra_assets(self):
            return {**super().extra_assets(), **extra}

        def verify_view(self, current_plan):
            if device == "GB10":
                return super().verify_view(current_plan)
            require(dq.mounted.load_plan(mount_path, mount_asset["sha256"]) == view
                    and current_plan["operation_sha256"] == key and not view["devices"],
                    "Vista CPU divergente")

        def preflight(self, current_plan):
            result = super().preflight(current_plan)
            if device == "CPU":
                require(result["host_available_bytes"] >= MIN_AVAILABLE, "Margen CPU inferior a 60 GiB")
            return result

        def start(self, current_plan):
            if device == "GB10":
                return super().start(current_plan)
            self.verify_packet()
            self.verify_view(current_plan)
            owner = read(lease.owner)
            require(owner["operation_sha256"] == key and owner["authorization_sha256"] == approval_sha
                    and dq.host._unit(self.unit)["LoadState"] == "not-found"
                    and not dq.host._cuda_pids() and not dq.host.ollama_models()
                    and dq.host._other_pipeline_absent(), "Recursos o StageLease divergentes")
            self.control.mkdir(mode=0o700)
            self.output.mkdir(mode=0o700)
            (folder / "mount-root").mkdir(mode=0o700)
            write_once(self.control / "lease-claim.json", owner)
            write_once(self.control / "authorization.json",
                       cpu_authorization(prepare, plan, self.packet, self.output, self.checkpoint))
            return dq.launch_mounted(self, current_plan)

    class Supervisor(dq.Supervisor):
        @staticmethod
        def build_plan(operation, *, files, image_id):
            base = dq.expected_plan(operation, files=files, image_id=image_id)
            if device == "CPU":
                base.update(execution_variant=VARIANT, timeout_seconds=TIMEOUT, cgroup_memory_max=MEMORY_MAX,
                            memory_swap_max_bytes=0)
            return base

    port = Port(root=folder, expected=expected, plan=plan, lease=lease, cancelled=Event(),
                fingerprint=mount_asset["sha256"])
    port.verify_packet()
    port.verify_view(plan)
    supervisor = Supervisor(state=path / "native-state", inbox=folder / "inbox", lease=lease, worker=port)
    print(f"Q1 v6 {device}: paquete y montaje verificados.", flush=True)
    with resume.recovered.ComputeOccupancy() as occupancy, resume.recovered.controlled_host(occupancy, deadline):
        if device == "GB10":
            window = sample_window(occupancy, dq.host, lease, deadline, path / "quiet-window.json",
                                   binding(scope_path)["sha256"])
            if window["verdict"] != "pass_clean":
                write_once(path / "outcome.json", {"status": "GB10_WINDOW_UNAVAILABLE", "reason": window["reason"],
                                                   "generations": 0, "model_loads": 0})
                return 2
        require(occupancy.count() == 0 and not lease.owner.exists(), "Host ocupado antes de Q1 v6")
        write_once(path / "dispatch-intent.json", {"scope": binding(scope_path), "permission": binding(auth_path)})
        print(f"Q1 v6 {device}: despacho DQ56.", flush=True)
        started = monotonic()
        with qualified_dq_authorization(prepare):
            terminal = supervisor.run(expected, plan, authorization=approval, approved_sha256=approval_sha, output=port.output)
            if not (lease.root / f"{key}.release.json").is_file() and terminal["status"] != "SUCCEEDED":
                terminal = supervisor.reconcile(expected, output=port.output)
    return record_outcome(dq, lease, path, device, expected, terminal, monotonic() - started)


def record_outcome(dq, lease, path, device, expected, terminal, wall):
    outbox = path / "released"
    if not outbox.exists():
        outbox.mkdir(mode=0o750)
        outbox.chmod(0o2750)
    adapter = dq.Adapter(path / "packets", path / "native-state", lease.root, outbox)
    receipt = adapter._release(expected, terminal, False)
    key = blocks.digest(expected)
    outcome = {"status": terminal["status"], "operation_sha256": key, "device": device,
               "stage_wall_seconds": wall, "stop_reason": terminal.get("stop_reason"),
               "release": receipt, "review_required": terminal["status"] == "SUCCEEDED"}
    if outcome["review_required"]:
        from types import SimpleNamespace
        plan = read(path / "packets" / key / "pending.json")["plan"]
        outcome["question"] = adapter.project(terminal, SimpleNamespace(plan=plan))
    write_once(path / "outcome.json", outcome)
    print(outcome["status"], outcome["stop_reason"], flush=True)
    return 0 if outcome["review_required"] else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("device", choices=DEVICE_FOLDERS)
    parser.add_argument("--recover-released", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    budget, budget_path, scope, overlay = configure()
    from research.dq_pilot_stage_lease_v1 import StageLease

    lease = StageLease.for_host()
    saved, old_packet, previous, parents = source_package(lease)
    if args.device == "CPU":
        gb10 = read(CANDIDATE / DEVICE_FOLDERS["GB10"] / "outcome.json")
        require(gb10["status"] == "GB10_WINDOW_UNAVAILABLE"
                or (gb10["status"] == "STOPPED_MEMORY" and gb10["release"]["release_sha256"]),
                "El presupuesto no admite el respaldo CPU")
    path = CANDIDATE / DEVICE_FOLDERS[args.device]
    if args.recover_released:
        from scripts import pgx_native_dq as dq
        key = read(path / "scope.json")["operation"]
        expected = read(path / "packets" / key / "pending.json")["expected"]
        decision = read(path / "native-state" / key / "decision.json")
        require(decision["postflight"]["resource_release_verified"] is True,
                "Falta acreditar la liberación antes de recuperar")
        return record_outcome(dq, lease, path, args.device, expected, decision["terminal"], None)
    path.mkdir(mode=0o700)
    return launch(args.device, path, budget, budget_path, scope, overlay, lease, saved, old_packet, previous, parents)


if __name__ == "__main__":
    raise SystemExit(main())
