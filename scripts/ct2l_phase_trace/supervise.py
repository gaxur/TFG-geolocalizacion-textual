#!/usr/bin/env python3
"""Prepare and seal the instrumented successor, reusing the DQ56 supervisor."""

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts import qualify_ct2l_independent as legacy
from scripts.ct2l_phase_trace.journal import CONTRACT, REQUIRED_PHASES, TRACE_FILE, Trace, TraceError, inspect_trace, trace_complete


WORKER = Path(__file__).with_name("worker.py").resolve()
SOURCE = Path(__file__).resolve()
PREVIOUS = legacy.ENVIRONMENT / "qualification-e3-supervised-20261201"
PREVIOUS_SHA = "bc16c06a5e279efbbc30620ecb39fbf1348cbc2ddb0d31cfc595d9e42dde71a0"
PREVIOUS_DIAGNOSIS_SHA = "1d349bf642465cb7e13b74c98faf59ce1339efb551e1055dba05d3c725ee5d46"
SCOPE_CONTRACT = "ct2l-independent-equivalence-traced-scope/v1"
UNCHANGED = ("criteria", "lease_root", "policy_sha256", "device", "limits", "isolation")
CODE_PATHS = (SOURCE, WORKER, SOURCE.with_name("journal.py"), SOURCE.with_name("offline_checks.py"))

read, require, checksum = legacy.read, legacy.require, legacy.checksum
publish, native_bytes, digest, file_digest = legacy.publish, legacy.native_bytes, legacy.digest, legacy.file_digest


def asset(path):
    fixed = path.resolve(strict=True)
    return {"path": str(fixed), "sha256": checksum(fixed)}


def trace_rules():
    return {"contract": CONTRACT, "file": f"dq56-control/{TRACE_FILE}", "clock": "CLOCK_MONOTONIC",
            "required_phases": sorted(REQUIRED_PHASES), "append": "one_os_write_per_event",
            "truncated_tail": "diagnostic_only", "results_require_terminal_success": True}


def previous_attempt(prior_path):
    directory = prior_path.parent
    require(checksum(prior_path) == PREVIOUS_SHA, "El alcance anterior no reproduce su SHA-256")
    diagnosis_path = directory / "qualification-analysis.json"
    require(checksum(diagnosis_path) == PREVIOUS_DIAGNOSIS_SHA, "La huella del diagnóstico anterior no coincide")
    records = read(diagnosis_path)
    require(records["terminal"]["status"] == "STOPPED_MEMORY" and records["scope_sha256"] == PREVIOUS_SHA,
            "Falta el terminal anterior por presión de memoria")
    for name, expected in records["sources_sha256"].items():
        require(checksum(ROOT / name) == expected, f"Recibo histórico divergente: {name}")
    monitor_path = directory / "dq56-control/monitor.jsonl"
    samples = [json.loads(row) for row in monitor_path.read_bytes().splitlines()]
    monitor = legacy.host.MemoryGuard(allow_warning=True)
    observed = [monitor.observe(sample) for sample in samples]
    require(all((result["memory_guard"], result["memory_guard_reason"]) == (row["memory_guard"], row["memory_guard_reason"])
                for result, row in zip(observed, samples, strict=True)), "El replay del guard difiere del recibo histórico")
    warning, stop = samples[-2:]
    require(stop["memory_guard_reason"] == "host_psi_stall_repeated"
            and [max(row["memory_deltas"]["host_psi_us"].values()) for row in (warning, stop)] == [1036, 4],
            "El veto de PSI no corresponde al intento anterior")
    return {"status": "REPRODUCED_OFFLINE", "monitor_sha256": checksum(monitor_path), "samples": len(samples),
            "rule": stop["memory_guard_reason"], "warning_to_stop_ns": stop["monotonic_ns"] - warning["monotonic_ns"],
            "warning": {key: warning[key] for key in ("memory_deltas", "host_available_bytes", "memory_psi_avg10",
                        "host_memory_pressure", "cgroup_memory_current", "blocking_vmstat_deltas", "swap_used_bytes",
                        "process_rss_bytes", "process_swap_bytes", "stage", "cuda", "ollama", "historical_ct2l_guard")},
            "stop": {key: stop[key] for key in ("memory_deltas", "host_available_bytes", "memory_psi_avg10",
                     "host_memory_pressure", "cgroup_memory_current", "blocking_vmstat_deltas", "swap_used_bytes",
                     "process_rss_bytes", "process_swap_bytes", "stage", "cuda", "ollama", "historical_ct2l_guard")},
            "last_proven_worker_state": "DQ56_WORKER_STARTED_AND_ARMED", "pulses_source": None,
            "process_rss_attributable": False, "worker_cuda_observed_during": None,
            "process_exit": records["systemd"], "cuda_processes_after": records["remaining_cuda_processes"],
            "cgroup_peak_bytes": records["cgroup_peak_bytes"], "timings_seconds": records["timings_seconds"]}


