#!/usr/bin/env python3
"""Coteja los enlaces reales de la trayectoria ordinaria sin autoridad de despacho."""

import argparse
import ast
from hashlib import sha256
from importlib.util import resolve_name
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.prepare_f53_selector_qualification import BASE, binding, checksum
from scripts.prepare_pgx_runtime_bindings import operation_profile_bindings
from scripts.run_ordinary_dialoguevpr import bound
from src.tfg_phase0 import pgx_trajectory_scope
from src.tfg_phase0.dialogue_text_blocks import canonical_bytes, digest, text_digest
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion, excludes_photo


PREVIOUS = {"path": str(BASE / "dialoguevpr-contextual-scope-20261202/scope.json"),
            "sha256": "f4791504de7b10731d73fd351a4a89e4bc19f3f1559617aa0358d05f0bddfd18"}
RUNTIME_BINDINGS = {"path": str(BASE / "pgx-operational-runtime-bindings-20261202/bindings.json"),
                    "sha256": "52967e59c888633f9fe030cefdb51830213096834adb161d17c8189f34eadc83"}
NATIVE = BASE / "native-ct2l-text-dq-q3-exact-repeat-20261201"
PUBLIC = BASE / "ordinary-dialogue-scene-20261202/pipeline"
ENTRIES = {"qwen-text": "pgx_native_qwen.py", "ct2l-text": "pgx_native_ct2l.py", "dq-question": "pgx_native_dq_worker.py"}


def read(path):
    return json.loads(Path(path).read_bytes())


def write(path, body):
    with path.open("xb") as file:
        file.write(canonical_bytes(body) + b"\n")
    return binding(path)


