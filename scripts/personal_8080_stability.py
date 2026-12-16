"""Diagnóstico y conciliación de recursos del controlador personal de 8080."""
import json
import logging
import os
from math import ceil
from time import monotonic_ns, sleep

# Cada comprobación vuelve a medir el cierre durante unos ocho segundos.
# Acotar la espera sin volver a iniciar el trabajador ni cambiar el terminal.
RELEASE_DELAYS = (2, 6, 12, 20, 25, 30)


def verify_not_dispatched(packet, key, lease):
    """Antes de publicar una intención solo cabe cancelar una operación sin consumo."""
    if (packet.name != key or not (packet / "pending.json").is_file()
            or any(os.path.lexists(packet / name) for name in (
                "dispatch-intent.json", "execution", "dq56-control", "inbox"))
            or os.path.lexists(lease / "owner.json")
            or any(os.path.lexists(lease / f"{key}.{kind}.json") for kind in ("claim", "execution", "release"))):
        raise ValueError("No se acredita la ausencia de despacho")


def wait_message(monitor):
    """Solo lectura bajo el lock del monitor. La admisión corresponde a _evidence."""
    from backend.atlas_api.dialogue_passive_window import CADENCE_NS, DURATION_NS

    window = monitor.window
    rows = window.samples
    required = DURATION_NS // 1_000_000_000
    if monitor.lease.owner.exists():
        return f"Esperando a que el supervisor confirme la liberación de los recursos. 0 de {required} s estables."
    if not rows:
        reason = ("No se ha podido leer el estado del equipo." if window.breaks["sample_unavailable"] else
                  "La memoria o los recursos de cálculo aún no están disponibles." if window.breaks["invalid_sample"] else
                  "Esperando la primera medición de memoria y recursos.")
        return f"{reason} 0 de {required} s estables."
    if not 0 <= monotonic_ns() - rows[-1]["monotonic_ns"] <= CADENCE_NS:
        return "Falta una medición reciente. El progreso está pendiente de confirmación."
    available = [row["available_bytes"] for row in rows]
    if max(available) - min(available) > monitor.host.POLICY.maximum_available_spread_bytes:
        return f"La memoria disponible ha variado demasiado. Esperando {required} s estables."
    elapsed = rows[-1]["monotonic_ns"] - rows[0]["monotonic_ns"]
    if elapsed >= DURATION_NS:
        return f"Se han observado {required} s. Falta confirmar las muestras y la disponibilidad de los recursos."
    remaining = ceil((DURATION_NS - elapsed) / CADENCE_NS) * CADENCE_NS // 1_000_000_000
    reason = "Comprobando que la memoria y los recursos de cálculo se mantienen estables."
    if window.breaks:
        if any(window.breaks[k] for k in ("psi_some", "psi_full", "vmstat", "swap_used_bytes")):
            reason = "La medición se reinició tras detectar presión o cambios de memoria."
        else:
            reason = "La medición se reinició por un cambio de recursos o una interrupción de las lecturas."
    return (f"{reason} {elapsed // 1_000_000_000} de {required} s estables. "
            f"Faltan unos {remaining} s si se mantiene la estabilidad.")


def wait_error(monitor):
    from backend.atlas_api.errors import ApiError

    return ApiError(409, "STABILITY_WAIT", wait_message(monitor))


def read(path):
    return json.loads(path.read_bytes())


def failed_without_output(terminal):
    return terminal["status"] in {"STOPPED_MEMORY", "FAILED", "TIMED_OUT"} and terminal["result"] is None