def prepare(directory, preparation, passive):
    require(not directory.exists(), "El destino del alcance ya existe")
    prior_path = PREVIOUS / "scope.json"
    earlier = read(prior_path)
    forensics = previous_attempt(prior_path)
    legacy.verify_files(earlier, prior_path, PREVIOUS_SHA, full=True)
    attachment = {"attachment": asset(preparation), "preparation_authorized": True, "inference_authorized": False}
    files = dict(earlier["files"])
    files.update(legacy_worker=files["worker"], worker=asset(WORKER), previous_scope=asset(prior_path),
                 previous_diagnosis=asset(PREVIOUS / "qualification-analysis.json"),
                 passive_memory_window=asset(passive), **{path.name: asset(path) for path in CODE_PATHS})
    with TemporaryDirectory(prefix="ct2l-traced-offline-") as temporary:
        result = Path(temporary) / "offline-proof.json"
        subprocess.run([str(legacy.worker_python(earlier)), "-IB", str(SOURCE.with_name("offline_checks.py")), str(result)],
                       env={"PATH": "/usr/bin:/bin", "CUDA_VISIBLE_DEVICES": "", "OPENBLAS_NUM_THREADS": "2"},
                       cwd=ROOT, timeout=90, check=True)
        tests = read(result)
    require(tests["status"] == "PASS" and tests["inferences"] == tests["model_loads"] == 0, "Pruebas offline CT2L incompletas")
    tests["supervisor_publication"] = verify_publication_offline()
    directory.mkdir(mode=0o700)
    documents = {"preparation_authorization": attachment, "offline_trace_proof": tests, "previous_memory_replay": forensics}
    for name, document in documents.items():
        path = directory / f"{name.replace('_', '-')}.json"
        publish(path, native_bytes(document))
        files[name] = asset(path)
    operation = str(uuid4())
    scope = {**{key: earlier[key] for key in UNCHANGED}, "contract": SCOPE_CONTRACT, "status": "PENDING_AUTHORIZATION",
             "expected": {**earlier["expected"], "operation_id": operation, "session_id": "ct2l-traced-" + operation},
             "files": files, "predecessor_scope_sha256": PREVIOUS_SHA, "trace": trace_rules()}
    path = directory / "scope.json"
    publish(path, native_bytes(scope))
    print(checksum(path))


def verify_scope(scope, path, seal, *, full):
    require(checksum(path) == seal and scope["contract"] == SCOPE_CONTRACT and scope["status"] == "PENDING_AUTHORIZATION"
            and scope["predecessor_scope_sha256"] == PREVIOUS_SHA and scope["trace"] == trace_rules(),
            "Contrato, sello o sucesión CT2L divergente")
    files = scope["files"]
    previous = Path(files["previous_scope"]["path"])
    require(checksum(previous) == PREVIOUS_SHA and files["previous_diagnosis"]["sha256"] == PREVIOUS_DIAGNOSIS_SHA,
            "Evidencia anterior divergente")
    earlier = read(previous)
    expected = scope["expected"]
    require(all(scope[key] == earlier[key] for key in UNCHANGED) and files["legacy_worker"] == earlier["files"]["worker"]
            and all(files[name] == binding for name, binding in earlier["files"].items() if name != "worker")
            and expected["operation_id"] != earlier["expected"]["operation_id"]
            and expected == {**earlier["expected"], "operation_id": expected["operation_id"],
                             "session_id": "ct2l-traced-" + expected["operation_id"]}
            and all(files[code.name]["path"] == str(code) for code in CODE_PATHS), "Configuración o guardas anteriores divergentes")
    # Port.start and verify_files are reused verbatim. This process selects the worker from the successor seal.
    legacy.WORKER = WORKER
    legacy.verify_files(scope, path, seal, full=full)


