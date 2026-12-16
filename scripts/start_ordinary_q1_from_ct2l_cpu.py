#!/usr/bin/env python3
"""Abre Q1 ordinaria con un ranking CPU de desarrollo verificado y liberado."""

import argparse
from contextlib import closing, contextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import shlex
import sys
from threading import Event
from urllib.parse import urlencode


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import resume_ordinary_after_ct2l_memory as resume
from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.run_ordinary_dialoguevpr import bound
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.dq56_ordinary_gate import require


class OneQuestion:
    def __init__(self, path, source, permission, parents):
        self.path, self.permission, self.parents = path, permission, parents
        self.budgets = source["coordinator"]["operation_types"]

    def issue(self, slot, input_sha, plan_sha, session):
        require(slot in {"panel-q1", "dq-q1"} and session["round"] == 0 and not session["turns"],
                "El expediente autoriza únicamente el panel y Q1")
        is_panel = slot == "panel-q1"
        parents = self.parents
        if not is_panel and "panel" not in parents:
            parents = {**parents, "panel": binding(self.path / "panel-q1.json")}
        budget = self.budgets["panel" if is_panel else "dq_pilot"]
        require(datetime.now(timezone.utc) + timedelta(seconds=budget["timeout_s"])
                < datetime.fromisoformat(self.permission["expires_at"]), "Ventana Q1 insuficiente")
        row = {"input_sha256": input_sha, "plan_sha256": plan_sha, "parents": parents,
               "budget": budget, "scope_sha256": self.permission["authority_sha256"]}
        target = self.path / (slot + ".json")
        if target.exists():
            require(resume.read(target) == row, "Ranura Q1 divergente")
        else:
            write_once(target, row)
        return row


