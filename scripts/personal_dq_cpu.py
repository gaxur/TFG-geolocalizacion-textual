"""Recuperación personal de DQ-Pilot CPU tras un veto GB10 liberado."""

from hashlib import sha256
import json
import os
from pathlib import Path

from scripts import pgx_native_dq as dq
from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.run_ordinary_dq_cpu import MEMORY_MAX, MIN_AVAILABLE, TIMEOUT, VARIANT, cpu_authorization
from src.tfg_phase0.dq_personal_observation import POLICY


def _generator_release(session, round_index, recorded, prior, lease, statuses):
    packet, = (prior / "packets").iterdir()
    pending = dq.read(packet / "pending.json")
    expected, plan = pending["expected"], pending["plan"]
    key = dq.digest(expected)
    terminal = dq.read(prior / "native.json")
    release_path = lease.root / f"{key}.release.json"
    release = dq.read(release_path)
    execution = dq.read(lease.root / f"{key}.execution.json")
    cgroup = dq.host.CGROUPS / execution["cgroup_path"].lstrip("/")
    dq.require(expected["stage"] == f"E{round_index}" and expected["input"]["pgx_session_id"] == session["id"]
               and expected["operation_id"] == recorded["operation"]["operation_id"]
               and expected["input"]["request"]["question_recovery"]["version"] == POLICY
               and plan["execution_variant"] in (dq.PROFILE, VARIANT)
               and recorded["terminal"]["released"] is True
               and recorded["terminal"]["telemetry"]["supervisor_terminal"] == terminal
               and terminal["status"] in statuses and terminal["operation_sha256"] == key
               and release["terminal_sha256"] == dq.digest(terminal)
               and release["lease"]["operation_sha256"] == key
               and release["lease"]["lease_id"] == execution["lease_id"]
               and release["execution_id"] == execution["execution_id"] and release["cgroup_state"] == "removed"
               and cgroup.resolve() == cgroup and cgroup.is_relative_to(dq.host.CGROUPS) and not cgroup.exists()
               and not lease.owner.exists(), "Intento anterior sin liberación verificable")
    return {"terminal": binding(prior / "native.json"), "release": binding(release_path),
            "status": terminal["status"], "device": plan["execution_variant"]}


def _review_release(record, lease, operations, *, status):
    review = record["question_review"]
    review_root = operations / record["operation"]["operation_id"]
    review_file = review_root / "question-review.json"
    reviewer = dq.read(review_file)["runtime"]
    review_key = reviewer["operation_sha256"]
    review_release = lease.root / f"{review_key}.release.json"
    review_proof = dq.read(review_release)
    review_exec = dq.read(lease.root / f"{review_key}.execution.json")
    review_group = dq.host.CGROUPS / review_exec["cgroup_path"].lstrip("/")
    terminal = dq.read(review_root / "revision-local/state" / review_key / "decision.json")["terminal"]
    dq.require(review["status"] == status and binding(review_file)["sha256"] == review["receipt_sha256"]
               and binding(review_release)["sha256"] == reviewer["release_sha256"]
               and terminal["status"] == "SUCCEEDED" and terminal["operation_sha256"] == review_key
               and review_proof["terminal_sha256"] == dq.digest(terminal)
               and review_proof["lease"]["operation_sha256"] == review_key
               and review_proof["lease"]["lease_id"] == review_exec["lease_id"]
               and review_proof["cgroup_state"] == "removed"
               and review_proof["execution_id"] == review_exec["execution_id"]
               and review_group.resolve() == review_group and review_group.is_relative_to(dq.host.CGROUPS)
               and not review_group.exists(), "Liberación del revisor no acreditada")
    return binding(review_release)


def _released_attempt(session, round_index, attempt, prior, lease, operations):
    recorded = attempt["attempt"]
    statuses = {"STOPPED_MEMORY": ("STOPPED_MEMORY",), "INVALID_QUESTION": ("SUCCEEDED", "FAILED")}
    dq.require(attempt["code"] in statuses, "Fallo previo fuera del contrato de recuperación")
    proof = _generator_release(session, round_index, recorded, prior, lease, statuses[attempt["code"]])
    if review := recorded.get("question_review"):
        if review.get("source") in {"question_structure", "question_repetition"}:
            review_root = operations / recorded["operation"]["operation_id"]
            dq.require(attempt["category"] == "semantic" and review["status"] == "REJECTED"
                       and "receipt_sha256" not in review and not (review_root / "question-review.json").exists()
                       and not (review_root / "revision-local").exists(),
                       "El rechazo local difiere de los artefactos de revisión")
            return {**proof, "local_rejection": review}
        proof["review_release"] = _review_release(recorded, lease, operations, status="REJECTED")
    return proof