def collect_trace(directory, seal, operation_hash):
    control = directory / "dq56-control"
    trace = control / TRACE_FILE
    if not trace.exists():
        return {"status": "MISSING", "trace_sha256": None}
    try:
        identity = read(control / "armed")
        if identity["operation_sha256"] != operation_hash:
            raise TraceError("Gate de otra operación")
        summary = inspect_trace(trace, scope_sha256=seal, operation_sha256=operation_hash, pid=identity["pid"])
    except (OSError, ValueError, KeyError) as error:
        return {"status": "INVALID", "trace_sha256": checksum(trace) if trace.is_file() else None, "error": str(error)}
    monitor = control / "monitor.jsonl"
    correlated = []
    monitor_error = None
    if monitor.is_file():
        for line in monitor.read_bytes().splitlines(keepends=True):
            if not line.endswith(b"\n"):
                break
            try:
                sample = json.loads(line)
                ns = sample["monotonic_ns"]
                if type(ns) is not int:
                    raise ValueError("La muestra carece de reloj monotónico")
            except (ValueError, KeyError, TypeError) as error:
                monitor_error = type(error).__name__
                break
            phases = [phase for phase in summary["durations"] if phase["start_ns"] <= ns < phase["finish_ns"]]
            # An open phase is only known to be active up to the last record. Later samples preserve the uncertainty.
            phases.extend({"phase": item["phase"], "start_ns": item["monotonic_ns"]} for item in summary["open_phases"]
                          if item["monotonic_ns"] <= ns <= summary["last_event_ns"])
            latest = max(phases, key=lambda phase: phase["start_ns"], default=None)
            correlated.append({"monotonic_ns": ns, "memory_guard": sample.get("memory_guard"),
                               "reason": sample.get("memory_guard_reason"), "phase_at_sample": latest["phase"] if latest else None,
                               "after_last_trace_event": ns > summary["last_event_ns"]})
    return {"status": "COMPLETE" if trace_complete(summary) else "INTERRUPTED", **summary,
            "monitor_sha256": checksum(monitor) if monitor.is_file() else None, "memory_guard_correlation": correlated,
            "monitor_parse_error": monitor_error}


class Supervisor(legacy.Supervisor):
    @staticmethod
    def _terminal(expected, verdict, observed, output):
        terminal = legacy.Supervisor._terminal(expected, verdict, observed, output)
        directory = output.parent
        try:
            trace = collect_trace(directory, checksum(directory / "scope.json"), terminal["operation_sha256"])
        except (OSError, ValueError, KeyError) as error:
            trace = {"status": "INVALID", "trace_sha256": None, "error": str(error)}
        terminal.update(trace_status=trace["status"], trace_sha256=trace["trace_sha256"])
        if terminal["status"] == "SUCCEEDED" and trace["status"] != "COMPLETE":
            terminal.update(status="FAILED", stop_reason="ct2l_phase_trace_incomplete")
        return terminal


def verify_publication_offline():
    """Use the real terminal validator with synthetic output and phase receipts."""
    expected = {"operation_id": str(uuid4())}
    op_hash = digest(expected)
    verdict = {"status": "SUCCEEDED", "stop_reason": None}
    observed = {"policy_compliant": True, "resource_release_verified": True}
    identity = {"operation_sha256": op_hash, "pid": os.getpid()}
    results = {}
    with TemporaryDirectory(prefix="ct2l-traced-publication-") as temporary:
        for case in ("complete", "incomplete", "altered_output"):
            directory = Path(temporary) / case
            control = directory / "dq56-control"
            output = directory / "execution"
            control.mkdir(parents=True)
            output.mkdir()
            scope_path = directory / "scope.json"
            publish(scope_path, native_bytes({"expected": expected}))
            seal = checksum(scope_path)
            publish(control / "armed", native_bytes(identity))
            ranking = output / "ranking.json"
            comparison = output / "equivalence.json"
            publish(ranking, native_bytes({"rows": []}))
            publish(comparison, native_bytes({"status": "EQUIVALENT"}))
            publish(output / "receipt.json", native_bytes({"scope_sha256": seal, "identity": identity,
                    "capability": [12, 1], "device": "NVIDIA GB10", "dtype": "float32", "model_loads": 1,
                    "inferences": 1, "retries": 0, "status": "EQUIVALENT", "scores_sha256": checksum(ranking),
                    "comparison_sha256": checksum(comparison)}))
            with Trace(control / TRACE_FILE, scope_sha256=seal, operation_sha256=op_hash, pid=os.getpid()) as trace:
                for phase in sorted(REQUIRED_PHASES - {"worker_close", "publication"}):
                    with trace.phase(phase):
                        pass
                if case == "incomplete":
                    trace.write("start", phase="publication", detail={})
                else:
                    with trace.phase("publication"):
                        pass
                    with trace.phase("worker_close"):
                        pass
            if case == "altered_output":
                ranking.write_bytes(b'{"rows": [1]}\n')
            terminal = Supervisor._terminal(expected, verdict, observed, output)
            require(terminal["status"] == ("SUCCEEDED" if case == "complete" else "FAILED")
                    and terminal["trace_sha256"] == checksum(control / TRACE_FILE), f"Admisión incorrecta: {case}")
            results[case] = {key: terminal[key] for key in ("status", "stop_reason", "trace_status")}
    return results


