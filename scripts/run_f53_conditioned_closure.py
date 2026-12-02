#!/usr/bin/env python3
"""Ejecuta una continuación sellada de E3 con cómputo CPU aislado y API privada."""

import argparse
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from threading import Event, Thread
from time import monotonic, sleep
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.prepare_f53_conditioned_closure import ARCHIVE, CASE, CONTROLS, RUNTIME, checksum, read, require, sealed_scope

AUTHORIZED = "5effaf7ee129eb65c5f0fe90226e856204340ea4645a48806154fc973c5ed007"
PROFILE_CONFIG = RUNTIME / "mapillary-q3-exact-repeat-20261201/environment.json"
ATTACHMENT = Path.home() / ".codex/attachments/ecd16303-fdf3-4595-8803-1d1bd287befb/Pasted text.txt"
TIMEOUT = 480


def publish(path, document):
    from research.dq_pilot_generation_transaction_v1 import DurableJsonWriter

    DurableJsonWriter().write_once(path, document, mode=0o600, stage="e3-conditioned-closure")


def dependencies():
    controls = read(CONTROLS / "controls.json")
    sys.path.append(controls["native_root"])
    from src import tfg_phase0

    for key in ("native_root", "pgx_root"):
        path = str(Path(controls[key]) / "src/tfg_phase0")
        if path not in tfg_phase0.__path__:
            tfg_phase0.__path__.append(path)
    return controls


def profile_for(scope):
    from src.tfg_phase0.expansion_profile import ExpansionProfile

    cfg = read(PROFILE_CONFIG)
    require(cfg["ATLAS_EXPANSION_PROFILE_SHA256"] == scope["catalog_sha256"], "Perfil divergente del sello")
    return ExpansionProfile(ROOT, Path(cfg["ATLAS_EXPANSION_PROFILE"]), scope["catalog_sha256"])


def approved(attachment):
    content = attachment.read_bytes()
    require("Autorizo una única continuación privada de E3 en CPU".encode() in content
            and f"`{AUTHORIZED}`".encode() in content, "Autorización expresa o huella ausente")
    path = CASE / "scope.json"
    require(checksum(path) == AUTHORIZED and read(path) == sealed_scope(), "Sello de autorización divergente")
    document = {"scope_sha256": AUTHORIZED, "source_sha256": sha256(content).hexdigest(),
                "authority": "titular del TFG", "authorized": True, "scope": read(path)["limits"]}
    return read(path), document


