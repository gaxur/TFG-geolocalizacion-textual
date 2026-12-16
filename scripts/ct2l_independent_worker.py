#!/usr/bin/env python3
"""Verifica CrossText2Loc offline y ejecuta la equivalencia sólo bajo DQ56."""

import argparse
import hashlib
from importlib import import_module
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.install_ct2l_offline import SITE, package_index, record_rows
from scripts.qualify_f53_independent_cuda import verify_elf
from scripts.validate_expansion_gallery import load_joint_gallery, load_pinned_runtime
from src.tfg_phase0.ct2l_equivalence import CRITERIA, compare, recover_reference
from src.tfg_phase0.ct2l_isolated_environment import validate_clip_installation
from src.tfg_phase0.dialogue_text_blocks import digest, text_digest
from src.tfg_phase0.expansion_profile import ExpansionProfile, checksum, read
from src.tfg_phase0.f4_retrieval import exhaustive_rank, normalize_l2


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def publish(path, document):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(document, stream, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def runtime_profile(files, *, full, hash_runtime_file=checksum):
    inventory = read(files["installation"])
    prefix = Path(inventory.get("environment_root", files["installation"].parent / "venv")).resolve()
    require(Path(sys.prefix).resolve() == prefix and sys.prefix != sys.base_prefix
            and platform.machine() == inventory["architecture"] == "aarch64"
            and platform.python_version() == inventory["python"] == "3.12.3"
            and checksum(Path(sys.executable)) == inventory["python_binary_sha256"]
            and "include-system-site-packages = false" in (prefix / "pyvenv.cfg").read_text(),
            "Python, ABI o aislamiento del virtualenv divergente")
    require(all("vllm-docker" not in path for path in sys.path), "Origen Python ajeno a CrossText2Loc")
    site = prefix / SITE
    installed = package_index(site)
    require(installed.keys() == inventory["distributions"].keys(), "Cierre Python divergente")
    for name, binding in inventory["distributions"].items():
        package = installed[name]
        require(package.version == binding["version"] and hashlib.sha256(package.read_text("RECORD").encode()).hexdigest()
                == binding["installed_record_sha256"], f"Versión o RECORD divergente: {name}")
        if full:
            require(sum(1 for _ in record_rows(package, site, hash_file=hash_runtime_file)) == binding["verified_payload_files"],
                    f"Número de archivos registrados divergente: {name}")

    torch = import_module("torch")
    modules = {name: Path(import_module(name).__file__).resolve() for name in (
        "torch", "torchvision", "clip", "clip.simple_tokenizer", "numpy", "PIL", "ftfy", "regex", "tqdm", "wcwidth")}
    require(all(path.is_relative_to(site) for path in modules.values()) and not torch.cuda.is_initialized(),
            "Importación fuera del entorno o CUDA inicializada durante el preflight")
    torch_lib = modules["torch"].parent / "lib"
    binaries = (Path(torch._C.__file__), torch_lib / "libtorch_cpu.so", torch_lib / "libtorch_cuda.so",
                Path(import_module("PIL._imaging").__file__))
    for binary in binaries:
        verify_elf(binary)
    architectures = torch._C._cuda_getArchFlags().split()
    require(torch.version.cuda == "13.0" and "sm_120" in architectures, "Build CUDA Blackwell divergente")
    mapped = sorted({line.split()[-1] for line in Path("/proc/self/maps").read_text().splitlines()
                     if "/" in line and any(name in line for name in (
                         "libtorch", "libcublas", "libcudnn", "libcudart", "libnvJitLink"))})
    require(mapped and all(Path(path).resolve().is_relative_to(site) for path in mapped),
            "Bibliotecas Torch o CUDA ajenas al entorno")
    clip = import_module("clip")
    bpe = Path(import_module("clip.simple_tokenizer").default_bpe()).resolve()
    clip_metadata = json.loads(distribution("clip").read_text("direct_url.json"))
    clip_commit, _ = validate_clip_installation({
        "commit": "dcba3cb2e2827b402d2701e7e1c7d9fed8a20ef1", "repository": "https://github.com/openai/CLIP.git",
        "wheel_sha256": checksum(files["clip_wheel"]), "wheel_path": str(files["clip_wheel"].relative_to(ROOT)),
    }, clip_metadata, ROOT, prefix)
    return torch, clip, {"python": str(Path(sys.executable).absolute()), "python_version": inventory["python"],
                         "architecture": inventory["architecture"], "cuda_build": torch.version.cuda,
                         "cuda_compiled_architectures": architectures, "cuda_initialized": False,
                         "elf_aarch64": [str(path) for path in binaries], "import_origins": {
                             name: str(path) for name, path in modules.items()}, "mapped_torch_cuda_libraries": mapped,
                         "clip_commit": clip_commit, "bpe_path": str(bpe), "bpe_sha256": checksum(bpe)}


def read_reference(files):
    report = read(files["closure_report"])
    receipt = read(files["closure_receipt"])
    require(report["sha256"]["closure-receipt.json"] == checksum(files["closure_receipt"])
            and report["scope_sha256"] == receipt["scope_sha256"] == checksum(files["closure_scope"])
            and receipt["operational_result"] == "valid_without_refinement", "Cierre E3 divergente")
    stage = next(row for row in report["history"]["stages"] if row["stage"] == "E3")
    query = stage["ct2l_query"]
    retrieval = stage["ct2l_ranking"]
    historical = read(files["historical_ranking"])
    terminal = read(files["historical_terminal"])
    plan = read(files["historical_plan"])["plan"]
    require(retrieval["native_ranking"] == historical == terminal["result"]
            and terminal["output_sha256"] == digest(historical) and terminal["status"] == "SUCCEEDED"
            and terminal["release"]["verified"] and terminal["release"]["cuda_released"]
            and terminal["operation_sha256"] == plan["operation_sha256"] == historical["operation_sha256"]
            and stage["rankings_sha256"] == digest(retrieval)
            and historical["query"]["text"] == query["text"]
            and text_digest(query["text"]) == query["text_sha256"]
            and historical["candidate_count"] == 1671 and historical["exhaustive"], "Referencia CT2L E3 divergente")
    release = read(files["historical_release"])
    require(release["terminal_sha256"] == digest(terminal) and release["cgroup_state"] == "removed",
            "Recibo StageLease de referencia divergente")
    return query, historical


def gallery_inputs(files, historical, *, deep_validate):
    profile = ExpansionProfile(ROOT, files["profile"], historical["profile_sha256"])
    require(profile.area["catalog_identity"] == historical["catalog_identity"], "Identidad de galería divergente")
    matrix, ids, cells, lineage, integrity = load_joint_gallery(
        profile.catalog.parent.parent, None, None, manifests=profile.manifests, deep_validate=deep_validate)
    require(lineage == historical["region_manifests"] and all(
        row["region"] == cells[row["candidate_id"]][1]
        and (row["latitude"], row["longitude"]) == (cells[row["candidate_id"]][0].latitude,
                                                    cells[row["candidate_id"]][0].longitude)
        for row in historical["ranking"]), "Manifiestos o celdas históricas divergentes")
    return profile, matrix, ids, lineage, integrity


def tokenize(clip, query):
    tokens = clip.tokenize(query["text"], context_length=300, truncate=True)
    used = query["accumulated"]["positions"]
    ids = tokens[0].tolist()
    require(tokens.shape == (1, 300) and digest(ids[:used]) == query["effective_token_ids_sha256"]
            and not any(ids[used:]), "Tokenizer o posiciones históricas divergentes")
    return tokens, {"used_positions": used, "context_positions": tokens.shape[1],
                    "effective_ids_sha256": digest(ids[:used]), "padded_ids_sha256": digest(ids)}


def checked_resources(files, historical):
    runtime = load_pinned_runtime(files["historical_loader"])
    require(historical["text_loader"] == {"id": "direct_mmap_text", "sha256": checksum(files["historical_loader"])},
            "Cargador histórico divergente")
    cvg = files["cvg_utils"].parent
    revision = subprocess.check_output(["/usr/bin/git", "-C", str(cvg), "rev-parse", "HEAD"], text=True).strip()
    require(revision == runtime.EXPECTED_CVG_TEXT_COMMIT, "Revisión CVG-Text divergente")
    utils_sha = checksum(files["cvg_utils"])
    require(utils_sha == read(files["historical_plan"])["plan"]["files"]["utils"], "Código CVG-Text divergente")
    config = runtime.ModelConfig(files["checkpoint"], files["clip_weights"], cvg, utils_sha,
                                 device="cuda:0", loader="direct_mmap_text")
    runtime._require_file(config.checkpoint, runtime.EXPECTED_CHECKPOINT_NAME, runtime.EXPECTED_CHECKPOINT_SIZE,
                          runtime.EXPECTED_CHECKPOINT_SHA256)
    runtime._require_file(config.clip_weights, runtime.EXPECTED_CLIP_WEIGHTS_NAME, runtime.EXPECTED_CLIP_WEIGHTS_SIZE,
                          runtime.EXPECTED_CLIP_WEIGHTS_SHA256)
    return runtime, config, revision


def offline(files, destination):
    import numpy as np

    torch, clip, facts = runtime_profile(files, full=True)
    query, historical = read_reference(files)
    profile, matrix, ids, lineage, integrity = gallery_inputs(files, historical, deep_validate=True)
    _, tokens = tokenize(clip, query)
    _, config, revision = checked_resources(files, historical)
    audited = read(files["geometry_audit"])
    require(audited["region_lineage"] == lineage and all(
        audited["regions"][key]["size_counts"] == {"50": count, "25": 0, "other": 0}
        and audited["regions"][key]["invalid"] == audited["regions"][key]["beyond_projected_bbox"] == 0
        for key, count in (("centro", 1120), ("retiro", 551))), "Auditoría geométrica previa divergente")
    for row in profile.manifests.values():
        manifest = read(row["f1"])
        require(all(cell["cell_geometry"] == profile.cells[cell["candidate_id"]] for cell in manifest["candidates"]),
                "El mapa y el catálogo regional tienen geometrías divergentes")
    estimate = recover_reference(matrix, ids, historical["ranking"])
    # Control del comparador con entradas archivadas, sin ejecutar el modelo.
    control = compare(historical["ranking"], historical["ranking"], ids, estimate, estimate["vector"], CRITERIA)
    changed = [dict(row) for row in historical["ranking"]]
    changed[0]["cosine_similarity"] += 1e-4
    negative = compare(historical["ranking"], changed, ids, estimate, estimate["vector"], CRITERIA)
    require(control["status"] == "EQUIVALENT" and control["scores"]["exact_fp32"] and negative["status"] == "DIVERGENT",
            "El comparador no supera su control positivo y negativo")
    require(not torch.cuda.is_initialized(), "La preparación offline inicializó CUDA")
    publish(destination, {"status": "CPU_OFFLINE_PASS", "runtime": facts, "tokenizer": tokens,
                          "text_sha256": query["text_sha256"], "query_id": historical["query_id"],
                          "reference_estimate": estimate, "gallery": integrity, "region_lineage": lineage,
                          "logical_catalog_sha256": checksum(profile.catalog), "candidate_order_sha256": digest(list(ids)),
                          "embedding_matrix_sha256": hashlib.sha256(np.ascontiguousarray(matrix).tobytes()).hexdigest(),
                          "geometry_audit_sha256": checksum(files["geometry_audit"]), "cvg_revision": revision,
                          "checkpoint": str(config.checkpoint), "clip_weights": str(config.clip_weights),
                          "controls": {"reference_against_itself": control["status"], "perturb_one_score": negative["status"]},
                          "model_loads": 0, "inferences": 0, "downloads": 0})


def execute(scope_path, expected_sha, gate):
    started = perf_counter()
    scope = read(scope_path)
    identity = read(gate)
    run_root = scope_path.parent
    owner = read(Path(scope["lease_root"]) / "owner.json")
    lease_execution = read(Path(scope["lease_root"]) / f"{identity['operation_sha256']}.execution.json")
    authorization = read(run_root / "operator-approval.json")
    require(checksum(scope_path) == expected_sha == authorization["scope_sha256"]
            and authorization["authorized_launches"] == 1 and owner["component"] == "crosstext2loc" and owner["mode"] == "real"
            and scope["criteria"] == CRITERIA and owner["operation_id"] == scope["expected"]["operation_id"]
            and owner["operation_sha256"] == identity["operation_sha256"] == digest(scope["expected"])
            and lease_execution == {"lease_id": owner["lease_id"], "execution_id": identity["invocation_id"],
                                   "cgroup_path": identity["cgroup_path"]}
            and identity["pid"] == os.getpid() and identity["invocation_id"] == os.environ.get("INVOCATION_ID")
            and Path("/proc/self/cgroup").read_text().strip() == "0::" + identity["cgroup_path"],
            "Worker CUDA sin autorización, StageLease o identidad DQ56 propios")
    files = {name: Path(asset["path"]) for name, asset in scope["files"].items()}
    torch, clip, facts = runtime_profile(files, full=True)
    query, historical = read_reference(files)
    _, matrix, ids, _, _ = gallery_inputs(files, historical, deep_validate=False)
    proof = read(files["offline"])
    require(proof["candidate_order_sha256"] == digest(list(ids))
            and proof["embedding_matrix_sha256"] == hashlib.sha256(matrix.tobytes()).hexdigest(),
            "La galería cargada no reproduce el recibo offline")
    gallery_ready = perf_counter()
    tokens, tokenizer = tokenize(clip, query)
    tokenized = perf_counter()
    runtime, config, _ = checked_resources(files, historical)
    resources_ready = perf_counter()
    torch.cuda.init()
    device = torch.cuda.get_device_name(0)
    capability = torch.cuda.get_device_capability(0)
    require(torch.cuda.device_count() == 1 and "GB10" in device and capability == (12, 1), "Dispositivo efectivo distinto de GB10")
    torch.set_float32_matmul_precision("highest")
    torch.backends.cudnn.allow_tf32 = False
    require(not torch.backends.cuda.matmul.allow_tf32, "TF32 activo en el perfil FP32")
    cuda_ready = perf_counter()
    phases = {}
    # La identidad CLIP se verifica desde la rueda y su contenido. El cargador
    # histórico directo conserva su código y opera sobre el checkpoint original.
    model, _, _ = runtime._load_checkpoint_direct(config, torch, clip, lambda phase: phases.update({phase: perf_counter()}))
    model_ready = perf_counter()
    output = run_root / "execution"
    try:
        with torch.inference_mode():
            feature = model.encode_text(tokens.to("cuda:0"))
            require(feature.device.type == "cuda" and feature.dtype == torch.float32, "Salida del encoder ajena al perfil FP32 CUDA")
            raw = feature.cpu().numpy()[0]
            del feature
        text_ready = perf_counter()
        vector = normalize_l2(raw, label="embedding textual")
        ranked = exhaustive_rank(matrix, ids, vector, len(ids))
        ranking_vector = normalize_l2(vector, label="embedding textual")
        ranking_ready = perf_counter()
        rows = [{"candidate_id": key, "rank": rank, "cosine_similarity": score}
                for rank, (key, score) in enumerate(ranked, 1)]
        comparison = compare(historical["ranking"], rows, ids, proof["reference_estimate"], ranking_vector, scope["criteria"])
        comparison_ready = perf_counter()
        raw_norm = float(import_module("numpy").linalg.norm(raw))
    finally:
        del model
        torch.cuda.synchronize()
        torch.cuda.empty_cache()
    released = perf_counter()
    output.mkdir(mode=0o700)
    publish(output / "equivalence.json", comparison)
    publish(output / "ranking.json", {"rows": rows, "text_embedding": vector.tolist(), "raw_l2_norm": raw_norm,
                                       "ranking_text_embedding": ranking_vector.tolist(),
                                       "tokenizer": tokenizer, "text_sha256": query["text_sha256"]})
    persisted = perf_counter()
    publish(output / "receipt.json", {"scope_sha256": expected_sha, "identity": identity,
            "status": comparison["status"], "device": device, "capability": capability, "dtype": "float32",
            "tf32": False, "cuda_build": facts["cuda_build"], "model_loads": 1, "inferences": 1, "retries": 0,
            "scores_sha256": checksum(output / "ranking.json"), "comparison_sha256": checksum(output / "equivalence.json"),
            "timings_seconds": {"runtime_and_gallery": gallery_ready - started, "tokenizer": tokenized - gallery_ready,
                "resource_verification": resources_ready - tokenized, "cuda_initialization": cuda_ready - resources_ready,
                "checkpoint_load_and_text_transfer": model_ready - cuda_ready,
                "input_transfer_encode_and_output_transfer": text_ready - model_ready, "normalization_and_ranking": ranking_ready - text_ready,
                "comparison": comparison_ready - ranking_ready, "release": released - comparison_ready,
                "persistence": persisted - released}, "checkpoint_phase_seconds": {
                    k: v - cuda_ready for k, v in phases.items()}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--offline", type=Path)
    mode.add_argument("--armed-gate", type=Path)
    args = parser.parse_args()
    require(checksum(args.scope) == args.sha256, "Huella del documento de alcance divergente")
    if args.offline:
        offline({name: Path(asset["path"]) for name, asset in read(args.scope)["files"].items()}, args.offline)
    else:
        execute(args.scope, args.sha256, args.armed_gate)