def run_authorized(directory, scope, path, seal, approval_record, *, reconcile=False):
    expected = scope["expected"]
    plan = Supervisor.build_plan(expected, files={"scope": seal}, image_id=None)
    lease = legacy.StageLease.for_host()
    port = legacy.Port(scope=scope, scope_path=path, seal=seal, plan=plan, packet=directory, checkpoint=None,
                       control=directory / "dq56-control", output=directory / "execution",
                       fetch_expected=lambda: read(path)["expected"], lease=lease, python=legacy.worker_python(scope))
    supervisor = Supervisor(state=directory / "state", inbox=directory / "inbox", lease=lease, worker=port)
    if reconcile:
        terminal = supervisor.reconcile(expected, output=port.output)
    else:
        approval_path = directory / "operator-approval.json"
        require(approval_record is not None and not approval_path.exists(), "Falta autorización singular o ya se consumió")
        approval = read(approval_record)
        require(approval.get("scope_sha256") == seal and type(approval.get("authorized_launches")) is int
                and approval["authorized_launches"] == 1 and bool(approval.get("user_authorization_reference")),
                "La autorización del titular no vincula este alcance")
        fd = os.open(approval_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(native_bytes(approval))
            stream.flush()
            os.fsync(stream.fileno())
        directory_fd = os.open(directory, os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        authorization = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": digest(expected),
                         "plan_sha256": digest(plan), "approved": True, "mode": "real", "maximum_launches": 1,
                         "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()}
        publish(directory / "supervisor-approval.json", native_bytes(authorization))
        terminal = supervisor.run(expected, plan, authorization=authorization, approved_sha256=file_digest(native_bytes(authorization)),
                                  output=port.output)
    report = collect_trace(directory, seal, plan["operation_sha256"])
    require(report["trace_sha256"] == terminal["trace_sha256"], "La traza difiere del terminal publicado")
    publish(directory / "phase-receipt.json", native_bytes({"trace": report, "scope_sha256": seal,
            "terminal_sha256": digest(terminal), "publication_admitted": terminal["status"] == "SUCCEEDED"}))
    print(native_bytes(terminal).decode(), end="")
    return int(terminal["status"] != "SUCCEEDED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify", "inspect", "run-authorized", "reconcile"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--preparation-attachment", type=Path)
    parser.add_argument("--passive-window", type=Path)
    parser.add_argument("--scope-sha256")
    parser.add_argument("--approval-record", type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    require(directory.is_relative_to(legacy.ENVIRONMENT) and not directory.is_relative_to(PREVIOUS),
            "El destino debe estar bajo CT2L y fuera del expediente anterior")
    if args.action == "prepare":
        require(args.preparation_attachment is not None and args.passive_window is not None, "Faltan evidencias de la preparación")
        prepare(directory, args.preparation_attachment, args.passive_window)
        return 0
    if args.action == "run-authorized":
        require(args.approval_record is not None, "Falta autorización singular")
    path = directory / "scope.json"
    scope = read(path)
    verify_scope(scope, path, args.scope_sha256, full=args.action in ("verify", "run-authorized"))
    if args.action == "verify":
        print("CT2L_TRACE_SCOPE_VERIFIED", args.scope_sha256)
        return 0
    if args.action == "inspect":
        print(native_bytes(collect_trace(directory, args.scope_sha256, digest(scope["expected"]))).decode(), end="")
        return 0
    return run_authorized(directory, scope, path, args.scope_sha256, args.approval_record, reconcile=args.action == "reconcile")


if __name__ == "__main__":
    raise SystemExit(main())