def compute(directory):
    """Entrada del trabajador tras el arm y el aislamiento DQ56."""
    controls = dependencies()
    from research import dq_pilot56_host as host
    from research.dq_pilot_stage_lease_v1 import StageLease
    from backend.atlas_api import dialogue_refinement as backend
    from backend.atlas_api.dialogue_refinement_conditioned import prepare_conditioned_extraction
    from scripts.prepare_dq_pilot52_visual import digest
    from src.tfg_phase0 import f53_hybrid as hybrid

    scope = read(CASE / "scope.json")
    binding = read(directory / "armed")
    intent = read(directory / "intent.json")
    lease = StageLease.for_host()
    require(checksum(CASE / "scope.json") == AUTHORIZED
            and checksum(Path(scope["source_snapshot"])) == scope["source_snapshot_sha256"]
            and binding["operation_sha256"] == intent["lease"]["operation_sha256"]
            and host._cgroup(os.getpid()) == binding["cgroup_path"] and host.read(lease.owner) == intent["lease"]
            and os.environ.get("CUDA_VISIBLE_DEVICES") == "" and os.environ.get("HF_HUB_OFFLINE") == "1",
            "Trabajador ajeno al alcance, cgroup o StageLease")
    operation = scope["operation"]
    snapshot = read(Path(scope["source_snapshot"]))
    handoff = snapshot["refinement_handoff"]
    require(digest(handoff) == scope["handoff_sha256"], "Handoff divergente")
    source = backend.refinement(handoff)
    started = monotonic()
    profile = profile_for(scope)
    timings = {"profile_validation_seconds": monotonic() - started, "catalogue_build_seconds": 0.0}
    checks = {}

    def timed(name, fn):
        def call(*args, **kwargs):
            before = monotonic()
            try:
                return fn(*args, **kwargs)
            finally:
                timings[name] = timings.get(name, 0.0) + monotonic() - before
        return call

    class CpuExtraction:
        def cuda_visual_batch(self, *args, **kwargs):
            raise backend.StageStopped("OUTSIDE_APPROVED_SCOPE", "La autorización visual admite cero inferencias")

        def extract(self, call_operation, call_handoff, plan, _, cancelled):
            require(not cancelled.is_set() and call_operation == operation and call_handoff == handoff,
                    "Petición de extracción ajena al cierre")
            with patch.object(hybrid, "recognize", timed("deterministic_recognizer_seconds", hybrid.recognize)), patch.object(
                    hybrid, "coverage", timed("coverage_gate_seconds", hybrid.coverage)):
                conditioned = prepare_conditioned_extraction(source, operation["session_id"])
            coverage = conditioned["coverage"]
            wire = conditioned["plan"]["wire"]
            raw = hybrid.compact(wire)
            require(conditioned["version"] == scope["refinement"]["version"] and conditioned["rows"] == plan
                    and conditioned["route"] == "deterministic" and conditioned["selection"] is None
                    and coverage["complete"] and not coverage["pending"] and len(coverage["clauses"]) == 12
                    and digest(coverage) == scope["coverage_sha256"]
                    and sha256(raw.encode()).hexdigest() == scope["wire_sha256"]
                    and sha256(plan["native_observations"].encode()).hexdigest() == scope["source_observations_sha256"],
                    "F5.3 determinista divergente del alcance")
            assert all(plan["native_observations"][item["span"][0]:item["span"][1]] == item["literal"]
                       for item in coverage["clauses"])
            previous = json.loads(controls["controls"]["e3"]["wire"])
            require(all(set(values) <= set(wire[field]) for field, values in previous.items() if isinstance(values, list))
                    and sum(len(value) for value in wire.values() if isinstance(value, list)) == 8,
                    "Filas anotadas o adicionales divergentes")
            traced, = (item for item in coverage["clauses"] if item.get("trace", {}).get("alternatives"))
            alternatives = traced["trace"]["alternatives"]
            require(len(alternatives) == 2 and not traced["trace"]["selection_required"]
                    and {option["projection"] for option in alternatives.values()} == set(traced["rows"]["a"])
                    and set(traced["rows"]["a"]) <= set(wire["a"]), "Equivalencia de lecturas divergente")
            checks.update(coverage=coverage, wire=wire, alternatives_equivalent=True, annotated_rows_preserved=5,
                          route="deterministic", model_decisions=0,
                          reason="Cobertura íntegra y proyección idéntica de las dos lecturas del posesivo")
            return raw, {"new_qwen_inferences": 0, "route": "deterministic"}

        def verdicts(self, operation, plan, directory, cancelled):
            if cancelled.is_set() or plan["claims"] or plan["physical"]["tasks"]:
                raise backend.StageStopped("OUTSIDE_APPROVED_SCOPE", "La política visual requiere otra autorización")
            return {}, {"visual_workers": [], "new_vlm_inferences": 0}

    class InstrumentedRefinement(backend.ExpansionRefinement):
        def verification(self, source, claims, cancelled):
            require(not claims, "Las afirmaciones puntuables difieren del alcance")
            return timed("osm_verifier_seconds" if self.in_osm else "visual_geometry_projection_seconds",
                         super().verification)(source, claims, cancelled)

    common = backend.admit_osm_extraction

    def validate(*args):
        result = timed("common_admission_seconds", common)(*args)
        qwen = result["qwen"]
        require(qwen["validation"]["semantically_valid"] and digest(qwen["validation"]) == scope["validation_sha256"]
                and not any(row.status == "eligible" for row in result["evidence"].decisions),
                "Admisión común o elegibilidad divergentes")
        checks.update(common_validation=qwen["validation"], extraction=qwen["evidence"].extraction)
        return result

    stage = InstrumentedRefinement(profile, directory, CpuExtraction(), None, max_visual_views=4,
                                   allow_network=False, joint_visual_worker=True)
    stage.in_osm = True
    (directory / "pending.json").write_text(json.dumps({"expected": {"input": {"prompt_version": backend.bounded.ROWS_VERSION}}}))
    cancelled = Event()
    with patch.object(backend, "admit_osm_extraction", validate):
        geom, geom_timing = stage.osm(operation, {"handoff": handoff}, directory, cancelled)
    stage.in_osm = False
    require(geom.candidate_order == source.reserve_top_n and geom.fallback == scope["expected"]["osm_fallback"],
            "El resultado geométrico difiere de la neutralidad sellada")
    require(backend.visual_claims(source) == [], "La política ha admitido afirmaciones visuales")
    visual, visual_timing = timed("visual_policy_seconds", stage.vlm)(
        {**operation, "stage": "vlm"}, {"handoff": handoff, "osm": asdict(geom)}, directory, cancelled)
    require(visual.candidate_order == geom.candidate_order and visual.fallback == scope["expected"]["visual_fallback"]
            and not visual.evidence["plan"]["claims"] and not visual_timing["visual_workers"],
            "Resultado visual ajeno al alcance autorizado")
    timings["isolated_worker_wall_seconds"] = monotonic() - started
    maps = Path("/proc/self/maps").read_text().splitlines()
    require("torch" not in sys.modules and not any("libcuda.so" in line for line in maps),
            "Se detectó una biblioteca de inferencia en el trabajador CPU")
    publish(directory / "result.json", {
        "operation": operation, "scope_sha256": AUTHORIZED, "checks": checks, "timings": timings,
        "osm": asdict(geom), "visual": asdict(visual), "osm_telemetry": geom_timing, "visual_telemetry": visual_timing,
        "queried_osm_geometries": 0, "model_inferences": {"qwen": 0, "vlm": 0},
        "downloads": 0, "python": sys.executable, "pid": os.getpid(),
    })


