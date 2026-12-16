#!/usr/bin/env python3
"""Ejecuta el contraste CPU de CrossText2Loc dentro del supervisor DQ56."""

import argparse
from dataclasses import replace
import hashlib
from importlib import import_module
import os
from pathlib import Path
import sys
from time import perf_counter


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.ct2l_independent_worker import (
    CRITERIA, checked_resources, checksum, compare, digest, exhaustive_rank, gallery_inputs,
    normalize_l2, offline, publish, read, read_reference, require, runtime_profile, tokenize,
)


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
            "Worker CT2L sin autorización, StageLease o identidad DQ56 propios")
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
    profile = scope["device"]
    require(profile["name"] == "CPU" and profile["precision"] == "FP32" and profile["tf32"] is False
            and scope["expected"]["device"] == "cpu", "Perfil CPU divergente")
    runtime, original_config, _ = checked_resources(files, historical)
    config = replace(original_config, device="cpu")
    resources_ready = perf_counter()
    torch.set_float32_matmul_precision("highest")
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "" and not torch.cuda.is_initialized(),
            "CPU requiere CUDA oculta y sin inicializar")
    torch.set_num_threads(profile["threads"])
    cpu_ready = perf_counter()
    phases = {}
    # La identidad CLIP se verifica desde la rueda y su contenido. El cargador
    # histórico directo conserva su código y opera sobre el checkpoint original.
    model, _, _ = runtime._load_checkpoint_direct(config, torch, clip, lambda phase: phases.update({phase: perf_counter()}))
    model_ready = perf_counter()
    output = run_root / "execution"
    try:
        with torch.inference_mode():
            feature = model.encode_text(tokens)
            require(feature.device.type == "cpu" and feature.dtype == torch.float32,
                    "Salida del encoder ajena al perfil FP32 sellado")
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
    require(not torch.cuda.is_initialized(), "La inferencia CPU inicializó CUDA")
    released = perf_counter()
    output.mkdir(mode=0o700)
    publish(output / "equivalence.json", comparison)
    publish(output / "ranking.json", {"rows": rows, "text_embedding": vector.tolist(), "raw_l2_norm": raw_norm,
                                       "ranking_text_embedding": ranking_vector.tolist(),
                                       "tokenizer": tokenizer, "text_sha256": query["text_sha256"]})
    persisted = perf_counter()
    publish(output / "receipt.json", {"scope_sha256": expected_sha, "identity": identity,
            "status": comparison["status"], "device": "CPU", "capability": None,
            "cuda_initialized": False, "threads": torch.get_num_threads(), "dtype": "float32",
            "tf32": False, "cuda_build": facts["cuda_build"], "model_loads": 1, "inferences": 1, "retries": 0,
            "scores_sha256": checksum(output / "ranking.json"), "comparison_sha256": checksum(output / "equivalence.json"),
            "timings_seconds": {"runtime_and_gallery": gallery_ready - started, "tokenizer": tokenized - gallery_ready,
                "resource_verification": resources_ready - tokenized, "cpu_configuration": cpu_ready - resources_ready,
                "checkpoint_load_and_text_transfer": model_ready - cpu_ready,
                "input_transfer_encode_and_output_transfer": text_ready - model_ready, "normalization_and_ranking": ranking_ready - text_ready,
                "comparison": comparison_ready - ranking_ready, "release": released - comparison_ready,
                "persistence": persisted - released}, "checkpoint_phase_seconds": {
                    k: v - cpu_ready for k, v in phases.items()}})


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
