#!/usr/bin/env python3
"""Ejecutor Qwen3-VL V4 posterior a CT2L, sin GT ni scores en prompts."""

from __future__ import annotations

import argparse
from contextlib import ExitStack, nullcontext
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import resource
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.tfg_phase0.visual_reranking import canonical_bytes, parse_verdict_only, verdict_only_prompt, verdict_only_schema
from src.tfg_phase0.visual_verifier import SUPPORTED_LOCAL_MODELS
from src.tfg_phase0.append_jsonl_checkpoint import PlannedJob, finalize_json_atomic, run_resumable


MODEL_FILES = {
    "qwen3-vl-2b": {"model.safetensors": (4255140312, "7de1838c87a5349b016c26a1c3f7d2bc400a3d485f95ef39a7059ffd734977a0")},
    "qwen3-vl-8b": {
        "model-00001-of-00004.safetensors": (4902275944, "d5d0aef0eb170fc7453a296c43c0849a56f510555d3588e4fd662bb35490aefa"),
        "model-00002-of-00004.safetensors": (4915962496, "8be88fb5501e4d5719a6d4cc212e6a13480330e74f3e8c77daa1a68f199106b5"),
        "model-00003-of-00004.safetensors": (4999831048, "83de00eafe6e0d57ccd009dbcf71c9974d74df2f016c27afb7e95aafd16b2192"),
        "model-00004-of-00004.safetensors": (2716270024, "0a88b98e9f96270973f567e6a2c103ede6ccdf915ca3075e21c755604d0377a5"),
    },
}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(8 * 1024 * 1024):
            value.update(chunk)
    return value.hexdigest()

V4_MODELING_UTILS_SHA256 = "5a01834350dedc53fbf56b01055441837bde7c5d79543b38765627cc64205231"


def load_vlm_without_warmup(loader, modeling_utils, mark):
    """Omite únicamente la reserva anticipada del allocator en el cargador sellado."""
    if digest(Path(modeling_utils.__file__)) != V4_MODELING_UTILS_SHA256:
        raise ValueError("Transformers fuera del perfil de carga visual verificado")
    original = modeling_utils.caching_allocator_warmup
    intercepted = False

    def skip(model, expanded_device_map, hf_quantizer):
        nonlocal intercepted
        if (intercepted or type(model).__name__ != "Qwen3VLForConditionalGeneration"
                or hf_quantizer is not None or not expanded_device_map
                or set(map(str, expanded_device_map.values())) - {"cuda", "cuda:0", "0"}):
            raise ValueError("Mapa de materialización visual fuera del perfil CUDA BF16")
        intercepted = True
        mark("allocator_warmup_skipped", parameters=len(expanded_device_map))

    modeling_utils.caching_allocator_warmup = skip
    try:
        model = loader()
    finally:
        modeling_utils.caching_allocator_warmup = original
    if not intercepted:
        raise ValueError("El cargador visual no llamó al warmup verificado")
    return model