def guarded(scope, authorization, directory, before_arm):
    from research import dq_pilot56_host as host
    from research.dq_pilot53_supervisor import _owned, _snapshot_ok, postflight
    from research.dq_pilot_stage_lease_v1 import StageLease

    expected = {**scope["operation"], "component": "f53_conditioned_cpu", "mode": "real",
                "scope_sha256": AUTHORIZED}
    plan = {"image_id": None, "operation_id": expected["operation_id"], "operation_sha256": host.digest(expected),
            "policy_sha256": host.digest(asdict(host.POLICY))}
    lease = StageLease.for_host()
    output = directory / "result.json"
    port = host.GB10HostPort(plan=plan, packet=None, checkpoint=None, control=directory, output=output,
                            fetch_expected=lambda: expected, lease=lease, python=Path(sys.executable))
    preflight_started = monotonic()

    def precheck():
        require(not (directory.parent / "consumed.json").exists() and checksum(CASE / "scope.json") == AUTHORIZED,
                "Alcance consumido o divergente")
        require(host._unit(port.unit)["LoadState"] == "not-found" and not host.ollama_models(),
                "Unidad ocupada o modelo residente")
        host.command("systemd-run", "--user", "--quiet", "--wait", "--collect", "--expand-environment=no",
                     "--property=StandardInput=null", "--property=StandardOutput=null",
                     "--property=StandardError=null", *host.isolation.PROPERTIES, "--", *host.isolation.launch(port.python))
        snap = host._stable(directory)
        require(_snapshot_ok(snap) and host._other_pipeline_absent(), "Preflight DQ56 no superado")
        publish(directory / "preflight.json", {"scope_sha256": AUTHORIZED, "snapshot": snap,
                                              "exclusive_pipeline_checked": True,
                                              "seconds": monotonic() - preflight_started})

    auth_sha = host.digest(authorization)
    record = lease.claim(expected, authorization_sha256=auth_sha, precheck=precheck)
    publish(directory / "intent.json", {"lease": record, "operation": expected, "plan": plan})
    publish(directory.parent / "consumed.json", {**authorization, "lease_sha256": host.digest(record),
                                                "consumed_at": datetime.now(timezone.utc).isoformat()})
    launch_started = monotonic()
    host.command("systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
                 "--expand-environment=no", "--unit=" + port.unit, "--description=" + port.label,
                 "--working-directory=" + str(ROOT), "--property=KillMode=control-group",
                 "--property=TimeoutStopSec=10s", "--property=Restart=no", "--property=UMask=0077",
                 f"--property=RuntimeMaxSec={TIMEOUT}", "--property=StandardInput=null",
                 "--property=StandardOutput=append:" + str(directory / "worker.log"),
                 "--property=StandardError=inherit", *host.isolation.PROPERTIES,
                 "--setenv=CUDA_VISIBLE_DEVICES=", "--setenv=HF_HUB_OFFLINE=1", "--setenv=TRANSFORMERS_OFFLINE=1",
                 "--property=UnsetEnvironment=PYTHONPATH PYTHONHOME LD_PRELOAD LD_AUDIT",
                 "--", *host.isolation.launch(port.python, directory / "armed", Path(__file__).resolve(),
                                               "worker", str(directory)))
    row = host._unit(port.unit)
    identity = {"unit": port.unit, "invocation_id": row["InvocationID"], "pid": int(row["MainPID"]),
                "cgroup_path": row["ControlGroup"], "operation_sha256": plan["operation_sha256"]}
    _owned(plan, identity)
    require(host._cgroup(identity["pid"]) == identity["cgroup_path"], "Cgroup DQ56 divergente")
    lease.bind_execution(expected, lease=record, execution_id=identity["invocation_id"], cgroup_path=identity["cgroup_path"])
    publish(directory / "identity.json", identity)
    try:
        before_arm()
        port.arm(identity)
        verdict = port.wait(identity, timeout=TIMEOUT)
        if verdict["status"] == "SUCCEEDED" and not output.is_file():
            verdict = {"status": "FAILED", "stop_reason": "missing_cpu_result", "monitor_verified": True}
    except TimeoutError:
        verdict = {"status": "TIMED_OUT", "stop_reason": "watchdog"}
    except Exception as error:
        verdict = {"status": "FAILED", "stop_reason": str(error)}
    finally:
        port.stop(identity)
    execution_seconds = monotonic() - launch_started
    closed_started = monotonic()
    observed = port.postflight(identity)
    post = postflight(plan, identity, observed, verdict)
    terminal = {**verdict, "operation_sha256": plan["operation_sha256"],
                "result_sha256": checksum(output) if output.is_file() else None}
    publish(directory / "decision.json", {"terminal": terminal, "postflight": post})
    if post["worker_close_verified"] and post["resource_release_verified"]:
        lease.release(expected, lease=record, postflight=post, terminal=terminal)
    receipt = lease.root / f"{plan['operation_sha256']}.release.json"
    require(post["policy_compliant"] and receipt.is_file() and not lease.owner.exists(),
            f"Trabajador CPU sin admisión operacional o liberación acreditada, {verdict}")
    host.command("systemctl", "--user", "stop", port.unit)
    result = read(output)
    require(result["operation"] == scope["operation"] and result["scope_sha256"] == AUTHORIZED
            and result["pid"] == identity["pid"], "Recibo CPU de otra ejecución")
    release = {"path": str(receipt), "sha256": checksum(receipt), "postflight_sha256": host.digest(post),
               "cgroup_state": observed["cgroup_state"], "unit": port.unit}
    return result, release, {"isolated_execution_seconds": execution_seconds,
                             "postflight_and_release_seconds": monotonic() - closed_started}


