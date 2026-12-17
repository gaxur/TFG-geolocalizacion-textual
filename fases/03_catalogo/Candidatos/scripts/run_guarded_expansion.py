#!/usr/bin/env python3
"""Separa y supervisa cada operación de la ampliación con el runtime existente."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import file_digest
import json
import os
from pathlib import Path
import sys
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[4]
CARTO = ROOT / "external/openstreetmap-carto-v5.9.0"
SOURCE = ROOT / "data/raw/osm/f4_sources/madrid-geofabrik-20261014"
RENDERER = ROOT / "data/raw/osm/f4_renderer/osm-carto-v5.9.0"
REGIONS = ("centro", "retiro")
TAGS = {"carto": "tfg-f4-osm-carto-arm64:ubuntu24.04", "embed": "crosstext2loc-gb10:ngc26.02",
        "rank": "crosstext2loc-gb10:ngc26.02"}


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run-authorized", "reconcile"))
    parser.add_argument("stage", choices=tuple(TAGS))
    for key in ("runtime", "packet", "staging"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    parser.add_argument("--raster-packet", type=Path)
    parser.add_argument("--embedding-packet", type=Path)
    parser.add_argument("--carto-centro-packet", type=Path)
    parser.add_argument("--carto-disk-scratch", action="store_true")
    parser.add_argument("--carto-regional-aux", action="store_true")
    parser.add_argument("--carto-pg-packet", type=Path)
    parser.add_argument("--embed-mmap", action="store_true")
    parser.add_argument("--embed-visual-only", action="store_true")
    parser.add_argument("--authority")
    args = parser.parse_args()
    runtime, packet, staging = (p.resolve() for p in (args.runtime, args.packet, args.staging))
    output = packet / "out"
    if not packet.is_relative_to(ROOT / ".runtime") or not staging.is_relative_to(ROOT / ".runtime"):
        parser.error("La ampliación requiere rutas aisladas en .runtime")
    if args.action == "run-authorized" and not args.authority:
        parser.error("Se requiere la referencia de autorización delegada")
    sys.path.insert(0, str(runtime))
    from research import dq_pilot56_host as host
    from research import dq_supervised_ct2l as docker
    from research.dq_pilot53_supervisor import POLICY, POLICY_SHA256, VisualSupervisor, _owned, _snapshot_ok
    from research.dq_pilot_stage_lease_v1 import StageLease
    from research.dq_pilot_supervised_visual_v1 import HEX_RE, digest, native_bytes, require
    from scripts.prepare_dq_pilot52_visual import publish, read

    def project_path(path):
        return "/workspace/project/" + path.relative_to(ROOT).as_posix()

    stage = args.stage
    carto = stage == "carto"
    if args.embed_mmap and stage != "embed":
        parser.error("La carga mmap visual corresponde a la generación de embeddings")
    if args.embed_visual_only and not args.embed_mmap:
        parser.error("La transferencia visual requiere el cargador mmap")
    disk_scratch = args.carto_disk_scratch
    regional_aux = args.carto_regional_aux
    pg_packet = args.carto_pg_packet.resolve() if args.carto_pg_packet else None
    if pg_packet and not (carto and disk_scratch and regional_aux and pg_packet.is_relative_to(ROOT / ".runtime")):
        parser.error("Reanudar PostGIS requiere el lote Carto regional acotado y un paquete temporal local")
    if disk_scratch and (not carto or not args.carto_centro_packet):
        parser.error("El disco temporal Carto está acotado a la continuación de Retiro")
    if regional_aux and (not carto or not args.carto_centro_packet):
        parser.error("El filtro de auxiliares requiere el lote de control de Centro")
    timeout = {"carto": 3300, "embed": 720, "rank": 300}[stage]
    limit_gib = 18 if carto else 24
    image = host.command("docker", "image", "inspect", TAGS[stage], "--format", "{{.Id}}").strip()
    normal_worker = ROOT / "scripts/run_expansion_stage_worker.py"
    stage_script = ROOT / "scripts/run_expansion_visual_mmap.py" if args.embed_mmap else normal_worker
    cvg = ROOT / "external/CVG-Text"
    checkpoints = ROOT / "checkpoints/CrossText2Loc"
    checkpoint = checkpoints / "long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth"
    clip = Path.home() / ".cache/clip/ViT-L-14-336px.pt"
    input_paths = [Path(__file__).resolve(), stage_script, Path(docker.__file__), Path(host.HOST_CODE)]
    for region in REGIONS:
        input_paths.extend(staging / "f1" / f"{region}-{suffix}.json"
                           for suffix in ("f1-50m", "region", "f4-full-selection"))
    input_paths.append(staging / "f1/combined-search-manifest.json")
    command = []
    if carto:
        worker = ROOT / "scripts/run_expansion_carto_worker.sh"
        input_paths.extend((worker, ROOT / "scripts/render_f4_osm_images.py", ROOT / "scripts/import_carto_auxiliaries.py", CARTO / "project.xml",
                            CARTO / "functions.sql", CARTO / "indexes.sql", CARTO / "openstreetmap-carto.style",
                            CARTO / "openstreetmap-carto.lua", CARTO / "scripts/get-external-data.py",
                            ROOT / "docker/f4-osm-carto-arm64/external-data.local.yml",
                            SOURCE / "source.osm.pbf", SOURCE / "provenance.json"))
        input_paths.extend(sorted((RENDERER / "downloads").glob("*.zip")))
        input_paths.extend(ROOT / "src/tfg_phase0" / file for file in (
            "config.py", "validation.py", "f4_contracts.py", "f4_preflight.py", "f4_validation.py", "f4_geometry.py",
        ))
        command = ["bash", project_path(worker), str(staging.relative_to(ROOT)), image,
                   str(output.relative_to(ROOT)), str(os.getuid()), str(os.getgid())]
        if args.carto_centro_packet:
            previous = args.carto_centro_packet.resolve()
            require(previous.is_relative_to(ROOT / ".runtime"), "paquete Centro fuera de staging")
            prior = read(previous / "pending.json")
            operation = prior["expected"]
            terminal = previous / "inbox/terminals" / f"{operation['operation_id']}.json"
            receipt = StageLease.for_host().root / f"{digest(operation)}.release.json"
            result = read(terminal)
            release = read(receipt)
            reference = previous / "out/centro.result.json"
            centro = ROOT / json.loads(reference.read_bytes())["bundle"]
            require(operation["component"] == "expansion_carto" and result["status"] == "STOPPED_MEMORY"
                    and release["terminal_sha256"] == digest(result) and release["cgroup_state"] == "removed"
                    and centro.is_relative_to(previous / "out/raster")
                    and prior["plan"]["image_id"] == image
                    and all(prior["plan"]["files"].get(str(path)) == sha(path) for path in input_paths[4:]),
                    "el raster previo de Centro no conserva el contrato Carto")
            input_paths.extend((terminal, receipt, reference, centro / "manifest.json"))
            command.extend(("--continue-retiro", project_path(centro)))
        if disk_scratch:
            command.append("--disk-scratch")
        if regional_aux:
            command.append("--regional-aux")
        if pg_packet:
            prior = read(pg_packet / "pending.json")
            operation = prior["expected"]
            terminal = pg_packet / "inbox/terminals" / f"{operation['operation_id']}.json"
            receipt = StageLease.for_host().root / f"{digest(operation)}.release.json"
            prior_log = pg_packet / "out/carto-worker.log"
            result, release = read(terminal), read(receipt)
            log = prior_log.read_text(encoding="utf-8")
            require(operation["component"] == "expansion_carto" and result["status"] == "STOPPED_MEMORY"
                    and release["terminal_sha256"] == digest(result) and release["cgroup_state"] == "removed"
                    and prior["plan"]["image_id"] == image
                    and all(prior["plan"]["files"].get(str(path)) == sha(path) for path in (SOURCE / "source.osm.pbf",
                            CARTO / "openstreetmap-carto.style", CARTO / "openstreetmap-carto.lua",
                            CARTO / "functions.sql", CARTO / "indexes.sql"))
                    and "overall." in log and "osm2pgsql took " in log
                    and "Carto simplified_water_polygons: importando" in log,
                    "la base temporal no acredita una importación OSM completa")
            input_paths.extend((pg_packet / "pending.json", terminal, receipt, prior_log))
            command.extend(("--resume-pg", project_path(pg_packet)))
    else:
        require(args.raster_packet is not None, "se requiere el paquete raster con postflight")
        raster = args.raster_packet.resolve()
        input_paths.extend((checkpoint, clip, cvg / "utils.py", ROOT / "scripts/run_f4_crosstext2loc.py"))

        def require_release(source, expected_stage):
            prior = read(source / "pending.json")
            operation = prior["expected"]
            terminal = source / "inbox/terminals" / f"{operation['operation_id']}.json"
            receipt = StageLease.for_host().root / f"{digest(operation)}.release.json"
            result = read(terminal)
            require(operation["component"] == expected_stage and result["status"] == "SUCCEEDED"
                    and read(receipt)["terminal_sha256"] == digest(result), "postflight previo incompatible")
            for item in result["results"]:
                path = Path(item["path"])
                require(path.is_relative_to(source / "out") and sha(path) == item["sha256"], "salida previa divergente")
                input_paths.append(path)
            input_paths.extend((terminal, receipt))

        require_release(raster, "expansion_carto")
        command = [project_path(staging), project_path(raster / "out"), image, sha(cvg / "utils.py")]
        if args.embed_mmap:
            visual_runtime = runtime / "src/tfg_phase0/crosstext2loc_runtime.py"
            command.append(project_path(visual_runtime))
            command.append("visual_only" if args.embed_visual_only else "full_transfer")
            input_paths.extend((normal_worker, ROOT / "scripts/validate_expansion_gallery.py", visual_runtime))
        if stage == "rank":
            require(args.embedding_packet is not None, "se requiere el paquete de embeddings con postflight")
            embedding = args.embedding_packet.resolve()
            require_release(embedding, "expansion_embed")
            text_runtime = runtime / "src/tfg_phase0/crosstext2loc_runtime.py"
            command.extend((project_path(embedding / "out"), project_path(text_runtime)))
            input_paths.extend((ROOT / "scripts/validate_expansion_gallery.py", text_runtime))

    def hashes():
        return {str(path): sha(path) for path in input_paths}

    def plan_for_stage(expected, *, files, image_id):
        require(HEX_RE.fullmatch(expected["operation_id"]) and expected["component"] == f"expansion_{stage}"
                and expected["policy_sha256"] == POLICY_SHA256 and image_id == image, "operación de ampliación divergente")
        return {"contract_version": "atlas-expansion-one-shot/v1", "mode": "real", "image_id": image_id,
                "operation_sha256": digest(expected), "operation_id": expected["operation_id"],
                "container_name": f"atlas-expansion-{stage}-{expected['operation_id']}", "files": files,
                "timeout_seconds": timeout, "policy_sha256": POLICY_SHA256, "maximum_launches": 1, "retries": 0}

    lease = StageLease.for_host()
    if args.action == "prepare":
        packet.mkdir(mode=0o700)
        expected = {"session_id": "madrid-expansion-staging", "operation_id": uuid4().hex + uuid4().hex,
                    "mode": "real", "component": f"expansion_{stage}", "policy_sha256": POLICY_SHA256,
                    "ground_truth_used": False, "memory_limit_gib": limit_gib, "command": command}
        plan = plan_for_stage(expected, files=hashes(), image_id=image)
        publish(packet / "pending.json", native_bytes({"expected": expected, "plan": plan}))
    else:
        pending = read(packet / "pending.json")
        expected, plan = pending["expected"], pending["plan"]

    class Port(docker.DockerCT2LPort):
        def __init__(self):
            self.expected, self.plan, self.output, self.lease = expected, plan, output, lease

        def _live(self):
            require(command == expected["command"] and hashes() == plan["files"], "archivos del lote divergentes")

        def preflight(self, plan):
            self._live()
            require(host.command("docker", "image", "inspect", image, "--format", "{{.Architecture}}").strip() == "arm64"
                    and (host.CGROUPS / "cgroup.controllers").is_file() and host._other_pipeline_absent(),
                    "imagen, cgroups o exclusión de operaciones PGX pendientes")
            snapshot = host._stable(packet)
            require(snapshot["host_available_bytes"] - limit_gib * 2**30 >= POLICY.minimum_host_available_bytes
                    and snapshot["disk_free_bytes"] >= (24 * 2**30 if disk_scratch else 500_000_000),
                    "margen de memoria o disco insuficiente para el lote")
            measured = dict(snapshot, exclusive_pipeline_checked=True, expected_operation_sha256=digest(expected),
                            verified_plan_sha256=digest(plan))
            if args.action == "run-authorized":
                publish(packet / "live-preflight.json", native_bytes(measured))
            return measured

        def _create_command(self):
            common = ["docker", "create", "--pull", "never", "--name", plan["container_name"], "--label",
                      f"atlas.dq.operation-sha256={plan['operation_sha256']}", "--network", "none", "--read-only",
                      "--restart", "no", "--pids-limit", "512", "--cpus", "4", "--memory", f"{limit_gib}g",
                      "--memory-swap", f"{limit_gib}g", "--security-opt", "no-new-privileges",
                      "-e", "HOME=/tmp", "-e", "PYTHONDONTWRITEBYTECODE=1",
                      "-v", f"{ROOT}:/workspace/project:ro", "-v", f"{output}:/run-output:rw",
                      "-v", f"{output}:{project_path(output)}:rw", "-w", "/workspace/project"]
            if disk_scratch:
                pg_root = (pg_packet or packet) / "scratch/pg"
                common.extend(("-v", f"{packet}/scratch/tmp:/tmp:rw", "-v",
                               f"{pg_root}:/var/lib/postgresql:rw"))
            else:
                common.extend(("--tmpfs", "/tmp:rw,nosuid,nodev,size=3g"))
            if carto:
                common.extend(("--tmpfs", "/var/run/postgresql:size=64m"))
                if not disk_scratch:
                    common.extend(("--tmpfs", "/var/lib/postgresql:size=12g"))
            else:
                common.extend(("--gpus", "all", "--user", f"{os.getuid()}:{os.getgid()}", "--cap-drop", "ALL",
                               "-v", f"{clip}:/models/{clip.name}:ro", "-e", "HF_HUB_OFFLINE=1",
                               "-e", "CUDA_VISIBLE_DEVICES=0", "-e", "OMP_NUM_THREADS=4"))
            return [*common, "--entrypoint", "python3", image, "-IB", "-c", docker.GATE, str(timeout),
                    project_path(stage_script), stage, *command]

        def start(self, plan):
            owner = read(lease.owner)
            require(lease.host and plan == self.plan and owner["operation_sha256"] == digest(expected)
                    and owner["component"] == expected["component"], "operación sin StageLease propio")
            require(host._other_pipeline_absent() and not host.ollama_models() and not host._cuda_pids(),
                    "PGX ocupada antes del arranque")
            self.output.mkdir(mode=0o700)
            if disk_scratch:
                scratch = packet / "scratch"
                scratch.mkdir(mode=0o700)
                if not pg_packet:
                    (scratch / "pg").mkdir(mode=0o755)
                (scratch / "tmp").mkdir()
                (scratch / "tmp").chmod(0o1777)
            cid = host.command(*self._create_command(), timeout=15).strip()
            require(HEX_RE.fullmatch(cid) and self._inspect(cid)["State"]["Status"] == "created", "contenedor no identificado")
            host.command("docker", "start", cid, timeout=15)
            state = self._inspect(cid)["State"]
            require(state["Running"] and state["Pid"] > 0, "contenedor sin PID vivo")
            identity = {"container_id": cid, "container_name": plan["container_name"], "image_id": image,
                        "pid": state["Pid"], "cgroup_path": host._cgroup(state["Pid"]), "operation_sha256": digest(expected)}
            _owned(plan, identity)
            return identity

    class Supervisor(VisualSupervisor):
        modes = ("real",)
        build_plan = staticmethod(plan_for_stage)

        @staticmethod
        def needs_arm(plan):
            return True

        @staticmethod
        def _terminal(expected, verdict, observed, output):
            status = verdict["status"]
            results = []
            if status == "SUCCEEDED" and observed["policy_compliant"]:
                paths = sorted(output.glob("raster/*/manifest.json")) if carto else sorted(output.glob("embeddings/*/manifest.json"))
                if stage == "rank":
                    paths = [output / "expanded-ranking.json"]
                if len(paths) == (1 if stage == "rank" else 2) and all(path.is_file() for path in paths):
                    results = [{"path": str(path), "sha256": sha(path)} for path in paths]
            return {"operation_id": expected["operation_id"], "status": status if results or status != "SUCCEEDED" else "FAILED",
                    "postflight_sha256": digest(observed), "results": results}

    port = Port()
    supervisor = Supervisor(state=packet / "state", inbox=packet / "inbox", lease=lease, worker=port)
    if args.action == "prepare":
        with lease._guard(reject_busy=True):
            require(not lease.owner.exists(), "StageLease ocupado")
            snapshot = port.preflight(plan)
            require(_snapshot_ok(snapshot), "preflight de preparación no conforme")
            publish(packet / "preflight.json", native_bytes(snapshot))
        print(plan["operation_sha256"], flush=True)
    elif args.action == "reconcile":
        print(supervisor.reconcile(expected, output=output)["status"], flush=True)
    else:
        approval = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": digest(expected),
                    "plan_sha256": digest(plan), "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=20)).isoformat(),
                    "mode": "real", "maximum_launches": 1, "approved": True}
        encoded = native_bytes(approval)
        publish(packet / "authorization.operator.json", encoded)
        publish(packet / "authorization.delegation.json", native_bytes({"authority": args.authority,
                "preflight_sha256": sha(packet / "preflight.json"), "maximum_launches": 1, "retries": 0}))
        print(supervisor.run(expected, plan, authorization=approval, approved_sha256=sha(packet / "authorization.operator.json"),
                             output=output)["status"], flush=True)


if __name__ == "__main__":
    main()