def acquire_panel(path, source, projection, cells, permission):
    from src.tfg_phase0.interactive_mapillary import InteractiveMapillary, MAX_BYTES, MAX_METADATA, MAX_VIEWS, VARIANT
    from src.tfg_phase0.interactive_photo_cache import InteractivePhotoCache
    from src.tfg_phase0.mapillary_coverage import (
        FIELDS, MAPILLARY_API_ROOT, MapillaryClient, MapillaryClientConfig, MapillaryCoverageError,
        normalize_image_metadata,
    )
    from src.tfg_phase0.private_photo_exclusion import PhotoExclusion

    limits = {"metadata_pages": 10, "thumbnail_attempts": 12, "image_bytes": 7_200_000, "retries": 0}
    authority = resume.read(permission)
    require(authority["approved"] is True and authority["scope"] == "development_Q1_top10"
            and authority["limits"] == limits and limits == {"metadata_pages": MAX_METADATA,
                "thumbnail_attempts": MAX_VIEWS, "image_bytes": MAX_VIEWS * MAX_BYTES, "retries": 0},
            "Alcance de adquisición divergente")
    token = os.environ.get("MAPILLARY_ACCESS_TOKEN")
    if not token:
        records = (ROOT / ".env").read_text().splitlines()
        values = [row.strip().removeprefix("export ").split("=", 1)[1] for row in records
                  if row.strip().removeprefix("export ").startswith("MAPILLARY_ACCESS_TOKEN=")]
        require(len(values) == 1, "Falta una credencial Mapillary configurada")
        parts = shlex.split(values[0], comments=True)
        require(len(parts) == 1, "Credencial Mapillary ambigua")
        token = parts[0]
    require(bool(token), "Falta una credencial Mapillary configurada")

    exclusion_path = bound(source["exclusion"])
    exclusion = PhotoExclusion.load(exclusion_path, source["photo_exclusion_sha256"])
    cache = InteractivePhotoCache(path / "mapillary")
    reference = "authorized-development-Q1"
    pool = resume.recovered.read(source["photo_pool"])
    for row in pool["photos"]:
        content = (Path(source["photo_blobs"]) / row["sha256"]).read_bytes()
        require(sha256(content).hexdigest() == row["sha256"], "Fotografía base divergente")
        cache.store(row["image_id"], VARIANT, content, row["metadata"], reference=reference)

    class PanelClient(MapillaryClient):
        thumbnails = None

        def local_page(self, bbox):
            query = {"bbox": ",".join(str(bbox[key]) for key in ("west", "south", "east", "north")),
                     "fields": ",".join((*FIELDS, "creator", VARIANT)), "limit": str(self.config.page_limit)}
            result = self._get_json(f"{MAPILLARY_API_ROOT}/images?{urlencode(query)}")
            rows = result.get("data")
            if not isinstance(rows, list) or len(rows) > self.config.page_limit:
                raise MapillaryCoverageError("Página localizada fuera del límite")
            for row in rows:
                self.thumbnails.setdefault(str(row.get("id")), row)
            more = bool((result.get("paging") or {}).get("next")) or len(rows) == self.config.page_limit
            return [normalize_image_metadata(row) for row in rows], more

        def image_metadata(self, image_id, fields):
            # La página geográfica ya incluye autor y miniatura. No se hace otra consulta HTTP.
            return {field: self.thumbnails.get(str(image_id), {}).get(field) for field in fields}

        def download_bytes(self, url, *, max_bytes):
            # El cliente lee un byte adicional para detectar el exceso.
            return super().download_bytes(url, max_bytes=max_bytes - 1)

    client = PanelClient(token=token, config=MapillaryClientConfig(
        max_pages=1, page_limit=250, max_retries=0, timeout_seconds=12, request_interval_seconds=.5))
    client.thumbnails = {}
    acquisition = InteractiveMapillary(client, cache, {}, cells, exclusions=exclusion)
    intent = {"permission": binding(permission), "limits": limits, "workspace": str(path),
              "top10_sha256": blocks.digest(projection["results"][:10]), "exclusion": source["exclusion"],
              "ground_truth_used": False}
    write_once(permission.with_name(permission.name + ".consumed.json"), intent)
    write_once(path / "acquisition-intent.json", intent)
    selected, report = acquisition.acquire(projection["results"][:10], reference=reference)
    write_once(path / "acquisition-report.json", report)
    if len(selected) < 9:
        return None, len(selected)
    photos = []
    for pair in selected.values():
        _, record = cache.acquire(pair["global_record_id"], VARIANT, reference=reference)
        photos.append(record)
    target = path / "photo-pool.json"
    write_once(target, {"contract": "development-local-photo-pool/v1", "network": False,
                        "photos": photos, "exclusion_sha256": exclusion.seal,
                        "acquisition_report": binding(path / "acquisition-report.json"),
                        "exact_and_perceptual_recheck_passed": True})
    return {"photo_pool": binding(target), "photo_blobs": str(cache.root / "blobs")}, len(selected)


def dq_mount_assets(source, mounts):
    native = Path(source["native_root"])
    relatives = (Path("schemas/dq_pilot_runtime_manifest_v2.schema.json"),
                 Path("scripts/probe_qwen3_safetensors_dropbehind.py"))
    inventory = mounts["profiles"]["dq-question"]["bindings"]
    assets = {}
    for relative in relatives:
        asset = native / relative
        proof = binding(asset)
        require(proof["sha256"] == binding(ROOT / relative)["sha256"], "Dependencia DQ divergente")
        if not any(row["target"] == str(asset) for row in inventory):
            inventory.append({"source": str(asset), "target": str(asset), "type": "file"})
        assets[asset.name] = proof
    return assets