@contextmanager
def api(scope, directory, socket, result, ready, publication):
    support = RUNTIME / "python-dq56-f53-independiente-20261130/venv/lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
    sys.path.append(str(support.resolve(strict=True)))
    import uvicorn
    from backend.atlas_api.dialogue_catalogs import DialogueCatalogs
    from backend.atlas_api.dialogue_checkpoint import CheckpointSessions
    from backend.atlas_api.dialogue_sessions import DialogueSessions
    from backend.atlas_api.dialogue_workers import SequentialWorkers, StageStopped, Terminal
    from backend.atlas_api.main import create_app
    from backend.atlas_api.settings import Settings
    from fastapi.responses import Response
    from scripts.prepare_dq_pilot52_visual import digest
    from src.tfg_phase0.expansion_profile import GALLERY

    snapshot = read(Path(scope["source_snapshot"]))
    operation = scope["operation"]
    profile = profile_for(scope)
    directory.mkdir(mode=0o700)

    def forbidden(*args, **kwargs):
        raise StageStopped("OUTSIDE_APPROVED_SCOPE")

    def stage(op, payload, event):
        require(op["session_id"] == operation["session_id"] and op["round"] == 3 and op["source"] == "supervised"
                and digest(payload["handoff"]) == scope["handoff_sha256"], "Petición ajena a la continuación")
        if not ready.wait(TIMEOUT + 30) or "worker" not in result or event.is_set():
            raise StageStopped("RELEASE_UNVERIFIED")
        worker = result["worker"]
        if op["stage"] == "osm":
            require(op == operation, "Identidad OSM ajena al alcance")
            return Terminal(**op, status="SUCCEEDED", released=True, result=worker["osm"],
                            telemetry={**worker["osm_telemetry"], "resource_release": result["release"]})
        require(op["stage"] == "vlm" and digest(payload["osm"]) == digest(worker["osm"]), "Entrada visual divergente de OSM")
        return Terminal(**op, status="SUCCEEDED", released=True, result=worker["visual"], telemetry=worker["visual_telemetry"])

    workers = SequentialWorkers("supervised", {"osm": stage, "vlm": stage}, forbidden)
    workers.text_profile = "gb10_ats"
    workers.question_profile = "gb10_ats_sequential"

    class PrivateSessions(CheckpointSessions):
        def build_final_ranking(self, latest, rows):
            started = monotonic()
            result = super().build_final_ranking(latest, rows)
            publication["spatial_grouping_seconds"] = monotonic() - started
            return result

        def transition(self, session, status, code=None):
            started = monotonic()
            super().transition(session, status, code)
            if status == "completed":
                publication["persistence_publication_seconds"] = monotonic() - started

    def store_factory(root, _, area, reserve_size, **options):
        history = DialogueSessions(root, workers, area, reserve_size, **options)
        private = PrivateSessions(directory / "sessions", workers, profile.area, experimental_root=root,
                                  consensus_geometry={GALLERY: profile.cells}, consensus_radius_m=0,
                                  observe_question=forbidden, reserve_size=50, refinement_handoff=forbidden, **options)
        selector = directory / "active-gallery"
        selector.write_text(GALLERY)
        snapshot["workers"].append({"operation": operation, "status": "queued"})
        snapshot.pop("stop_detail", None)
        snapshot["f53_e3_refinement_continuation"] = {"scope_sha256": AUTHORIZED, "operation_id": operation["operation_id"]}
        with private.lock:
            private.enqueue(snapshot)
        return DialogueCatalogs(history, private, selector)

    settings = Settings(ROOT / "config/madrid_f46_retriever.json", ROOT / "config/madrid.yaml", "", "", (),
                        offline_only=True, dialogue_root=directory.parent / "history",
                        dialogue_visual_profile=snapshot["visual_profile"], dialogue_visual_minimum=snapshot["visual_minimum"],
                        dialogue_admission_policy=snapshot["admission_policy"])
    app = create_app(settings=settings, dialogue_workers=workers, interactive_store_factory=store_factory,
                     poll_dialogue_approvals=False)

    @app.middleware("http")
    async def read_only(request, call_next):
        return await call_next(request) if request.method in {"GET", "HEAD"} else Response(status_code=405)

    server = uvicorn.Server(uvicorn.Config(app, uds=str(socket), workers=1, access_log=False))
    thread = Thread(target=server.run, name="e3-private-api")
    thread.start()
    try:
        limit = monotonic() + 15
        while not server.started:
            require(thread.is_alive() and monotonic() < limit, "La API privada no inició")
            sleep(.05)
        socket.chmod(0o600)
        yield
    finally:
        ready.set()
        server.should_exit = True
        thread.join(30)
        require(not thread.is_alive(), "API privada sin cierre acreditado")
        if socket.is_socket():
            socket.unlink()
        require(not socket.exists(), "Permanece el endpoint privado")