def _prior_round_cpu(session, round_index, directory, lease, operations):
    """Exige un veto de GB10 y una pregunta CPU admitida en una ronda anterior."""
    history = session.get("question_recoveries", {})
    for index in reversed(range(round_index)):
        previous = history.get(str(index), ())
        if not any(item["code"] == "STOPPED_MEMORY" for item in previous):
            continue
        turn = session["turns"][index]
        accepted, = (worker for worker in session["workers"] if worker["operation"]["stage"] == "question"
                     and worker["operation"]["round"] == index)
        level = accepted.get("question_admission", {}).get("level")
        if level not in {"A", "B"} or not turn["answer"]:
            continue
        dq.require(accepted["operation"]["session_id"] == session["id"] and turn["round"] == index + 1
                   and turn["question"] == accepted["terminal"]["result"]["main_question"],
                   "La pregunta admitida no coincide con el turno previo")
        candidate = directory.with_name(f"dq-q{index+1}-slot{len(previous)+1}")
        success = _generator_release(session, index, accepted, candidate, lease, ("SUCCEEDED",))
        if success["device"] != VARIANT:
            continue
        for slot, attempt in enumerate(previous, 1):
            if attempt["code"] != "STOPPED_MEMORY":
                continue
            prior = directory.with_name(f"dq-q{index+1}-slot{slot}")
            stopped = _released_attempt(session, index, attempt, prior, lease, operations)
            if stopped["device"] == dq.PROFILE:
                return {"session": session["id"], "round": round_index + 1, "attempt": 1,
                        "prior_round": index + 1, "device": VARIANT, "admission": level,
                        "cpu_success": success, "gb10_veto": stopped,
                        "review_release": _review_release(accepted, lease, operations, status="ACCEPTED")}
    return None


def _transient_memory_stop(prior, proof, *, allow_local, allow_swapin=False):
    """Reconoce presión transitoria con telemetría completa y sin eventos del límite."""
    terminal = dq.read(Path(proof["terminal"]["path"]))
    key = terminal["operation_sha256"]
    monitor = prior / "packets" / key / "dq56-control/monitor.jsonl"
    evidence = dq.bounded_file(monitor, os.geteuid(), limit=4 * 1024**2)
    rows = (json.loads(line) for line in evidence.splitlines())
    stops = [row for row in rows if row.get("memory_guard") == "STOP"]
    if len(stops) != 1:
        return None
    sample = stops[0]
    deltas = sample["memory_deltas"]
    if (sample["operation_sha256"] != key or any(not deltas.get(field) for field in (
        "host_psi_us", "cgroup_psi_us", "cgroup_direct", "cgroup_events",
    )) or any(deltas["cgroup_events"].values())):
        return None
    reason = sample["memory_guard_reason"]
    own = any(deltas["cgroup_psi_us"].values()) or any(deltas["cgroup_direct"].values())
    global_psi = any(deltas["host_psi_us"].values()) and reason in {
        "host_psi_stall_above_isolated_limit", "host_psi_with_global_direct_reclaim", "host_psi_stall_repeated",
    }
    vmstat = sample["blocking_vmstat_deltas"]
    isolated_swapin = (allow_swapin and reason == "host_swap_or_oom" and not own
                       and not any(deltas["host_psi_us"].values())
                       and vmstat.keys() == {"pswpin"} and vmstat["pswpin"] > 0)
    if (global_psi and not own) or (allow_local and own and reason == "cgroup_memory_pressure") or isolated_swapin:
        return {"reason": reason, "monitor": binding(monitor)}
    return None