def recover_dq(previous, source, ranking, lease, assets):
    scope_path = previous / "scope.json"
    prior = resume.read(scope_path)
    require(prior["parents"]["ranking"] == binding(ranking), "Ranking de la recuperación divergente")
    photo_pool = prior["parents"]["photo_pool"]
    pool = resume.read(bound(photo_pool))
    require(len(pool["photos"]) >= 9 and pool["exclusion_sha256"] == source["photo_exclusion_sha256"]
            and pool["network"] is False, "El panel aprobado no se puede recuperar")
    bound(pool["acquisition_report"])
    decision_path, = (previous / "native-state").glob("*/decision.json")
    decision = resume.read(decision_path)
    terminal = decision["terminal"]
    key = terminal["operation_sha256"]
    release_path = lease.root / (key + ".release.json")
    release = resume.read(release_path)
    packet = previous / "packets" / key
    log = (packet / "dq56-control/worker.log").read_text()
    require(terminal["status"] == "FAILED" and decision["postflight"]["resource_release_verified"]
            and release["cgroup_state"] == "removed" and release["terminal_sha256"] == blocks.digest(terminal)
            and "FileNotFoundError" in log and "dq_pilot_runtime_manifest_v2.schema.json" in log
            and "DQ_PILOT17_WEIGHT_LOAD_SELECTED" not in log, "El fallo no acredita un reintento sin pesos")
    plan = resume.read(packet / "pending.json")["plan"]
    require(assets["probe_qwen3_safetensors_dropbehind.py"]["sha256"] == plan["files"]["ats_reader"],
            "Lector ATS divergente al recuperar Q1")
    return {"photo_pool": photo_pool, "photo_blobs": str(previous / "mapillary/blobs")}, {
        "previous_q1_scope": binding(scope_path), "previous_q1_terminal": binding(decision_path),
        "previous_q1_release": binding(release_path)}


def recover_sealed_panel(previous, source, ranking, lease, assets, preparer, preparer_asset):
    scope_path = previous / "scope.json"
    scope = resume.read(scope_path)
    parents = scope["parents"]
    require(bound(parents["ranking"]) == ranking, "Ranking de Q1 divergente")
    verify_dq_authorization(source, previous, preparer, preparer_asset)

    provenance = resume.read(bound(parents["previous_q1_scope"]))["parents"]
    photo_pool = provenance["photo_pool"]
    pool_path = bound(photo_pool)
    pool = resume.read(pool_path)
    require(pool["network"] is False and pool["exact_and_perceptual_recheck_passed"] is True
            and pool["exclusion_sha256"] == source["photo_exclusion_sha256"], "Custodia fotográfica divergente")
    bound(pool["acquisition_report"])

    outcome_path = previous / "outcome.json"
    outcome = resume.read(outcome_path)
    sid = source["coordinator"]["session_id"]
    checkpoint = bound(outcome["checkpoint"])
    require(checkpoint == previous / "sessions" / (sid + ".json"), "Checkpoint Q1 divergente")
    saved = resume.read(checkpoint)
    require(saved["id"] == sid and saved["status"] == outcome["status"] == "stopped"
            and saved["stop_code"] == outcome["stop_code"] == "FAILED" and saved["round"] == 0
            and not saved["turns"] and len(saved["rankings"]) == len(saved["panels"]) == 1
            and [(row["operation"]["stage"], row["status"]) for row in saved["workers"]] ==
            [("text", "SUCCEEDED"), ("retrieval", "SUCCEEDED"), ("panel", "SUCCEEDED"), ("question", "FAILED")],
            "Secuencia del checkpoint Q1 divergente")
    _, retrieval, panel_record, failure = saved["workers"]
    require(all(row["terminal"]["released"] for row in saved["workers"]), "Terminal Q1 sin liberar")
    require(retrieval["terminal"]["result"] == saved["rankings"][0]["ranking"]
            and retrieval["terminal"]["telemetry"]["supervisor_terminal"]["release_sha256"] ==
            parents["cpu_release"]["sha256"], "Proyección CT2L CPU divergente")

    key, decision_asset, release_asset = resume.release_record(previous, lease.root, failure)
    release = resume.read(bound(release_asset))
    packet = previous / "packets" / key
    native_panel_path = packet / "packet/panel.json"
    native_panel = resume.read(native_panel_path)
    panel = panel_record["terminal"]["result"]
    media = Path(panel["media_directory"])
    require(panel["profile"] == "B_adaptive" and panel["image_count"] == native_panel["image_count"] == 10
            and saved["panels"][0] == {"round": 0, "ranking_sha256": blocks.digest(saved["rankings"][0]["ranking"]), **panel}
            and media.resolve(strict=True) == media and media.parent == previous / "panels"
            and [(f"I{x['rank']}", x["sha256"]) for x in panel["images"]] ==
            [(x["image_ref"], x["sha256"]) for x in native_panel["images"]], "Panel sellado divergente")
    media_assets = {}
    for image in panel["images"]:
        name = f"I{image['rank']}.jpg"
        asset = binding(media / name)
        require(image["logical_path"] == name and asset["sha256"] == image["sha256"],
                "Imagen sellada divergente")
        media_assets[name] = asset

    log_path = packet / "dq56-control/worker.log"
    log = log_path.read_text()
    plan = resume.read(packet / "pending.json")["plan"]
    require(release["cgroup_state"] == "removed" and log.endswith("DQPilotRuntimeError: images\n")
            and "AUTHORIZATION_SCOPE_MISMATCH" in log and "DQ_PILOT17_WEIGHT_LOAD_SELECTED" not in log
            and assets["probe_qwen3_safetensors_dropbehind.py"]["sha256"] == plan["files"]["ats_reader"],
            "El fallo no acredita un nuevo despacho sin pesos")
    saved["workers"].pop()
    return saved, {"photo_pool": photo_pool, "photo_blobs": str(pool_path.parent / "mapillary/blobs")}, {
        "previous_q1_scope": binding(scope_path), "previous_q1_terminal": decision_asset,
        "previous_q1_release": release_asset, "previous_q1_log": binding(log_path),
        "previous_q1_checkpoint": binding(checkpoint), "panel": binding(previous / "panel-q1.json"),
        "native_panel": binding(native_panel_path), "sealed_panel_media": media_assets}