def run(scope, authorization, directory):
    import httpx

    started = monotonic()
    current = read(Path(scope["source_snapshot"]))
    cursor = len(current["events"])
    sid = scope["operation"]["session_id"]
    route = f"/api/v1/dialogue/sessions/{sid}"
    socket = Path(mkdtemp(prefix="atlas-e3-cpu-", dir="/tmp")) / "api.sock"
    readiness, listening = Event(), Event()
    result, publication = {}, {}
    subprocess.run(["curl", "-fsS", "--max-time", "3", "-o", "/dev/null", "-w", "%{http_code}\n",
                    "http://127.0.0.1:8080/"], check=True, stdout=(directory / "port-8080-before.txt").open("w"))
    worker_directory = directory / "execution"
    worker_directory.mkdir(mode=0o700)

    def stream():
        try:
            with httpx.Client(transport=httpx.HTTPTransport(uds=str(socket)), base_url="http://local", timeout=TIMEOUT+30) as client:
                with client.stream("GET", f"{route}/events", params={"after": cursor}) as response:
                    response.raise_for_status()
                    with (directory / "live-sse.txt").open("x") as output:
                        for line in response.iter_lines():
                            output.write(line + "\n")
                            output.flush()
                            if line.startswith("data: ") and json.loads(line[6:])["status"] == "osm":
                                listening.set()
        except Exception as error:
            result["sse_error"] = str(error)

    with api(scope, directory / "expanded", socket, result, readiness, publication):
        stream_thread = Thread(target=stream, name="e3-sse-capture")
        stream_thread.start()
        require(listening.wait(10), "SSE en vivo no acreditó la transición OSM")
        worker, release, resource_times = guarded(scope, authorization, worker_directory,
                                                  lambda: require(listening.is_set(), "SSE en vivo no disponible"))
        result.update(worker=worker, release=release)
        readiness.set()
        stream_thread.join(20)
        require(not stream_thread.is_alive() and "sse_error" not in result, "SSE en vivo no terminó")
        api_started = monotonic()
        with httpx.Client(transport=httpx.HTTPTransport(uds=str(socket)), base_url="http://local", timeout=10) as client:
            api_response = client.get(route).raise_for_status().json()
            replay = client.get(f"{route}/events", headers={"Last-Event-ID": str(cursor)}).raise_for_status().text
        publication["api_read_seconds"] = monotonic() - api_started
        (directory / "replay-sse.txt").write_text(replay, encoding="utf-8")
        final = read(directory / "expanded/sessions" / f"{sid}.json")
        expected = final["events"][cursor:]

        def transitions(lines):
            return [json.loads(row[6:]) for row in lines.splitlines() if row.startswith("data: ")]

        require(api_response["status"] == "completed" and api_response["final_ranking"] == final["final_ranking"]
                and transitions(replay) == transitions((directory / "live-sse.txt").read_text()) == expected
                and [event["status"] for event in expected] == ["queued", "osm", "vlm", "completed"],
                f"API, SSE o estado terminal divergentes, {final.get('stop_detail')}")
        require(all(final[key] == current[key] for key in ("queries", "rankings", "turns", "panels", "refinement_handoff"))
                and final["workers"][:len(current["workers"])] == current["workers"], "Artefactos históricos alterados")
        require(final["refinement"]["final_order"] == worker["osm"]["candidate_order"]
                == [row["candidate_id"] for row in current["rankings"][-1]["reserve"]]
                and all(row["osm_adjustment"] == 0 for row in worker["osm"]["scores"].values())
                and all(row["visual_adjustment"] == 0 for row in worker["visual"]["scores"].values()),
                "El resultado neutro cambió posiciones o puntuaciones")
        publish(directory / "final-api.json", api_response)
        publish(directory / "api-receipt.json", {"api_and_sse_verified": True, "transitions": expected,
                                                "publication": publication, "release": release,
                                                "resource_times": resource_times, "continuation_wall_seconds": monotonic() - started})
        browser_started = monotonic()
        browser(scope, directory, socket)
        publication["chromium_validation_seconds"] = monotonic() - browser_started
    subprocess.run(["curl", "-fsS", "--max-time", "3", "-o", "/dev/null", "-w", "%{http_code}\n",
                    "http://127.0.0.1:8080/"], check=True, stdout=(directory / "port-8080-after.txt").open("w"))
    publish(directory / "closure-receipt.json", {
        "scope_sha256": AUTHORIZED, "operational_result": "valid_without_refinement", "retries": 0,
        "publication": publication, "worker_release": release, "private_api_closed": True,
        "private_socket_removed": not socket.exists(), "total_wall_seconds": monotonic() - started,
    })