def verified_recovery(packet, lease, expected, terminal):
    """Vincula el cierre tardío al fallo original sin cambiar su resultado."""
    from src.tfg_phase0.dialogue_text_blocks import digest

    key = digest(expected)
    state = packet / "state" / key
    original = read(state / "decision.json")
    proof = read(state / "recovery-release.json")
    claim = read(lease / f"{key}.claim.json")
    execution = read(lease / f"{key}.execution.json")
    release = read(lease / f"{key}.release.json")
    exit_proof = proof["dq_post_exit"]
    return (terminal == original["terminal"] == read(packet / "inbox/terminals" / (expected["operation_id"] + ".json"))
            and terminal["operation_id"] == expected["operation_id"] == claim["operation_id"]
            and failed_without_output(terminal)
            and terminal.get("postflight_sha256", terminal.get("evidence", {}).get("postflight_sha256"))
            == digest(original["postflight"])
            and original["postflight"]["resource_release_verified"] is False
            and proof["stop_reason"] == "release_reconciliation" and proof["policy_compliant"] is False
            and proof["resource_release_verified"] is True and proof["worker_close_verified"] is True
            and proof["cuda_pids"] == [] and proof["process"]["terminated"] is True
            and proof["process"]["pid"] == 0 and proof["process"]["running"] is False
            and proof["process"]["restarting"] is False
            and read(state / "intent.json")["lease"] == claim
            and claim["session_id"] == expected["session_id"] and claim["component"] == expected["component"]
            and claim["operation_sha256"] == proof["lease_operation_sha256"] == key
            and execution["lease_id"] == claim["lease_id"] and release["lease"] == claim
            and release["execution_id"] == execution["execution_id"] == proof["process"]["execution_id"]
            and execution["cgroup_path"] == exit_proof["cgroup_path"]
            and release["cgroup_state"] == exit_proof["cgroup_state"] == "removed"
            and release["postflight_sha256"] == digest(proof) and release["terminal_sha256"] == digest(terminal))


def supervised_refinement(run, adapter, operation, expected, plan, port, supervisor, directory, cancelled, *, build):
    """Ante un fallo sin salida solo repetir el postflight del mismo supervisor."""
    from backend.atlas_api.dialogue_workers import StageStopped
    from src.tfg_phase0.dialogue_text_blocks import digest

    try:
        return run(adapter, operation, expected, plan, port, supervisor, directory, cancelled, build=build)
    except StageStopped as error:
        if error.code != "RELEASE_UNVERIFIED" or getattr(adapter.workers, "protected_dispatch", False):
            raise
        lease = adapter.workers.lease
        key = digest(expected)
        state = directory / "state" / key
        try:
            decision = read(state / "decision.json")
            terminal = decision["terminal"]
            claim = lease.root / f"{key}.claim.json"
            intent = read(state / "intent.json")
            if (plan["operation_sha256"] != key or not failed_without_output(terminal)
                    or terminal["operation_id"] != expected["operation_id"]
                    or decision["postflight"]["resource_release_verified"] is not False
                    or terminal.get("postflight_sha256", terminal.get("evidence", {}).get("postflight_sha256"))
                    != digest(decision["postflight"])
                    or intent["plan"] != plan or intent["lease"] != read(claim)
                    or read(directory / "inbox/terminals" / (expected["operation_id"] + ".json")) != terminal):
                raise error
            observer = supervisor(state=directory / "state", inbox=directory / "inbox", lease=lease, worker=port)
            observer.build_plan = build
            # El primer postflight puede seguir viendo el pulso PSI que motivó la parada.
            for delay in RELEASE_DELAYS:
                if (lease.root / f"{key}.release.json").exists():
                    break
                sleep(delay)
                if not lease.owner.samefile(claim):
                    raise error
                if observer.reconcile(expected, output=port.output) != terminal:
                    raise error
            if not verified_recovery(directory, lease.root, expected, terminal):
                raise error
        except (OSError, KeyError, TypeError, ValueError, RuntimeError):
            logging.exception("El cierre del refinamiento sigue sin acreditar")
            raise error
        raise StageStopped(terminal["status"], decision["postflight"].get("stop_reason")) from error