def main(argv=None, *, ats_loader=None, ats_reuse_model=False, ats_processing_loader=None) -> int:
    parser = argparse.ArgumentParser(description="Ejecutor VLM V4 genérico posterior a CT2L, sin GT.")
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--reviewed-claims", type=Path, required=True)
    parser.add_argument("--model-key", choices=sorted(MODEL_FILES), required=True)
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--progress-every", type=int, default=25)
    parser.add_argument("--checkpoint-runtime", type=Path,
                        help="Runtime CPU con el lector RWF_DONTCACHE y la telemetría de fases")
    parser.add_argument("--cpu-processor-first", action="store_true",
                        help="Para OCR supervisado, prepara el procesador antes del modelo y de CUDA")
    parser.add_argument("--skip-allocator-warmup", action="store_true",
                        help="Omite la reserva anticipada para el cargador CUDA BF16 sellado")
    parser.add_argument("--cpu-bf16", action="store_true",
                        help="Perfil OCR provisional en CPU BF16 con mmap y carga secuencial")
    parser.add_argument("--quality-policy", type=Path,
                        help="Evalúa la calidad técnica de la única foto sellada")
    parser.add_argument("--reuse-vision-features", action="store_true",
                        help="Perfil experimental CPU que reutiliza la codificación de una foto entre claims")
    parser.add_argument("--gate-and-claims", action="store_true",
                        help="Ejecuta el gate y sus claims admitidos en un solo worker CPU")
    parser.add_argument("--vision-cache-source", type=Path,
                        default=ROOT / "src/tfg_phase0/qwen_visual_feature_cache.py")
    args = parser.parse_args(argv)
    ats = ats_loader is not None
    if ats and (args.cpu_bf16 or args.skip_allocator_warmup or not args.cpu_processor_first
                or args.model_key != "qwen3-vl-8b" or not args.gate_and_claims or args.checkpoint is not None):
        parser.error("ATS requiere el worker conjunto supervisado Qwen3-VL-8B")
    if args.skip_allocator_warmup and (not args.cpu_processor_first or args.model_key != "qwen3-vl-8b"):
        parser.error("--skip-allocator-warmup requiere OCR supervisado con Qwen3-VL-8B")
    if args.cpu_bf16 and (not args.cpu_processor_first or args.skip_allocator_warmup
                         or args.model_key != "qwen3-vl-8b" or args.checkpoint is not None):
        parser.error("--cpu-bf16 requiere OCR supervisado Qwen3-VL-8B y un checkpoint de ejecución propio")
    if args.cpu_processor_first and args.checkpoint_runtime is None:
        parser.error("--cpu-processor-first requiere telemetría supervisada")
    if args.quality_policy is not None and not (args.cpu_bf16 or ats):
        parser.error("--quality-policy requiere el perfil CPU supervisado")
    if args.gate_and_claims and not (args.quality_policy and args.reuse_vision_features):
        parser.error("--gate-and-claims requiere --quality-policy y --reuse-vision-features")
    if args.reuse_vision_features and (not (args.cpu_bf16 or ats) or (args.quality_policy and not args.gate_and_claims)):
        parser.error("--reuse-vision-features requiere claims bajo un perfil BF16 supervisado")
    device = "cpu" if args.cpu_bf16 else "cuda"
    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    assets_document = json.loads(args.assets.read_text(encoding="utf-8"))
    review = json.loads(args.reviewed_claims.read_text(encoding="utf-8"))
    config = SUPPORTED_LOCAL_MODELS[args.model_key]

    def mark(phase, **details):
        if args.checkpoint_runtime is None:
            return
        current = args.output.parent / "phase.json"
        temporary = current.with_suffix(".tmp")
        snapshot = json.dumps({"phase": phase, "details": details, "resources": phase_resources()})
        temporary.write_text(snapshot)
        os.replace(temporary, current)
        if args.cpu_processor_first:
            with current.with_name("phase-history.jsonl").open("a") as history:
                history.write(snapshot + "\n")

    if args.checkpoint_runtime is not None:
        import src.tfg_phase0 as phase0
        phase0.__path__.append(str(args.checkpoint_runtime / "src/tfg_phase0"))
        sys.path.insert(0, str(args.checkpoint_runtime))
        from scripts.run_dq_cpu_worker import BLOCK_BYTES, disable_process_thp, hash_checkpoint_file
        from scripts.qwen_snapshot_verification import phase_resources
        if args.cpu_bf16:
            if os.environ.get("CUDA_VISIBLE_DEVICES") != "" or os.environ.get("HF_DEACTIVATE_ASYNC_LOAD") != "1":
                raise ValueError("El perfil CPU requiere CUDA oculta y carga secuencial")
            disable_process_thp()
        if not ats:
            buffer = bytearray(BLOCK_BYTES)
            mark("checkpoint_verification_started", strategy="RWF_DONTCACHE", block_bytes=BLOCK_BYTES)
    for name, (size, sha256) in ({} if ats else MODEL_FILES[args.model_key]).items():
        path = args.model_path / name
        if path.stat().st_size != size:
            raise ValueError(f"tamaño inválido: {name}")
        if args.checkpoint_runtime is None:
            observed = digest(path)
        else:
            receipt = hash_checkpoint_file(path, size, buffer, dropbehind_required=True,
                                           observe_residency=args.cpu_bf16)
            observed = receipt["sha256"]
            mark("checkpoint_shard_verified", shard=name, verification=receipt)
        if observed != sha256:
            raise ValueError(f"peso inválido: {name}")
    if not ats:
        mark("checkpoint_verification_completed")
    if review.get("fixture_id") != fixture["fixture_id"] or review.get("review_status") != "complete":
        raise ValueError("claims revisados incompatibles")
    query_claims = {row["query_id"]: {claim["claim_id"]: claim for claim in row["claims"]["claims"]} for row in fixture.get("queries", [])}
    source = {claim["claim_id"]: claim for claim in fixture.get("claims", {}).get("claims", [])}
    if not source:
        source = {claim_id: claim for claims in query_claims.values() for claim_id, claim in claims.items()}
    seen = []
    approved = []
    approved_ids = set()
    for row in review["records"]:
        claim = row["claim"]
        if claim != source.get(claim["claim_id"]) or row["decision"] not in {"approved", "rejected"}:
            raise ValueError("decisión de claim inválida")
        seen.append(claim["claim_id"])
        if row["decision"] == "approved":
            approved.append(claim)
            approved_ids.add(claim["claim_id"])
    if len(seen) != len(set(seen)) or set(seen) != set(source):
        raise ValueError("revisión incompleta o duplicada")
    approved_by_query = {query_id: [claim for claim_id, claim in claims.items() if claim_id in approved_ids] for query_id, claims in query_claims.items()}
    assets = {row["image_id"]: row for row in assets_document["assets"] if row["status"] in {"downloaded", "reused"}}
    if args.reuse_vision_features and len(assets) != 1:
        raise ValueError("La reutilización exige una sola fotografía sellada")
    jobs = []
    for association in fixture["associations"]:
        asset = assets.get(association["image_id"])
        if asset is None:
            continue
        path = (args.assets.parent / asset["logical_path"]).resolve()
        if digest(path) != asset["sha256"]:
            raise ValueError("hash de imagen inválido")
        claims = approved_by_query[association["query_id"]] if query_claims else approved
        for claim in claims:
            policy = claim["requires_orientation"] and not association.get("orientation_comparable", False)
            prompt = None if policy else verdict_only_prompt(claim)
            key = (association.get("query_id"), association["candidate_id"], association["image_id"], claim["claim_id"])
            fingerprint = {"key": {"query_id": key[0], "candidate_id": key[1], "image_id": key[2], "claim_id": key[3]}, "sequence_id": association.get("sequence_id"), "orientation_comparable": association.get("orientation_comparable", False), "image_sha256": asset["sha256"], "claim_sha256": hashlib.sha256(canonical_bytes(claim)).hexdigest(), "execution_mode": "policy_unverifiable" if policy else "model", "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest() if prompt else None}
            jobs.append(PlannedJob(key, fingerprint, (association, claim, path, asset["sha256"], prompt), not policy))
    if args.gate_and_claims and (not jobs or len(jobs) > 4 or any(not job.requires_execution for job in jobs)):
        raise ValueError("El worker conjunto exige entre uno y cuatro claims ejecutables")
    mark("framework_import_started")
    import torch
    if args.cpu_bf16:
        from scripts.qwen_cpu_parallelism import PARALLELISM, apply_parallelism
        parallelism = apply_parallelism(torch, PARALLELISM)
        if torch.cuda.is_initialized():
            raise ValueError("CUDA inicializada en el perfil CPU")
    elif ats:
        from scripts.qwen_cpu_parallelism import PARALLELISM, apply_parallelism

        if ats_reuse_model:
            parallelism = {"intra_op": torch.get_num_threads(), "inter_op": torch.get_num_interop_threads()}
            if any(parallelism[key] != PARALLELISM[key] for key in parallelism):
                raise ValueError("Paralelismo divergente en la reutilización del modelo ATS")
        else:
            parallelism = apply_parallelism(torch, PARALLELISM)
    from PIL import Image
    from transformers import AutoProcessor
    if not args.cpu_processor_first:
        from transformers import Qwen3VLForConditionalGeneration
    import transformers.tokenization_utils as tokenization_utils
    if not hasattr(tokenization_utils, "PreTrainedTokenizerBase"):
        from transformers import PreTrainedTokenizerBase
        tokenization_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
    from lmformatenforcer import JsonSchemaParser
    from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn
    checkpoint_path = args.checkpoint or args.output.with_suffix(args.output.suffix + ".checkpoint.jsonl")
    generation = {"contract": "verdict_only_v4", "schema": verdict_only_schema(), "do_sample": False, "max_new_tokens": 24, "explanations_generated": False}
    protocol = {"ground_truth_used": False, "baseline_rank_sent_to_vlm": False, "scores_sent_to_vlm": False, "coordinates_sent_to_vlm": False, "reranking_performed": False}
    model_metadata = {"model_key": args.model_key, "model_id": config["model_id"], "revision": config["revision"], "files": {name: {"size_bytes": size, "sha256": sha256} for name, (size, sha256) in MODEL_FILES[args.model_key].items()}}
    provenance = {"final_contract_version": "visual-fixture-run-v4", "fixture_id": fixture["fixture_id"], "inputs": {"fixture_sha256": digest(args.fixture), "asset_manifest_sha256": digest(args.assets), "reviewed_claims_sha256": digest(args.reviewed_claims)}, "model": model_metadata, "generation": generation, "protocol": protocol, "software": {"runner_sha256": digest(Path(__file__)), "visual_reranking_sha256": digest(ROOT / "src/tfg_phase0/visual_reranking.py"), "python": sys.version.split()[0], "torch": torch.__version__}}
    if args.cpu_bf16 or ats:
        import transformers
        execution_profile = {
            "device": device, "dtype": "bfloat16", "attention": "sdpa",
            "loader": "ats_dlpack_read_only" if ats else "safetensors_mmap_sequential",
            "parallelism": parallelism,
            "transformers": transformers.__version__, "torch": torch.__version__,
        }
        if args.reuse_vision_features:
            execution_profile["vision_feature_reuse"] = digest(args.vision_cache_source)
        provenance["software"]["execution_profile"] = execution_profile
    mark("framework_import_completed", torch_threads=torch.get_num_threads(),
         torch_interop_threads=torch.get_num_interop_threads())
    if not args.cpu_processor_first:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    load_start = time.perf_counter()
    mark("processor_loading", cuda_initialized=torch.cuda.is_initialized())
    if ats_processing_loader is None:
        processor = AutoProcessor.from_pretrained(args.model_path, local_files_only=True)
        grammar_tokenizer = processor.tokenizer
    else:
        processor, grammar_tokenizer = ats_processing_loader(args.model_path)
    mark("processor_ready", elapsed_seconds=time.perf_counter() - load_start,
         cuda_initialized=torch.cuda.is_initialized())
    if args.cpu_processor_first:
        mark("model_import_started")
        from transformers import Qwen3VLForConditionalGeneration
    if args.cpu_processor_first and not (args.cpu_bf16 or ats):
        mark("cuda_initialization_started", cuda_initialized=torch.cuda.is_initialized())
        torch.cuda.reset_peak_memory_stats()
        mark("cuda_initialization_completed", cuda_initialized=torch.cuda.is_initialized())
    mark("model_loading", device=device, dtype="bfloat16", attention="sdpa")
    def load_model():
        load_options = {"use_safetensors": True, "disable_mmap": False} if args.cpu_bf16 else {}
        return Qwen3VLForConditionalGeneration.from_pretrained(
            args.model_path, local_files_only=True, dtype=torch.bfloat16,
            device_map=device, attn_implementation="sdpa", **load_options)

    if ats:
        model = ats_loader(torch, args.model_path, MODEL_FILES[args.model_key], mark)
    elif args.skip_allocator_warmup:
        from transformers import modeling_utils
        model = load_vlm_without_warmup(load_model, modeling_utils, mark)
    else:
        model = load_model()
    if args.skip_allocator_warmup or args.cpu_bf16 or ats:
        if any(parameter.device.type != device or
               (parameter.is_floating_point() and parameter.dtype != torch.bfloat16)
               for parameter in model.parameters()):
            raise ValueError(f"La materialización visual no conservó {device} BF16")
    model.eval()
    load_seconds = time.perf_counter() - load_start
    cuda_memory = {} if args.cpu_bf16 else dict(cuda_allocated_bytes=torch.cuda.memory_allocated(),
                                                cuda_reserved_bytes=torch.cuda.memory_reserved())
    mark("model_loaded", elapsed_seconds=load_seconds, **cuda_memory)

    vision_scope = nullcontext()
    if args.reuse_vision_features:
        spec = spec_from_file_location("qwen_visual_feature_cache", args.vision_cache_source)
        cache_module = module_from_spec(spec)
        spec.loader.exec_module(cache_module)
        asset, = assets.values()
        with Image.open(args.assets.parent / asset["logical_path"]) as image:
            width, height = image.size
        identity = {
            "photo_sha256": asset["sha256"], "model": model_metadata,
            "processor_class": type(processor).__name__,
            "image_processor_sha256": hashlib.sha256(processor.image_processor.to_json_string().encode()).hexdigest(),
            "processor_files": {path.name: digest(path) for path in sorted(args.model_path.iterdir())
                                if path.suffix in (".json", ".txt")},
            "source_resolution": [width, height], "transform": "rgb-convert-no-exif-transpose",
            "execution_profile": execution_profile,
        }
        vision_scope = cache_module.reuse_qwen3_vl_image_features(model.model, identity=identity, device=device)

    def prepare_inputs(image, prompt):
        messages = [{"role": "user", "content": [
            {"type": "image", "image": image}, {"type": "text", "text": prompt},
        ]}]
        return processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                             return_dict=True, return_tensors="pt").to(model.device)

    def run_quality():
        from lmformatenforcer import RegexParser
        from src.tfg_phase0.visual_quality_gate import (
            ManifestAssetResolver, quality_generation_pattern, quality_prompt, refresh_run_id,
            run_quality_replacement, validate_generated_quality,
        )

        if len(fixture["associations"]) != 1 or len(assets) != 1:
            raise ValueError("El smoke de calidad exige una única fotografía")
        association, = fixture["associations"]
        policy = json.loads(args.quality_policy.read_bytes())
        metadata = policy["quality_model"]
        if (metadata["model_id"] != config["model_id"] or metadata["revision"] != config["revision"]
                or metadata["weight_sha256"] != [digest for _, digest in MODEL_FILES[args.model_key].values()]
                or (metadata["dtype"], metadata["attention"]) != ("bfloat16", "sdpa")
                or metadata["generation"] != {"do_sample": False, "max_new_tokens": 48, "batch_size": 1}):
            raise ValueError("Identidad del verificador de calidad divergente")
        quality_prefix = build_transformers_prefix_allowed_tokens_fn(
            grammar_tokenizer, RegexParser(quality_generation_pattern()))
        native_quality = None
        quality_generation = None

        class QualityVerifier:
            @property
            def metadata(self):
                return metadata

            def evaluate(self, *, image_path):
                nonlocal native_quality, quality_generation
                mark("quality_input_preparation")
                if shared_image is None:
                    with Image.open(image_path) as original, original.convert("RGB") as image:
                        inputs = prepare_inputs(image, quality_prompt())
                else:
                    inputs = prepare_inputs(shared_image, quality_prompt())
                mark("quality_generate_started", input_tokens=inputs.input_ids.shape[1])
                generation_started = time.perf_counter()
                with torch.inference_mode():
                    generated = model.generate(**inputs, max_new_tokens=metadata["generation"]["max_new_tokens"],
                                               do_sample=False, prefix_allowed_tokens_fn=quality_prefix)
                if ats:
                    torch.cuda.synchronize()
                generation_seconds = time.perf_counter() - generation_started
                completion = generated[0, inputs.input_ids.shape[1]:].tolist()
                eos_reached = bool(completion and completion[-1] == processor.tokenizer.eos_token_id)
                native_quality = processor.tokenizer.decode(
                    completion, skip_special_tokens=True, clean_up_tokenization_spaces=False)
                quality_generation = {"output_tokens": len(completion), "eos_reached": eos_reached}
                if ats:
                    quality_generation["generation_seconds"] = generation_seconds
                mark("quality_generate_finished", **quality_generation)
                validate_generated_quality(native_quality, eos_reached=eos_reached)
                return native_quality

        quality_result = run_quality_replacement(
            reserves=[{**association, "reserve_index": 0}], claims_by_candidate={}, policy=policy,
            resolver=ManifestAssetResolver(assets, root=args.assets.parent), quality_verifier=QualityVerifier(),
        )
        quality_result["resources"].update(
            native_quality_output=native_quality, quality_generation=quality_generation,
            model_load_seconds=load_seconds,
            execution_profile=execution_profile, peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
            cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated() if ats else 0,
            cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved() if ats else 0,
        )
        quality_result["run_id"] = refresh_run_id(quality_result)
        return quality_result

    shared_image = None
    if args.quality_policy is not None and not args.gate_and_claims:
        quality_result = run_quality()
        del model
        if torch.cuda.is_initialized():
            raise ValueError("CUDA inicializada durante la ejecución CPU")
        mark("worker_references_dropped")
        finalize_json_atomic(output_path=args.output, document=quality_result)
        print(json.dumps(quality_result["summary"], sort_keys=True))
        return 0

    prefix = build_transformers_prefix_allowed_tokens_fn(grammar_tokenizer, JsonSchemaParser(verdict_only_schema()))
    started = time.perf_counter()
    last_report = {"completed": -1}
    def progress(value):
        if value.completed == value.total or value.completed == value.recovered or value.completed - last_report["completed"] >= args.progress_every:
            last_report["completed"] = value.completed
            eta = "unknown" if value.eta_seconds is None else f"{value.eta_seconds/60:.1f}m"
            key = value.last_key or (None, "-", "-", "-")
            print(f"[{args.model_key}] {value.completed}/{value.total} recovered={value.recovered} session_generate={value.executed_this_session} query={key[0]} candidate={key[1]} image={key[2]} claim={key[3]} elapsed={value.elapsed_seconds/60:.1f}m eta={eta} mean_generate={value.mean_execution_seconds}", flush=True)
    def policy_callback(job):
        association, claim, _, image_sha256, _ = job.payload
        return {"query_id": association.get("query_id"), "candidate_id": association["candidate_id"], "image_id": association["image_id"], "claim_id": claim["claim_id"], "image_sha256": image_sha256, "sequence_id": association.get("sequence_id"), "status": "policy_unverifiable", "verdict": "unverifiable", "raw_output": None, "error": None, "inference_seconds": 0.0}
    def execute_callback(job):
        association, claim, path, image_sha256, prompt = job.payload
        base = {"query_id": association.get("query_id"), "candidate_id": association["candidate_id"], "image_id": association["image_id"], "claim_id": claim["claim_id"], "image_sha256": image_sha256, "sequence_id": association.get("sequence_id")}
        mark("input_preparation")
        if shared_image is None:
            with Image.open(path) as source_image, source_image.convert("RGB") as image:
                inputs = prepare_inputs(image, prompt)
        else:
            inputs = prepare_inputs(shared_image, prompt)
        if args.checkpoint_runtime is not None:
            grid = inputs.get("image_grid_thw")
            mark("generate_started", input_tokens=inputs.input_ids.shape[1],
                 image_grid_thw=grid.tolist() if grid is not None else None)
        hooks = []
        if args.checkpoint_runtime is not None:
            def trace_first_forward(module, phase):
                calls = 0

                def enter(_module, _arguments):
                    nonlocal calls
                    calls += 1
                    if calls == 1:
                        mark(f"{phase}_entered")

                def leave(_module, _arguments, _output):
                    if calls == 1:
                        mark(f"{phase}_returned")

                if module is not None:
                    hooks.extend([module.register_forward_pre_hook(enter), module.register_forward_hook(leave)])

            backbone = getattr(model, "model", None)
            trace_first_forward(getattr(backbone, "visual", None), "vision")
            trace_first_forward(getattr(backbone, "language_model", None), "text_prefill")
        if not args.cpu_bf16:
            torch.cuda.synchronize()
        inference_start=time.perf_counter();raw=None
        try:
            with torch.inference_mode():generated=model.generate(**inputs,max_new_tokens=24,do_sample=False,prefix_allowed_tokens_fn=prefix)
            if not args.cpu_bf16:
                torch.cuda.synchronize()
            raw=processor.batch_decode(generated[:,inputs.input_ids.shape[1]:],skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];verdict=parse_verdict_only(raw);status,error="valid",None
        except Exception as exception:
            verdict,status,error=None,"invalid_output",str(exception)
        finally:
            for hook in hooks:
                hook.remove()
        mark("generate_finished", status=status)
        return {**base,"status":status,"verdict":verdict,"raw_output":raw,"error":error,"inference_seconds":time.perf_counter()-inference_start}
    quality_result = None
    preprocessing = None
    try:
        with ExitStack() as stack:
            vision_reuse = stack.enter_context(vision_scope)
            if args.gate_and_claims:
                asset, = assets.values()
                with Image.open(args.assets.parent / asset["logical_path"]) as original:
                    shared_image = stack.enter_context(original.convert("RGB"))
                preprocessing = stack.enter_context(
                    cache_module.reuse_qwen3_vl_preprocessing(processor.image_processor, shared_image))
                quality_result = run_quality()
                attempt, = quality_result["attempts"]
                accepted = attempt["quality_status"] == "valid" and attempt["quality_decision"] == "ACCEPT"
            else:
                accepted = True
            records = run_resumable(checkpoint_path=checkpoint_path, provenance=provenance, jobs=jobs,
                                    execute=execute_callback, policy_result=policy_callback,
                                    on_progress=progress) if accepted else []
    finally:
        del model
        if not args.cpu_bf16:
            torch.cuda.empty_cache()
    if args.cpu_bf16 and torch.cuda.is_initialized():
        raise ValueError("CUDA inicializada durante la ejecución CPU")
    mark("worker_references_dropped")
    resources = {
        "model_load_seconds": load_seconds, "execution_seconds": time.perf_counter() - started,
        "cuda_peak_allocated_bytes": 0 if args.cpu_bf16 else torch.cuda.max_memory_allocated(),
        "cuda_peak_reserved_bytes": 0 if args.cpu_bf16 else torch.cuda.max_memory_reserved(),
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
    }
    if args.cpu_bf16 or ats:
        resources["execution_profile"] = execution_profile
    if vision_reuse is not None:
        resources["vision_feature_reuse"] = vision_reuse
    document = {"schema_version": "1.1", "contract_version": "visual-fixture-run-v4", "fixture_id": fixture["fixture_id"], "approved_claims": approved, "inputs": provenance["inputs"], "model": model_metadata, "generation": generation, "protocol": protocol, "records": records, "resources": resources, "summary": {"jobs": len(records), "valid": sum(row["status"] == "valid" for row in records), "policy_unverifiable": sum(row["status"] == "policy_unverifiable" for row in records), "invalid": sum(row["status"] == "invalid_output" for row in records), "verdicts": {verdict: sum(row["verdict"] == verdict for row in records) for verdict in ("supported", "contradicted", "unverifiable")}}}
    if quality_result is not None:
        document = {"contract_version": "visual-gate-and-claims-v1",
                    "quality_policy_sha256": digest(args.quality_policy),
                    "quality": quality_result, "claims": document,
                    "preprocessing": preprocessing}
    finalize_json_atomic(output_path=args.output,document=document)
    print(json.dumps((document["claims"] if quality_result is not None else document)["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