def browser(scope, directory, socket):
    profile = Path(read(PROFILE_CONFIG)["ATLAS_EXPANSION_PROFILE"])
    command = ["docker", "run", "--pull=never", "--rm", "--network", "none", "--read-only",
               "--user", f"{os.getuid()}:{os.getgid()}", "--tmpfs", "/tmp:rw,nosuid,nodev",
               "--env", "HOME=/tmp", "--mount", f"type=bind,src={ROOT},dst={ROOT},readonly",
               "--mount", f"type=bind,src={directory},dst={directory}",
               "--mount", f"type=bind,src={socket.parent},dst={socket.parent},readonly",
               "--entrypoint", "node", "sha256:81e496cbbcc016027c2e3017fba2cc97e80806315f677862748ad6bd94a60f88",
               str(ROOT / "frontend/scripts/browser-e3-closure.mjs"), str(ROOT), str(profile), str(directory),
               str(socket), scope["operation"]["session_id"]]
    with (directory / "chromium.log").open("x") as log:
        subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=100)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "run", "worker"))
    parser.add_argument("directory", type=Path, nargs="?")
    parser.add_argument("--approval", type=Path, default=ATTACHMENT)
    args = parser.parse_args()
    if args.action == "worker":
        compute(args.directory)
        return
    scope, authorization = approved(args.approval)
    directory = CASE / "operational"
    if args.action == "verify":
        require(profile_for(scope).seal == scope["catalog_sha256"], "Catálogo divergente")
        print(AUTHORIZED)
        return
    require(not directory.exists(), "La continuación dispone de expediente operativo, sin reintentos")
    require((CASE / "frontend-operational-build/index.html").is_file(), "Falta la compilación local del frontend")
    directory.mkdir(mode=0o700)
    publish(directory / "authorization.json", authorization)
    run(scope, authorization, directory)


if __name__ == "__main__":
    main()