def python_closure(seeds):
    """Incluye módulos locales visibles en cualquiera de las resoluciones selladas."""
    roots = (NATIVE, ROOT)
    prefixes = {"scripts", "research", "src", "tfg_phase0"}
    seen = set()
    pending = list(seeds)
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        relative = next(path.relative_to(root) for root in roots if path.is_relative_to(root))
        package = ".".join(relative.parent.parts)
        for node in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
            if isinstance(node, ast.Import):
                names = [name.name for name in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    try:
                        base = resolve_name("." * node.level + base, package)
                    except ImportError:
                        continue
                names = [base, *(base + "." + name.name for name in node.names)]
            else:
                continue
            for name in names:
                parts = name.split(".")
                if parts[0] == "tfg_phase0":
                    parts.insert(0, "src")
                if parts[0] not in prefixes or "*" in parts:
                    continue
                for root in roots:
                    target = root.joinpath(*parts)
                    for candidate in (target.with_suffix(".py"), target / "__init__.py",
                                      *(root.joinpath(*parts[:n], "__init__.py") for n in range(1, len(parts)))):
                        if candidate.is_file():
                            pending.append(candidate)
    return seen


def pool_checks(asset):
    pool = read(bound(asset))
    exclusion_path = PUBLIC / "exclusion.json"
    exclusion = PhotoExclusion.load(exclusion_path, pool["exclusion_sha256"])
    blobs = PUBLIC / "photos/blobs"
    seen, pixels = set(), set()
    for row in pool["photos"]:
        box = row["metadata"]
        path = blobs / row["sha256"]
        if (row["image_id"] != box["image_id"] or box["source"] != "mapillary" or not box["author"]
                or box["license"] != "CC BY-SA 4.0" or row["image_id"] in seen or box["pixel_sha256"] in pixels
                or path.resolve(strict=True) != path or path.stat().st_size != row["size_bytes"]):
            raise ValueError("Inventario cerrado de fotos divergente")
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != row["sha256"] or excludes_photo(
                exclusion, box, image_id=row["image_id"], sequence_id=box["sequence_id"], content=raw):
            raise ValueError("Vista local divergente de la política de exclusión")
        seen.add(row["image_id"])
        pixels.add(box["pixel_sha256"])
    if len(seen) != 64 or pool["network"] or not pool["exact_and_perceptual_recheck_passed"]:
        raise ValueError("El pool cerrado no reúne 64 vistas")
    return str(blobs), binding(exclusion_path), exclusion.seal


def mount_profiles(inventory, runtime, e0, ct_assets, native, isolation):
    profiles, files = {}, set()
    source_paths = tuple(root / name for root in (ROOT, native) for name in ("research", "scripts", "src"))
    qwen_paths = {Path(path) for path in e0["plan"]["files"]
                  if path.endswith(".py") and any(Path(path).is_relative_to(root) for root in source_paths)}
    installation = Path(ct_assets["installation"]["path"])
    ct_install = Path(read(installation).get("environment_root", installation.parent / "venv"))
    for profile, entry in ENTRIES.items():
        script = ROOT / "scripts" / entry
        interpreter = (ct_install / "bin/python" if profile == "ct2l-text"
                       else Path(e0["expected"]["text_independent_runtime"]["python"]))
        seeds = {script, isolation}
        if profile == "qwen-text":
            seeds.update(qwen_paths)
            seeds.add(ROOT / "src/tfg_phase0/qwen_cartographic_blocks.py")
        if profile == "ct2l-text":
            seeds.update((Path(ct_assets["loader"]["path"]), ROOT / "scripts/ct2l_independent_worker.py"))
        if profile == "dq-question":
            seeds.add(native / "scripts/run_dq_pilot17_generic_worker.py")
        closure = python_closure(seeds)
        if profile == "dq-question":
            closure.add(native / "schemas/dq_pilot_host_outcome_v1.schema.json")
        # Solo el worker de CT2L requiere su código y el catálogo. Las
        # vistas de consulta y los píxeles de respuesta llegan por operación.
        extra = {path: {"source": str(path.resolve(strict=True)), "target": str(path), "type": "file"}
                 for path in (*closure, interpreter, interpreter.parent.parent / "pyvenv.cfg")}
        static = operation_profile_bindings(profile, inventory, runtime)
        for row in static:
            target = Path(row["target"])
            if target not in extra:
                extra[target] = row
            elif extra[target] != row:
                raise ValueError(f"Origen de montaje divergente: {target.name}")
        files.update(path for path in closure if path.suffix in {".py", ".json"})
        profiles[profile] = {"bindings": list(extra.values()), "entry": str(script), "entry_sha256": checksum(script),
                             "python": str(interpreter), "native_runtime": str(native)}
    return profiles, files


def mount_probe(destination, seed, settings):
    from scripts import pgx_mount_worker as mounted

    directory = destination / ("probe-" + seed)
    directory.mkdir(mode=0o700)
    root, output, control = (directory / name for name in ("mount-root", "execution", "control"))
    for folder in (root, output, control):
        folder.mkdir(mode=0o700)
    profiles = settings["profiles"][seed]
    plan = {"contract": mounted.CONTRACT, "operation_sha256": digest(seed), "root": str(root), "output": str(output),
            "bindings": [*profiles["bindings"], {"source": str(control), "target": str(control), "type": "tree"}],
            "python": profiles["python"], "entry": profiles["entry"], "entry_sha256": profiles["entry_sha256"],
            "bootstrap_sha256": settings["bootstrap_sha256"], "arguments": [], "devices": sorted(mounted.DEVICES),
            "gate": str(control / "armed"), "isolation": settings["isolation"],
            "isolation_sha256": settings["isolation_sha256"], "negative_paths": settings["negative_paths"]}
    mounted.validate(plan)
    plan_binding = write(directory / "mount.json", plan)
    namespaces = [os.readlink("/proc/self/ns/" + name) for name in ("mnt", "user", "net", "ipc")]
    command = ["/usr/bin/aa-exec", "-p", "rootlesskit", "--", "/usr/bin/unshare", "--user", "--map-root-user",
               "--mount", "--net", "--ipc", "/usr/bin/python3", "-IB", mounted.__file__, plan_binding["path"],
               plan_binding["sha256"], *namespaces, "--dq56-device-probe"]
    result = subprocess.run(command, capture_output=True, text=True, timeout=100)
    if result.returncode:
        raise ValueError(f"Sonda de montaje {seed}: {result.stderr.strip()}")
    proof = read(output / "mount-probe.json")
    if (proof["mode"] != "probe_only" or proof["mount_ns"] == namespaces[0] or proof["capabilities"] != 0
            or proof["dq56_socket_guards"] is not True or proof["cuda_nodes"] != sorted(mounted.DEVICES)
            or proof["mount_sha256"] != plan_binding["sha256"]):
        raise ValueError(f"Sonda de aislamiento divergente: {seed}")
    return binding(output / "mount-probe.json")


def materializer_check(workers, previous, output):
    """Construye paquetes reales con entradas de prueba, sin emitir permiso nativo."""
    from backend.atlas_api.dialogue_workers import operation_for
    from scripts import pgx_native_ct2l as ct2l, pgx_native_dq as dq
    from shapely.geometry import shape
    from src.tfg_phase0.interactive_mapillary import photo_options
    from src.tfg_phase0.pgx_native_session import bound_native_session

    sid = workers.manifest["coordinator"]["session_id"]
    cases = previous["offline_coverage_reference"]["assessment"]["admitted_units"]
    text = " ".join(cases)
    sample_seal = digest({"verification_only": True, "text": text})
    inp = {"query": {"text": text}, **dict.fromkeys(("text_admission_sha256", "qwen_terminal_sha256",
                                                    "interpretation_sha256", "description_sha256"), sample_seal)}
    op = operation_for(sid, "retrieval", 0, "supervised", inp)
    expected, plan = workers.materialize(op, inp, Event())
    bound_native_session("ct2l-text", expected, sid)
    ct2l.bound_assets(ct2l.inputs(expected), verify_all=False)
    if plan["operation_sha256"] != digest(expected):
        raise ValueError("Materializador CT2L divergente")
    cameras = {key: row["metadata"] for key, row in workers.inventory.items()}
    locations = [(key, shape(workers.profile.cells[key]).centroid) for key in workers.profile.ids]
    candidates, used = [], set()
    for key, center in locations:
        if len(candidates) == 10:
            break
        row = {"candidate_id": key, "rank": len(candidates) + 1, "lat": center.y, "lon": center.x}
        choices = photo_options([row], cameras).get(key, [])
        if len(choices) == 1 and (image_id := choices[0]["global_record_id"]) not in used:
            candidates.append(row)
            used.add(image_id)
    if len(candidates) != 10:
        raise ValueError("No se pudo construir el control de panel completo")
    others = [(key, center) for key, center in locations if key not in {row["candidate_id"] for row in candidates}]
    candidates.extend({"candidate_id": key, "rank": index, "lat": center.y, "lon": center.x}
                      for index, (key, center) in enumerate(others, start=11))
    rows = [{"candidate_id": row["candidate_id"], "rank": row["rank"], "latitude": row["lat"],
             "longitude": row["lon"], "cosine_similarity": 0.0} for row in candidates]
    profile, cancel = workers.profile, Event()
    ranking = {"gallery_id": profile.area["catalog_identity"]["gallery_id"], "candidate_count": len(rows),
               "native_ranking": {"ranking": rows, "reserve_top50": [row["candidate_id"] for row in rows[:50]],
                                  "catalog_identity": profile.area["catalog_identity"], "ground_truth_used": False}}
    with TemporaryDirectory(dir=output) as temp:
        scratch = Path(temp)
        from backend.atlas_api.dialogue_panel import ProfileBPanel
        selector = ProfileBPanel({"images": []}, None, scratch / "panels", exclusions=workers.photo_exclusions)
        # Ejercita el hueco interior del panel adaptativo.
        options = photo_options(candidates[:10], cameras)
        options.pop(candidates[4]["candidate_id"], None)
        selections = {}
        for choices in options.values():
            for choice in choices:
                item = workers.inventory[choice["global_record_id"]]
                selections[(choice["rank"], item["image_id"])] = {
                    **choice, "path": Path(workers.manifest["photo_blobs"]) / item["sha256"],
                }
        panel = selector({"ranking_sha256": digest(ranking), "candidates": candidates[:10],
                          "visual_profile": "B_adaptive", "minimum_images": 9}, selected_views=selections)
        payload = {"original": previous["offline_coverage_reference"]["assessment"]["source"],
                   "history": [], "panel": panel, "ranking": ranking, "accumulated_description": text,
                   "ct2l_terminal_sha256": sample_seal, "question_prompt_version": workers.manifest["round_prompts"][0]}
        op = operation_for(sid, "question", 0, "supervised", payload)
        question, dq_plan = workers.prepare_visual(op, payload, scratch, mounted_packets=scratch)
        bound_native_session("dq-question", question, sid)
        expected_dq = dq.expected_plan(question, files=dq_plan["files"], image_id=None)
        if (expected_dq != dq_plan or question["input"]["request"]["observer_context_version"] != payload["question_prompt_version"]
                or not question["input"]["request"]["processor_expectation"]["input_tokens"] > 0):
            raise ValueError("Materializador DQ-Pilot divergente")
        images = len(question["input"]["request"]["images"])
        if images != 9:
            raise ValueError("El panel no ejercitó una vacante intermedia")
        folder = scratch / digest(question)
        dq.Port(root=folder, expected=question, plan=dq_plan, lease=workers.lease,
                cancelled=cancel, fingerprint="0" * 64).verify_packet()
        ct_folder = scratch / digest(expected)
        ct_folder.mkdir()
        ct2l.Port(folder=ct_folder, expected=expected, plan=plan, lease=workers.lease,
                  cancelled=cancel, fingerprint="0" * 64).verify_packet()
    return write(output / "materializer-check.json", {"ct2l_plan_sha256": digest(plan),
                 "dq_plan_sha256": digest(dq_plan), "dq_views": images, "model_calls": 0,
                 "verification_only": True, "dispatch_emitted": False})


def prepare(output):
    if any(os.environ.get(key) != value for key, value in {
        "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    }.items()):
        raise ValueError("Preparación local con CUDA oculta obligatoria")
    previous = read(bound(PREVIOUS))
    e0_packet = previous["packet"]
    e0 = read(bound(e0_packet))
    operator_site = str(Path(e0["expected"]["text_independent_runtime"]["python"]).parent.parent /
                        "lib/python3.12/site-packages")
    sys.path.append(operator_site)
    for path, fingerprint in e0["plan"]["files"].items():
        # La entrada del virtualenv es un alias de un binario sellado.
        source = Path(path).resolve(strict=True)
        if checksum(source) != fingerprint:
            raise ValueError(f"Activo nativo E0 divergente: {source.name}")
    photo_blobs, exclusion, photo_exclusion = pool_checks(previous["photo_pool"])
    ct_reference = bound(previous["profiles"]["ct2l"]["qualified_scope_reference"])
    ct = read(ct_reference)
    assets = {key: ct["files"][key if key != "loader" else "historical_loader"]
              for key in ("installation", "clip_wheel", "profile", "loader", "checkpoint", "clip_weights", "cvg_utils")}
    for item in assets.values():
        bound(item)
    ct_cpu = read(bound(ct["files"]["offline"]))
    phases = read(ct_reference.with_name("phase-receipt.json"))
    if phases["publication_admitted"] is not True or phases["scope_sha256"] != previous["profiles"]["ct2l"]["qualified_scope_reference"]["sha256"]:
        raise ValueError("Calificación CT2L divergente")
    dq = read(bound(previous["profiles"]["dq_pilot"]["prompts"]))
    inv = ROOT / "config/pgx_custody/inventory.json"
    admin = read(ROOT / "config/pgx_custody_administrative_scope.json")
    inventory = read(bound({"path": str(inv), "sha256": admin["code_sha256"][str(inv.relative_to(ROOT))]}))
    runtime = read(bound(RUNTIME_BINDINGS))
    isolation = NATIVE / "research/dq_pilot56_isolation.py"
    profiles, code = mount_profiles(inventory, runtime, e0, assets, NATIVE, isolation)
    output.mkdir(mode=0o700)
    settings = {"packets": str(output / "packets"), "profiles": profiles,
                "bootstrap_sha256": checksum(ROOT / "scripts/pgx_mount_worker.py"),
                "isolation": str(isolation), "isolation_sha256": checksum(isolation),
                "negative_paths": list(inventory["host_negative_controls"].values())}
    mounts = write(output / "mounts.json", settings)
    probes = {name: mount_probe(output, name, settings) for name in ENTRIES}
    coordinator = previous["coordinator"]
    coordinator["status"] = "SEALED_FOR_APPROVAL"
    lease = Path(ct["lease_root"])
    lock = lease / "lease.lock"
    signed_stat = lock.stat()
    if (lease.stat().st_uid != os.geteuid() or stat.S_IMODE(lease.stat().st_mode) != 0o700
            or not stat.S_ISREG(signed_stat.st_mode)):
        raise ValueError("StageLease efectivo divergente")
    custody = write(output / "local-custody.json", {"profiles": probes, "lease": str(lease),
                    "lock_device": signed_stat.st_dev, "lock_inode": signed_stat.st_ino,
                    "operator_uid": os.geteuid(), "mount_setup": mounts, "model_calls": 0})
    coordinator["fixed_inputs"].update(custody_receipt=custody["sha256"], photo_exclusion=photo_exclusion)
    pgx_trajectory_scope.validate_budget(coordinator)
    ct2l_static_input = {"profile": {"device": "NVIDIA GB10", "dtype": "float32", "cublas_allow_tf32": True,
                                   "expanded_positional_embedding": True, "candidate_count": 1671,
                                   "reserve": 50, "k_dialogue": 10, "k_output": 10},
                         "candidate_order_sha256": ct_cpu["candidate_order_sha256"],
                         "embedding_sha256": ct_cpu["embedding_matrix_sha256"]}
    code.update(ROOT / name for name in (
        "scripts/prepare_ordinary_dialoguevpr.py", "scripts/run_ordinary_dialoguevpr.py",
        "scripts/pgx_mount_worker.py", "scripts/pgx_materialize_operation_mount.py",
        "backend/atlas_api/dialogue_ordinary.py", "backend/atlas_api/dialogue_sessions.py",
        "backend/atlas_api/dialogue_native.py", "backend/atlas_api/dialogue_handoff.py",
        "backend/atlas_api/dialogue_pgx_projection.py", "backend/atlas_api/dialogue_panel.py",
        "src/tfg_phase0/pgx_trajectory_scope.py", "src/tfg_phase0/pgx_purpose.py",
    ))
    code.update(NATIVE / "scripts" / name for name in (
        "prepare_dq_pilot53_worker.py", "prepare_dq_pilot52_visual.py", "check_dq_pilot53_processor.py",
    ))
    sys.path.append(str(NATIVE))
    import src.tfg_phase0 as phase0
    phase0.__path__.append(str(NATIVE / "src/tfg_phase0"))
    from backend.atlas_api.dialogue_ordinary import OrdinaryWorkers
    from research import dq_pilot56_host as host
    from research.dq_supervised_ct2l import CT2L_IDENTITY

    document = {"contract": "atlas-ordinary-dialoguevpr-mounted-scope/v1",
                "status": "SEALED_FOR_APPROVAL", "authorization": None, "launch_authority": False,
                "project": str(ROOT), "workspace": str(output), "predecessor": PREVIOUS, "native_root": str(NATIVE),
                "e0_packet": e0_packet, "e0_operation": previous["operation_envelope"], "coordinator": coordinator,
                "photo_pool": previous["photo_pool"], "photo_blobs": photo_blobs, "exclusion": exclusion,
                "photo_exclusion_sha256": photo_exclusion, "photo_count": 64, "mount_configuration": mounts,
                "local_custody": custody, "round_prompts": dq["rounds"], "ct2l_assets": assets,
                "ct2l_static_input": ct2l_static_input, "ct2l_model": CT2L_IDENTITY,
                "ct2l_python": profiles["ct2l-text"]["python"], "operator_site": operator_site,
                "dq_runtime": e0["expected"]["text_independent_runtime"],
                "qwen_checkpoint": e0["expected"]["checkpoint"], "model_calls": 0, "downloads": 0,
                "budget": previous["budget"], "reference_token_budget": previous["reference_token_budget"],
                "acceptance": previous["acceptance"], "extra_clarification": previous["extra_clarification"],
                "vlm": previous["vlm"], "code": [binding(item) for item in sorted(code)],
                "host_availability": {"lease_owner_present": (lease / "owner.json").exists(),
                                      "pipeline_absent": host._other_pipeline_absent(),
                                      "resident_ollama_count": len(host.ollama_models()),
                                      "active_cuda_processes": len(host._cuda_pids()),
                                      "live_preflight_required_per_operation": True}}
    # Instancia los puertos para validar identidad, catálogo, exclusiones y
    # rutas. La autorización nativa se deriva únicamente en run().
    workers = OrdinaryWorkers(output, document, {})
    if workers.lease.root != lease:
        raise ValueError("El coordinador resolvió otro StageLease")
    document["materializer_check"] = materializer_check(workers, previous, output)
    return write(output / "scope.json", document)["sha256"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    os.umask(0o077)
    print(prepare(args.output))
