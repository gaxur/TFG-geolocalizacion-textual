"""Worker visual V4 conjunto con el cargador ATS calificado en GB10."""

from contextlib import ExitStack
import gc
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from time import perf_counter

from dq_gb10_ats_q1 import load_mapper, materialize_rope, verified_payloads
from qwen_vl_gb10_ats_gate import MODEL, QUALITY_CODE, REVISION
from run_gb10_ats_probe import check_gb10
from run_qwen3_gb10_load_worker import block_prefill_mlp, checkpoint_layout
from scripts.dq_gb10_verified_shards import verified_shards
from scripts.prepare_dq_pilot52_visual import digest, file_digest, read, require

RUNNER = Path(__file__).resolve().with_name("run_visual_fixture_v4.py")
CACHE = QUALITY_CODE.with_name("qwen_visual_feature_cache.py")
INPUTS = ("fixture.json", "assets.json", "review.json", "quality-policy.json", "photo.jpg")
PREFILL_MLP_TOKENS = 512


def bound_prefill_workspace(model, torch, *, tokens=PREFILL_MLP_TOKENS):
    from transformers.models.qwen3_vl.modeling_qwen3_vl import Qwen3VLTextMLP, Qwen3VLVisionMLP

    modules = [layer.mlp for layer in (*model.model.visual.blocks, *model.model.language_model.layers)]
    require(modules and all(type(module) in {Qwen3VLVisionMLP, Qwen3VLTextMLP} and not module.training
                            for module in modules), "MLP visual fuera del perfil BF16")
    for module in modules:
        block_prefill_mlp(module, torch, tokens=tokens)


def reference(packet):
    from research.dq_pilot_stage_lease_v1 import StageLease

    sealed = read(packet / "pending.json")
    expected, plan = sealed["expected"], sealed["plan"]
    key = digest(expected)
    inputs = packet / "inputs"
    source = read(inputs / "fixture.json")
    policy = read(inputs / "quality-policy.json")["quality_model"]
    [association] = source["associations"]
    [asset] = read(inputs / "assets.json")["assets"]
    terminal = read(packet / "inbox/terminals" / f"{expected['operation_id']}.json")
    decision = read(packet / "state" / key / "decision.json")
    release = read(StageLease.for_host().root / f"{key}.release.json")
    run = read(packet / "out/run.json")
    [gate] = run["quality"]["attempts"]
    require(expected["model"] == {"model_id": MODEL, "revision": REVISION}
            and expected["ground_truth_used"] is False and expected["input"]["gate_and_claims"] is True
            and (policy["dtype"], policy["attention"]) == ("bfloat16", "sdpa")
            and expected["input"]["fixture_id"] == source["fixture_id"]
            and plan["operation_sha256"] == key and decision["terminal"] == terminal
            and terminal["status"] == "SUCCEEDED" and decision["postflight"]["policy_compliant"] is True
            and release["terminal_sha256"] == digest(terminal) and release["cgroup_state"] == "removed"
            and terminal["result"]["record"] == gate and terminal["result"]["records"] == run["claims"]["records"]
            and gate["quality_decision"] == "ACCEPT"
            and run["claims"]["approved_claims"] == source["claims"]["claims"]
            and len(run["claims"]["records"]) == 2
            and sum(claim["requires_ocr"] for claim in source["claims"]["claims"]) == 1
            and gate["image_sha256"] == association["image_sha256"] == asset["sha256"]
            == file_digest((inputs / "photo.jpg").read_bytes()), "Referencia CPU del worker conjunto divergente")
    return Path(expected["model_path"]).resolve(strict=True), run, key