def dq_preparer(source):
    preparer_path = Path(source["native_root"]) / "scripts/prepare_dq_pilot53_worker.py"
    preparer_asset, = (asset for asset in source["code"] if Path(asset["path"]) == preparer_path)
    spec = spec_from_file_location("atlas_preparador_dq_calificado", bound(preparer_asset))
    preparer = module_from_spec(spec)
    spec.loader.exec_module(preparer)
    return preparer.pending_native_documents, preparer_asset


@contextmanager
def qualified_dq_authorization(prepare):
    from scripts import pgx_native_dq

    previous = pgx_native_dq.pending_native_documents
    pgx_native_dq.pending_native_documents = prepare
    try:
        yield
    finally:
        pgx_native_dq.pending_native_documents = previous


def verify_dq_authorization(source, failed_path, prepare, preparer_asset):
    from research.dq_pilot_gb10_runtime_v1 import validate_authorization
    from scripts import pgx_native_dq
    from scripts.pgx_native_qwen import native_bytes

    packet, = (failed_path / "packets").iterdir()
    plan = resume.read(packet / "pending.json")["plan"]
    processor = resume.read(packet / "packet/processor.json")
    old = resume.read(packet / "dq56-control/authorization.json")
    request = resume.read(packet / "packet/request.json")
    require(plan["execution_variant"] == "gb10_ats_sequential" and plan["visual_profile"] == "B_adaptive"
            and plan["experimental_visual_inputs"] == len(request["images"]) in (9, 10), "Panel DQ divergente")
    mounts = resume.recovered.read(source["mount_configuration"])
    assets = dq_mount_assets(source, mounts)
    require(assets["probe_qwen3_safetensors_dropbehind.py"]["sha256"] == plan["files"]["ats_reader"],
            "Lector ATS divergente del plan Q1")
    with qualified_dq_authorization(prepare):
        corrected, envelope = pgx_native_dq.pending_native_documents(
            plan, processor, manifest_sha256=binding(packet / "packet/plan.pending.json")["sha256"],
            checkpoint_path=old["checkpoint_root"], output_path=old["output_root"], prior_sha256=plan["files"]["prior"])
    require(corrected["approved"] is False and corrected["gpu_authorized"] is False
            and corrected["automatic_retries"] == 0 and corrected["images"] == len(request["images"])
            and sha256(native_bytes(corrected)).hexdigest() == envelope["authorization_sha256"],
            "Sello candidato DQ divergente")
    identities = {key: value for key, value in corrected.items()
                  if key.endswith("_sha256") or key in {"checkpoint_root", "output_root", "mode"}}
    validate_authorization(corrected, **identities, require_approved=False, image_count=len(request["images"]),
                           adaptive_visual=True, ats_sequential=True)
    ignored = {"status", "approved", "gpu_authorized"}
    differences = sorted(key for key in old.keys() | corrected.keys()
                         if key not in ignored and old.get(key) != corrected.get(key))
    require(differences == ["images"], "El preparador calificado cambió otros campos del permiso")
    return {"status": "CPU_DQ_AUTHORIZATION_VERIFIED", "preparer": preparer_asset, "mount_assets": assets,
            "images_prior": old["images"],
            "images_candidate": corrected["images"], "changed_fields": differences, "model_loads": 0,
            "generations": 0, "permission_published": False}