def reconcile_text(supervisor, expected, plan, terminal, output):
    """Solo reobservar la salida de un Qwen ya terminado en el controlador personal."""
    from src.tfg_phase0.dialogue_text_blocks import digest

    key = digest(expected)
    lease = supervisor.lease
    state = supervisor.state / key
    claim = lease.root / f"{key}.claim.json"
    release = lease.root / f"{key}.release.json"
    decision = read(state / "decision.json")
    intent = read(state / "intent.json")
    if (expected["component"] != "qwen" or expected["mode"] != "real"
            or expected["ground_truth_used"] is not False or plan["operation_sha256"] != key
            or terminal["status"] not in {"STOPPED_MEMORY", "FAILED", "TIMED_OUT"}
            or terminal["result"] is not None or terminal["operation_id"] != expected["operation_id"]
            or decision["terminal"] != terminal or intent["plan"] != plan or intent["lease"] != read(claim)
            or decision["postflight"]["resource_release_verified"] is not False
            or digest(decision["postflight"]) != terminal["evidence"]["postflight_sha256"]
            or read(supervisor.inbox / "terminals" / (expected["operation_id"] + ".json")) != terminal):
        raise ValueError("No se puede acreditar la identidad del cierre textual")
    for pause in RELEASE_DELAYS:
        if release.exists():
            break
        sleep(pause)
        if not lease.owner.samefile(claim) or supervisor.reconcile(expected, output=output) != terminal:
            raise ValueError("El propietario o el terminal textual han cambiado")
    proof = read(state / "recovery-release.json")
    receipt = read(release)
    if (receipt["lease"] != intent["lease"] or receipt["postflight_sha256"] != digest(proof)
            or receipt["terminal_sha256"] != digest(terminal) or receipt["cgroup_state"] != "removed"
            or proof["resource_release_verified"] is not True or proof["worker_close_verified"] is not True
            or proof["cuda_pids"] or proof["lease_operation_sha256"] != key
            or proof["process"]["execution_id"] != receipt["execution_id"]):
        raise ValueError("No se ha podido confirmar el cierre textual")
    return terminal


def advise_inactive_pages(lease_root, *, before_visual=False, needs_dialogue=True):
    """Sugerir solo páginas limpias de un modelo alternativo entre operaciones.

    El margen es orientativo. No concede admisión, modifica datos ni sustituye
    una sola muestra de DQ56. Las reservas compartidas tienen prioridad.
    """
    import fcntl
    import os
    from pathlib import Path
    import stat
    import subprocess
    from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy

    def free_kib():
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemFree:"):
                return int(line.split()[1])
        raise ValueError("Sin lectura de páginas libres")

    prior = free_kib()
    # Nunca desalojar el modelo que va a entrar en la siguiente etapa.
    model = "DQ-Pilot-cf5c7b8a79ce" if before_visual else "Qwen3-VL-8B-Instruct-0c351dd01ed8"
    root = Path.home() / "models/hf" / model
    advised = []
    with (lease_root / "lease.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if os.path.lexists(lease_root / "owner.json"):
            return None
        with ComputeOccupancy() as gpu:
            if gpu.count() != 0:
                return None
            # Una página no residente de la etapa entrante necesitará espacio
            # aunque la suma de memoria disponible parezca suficiente.
            cold = 0
            if before_visual or needs_dialogue:
                import mmap
                from scripts.probe_qwen3_safetensors_dropbehind import resident_pages
                incoming = "Qwen3-VL-8B-Instruct-0c351dd01ed8" if before_visual else "DQ-Pilot-cf5c7b8a79ce"
                for index in range(1, 5):
                    item = root.parent / incoming / f"model-{index:05d}-of-00004.safetensors"
                    if (item.is_file() and item.resolve(strict=True) == item
                            and item.stat().st_uid == os.geteuid() and item.stat().st_nlink == 1):
                        pages = resident_pages(item)
                        cold += (pages["total"] - pages["resident"]) * (mmap.PAGESIZE // 1024)
            goal = cold + 6 * 1024**2
            if free_kib() >= goal:
                return None
            for index in range(1, 5):
                if free_kib() >= goal:
                    break
                path = root / f"model-{index:05d}-of-00004.safetensors"
                if not path.is_file() or path.resolve(strict=True) != path:
                    continue
                info = path.stat()
                if info.st_uid != os.geteuid() or info.st_nlink != 1 or not stat.S_ISREG(info.st_mode):
                    continue
                status = subprocess.run(["fuser", "-s", str(path)], timeout=2, capture_output=True)
                if status.returncode != 1 or status.stderr:
                    continue
                with path.open("rb") as handle:
                    if os.fstat(handle.fileno()) != info or gpu.count() != 0:
                        continue
                    os.posix_fadvise(handle.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
                    advised.append(path.name)
    return dict(model=model, advised=advised, before_kib=prior, cold_kib=cold, goal_kib=goal, after_kib=free_kib())


def prepare_headroom(lease_root, *, before_visual=False, needs_dialogue=True):
    import subprocess

    try:
        return advise_inactive_pages(lease_root, before_visual=before_visual, needs_dialogue=needs_dialogue)
    except (OSError, ValueError, subprocess.SubprocessError):
        logging.warning("No se pudo sugerir la liberación de páginas inactivas. Se conserva el preflight íntegro.")
        return None
