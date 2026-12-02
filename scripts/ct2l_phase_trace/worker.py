#!/usr/bin/env python3
"""One GB10 worker with phase markers and the sealed CT2L scientific path."""

import argparse
from contextlib import contextmanager, ExitStack
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.ct2l_phase_trace.journal import TRACE_FILE, Trace


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def authorize(scope_path, seal, gate):
    require(sha(scope_path) == seal and gate == scope_path.parent / "dq56-control/armed",
            "Alcance o gate divergente")
    scope = read(scope_path)
    identity = read(gate)
    authorization = read(scope_path.parent / "operator-approval.json")
    lease_root = Path(scope["lease_root"])
    owner = read(lease_root / "owner.json")
    op_hash = identity["operation_sha256"]
    durable = read(lease_root / f"{op_hash}.execution.json")
    require(scope["contract"] == "ct2l-independent-equivalence-traced-scope/v1"
            and authorization["scope_sha256"] == seal and authorization["authorized_launches"] == 1
            and owner["operation_id"] == scope["expected"]["operation_id"]
            and owner["operation_sha256"] == op_hash and owner["component"] == "crosstext2loc" and owner["mode"] == "real"
            and durable == {"lease_id": owner["lease_id"], "execution_id": identity["invocation_id"],
                            "cgroup_path": identity["cgroup_path"]}
            and identity["pid"] == os.getpid() and identity["invocation_id"] == os.environ.get("INVOCATION_ID")
            and Path("/proc/self/cgroup").read_text().strip() == "0::" + identity["cgroup_path"],
            "Worker CUDA sin autorización, StageLease o identidad DQ56 propios")
    return scope, identity


@contextmanager
def mark_calls(module, attribute, trace, phase, **detail):
    original = getattr(module, attribute)

    def marked(*args, **kwargs):
        event_detail = {"module": args[0]} if attribute == "import_module" else detail
        with trace.phase(phase, **event_detail):
            return original(*args, **kwargs)

    setattr(module, attribute, marked)
    try:
        yield
    finally:
        setattr(module, attribute, original)


def ranked_cosines(matrix, ids, vector, trace):
    """The F4 exhaustive inner loop with markers around the sealed operations."""
    import numpy as np
    from src.tfg_phase0.f4_retrieval import F4ValidationError, normalize_l2

    with trace.phase("ranking_gallery_validation"):
        matrix = np.asarray(matrix)
        if matrix.ndim != 2 or matrix.shape != (len(ids), 768):
            raise F4ValidationError("matriz e IDs de galería incompatibles")
        if not ids or len(set(ids)) != len(ids):
            raise F4ValidationError("candidate_ids vacíos o duplicados")
        if not np.isfinite(matrix).all():
            raise F4ValidationError("matriz contiene valores no finitos")
        norms = np.linalg.norm(matrix, axis=1)
        if np.any(norms == 0) or not np.allclose(norms, 1.0, rtol=1e-5, atol=1e-6):
            raise F4ValidationError("matriz no está normalizada L2")
    with trace.phase("l2_normalization", target="ranking"):
        query = normalize_l2(vector, label="embedding textual")
    with trace.phase("cosine_scoring"):
        scores = np.asarray(matrix, dtype=np.float32) @ query
        if not np.isfinite(scores).all():
            raise F4ValidationError("scores no finitos")
    with trace.phase("ranking_sort"):
        order = sorted(range(len(ids)), key=lambda index: (-float(scores[index]), ids[index]))
        ranked = [(ids[index], float(scores[index])) for index in order]
    return ranked, query


def direct_load(runtime, config, torch, clip, trace):
    with trace.phase("model_load"), ExitStack() as subdivision:
        def transition(phase):
            subdivision.close()
            subdivision.enter_context(trace.phase(phase))

        return runtime._load_checkpoint_direct(config, torch, clip, transition)[0]


def encode(model, tokens, torch, trace):
    with torch.inference_mode():
        with trace.phase("input_transfer"):
            device_tokens = tokens.to("cuda:0")
        encoding_start = torch.cuda.Event(enable_timing=True)
        encoding_end = torch.cuda.Event(enable_timing=True)
        with trace.phase("text_encoding"):
            encoding_start.record()
            feature = model.encode_text(device_tokens)
            encoding_end.record()
            require(feature.device.type == "cuda" and feature.dtype == torch.float32,
                    "Salida del encoder ajena al perfil FP32 CUDA")
        with trace.phase("output_transfer"):
            raw = feature.cpu().numpy()[0]
        return raw, encoding_start.elapsed_time(encoding_end)