def main(args):
    recovered = resume.recovered
    cpu_scope_path = args.cpu / "scope.json"
    cpu_scope = resume.read(cpu_scope_path)
    source_path = bound(cpu_scope["source_scope"])
    source = recovered.verify(source_path, cpu_scope["source_scope"]["sha256"])
    bound(cpu_scope["implementation"])
    bound(cpu_scope["instruction"])
    resume.configure(source)
    prepare_dq, preparer_asset = dq_preparer(source)

    if args.verify_dq:
        result = verify_dq_authorization(source, args.verify_dq, prepare_dq, preparer_asset)
        args.workspace.mkdir(mode=0o700)
        write_once(args.workspace / "dq-authorization-check.json", result)
        print(result["status"], flush=True)
        return 0

    from backend.atlas_api.dialogue_ordinary import OrdinarySessions, OrdinaryWorkers
    from backend.atlas_api.dialogue_workers import Terminal
    from research.dq_pilot_stage_lease_v1 import StageLease

    lease = StageLease.for_host()
    cpu_result = resume.read(args.cpu / "result.json")
    key = cpu_result["operation_sha256"]
    cpu_decision_path = args.cpu / "state" / key / "decision.json"
    cpu_decision = resume.read(cpu_decision_path)
    release_path = lease.root / (key + ".release.json")
    cpu_release = resume.read(release_path)
    packet = args.cpu / "packets" / key
    expected = resume.read(packet / "pending.json")["expected"]
    ranking_path = packet / "execution/ranking.json"
    ranking = resume.read(ranking_path)
    require(cpu_decision["terminal"] == cpu_result and cpu_result["status"] == "SUCCEEDED"
            and cpu_result["release_verified"] and cpu_decision["postflight"]["policy_compliant"]
            and cpu_release["terminal_sha256"] == blocks.digest(cpu_result)
            and cpu_release["postflight_sha256"] == cpu_result["postflight_sha256"]
            and cpu_release["cgroup_state"] == "removed" and blocks.digest(expected) == key
            and expected["input"]["profile"]["device"] == "CPU"
            and cpu_result["ranking_sha256"] == blocks.digest(ranking), "Ranking CPU sin custodia acreditada")
    checkpoint_path = bound(cpu_scope["checkpoint"])
    saved = resume.read(checkpoint_path)
    old_work = saved["workers"][-1]
    sid = source["coordinator"]["session_id"]
    path = args.workspace
    require(saved["id"] == sid and path.parent == args.cpu.parent and not path.exists()
            and saved["round"] == 0 and saved["status"] == "stopped" and not saved["turns"]
            and old_work["status"] == "STOPPED_MEMORY", "Checkpoint de Q1 divergente")
    path.mkdir(mode=0o700)
    archived = path / Path(__file__).name
    with archived.open("xb") as stream:
        stream.write(Path(__file__).read_bytes())
    mounts = recovered.read(source["mount_configuration"])
    mounts["packets"] = str(path / "packets")
    assets = dq_mount_assets(source, mounts)
    borrowed, retry = {}, {}
    if args.reuse_sealed_panel:
        recovered_session, borrowed, retry = recover_sealed_panel(
            args.reuse_sealed_panel, source, ranking_path, lease, assets, prepare_dq, preparer_asset)
        require(recovered_session["workers"][0] == saved["workers"][0]
                and recovered_session["queries"] == saved["queries"]
                and recovered_session["text_admissions"] == saved["text_admissions"], "Qwen E0 divergente")
    elif args.recover_dq:
        borrowed, retry = recover_dq(args.recover_dq, source, ranking_path, lease, assets)
    write_once(path / "mounts.json", mounts)
    parents = {"e0": binding(Path(source["workspace"]) / "qwen-e0.terminal.json"),
               "checkpoint": binding(checkpoint_path), "ranking": binding(ranking_path),
               "cpu_scope": binding(cpu_scope_path), "cpu_decision": binding(cpu_decision_path),
               "cpu_release": binding(release_path), "mounts": binding(path / "mounts.json"),
               "code": binding(archived), "dq_preparer": preparer_asset, **assets, **retry}
    manifest = {**source, "workspace": str(path), "mount_configuration": parents["mounts"], **borrowed}
    if args.acquisition:
        from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection
        from src.tfg_phase0.expansion_profile import ExpansionProfile

        profile_asset = source["ct2l_assets"]["profile"]
        profile = ExpansionProfile(ROOT, bound(profile_asset), profile_asset["sha256"])
        projection = ReleasedProjection(profile).retrieval({"query": saved["queries"][0]}, {"ranking": ranking})
        added, coverage = acquire_panel(path, source, projection, profile.cells, args.acquisition)
        if added is None:
            write_once(path / "outcome.json", {"status": "INCOMPLETE_PANEL", "coverage": coverage,
                       "models_launched": 0, "ranking": binding(ranking_path)})
            print(f"INCOMPLETE_PANEL {coverage}/10", flush=True)
            return 2
        manifest.update(added)
        parents.update(acquisition=binding(args.acquisition), photo_pool=added["photo_pool"])
    end = datetime.now(timezone.utc) + timedelta(minutes=15)
    scope_path = path / "scope.json"
    write_once(scope_path, {"parents": parents, "scope": "Q1 ordinaria, CT2L CPU", "study_budget": binding(args.budget),
                          "instruction": binding(args.instruction), "window_expires_at": end.isoformat(),
                          "panel_operations": 0 if args.reuse_sealed_panel else 1,
                          "model_loads": 1, "generations": 1, "retries": 0})
    permission = {"authority_sha256": binding(scope_path)["sha256"], "expires_at": end.isoformat(), "session_id": sid}
    if args.recover_dq:
        write_once(args.recover_dq / "retry-claimed.json", {"workspace": str(path), "scope": binding(scope_path)})
    if args.reuse_sealed_panel:
        claim = args.reuse_sealed_panel / "successor-claimed.json"
        if args.recover_unlaunched:
            previous = args.recover_unlaunched
            old_claim = resume.read(claim)
            failed = resume.read(previous / "outcome.json")
            interrupted = resume.read(bound(failed["checkpoint"]))["workers"][-1]
            stage_packets = previous / "packets"
            require(Path(old_claim["workspace"]) == previous and bound(old_claim["scope"]) == previous / "scope.json"
                    and failed["status"] == "stopped" and failed["stop_code"] == "WORKER_INTERRUPTED"
                    and not any(stage_packets.glob("*/dispatch-intent.json"))
                    and not any(stage_packets.glob("*/dq56-control")) and not (previous / "native-state").exists(),
                    "El sucesor previo pudo despachar DQ-Pilot")
            require(interrupted["status"] == "interrupted" and "panel-q1.json" in interrupted["reason"],
                    "Interrupción previa divergente")
            claim = previous / "successor-claimed.json"
        write_once(claim, {"workspace": str(path), "scope": binding(scope_path)})
    outbox = path / "released"
    outbox.mkdir(mode=0o750)
    outbox.chmod(0o2750)
    workers = OrdinaryWorkers(path, manifest, permission)
    workers.authority = OneQuestion(path, source, permission, parents)
    with closing(OrdinarySessions(path / "sessions", workers, workers.profile.area,
                                  visual_profile="B_adaptive", visual_minimum=9)) as store:
        payload = store.retrieval_payload(saved)
        require(blocks.digest(payload) == old_work["operation"]["input_sha256"]
                and all(expected["input"][field] == payload[field] for field in
                        ("qwen_terminal_sha256", "text_admission_sha256", "interpretation_sha256", "description_sha256")),
                "El ranking CPU no pertenece al E0 conservado")
        operation = {**old_work["operation"], "operation_id": expected["operation_id"]}
        projection = workers.project_result.retrieval(payload, {"ranking": ranking})
        telemetry = {"supervisor_terminal": {"terminal_sha256": cpu_release["terminal_sha256"],
                                             "release_sha256": parents["cpu_release"]["sha256"]}}
        terminal = Terminal(**operation, status="SUCCEEDED", released=True, result=projection, telemetry=telemetry)
        saved["workers"][-1] = {"operation": operation, "status": terminal.status, "terminal": asdict(terminal)}
        if args.reuse_sealed_panel:
            require(recovered_session["workers"][1] == saved["workers"][1], "El terminal CT2L CPU cambió")
            saved = recovered_session
        saved.pop("stop_detail", None)
        store.transition(saved, "queued")
        with qualified_dq_authorization(prepare_dq), recovered.ComputeOccupancy() as occupancy, recovered.controlled_host(occupancy, end):
            require(occupancy.count() == 0, "GB10 ocupada antes de Q1")
            store.run(sid, Event())
        final = store.load(sid)
        write_once(path / "outcome.json", {"status": final["status"], "stop_code": final.get("stop_code"),
                   "checkpoint": binding(path / "sessions" / (sid + ".json")),
                   "worker_statuses": [{"stage": row["operation"]["stage"], "status": row["status"]}
                                       for row in final["workers"]]})
        if final["status"] == "awaiting_answer":
            turn = final["turns"][-1]
            print("\n".join([turn["question"], *turn["clarifications"]]), flush=True)
            return 0
        print(final["status"], final.get("stop_code"), final.get("stop_detail"), flush=True)
        return 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cpu", type=lambda p: Path(p).resolve(strict=True))
    parser.add_argument("workspace", type=lambda p: Path(p).resolve())
    parser.add_argument("instruction", type=lambda p: Path(p).resolve(strict=True))
    parser.add_argument("budget", type=lambda p: Path(p).resolve(strict=True))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--acquisition", type=lambda p: Path(p).resolve(strict=True))
    mode.add_argument("--recover-dq", type=lambda p: Path(p).resolve(strict=True))
    mode.add_argument("--verify-dq", type=lambda p: Path(p).resolve(strict=True))
    mode.add_argument("--reuse-sealed-panel", type=lambda p: Path(p).resolve(strict=True))
    parser.add_argument("--recover-unlaunched", type=lambda p: Path(p).resolve(strict=True))
    args = parser.parse_args()
    if args.recover_unlaunched and not args.reuse_sealed_panel:
        parser.error("--recover-unlaunched requiere --reuse-sealed-panel")
    os.umask(0o077)
    raise SystemExit(main(args))