def recovery_parent(session, round_index, directory, lease, operations=None, *, cpu_from_prior_round=False,
                    retry_gb10_on_global_psi=False, retry_gb10_on_isolated_pressure=False,
                    retain_gb10_after_semantic=False, gb10_only=False):
    """Elige el dispositivo y acredita los intentos consumidos antes de otro despacho."""
    attempts = session.get("question_recoveries", {}).get(str(round_index), [])
    if not attempts:
        if gb10_only:
            return None, None, None
        if cpu_from_prior_round and round_index in (1, 2):
            dq.require(session.get("question_maximum_attempts") == 3 and operations is not None,
                       "Falta el perfil sellado de CPU para una ronda posterior")
            return _prior_round_cpu(session, round_index, directory, lease, operations), None
        return None, None
    if len(attempts) == 1 and attempts[0]["code"] != "STOPPED_MEMORY" and operations is None:
        return None, None
    dq.require(len(attempts) in (1, 2) and (len(attempts) == 1
               or session.get("question_maximum_attempts") == 3 and operations is not None),
               "Intento adicional fuera del presupuesto autorizado")
    proofs = [_released_attempt(session, round_index, attempt, directory.with_name(f"dq-q{round_index+1}-slot{slot}"),
                                lease, operations)
              for slot, attempt in enumerate(attempts, 1)]
    if gb10_only:
        dq.require(all(row["device"] == dq.PROFILE for row in proofs), "Un despacho previo no pertenece a GB10")
        memory = [proof for proof in proofs if proof["status"] == "STOPPED_MEMORY"]
        if memory:
            prior = directory.with_name(f"dq-q{round_index+1}-slot{len(proofs)}")
            if len(memory) > 1 or (proofs[-1] == memory[-1] and _transient_memory_stop(
                    prior, memory[-1], allow_local=True, allow_swapin=True) is None):
                return None, None, proofs
        parent = {"round": round_index + 1, "attempt": len(proofs) + 1, "previous": proofs, "device":dq.PROFILE}
        return None, parent if len(proofs) == 2 else None, None
    gb10_veto = any(row["device"] == dq.PROFILE and row["status"] == "STOPPED_MEMORY" for row in proofs)
    cpu_veto = any(row["device"] == VARIANT and row["status"] == "STOPPED_MEMORY" for row in proofs)
    latest = proofs[-1]
    latest_gb10_semantic = (retain_gb10_after_semantic and len(proofs) == 2
                            and attempts[-1]["category"] == "semantic"
                            and latest["device"] == dq.PROFILE and latest["status"] == "SUCCEEDED")
    use_cpu = gb10_veto and not cpu_veto and not latest_gb10_semantic
    if retry_gb10_on_global_psi and gb10_veto and len(proofs) == 1:
        prior = directory.with_name(f"dq-q{round_index+1}-slot1")
        # La reserva de GB10 volverá a exigir una ventana estricta y su propio preflight.
        transient = _transient_memory_stop(prior, proofs[0], allow_local=retry_gb10_on_isolated_pressure,
                                           allow_swapin=retry_gb10_on_isolated_pressure)
        use_cpu = transient is None
    proof = {"round": round_index + 1, "attempt": len(attempts) + 1, "previous": proofs,
             "device": None}
    receipt = directory / "contingency-recovery.json"
    if len(attempts) == 2 and use_cpu:
        # La reanudación del mismo paquete conserva su dispositivo sellado.
        # El preflight de cada despacho comprueba el margen actual del host.
        if receipt.is_file():
            sample = dq.read(receipt)
        else:
            sample = dq.host.ProcSampleProvider().sample(target_pid=None, stage=None)
        available = sample["host_available_bytes"]
        dq.require(type(available) is int and available >= 0, "Margen sellado inválido")
        proof["host_available_bytes"] = available
        use_cpu = available >= MIN_AVAILABLE
    proof["device"] = VARIANT if use_cpu else dq.PROFILE
    if len(attempts) == 2 and receipt.is_file():
        dq.require(dq.read(receipt) == proof, "El recibo sellado de contingencia ha cambiado")
    return (proof if use_cpu else None), (proof if len(attempts) == 2 else None)


def cpu_assets(scope, source, mounts):
    """Reutiliza el worker y los activos de la prueba CPU del mismo modelo."""
    native = Path(scope["native_root"])
    assets = {"cpu_worker": source, "cpu_backend": native / "research/dq_pilot_cpu_resident.py",
              "cpu_tools": native / "scripts/run_dq_cpu_worker.py",
              "cpu_parallelism": native / "scripts/qwen_cpu_parallelism.py",
              "cpu_close_protocol": dq.WORKER}
    profile = mounts["profiles"]["dq-question"]
    bindings = profile["bindings"]
    entry = dq.PROJECT / "scripts/run_ordinary_dq_cpu.py"
    for name, file in assets.items():
        target = entry if name == "cpu_worker" else file
        if not any(row["target"] == str(target) for row in bindings):
            bindings.append({"source": str(file), "target": str(target), "type": "file"})
    profile.update(entry=str(entry), entry_sha256=binding(source)["sha256"])
    return assets