def run_joint(input_dirs, checkpoint, output_dirs, runtime, trace, *, runner_path=RUNNER, cache_path=CACHE,
              prefill_mlp_tokens=PREFILL_MLP_TOKENS):
    from src import tfg_phase0

    # El montaje registra esta raíz para los módulos compartidos del runner.
    # La proyección de grounding también importa módulos de esa raíz.
    tfg_phase0.__path__.insert(0, str(cache_path.parent))
    grounding_path = Path(__file__).resolve().parents[1] / "src/tfg_phase0/visual_reranking.py"
    grounding_spec = spec_from_file_location("src.tfg_phase0.visual_grounding", grounding_path)
    grounding = module_from_spec(grounding_spec)
    grounding_spec.loader.exec_module(grounding)
    spec = spec_from_file_location("ats_visual_fixture_v4", runner_path)
    runner = module_from_spec(spec)
    spec.loader.exec_module(runner)

    runner.verdict_only_prompt = grounding.grounded_verdict_prompt
    owners = []
    resident_model = None
    processing = None
    timing = {}
    with ExitStack() as stack:
        def load_processing(model_directory):
            nonlocal processing
            require(model_directory == checkpoint, "Procesador de otro checkpoint visual")
            if processing is None:
                from lmformatenforcer.integrations.transformers import build_token_enforcer_tokenizer_data
                from transformers import AutoProcessor

                started = perf_counter()
                processor = AutoProcessor.from_pretrained(checkpoint, local_files_only=True)
                timing["processor_load_seconds"] = perf_counter() - started
                trace("processor_loaded")
                started = perf_counter()
                tokenizer_data = build_token_enforcer_tokenizer_data(processor.tokenizer)
                timing["grammar_tokenizer_load_seconds"] = perf_counter() - started
                trace("grammar_tokenizer_loaded")
                processing = processor, tokenizer_data
            else:
                trace("processor_reused")
                trace("grammar_tokenizer_reused")
            return processing

        def load(torch, checkpoint, files, mark):
            nonlocal resident_model
            if resident_model is not None:
                mark("weights_reused", tensors=len(owners))
                return resident_model
            from transformers import AutoConfig, GenerationConfig, Qwen3VLForConditionalGeneration

            manifest = {"shards": [{"filename": name, "size_bytes": size, "sha256": sha}
                                   for name, (size, sha) in files.items()]}
            shards = stack.enter_context(verified_shards(checkpoint, manifest, probe_only=True))
            started = perf_counter()
            mark("checkpoint_verification_started", strategy="RWF_DONTCACHE")
            verified_payloads(shards, manifest, mark)
            timing["weight_verification_seconds"] = perf_counter() - started
            mark("checkpoint_verification_completed")
            started = perf_counter()
            layout = checkpoint_layout(checkpoint, shards)
            config = AutoConfig.from_pretrained(checkpoint, local_files_only=True)
            config.dtype = torch.bfloat16
            config._attn_implementation = "sdpa"
            with torch.device("meta"):
                model = Qwen3VLForConditionalGeneration(config).eval()
            model.generation_config = GenerationConfig.from_pretrained(checkpoint, local_files_only=True)
            check_gb10(torch, trace)
            torch.cuda.reset_peak_memory_stats()
            load_mapper(torch, model, shards, layout, stack, owners, rename=lambda key: key, tensors=750)
            materialize_rope(torch, model)
            bound_prefill_workspace(model, torch, tokens=prefill_mlp_tokens)
            timing["model_mapping_seconds"] = perf_counter() - started
            mark("weights_mapped", tensors=len(owners), prefill_mlp_tokens=prefill_mlp_tokens, **timing)
            resident_model = model
            return resident_model

        for index, (inputs, output) in enumerate(zip(input_dirs, output_dirs, strict=True)):
            args = [
                "--fixture", inputs / "fixture.json", "--assets", inputs / "assets.json",
                "--reviewed-claims", inputs / "review.json", "--model-key", "qwen3-vl-8b",
                "--model-path", checkpoint, "--output", output / "run.json",
                "--checkpoint-runtime", runtime, "--quality-policy", inputs / "quality-policy.json",
                "--cpu-processor-first", "--gate-and-claims", "--reuse-vision-features", "--vision-cache-source", cache_path,
            ]
            output.mkdir(mode=0o700, exist_ok=True)
            started = perf_counter()
            require(runner.main([str(arg) for arg in args], ats_loader=load, ats_reuse_model=bool(index),
                                ats_processing_loader=load_processing) == 0,
                    "Worker visual no completado")
            trace("visual_view_finished", view=index + 1, seconds=perf_counter() - started)
        resident_model = None
        gc.collect()
        require(len(owners) == 750 and all(owner[-1] == [True] for owner in owners),
                "Referencias VLM activas al desmontar")
    return len(owners), timing


def compare_result(result, gate_cpu, cpu_claims):
    [gate_cuda] = result["quality"]["attempts"]
    claims = result["claims"]["records"]
    gate_equal = all(gate_cpu[k] == gate_cuda[k] for k in ("quality_decision", "reason_codes", "quality_status"))
    claims_equal = len(claims) == len(cpu_claims) and all(
        all(before[k] == after[k] for k in ("claim_id", "verdict", "status"))
        for before, after in zip(cpu_claims, claims, strict=True))
    resources = result["claims"]["resources"]
    require(result["preprocessing"] == {"computed": 1, "reused": len(claims)}
            and resources["vision_feature_reuse"]["vision_computed"] == 1
            and resources["vision_feature_reuse"]["vision_reused"] == len(claims),
            "Reutilización de encoder o preprocesamiento visual divergente")
    gate_resources = result["quality"]["resources"]
    return dict(photo_sha256=gate_cuda["image_sha256"], gate_equal=gate_equal, claims_equal=claims_equal,
                raw_claims_equal=claims_equal and all(before["raw_output"] == after["raw_output"]
                                                     for before, after in zip(cpu_claims, claims, strict=True)),
                gate_generation_seconds=gate_resources["quality_generation"]["generation_seconds"],
                claim_generation_seconds=[row["inference_seconds"] for row in claims],
                forwards=None, generations=1 + len(claims),
                peak_rss_bytes=resources["peak_rss_bytes"],
                cuda_peak_allocated=resources["cuda_peak_allocated_bytes"],
                cuda_peak_reserved=resources["cuda_peak_reserved_bytes"],
                preprocessing=result["preprocessing"],
                vision_feature_reuse={key: resources["vision_feature_reuse"][key] for key in
                                      ("vision_computed", "vision_reused")})


def compare_joint(packet, output, runtime, trace):
    checkpoint, archived, key = reference(packet)
    tensors, timing = run_joint([packet / "inputs"], checkpoint, [output], runtime, trace)
    path = output / "run.json"
    [gate] = archived["quality"]["attempts"]
    return dict(tensors=tensors, cuda_weight_allocator_delta=0, cpu_reference_sha256=key,
                run_sha256=file_digest(path.read_bytes()), **timing,
                **compare_result(read(path), gate, archived["claims"]["records"]))