def run_worker(scope_path, seal, gate):
    scope, identity = authorize(scope_path, seal, gate)
    with Trace(gate.parent / TRACE_FILE, scope_sha256=seal, operation_sha256=identity["operation_sha256"], pid=os.getpid()) as trace:
        with trace.phase("worker_start"):
            with trace.phase("dependencies_import", module="ct2l_independent_worker"):
                from scripts import ct2l_independent_worker as legacy

            require(scope["criteria"] == legacy.CRITERIA and identity["operation_sha256"] == legacy.digest(scope["expected"]),
                    "Contrato científico u operación divergente")
            files = {name: Path(asset["path"]) for name, asset in scope["files"].items()}
        with trace.phase("environment_verification"), mark_calls(legacy, "import_module", trace, "dependencies_import"):
            torch, clip, facts = legacy.runtime_profile(files, full=True)
        with trace.phase("reference_verification"):
            query, historical = legacy.read_reference(files)
        with trace.phase("embeddings_load"):
            _, matrix, ids, _, _ = legacy.gallery_inputs(files, historical, deep_validate=False)
            proof = read(files["offline"])
            require(proof["candidate_order_sha256"] == legacy.digest(list(ids))
                    and proof["embedding_matrix_sha256"] == hashlib.sha256(matrix.tobytes()).hexdigest(),
                    "La galería cargada no reproduce el recibo offline")
        simple = import_module("clip.simple_tokenizer")
        with trace.phase("tokenization"), ExitStack() as cleaning:
            for name in ("basic_clean", "whitespace_clean"):
                cleaning.enter_context(mark_calls(simple, name, trace, "text_preprocessing", function=name))
            tokens, tokenizer = legacy.tokenize(clip, query)
        with trace.phase("checkpoint_verification"):
            runtime, config, _ = legacy.checked_resources(files, historical)
        with trace.phase("cuda_initialization"):
            torch.cuda.init()
        model = None
        try:
            with trace.phase("device_identification"):
                device = torch.cuda.get_device_name(0)
                capability = torch.cuda.get_device_capability(0)
                require(torch.cuda.device_count() == 1 and "GB10" in device and capability == (12, 1),
                        "Dispositivo efectivo distinto de GB10")
                torch.set_float32_matmul_precision("highest")
                torch.backends.cudnn.allow_tf32 = False
                require(not torch.backends.cuda.matmul.allow_tf32, "TF32 activo en el perfil FP32")
            model = direct_load(runtime, config, torch, clip, trace)
            raw, encoding_device_ms = encode(model, tokens, torch, trace)
            with trace.phase("l2_normalization", target="encoder"):
                vector = legacy.normalize_l2(raw, label="embedding textual")
            ranked, ranking_vector = ranked_cosines(matrix, ids, vector, trace)
            rows = [{"candidate_id": key, "rank": rank, "cosine_similarity": score}
                    for rank, (key, score) in enumerate(ranked, 1)]
            with trace.phase("equivalence_comparison"):
                comparison = legacy.compare(historical["ranking"], rows, ids, proof["reference_estimate"], ranking_vector,
                                            scope["criteria"])
                np = import_module("numpy")
                raw_norm = float(np.linalg.norm(raw))
                vector_ref = {"dtype": "float32", "shape": list(ranking_vector.shape),
                              "l2_norm": float(np.linalg.norm(ranking_vector.astype(np.float64))),
                              "sha256_fp32_le": hashlib.sha256(ranking_vector.tobytes()).hexdigest()}
        finally:
            with trace.phase("cuda_release"):
                del model
                torch.cuda.synchronize()
                peaks = {"allocated_bytes": torch.cuda.max_memory_allocated(), "reserved_bytes": torch.cuda.max_memory_reserved()}
                torch.cuda.empty_cache()

        stage = scope_path.parent / "execution-staging"
        output = scope_path.parent / "execution"
        with trace.phase("persistence"):
            stage.mkdir(mode=0o700)
            legacy.publish(stage / "equivalence.json", comparison)
            legacy.publish(stage / "ranking.json", {"rows": rows, "text_embedding": vector.tolist(), "raw_l2_norm": raw_norm,
                                                    "ranking_text_embedding": ranking_vector.tolist(), "text_embedding_identity": vector_ref,
                                                    "tokenizer": tokenizer, "text_sha256": query["text_sha256"]})
            legacy.publish(stage / "receipt.json", {"scope_sha256": seal, "identity": identity, "status": comparison["status"],
                           "device": device, "capability": capability, "dtype": "float32", "tf32": False,
                           "cuda_build": facts["cuda_build"], "runtime_pre_cuda": facts, "cuda_allocator_peaks": peaks,
                           "text_encoding_cuda_ms": encoding_device_ms,
                           "model_loads": 1, "inferences": 1, "retries": 0, "text_embedding_identity": vector_ref,
                           "scores_sha256": sha(stage / "ranking.json"), "comparison_sha256": sha(stage / "equivalence.json")})
        with trace.phase("publication"):
            require(not output.exists(), "Salida CT2L ya existente")
            stage.rename(output)
        with trace.phase("worker_close"):
            os.fdatasync(trace.fd)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--armed-gate", type=Path, required=True)
    args = parser.parse_args()
    run_worker(args.scope.resolve(strict=True), args.sha256, args.armed_gate.resolve(strict=True))