def build_plan(expected, *, files, image_id):
    plan = dq.expected_plan(expected, files=files, image_id=image_id)
    recovery = expected["input"]["request"].get("question_recovery", {})
    dq.require((recovery.get("contingency") is True) == ("contingency_parent" in files),
               "El tercer intento requiere un recibo sellado de los dos fallos")
    if "cpu_worker" not in files:
        return plan
    dq.require(recovery.get("version") == POLICY
               and "cpu_parent" in files
               and (recovery.get("retry") == "computational"
                    or recovery.get("contingency") is True and "contingency_parent" in files
                    or recovery.get("retry") is None and expected["stage"] in {"E1", "E2"}
                    and files.get("cpu_prior_round") == files["cpu_parent"])
               and "cuda_context_close" not in files and "dq_supervised_close" not in files,
               "El despacho CPU requiere el permiso y la liberación de sus intentos previos")
    return {**plan, "execution_variant": VARIANT, "timeout_seconds": TIMEOUT,
            "cgroup_memory_max": MEMORY_MAX, "memory_swap_max_bytes": 0}


def materialize_cpu(materializer, **operation):
    destination, raw = materializer.build(**operation)
    view = json.loads(raw)
    folder = destination.parent
    profile = materializer.settings["profiles"][operation["profile"]]
    view.update(devices=[], arguments=["--worker", str(folder), profile["native_runtime"]])
    assets = [folder / "pending.json", folder / "packet/host-target.json"]
    if "cpu_prior_round" in operation["plan"]["files"]:
        assets.append(folder.parents[1] / "cpu-recovery.json")
    for asset in assets:
        if not any(row["target"] == str(asset) for row in view["bindings"]):
            view["bindings"].append({"source": str(asset), "target": str(asset), "type": "file"})
    dq.mounted.validate(view)
    write_once(destination, view)


class Port(dq.Port):
    memory_guard_class = dq.host.CPUMemoryGuard

    def __init__(self, *, cpu_sources, prepare_authorization, **args):
        super().__init__(**args)
        self.cpu_sources = cpu_sources
        self.prepare_authorization = prepare_authorization
        self.supervised_close = True
        self.memory_monitor_version = dq.host.CPU_MEMORY_MONITOR

    def _exited_worker(self, identity):
        try:
            raw = dq.bounded_file(self.output / "worker-exited.json", os.geteuid(), limit=4096)
        except FileNotFoundError:
            return None
        receipt = json.loads(raw)
        armed = json.loads(dq.bounded_file(self.control / "armed", os.geteuid(), limit=4096))
        dq.require(armed["operation_sha256"] == identity["operation_sha256"]
                   and armed["cgroup_path"] == identity["cgroup_path"]
                   and armed["host_unit_pid"] == identity["pid"] and armed["pid"] == 1
                   and receipt["contract"] == dq.derivative.CLOSE_VERSION
                   and receipt["operation_sha256"] == identity["operation_sha256"]
                   and receipt["pid"] == 1 and type(receipt["monotonic_ns"]) is int
                   and type(receipt["exit_code"]) is int and receipt["exit_code"] in (0, 2),
                   "Recibo de salida de DQ-Pilot CPU divergente")
        return receipt, sha256(raw).hexdigest()

    def extra_assets(self):
        return {**super().extra_assets(), **self.cpu_sources}

    def verify_view(self, plan):
        view = dq.mounted.load_plan(self.document, self.fingerprint)
        folder = self.output.parent
        native = dq.host.ROOT
        dq.require(view["operation_sha256"] == plan["operation_sha256"] and not view["devices"]
                   and view["output"] == str(self.output) and view["root"] == str(folder / "mount-root")
                   and view["gate"] == str(self.control / "armed") and view["python"] == str(self.python)
                   and view["entry_sha256"] == plan["files"]["cpu_worker"]
                   and view["arguments"] == ["--worker", str(folder), str(native)]
                   and view["isolation"] == str(dq.isolation.CODE), "Montaje CPU fuera del alcance")

    def preflight(self, plan):
        probe = super().preflight(plan)
        dq.require(probe["host_available_bytes"] >= MIN_AVAILABLE, "Margen CPU inferior a 60 GiB")
        return probe

    def start(self, plan):
        self.verify_packet()
        self.verify_view(plan)
        owner = dq.read(self.lease.owner)
        dq.require(plan == self.plan and not self.cancelled.is_set()
                   and owner["operation_sha256"] == plan["operation_sha256"]
                   and owner["operation_id"] == plan["operation_id"] and dq.mounted_resources_clear(self),
                   "Recursos o StageLease divergentes antes de DQ-Pilot CPU")
        self.control.mkdir(mode=0o700)
        self.output.mkdir(mode=0o700)
        (self.output.parent / "mount-root").mkdir(mode=0o700)
        write_once(self.control / "lease-claim.json", owner)
        write_once(self.control / "authorization.json",
                   cpu_authorization(self.prepare_authorization, plan, self.packet, self.output, self.checkpoint))
        return dq.launch_mounted(self, plan)


class Supervisor(dq.Supervisor):
    build_plan = staticmethod(build_plan)
